from net import *
import collections
BASE='https://donnees.montreal.ca/api/3/action/'
def run():
 p=get('montreal/meta.json',BASE+'package_show',{'id':'requete-311'})
 links=json.loads(p.read_bytes())['result']['resources']
 keys='ID_UNIQUE,NATURE,ACTI_NOM,ARRONDISSEMENT,DDS_DATE_CREATION,LOC_LONG,LOC_LAT,DERNIER_STATUT'
 for i in [0,1,3,4]:
  m=links[i+1]
  if i==2:continue # 2017–18 is included in the broader 2016–18 archive
  pm={'resource_id':m['id'],'q':'odeur','limit':10000,'fields':keys}
  try:
   p=get('montreal/part'+str(i)+'.json',BASE+'datastore_search',pm,timeout=180,tries=3)
   data=json.loads(p.read_bytes())['result'];a=data['records']
   assert data['total']==len(a)
   log('montreal',f"{i} {len(a)} {collections.Counter(q['ACTI_NOM']for q in a).most_common(6)}")
  except Exception as e:log('montreal',f'{i} {str(e)[:130]}')
if __name__=='__main__':run()
