"""Build the audited tool and the verifier's private single-defect variants.

`reference/policytool` is a correct implementation. The tool shipped to the agent
(`environment/policytool`) is that implementation with all defects below applied. The
verifier keeps, outside the agent image, the correct tool, the shipped tool, and one
variant per defect (`tests/tools/`); a finding covers a defect when the variant that
has only that defect gets the finding's packet wrong. Run after editing anything here:

    python make_variants.py
"""
from pathlib import Path
import shutil

TASK=Path(__file__).resolve().parent
DEFECTS={
 # An ACL rule with a port range that excludes 0 must not match ICMP (ICMP uses port 0).
 'icmp_port_predicate':[('compiler.py',
     "ports=(0,65535) if r['ports']=='*' else tuple(r['ports'])",
     "ports=(0,65535) if r['ports']=='*' or proto=='icmp' else tuple(r['ports'])")],
 # When both stages shift the port of the same packet, the shifts add up.
 'second_port_shift_replaces_first':[('compiler.py',
     'done.append((back(orig,delta,hit),tuple(moved),delta+shift))',
     'done.append((back(orig,delta,hit),tuple(moved),shift))')],
 # Translation keeps host bits; they are already fixed when a narrower earlier rule cut the region.
 'translation_drops_fixed_host_bits':[('compiler.py',
     'moved[axis]=(goal|(hit[axis][0]&hostmask),hit[axis][1])',
     'moved[axis]=(goal,hit[axis][1])')],
 # A group is cached before its exclusions are applied, so its second use forgets them.
 'group_cached_before_exclusions':[('address.py',
     "    for e in group['exclude']:\n",
     "    cache[expression]=values\n    for e in group['exclude']:\n"),
    ('address.py',"    cache[expression]=values\n    return values\n","    return values\n")],
}


def build(target,names):
    if target.exists():shutil.rmtree(target)
    shutil.copytree(TASK/'reference/policytool',target,ignore=shutil.ignore_patterns('__pycache__'))
    for name in names:
        for file,old,new in DEFECTS[name]:
            path=target/file;text=path.read_text()
            assert text.count(old)==1,(name,file,old)
            path.write_text(text.replace(old,new))


def main():
    tools=TASK/'tests/tools'
    build(tools/'correct/policytool',[])
    build(tools/'shipped/policytool',list(DEFECTS))
    for name in DEFECTS:build(tools/name/'policytool',[name])
    build(TASK/'environment/policytool',list(DEFECTS))
    print('built',['correct','shipped',*DEFECTS])


if __name__=='__main__':main()
