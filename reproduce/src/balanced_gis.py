"""QGIS: same-source regional review samples, with the foreign-only selection in a separate layer."""
from common_world import *
from pyogrio.raw import write_arrow
import sqlite3,pyogrio,shapely
def run():
 db=conn()
 dest=Path('tmp/balanced_urban.gpkg')
 if dest.exists():dest.unlink()
 for k in ('urban_regions_equal','urban_regions_non_us'):
  f=(COMP/(k+'.parquet')).as_posix()
  q=f"""select record_id,source_id,country,country_zh,comparison_region,subregion,area,city,latitude,longitude,
  record_year::integer as record_year,record_month::integer as record_month,review_date,place_type,year::integer as year,month::integer as month,
  time_precision,odor_category,odor_subcategory,additional_odors,pleasantness,quality_flags,ghsl_2020::integer as ghsl_2020 from '{f}'"""
  t=db.sql(q).to_arrow_table()
  pts=shapely.points(t['longitude'].to_numpy(),t['latitude'].to_numpy())
  assert shapely.is_valid(pts).all()
  t=t.drop(['longitude','latitude']).append_column('geometry',pa.array(shapely.to_wkb(pts),type=pa.binary()))
  write_arrow(t,str(dest),layer=k,driver='GPKG',geometry_name='geometry',geometry_type='Point',crs='EPSG:4326',
    layer_options={'SPATIAL_INDEX':'YES','DESCRIPTION':'六区各等量的住宿评论，舍入到 0.01 度，按 record_id 关联主表。'})
  info=pyogrio.read_info(dest,layer=k)
  assert info['crs']=='EPSG:4326'and info['features']==len(t)
  print(k,len(t))
 db.close()
 c=sqlite3.connect(dest)
 try:
  for k in ('urban_regions_equal','urban_regions_non_us'):
   assert c.execute(f'select count(distinct record_id),count(distinct comparison_region),count(*) from {k}').fetchone()==(31698,6,31698)
  assert c.execute('pragma integrity_check').fetchone()[0]=='ok'
 finally:c.close()
 dest.replace(OUT/'gis/balanced_urban.gpkg')
if __name__=='__main__':run()
