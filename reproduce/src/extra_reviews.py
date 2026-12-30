"""Normalize the further Latin America and South Asia review releases."""
from core import *
from classify import extract
from screen_reviews import A
from get_extras import zen,med,MED
import zipfile,itertools,io
def download():
 MED['brhot']=('2w3kvrg97m',1,['tripadvisor'])
 med('brhot');zen(10073091,'lanka')
def brazil():
 with zipfile.ZipFile(RAW/'studies/brhot0.zip')as z:
  def f(n):return io.TextIOWrapper(z.open(n+'Brazil'+('Normalized' if n=='comments'else'')+'.txt'),encoding='utf-8-sig',newline='')
  with f('dates') as d,f('titles') as t,f('comments')as c,f('grades')as g:
   for j,(day,title,comment,grade) in enumerate(zip(d,t,c,g,strict=True),1):
    if day.strip():
     try:d0=dt.datetime.strptime(day.strip(),'%d/%m/%Y')
     except ValueError:d0=None
    else:d0=None
    yield j,d0,None,None,None,title.strip()+'. '+comment.strip()
def sri():
 with (RAW/'zen/lanka0.csv').open(encoding='cp1252',errors='replace',newline='')as h:
  for j,r in enumerate(csv.DictReader(h),2):
   try:d0=dt.datetime.fromisoformat(r['Published_Date'])
   except ValueError:d0=None
   try:period=dt.date.fromisoformat(r['Travel_Date']+'-01')
   except ValueError:period=None
   yield j,d0,period,r['Located_City'].strip(),r['Location_Type'].strip(),r['Title']+'. '+r['Text']
def run():
 download()
 wd=Path('tmp/studies');wd.mkdir(exist_ok=True)
 rows=[];audit=[];sample=[];seen=set()
 for k,cc,func in [('lanka_dest','LK',sri),('br_hotels','BR',brazil)]:
  cnt=collections.Counter()
  for j,pub,visit,city,kind,t in func():
   cnt['raw']+=1
   if not pub or not dt.date(1990,1,1)<=pub.date()<=dt.date(2026,12,29)or(k=='br_hotels'and pub.date()>dt.date(2018,3,20)):cnt['bad_date']+=1;continue
   tx=textnorm(t)
   if not tx.strip(' .'):cnt['blank']+=1;continue
   hh=rid(k,tx)
   if hh in seen:cnt['repeat']+=1;continue
   seen.add(hh);cnt['eligible']+=1
   if not any(A.iter(tx)):continue
   tag=extract(tx)
   if not tag:continue
   if k=='br_hotels'and not re.search(r'\b(?:cheir\w*|odores?|odor\w*|fed\w*|aroma\w*|mau[- ]?cheiro\w*|malcheiro\w*|fragr[âa]ncia\w*|smell\w*|smelt|stench|odour\w*|musty)\b',tx):continue
   no=rid(k,j)
   r=dict(record_id=no,source_id=k,observation_type='consumer_review',country=cc,location_basis='review_city'if city else'accommodation_country',
       city=city or None,place_type='visitor_destination'if k=='lanka_dest'else'short_term_lodging',native_category=kind or None)
   # Never attach the Sri Lanka server clock or a day from a visit month.
   stamp(r,pub,None,'day','review_publication');r.update(tag)
   if visit:
    if (visit.year,visit.month)<=(pub.year,pub.month)and 0<=(pub.date()-visit).days<=730:
     r.update(year=visit.year,month=visit.month,time_precision='month');flag(r,'platform_visit_month')
    else:flag(r,'candidate_month_withheld')
   if r.get('perception_location')and r.get('source_location')and r['perception_location']!=r['source_location']:
    r['perception_location']=r['source_location']=None;flag(r,'conflicting_settings_withheld')
   flag(r,'no_coordinates')
   if not city:flag(r,'country_only')
   rows.append(r);cnt['extracted']+=1
   sample.append(dict(record_id=no,source_id=k,text=tx))
  print(k,dict(cnt),flush=True);audit.append(dict(source_id=k,**cnt))
 pq.write_table(pa.Table.from_pylist(rows,schema=SCHEMA),wd/'brlk.parquet',compression='zstd')
 pq.write_table(pa.Table.from_pylist(sample),wd/'brlk_private.parquet',compression='zstd')
 (wd/'brlk_counts.json').write_text(json.dumps(audit),encoding='utf8')
if __name__=='__main__':run()
