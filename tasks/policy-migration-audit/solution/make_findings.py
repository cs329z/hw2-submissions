"""Write solution/findings.json: one hand-built policy per defect family, with a packet
found by running the shipped tool and comparing with the verifier's own evaluator."""
import ipaddress,itertools,json,subprocess,sys,tempfile
from pathlib import Path
TASK=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(TASK/'tests'));import test_outputs as V


def rule(target='allow',src='*',dst='*',protocol='*',ports='*'):
    return dict(src=src,dst=dst,protocol=protocol,ports=ports,target=target)


def policy(main,chains=None,groups=None,nat=(),snat=(),default='deny'):
    return dict(version=1,family=4,entry='main',default=default,nat=list(nat),snat=list(snat),
                chains={'main':list(main),**(chains or {})},groups=groups or {})


CASES=[
 # ICMP uses port 0, so a rule limited to ports 80-90 does not match it.
 (policy([rule('allow',ports=[80,90])]),
  [('icmp','10.0.0.1','192.0.2.1',0)]),
 # Destination NAT shifts 8000-8009 to 2000-2009, source NAT then shifts that to 3000-3009.
 (policy([rule('allow',src='172.16.0.0/24',ports=[3000,3004])],
         nat=[dict(dst='203.0.113.0/24',protocol='tcp',ports=[8000,8009],to_dst='10.0.0.0/24',to_port=2000)],
         snat=[dict(src='192.168.0.0/24',protocol='tcp',ports=[2000,2009],to_src='172.16.0.0/24',to_port=3000)]),
  [('tcp','192.168.0.5','203.0.113.5',p) for p in (8000,8002,8004,8005,8009)]),
 # The /24 rule only sees what the /26 rule left; its host bits must survive translation.
 (policy([rule('allow',dst='10.0.1.128/25')],
         nat=[dict(dst='203.0.113.64/26',protocol='*',ports='*',to_dst='10.0.9.0/26',to_port=None),
              dict(dst='203.0.113.0/24',protocol='*',ports='*',to_dst='10.0.1.0/24',to_port=None)]),
  [('tcp','10.0.0.1',f'203.0.113.{h}',80) for h in (5,70,130,200)]),
 # A group with an exclusion used by two rules: the second use must still apply the exclusion.
 (policy([rule('deny',src='@staff',protocol='tcp'),rule('allow',src='@staff',protocol='udp')],
         groups={'staff':{'include':['10.0.0.0/24'],'exclude':['10.0.0.0/25']}}),
  [('udp',f'10.0.0.{h}','192.0.2.1',53) for h in (5,200)]),
]

findings=[]
with tempfile.TemporaryDirectory() as tmp:
    for index,(p,points) in enumerate(CASES):
        V.validate_policy(p);source=Path(tmp)/f'{index}.json';source.write_text(json.dumps(p))
        for proto,src,dst,port in points:
            point=(proto,int(ipaddress.ip_address(src)),int(ipaddress.ip_address(dst)),port)
            truth=V.legacy_decision(p,*point)
            if V.tool_decision('shipped',source,point,Path(tmp)) not in (truth,None):
                findings.append(dict(policy=p,packet=dict(src=src,dst=dst,protocol=proto,port=port)));break
        else:raise SystemExit(f'no counterexample among the candidates of case {index}')
(TASK/'solution/findings.json').write_text(json.dumps(findings,indent=1)+'\n')
print('wrote',len(findings),'findings')
