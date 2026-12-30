"""Exact matching against 193 country headings in UN Dag Hammarskjöld Library's research guide."""
from common_world import *
from lxml import html
PAGE='https://research.un.org/en/unmembers/currentmembers'
def match():
 src=get('members/un_research.html',PAGE,timeout=45,tries=2)
 t=html.parse(str(src),html.HTMLParser(encoding='utf-8'))
 allnames=[' '.join(i.text_content().split()) for i in t.xpath('//h2')]
 labels=allnames[allnames.index('Afghanistan'):allnames.index('Zimbabwe')+1]
 assert len(labels)==len(set(labels))==193
 lookup={r['country_en']:k for k,r in area_map().items()}
 lookup.update({'The Bahamas':'BS',"Côte d'Ivoire":'CI','United Kingdom':'GB','United States':'US'})
 match={lookup[k]:k for k in labels}
 assert len(match)==193
 db=conn(True,260)
 z=records(db,"""select country, count(*)as main_n,countif(collection_wave='v1') as original_n,
 countif(collection_wave='world') as added_n,countif(collection_wave='territory_reference')as territory_references,countif(observation_type='documented_account')as documented_accounts,
 countif(observation_type<>'documented_account')as other_main,
 countif(spatial_scope='coarsened_point')as point_n,count(*)filter(ghsl_2020>=21)as urban_point_n,
 countif(comparison_ok)as screened_n,countif(observation_type='consumer_review'and comparison_ok)as screened_reviews,
 count(distinct source_id)as sources,min(record_year)as min_record_year,max(record_year)as max_record_year
 from observations group by country""")
 db.close()
 counts={r['country']:r for r in z}
 out=[]
 for r in sorted(loadrows(S/'country_coverage.csv'),key=lambda q:q['country_en']):
  cc=r['country'];row=counts.get(cc)
  if not row:row={k:(None if k.endswith('_year')else 0)for k in z[0]if k!='country'}
  row={k:v for k,v in row.items()if k!='country'}
  out.append(dict(country=cc,country_zh=r['country_zh'],country_en=r['country_en'],un_member=cc in match,
   guide_name=match.get(cc,''),region_zh=r['region_zh'],**row,account_only=row['other_main']==0 and row['documented_accounts']>0,
   supplemental_n=r['supplemental_n'],status=r['coverage_level']))
 ctocsv(S/'area_evidence.csv',out)
 un=[i for i in out if i['un_member']]
 ctocsv(S/'un_members.csv',un)
 result=[]
 for kind,scope in [('all_codes',out),('un_members',un),('non_us_codes',[i for i in out if i['country']not in US]),('non_us_members',[i for i in un if i['country']not in US])]:
  result.append(dict(universe=kind,reference_codes=len(scope),original=sum(i['original_n']>0 for i in scope),
   independent_of_accounts=sum(i['other_main']>0 for i in scope),main=sum(i['main_n']>0 for i in scope),
   account_only=sum(i['account_only'] for i in scope),single_row=sum(i['main_n']==1 for i in scope),
   ten_plus=sum(i['main_n']>=10 for i in scope),hundred_plus=sum(i['main_n']>=100 for i in scope),
   thousand_plus=sum(i['main_n']>=1000 for i in scope),point=sum(i['point_n']>0 for i in scope),
   urban_point=sum(i['urban_point_n']>0 for i in scope),screened=sum(i['screened_n']>0 for i in scope),
   screened_reviews=sum(i['screened_reviews']>0 for i in scope),no_main=sum(i['main_n']==0 for i in scope)))
 ctocsv(S/'coverage_universes.csv',result)
 print(result[:2])
 print('no account',[(r['country'],r['country_zh'])for r in out if r['main_n']==0])
 assert all(i['main_n']for i in un)
if __name__=='__main__':match()
