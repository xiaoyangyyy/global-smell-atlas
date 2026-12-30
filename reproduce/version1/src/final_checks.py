"""Release consistency checks, after validate_main.py. Offline, uses the local tables only."""
from core import *
from baseline import conn
import sqlite3,os
def rows(path):
 with (OUT/path).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def total(rr,k):return sum(int(x[k])for x in rr)
def run():
 v=json.loads(Path('tmp/validated_main.json').read_text('utf8'))
 db=conn()
 q=lambda sql:db.sql(sql).fetchone()[0]
 zero=lambda sql:expect(q(sql),0,sql)
 def expect(a,b,tag):
  if a!=b:raise AssertionError((tag,a,b))
 print('Sample and schema',flush=True)
 a=rows('sample.csv')
 b=[json.loads(line)for line in (OUT/'sample.jsonl').read_text(encoding='utf-8-sig').splitlines()]
 assert len(a)==len(b)==40 and list(a[0])==list(b[0])==F
 names={r['record_id'] for r in a};assert len(names)==len(a)
 assert {r['source_id']for r in a}==set(v['counts_by_source'])
 sample={x[0]:x for x in db.execute("select * from observations where record_id in (select unnest(?))",[list(names)]).fetchall()}
 assert set(sample)==names
 for x,y in zip(a,b):
  raw=dict(zip(F,sample[x['record_id']]))
  assert {k:str(s) if s is not None else '' for k,s in raw.items()}==x,x['record_id']
  assert json.loads(json.dumps(raw,default=lambda z:z.isoformat(),allow_nan=False))==y
 assert F==[x['column']for x in rows('metadata/field_dictionary.csv')]
 assert [x['parquet_type']for x in rows('metadata/field_dictionary.csv')]==[str(t.type)for t in pq.read_schema(OUT/'all_observations.parquet')]
 v['sample_records']=len(a)
 v['taxonomy_rows']=len(rows('metadata/odor_taxonomy.csv'))
 src=rows('metadata/sources.csv');files=rows('metadata/downloads.csv')
 assert set(v['counts_by_source'])=={x['source_id']for x in src if x['table_group']=='detail'}
 assert set(x['source_id']for x in files)<={x['source_id']for x in src}
 assert len(files)==len(set(x['download_path']for x in files))and all(re.fullmatch(r'[0-9a-f]{64}',x['sha256'])for x in files)
 v.update(downloaded_files=len(files),downloaded_bytes=total(files,'bytes'),source_register_rows=len(src))
 print('Published statistics',flush=True)
 hp=rows('history/olfactory_place_mentions.csv')
 assert len(hp)==len(set(x['mention_id']for x in hp))==total(rows('history/coverage.csv'),'mentions')
 assert all(0<=int(x['separation_chars'])<=90 and 1600<=int(x['document_year'])<=1920 and x['evidence_type']=='historical_text_mention'for x in hp)
 yrs=[int(x['document_year'])for x in hp]
 v['historical_text_index']=dict(rows=len(hp),document_years=[min(yrs),max(yrs)],documents=len(set(x['source_document_id']for x in hp)),geonames_cities=len(set(x['geonames_id']for x in hp)),languages=len(set(x['language']for x in hp)))
 kr=rows('statistics/korea_regions_year.csv');kt=rows('statistics/korea_total_year.csv')
 assert len(kr)==85 and len(kt)==5
 for t in kt:
  z=[x for x in kr if x['year']==t['year']]
  assert len(set(x['region_ko']for x in z))==len(z)==17 and total(z,'odor_complaints')==int(t['odor_complaints'])
 v.update(korea_regions_year_rows=len(kr),korea_total_year_rows=len(kt))
 for scope in ['year','month']:
  t=rows('statistics/tw_total_'+scope+'.csv');z=rows('statistics/tw_county_city_'+scope+'.csv')
  assert len(t)==15 and len(z)==22 and len(set(x['area']for x in z))==22
  row=next(x for x in t if x['period']==z[0]['period'])
  for col in ['odor_cases','all_environmental_cases']:assert total(z,col)==int(row[col])
  v['tw_'+scope+'_local_sum_checked']=int(row['odor_cases'])
 sens=rows('statistics/pittsburgh_peak_sensitivity.csv')
 assert len(sens)==162 and len(rows('statistics/pittsburgh_hourly_sensitivity.csv'))==162*24
 for c in ['reported_excl_test','reported_4_5_excl_test']:
  z=[x for x in sens if x['year_basis']=='utc_year' and x['local_days']=='all_days' and x['cohort']==c]
  assert len(z)==9 and all(x['peak_hours_by_reports']=='8'for x in z)
  v['pittsburgh_'+c]={'records':total(z,'annual_group_reports'),'peak_8am_years_by_count':len(z),'peak_8am_years_by_reporting_days':sum(x['peak_hours_by_dates']=='8' for x in z)}
 print('Panel and grid',flush=True)
 da=rows('statistics/review_balanced_panel.csv')
 assert len(da)==387 and all(int(x['eligible_reviews'])>=1000 and x['covered_months']=='12'for x in da)
 assert total(da,'eligible_reviews')==30455145 and total(da,'odor_mentions')==304667
 v['balanced_review_panel']=dict(years=[2017,2025],market_years=len(da),eligible=total(da,'eligible_reviews'),mentions=total(da,'odor_mentions'))
 for name in ['review_grid_scope','review_balanced_panel','review_grid_fixed']:
  db.sql(f"create view {name} as select * from read_csv_auto('release/statistics/{name}.csv',sample_size=-1)")
 db.sql("create view grid as select * from read_parquet('release/statistics/review_grid.parquet')")
 db.sql("create view gridcsv as select * from read_csv_auto('release/statistics/review_grid.csv',sample_size=-1)")
 zero("select count(*) from ((from grid except all from gridcsv) union all (from gridcsv except all from grid))")
 zero("select count(*)-count(distinct (market_id,review_year,latitude,longitude)) from grid")
 zero("""select count(*) from grid where negative_cue is null or positive_cue is null or specific_odor_term is null or
 eligible_reviews<100 or odor_mentions not between 0 and eligible_reviews or negative_cue+positive_cue>odor_mentions
 or specific_odor_term>odor_mentions or abs(mentions_per_10000-10000.0*odor_mentions/eligible_reviews)>.000051""")
 zero("""select count(*) from review_grid_scope s full outer join review_balanced_panel p using (market_id,review_year)
 where s.eligible_reviews is distinct from p.eligible_reviews or s.odor_mentions is distinct from p.odor_mentions""")
 zero("""with g as (select market_id,review_year,count(*) n,sum(eligible_reviews) a,sum(odor_mentions) b,
 countif(odor_mentions=0) z from grid group by 1,2)
 select count(*) from g full outer join review_grid_scope s using (market_id,review_year) where
 s.published_cells is distinct from coalesce(n,0) or s.published_reviews is distinct from coalesce(a,0) or
 s.published_mentions is distinct from coalesce(b,0) or s.published_zero_mention_cells is distinct from coalesce(z,0)""")
 zero("""with g as (select market_id,review_year,latitude,longitude,odor_mentions from grid),
 m as (select area market_id,year(review_date) review_year,latitude,longitude,count(*) n from observations where
 source_id='inside_airbnb' and year(review_date) between 2017 and 2025 group by 1,2,3,4)
 select count(*) from g left join m using(market_id,review_year,latitude,longitude) where odor_mentions<>coalesce(n,0)""")
 stat=db.sql("""select count(*),count(distinct(market_id,latitude,longitude)),countif(odor_mentions=0),sum(eligible_reviews),
 sum(odor_mentions),countif(all_9_years)//9,count(distinct market_id),count(distinct market_id)filter(where all_9_years),
 sum(eligible_reviews)filter(where all_9_years),sum(odor_mentions)filter(where all_9_years) from grid""").fetchone()
 v['review_grid']=dict(zip(['cell_years','market_cells','zero_mention_cell_years','eligible','mentions','all_year_cells','markets','fixed_markets','fixed_eligible','fixed_mentions'],stat))
 print(v['review_grid'],flush=True)
 assert q('select count(*) from review_grid_fixed')==9
 assert q(f'select count(*) from review_grid_fixed where cells<>{stat[5]}')==0
 fixed=rows('statistics/review_grid_fixed.csv')
 assert total(fixed,'eligible_reviews')==stat[8] and total(fixed,'odor_mentions')==stat[9]
 db.close()
 print('GeoPackages',flush=True)
 tables={r['layer']:int(r['rows'])for r in rows('gis/layers.csv')}
 assert sum(n for x,n in tables.items()if x not in ('weather_stations','tri_site_years'))==v['has_position']
 for file,layers in [('atlas_points',tables),('review_grid',{'review_grid':stat[0]})]:
  s=sqlite3.connect((OUT/'gis'/(file+'.gpkg')).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
  try:
   meta=s.execute('select table_name,geometry_type_name,srs_id from gpkg_geometry_columns').fetchall()
   assert set(x[0] for x in meta)==set(layers)
   for layer,geom,epsg in meta:
    assert epsg==4326 and geom.upper()==('POINT' if file=='atlas_points' else 'POLYGON') and re.fullmatch('[a-z_]+',layer)
    assert s.execute(f'select count(*) from "{layer}"').fetchone()[0]==layers[layer]
  finally:s.close()
 v['geopackage_counts']={**tables,'review_grid':stat[0]}
 print('All consistency checks passed.')
 (OUT/'metadata/validation.json').write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
if __name__=='__main__':run()
