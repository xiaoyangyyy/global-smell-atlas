"""Read selected fields from iNaturalist, reject protected locations, match public geography, and attach a 2020 settlement class."""
from core import *
from world_geo import urban_class,area_map
from build_booking import US
from check_nat import stream
from spatial import locate
import html
from get_nature import TERMS
def prep():
 a=[];audit=collections.Counter()
 for term,v in stream():
  audit['distinct_api_ids']+=1
  if v.get('license_code')not in ('cc-by','cc0','cc-by-sa','cc-by-nc','cc-by-nc-sa'):
   audit['license']+=1;continue
  if v.get('geoprivacy')not in (None,'open')or v.get('obscured')or v.get('taxon_geoprivacy')not in (None,'open'):
   audit['obscured']+=1;continue
  if (v.get('positional_accuracy')or 0)>2000:audit['accuracy_over_2000m']+=1;continue
  if 1 in (v.get('place_ids')or[]):audit['us_place']+=1;continue
  if not v.get('observed_on')or not '2005-01-01'<=v['observed_on']<='2026-12-29':audit['no_date']+=1;continue
  if not v.get('description')or not (v.get('user')or{}).get('login'):
   audit['missing_field']+=1;continue
  xy=list(map(float,v['location'].split(',')));assert len(xy)==2
  if max(abs(xy[0]),abs(xy[1])/2)>90 or sum(map(abs,xy))<.001:audit['bad_point']+=1;continue
  txt=textnorm(html.unescape(re.sub(r'<[^>]{1,280}>',' ',v['description'])))
  if not 2<=len(txt)<=1800:audit['length_filter']+=1;continue
  tax=v.get('taxon')or{}
  a.append(dict(id=v['id'],term=TERMS[int(term)],day=v['observed_on'],time=v.get('time_observed_at'),zone=v.get('observed_time_zone'),license=v['license_code'],login=v['user']['login'],icon=tax.get('iconic_taxon_name'),taxon_name=tax.get('name'),grade=v.get('quality_grade'),captive=v.get('captive'),acc=v.get('positional_accuracy'),latitude=xy[0],longitude=xy[1],text=txt))
 print('Read',len(a),dict(audit),flush=True)
 locate(a);codes=area_map();keep=[]
 for v in a:
  if v['country']in US:audit['excluded_us_code']+=1;continue
  if v['country']not in codes:audit['unresolved_country']+=1;continue
  v['latitude']=round(v['latitude'],2);v['longitude']=round(v['longitude'],2)
  keep.append(v)
 city=urban_class([v['latitude']for v in keep],[v['longitude']for v in keep])
 for v,k in zip(keep,city):v['ghsl']=int(k)
 audit['geolocated_input']=len(keep)
 assert sum(v for k,v in audit.items()if k!='distinct_api_ids')==audit['distinct_api_ids']
 pq.write_table(pa.Table.from_pylist(keep),Path('tmp/nat_input.parquet'),compression='zstd')
 Path('tmp/nat_stages.json').write_text(json.dumps(dict(audit),ensure_ascii=False),encoding='utf8')
 print(len(keep),len(set(r['country']for r in keep)),collections.Counter(r['ghsl']for r in keep))
if __name__=='__main__':prep()
