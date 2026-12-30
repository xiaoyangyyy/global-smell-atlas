"""Real unreplicated, reproducible samples. The fixed panel covariate weights in review_scope.py use all denominator data instead."""
from common_world import *
KEY="sha256('smell-world-2|' || record_id)"
def run():
 db=conn(True,440)
 db.sql("set threads=1")
 db.sql(f"""create temp table pool as select record_id,source_id,country,comparison_region,area,record_year,is_non_us,{KEY} as draw
 from observations where observation_type='consumer_review' and comparison_ok""")
 result=[]
 def take(name,query,definition):
  db.sql("create or replace temp table sample_ids as "+query)
  assert not single(db,"select count(*)-count(distinct record_id)from sample_ids")
  path=COMP/(name+'.parquet')
  outpq(db,path,"select o.* from observations o join sample_ids s using(record_id)order by comparison_region,country,record_year,record_id")
  q="'"+path.as_posix()+"'"
  write_query(db,COMP/(name+'.csv'),"select *from "+q)
  row=records(db,f"""select count(*) as n, count(distinct country)as areas,count(distinct comparison_region)as regions,
  countif(country='US')as us,count(distinct source_id)as sources,min(record_year)as start_year,max(record_year)as end_year
  from {q}""")[0]
  assert single(db,"select count(*)from sample_ids")==row['n'] and row['n']>0 and row['regions']==6,row
  result.append(dict(sample=name,**row,selection_zh=definition));print(name,row,flush=True)
  return row
 # Countries get a first observation before any receives a second.
 db.sql("""create temp table rank_country as
 select *,row_number()over(partition by country order by draw,record_id) as seq,
 count(*)over(partition by country)as ncountry from pool""")
 for n in [10,100]:
  row=take(f'country_equal_{n}',f"select record_id from rank_country where ncountry>={n} and seq<={n}",f'每个至少有 {n} 条合格消费评论的国家或地区抽 {n} 条。跨来源，年份分布不固定。')
  assert row['n']==row['areas']*n
 for non_us in (False,True):
  clause='where is_non_us' if non_us else ''
  cap=single(db,f"select min(n) from (select comparison_region,count(*)n from pool {clause} group by all)")
  name='regions_equal_non_us'if non_us else'regions_equal'
  row=take(name,f"""select record_id from rank_country {clause} qualify
   row_number()over(partition by comparison_region order by seq,draw,record_id)<={cap}""",
   ('排除美国和属地。'if non_us else'')+f'每个区域抽 {cap:,} 条合格消费评论，轮流从各国及地区抽取，跨年、跨平台。')
  assert row['n']==cap*6 and (not non_us or row['us']==0)
  assert row['areas']==single(db,f'select count(distinct country)from pool {clause}')
 # Single channel, identical 88 markets. Rotate countries and markets within each region-year.
 db.sql("""create temp table fixed as select distinct market_id from 'release/statistics/review_balanced_panel.csv'""")
 db.sql("""create temp table cmp as with m as (select record_id,country,comparison_region,area,record_year,draw,
 row_number() over(partition by record_year,area order by draw,record_id) as mseq from pool where source_id='inside_airbnb' and record_year between 2017 and 2025 and area in (select market_id from fixed)),
 c as (select *,row_number() over (partition by country,record_year order by mseq,draw,record_id)as cseq from m),
 regions as(select *,row_number()over(partition by comparison_region,record_year order by cseq,draw,record_id)as rseq,
 count(*)over(partition by comparison_region,record_year)as nr from c)
 select *,min(nr)over(partition by record_year) as min_annual,min(nr)over() as min_panel from regions""")
 assert single(db,"select count(distinct (comparison_region,record_year))from cmp")==54
 cap=single(db,"select min(min_panel)from cmp")
 take('same_source_region_year','select record_id from cmp where rseq<=min_annual','同一短租评论平台，固定 88 个市场。每年六区样本数相同，年度上限取当年最少一区。')
 row=take('same_source_fixed','select record_id from cmp where rseq<=min_panel',f'同源同市场，每个区域每年 {cap} 条。六区九年共 54 组。')
 assert row['n']==cap*54
 write_query(db,COMP/'region_year_design.csv',"""select record_year,comparison_region,
 count(*)as eligible_mentions,count(distinct country)as supported_areas,count(distinct area)as supported_markets,
 countif(rseq<=min_annual) as same_source_region_year,countif(rseq<=min_panel) as same_source_fixed,
 count(distinct country)filter(rseq<=min_annual)as drawn_areas,count(distinct area)filter(rseq<=min_annual)as drawn_markets
 from cmp group by all order by 1,2""")
 # One publication year, one additional English-language review corpus only, outside US.
 row=take('booking_2023_equal_10',"""select record_id from pool where source_id='booking_com' qualify count(*)over(partition by country)>=10
 and row_number()over(partition by country order by draw,record_id)<=10""",'2023 年非美住宿评论，同平台同年。每个有至少 10 条合格气味提及的国家或地区抽 10 条。')
 assert row['n']==row['areas']*10 and row['us']==0
 ctocsv(COMP/'sample_definitions.csv',result)
 db.sql("""create view samples as """+" union all ".join(f"select '{a['sample']}' as sample,record_id,comparison_region,country,record_year from 'release/comparisons/{a['sample']}.parquet'"for a in result))
 write_query(db,COMP/'by_country.csv',"""select sample,comparison_region,country,count(*)as n, min(record_year)as first_year,max(record_year)as last_year from samples group by all order by 1,2,3""")
 write_query(db,COMP/'by_region.csv',"""select sample,comparison_region,count(*)as n,count(distinct country)as areas,
 count(*)filter(country='US')as us from samples group by all order by 1,2""")
 db.close()
if __name__=='__main__':run()
