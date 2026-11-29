"""Migration compiler: translation cells, then symbolic interpretation by region subtraction.

A region is (source cube, destination cube, port interval) for one protocol. The
original packet space is first cut into cells on which both translation stages do one
definite thing; the ACL is then interpreted on each translated cell and every emitted
region is mapped back to the packets as they arrive.
"""
import ipaddress
from .address import resolve,meet,minus,width


def intersection(a,b):
    src=meet(a[0],b[0])
    if src is None:return None
    dst=meet(a[1],b[1])
    if dst is None:return None
    lo,hi=max(a[2][0],b[2][0]),min(a[2][1],b[2][1])
    return None if lo>hi else (src,dst,(lo,hi))


def subtract(a,b):
    hit=intersection(a,b)
    if hit is None:return [a]
    out=[(piece,a[1],a[2]) for piece in minus(a[0],hit[0])]
    out+=[(hit[0],piece,a[2]) for piece in minus(a[1],hit[1])]
    if a[2][0]<hit[2][0]:out.append((hit[0],hit[1],(a[2][0],hit[2][0]-1)))
    if hit[2][1]<a[2][1]:out.append((hit[0],hit[1],(hit[2][1]+1,a[2][1])))
    return out


def back(orig,delta,box):
    """Arriving-packet region of a sub-region of a translated cell.

    Translation rewrites only bits that are fixed in the cell, so the free bits of the
    cell and of its original region are the same; ports differ by a constant.
    """
    return ((orig[0][0]|(box[0][0]&orig[0][1]),box[0][1]),
            (orig[1][0]|(box[1][0]&orig[1][1]),box[1][1]),
            (box[2][0]-delta,box[2][1]-delta))


def cells(policy,proto,top):
    """(original region, translated region, port shift) triples covering one protocol."""
    full=((0,top),(0,top),(0,0 if proto=='icmp' else 65535))
    out=[(full,full,0)]
    for axis,key,to,rules in ((1,'dst','to_dst',policy.get('nat',[])),(0,'src','to_src',policy.get('snat',[]))):
        done=[]
        for orig,current,delta in out:
            pending=[current]
            for r in rules:
                if r['protocol'] not in ('*',proto):continue
                net=ipaddress.ip_network(r[key]);hostmask=int(net.hostmask)
                match=[(0,top),(0,top),(0,65535) if r['ports']=='*' else tuple(r['ports'])]
                match[axis]=(int(net.network_address),hostmask);match=tuple(match)
                goal=int(ipaddress.ip_network(r[to]).network_address)
                shift=0 if r['to_port'] is None else r['to_port']-r['ports'][0]
                rest=[]
                for b in pending:
                    hit=intersection(b,match)
                    if hit is None:rest.append(b);continue
                    rest.extend(subtract(b,match))
                    moved=list(hit)
                    moved[axis]=(goal|(hit[axis][0]&hostmask),hit[axis][1])
                    moved[2]=(hit[2][0]+shift,hit[2][1]+shift)
                    done.append((back(orig,delta,hit),tuple(moved),delta+shift))
                pending=rest
            done+=[(back(orig,delta,b),b,delta) for b in pending]
        out=done
    return out


def compile_policy(policy):
    policy=dict(policy);top=(1<<width(policy))-1
    address=ipaddress.IPv4Address if policy['family']==4 else ipaddress.IPv6Address
    output=[]
    def text(c):return dict(address=str(address(c[0])),wildcard=str(address(c[1])))
    def execute(name,pending,proto,emit):
        returned=[]
        for r in policy['chains'][name]:
            if r['protocol'] not in ('*',proto):continue
            ports=(0,65535) if r['ports']=='*' or proto=='icmp' else tuple(r['ports'])
            matched=[];rest=pending
            for src in resolve(policy,r['src']):
                for dst in resolve(policy,r['dst']):
                    mask=(src,dst,ports);remaining=[]
                    for b in rest:
                        hit=intersection(b,mask)
                        if hit is None:remaining.append(b);continue
                        matched.append(hit);remaining.extend(subtract(b,mask))
                    rest=remaining
            target=r['target']
            if isinstance(target,dict):rest+=execute(target['jump'],matched,proto,emit)
            elif target=='return':returned+=matched
            elif target!=policy['default']:
                for box in matched:emit(box,target)
            pending=rest
            if not pending:break
        return returned+pending
    for proto in ('icmp','tcp','udp'):
        for orig,current,delta in cells(policy,proto,top):
            def emit(box,action,orig=orig,delta=delta):
                src,dst,ports=back(orig,delta,box)
                output.append(dict(src=text(src),dst=text(dst),protocol=proto,ports=list(ports),action=action))
            execute(policy['entry'],[current],proto,emit)
    return dict(version=2,family=policy['family'],default=policy['default'],rules=output)
