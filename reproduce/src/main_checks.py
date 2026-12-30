"""Run high-volume consistency checks, including type-aware CSV round trips, using DuckDB."""
from common_world import *
from urllib.parse import urlsplit
def run():
 d=conn(True,440)
 d.sql("set threads=1")
 d.sql("set preserve_insertion_order=true")
 stats={}
 def logcheck(k,v):
  print(k,str(v)[:178],flush=True)
  stats[k]=v
 def must(k,q,value=0):
  n=single(d,q)
  assert n==value,(k,n,value)
  logcheck(k,n)
 def assert_equal(k,va,vb):
  if va!=vb:
   print(k,'unexpected',str(va)[:395],str(vb)[:395],flush=True)
   raise ValueError(k)
  logcheck(k,True)
 metadata=records(d,"""select count(*)as n,count(distinct country)as countries,count(distinct country)filter(latitude is not null) as countries_with_coords,
 countif(country is null)as unassigned, countif(country='US')as US_rows,countif(country='PR')as PR_rows,countif(is_non_us)as non_us_rows,count(distinct country)filter(is_non_us)as non_us_codes,
 countif(collection_wave='world')as added_rows,countif(collection_wave='territory_reference')as territory_references,countif(collection_wave='v1')as original_rows,
 count(distinct source_id)as main_sources,count(latitude)as raw_coordinate_pair,countif(latitude is not null and spatial_scope<>'zero_coordinate')as mapped,countif(spatial_scope='zero_coordinate') as invalid_coordinate_pairs,countif(spatial_scope='coarsened_point') as coarsened_points,
 countif(ghsl_2020>=21)as settlement_points,countif(comparison_ok)as screened_n,countif(comparison_ok and observation_type='consumer_review')as screened_reviews,
 count(year)as event_years,count(hour)as event_hours,min(record_date)as first_day,max(record_date)as last_day,
 min(record_year) as first_year,max(record_year) as last_year,countif(odor_status='explicit_absence')as explicit_absence,
 countif(starts_with(odor_status,'odor_or_'))as mixed_options
 from observations""")[0]
 logcheck('main',metadata)
 assert metadata['n']==1125151 and metadata['added_rows']==245988 and metadata['non_us_rows']==684194 and metadata['territory_references']==5
 must('bad_times_locations',"""select count(*)from observations where (latitude is null)<>(longitude is null) or abs(latitude)>90 or abs(longitude)>180
 or (abs(latitude)+abs(longitude)=0 and(spatial_scope<>'zero_coordinate' or comparison_ok or ghsl_2020 is not null or country is not null)) or country_zh is null and country is not null or record_year is null or record_year not between 1944 and 2026
 or record_date>'2026-12-30' or record_month not between 1 and 12 or year>record_year or (year=record_year and month>record_month)
 or (checkin_month is not null and (year is not null or month is not null or checkin_month not between 1 and 12))
 or (record_date is not null and(year(record_date)<>record_year or month(record_date)<>record_month))
 or (record_date is null and record_precision not in ('month','year')) or hour not between 0 and 23
 or ghsl_2020 not in(10,11,12,13,21,22,23,30)or (ghsl_2020 is not null and (latitude is null or location_basis='neighbourhood_center'))
 or (observation_type='nature_note'and coalesce(ghsl_2020,0)<21)
 or (collection_wave='world' and is_non_us is distinct from true)
 or (collection_wave='territory_reference' and (is_non_us is distinct from false or country not in ('GU','AS','UM','VI','MP') or source_id<>'published_accounts'))
 or (source_id='booking_com'and(latitude is not null or review_date is not null or record_date is not null or record_year<>2023))
 or (comparison_ok and(odor_subcategory='no_odor'or observation_type='nature_note' or starts_with(odor_status,'odor_or_')or repeated_wording))
 or comparison_ok is null or record_id is null or source_id is null or extraction_confidence is not null""")
 must('routinely_collected_areas',"select count(distinct country) from observations where source_id<>'published_accounts'",181)
 must('coverage_records_excluded_from_comparisons',"select count(*)from observations where source_id='published_accounts'and not comparison_ok and latitude is null and year is null",69)
 must('zero_coordinate_excluded',"select count(*) from observations where spatial_scope='zero_coordinate' and abs(latitude)+abs(longitude)=0",2)
 must('measured_patrol_records',"select count(*)from observations where observation_type='odor_patrol' and year is not null and comparison_ok=false and latitude is null",3955)
 must('bad_codes',"select count(*)from observations where country not in (select country from read_csv('release/metadata/regions.csv',all_varchar=true))")
 must('bad_non_us',f"select count(*)from observations where is_non_us is distinct from (country not in {tuple(sorted(US))})")
 must('duplicate_main_ids','select count(*)-count(distinct record_id)from observations')
 top=OUT/'all_observations.parquet'
 cols=d.sql("select * from observations limit 0").columns
 types=d.sql("select * from observations limit 0").types
 assert len(cols)==55 and cols[:43]==F
 def fingerprint(q,names):
  arg=','.join('"'+c+'"'for c in names)
  return d.sql(f'select source_id,count(*),sum(hash({arg})),bit_xor(hash({arg}))from {q} group by 1 order by 1').fetchall()
 labels='{' + ','.join("'"+n+"':'"+str(t)+"'"for n,t in zip(cols,types)) + '}'
 orig_shards=list((V1/'observations').glob('*.parquet'))
 assert len(orig_shards)==9
 orig_digest={p.name:sha(p)for p in orig_shards}
 assert all(sha(OUT/'observations'/('v1_'+k))==v for k,v in orig_digest.items())
 logcheck('v1_original_shards_byte_equal',len(orig_digest))
 assert_equal('original_43_columns_by_source',fingerprint("'release/observations/v1_*.parquet'",F),fingerprint("observations where collection_wave='v1'",F))
 assert_equal('new_shards_by_source',fingerprint("'release/observations/*.parquet'",F),fingerprint('observations',F))
 base=fingerprint('observations',cols)
 for key,condition in [('new_non_us',"collection_wave='world'"),('non_us_observations','is_non_us'),('all_observations','true')]:
  q=f"'release/{key}.parquet'"
  test=fingerprint(q,cols) if key!='all_observations'else base
  if condition!='true':assert_equal(key+'_matches_filter',test,fingerprint('observations where '+condition,cols))
  f=OUT/(key+'.csv')
  if not f.exists():continue
  with f.open('r',encoding='utf-8-sig',newline='')as fh:assert next(csv.reader(fh))==cols
  csvq=f"read_csv('{f.as_posix()}',auto_detect=false,header=true,columns={labels},quote='\"',escape='\"',delim=',',nullstr='',parallel=false,strict_mode=true)"
  assert_equal(key+'_csv_55_fields_by_source',test,fingerprint(csvq,cols))
 d.sql("create view ext as select * from 'release/extended_evidence.parquet'")
 must('duplicate_extended_ids','select count(*)-count(distinct record_id)from ext')
 assert_equal('extended_main_match',base,fingerprint("ext where layer='main'",cols))
 assert_equal('extended_supplement_match',fingerprint("'release/supplements/*.parquet'",F),fingerprint("ext where layer<>'main'",F))
 must('undated_leaks',"select count(*)from ext where (record_year is null)<>(layer='undated_review') or (layer<>'main' and(comparison_ok or not is_non_us))")
 logcheck('extended',records(d,'select count(*)as n,count(distinct country)as country_codes,min(record_date)as first_day,max(record_date)as last_day from ext')[0])
 z=loadrows(S/'country_coverage.csv')
 assert len(z)==250
 assert sum(int(i['main_n'])for i in z)==metadata['n']-metadata['unassigned']
 assert sum(int(i['added_non_us'])for i in z)==metadata['added_rows']
 assert sum(int(i['non_us_n'])for i in z)==metadata['non_us_rows']
 assert sum(int(i['main_n'])>0 for i in z)==250
 assert sum(int(i['extended_n'])>0 for i in z)==250
 logcheck('geographic_coverage_checked',True)
 jwrite(M/'main_checks.json',stats)
 d.close()
if __name__=='__main__':run()
