# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Register the scene's source images, shader library and notes in CAD-GIT."""
import subprocess,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]/'studies/love-park'
BIN='/Users/r2d2/Desktop/git-cad/.venv/bin/cad-git'
OUT=ROOT/'asset_registration.json'
if OUT.exists():raise SystemExit('Asset registration exists. Reuse its IDs or create explicit revisions.')
def call(*args):
 p=subprocess.run([BIN,'-p',str(ROOT),*args],capture_output=True,text=True,check=True)
 return json.loads(p.stdout)
assets={}
for label,file,kind,url,provider,license_name in [
 ('park_aerial','data/raw/park_ortho_2025.jpg','image','https://gis.toronto.ca/arcgis/rest/services/basemap/cot_ortho_2025_color_8cm/MapServer','City of Toronto','Open Government Licence – Toronto'),
 ('context_aerial','data/raw/context_ortho_2025.jpg','image','https://gis.toronto.ca/arcgis/rest/services/basemap/cot_ortho_2025_color_8cm/MapServer','City of Toronto','Open Government Licence – Toronto'),
 ('native_shader_graphs','source/love_park_materials_v003.blend','shader','https://github.com/range-et/le-boat','Le Boat','CC BY-NC-SA 4.0 for original appearance assets; source image terms retained'),
 ('source_notes','SOURCES.md','document','https://github.com/range-et/le-boat','Le Boat','CC BY-NC-SA 4.0 for original notes; referenced source terms retained')]:
 result=call('library','import',str(ROOT/file),'--kind',kind,'--label',label.replace('_',' '),'--source-url',url,'--provider',provider,'--license-name',license_name)
 assets[label]=result;print(label,json.dumps(result),flush=True)
OUT.write_text(json.dumps(assets,indent=2))
