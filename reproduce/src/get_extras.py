from net import *
from urllib.parse import urlparse
import csv
MED={
 'africa':('6tyv663nrs',1,['FINAL DATA.csv']),
 'oman':('dkfwj76kx6',3,['Combined_TripAdvisor']),
 'india':('f3bdjxcb4b',1,['PeriyarTiger','TajMahal']),
 'bengali':('btk4wbsrng',1,['BanTABSA.csv','README.md']),
 'indonesia':('9vhzg5wkf9',1,['dataset_merged','README.md','datasheet.md'])
}
def plain(p):return json.loads(p.read_bytes())
def med(label):
 no,v,pref=MED[label]
 u='https://data.mendeley.com/public-api/datasets/'+no+'/files'
 rd=plain(get('studies/'+label+'_files.json',u,{'folder_id':'root','version':v},check=jscheck))
 for i,r in enumerate(rd):
  if not any(r['filename'].startswith(t)for t in pref):continue
  m=r['content_details'];ext=r['filename'].split('.')[-1].lower();u=m['download_url']
  assert urlparse(u).netloc=='data.mendeley.com'
  p=get(f'studies/{label}{i}.{ext}',u,tries=3,timeout=90)
  assert sha(p)==m['sha256_hash']
  log('extras',f'{label} {p.name} {p.stat().st_size}')
def zen(no,k):
 data=plain(get(f'zen/{k}.json',f'https://zenodo.org/api/records/{no}'))
 assert data['metadata']['license']['id']in ('cc-by-4.0','cc-by-nc-4.0')
 for i,r in enumerate(data['files']):
  if r['size']>180000000:continue
  ext='tar.gz' if r['key'].endswith('.tar.gz')else r['key'].split('.')[-1]
  p=get(f'zen/{k}{i}.{ext}',r['links']['self'],tries=4,timeout=140)
  with p.open('rb')as f:assert 'md5:'+hashlib.file_digest(f,'md5').hexdigest()==r['checksum']
  log('extras',f'{k} {p.name} {p.stat().st_size}')
def ams():
 root='https://api.data.amsterdam.nl/v1/meldingen/meldingen/'
 pm={'subcategorie[like]':'*stank*','datumMelding[lte]':'2026-12-29'}
 p=get('nl/amsterdam_meta.json',root,dict(pm,_count='true',_pageSize=1))
 data=json.loads(p.read_bytes());reported=data['page']['totalElements']
 opts=dict(pm,_format='csv',_fields='id,hoofdcategorie,subcategorie,datumMelding,tijdstipMelding,datumOverlast,tijdstipOverlast,externeStatus,meldingType,meldingSoort,gbdStadsdeelNaam,latitudeVisualisatie,longitudeVisualisatie')
 p=get('nl/amsterdam.csv',root,opts,check=tabcheck,timeout=190)
 with p.open('r',encoding='utf-8-sig',newline='') as f:n=sum(1 for v in csv.DictReader(f))
 log('extras',f'Amsterdam {n} expected {reported}')
def run():
 for key,func in [('amsterdam',ams)]+[(k,lambda k=k:med(k))for k in MED]+[('webis',lambda:zen(3266882,'webis'))]:
  try:func()
  except Exception as ex:log('extras',f'FAILED {key} {str(ex)[:139]}')
if __name__=='__main__':run()
