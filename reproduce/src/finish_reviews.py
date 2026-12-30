"""Apply saved decisions to new reviews only. Do not modify source observations from version 1."""
from common_world import *
from ontology import TAX
def finish():
 checks=collections.defaultdict(dict)
 decision=loadrows('src/review_decisions.csv')
 for q in decision:checks[q['record_id']][q['task']]=q['decision']
 private=Path('qa/review_text_risk.csv')
 risk=loadrows(private)
 removed={v['record_id']for v in risk if v['remove']=='true'}
 ctocsv(M/'review_text_risk.csv',risk);ctocsv(M/'additional_review_audit.csv',decision)
 audit=collections.Counter();keep=set();outside=set()
 def fix(q):
  rid0=q['record_id'];key=q['source_id'];ds=checks.pop(rid0,{})
  assert q['country']not in US
  if 'discard'in ds.values()or rid0 in removed:
   audit[(key,'excluded_context')]+=1;return
  if key=='inside_airbnb'and q['year']:
   assert 'date'in ds
   if ds['date']=='withhold_month':
    q['year']=q['month']=q['day']=None
    q['time_precision']='daypart_only' if q['time_of_day']else'unknown'
    flag(q,'candidate_month_withheld')
   else:flag(q,'explicit_stay_month')
  if q.get('perception_location')and q.get('source_location')and q['source_location']!=q['perception_location']:
   assert 'places'in ds
   q['quality_flags']='|'.join(v for v in (q.get('quality_flags')or'').split('|')if v and v!='setting_pair_pending')or None
   if ds['places']=='outdoor_to_indoor':q.update(source_location='outdoor',perception_location='indoor')
   else:
    q.update(source_location=None,perception_location='indoor'if ds['places']=='indoor_perception'else None)
    q['time_of_day']=None
    if q['time_precision']=='daypart_only':q['time_precision']='unknown'
    flag(q,'conflicting_settings_withheld')
   flag(q,'setting_reviewed')
  assert 'setting_pair_pending'not in (q.get('quality_flags')or'')
  if key=='br_hotels' and q.get('evidence_language')=='en':
   # Portuguese 'odor' collides with English; retain the source language, not a classifier guess.
   q['evidence_language']='pt'
  assert q['odor_subcategory']in TAX
  assert rid0 not in keep
  keep.add(rid0);audit[(key,'retained')]+=1
  return q
 def air():
  for p in sorted(Path('tmp/review_rows').glob('*.parquet')):
   for r in pq.read_table(p).to_pylist():
    q=fix(r)
    if q:yield q
 export(air(),'inside_airbnb','observations')
 groups=collections.defaultdict(list)
 for p in ['tmp/booking_rows/booking.parquet','tmp/studies/dated.parquet','tmp/studies/undated.parquet','tmp/studies/brlk.parquet']:
  for r in pq.read_table(p).to_pylist():
   q=fix(r)
   if not q:continue
   if q['date_basis']=='undated_review':outside.add(q['source_id'])
   groups[q['source_id']].append(q)
 for k,rows in groups.items():export(rows,k,'supplements' if k in outside else'observations')
 assert not checks,list(checks.items())[:3]
 ctocsv(M/'booking_context.csv',(r for r in loadrows('tmp/booking_rows/additional.csv')if r['record_id']in keep))
 ctocsv(M/'study_periods.csv',(r for r in loadrows('tmp/studies/records.csv')if r['record_id']in keep))
 shutil.copyfile('tmp/booking_rows/crosswalk.csv',M/'booking_country_crosswalk.csv')
 ctocsv(M/'additional_review_counts.csv',[dict(source_id=k,before_review=audit[k,'retained']+audit[k,'excluded_context'],excluded=audit[k,'excluded_context'],retained=audit[k,'retained'],in_main=k not in outside)for k in sorted(set(i for i,j in audit))])
 print(len(keep),'accepted',len(removed),'automated exclusions')
if __name__=='__main__':finish()
