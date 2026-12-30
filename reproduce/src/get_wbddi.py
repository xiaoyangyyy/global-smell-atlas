"""Search the World Bank public catalogue and fetch only published variable-level DDI metadata."""
from net import *
BASE='https://microdata.worldbank.org/index.php/'
def list_q():
 results={}
 for term in ['smell','odour','odor','odeur','odeurs','olores','mal olor','mauvaise odeur','stench','bad smells','stink','foul smell','mau cheiro','unpleasant smell','rotten smell','malodorous']:
  seen=set()
  for offset in range(0,160,15):
   try:
    p=get(f'wb/search/{term.replace(" ","_")}_{offset}.json',BASE+'api/catalog/search',params={'sk':term,'offset':offset},timeout=40,tries=2,delay=1.25)
    data=json.loads(p.read_bytes())['result']
    if offset==0:print(term,data['found'],flush=True)
    ins=[r['id']for r in data['rows']]
    if set(ins)<=seen:print('repeated/end',offset);break
    seen.update(ins)
    for r in data['rows']:
     doc={k:r[k]for k in ('id','idno','title','nation','year_start','year_end','doi','authoring_entity','repositoryid')}
     doc['keywords']=results.get(r['id'],{}).get('keywords',[])+[term]
     results[r['id']]=doc
    if offset+len(ins)>=data['found']:break
   except Exception as ex:
    print(str(ex)[:120]);break
  Path('tmp/wb_index.json').write_text(json.dumps(results,ensure_ascii=False),encoding='utf8')
 print('catalog',len(results))
def download(ids):
 for k in ids:
  try:
   d=get('wb/meta/'+str(k)+'.xml',BASE+'metadata/export/'+str(k)+'/ddi',timeout=45,tries=2,delay=1.5)
   print(k,d.stat().st_size,flush=True)
  except Exception as ex:
   print(str(ex)[:100])
   if getattr(getattr(ex,'response',None),'status_code',None)in(403,429):break
if __name__=='__main__':
 if len(sys.argv)>1:download(sys.argv[1:])
 else:list_q()
