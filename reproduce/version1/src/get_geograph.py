from net import *
import gzip
def valid(p):
 with gzip.open(p) as f:assert b'\t' in f.readline()
if __name__=='__main__':
 for nm in ['base','text','extra']:
  for ext in ('schema','tsv.gz'):
   key='gridimage_'+nm+'.'+ext
   p=get('geograph/'+key,'https://data.geograph.org.uk/dumps/'+key,timeout=150,tries=3,check=valid if ext=='tsv.gz' else None,delay=1)
   log('gb',f'{nm} {ext} {p.stat().st_size}')
