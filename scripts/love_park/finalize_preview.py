# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Set photographic exposure and save final native views for the first study."""
import bpy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]/'studies/love-park'
if (ROOT/'source/love_park_environment_v004.blend').exists():raise SystemExit('Output revision exists. Choose a new output revision before rebuilding.')
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'source/love_park_environment_v003.blend'))
s=bpy.data.scenes['Love Park — render'];w=bpy.data.scenes['Love Park — wind geometry'];bpy.context.window.scene=s
s.view_settings.exposure=-1.8
try:s.view_settings.look='AgX - Medium High Contrast'
except Exception:pass
s.camera=bpy.data.objects['Park aerial — south west'];s.cycles.samples=64
s.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.25
report=json.loads((ROOT/'scene_report.json').read_text());report['native_revision']='v004';report['render_refinements'].append('Exposure reduced after inspecting the daylight preview.');(ROOT/'scene_report.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'source/love_park_environment_v004.blend'))
bpy.data.libraries.write(str(ROOT/'source/love_park_wind_v004.blend'),{w},path_remap='RELATIVE')
bpy.ops.wm.usd_export(filepath=str(ROOT/'exports/love_park_render_v004.usdz'),export_materials=True,export_animation=False,generate_materialx_network=False)
for cam,out in [('Park aerial — south west','park_aerial_v004.png'),('Pond edge — towards skyline','pond_edge_v004.png')]:
 s.camera=bpy.data.objects[cam];s.render.filepath=str(ROOT/'renders'/out);bpy.ops.render.render(write_still=True)
print('Exposure-checked previews saved.',flush=True)
