"""Nearest reporting station, <=30 km great-circle and <=40 min from the source timestamp."""
from core import *
from select_stations import xyz
import pandas as pd,numpy as np
import duckdb
def run():
 w=OUT/'context';w.mkdir(exist_ok=True)
 d=duckdb.connect(config={'threads':2,'memory_limit':'500MB'})
 d.execute("SET TimeZone='UTC'")
 a=d.execute("""select record_id,source_id,date_basis,latitude,longitude,epoch(recorded_at_utc)::BIGINT as sec
 from read_parquet('release/observations/*.parquet')
 where country in ('US','CA') and source_id in ('cmu','nyc311','canada311') and latitude is not null
 and recorded_at_utc is not null and location_basis NOT IN ('neighbourhood_center','ward_or_city')
 order by source_id,record_id""").df()
 d.close()
 coords3=xyz(a.latitude,a.longitude)
 size=len(a);best=np.full(size,31.,dtype='float64');t=a.sec.to_numpy()
 targets=['temperature_c','relative_humidity_pct','wind_from_deg','wind_speed_ms','precip_1h_mm']
 vals=np.full((size,len(targets)),np.nan)
 code=np.full(size,'',dtype='U6');ref=np.zeros(size,dtype=np.int64);trace=np.zeros(size,dtype=bool)
 sites=[]
 for p in sorted(RAW.glob('iem/*.csv')):
  if p.stat().st_size<2000:continue
  s=pd.read_csv(p,dtype=str,keep_default_na=False)
  if s.empty:continue
  sid=s.station.iat[0]
  assert set(s.station)=={sid}
  lat,lon=float(s.lat.iat[0]),float(s.lon.iat[0])
  assert s.lat.nunique()==1 and s.lon.nunique()==1
  for c in ['tmpf','relh','drct','sknt']:s[c]=pd.to_numeric(s[c],errors='coerce')
  s['is_trace']=s.p01i.eq('T')
  s['p01']=pd.to_numeric(s.p01i,errors='coerce')
  s['seconds']=pd.to_datetime(s.valid,format='%Y-%m-%d %H:%M',utc=True,errors='raise').astype('datetime64[ns, UTC]').astype('int64')//10**9
  s=s[s.seconds<time_s('2026-12-30')].copy()
  s['temperature_c']=(s.tmpf.where(s.tmpf.between(-100,150))-32)*5/9
  s['relative_humidity_pct']=s.relh.where(s.relh.between(0,100))
  s['wind_speed_ms']=s.sknt.where(s.sknt.between(0,180))*0.51444444444
  s['wind_from_deg']=s.drct.where(s.drct.between(1,360) & s.sknt.gt(0))
  s['precip_1h_mm']=s.p01.where(s.p01.between(0,40))*25.4
  s['useful']=s[targets].notna().sum(axis=1)
  s=s[s.useful>0].sort_values(['seconds','useful']).drop_duplicates('seconds',keep='last')
  if s.empty:continue
  u=s.seconds.to_numpy()
  sites.append(dict(station=sid,latitude=lat,longitude=lon,station_start_utc=dt.datetime.fromtimestamp(int(u.min()),UTC).isoformat(),station_end_utc=dt.datetime.fromtimestamp(int(u.max()),UTC).isoformat(),usable_reports=len(s)))
  d=2*6371.0088*np.arcsin(np.minimum(1,np.linalg.norm(coords3-xyz([lat],[lon]),axis=1)/(2*6371.0088)))
  use=np.where((d<=30.) & (d<best))[0]
  if not len(use):continue
  right=np.searchsorted(u,t[use]);left=np.maximum(right-1,0);right=np.minimum(right,len(u)-1)
  idx=np.where(np.abs(t[use]-u[left])<=np.abs(t[use]-u[right]),left,right)
  ok=np.abs(t[use]-u[idx])<=2400
  use=use[ok];idx=idx[ok]
  ref[use]=u[idx];best[use]=d[use];code[use]=sid
  vals[use,:]=s[targets].to_numpy()[idx]
  trace[use]=s['is_trace'].to_numpy()[idx]
  print(sid,len(use),flush=True)
 valid=code!=''
 z=a.loc[valid,['record_id','source_id','date_basis']].copy().reset_index(drop=True)
 z['station']=code[valid];z['distance_km']=np.round(best[valid],3)
 z['weather_utc']=pd.to_datetime(ref[valid],unit='s',utc=True)
 z['offset_seconds']=(ref[valid]-t[valid]).astype(np.int32)
 for j,k in enumerate(targets):z[k]=np.round(vals[valid,j],2).astype('float32')
 z['precip_trace']=trace[valid]
 assert z.distance_km.max()<=30. and z.offset_seconds.abs().max()<=2400 and z.record_id.is_unique
 z.to_parquet(w/'weather_links.parquet',compression='zstd',index=False)
 ctocsv(w/'weather_stations.csv',sites)
 cnt=collections.Counter(z['station'])
 log('weather',f'Linked {len(z)} of {len(a)} eligible rows; {str(collections.Counter(z.source_id))} {cnt}')
if __name__=='__main__':run()
