"""iNaturalist descriptive evidence, separate settlement and non-settlement records."""
from nature_terms import *
from world_geo import area_map,SMOD
from build_booking import US
from itertools import chain
def run():
 pool=pq.read_table('tmp/nat_input.parquet').to_pylist()
 freq=collections.Counter(v['text']for v in pool if len(v['text'])>=45)
 byauthor=collections.Counter((v['login'],v['text']) for v in pool)
 counts=json.loads(Path('tmp/nat_stages.json').read_bytes())
 reject=collections.Counter()
 rows=[];rural=[];meta=[];seen=set();samples=[];audit=[]
 adjustments=Path('src/inat_omit.csv');omit=set()
 if adjustments.exists():omit={r['record_id']for r in csv.DictReader(adjustments.open(encoding='utf-8-sig'))}
 for q in sorted(pool,key=lambda v:v['id']):
  assert q['country']not in US
  t=q['text']
  if freq[t]>=3 or byauthor[(q['login'],t)]>=6:reject['template']+=1;continue
  z=classify(t)
  if not z:reject['not_explicit_enough']+=1;continue
  lang,terms,mood,handle,a,b=z
  rec=rid('inat',q['id']);signature=q['login'],q['day'],q['latitude'],q['longitude'],t
  if rec in omit:reject['audit_exclusion']+=1;continue
  if signature in seen:reject['same_note_day_cell_contributor']+=1;continue
  seen.add(signature)
  icon=q['icon']or'unknown'
  kind={'Fungi':'fungus_observation','Plantae':'plant_observation'}.get(icon,'organism_observation')
  label='urban' if q['ghsl']>=21 else 'additional'
  r=dict(record_id=rec,source_id='inat_notes',observation_type='nature_note',country=q['country'],city=q['city'],location_basis='nature_'+q['geo_rule'],place_type=kind,odor_status='text_mention',pleasantness=mood,native_category=icon,verification=q.get('grade'),extraction_rule='organism_note_context',evidence_language=lang)
  put(r,terms,'nature_other')
  coords(r,q['latitude'],q['longitude'],2)
  stamp(r,q['day'],None,'day','nature_observation_date')
  flag(r,'organism_context')
  if handle:flag(r,'handled_specimen')
  if not q['acc']:flag(r,'unknown_point_accuracy')
  if q['captive']:flag(r,'cultivated_or_captive')
  if label=='additional':flag(r,'outside_urban_grid')
  (rows if label=='urban'else rural).append(r)
  acc=q['acc']
  meta.append(dict(record_id=rec,source_url=f"https://www.inaturalist.org/observations/{q['id']}",credit='iNaturalist contributor '+q['login'],license_code=q['license'],section=label,ghsl_2020=q['ghsl'],accuracy_class='unknown'if not acc else 'up_to_100m' if acc<=100 else '101_to_1000m' if acc<=1000 else '1001_to_2000m',change='Olfactory terms extracted. Coordinates rounded. Original text omitted.'))
  samples.append(dict(record_id=rec,lang=lang,country=q['country'],section=label,icon=icon,excerpt=t[max(0,a-36):b+39],rank=rid('sc',rec)))
 wd=OUT/'metadata'
 ctocsv(wd/'inaturalist_attribution.csv',meta)
 export(rows,'inat_notes')
 export(rural,'inat_notes','supplements')
 stats=dict(main=len(rows),main_areas=len(set(r['country']for r in rows)),other=len(rural),other_areas=len(set(r['country']for r in rural)),initial=counts,exclusions=reject)
 assert len(pool)==sum(reject.values())+len(rows)+len(rural)
 (Path('tmp')/'inat_audit.json').write_text(json.dumps(stats,indent=1),encoding='utf8')
 print(stats,collections.Counter(r['evidence_language']for r in rows))
 pq.write_table(pa.Table.from_pylist(samples),Path('tmp/nat_tags_private.parquet'),compression='zstd')
if __name__=='__main__':run()
