"""Balanced coverage of the same market identifiers, not of the same listings or authors."""
from core import *
S=OUT/'statistics'
def build():
 rows=list(csv.DictReader((S/'review_monthly.csv').open(encoding='utf-8-sig')))
 metrics='eligible_reviews odor_mentions specific_odor_term positive_cue negative_cue'.split()
 agg={};years=set();allk=set()
 for row in rows:
  k=row['market_id'];y=int(row['review_month'][:4]);allk.add(k)
  if y>=2026:continue
  years.add(y)
  if (y,k)not in agg:
   v={c:row[c] for c in ['market_id','country','market_name','coverage_type']}
   v['review_year']=y;v['covered_months']=0
   for a in metrics:v[a]=0
   agg[y,k]=v
  v=agg[y,k]
  for m in metrics:v[m]+=int(row[m])
  v['covered_months']+=int(int(row['eligible_reviews'])>0)
 start=2026
 for y in sorted(years,reverse=True):
  if y!=start-1 or any(agg.get((y,k),{}).get('covered_months')!=12 or agg[y,k]['eligible_reviews']<1000 for k in allk):break
  start=y
 out=[];annual=[]
 for y in range(start,2026):
  group=[agg[y,k] for k in sorted(allk)]
  N=len(group);size=sum(v['eligible_reviews']for v in group);hits=sum(v['odor_mentions']for v in group)
  equal=sum(v['odor_mentions']/v['eligible_reviews'] for v in group)/N
  annual.append(dict(review_year=y,markets=N,eligible_reviews=size,odor_mentions=hits,pooled_per_10000=round(hits/size*10000,4),equal_market_per_10000=round(equal*10000,4)))
  for v in group:
   v.update(mentions_per_10000=round(10000*v['odor_mentions']/v['eligible_reviews'],4),market_weight=round(1/N,12))
   out.append(v)
 assert len(out)==387 and start==2017
 ctocsv(S/'review_balanced_panel.csv',out)
 ctocsv(S/'review_balanced_rates.csv',annual)
 print(start,'to 2025.',len(out),'market-years.',sum(x['eligible_reviews']for x in out),'reviews,',sum(x['odor_mentions']for x in out),'mentions')
if __name__=='__main__':build()
