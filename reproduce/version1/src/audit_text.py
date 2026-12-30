"""Create a private, reproducible small text sample for review. Does not export original texts."""
from core import *
import classify
from screen_reviews import cities
import html
def excerpts(s,eng=False):
 t=textnorm(html.unescape(s))
 matches=[]
 for m in classify.CUE.finditer(t):
  if eng and m.lastgroup!='en':continue
  p,w,q=classify.context(t,m)
  if not classify.test_cue(p,w,q,m.lastgroup):continue
  if eng and not classify.geo_experience(p+w+q):continue
  v=p[-48:]+'['+w+']'+q[:54]
  v=re.sub(r'https?://[^ ]*|\S+@\S+|\b\d+\b|@\S+','…',v)
  matches.append(v)
 return matches[:3]
def sample(seed,pick,which=None):
 samples=[]
 for k in (which or cities()):
  groups=pq.read_table('tmp/review_rows/'+k+'.parquet').select(['record_id','odor_subcategory','evidence_language','pleasantness','time_of_day','source_location','perception_location','year','month']).to_pylist()
  groups.sort(key=lambda x:rid('sample',seed,x['record_id']))
  select={x['record_id']:x for x in groups[:pick]}
  if seed=='dev':
   count=collections.Counter()
   for x in groups:
    cc=x['evidence_language']
    if cc not in ['en','zh','fr','es','pt','ja','ko','de','it','tr','nl'] and count[cc]<2:
     count[cc]+=1;select[x['record_id']]=x
    if x['year']:select[x['record_id']]=x
  pf=pq.ParquetFile('tmp/matches/'+k+'.parquet')
  for group in pf.iter_batches(30000,columns=['rid','comments']):
   ids=group.column(0).to_pylist()
   for j,rv in enumerate(ids):
    rec=rid('ia',rv)
    if rec not in select:continue
    x=select.pop(rec)
    x.update(market=k,ex=excerpts(group.column(1)[j].as_py()))
    samples.append(x)
   if not select:break
  assert not select
  print(k,len(samples),flush=True)
 if not which:
  data={rid('gb',j['photo']):j for j in json.load(open('tmp/geo_preview.json',encoding='utf8'))}
  g=pq.read_table('release/observations/geograph.parquet').select(['record_id','odor_subcategory','evidence_language','pleasantness','time_of_day','source_location','perception_location','year','month']).to_pylist()
  g.sort(key=lambda x:rid('sample',seed,x['record_id']))
  for x in g[:40]:
   x.update(market='geograph',ex=excerpts(data[x['record_id']]['caption'].replace('\\n','。'),True));samples.append(x)
 Path('qa/'+seed+'.json').write_text(json.dumps(samples,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':sample(sys.argv[1],int(sys.argv[2]))
