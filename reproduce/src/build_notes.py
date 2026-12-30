"""One selected public note per mapped feature report. Keep only normalized terms and a public source reference."""
from common_world import *
from ontology import put
def run():
 items={(r['record_id'],r['ordinal']):r for r in pq.read_table('tmp/osm_candidates.parquet').to_pylist()}
 refs=[];rows=[]
 for z in loadrows('src/osm_selection.csv'):
  uid=z['record_id'];v=items[uid,int(z['ordinal'])]
  assert v['country']not in US
  r=dict(record_id=uid,source_id='osm_notes',country=v['country'],city=v['city'],observation_type='community_note',location_basis='note_'+v['geo_rule'],odor_status='text_mention',pleasantness=z['pleasantness']or None,perception_location=z['perception_location']or None,extraction_rule='mapped_note_screen',evidence_language=v['lang'],quality_flags='map_note_location')
  stamp(r,dt.datetime.fromisoformat(v['date']).astimezone(UTC), 'UTC','second','map_comment_posted',dt.datetime.fromisoformat(v['date']).astimezone(UTC))
  put(r,[z['odor_subcategory']])
  coords(r,v['latitude'],v['longitude'],2)
  rows.append(r)
  refs.append(dict(record_id=uid,source_url='https://www.openstreetmap.org/note/'+str(v['id']),comment_order=v['ordinal'],credit='© OpenStreetMap contributors',license='https://www.openstreetmap.org/copyright'))
 export(rows,'osm_notes')
 ctocsv(M/'osm_references.csv',refs)
 a=js('tmp/osm_counts.json');a.update(candidates_with_location=len(items),kept=len(rows),areas=len(set(v['country']for v in rows)))
 jwrite(M/'osm_screen.json',a);print(a)
if __name__=='__main__':run()
