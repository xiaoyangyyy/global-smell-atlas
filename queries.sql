-- Run from the extracted Global_Smell_Atlas_World directory in DuckDB.
-- 每段都能在本地执行。record_year 的口径由 date_basis 决定。
SET TimeZone='UTC';
CREATE OR REPLACE TEMP VIEW atlas AS SELECT * FROM 'all_observations.parquet';

-- 1. 新增、已知非美、美国、美国属地和未分配记录。added_n 是非美新增。territory_references 是另列的美国属地文献。
SELECT count(*) AS all_n, count(*) FILTER (collection_wave='world') AS added_n,
       count(*) FILTER (collection_wave='territory_reference') AS territory_references,
       count(*) FILTER (is_non_us) AS non_us_n,
       count(*) FILTER (country='US') AS us_n,
       count(*) FILTER (NOT is_non_us AND country <> 'US') AS other_us_areas,
       count(*) FILTER (country IS NULL) AS unassigned,
       count(DISTINCT country) AS area_codes
FROM atlas;

-- 2. 各地有多少证据，哪些地区只有文献。保留零记录的行。
SELECT region_zh, count(*) AS area_codes, count(*) FILTER (main_n>0) AS with_records,
       count(*) FILTER (un_member) AS un_members, count(*) FILTER (account_only) AS account_only,
       count(*) FILTER (point_n>0) AS geolocated, count(*) FILTER (main_n>=100) AS with_100_or_more
FROM 'statistics/area_evidence.csv'
GROUP BY region_zh ORDER BY area_codes DESC;

-- 3. 全球和非美各自分层抽样，每个区域应有相同的行数。
SELECT sample, comparison_region, n, areas, us
FROM 'comparisons/by_region.csv'
WHERE sample IN ('regions_equal','regions_equal_non_us')
ORDER BY sample, comparison_region;

-- 4. 仅在国家及地区等量的消费评论样本内看首要标签，不能解释为居民暴露率。
SELECT country, country_zh, count(*) AS n,
       count(*) FILTER (odor_subcategory='mould_musty') AS primary_musty,
       count(*) FILTER (odor_subcategory='refuse') AS primary_refuse
FROM 'comparisons/country_equal_100.parquet'
GROUP BY country, country_zh ORDER BY country;

-- 5. 全量合格评论，比较未加权和区域、国家两级等权的构成。阈值为每地至少 100 条。
-- 非美权重在美国及其属地行上均为零。
SELECT odor_category,
       round(100*fsum(w_raw),3) AS raw_pct,
       round(100*fsum(w_region_country_100),3) AS balanced_pct,
       round(100*fsum(non_us_w_region_country_100),3) AS non_us_balanced_pct
FROM 'comparisons/weighted_reviews.parquet'
GROUP BY odor_category ORDER BY balanced_pct DESC;

-- 6. 固定市场，按全部有效评价计算每万条提及量。这里包括从未提及气味的评价作为分母。
SELECT review_year, count(DISTINCT market_id) AS markets,
       sum(eligible_reviews) AS denominator, sum(odor_mentions) AS mentions,
       round(10000*sum(odor_mentions)/sum(eligible_reviews),4) AS pooled_rate,
       round(10000*fsum(balanced_weight*odor_mentions/eligible_reviews),4) AS balanced_rate
FROM 'statistics/review_balanced_panel.csv'
GROUP BY review_year ORDER BY review_year;

-- 7. 按入住月份汇总非美英语住宿评论，不推导入住年。按地区分析时可替换 Africa。
SELECT checkin_month, count(*) FILTER (eligible_reviews>0) AS contributing_areas,
       sum(eligible_reviews) AS denominator, sum(mentions) AS mentions,
       round(1e4*sum(mentions)/nullif(sum(eligible_reviews),0),4) AS pooled_rate
FROM 'statistics/booking_checkin_month.csv'
WHERE comparison_region='Africa'
GROUP BY checkin_month ORDER BY checkin_month;

-- 8. 香港固定巡查的等级。零级、多人分歧与源字段冲突均单列。
SELECT source_id, record_year, odor_status, count(*) AS site_visits, count(hour) AS with_hour,
       count(intensity) AS with_numeric_level
FROM atlas WHERE observation_type='odor_patrol'
GROUP BY ALL ORDER BY 1,2,3;

-- 9. 有定位、有时钟的非美应用上报。缺少独立时区依据的记录不在其中。
SELECT country, hour, count(*) AS n
FROM atlas
WHERE is_non_us AND source_id='cmu' AND comparison_ok
  AND spatial_scope='coarsened_point' AND hour IS NOT NULL
GROUP BY country, hour ORDER BY country, hour;

-- 10. 对某个城市市场提取连续九年均达发布门槛的格网。一个格网每年一行。
SELECT market_id, review_year, count(*) AS cells, sum(eligible_reviews) AS reviews,
       round(1e4*sum(odor_mentions)/sum(eligible_reviews),4) AS mentions_per_10000
FROM 'statistics/review_grid.parquet'
WHERE all_9_years AND market_id='amsterdam'
GROUP BY market_id, review_year ORDER BY review_year;

-- 11. 按已报告的日期精度查证文献出处。
SELECT a.country, a.country_zh, r.account_period, a.date_basis, r.evidence_summary_zh, r.source_url
FROM atlas AS a JOIN 'metadata/published_accounts.csv' AS r USING(record_id)
WHERE a.comparison_region='Africa' ORDER BY a.country;

-- 12. 扩展文件已含主表。分层核对，避免重复计数。
SELECT layer, count(*) AS n, count(DISTINCT country) AS area_codes,
       min(record_year) AS first_record_year, max(record_year) AS last_record_year
FROM 'extended_evidence.parquet' GROUP BY layer ORDER BY layer;
