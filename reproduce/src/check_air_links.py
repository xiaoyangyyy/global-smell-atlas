from core import *
from screen_reviews import cities
def run():
 shared=[];owners={};alln=0
 market=dict()
 for i,paths in enumerate([Path('../smell30/raw/inside'),Path('raw/inside')]):
  for p in sorted(paths.glob('*_listings.csv')):
   with p.open(encoding='utf-8-sig',newline='') as f:
    key=p.stem.replace('_listings','')
    r=csv.reader(f);head=next(r);assert head[0]=='id'
    to=collections.Counter()
    for row in r:
     if not row:continue
     alln+=1;k=int(row[0]);o=owners.setdefault(k,key)
     if o!=key:to[o]+=1
    if to:shared.extend((key,b,n) for b,n in to.items())
 print(len(owners),alln,shared)
 Path('qa/overlap.json').write_text(json.dumps(dict(distinct_listings=len(owners),all_listings=alln,overlap=shared)),encoding='utf8')
if __name__=='__main__':run()
