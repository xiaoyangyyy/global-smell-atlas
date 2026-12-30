from net import *
url='https://api.smellpittsburgh.org/api/v2/'
enddate='2026-12-30'
def run():
 regs=fetchjson('cmu/regions.json',url+'regions')
 for r in regs:
  z=fetchjson('cmu/region%s.json'%r['id'],url+'regions/%s/zip_codes'%r['id'])
  log('cmu',f"{r['name']} {len(z)} {z[:1]}")
 for y in [2017,2024,2025,2026,2016,2015,2018,2019,2020,2021,2022,2023]:
  t0=time_s(str(y)+'-01-01'); t1=min(time_s(enddate),time_s(str(y+1)+'-01-01'))
  pm=dict(start_time=t0,end_time=t1-1)
  d=fetchjson(f'cmu/{y}.json',url+'smell_reports',pm,timeout=160)
  times=[i['observed_at'] for i in d]
  if times:assert t0<=min(times)<=max(times)<t1
  log('cmu',f'{y} {len(d)}')
if __name__=='__main__':run()

