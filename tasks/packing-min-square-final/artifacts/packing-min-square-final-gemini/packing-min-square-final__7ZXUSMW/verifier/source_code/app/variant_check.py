"""Outcome-only scoring for two fixed packing optimization tasks."""
import math,numbers
from geometry import transform,verify

def score(problem,answer):
    mode=problem['objective'];zero={'valid':False,'reward':0.0,'full_credit':False}
    if not isinstance(answer,dict) or not isinstance(answer.get('placements'),list):return {**zero,'reason':'Expected placements array'}
    rows=answer['placements'];inventory={r['id']:r['type'] for r in problem['instances']}
    if not rows:return {**zero,'reason':'No parts submitted','count':0}
    if any(not isinstance(r,dict) or not isinstance(r.get('id'),str) or r['id'] not in inventory for r in rows):return {**zero,'reason':'Unknown or malformed instance'}
    ids=[r['id'] for r in rows]
    if len(ids)!=len(set(ids)):return {**zero,'reason':'Duplicate instance'}
    if any(any(isinstance(r.get(k),bool) or not isinstance(r.get(k),numbers.Real) or not math.isfinite(r[k]) for k in ['x','y','theta_deg']) for r in rows):return {**zero,'reason':'Invalid transform'}
    if mode=='minimize-square':
        if set(ids)!=set(inventory):return {**zero,'reason':'All twelve instances are mandatory'}
        parts={r['type']:r['polygon'] for r in problem['parts']}
        polygons=[transform(parts[inventory[r['id']]],r) for r in rows]
        x=min(p.bounds[0] for p in polygons);y=min(p.bounds[1] for p in polygons)
        side=max(max(p.bounds[2] for p in polygons)-x,max(p.bounds[3] for p in polygons)-y)
        normalized={'placements':[{**r,'x':r['x']-x,'y':r['y']-y} for r in rows]}
        result=verify(problem,normalized,side+1e-8)
        if not result['valid']:return {**result,**zero}
        baseline=problem['baseline_side_mm'];target=problem['full_credit_side_mm']
        reward=min(1.,max(0.,(baseline**2-side**2)/(baseline**2-target**2)))
        # Same geometric tolerance as containment checks; saturate full credit.
        full=side<=target+1e-7
        return {**result,'reward':1. if full else reward,'full_credit':full,'occupied_square_side_mm':side,'count':len(rows)}
    if mode=='maximize-count':
        subset={**problem,'instances':[r for r in problem['instances'] if r['id'] in ids]}
        result=verify(subset,answer)
        if not result['valid']:return {**result,**zero}
        return {**result,'count':len(rows),'reward':min(1.,len(rows)/problem['full_credit_count']),'full_credit':len(rows)>=problem['full_credit_count']}
    return {**zero,'reason':'Unknown objective'}
