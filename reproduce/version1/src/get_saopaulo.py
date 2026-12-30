"""São Paulo SP156, explicit public CSV archives selected from the CKAN catalog."""
from net import *
from get_context import ingest
def archive_catalog():
 ingest('sp/catalog.json',None,'https://dados.prefeitura.sp.gov.br/api/3/action/package_search?q=156')
 d=next(m for m in json.load(open('raw/sp/catalog.json',encoding='utf8'))['result']['results'] if m['id']=='0aecfa2b-aa3a-40d4-8183-0d4351b7fd0a')
 result={}
 for v in d['resources']:
  if v['format'].lower().strip('.')!='csv':continue
  match=re.search(r'(\d)\s*[°ºo]?\s*(BIM|TRI|SEM)\s*(20\d\d)',v['name'].upper())
  if not match:continue
  n,kind,y=match.groups();key=f'{y}_{kind}{n}'
  if not (2012<=int(y)<=2026):continue
  assert key not in result and 'prefeitura.sp.gov.br' in v['url']
  result[key]=v
 return result
def run():
 data=archive_catalog()
 log('sp',' '.join(data))
 for key,v in data.items():
  try:
   k='sp/'+key+'.csv'
   if key in ('2017_TRI3','2017_TRI4','2020_TRI3'):continue  # selected XLSX originals
   p=get(k,v['url'],tries=3,delay=0.8,timeout=130,check=tabcheck)
   log('sp',f'{key} {p.stat().st_size}')
  except Exception as e:log('sp',f'{key} failed {str(e)[:100]}')
if __name__=='__main__':run()

