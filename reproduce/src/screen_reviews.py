"""Screen raw accommodation reviews. Text and source IDs never go in release."""
from net import *
sys.path.insert(0,'tmp/packages')
import gzip,csv,collections,ahocorasick,pyarrow as pa,pyarrow.parquet as pq
csv.field_size_limit(32*1024*1024)
def cities():
 return {f[0]:tuple(f[1:]) for f in (ln.split('|') for ln in Path('src/cities.txt').read_text('utf-8-sig').splitlines() if ln and not ln.startswith('#'))}
# Intentionally broad multilingual screen. Precision rules in classify.py.
stems="""smell smelt odor odour stench stink stank stunk reek musty mustiness fragrance perfume aroma whiff scent malodour malodor muskiness
olor olía olian olían olió olia oler huele huelen huelo apest hedor pestil tufo fragrância fragancia cheiro cheira cheirou fedor fedid maucheiro fragrancia
odeur puanteur puait pue puent sentait sentent sentais sentons sentie sentions ça.sent senteur parfum embaum relents
geruch gerüc geruech riech roch stink stank duft muffig gestank müffel mueffel mieft gestrunk modrig
geur ruikt rook.naar stonk stinkt stank stinken meur muffe
odore odori puzza puzzav puzzol profum olezz maleodor tanfo
zapach smród śmierd pachni cíti zápach voněl smrad zápach parfym
lukt stank stunk doft duft lugt haju tuoks lykt ilms smird miris miros szag illat cheiro μυρω μυρι μύρι οσμή βρωμά
koku kokuy koktu kokan kokus kokma kokar kötü.kok kokuş
запах пахл пахн пахну воня затх аромат смрад вонюч
ריח ريحة رائحة روائح رائحه ريحه بوی बदबू गंध harufu
气味 氣味 味道 臭 味儿 味兒 烟味 煙味 香 闻 闻到 聞 霉味 黴味 异味 異味 氣息 气息 味很 味重 尿味 油味 酸味 腥味 水味 湿味 返味 反味 味太
匂い におい におっ 臭い ニオイ におう におった 香り 臭く 臭か くさか くさい 臭う 臭っ
냄새 냄세 악취 향기 향이 향긋 쾌쾌 퀴퀴
กลิ่น เหม็น หอม mùi hôi thơm wangi bau busuk mabaho amoy """.split()
A=ahocorasick.Automaton()
for v in set(q.replace('.',' ') for q in stems): A.add_word(v,1)
A.make_automaton()
def scan(k,force=False):
 dest=Path('tmp/matches');dest.mkdir(exist_ok=True)
 out=dest/(k+'.parquet')
 overview=Path('qa')/(k+'_scope.csv')
 if not force and out.exists() and overview.exists():return
 raw=Path('raw/inside')
 inf=raw/(k+'_reviews.csv.gz')
 with open(raw/(k+'_listings.csv'),encoding='utf-8-sig',newline='') as f:
  rd=csv.DictReader(f);geo={}
  for row in rd:
   try:
    lid=int(row['id']);lat,lon=float(row['latitude']),float(row['longitude'])
    if -90<=lat<=90 and -180<=lon<=180 and (lat or lon):
     geo[lid]=(round(lat,2),round(lon,2),row['room_type'])
   except (ValueError,TypeError):pass
 if not geo:raise RuntimeError('No valid listings')
 rows=[];seen=set();counts=collections.defaultdict(lambda:[0]*6)
 with gzip.open(inf,'rt',encoding='utf-8-sig',newline='') as f:
  reader=csv.reader(f);header=next(reader)
  assert header[:3]==['listing_id','id','date'] and header[-1]=='comments',header
  for r in reader:
   if not r:continue
   assert len(r)==len(header),(len(r),len(header))
   date=r[2];tab=counts[date[:7]];tab[0]+=1;rid=int(r[1])
   if rid in seen:tab[1]+=1;continue
   seen.add(rid)
   if not (len(date)==10 and '2000-01-01'<=date<='2026-12-29'):tab[2]+=1;continue
   if not r[-1].strip():tab[3]+=1;continue
   lid=int(r[0])
   if lid not in geo:tab[4]+=1;continue
   comments=r[-1]
   if next(A.iter(comments.casefold()),None) is None:continue
   lat,lon,room=geo[lid]
   rows.append(dict(rid=str(rid),date=date,lat=lat,lon=lon,room=room,comments=comments))
   tab[5]+=1
 assert rows
 pq.write_table(pa.Table.from_pylist(rows),out.with_suffix('.part'),compression='zstd')
 with open(overview,'w',encoding='utf-8',newline='') as f:
  wr=csv.writer(f);wr.writerow(['market_id','review_month','all_reviews','duplicate_id','invalid_date','empty_text','missing_listing_xy','screened_candidates'])
  for m,v in sorted(counts.items()):wr.writerow([k,m]+v)
 out.with_suffix('.part').replace(out)
 log('scan',f'{k} unique {len(seen)} candidates {len(rows)}')
if __name__=='__main__':
 for k in sys.argv[1:] or cities():
  if not (RAW/'inside'/(k+'_reviews.csv.gz.source.json')).exists():continue
  try:scan(k)
  except Exception as e:
   import traceback;traceback.print_exc()
   log('scan',f'{k} FAILED {str(e)[:200]}')

