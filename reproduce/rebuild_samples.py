"""Rebuild nine balanced extracts and both geographic weighting schemes without network access.
Usage: python reproduce/rebuild_samples.py [--out NEW_FOLDER]
Run from anywhere after extraction. Requires Python 3.11+ and DuckDB. No changes to the input package.
"""
from pathlib import Path
import os, argparse, csv, tempfile, shutil
import duckdb
ROOT=Path(__file__).resolve().parents[1]
def loadrows(p):
 with Path(p).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def ctocsv(dest,rows):
 rows=list(rows)
 with dest.open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def conn(attach=True,memory=440):
 db=duckdb.connect()
 db.sql(f"set memory_limit='{memory}MB';set threads=1;set preserve_insertion_order=false;set timezone='UTC';set temp_directory='{COMP.as_posix()}/spill'")
 if attach:
  db.sql("create view observations as select * from 'all_observations.parquet'")
 return db
def write_query(db,path,q):
 dest=Path(path)
 if not dest.parent.parts:dest=COMP/dest
 assert dest.suffix=='.csv'
 p=COMP/(dest.stem+'_tmp.csv')
 db.sql(f"copy ({q}) to '{p.as_posix()}'(format csv,header true)")
 with dest.open('wb')as f,p.open('rb')as g:
  f.write(bytes.fromhex('efbbbf'));shutil.copyfileobj(g,f,1024*1024)
 p.unlink()
def outpq(db,path,q):
 dest=Path(path);dest.parent.mkdir(parents=True,exist_ok=True)
 p=COMP/(dest.stem+'_tmp.parquet')
 db.sql(f"copy ({q}) to '{p.as_posix()}'(format parquet,compression zstd,compression_level 8,row_group_size 50000)")
 p.replace(dest)
def single(db,q):return db.sql(q).fetchone()[0]
def records(db,q):
 c=db.sql(q)
 return [dict(zip(c.columns,v))for v in c.fetchall()]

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
 db.sql("""create temp table fixed as select distinct market_id from 'statistics/review_balanced_panel.csv'""")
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
 db.sql("""create view samples as """+" union all ".join(f"select '{a['sample']}' as sample,record_id,comparison_region,country,record_year from '{COMP.as_posix()}/{a['sample']}.parquet'"for a in result))
 write_query(db,COMP/'by_country.csv',"""select sample,comparison_region,country,count(*)as n, min(record_year)as first_year,max(record_year)as last_year from samples group by all order by 1,2,3""")
 write_query(db,COMP/'by_region.csv',"""select sample,comparison_region,count(*)as n,count(distinct country)as areas,
 count(*)filter(country='US')as us from samples group by all order by 1,2""")
 db.close()


def weights_and_urban():
 db=conn(True,390);db.sql('set threads=1')
 db.sql("""create temp view clean_reviews as select *from observations where observation_type='consumer_review'and comparison_ok""")
 db.sql("""create temp table areas as select country,country_zh,comparison_region,is_non_us,count(*)as n,countif(ghsl_2020>=21)as mapped_urban_n,
 count(distinct source_id)as sources,count(distinct record_year)as years_covered from clean_reviews group by all""")
 weights=[]
 for include,name in [('true','world'),('is_non_us','non_us')]:
  weights.append(f"""with a as(select *, count(*)over()as codes,sum(n)over()as reviews,
 count(distinct comparison_region)over()as regions,
 count(*)over(partition by comparison_region) as region_codes,sum(n)over(partition by comparison_region) as region_n,
 countif(n>=10)over(partition by comparison_region)as region_codes_10,
 countif(n>=100)over(partition by comparison_region)as region_codes_100
 from areas where {include})
 select '{name}'as scope,*, 1.0/reviews as w_raw, 1.0/(codes*n) as w_country,1.0/(regions*region_n)as w_region,
 1.0/(regions*region_codes*n) as w_region_country,if(n>=10,1.0/(regions*region_codes_10*n),0) as w_region_country_10,
 if(n>=100,1.0/(regions*region_codes_100*n),0) as w_region_country_100 from a""")
 db.sql('create temp table weights as '+' union all '.join('('+w+')'for w in weights))
 write_query(db,COMP/'review_weights.csv','select * from weights order by scope,comparison_region,n desc,country')
 # The wide weights make non-US and worldwide designs available on the same record. Unqualified reviews are never used.
 terms=['w_raw','w_country','w_region','w_region_country','w_region_country_10','w_region_country_100']
 outpq(db,COMP/'weighted_reviews.parquet',"""select r.*, w.n as reviews_in_area,"""+','.join(['w.'+key for key in terms]+['coalesce(x.'+key+',0) as non_us_'+key for key in terms])+""" from clean_reviews r
 join weights w on r.country=w.country and w.scope='world' left join weights x on r.country=x.country and x.scope='non_us'""")
 rows=[]
 for col in terms:
  tab=records(db,f"""select scope,'{col}' as scheme,sum(n)filter({col}>0)as included_rows,countif({col}>0) as areas,
  count(distinct comparison_region)filter({col}>0) as regions,round(sum({col}*n),10) as weight_sum,
  round(max({col}),10) as largest_row_weight,round(max({col}*n)*100,5)as largest_country_pct,
  round(sum({col}*n)filter(country='US')*100,5)as us_pct,
  round(sum({col}*n)^2/sum({col}^2*n),2)as kish_ess from weights group by scope order by scope""")
  assert len(tab)==2 and all(row['weight_sum']==1 and row['regions']==6 for row in tab),tab
  for row in tab:row['us_pct']=row['us_pct'] or 0
  rows.extend(tab)
 ctocsv(COMP/'weight_diagnostics.csv',rows)
 # Pre-aggregate within area, letting analysts verify weighted totals without loading individual reviews.
 q="""with c as(select country,odor_category,odor_subcategory,count(*)as n_mentions from clean_reviews group by all)
 select scope,odor_category,odor_subcategory,sum(n_mentions) as n_primary,count(*)as areas,"""
 q+=','.join(f"round(100*sum(n_mentions*{key}),6)as pct_{key}"for key in terms)
 q+=" from c join weights using(country) group by all order by scope,n_primary desc"
 write_query(db,COMP/'review_composition.csv',q)
 print('Weights',rows[-4:],flush=True)
 result=[r for r in loadrows(COMP/'sample_definitions.csv')if not r['sample'].startswith('urban_regions_')]
 for flag,name in [('true','urban_regions_equal'),('is_non_us','urban_regions_non_us')]:
  db.sql(f"""create or replace temp table urban_pool as select record_id,country,comparison_region,area,{KEY}as draw
  from clean_reviews where source_id='inside_airbnb'and ghsl_2020>=21 and spatial_scope='coarsened_point' and {flag}""")
  cap=single(db,"select min(n)from(select comparison_region,count(*)as n from urban_pool group by 1)")
  # Round robin within the markets of a country followed by a second round robin across countries.
  db.sql(f"""create or replace temp table draw_ids as with a as(select *,row_number()over(partition by country,area order by draw,record_id)as mseq from urban_pool),
  b as(select *,row_number()over(partition by country order by mseq,draw,record_id)as cseq from a)
  select record_id from b qualify row_number()over(partition by comparison_region order by cseq,draw,record_id)<={cap}""")
  dest=COMP/(name+'.parquet')
  outpq(db,dest,'select c.* from clean_reviews c join draw_ids using(record_id)order by comparison_region,country,record_year,record_id')
  q="'"+dest.as_posix()+"'"
  write_query(db,COMP/(name+'.csv'),'select *from '+q)
  row=records(db,f"""select count(*) n,count(distinct country)as areas,count(distinct comparison_region)as regions,
  countif(country='US') as us,count(distinct source_id)as sources,min(record_year)as start_year,max(record_year)as end_year from {q}""")[0]
  assert row['regions']==6 and row['n']==6*cap and (flag=='true' or row['us']==0)
  result.append(dict(sample=name,**row,selection_zh=('排除美国和属地。'if flag!='true'else'')+f'只选可定位的 Inside Airbnb 气味提及，GHSL 2020 城镇及近郊网格。每区 {cap:,} 条，各地和市场轮流抽取。'))
  print(name,row,flush=True)
 ctocsv(COMP/'sample_definitions.csv',result)
 db.sql("""create view samples as """+" union all ".join(f"select '{a['sample']}' as sample,record_id,comparison_region,country,record_year from '{COMP.as_posix()}/{a['sample']}.parquet'"for a in result))
 write_query(db,COMP/'by_country.csv',"""select sample,comparison_region,country,count(*)as n,min(record_year)as first_year,max(record_year)as last_year from samples group by all order by 1,2,3""")
 write_query(db,COMP/'by_region.csv',"""select sample,comparison_region,count(*)as n,count(distinct country)as areas,
 count(*)filter(country='US')as us from samples group by all order by 1,2""")
 db.close()

def verify():
 d=conn(False,390)
 draws=loadrows(COMP/'sample_definitions.csv')
 assert len(draws)==9
 for sub in [r['sample']for r in draws]+['weighted_reviews']:
  x=(COMP/(sub+'.parquet')).as_posix()
  y='comparisons/'+sub+'.parquet'
  cols=d.sql(f"select * from '{x}'limit 0").columns
  assert cols==d.sql(f"select *from '{y}'limit 0").columns
  cols=','.join('"'+c+'"'for c in cols)
  diff=single(d,f"""with a as(select record_id,hash({cols}) h from '{x}'), b as(select record_id,hash({cols}) h from '{y}')
    select count(*) from a full outer join b using(record_id) where a.h is distinct from b.h """)
  assert diff==0,(sub,diff)
  size=d.sql(f"select count(*),count(distinct record_id)from '{y}'").fetchone()
  assert size[0]==size[1]
  print('Matched',sub,size[0],flush=True)
 d.close()
 print('OK. Nine draws and twelve sets of review weights agree.')
def rebuild(folder):
 global COMP
 COMP=Path(folder).resolve()
 if "'"in COMP.as_posix():raise ValueError("Select a work directory with no apostrophe in its path.")
 os.chdir(ROOT)
 run();weights_and_urban();verify()
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--out',type=Path,help='Optional new, empty destination for the regenerated comparisons')
 opt=parser.parse_args()
 if opt.out:
  opt.out.mkdir(exist_ok=False,parents=True);rebuild(opt.out)
 else:
  with tempfile.TemporaryDirectory() as p:rebuild(p)

