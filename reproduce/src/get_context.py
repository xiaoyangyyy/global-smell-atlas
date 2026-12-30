from net import *
import zipfile,shutil
def ingest(k,path,url):
 p=RAW/k
 meta=Path(str(p)+'.source.json')
 if meta.exists():return
 if not Path(path).exists():
  get(k,url);return
 p.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(path,p)
 meta.write_text(json.dumps(dict(path=k,url=url,requested=url,accessed_utc=dt.datetime.fromtimestamp(Path(path).stat().st_mtime,UTC).isoformat(timespec='seconds'),bytes=p.stat().st_size,sha256=sha(p)),ensure_ascii=False,indent=1),encoding='utf-8')
def run():
 ingest('taipei/annual.csv','cache/tp35','https://tsis.dbas.gov.taipei/statis/webMain.aspx?sys=220&ymf=8000&kind=21&type=0&funid=a05034501&cycle=4&outmode=12&compmode=0&outkind=1&deflst=2&nzo=1')
 ingest('dnoses/record.json','cache/zen','https://zenodo.org/api/records/5732853')
 ingest('geo/US.zip','cache/zipus','https://download.geonames.org/export/zip/US.zip')
 for i,v in enumerate(json.load(open('raw/dnoses/record.json'))['files']):
  p=get('dnoses/'+str(i)+'.csv',v['links']['self'],tries=3)
  assert hashlib.md5(p.read_bytes()).hexdigest()==v['checksum'].split(':')[1]
 for k,url in [('cities500.zip','https://download.geonames.org/export/dump/cities500.zip'),('admin.zip','https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_0_countries.zip')]:
  f=get('geo/'+k,url,check=lambda p:zipfile.ZipFile(p).infolist())
  print(k,f.stat().st_size)
if __name__=='__main__':run()
