"""Use the published point for spatial assignment before coarsening. No reverse address lookup."""
from core import *
import numpy as np,zipfile
from scipy.spatial import cKDTree
from select_stations import xyz
import tzfpy
import geopandas as gp,shapely
from functools import lru_cache
@lru_cache(maxsize=1)
def reference():
 usa={}
 with zipfile.ZipFile(RAW/'geo/US.zip') as z:
  for line in z.open('US.txt'):
   f=line.decode('utf8').split('\t')
   try:usa[f[1]]=(f[2],f[4],float(f[9]),float(f[10]))
   except ValueError:pass
 cities=[]
 with zipfile.ZipFile(RAW/'geo/cities500.zip') as z:
  for line in z.open('cities500.txt'):
   f=line.decode('utf8').split('\t')
   if f[6]!='P' or f[7] in ('PPLX','PPLH','PPLQ','PPLW','PPLR'):continue
   cities.append([f[1],f[8],float(f[4]),float(f[5])])
 citytree=cKDTree(xyz(*zip(*(v[-2:] for v in cities))))
 borders=gp.read_file('zip://raw/geo/admin.zip')
 geoms=borders.geometry.to_numpy()
 t=shapely.STRtree(geoms);shapely.prepare(geoms)
 return usa,cities,citytree,geoms,t,list(borders['ISO_A2_EH'])
def locate(records):
 usa,cities,tree,geoms,border,cc=reference()
 a=np.array([float(q['latitude']) for q in records])
 b=np.array([float(q['longitude']) for q in records])
 dist,idx=tree.query(xyz(a,b))
 ccby=[None]*len(a);use=[]
 names=[None]*len(a);tags=[None]*len(a);states=[None]*len(a)
 for j,r in enumerate(records):
  meta=usa.get(str(r.get('zipcode','')))
  if meta and (abs((a[j]-meta[2])*111)<60 and abs((b[j]-meta[3])*111*math.cos(math.radians(a[j])))<60):
   names[j],states[j],ccby[j],tags[j]=meta[0],meta[1],'US','reported_postal_place'
  else:use.append(j)
 if use:
  pts=shapely.points(b[use],a[use])
  pi,gi=border.query(pts)
  mask=shapely.covers(geoms[gi],pts[pi])
  for jj,bid in zip(pi[mask],gi[mask]):
   val=cc[bid]
   if val and re.fullmatch('[A-Z]{2}',str(val)):ccby[use[jj]]=val
 for j in use:
  name,country,_,_=cities[idx[j]]
  if not ccby[j] and dist[j]<=8:ccby[j]=country
  if ccby[j]==country and dist[j]<=15:
   names[j]=name;tags[j]='nearest_populated_place'
  else:tags[j]='point_only'
 for j,r in enumerate(records):
  r.update(country=ccby[j],city=names[j],state=states[j],geo_rule=tags[j])
 return records
@lru_cache(maxsize=50000)
def zone(lat,lon):
 name=tzfpy.get_tz(lng=lon,lat=lat)
 if name:
  try:return ZoneInfo(name)
  except Exception:pass
 return None

