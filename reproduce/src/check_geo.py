"""Check the GeoPackage indexes and actual point geometries against the final data."""
from common_world import *
import sqlite3, struct
def run():
 db=conn(True,310)
 db.sql("set threads=1")
 gis=OUT/'gis'
 obs=loadrows(gis/'layers.csv')
 sizes={r['layer']:int(r['rows']) for r in obs}
 meta={};union=[]
 for p in sorted(gis.glob("*.gpkg")):
  c=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
  c.execute("PRAGMA cache_size=-86000")
  c.execute("PRAGMA temp_store=MEMORY")
  assert c.execute("pragma quick_check").fetchone()[0]=='ok'
  assert not c.execute("pragma foreign_key_check").fetchall()
  layers=c.execute("select table_name,column_name,geometry_type_name,srs_id from gpkg_geometry_columns order by table_name").fetchall()
  vals={}
  for k,geom,t,epsg in layers:
   assert epsg==4326 and geom=='geom'
   assert re.fullmatch('[a-z_]+',k)
   n=c.execute(f"select count(*)from {k}").fetchone()[0]
   assert n==c.execute(f"select count(*)from rtree_{k}_geom").fetchone()[0]
   assert not c.execute(f"select 1 from {k} a left join rtree_{k}_geom b on a.fid=b.id where b.id is null or a.geom is null limit 1").fetchone()
   if k in sizes:assert sizes[k]==n
   if t=='POINT' and k not in ('weather_stations','tri_site_years'):
    db.sql("create or replace temp table pts(record_id varchar,x double,y double)")
    rows=c.execute(f"select record_id,geom from {k}")
    while data:=rows.fetchmany(24000):
     assert all(a[1][:13]==bytes.fromhex('47500001E61000000101000000')and len(a[1])==29 for a in data)
     rid,coord=zip(*data);xx,yy=zip(*(struct.unpack_from('<dd',v,13)for v in coord))
     at=pa.table(dict(record_id=rid,x=xx,y=yy))
     db.register("arr",at)
     db.sql("insert into pts select *from arr")
     db.unregister("arr")
    assert single(db,"select count(distinct record_id)from pts")==n
    if k.startswith("urban_regions_"):
     source=f"'release/comparisons/{k}.parquet'"
     assert single(db,"select count(*)from "+source)==n==31698
    else:
     source="observations"
     if not union:db.sql("create temp table gpkg_ids as select record_id from pts limit 0")
     db.sql('insert into gpkg_ids select record_id from pts')
     union.append(n)
    assert single(db,f"""select count(*) from pts p left join {source} o using(record_id)
    where p.x is distinct from o.longitude or p.y is distinct from o.latitude or o.spatial_scope='zero_coordinate'""")==0,k
   if k=='review_grid':
    assert n==53538 and t=='POLYGON'
    assert c.execute('select sum(all_9_years)from review_grid').fetchone()[0]==17010
    actual=c.execute('select market_id,review_year,latitude,longitude,eligible_reviews,odor_mentions from review_grid order by 1,2,3,4').fetchall()
    assert actual==db.sql("select market_id,review_year,latitude,longitude,eligible_reviews,odor_mentions from 'release/statistics/review_grid.parquet'order by 1,2,3,4").fetchall()
   vals[k]=n
   print(p.name,k,n,flush=True)
  c.close();meta[p.name]=vals
 assert sum(union)==single(db,"select count(distinct record_id)from gpkg_ids")==1048114
 assert len(meta)==3 and len(union)==7 and len(meta['atlas_points.gpkg'])==9
 db.close()
 jwrite(M/'gis_checks.json',{'all_quick_checks_and_indexes_ok':True,'master_id_and_xy_matched':sum(union),'urban_layer_id_and_xy_matched':63396,'grid_keys_and_counts_matched':53538,'layers':meta})
if __name__=='__main__':run()
