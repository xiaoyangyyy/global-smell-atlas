# 世界版研究方法

[文件入口](README.md) · [中文字段字典](metadata/field_dictionary.csv) · [原版方法](metadata/version1/original_methods.md) · [复现指南](reproduce/README.md)

本页列出世界版数据口径。仓库随附主表、分表、统计表、样本及复算代码。[完整包及地图包](https://github.com/xiaoyangyyy/global-smell-atlas/releases/tag/v2026.12.30) 含三个大型 GeoPackage，完整包还含两张全量 CSV。来源的许可范围与署名要求见 [使用说明](NOTICE.md)。

## 1　范围和记录单位

本版按 2026 年 12 月 30 日取得的资料整理。各来源自己的截止日期、缺失月份和地域不同。主表的一行对应一条来源记录，如一条评论、一张工单、一次巡查或一篇有明确地点和气味线索的文献。多种气味写在同一行。`record_id` 在本版唯一，只适合跨文件关联。无法从行数还原人数、独立事件次数、空气污染程度或年暴露时间。不同渠道可能描述了同一次事件。

原版 9 份来源分表共 879,158 行，逐文件比对原版哈希。世界版增加 18 份分表，收录 241 个地区代码的 245,988 行非美资料，并单列 5 个美国属地的公开记述。[按来源的规模](statistics/sources_summary.csv) 中 `inside_airbnb` 跨两个批次。所有分表保留原来的 43 列，在主表中补充 12 列记录年月、入住月、批次、地理属性、重复风险和筛选结果。`collection_wave` 是采集批次，与经历或发表年份无关。`v1` 指原版，`world` 指非美新增，`territory_reference` 标记本次单列的美国属地文献。`country_coverage.csv` 中的 `added_non_us`、地区汇总中的 `added`、各地证据表中的 `added_n` 均计非美新增。`territory_references` 分列，二者与原版条数相加得到主表量。

| 证据形式 | 主表记录 | 解释 |
| --- | ---: | --- |
| 消费评价 | 634,143 | 提及气味的住宿、游览、服务等评价，多数来自短租住宿 |
| 政府服务工单 | 253,955 | 菜单、咨询或处理记录，部分选项兼有其他含义 |
| 市民上报 | 221,359 | 应用中的气味报告，含低评分、明确无味和待核查项目 |
| 自然观察 | 9,918 | 城镇或近郊网格内的物种气味描述，可能靠近、揉搓或处理后闻到 |
| 专项巡查 | 3,955 | 香港两个项目，按站点和时刻或站点日计，保留 0 级 |
| 政府案件 | 1,354 | 异味投诉或通知，核查状态另列 |
| 照片说明及地图备注 | 398 | 297 条 Geograph 说明，101 条地图备注 |
| 公开记述 | 69 | 专为地理遗漏查找，一地一条，不能用来推断频率 |

[扩展表](extended_evidence.parquet) 的 `layer=main` 可还原主表。额外 27,658 条均在非美范围。`other_nature` 有 19,872 条城镇网格外或地点分类不确定的生物观察，`undated_review` 有 1,448 条无可靠年月的评价，`herbarium` 有 6,338 条含气味描述的标本记录，最早采集日为 1909-01-24。标本描述可能来自采集或后续处理。GBIF 搜索范围、截断和许可见 [检索表](metadata/herbarium_search.csv)、[数据集清单](metadata/herbarium_sources.csv) 与 [逐条出处](metadata/herbarium_attribution.csv)。

## 2　地域覆盖与地图

[地区对照](metadata/regions.csv) 包含 [联合国 M49](https://unstats.un.org/unsd/methodology/m49/overview/) 表中本次抽取的 248 个代码，另按输入保留 TW、XK 两个扩展码，分别按东亚和南欧归组。统计时地域代码与主权国家数分开报告。[会员国核对](statistics/un_members.csv) 另按 [联合国图书馆名录](https://research.un.org/en/unmembers/currentmembers) 核对 193 项。美国以外的记录要求可确认地区且不属于 US、AS、GU、MP、PR、UM、VI。地区未知时 `is_non_us` 留空。

采用六区比较，按 M49 把美洲拆为北美地区、拉丁美洲和加勒比地区，墨西哥在后者。非美五区方案把这两组重新合并。南极洲仅有文献，在区域比较池之外。按缺口找到的 [69 条记述](metadata/published_accounts.csv) 包含地点、时间依据、中文事实摘要和原文网址。其中 64 条在非美范围内，34 条对应缺少其他证据的会员国。布维岛条目来自[挪威《晚邮报》](https://www.aftenposten.no/norge/i/ddzRJ/velkommen-til-verdens-mest-avsidesliggende-ubebodde-oey)对科研人员的采访，时间按首发日 2012-12-21 处理。在美国属地的 5 项文献中，圣克罗伊岛条目取[美国环保署资料](https://www.epa.gov/vi/monitoring-air-near-limetree-bay)标注的截止日。没有从国家、首都或行政区名称补点，没有为文献分配体验时刻。`account_only` 可供剔除。用 [证据覆盖](statistics/area_evidence.csv) 查看点位、城镇点位和可用评价的独立覆盖范围。

- 地点按来源定义。短租评价取房源所在位置，工单取所涉地点，上报取平台提供的位置。某些点已被平台扰动。另以 `grid_degrees` 表示本版舍入精度。`area` 可能是市场、辖区、站号或地名。`city` 可能是目的地。不能把它们当作全球统一的行政编码。
- 1,048,114 个可用位置中，1,047,182 个是概化点，932 个是行政区中心。两条原版经纬度均为 0 的记录保留在主表并标记 `zero_coordinate`，不进地图。逐地证据表中的 `point_n` 只计归属已知的概化点，共 1,047,133 条。另有 49 个可画出的点地区不详。`source_location` 与 `perception_location` 是文字中的来源和感知环境，坐标无法定位排放口。
- [GHSL](https://doi.org/10.2905/A0DF7A6F-49DE-46EA-9BDE-563437A6E2BA) 在本版用 2020 年 1 千米聚落网格，对概化位置取值。`ghsl_2020 >= 21` 包含郊区和城镇，计 980,717 条。水面和乡村分类也保留，见 [聚落字典](metadata/ghsl_classes.csv)。静态网格描述的是同一参照年的环境，历史城市边界和本地行政边界可能不同。边界附近的概化点有错分风险。
- [住宿格网](statistics/review_grid.parquet) 按市场、评论年、舍入到 0.01° 的经纬度划分。2017–2025 年每个单元每年须有至少 100 条合格评论和 5 个可区分的房源。53,538 个市场格网年覆盖 11,896 个市场格网，其中 14,817 个格网年没有命中。`all_9_years` 标记每年达标的 1,890 个。未达标的空白处不能按 0 处理。经纬网单元的地表面积随纬度变化。[网格筛选前后数量](statistics/review_grid_scope.csv) 可检查损失。
- [地图图层](gis/layers.csv) 使用 EPSG:4326。原版的气象关联、设施距离延用原来的北美范围，分别有 420,282、383,734 条关联。结合 `record_id` 与 `source_id` 查回对应记录。邻近设施或当时风向只能用于构建假设。

### 用等面积网格控制点位密度

[空间目录](catalogue/urban_cells.parquet) 取 980,716 条地区已知、位置为概化点且 `ghsl_2020 >= 21` 的记录。另 1 条满足聚落条件的原始记录缺少地区，未进入目录。用 GHSL 2020 的等面积 Mollweide 网格（ESRI:54009）在米制坐标上计算从零开始的 `ghsl_col` 和 `ghsl_row`。原点在左上角，坐标为 (−18,041,000，9,000,000)，每格边长 1,000 米。地图仍以 EPSG:4326 显示所选记录的公开坐标。网格分配的精度受原始定位和点位舍入影响。

全表覆盖 27,595 个不同网格，按地区分开计算得到 27,597 个地区与网格组合。两个差额来自同一格内的不同地区代码。不要用网格号覆盖来源的地区归属。`cell_n` 是一格在该地区的记录数，`cell_sources` 是来源数。`cell_reviews`、`cell_citizen`、`cell_government`、`cell_nature`、`cell_community` 合计为 `cell_n`。`cell_screened_n` 另计通过基本筛选的条数。`cell_first_year` 和 `cell_last_year` 为该格的记录年份范围。

每格的显示点按 `cell_priority` 从小到大选择。1 表示本格有通过基本筛选的记录，2 表示选到含文字气味描述的自然观察，3 表示仅有其余证据。并列时按 `sha256('smell-cell-1|' || record_id)` 和记录键排序。仅展示一条记录的类别和时间，不能把该条标签推广为整格。全球 21,510 个组合属于第一类，5,309 个属于第二类，778 个属于第三类。第一类点也涵盖多种采集渠道。

同一地区的各格按照优先级、来源内轮次和 `sha256('smell-area-cells-1|' || record_id)` 排序，`cell_rank_in_area` 为排序号，`area_cap100` 标出前 100 格。[全球 CSV](catalogue/urban_cap100.csv) 包含 4,772 点，分布在 153 个地区，其中 3,607 条通过基本筛选。[非美 CSV](catalogue/urban_cap100_non_us.csv) 包含 4,669 点，分布在 151 个地区，其中 3,504 条通过基本筛选。只需同源比较时，改用六区等量短租面板。参见 [各地覆盖](catalogue/urban_by_area.csv) 和 [核对结果](catalogue/urban_checks.json)。

## 3　时间、语义与筛选

**记录时间**由 `date_basis` 决定。`agency_data_cutoff` 仅表示资料截止日。`record_year`、`record_month`、`record_date`、`record_time` 可能表示观察、发表、受理、通知或回忆时期。只有年或月的资料不编造具体日期。`recorded_at_utc` 只在有可解释时区和时刻时提供。按 UTC 年复算 CMU 时先设置会话时区，按本地小时分析时使用当地 `hour`。OdourCollect 没有可核实的统一时区。原版的匹兹堡复核见 [逐小时统计](statistics/pittsburgh_hourly_sensitivity.csv) 和 [峰值比较](statistics/pittsburgh_peak_sensitivity.csv)。

**体验时间**另用 `year`、`month`、`day`、`hour` 和 `time_precision`。216,123 条有体验或事发年，215,085 条有小时。仅有时段词时保留 `time_of_day`。评论日、工单日和体验日不互填。Booking 的 `checkin_month` 只有入住月，不能与 2023 年的发表年组合。历史出版年份 1944 和回忆时期 1971 均不作当天观察。各类口径见 [日期表](metadata/date_basis.csv)。

**识别与复核。** 按 [提取方式](metadata/extraction_rule.csv) 区分结构化量表、菜单、文字规则与逐条审读。文字检索使用多语言线索和邻近语境，排查否定、歧义、转述、测试和重复描述。气味主类及细类见 [词表](metadata/odor_taxonomy.csv)，同条其他线索见 `additional_odors`。强度采用原始量表，评论形容词不转换成强度。愉悦度只在明确标签或语境支持时填写，缺失不等于中性。没有校准过的概率分数，`extraction_confidence` 留空。

[新增评价复核](metadata/additional_review_audit.csv) 共 677 项定向判断，涵盖 329 项提及语境、70 项入住年月和 278 项来源或感知场所判断。该表记录任务与决定，没有评论全文。它不构成随机准确率测试。[删除统计](metadata/additional_review_counts.csv) 和 [重复风险](metadata/review_text_risk.csv) 按记录键可追溯。相同表达可能出现在不同体验中，`repeated_wording=false` 只表示未命中这次清单。LSAHR 的同文跨城重复问题明显，整批未计入，保留 [审核分布](metadata/lsahr_locations.csv)。跨平台没有用相似时间与地点强行合并。

**基本筛选。** `comparison_ok` 共 941,045 行。先保留有明确比较区的 `reported`、`text_mention`、`odor_text_case` 和 `odor_menu`，排除自然观察、`no_odor`、已取消或判定不属实的记录，以及重复语境清单。再排除下列 [风险标记](metadata/quality_flags.csv)。

`possible_test`、`scale_presence_disagree`、`source_unverified`、`cancelled_request`、`region_point_mismatch`、`food_item_odor`、`repeated_signature`、`repeated_source_id`、`negation_in_description`、`outside_file_period`。

主表仍保留 2,657 条明确无味、18,577 条量表最低档以及 138,325 条混合菜单记录。另有咨询、巡查、社区或工作人员记录等，详见 [状态字典](metadata/odor_status.csv)。筛选不能保证所有命中都准确，也无法使不同渠道的上报动机一致。做下列均衡分析时进一步限定 `observation_type='consumer_review'`。

## 4　怎样处理分布不均

原始合并表保留所有合格来源。美国代码 US 在主表的份额由 50.15% 降到 39.19%，已知地区的份额平方和由 0.27041 降到 0.18017。用份额平方和的倒数表示同等集中度下的等量地区数，原版为 3.70，合并后为 5.55，非美为 13.90。详见 [集中度](statistics/geographic_balance.csv)。非洲合计 7,273 行，占主表约 0.65%，其中南非 5,561 行。来源选择和可检索语言仍有明显偏差。在原版尚无资料的 155 个非美地区，新增记录共 3,302 条，另有 242,686 条非美新增位于原先已经有数据的地区。

### 浏览全部地区

[中文逐地对照表](statistics/area_balance.csv) 每个地区一行。各地合计 1,125,100 条，余下 51 条无地区代码，计算世界版占比时仍在分母中。点位列排除行政中心。原始评价占比与限额后占比分别以 634,090 和 33,755 为分母，表中的百分数 1.5 表示 1.5%。各方案条数有重叠，0 表示该方案没有入选记录，不说明没有气味。

[地区目录](catalogue/area_cap100.csv) 在主表有地区的记录中抽取，每地最多 100 条。先在同来源内轮换记录年份，再在同地区内轮换来源。同级按 `sha256('smell-catalog-1|' || record_id)` 和键排序。逐国一条的目录仅供定位出处，不能用来比较气味构成。

### 比较气味构成

取 634,090 条通过筛选的消费评价，其中非美 618,426 条。不同方案可共享同一记录，每个方案内部无放回。各地先按 `sha256('smell-world-2|' || record_id)` 排序，同值再按记录键排。等量区内优先让每地入选一条，再按次序补第二轮。城市和同源年度样本先在市场内排序，再按国家或地区和大区轮换。

| 适用情况 | 选择规则 | 代价 |
| --- | --- | --- |
| 保留全部有合格评价的地区，限制单地影响 | 全球 2% 上限 33,755 条，每地最多 675 条。非美 30,952 条，每地最多 619 条 | 各大区的份额仍有差异。1% 上限会收缩到 2,310 条和 2,203 条 |
| 侧重各大区等量 | 六区各 6,684 条，共 40,104 条。全球和非美独立抽取 | 非美北美地区只有加拿大 6,683 条和格陵兰 1 条 |
| 同时限制区内集中度 | 全球六区或全球与非美五区。每区各 3,176 条，区内每地最多 1,588 条 | 五区合并美洲。非美六区无法同时满足全地区保留、等量和区内一半上限 |
| 等量比较地区 | 每地抽 10 或 100 条，只纳入达到门槛的地区。另提供同年同平台的 Booking 每地 10 条样本 | 排除了许多资料稀少的地区 |
| 只比较有位置的城镇评价 | 固定 Inside Airbnb 来源及 GHSL 城镇条件，每区 5,283 条 | 只覆盖 37 个地区，非美 36 个 |
| 固定来源、市场和年份 | 2017–2025 年每区每年 57 条，共 3,078 条。按各年可用量分别平衡有 23,814 条 | 比较提及率须另用各市场全部评论作分母 |

限额 CSV 在主表 55 列的基础上增加 `design_region`，表示实际抽样分层。只设单地份额上限时此列为 `All`。上限方案对每一层寻找可行的最大相同样本数 `m`。若各地有 `n_i` 条，要求 `sum(min(n_i, floor(m / k))) >= m`，并保证每个有合格记录的地区至少一条。`k` 为 2、50 或 100。区内最多一半时，非美北美地区只有格陵兰一条可与加拿大配对，六区等量至多各 2 条，无法保留其他大区全部合格地区。因此不补造记录，也不反复抽取格陵兰同一条。见 [上限和实测结果](comparisons/limited/designs.csv)、[其他样本口径](comparisons/sample_definitions.csv) 与 [新增非美样本](comparisons/non_us/totals.json)。

### 使用权重

[带权评价](comparisons/weighted_reviews.parquet) 的全球和非美各有六列权重。`non_us_` 前缀的权重在非美范围重算，范围外为零。每套权重之和为 1。设评价总数为 N，地区数为 C，某地评价数为 n，大区内合格地区数为 Cᵣ，大区评价总数为 Nᵣ。

| 列 | 每条记录的权重 |
| --- | --- |
| `w_raw` | 1 / N |
| `w_country` | 1 / (C × n) |
| `w_region` | 1 / (6 × Nᵣ) |
| `w_region_country` | 1 / (6 × Cᵣ × n) |
| `w_region_country_10`、`w_region_country_100` | 先剔除 n 小于 10 或 100 的地区，再重算 Cᵣ，被剔除行取零 |

权重是研究者选择的地域分配，不含人口、游客量或平台渗透率的校正。极小样本可能被放大。[权重诊断](comparisons/weight_diagnostics.csv) 用 `(Σw)² / Σw²` 衡量权重集中程度。全球先等区再等地时该值只有 201.31，设每地至少 100 条时为 34,003.49。此指标不校正同一房源、评论者或同一时期的相关性。筛选子集后应按目标重新归一化，比较结果宜同时给出原始口径和门槛敏感性。

## 5　有分母的趋势和季节分析

**Inside Airbnb。** [90 个市场快照](metadata/inside_airbnb_attribution.csv) 的 61,569,005 行减去 1,486,310 个重复键和 4 个其他排除项，得到 60,082,691 条合格评论，其中 578,776 条提及气味。分市场核对 [逐月汇总](statistics/review_monthly.csv)。这些总量使用文本提取阶段的命中口径，后续比较筛选更严格。分母统计文件只收录合计，没有导出全部无关评论。

[固定市场面板](statistics/review_balanced_panel.csv) 要求 2017–2025 年每年 12 个月均有覆盖、每年至少 1,000 条合格评论。88 个市场含 47,273,938 条合格评论，426,474 条气味提及。去除美国后为 85 个市场、36 个地区，45,664,360 条合格评论、413,873 条提及。原始合并率为提及总数除以合格总数乘 10,000。另提供等市场平均和先等区、区内等地、地内等市场的平均。入选市场固定，市场内房源、语言、客群可能变化。

**Booking。** [2023 年住宿评价](https://huggingface.co/datasets/Booking-com/accommodation-reviews) 使用英语训练和验证集，按住宿地而非客源地分组。1,832,469 行先排除 609 个重复等无效条目和 207,939 条美国及属地记录，得到 1,623,921 条非美合格评论。175 个地区中有 148 个检出提及，共 29,990 条。来源中的地名归并见 [对照表](metadata/booking_country_crosswalk.csv)。[地区和入住月](statistics/booking_checkin_month.csv) 保留 2,100 个单元，分母为零时比率为空。固定 63 地要求每个月至少 100 条合格评价，共 1,556,691 条，28,886 条提及。不同年份的入住月份可能混在一起。

## 6　专项巡查、政府工单与非洲补充

**香港。** [新界东南项目](https://sentx-ema.com.hk/data_search_OM.php) 17 站共 [3,532 项登记](patrols/hk_sentx.csv)，45 项缺失只留在登记表。3,487 条有效评分含 3,182 条低于阈值、302 条检出和 3 条等级与描述冲突。2022 年巡查频率先后改为每周、每月，比较时应使用有效巡查数。项目说明见 [2024 年 3 月报告](https://sentx-ema.com.hk/Monthly%20EM&A/63Mar24/0465169_Monthly%20EM&A%20Report%20No.63%20Mar%2024_v1.htm)。

[净化海港计划第二期甲](patrols/hk_hats_sources.csv) 从 2022 年 1 月至 2025 年 4 月的 13 次报告表 3.1 取 36 站、468 个站点日、1,404 个评分，日期不连续。[原始三人评分和附录对照](patrols/hk_hats.csv) 保留 25 个三人评分不一致的站点日，统一强度留空。对其中六次报告的 216 个站点日另查附录，209 个相符，5 个有多组现场数据，2 个有矛盾。2024-07-11 的 OM_SCI3 与 2025-01-16 的 SCISTW_D 均标记冲突。343 个站点日全为零，112 个全部大于零，11 个混合，2 个冲突。`#` 合并污水或尿味，`@` 表示垃圾。两个项目共有 3,698 条可用时刻，均按香港时间。巡查 0 级也可能指太弱而难以描述。各项目和应用量表不可直接混算。

**工单。** 阿姆斯特丹新增 11,661 条，5,467 条为气味专类，6,194 条在气味或噪声合并菜单。蒙特利尔新增 2,114 条，班加罗尔 45 条仅在处理答复中提及。中国大陆新增的 811 条根据 [公开材料](metadata/china_case_sources.csv) 的反映事项筛选，其中 86 条核查结论为不属实。见 [逐条引文定位](metadata/china_additional_references.csv)。投诉成立与否和居民是否有感知是不同问题。

**南非。** [Upper Highway](statistics/upper_highway_period.csv) 2017 年 1–5 月网站与应用共收到 92,497 份提交。公开报告只提供汇总，不放大成有位置和时间的独立记录。[原报占比](statistics/upper_highway_reported_shares.csv) 的六种气味占比合计 104%，两处印为小于 0.0% 的地区未转成数值。[时段读图](statistics/upper_highway_digitized_time.csv) 的小时与星期合计分别约为 89.9%、100.1%，保留偏差。[西开普省](statistics/western_cape_complaints.csv) 2016–2024 年共 53 个辖区年。11 个明确数写在 `confirmed_count`，图形估读写在 `digitized_estimate`，上下限为约 2.5 像素的读图容差。没有可见柱形时不擅自填零。这四表均保留报告地址和页码。

**调查。** [调查来源](metadata/survey_sources.csv) 及 [频数表](statistics/survey_frequencies.csv) 包含 9 国 29 项指标，采用公开文件频数，没有按调查权重推算人口。[南非饮水](statistics/south_africa_water_smell.csv) 问的是水是否无味，回答否才表示有味。长期序列选 12 个年份、301,484 个有效回答。[马普托](statistics/maputo_odor_observation.csv) 2019 年调查员记录中 166 项检出、255 项未检出、3 项缺失，同一数据另按 272 个聚类单位汇总。[库马西](statistics/kumasi_odor_satisfaction.csv) 的使用中和非使用中满意度问题分别有 542、272 项答案，答题者可能重叠。不同问题和汇总口径不得相加。

**其他参照。** [台北年度](statistics/taipei_annual.csv)、台湾县市、日本财政年及韩国年度表保留来源单位。台北与全台、地方与全国、各月与年度存在包含关系。[旅行指南](context/guide_descriptions.csv) 中 68 项和 [历史地点线索](history/olfactory_place_mentions.csv) 中 2,022 项仅供查阅。后者来自 1617–1920 年材料的地名共现，不能直接解释为该地点的嗅觉事件。

## 7　出处、使用条件与复核边界

[来源清单](metadata/sources.csv) 共 58 项，包括数据、背景、参考表和审核材料。按来源和辖区查看署名、原始链接、许可及转换。1,439 项 [下载凭据](metadata/downloads.csv) 记录自动获取文件的地址、时间、长度和哈希。人工定位的文献、报告另有逐条链接。没有打包原始评论、住址、用户档案或联系人。依原始许可必要的公开署名和出处可能包含贡献者名称。

- Inside Airbnb 按 CC BY 4.0 保留署名，OdourCollect 的 D-NOSES 资料按 CC BY-NC-SA 4.0 处理。Booking 资料页的非商业限制与所链许可文字有差异，当前按研究用途处理。
- [iNaturalist 备注](metadata/inaturalist_attribution.csv)、[结构化观察](metadata/inat_fields_attribution.csv)、[标本](metadata/herbarium_attribution.csv) 保留逐项许可。[Geograph](metadata/geograph_attribution.csv) 和旅行指南存在相同方式共享要求。地图备注与班加罗尔具有数据库许可要求，见 [地图出处](metadata/osm_references.csv) 和来源表。
- 政府、应用及新闻公开可读不代表整批数据可自由再发布。不同来源的授权范围有别。再用时保留原始署名及修改信息，按所选子集逐项确认条件。涉及位置时请避免尝试识别个体或家庭。
- [校验报告](metadata/validation.json) 记录字段、来源、地理、抽样、分母、图层与离线重建检查。它可以发现表之间的不一致，不能检验每条文字是否完全反映现场、上游是否漏报或人群是否有代表性。
