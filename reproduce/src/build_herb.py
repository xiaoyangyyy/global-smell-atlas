"""Georeferenced herbarium source. A separate historical catalogue. Do not infer human exposure or a historical city boundary."""
from common_world import *
from nature_terms import classify,HANDLED
from ontology import put
import html
RULES=r"""(?i)\b(?:(?:flowers?|fls?\.?|inflorescen\w*|blossoms?|leaves|woods?|bark|plant|herb|fruits?|foliage|petals?|corolla|latex|tree|folhas?|flor\w*)[\s,:.-]+(?:[\w-]+[\s,:.-]+){0,3}(?:fragrant|(?:sweetly |slightly |heavily |strongly |faintly |sweet-|sweet )?scented|sweet[- ]smelling)|(?:fragrant|scented)[ -]?(?:white |pink |yellow |small )?(?:flowers?|leaves|blossoms?|fls|foliage)|(?:odor|odour|olor|smell) (?:forte|agradável|desagrad\w+|f[ée]tid\w*|adocicad\w*|aromático|de \w+|like \w+)|(?:odor|odour|aroma|olor|smell) (?:of|a)\s+\w+|(?:flor(?:es)?|folhas?) (?:[a-zà-ú]+ ){0,3}(?:cheiros\w*|odor[ií]fer\w*|perfumad\w*|fragrantes?))\b"""
PART=re.compile(RULES)
DEAD=re.compile(r'''\b(?:not|no|none|lacks?|very rarely|unfragrant|sem|sin|não|without|no[t]? detected|no se|lacking|inodora|odorless|odourless|unscented|if|sometimes|usually|probably|inodoras|label says|teste|market|in cultivation|based on|rubber stamp|possibly|brochure|concept|determination history|known as)\b|[?？]|https?://''')
RISK={'EX','EW','CR','EN','VU','NT'}
def scan():
 seen=set();keyset=set();repeated=collections.Counter();a=collections.Counter();notes=[];cur={}
 files=sorted((RAW/'gb').glob('herb_*_?????.json'))
 for p in files:
  if not Path(str(p)+'.source.json').is_file():continue
  d=js(p);term=p.stem.split('_')[1]
  cur[term]=[d['count'],d['offset']+len(d['results'])]
  for v in d['results']:
   a['raw_hits']+=1
   code=str(v.get('key'))
   if code in seen:a['repeated_gbif_id']+=1;continue
   seen.add(code)
   t=textnorm(html.unescape(v.get('occurrenceRemarks')or''))
   if not t or len(t)>1500:a['missing_or_long_note']+=1;continue
   if v.get('countryCode')not in area_map()or v['countryCode']in US or v.get('kingdomKey')!=6 or v.get('basisOfRecord')!='PRESERVED_SPECIMEN':a['scope']+=1;continue
   if v.get('dataGeneralizations') or v.get('informationWithheld') or v.get('iucnRedListCategory')in RISK or (v.get('coordinateUncertaintyInMeters')or 0)>5000:
    a['protected_or_large_extent']+=1;continue
   lic=v.get('license')or''
   if not re.search(r'creativecommons.org/(?:licenses/by(?:-nc)?/4\.0|publicdomain/zero/1\.0)',lic):a['rights']+=1;continue
   if not all(v.get(k)for k in ['year','month','day','datasetKey','decimalLatitude','decimalLongitude'])or v.get('occurrenceStatus')not in ('DETECTED','PRESENT'):
    a['missing_or_absent']+=1;continue
   try:date=dt.date(v['year'],v['month'],v['day'])
   except ValueError:a['invalid_day']+=1;continue
   if date.isoformat()!=(v.get('eventDate')or'')[:10]or not '1900-01-01'<=date.isoformat()<='2026-12-29':a['date_flags']+=1;continue
   if any(z in (v.get('issues')or[])for z in ['COORDINATE_PRECISION_INVALID','GEODETIC_DATUM_INVALID','COUNTRY_COORDINATE_MISMATCH','COORDINATE_REPROJECTION_FAILED','COORDINATE_REPROJECTION_SUSPICIOUS','ZERO_COORDINATE','COORDINATE_INVALID','RECORDED_DATE_INVALID','RECORDED_DATE_UNLIKELY']):a['source_flags']+=1;continue
   if DEAD.search(t):a['negative_or_unresolved']+=1;continue
   z=classify(t);m=PART.search(t)
   if not (m or z):a['weak_cue']+=1;continue
   lat=round(float(v['decimalLatitude']),1);lon=round(float(v['decimalLongitude']),1)
   if not -90<=lat<=90 or not -180<=lon<=180 or abs(lat)+abs(lon)<0.001:a['point_invalid']+=1;continue
   taxon=v.get('speciesKey')or v.get('taxonKey')or v.get('genus')
   if not taxon:a['missing_taxon']+=1;continue
   key=(v['countryCode'],date,lat,lon,taxon)
   if key in keyset:a['shared_collecting_unit']+=1;continue
   keyset.add(key);repeated[t]+=1
   sec=m[0] if m else t[max(0,z[-2]-29):z[-1]+29]
   category='flower' if re.search(r'\b(?:flowers?|fls|flor\w*|blossoms?|inflorescen\w*)\b',sec)else 'vegetation'if re.search(r'\b(?:leaves|foliage|wood|bark|leaf|folhas?)\b',sec)else'nature_other'
   rec=rid('gbh',code);notes.append(dict(record_id=rec,gbif_key=code,dataset_key=v['datasetKey'],text=t,cc=v['countryCode'],date=date,category=category,latitude=lat,longitude=lon,license=lic,handled=bool(HANDLED.search(t)),acc=v.get('coordinateUncertaintyInMeters')))
 print(a,'draft n',len(notes),'sets',len(set(v['dataset_key']for v in notes)),flush=True)
 groups=collections.defaultdict(list)
 for q in notes:
  if len(q['text'])>38 and repeated[q['text']]>3:a['reused_text']+=1;continue
  groups[q['dataset_key']].append(q)
 # Retain groups with a usable registry DOI and publisher credit.
 return groups,a,cur
def check_pub(key):
 p=get('gb_pub/'+key+'.json','https://api.gbif.org/v1/dataset/'+key,tries=2,timeout=26,delay=.72)
 d=js(p)
 if not d.get('doi')or not d.get('title'):return None
 origin=d.get('citation')or{}
 citation=(origin.get('text')if isinstance(origin,dict)else str(origin))or d['title']
 citation=' '.join(citation.split())
 return dict(dataset_key=key,title=' '.join(d['title'].split()),source_doi='https://doi.org/'+d['doi'],credit_as_published=citation,source_url='https://www.gbif.org/dataset/'+key)
def run():
 groups,a,cur=scan();series=[];refs=[];pub=[]
 # Limit the number of registry lookups. Material from uncredited sets is excluded.
 for ix,(key,items)in enumerate(sorted(groups.items(),key=lambda q:(-len(q[1]),q[0]))):
  if ix%15==0:log('herb','registry '+str(ix)+' of '+str(len(groups)))
  try:credit=check_pub(key)
  except Exception as ex:
   if getattr(getattr(ex,'response',None),'status_code',None)in(403,429):raise
   credit=None
  if not credit:a['no_registry_doi_or_title']+=len(items);continue
  pub.append(dict(**credit,records=len(items)))
  for q in items:
   uid=q['record_id'];d=q['date']
   row=dict(record_id=uid,source_id='gbif_herbarium',observation_type='specimen_annotation',country=q['cc'],location_basis='specimen_grid',place_type='plant_observation',odor_status='text_mention',native_category='PRESERVED_SPECIMEN',extraction_rule='botanical_remarks',quality_flags='specimen_context')
   put(row,[q['category']]);coords(row,q['latitude'],q['longitude'],1)
   stamp(row,d.isoformat(),None,'day','specimen_collection')
   if q['handled']:flag(row,'handled_specimen')
   if not q['acc']:flag(row,'unknown_point_accuracy')
   series.append(row)
   refs.append(dict(record_id=uid,country=q['cc'],dataset_key=key,source_url='https://www.gbif.org/occurrence/'+q['gbif_key'],license=q['license']))
 export(series,'gbif_herbarium','supplements')
 ctocsv(M/'herbarium_sources.csv',pub)
 ctocsv(M/'herbarium_attribution.csv',refs)
 ctocsv(M/'herbarium_search.csv',[dict(search_term=k,reported_records=n,read_records=m,partial=m<n) for k,(n,m)in cur.items()])
 print('retained',len(series),len(set(q['country']for q in series)),'catalogues',len(pub),flush=True)
 jwrite(Path('tmp/gb_audit.json'),dict(search_counts=cur,filter_counts=a,records=len(series),sources=len(pub)))
 assert a['raw_hits']==sum(v for k,v in a.items()if k!='raw_hits')+len(series)
if __name__=='__main__':run()
