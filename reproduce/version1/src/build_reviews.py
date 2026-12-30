from core import *
from screen_reviews import cities
from classify import extract
def reviewpart(k,force):
 cc,name,tz,path=cities()[k]
 f=Path('tmp')/'matches'/(k+'.parquet')
 if not f.exists():return
 p=Path('tmp/review_rows')/(k+'.parquet')
 p.parent.mkdir(exist_ok=True,parents=True)
 if not force and p.exists():return
 rows=[];sample=[];counts=collections.Counter()
 for batch in pq.ParquetFile(f).iter_batches(8000):
  for x in batch.to_pylist():
   published=dt.date.fromisoformat(x['date'])
   tags=extract(x['comments'],published)
   if tags is None:continue
   r=dict(record_id=rid('ia',x['rid']),source_id='inside_airbnb',observation_type='consumer_review',country=cc,city=name if k not in ['newzealand','belize','malta'] else None,area=k,location_basis='listing_point_and_market',place_type='short_term_lodging',native_category=x['room'])
   coords(r,x['lat'],x['lon'],2)
   stamp(r,x['date'],None,'day','review_publication')
   r.update(tags)
   counts[tags['evidence_language']]+=1;rows.append(r)
 assert rows
 pq.write_table(pa.Table.from_pylist(rows,schema=SCHEMA),p.with_suffix('.part'),compression='zstd')
 p.with_suffix('.part').replace(p)
 log('reviews',f'{k} {len(rows)} {counts.most_common(5)}')
def assemble():
 ids=set();skip=collections.Counter()
 with open('src/review_month_qa.csv',encoding='utf-8-sig') as f:checked={(x['record_id'],int(x['year']),int(x['month'])):x['decision'] for x in csv.DictReader(f)}
 for k in cities():
  path=Path(f'tmp/dup/{k}.parquet')
  with open('qa/'+k+'_scope.csv') as f:n=sum(int(r['duplicate_id']) for r in csv.DictReader(f))
  h={}
  if n:
   for y in pq.read_table(path).to_pylist():
    h[rid('ia',y['rid_s'])]=y
   assert sum(v['n']-1 for v in h.values())==n
  for batch in pq.ParquetFile(f'tmp/review_rows/{k}.parquet').iter_batches(20000):
   for r in batch.to_pylist():
    x=r['record_id']
    if x in ids:skip[k]+=1;continue
    if r['year'] is not None:
     result=checked.get((x,r['year'],r['month']))
     if result!='stay_month':
      r.update(year=None,month=None,time_precision='daypart_only' if r['time_of_day'] else 'unknown')
      flag(r,'candidate_month_withheld')
     else:flag(r,'explicit_stay_month')
    if x in h:
     y=h[x]
     if not (y['same_day'] and y['same_text']):skip[k+'_conflicting']+=1;continue
     if not y['same_listing']:
      flag(r,'multi_listing')
      r['native_category']=None
      if y['hi_a']-y['lo_a']<=0.01 and y['hi_b']-y['lo_b']<=0.01:
       coords(r,(y['lo_a']+y['hi_a'])/2,(y['lo_b']+y['hi_b'])/2,2)
       r['location_basis']='listing_cluster_midpoint_and_market'
      else:
       r.update(latitude=None,longitude=None,grid_degrees=None,location_basis='market_only')
       flag(r,'listing_spread_over_grid')
     else:flag(r,'repeated_source_id')
    ids.add(x)
    yield r
 Path('qa/repeat_review.json').write_text(json.dumps(skip))
if __name__=='__main__':
 if 'assemble' in sys.argv:export(assemble(),'inside_airbnb')
 else:
  keys=[k for k in sys.argv[1:] if k in cities()]
  for k in keys or cities():
   reviewpart(k,'force' in sys.argv)

