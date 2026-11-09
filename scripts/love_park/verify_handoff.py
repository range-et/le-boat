# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Verify captured geometry and assets and write a compact handoff manifest."""
from pathlib import Path
import subprocess,json,hashlib
ROOT=Path(__file__).resolve().parents[2]/'studies/love-park'
BIN='/Users/r2d2/Desktop/git-cad/.venv/bin/cad-git'
def run(*args):return json.loads(subprocess.run([BIN,'-p',str(ROOT),*args],check=True,capture_output=True,text=True).stdout)
render=json.loads((ROOT/'render_final_capture_v004.json').read_text())
wind=json.loads((ROOT/'wind_final_capture.json').read_text())
assets=json.loads((ROOT/'asset_registration.json').read_text());materials=json.loads((ROOT/'material_registration.json').read_text())
checks=[]
for capture in [render,wind]:
 result=run('verify',capture['id']);assert result['ok'];checks.append(result)
for asset in [*assets.values(),*materials.values()]:
 result=run('library','verify',asset['id']);assert result['ok'];checks.append(result)
report=json.loads((ROOT/'scene_report.json').read_text());assert not report['wind_open_objects']
files={}
for path in [ROOT/'source/love_park_environment_v004.blend',ROOT/'source/love_park_wind_v005.blend',ROOT/'exports/wind_buildings.obj',ROOT/'exports/pond_target.obj']:
 files[str(path.relative_to(ROOT))]={'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
manifest={'project_root':str(ROOT),'cadgit_executable':BIN,'source_app':'Blender 5.2.3 LTS','render_snapshot':render['id'],'render_branch':'render','wind_snapshot':wind['id'],'wind_branch':'wind','main_selected':False,'live_save_hooks':False,'assets':{k:{'asset_id':v['asset_id'],'revision_id':v['id']} for k,v in assets.items()},'materials':{k:{'asset_id':v['asset_id'],'revision_id':v['id']} for k,v in materials.items()},'unknown_physical_properties':'No engineering material properties were supplied. Appearance assets do not establish CFD material suitability.','files':files,'checks':checks,'wind_geometry':{'objects':report['wind_objects'],'vertices':report['wind_vertices'],'faces':report['wind_faces'],'open_objects':len(report['wind_open_objects'])},'sources':'See SOURCES.md for source URLs, dates, licenses and approximation notes.'}
(ROOT/'handoff.json').write_text(json.dumps(manifest,indent=2));print(json.dumps({k:manifest[k] for k in ['render_snapshot','wind_snapshot','wind_geometry']},indent=2));print('Verified geometry snapshots and',len(assets)+len(materials),'asset/material revisions.')
