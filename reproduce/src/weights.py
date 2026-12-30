"""Geographic weights, coverage and strictly mapped samples built from screened review mentions."""
from common_world import *
from compare import KEY
def main():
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
 db.sql("""create view samples as """+" union all ".join(f"select '{a['sample']}' as sample,record_id,comparison_region,country,record_year from 'release/comparisons/{a['sample']}.parquet'"for a in result))
 write_query(db,COMP/'by_country.csv',"""select sample,comparison_region,country,count(*)as n,min(record_year)as first_year,max(record_year)as last_year from samples group by all order by 1,2,3""")
 write_query(db,COMP/'by_region.csv',"""select sample,comparison_region,count(*)as n,count(distinct country)as areas,
 count(*)filter(country='US')as us from samples group by all order by 1,2""")
 from coverage import balance
 balance(db)
 db.close()
if __name__=='__main__':main()
