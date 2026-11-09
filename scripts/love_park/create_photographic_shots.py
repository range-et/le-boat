# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Required Notice: Copyright 2026 range-et and contributors. Le Boat — https://github.com/range-et/le-boat.
"""Create composed Cycles photographs of the Love Park scene."""
import bpy,math,json,random,os
from mathutils import Vector
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]/'studies/love-park'
OUT=ROOT/'source/love_park_photographic_studies_v008.blend'
if OUT.exists():raise SystemExit('Revision exists. Choose a new output revision.')
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'source/love_park_environment_v004.blend'))
base=bpy.data.scenes['Love Park — render'];bpy.context.window.scene=base
ring=json.loads((ROOT/'data/processed/environment_geometry.json').read_text())['pond_rim']
# Model a short section of mosaic at the south edge for close photographic views.
# Tile dimensions and colour variation are authored visual approximations.
patch=bpy.data.collections.new('PHOTO — detailed mosaic edge');base.collection.children.link(patch)
rng=random.Random(521);mats=[]
for i in range(12):
 m=bpy.data.materials.new('Mosaic glass shade %02d'%i);m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF');red=rng.uniform(.22,.46);bs.inputs['Base Color'].default_value=(red,rng.uniform(.012,.035),rng.uniform(.008,.022),1);bs.inputs['Roughness'].default_value=rng.uniform(.14,.29);bs.inputs['IOR'].default_value=1.5;bs.inputs['Coat Weight'].default_value=.65;bs.inputs['Transmission Weight'].default_value=.035
 bevel=m.node_tree.nodes.new('ShaderNodeBevel');bevel.inputs['Radius'].default_value=.0008;bevel.samples=3;m.node_tree.links.new(bevel.outputs['Normal'],bs.inputs['Normal']);mats.append(m)
# A 3 m tangent patch sits over the existing traced rim. Only this close section receives individual tiles.
i=min(range(len(ring)),key=lambda j:ring[j][1]);center=Vector((*ring[i],0));t=(Vector((*ring[(i+1)%len(ring)],0))-Vector((*ring[(i-1)%len(ring)],0))).normalized();inside=Vector((-t.y,t.x,0));outside=-inside
verts=[];faces=[];mi=[]
def box(center,axes,dimensions,material):
 start=len(verts);a,b,c=[axes[j]*dimensions[j]/2 for j in range(3)]
 for x,y,z in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:verts.append(tuple(center+x*a+y*b+z*c))
 for face in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:faces.append(tuple(start+j for j in face));mi.append(material)
up=Vector((0,0,1));pitch=.026
for column in range(116):
 along=(column-58)*pitch
 for row in range(20):
  c=center+t*along+outside*.303+up*(-.07+row*pitch)
  box(c,(t,outside,up),(.0235,.008,.0235),rng.randrange(12))
 for row in range(23):
  c=center+t*along+inside*((row-11)*pitch)+up*.425
  box(c,(t,inside,up),(.0235,.0235,.008),rng.randrange(12))
mesh=bpy.data.meshes.new('Individual glass mosaic tiles');mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new('South edge — individual glass tiles',mesh);patch.objects.link(o)
for m in mats:mesh.materials.append(m)
for f,k in zip(mesh.polygons,mi):f.material_index=k
# Base geometry remains shared between the photo scenes. Lighting and cameras are independent.
bpy.data.objects['Sun'].hide_render=True
study_specs=[
 {'name':'01 — Across the pond','file':'01_across_the_pond','position':[2,-29,1.1],'target':[3,6,16],'lens_mm':28,'resolution':[1800,2250],'elevation_deg':16,'azimuth_deg':-45,'exposure':-1.05,'fstop':8,'focus_m':34,'purpose':'Low water-level portrait. Pond reflections lead towards the surrounding towers.'},
 {'name':'02 — Park in the city','file':'02_park_in_the_city','position':[-86,-112,108],'target':[-1,3,13],'lens_mm':48,'resolution':[2560,1707],'elevation_deg':28,'azimuth_deg':-60,'exposure':-1.35,'fstop':11,'focus_m':150,'purpose':'Elevated editorial view. The pond sits within the surrounding building massing.'},
 {'name':'03 — Red glass and water','file':'03_red_glass_and_water','position':list(center+outside*1.75+t*.8+up*.80),'target':list(center+up*.405),'lens_mm':70,'resolution':[2560,1707],'elevation_deg':18,'azimuth_deg':-80,'exposure':-1.1,'fstop':2.8,'focus_m':None,'purpose':'Close study of the modeled mosaic edge, with the pond and buildings out of focus.'},
]
for spec in study_specs:
 s=bpy.data.scenes.new(spec['name']);s.use_fake_user=True;s.world=base.world.copy()
 for shared_collection in base.collection.children:s.collection.children.link(shared_collection)
 s.unit_settings.system='METRIC';s.unit_settings.scale_length=1;s.cycles.device=base.cycles.device
 s['shot_notes']=json.dumps(spec);s['lighting']='Illustrative photographic lighting. No measured weather or date claim.'
 col=bpy.data.collections.new(spec['name']+' — camera and light');s.collection.children.link(col)
 sky=next(n for n in s.world.node_tree.nodes if n.type=='TEX_SKY')
 sky.sun_elevation=math.radians(spec['elevation_deg']);sky.sun_rotation=math.radians(225)
 try:sky.sun_disc=False
 except Exception:pass
 s.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.22
 light=bpy.data.lights.new(spec['name']+' sun','SUN');light.energy=3;light.angle=math.radians(.8)
 sun=bpy.data.objects.new(light.name,light);col.objects.link(sun);sun.rotation_euler=(math.radians(90-spec['elevation_deg']),0,math.radians(spec['azimuth_deg']))
 camdata=bpy.data.cameras.new(spec['name']);cam=bpy.data.objects.new(spec['name']+' camera',camdata);col.objects.link(cam);cam.location=spec['position'];target=Vector(spec['target']);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();camdata.lens=spec['lens_mm'];camdata.clip_start=.02;camdata.clip_end=10000;camdata.dof.use_dof=True;camdata.dof.aperture_fstop=spec['fstop'];camdata.dof.aperture_blades=7;camdata.dof.focus_distance=spec['focus_m'] or (target-cam.location).length;s.camera=cam
 s.render.engine='CYCLES';s.cycles.samples=256;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.008;s.cycles.use_denoising=True;s.cycles.max_bounces=12;s.cycles.transmission_bounces=8;s.cycles.glossy_bounces=6
 s.render.resolution_x,s.render.resolution_y=spec['resolution'];s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='16'
 s.view_settings.view_transform='AgX';s.view_settings.exposure=spec['exposure']
 try:s.view_settings.look='AgX - Medium High Contrast'
 except Exception:pass
 s.render.film_transparent=False;s.render.filepath=str(ROOT/'renders/photographic'/f"{spec['file']}.png")
# Save the full setup before rendering.
bpy.context.window.scene=bpy.data.scenes[study_specs[0]['name']]
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.overlay.show_overlays=False
(ROOT/'renders/photographic/previews').mkdir(parents=True,exist_ok=True)
(ROOT/'photographic_shots.json').write_text(json.dumps({'blender':bpy.app.version_string,'engine':'Cycles','native_scene':OUT.name,'shots':study_specs,'geometry_note':'City massing and aerial-derived layout. Authored materials, vegetation and mosaic detail remain approximations.'},indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
for spec in ([] if os.environ.get('LEBOAT_SKIP_PREVIEWS') else study_specs):
 s=bpy.data.scenes[spec['name']];s.cycles.samples=48;s.render.resolution_percentage=35;s.render.filepath=str(ROOT/'renders/photographic/previews'/f"{spec['file']}.png");print('Preview',s.name,flush=True);bpy.ops.render.render(write_still=True,scene=s.name)
print('Photo previews ready.',flush=True)
