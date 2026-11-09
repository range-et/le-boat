# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Light and render the composed Love Park photographs with Cycles."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]/'studies/love-park'
OUT=ROOT/'source/love_park_photographic_studies_v009.blend'
if OUT.exists():raise SystemExit('Output revision exists.')
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'source/love_park_photographic_studies_v008.blend'))
try:
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='METAL';prefs.get_devices()
 for device in prefs.devices:device.use=device.type=='METAL'
 for scene in bpy.data.scenes:scene.cycles.device='GPU'
except Exception:pass
specs=json.loads((ROOT/'photographic_shots.json').read_text());specs['native_scene']=OUT.name
settings=[('01 — Across the pond',-.2,.45,120000),('02 — Park in the city',-.1,.35,90000),('03 — Red glass and water',0,.35,1200)]
for name,exp,world_strength,power in settings:
 s=bpy.data.scenes[name];s.view_settings.exposure=exp;s.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=world_strength
 col=bpy.data.collections.new(name+' — photographic fill');s.collection.children.link(col)
 light=bpy.data.lights.new(name+' soft fill','AREA');light.energy=power;light.shape='DISK';light.size=50 if power>10000 else 3;light.color=(1,.83,.68)
 obj=bpy.data.objects.new(light.name,light);col.objects.link(obj)
 if power>10000:obj.location=(-15,-35,45);target=Vector((0,0,0))
 else:obj.location=(.3,-25.2,2.3);target=Vector((-.93,-23.36,.4))
 obj.rotation_euler=(target-obj.location).to_track_quat('-Z','Y').to_euler()
 s['lighting_note']='Art-directed sun, sky and soft area fill. This is a photographic render, not a measured illumination study.'
 s.cycles.samples=256;s.cycles.adaptive_threshold=.008;s.render.resolution_percentage=100
for spec in specs['shots']:
 s=bpy.data.scenes[spec['name']];spec['exposure']=s.view_settings.exposure;spec['fill_light']=s['lighting_note']
 if spec['file']=='01_across_the_pond':
  cam=s.camera;cam.location=(1,-25.3,.85);target=Vector((2,8,5.5));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=33;cam.data.dof.aperture_fstop=4;cam.data.dof.focus_distance=34
  s.render.resolution_x=2560;s.render.resolution_y=1600;spec.update(position=list(cam.location),target=list(target),lens_mm=33,resolution=[2560,1600],fstop=4)
 s.render.filepath=str(ROOT/'renders/photographic'/f"{spec['file']}.png")
# Save the full-resolution settings before running the renders.
bpy.context.window.scene=bpy.data.scenes['01 — Across the pond']
(ROOT/'photographic_shots.json').write_text(json.dumps(specs,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
for spec in specs['shots']:
 s=bpy.data.scenes[spec['name']];print('Final photograph:',s.name,flush=True);bpy.ops.render.render(write_still=True,scene=s.name)
print('Finished photographic renders.',flush=True)
