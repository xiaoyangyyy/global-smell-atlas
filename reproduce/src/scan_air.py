"""Read each new release member once. Local duplicate audit and grid denominators."""
from core import *
from screen_reviews import cities,A
import gzip,struct,math
def loc(a,b):
 return (round(round(a,2)*100),round(round(b,2)*100))
def scan(k):
 src=RAW/'inside'
 p=src/(k+'_reviews.csv.gz')
 if not Path(str(p)+'.source.json').is_file():return
 mt=Path('tmp/matches',k+'.parquet');mt.parent.mkdir(exist_ok=True)
 gt=Path('tmp/grid',k+'.parquet');gt.parent.mkdir(exist_ok=True)
 info=Path('qa',k+'_scope.csv')
 if mt.exists() and gt.exists() and info.exists():return
 places={}
 with open(src/(k+'_listings.csv'),encoding='utf-8-sig',newline='')as f:
  for v in csv.DictReader(f):
   lid=int(v['id']);a,b=map(float,[v['latitude'],v['longitude']])
   assert lid not in places and abs(a)<=90 and abs(b)<=180 and abs(a)+abs(b)>0
   places[lid]=(a,b,loc(a,b),v['room_type'])
 assert places
 sums=collections.defaultdict(lambda:[0]*6)
 seen={};repeated={};entries={};joined=set()
 bycell=collections.Counter();li=collections.defaultdict(set)
 with gzip.open(p,'rt',encoding='utf-8-sig',newline='')as f:
  rr=csv.reader(f);hdr=next(rr)
  assert hdr[:3]==['listing_id','id','date']and hdr[-1]=='comments'
  for r in rr:
   if not r:continue
   assert len(r)==len(hdr)
   lid=int(r[0]);no=int(r[1]);day=r[2]
   t=sums[day[:7]];t[0]+=1
   dig=hashlib.blake2b((day+'\x1f'+r[-1]).encode('utf8'),digest_size=16).digest()
   if no in seen:
    t[1]+=1
    a=seen[no];assert a[8:]==dig,(k,no,'date or text conflict')
    other=int.from_bytes(a[:8],'little')
    repeated.setdefault(no,{other}).add(lid)
    continue
   seen[no]=lid.to_bytes(8,'little')+dig
   if len(day)!=10 or not '2000-01-01'<=day<='2026-12-29':t[2]+=1;continue
   if not r[-1].strip():t[3]+=1;continue
   if lid not in places:t[4]+=1;continue
   a,b,xy,room=places[lid];y=int(day[:4])
   if 2017<=y<=2025:
    c=(y,)+xy;bycell[c]+=1
    if len(li[c])<6:li[c].add(lid)
   if next(A.iter(r[-1].casefold()),None)is None:continue
   entries[no]=dict(rid=str(no),date=day,lat=xy[0]/100,lon=xy[1]/100,room=room,comments=r[-1],cluster=False)
   t[5]+=1
 # Re-read the small subset with multiple listing IDs only if such groups exist.
 multi={no:v for no,v in repeated.items()if len(v)>1}
 if multi:
  affected=set()
  bymulti={}
  for no,ids in multi.items():
   la=[places[i][0]for i in ids];lo=[places[i][1]for i in ids]
   valid=max(la)-min(la)<=.01 and max(lo)-min(lo)<=.01
   bymulti[no]=loc((max(la)+min(la))/2,(max(lo)+min(lo))/2)if valid else (None,None)
   affected.update(places[i][2]for i in ids)
   if no in entries:
    row=entries[no];a,b=bymulti[no]
    row.update(lat=a/100 if valid else None,lon=b/100 if valid else None,room='',cluster=True)
  for c in list(bycell):
   if c[1:] in affected:del bycell[c];li.pop(c,None)
  done=set()
  with gzip.open(p,'rt',encoding='utf-8-sig',newline='')as f:
   rr=csv.reader(f);next(rr)
   for r in rr:
    if not r or not '2017-01-01'<=r[2]<='2025-12-31':continue
    lid=int(r[0])
    if lid not in places or places[lid][2] not in affected:continue
    no=int(r[1])
    if no in done:continue
    done.add(no)
    if not r[-1].strip():continue
    c=(int(r[2][:4]),)+bymulti.get(no,places[lid][2]);bycell[c]+=1
    if no not in multi and len(li[c])<6:li[c].add(lid)
 assert entries
 cells=[dict(review_year=c[0],ai=c[1],bi=c[2],eligible_reviews=n,min5_listings=len(li[c])>=5)for c,n in bycell.items()if n]
 assert sum(r['eligible_reviews'] for r in cells)==sum(v[0]-sum(v[1:5])for ym,v in sums.items()if '2017-01'<=ym<='2025-12')
 with info.open('w',encoding='utf8',newline='')as f:
  w=csv.writer(f);w.writerow(['market_id','review_month','all_reviews','duplicate_id','invalid_date','empty_text','missing_listing_xy','screened_candidates'])
  for month,t in sorted(sums.items()):w.writerow([k,month]+t)
 summary=dict(market_id=k,listings=len(places),unique_reviews=len(seen),repeated_groups=len(repeated),multi_groups=len(multi),spread=sum(locpair[0]is None for locpair in bymulti.values()) if multi else 0,total=sum(v[0]for v in sums.values()),candidates=len(entries))
 Path('qa',k+'_audit.json').write_text(json.dumps(summary),encoding='utf8')
 del seen
 for file,records in [(gt,cells),(mt,list(entries.values()))]:
  pq.write_table(pa.Table.from_pylist(records),file.with_suffix('.part'),compression='zstd',compression_level=3)
  file.with_suffix('.part').replace(file)
 log('scan',str(summary))
if __name__=='__main__':
 for s in sys.argv[1:] or cities():
  try:scan(s)
  except Exception as e:
   import traceback
   Path('qa',s+'_scan_error.txt').write_text(traceback.format_exc(),encoding='utf8')
   log('scan',f'FAIL {s}: {repr(e)[:160]}')
