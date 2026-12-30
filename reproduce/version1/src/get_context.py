from net import *
import zipfile,shutil
def ingest(k,path,url):
 return get(k,url)
def run():
 ingest('taipei/annual.csv',None,'https://tsis.dbas.gov.taipei/statis/webMain.aspx?sys=220&ymf=8000&kind=21&type=0&funid=a05034501&cycle=4&outmode=12&compmode=0&outkind=1&deflst=2&nzo=1')
 ingest('dnoses/record.json',None,'https://zenodo.org/api/records/5732853')
 ingest('geo/US.zip',None,'https://download.geonames.org/export/zip/US.zip')
 for i,v in enumerate(json.load(open('raw/dnoses/record.json'))['files']):
  if i!=1:continue
  p=get('dnoses/'+str(i)+'.csv',v['links']['self'],tries=3)
  assert hashlib.md5(p.read_bytes()).hexdigest()==v['checksum'].split(':')[1]
 for k,url in [('cities500.zip','https://download.geonames.org/export/dump/cities500.zip'),('admin.zip','https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_0_countries.zip')]:
  f=get('geo/'+k,url,check=lambda p:zipfile.ZipFile(p).infolist())
  print(k,f.stat().st_size)
if __name__=='__main__':run()
