"""Build and verify a small CSV-only zip with one file per non-US region.
python reproduce/export_regions.py MY_NEW_FOLDER
Requires DuckDB 1.4.2 and Python 3.11+, no network.
"""
from pathlib import Path
import hashlib,sys,os,csv,json,tempfile,shutil,zipfile
import duckdb
BASE=Path(__file__).resolve().parents[1]
BOM=bytes.fromhex("efbbbf")
REGIONS={'Africa':'Africa','Asia':'Asia','Europe':'Europe','Latin America and the Caribbean':'Latin_America_Caribbean','Northern America':'Northern_America','Oceania':'Oceania','Antarctica':'Antarctica'}
def run(output):
 dest=Path(output).resolve()
 dest.mkdir(parents=True,exist_ok=True)
 out=dest/'Global_Smell_Atlas_Non_US_CSV.zip'
 assert not out.exists(),out
 os.chdir(BASE)
 d=duckdb.connect()
 d.sql("set threads=1;set memory_limit='280MB';set timezone='UTC';set preserve_insertion_order=true")
 d.sql("create temp view x as select * from 'non_us_observations.parquet'")
 size,uniq,cc,err=d.sql("select count(*),count(distinct record_id),count(distinct country),count(*)filter(is_non_us is distinct from true)from x").fetchone()
 assert (size,uniq,cc,err)==(684194,684194,243,0)
 meta=['field_dictionary','odor_taxonomy','sources','location_basis','date_basis','quality_flags','extraction_rule','odor_status','regions','ghsl_classes',
 'inside_airbnb_attribution','geograph_attribution','inaturalist_attribution','inat_fields_attribution','osm_references','published_accounts','cn_case_references','china_additional_references','downloads']
 allfiles=[Path('metadata',k+'.csv') for k in meta]+[Path('patrols',k+'.csv') for k in ('hk_hats','hk_hats_sources','hk_sentx')]+[Path('verify.py')]
 docs="""# 全球城市气味图谱 · 非美分区 CSV
2026-12-30 数据快照
regions 目录中的 7 个文件合起来正好是 684,194 条非美明细、55 列，覆盖 243 个国家或地区代码。各文件互斥。index.csv 列出各区的样本量与来源数。编码为带 BOM 的 UTF-8，空白代表缺失，导入时将国家地区代码当作文本，尤其注意 NA 表示纳米比亚。
非美口径排除 US、AS、GU、MP、PR、UM、VI 和地区未知的记录。南极只有文献线索。观测、巡查、评论、投诉与文献的采样方式不同，不能把记录数当成污染浓度、居民发生率或独立事件数。
metadata/field_dictionary.csv 有字段说明，先查看 observation_type、date_basis、odor_status 与 quality_flags。发布日或受理日不可直接视为体验日。经纬度均经过概化，中心点不能当作投诉位置。
来源、统计字典和署名文件沿用全球版，包括全球统计数、美国及部分补充层的参考资料。它们不是额外明细。patrols 是香港巡查对照表，含 45 个不进入明细的空缺记录。保留所有署名与单项许可。整包没有统一授权，公开再分发或用于商业前需逐项核对。
解压后可运行 python verify.py 检查清单。区域等额样本、权重、方法说明与 QGIS 文件在完整版中。
"""
 prefix='Global_Smell_Atlas_Non_US_CSV/'
 with tempfile.TemporaryDirectory(dir=dest)as folder:
  wd=Path(folder);tmp=wd/'partial.zip'
  sub=wd/'regions';sub.mkdir()
  rows=[]
  cols=d.sql('select *from x limit 0').columns
  types=d.sql('select *from x limit 0').types
  labels='{'+','.join("'"+n+"':'"+str(t)+"'"for n,t in zip(cols,types))+'}'
  a=','.join('"'+k+'"'for k in cols)
  def fp(q):return d.sql(f"select count(*),sum(hash({a})),bit_xor(hash({a})) from {q}").fetchone()
  for key,slug in REGIONS.items():
   p=sub/(slug+'.csv')
   f=(wd/'raw.tmp').as_posix().replace("'","''")
   q=f"select *from x where comparison_region='{key}'"
   n,codes,sources=d.sql(f"select count(*),count(distinct country),count(distinct source_id)from ({q})").fetchone()
   d.sql(f"copy ({q})to '{f}'(format csv,header true)")
   with p.open('wb')as w,(wd/'raw.tmp').open('rb')as r:
    w.write(BOM);shutil.copyfileobj(r,w)
   fn=p.as_posix().replace("'","''")
   csvq=f"""read_csv('{fn}',auto_detect=false,header=true,columns={labels},quote='"',escape='"',delim=',',nullstr='',parallel=false,strict_mode=true)"""
   assert fp('('+q+')')==fp(csvq)
   rows.append(dict(file='regions/'+p.name,comparison_region=key,records=n,area_codes=codes,sources=sources))
   print(key,n,flush=True)
  d.close()
  assert sum(i['records']for i in rows)==size
  with (wd/'index.csv').open('w',encoding='utf-8-sig',newline='')as f:
   w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
  (wd/'README.md').write_text(docs,encoding='utf8')
  files=sorted([(q.as_posix(),q)for q in allfiles]+[(q.relative_to(wd).as_posix(),q)for q in list(sub.iterdir())+[wd/'index.csv',wd/'README.md']])
  sums={}
  with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
   for name,f in files:
    with f.open('rb')as inp:sums[name]=hashlib.file_digest(inp,'sha256').hexdigest()
    z.write(f,prefix+name)
   z.writestr(prefix+'SHA256SUMS.txt',''.join(a+'  '+b+'\n'for b,a in sums.items()))
  with zipfile.ZipFile(tmp)as z:
   for name,h in sums.items():
    with z.open(prefix+name)as r:assert hashlib.file_digest(r,'sha256').hexdigest()==h
   assert len(z.namelist())==len(sums)+1
  with tmp.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
  tmp.replace(out)
  out.with_suffix('.zip.sha256').write_bytes((digest+'  '+out.name+'\n').encode())
  print('Verified',out.name,out.stat().st_size,digest)
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('Usage: python reproduce/export_regions.py OUTPUT_DIRECTORY')
 run(sys.argv[1])
