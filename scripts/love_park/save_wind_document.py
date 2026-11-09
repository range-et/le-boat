# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Save the isolated wind scene as a regular Blender document with workspace state."""
import bpy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]/'studies/love-park'
output=ROOT/'source/love_park_wind_v005.blend'
if output.exists():raise SystemExit('Output revision exists. Choose a new revision.')
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'source/love_park_wind_v004.blend'))
wind=bpy.data.scenes['Love Park — wind geometry'];bpy.context.window.scene=wind
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.shading.type='SOLID';area.spaces.active.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(output))
print('Reopening regular wind document.',flush=True)
bpy.ops.wm.open_mainfile(filepath=str(output))
assert len(bpy.data.scenes)==1 and len(bpy.context.scene.objects)>1100
print('Wind document verified:',bpy.context.scene.name,len(bpy.context.scene.objects),flush=True)
