# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Refine close-view ground materials, daylight and camera framing in a new revision."""
import bpy,bmesh,json,math,random
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]/'studies/love-park'
if (ROOT/'source/love_park_environment_v003.blend').exists():raise SystemExit('Output revision exists. Choose a new output revision before rebuilding.')
d=json.loads((ROOT/'data/processed/environment_geometry.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'source/love_park_environment_v002.blend'))
scene=bpy.data.scenes['Love Park — render'];bpy.context.window.scene=scene
park=bpy.data.collections['03 Park — aerial traced layout']
def material(name,color,rough=.8):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;bs=n.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=rough
 noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=120;noise.inputs['Detail'].default_value=3
 bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.18;bump.inputs['Distance'].default_value=.006;l.new(noise.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],bs.inputs['Normal']);return m
paving=material('Park paving — procedural terrazzo approximation',(.54,.51,.45))
grass=material('Lawn — procedural ground cover',(.10,.17,.035))
def surface(name,g,z,mat):
 m=bpy.data.meshes.new(name);m.from_pydata([(x,y,z) for x,y in g['vertices']],[],g['faces']);m.update();o=bpy.data.objects.new(name,m);park.objects.link(o);m.materials.append(mat)
 bm=bmesh.new();bm.from_mesh(m)
 for f in bm.faces:
  if f.normal.z<0:f.normal_flip()
 bm.to_mesh(m);bm.free();return o
p=surface('Park paving — OSM boundary, aerial pond opening',d['surfaces']['park_paving'],.025,paving);p['source']='OpenStreetMap park outline with City aerial-derived pond opening';p['appearance']='Procedural paving approximation'
for i,g in enumerate(d['surfaces']['gardens']):
 o=surface('Planting bed %02d'%i,g,.045,grass);o['source']='Boundary interpreted from City 2025 orthophoto'
# Grass blades use the traced garden triangles for deterministic area-weighted sampling.
rng=random.Random(73);verts=[];faces=[]
for g in d['surfaces']['gardens']:
 for face in g['faces']:
  a,b,c=[Vector((*g['vertices'][i],.048)) for i in face];area=(b-a).cross(c-a).length/2
  for k in range(int(area*35)):
   u=rng.random();v=rng.random()
   if u+v>1:u=1-u;v=1-v
   p=a+(b-a)*u+(c-a)*v;angle=rng.random()*math.tau;width=rng.uniform(.007,.013);h=rng.uniform(.05,.14);side=Vector((math.cos(angle)*width,math.sin(angle)*width,0));start=len(verts)
   verts.extend([tuple(p-side),tuple(p+side),tuple(p+Vector((rng.uniform(-.02,.02),rng.uniform(-.02,.02),h)))]);faces.append((start,start+1,start+2))
m=bpy.data.meshes.new('Grass blade mesh');m.from_pydata(verts,[],faces);m.update();o=bpy.data.objects.new('Lawn blades — visual detail only',m);park.objects.link(o)
for name in ['Leaf 1','Leaf 2','Leaf 3']:m.materials.append(bpy.data.materials[name])
for f in m.polygons:f.material_index=rng.randrange(3)
# Thin leaves transmit some light in close views.
for m in [x for x in bpy.data.materials if x.name.startswith('Leaf ')]:
 n=m.node_tree.nodes;l=m.node_tree.links;bs=n.get('Principled BSDF');trans=n.new('ShaderNodeBsdfTranslucent');trans.inputs['Color'].default_value=m.diffuse_color;mix=n.new('ShaderNodeMixShader');mix.inputs[0].default_value=.17;l.new(bs.outputs[0],mix.inputs[1]);l.new(trans.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],n.get('Material Output').inputs['Surface'])
water=bpy.data.materials['Pond water — calm visual surface'];bs=water.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.20,.34,.25,1);bs.inputs['Transmission Weight'].default_value=.78;bs.inputs['Roughness'].default_value=.11
# A high summer sun is an illustrative lighting choice, not reconstructed weather.
for n in scene.world.node_tree.nodes:
 if n.type=='TEX_SKY':
  try:n.sun_elevation=math.radians(55);n.sun_rotation=math.radians(220)
  except Exception:pass
bpy.data.objects['Sun'].rotation_euler=(math.radians(20),math.radians(-12),math.radians(140));bpy.data.lights['Sun'].energy=3
cam=bpy.data.objects['Pond edge — towards skyline'];cam.location=(-9,-22,1.7);cam.rotation_euler=(Vector((7,10,10))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=24
scene.camera=bpy.data.objects['Park aerial — south west']
# Viewport defaults remain responsive while showing the textured scene.
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.shading.type='MATERIAL';area.spaces.active.overlay.show_overlays=False
wind=bpy.data.scenes['Love Park — wind geometry'];wind.view_settings.view_transform='Standard';wind.display.shading.show_cavity=True;wind.display.shading.cavity_type='BOTH'
# A neutral display material makes the target footprint easy to locate.
wm=material('Wind pond target display',(.08,.55,.72));wind.objects['Pond target — water footprint'].data.materials.clear();wind.objects['Pond target — water footprint'].data.materials.append(wm)
wind.objects['Pond target — water footprint'].location.z=.02
wind.camera.location=(-1300,-1500,1400);wind.camera.rotation_euler=(Vector((0,0,70))-wind.camera.location).to_track_quat('-Z','Y').to_euler();wind.camera.data.ortho_scale=2800
report=json.loads((ROOT/'scene_report.json').read_text());report['native_revision']='v003';report['render_refinements']=['Procedural paving overlays the OSM park boundary.','Planting bed surfaces and grass blades follow aerial-interpreted boundaries.','Close camera moved clear of the foreground tree.','Illustrative summer daylight, not measured site weather.'];(ROOT/'scene_report.json').write_text(json.dumps(report,indent=2))
bpy.data.texts['READ ME — sources and scene use'].clear();bpy.data.texts['READ ME — sources and scene use'].write(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'source/love_park_environment_v003.blend'))
bpy.data.libraries.write(str(ROOT/'source/love_park_wind_v003.blend'),{wind},path_remap='RELATIVE')
bpy.data.libraries.write(str(ROOT/'source/love_park_materials_v003.blend'),set(bpy.data.materials),fake_user=True,path_remap='RELATIVE')
bpy.ops.wm.usd_export(filepath=str(ROOT/'exports/love_park_render_v003.usdz'),export_materials=True,export_animation=False,generate_materialx_network=False)
bpy.context.window.scene=wind;bpy.ops.wm.usd_export(filepath=str(ROOT/'exports/love_park_wind_v003.usdz'),export_materials=True,export_animation=False);bpy.context.window.scene=scene
print('Saved refined native scenes and USD exports.',flush=True)
scene.cycles.samples=64
for camname,out in [('Park aerial — south west','park_aerial_v003.png'),('Pond edge — towards skyline','pond_edge_v003.png')]:
 scene.camera=bpy.data.objects[camname];scene.render.filepath=str(ROOT/'renders'/out);bpy.ops.render.render(write_still=True)
wind.render.filepath=str(ROOT/'renders/wind_geometry_v003.png');bpy.ops.render.render(write_still=True,scene=wind.name)
print('Refined previews complete.',flush=True)
