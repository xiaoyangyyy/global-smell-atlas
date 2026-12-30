"""Run the original multilingual review matcher for the new non-US markets."""
from core import *
from screen_reviews import cities
from classify import extract
REGIONS={'barossavalley','barwonsouthwestvic','midnorthcoast','northernrivers','sunshinecoast','tasmania','westernaustralia','crete','euskadi','girona','greatermanchester','mallorca','menorca','newbrunswick','paysbasque','puglia','sicily','southaegean','trentino','vaud'}
def scan(k):
 cc,name,tz,path=cities()[k]
 src=Path('tmp/matches',k+'.parquet')
 p=Path('tmp/review_rows',k+'.parquet');p.parent.mkdir(exist_ok=True)
 if p.is_file()or not src.exists():return
 rows=[]
 for batch in pq.ParquetFile(src).iter_batches(8192):
  for v in batch.to_pylist():
   day=dt.date.fromisoformat(v['date'])
   z=extract(v['comments'],day)
   if not z:continue
   r=dict(record_id=rid('ia',v['rid']),source_id='inside_airbnb',observation_type='consumer_review',country=cc,city=name if k not in REGIONS else None,area=k,location_basis='listing_point_and_market',place_type='short_term_lodging',native_category=v['room']or None)
   coords(r,v['lat'],v['lon'],2)
   stamp(r,v['date'],None,'day','review_publication')
   r.update(z)
   if k in REGIONS:flag(r,'regional_market')
   if v['cluster']:flag(r,'multi_listing');r['location_basis']='listing_cluster_midpoint_and_market'
   if v['lat']is None:
    r['location_basis']='market_only';flag(r,'listing_spread_over_grid')
   rows.append(r)
 assert rows
 pq.write_table(pa.Table.from_pylist(rows,schema=SCHEMA),p.with_suffix('.part'),compression='zstd')
 p.with_suffix('.part').replace(p)
 log('airmatch',f"{k} {len(rows)} from {pq.ParquetFile(src).metadata.num_rows}")
if __name__=='__main__':
 for k in sys.argv[1:]or cities():scan(k)
