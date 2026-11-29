"""Unpaid Docker challenge of the verifier. Fixtures are not model difficulty evidence.

Each case is a findings file with a known expected verdict; the verifier runs on it in
the task image exactly as Harbor runs it (tests copied to /tests, file at /app/findings.json).
"""
import argparse,copy,ipaddress,json,subprocess,sys,tempfile,time
from pathlib import Path

TASK=Path(__file__).resolve().parent
IMAGE='cs329z-hw2-audit-v1:dev'
sys.path.insert(0,str(TASK/'tests'));import test_outputs as V


def rule(target='allow',src='*',dst='*',protocol='*',ports='*'):
    return dict(src=src,dst=dst,protocol=protocol,ports=ports,target=target)


def policy(main,chains=None,groups=None,nat=(),snat=(),default='deny',family=4):
    return dict(version=1,family=family,entry='main',default=default,nat=list(nat),snat=list(snat),
                chains={'main':list(main),**(chains or {})},groups=groups or {})


def finding(p,candidates,tmp):
    """First candidate packet that the shipped tool decides wrongly."""
    V.validate_policy(p);source=Path(tmp)/'p.json';source.write_text(json.dumps(p))
    for proto,src,dst,port in candidates:
        point=(proto,int(ipaddress.ip_address(src)),int(ipaddress.ip_address(dst)),port)
        if V.tool_decision('shipped',source,point,Path(tmp)) not in (V.legacy_decision(p,*point),None):
            return dict(policy=p,packet=dict(src=src,dst=dst,protocol=proto,port=port))
    raise SystemExit('alternative fixture has no counterexample')


def alternative(tmp):
    """Four counterexamples built differently from the reference solution (IPv6, source side, nested group)."""
    return [
     finding(policy([rule({'jump':'web'},protocol='*')],{'web':[rule('allow',ports=[443,443]),rule('return')]},family=6,default='deny'),
             [('icmp','2001:db8::1','2001:db8::2',0)],tmp),
     finding(policy([rule('allow',src='10.9.0.0/16',ports=[40010,40019])],
                    nat=[dict(dst='198.51.100.0/24',protocol='udp',ports=[500,509],to_dst='10.1.0.0/24',to_port=30000)],
                    snat=[dict(src='172.31.0.0/16',protocol='udp',ports=[30000,30009],to_src='10.9.0.0/16',to_port=40010)]),
             [('udp','172.31.4.4','198.51.100.9',p) for p in (500,505,509)],tmp),
     finding(policy([rule('deny',src='172.16.5.0/25'),rule('allow',src='172.16.5.0/24')],
                    snat=[dict(src='192.168.7.0/26',protocol='*',ports='*',to_src='172.16.9.0/26',to_port=None),
                          dict(src='192.168.7.0/24',protocol='*',ports='*',to_src='172.16.5.0/24',to_port=None)]),
             [('tcp',f'192.168.7.{h}','10.0.0.1',22) for h in (70,100,130,250)],tmp),
     finding(policy([rule({'jump':'inner'},protocol='udp'),rule('allow',dst='@servers',protocol='tcp')],
                    {'inner':[rule('allow',dst='@all'),rule('deny')]},
                    groups={'servers':{'include':['192.0.2.0/24','198.51.100.0/24'],'exclude':['192.0.2.128/25']},
                            'all':{'include':['@servers'],'exclude':[]}},default='deny'),
             [('udp','10.0.0.1',f'192.0.2.{h}',53) for h in (5,200)],tmp),
    ]


def cases(tmp):
    good=json.loads((TASK/'solution/findings.json').read_text())
    fine=copy.deepcopy(good[0]);fine['packet']=dict(src='10.0.0.1',dst='192.0.2.1',protocol='tcp',port=85)
    hostbits=copy.deepcopy(good[2]);hostbits['policy']['nat'][0]['dst']='203.0.113.65/26'
    widened=copy.deepcopy(good[1]);widened['policy']['nat'][0]['protocol']='*'
    icmp=[copy.deepcopy(good[0]) for _ in range(6)]
    for i,f in enumerate(icmp):f['packet']['src']=f'10.0.0.{i+1}'
    out={'oracle':(good,True),'alternative':(alternative(tmp),True),'oracle_plus_duplicate':(good+[good[3]],True),
         'empty_list':([],False),'six_of_one_defect':(icmp,False),
         'with_non_counterexample':(good+[fine],False),'with_host_bits_in_cidr':(good+[hostbits],False),
         'with_to_port_on_any_protocol':(good[:1]+[widened]+good[2:],False),
         'seven_findings':(good+icmp[:3],False),'not_a_list':({'findings':good},False)}
    for i in range(4):out[f'missing_defect_{i+1}']=(good[:i]+good[i+1:],False)
    return out


def main():
    a=argparse.ArgumentParser();a.add_argument('--output',type=Path,required=True);a=a.parse_args()
    a.output.mkdir(parents=True,exist_ok=False);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        table=cases(tmp);table['no_file']=(None,False);table['invalid_json']=('{"policy":',False)
        for name,(content,expected) in table.items():
            cid=subprocess.check_output(['docker','create','--network','none','--memory','1g','--cpus','2','--pids-limit','128',
                IMAGE,'bash','-c','bash /tests/test.sh; cat /logs/verifier/reward.txt'],text=True).strip()
            start=time.monotonic()
            try:
                subprocess.run(['docker','cp',str(TASK/'tests'),f'{cid}:/tests'],check=True,capture_output=True)
                if content is not None:
                    file=Path(tmp)/'findings.json';file.write_text(content if isinstance(content,str) else json.dumps(content))
                    subprocess.run(['docker','cp',str(file),f'{cid}:/app/findings.json'],check=True,capture_output=True)
                result=subprocess.run(['docker','start','-a',cid],capture_output=True,text=True,timeout=300)
            finally:subprocess.run(['docker','rm','-f',cid],check=True,capture_output=True)
            log=result.stdout+result.stderr;(a.output/f'{name}.log').write_text(log)
            reward=log.strip().splitlines()[-1].strip() if log.strip() else ''
            row=dict(case=name,reward=reward,expected_reward='1' if expected else '0',seconds=round(time.monotonic()-start,2))
            rows.append(row);print(json.dumps(row),flush=True)
    good=all(r['reward']==r['expected_reward'] for r in rows)
    (a.output/'summary.json').write_text(json.dumps(dict(kind='offline fixtures, not model results',results=rows,all_as_expected=good),indent=2)+'\n')
    if not good:raise SystemExit(1)


if __name__=='__main__':main()
