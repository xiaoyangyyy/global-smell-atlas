"""Apply documented, record-level contextual screening.
Run immediately after build_reviews.py assemble, before denominators and GIS."""
from core import *
def inputs():
 def read(s):
  with Path('src',s+'.csv').open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
 audit=read('mention_audit')
 for r in audit:r['retained']=int(r['experience_support']=='explicit_perception_or_description')
 sets=read('setting_decisions')
 assert len(sets)==682 and len(audit)==129
 a={r['record_id']:r for r in sets};b={r['record_id']:r for r in audit}
 assert not set(a)&set(b)
 rejects={i for i,r in a.items() if r['retained']=='0'}|{i for i,r in b.items() if not r['retained']}
 assert len(rejects)==11
 return a,b,rejects
def apply_patch_to_batch(t,setting,audit,reject,checked):
 ids=t['record_id'].to_pylist()
 relevant=[(i,k)for i,k in enumerate(ids)if k in setting or k in audit]
 if not relevant:return t
 keys=['source_location','perception_location','time_of_day','time_precision','quality_flags']
 fields={c:t[c].to_pylist()for c in keys}
 for i,k in relevant:
  v=setting.get(k) or audit[k]
  assert v['market_id']==t['area'][i].as_py()
  checked.add(k)
  if k not in setting or k in reject:continue
  assert t['year'][i].as_py() is None
  assert (v['original_source'],v['original_perception'],v['original_daypart'])==(fields['source_location'][i],fields['perception_location'][i],fields['time_of_day'][i] or '')
  flags=(fields['quality_flags'][i]or '').split('|')
  flags=[q for q in flags if q]
  flags.append('setting_reviewed')
  r=v['context_decision']
  # A report can link two spaces without supporting an outdoor emission point.
  fields['source_location'][i]='outdoor' if r=='outside_or_opening_to_indoor' else None
  fields['perception_location'][i]='indoor' if r in ('outside_or_opening_to_indoor','other_premises_to_indoor','indoor_no_clear_link') else 'outdoor' if r=='outdoor_no_clear_link' else None
  if r=='other_premises_to_indoor':flags.append('nearby_premises')
  elif r=='outside_or_opening_to_indoor':flags.append('outside_or_opening')
  elif r=='noticeable_outside_premises':flags.append('outside_premises')
  if v['daypart_supported']=='0':
   fields['time_of_day'][i]=None;fields['time_precision'][i]='unknown'
   flags.append('daypart_withheld')
  fields['quality_flags'][i]='|'.join(flags)
 for k,vals in fields.items():
  t=t.set_column(t.schema.get_field_index(k),k,pa.array(vals,type=t.schema.field(k).type))
 return t.filter(pa.array([k not in reject for k in ids]))
def run():
 setting,audit,reject=inputs()
 part=OUT/'observations/inside_airbnb.parquet'
 tmp=Path('tmp/updated_reviews.parquet')
 if pq.read_metadata(part).num_rows==416824:return
 checked=set()
 with pq.ParquetFile(part)as src,pq.ParquetWriter(tmp,SCHEMA,compression='zstd',compression_level=8,version='2.6')as dest:
  for b in src.iter_batches(25000,use_threads=False):
   t=pa.Table.from_batches([b]).cast(SCHEMA)
   dest.write_table(apply_patch_to_batch(t,setting,audit,reject,checked))
 assert checked==set(setting)|set(audit)
 assert pq.read_metadata(tmp).num_rows==416824
 ctocsv(OUT/'metadata/setting_decisions.csv',setting.values())
 ctocsv(OUT/'metadata/mention_audit.csv',audit.values())
 tmp.replace(part)
 log('build',f'Review contextual screening checked {len(checked)}, excluded {len(reject)}. Final {pq.read_metadata(part).num_rows}.')
if __name__=='__main__':run()

