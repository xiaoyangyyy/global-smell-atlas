"""Regenerate coverage for 90 non-overlapping markets, including zero-mention months."""
from common_world import *
def review(db):
 marketinfo=markets()
 summary={}
 for code,ym,count,notes,places,positive,negative,mention in db.sql("""select area,strftime(record_date,'%Y-%m'),count(*),
 countif(quality_flags like '%multi_listing%'),countif(odor_subcategory not in ('unknown_foul','unspecified')),
 countif(pleasantness='positive'),countif(pleasantness='negative'),count(year)
 from observations where source_id='inside_airbnb' group by 1,2""").fetchall():
  summary[(code,ym)]=[count,notes,places,positive,negative,mention]
 metrics=['all_reviews','duplicate_id','invalid_date','empty_text','missing_listing_xy','eligible_reviews','screened_candidates','odor_mentions','multi_listing_kept','specific_odor_term','positive_cue','negative_cue','explicit_stay_month']
 monthly=[];overview=[];mf=[]
 def add_rate(r):r['mentions_per_10000']=round(10000*r['odor_mentions']/r['eligible_reviews'],4) if r['eligible_reviews'] else None
 for k,(cc,label,tz,path) in marketinfo.items():
  cat='national' if k in ('newzealand','malta','belize') else 'regional' if k in MULTIPLE else 'market'
  base=dict(market_id=k,country=cc,market_name=label,coverage_type=cat,snapshot=path.split('/')[-1])
  new=[]
  with open(market_root(k)/'qa'/(k+'_scope.csv'),encoding='utf-8-sig') as f:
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
  add_rate(mr);overview.append(mr)
  url='https://data.insideairbnb.com/'+path
  mf.append(dict(**base,source='Inside Airbnb / Housing Justice Data Lab',license='CC BY 4.0',license_url='https://creativecommons.org/licenses/by/4.0/',reviews_url=url+'/data/reviews.csv.gz',listings_url=url+'/visualisations/listings.csv',changes='Deduplicated by review ID. Extracted odor features. Coarsened points. Raw reviews and listing identifiers omitted.'))
 assert not summary
 assert sum(x['odor_mentions'] for x in overview)==db.sql("select count(*)from observations where source_id='inside_airbnb'").fetchone()[0]
 assert sum(x['eligible_reviews']for x in overview)==60082691
 ctocsv(S/'review_monthly.csv',monthly);ctocsv(S/'review_markets.csv',overview)
 ctocsv(OUT/'metadata/inside_airbnb_attribution.csv',mf)
 print('review market-months',len(monthly),{k:sum(x[k] for x in overview) for k in metrics})

def panel(db):
 years=range(2017,2026)
 by={}
 for v in loadrows(S/'review_monthly.csv'):
  y=int(v['review_month'][:4]);k=v['market_id']
  if y not in years:continue
  dst=by.setdefault((y,k),{**{a:v[a]for a in ['market_id','country','market_name','coverage_type']},'review_year':y,'covered_months':0})
  for a in ['eligible_reviews','odor_mentions','specific_odor_term','positive_cue','negative_cue']:
   dst[a]=dst.get(a,0)+int(v[a])
  dst['covered_months']+=int(int(v['eligible_reviews'])>0)
 assert len(by)==810
 for v in by.values():
  cc=v['country'];v['comparison_region']=area_map()[cc]['comparison_region']
  v['mentions_per_10000']=round(10000*v['odor_mentions']/v['eligible_reviews'],4)
 allk=sorted(markets())
 good=[k for k in allk if all(by[y,k]['covered_months']==12 and by[y,k]['eligible_reviews']>=1000 for y in years)]
 assert len(good)==88
 out=[];allrows=[];annual=[]
 for y in years:
  country_groups=collections.Counter(by[y,k]['country']for k in good)
  region_groups=collections.Counter(area_map()[cc]['comparison_region']for cc in country_groups)
  assert set(region_groups)==set(REGIONS)
  for k in allk:
   r=by[y,k]
   cc=r['country'];group=r['comparison_region'];r['fixed_market']=k in good
   r.update(market_weight=round(1/len(good),14) if k in good else 0,balanced_weight=round(1/(len(REGIONS)*region_groups[group]*country_groups[cc]),14) if k in good else 0)
   allrows.append(r)
   if k in good:out.append(r)
  grp=[r for r in out if r['review_year']==y]
  size=sum(v['eligible_reviews']for v in grp);hits=sum(v['odor_mentions']for v in grp)
  mean=sum(v['odor_mentions']/v['eligible_reviews'] for v in grp)/len(grp)
  bal=sum(v['odor_mentions']/v['eligible_reviews']*v['balanced_weight'] for v in grp)
  assert abs(sum(v['balanced_weight']for v in grp)-1)<1.e-10
  annual.append(dict(review_year=y,markets=len(grp),countries=len(country_groups),comparison_regions=6,eligible_reviews=size,odor_mentions=hits,pooled_per_10000=round(hits/size*10000,4),equal_market_per_10000=round(mean*10000,4),equal_region_country_market_per_10000=round(bal*10000,4)))
 ctocsv(S/'review_market_years.csv',allrows)
 ctocsv(S/'review_balanced_panel.csv',out)
 ctocsv(S/'review_balanced_rates.csv',annual)
 db.sql("create view panel as select *from 'release/statistics/review_balanced_panel.csv'")
 write_query(db,'review_rates_by_region.csv',"""with c as (
 select comparison_region,review_year,country,count(*)markets,sum(eligible_reviews)n,sum(odor_mentions)m,avg(10000.0*odor_mentions/eligible_reviews)r
 from panel group by all)
 select comparison_region,review_year,count(*)countries,sum(markets)markets,sum(n)eligible_reviews,sum(m)odor_mentions,
 round(10000.0*sum(m)/sum(n),4) pooled_per_10000,round(avg(r),4) equal_country_market_per_10000 from c group by all order by 1,2""")
 print('Fixed markets',len(out),'rows.',sum(v['eligible_reviews']for v in out),'reviews.',sum(v['odor_mentions']for v in out),'mentions.',len(country_groups),'areas.')
if __name__=='__main__':
 db=conn()
 review(db);panel(db);db.close()
