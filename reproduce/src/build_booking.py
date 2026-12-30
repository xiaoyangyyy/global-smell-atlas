"""Booking.com country-only review evidence. Publication year and check-in month remain separate."""
from core import *
from classify import extract
import gzip,pycountry
US={'US','GU','AS','VI','PR','UM','MP'}
MAP={'Turkey':'TR','Korea, South':'KR','Macedonia':'MK','Northern Cyprus':'CY','Kosovo':'XK','Macau':'MO','Swaziland':'SZ','Saint Martin':'MF','Bonaire, Saint Eustatius and Saba':'BQ','Palestine':'PS','Reunion':'RE','Cape Verde':'CV',"Cote d'Ivoire":'CI','Taiwan':'TW','Hong Kong':'HK','United States of America':'US','China':'CN','United Kingdom':'GB','Georgia':'GE','Korea':'KR'}
def cc(s):
 if s in MAP:return MAP[s]
 return pycountry.countries.lookup(s).alpha_2
def booking():
 q=json.loads(Path('tmp/booking.json').read_bytes());lookup={k:cc(k)for k in q['countries']}
 assert lookup.get('United States of America')=='US'
 out=Path('tmp/booking_rows');out.mkdir(exist_ok=True,parents=True)
 data=[];refs=[];total=collections.Counter()
 with gzip.open('tmp/book_candidates.jsonl.gz','rt',encoding='utf8')as f:
  for s in f:
   no,raw,mo,kind,ski,beach,center,file,pos,texts=json.loads(s)
   country=lookup[raw]
   if country in US:continue
   total[country]+=1
   content='. '.join(texts)
   tags=extract(content)
   if not tags:continue
   rid0=rid('bk',no)
   r=dict(record_id=rid0,source_id='booking_com',observation_type='consumer_review',country=country,city=None,area=None,
   location_basis='accommodation_country',place_type='short_term_lodging',native_category=kind or None,record_precision='year',date_basis='review_publication_year')
   r.update(tags)
   flag(r,'no_coordinates');flag(r,'country_only');flag(r,'checkin_month_only')
   if r['source_location']and r['perception_location']and r['source_location']!=r['perception_location']:flag(r,'setting_pair_pending')
   if not r.get('time_of_day'):r['time_precision']='unknown'
   data.append(r)
   refs.append(dict(record_id=rid0,source_country=raw,country=country,publication_year=2023,checkin_month=int(mo),accommodation_type=kind,location_is_ski=ski,location_is_beach=beach,location_is_city_center=center,split=file))
 assert len(data)==len(set(x['record_id']for x in data))
 pq.write_table(pa.Table.from_pylist(data,schema=SCHEMA),out/'booking.parquet',compression='zstd')
 ctocsv(out/'additional.csv',refs)
 ctocsv(out/'crosswalk.csv',[dict(source_country=a,country=b,eligible_reviews=q['countries'][a],in_scope=b not in US)for a,b in sorted(lookup.items())])
 hits=collections.Counter(x['country']for x in data)
 print('Source regions',len(q['countries']),'eligible non-US',sum(v for k,v in q['countries'].items()if lookup[k]not in US),'candidates',total.total(),'hits',len(data),'codes',len(hits),'pairs',sum('setting_pair_pending'in x['quality_flags']for x in data))
 print(hits.most_common(15),collections.Counter(r['evidence_language']for r in data).most_common(10))
if __name__=='__main__':booking()
