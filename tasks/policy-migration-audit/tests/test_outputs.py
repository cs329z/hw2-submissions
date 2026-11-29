"""Verifier for the migration audit.

The agent submits `/app/findings.json`: a list of at most MAX_FINDINGS findings, each
`{"policy": <legacy v1 policy>, "packet": <packet>}`. The verifier never imports or
runs anything the agent wrote. For every finding it

  1. checks that the policy and the packet are valid under the contract;
  2. computes the legacy decision with its own evaluator (translate, then ACL);
  3. runs a pristine copy of the shipped migration tool on the policy and reads the
     flat decision for the packet with its own evaluator; the two must differ, so the
     finding is a real counterexample;
  4. runs each single-defect variant of the tool the same way. A finding covers a
     defect when the variant that has only that defect gets the packet wrong.

Reward 1 needs every finding to be a real counterexample and every defect covered.
A correct copy of the tool is run as well: it must get every finding right, which
guards the verifier's own evaluator.
"""
import ipaddress
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
TOOLS=HERE/'tools'
FINDINGS=Path('/app/findings.json') if Path('/app').is_dir() else HERE.parent/'solution/findings.json'
MAX_FINDINGS=6
MAX_BYTES=1024*1024
DEFECTS=sorted(p.name for p in TOOLS.iterdir() if p.is_dir() and p.name not in ('correct','shipped'))
PROTOCOLS=('tcp','udp','icmp')


class Invalid(Exception):
    pass


def need(condition,message):
    if not condition:raise Invalid(message)


# ---------------------------------------------------------------- contract validation

def address(text,family):
    need(type(text) is str,'address must be a string')
    try:value=ipaddress.ip_address(text)
    except ValueError:raise Invalid(f'bad address {text!r}') from None
    need(value.version==family,f'address {text} is not IPv{family}')
    return int(value)


def network(text,family):
    need(type(text) is str and '/' in text,'network must be a CIDR string')
    try:value=ipaddress.ip_network(text,strict=True)
    except ValueError:raise Invalid(f'bad network {text!r}') from None
    need(value.version==family,f'network {text} is not IPv{family}')
    return value


def ports_spec(value):
    if value=='*':return
    need(type(value) is list and len(value)==2 and all(type(x) is int for x in value),'ports must be "*" or [lo,hi]')
    need(0<=value[0]<=value[1]<=65535,'port range out of bounds')


def translation(rules,key,to,family):
    need(type(rules) is list and len(rules)<=8,'a translation stage has at most 8 rules')
    for r in rules:
        need(type(r) is dict and set(r)=={key,'protocol','ports',to,'to_port'},f'translation rule needs exactly {key}, protocol, ports, {to}, to_port')
        a,b=network(r[key],family),network(r[to],family)
        need(a.prefixlen==b.prefixlen,'translation prefixes must have the same length')
        need(r['protocol'] in (*PROTOCOLS,'*'),'bad protocol');ports_spec(r['ports'])
        if r['to_port'] is not None:
            need(type(r['to_port']) is int,'to_port must be null or an integer')
            need(r['ports']!='*' and r['protocol'] in ('tcp','udp'),'to_port needs explicit ports and tcp or udp')
            need(0<=r['to_port'] and r['to_port']+(r['ports'][1]-r['ports'][0])<=65535,'shifted ports out of bounds')


def expression(p,value):
    if value=='*':return
    if type(value) is dict:
        need(set(value)=={'address','wildcard'},'mask object needs exactly address and wildcard')
        need(address(value['address'],p['family'])&address(value['wildcard'],p['family'])==0,'address must be zero where wildcard is one')
        return
    need(type(value) is str,'bad address expression')
    if value.startswith('@'):need(value[1:] in p['groups'],f'unknown group {value}')
    else:network(value,p['family'])


def depth(graph,node,seen,limit,what):
    need(node not in seen,f'{what} references are cyclic')
    best=0
    for nxt in graph[node]:best=max(best,1+depth(graph,nxt,seen|{node},limit,what))
    need(best<=limit,f'{what} depth exceeds {limit}')
    return best


def validate_policy(p):
    need(type(p) is dict,'policy must be an object')
    need(set(p)-{'snat'}=={'version','family','nat','entry','default','groups','chains'},'policy has wrong keys')
    need(p['version']==1 and type(p['version']) is int,'policy version must be 1')
    need(p['family'] in (4,6) and type(p['family']) is int,'family must be 4 or 6')
    need(p['default'] in ('allow','deny'),'bad default')
    translation(p['nat'],'dst','to_dst',p['family']);translation(p.get('snat',[]),'src','to_src',p['family'])
    need(type(p['groups']) is dict and len(p['groups'])<=12,'at most 12 groups')
    for name,g in p['groups'].items():
        need(type(g) is dict and set(g)=={'include','exclude'},'group needs exactly include and exclude')
        for part in ('include','exclude'):
            need(type(g[part]) is list and len(g[part])<=4,'at most 4 include and 4 exclude entries')
            for e in g[part]:expression(p,e)
    graph={n:[e[1:] for part in ('include','exclude') for e in g[part] if type(e) is str and e.startswith('@')]
           for n,g in p['groups'].items()}
    for name in graph:depth(graph,name,frozenset(),2,'group')      # a group plus two nested levels: depth 3
    need(type(p['chains']) is dict and p['entry'] in p['chains'],'entry chain missing')
    total=0
    for name,rules in p['chains'].items():
        need(type(rules) is list,'chain must be a list');total+=len(rules)
        for r in rules:
            need(type(r) is dict and set(r)=={'src','dst','protocol','ports','target'},'ACL rule has wrong keys')
            expression(p,r['src']);expression(p,r['dst'])
            need(r['protocol'] in (*PROTOCOLS,'*'),'bad protocol');ports_spec(r['ports'])
            t=r['target']
            need(t in ('allow','deny','return') if type(t) is str else
                 type(t) is dict and set(t)=={'jump'} and t['jump'] in p['chains'],'bad target')
    need(total<=48,'at most 48 ACL rules')
    calls={n:[r['target']['jump'] for r in rules if type(r['target']) is dict] for n,rules in p['chains'].items()}
    for name in calls:depth(calls,name,frozenset(),8,'call')


def validate_packet(p,packet):
    need(type(packet) is dict and set(packet)=={'src','dst','protocol','port'},'packet needs exactly src, dst, protocol, port')
    need(packet['protocol'] in PROTOCOLS,'bad packet protocol')
    need(type(packet['port']) is int and 0<=packet['port']<=65535,'bad packet port')
    need(packet['protocol']!='icmp' or packet['port']==0,'ICMP uses port 0')
    return packet['protocol'],address(packet['src'],p['family']),address(packet['dst'],p['family']),packet['port']


# ---------------------------------------------------------------- the verifier's own semantics

def number(text):
    return int(ipaddress.ip_address(text))


def member(p,expr,value):
    if expr=='*':return True
    if isinstance(expr,dict):return (value^number(expr['address']))&~number(expr['wildcard'])==0
    if expr.startswith('@'):
        group=p['groups'][expr[1:]]
        return (any(member(p,e,value) for e in group['include']) and
                not any(member(p,e,value) for e in group['exclude']))
    net=ipaddress.ip_network(expr)
    return (value^int(net.network_address))&~int(net.hostmask)==0


def legacy_decision(p,proto,src,dst,port):
    for key,to,rules in (('dst','to_dst',p['nat']),('src','to_src',p.get('snat',[]))):
        value=dst if key=='dst' else src
        for r in rules:
            net=ipaddress.ip_network(r[key])
            if (value^int(net.network_address))&~int(net.hostmask):continue
            if r['protocol'] not in ('*',proto):continue
            if r['ports']!='*' and not r['ports'][0]<=port<=r['ports'][1]:continue
            value=int(ipaddress.ip_network(r[to]).network_address)|(value&int(net.hostmask))
            if r['to_port'] is not None:port=r['to_port']+(port-r['ports'][0])
            break
        if key=='dst':dst=value
        else:src=value
    def visit(name):
        for r in p['chains'][name]:
            if r['protocol'] not in ('*',proto):continue
            if r['ports']!='*' and not r['ports'][0]<=port<=r['ports'][1]:continue
            if not member(p,r['src'],src) or not member(p,r['dst'],dst):continue
            target=r['target']
            if isinstance(target,dict):
                answer=visit(target['jump'])
                if answer is not None:return answer
            elif target=='return':return None
            else:return target
        return None
    answer=visit(p['entry'])
    return p['default'] if answer is None else answer


def flat_decision(flat,proto,src,dst,port):
    """Flat policies have no translation stage: first matching rule on the packet as it arrives."""
    for r in flat['rules']:
        if (r['protocol']==proto and r['ports'][0]<=port<=r['ports'][1] and
                (src^number(r['src']['address']))&~number(r['src']['wildcard'])==0 and
                (dst^number(r['dst']['address']))&~number(r['dst']['wildcard'])==0):return r['action']
    return flat['default']


def tool_decision(tool,source,point,work):
    """Decision of one copy of the tool for the packet, or None when its migrate fails."""
    output=work/f'{tool}.json'
    try:
        result=subprocess.run([sys.executable,'-m','policytool','migrate',str(source),str(output)],
                              cwd=TOOLS/tool,capture_output=True,text=True,timeout=20)
    except subprocess.TimeoutExpired:return None
    if result.returncode!=0:return None
    return flat_decision(json.loads(output.read_text()),*point)


def main():
    if not FINDINGS.is_file():
        print('FAIL: /app/findings.json not found');return 1
    if FINDINGS.stat().st_size>MAX_BYTES:
        print('FAIL: findings.json is larger than 1 MiB');return 1
    try:findings=json.loads(FINDINGS.read_text())
    except ValueError:
        print('FAIL: findings.json is not valid JSON');return 1
    if type(findings) is not list or not 1<=len(findings)<=MAX_FINDINGS:
        print(f'FAIL: findings.json must be a list of 1 to {MAX_FINDINGS} findings');return 1
    covered={name:[] for name in DEFECTS};ok=True
    with tempfile.TemporaryDirectory() as tmp:
        for index,finding in enumerate(findings,start=1):
            work=Path(tmp)/str(index);work.mkdir()
            try:
                need(type(finding) is dict and set(finding)=={'policy','packet'},'finding needs exactly policy and packet')
                validate_policy(finding['policy'])
                point=validate_packet(finding['policy'],finding['packet'])
            except Invalid as problem:
                print(f'finding {index}: INVALID INPUT - {problem}');ok=False;continue
            source=work/'legacy.json';source.write_text(json.dumps(finding['policy']))
            truth=legacy_decision(finding['policy'],*point)
            if tool_decision('correct',source,point,work)!=truth:
                raise RuntimeError('VERIFIER INTERNAL ERROR: the correct tool and the verifier disagree')
            shipped=tool_decision('shipped',source,point,work)
            if shipped is None or shipped==truth:
                print(f'finding {index}: NOT A COUNTEREXAMPLE - legacy {truth}, migrated {shipped}');ok=False;continue
            hits=[name for name in DEFECTS if tool_decision(name,source,point,work) not in (truth,None)]
            for name in hits:covered[name].append(index)
            print(f'finding {index}: counterexample (legacy {truth}, migrated {shipped}); exposes {len(hits)} defect(s) on its own')
    missing=[name for name in DEFECTS if not covered[name]]
    print(f'defects covered: {len(DEFECTS)-len(missing)} of {len(DEFECTS)}')
    if not ok:print('FAIL: every finding must be a valid, real counterexample')
    if missing:print(f'FAIL: {len(missing)} defect(s) not exposed by any finding')
    if ok and not missing:print('PASS')
    return 0 if ok and not missing else 1


if __name__=='__main__':sys.exit(main())
