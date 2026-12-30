"""Additional named observation fields. Never mix fields that conflate smell with taste."""
from get_nature import FIELDS,ROOTURL
from net import *
WORDS={2262:'Smell',21354:'Smell of Specimen',22838:'Odour - MYCOMAP',2487:'Odor',15977:'Odor — Macrofungi',8454:'Scent?',4597:'Any scent?',17276:'Geruch',19550:'Leaf aroma',19551:'Flower aroma',3201:'Aromatic?'}
def download(no,name):
 cursor=n=0
 while True:
  pm={'field:'+name:'','fields':FIELDS+',user.id,ofvs.field_id,ofvs.value,ofvs.name,ofvs.user_id',
      'per_page':200,'license':'cc-by,cc-by-nc,cc0,cc-by-sa,cc-by-nc-sa','geo':'true','geoprivacy':'open','not_in_place':1,'order_by':'id','order':'asc','id_above':cursor,'d1':'2005-01-01','d2':'2026-12-29','created_d2':'2026-12-29'}
  p=get(f'inat_fields/f{no}_{cursor:012}.json',ROOTURL,pm,timeout=42,tries=2,delay=2.25)
  data=json.loads(p.read_bytes());items=data['results']
  if data['total_results']>18000:raise ValueError('ignored field')
  if items:assert min(x['id']for x in items)>cursor
  if items and sum(any(f.get('field_id')==no for f in x.get('ofvs',[]))for x in items)<len(items)*.85:raise ValueError('field not returned')
  n+=len(items)
  if len(items)<200:break
  cursor=items[-1]['id']
 log('obsfield',f'{no} {name}: {n}')
if __name__=='__main__':
 for no,w in WORDS.items():
  try:download(no,w)
  except Exception as e:
   log('obsfield',str(e)[:100])
   if getattr(getattr(e,'response',None),'status_code',None)in (400,401,403,429):break
