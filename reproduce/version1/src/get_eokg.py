"""Download the CC BY 4.0 archive, verify the published checksum and use only textual event metadata."""
from net import *
from get_context import ingest
def fetch():
 ingest('eokg/metadata.json',None,'https://zenodo.org/api/records/10709703')
 rec=json.load(open('raw/eokg/metadata.json'))['files'][0]
 url=rec['links']['self'];n=rec['size'];f=RAW/'eokg'/'10709703.zip'
 meta=Path(str(f)+'.source.json')
 if f.exists() and meta.exists():return f
 part=f.with_suffix('.part')
 step=48*1024*1024
 with part.open('ab') as stream, requests.Session() as session:
  while stream.tell()<n:
   lo=stream.tell();hi=min(n-1,lo+step-1)
   for i in range(35):
    try:
     with session.get(url,headers={'Range':f'bytes={lo}-{hi}'},stream=True,timeout=(30,150)) as r:
      if r.status_code in (401,403,404):raise PermissionError(str(r.status_code))
      assert r.status_code==206 and r.headers.get('Content-Range','').startswith(f'bytes {lo}-{hi}/'),r.status_code
      for c in r.iter_content(256*1024):stream.write(c)
      stream.flush()
      if stream.tell()>hi+1:raise ValueError('archive size')
      if stream.tell()==hi+1:break
      lo=stream.tell()
    except PermissionError:raise
    except Exception as ex:
     if i==34:raise
     log('eokg',f'block at {lo} {str(ex)[-90:]}')
     lo=stream.tell()
     if lo==hi+1:break
     time.sleep(min(90,5*(2**i))+random.random())
   log('eokg',f'{stream.tell()} of {n} bytes')
   time.sleep(1.2)
 with part.open('rb') as data:assert hashlib.file_digest(data,'md5').hexdigest()==rec['checksum'].split(':')[1]
 part.replace(f)
 meta.write_text(json.dumps(dict(path='eokg/10709703.zip',url=url,requested=url,accessed_utc=dt.datetime.now(UTC).isoformat(timespec='seconds'),bytes=n,sha256=sha(f)),ensure_ascii=False,indent=1))
 log('eokg','verified')
 return f
if __name__=='__main__':fetch()


