"""Small examples, audit codes and release-specific coverage summaries."""
from core import *
from baseline import conn
from dictionaries import write_query
def run():
 db=conn();m=OUT/'metadata';s=OUT/'statistics'
 descriptors=[
 ('outside_or_opening_to_indoor','描述来自室外或经窗、门、通风等通道传入室内。不能据此定位排放源。'),
 ('other_premises_to_indoor','描述在室内闻到邻近营业场所、住户或其他空间的气味，室内可包括公用走廊。来源环境留空。'),
 ('noticeable_outside_premises','描述在相关房间或场所以外也能闻到。区域边界不明确，不能据此推断向户外排放。'),
 ('indoor_no_clear_link','有室内气味描述，缺乏从外部传入的明确关系。'),
 ('outdoor_no_clear_link','有露台、街道等户外气味描述，缺乏可用的跨空间关系。'),
 ('external_reference_only','提到外部场所或相对位置，无法判定感知者所处环境。'),
 ('mixed_or_uncertain','多个场景或线索冲突，环境字段按保守口径留空。'),
 ('no_direct_perception','否定、设备需求、推测等，不支持直接感知，已从明细剔除。')]
 with (m/'setting_decisions.csv').open(encoding='utf-8-sig')as f:counts=collections.Counter(v['context_decision'] for v in csv.DictReader(f))
 assert set(counts)==set(dict(descriptors))
 ctocsv(m/'setting_codes.csv',[dict(context_decision=k,candidates=counts[k],meaning_zh=v) for k,v in descriptors])
 # Four per source, plus examples of how dates and settings are coded in lodging reviews.
 criteria=["source_id='inside_airbnb' and year is not null","source_id='inside_airbnb' and contains(quality_flags,'outside_or_opening')",
 "source_id='inside_airbnb' and contains(quality_flags,'nearby_premises') and odor_category='cooking'",
 "source_id='inside_airbnb' and odor_subcategory='barbecue_smoke' and evidence_language='zh'"]
 sample=[]
 for pred in criteria:
  x=db.sql('select * from observations where '+pred+' order by record_id limit 1').fetchone()
  if x and x not in sample:sample.append(x)
 for k, in db.sql('select distinct source_id from observations order by source_id').fetchall():
  rows=db.sql("select * from observations where source_id=? order by record_id limit 4",params=[k]).fetchall()
  sample.extend(r for r in rows if r not in sample)
 data=[dict(zip(F,r))for r in sample]
 assert 36<=len(data)<=40
 ctocsv(OUT/'sample.csv',data)
 with (OUT/'sample.jsonl').open('w',encoding='utf8',newline='\n')as f:
  for v in data:f.write(json.dumps(v,ensure_ascii=False,default=lambda x:x.isoformat(),allow_nan=False)+'\n')
 log('sample',f'{len(data)} actual rows')
 write_query(db,'government_by_city_year.csv',"""select source_id,country,city,case when city is null then area else null end as area_if_no_city,date_basis,year(record_date) as record_year,odor_status,
 count(*) as records,count(latitude) as has_point,countif(coalesce(quality_flags,'') like '%area_center%') as neighbourhood_level,
 countif(coalesce(quality_flags,'') like '%cancelled_request%') as cancellations,
 countif(coalesce(quality_flags,'') like '%food_item_odor%') as food_item_records
 from observations where observation_type in ('government_service','government_case') group by all order by 1,2,3,4,6,7""")
 if (OUT/'history/olfactory_place_mentions.csv').exists():
  q=db.sql("""select collection,language,country,count(*) as mentions,count(distinct source_document_id) as documents,count(distinct geonames_id) as city_references,
   min(document_year) as first_source_year,max(document_year) as last_source_year
   from read_csv_auto('release/history/olfactory_place_mentions.csv') group by all order by 1,2,3""")
  ctocsv(OUT/'history/coverage.csv',(dict(zip(q.columns,row))for row in q.fetchall()))
 db.close()
if __name__=='__main__':run()
