"""Release checks. All counts are calculated or compared with explicit source expectations."""
from core import *
from baseline import conn
def read(f):
 with (OUT/f).open(encoding='utf-8-sig',newline='')as g:return list(csv.DictReader(g))
def total(rows,field):return sum(int(x[field]) for x in rows)
def run():
 db=conn()
 def val(s):return db.sql(s).fetchone()[0]
 def row(s):return db.sql(s).fetchone()
 def zero(s):
  ret=val(s);assert ret==0,(s,ret)
 db.sql("create view o as select * from 'release/all_observations.parquet'")
 results={}
 def report(label,v):
  results[label]=v;log('validation',f'{label} {v}')
 n,unique,loc,countries,cc_missing,year_count,hour_count,earliest,latest=row("""select count(*),count(distinct record_id),count(latitude),count(distinct country),
  countif(country is null),count(year),count(hour),min(record_date),max(record_date) from o""")
 assert unique==n==879158 and countries==90 and cc_missing==51 and year_count==211478
 assert loc==863238 and latest<=dt.date(2026,12,29)
 report('rows',n);report('unique_record_ids',unique);report('has_position',loc)
 report('country_codes',countries);report('unassigned_country',cc_missing)
 report('codes_below_10',val("select count(*) from (select country from o where country is not null group by country having count(*)<10)"))
 report('event_or_stay_year_available',year_count);report('event_hour_available',hour_count)
 report('record_date_range',[str(earliest),str(latest)])
 assert len(F)==43 and len(read('metadata/field_dictionary.csv'))==len(F)
 report('columns',len(F))
 zero("""select count(*) from o where
 record_id is null or source_id is null or observation_type is null or odor_status is null or odor_category is null
 or odor_subcategory is null or date_basis is null or location_basis is null or record_date is null
 or time_precision is null or extraction_rule is null or extraction_confidence is not null
 or (latitude is null)<>(longitude is null) or (grid_degrees is null)<>(longitude is null)
 or abs(latitude)>90 or abs(longitude)>180 or grid_degrees not in (0.001,0.01)
 or abs(latitude-round(latitude/grid_degrees)*grid_degrees)>0.00000001 or abs(longitude-round(longitude/grid_degrees)*grid_degrees)>0.00000001
 or (country is null and not contains(coalesce(quality_flags,''),'unresolved_country'))
 or (country is not null and not regexp_full_match(country,'[A-Z]{2}'))
 or ((source_id='inside_airbnb')<>(review_date is not null)) or review_date<>record_date
 or hour not between 0 and 23 or month not between 1 and 12 or day not between 1 and 31
 or (year is null)<>(month is null) or day is not null and month is null or hour is not null and day is null
 or source_id not in ('cmu','inside_airbnb','nsw_epa814') and year is not null
 or (source_id='inside_airbnb' and (day is not null or hour is not null or year::integer*100+month>year(review_date)*100+month(review_date)))
 or (source_id='cmu' and (recorded_at_utc is null or hour is null or intensity not between 1 and 5))
 or (source_id='dnoses' and intensity not between 0 and 6)
 or (source_id not in ('dnoses','cmu') and intensity is not null)""")
 assert set(dict(db.sql('select source_id,count(*) from o group by source_id').fetchall()))=={p.stem for p in (OUT/'observations').glob('*.parquet')}
 source_counts=dict(db.sql("select source_id,count(*) from o group by source_id order by source_id").fetchall())
 for p in (OUT/'observations').glob('*.parquet'):
  assert pq.read_schema(p)==SCHEMA,p
  assert pq.read_metadata(p).num_rows==source_counts[p.stem]
 report('counts_by_source',source_counts)
 assert n==total(read('statistics/sources_summary.csv'),'records')==total(read('statistics/country_by_source.csv'),'records')==total(read('statistics/odor_counts.csv'),'records')
 assert 80==val("select count(year) from o where source_id='inside_airbnb'")
 assert len(read('metadata/geograph_attribution.csv'))==source_counts['geograph']
 assert len(read('metadata/nsw_notification_times.csv'))==source_counts['nsw_epa814']
 assert len(read('metadata/cn_case_references.csv'))==source_counts['cn_inspection']
 for fn in ['geograph_attribution','nsw_notification_times','cn_case_references']:
  zero(f"select count(*) from read_csv_auto('release/metadata/{fn}.csv',all_varchar=true) a anti join o using(record_id)")
 report('unique_source_links_checked',sum(source_counts[x] for x in ['geograph','cn_inspection','nsw_epa814']))
 # Compare the typed values of every column in Parquet and in the CSV via 2 order-independent hash aggregates.
 sqltypes=dict(zip(F,[str(x) for x in db.sql("select * from o limit 0").types]))
 assert list(sqltypes)==F
 opts=str(sqltypes)
 db.sql(f"""create view flat as select * from read_csv('release/all_observations.csv',header=true,auto_detect=false,strict_mode=true,delim=',',quote='"',escape='"',columns={opts},nullstr='')""")
 def counts(tab):
  return db.sql('select source_id,count(*),bit_xor(u),sum(u::hugeint) from (select source_id,hash('+','.join('"'+c+'"' for c in F)+') u from '+tab+') group by 1 order by 1').fetchall()
 first=counts('o')
 assert first==counts('observations')
 other=counts('flat')
 assert first==other,[(a,b)for a,b in zip(first,other)if a!=b]
 report('parquet_and_csv_all_columns_checksums_by_source_match',True)
 zero("select count(*) from o where "+' or '.join('regexp_matches("'+k+'",\'^[[:space:]]*[=+@-]\')' for k,v in sqltypes.items() if v=='VARCHAR'))
 report('formula_like_text_in_master',0)
 for t in ('weather_links','tri_proximity','tri_site_years'):
  db.sql(f"create view {t} as select * from 'release/context/{t}.parquet'")
 for t in ('weather_links','tri_proximity'):
  zero(f'select count(*)-count(distinct record_id) from {t}')
  zero(f'select count(*) from {t} anti join o using(record_id,source_id)')
 zero("""select count(*) from weather_links w join o using(record_id,source_id) where o.recorded_at_utc is null
 or abs(w.offset_seconds)>2400 or w.distance_km>30 or w.distance_km<0 or w.date_basis<>o.date_basis
 or w.offset_seconds<>epoch(w.weather_utc)-epoch(o.recorded_at_utc) or o.location_basis='neighbourhood_center'""")
 zero("select count(*) from weather_links anti join read_csv_auto('release/context/weather_stations.csv',all_varchar=true) using(station)")
 z=val("select count(*) from weather_links")
 assert z==420282;report('weather_links',z)
 report('weather_stations',len(read('context/weather_stations.csv')))
 report('weather_eligible',val("""select count(*) from o where country in ('US','CA') and source_id in ('cmu','nyc311','canada311') and latitude is not null and recorded_at_utc is not null and location_basis not in ('neighbourhood_center','ward_or_city')"""))
 zero("select count(*)-count(distinct(inventory_year,tri_id)) from tri_site_years")
 zero("""select count(*) from tri_proximity p join o using(record_id,source_id)
  where p.sites_1km>p.sites_5km or p.sites_1km<0 or p.inventory_year<>year(o.record_date)
  or p.nearest_km_5km>5 or (p.sites_5km=0)<>(p.nearest_tri_id_5km is null)
  or (p.nearest_km_5km is null)<>(p.nearest_tri_id_5km is null) or o.country<>'US'""")
 zero("""select count(*) from tri_proximity p anti join tri_site_years t on p.nearest_tri_id_5km=t.tri_id and p.inventory_year=t.inventory_year
  where p.nearest_tri_id_5km is not null""")
 report('tri_proximity',val('select count(*) from tri_proximity'))
 report('tri_within_5km',val('select count(nearest_tri_id_5km) from tri_proximity'))
 report('tri_site_years',val('select count(*) from tri_site_years'))
 assert results['tri_proximity']==383734 and results['tri_site_years']==7805
 base=read('statistics/baseline_verification.csv')
 assert len(base)==12 and total(base,'actual_reports')==113462 and all(a['actual_reports']==a['reference_reports']for a in base)
 assert all(a['actual_peak_hour']=='8' and a['actual_peak_reports']==a['reference_peak_reports'] for a in base[:9])
 report('reference_cmu_subset',total(base,'actual_reports'))
 report('pittsburgh_utc_years_8am_local_peak',len(base[:9]))
 rr=read('statistics/review_markets.csv')
 assert len(rr)==43 and total(rr,'eligible_reviews')==39053512 and total(rr,'odor_mentions')==source_counts['inside_airbnb']
 assert not json.loads(Path('qa/repeat_review.json').read_bytes())
 report('review_markets',len(rr));report('reviews_eligible',total(rr,'eligible_reviews'))
 audit=read('metadata/mention_audit.csv')
 assert len(audit)==129 and len({x['record_id'] for x in audit})==129
 for filename in ('mention_audit','setting_decisions'):
  zero(f"""select count(*) from read_csv_auto('release/metadata/{filename}.csv',all_varchar=true) a left join o on a.record_id=o.record_id and a.market_id=o.area
   where (a.retained='1')<>(o.record_id is not null)""")
 settings=read('metadata/setting_decisions.csv')
 assert len(settings)==682 and len(set(x['record_id']for x in settings))==682 and total(settings,'retained')==677
 assert total(audit,'retained')==123
 assert val("select count(*) from o where source_id='inside_airbnb' and contains(quality_flags,'setting_reviewed')")==677
 assert val("select count(*) from o where source_id='inside_airbnb' and source_location<>perception_location")==116
 report('review_settings_checked',len(settings));report('excluded_after_both_review_checks',11)
 report('qualitative_audit_rows',len(audit))
 sp=read('metadata/sp156_archives.csv')
 assert len(sp)==57 and total(sp,'odor_rows')==source_counts['sp156'] and all(a['same_odor_menu_by_day']!='False' for a in sp)
 report('sp156_archives',len(sp));report('sp156_service_rows_screened',total(sp,'source_rows'))
 assert len(read('statistics/taipei_annual.csv'))==35 and len(read('statistics/japan_local_fy.csv'))==10677
 assert len(read('statistics/japan_prefectures_fy.csv'))==658 and len(read('statistics/japan_national_fy.csv'))==14
 report('taipei_annual_rows',35);report('japan_local_fy_rows',10677)
 db.close()
 Path('tmp/validated_main.json').write_text(json.dumps(results,indent=2),encoding='utf8')
if __name__=='__main__':run()

