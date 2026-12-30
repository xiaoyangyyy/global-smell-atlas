"""Public anonymised WASH files. Output only aggregated response tables, never individuals."""
from common_world import *
import collections
def run():
 src=Path('raw/wash')
 gh=loadrows(src/'cleanteamghana.csv')
 assert len({r['uuid'] for r in gh})==len(gh)==583
 months=sorted(set(r['submission_time'][:7] for r in gh))
 table=[]
 for tag,n in [('',542),('_not_in_use',272)]:
  field='satisfaction_avoiding_unpleasant_odour'+tag
  num=0
  for month in months:
   vals=[r[field] for r in gh if r['submission_time'].startswith(month)]
   scores=collections.Counter(int(i)for i in vals if i not in ('NA','','NaN'))
   assert set(scores)<=set(range(5))
   use=sum(scores.values())
   num+=use
   for i in range(5):
    table.append(dict(country='GH',city='Kumasi',submission_month_utc=month,item=field,
     condition='not_in_use' if tag else 'in_use',satisfaction_0_to_4=i,answers=scores[i],
     valid_item_month=use,unanswered_or_skipped=len(vals)-use,submissions_month=len(vals)))
  assert num==n,num
 ctocsv(S/'kumasi_odor_satisfaction.csv',table)
 # The related open OSF analysis file has both the observation and its complement.
 path=get('wash/mz_check.csv','https://osf.io/download/eb5wy/',check=tabcheck,timeout=70)
 mz=loadrows(src/'mz.csv');pair=collections.Counter((r['obs_smellfa'],r['obs_notsmellfa'])for r in loadrows(path))
 assert pair=={('0','1'):255,('1','0'):166,('',''):3},pair
 by_site=collections.defaultdict(set)
 cnt=collections.Counter()
 for r in mz:
  site=r['c2a']
  v=r['obs_smellfa']
  assert site not in ('','NA')
  by_site[site]
  if v in ('0','1'):
   by_site[site].add(v);cnt[v]+=1
 assert cnt=={'0':255,'1':166} and len(by_site)==272
 counts=collections.Counter(tuple(sorted(x)) for x in by_site.values())
 rows=[]
 for unit,total,valid,items in [
 ('respondent_linked_row',len(mz),sum(cnt.values()),[('detected',cnt['1']),('not_detected',cnt['0']),('unavailable',len(mz)-sum(cnt.values()))]),
 ('c2a_cluster',len(by_site),len(by_site)-counts[()],[('detected_only',counts[('1',)]),('not_detected_only',counts[('0',)]),('mixed',counts[('0','1')]),('unavailable',counts[()])])]:
  assert sum(v for k,v in items)==total
  for k,v in items:
   rows.append(dict(country='MZ',city='Maputo',survey_year=2019,item='obs_smellfa',odor='faecal',reporter='enumerator',unit=unit,category=k,n=v,valid_units=valid,total_units=total))
 ctocsv(S/'maputo_odor_observation.csv',rows)
 print('Ghana',len(table),'Maputo',len(rows),cnt,counts)
if __name__=='__main__':run()
