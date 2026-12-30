"""Number and distance of TRI facilities with positive annual reported air releases.
No exposure or source attribution. Code uses the coarsened public point."""
from core import *
from select_stations import xyz
import numpy as np,pandas as pd
from scipy.spatial import cKDTree
import duckdb
def year_tab(p):
 y=int(p.stem[:4]);dest=Path(f'tmp/tri_{y}.parquet')
 if dest.exists():return pd.read_parquet(dest)
 fields=[0,1,5,7,11,12,13,22,38,50,51,52]
 with p.open(encoding='latin1') as f:h=next(csv.reader(f))
 assert ['TRIFD' in h[1],'FUGITIVE AIR' in h[51],'STACK AIR' in h[52],'LATITUDE' in h[11],'SECTOR' in h[22]]==[True]*5
 data=pd.read_csv(p,encoding='cp1252',encoding_errors='replace',dtype=str,keep_default_na=False,usecols=fields)
 data.columns=['inventory_year','tri_id','facility_city','state','lat','lon','datum','sector','chemical','units','fugitive','stack']
 assert set(data.inventory_year)=={str(y)} and data.tri_id.str.len().min()>0
 data['inventory_year']=y
 for k in ['lat','lon','fugitive','stack']:
  data[k]=pd.to_numeric(data[k].str.replace(',','',regex=False),errors='coerce')
 data=data[(data.fugitive.gt(0)|data['stack'].gt(0)) & data.lat.between(-90,90) & data.lon.between(-180,180) & data.lat.abs().gt(0)].copy()
 v=data.groupby(['inventory_year','tri_id'],sort=True).agg(facility_city=('facility_city','first'),state=('state','first'),latitude=('lat','median'),longitude=('lon','median'),sector=('sector','first'),reported_chemicals=('chemical','nunique'),datum=('datum','first'),maxlat=('lat','max'),minlat=('lat','min'),maxlon=('lon','max'),minlon=('lon','min')).reset_index()
 v=v[((v.maxlat-v.minlat)<0.02)&((v.maxlon-v.minlon)<0.02)].drop(columns=['maxlat','minlat','maxlon','minlon']).reset_index(drop=True)
 assert v.tri_id.is_unique
 v.to_parquet(dest,index=False,compression='zstd')
 log('tri_build',f'{y} {len(v)} eligible site years at usable coordinates')
 return v
def run(partial=False):
 tabs={int(f.stem[:4]):year_tab(f) for f in sorted(RAW.glob('tri/*_US.csv')) if Path(str(f)+'.source.json').exists()}
 if partial:return
 assert sorted(tabs)==list(range(2010,2026))
 query="""select record_id, source_id, latitude,longitude,year(record_date)::integer as inventory_year
 from read_parquet('release/observations/*.parquet') where source_id in ('cmu','nyc311') and country='US'
 and latitude is not null and record_date between date '2010-01-01' and date '2025-12-31'
 order by inventory_year,record_id"""
 records=duckdb.sql(query).df()
 links=[];sites=[]
 for y,v in tabs.items():
  a=records[records.inventory_year==y].copy().reset_index(drop=True)
  if not len(a):continue
  tree=cKDTree(xyz(v.latitude,v.longitude))
  coords3=xyz(a.latitude,a.longitude)
  def chord(km):return 2*6371.0088*np.sin(km/(2*6371.0088))
  d,idx=tree.query(coords3,k=1)
  ok=d<=chord(5.)
  adj=tree.query_ball_point(coords3,chord(5.))
  used=np.unique([i for js in adj for i in js])
  sites.append(v.iloc[used])
  r=a[['record_id','source_id','inventory_year']].copy()
  r['sites_1km']=tree.query_ball_point(coords3,chord(1.),return_length=True).astype(np.int32)
  r['sites_5km']=np.asarray([len(i) for i in adj],dtype=np.int32)
  distance=2*6371.0088*np.arcsin(d/(2*6371.0088))
  r['nearest_km_5km']=np.where(ok,distance.round(3),np.nan)
  r['nearest_tri_id_5km']=np.where(ok,v.tri_id.to_numpy()[idx],None)
  assert (r.sites_5km>=r.sites_1km).all()
  links.append(r)
 loc=pd.concat(sites,ignore_index=True);links=pd.concat(links,ignore_index=True)
 assert links.record_id.is_unique and not loc.duplicated(['inventory_year','tri_id']).any()
 w=OUT/'context';w.mkdir(exist_ok=True)
 loc.to_parquet(w/'tri_site_years.parquet',index=False,compression='zstd')
 links.to_parquet(w/'tri_proximity.parquet',index=False,compression='zstd')
 log('tri_build',f'Eligible {len(links)}; with nearby sites {(links.sites_5km>0).sum()}; site-years {len(loc)}')
if __name__=='__main__':run('partial' in sys.argv)
