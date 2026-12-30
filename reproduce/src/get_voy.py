"""Download a Wikimedia public text dump, verify integrity and extract short candidate contexts locally."""
from net import *
H={"User-Agent":"GlobalSmellAtlas/2.0 (https://github.com/xiaoyangyyy; public geospatial research)"}
def fetch(lang='en'):
 base='https://dumps.wikimedia.org/'+lang+'wikivoyage/latest/'
 prefix=lang+'wikivoyage-latest-'
 fn=prefix+'pages-articles.xml.bz2'
 try:
  check=get('voy/'+prefix+'sha1sums.txt',base+prefix+'sha1sums.txt',headers=H,tries=2).read_text('utf8')
  sums={a.split()[-1].lstrip('*'):a.split()[0] for a in check.splitlines()}
 except Exception as e:print(str(e)[:92]);sums={}
 p=get('voy/'+fn,base+fn,headers=H,timeout=110,tries=2)
 with p.open('rb')as f:q=hashlib.file_digest(f,'sha1').hexdigest()
 match=next((v for k,v in sums.items() if re.match(lang+r'wikivoyage-\d{8}-pages-articles\.xml\.bz2$',k)),sums.get(fn))
 if match:assert q==match,(q,match)
 print('Wikivoyage',lang,p.stat().st_size,q,match,flush=True)
 return p
if __name__=='__main__':
 for i in sys.argv[1:]or['en']:fetch(i)
