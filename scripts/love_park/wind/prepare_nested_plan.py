# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Prepare pond probes and proposed domains. No flow simulation is performed."""
from pathlib import Path
import csv,json,math,hashlib
import numpy as np
from matplotlib.path import Path as PolygonPath
from analyse import pond
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'studies/love-park/wind-study';OUT.mkdir(exist_ok=True)
# Source massing bounds, not surveyed obstacle/terrain heights.
v=[]
for line in (ROOT/'studies/love-park/exports/wind_buildings.obj').read_text().splitlines():
    s=line.split()
    if s and s[0]=='v':v.append(list(map(float,s[1:4])))
v=np.array(v);lo=v.min(0);hi=v.max(0);h=hi[2]
outer_origin=[lo[0]-5*h,lo[1]-5*h,0]
outer_size=[hi[0]-lo[0]+20*h,hi[1]-lo[1]+10*h,6*h]

def domain(name,origin,size,dx):
    shape=[math.ceil(s/dx)+1 for s in size];cells=math.prod(shape)
    return {'name':name,'status':'proposed, not simulated','origin_m':origin,'requested_size_m':size,'cell_m':dx,'shape':shape,'cells':cells,'estimated_hawa_peak_MiB':cells*19*4*10/1024**2,'fits_2_million_cell_limit':cells<=2_000_000,'fits_default_1024_MiB_budget':cells*19*4*10<=1024**3}
plan={'status':'blocked by missing boundary-field import and parent-flow quality','axes':'X east, Y north, Z up; bounds below describe west-to-east flow only','source_geometry_sha256':hashlib.sha256((ROOT/'studies/love-park/exports/wind_buildings.obj').read_bytes()).hexdigest(),'source_geometry_bounds_m':[lo.tolist(),hi.tolist()],'maximum_source_building_height_m':h,
      'domains':[domain('city',outer_origin,outer_size,64),domain('neighbourhood',[-240,-240,0],[480,480,300],4),domain('whole pond',[-45,-40,0],[90,80,16],.5)],
      'outer_padding_assumption':'Initial envelope: 5H upstream/lateral/top clearance, 15H downstream, H=max retained height. Compare larger bounds. Not a validated case.',
      'geometry_extent_limit':'Existing building data cover about 1.1 km radius. Wider-domain inflow terrain, roughness and omitted urban context need review.',
      'child_domain_limit':'Child faces cut nearby buildings. The importer must transfer a consistent solid mask and avoid applying fluid inflow through walls.',
      'field_transfer':'World-coordinate velocity components on all open faces, time, density/pressure reference, validity and solid masks, source case identity and interpolation metadata. Apply incoming data and suitable outgoing-flow treatment according to local flux direction.',
      'pond_surface_model':'Rigid stationary surface for air-only study. Ground/water roughness assumptions need review. No waves or coupled water flow.',
      'proposed_sample_heights_m':[.5,1,2,4],
      'inflow_requirements':'Choose and record reference speed/height, atmospheric profile, roughness, turbulence and direction. One-way nesting does not recover fluctuations absent from the parent.',
      'comparisons_needed':['parent grid/domain/time sensitivity','boundary interpolation and net flux','child extent and grid sensitivity, including 0.25 m if supported','uniform-flow transfer and wall-boundary tests','stationary means and time-varying fields for wake/gust studies'],
      'hawa_gaps':['No external graded-volume mesh import','One fixed interior 2:1 BGK patch only; cannot touch ground','No spatial or time-varying boundary-field import','Uniform +X inlet and fixed face types only','FP32 molecular-air viscosity limit remains on large parent cells'],
      'current_pilot_disposition':'Rejected as pond-wind evidence and as a nested boundary source. Only two fluid sites lie over the pond at z=24 m. Local lattice Mach exceeds the intended low-Mach range.'}
# Review the final outer domain rounding before a future run.
for d in plan['domains']:
    d['actual_size_m']=[(n-1)*d['cell_m'] for n in d['shape']]
(OUT/'nested-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
path=PolygonPath(pond);xy=np.array([(x,y) for x in np.arange(-29,26,.5) for y in np.arange(-24,23,.5)])
xy=xy[path.contains_points(xy)]
with (OUT/'pond-probes.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['x_east_m','y_north_m','z_above_datum_m'])
    for z in plan['proposed_sample_heights_m']:
        for x,y in xy:w.writerow([x,y,z])
print('Planned domains:',[(d['name'],d['cells']) for d in plan['domains']]);print(len(xy),'probe points per height across the pond footprint.')
