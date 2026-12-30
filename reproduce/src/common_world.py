"""Shared I/O and geographic definitions for the world expansion."""
from core import *
from world_geo import area_map,REGIONS,REGION_ZH,SMOD,urban_class
from build_booking import US
from screen_reviews import cities as added_cities
from air_plus import REGIONS as MULTIPLE
import duckdb,shutil
BASE=Path(os.environ.get('SMELL_BASE','../smell30'))
V1=BASE/'release'
S=OUT/'statistics';M=OUT/'metadata';COMP=OUT/'comparisons';ADD=OUT/'supplements'
for k in (S,M,COMP,ADD,OUT/'observations',OUT/'gis'):k.mkdir(exist_ok=True,parents=True)
def loadrows(p):
 with Path(p).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def js(p):return json.loads(Path(p).read_bytes())
def jwrite(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf8')
def markets():
 old={f[0]:tuple(f[1:])for f in(ln.split('|')for ln in (BASE/'src/cities.txt').read_text('utf-8-sig').splitlines()if ln and not ln.startswith('#'))}
 new=added_cities()
 assert not set(old)&set(new)
 return {**old,**new}
def market_root(k):
 return Path('.')if k in added_cities()else BASE
def conn(attach=True,memory=380):
 db=duckdb.connect()
 db.sql(f"set memory_limit='{memory}MB';set threads=2;set preserve_insertion_order=false;set timezone='UTC';set temp_directory='tmp/spill'")
 if attach:
  db.sql("create view observations as select * from 'release/all_observations.parquet'")
 return db
def write_query(db,path,q):
 dest=Path(path)
 if not dest.parent.parts:dest=S/dest
 assert dest.suffix=='.csv'
 p=Path('tmp')/(dest.stem+'_tmp.csv')
 db.sql(f"copy ({q}) to '{p.as_posix()}'(format csv,header true)")
 with dest.open('wb')as f,p.open('rb')as g:
  f.write(bytes.fromhex('efbbbf'));shutil.copyfileobj(g,f,1024*1024)
 p.unlink()
def outpq(db,path,q):
 dest=Path(path);dest.parent.mkdir(parents=True,exist_ok=True)
 p=Path('tmp')/(dest.stem+'_tmp.parquet')
 db.sql(f"copy ({q}) to '{p.as_posix()}'(format parquet,compression zstd,compression_level 8,row_group_size 50000)")
 p.replace(dest)
def single(db,q):return db.sql(q).fetchone()[0]
def records(db,q):
 c=db.sql(q)
 return [dict(zip(c.columns,v))for v in c.fetchall()]

