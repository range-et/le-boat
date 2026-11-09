"""Read source 3D vertices directly. Preserve Z through mixed GDB geometry types."""
from osgeo import ogr
from pathlib import Path
import json,math
ogr.UseExceptions()
r=Path(__file__).resolve().parents[2]/'studies/love-park/data'
db=ogr.Open(str(r/'raw/multipatch/3DMassingMultipatch_2025_WGS84.gdb'))
cx,cy=-8836521.141661713,5410011.616137907
cos=math.cos(math.radians(43.64073));selected=[]
def faces(g):
 if g.GetGeometryName() in ['POLYGON','TRIANGLE']:
  yield [g.GetGeometryRef(i).GetPoints() for i in range(g.GetGeometryCount())]
 else:
  for i in range(g.GetGeometryCount()):yield from faces(g.GetGeometryRef(i))
for i in range(db.GetLayerCount()):
 layer=db.GetLayer(i)
 if not layer.GetName().startswith('Multipatch_'):continue
 # Layer extents provide a safe broad-phase filter. Spatial indexes are not relied on.
 ex=layer.GetExtent()
 if ex[1]<cx-640 or ex[0]>cx+640 or ex[3]<cy-640 or ex[2]>cy+640:continue
 for f in layer:
  g=f.GetGeometryRef()
  if not g:continue
  ex=g.GetEnvelope3D();x=(ex[0]+ex[1])/2;y=(ex[2]+ex[3])/2
  if math.hypot(x-cx,y-cy)*cos>430 or ex[5]<1:continue
  ps=list(faces(g))
  selected.append({'id':f'{layer.GetName()}_{f.GetFID()}','polygons':ps})
 print(layer.GetName(),len(selected),flush=True)
(r/'processed/city_meshes_3d.json').write_text(json.dumps(selected,separators=(',',':')))
print('Mesh objects',len(selected),'faces',sum(len(x['polygons']) for x in selected),flush=True)
