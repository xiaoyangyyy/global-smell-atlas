"""Small real examples and a retrieval catalogue with at most 100 records per territory."""
from common_world import *
def run():
 db=conn(True,355);db.sql('set threads=1')
 cols=db.sql("select *from observations limit 0").columns
 q="""with subset as (
  select record_id from observations qualify row_number() over(partition by source_id order by is_non_us desc nulls last, sha256(record_id))<=2
  union select record_id from observations where odor_status='explicit_absence' qualify row_number()over(order by record_id)=1
  union select record_id from observations where year is not null and observation_type='consumer_review' qualify row_number()over(order by record_id)=1
  union select record_id from observations where perception_location is not null and source_location<>perception_location qualify row_number()over(order by record_id)=1
  union select record_id from observations where observation_type='odor_patrol'and intensity>0 qualify row_number()over(partition by source_id order by record_id)=1
 )
 select o.*from observations o join subset s using(record_id) order by source_id,record_id"""
 ex=records(db,q)
 assert len(set(v['source_id']for v in ex))==single(db,'select count(distinct source_id)from observations')
 assert len({v['record_id']for v in ex})==len(ex)
 write_query(db,OUT/'sample.csv',q)
 with (OUT/'sample.jsonl').open('w',encoding='utf-8',newline='')as f:
  for r in ex:f.write(json.dumps(r,ensure_ascii=False,default=lambda x:x.isoformat())+'\n')
 print('sample',len(ex))
 # Interleave sources within each country. Within source, draw from each year in turn.
 tag="sha256('smell-catalog-1|' || record_id)"
 db.sql(f"""create temp table keyset as with y as (select country,source_id,record_year,record_id,{tag} t,
 row_number()over(partition by country,source_id,record_year order by {tag},record_id) as round_y
 from observations where country is not null),
 w as(select *,row_number()over(partition by country,source_id order by round_y,t,record_id) as round_s from y qualify round_s<=100)
 select record_id,row_number()over(partition by country order by round_s,t,record_id) as within_area from w qualify within_area<=100""")
 dest=OUT/'catalogue'
 dest.mkdir(exist_ok=True)
 sql="""select o.*, k.within_area, a.un_member, a.account_only, a.main_n as area_records_total
 from observations o join keyset k using(record_id)
 join read_csv_auto('release/statistics/area_evidence.csv',header=true) a using(country)
 order by comparison_region,country,k.within_area"""
 outpq(db,dest/'area_cap100.parquet',sql)
 table="'release/catalogue/area_cap100.parquet'"
 write_query(db,dest/'area_cap100.csv','select *from '+table+' order by comparison_region,country,within_area')
 write_query(db,dest/'one_per_area.csv','select *from '+table+' where within_area=1 order by comparison_region,country')
 write_query(db,dest/'un_members_one_each.csv','select *from '+table+' where within_area=1 and un_member order by comparison_region,country')
 write_query(db,dest/'area_cap100_non_us.csv','select *from '+table+' where is_non_us order by comparison_region,country,within_area')
 summary=records(db,f"""select count(*)n,count(distinct record_id)as ids,count(distinct country)as codes,count(distinct country)filter(un_member)as members,
 count(*)filter(country='US')as us_rows,count(*)filter(is_non_us)as non_us_rows,count(distinct country)filter(is_non_us)as non_us_codes,
 count(*)filter(account_only)as published_account_rows from {table}""")[0]
 print(summary)
 assert summary['n']==summary['ids'] and summary['members']==193 and summary['codes']==250 and summary['non_us_codes']==243
 assert single(db,f"select count(*)from (select country,least(area_records_total,100)mx,count(*) as n from {table}group by 1,2 having n<>mx)")==0
 assert len(loadrows(dest/'un_members_one_each.csv'))==193 and len(loadrows(dest/'one_per_area.csv'))==250
 jwrite(M/'catalogue_checks.json',dict(**summary,example_rows=len(ex)))
 db.close()
if __name__=='__main__':run()
