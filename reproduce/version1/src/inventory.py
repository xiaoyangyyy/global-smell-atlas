"""Inventory of the actual downloads, using original public requests, never signed redirect targets."""
from core import *
import urllib.parse as up
def source(key):
 first=key.split('/')[0]
 if first=='ca':return 'canada311'
 if key=='geo/stations.csv':return 'station_catalogue'
 return {'inside':'inside_airbnb','cmu':'cmu','dnoses':'dnoses','nyc':'nyc311','geograph':'geograph','sp':'sp156','sp_xlsx':'sp156','kr':'kr_mcee','jp':'japan_fy','nsw':'nsw_epa814','taipei':'taipei_stat','iem':'iem_asos','tri':'epa_tri','geo':'georeferencing','eokg':'odeuropa'}[first]
def inventory():
 rows=[]
 for file in sorted(RAW.rglob('*.source.json')):
  rel=file.relative_to(RAW).as_posix().removesuffix('.source.json')
  if rel.startswith('pilot/') or rel=='dnoses/0.csv':continue
  obj=json.loads(file.read_bytes());p=RAW/rel
  url=obj['requested'];parts=up.urlsplit(url)
  assert parts.scheme in ['https','http'] and not parts.username and not parts.password and not re.search(r'(?i)[?&](?:password|key|credential|api_?key|token|signature|awsaccesskeyid)=',url)
  assert p.stat().st_size==int(obj['bytes'])and re.fullmatch('[0-9a-f]{64}',obj['sha256'])
  if 'rehash' in sys.argv:assert sha(p)==obj['sha256'],rel
  rows.append(dict(source_id=source(rel),download_path=rel,source_url=url,accessed_utc=obj['accessed_utc'],bytes=obj['bytes'],sha256=obj['sha256'],http_last_modified=obj.get('last_modified')))
  if len(rows)%40==0:print(len(rows),'sources checked',flush=True)
 ctocsv(OUT/'metadata/downloads.csv',rows)
 print(len(rows),'files',sum(int(r['bytes'])for r in rows),'bytes')
 print(collections.Counter(x['source_id'] for x in rows))
if __name__=='__main__':inventory()
