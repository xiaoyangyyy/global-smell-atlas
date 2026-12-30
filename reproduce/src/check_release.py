"""Cross-check geographic coverage, source references, denominators, all subsets and weights."""
from common_world import *
def run():
 d=conn(True,350);d.sql('set threads=1')
 stats={}
 def save(k,v):
  stats[k]=v
  print(k,str(v)[:180],flush=True)
 def row(q):return d.sql(q).fetchone()
 def eq(q,v):
  z=row(q)
  assert z==v,(q,z,v)
 def num(q,v=0):eq(q,(v,))
 d.sql("create view ext as select * from 'release/extended_evidence.parquet'")
 d.sql("create view ref as select *from 'release/metadata/sources.csv'")
 num('select count(*)from (select distinct source_id from ext except select source_id from ref)')
 save('credits',single(d,"select count(*)from ref"))
 save('file_provenance',len(loadrows(M/'downloads.csv')))
 refs=[('inat_notes','inaturalist_attribution',29580),('inat_fields','inat_fields_attribution',210),
  ('gbif_herbarium','herbarium_attribution',6338),('osm_notes','osm_references',101),('cn_inspection_more','china_additional_references',811),
  ('geograph','geograph_attribution',297),('cn_inspection','cn_case_references',87),('booking_com','booking_context',29990),
  ('amsterdam_mor','amsterdam_clocks',11661),('published_accounts','published_accounts',69)]
 for source,name,n in refs:
  q=f"read_csv('release/metadata/{name}.csv',header=true,all_varchar=true)"
  eq(f"select count(*),count(distinct record_id) from {q}",(n,n))
  num(f"select count(*)from(select record_id from ext where source_id='{source}' except all select record_id from {q})")
  num(f"select count(*)from ext where source_id='{source}'",n)
 save('foreign_key_matches',{n:k for _,n,k in refs})
 eq("select count(*),count(distinct market_id)from 'release/metadata/inside_airbnb_attribution.csv'",(90,90))
 eq("select count(*),count(distinct country),count(*)filter(main_n>0),count(*)filter(account_only),count(*)filter(point_n>0),count(*)filter(main_n=1)from 'release/statistics/un_members.csv'",(193,193,193,34,138,55))
 save('geographic_universes',loadrows(S/'coverage_universes.csv'))
 num("select sum(records)from 'release/statistics/field_coverage.csv'",1125151)
 num("select sum(primary_rows)from 'release/metadata/odor_taxonomy.csv'",1125151)
 num("select count(*) from 'release/metadata/field_dictionary.csv'",56)
 results={}
 for r in loadrows(COMP/'sample_definitions.csv'):
  name=r['sample']
  q=f"'release/comparisons/{name}.parquet'"
  n=int(r['n'])
  eq(f"select count(*),count(distinct record_id),count(distinct country),count(distinct comparison_region),countif(country='US'),countif(not comparison_ok or observation_type<>'consumer_review') from {q}",(n,n,int(r['areas']),6,int(r['us']),0))
  if name.endswith('_non_us')or name.startswith('booking'):num(f"select count(*)from {q}where not is_non_us")
  if name.startswith(('regions','urban','same_source')):num(f"select count(distinct n)from(select comparison_region,count(*)as n from {q}group by 1)",1)
  if name.startswith(('country_','booking_')):num(f"select count(distinct n)from(select country,count(*)as n from {q}group by 1)",1)
  if name.startswith('same_source'):
   num(f"select count(*)from(select record_year,comparison_region,count(*)n from {q}group by all)",54)
   num(f"select count(*)from(select record_year,count(distinct n)z from(select record_year,comparison_region,count(*)n from {q}group by all)group by 1 having z<>1)")
  cols=d.sql("select *from observations limit 0").columns
  kinds=d.sql("select *from observations limit 0").types
  labels='{' + ','.join("'"+k+"':'"+str(t)+"'"for k,t in zip(cols,kinds)) + '}'
  cq=f"""read_csv('release/comparisons/{name}.csv',auto_detect=false,header=true,columns={labels},quote='"',escape='"',delim=',',nullstr='',parallel=false,strict_mode=true)"""
  terms=','.join('"'+x+'"' for x in cols)
  a="select record_id,hash("+terms+")h from "
  num(f"select count(*)from ({a}{q})x full join ({a}{cq})y using(record_id) where x.h is distinct from y.h")
  results[name]=n
 assert len(results)==9
 save("verified_balanced_samples",results)
 d.sql("create view w as select *from 'release/comparisons/weighted_reviews.parquet'")
 eq('select count(*),count(distinct record_id),count(*)filter(is_non_us)from w',(634090,634090,618426))
 diag=loadrows(COMP/'weight_diagnostics.csv')
 for r in diag:
  k=('non_us_' if r['scope']=='non_us'else'')+r['scheme']
  n,cc,z,ess,wrong=row(f"""select countif({k}>0),count(distinct country)filter({k}>0),fsum({k}),
   fsum({k})^2/fsum({k}^2),count(*)filter({k}<0 or {k} is null {'or (not is_non_us and '+k+'>0)' if k.startswith('non_')else''}) from w""")
  assert (n,cc)==(int(r['included_rows']),int(r['areas']))and abs(z-1)<1e-10 and abs(ess-float(r['kish_ess']))<.0051 and wrong==0
  if 'w_region'in k:
   num(f"select count(*)from(select comparison_region,fsum({k})v from w group by 1 having abs(v-1/6)>1e-10)")
 assert len(diag)==12
 save("verified_unit_sum_weight_schemes",len(diag))
 d.sql("create view months as select *from 'release/statistics/review_monthly.csv'")
 eq("select count(distinct market_id),sum(all_reviews),sum(duplicate_id),sum(eligible_reviews),sum(odor_mentions)from months",(90,61569005,1486310,60082691,578776))
 num("""select count(*) from (select market_id,review_month,sum(odor_mentions)n from months group by all having n>0
 except all select area,strftime(review_date,'%Y-%m'),count(*)from observations where source_id='inside_airbnb'group by all)""")
 d.sql("create view bp as select *from 'release/statistics/review_balanced_panel.csv'")
 eq("select count(*),count(distinct market_id),count(distinct country),min(covered_months),sum(eligible_reviews),sum(odor_mentions)from bp",(792,88,37,12,47273938,426474))
 num("""with b as(select review_year,fsum(balanced_weight)w,fsum(1e4*balanced_weight*odor_mentions/eligible_reviews)r from bp group by all)
 select count(*) from b join 'release/statistics/review_balanced_rates.csv' using(review_year)
 where abs(w-1)>1e-10 or abs(r-equal_region_country_market_per_10000)>.000051""")
 num("select sum(primary_mentions)from 'release/statistics/review_odor_by_market_year.csv'",426474)
 eq("select count(*),sum(all_9_years) from 'release/statistics/review_grid.parquet'",(53538,17010))
 eq("select count(*),count(distinct country),sum(eligible_reviews),sum(mentions),count(*)filter(checkin_year is not null)from 'release/statistics/booking_checkin_month.csv'",(2100,175,1623921,29990,0))
 num("""select count(*) from(select country,checkin_month,mentions from 'release/statistics/booking_checkin_month.csv'where mentions>0
 except all select country,checkin_month,count(*)from observations where source_id='booking_com'group by all)""")
 save('verified_denominators',{'inside_airbnb':60082691,'fixed_markets':47273938,'booking_com':1623921})
 grouped=collections.defaultdict(list)
 for r in loadrows(S/'survey_frequencies.csv'):grouped[r['item_key']].append(r)
 assert set(grouped)==set(i['item_key']for i in loadrows(M/'survey_sources.csv'))and len(grouped)==29
 for k,g in grouped.items():
  assert sum(int(i['frequency'])for i in g)==int(g[0]['file_rows'])
  assert sum(int(i['frequency'])for i in g if i['in_denominator']=='True')==int(g[0]['usable_n'])
 eq("select count(*),sum(valid_yes_no) from 'release/statistics/south_africa_water_smell.csv'where within_long_series",(12,301484))
 eq("""select sum(n)filter(unit='respondent_linked_row'),sum(n)filter(unit='c2a_cluster') from 'release/statistics/maputo_odor_observation.csv'""",(424,272))
 eq("select count(*),sum(answers)filter(condition='in_use'),sum(answers)filter(condition<>'in_use')from 'release/statistics/kumasi_odor_satisfaction.csv'",(80,542,272))
 save("survey_items",len(grouped))
 eq("select count(*),count(distinct country)from 'release/context/guide_descriptions.csv'",(68,42))
 save('guide_descriptions',68)
 eq("select count(*),count(record_id),count(distinct record_id),count(distinct station),count(intensity_0_4)from 'release/patrols/hk_sentx.csv'",(3532,3487,3487,17,3487))
 eq("select count(*),count(distinct record_id),count(distinct local_date),count(distinct station),count(rating_1)+count(rating_2)+count(rating_3),countif(appendix_check='conflict') from 'release/patrols/hk_hats.csv'",(468,468,13,36,1404,2))
 for name in ['hk_hats','hk_sentx']:
  num(f"""select count(*)from(select record_id from 'release/patrols/{name}.csv'where record_id is not null
  except all select record_id from observations where source_id='{name}')""")
 eq("select count(*),count(hour),count(*)filter(odor_status='patrol_conflict'),count(*)filter(odor_status='patrol_detected')from observations where observation_type='odor_patrol'",(3955,3698,5,414))
 eq("select sum(station_visits),sum(timed_n)from 'release/patrols/by_source_month.csv'",(3955,3698))
 save('site_visits',3955)
 eq("select count(*),count(distinct area_code),count(confirmed_count)from 'release/statistics/western_cape_complaints.csv'",(53,6,11))
 num("select sum(submissions)from 'release/statistics/upper_highway_period.csv'",92497)
 num("select count(*)from 'release/statistics/upper_highway_reported_shares.csv'",39)
 num("select count(*)from 'release/statistics/upper_highway_digitized_time.csv'",31)
 save('separate_south_african_tables',4)
 d.close()
 jwrite(M/'source_checks.json',stats)
if __name__=='__main__':run()
