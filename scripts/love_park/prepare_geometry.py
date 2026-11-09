# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Prepare local-metre geometry from Toronto massing and OSM sources."""
from pathlib import Path
import json, math, hashlib
from pyproj import Transformer, CRS
from shapely.geometry import Polygon, Point, shape, mapping, box
from shapely.ops import transform
import shapefile
from shapely import constrained_delaunay_triangles
from shapely.geometry.polygon import orient
ROOT=Path(__file__).resolve().parents[2]/'studies/love-park'
RAW=ROOT/'data/raw';OUT=ROOT/'data/processed'
LON,LAT=-79.37982,43.64073
LOCAL=CRS.from_proj4(f'+proj=aeqd +lat_0={LAT} +lon_0={LON} +datum=WGS84 +units=m')
merc=Transformer.from_crs(3857,LOCAL,always_xy=True)
geo=Transformer.from_crs(4326,LOCAL,always_xy=True)
invmerc=Transformer.from_crs(LOCAL,3857,always_xy=True)
CX,CY=Transformer.from_crs(4326,3857,always_xy=True).transform(LON,LAT)
RADIUS=1100

def coordinate_list(c):
 if c and isinstance(c[0],(int,float)):yield c
 else:
  for x in c:yield from coordinate_list(x)

def polylist(g):
 if g['type']=='Polygon':return [g['coordinates']]
 if g['type']=='MultiPolygon':return g['coordinates']
 return []

buildings=[];seen=set();skipped=[]
for feature in json.loads((OUT/'city_meshes_3d.json').read_text()):
 verts=[];faces=[];lookup={}
 for polygon in feature['polygons']:
  if len(polygon)>1:skipped.append({'source':feature['id'],'reason':'face has interior rings','rings':len(polygon)})
  ring=polygon[0]
  if ring and ring[0]==ring[-1]:ring=ring[:-1]
  face=[]
  for v in ring:
   px,py=merc.transform(v[0],v[1]);z=v[2]
   key=(round(px,5),round(py,5),round(z,5))
   if key not in lookup:lookup[key]=len(verts);verts.append(key)
   face.append(lookup[key])
  face=list(dict.fromkeys(face))
  if len(face)>=3:faces.append(face)
 if not verts or not faces:continue
 signature=hashlib.sha256(json.dumps(sorted(verts)).encode()).hexdigest()
 if signature in seen:continue
 seen.add(signature);x=sum(v[0] for v in verts)/len(verts);y=sum(v[1] for v in verts)/len(verts)
 zs=[v[2] for v in verts]
 buildings.append({'id':feature['id'],'vertices':verts,'faces':faces,'center':[x,y], 'z_min':min(zs),'z_max':max(zs),'source':'Toronto 2025 multipatch','radius_m':math.hypot(x,y)})
print('City meshes:',len(buildings),flush=True)
# Individual simple extrusions retain the source footprint and recorded height.
reader=shapefile.Reader(str(next((RAW/'massing').glob('*.shp'))))
blocks=[]
for sr in reader.iterShapeRecords(bbox=[CX-1550,CY-1550,CX+1550,CY+1550]):
 props=sr.record.as_dict();g=sr.shape.__geo_interface__
 try:p=transform(merc.transform,shape(g)).buffer(0)
 except Exception:continue
 if p.is_empty or p.centroid.distance(Polygon([(0,0),(.001,0),(0,.001)]).centroid)>RADIUS:continue
 height=float(props['MAX_HEIGHT'] or props['AVG_HEIGHT'] or 0)
 if height<1:continue
 simple=p.simplify(.25,preserve_topology=True)
 for j,poly in enumerate(simple.geoms if simple.geom_type=='MultiPolygon' else [simple]):
  if poly.area<1:continue
  cleanup=None
  if any(hole.distance(poly.exterior)<.0001 for hole in poly.interiors):
   old_area=poly.area
   poly=poly.buffer(-.01,join_style=2).buffer(.01,join_style=2)
   cleanup={'method':'10 mm erosion/dilation to separate a point-touching courtyard','area_change_m2':poly.area-old_area}
  poly=orient(poly,sign=1.0)
  verts=[];faces=[];lookup={}
  def vertex(x,y,z):
   key=(round(x,5),round(y,5),round(z,5))
   if key not in lookup:lookup[key]=len(verts);verts.append(key)
   return lookup[key]
  for tri in constrained_delaunay_triangles(poly).geoms:
   xy=list(tri.exterior.coords)[:3]
   # Ensure positive top normals.
   if (xy[1][0]-xy[0][0])*(xy[2][1]-xy[0][1])-(xy[1][1]-xy[0][1])*(xy[2][0]-xy[0][0])<0:xy.reverse()
   faces.append([vertex(x,y,height) for x,y in xy])
   faces.append([vertex(x,y,0) for x,y in reversed(xy)])
  for boundary in [poly.exterior,*poly.interiors]:
   pts=list(boundary.coords)
   for v,w in zip(pts,pts[1:]):faces.append([vertex(*v[:2],0),vertex(*w[:2],0),vertex(*w[:2],height),vertex(*v[:2],height)])
  blocks.append({'id':f'building_{sr.record.oid}_{j}','ring':[list(v[:2]) for v in poly.exterior.coords][:-1], 'holes':[[list(v[:2]) for v in hole.coords][:-1] for hole in poly.interiors], 'height_m':height,'properties':props,'cleanup':cleanup,'vertices':verts,'faces':faces})

print('Wind massing blocks:',len(blocks),flush=True)
osm=json.loads((RAW/'osm_park.json').read_text());park=None;roads=[];trees=[];osm_buildings=[]
for e in osm['elements']:
 tags=e.get('tags',{})
 if tags.get('name')=='Love Park':park=[geo.transform(p['lon'],p['lat']) for p in e['geometry']]
 if tags.get('highway') and e.get('geometry'):roads.append({'id':e['id'],'tags':tags,'points':[geo.transform(p['lon'],p['lat']) for p in e['geometry']]})
 if tags.get('natural')=='tree':trees.append(geo.transform(e['lon'],e['lat']))
 if tags.get('building') and e.get('geometry'):osm_buildings.append({'id':e['id'],'tags':tags,'ring':[geo.transform(p['lon'],p['lat']) for p in e['geometry']]})
# Pond rim traced from the City's 2025 orthophoto at 1600px inspection size.
# This is an image-derived trace, not survey geometry. Typical trace tolerance ~0.5–1 m.
trace=[(786,691),(734,663),(690,642),(650,640),(617,656),(599,687),(593,725),(597,765),(612,807),(637,845),(672,882),(709,914),(744,943),(776,964),(797,970),(825,958),(856,935),(889,900),(924,857),(952,812),(972,768),(982,720),(979,688),(962,660),(936,647),(910,642),(886,645),(861,655),(837,671),(811,688)]
meta=json.loads((RAW/'park_ortho_2025.json').read_text());bb=meta['bbox_3857']
def pix(p):return merc.transform(bb[0]+p[0]/1600*(bb[2]-bb[0]),bb[3]-p[1]/1600*(bb[3]-bb[1]))
pond=[pix(p) for p in trace];island=pix((699,795))
# Garden boundaries and tree locations use the same orthophoto as a reference.
gardens=[[(432,689),(499,698),(515,766),(484,812),(468,810)],[(546,811),(574,818),(613,895),(645,965),(713,1026),(676,1115),(643,1120),(582,1062),(552,954),(526,900)],[(790,1000),(821,970),(873,958),(938,966),(938,1022),(885,1087),(842,1117),(785,1125)],[(1023,953),(1121,970),(1160,982),(1148,1009),(1111,1035),(1021,1068)],[(751,614),(774,571),(841,570),(898,596),(883,623),(815,634)],[(815,487),(874,465),(894,481),(911,545),(904,569),(848,555),(792,549)],[(426,632),(459,612),(678,536),(698,550),(662,585),(523,634),(451,658)],[(1052,785),(1091,808),(1109,907),(1093,927),(1061,920),(1034,878)]]
tree_pixels=[(457,728),(475,757),(555,865),(575,918),(608,988),(636,1055),(681,1012),(756,1048),(813,1039),(880,995),(902,1007),(1086,866),(1065,810),(855,604),(851,519),(882,551),(784,560),(709,583),(650,601),(590,618),(532,640),(479,650),(703,797),(702,814),(968,1008),(1108,1010)]
def smooth_closed(points,steps=6):
 out=[];n=len(points)
 for i in range(n):
  p0,p1,p2,p3=[points[j%n] for j in (i-1,i,i+1,i+2)]
  for k in range(steps):
   t=k/steps;t2=t*t;t3=t2*t
   out.append([.5*(2*p1[d]+(-p0[d]+p2[d])*t+(2*p0[d]-5*p1[d]+4*p2[d]-p3[d])*t2+(-p0[d]+3*p1[d]-3*p2[d]+p3[d])*t3) for d in [0,1]])
 return out
pond=smooth_closed(pond)
island_poly=Point(island).buffer(6.7,quad_segs=32)
pond_poly=Polygon(pond)
def surface(poly):
 vs=[];fs=[];ids={}
 for tri in constrained_delaunay_triangles(poly).geoms:
  f=[]
  for x,y in list(tri.exterior.coords)[:3]:
   key=(round(x,5),round(y,5))
   if key not in ids:ids[key]=len(vs);vs.append(key)
   f.append(ids[key])
  fs.append(f)
 return {'vertices':vs,'faces':fs}
ground=box(-110,-110,110,110).difference(pond_poly)
surfaces={'park_ground':surface(ground),'water':surface(pond_poly.difference(island_poly)),'pond_bed':surface(pond_poly),'island':surface(island_poly)}
surfaces['park_paving']=surface(Polygon(park).buffer(0).difference(pond_poly))
surfaces['gardens']=[surface(Polygon([pix(p) for p in ps]).buffer(0)) for ps in gardens]

result={'georeference':{'origin_lonlat':[LON,LAT],'crs':LOCAL.to_string(),'axes':'X east, Y north, Z up','units':'m','ground_datum':'flat local ground at Z=0; no surveyed terrain elevations','context_radius_m':RADIUS},'surfaces':surfaces,'render_buildings':buildings,'wind_blocks':blocks,'park':park,'pond_rim':pond,'island':{'center':island,'radius_m':6.7},'gardens':[[pix(p) for p in ps] for ps in gardens],'trees':[pix(p) for p in tree_pixels],'roads':roads,'osm_buildings':osm_buildings,'source_face_warnings':skipped}
(OUT/'environment_geometry.json').write_text(json.dumps(result,separators=(',',':')))
(OUT/'preparation_report.json').write_text(json.dumps({'render_objects':len(buildings),'render_vertices':sum(len(x['vertices']) for x in buildings),'render_faces':sum(len(x['faces']) for x in buildings),'wind_blocks':len(blocks),'pond_area_m2':Polygon(pond).area,'pond_bounds_m':Polygon(pond).bounds,'warnings':skipped,'georeference':result['georeference']},indent=2))
print('Prepared geometry',json.dumps({'pond_area_m2':Polygon(pond).area,'wind_blocks':len(blocks),'render_meshes':len(buildings)}),flush=True)
