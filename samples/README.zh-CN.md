# RCAEval RE2 与 RE3 预处理样例

[English](README.md) · **简体中文** · [数据来源](DATA_SOURCES.md) · [署名与许可](THIRD_PARTY_NOTICES.md)

这里展示 EviKAR 预览版处理 12 个故障注入事件后保留的观测数据。每个子集按故障注入时间升序排列，取最早的两个事件。样例用于理解数据格式和观测缺失情况，不能据此比较定位方法的优劣。

## 浏览样例

每个目录有三张制表符分隔的表。下表统计的是公开样例的行数。[事件索引](dataset_statistics.tsv)列出每个事件经过时间窗口筛选后、抽取单条记录前的完整计数。

| 数据集 | 系统 | 目录 | 分箱数 | 指标行数 | 日志行数 | span 行数 |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| RE2 | Online Boutique | [RE2-OB](RE2-OB/) | 100 | 100 | 100 | 100 |
| RE2 | Sock Shop | [RE2-SS](RE2-SS/) | 100 | 100 | 100 | 0 |
| RE2 | Train Ticket | [RE2-TT](RE2-TT/) | 100 | 100 | 50 | 100 |
| RE3 | Online Boutique | [RE3-OB](RE3-OB/) | 100 | 100 | 100 | 100 |
| RE3 | Sock Shop | [RE3-SS](RE3-SS/) | 100 | 100 | 100 | 0 |
| RE3 | Train Ticket | [RE3-TT](RE3-TT/) | 100 | 100 | 100 | 100 |

## 读懂一个分箱

在 [RE2-OB](RE2-OB/) 的三张表中筛选 `inject_s = 1705340542`、`window = diagnosis`、`bin = 0`，即可查看故障注入后前 15 秒的观测数据。

| 文件 | 该分箱的内容 |
| --- | --- |
| [bins.tsv](RE2-OB/bins.tsv) | 完整计数为 15 行指标、1,731 条日志和 3,936 个 span。 |
| [metrics.tsv](RE2-OB/metrics.tsv) | 首条指标的 `offset_us = 0`，`frontend_cpu` 约为 7.454，保留原始单位。 |
| [events.tsv](RE2-OB/events.tsv) | 首条日志的偏移量为 0，首个 span 在注入后 74 微秒结束，两者均来自 `currencyservice`。 |

## 字段与抽样方式

- 用子集目录、`inject_s`（Unix 秒）、`window` 和 `bin` 关联三张表。每箱 15 秒，每个窗口从 0 开始编号。参考窗口 `[-600, -30)` 秒共 38 箱，诊断窗口 `[0, 180)` 秒共 12 箱。注入前 30 秒不纳入统计。
- `bins.tsv` 保留所有分箱。`start_s` 为分箱起点相对注入时间的秒数。`metrics`、`logs`、`traces` 分别统计指标行数、日志条数（含标记为不可用的记录）和已结束的 span 数量。0 表示该箱没有记录，计数留空表示缺少输入。所选 Sock Shop 事件无调用链，RE2-TT 事件 `1705918105` 无日志。
- `metrics.tsv` 保留每箱第一条指标记录中的三个服务 CPU 列，沿用原始单位。CPU 数值留空表示源数据缺失，例如事件 `1705600751` 首个参考分箱的 `front-end_cpu`。
- `events.tsv` 每箱最多保留首条日志和首个结束的 span。`kind` 取 `log` 或 `span`，`service` 为统一后的服务名。`usable` 仅适用于日志，`duration_us` 仅适用于 span。样例不含日志正文、模板、实例名或追踪标识。
- `offset_us` 表示相对注入时刻的微秒偏移量。指标和日志按观测时间计算，span 按结束时间计算。时间相同时按原始行序取第一条。无法从抽样记录反推完整计数，也不能直接将它们输入排名评估程序。

## 与原始数据核对

获取[原始事件](DATA_SOURCES.md)，使用仓库中的[公开预处理程序](https://github.com/Culaccin00/EviKAR/blob/d3c752ed95f700ef4e86057721b12e125fddc25a/preprocess.py)。在仓库根目录运行以下命令，请使用新的输出目录。

```sh
python preprocess.py raw/RE2/RE2-OB/re2ob_productcatalogservice_cpu_1 --subset RE2-OB --out output/check
```

将 `output/check/RE2-OB-1705340542/bins.csv` 与 `RE2-OB/bins.tsv` 中对应事件的 50 行进行比较，忽略样例额外添加的 `inject_s` 列。命令会在本地生成完整数据表，公开样例只保留上文所述的字段和记录。
