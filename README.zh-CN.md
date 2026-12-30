# EviKAR

[![Tests](https://github.com/Culaccin00/EviKAR/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Culaccin00/EviKAR/actions/workflows/tests.yml)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)
[![RCAEval RE2 and RE3](https://img.shields.io/badge/RCAEval-RE2%20%7C%20RE3-566479)](https://github.com/phamquiluan/RCAEval)

[English](README.md) · **简体中文**

## 项目概述

当一个下游服务响应变慢时，调用它的多个上游服务也可能出现延迟异常。面对几乎同时升高的延迟曲线，运维人员应该先排查哪个服务？

**EviKAR（Evidence-linked Knowledge-Assisted Ranking）** 研究微服务系统中的服务级根因定位问题。我们关注如何结合当前的指标、日志、调用链和历史故障记录，区分引发故障的服务与受故障影响的服务。

## 核对论文结果

在 RCAEval 的 360 个故障事件中，EviKAR 在 RE2 的 270 个事件中有 257 个将根因服务排在首位，在 RE3 的 90 个事件中有 87 个。下表汇总了三个系统的等权平均结果。

| 数据集 | 首位命中 | AC@1 | AC@3 | AC@5 | Avg@5 | MRR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| RE2 | 257/270 | 0.952 | 0.985 | 0.993 | 0.976 | 0.968 |
| RE3 | 87/90 | 0.967 | 0.989 | 1.000 | 0.989 | 0.981 |

在仓库根目录运行以下命令即可复算表中指标。需要 Python 3.10 或更高版本，无需安装第三方库或下载数据集。

```sh
python evaluation/verify_results.py
```

程序读取[各系统根因排名分布](evaluation/rank_counts.tsv)，核对[五折样本数量](splits/fold_counts.tsv)，并将复算的 10 个指标与[论文报告值](evaluation/overall_metrics.tsv)逐一比较。它不运行定位模型。详见[计算方法与验证范围](evaluation/README.zh-CN.md)。

## 数据与评估设置

RE2 和 RE3 均覆盖 Online Boutique（OB）、Sock Shop（SS）和 Train Ticket（TT）。各系统按采集组划分为五折。每轮用一折测试、下一折验证，其余三折训练。[分折说明](splits/README.zh-CN.md)列出了每个系统的事件数、采集组数和各折规模。

排名表只包含各系统的汇总计数。下方的 12 个事件用于展示预处理格式，不附带模型预测，也不用于计算上表。

## 查看真实基准数据样例

打开 [RE2-OB 分箱计数表](samples/RE2-OB/bins.tsv)，找到注入时间为 `1705340542`、窗口为 `diagnosis`、分箱编号为 `0` 的一行。故障注入后的前 15 秒内，预处理程序保留了 15 行指标、1,731 条日志和 3,936 个已结束的调用跨度（span）。在 [CPU 指标表](samples/RE2-OB/metrics.tsv)和[事件表](samples/RE2-OB/events.tsv)中，可以对照查看同一时间段的首条指标、日志和 span 记录。

[样例说明](samples/README.zh-CN.md)涵盖 RE2 和 RE3 的六个子集，每个子集选取两个事件，并介绍抽样规则、缺失值含义及如何用[原始数据](samples/DATA_SOURCES.md)核对计数。

## 运行示例

本仓库提供两个可独立运行的工具。下方两个命令行演示均使用合成数据，无需下载 [RCAEval](https://github.com/phamquiluan/RCAEval) 数据集。

| 工具 | 输入 | 输出 |
| --- | --- | --- |
| [预处理观测数据](#运行预处理示例) | 指标、故障注入时间，以及可选的日志和调用链 | 时间对齐的数据表和每 15 秒的记录数 |
| [评估服务排名](#评估已有服务分数) | 你的方法为各候选服务计算的分数，以及每个事件的根因标签 | 各系统及总体的 AC@1、AC@3、AC@5、Avg@5 和 MRR |

如果已有候选服务分数，可以跳过预处理，[直接运行评估](#评估已有服务分数)。

## 运行预处理示例

建议在独立的 Python 3.10 或更高版本环境中，从仓库根目录执行以下命令。

```sh
python -m pip install -r requirements.txt
python examples/make_demo.py raw/demo
python preprocess.py raw/demo --subset RE3-OB --out output
```

打开 `output/RE3-OB-1700000000/bins.csv` 可查看每个时间段的采样情况。示例保留 6 行指标、4 条日志和 3 个调用跨度（span）。诊断窗口的第一个时间箱内有 2 行指标、2 条日志、1 个完成的跨度。这个跨度在故障前开始，故障后 0.2 秒结束。恰好在第 15 秒完成的跨度归入第二个时间箱。

每个事件单独生成一个目录，以子集和故障注入时间命名。输出目录应位于输入目录之外。重复演示时请使用新的样例路径和输出路径，避免覆盖已有结果。

| 文件 | 内容 |
| --- | --- |
| `metrics.parquet` | 原始指标列，保留缺失值 |
| `logs.parquet` | 服务名、可选实例名、日志模板和可用标记 |
| `traces.parquet` | 服务名、调用链及跨度标识、父跨度标识、持续时间和结束时间 |
| `bins.csv` | 各模态每 15 秒的记录数，包括空时间箱 |
| `summary.json` | 注入时间、子集、分箱宽度、各模态保留的行数 |

三张 Parquet 表均包含 `window`、`bin`、`offset_us`、`source_row` 和 `timestamp_us`。原始行号和每个窗口的时间箱编号均从 0 开始。时间戳统一为 UTC 微秒。调用跨度的时间戳表示开始时间，相对偏移和分箱以结束时间为准。

相对故障注入时刻，参考窗口为 [−600, −30) 秒，诊断窗口为 [0, 180) 秒，分别包含 38 和 12 个时间箱。参考窗口中的跨度还需在窗口内开始。缺少日志或调用链文件时，不生成相应的 Parquet 文件，分箱计数留空，汇总值为 `null`。文件存在但窗口内没有记录时，计数为 0。

## 处理本地基准数据

请按原始提供方的条款自行获取 [RE2](https://huggingface.co/datasets/phamquiluan/RCAEval/tree/8b6c06a7a15bcecdbf70b611a13b789c5925dc17) 或 [RE3](https://zenodo.org/records/14590730) 数据。下载 RE2 后，按系统将事件目录分组。例如，将名称以 `re2ob_` 开头的事件目录放到 `raw/RE2/RE2-OB/` 下。将 `re2ss_` 和 `re2tt_` 开头的事件目录分别放到 `raw/RE2/RE2-SS/` 和 `raw/RE2/RE2-TT/` 下。使用 RE3 时，先解压所需子集的压缩包。

每次传入一个子集目录或单个事件目录。程序会递归查找 `inject_time.txt`，不读取根因标签。可选子集包括 RE2-OB、RE2-SS、RE2-TT、RE3-OB、RE3-SS 和 RE3-TT。

```sh
python preprocess.py raw/RE2/RE2-OB --subset RE2-OB --out output/re2
python preprocess.py raw/RE3/RE3-TT --subset RE3-TT --out output/re3
```

| 每个事件的输入 | RE2 | RE3 |
| --- | --- | --- |
| 注入时间，秒 | `inject_time.txt` | `inject_time.txt` |
| 指标，秒 | `metrics.parquet` | `simple_metrics.csv` |
| 日志，可选 | `logs.parquet`，秒 | `logs.csv`，纳秒 |
| 调用跨度，可选，微秒 | `traces.parquet` | `traces.csv` |

Online Boutique 的日志和调用链中，`frontendservice` 统一映射为 `frontend`。日志模板会保留能识别的诊断代码，例如 `HTTP 503` 和 `status=503`。程序将空消息以及匹配预设故障注入控制规则的消息标记为不可用。分箱计数包括窗口内所有保留行。模板仍可能含有敏感文本，请勿将原始文件或完整预处理结果直接提交到公开仓库。[公开样例](samples/README.zh-CN.md)已去除日志正文、模板、实例名和追踪标识。

## 评估已有服务分数

使用 Python 3.10 或更高版本，在仓库根目录运行评估工具。它只依赖 Python 标准库。

```sh
python evaluate.py examples/synthetic.json
```

[示例输入](examples/synthetic.json)是同一数据集的 JSON 数组。每个事件包含唯一标识 `id`、系统名称 `system`、根因服务 `root` 和服务分数字典 `scores`。分数为有限数值或 `null`，分数越高排名越靠前。根因缺分时保留其键，值设为 `null`，该事件各项指标均按零计算。

AC@k 衡量根因排在前 k 位的概率。Avg@5 是 AC@1 至 AC@5 的平均值，MRR 是根因排名倒数的平均值。并列时按各可能名次的期望计算。先在每个系统内对事件取平均，再对各系统等权平均。

以 `demo-2` 为例，`red` 和 `blue` 并列第一。根因服务 `red` 排第一和第二的概率各为一半，因此该事件对 AC@1 的贡献为 0.5，对 MRR 的贡献为 0.75。在 `demo-4` 中，根因服务的分数为 `null`，该事件仍计入分母，五项指标均按零计算。

| 合成示例 | AC@1 | AC@3 | AC@5 | Avg@5 | MRR |
| --- | ---: | ---: | ---: | ---: | ---: |
| 总体 | 0.375 | 0.500 | 0.750 | 0.575 | 0.500 |

## 运行测试

安装 [预处理依赖](requirements.txt) 后，在仓库根目录运行下列命令。[自动化测试](.github/workflows/tests.yml)也会在推送到 `main` 或针对 `main` 提交拉取请求时运行这两项检查。

```sh
python evaluation/verify_results.py
python -m unittest discover -s tests -v
```

## 发布计划与范围

| 内容 | 目前可用的材料 |
| --- | --- |
| 结果核对 | [排名汇总与复算程序](evaluation/README.zh-CN.md)和[五折统计](splits/README.zh-CN.md) |
| 观测数据 | [数据来源](samples/DATA_SOURCES.md)、[预处理代码](preprocess.py)和[12 个处理样例](samples/README.zh-CN.md) |
| 自有分数评估 | [排名评估工具](evaluate.py)和[合成输入](examples/synthetic.json) |
| 测试 | [单元测试](tests/)和[运行记录](https://github.com/Culaccin00/EviKAR/actions/workflows/tests.yml) |

我们计划在论文录用后，按适用的数据与软件许可要求补充完整实现、实验配置和复现说明。目前的材料可核对汇总指标，无法从原始观测数据重新生成论文中的预测。

EviKAR 代码暂未授予开源许可。RCAEval 数据样例适用[原始数据的许可条款与声明](samples/THIRD_PARTY_NOTICES.md)。
