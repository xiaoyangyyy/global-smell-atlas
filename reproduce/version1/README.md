> 下文记录第一版的构建流程。数据数量与步骤仅适用于第一版。世界版请读[上一级指南](../README.md)。

# 复现、核查和追加现场记录

如果只需要使用数据，直接读取上一级目录的 [Parquet 主表](../../all_observations.parquet) 即可。运行抓取脚本将重新请求外部数据源，打开现场采集页不会联网。本版是一次快照，没有运行定时任务。

## 快速核查现有文件

从解压后的 `Global_Smell_Atlas` 根目录执行。前两条命令使用 Python 标准库。最后一条只列出下载和构建步骤。

```shell
python verify.py all_observations.parquet
python verify.py
python reproduce/rebuild.py download transform stations export --plan
```

`SHA256SUMS.txt` 列出包内除清单自身以外的文件。脚本可核查缺失或改动，不能用来证明发布者身份。在 DuckDB 命令行可用 `.read queries.sql`。若使用 Python，可运行下面的代码读取八个示例查询的结果。请先安装 DuckDB。

```python
from pathlib import Path
import duckdb

con = duckdb.connect()
text = Path("queries.sql").read_text(encoding="utf-8-sig")
for stmt in con.extract_statements(text):
    result = con.execute(stmt.query)
    data = result.fetchall()
    if data:
        print([item[0] for item in result.description])
        print(*data[:5], sep="\n")
```

## 从来源重建

使用 Python 3.11，建议把整个 `reproduce` 目录复制到独立的、空间充足的工作目录。下列命令以该副本为当前目录。建议使用独立虚拟环境。本版在 Windows 上构建，其他系统的时区和地理库版本可能有差异。

```shell
python -m pip install -r requirements.txt
python rebuild.py download transform stations export --plan
python rebuild.py download
python rebuild.py transform
python rebuild.py stations
python rebuild.py export
```

| 阶段 | 内容 | 主要输出 |
| --- | --- | --- |
| `download` | 分别读取列明的公开 API、文件和档案。不会登录账户 | `raw/`，含原始文件和逐件来源旁注 |
| `transform` | 处理应用、工单、官方统计、评论、社区文本和历史文献。按本版已记录的审核决定筛选 | `release/observations/`、`release/statistics/`、`release/history/` 及中间文件 |
| `stations` | 按实际点位匹配候选站并下载气象报文 | `raw/iem/` 和站表 |
| `export` | 连接天气和设施，生成汇总、网格、主表、GeoPackage、采集页、字典及验证结果 | 当前副本下的 `release/` |

`rebuild.py` 依次调用 [src](src/) 中的独立脚本。构建结果都在副本下，静态文档、手工维护的查询示例、现场合并工具、分发清单和压缩包不由这个过程重新生成。采集过程只在显式运行时启动。若只需查看流程，使用 `--plan`。

本版下载清单中有 280 份文件，合计约 14.49 GB。还需为中间表、解压、索引和导出留足额外空间。网络和硬盘速度会显著影响耗时。先阅读 [来源条件](../../metadata/sources.csv) 和 [快照清单](../../metadata/downloads.csv)。原始评论、私人上下文复核片段和下载缓存不在分发包中。运行抓取会在你的本地副本创建可能含原文的 `raw/`、`tmp/`、`qa/`、`cache/` 和 `log/`，请避免把这些目录随研究成果公开。

### 如何理解重建结果

- 上游 API 可能修订记录、移动历史文件、扰动坐标或更改页面。部分来源会按当前可用目录选取文件。源数据更新后，不保证重新抓取结果与本版逐字节相同。
- [城市清单](src/cities.txt) 固定了 43 组 Inside Airbnb 快照。下载器按文件和旁注复用已有输入。部分接入脚本会记录单份失败并继续，请检查 `log/` 并核对来源清单。不应把请求失败解释为零条观测。
- 原始缓存完整时，可在独立工作副本中运行 `python src/inventory.py rehash` 对下载文件重新计算摘要。然后把新清单与原版 `metadata/downloads.csv` 按 `download_path` 和 `sha256` 比较。仅记录了下载器保存的文件。公开表格的结构化摘录、模型判定和原始页面另见下表。
- 数量、枚举和复核主键断言针对这个快照。原始文件、规则或版本变更导致校验停止时，请先定位变化，再重建受影响的判定表与计数基准。在独立目录进行新版处理，避免旧缓存和新快照混用。
- 提供的是实际处理脚本和已记录的判定。发行文件经过主表一致性、示例查询、地理图层和关联表检查。打包脚本已做语法和步骤检查，没有再次联网完整下载所有来源进行第二次独立重建。

### 需要人工或模型判断的部分

| 文件 | 作用 |
| --- | --- |
| [cn_facts.csv](src/cn_facts.csv) | 中国大陆公开督察表中筛选的案件事实。公开链接和原表行号可在 [案件索引](../../metadata/cn_case_references.csv) 查找 |
| [tw_publication_facts.csv](src/tw_publication_facts.csv) | 公开统计年报与月报的数值摘录。县市合计与原表总量核对 |
| [caption_qa.csv](src/caption_qa.csv) | 社区图片说明的保留、排除和分类修正 |
| [review_month_qa.csv](src/review_month_qa.csv) | 入住年月的语境判定 |
| [mention_audit.csv](src/mention_audit.csv) | 各市场等额抽查评论的保留决定 |
| [setting_decisions.csv](src/setting_decisions.csv) | 对初次判为室内外不一致的评论所做的语境判定 |

模型判定已经写入结构化表，重建时无需调用语言模型服务。`audit_text.py` 和 `setting_audit.py` 是可选的本地复查工具，可能生成原始片段。新增资料没有经过本版的模型判定，不能直接套用旧记录的结论。分类、来源限制和适合的比较方法见 [方法说明](../../metadata/version1/original_methods.md)。

## 现场采集

从根目录打开 [离线表单](../../field/field_log.html)，每次观察填一条。可填写未闻到气味的观察。时间默认使用本机时钟和偏移，补录时请核对观察地点、日期、时区和夏令时。经纬度可成对留空。表单不自动定位，输入的经纬度会舍入至三位小数。请勿填写人名、住址、门牌或联系方式。

记录只在当前页面内存中，关闭或刷新前务必导出。导出包含本页全部记录。重复下载同一批时，用以下方式从包的根目录合并。

```shell
python field/combine.py one.csv two.csv --out combined.csv
```

工具会校验字段、时区、日期、坐标和气味分类，按 `record_id` 去重。相同编号内容不一致时停止，输出文件已存在时拒绝覆盖。请保留 `field/blank_template.csv` 和 `metadata/odor_taxonomy.csv` 的相对位置。合并操作只接收现场表单导出，不会改写主表。重新录入同一事件会产生新编号，仍需检查实际重复。

如果组织长期观测，建议在固定地点、固定时段重复记录，包括未闻到气味的时段。分开记录重复观测次数和参与者数量。自愿报告和按计划采样的分母不同，应保留各自的采样说明。
