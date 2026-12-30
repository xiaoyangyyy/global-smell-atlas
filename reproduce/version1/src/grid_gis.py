"""EPSG:4326 annual lodging review denominators and rates."""
from core import *
from baseline import conn
from dictionaries import write_query
import pyogrio,shapely,numpy as np,sqlite3
from pyogrio.raw import write_arrow
def run():
 g=OUT/'gis';g.mkdir(exist_ok=True)
 f=Path('tmp/review_grid.gpkg')
 if f.exists():f.unlink()
 src=OUT/'statistics/review_grid.parquet'
 t=pq.read_table(src);x=t['longitude'].to_numpy();y=t['latitude'].to_numpy()
 assert t['negative_cue'].null_count==t['positive_cue'].null_count==0
 assert np.all(np.abs(x)<=179.995) and np.all(np.abs(y)<=89.995)
 assert np.all(t['eligible_reviews'].to_numpy()>=100)
 geoms=shapely.box(np.round(x-.005,3),np.round(y-.005,3),np.round(x+.005,3),np.round(y+.005,3))
 assert np.all(shapely.is_valid(geoms))
 z=t.append_column('geometry',pa.array(shapely.to_wkb(geoms),type=pa.binary()))
 write_arrow(z,str(f),layer='review_grid',driver='GPKG',geometry_name='geometry',geometry_type='Polygon',crs='EPSG:4326',layer_options={'SPATIAL_INDEX':'YES','DESCRIPTION':'2017–2025。先按 review_year 和 market_id 筛选，按 mentions_per_10000 着色。格网按房源点舍入，代表发表评价的地点语境。'})
 meta=pyogrio.read_info(f,layer='review_grid',force_feature_count=True)
 assert meta['crs']=='EPSG:4326'and meta['features']==len(t)
 c=sqlite3.connect(f)
 try:
  c.execute('pragma cache_size=-64000')
  c.execute('CREATE UNIQUE INDEX grid_identity ON review_grid(market_id,review_year,latitude,longitude)')
  c.execute('CREATE INDEX grid_year ON review_grid(review_year,market_id)')
  c.commit();assert c.execute('pragma integrity_check').fetchone()[0]=='ok'
  assert not c.execute('pragma foreign_key_check').fetchall()
 finally:c.close()
 f.replace(g/'review_grid.gpkg')
 db=conn();db.sql("create view grid as select * from 'release/statistics/review_grid.parquet'")
 assert db.sql('select count(*) from grid where eligible_reviews<100 or odor_mentions>eligible_reviews or abs(mentions_per_10000-10000.0*odor_mentions/eligible_reviews)>.000051').fetchone()[0]==0
 assert db.sql('select count(*) from (select market_id,latitude,longitude,count(distinct review_year) as n, min(all_9_years) as lo, max(all_9_years) as hi from grid group by 1,2,3) where lo<>hi or hi<>(n=9)').fetchone()[0]==0
 write_query(db,'review_grid_fixed.csv',"""select review_year,count(distinct market_id) as markets,count(*) as cells,sum(eligible_reviews) as eligible_reviews,sum(odor_mentions) as odor_mentions,
 round(sum(odor_mentions)*10000.0/sum(eligible_reviews),4) as pooled_per_10000,
 round(avg(odor_mentions*10000.0/eligible_reviews),4) as equal_cell_per_10000 from grid where all_9_years group by 1 order by 1""")
 db.close()
 log('gridgis',f'{len(t)} review cell polygons.')
if __name__=='__main__':run()
