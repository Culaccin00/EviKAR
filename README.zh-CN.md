# EviKAR

[English](README.md)

**微服务根因定位 · 研究预览版**

本仓库提供两个独立工具。预处理工具将 [RCAEval](https://github.com/phamquiluan/RCAEval) 的指标、日志和调用链转换为时间对齐的数据表。评估工具根据外部提供的候选服务分数计算排名指标。预览版未提供定位模型和分数生成代码。两个示例均使用合成数据，可以分别运行。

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

Online Boutique 的日志和调用链中，`frontendservice` 统一映射为 `frontend`。日志模板会保留能识别的诊断代码，例如 `HTTP 503` 和 `status=503`。程序将空消息以及匹配预设故障注入控制规则的消息标记为不可用。分箱计数包括窗口内所有保留行。模板仍可能含有敏感文本，请勿将真实原始数据或处理结果直接提交到公开仓库。

## 评估已有服务分数

评估工具只依赖 Python 标准库。完整测试还会运行预处理代码，需要先安装上述依赖。

```sh
python evaluate.py examples/synthetic.json
python -m unittest discover -s tests
```

[示例输入](examples/synthetic.json)是同一数据集的 JSON 数组。每个事件包含唯一标识 `id`、系统名称 `system`、根因服务 `root` 和服务分数字典 `scores`。分数为有限数值或 `null`，分数越高排名越靠前。根因缺分时保留其键，值设为 `null`，该事件各项指标均按零计算。

并列时按各可能名次的期望计算。例如，两项并列第一时，根因对 AC@1 和 MRR 的贡献分别为 0.5 和 0.75。Avg@5 是 AC@1 至 AC@5 的平均值。先在系统内对事件取平均，再对系统等权平均。

| 合成示例 | AC@1 | AC@3 | AC@5 | Avg@5 | MRR |
| --- | ---: | ---: | ---: | ---: | ---: |
| 总体 | 0.375 | 0.500 | 0.750 | 0.575 | 0.500 |

## 范围与权利说明

预览版未提供基准数据、训练参数和实验结果，无法单独复现整篇论文。暂未授予开源许可，相关权利由各权利人保留。
