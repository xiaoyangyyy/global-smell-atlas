from net import *
import csv,collections,numpy as np
from scipy.spatial import cKDTree
from get_context import ingest
def xyz(lats,lons):
 a,b=np.radians(np.asarray(lats)),np.radians(np.asarray(lons))
 return 6371.0088*np.column_stack([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)])
def pick():
 ingest('geo/stations.csv','cache/noaa1','https://www.ncei.noaa.gov/pub/data/noaa/isd-history.csv')
 st={}
 for x in csv.DictReader(open('raw/geo/stations.csv',encoding='utf8')):
  icao=x['ICAO']
  if not re.match(r'^K[A-Z0-9]{3}$',icao) or x['CTRY']!='US' or x['END']<'20240601' or x['BEGIN']>'20220101' or not x['LAT'] or not x['LON']:continue
  st[icao[1:]]=(float(x['LAT']),float(x['LON']))
 st.update({'NYC':(40.779,-73.969),'LGA':(40.777,-73.873),'JFK':(40.64,-73.78),'EWR':(40.68,-74.17)})
 stations=sorted(st)
 tree=cKDTree(xyz(*zip(*(st[q] for q in stations))))
 p=collections.Counter()
 for q in sorted(RAW.glob('cmu/20??.json')):
  for r in json.loads(q.read_bytes()):p[round(r['latitude'],2),round(r['longitude'],2)]+=1
 dist,idx=tree.query(xyz(*zip(*p.keys())))
 ct=collections.Counter()
 for i,d,n in zip(idx,dist,p.values()):
  if d<=30:ct[stations[i]]+=n
 keep=[(k,v) for k,v in ct.most_common() if v>=500]
 print('all',sum(p.values()),'near',sum(ct.values()), 'threshold',sum(v for k,v in keep),keep)
 return ct
if __name__=='__main__':pick()
