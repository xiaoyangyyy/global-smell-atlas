"""Detect same text across areas and disambiguate a small set of non-olfactory contexts without publishing phrases."""
from core import *
import html,gzip,duckdb
from classify import CUE
from screen_reviews import cities
BASE=Path('../smell30')
SKIP=re.compile(r"(?:鸟语花香|鳥語花香|smell of love\b|smell of money\b|smell of success\b|smells? (?:a |like a )?(?:scam|fraud)\b|[a-z]+ can smell us\b|no noise[/ ](?:or )?smells?\b|not bothered by (?:any )?(?:noise or )?(?:smells?|odours?|odors?)\b|jamais été gênés? par (?:les )?bruits? (?:ou |et )?(?:les )?odeurs?|imagine the smell\b|imagine what it smells? like|(?:dogs?|animal|elephants?) (?:could|can|cam) smell (?:us|you|him|her|them|the food)\b|save from having cooking smells)")
def inspect(txt):
 t=textnorm(html.unescape(txt))
 s=re.sub(r'\s+',' ',t).strip()
 h=rid('long',s)if len(s)>=42 else None
 # Conservative screen for both domains; strict weights can exclude cross-area duplicates.
 m=CUE.search(t)
 phrase=None
 if m:
  word=t[max(m.start()-29,0):m.end()+28]
  if len(word)>=48:phrase=rid('ctx',word)
 skip=False
 if SKIP.search(t):
  remain=SKIP.sub('',t)
  if not CUE.search(remain):skip=True
 return h,phrase,skip
def rawset():
 for root,new in [(Path('.'),True),(BASE,False)]:
  for f in sorted((root/'tmp/matches').glob('*.parquet')):
   arr=root/'tmp/review_rows'/f.name
   target=set(pq.read_table(arr,columns=['record_id']).column(0).to_pylist())
   for batch in pq.ParquetFile(f).iter_batches(10000,columns=['rid','comments']):
    row=batch[1]
    for j,val in enumerate(batch[0].to_pylist()):
     no=rid('ia',val)
     if no in target:yield no,f.stem,new,row[j].as_py();target.remove(no)
   assert not target
 with gzip.open('tmp/book_candidates.jsonl.gz','rt',encoding='utf8')as f:
  lab={q['record_id']:q['country']for q in pq.read_table('tmp/booking_rows/booking.parquet',columns=['record_id','country']).to_pylist()}
  for line in f:
   x=json.loads(line);no=rid('bk',x[0])
   if no in lab:yield no,'bk_'+lab.pop(no),True,'. '.join(x[-1])
  assert not lab
 for q in ['tmp/studies/notes.parquet','tmp/studies/brlk_private.parquet']:
  for r in pq.read_table(q).to_pylist():yield r['record_id'],r['source_id'],True,r['text']
def run():
 hashes=Path('tmp/all_review_fingerprints.parquet')
 fields=pa.schema([('record_id',pa.string()),('area',pa.string()),('new',pa.bool_()),('whole',pa.string()),('segment',pa.string()),('remove',pa.bool_())])
 chunk=[];n=0
 with pq.ParquetWriter(hashes,fields,compression='zstd')as w:
  for no,market,new,t in rawset():
   h,segment,skip=inspect(t)
   chunk.append(dict(record_id=no,area=market,new=new,whole=h,segment=segment,remove=skip and new))
   if len(chunk)>=20000:
    w.write_table(pa.Table.from_pylist(chunk,schema=fields));n+=len(chunk);chunk=[]
    if n%100000==0:log('text_audit',str(n))
  if chunk:w.write_table(pa.Table.from_pylist(chunk,schema=fields))
 db=duckdb.connect();db.sql("set threads=2;set memory_limit='330MB';set temp_directory='tmp/duckaudit'")
 db.sql("create view xx as select *from 'tmp/all_review_fingerprints.parquet'")
 db.sql("create temp table whole_risk as select whole from xx where whole is not null group by 1 having count(distinct area)>1 or count(*)>=5")
 db.sql("create temp table segment_risk as select segment from xx where segment is not null group by 1 having count(distinct area)>=3 or count(*)>=10")
 db.sql("create view tagged as select record_id,remove,new,whole in (select whole from whole_risk)as repeated_review,segment in (select segment from segment_risk)as repeated_context from xx")
 db.sql("copy(select *from tagged where remove or repeated_review or repeated_context order by 1)to 'qa/review_text_risk.csv'(header)")
 print(db.sql("select new,count(*),sum(remove),sum(repeated_review),sum(repeated_context)from tagged group by new").fetchall())
if __name__=='__main__':run()
