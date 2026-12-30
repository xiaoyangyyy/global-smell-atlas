from net import *
from concurrent.futures import ThreadPoolExecutor
def wx(ident,start,end):
 pm={'station':ident,'data':['tmpf','dwpf','relh','drct','sknt','p01i'],'year1':start,'month1':1,'day1':1,'year2':end,'month2':1,'day2':1,'tz':'Etc/UTC','format':'onlycomma','latlon':'yes','elev':'no','missing':'M','trace':'T','direct':'no','report_type':3}
 def valid(f):
  if not firstrow(f).startswith(b'station,valid,'):raise ValueError(firstrow(f)[:100])
 return get('iem/'+ident+f'_{start}_{end}.csv','https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py',pm,timeout=360,check=valid,tries=3,delay=2)
def tri(y):
 return get('tri/'+str(y)+'_US.csv',f'https://data.epa.gov/efservice/downloads/tri/mv_tri_basic_download/{y}_US/csv',check=tabcheck,timeout=300,tries=3)
if __name__=='__main__' and 'test' in sys.argv:
 with ThreadPoolExecutor(2) as pool:
  tasks=[pool.submit(wx,'AGC',2016,2027),pool.submit(tri,2024)]
  for t in tasks:
   try:
    p=t.result();print(p,p.stat().st_size,firstrow(p)[:260])
   except Exception as e:print(str(e)[:200])
def collect():
 from select_stations import pick
 counts=pick()
 ny=['NYC','LGA','JFK','EWR']
 site_list=ny+[k for k,n in counts.most_common() if n>=300 and k not in ny]
 site_list += [k for k in ['DAY','MGY','SFB','OAK','BWI','HWD','CVG','TTD'] if k not in site_list]
 log('weather',' '.join(site_list))
 for st in site_list:
  try:
   p=wx(st,2010 if st in ny else 2016,2027)
   log('weather',f'{st} {p.stat().st_size}')
  except Exception as e:log('weather',f'{st} failed: {str(e)[:120]}')
if __name__=='__main__' and 'test' not in sys.argv:collect()

