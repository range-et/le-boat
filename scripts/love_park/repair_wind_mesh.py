# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Update the one point-touching footprint in a new native scene revision."""
import bpy,bmesh,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]/'studies/love-park'
if (ROOT/'source/love_park_environment_v002.blend').exists():raise SystemExit('Output revision exists. Choose a new output revision before rebuilding.')
d=json.loads((ROOT/'data/processed/environment_geometry.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'source/love_park_environment_v001.blend'))
wind=bpy.data.scenes['Love Park — wind geometry']
for block in d['wind_blocks']:
 if not block.get('cleanup'):continue
 o=wind.objects[block['id']];old=o.data;m=bpy.data.meshes.new(o.name+' repaired');m.from_pydata(block['vertices'],[],block['faces']);m.update()
 for mat in old.materials:m.materials.append(mat)
 o.data=m;o['geometry_cleanup']=json.dumps(block['cleanup'])
 print('Repaired',o.name,block['cleanup'],flush=True)
report=json.loads((ROOT/'scene_report.json').read_text());topology=[]
for o in wind.objects:
 if o.type!='MESH' or not o.name.startswith('building_'):continue
 bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data)
 topology.append({'object':o.name,'boundary_edges':sum(e.is_boundary for e in bm.edges),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'vertices':len(o.data.vertices),'faces':len(o.data.polygons)});bm.free()
report['topology']=topology;report['wind_open_objects']=[x for x in topology if x['nonmanifold_edges']]
report['wind_vertices']=sum(x['vertices'] for x in topology);report['wind_faces']=sum(x['faces'] for x in topology)
report['geometry_repairs']=[{'object':b['id'],**b['cleanup']} for b in d['wind_blocks'] if b.get('cleanup')]
assert not report['wind_open_objects'],report['wind_open_objects']
(ROOT/'scene_report.json').write_text(json.dumps(report,indent=2))
bpy.data.texts['READ ME — sources and scene use'].clear();bpy.data.texts['READ ME — sources and scene use'].write(json.dumps(report,indent=2))
with (ROOT/'exports/wind_buildings.obj').open('w') as f:
 f.write('# Metres. X east, Y north, Z up. Individual closed blocks.\n');offset=1
 for o in wind.objects:
  if o.type!='MESH' or not o.name.startswith('building_'):continue
  f.write('o '+o.name+'\n')
  for v in o.data.vertices:f.write(f'v {v.co.x:.6f} {v.co.y:.6f} {v.co.z:.6f}\n')
  for p in o.data.polygons:
   vs=list(p.vertices)
   for i in range(1,len(vs)-1):f.write('f '+' '.join(str(offset+j) for j in [vs[0],vs[i],vs[i+1]])+'\n')
  offset+=len(o.data.vertices)
bpy.context.window.scene=bpy.data.scenes['Love Park — render']
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'source/love_park_environment_v002.blend'))
bpy.data.libraries.write(str(ROOT/'source/love_park_wind_v002.blend'),{wind},path_remap='RELATIVE')
bpy.context.window.scene=wind
bpy.ops.wm.usd_export(filepath=str(ROOT/'exports/love_park_wind_v002.usdz'),export_materials=True,export_animation=False)
print('All',len(topology),'wind blocks have closed manifold edge topology.',flush=True)
