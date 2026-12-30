"""Facts from ministry yearbook 2026, table 6-7 and monthly bulletin 455, table 6-1. Independent statistical levels."""
from core import *
P=OUT/'statistics'
refs={'yearbook_2026':('6-7','1-2','https://service.moenv.gov.tw/File/Get/moenv/zh-tw/52auwpIH9IlamcE'),'monthly_455':('6-1','2','https://service.moenv.gov.tw/File/Get/moenv/zh-tw/7ueRTnIPr0gLMMV')}
def run():
 p=Path('src/tw_publication_facts.csv')
 groups=collections.defaultdict(list)
 with p.open('r',encoding='utf-8-sig')as f:
  for v in csv.DictReader(f):
   overall=v['region']=='全域'
   scope='total' if overall else 'county_city'
   period=v['period']
   frequency='year' if len(period)==4 else 'month'
   tab,page,url=refs[v['publication']]
   if not overall and frequency=='month':page='3'
   odor=int(v['odor_cases']);total=int(v['all_environmental_cases'])
   assert 0<=odor<=total
   groups[frequency,scope].append(dict(country='TW',source_id='tw_moenv',scope=scope,area=v['region'],period=period,frequency=frequency,
    odor_cases=odor,all_environmental_cases=total,odor_printed_dash=int(v['odor_printed_dash']),
    publication=v['publication'],source_table=tab,pdf_page=page,url=url))
 for f in ('year','month'):
  whole=groups[f,'total'];units=groups[f,'county_city']
  assert len(whole)==15 and len(units)==22 and len(set(t['area'] for t in units))==22
  assert len(set(t['period']for t in whole))==len(whole)
  assert all(t['period']==whole[-1]['period']for t in units)
  for var in ('odor_cases','all_environmental_cases'):
   assert sum(t[var]for t in units)==whole[-1][var]
  for g in ['total','county_city']:
   ctocsv(P/('tw_'+g+'_'+f+'.csv'),groups[f,g])
 thisyear=[r for r in groups['month','total'] if r['period'].startswith('2026-')]
 assert (sum(r['odor_cases'] for r in thisyear),sum(r['all_environmental_cases'] for r in thisyear))==(57100,232867)
 with (P/'taipei_annual.csv').open(encoding='utf-8-sig')as f:
  taipei=next(r for r in csv.DictReader(f) if r['year']=='2025')
 yearbook=next(r for r in groups['year','county_city'] if r['area']=='臺北市')
 assert all(int(taipei[t])==yearbook[t] for t in ('odor_cases','all_environmental_cases'))
 log('build','MOENV totals and 22 counties and cities reconcile for 2025 and Oct. 2026, including 2025 Taipei via two sources.')
if __name__=='__main__':run()
