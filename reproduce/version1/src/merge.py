"""Publish same records in source Parquets, a combined Parquet and a BOM UTF-8 CSV."""
from core import *
import shutil,codecs,duckdb
def combine():
 parts=sorted((OUT/'observations').glob('*.parquet'))
 assert len(parts)==9 and len(F)==43
 path=Path('tmp/all_observations.parquet')
 total=0
 with pq.ParquetWriter(path,SCHEMA,compression='zstd',compression_level=8,version='2.6') as out:
  for p in parts:
   before=total
   with pq.ParquetFile(p) as f:
    assert f.schema_arrow.names==F
    for batch in f.iter_batches(batch_size=25000,use_threads=False):
     t=pa.Table.from_batches([batch]).cast(SCHEMA,safe=True)
     assert t['source_id'][0].as_py()==p.stem
     total+=len(t);out.write_table(t)
    assert total-before==f.metadata.num_rows
   log('merge',f'{p.stem} {total-before:,}')
 assert pq.read_metadata(path).num_rows==total
 db=duckdb.connect(config={'memory_limit':'450MB','threads':2})
 db.sql("set TimeZone='UTC'")
 db.sql("set temp_directory='tmp/duck'")
 db.sql("copy (select * from 'tmp/all_observations.parquet') to 'tmp/body.csv' (header true, format csv, delimiter ',')")
 db.close()
 tmp=Path('tmp/all_observations.csv')
 with tmp.open('wb') as o,Path('tmp/body.csv').open('rb') as f:
  o.write(codecs.BOM_UTF8);shutil.copyfileobj(f,o,2**20)
 Path('tmp/body.csv').unlink()
 with tmp.open('r',encoding='utf-8-sig') as g:assert next(csv.reader(g))==F
 for f in [path,tmp]:f.replace(OUT/f.name)
 log('merge',f'All {total:,} rows, {len(F)} attributes')
if __name__=='__main__':combine()

