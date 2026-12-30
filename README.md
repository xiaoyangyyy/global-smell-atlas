# Global Smell Atlas · 全球城市气味时空图谱

[English](README.en.md)　·　[下载数据](https://github.com/xiaoyangyyy/global-smell-atlas/releases/tag/v2026.12.30)　·　[预览 57 条记录](sample.csv)　·　[字段字典](metadata/field_dictionary.csv)　·　[研究方法](METHODS.md)　·　[来源与使用条件](NOTICE.md)

人们在什么地方、什么时间提到过气味？这里汇集了消费评价、市民上报、政府工单、定点巡查和有出处的现场记述。可以按城市、时段、场所或气味类别查询，也可以在同一来源内比较不同年份。

**2026 年 12 月 30 日版**收录 **1,125,151 条记录**，其中 **684,194 条来自美国及其属地以外**。主表含 55 个字段和 26 个来源标识。每一行对应一条来源记录，同一事件可能被多人或多个平台记录。

[![世界各地的气味资料覆盖量，按国家或地区分级，点击查看逐地数据](docs/coverage-zh.png)](statistics/area_balance.csv)

图中颜色表示本版收录量。小地区的标记仅用于定位，底图采用 [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/)。**记录多的地方未必气味更重**，平台覆盖、语言和报告意愿都会影响数量。

## 下载与选表

| 用途 | 文件 | 内容 | 大小 |
| --- | --- | --- | ---: |
| 一次下载整套数据 | [完整研究包 ZIP](https://github.com/xiaoyangyyy/global-smell-atlas/releases/download/v2026.12.30/Global_Smell_Atlas_World.zip) | 主表、CSV、Parquet、地图、抽样、来源、复算代码 | 355.2 MB |
| 直接用 Python、R 或 DuckDB 读取 | [全球主表 Parquet](https://github.com/xiaoyangyyy/global-smell-atlas/releases/download/v2026.12.30/all_observations.parquet) | 1,125,151 条，按 `record_id` 唯一 | 32.6 MB |
| 只研究非美地区 | [非美主表 Parquet](https://github.com/xiaoyangyyy/global-smell-atlas/releases/download/v2026.12.30/non_us_observations.parquet) | 684,194 条，243 个地区代码 | 16.8 MB |
| 用表格软件分区查看 | [非美分区 CSV 压缩包](https://github.com/xiaoyangyyy/global-smell-atlas/releases/download/v2026.12.30/Global_Smell_Atlas_Non_US_CSV.zip) | 同一非美主表，按地理分组拆成 7 个 UTF-8 文件 | 26.7 MB |
| 在旧版基础上更新 | [非美新增 Parquet](https://github.com/xiaoyangyyy/global-smell-atlas/releases/download/v2026.12.30/new_non_us.parquet) | 本次新增 245,988 条非美资料 | 6.1 MB |
| 在 QGIS 中制图 | [地图包 ZIP](https://github.com/xiaoyangyyy/global-smell-atlas/releases/download/v2026.12.30/Global_Smell_Atlas_GIS.zip) | 4 个 GeoPackage、图层说明、来源及校验文件 | 97.8 MB |

**主表已合并各批次。** 旧版 879,158 条，加上非美新增 245,988 条和单列的 5 条美国属地文献，合计 1,125,151 条。非美表、新增表、各来源分表和抽样都与主表重叠。需要其他自然观察、历史标本或无可靠日期的评价时，可单独使用 [扩展表](extended_evidence.parquet)，共 1,152,809 条，含主表及 27,658 条补充资料，按 `layer` 区分。

[发布页](https://github.com/xiaoyangyyy/global-smell-atlas/releases/tag/v2026.12.30)提供以上文件和 [SHA-256 校验值](https://github.com/xiaoyangyyy/global-smell-atlas/releases/download/v2026.12.30/RELEASE_SHA256.txt)。仓库内可直接读取全部 Parquet、统计表和代码。两张全量 CSV 和三个大型 GeoPackage 随发布包提供。GitHub 自动生成的 Source code 压缩包对应仓库文件。解压完整研究包、解压地图包或克隆仓库后，均可在对应根目录运行 `python verify.py` 校验本地文件。

## 覆盖范围与分布偏差

[逐地对照表](statistics/area_balance.csv)列出 250 个国家或地区代码，采用 [M49 对照](metadata/regions.csv)中的 248 个代码，并保留原始资料中的 TW 和 XK。**181 个地区有文献索引以外的记录，69 个地区仅有一篇[公开记述](metadata/published_accounts.csv)**。这些单篇材料只供追溯出处，未进入比较样本。[证据表](statistics/area_evidence.csv)可按 `account_only`、`point_n` 和 `screened_reviews` 分别筛选。

| 范围 | 有记录的地区 | 有概化点位 | 至少 100 条 | 有通过筛选的消费评价 |
| --- | ---: | ---: | ---: | ---: |
| 全球 | 250 | 154 | 66 | 153 |
| 其中联合国会员国 | 193 | 138 | 64 | 139 |
| 美国及其属地以外 | 243 | 152 | 65 | 152 |

非美范围用 `is_non_us = true` 筛选，排除 US、AS、GU、MP、PR、UM、VI 和 51 条地区未知的记录。新增后 US 占比从 **50.15% 降到 39.19%**。非洲共 7,273 条，占约 0.65%，其中 5,561 条来自南非。各地样本量仍有明显差距。[覆盖统计](statistics/coverage_universes.csv) · [集中度](statistics/geographic_balance.csv)

### 根据研究问题选择样本

| 研究问题 | 建议数据 | 读数方法 |
| --- | --- | --- |
| 每个地区有什么资料？ | [每地最多 100 条](catalogue/area_cap100.csv) | 8,550 条，轮换来源和年份，适合查找案例 |
| 如何减少个别地区对气味类别构成的影响？ | [全球 2% 上限](comparisons/limited/world_area_2pct.csv) · [非美 2% 上限](comparisons/limited/non_us_area_2pct.csv) | 33,755 条和 30,952 条通过筛选的评价，每地最多 675 条和 619 条 |
| 如何让各大区贡献相同？ | [全球六区](comparisons/limited/world_six.csv) · [非美五区](comparisons/limited/non_us_five.csv) | 每区 3,176 条，单地占区内至多一半。五区方案合并美洲 |
| 如何保留所有合格评价？ | [评价权重](comparisons/weighted_reviews.parquet) | 634,090 条，提供多组权重，可比较原始与加权构成 |
| 同一批城市的提及频率如何变化？ | [年度提及率](statistics/review_balanced_rates.csv) · [固定市场明细](statistics/review_balanced_panel.csv) | 按全部合格评价计算每万条提及数，分母包含未提及气味的评价 |

各抽样方案内部无放回，不同方案可选中同一条记录。抽样与加权只能调整已有资料的构成，无法填补无观测的时段或推算居民实际暴露率。

## 快速复算

将全球主表放在当前目录，运行 `python -m pip install duckdb==1.4.2`。以下代码仅需主表。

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

**按年统计，匹兹堡地区哪个时段的上报最多？** 在同一个 Python 会话里运行下面的查询。年份按 UTC，小时按当地时间。按阿勒格尼县筛选会包括匹兹堡周边城镇。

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

[逐年核对](statistics/baseline_verification.csv)显示，2017–2025 年每年上报量最高的时段都是当地 **08:00–08:59**。例如 2024 年有 11,609 条上报，1,372 条落在这个时段。这个结果描述了上报行为，不能推出当天的浓度峰值。另见 [12 个查询示例](queries.sql)和[复算指南](reproduce/README.md)。

## 读懂时间、地点与气味

- **时间**　精确到日的 `record_date` 从 2002-09-17 至 2026-12-29，各来源起止不同，2026 年不完整。先查 [`date_basis`](metadata/date_basis.csv) 区分受理、发布与观察。实际经历使用 `year`、`month`、`day` 和 `hour`。只有入住月时不要用评论年补全。
- **位置**　[`location_basis`](metadata/location_basis.csv) 说明坐标所指对象。1,047,182 条使用概化点位，932 条仅有行政区中心。绘制实际点位时用 `spatial_scope = 'coarsened_point'`。房源所在地、感知地点和气味源可能各不相同。
- **气味**　先查 [`odor_status`](metadata/odor_status.csv) 区分明确无味、混合工单选项和气味描述。再按[分类词表](metadata/odor_taxonomy.csv)分析。强度只能在相同 `intensity_scale` 内比较。`comparison_ok` 是基本筛选结果，具体风险见 [`quality_flags`](metadata/quality_flags.csv)。
- **文件**　全量 CSV 超过 Excel 单表行数上限。建议优先读 Parquet。用 pandas 读取 CSV 时可设 `keep_default_na=False, na_values=[""]`，保留纳米比亚的地区码 `NA`。

## 地图与现场采集

在 QGIS 中打开 [`catalogue/urban_cells.gpkg`](catalogue/urban_cells.gpkg)，按 `area_cap100 = 1` 过滤可查看 153 个地区的 4,772 个代表点。每个地区最多展示 100 个一公里网格，位置采用所选记录的概化坐标。加上 `is_non_us = 1` 可得到 4,669 个非美代表点。[地图包](https://github.com/xiaoyangyyy/global-smell-atlas/releases/download/v2026.12.30/Global_Smell_Atlas_GIS.zip)另含[分来源图层](gis/layers.csv)、均衡样本和年度住宿评价格网。

下载 [现场记录页](field/field_log.html) 后用浏览器本地打开，可记录时间、位置、气味、强度和愉悦度，导出后用 [合并脚本](field/combine.py) 整理。公开分享前请检查位置精度并移除个人信息。

## 引用与使用条件

数据按来源分别授权。部分来源涉及非商业用途、署名或相同方式共享要求。使用前请按 `source_id` 查阅 [来源清单](metadata/sources.csv)和[逐项使用说明](NOTICE.md)。仓库提供分类结果、统计和出处，不包含原始评论全文、用户账户或完整投诉叙述。

> xiaoyangyyy (2026). *Global Smell Atlas · 全球城市气味时空图谱*. Version 2026.12.30 [Data set]. [GitHub](https://github.com/xiaoyangyyy/global-smell-atlas/releases/tag/v2026.12.30).

请同时引用所用上游数据。[机器可读引用](CITATION.cff) · [质量检查](metadata/validation.json) · [反馈数据问题](https://github.com/xiaoyangyyy/global-smell-atlas/issues)
