from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
from pyproj import Transformer
import json
r=Path(__file__).resolve().parents[2]/'studies/love-park/data/raw';t=Transformer.from_crs(4326,3857,always_xy=True);x,y=t.transform(-79.37982,43.64073)
jobs=[]
for name,half,size in [('park_ortho_2025',110,3072),('context_ortho_2025',1100,4096)]:
 # Correct Web Mercator scale distortion for a local ground-space width.
 import math
 h=half/math.cos(math.radians(43.64073));bbox=[x-h,y-h,x+h,y+h]
 u='https://gis.toronto.ca/arcgis/rest/services/basemap/cot_ortho_2025_color_8cm/MapServer/export?'+urlencode(dict(bbox=','.join(map(str,bbox)),bboxSR=3857,imageSR=3857,size=f'{size},{size}',format='jpg',f='image',dpi=96))
 jobs.append((name,u,bbox,half,size))
def get(j):
 name,u,bbox,half,size=j;data=urlopen(u,timeout=100).read();(r/f'{name}.jpg').write_bytes(data);(r/f'{name}.json').write_text(json.dumps({'url':u,'bbox_3857':bbox,'half_extent_ground_m':half,'size':size,'center_lonlat':[-79.37982,43.64073]},indent=2));return name,len(data),data[:10]
with ThreadPoolExecutor(max_workers=2) as p:
 for x in p.map(get,jobs):print(x)
