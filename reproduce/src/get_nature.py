"""Public, open-location, licensed observations, no images. Keep a conservative request rate."""
from net import *
import urllib.parse
TERMSET="""smell smells smelly smelled smelling smelt scent scented fragrance fragrant odour odor odourless aroma stinks stank stench stinky stinking perfumed
odeur odeurs odorant odorante parfum parfumée parfumé sentait puanteur puait
olor olores huele olía olian aromático fragancia hedor maloliente olía apesta
cheiro cheirosa perfumada cheiroso fragrância fedor
profumo odore profumati profumata puzza
Geruch Duft riecht roch duftend duftet Gestank
geur ruikt reuk stank geurig
запах запахом пахнет пахнут аромат ароматом воняет
koku kokusu zapach pachnie vůně voní lukt doft duftende geurige
bau harum wangi berbau mabango amoy
匂い 香り におい 臭い 香味 气味 香氣 氣味 香气 냄새 향기 กลิ่น
गंध सुगंध खुशबू رائحة عطر ריח cheiró
pong whiff reek reeked reeking floral-scented scentedness pongy""".split()
TERMS=list(dict.fromkeys(w for w in TERMSET if w not in ('odourless','cheiró','scentedness')))
ROOTURL='https://api.inaturalist.org/v2/observations'
FIELDS='id,description,observed_on,license_code,location,obscured,geoprivacy,place_ids,user.login,taxon.name,taxon.iconic_taxon_name,taxon.rank,taxon_geoprivacy,quality_grade,positional_accuracy,uri,time_observed_at,observed_time_zone,captive,created_at'
PER_PAGE=200
FINGERPRINTS={}
def fetch(q):
 term=TERMS.index(q);cursor=0;n=0;pages=0
 while True:
  name=f'inat/t{term:03d}_{cursor:012d}.json'
  pm=dict(q=q,search_on='description',license='cc-by,cc-by-nc,cc0,cc-by-sa,cc-by-nc-sa',geo='true',geoprivacy='open',not_in_place=1,per_page=PER_PAGE,order_by='id',order='asc',id_above=cursor,fields=FIELDS,d1='2005-01-01',d2='2026-12-29',created_d2='2026-12-29')
  def check(p):
   d=json.loads(p.read_bytes());assert 'results'in d and d['per_page']==PER_PAGE
   if d['results']:
    ids=[v['id'] for v in d['results']]
    assert min(ids)>cursor and ids==sorted(ids)
  p=get(name,ROOTURL,pm,delay=1.65,timeout=60,check=check,tries=6)
  d=json.loads(p.read_bytes());n+=len(d['results']);pages+=1
  if pages==1 or pages%20==0:log('inat',f'{term:03d} {q} p={pages} n={n} remaining_before_page={d["total_results"]}')
  if pages==1 and d['results']:
   sig=(d['total_results'],tuple(a['id']for a in d['results']))
   if sig in FINGERPRINTS:
    log('inat',f'{term:03d} {q} SAME_FIRST_PAGE_AS {FINGERPRINTS[sig]}')
    return
   FINGERPRINTS[sig]=q
  if len(d['results'])<PER_PAGE:break
  cursor=d['results'][-1]['id']
  if pages>1400:raise RuntimeError(q)
 log('inat',f'{term:03d} {q} DONE records={n} pages={pages}')
if __name__=='__main__':
 for q in (sys.argv[1:] or TERMS):
  try:fetch(q)
  except Exception as e:
   log('inat',f'FAILED {q} {repr(e)[:105]}')
   if getattr(getattr(e,'response',None),'status_code',None)in(401,403,429):raise
