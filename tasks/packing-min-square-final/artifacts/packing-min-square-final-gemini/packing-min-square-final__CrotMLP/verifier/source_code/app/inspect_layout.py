"""Detailed public geometry diagnostics and optional SVG, without search advice."""
import argparse,json,math
from pathlib import Path
from xml.sax.saxutils import escape
from geometry import transform
from variant_check import score

def inspect(problem,answer):
    result=score(problem,answer);report={'score':result}
    rows=answer.get('placements',[]) if isinstance(answer,dict) else []
    types={r['id']:r['type'] for r in problem['instances']};parts={r['type']:r['polygon'] for r in problem['parts']}
    if not rows or any(not isinstance(r,dict) or r.get('id') not in types or any(isinstance(r.get(k),bool) or not isinstance(r.get(k),(int,float)) or not math.isfinite(r[k]) for k in ['x','y','theta_deg']) for r in rows):return report,[]
    polygons=[transform(parts[types[r['id']]],r) for r in rows];pairs=[]
    for i,a in enumerate(polygons):
        for j,b in enumerate(polygons[i+1:],i+1):pairs.append({'ids':[rows[i]['id'],rows[j]['id']],'gap_mm':a.distance(b),'overlap_area_mm2':a.intersection(b).area})
    report['parts']=[{'id':r['id'],'bounds_mm':list(p.bounds),'area_mm2':p.area} for r,p in zip(rows,polygons)]
    report['closest_pair']=min(pairs,key=lambda r:r['gap_mm']) if pairs else None
    report['clearance_violations']=[r for r in pairs if r['gap_mm']<problem['minimum_gap_mm']-1e-7]
    report['pairs_checked']=len(pairs)
    return report,polygons

def svg(rows,polygons,path):
    xmin=min(p.bounds[0] for p in polygons);ymin=min(p.bounds[1] for p in polygons);xmax=max(p.bounds[2] for p in polygons);ymax=max(p.bounds[3] for p in polygons);side=max(xmax-xmin,ymax-ymin);pad=max(2,side*.025)
    colors=['#4477aa','#ee6677','#228833','#ccbb44','#66ccee','#aa3377','#bbbbbb','#994455','#339988','#ddaa33','#8866bb','#bb8899']
    lines=[f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="900" viewBox="{-pad} {-pad} {side+2*pad} {side+2*pad}">','<rect x="-100000" y="-100000" width="200000" height="200000" fill="white"/>']
    for i,(r,p) in enumerate(zip(rows,polygons)):
        points=' '.join(f'{x-xmin},{side-(y-ymin)}' for x,y in p.exterior.coords);c=p.representative_point()
        lines.append(f'<polygon points="{points}" fill="{colors[i%len(colors)]}" stroke="#172536" stroke-width="0.2"/>')
        lines.append(f'<text x="{c.x-xmin}" y="{side-(c.y-ymin)}" text-anchor="middle" font-size="3" fill="black">{escape(r["id"])}</text>')
    lines.append('</svg>');path.write_text('\n'.join(lines))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('plan',type=Path);parser.add_argument('--svg',type=Path);args=parser.parse_args()
    try:
        problem=json.loads((Path(__file__).parent/'problem.json').read_text());answer=json.loads(args.plan.read_text());report,polygons=inspect(problem,answer)
        if args.svg and polygons:svg(answer['placements'],polygons,args.svg)
    except Exception as exc:report={'score':{'valid':False,'reward':0.,'reason':type(exc).__name__+': '+str(exc)}}
    print(json.dumps(report,indent=2));raise SystemExit(0 if report['score']['valid'] else 1)
