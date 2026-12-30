"""Same-year denominators for coarsened review locations. Includes cells with no hits."""
from core import *
from screen_reviews import cities
from baseline import conn
import gzip
YEARS=tuple(range(2017,2026))
S=OUT/'statistics'
def loc(a,b):
 return (round(round(a,2)*100),round(round(b,2)*100))
def groups(k):
 root=Path('tmp/grid');root.mkdir(exist_ok=True)
 saved=root/(k+'.parquet')
 if saved.is_file():return pq.read_table(saved).to_pylist()
 with open(RAW/'inside'/(k+'_listings.csv'),encoding='utf-8-sig',newline='') as g:
  pts={x['id']:loc(float(x['latitude']),float(x['longitude'])) for x in csv.DictReader(g)}
 d=Path('tmp/dup',k+'.parquet')
 multi={};check_duplicates=d.is_file()
 if check_duplicates:
  for x in pq.read_table(d).to_pylist():
   assert x['same_text'] and x['same_day']
   if not x['same_listing']:
    multi[x['rid_s']]=loc((x['hi_a']+x['lo_a'])/2,(x['hi_b']+x['lo_b'])/2) if x['hi_a']-x['lo_a']<=.01 and x['hi_b']-x['lo_b']<=.01 else (None,None)
 seen=set();counts={};listings={}
 with gzip.open(RAW/'inside'/(k+'_reviews.csv.gz'),'rt',encoding='utf-8-sig',newline='') as f:
  rr=csv.reader(f);hdr=next(rr)
  assert hdr[:3]==['listing_id','id','date'] and hdr[-1]=='comments'
  for row in rr:
   if not row or not '2017-01-01'<=row[2]<='2025-12-31':continue
   lid,no,day=row[:3]
   if check_duplicates:
    if no in seen:continue
    seen.add(no)
   if not row[-1].strip() or lid not in pts:continue
   key=(int(day[:4]),)+multi.get(no,pts[lid])
   counts[key]=1+counts.get(key,0)
   group=listings.get(key)
   if group is None:group=listings[key]=set()
   if len(group)<5 and no not in multi:group.add(lid)
 out=[dict(review_year=k0[0],ai=k0[1],bi=k0[2],eligible_reviews=n,min5_listings=len(listings[k0])>=5) for k0,n in counts.items()]
 pq.write_table(pa.Table.from_pylist(out),saved.with_suffix('.part'),compression='zstd')
 saved.with_suffix('.part').replace(saved)
 log('grid',f'{k} {len(out)} grid-years, {sum(counts.values())} reviews')
 return out
def run():
 db=conn()
 markets=cities()
 bio={}
 for row in csv.DictReader((S/'review_balanced_panel.csv').open(encoding='utf-8-sig')):
  bio[row['market_id'],int(row['review_year'])]=row
 data=[];audit=[]
 for k,(cc,name,zone,path)in markets.items():
  tally=groups(k)
  hits={(y,*loc(a,b)):(m,n,p,s)for y,a,b,m,n,p,s in db.sql("""select year(review_date),latitude,longitude,count(*),
  countif(coalesce(pleasantness='negative',false)),countif(coalesce(pleasantness='positive',false)),
  countif(odor_subcategory not in ('unspecified','unknown_foul')) from observations
  where source_id='inside_airbnb' and area=? and year(review_date) between 2017 and 2025 group by 1,2,3""",params=[k]).fetchall()}
  seen=collections.Counter();byyear=collections.defaultdict(list);final=[]
  for cell in tally:
   y=cell['review_year'];a=cell['ai'];b=cell['bi'];base=cell['eligible_reviews']
   count,neg,pos,spec=hits.pop((y,a,b),(0,0,0,0))
   assert count<=base
   good=base>=100 and cell['min5_listings'] and a is not None
   byyear[y].append((base,count,good))
   if good:
    seen[a,b]+=1
    final.append(dict(market_id=k,country=cc,review_year=y,latitude=a/100,longitude=b/100,
      eligible_reviews=base,odor_mentions=count,negative_cue=neg,positive_cue=pos,specific_odor_term=spec,
      mentions_per_10000=round(count*10000/base,4)))
  assert not hits,(k,len(hits))
  for v in final:
   v['all_9_years']=seen[loc(v['latitude'],v['longitude'])]==len(YEARS)
   data.append(v)
  for y in YEARS:
   values=byyear[y];z=bio[k,y];keep=[r for r in values if r[2]]
   base=sum(r[0]for r in values);n=sum(r[1]for r in values)
   assert base==int(z['eligible_reviews']) and n==int(z['odor_mentions']),(k,y,base,n,z)
   audit.append(dict(market_id=k,country=cc,review_year=y,eligible_reviews=base,odor_mentions=n,
    eligible_cells=len(values),published_cells=len(keep),published_reviews=sum(r[0]for r in keep),
    published_mentions=sum(r[1]for r in keep),published_zero_mention_cells=sum(r[1]==0 for r in keep)))
 db.close()
 data.sort(key=lambda v:(v['market_id'],v['review_year'],v['latitude'],v['longitude']))
 ctocsv(S/'review_grid_scope.csv',audit)
 pq.write_table(pa.Table.from_pylist(data),S/'review_grid.parquet',compression='zstd',compression_level=8)
 ctocsv(S/'review_grid.csv',data)
 log('grid',f"Published {len(data)} cell-years, {sum(v['eligible_reviews'] for v in data)} eligible, {sum(v['odor_mentions'] for v in data)} hits, {sum(v['all_9_years']for v in data)} nine-year rows.")
if __name__=='__main__':run()

