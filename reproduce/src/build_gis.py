"""One GeoPackage. The observation layers can be joined to the master table via record_id."""
from common_world import *
import pyogrio,shapely,sqlite3
from pyogrio.raw import write_arrow
from pathlib import Path
def mapfile(trial=False):
 db=conn()
 path=Path('tmp')/('mini.gpkg' if trial else 'atlas_points.gpkg')
 if path.exists():path.unlink()
 cols='record_id,source_id,observation_type,country,city,area,location_basis,grid_degrees,place_type,record_date,record_time,date_basis,record_precision,timezone,review_date,year::INTEGER as year,month::INTEGER as month,day::INTEGER as day,hour::INTEGER as hour,time_of_day,time_precision,odor_status,odor_category,odor_subcategory,additional_odors,intensity::INTEGER as intensity,intensity_scale,pleasantness,source_location,perception_location,verification,quality_flags,collection_wave,record_year::integer as record_year,record_month::integer as record_month,comparison_region,subregion,country_zh,ghsl_2020::integer as ghsl_2020,spatial_scope,is_non_us::integer as is_non_us,comparison_ok::integer as comparison_ok,repeated_wording::integer as repeated_wording,longitude,latitude'
 layers=[]
 obs=[
 ('citizen_reports',"observation_type='citizen_report'",'市民嗅觉上报，含未闻到或最低评分。坐标经过模糊处理'),
 ('reviews',"observation_type='consumer_review'",'住宿评论，点位为房源网格或同一条评论关联的房源集群中心'),
 ('government_requests',"observation_type in ('government_service','government_case') and location_basis<>'neighbourhood_center'",'政府工单，按 odor_status 识别混合选项和咨询'),
 ('administrative_centres',"location_basis='neighbourhood_center'",'行政区中心点，禁止用作精确投诉位置'),
 ('mapped_notes',"observation_type='community_note'",'地图备注描述，位置为标注对象。'),
 ('nature_notes',"observation_type='nature_note'",'位置舍入后的生物观察，仅含城市和近郊网格。不可当作环境浓度。'),
 ('community_captions',"observation_type='community_caption'",'Geograph 照片主题位置。署名见 metadata/geograph_attribution.csv')]
 for k,mask,label in obs:
  layers.append((k,f"select {cols} from observations where latitude is not null and longitude is not null and spatial_scope<>'zero_coordinate' and {mask}",label))
 layers.extend([('weather_stations',"select * from read_csv_auto('release/context/weather_stations.csv', all_varchar=true)",'美国与加拿大气象站。关联键 station'),('tri_site_years',"select * from 'release/context/tri_site_years.parquet'",'美国 EPA TRI 设施年度子集。按 inventory_year 与 tri_id 连接。原基准见 datum 字段，位置用于邻近性计算')])
 summary=[]
 for k,query,label in layers:
  if trial:query+=' limit 400'
  count=0
  for batch in db.execute(query).fetch_record_batch(50000):
   t=pa.Table.from_batches([batch])
   x=t['longitude'].cast(pa.float64()).to_numpy();y=t['latitude'].cast(pa.float64()).to_numpy()
   points=shapely.points(x,y)
   assert shapely.is_valid(points).all()
   t=t.drop(['longitude','latitude']).append_column('geometry',pa.array(shapely.to_wkb(points),type=pa.binary()))
   write_arrow(t,str(path),layer=k,driver='GPKG',geometry_name='geometry',geometry_type='Point',crs='EPSG:4326',append=count>0,
     layer_options={'SPATIAL_INDEX':'YES','DESCRIPTION':label} if count==0 else None)
   count+=len(t)
  meta=pyogrio.read_info(path,layer=k,force_feature_count=True)
  assert meta['crs']=='EPSG:4326' and meta['features']==count
  summary.append(dict(layer=k,rows=count,crs=meta['crs'],purpose=label))
  log('gis',f'{k} {count}')
 if not trial:assert sum(x['rows'] for x in summary[:len(obs)])==db.sql("select count(latitude) from observations where spatial_scope<>'zero_coordinate'").fetchone()[0]
 db.close()
 c=sqlite3.connect(path)
 try:
  c.execute("PRAGMA cache_size=-140000")
  c.execute("PRAGMA temp_store=MEMORY")
  c.execute("PRAGMA mmap_size=160000000")
  assert c.execute('pragma integrity_check').fetchone()[0]=='ok'
  assert not c.execute('pragma foreign_key_check').fetchall()
  for r in summary:
   if r['layer'] in [k for k,_,_ in obs]:
    n,distinct=c.execute('select count(*),count(distinct record_id) from "'+r['layer']+'"').fetchone()
    assert r['rows']==n==distinct
    c.execute('CREATE UNIQUE INDEX idx_'+r['layer']+'_recid ON "'+r['layer']+'"(record_id)')
  c.commit()
  assert c.execute('pragma quick_check').fetchone()[0]=='ok'
 finally:c.close()
 assert len(pyogrio.list_layers(path))==len(layers)
 if not trial:
  (OUT/'gis').mkdir(exist_ok=True)
  path.replace(OUT/'gis/atlas_points.gpkg')
  ctocsv(OUT/'gis/layers.csv',summary)
if __name__=='__main__':mapfile('test' in sys.argv)
