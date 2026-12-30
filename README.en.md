# Global Smell Atlas

[中文](README.md)　·　[Downloads](https://github.com/xiaoyangyyy/global-smell-atlas/releases/tag/v2026.12.30)　·　[57 sample rows](sample.csv)　·　[Field dictionary](metadata/field_dictionary_en.csv)　·　[Methods in Chinese](METHODS.md)　·　[Attribution and reuse](NOTICE.md)

Where and when do people describe smells? This collection brings together reviews, citizen reports, government records, site visits and published accounts. Use it to explore how odor descriptions vary across places, settings and times of day, or to follow changes within a particular reporting system.

**The 30 December 2026 snapshot contains 1,125,151 records, including 684,194 outside the United States and its territories.** The main table has 55 fields and 26 source identifiers. Each row represents one source record. Multiple reports can describe the same incident.

[![Counts of records available for each country or area. Click to inspect coverage.](docs/coverage-en.png)](statistics/area_evidence.csv)

Color shows records in this release. Symbols make small areas visible. The basemap comes from [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/). **A higher count does not imply a stronger smell.** Platform coverage, language and the propensity to report all affect the map.

## Downloads

| Use | File | Contents | Size |
| --- | --- | --- | ---: |
| Get the full research archive | [World ZIP](https://github.com/xiaoyangyyy/global-smell-atlas/releases/download/v2026.12.30/Global_Smell_Atlas_World.zip) | CSV, Parquet, maps, samples, provenance and code | 355.2 MB |
| Query the main table | [World Parquet](https://github.com/xiaoyangyyy/global-smell-atlas/releases/download/v2026.12.30/all_observations.parquet) | 1,125,151 rows with unique `record_id` values | 32.6 MB |
| Work outside the US and its territories | [Non-US Parquet](https://github.com/xiaoyangyyy/global-smell-atlas/releases/download/v2026.12.30/non_us_observations.parquet) | 684,194 rows across 243 area codes | 16.8 MB |
| Open a region in a spreadsheet | [Non-US CSV ZIP](https://github.com/xiaoyangyyy/global-smell-atlas/releases/download/v2026.12.30/Global_Smell_Atlas_Non_US_CSV.zip) | The same data split into seven UTF-8 files | 26.7 MB |
| Inspect the new non-US records | [Additions Parquet](https://github.com/xiaoyangyyy/global-smell-atlas/releases/download/v2026.12.30/new_non_us.parquet) | 245,988 additions to the previous edition | 6.1 MB |
| Map the data in QGIS | [GIS ZIP](https://github.com/xiaoyangyyy/global-smell-atlas/releases/download/v2026.12.30/Global_Smell_Atlas_GIS.zip) | Four GeoPackages, layer descriptions, credits and checks | 97.8 MB |

**Start with one table.** The world table already contains the original 879,158 rows, 245,988 new non-US rows and five additional documentary references for US territories. The non-US, additions, source and comparison files overlap it. For historical specimens, other nature observations or undated reviews, use the [extended table](extended_evidence.parquet) on its own. It contains the entire main table plus 27,658 supplemental rows, for a total of 1,152,809. Filter on `layer`.

The [release](https://github.com/xiaoyangyyy/global-smell-atlas/releases/tag/v2026.12.30) provides the files above and [SHA-256 checksums](https://github.com/xiaoyangyyy/global-smell-atlas/releases/download/v2026.12.30/RELEASE_SHA256.txt). The Git checkout contains all Parquet files, statistics and code. Two full CSV exports and three large GeoPackages are distributed through Releases. Choose **World ZIP** for the complete research archive. GitHub's automatic source archives mirror the Git tree. Run `python verify.py` at the root of a checkout or the extracted World or GIS archive to check its local files.

## Coverage and sampling

The [area register](metadata/regions.csv) uses 248 codes from UN M49 and retains TW and XK from the source material. **Of the 250 codes, 181 have records beyond the documentary index. For 69 areas, the sole evidence is a single [published account](metadata/published_accounts.csv).** These accounts are excluded from comparison samples. Use `account_only`, `point_n` and `screened_reviews` in the [coverage table](statistics/area_evidence.csv) to identify the evidence available.

| Scope | Areas with records | With coarsened points | With at least 100 records | With screened reviews |
| --- | ---: | ---: | ---: | ---: |
| All countries and areas | 250 | 154 | 66 | 153 |
| UN member states | 193 | 138 | 64 | 139 |
| Outside the US and its territories | 243 | 152 | 65 | 152 |

Filter on `is_non_us = true` to exclude US, AS, GU, MP, PR, UM, VI and the 51 rows without a known area. The US code's share fell from **50.15% to 39.19%** after the additions. Africa still accounts for just 7,273 rows, about 0.65%, of which 5,561 come from South Africa. See [coverage by scope](statistics/coverage_universes.csv) and [geographic concentration](statistics/geographic_balance.csv).

| Question | Suggested file | Interpretation |
| --- | --- | --- |
| What evidence is available locally? | [Up to 100 rows per area](catalogue/area_cap100.csv) | Browse 8,550 records sampled across sources and years |
| How can I limit any one area's influence? | [World 2% cap](comparisons/limited/world_area_2pct.csv) · [Non-US 2% cap](comparisons/limited/non_us_area_2pct.csv) | 33,755 or 30,952 screened reviews, at most 675 or 619 per area |
| How can I give regions equal representation? | [Six world regions](comparisons/limited/world_six.csv) · [Five non-US regions](comparisons/limited/non_us_five.csv) | 3,176 per region, at most half from any one area. The five-region design combines the Americas |
| Can I retain all eligible mentions? | [Weighted reviews](comparisons/weighted_reviews.parquet) | Compare raw and weighted composition across 634,090 screened reviews |
| How often do reviews mention odors over time? | [Annual rates](statistics/review_balanced_rates.csv) · [Fixed-market panel](statistics/review_balanced_panel.csv) | Mentions per 10,000 eligible reviews in 88 markets, including reviews with no odor mention in the denominator |

Sampling is without replacement within each design. A row may occur in several designs. These adjustments change the composition of the observed data. They cannot recover missing periods or estimate population exposure.

## Run a first query

Place `all_observations.parquet` in the working directory. Install DuckDB with `python -m pip install duckdb==1.4.2`. Both examples only need this file.

```python
import duckdb

db = duckdb.connect()
db.execute("SET TimeZone='UTC'")
db.execute("CREATE VIEW atlas AS SELECT * FROM 'all_observations.parquet'")
print(db.sql("""
    SELECT count(*) AS records, count(DISTINCT record_id) AS ids,
           count(DISTINCT country) AS areas, count(*) FILTER (WHERE is_non_us) AS non_us
    FROM atlas
""").fetchone())
# (1125151, 1125151, 250, 684194)
```

**Which hour had the most reports each year in the Pittsburgh area?** Continue in the same Python session. The reporting year uses UTC and the hour uses local time. Allegheny County includes Pittsburgh and surrounding communities.

```python
print(db.sql("""
    WITH hourly AS (
        SELECT year(recorded_at_utc) AS utc_year, hour AS local_hour, count(*) AS reports
        FROM atlas
        WHERE source_id = 'cmu' AND area = 'Allegheny County'
          AND year(recorded_at_utc) BETWEEN 2017 AND 2025 AND hour IS NOT NULL
        GROUP BY 1, 2
    )
    SELECT utc_year, local_hour, reports
    FROM hourly
    QUALIFY rank() OVER (PARTITION BY utc_year ORDER BY reports DESC) = 1
    ORDER BY utc_year
""").fetchall())
```

The [annual checks](statistics/baseline_verification.csv) show that **08:00–08:59 local time** led in each year from 2017 through 2025. In 2024, that hour accounted for 1,372 of the 11,609 reports. This is a pattern in reporting behavior. An atmospheric concentration peak would require independent measurements. See [12 more queries](queries.sql) and the [reproduction guide in Chinese](reproduce/README.md).

## Interpreting records

- **Time.** Known day-level `record_date` values range from 2002-09-17 to 2026-12-29. Sources have different coverage and 2026 is incomplete. Check [`date_basis`](metadata/date_basis.csv) for publication, registration or observation dates. Use `year`, `month`, `day` and `hour` for supported experience or event dates. Avoid pairing a check-in month with a publication year.
- **Location.** [`location_basis`](metadata/location_basis.csv) describes the mapped object. There are 1,047,182 coarsened points and 932 administrative centers. Filter on `spatial_scope = 'coarsened_point'` for point analysis. A listing, the place of perception and the source of an odor can all differ.
- **Odor.** Check [`odor_status`](metadata/odor_status.csv) for explicit absence, ambiguous menu items and recorded mentions. See the [taxonomy](metadata/odor_taxonomy.csv). Compare intensity within a single `intensity_scale`. The basic filter `comparison_ok` uses [quality flags](metadata/quality_flags.csv) and source-specific exclusions.
- **CSV.** The full table exceeds the Excel worksheet row limit. Prefer Parquet. When using pandas for CSV, set `keep_default_na=False, na_values=[""]` to preserve Namibia's area code `NA`.

## Mapping and fieldwork

Open [`catalogue/urban_cells.gpkg`](catalogue/urban_cells.gpkg) in QGIS. With `area_cap100 = 1`, 4,772 markers represent up to 100 one-kilometer cells per area across 153 areas. Markers use a selected record's coarsened coordinates. Adding `is_non_us = 1` leaves 4,669 markers. The [GIS archive](https://github.com/xiaoyangyyy/global-smell-atlas/releases/download/v2026.12.30/Global_Smell_Atlas_GIS.zip) also contains [source layers](gis/layers.csv), balanced samples and annual accommodation review grids.

Download the [Chinese field form](field/field_log.html) and open it locally in a browser to record time, location, odor, intensity and pleasantness. Combine exports with [the merge script](field/combine.py). Review coordinates and remove personal details before sharing.

## Citation and reuse

Terms vary by source. Some components have non-commercial, attribution or ShareAlike conditions. Look up the relevant `source_id` in the [source register](metadata/sources.csv) and check [attribution and reuse](NOTICE.md). The repository contains derived annotations, statistics and references. Raw review corpora, account profiles and full complaint narratives are excluded.

> xiaoyangyyy (2026). *Global Smell Atlas · 全球城市气味时空图谱*. Version 2026.12.30 [Data set]. [GitHub](https://github.com/xiaoyangyyy/global-smell-atlas/releases/tag/v2026.12.30).

Please cite the upstream datasets used in your analysis as well. [Citation file](CITATION.cff) · [Validation results](metadata/validation.json) · [Report a data problem](https://github.com/xiaoyangyyy/global-smell-atlas/issues)
