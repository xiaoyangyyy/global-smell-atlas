"""Reassemble World core/subsets offline from observation shards and public metadata.
Usage: python reproduce/rebuild_master.py [--out NEW_FOLDER]
Python 3.11+ and DuckDB 1.4.2. No raw text, GHSL raster, network or external credentials needed.
"""
import os,tempfile,argparse
from pathlib import Path
import duckdb
ROOT=Path(__file__).resolve().parents[1]
US={'US','GU','AS','VI','PR','UM','MP'}
USA_SQL="("+','.join(repr(k)for k in sorted(US))+")"
RISKY='possible_test|scale_presence_disagree|source_unverified|cancelled_request|region_point_mismatch|food_item_odor|repeated_signature|repeated_source_id|negation_in_description|outside_file_period'

def single(db,q):
 return db.sql(q).fetchone()[0]
def group_views(db):
 db.sql("""create temp view reg as select * from read_csv('metadata/regions.csv',all_varchar=true,header=true)""")
 db.sql("""create temp view supp as select *,case when source_id in('inat_notes','inat_fields') then 'other_nature'
 when source_id='gbif_herbarium' then 'herbarium' else 'undated_review' end as layer
 from 'supplements/*.parquet'""")
 db.sql("""create temp view details as select *, 'main' as layer from observations
 union all by name
 select t.*, 'world' as collection_wave, year(t.record_date)::smallint as record_year,
 month(t.record_date)::tinyint as record_month,r.country_zh,r.comparison_region,r.subregion,
 case when latitude is not null then 'coarsened_point' when city is not null then 'place_or_district'
 when area is not null then 'area_only' else 'country_only' end as spatial_scope,
 true as is_non_us,false as comparison_ok from supp t left join reg r using(country)""")
 assert not single(db,"select count(*)from supp where country is null or country in "+str(tuple(sorted(US))))

def build(work):
 os.chdir(ROOT)
 wd=Path(work).resolve().as_posix()
 if "'"in wd:raise ValueError('Select a work directory that has no apostrophe.')
 db=duckdb.connect()
 db.sql(f"""SET TimeZone='UTC';SET memory_limit='420MB'; SET threads=1; SET preserve_insertion_order=false; SET temp_directory='{wd}/spill'""")
 db.sql("""create view shards as select *exclude(filename),
 case when regexp_matches(replace(filename,chr(92),'/'),'(^|/)v1_[^/]+$') then 'v1' when source_id='published_accounts' and country in ('GU','AS','UM','VI','MP') then 'territory_reference' else 'world' end collection_wave
 from read_parquet('observations/*.parquet',filename=true)""")
 assert single(db,"select count(*)from shards where collection_wave='v1'")==879158
 assert single(db,"select count(*)from shards where collection_wave='territory_reference'")==5
 assert single(db,f"select count(*)from shards where collection_wave='world'and(country is null or country in {USA_SQL})")==0

 db.sql("""create temp table texts_risk as select distinct record_id from read_csv('metadata/review_text_risk.csv',all_varchar=true)
 where repeated_review='true'or repeated_context='true'""")
 db.sql("create temp table reg_x as select country,country_zh,comparison_region,subregion from read_csv('metadata/regions.csv',header=true,all_varchar=true)")
 db.sql("create temp table book as select record_id,publication_year::smallint as publication_year,checkin_month::tinyint as checkin from 'metadata/booking_context.csv'")
 db.sql("create temp table period as select record_id, record_year::smallint as period_y,record_month::tinyint as period_m from 'metadata/study_periods.csv' union all select record_id,record_year::smallint,record_month::tinyint from 'metadata/account_periods.csv'")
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
 from shards t left join reg_x g on t.country=g.country
 left join 'reproduce/settlement_lookup.parquet' u on t.latitude=u.latitude and t.longitude=u.longitude
 left join book b on t.record_id=b.record_id
 left join period d on t.record_id=d.record_id
 left join texts_risk a on t.record_id=a.record_id""")

 def write(key,query):
  path=wd+'/'+key+'.parquet'
  db.sql(f"copy ({query}) to '{path}'(format parquet,compression zstd,compression_level 8,row_group_size 50000)")
  print('Rebuilt',key,flush=True)
  return path
 master=write('all_observations','select * from expanded')
 db.sql(f"create temp view observations as select * from '{master}'")
 group_views(db)
 for name,q in [('non_us_observations','select *from observations where is_non_us'),('new_non_us',"select *from observations where collection_wave='world'"),('extended_evidence','select * from details')]:
  write(name,q)
 for key in ('new_non_us','non_us_observations','all_observations','extended_evidence'):
  ref=key+'.parquet';p=wd+'/'+ref
  fields=db.sql(f"select *from '{ref}'limit 0").columns
  assert fields==db.sql(f"select *from '{p}'limit 0").columns
  arg=','.join('"'+x+'"'for x in fields)
  def aggregate(path):
   return db.sql(f"select source_id,count(*),sum(hash({arg})),bit_xor(hash({arg}))from '{path}'group by 1 order by 1").fetchall()
  a=aggregate(p);assert a==aggregate(ref),key
  size=sum(r[1]for r in a)
  assert size==single(db,f"select count(distinct record_id)from '{p}'")
  print('Checked all fields',key,size,flush=True)
 db.close()
 print('OK. All four data files match by source, field order, counts and row fingerprints.')
if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,help='New folder to keep rebuilt tables')
 args=ap.parse_args()
 if args.out:
  args.out.mkdir(exist_ok=False,parents=True);build(args.out)
 else:
  with tempfile.TemporaryDirectory()as work:build(work)

