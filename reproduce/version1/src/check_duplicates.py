"""Verify repeated review IDs by date, source text, listings and geographic spread; streaming, no raw texts written."""
from core import *
from screen_reviews import cities
import gzip
def examine(k):
 dest=Path('tmp/dup');dest.mkdir(exist_ok=True)
 p=dest/(k+'.parquet')
 if p.exists():return
 with open('qa/'+k+'_scope.csv',encoding='utf8') as f:ct=sum(int(v['duplicate_id'])for v in csv.DictReader(f))
 if not ct:return
 raw=RAW/'inside'
 def stream():
  with gzip.open(raw/(k+'_reviews.csv.gz'),'rt',encoding='utf-8-sig',newline='') as f:
   r=csv.reader(f);next(r)
   for entry in r:
    if entry:yield entry
 dup=set();seen=set()
 for x in stream():
  no=int(x[1])
  if no in seen:dup.add(no)
  else:seen.add(no)
 del seen
 with open(raw/(k+'_listings.csv'),encoding='utf-8-sig',newline='') as f:
  xy={v['id']:(float(v['latitude']),float(v['longitude'])) for v in csv.DictReader(f)}
 g={};stored={}
 for x in stream():
  no=int(x[1])
  if no not in dup:continue
  lat,lon=xy[x[0]]
  dig=hashlib.sha256(x[-1].encode()).digest()
  if no not in g:
   g[no]=dict(rid_s=x[1],n=1,same_day=True,same_text=True,same_listing=True,lo_a=lat,hi_a=lat,lo_b=lon,hi_b=lon)
   stored[no]=(x[2],dig,x[0]);continue
  y=g[no];day,h,lid=stored[no]
  y['n']+=1;y['same_day'] &= x[2]==day;y['same_text'] &= dig==h;y['same_listing'] &= x[0]==lid
  y['lo_a']=min(y['lo_a'],lat);y['hi_a']=max(y['hi_a'],lat)
  y['lo_b']=min(y['lo_b'],lon);y['hi_b']=max(y['hi_b'],lon)
 data=list(g.values())
 assert sum(y['n']-1 for y in data)==ct
 file=p.with_suffix('.part')
 pq.write_table(pa.Table.from_pylist(data),file,compression='zstd');file.replace(p)
 log('duplicates',f"{k} entries={len(g)} excess={ct} texts differ={sum(not r['same_text'] for r in data)} dates differ={sum(not r['same_day'] for r in data)}")
if __name__=='__main__':
 for k in sys.argv[1:] or cities():examine(k)

