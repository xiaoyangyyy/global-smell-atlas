"""Alternative original SP156 quarterly exports (no duplicate inclusion)."""
from get_saopaulo import *
import zipfile
def other_catalog():
 d=next(m for m in json.load(open('raw/sp/catalog.json',encoding='utf8'))['result']['results'] if m['id']=='0aecfa2b-aa3a-40d4-8183-0d4351b7fd0a')
 result={}
 for v in d['resources']:
  if v['format'].lower().strip('.')!='xlsx':continue
  match=re.search(r'(\d)\s*[°ºo]?\s*(BIM|TRI|SEM)\s*(20\d\d)',v['name'].upper())
  if not match:continue
  n,kind,y=match.groups();key=f'{y}_{kind}{n}'
  if not (2012<=int(y)<=2026):continue
  assert key not in result and 'prefeitura.sp.gov.br' in v['url']
  result[key]=v
 return result
def checkxlsx(p):
 with zipfile.ZipFile(p) as z:assert 'xl/worksheets/sheet1.xml' in z.namelist()
def fetch(keys):
 data=other_catalog()
 for k in keys:
  try:
   v=data[k];p=get('sp_xlsx/'+k+'.xlsx',v['url'],check=checkxlsx,tries=3,delay=1.,timeout=120)
   log('sp_xlsx',f'{k} {p.stat().st_size} {v["size"]}')
   with zipfile.ZipFile(p) as z:
    for m in z.infolist():
     if re.match('xl/worksheets/sheet[0-9]+.xml',m.filename):
      with z.open(m) as f:print(k,m.filename,re.findall(b'<dimension .*?/>',f.read(2500))[:1],flush=True)
  except Exception as e:log('sp_xlsx',f'{k} failed {str(e)[:115]}')
if __name__=='__main__':fetch(sys.argv[1:] or ['2020_TRI3','2017_TRI3','2017_TRI4','2024_TRI2','2020_TRI4'])

