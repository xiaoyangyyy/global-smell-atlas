"""Additional CC BY 4.0 review archives. Do not substitute capture date for review date."""
from core import *
from classify import extract
from ontology import put
from build_booking import US,cc,MAP
import gzip,openpyxl
MAP.update({'United Kingdom (UK)':'GB','The Netherlands':'NL','Russia':'RU','Republic of Macedonia':'MK','South Korea':'KR'})
# Context-reviewed signals from the source review IDs. Toponyms and names are not odor evidence.
BD={2008:'unspecified',5022:'food_other',9053:'damp_stale',11049:'unspecified',12067:'tobacco',17022:'food_other',17083:'food_preparation',20027:'toilet_bathroom',27015:'cannabis',27016:'toilet_bathroom'}
SA={15:'mould_musty',108:'smoke_burning',141:'unknown_foul',424:'flower',589:'animal',593:'unknown_foul',597:'unknown_foul',602:'animal',604:'animal',657:'unspecified',682:'unspecified',713:'animal',791:'unknown_foul',869:'sewage_drain',1035:'toilet_bathroom',1278:'unknown_foul',1304:'unspecified',1349:'unknown_foul',1723:'unspecified',2125:'unknown_foul',2976:'unspecified',3028:'sewage_drain'}
CAFE={177:'unspecified',227:'unspecified',242:'unknown_foul',249:'unknown_foul',267:'damp_stale',294:'damp_stale',469:'unknown_foul',790:'bakery',1188:'coffee',1222:'coffee',2029:'coffee',2358:'unspecified',2363:'unknown_foul',2416:'textile',2594:'unknown_foul',2806:'coffee'}
def direct(label,lang,valence=None,place=None):
 v=dict(odor_status='text_mention',pleasantness=valence,perception_location=place,extraction_rule='local_review_context',evidence_language=lang,time_precision='unknown')
 if label in ('unspecified','unknown_foul'):flag(v,'no_specific_odor_term')
 return put(v,[label])
def run():
 seen=set();cooked=[];other=[];facts=[];private=[];skips=collections.Counter()
 def add(key,country,city,ident,content,day=None,part=None,tag=None,place='short_term_lodging',stay=None,native=None,srczone=None,area=None):
  assert country not in US
  unique=(country,rid('text',textnorm(content)))
  if unique in seen:skips[key]+=1;return
  res=tag if tag is not None else extract(content)
  if not res:return
  seen.add(unique)
  rec=rid(key,ident)
  r=dict(record_id=rec,source_id=key,country=country,city=city,area=area,location_basis='review_city'if city else('review_region'if area else'accommodation_country'),
   place_type=place,observation_type='consumer_review',native_category=native)
  if day:
   if type(day)==dt.date:day=dt.datetime.combine(day,dt.time.min)
   assert day.date()<=dt.date(2026,12,29),day
   stamp(r,day,srczone,'second' if srczone else 'day','review_publication',day.astimezone(UTC)if srczone else None)
  elif part:
   r.update(record_precision='month',date_basis='review_month_as_published')
  else:r.update(record_precision='unknown',date_basis='undated_review')
  r.update(res);flag(r,'no_coordinates')
  if not city and not area:flag(r,'country_only')
  if r.get('source_location')and r.get('perception_location')and r['source_location']!=r['perception_location']:flag(r,'setting_pair_pending')
  if stay:
   if (stay.year,stay.month)<=(day.year,day.month) and (day.date()-stay).days<=730:
    r.update(year=stay.year,month=stay.month,time_precision='month');flag(r,'platform_stay_month')
   else:flag(r,'candidate_month_withheld')
  if part:flag(r,'month_only_source')
  if not day and not part:flag(r,'undated_source')
  if key=='bantabsa'and int(ident[3:])in (5022,17022):flag(r,'food_item_odor')
  if key=='riyadh_cafes'and ident in (790,1188,1222,2029,2806):flag(r,'food_item_odor')
  (cooked if day or part else other).append(r)
  facts.append(dict(record_id=rec,source_id=key,record_year=day.year if day else part.year if part else None,record_month=day.month if day else part.month if part else None,stay_year=r.get('year'),stay_month=r.get('month'),date_basis=r['date_basis']))
  private.append(dict(record_id=rec,text=content,source_id=key))
 def dct(k):
  with (RAW/('studies/'+k+'.csv')).open(encoding='utf-8-sig',newline='')as fp:yield from csv.DictReader(fp)
 def fmt(s,pat):return dt.datetime.strptime(s.strip(),pat).date()
 for j,v in enumerate(dct('africa0'),1):
  name={'Capetown':'Cape Town','Quarzazate':'Ouarzazate'}.get(v['Place'],v['Place'])
  country=cc(v['Country'])
  add('africa_dest',country,None if name=='Zanzibar Island' else name,j,v['Review'],part=fmt(v['Date'][:3]+v['Date'][-3:],'%b-%y'),place='visitor_destination',area=name if name=='Zanzibar Island' else None)
 for v in dct('bengali0'):
  no=int(v['review_id'][3:])
  if no not in BD:continue
  tag=direct(BD[no],'bn','negative'if no in (5022,17022)else None,'indoor'if no in (2008,11049,12067,20027,27016)else None)
  if no==27015:tag.update(time_precision='daypart_only',time_of_day='night')
  add('bantabsa','BD',v['location_city'],v['review_id'],v['review_text'],day=dt.datetime.fromisoformat(v['datetime']),tag=tag,srczone='UTC+06:00')
 for j,v in enumerate(dct('oman0'),1):
  day=fmt(v['Published Date'],'%d/%m/%Y')
  stay=fmt(v['Stay Date'],'%d/%m/%Y') if v['Stay Date']else None
  add('salalah_om','OM','Salalah',j,(v['Review Title']or'')+'. '+(v['Review Text']or''),day=day,stay=stay)
 for line in gzip.open('tmp/webis-candidates.jsonl.gz','rt',encoding='utf-8'):
  v=json.loads(line);loc=v['location']
  label=loc.get('country')
  if not label or label=='Caribbean':continue
  code=cc(label)
  if code in US:continue
  city=loc.get('city')
  day=fmt(v['date'],'%B %d, %Y')
  add('webis_2014',code,city or None,v['id'],v['text'],day=day)
 # Undated sources stay outside the longitudinal master.
 for j,v in enumerate((RAW/'studies/indonesia1.jsonl').open(encoding='utf8')):
  v=json.loads(v);add('indo_hotel','ID',v['city'].title(),v['review_id'],v['text'])
 for fn,area in [('india0','Periyar Tiger Reserve'),('india1','Taj Mahal')]:
  for j,v in enumerate(dct(fn),1):
   add('in_attractions','IN','Agra'if fn=='india1'else None,fn+str(j),v['Title']+'. '+v['Reviews'],area=area,place='visitor_destination')
 for fn,custom in [('saudi1',SA),('cafe0',CAFE)]:
  book=openpyxl.load_workbook(RAW/('zen/'+fn+'.xlsx'),read_only=True,data_only=True)
  for n,v in enumerate(book.active.values,1):
   if n not in custom:continue
   if fn=='saudi1':
    tag=direct(SA[n],'ar','positive'if n in (424,1304,1723)else'negative'if n in (15,141,593,597,604,791,1278,1349,2125)else None,'indoor'if n in (1035,1723)else None)
    add('saudi_sites','SA',str(v[2]).strip(),n,str(v[1]),tag=tag,place='visitor_destination')
   else:
    tag=direct(CAFE[n],'ar','positive'if n in (177,2029,2806)else'negative'if n in (242,249,267,469,790,2363,2594)else None,'indoor'if n in (294,2363)else None)
    add('riyadh_cafes','SA','Riyadh',n,str(v[0]),tag=tag,place='cafe')
  book.close()
 wd=Path('tmp/studies');wd.mkdir(exist_ok=True)
 for name,rows in [('dated',cooked),('undated',other)]:
  assert len(set(r['record_id']for r in rows))==len(rows)
  print(name,len(rows),collections.Counter(r['source_id']for r in rows),collections.Counter(r['country']for r in rows).most_common(9))
  pq.write_table(pa.Table.from_pylist(rows,schema=SCHEMA),wd/(name+'.parquet'),compression='zstd')
 ctocsv(wd/'records.csv',facts)
 pq.write_table(pa.Table.from_pylist(private),wd/'notes.parquet',compression='zstd')
 print('omitted duplicate texts',skips)
if __name__=='__main__':run()
