"""Independent, non-US matched review tables, regenerated without network or full text.
Run python reproduce/non_us.py NEW_FOLDER. Supply a fresh destination.
"""
from pathlib import Path
import csv,json,os,sys,shutil
import duckdb
ROOT=Path(__file__).resolve().parents[1]
KEY="sha256('smell-world-2|'||record_id)"
def run(dest):
 path=dest.resolve();path.mkdir(parents=True,exist_ok=False)
 os.chdir(ROOT)
 assert "'"not in path.as_posix()
 d=duckdb.connect()
 d.sql(f"set threads=1;set timezone='UTC';set preserve_insertion_order=false;set memory_limit='380MB';set temp_directory='{path.as_posix()}/spill'")
 def out(n,q):
  tmp=path/(n+'.partial')
  d.sql(f"copy ({q}) to '{tmp.as_posix()}'(format csv,header true)")
  with (path/(n+'.csv')).open('wb')as fd,tmp.open('rb')as f:
   fd.write(bytes.fromhex('efbbbf'));shutil.copyfileobj(f,fd)
  tmp.unlink()
 def rows(q):
  c=d.sql(q)
  return [dict(zip(c.columns,v))for v in c.fetchall()]
 def one(q):
  return d.sql(q).fetchone()[0]
 d.sql("""create temp view booking as with selected as(
  select country from 'statistics/booking_checkin_month.csv'group by country having min(eligible_reviews)>=100 and count(distinct checkin_month)=12
 ),g as(select * from 'statistics/booking_checkin_month.csv'where country in (select country from selected))
 select country,country_zh,comparison_region,publication_year,checkin_month,eligible_reviews,mentions,mentions_per_10000,
  1.0/(6*count(*)over(partition by checkin_month,comparison_region))as area_weight
 from g""")
 assert d.sql("select count(*),count(distinct country),count(distinct comparison_region) from booking").fetchone()==(756,63,6)
 assert one("select count(*)from(select checkin_month,comparison_region,fsum(area_weight) w from booking group by all having abs(w-1.0/6)>1e-10)")==0
 out('booking_fixed_areas','select *from booking order by comparison_region,country,checkin_month')
 out('booking_fixed_months',"""select checkin_month,count(*) areas,count(distinct comparison_region) as regions,sum(eligible_reviews)eligible_reviews,
 sum(mentions)as mentions,round(1e4*sum(mentions)/sum(eligible_reviews),4)as pooled_per_10000,
 round(avg(1e4*mentions/eligible_reviews),4)as equal_area_per_10000,
 round(fsum(1e4*mentions*area_weight/eligible_reviews),4)as equal_region_area_per_10000
 from booking group by 1 order by 1""")
 d.sql("""create temp table panel as with a as(
 select *exclude(market_weight,balanced_weight) from 'statistics/review_balanced_panel.csv'
 where country not in ('US','PR','AS','MP','VI','GU','UM'))
 select *, 1.0/count(*)over(partition by review_year) as market_weight,1.0/(
 6*count(distinct country)over(partition by comparison_region,review_year)*count(*)over(partition by country,review_year))as balanced_weight from a""")
 assert d.sql("select count(*),count(distinct country),count(distinct comparison_region),count(distinct market_id) from panel").fetchone()==(765,36,6,85)
 assert one("select count(*)from(select review_year,comparison_region,fsum(balanced_weight) w from panel group by all having abs(w-1.0/6)>1e-10)")==0
 out('fixed_markets','select *from panel order by review_year,market_id')
 out('fixed_years',"""select review_year, count(*) markets,count(distinct country)as countries,
 sum(eligible_reviews)as eligible_reviews,sum(odor_mentions)as odor_mentions,
 round(1e4*sum(odor_mentions)/sum(eligible_reviews),4)as pooled_per_10000,
 round(avg(1e4*odor_mentions/eligible_reviews),4)as equal_market_per_10000,
 round(fsum(1e4*balanced_weight*odor_mentions/eligible_reviews),4)as equal_region_country_market_per_10000
 from panel group by 1 order by 1""")
 d.sql("create view obs as select *from 'non_us_observations.parquet' where observation_type='consumer_review' and comparison_ok and is_non_us")
 d.sql(f"""create temp table sample_ranks as with a as(
 select record_id,country,area,comparison_region,record_year,{KEY}as draw,
 row_number()over(partition by area,record_year order by {KEY},record_id)as mseq
 from obs where source_id='inside_airbnb' and area in (select market_id from panel) and record_year between 2017 and 2025),
 b as (select *,row_number()over(partition by country,record_year order by mseq,draw,record_id) as cseq from a),
 c as (select *,row_number()over(partition by comparison_region,record_year order by cseq,draw,record_id) as rseq,
 count(*)over(partition by comparison_region,record_year)as region_n from b)
 select *,min(region_n)over(partition by record_year)as cap_year,min(region_n)over()as cap_all from c""")
 assert one("select count(distinct(comparison_region,record_year))from sample_ranks")==54
 result=[]
 for n in [10,100]:
  query=f"select *from 'comparisons/country_equal_{n}.parquet'where is_non_us"
  name=f'country_equal_{n}'
  out(name,query+' order by comparison_region,country,record_year,record_id')
  t=rows("select count(*)as n,count(distinct country)as areas,count(distinct comparison_region)as regions from ("+query+")")[0]
  assert t['n']==n*t['areas'] and t['regions']==6
  result.append(dict(sample=name,**t))
 for key,name in [('cap_year','same_source_region_year'),('cap_all','same_source_fixed')]:
  query=f"select o.*from obs o join (select record_id from sample_ranks where rseq<={key})s using(record_id)"
  d.sql('create or replace temp table sel as '+query)
  assert one("select count(*)-count(distinct record_id)from sel")==0
  assert one("select count(*)from(select record_year,count(distinct n)z,count(*)r from(select comparison_region,record_year,count(*)n from sel group by all)group by 1 having z<>1 or r<>6)")==0
  if key=='cap_all':assert one("select count(*) from sel")==54*one('select min(cap_all)from sample_ranks')
  out(name,'select *from sel order by comparison_region,country,record_year,record_id')
  result+=rows(f"select '{name}'as sample,count(*)as n,count(distinct country)as areas,count(distinct comparison_region)as regions from sel")
 out('design',"""select comparison_region,record_year,count(*)as candidates,count(*)filter(rseq<=cap_year)as same_source_region_year,
 count(*)filter(rseq<=cap_all)as same_source_fixed from sample_ranks group by all order by 1,2""")
 info=dict(samples=result,booking=rows("select count(distinct country)areas,sum(eligible_reviews)n,sum(mentions)matches,count(*)filter(mentions=0)as months_with_zero_mentions from booking")[0],
  inside_airbnb=rows("select count(distinct market_id)markets,count(distinct country)areas,sum(eligible_reviews)n,sum(odor_mentions)matches from panel")[0])
 print(info)
 for item in result:
  k=item['sample']
  z=f"read_csv('{path.as_posix()}/{k}.csv',all_varchar=true)"
  assert d.sql(f"select count(*),count(distinct record_id),count(*)filter(is_non_us!='true')from {z}").fetchone()==(item['n'],item['n'],0)
 (path/'totals.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf8')
 d.close()
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('Usage: python reproduce/non_us.py NEW_FOLDER')
 run(Path(sys.argv[1]))
