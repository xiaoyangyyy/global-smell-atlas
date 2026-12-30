"""Check caps and file contents against the full master. Produce one summary after every build."""
from common_world import *
import math
def check():
 d=conn(True,380)
 d.sql("set threads=1;set preserve_insertion_order=true")
 columns=d.sql("select *from observations limit 0")
 names=columns.columns;kinds=columns.types
 terms=','.join('"'+x+'"'for x in names)
 d.sql(f"""create temp table reviews as select record_id,hash({terms}) h from observations where observation_type='consumer_review'and comparison_ok""")
 d.sql("create temp table all_area as select country,comparison_region,count(*)n from observations where observation_type='consumer_review'and comparison_ok group by all")
 def validate(p,area,n,non,limit,sz,groups):
  labels='{' + ','.join("'"+k+"':'"+str(t)+"'"for k,t in zip(names,kinds)) + (",'design_region':'VARCHAR'" if area else '')+'}'
  arg='design_region'if area else'comparison_region as design_region'
  cq=f"""read_csv('{p.as_posix()}',auto_detect=false,header=true,columns={labels},quote='"',escape='"',delim=',',nullstr='',parallel=false,strict_mode=true)"""
  d.sql(f"create or replace temp table sample as select record_id,country,{arg},is_non_us,record_year,hash({terms}) h from {cq}")
  assert d.sql("select count(*),count(distinct record_id) from sample").fetchone()==(n,n)
  if non:assert single(d,'select count(*)from sample where is_non_us is distinct from true')==0
  if area:
   assert single(d,'select count(distinct country)from sample')==(152 if non else 153)
   assert single(d,'select count(*)from (select country,count(*)n from sample group by 1 having n>'+str(limit)+')')==0
   assert d.sql("select count(*),min(n),max(n) from(select design_region,count(*)n from sample group by 1)").fetchone()==(groups,sz,sz)
   if groups==5:
    assert not single(d,"select count(*)from sample a join all_area b using(country)where a.design_region<>if(b.comparison_region in ('Northern America','Latin America and the Caribbean'),'Americas',b.comparison_region)")
   if groups==6:assert not single(d,'select count(*)from sample a join all_area b using(country)where a.design_region<>b.comparison_region')
  assert not single(d,'select count(*)from sample left join reviews using(record_id)where sample.h is distinct from reviews.h'),p
  print(p.stem,n,flush=True)
 tables=loadrows(COMP/'limited/designs.csv')
 assert len(tables)==7
 for r in tables:
  name=r['sample'];n=int(r['n'])
  validate(COMP/'limited'/(name+'.csv'),True,n,name.startswith('non_us'),int(r['area_ceiling_within_stratum']),int(r['rows_per_stratum']),int(r['strata']))
  accounts=collections.defaultdict(list)
  for e in loadrows(COMP/'limited/by_area.csv'):
   if e['sample']==name:accounts[e['stratum']].append(int(e['eligible']))
  # Independent direct check over integers until the first larger block can no longer be filled.
  k=2 if int(r['strata'])!=1 else (50 if '2pct'in name else 100)
  for z in [int(r['rows_per_stratum']),int(r['rows_per_stratum'])+1]:
   can=all(sum(min(z//k,i)for i in row)>=z for row in accounts.values())
   assert can==(z==int(r['rows_per_stratum'])),name
 den=js(COMP/'non_us/totals.json')
 for r in den['samples']:
  validate(COMP/'non_us'/(r['sample']+'.csv'),False,r['n'],True,0,0,0)
 for key,fn,y,g,v,expected in [('booking','booking_fixed_areas','checkin_month','country','mentions',12),('inside_airbnb','fixed_markets','review_year','market_id','odor_mentions',9)]:
  p='release/comparisons/non_us/'+fn+'.csv'
  a=den[key]
  assert d.sql(f"select count(distinct {y}),count(distinct {g}), sum(eligible_reviews),sum({v})from '{p}'").fetchone()==(expected,a.get('markets',a['areas']),a['n'],a['matches'])
 for p,n in [('area_cap100',8550),('area_cap100_non_us',8442),('one_per_area',250),('un_members_one_each',193)]:
  f=OUT/'catalogue'/(p+'.csv');r=loadrows(f);assert len(r)==len(set(z['record_id']for z in r))==n
  if p.endswith('_each'):assert all(z['un_member']=='true'for z in r)
  if p.endswith('non_us'):assert all(z['is_non_us']=='true'for z in r)
  if len(r)<500:assert len(set(i['country']for i in r))==len(r)
 q=loadrows(OUT/'sample.csv');qq=[json.loads(x)for x in (OUT/'sample.jsonl').read_text(encoding='utf-8').splitlines()]
 assert [i['record_id']for i in q]==[i['record_id']for i in qq]and len(qq)==57
 assert all(list(i.keys())==names for i in q+qq)
 assert len({i['source_id']for i in qq})==26
 d.close()
 jwrite(M/'design_checks.json',dict(geographic_limits=tables,non_us_panels=den,main_fields_checked=55,distinct_sample_ids=True))
if __name__=='__main__':check()
