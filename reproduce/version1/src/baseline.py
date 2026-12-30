"""Source-matched denominators and exact replication checks for the supplied benchmark."""
from core import *
from screen_reviews import cities
import duckdb
S=OUT/'statistics'
def conn():
 db=duckdb.connect(config={'memory_limit':'550MB','threads':2})
 db.sql("set TimeZone='UTC'")
 db.sql("SET temp_directory='tmp/duck'")
 db.sql("SET preserve_insertion_order=false")
 db.sql("create view observations as select * from read_parquet('release/observations/*.parquet',union_by_name=true)")
 return db
def unit_checks(db):
 data=db.sql("""select area, year(recorded_at_utc) as utc_year, hour as local_hour,count(*) as reports
 from observations where source_id='cmu' and area in ('Allegheny County','Portland Area','Bay Area','Jefferson County','Maryland') and country='US'
 group by all order by 1,2,3""").fetchall()
 g=collections.defaultdict(collections.Counter)
 for area,y,h,n in data:g[area,y][h]=n
 ctocsv(S/'cmu_hourly.csv',[
 dict(reporting_region=a,utc_year=y,local_hour=h,reports=g[a,y][h],annual_reports=sum(g[a,y].values()))
 for a,y in sorted(g)for h in range(24)])
 checks=[]
 ref=[(8377,1210),(9390,1200),(18350,2336),(19459,2441),(12693,1738),(10815,1352),(11387,1481),(11609,1372),(9287,1094)]
 for a,y,num,peak in [('Allegheny County',year,*v) for year,v in enumerate(ref,2017)]+[('Jefferson County',2024,2012,None),('Portland Area',2024,60,None),('Bay Area',2024,23,None)]:
  hours=g[a,y];p=max(hours,key=hours.get)
  assert sum(hours.values())==num,(a,y,hours)
  if peak is not None:assert p==8 and hours[p]==peak and len([v for v in hours.values()if v==peak])==1
  checks.append(dict(region=a,utc_year=y,local_zone='America/New_York' if a=='Allegheny County' else 'America/Kentucky/Louisville' if a=='Jefferson County' else 'America/Los_Angeles',reference_reports=num,actual_reports=sum(hours.values()),reference_peak_hour=8 if peak is not None else None,reference_peak_reports=peak,actual_peak_hour=p,actual_peak_reports=hours[p],match_supplied_fields=True))
 assert sum(v['actual_reports'] for v in checks)==113462
 ctocsv(S/'baseline_verification.csv',checks)
 print('Verified',len(checks),'region-years, including 9 Pittsburgh peak hours')
def review(db):
 marketinfo=cities()
 summary={}
 for code,ym,count,notes,places,positive,negative,mention in db.sql("""select area,strftime(record_date,'%Y-%m'),count(*),
 countif(quality_flags like '%multi_listing%'),countif(odor_subcategory not in ('unknown_foul','unspecified')),
 countif(pleasantness='positive'),countif(pleasantness='negative'),count(year)
 from observations where source_id='inside_airbnb' group by 1,2""").fetchall():
  summary[(code,ym)]=[count,notes,places,positive,negative,mention]
 metrics=['all_reviews','duplicate_id','invalid_date','empty_text','missing_listing_xy','eligible_reviews','screened_candidates','odor_mentions','multi_listing_kept','specific_odor_term','positive_cue','negative_cue','explicit_stay_month']
 monthly=[];markets=[];mf=[]
 def add_rate(r):r['mentions_per_10000']=round(10000*r['odor_mentions']/r['eligible_reviews'],4) if r['eligible_reviews'] else None
 for k,(cc,label,tz,path) in marketinfo.items():
  cat='national' if k in ('newzealand','malta','belize') else 'market'
  base=dict(market_id=k,country=cc,market_name=label,coverage_type=cat,snapshot=path.split('/')[-1])
  new=[]
  with open('qa/'+k+'_scope.csv',encoding='utf-8-sig') as f:
   for v in csv.DictReader(f):
    month=v.pop('review_month');assert k==v.pop('market_id')
    p={name:int(x) for name,x in v.items()}
    p['eligible_reviews']=p['all_reviews']-p['duplicate_id']-p['invalid_date']-p['empty_text']-p['missing_listing_xy']
    vals=summary.pop((k,month),[0]*6)
    p.update(zip(metrics[-6:],(v or 0 for v in vals)))
    assert 0<=p['odor_mentions']<=p['screened_candidates']<=p['eligible_reviews']<=p['all_reviews']
    r=dict(**base,review_month=month,**{m:p[m] for m in metrics});add_rate(r);new.append(r)
  monthly.extend(new)
  mr=dict(**base,first_review_month=new[0]['review_month'],last_review_month=new[-1]['review_month'],**{m:sum(r[m] for r in new) for m in metrics})
  add_rate(mr);markets.append(mr)
  url='https://data.insideairbnb.com/'+path
  mf.append(dict(**base,source='Inside Airbnb / Housing Justice Data Lab',license='CC BY 4.0',license_url='https://creativecommons.org/licenses/by/4.0/',reviews_url=url+'/data/reviews.csv.gz',listings_url=url+'/visualisations/listings.csv',changes='Deduplicated by review ID. Extracted odor features. Coarsened points. Raw reviews and listing identifiers omitted.'))
 assert not summary
 assert sum(x['odor_mentions'] for x in markets)==db.sql("select count(*)from observations where source_id='inside_airbnb'").fetchone()[0]
 assert sum(x['eligible_reviews']for x in markets)==39053512
 ctocsv(S/'review_monthly.csv',monthly);ctocsv(S/'review_markets.csv',markets)
 ctocsv(OUT/'metadata/inside_airbnb_attribution.csv',mf)
 print('review market-months',len(monthly),{k:sum(x[k] for x in markets) for k in metrics})
if __name__=='__main__':
 db=conn();unit_checks(db);review(db)
