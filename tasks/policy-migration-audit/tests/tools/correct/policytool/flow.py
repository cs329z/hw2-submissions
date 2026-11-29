import ipaddress
from .address import contains,translate

_FLAT={}


def flat_rules(policy):
    key=id(policy)
    if key not in _FLAT:
        number=lambda text:int(ipaddress.ip_address(text))
        _FLAT[key]=[(r['protocol'],r['ports'][0],r['ports'][1],
                     number(r['src']['address']),~number(r['src']['wildcard']),
                     number(r['dst']['address']),~number(r['dst']['wildcard']),r['action'])
                    for r in policy['rules']]
    return _FLAT[key]


def matches(policy,rule,packet):
    return (rule['protocol'] in ('*',packet['protocol']) and
            (rule['ports']=='*' or rule['ports'][0]<=packet['port']<=rule['ports'][1]) and
            contains(policy,rule['src'],packet['src']) and contains(policy,rule['dst'],packet['dst']))


def evaluate(policy,packet):
    if policy['version']==2:
        src=int(ipaddress.ip_address(packet['src']));dst=int(ipaddress.ip_address(packet['dst']))
        proto,port=packet['protocol'],packet['port']
        for protocol,lo,hi,sbase,sfixed,dbase,dfixed,action in flat_rules(policy):
            if protocol==proto and lo<=port<=hi and not (src^sbase)&sfixed and not (dst^dbase)&dfixed:
                return action
        return policy['default']
    # Explicit program counter and call stack, separate from the symbolic compiler.
    packet=translate(policy,packet)
    chain,index=policy['entry'],0;stack=[]
    while True:
        rules=policy['chains'][chain]
        if index==len(rules):
            if not stack:return policy['default']
            chain,index=stack.pop();continue
        rule=rules[index];index+=1
        if not matches(policy,rule,packet):continue
        target=rule['target']
        if isinstance(target,dict):
            stack.append((chain,index));chain,index=target['jump'],0
        elif target=='return':
            if not stack:return policy['default']
            chain,index=stack.pop()
        else:return target
