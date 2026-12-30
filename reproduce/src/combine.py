"""World table. Preserve all original fields; append time, resolution, and eligibility columns."""
from common_world import *
from world_geo import dictionary
import numpy as np
USA_SQL="("+','.join(repr(k)for k in sorted(US))+")"
RISKY='possible_test|scale_presence_disagree|source_unverified|cancelled_request|region_point_mismatch|food_item_odor|repeated_signature|repeated_source_id|negation_in_description|outside_file_period'
def collect_grid(db):
 # Count distinct public coordinates before raster sampling. Administrative area centres are deliberately excluded.
 xy=db.sql("""select distinct latitude,longitude from shards where latitude is not null and location_basis<>'neighbourhood_center'
 order by 1,2""").fetchnumpy()
 xx=urban_class(xy['latitude'],xy['longitude'])
 p=pa.table(dict(latitude=xy['latitude'],longitude=xy['longitude'],ghsl_2020=pa.array(xx,mask=(xx==0))))
 pq.write_table(p,'tmp/urban.parquet',compression='zstd')
 print('Coordinates classified',len(xx),flush=True)
def run():
 dictionary()
 v1=sorted((V1/'observations').glob('*.parquet'))
 assert len(v1)==9
 for path in v1:shutil.copyfile(path,OUT/'observations'/('v1_'+path.name))
 db=conn(False,520)
 db.sql("""create view shards as select *exclude(filename),
 case when regexp_matches(replace(filename,chr(92),'/'),'/v1_[^/]+$') then 'v1' when source_id='published_accounts' and country in ('GU','AS','UM','VI','MP') then 'territory_reference' else 'world' end collection_wave
 from read_parquet('release/observations/*.parquet',filename=true)""")
 assert single(db,"select count(*)from shards where collection_wave='v1'")==879158
 assert single(db,"select count(*)from shards where collection_wave='territory_reference'")==5
 assert single(db,f"select count(*)from shards where collection_wave='world'and(country is null or country in {USA_SQL})")==0
 if '--reuse-grid'not in sys.argv:collect_grid(db)
 risk=loadrows(M/'review_text_risk.csv')
 dupes={r['record_id']for r in risk if r['repeated_review']=='true'or r['repeated_context']=='true'}
 db.register('texts_risk',pa.table({'record_id':pa.array(sorted(dupes),type=pa.string())}))
 db.sql("create temp table reg as select country,country_zh,comparison_region,subregion from read_csv('release/metadata/regions.csv',header=true,all_varchar=true)")
 db.sql("create temp table book as select record_id,publication_year::smallint as publication_year,checkin_month::tinyint as checkin from 'release/metadata/booking_context.csv'")
 db.sql("create temp table period as select record_id, record_year::smallint as period_y,record_month::tinyint as period_m from 'release/metadata/study_periods.csv' union all select record_id,record_year::smallint,record_month::tinyint from 'release/metadata/account_periods.csv'")
 db.sql(f"""create view expanded as select t.*,
 coalesce(year(t.record_date),b.publication_year,d.period_y)::smallint record_year,
 coalesce(month(t.record_date),d.period_m)::tinyint record_month,
 b.checkin::tinyint checkin_month,
 g.country_zh,g.comparison_region,g.subregion,
 case when t.location_basis='neighbourhood_center'or(t.latitude=0 and t.longitude=0)then null else u.ghsl_2020 end as ghsl_2020,
 case when abs(t.latitude)+abs(t.longitude)=0 then 'zero_coordinate'
      when t.latitude is not null and t.location_basis='neighbourhood_center' then 'area_centre'
      when t.latitude is not null then 'coarsened_point'
      when t.city is not null then 'place_or_district'
      when t.area is not null then 'area_only' else 'country_only' end as spatial_scope,
 t.country not in {USA_SQL} as is_non_us,
 a.record_id is not null repeated_wording,
 (t.country is not null and g.comparison_region is not null and g.comparison_region<>'Antarctica'
 and t.odor_status in ('reported','text_mention','odor_text_case','odor_menu')
 and t.observation_type<>'nature_note' and t.odor_subcategory<>'no_odor'
 and not regexp_matches(coalesce(t.quality_flags,''),'{RISKY}')
 and coalesce(t.verification,'')not in ('不属实','INDEFERIDA','Cancelled','CANCELADA','Annulée')
 and a.record_id is null) as comparison_ok
 from shards t left join reg g on t.country=g.country
 left join 'tmp/urban.parquet' u on t.latitude=u.latitude and t.longitude=u.longitude
 left join book b on t.record_id=b.record_id
 left join period d on t.record_id=d.record_id
 left join texts_risk a on t.record_id=a.record_id""")
 db.sql('set threads=1')
 assert 'BLOCKWISE_NL_JOIN'not in db.sql('explain select * from expanded').fetchone()[1]
 outpq(db,OUT/'all_observations.parquet','select * from expanded')
 db.sql("create view observations as select *from 'release/all_observations.parquet'")
 assert single(db,"select count(*)from observations where record_year is null or(country is not null and country_zh is null)")==0
 assert single(db,"select count(*)from observations where source_id='inat_notes'and coalesce(ghsl_2020,0)<21")==0
 db.sql('set preserve_insertion_order=true')
 for prefix,where in [('non_us_observations','is_non_us'),('new_non_us',"collection_wave='world'")]:
  outpq(db,OUT/(prefix+'.parquet'),"select *from observations where "+where)
 for f in ['all_observations','non_us_observations']:
  write_query(db,OUT/(f+'.csv'),f"select * from 'release/{f}.parquet'")
 print(db.sql("select collection_wave,count(*),count(distinct country),count(latitude),count(distinct country)filter(latitude is not null),sum(comparison_ok),min(record_year),max(record_year)from observations group by 1").fetchall())
 print(db.sql("select count(*),count(distinct country),count(distinct country)filter(comparison_ok),count(distinct country)filter(latitude is not null),sum(comparison_ok) from observations").fetchone())
 db.close()
if __name__=='__main__':run()
