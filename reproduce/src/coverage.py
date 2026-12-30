"""Measured coverage. Areas with no observations stay in the area file, with empty dates and zero counts."""
from common_world import *
def group_views(db):
 db.sql("""create temp view reg as select * from read_csv('release/metadata/regions.csv',all_varchar=true,header=true)""")
 db.sql("""create temp view supp as select *,case when source_id in('inat_notes','inat_fields') then 'other_nature'
 when source_id='gbif_herbarium' then 'herbarium' else 'undated_review' end as layer
 from 'release/supplements/*.parquet'""")
 db.sql("""create temp view details as select *, 'main' as layer from observations
 union all by name
 select t.*, 'world' as collection_wave, year(t.record_date)::smallint as record_year,
 month(t.record_date)::tinyint as record_month,r.country_zh,r.comparison_region,r.subregion,
 case when latitude is not null then 'coarsened_point' when city is not null then 'place_or_district'
 when area is not null then 'area_only' else 'country_only' end as spatial_scope,
 true as is_non_us,false as comparison_ok from supp t left join reg r using(country)""")
 assert not single(db,"select count(*)from supp where country is null or country in "+str(tuple(sorted(US))))
def country_stats(db):
 counts="""count(*) as main_n,
 countif(collection_wave='v1') as original_n,countif(collection_wave='world') as added_non_us,countif(collection_wave='territory_reference') as territory_references,
 countif(is_non_us) as non_us_n,
 countif(comparison_ok) as screened_n, countif(observation_type='consumer_review' and comparison_ok) as screened_review_n,
 count(distinct source_id) as source_n,
 count(distinct record_year) as years_covered,min(record_year) as first_record_year,max(record_year) as last_record_year,
 countif(latitude is not null and spatial_scope<>'zero_coordinate') as any_coordinate, countif(spatial_scope='coarsened_point') as points_excl_area_centres,
 countif(ghsl_2020>=21) as settlement_21_plus,
 countif(observation_type='consumer_review') as review_n,countif(observation_type='citizen_report') as app_n,
 countif(observation_type in ('government_service','government_case')) as government_n,
 countif(observation_type in ('community_caption','community_note')) as community_n,
 countif(observation_type='documented_account') as account_n,
 countif(observation_type='nature_note') as urban_nature_n,
 countif(observation_type='odor_patrol')as patrol_n,
 countif(odor_status='explicit_absence') as explicit_absence_n,
 countif(starts_with(odor_status,'odor_or_')) as mixed_menu_n,
 count(year) as experience_or_event_year_n,count(hour)as experience_hour_n"""
 db.sql(f"""create temp table tally as select country,{counts} from observations group by country""")
 db.sql("""create temp table supp_count as select country,count(*) as supplemental_n,
 countif(layer='other_nature') as other_nature_n,countif(layer='herbarium') as herbarium_n,
 countif(layer='undated_review') as undated_review_n from supp group by country""")
 fields=[]
 for table in ['tally','supp_count']:
  for key in db.sql('select *from '+table+' limit 0').columns:
   if key=='country':continue
   fields.append(key if key in ('first_record_year','last_record_year') else f'coalesce({key},0) as {key}')
 db.sql(f"""create temp table counts as with c as(select reg.*, {','.join(fields)} from reg
 left join tally using(country) left join supp_count using(country))
 select *,main_n+supplemental_n as extended_n,
 case when main_n=0 then 'none' when main_n<10 then '1-9' when main_n<100 then '10-99'
 when main_n<1000 then '100-999' else '1000+' end as main_size,
 case when main_n>0 then 'main' when supplemental_n>0 then 'supplement_only' else 'uncovered' end as coverage_level,
 round(100*main_n/(select count(*)from observations),6) as share_main_pct from c""")
 write_query(db,'country_coverage.csv','select *from counts order by comparison_region,main_n desc,country')
 write_query(db,'coverage_gaps.csv',"""select country,country_zh,country_en,region_zh,subregion_zh,main_n,supplemental_n,
 coverage_level,screened_n,review_n,app_n,government_n from counts where main_n<10 order by main_n,supplemental_n,country""")
 write_query(db,'region_coverage.csv',"""with g as(select comparison_region,region_zh,count(*)as codes,
 sum(original_n) as n_before,sum(added_non_us) as added,sum(territory_references) as territory_references,sum(main_n) as n_after,sum(non_us_n) as non_us,
 countif(original_n>0) as codes_before,countif(main_n>0) as codes_after,
 countif(main_n>=10) as codes_10_plus,countif(main_n>=100) as codes_100_plus,countif(main_n>=1000) as codes_1000_plus,
 countif(any_coordinate>0) as codes_mapped,countif(extended_n>0) as codes_extended,sum(supplemental_n) as supplemental_n,
 sum(any_coordinate) as mapped,sum(screened_n)as screened_n,sum(review_n)as review_n,sum(app_n)as app_n,
 sum(government_n) as government_n,sum(community_n) as community_n,sum(account_n)as account_n,sum(urban_nature_n)as urban_nature_n,sum(patrol_n)as patrol_n from counts group by 1,2
 union all select 'Unassigned','国家或地区未知',0,original_n,added_non_us,territory_references,main_n,coalesce(non_us_n,0),0,0,0,0,0,0,0,0,any_coordinate,screened_n,review_n,app_n,government_n,community_n,account_n,urban_nature_n,patrol_n from tally where country is null)
 select *,round(100*n_before/sum(n_before)over(),5) as before_pct,round(100*n_after/sum(n_after)over(),5)as after_pct,
 round(100*non_us/sum(non_us)over(),5) as non_us_pct from g order by n_after desc""")
 for file,dims in [('country_by_source','country,country_zh,comparison_region,source_id,observation_type'),('country_years','country,country_zh,comparison_region,record_year'),('source_years','source_id,record_year'),('sources_summary','source_id,observation_type'),('status_counts','source_id,observation_type,odor_status')]:
  write_query(db,file+'.csv',f"""select {dims},count(*) as main_n,countif(collection_wave='world')as added_n,countif(collection_wave='territory_reference') as territory_references,
 countif(latitude is not null and spatial_scope<>'zero_coordinate')as mapped,countif(comparison_ok)as screened_n,count(distinct country)as codes,
 countif(is_non_us) as non_us,min(record_year)as earliest,max(record_year)as latest
 from observations group by all order by {dims}""")
 write_query(db,'source_layers.csv',"""select layer,source_id,observation_type,count(*) as n,count(distinct country)as codes,
 countif(collection_wave='world')as added,countif(collection_wave='territory_reference') as territory_references,countif(latitude is not null and spatial_scope<>'zero_coordinate')as mapped,min(record_year) as year_start,max(record_year) as year_end
 from details group by all order by layer,n desc""")
 write_query(db,'government_by_city_year.csv',"""select country,city,source_id,record_year,odor_status,count(*)as n,
 countif(latitude is not null and spatial_scope<>'zero_coordinate')as mapped, countif(comparison_ok)as screened_n from observations
 where observation_type in ('government_case','government_service') group by all order by 1,2,3,4,5""")
 write_query(db,'service_menus.csv',"""select source_id,country,native_category,native_detail,odor_status,count(*)as n,
 countif(comparison_ok) as screened_n from observations where observation_type='government_service'
 group by all order by 1,n desc""")
 write_query(db,'odor_counts.csv',"""select country,comparison_region,observation_type,odor_category,odor_subcategory,count(*)as primary_n,
 countif(comparison_ok) as screened_n from observations group by all order by 1,3,4,5""")
 print('coverage',db.sql("select countif(original_n>0),countif(main_n>0),countif(extended_n>0),sum(main_n),sum(added_non_us),sum(non_us_n),sum(supplemental_n),sum(any_coordinate),countif(main_n>=10),countif(main_n>=100),countif(main_n>=1000) from counts").fetchone(),flush=True)
def balance(db):
 samples=[(r['sample'],"'release/comparisons/"+r['sample']+".parquet'")for r in loadrows(COMP/'sample_definitions.csv')]
 vals=[]
 for group,query in [('v1','observations where collection_wave=\'v1\''),('world_main','observations'),('new_non_us','observations where collection_wave=\'world\''),('all_non_us','observations where is_non_us'),('all_screened_reviews',"observations where observation_type='consumer_review'and comparison_ok")]+samples:
  q=f"""with byarea as (select country,comparison_region,count(*) n from {query} group by all),
 t as (select *,sum(n)over()as all_n,sum(n)filter(country is not null)over() as assigned from byarea)
 select '{group}'as population,sum(n) as n, sum(n)filter(country is not null)as assigned_n,
 count(country) as countries_or_areas, countif(n>=10 and country is not null)as areas_10_plus,
 countif(n>=100 and country is not null)as areas_100_plus,countif(n>=1000 and country is not null)as areas_1000_plus,
 count(distinct comparison_region) as regions,coalesce(sum(n)filter(country='US'),0) as us,
 round(100*coalesce(sum(n)filter(country='US'),0)/sum(n),5) as us_pct,
 round(100*max(n)filter(country is not null)/sum(n),5)as largest_share_pct,
 round(sum((n/assigned)^2)filter(country is not null),7)as country_hhi,
 round(1/sum((n/assigned)^2)filter(country is not null),4) as effective_area_count from t"""
  vals.extend(records(db,q))
 ctocsv(S/'geographic_balance.csv',vals)
 print(vals[:2])
def booking_rates(db):
 db.sql("""create temp table b as with x as(select country,sum(eligible_reviews) as eligible_reviews
 from 'release/metadata/booking_country_crosswalk.csv' where in_scope group by 1),
 y as(select country,count(*)as n,countif(pleasantness='positive')as pos_cue,countif(pleasantness='negative')as neg_cue
 from observations where source_id='booking_com'group by 1)
 select x.country,g.country_zh,g.comparison_region,g.region_zh,2023 as publication_year,x.eligible_reviews,coalesce(y.n,0) as mentions,
 round(10000*coalesce(y.n,0)/x.eligible_reviews,4) as mentions_per_10000,coalesce(y.pos_cue,0) as positive_cue,
 coalesce(y.neg_cue,0)as negative_cue,x.eligible_reviews<1000 as small_denominator,coalesce(y.n,0)<10 as sparse_mentions
 from x left join y using(country)left join reg g using(country)""")
 print('booking',db.sql('select count(*),count(country),sum(eligible_reviews),sum(mentions),countif(mentions>0) from b').fetchall(),flush=True)
 assert db.sql('select sum(eligible_reviews),sum(mentions)from b').fetchone()==(1623921,29990)
 write_query(db,'booking_2023_rates.csv','select * from b order by comparison_region,eligible_reviews desc,country')
 write_query(db,'booking_2023_region_rates.csv',"""select comparison_region,region_zh,count(*) as areas,countif(mentions>0)as nonzero_areas,
 sum(eligible_reviews)as eligible_reviews,sum(mentions)as mentions,round(10000*sum(mentions)/sum(eligible_reviews),4)as pooled_per_10000,
 round(avg(10000*mentions/eligible_reviews)filter(not small_denominator),4)as equal_country_per_10000_above_threshold,
 countif(not small_denominator)as areas_above_threshold from b group by all order by 1""")
def run():
 db=conn(True,325);db.sql('set threads=1')
 group_views(db)
 country_stats(db);balance(db);booking_rates(db)
 if '--no-extended' not in sys.argv:
  outpq(db,OUT/'extended_evidence.parquet','select * from details')
  print('all evidence written',flush=True)
 db.close()
if __name__=='__main__':run()
