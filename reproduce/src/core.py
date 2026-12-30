from net import *
import math,csv,unicodedata,collections
import pyarrow as pa,pyarrow.parquet as pq
from zoneinfo import ZoneInfo
sys.path.insert(0,'tmp/packages')
F='''record_id source_id observation_type country city area location_basis latitude longitude grid_degrees place_type record_date record_time date_basis record_precision timezone recorded_at_utc review_date year month day hour time_of_day time_precision odor_status odor_category odor_subcategory additional_odors intensity intensity_scale intensity_label pleasantness hedonic_label duration source_location perception_location native_category native_detail verification extraction_rule evidence_language extraction_confidence quality_flags'''.split()
NUM={'extraction_confidence':pa.float32(),'latitude':pa.float64(),'longitude':pa.float64(),'grid_degrees':pa.float64(),'year':pa.int16(),'month':pa.int8(),'day':pa.int8(),'hour':pa.int8(),'intensity':pa.int8(),'record_date':pa.date32(),'review_date':pa.date32(),'recorded_at_utc':pa.timestamp('ms',tz='UTC')}
SCHEMA=pa.schema([(f,NUM.get(f,pa.string())) for f in F])
def rid(prefix,*fields):
 msg='\u001f'.join('' if x is None else str(x) for x in fields)
 return prefix+'_'+hashlib.blake2b(msg.encode(),digest_size=12).hexdigest()
def tod(h):
 return ['night','night','night','night','night','morning','morning','morning','morning','morning','morning','morning','afternoon','afternoon','afternoon','afternoon','afternoon','afternoon','evening','evening','evening','night','night','night'][h]
def flag(r,what):
 if not what:return
 current=r.get('quality_flags') or ''
 if what not in current.split('|'):r['quality_flags']=(current+'|'+what).strip('|')
def textnorm(t):
 s=unicodedata.normalize('NFKC',str(t or '')).casefold()
 s=re.sub(r'(?:<br\s*/?>|[\n\r]+)','。',s)
 return ' '.join(s.replace('’',"'").replace('\u200b','').split())
def stamp(r,d,tz,prec,basis,utc=None,experience=False):
 r['date_basis']=basis;r['timezone']=tz;r['record_precision']=prec
 if d is None:r['time_precision']='unknown';return
 if isinstance(d,str):d=dt.datetime.fromisoformat(d)
 r['record_date']=d.date()
 if prec in ['hour','minute','second']:r['record_time']=d.strftime('%H:%M:%S' if prec=='second' else '%H:%M')
 if utc:r['recorded_at_utc']=utc
 if basis=='review_publication':r['review_date']=r['record_date']
 r['time_precision']='unknown'
 if experience:
  r.update(year=d.year,month=d.month,day=d.day,time_precision=prec)
  if r.get('record_time'):r.update(hour=d.hour,time_of_day=tod(d.hour))
def coords(r,lat,lon,d=3,bbox=None):
 try:
  a,b=float(lat),float(lon)
  if not (-90<=a<=90 and -180<=b<=180) or (abs(a)+abs(b))<1e-6:raise ValueError()
  if bbox is not None and not (bbox[0]<=a<=bbox[2] and bbox[1]<=b<=bbox[3]):
   flag(r,'outside_expected_area');raise ValueError()
  r.update(latitude=round(a,d),longitude=round(b,d),grid_degrees=10.**(-d))
 except (ValueError,TypeError):flag(r,'no_coordinates')
def export(rows,source,subdir='observations',schema=SCHEMA):
 wd=OUT/subdir;wd.mkdir(parents=True,exist_ok=True)
 p=wd/(source+'.parquet')
 temp=Path('tmp')/(source+'_building.parquet')
 uniq=set();chunk=[];n=0
 with pq.ParquetWriter(temp,schema,compression='zstd',compression_level=8,version='2.6') as w:
  for r in rows:
   if schema==SCHEMA:
    assert r.get('source_id')==source
    assert r['record_id'] not in uniq,r['record_id']
    uniq.add(r['record_id'])
    assert r.get('odor_category') and r.get('odor_subcategory') and r.get('odor_status')
    assert r.get('date_basis') and r.get('time_precision') and r.get('location_basis')
    assert not (set(r)-set(F)),set(r)-set(F)
   for k,v in list(r.items()):
    if v=='':r[k]=None
   chunk.append(r);n+=1
   if len(chunk)>=25000:
    w.write_table(pa.Table.from_pylist(chunk,schema=schema));chunk=[]
  if chunk:w.write_table(pa.Table.from_pylist(chunk,schema=schema))
 if not n:raise ValueError('no data for '+source)
 temp.replace(p)
 log('build',f'{source} {n:,} rows')
 return n
def ctocsv(dest,rows,headers=None):
 rows=list(rows);dest=Path(dest);dest.parent.mkdir(parents=True,exist_ok=True)
 with dest.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=headers or list(rows[0]));w.writeheader();w.writerows(rows)
def dupekey(sig,c):
 c[sig]+=1
 return (sig if c[sig]==1 else sig+'_'+str(c[sig]))
def addflag(r,dupes,id):
 if dupes[id]>1:flag(r,'repeated_signature')

