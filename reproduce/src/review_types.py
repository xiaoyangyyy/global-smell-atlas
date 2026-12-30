"""Annual category rates, always per eligible review, with zero combinations included."""
from common_world import *
def run():
 db=conn()
 db.sql("""create temp view m as select * from read_csv_auto('release/statistics/review_balanced_panel.csv',types={'country':'VARCHAR'})""")
 db.sql("""create temp view review_rows as select area as market_id, year(review_date) as review_year,
 odor_subcategory, additional_odors, record_id,pleasantness
 from observations where source_id='inside_airbnb' and year(review_date) between 2017 and 2025 and area in (select market_id from m)""")
 db.sql("""create temp table terms as select market_id,review_year,odor_subcategory as sub, true as primary_label,record_id,pleasantness from review_rows
 union all select market_id,review_year,unnest(string_split(additional_odors,'|')) as sub,false,record_id,pleasantness from review_rows where additional_odors is not null""")
 assert db.sql("select count(*)=count(distinct(record_id,sub)) from terms").fetchone()[0]
 db.sql("""create temp table counts as select market_id,review_year,sub,countif(primary_label) as primary_mentions,
 count(*) as any_mentions,countif(pleasantness='positive') as positive_review_cue,countif(pleasantness='negative') as negative_review_cue
 from terms group by all""")
 db.sql("""create temp view categories as select odor_category,odor_subcategory as sub,name_zh from
 read_csv_auto('release/metadata/odor_taxonomy.csv',all_varchar=true) where odor_subcategory in (select distinct sub from counts)""")
 db.sql("""create temp table grid as select m.market_id,m.country,m.review_year,c.odor_category,c.sub as odor_subcategory,c.name_zh,m.eligible_reviews,
 coalesce(t.primary_mentions,0) as primary_mentions,coalesce(t.any_mentions,0) as any_mentions,
 round(coalesce(t.any_mentions,0)*10000.0/m.eligible_reviews,4) as any_per_10000
 from m cross join categories c left join counts t on (t.market_id=m.market_id and t.review_year=m.review_year and t.sub=c.sub)""")
 assert db.sql("""select count(*) from (select market_id,review_year,sum(primary_mentions) z from grid group by all) t
 join m using(market_id,review_year) where m.odor_mentions<>t.z""").fetchone()[0]==0
 write_query(db,'review_odor_by_market_year.csv','select * from grid order by market_id,review_year,odor_category,odor_subcategory')
 write_query(db,'review_odor_rates_by_year.csv',"""select review_year,odor_category,odor_subcategory,name_zh,count(*) as markets,sum(eligible_reviews) as eligible_reviews,
 sum(primary_mentions) as primary_mentions,sum(any_mentions) as any_mentions,
 round(10000.0*sum(any_mentions)/sum(eligible_reviews),4) as pooled_per_10000,
 round(avg(10000.0*any_mentions/eligible_reviews),4) as equal_market_per_10000
 from grid group by all order by review_year,odor_category,odor_subcategory""")
 write_query(db,'field_coverage.csv',"""select source_id,count(*) as records,count(country) as country_known,count(city) as city_label,countif(latitude is not null and spatial_scope<>'zero_coordinate') as mapped,
 count(recorded_at_utc) as timestamp_known,count(year) as has_event_or_stay_year,count(hour) as has_event_hour,
 count(time_of_day) as has_daypart,count(intensity) as scaled,count(pleasantness) as has_pleasantness,
 count(perception_location) as has_perception_setting,count(source_location) as has_source_setting,
 countif(perception_location is not null and source_location is not null) as both_settings,
 countif(coalesce(perception_location<>source_location,false)) as different_settings,
 countif(additional_odors is not null) as multiple_labels,count(quality_flags) as with_flags from observations group by all order by records desc""")
 print(db.sql('select count(*),count(distinct odor_subcategory),sum(primary_mentions),sum(any_mentions) from grid').fetchone())
 db.close()
if __name__=='__main__':run()
