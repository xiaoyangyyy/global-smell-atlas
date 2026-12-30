"""Recount by UTC and local year, local weekday, reporting threshold, hour and local calendar day."""
from baseline import conn
from core import *
YEARS=range(2017,2026)
DAYS=('all_days','mon_fri','sat_sun')
SUBSETS=('all_reports','reported_excl_test','reported_4_5_excl_test')
ZONE='America/New_York'
def allocations(uy,d):
 group=DAYS[1] if d.weekday()<5 else DAYS[2]
 for clock,y in [('utc_year',uy),('local_year',d.year)]:
  if y in YEARS:
   for day in (DAYS[0],group):yield clock,y,day
def run():
 db=conn()
 rows=db.sql("""select year(recorded_at_utc), record_date, hour, odor_status, intensity, coalesce(contains(quality_flags,'possible_test'),false),timezone
 from observations where source_id='cmu' and area='Allegheny County' and country='US'
 and (year(recorded_at_utc) between 2017 and 2025 or year(record_date) between 2017 and 2025)""").fetchall()
 db.close()
 available=collections.defaultdict(set);elapsed=collections.Counter()
 reports=collections.Counter();active=collections.defaultdict(set)
 time=dt.datetime(2016,12,31,tzinfo=dt.timezone.utc)
 zone=ZoneInfo(ZONE)
 while time<dt.datetime(2026,1,2,tzinfo=dt.timezone.utc):
  local=time.astimezone(zone)
  for k in allocations(time.year,local.date()):
   available[k,local.hour].add(local.date());elapsed[k,local.hour]+=1
  time+=dt.timedelta(hours=1)
 for uy,d,h,status,rating,is_test,timezone in rows:
  assert timezone==ZONE
  for k in allocations(uy,d):
   for s in SUBSETS:
    if s!=SUBSETS[0] and (status!='reported' or is_test or (s==SUBSETS[2] and rating<4)):continue
    reports[k,s,h]+=1;active[k,s,h].add(d)
 detail=[];peaks=[]
 for clock,y,days in sorted(set(k for k,h in available)):
  k=clock,y,days
  for s in SUBSETS:
   n=[reports[k,s,h] for h in range(24)]
   d=[len(active[k,s,h]) for h in range(24)]
   base=dict(reporting_region='Allegheny County',year_basis=clock,analysis_year=y,timezone=ZONE,local_days=days,cohort=s)
   for h in range(24):
    assert d[h]<=min(n[h],len(available[k,h]))
    detail.append(dict(**base,local_hour=h,reports=n[h],reports_pct=round(100*n[h]/sum(n),5),
     local_dates_reporting=d[h],calendar_dates_possible=len(available[k,h]),elapsed_hours_possible=elapsed[k,h],
     peak_by_reports=n[h]==max(n),peak_by_dates=d[h]==max(d)))
   peak=lambda t:'|'.join(str(h) for h,v in enumerate(t)if v==max(t))
   peaks.append(dict(**base,annual_group_reports=sum(n),peak_hours_by_reports=peak(n),maximum_reports=max(n),
     reports_at_08=n[8],peak_hours_by_dates=peak(d),maximum_dates_reporting=max(d),dates_reporting_at_08=d[8]))
 main=[r for r in peaks if r['year_basis']=='utc_year' and r['local_days']=='all_days']
 assert len(detail)==9*2*3*3*24 and len(peaks)*24==len(detail)
 assert sum(r['annual_group_reports'] for r in main if r['cohort']=='all_reports')==111367
 assert all(r['peak_hours_by_reports']=='8' for r in main if r['cohort']=='all_reports')
 ctocsv(OUT/'statistics/pittsburgh_hourly_sensitivity.csv',detail)
 ctocsv(OUT/'statistics/pittsburgh_peak_sensitivity.csv',peaks)
 for bucket in SUBSETS:
  group=[r for r in main if r['cohort']==bucket]
  print(bucket,sum(r['annual_group_reports'] for r in group),sum(r['reports_at_08']for r in group),[r['peak_hours_by_reports'] for r in group],[r['peak_hours_by_dates']for r in group])
if __name__=='__main__':run()
