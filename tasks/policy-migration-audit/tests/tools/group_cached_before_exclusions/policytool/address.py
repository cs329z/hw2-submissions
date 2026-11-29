"""Symbolic address sets: a set is a list of (value, wildcard) cubes; wildcard bits are free."""
import ipaddress


def width(policy):
    return 32 if policy['family']==4 else 128


def cube(policy,expression):
    if expression=='*':return 0,(1<<width(policy))-1
    if isinstance(expression,dict):
        free=int(ipaddress.ip_address(expression['wildcard']))
        return int(ipaddress.ip_address(expression['address']))&~free,free
    network=ipaddress.ip_network(expression)
    return int(network.network_address),int(network.hostmask)


def meet(a,b):
    """Intersection of two cubes, or None."""
    if (a[0]^b[0])&~a[1]&~b[1]:return None
    return a[0]|b[0],a[1]&b[1]


def minus(a,b):
    """Disjoint cubes covering a without b."""
    hit=meet(a,b)
    if hit is None:return [a]
    value,free=a;pieces=[];pending=free&~hit[1]
    while pending:
        bit=1<<(pending.bit_length()-1);pending^=bit
        free&=~bit
        pieces.append((value|(bit&~hit[0]),free))
        value|=bit&hit[0]
    return pieces


def resolve(policy,expression,cache=None):
    if cache is None:cache=policy.setdefault('_resolved',{})
    if not isinstance(expression,str) or not expression.startswith('@'):return [cube(policy,expression)]
    if expression in cache:return cache[expression]
    group=policy['groups'][expression[1:]]
    values=[p for e in group['include'] for p in resolve(policy,e,cache)]
    cache[expression]=values
    for e in group['exclude']:
        for cut in resolve(policy,e,cache):
            values=[piece for v in values for piece in minus(v,cut)]
    return values


def member(policy,expression,number):
    if isinstance(expression,str) and expression.startswith('@'):
        group=policy['groups'][expression[1:]]
        return (any(member(policy,e,number) for e in group['include']) and
                not any(member(policy,e,number) for e in group['exclude']))
    base,free=cube(policy,expression)
    return (number^base)&~free==0


def contains(policy,expression,value):
    return member(policy,expression,int(ipaddress.ip_address(value)))


def shift(rule,key,target,packet):
    network=ipaddress.ip_network(rule[key]);value=ipaddress.ip_address(packet[key])
    ports=rule['ports']
    if value not in network or rule['protocol'] not in ('*',packet['protocol']):return False
    if ports!='*' and not ports[0]<=packet['port']<=ports[1]:return False
    goal=ipaddress.ip_network(rule[target])
    packet[key]=str(type(value)(int(goal.network_address)|(int(value)&int(network.hostmask))))
    if rule['to_port'] is not None:packet['port']=rule['to_port']+(packet['port']-ports[0])
    return True


def translate(policy,packet):
    packet=dict(packet)
    for rule in policy.get('nat',[]):
        if shift(rule,'dst','to_dst',packet):break
    for rule in policy.get('snat',[]):
        if shift(rule,'src','to_src',packet):break
    return packet
