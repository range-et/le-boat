# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Required Notice: Copyright 2026 range-et and contributors. Le Boat — https://github.com/range-et/le-boat.
"""Build editable render and wind-preparation scenes from georeferenced sources."""
import bpy, bmesh, math, random, json, sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]/'studies/love-park'
if (ROOT/'source/love_park_environment_v001.blend').exists():raise SystemExit('Output revision exists. Choose a new output revision before rebuilding.')
DATA=json.loads((ROOT/'data/processed/environment_geometry.json').read_text())
random.seed(39)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.name='Love Park — render'
scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
scene['georeference']=json.dumps(DATA['georeference'])
scene['status']='Source-based environment reconstruction. Facade materials and vegetation are approximations. No CFD results.'

def collection(name,sc=scene):
 c=bpy.data.collections.new(name);sc.collection.children.link(c);return c
CITY=collection('01 City — source 3D massing')
FAR=collection('02 Wider context — source footprint extrusions')
PARK=collection('03 Park — aerial traced layout')
TREES=collection('04 Vegetation — visual approximation')
DETAIL=collection('05 Park details — visual approximation')
LIGHTS=collection('06 Lighting and cameras')

def mesh(name,verts,faces,col,material=None):
 m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update()
 o=bpy.data.objects.new(name,m);col.objects.link(o)
 if material:o.data.materials.append(material)
 return o

def mat(name,color,rough=.5,metal=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*color,1)
 bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
 return m

def procedural_stone(name,color,scale=8,rough=.7):
 m=mat(name,color,rough);n=m.node_tree.nodes;l=m.node_tree.links;bs=n.get('Principled BSDF')
 noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=scale;noise.inputs['Detail'].default_value=4
 bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.18;bump.inputs['Distance'].default_value=.025;l.new(noise.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],bs.inputs['Normal'])
 return m
roof=procedural_stone('Roof — neutral gravel approximation',(.23,.25,.24),15)
concrete=procedural_stone('Concrete — procedural approximation',(.49,.49,.46),12)
soil=procedural_stone('Planting soil',(.07,.055,.035),22)
trunkmat=procedural_stone('Tree bark — procedural',(.12,.085,.048),18)
bronze=mat('Bronze fixtures',(.19,.13,.06),.34,.7)
steel=mat('Trellis steel — dark painted',(.12,.14,.14),.38,.5)
red=mat('Pond edge — red glass mosaic approximation',(.34,.035,.026),.24,.05)
bs=red.node_tree.nodes.get('Principled BSDF');bs.inputs['Coat Weight'].default_value=.45
n=red.node_tree.nodes;l=red.node_tree.links
brick=n.new('ShaderNodeTexBrick');brick.inputs['Scale'].default_value=45;brick.inputs['Mortar Size'].default_value=.018;brick.inputs['Brick Width'].default_value=.5;brick.inputs['Row Height'].default_value=.5
bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.4;bump.inputs['Distance'].default_value=.004;l.new(brick.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],bs.inputs['Normal'])
water=mat('Pond water — calm visual surface',(.10,.21,.16),.085)
bs=water.node_tree.nodes.get('Principled BSDF');bs.inputs['Transmission Weight'].default_value=.92;bs.inputs['IOR'].default_value=1.333
noise=water.node_tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=7;noise.inputs['Detail'].default_value=2
b=water.node_tree.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.12;b.inputs['Distance'].default_value=.009
water.node_tree.links.new(noise.outputs['Fac'],b.inputs['Height']);water.node_tree.links.new(b.outputs['Normal'],bs.inputs['Normal'])
water['note']='Procedural ripple appearance only. This does not encode simulated wind, waves or vortices.'

# Facade shaders use position in metres. They are approximate appearances, not surveyed window maps.
def facade(name,tint):
 m=mat(name,tint,.23,.45);n=m.node_tree.nodes;l=m.node_tree.links;bs=n.get('Principled BSDF');bs.inputs['Coat Weight'].default_value=.35
 geo=n.new('ShaderNodeNewGeometry');sep=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Position'],sep.inputs[0])
 def modulo(socket,spacing,width):
  mod=n.new('ShaderNodeMath');mod.operation='PINGPONG';mod.inputs[1].default_value=spacing/2;l.new(socket,mod.inputs[0])
  less=n.new('ShaderNodeMath');less.operation='LESS_THAN';less.inputs[1].default_value=width;l.new(mod.outputs[0],less.inputs[0]);return less.outputs[0]
 z=modulo(sep.outputs['Z'],3.6,.11);x=modulo(sep.outputs['X'],1.5,.035);y=modulo(sep.outputs['Y'],1.5,.035)
 # Select the horizontal facade coordinate from its normal.
 ns=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Normal'],ns.inputs[0]);ab=n.new('ShaderNodeMath');ab.operation='ABSOLUTE';l.new(ns.outputs['X'],ab.inputs[0]);mx=n.new('ShaderNodeMath');mx.operation='GREATER_THAN';mx.inputs[1].default_value=.7;l.new(ab.outputs[0],mx.inputs[0])
 mixcoord=n.new('ShaderNodeMixRGB');l.new(mx.outputs[0],mixcoord.inputs[0]);l.new(x,mixcoord.inputs[1]);l.new(y,mixcoord.inputs[2])
 lines=n.new('ShaderNodeMath');lines.operation='MAXIMUM';l.new(z,lines.inputs[0]);l.new(mixcoord.outputs[0],lines.inputs[1])
 mix=n.new('ShaderNodeMixRGB');mix.inputs[1].default_value=(*tint,1);mix.inputs[2].default_value=(.32,.34,.35,1);l.new(lines.outputs[0],mix.inputs[0]);l.new(mix.outputs[0],bs.inputs['Base Color'])
 return m
facades=[facade('Facade — blue-grey curtain wall',(.095,.15,.19)),facade('Facade — green-grey curtain wall',(.12,.20,.19)),facade('Facade — neutral glazing',(.17,.18,.19)),facade('Facade — pale residential panels',(.36,.37,.36))]

# Detailed buildings retain the actual City polygon geometry.
for i,item in enumerate(DATA['render_buildings']):
 o=mesh(item['id'],item['vertices'],item['faces'],CITY,facades[i%len(facades)])
 o.data.materials.append(roof);o['source']='City of Toronto 3D Massing Multipatch 2025';o['source_id']=item['id'];o['appearance']='Procedural facade approximation'
 for f in o.data.polygons:
  if abs(f.normal.z)>.65:f.material_index=1
 if i%10==0:print('City mesh',i,flush=True)
# Distant context uses the lower-detail footprint data.
for item in DATA['wind_blocks']:
 center=Vector(tuple(sum(v[k] for v in item['vertices'])/len(item['vertices']) for k in [0,1]))
 if center.length<430:continue
 o=mesh('Context_'+item['id'],item['vertices'],item['faces'],FAR,facades[int(item['height_m'])%len(facades)])
 o.data.materials.append(roof)
 for f in o.data.polygons:
  if abs(f.normal.z)>.65:f.material_index=1
 o['source']='City of Toronto 2025 footprint extrusion';o['height_m']=item['height_m']

# Orthophoto planes use local metre coordinates and matching UV extents.
def photo_material(name,image_name):
 m=mat(name,(.5,.5,.5),.95);tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(ROOT/'data/raw'/image_name));tex.image.pack();m.node_tree.links.new(tex.outputs['Color'],m.node_tree.nodes.get('Principled BSDF').inputs['Base Color']);return m
parkphoto=photo_material('Ground — Toronto 2025 8 cm aerial','park_ortho_2025.jpg')
contextphoto=photo_material('Ground — Toronto 2025 wider aerial','context_ortho_2025.jpg')
def photo_uv(o,half):
 uv=o.data.uv_layers.new(name='Geographic aerial UV')
 for p in o.data.polygons:
  for li in p.loop_indices:
   v=o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x+half)/(2*half),(v.y+half)/(2*half))
def surface(name,key,z,col,material):
 d=DATA['surfaces'][key];o=mesh(name,[(x,y,z) for x,y in d['vertices']],d['faces'],col,material)
 # Winding from GEOS triangles is normalized for upward-facing surfaces.
 bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
 for p in o.data.polygons:
  if p.normal.z<0:
   # Reverse through bmesh below only if needed.
   bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();break
 return o
pg=surface('Park ground — aerial traced pond opening','park_ground',0,PARK,parkphoto);photo_uv(pg,110)
# Four context rectangles leave an opening for the detailed park ground.
rects=[(-1100,-1100,1100,-110),(-1100,110,1100,1100),(-1100,-110,-110,110),(110,-110,1100,110)]
for i,(x0,y0,x1,y1) in enumerate(rects):
 o=mesh('Ground context '+str(i),[(x0,y0,-.03),(x1,y0,-.03),(x1,y1,-.03),(x0,y1,-.03)],[(0,1,2,3)],PARK,contextphoto);photo_uv(o,1100)
water_obj=surface('Pond water — target surface','water',-.015,PARK,water)
water_obj['source']='Rim traced from Toronto 2025 orthophoto';water_obj['trace_accuracy_m']='Approx. 0.5–1 m, not surveyed'
surface('Pond bed — approximate depth','pond_bed',-.4,PARK,procedural_stone('Pond bed',(.32,.33,.27),5))
surface('Catalpa island soil','island',.15,PARK,soil)

def curve(name,points,radius,material,col=DETAIL,closed=False):
 c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.resolution_u=1;c.bevel_depth=radius;c.bevel_resolution=2
 spl=c.splines.new('POLY');spl.points.add(len(points)-1)
 for p,co in zip(spl.points,points):p.co=(*co,1)
 spl.use_cyclic_u=closed;o=bpy.data.objects.new(name,c);col.objects.link(o);o.data.materials.append(material);return o
# A rectangular-section rim follows the traced pond edge.
ring=DATA['pond_rim'];vs=[];fs=[]
for i,(x,y) in enumerate(ring):
 before=Vector(ring[(i-1)%len(ring)]);after=Vector(ring[(i+1)%len(ring)]);t=(after-before).normalized();normal=Vector((-t.y,t.x))
 for offset,z in [(-.3,-.1),(.3,-.1),(.3,.42),(-.3,.42)]:vs.append((x+normal.x*offset,y+normal.y*offset,z))
for i in range(len(ring)):
 j=(i+1)%len(ring)
 for a in range(4):fs.append((4*i+a,4*j+a,4*j+(a+1)%4,4*i+(a+1)%4))
mesh('Red mosaic pond edge — traced plan, approximate section',vs,fs,PARK,red)
center=DATA['island']['center']
curve('Island edging',[(center[0]+6.7*math.cos(t*math.tau/128),center[1]+6.7*math.sin(t*math.tau/128),.17) for t in range(128)],.09,concrete,PARK,True)

# Procedural trees retain editable mesh geometry. Positions are aerial-derived or approximate infill.
leafmats=[mat('Leaf '+str(i),col,.74) for i,col in enumerate([(.065,.13,.025),(.10,.19,.035),(.16,.24,.055),(.21,.27,.075),(.08,.17,.045)])]
def cylinder(vs,fs,a,b,r1,r2,segments=8):
 a=Vector(a);b=Vector(b);axis=(b-a).normalized();u=axis.cross(Vector((0,0,1)))
 if u.length<.1:u=axis.cross(Vector((0,1,0)))
 u.normalize();v=axis.cross(u);base=len(vs)
 for c,r in [(a,r1),(b,r2)]:
  for i in range(segments):vs.append(tuple(c+r*(u*math.cos(i*math.tau/segments)+v*math.sin(i*math.tau/segments))))
 fs.append(tuple(base+i for i in reversed(range(segments))));fs.append(tuple(base+segments+i for i in range(segments)))
 for i in range(segments):fs.append((base+i,base+(i+1)%segments,base+segments+(i+1)%segments,base+segments+i))
def tree(index,x,y,mature=False):
 rng=random.Random(500+index);height=rng.uniform(7,10) if mature else rng.uniform(4,7);crown=5.6 if mature else rng.uniform(1.5,2.8)
 vs=[];fs=[];cylinder(vs,fs,(x,y,.15),(x+.25,y,height*.65),.25 if mature else .11,.07)
 clusters=[]
 for j in range(13):
  angle=rng.random()*math.tau;radius=crown*rng.uniform(.2,.75);tip=(x+math.cos(angle)*radius,y+math.sin(angle)*radius,height*rng.uniform(.65,1.0));cylinder(vs,fs,(x,y,height*.4),tip,.065,.015,6);clusters.append(tip)
 mesh('Tree trunk %02d'%index,vs,fs,TREES,trunkmat)
 lv=[];lf=[];count=7200 if mature else 2600
 for j in range(count):
  anchor=Vector(clusters[j%len(clusters)]);p=anchor+Vector((rng.gauss(0,crown*.27),rng.gauss(0,crown*.27),rng.gauss(0,height*.12)))
  normal=Vector((rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(.15,1))).normalized();u=normal.cross(Vector((0,0,1))).normalized();v=normal.cross(u)
  length=rng.uniform(.10,.23);width=length*.48;start=len(lv)
  for a,b in [(0,-length),(width,-length*.3),(width*.8,length*.55),(0,length),(-width*.8,length*.55),(-width,-length*.3)]:lv.append(tuple(p+u*a+v*b))
  lf.append(tuple(start+k for k in range(6)))
 o=mesh('Tree canopy %02d'%index,lv,lf,TREES)
 for m in leafmats:o.data.materials.append(m)
 for p in o.data.polygons:p.material_index=rng.randrange(len(leafmats));p.use_smooth=False
 o['placement']='Aerial traced tree location or approximate infill';o['geometry']='Procedural visual proxy. Excluded from baseline wind obstacles.'
positions=list(DATA['trees'])
# Add small planting proxies where the aerial canopy obscures individual stems.
for ps in DATA['gardens']:
 if len(positions)>=42:break
 for point in ps[::3]:
  if len(positions)>=42:break
  positions.append(point)
for i,(x,y) in enumerate(positions):tree(i,x,y,math.hypot(x-center[0],y-center[1])<4 or i in [4,5,6,7])

# Approximate slender trellis members occupy the east side of the pond.
# Detailed fabrication geometry and sculpture likenesses are not claimed.
for j in range(4):
 x=29+j*1.8;y=-1-j*3
 curve('Trellis arch %02d'%j,[(x+math.sin(t*math.pi)*4,y+math.cos(t*math.pi)*10,3.2*math.sin(t*math.pi)+.05) for t in [k/24 for k in range(25)]],.045,steel)
for j in range(5):
 y=-7+j*3
 curve('Trellis crossing %02d'%j,[(27+k*.35,y+math.sin(k/24*math.pi)*1.5,3.2) for k in range(25)],.035,steel)
# A few neutral seats provide scale without adding unsourced product details.
for i,(x,y) in enumerate([(-32,12),(-24,28),(12,30),(35,-15)]):
 vs=[];fs=[];cylinder(vs,fs,(x,y,0),(x,y,.47),.38,.38,20);mesh('Seat proxy %02d'%i,vs,fs,DETAIL,concrete)

# Physically based daylight and reusable cameras.
world=bpy.data.worlds.new('Daylight');world.use_nodes=True;scene.world=world
n=world.node_tree.nodes;l=world.node_tree.links;sky=n.new('ShaderNodeTexSky')
try:sky.sky_type='NISHITA';sky.sun_elevation=math.radians(37);sky.sun_rotation=math.radians(220)
except Exception:pass
l.new(sky.outputs['Color'],n.get('Background').inputs['Color']);n.get('Background').inputs['Strength'].default_value=.35
sun=bpy.data.lights.new('Sun','SUN');sun.energy=2.6;sun.angle=math.radians(1.5);o=bpy.data.objects.new('Sun',sun);LIGHTS.objects.link(o);o.rotation_euler=(math.radians(32),math.radians(-25),math.radians(-30))
def camera(name,pos,target,lens=35,ortho=None,sc=scene,col=LIGHTS):
 d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);col.objects.link(o);o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;d.clip_end=10000
 if ortho:d.type='ORTHO';d.ortho_scale=ortho
 return o
cameras=[camera('Park aerial — south west',(-95,-120,105),(0,4,10),43),camera('Pond edge — towards skyline',(-24,-25,1.8),(5,8,10),22),camera('Context — wider city',(-510,-620,470),(0,30,35),43),camera('Park plan',(0,0,260),(0,0,0),35,190)]
scene.camera=cameras[0];scene.render.engine='CYCLES';scene.cycles.samples=48;scene.cycles.use_denoising=True
scene.render.resolution_x=1600;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX';scene.render.image_settings.file_format='PNG'
try:
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='METAL';prefs.get_devices()
 for device in prefs.devices:device.use=device.type=='METAL'
 if any(d.use for d in prefs.devices):scene.cycles.device='GPU'
except Exception as e:print('Cycles uses CPU:',e,flush=True)

# Independent lower-poly wind geometry shares the same origin and units.
wind=bpy.data.scenes.new('Love Park — wind geometry');wind.unit_settings.system='METRIC';wind.unit_settings.scale_length=1;wind.world=world
wind['georeference']=json.dumps(DATA['georeference']);wind['status']='Geometry preparation only. Flat ground. No wind simulation, waves, or predicted vortices.'
OBSTACLES=collection('WIND — source building blocks',wind);TARGETS=collection('TARGET — pond surface and sampling heights',wind);GROUND=collection('GROUND — flat datum',wind);GUIDES=collection('GUIDES — cameras and extent',wind)
windmat=mat('Wind obstacle display',(.43,.47,.51),.8)
wind_objects=[];topology=[]
for item in DATA['wind_blocks']:
 o=mesh(item['id'],item['vertices'],item['faces'],OBSTACLES,windmat);o['height_m']=item['height_m'];o['source']='Toronto 2025 massing';o['source_properties']=json.dumps(item['properties'])
 bm=bmesh.new();bm.from_mesh(o.data);boundary=sum(e.is_boundary for e in bm.edges);nonman=sum(not e.is_manifold for e in bm.edges);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
 topology.append({'object':o.name,'boundary_edges':boundary,'nonmanifold_edges':nonman,'vertices':len(o.data.vertices),'faces':len(o.data.polygons)})
 wind_objects.append(o)
surf=surface('Pond target — water footprint','water',0,TARGETS,water)
surf['use']='Sampling/region marker. Exclude from solid obstacle export.'
for height in [.1,.5,1,1.5]:
 o=bpy.data.objects.new(f'Air sample height {height:.1f} m',None);TARGETS.objects.link(o);o.location=(0,0,height);o['height_above_water_m']=height;o.empty_display_type='PLAIN_AXES';o.empty_display_size=2
plane=mesh('Ground datum — planar approximation',[(-1200,-1200,0),(1200,-1200,0),(1200,1200,0),(-1200,1200,0)],[(0,1,2,3)],GROUND,concrete)
wind.camera=camera('Wind context plan',(0,0,2200),(0,0,0),35,2500,wind,GUIDES)
wind.render.engine='BLENDER_WORKBENCH';wind.display.shading.light='STUDIO';wind.display.shading.color_type='MATERIAL';wind.display.shading.show_shadows=True;wind.render.resolution_x=1400;wind.render.resolution_y=1400;wind.render.resolution_percentage=100

# Export text OBJ without cameras, vegetation or target markers in the obstacle file.
exports=ROOT/'exports';exports.mkdir(exist_ok=True)
def obj_export(path,objects):
 with path.open('w') as f:
  f.write('# Units: metres. X east, Y north, Z up. See scene report and source notices.\n');offset=1
  for o in objects:
   f.write('o '+o.name.replace(' ','_')+'\n')
   for v in o.data.vertices:
    p=o.matrix_world@v.co;f.write(f'v {p.x:.6f} {p.y:.6f} {p.z:.6f}\n')
   for p in o.data.polygons:
    # Fan only convex side quads and constrained roof triangles.
    vs=list(p.vertices)
    for i in range(1,len(vs)-1):f.write('f '+' '.join(str(offset+j) for j in [vs[0],vs[i],vs[i+1]])+'\n')
   offset+=len(o.data.vertices)
obj_export(exports/'wind_buildings.obj',wind_objects)
obj_export(exports/'pond_target.obj',[surf]);obj_export(exports/'ground_datum.obj',[plane])
report={'georeference':DATA['georeference'],'detailed_buildings':len(DATA['render_buildings']),'wind_objects':len(wind_objects),'wind_vertices':sum(x['vertices'] for x in topology),'wind_faces':sum(x['faces'] for x in topology),'wind_open_objects':[x for x in topology if x['nonmanifold_edges']],'topology':topology,'notes':['City source elevations are relative to model ground. Ground is flat, not surveyed terrain.','Wind blocks use MAX_HEIGHT, with AVG_HEIGHT where MAX_HEIGHT is zero.','Individual blocks are checked for closed topology. Adjacent/overlapping blocks are not boolean-unioned.','430 m detailed context and 1100 m wider radius. A direction-specific CFD domain and upstream context check remain necessary.','Tree drag, atmospheric boundary layers, terrain and wind/water coupling remain unmodelled.','Render facades, plants, trellis, seats, bed depth and ripple appearance include approximations.','No wind or wave simulation was run.']}
(ROOT/'scene_report.json').write_text(json.dumps(report,indent=2))
text=bpy.data.texts.new('READ ME — sources and scene use');text.write(json.dumps(report,indent=2))
# Archive native shader graphs separately from the geometry scene.
shader_path=ROOT/'source/love_park_materials_v001.blend'
bpy.data.libraries.write(str(shader_path),set(bpy.data.materials),fake_user=True,path_remap='RELATIVE')
# Make opening the file useful in the regular Blender workspace.
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.shading.type='MATERIAL'
bpy.context.window.scene=scene
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'source/love_park_environment_v001.blend'))
bpy.data.libraries.write(str(ROOT/'source/love_park_wind_v001.blend'),{wind},path_remap='RELATIVE')
# Export the render scene through Blender's USD exporter for CAD-GIT ingestion.
bpy.ops.wm.usd_export(filepath=str(exports/'love_park_render_v001.usdz'),export_materials=True,export_uvmaps=True,generate_materialx_network=False,export_animation=False)
bpy.context.window.scene=wind
bpy.ops.wm.usd_export(filepath=str(exports/'love_park_wind_v001.usdz'),export_materials=True,export_animation=False)
bpy.context.window.scene=scene
print('Scene files and exports saved.',flush=True)
# Reference renders are saved after the editable scene and source captures.
for i in [0,1,2]:
 scene.camera=cameras[i];scene.render.filepath=str(ROOT/'renders'/['park_aerial_v001.png','pond_edge_v001.png','city_context_v001.png'][i]);print('Render',scene.render.filepath,flush=True);bpy.ops.render.render(write_still=True)
wind.render.filepath=str(ROOT/'renders/wind_geometry_v001.png');bpy.ops.render.render(write_still=True,scene=wind.name)
print('Finished Love Park scenes.',flush=True)
