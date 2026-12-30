# Data sources · 数据来源

[English guide](README.md) · [中文说明](README.zh-CN.md) · [Notices / 许可声明](THIRD_PARTY_NOTICES.md)

The samples derive from [RCAEval](https://github.com/phamquiluan/RCAEval). For each subset, sort the original `inject_time.txt` values numerically and take the first two. The [index](dataset_statistics.tsv) identifies those cases by subset and Unix second. Source folder names may contain fault labels, so the tables use injection times instead.

样例取自 RCAEval。将每个子集的 `inject_time.txt` 数值按升序排列，选取最早的两个事件。[索引](dataset_statistics.tsv)用子集与注入时间（Unix 秒）标识事件。原始目录名可能含有故障标签，样例表使用注入时间定位事件。

| Suite / 数据集 | Original files / 原始文件 | Version / 版本 | Terms / 许可 |
| --- | --- | --- | --- |
| RE2 | [Hugging Face](https://huggingface.co/datasets/phamquiluan/RCAEval/tree/8b6c06a7a15bcecdbf70b611a13b789c5925dc17) | `8b6c06a7a15bcecdbf70b611a13b789c5925dc17` | MIT |
| RE3 | [Zenodo](https://zenodo.org/records/14590730) | [10.5281/zenodo.14590730](https://doi.org/10.5281/zenodo.14590730) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

**RE2** · Use the `re2ob_`, `re2ss_` and `re2tt_` directories containing Parquet files. The [first Online Boutique case](https://huggingface.co/datasets/phamquiluan/RCAEval/tree/8b6c06a7a15bcecdbf70b611a13b789c5925dc17/re2ob_productcatalogservice_cpu_1) is the example in both guides. RE2 使用上述三个前缀的 Parquet 事件目录。两份指南以第一个 Online Boutique 事件为例。

**RE3** · Extract `RE3-OB.zip`, `RE3-SS.zip` and `RE3-TT.zip` from Zenodo. The input tables are `simple_metrics.csv`, `logs.csv` and `traces.csv` where present. RE3 使用 Zenodo 的三个原始压缩包，按各事件实际提供的表读取。

The DOI above identifies the upstream RCAEval data. These extracts have no separately assigned DOI in this distribution. 上述 DOI 指向原始 RCAEval 数据。本发布包未给派生样例另行分配 DOI。

## Citation · 引用

Luan Pham, Hongyu Zhang, Huong Ha, Flora Salim and Xiuzhen Zhang. [RCAEval: A Benchmark for Root Cause Analysis of Microservice Systems with Telemetry Data](https://arxiv.org/abs/2412.17015). Companion Proceedings of the ACM on Web Conference 2025, pp. 777–780.
