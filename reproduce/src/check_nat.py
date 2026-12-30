from core import *
import html
def stream(stem='*'):
 seen=set()
 for file in sorted((RAW/'inat').glob('t'+stem+'_*.json')):
  if 'source' in file.name or not Path(str(file)+'.source.json').exists():continue
  data=json.loads(file.read_bytes())
  for r in data['results']:
   if r['id'] in seen:continue
   seen.add(r['id'])
   yield file.name[1:4],r
def run():
 counts=collections.Counter()
 for term,r in stream():
  v=r.get('taxon')or{}
  counts['term',term]+=1
  counts['tz','none' if not r.get('time_observed_at')else str(r.get('time_observed_at'))[19:20]]+=1
  counts['location',str(type(r['location']))]+=1
  counts['type',v.get('iconic_taxon_name')]+=1
  counts['quality',r.get('quality_grade')]+=1
  counts['high',r.get('positional_accuracy')is None or r.get('positional_accuracy')>2000]+=1
  counts['licence',r.get('license_code')]+=1
  counts['privacy',str([r.get('geoprivacy'),r.get('taxon_geoprivacy'),r.get('obscured')])]+=1
  counts['US',1 in (r.get('place_ids')or[])]+=1
 print([(a,b)for a,b in counts.items()if b>30])
 import itertools
 nextset=lambda:itertools.islice(stream(),4)
 print('Dates',[(r.get('observed_on'),r.get('time_observed_at'),r.get('observed_time_zone'),r.get('positional_accuracy'),type(r.get('location')).__name__)for j,(_,r)in enumerate(nextset()) if j<4])
if __name__=='__main__':run()
