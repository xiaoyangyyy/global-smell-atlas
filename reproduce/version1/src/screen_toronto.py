from net import *
import csv,zipfile,io,collections
def prepare():
 rows=[];counts=collections.Counter();sub=collections.Counter()
 for p in sorted(RAW.glob('ca/tor_*.zip')):
  with zipfile.ZipFile(p) as z:
   for it in z.infolist():
    if not it.filename.lower().endswith('csv'):continue
    with z.open(it) as f:
     c=csv.reader(io.TextIOWrapper(f,encoding='utf-8-sig',errors='replace',newline=''))
     names=[r.strip().lower() for r in next(c)]
     print(p.name,names[6],names[0],flush=True)
     assert names[0]=='creation date' and 'type' in names[6]
     n=0
     for j,r in enumerate(c,1):
      if len(r)<7:continue
      counts[p.stem]+=1
      if any(t in r[6].lower() for t in ('odour','odor','stench','smell')):
       rows.append([p.stem,j,r[0],r[1],r[5],r[6]])
       sub[r[6]]+=1;n+=1
     print(n,flush=True)
 with open('tmp/tor_odor.csv','w',encoding='utf-8',newline='') as f:
  w=csv.writer(f);w.writerow(['archive','row','created','status','ward','type']);w.writerows(rows)
 print(len(rows),sub,counts)
if __name__=='__main__':prepare()
