"""Build a complete accommodation-country by check-in month panel and an evidence inventory."""
from common_world import *
def run():
 cross=loadrows(M/'booking_country_crosswalk.csv')
 codes={i['source_country']:i['country']for i in cross if i['in_scope']=='True'}
 c=collections.Counter();data=js('tmp/booking.json');a=area_map()
 for name,m,n in data['months']:
  if name in codes:c[codes[name],int(m)]+=n
 assert sum(c.values())==1623921
 db=conn(True,240)
 hits=collections.Counter((r['country'],int(r['checkin_month']))for r in loadrows(M/'booking_context.csv'))
 assert sum(hits.values())==29990
 rs=[]
 for k in sorted(set(codes.values())):
  for m in range(1,13):
   h=hits[k,m];n=c[k,m]
   assert h<=n
   rs.append(dict(country=k,country_zh=a[k]['country_zh'],comparison_region=a[k]['comparison_region'],publication_year=2023,
     checkin_month=m,checkin_year=None,eligible_reviews=n,mentions=h,
     mentions_per_10000=round(10000*h/n,4) if n else None,insufficient_100_reviews=n<100,sparse_mentions=h<10))
 ctocsv(S/'booking_checkin_month.csv',rs)
 assert db.sql("""select count(*)from(select country,sum(eligible_reviews),sum(mentions)from'release/statistics/booking_checkin_month.csv'group by 1
 except all select country,eligible_reviews,mentions from 'release/statistics/booking_2023_rates.csv')""").fetchone()[0]==0
 write_query(db,'booking_region_month.csv',"""select comparison_region,publication_year,checkin_month,sum(eligible_reviews)as eligible_reviews,
 sum(mentions)as mentions,countif(eligible_reviews>0)as reporting_areas,
 round(sum(mentions)*1e4/sum(eligible_reviews),4)as mentions_per_10000,
 countif(eligible_reviews>=100) as areas_100_plus,round(avg(mentions_per_10000)filter(eligible_reviews>=100),4)as equal_area_rate_100_plus
 from 'release/statistics/booking_checkin_month.csv' group by 1,2,3 order by 1,3""")
 surveys={r['country']for r in loadrows(S/'survey_frequencies.csv')}|{'GH','MZ'}
 docs=collections.Counter(r['country']for r in loadrows(OUT/'context/guide_descriptions.csv'))
 stats={'KR','TW','JP','ZA'}
 inv=[]
 for row in loadrows(S/'country_coverage.csv'):
  k=row['country']
  inv.append(dict(country=k,country_zh=row['country_zh'],region_zh=row['region_zh'],main_n=row['main_n'],supplemental_n=row['supplemental_n'],
   has_survey_table=k in surveys,guide_descriptions=docs[k],has_administrative_summary=k in stats,
   most_detailed_layer='main'if int(row['main_n'])else 'supplement'if int(row['supplemental_n']) else 'survey_table'if k in surveys else 'guide_only'if docs[k]else 'administrative_summary'if k in stats else 'none'))
 ctocsv(S/'evidence_inventory.csv',inv)
 print(len(rs),len(surveys),collections.Counter(i['most_detailed_layer'] for i in inv))
 print([(i['country'],i['most_detailed_layer'])for i in inv if i['most_detailed_layer']not in('main','supplement','none')])
 db.close()
if __name__=='__main__':run()
