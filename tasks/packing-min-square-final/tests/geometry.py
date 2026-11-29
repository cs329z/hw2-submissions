"""Exact polygon certificate verification; no packing algorithm in this checker."""
import math,numbers
import numpy as np
from shapely.geometry import Polygon,box
from shapely.affinity import affine_transform

def transform(vertices,row):
    angle=math.radians(row['theta_deg']);c=math.cos(angle);s=math.sin(angle)
    return affine_transform(Polygon(vertices),[c,-s,s,c,row['x'],row['y']])

def verify(problem,answer,side=None):
    if not isinstance(answer,dict) or not isinstance(answer.get('placements'),list):return {'valid':False,'reason':'Expected placements array'}
    rows=answer['placements'];instances={r['id']:r['type'] for r in problem['instances']};parts={p['type']:p for p in problem['parts']}
    if len(rows)!=len(instances) or any(not isinstance(r,dict) or not isinstance(r.get('id'),str) for r in rows):return {'valid':False,'reason':'Wrong number or format of placements'}
    if len({r['id'] for r in rows})!=len(rows) or {r['id'] for r in rows}!=set(instances):return {'valid':False,'reason':'Missing, unknown or duplicate instance IDs'}
    for r in rows:
        if any(isinstance(r.get(k),bool) or not isinstance(r.get(k),numbers.Real) or not math.isfinite(r[k]) for k in ['x','y','theta_deg']):return {'valid':False,'reason':'Invalid transform'}
    limit=side if side is not None else problem.get('tray_side_mm')
    if not isinstance(limit,numbers.Real) or not math.isfinite(limit) or limit<=0:return {'valid':False,'reason':'Tray side not specified'}
    polygons=[transform(parts[instances[r['id']]]['polygon'],r) for r in rows];tray=box(-1e-7,-1e-7,limit+1e-7,limit+1e-7)
    for r,p in zip(rows,polygons):
        if not p.is_valid or not tray.covers(p):return {'valid':False,'reason':'Part outside tray','id':r['id']}
    minimum=math.inf
    for i,a in enumerate(polygons):
        for j,b in enumerate(polygons[i+1:],i+1):
            distance=a.distance(b);minimum=min(minimum,distance)
            if distance<problem['minimum_gap_mm']-1e-7:return {'valid':False,'reason':'Overlap or insufficient separation','pair':[rows[i]['id'],rows[j]['id']],'gap_mm':distance}
    area=sum(p.area for p in polygons)
    return {'valid':True,'reason':'All parts fit','side_mm':float(limit),'minimum_gap_mm':minimum,'part_area_mm2':area,'area_utilization':area/(limit*limit)}
