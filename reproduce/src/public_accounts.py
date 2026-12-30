"""One auditable report per previously absent area, using dated source material. Never infer coordinates or compare events with visits."""
from common_world import *
from ontology import put
from urllib.parse import urlparse
def accounts():
 data=js('src/public_accounts.json')
 out=[];refs=[];dates=[]
 assert len({s['country']for s in data})==len({s['url']for s in data})==len(data)
 table=area_map()
 for z in sorted(data,key=lambda x:x['country']):
  cc=z['country'];u=z['url']
  assert cc not in {'US','PR'} and cc in table and (z['city']or z['area']) and urlparse(u).scheme in ('http','https')
  uid=rid('pub',cc,u)
  t=z['date'];tokens=list(map(int,t.split('-')))
  grade={1:'year',2:'month',3:'day'}[len(tokens)]
  date=dt.date.fromisoformat(t) if len(t)==10 else None
  kind=z['kind']
  basis={'agency_update':'agency_data_cutoff','memoir':'recalled_period','travel_period':'journal_period','project_document':'document_submitted','historical_publication':'historical_publication'}.get(kind,'account_publication')
  lab=z['labels'].split('+')
  r=dict(source_id='published_accounts',record_id=uid,observation_type='documented_account',country=cc,city=z['city'],area=z['area'],
   location_basis='reported_area',place_type=z['place_type'],record_date=date,date_basis=basis,record_precision=grade,time_precision='unknown',
   odor_status='documented_mention',extraction_rule='document_review',evidence_language=z['lang'],quality_flags='curated_coverage|no_coordinates')
  put(r,lab)
  out.append(r)
  dates.append(dict(record_id=uid,record_year=tokens[0],record_month=tokens[1]if len(tokens)>1 else None))
  refs.append(dict(record_id=uid,country=cc,country_zh=table[cc]['country_zh'],comparison_region=table[cc]['comparison_region'],city=z['city'],area=z['area'],
   place_type=z['place_type'],account_period=t,precision=grade,date_basis=basis,source_kind=kind,evidence_language=z['lang'],odor_category=r['odor_category'],odor_subcategory=lab[0],additional_odors='|'.join(lab[1:]),
   evidence_summary_zh=z['summary'],source_credit=z['outlet'],source_url=u,checked_utc='2026-12-30'))
 n=export(out,'published_accounts')
 ctocsv(M/'account_periods.csv',dates)
 ctocsv(M/'published_accounts.csv',refs)
 print('periods',collections.Counter(x['precision']for x in refs),collections.Counter(x['comparison_region']for x in refs))
 return n
if __name__=='__main__':accounts()
