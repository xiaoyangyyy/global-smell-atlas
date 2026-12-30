"""Private contextual check of reviews where both locations are inferred and differ.
Never copy intermediate text from tmp or qa to the dataset."""
from core import *
from baseline import conn
from screen_reviews import cities
import classify as cl,html
def evidence(t):
 t=textnorm(html.unescape(t));out=[];end=-1
 for r in cl.CUE.finditer(t):
  pre,w,post=cl.context(t,r)
  if not cl.test_cue(pre,w,post,r.lastgroup):continue
  start=max(0,r.start()-102);stop=min(len(t),r.end()+102)
  if start<end:
   out[-1]+=t[end:stop];end=max(end,stop)
  else:
   out.append(t[start:stop]);end=stop
 s=' / '.join(out) or t[:270]
 s=re.sub(r'\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b|https?://\S+|\+?[0-9][\d .()-]{6,}\d','[redacted]',s)
 return s
def run():
 db=conn()
 sql="""select record_id,area,source_location,perception_location,odor_subcategory,evidence_language,time_of_day,pleasantness,review_date::varchar as review_date
 from observations where source_id='inside_airbnb' and source_location<>perception_location order by evidence_language,record_id"""
 data=db.sql(sql);qs=[dict(zip(data.columns,v)) for v in data.fetchall()]
 db.close()
 assert len(qs)==682
 wd=Path('qa/settings');wd.mkdir(exist_ok=True)
 for k in cities():
  out=wd/(k+'.json')
  if out.is_file():continue
  needed={x['record_id']:x for x in qs if x['area']==k}
  result=[]
  with pq.ParquetFile(Path('tmp/matches')/(k+'.parquet')) as pf:
   for batch in pf.iter_batches(batch_size=24000,columns=['rid','comments'],use_threads=False):
    for no,q in enumerate(batch.column(0).to_pylist()):
     h=rid('ia',q)
     if h not in needed:continue
     v=needed.pop(h)
     v['clue']=evidence(batch.column(1)[no].as_py())
     result.append(v)
    if not needed:break
  assert not needed
  out.write_text(json.dumps(result,ensure_ascii=False),encoding='utf8')
  log('settings',k+' '+str(len(result)))
 result=sum([json.loads((wd/(k+'.json')).read_bytes()) for k in cities()],[])
 assert len(result)==len(qs)
 # Keep daypart-bearing and reverse-direction examples together for review.
 result.sort(key=lambda v:(not bool(v['time_of_day']),v['source_location'],v['evidence_language'],v['record_id']))
 Path('qa/settings_all.json').write_text(json.dumps(result,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':run()
