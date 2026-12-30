"""Download each selected public file once. Local checksums; no tokens or login."""
from pathlib import Path
import sys,re,os,hashlib,time,datetime as dt,requests,json,threading,random
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
for s in ['raw','tmp','log','cache','qa','release']:Path(s).mkdir(exist_ok=True)
RAW=Path('raw')
OUT=Path('release')
UTC=dt.timezone.utc
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def log(k,s):
 ss=dt.datetime.now(UTC).isoformat()+' '+str(s)
 print(ss,flush=True)
 with open('log/'+k+'.log','a',encoding='utf-8') as f:f.write(ss+'\n')
def get(k,url,params=None,timeout=100,tries=4,delay=0.3,check=None,headers=None,refetch=False):
 p=RAW/k
 p.parent.mkdir(parents=True,exist_ok=True)
 meta=Path(str(p)+'.source.json')
 if p.exists() and meta.exists() and not refetch:return p
 dest=p.with_name(p.name+'.part')
 for n in range(tries):
  try:
   with requests.get(url,params=params,headers=headers or {},stream=True,timeout=(18,timeout)) as r:
    r.raise_for_status()
    with dest.open('wb') as f:
     for c in r.iter_content(1024*192):f.write(c)
    if not dest.stat().st_size:raise ValueError('No payload')
    if check:check(dest)
    m=dict(path=k,url=r.url,requested=requests.Request('GET',url,params=params).prepare().url,accessed_utc=dt.datetime.now(UTC).isoformat(timespec='seconds'),bytes=dest.stat().st_size,sha256=sha(dest),last_modified=r.headers.get('Last-Modified'))
   dest.replace(p);meta.write_text(json.dumps(m,ensure_ascii=False,indent=1),encoding='utf8')
   if delay:time.sleep(delay)
   return p
  except Exception as e:
   log('network',f'{k} try {n+1}: {str(e)[:200]}')
   if n+1==tries or isinstance(e,requests.HTTPError) and e.response.status_code in [400,401,403,404,410,422]:raise
   time.sleep(min(60,2**(n+1)+random.random()))
def jscheck(p):
 d=json.loads(p.read_bytes())
 if not isinstance(d,list):raise TypeError(str(d)[:100])
def fetchjson(k,url,params=None,**kw):
 return json.loads(get(k,url,params,check=jscheck,**kw).read_bytes())
def time_s(d):return int(dt.datetime.fromisoformat(d).replace(tzinfo=UTC).timestamp())
def firstrow(p):
 with p.open('rb') as f:return f.readline(4096)
def tabcheck(p):
 b=firstrow(p)
 if b.lstrip().startswith(b'<') or not any(d in b for d in (b',',b';',b'\t')):raise ValueError(b[:80])

