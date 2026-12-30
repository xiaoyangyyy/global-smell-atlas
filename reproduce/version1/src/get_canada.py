from net import *
from get_context import ingest
import zipfile
from concurrent.futures import ThreadPoolExecutor
def tor():
 ingest('ca/toronto.json',None,'https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/package_show?id=311-service-requests-customer-initiated')
 for d in json.load(open('raw/ca/toronto.json'))['result']['resources']:
  if d.get('format')!='ZIP':continue
  yr=re.findall(r'20[1-2][0-9]',d['name'])[0];key=f'ca/tor_{yr}.zip'
  try:
   p=get(key,d['url'],check=lambda p:zipfile.ZipFile(p).infolist(),delay=1)
   log('ca',f'{yr} {zipfile.ZipFile(p).namelist()[0]}')
  except Exception as e:log('ca',str(e)[:110])
def van():
 root='https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/3-1-1-service-requests/exports/csv'
 p=get('ca/van.csv',root,{'select':'service_request_type,service_request_open_timestamp,status,local_area,latitude,longitude','where':"service_request_type='Sewer Odour Case'",'timezone':'UTC'},check=tabcheck)
 print('van',p.stat().st_size)
def cal():
 p=get('ca/cal.csv','https://data.calgary.ca/resource/iahh-g8bj.csv',{'$select':'service_request_id,requested_date,status_description,service_name,comm_name,longitude,latitude', '$where':"service_name in ('UEP - Odour Inquiries','z - WATS - Odour Complaints')",'$limit':50000},check=tabcheck,timeout=210)
 print('cal',p.stat().st_size)
def ed():
 p=get('ca/edtypes.csv','https://data.edmonton.ca/resource/q7ua-agfg.csv',{'$select':'service_description,count(*) as n','$group':'service_description','$limit':20000},timeout=300,check=tabcheck)
 print([i[:140] for i in p.read_text(encoding='utf8').splitlines() if re.search('odou?r|smell',i,re.I)])
if __name__=='__main__':
 with ThreadPoolExecutor(4) as pool:
  tasks=[pool.submit(g) for g in [tor,van,cal,ed]]
  for t in tasks:
   try:t.result()
   except Exception as e:print(str(e)[:180])
