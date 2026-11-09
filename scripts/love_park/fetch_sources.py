"""Download public geographic source data for the Love Park scene."""
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
import json
ROOT=Path(__file__).resolve().parents[2]/'studies/love-park/data/raw'
ROOT.mkdir(parents=True,exist_ok=True)
metadata_path=ROOT/'toronto_massing_metadata.json'
if not metadata_path.exists():
 metadata_path.write_bytes(urlopen('https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/package_show?id=3d-massing',timeout=60).read())
metadata=json.loads(metadata_path.read_text())['result']
resources={r['name']:r for r in metadata['resources']}
urls={
 'massing_2025.zip':resources['3DMassingShapefile_2025_WGS84.zip']['url'],
 'multipatch_2025.zip':resources['3DMassingMultipatch_2025_WGS84.zip']['url'],
 'osm_park.json':'https://overpass-api.de/api/interpreter?'+urlencode({'data':'[out:json][timeout:90];(way["name"="Love Park"](43.63,-79.40,43.65,-79.36);way["natural"="water"](43.639,-79.382,43.644,-79.375);way["highway"](43.636,-79.387,43.648,-79.368);way["building"](43.636,-79.387,43.648,-79.368);node["natural"="tree"](43.640,-79.381,43.643,-79.377););out body geom;'}),
 'basemap_services.json':'https://gis.toronto.ca/arcgis/rest/services/basemap?f=pjson',
 'toronto_license.html':'https://open.toronto.ca/open-data-licence/',
 'ccxa_reference.html':'https://ccxa.ca/en/projects/love-park/',
}
def get(item):
 name,url=item;p=ROOT/name
 if p.exists() and p.stat().st_size>200:return (name,'cached',p.stat().st_size)
 try:
  req=Request(url,headers={'User-Agent':'LeBoat-local-scene-research/1.0'})
  with urlopen(req,timeout=180) as r:p.write_bytes(r.read())
  return name,p.stat().st_size
 except Exception as e:return name,str(e)
with ThreadPoolExecutor(max_workers=5) as pool:
 for result in pool.map(get,urls.items()):print(result,flush=True)
(ROOT/'source_requests.json').write_text(json.dumps(urls,indent=2))

# Extract official archives for geometry preparation.
import zipfile
for archive,folder in [('massing_2025.zip','massing'),('multipatch_2025.zip','multipatch')]:
 with zipfile.ZipFile(ROOT/archive) as z:
  z.extractall(ROOT/folder)
