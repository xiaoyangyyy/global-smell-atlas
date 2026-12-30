"""Structured scent fields; include explicit absences. Require observations and fields by the same contributor."""
from common_world import *
from nature_terms import TERMS,HANDLED,MOOD_NEG,MOOD_POS
from get_inat_fields import WORDS
from spatial import locate
from ontology import put
NONE={'no','no smell','no odor','no odour','none','none detected','odorless','odourless','no discernable smell','no discernible smell','no discernible odour','no smell discernible','none discernible','none noticeable','nothing discernible','nothing smells'}
BAD=re.compile(r"^$|none|nothing|\b(?:nil|nine|no|not|unknown|non|indistinct|unable|n/a|unclear|never|without|uncertain|couldn't|notable|maybe|insignificant|unsure|unspecified|not sure|don't|didn't|recorded|undetermined|dunno|forgot|unsmelled|missing)\b|никак|отсутств|нет|не |без |без$|\?|https?://|[0-9]|^i smelled$|^smell$|^could not|^correa$|^see ")
def run():
 seen=set(x['record_id']for x in loadrows(M/'inaturalist_attribution.csv'))
 taken=set();candidate=[];meta=[];roll=collections.Counter();removed=set();fieldseq={}
 for file in sorted((RAW/'inat_fields').glob('f*_????????????.json')):
  fid=int(file.stem[1:].split('_')[0])
  for obs in js(file)['results']:
   roll['raw']+=1
   uid=rid('inat',obs['id'])
   if uid in seen or uid in taken:continue
   if obs.get('geoprivacy')not in (None,'open')or obs.get('obscured')or obs.get('taxon_geoprivacy')not in (None,'open')or (obs.get('positional_accuracy')or 0)>2000:continue
   if obs.get('license_code')not in ('cc0','cc-by','cc-by-nc','cc-by-sa','cc-by-nc-sa') or 1 in (obs.get('place_ids')or[]):continue
   if not obs.get('observed_on')or not '2005-01-01'<=obs['observed_on']<='2026-12-29':continue
   owner=obs.get('user')or{}
   if not owner.get('login')or not owner.get('id'):continue
   for f in obs.get('ofvs')or[]:
    if f.get('field_id')!=fid or f.get('user_id')!=owner['id']:continue
    v=textnorm(f.get('value')).strip(' .;')
    negative=v in NONE
    if not negative and (len(v)<3 or len(v)>140 or BAD.search(v)):continue
    if fid in (8454,4597,3201)and v not in ('yes','no'):continue
    if not negative and not (v=='yes' or re.search(r'(?:scent|smell|odou?r|fragra|earth|soil|spicy|bad|good|faint|wax|fruit|garlic|oil|honey|herb|fragr|almond|anise|pepper|bleach|cabbage|catnip|champignon|chocolate|chemic|chlor|citr|coumarin|curry|grass|flower|disgust|floral|foul|honey|javel|leaf|lemon|m[eä]hl|mealy|mild|metalic|mushroom|nitrous|pleasant|vinegar|onion|sour|sweet|radish|unangenehm|fish|smok|coconut|cinnamon|grape|perfume|salty|cheesy|pungent|spice|strong|vanilla|bread|resin|mint|rancid|urine|rotten|rosey|yeast|savory|salmon|unpleasant|acrid|leaves|apple|soap|fern|plastic|potato|stink|roses|meat|tomato)',v)):continue
    a,b=map(float,obs['location'].split(','))
    sig=(owner['id'],obs['observed_on'],round(a,2),round(b,2),v)
    if sig in removed:continue
    removed.add(sig);taken.add(uid)
    candidate.append(dict(record_id=uid,latitude=a,longitude=b,day=obs['observed_on'],value=v,fid=fid,negative=negative,link=obs['id'],credit='iNaturalist contributor '+owner['login'],license=obs['license_code'],icon=(obs.get('taxon')or{}).get('iconic_taxon_name'),acc=obs.get('positional_accuracy'),grade=obs.get('quality_grade')))
    break
 locate(candidate)
 cl=urban_class([round(q['latitude'],2)for q in candidate],[round(q['longitude'],2)for q in candidate])
 keep=[];addon=[]
 # A second screen against accepted notes, to avoid double-counting an observation.
 for q,gs in zip(candidate,cl):
  if q['country']not in area_map()or q['country']in US:continue
  icon=q['icon']or'unknown'
  kind={'Fungi':'fungus_observation','Plantae':'plant_observation'}.get(icon,'organism_observation')
  uid=q['record_id'];v=q['value'];neg=q['negative'];f=q['fid']
  r=dict(record_id=uid,source_id='inat_fields',observation_type='nature_note',country=q['country'],city=q['city'],location_basis='nature_'+q['geo_rule'],place_type=kind,odor_status='explicit_absence' if neg else 'text_mention',verification=q['grade'],native_category=icon,native_detail=WORDS[f],extraction_rule='organism_structured',quality_flags='organism_context')
  terms=['no_odor'] if neg else [k for k,rx in TERMS if rx.search(v)][:1]
  if not neg:
   if MOOD_POS.search(v):r['pleasantness']='positive'
   elif MOOD_NEG.search(v)or v=='unangenehm':r['pleasantness']='negative'
  put(r,terms,'nature_other')
  if HANDLED.search(v)or f==21354:flag(r,'handled_specimen')
  if not q['acc']:flag(r,'unknown_point_accuracy')
  coords(r,q['latitude'],q['longitude'],2)
  stamp(r,q['day'],None,'day','nature_observation_date')
  if gs<21:flag(r,'outside_urban_grid')
  (keep if gs>=21 else addon).append(r)
  meta.append(dict(record_id=uid,source_url='https://www.inaturalist.org/observations/'+str(q['link']),credit=q['credit'],license_code=q['license'],section='urban' if gs>=21 else'additional',ghsl_2020=int(gs),field_id=f,source_field=WORDS[f],change='Structured scent field normalized. Coordinates rounded. Original value omitted.'))
 ctocsv(M/'inat_fields_attribution.csv',meta)
 export(keep,'inat_fields');export(addon,'inat_fields','supplements')
 print(roll,'main',len(keep),len(set(v['country']for v in keep)),'supplement',len(addon),'explicit absence',sum(x['odor_status']=='explicit_absence'for x in keep+addon))
if __name__=='__main__':run()
