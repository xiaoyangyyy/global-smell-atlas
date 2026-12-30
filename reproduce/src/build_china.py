"""Structure factual references in selected case tables, without complainants, addresses, or narrative."""
from core import *
from ontology import put
def read(k):
 with Path('src',k).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def china():
 pages=read('china_sources.csv')
 assert len(pages)==len(set(p['url']for p in pages))
 idx={x['page']:x for x in pages}
 rows=[];refs=[];seen=set()
 for v in read('china_cases.csv'):
  key=v['page'];code=v['code'];topic=v['nearby_term']
  assert code not in seen
  seen.add(code)
  assert re.fullmatch(r'[DX][23](?:SD|SH|FJ|HA)20\d{10}',code)
  d=dt.datetime.strptime(code[4:12],'%Y%m%d')
  city={'FJ':'福州市','SH':'上海市','HA':'郑州市','SD':'临沂市'}[code[2:4]]
  area=v['administrative_area']
  if area=='登封市':city=area
  keyid=rid('cn',code)
  r=dict(record_id=keyid,source_id='cn_inspection_more',observation_type='government_case',country='CN',city=city,area=area,location_basis='case_administrative_area',place_type=None,odor_status='odor_text_case',verification=v['verification']or None,extraction_rule='complaint_column_terms',evidence_language='zh',quality_flags='selected_batches|case_wide_finding|no_coordinates')
  stamp(r,d,None,'day','case_code_date')
  put(r,[topic])
  if topic!='unspecified':flag(r,'nearby_term_only')
  rows.append(r)
  refs.append(dict(record_id=keyid,batch=key,source_row=v['row'],url=idx[key]['url']))
 cnt=collections.Counter(v['batch']for v in refs);assert all(cnt[k]==int(v['selected'])for k,v in idx.items())
 ctocsv(OUT/'metadata/china_case_sources.csv',pages)
 ctocsv(OUT/'metadata/china_additional_references.csv',refs)
 return rows
if __name__=='__main__':
 rows=china();export(rows,'cn_inspection_more')
 print(collections.Counter(x['city']for x in rows),collections.Counter(x['verification']for x in rows))
