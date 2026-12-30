# 使用、复算和追加资料

[世界版入口](../README.md) · [统计方法与适用范围](../METHODS.md) · [文件校验结果](../metadata/validation.json)

在克隆的仓库或已解压的完整数据包中执行。仓库中的三个大型 GeoPackage 和两张全量 CSV 由 [GitHub Releases](https://github.com/xiaoyangyyy/global-smell-atlas/releases/tag/v2026.12.30) 单独分发，离线复算只需仓库已有文件。以下命令从包含 `all_observations.parquet` 和 `verify.py` 的目录运行。示例环境为 Python 3.11 和 DuckDB 1.4.2。安装好 DuckDB 后，前三节的检查、重建和抽样均可离线完成。原始网页和未命中气味线索的评论无需另行下载。

## 1　验证和读取

```shell
python verify.py
python verify.py all_observations.parquet
python -m pip install duckdb==1.4.2
```

第一条命令只用 Python 标准库。第二条可只验一项。脚本核对 SHA-256，不修改数据。命令行退出码 0 表示所选文件均与清单相符。压缩包的校验值见 [发布文件清单](../RELEASE_SHA256.txt)。仓库和各压缩包分别维护自己的清单，运行校验时请使用对应目录下的 `verify.py`。

```python
import duckdb
db = duckdb.connect()
db.execute("set timezone='UTC'")
print(db.sql("""
    select comparison_region, count(*) as n, count(distinct country) as areas
    from 'non_us_observations.parquet'
    group by comparison_region order by n desc
""").fetchall())
print(db.sql("""
    select country, count(*) as n
    from read_csv('comparisons/limited/world_area_2pct.csv', all_varchar=true)
    group by country order by n desc, country limit 10
""").fetchall())
```

[12 个查询](../queries.sql) 使用相对于解压目录的路径。可逐条运行，或用下面的 Python 查看列名和前 5 行。

```python
from pathlib import Path
import duckdb
db = duckdb.connect()
for stmt in db.extract_statements(Path("queries.sql").read_text(encoding="utf-8-sig")):
    rows = db.execute(stmt.query)
    if rows.description:
        print([col[0] for col in rows.description])
        print(rows.fetchmany(5))
```

## 2　主表、抽样和逐国目录

```shell
python reproduce/rebuild_master.py
python reproduce/rebuild_samples.py
python reproduce/rebuild_catalogue.py
python reproduce/area_balance.py
```

[中文逐地对照表](area_balance.py) 使用 Python 标准库读取逐地统计、目录、上限方案和记述表，核对各地区份额和每种证据的加总。可指定 `--out ../area_balance.csv` 另存文件。

默认使用临时目录，结束后清掉本次临时结果。磁盘空间较少时，可用 `--out` 指向有空余空间的新目录并保留结果。以下示例每项使用不同的输出目录，请勿指向交付包、已有目录或含英文单引号的路径。要运行完整复算，请预留数 GB 临时空间。运行时保留 Python 的断言检查。

```shell
python reproduce/rebuild_master.py --out ../rebuilt_tables
python reproduce/rebuild_samples.py --out ../rebuilt_samples
python reproduce/rebuild_catalogue.py --out ../rebuilt_catalogue
```

- [重建主表](rebuild_master.py) 从 [27 份来源分表](../observations/) 和 [7 份补充分表](../supplements/) 读取记录，与 [地区](../metadata/regions.csv)、[日期与审核信息](../metadata/)、[聚落对照](settlement_lookup.parquet) 关联。原版由文件名前缀 `v1_` 标识，非美增补和 5 条美国属地参考材料分开编码。导出全球表、非美表、新增表和扩展表，并按来源检查字段顺序、行数、唯一键、行哈希之和与异或值。对照表只覆盖本次已发布的概化点，加入新地点时需要重新匹配聚落网格。
- [重建基础比较样本](rebuild_samples.py) 从交付主表、固定市场和筛选条件重抽九组记录，重算十二套评价权重。按记录键核对交付结果。Parquet 的压缩、分组和行顺序可能改变，字节级复核以交付文件清单为准。
- [重建目录](rebuild_catalogue.py) 逐层轮换年份、来源和地区，复核完整目录、非美目录、每地区一条与每会员国一条。`area_records_total` 是该地区在主表的总数。
- 以上命令相互独立，各自直接读取交付文件。对更新后的上游数据运行旧版脚本时，快照行数断言可能失败，需先查明数据变化。

## 3　非美与地域限额方案

```shell
python reproduce/non_us.py ../non_us_panel
python reproduce/geo_limits.py ../limited
python reproduce/export_regions.py ../region_zip
```

[非美面板](non_us.py) 使用非美评价、市场及入住月分母重新计算。输出四个非美样本和两个固定范围的汇总。[限额设计](geo_limits.py) 使用带权表中的合格记录键，按地区轮换无放回抽取，不用权重复制记录。生成七个可行方案的 CSV 与约束报告。对不满足约束的方案列出原因。

[分区导出](export_regions.py) 生成 `Global_Smell_Atlas_Non_US_CSV.zip`，内含七个互斥的地区文件、索引、字段字典、来源、署名、香港巡查对照和校验工具。每个文件的首行是表头，空白为缺失值。脚本重新读取各 CSV 并比较 55 列的行指纹，核查总量和压缩包。将各区合并即得到非美表，不能再追加到主表。

### 将城镇点位按等面积网格整理

[城镇点位脚本](urban_cells.py) 另需 `pyproj`、`numpy`、`pyarrow`，写 GeoPackage 时另需 `pyogrio` 和 `shapely`，版本见 [依赖](requirements.txt)。全程离线。直接运行会重建并比对空间目录和两份限额 CSV，另逐点核对已有 GeoPackage 的坐标与空间索引。第二行可另存全套 6 份文件。

```shell
python reproduce/urban_cells.py
python reproduce/urban_cells.py --out ../rebuilt_cells --gis
```

## 4　外部来源与处理代码

上面的离线流程从已提取的记录开始。[处理代码](src/) 另外保存了世界版采集和分类所用的脚本、词表与部分复核决定。[第一版流程](version1/README.md) 是历史档案，里面的数量和路径对应第一版工作区。外部抓取使用 [完整依赖](requirements.txt) 中的额外库，可能需要较大的下载和暂存空间。不要在交付目录中运行采集程序。

需要追查某个来源时，先查 [来源与条件](../metadata/sources.csv) 和 [下载记录](../metadata/downloads.csv)，再按 `source_id`、`collection_wave` 和 `download_path` 查原始文件。先确认许可和访问条件。在独立工作目录下，可将 `version1/` 复制成 `smell30/`，将本目录的 `src/` 复制成相邻的 `world/src/`。一些世界版脚本直接读取相邻的 `../smell30/` 和其中的原版 `release/`、`raw/`、`tmp/`。第一版须先构建相应中间文件。每个批次的下载文件按相对路径放入该工作区的 `raw/`。`net.py` 会把当前目录切换到脚本所在 `src/` 的父目录。个别报告和手工整理项只有引用链接和整理结果，需要对照来源表单独复核。

| 资料 | 脚本和对照材料 |
| --- | --- |
| 短租评价 | [市场列表](src/cities.txt)、[下载](src/get_reviews.py)、[筛选](src/screen_reviews.py)、[语境](src/classify.py)、[汇总](src/review_scope.py)、[格网](src/review_grid.py) |
| 住宿及其他研究评价 | [固定版本](src/get_booking.py)、[筛选](src/screen_booking.py)、[提取](src/build_booking.py)、[其他语料](src/extra_reviews.py)、[复核](src/finish_reviews.py) |
| 政府及巡查 | [工单](src/new_government.py)、[中国大陆](src/build_china.py)、[香港巡查](src/hk_patrol.py)、[南非汇总](src/sa_summary.py) |
| 社区及自然观察 | [地图备注](src/build_notes.py)、[生物观察](src/build_nature.py)、[观察字段](src/build_inat_fields.py)、[标本](src/build_herb.py) |
| 公开材料与调查 | [逐地记述](src/public_accounts.json)、[调查频数](src/survey_summary.py)、[卫生设施研究](src/wash_summary.py) |
| 地理和质检 | [聚落匹配](src/world_geo.py)、[合并](src/combine.py)、[主表检查](src/main_checks.py)、[来源检查](src/check_release.py)、[限额检查](src/check_designs.py)、[查询检查](src/query_checks.py) |

原始评论、完整网页、受许可约束的下载和工作缓存没有随包发布。上游可能更新、移动或撤下文件。只有离线重建流程对本次快照做了端到端复算，采集脚本用于审查来源、筛选规则和本地刷新，不能保证从未来的在线数据重建出相同字节。没有设置定时采集或自动上传。

## 5　追加现场资料

打开 [现场采集页](../field/field_log.html) 填写并导出。可以用 [空白表头](../field/blank_template.csv) 检查列顺序。运行本地合并工具时将示例文件名换成自己的导出文件。

```shell
python field/combine.py --help
python field/combine.py one.csv two.csv --out combined.csv
```

工具检查采集时刻、时区、坐标、类别和重复键，输出保留原版 43 列结构的现场表。它不上传记录，也不改动主表。正式合入世界版时，单独记录采样方案、时间与授权，重新生成批次、行政区、聚落和筛选字段。建议事先安排固定点、固定时段及回访次数，也记录没有闻到气味的情况。不要把个人住址、身份信息或自由文本填到地名字段。
