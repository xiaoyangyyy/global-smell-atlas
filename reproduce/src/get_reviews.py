"""One-time downloads of explicitly selected downloadable CC BY city files.
No website scraping or automated discovery. Do not republish the source files."""
from net import *
import gzip,csv
def get_one(k,path):
 base='https://data.insideairbnb.com/'+path
 def check(p):
  with gzip.open(p,'rb') as f:
   if b'listing_id' not in f.readline(4096):raise ValueError('unexpected reviews format')
 a=get(f'inside/{k}_listings.csv',base+'/visualisations/listings.csv',timeout=120,delay=2,check=tabcheck,tries=2)
 b=get(f'inside/{k}_reviews.csv.gz',base+'/data/reviews.csv.gz',timeout=150,delay=3,check=check,tries=2)
 log('ia',f'{k} complete {a.stat().st_size} {b.stat().st_size}')
if __name__=='__main__':
 for line in Path('src/cities.txt').read_text('utf-8-sig').splitlines():
  if not line.strip() or line.startswith('#'):continue
  k,country,name,tzone,path=line.split('|')
  if len(sys.argv)>1 and k not in sys.argv[1:]:continue
  try:get_one(k,path)
  except Exception as e:log('ia',f'{k} failed {str(e)[:160]}')

