<div align="center">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/SamplerQuotaLens/actions/workflows/ci.yml)

<img src="assets/banner.zh-CN.svg" alt="SamplerQuotaLens · 抽了八次，只见到五个样本" width="100%">

**核对加权采样的类别比例，结合去重计数找出均衡批次里重复抽到的样本。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

## 一分钟试跑

两类都抽中 4 次，但稀有类始终重复同一个样本。类别比例通过检查，8 次抽样实际只覆盖 5 个不同样本。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python samplerquotalens.py examples/repeats.json --json
```

[输入](examples/repeats.json) → [完整报告](examples/repeats.report.json)，`PASS`，退出码 `0`。

<img src="assets/concept.zh-CN.svg" alt="两个类别各抽取四次，稀有类却只出现一个不同的样本，另外三次都是重复抽取。" width="100%">

> 同时查看 unique_items 和 total_variation。类别占比完全符合预期，模型仍可能反复看到同一个稀有样本。

<details>
<summary>查看 JSON 示例</summary>

报告中的 `summary`

```json
{"draws":8,"classes":2,"total_variation":0.0,"impossible_classes":0,"unique_items":5,"repeat_draws":3}
```

</details>

## 如何解读样本覆盖率

用 `unique_items` 填写各个已抽中类别内不同样本 ID 的数量。没有被抽中的类别可以省略。计数不能超过该类库存或实际抽样次数。`repeat_draws` 统计每个样本首次出现之后的重复次数。`coverage_fraction` 是实际覆盖的样本数除以类别库存。

若类别概率为 `p`，库存为 `N`，全局抽样次数为 `D`，则不同样本数的期望为 `N × (1 − (1 − p/N)^D)`。公式假设类内等权、独立且有放回。覆盖情况用于解释，判定仍按总变差和不可能的抽样执行。

## 为什么用 SamplerQuotaLens

- 少数类样本权重有误。
- 类别规模改变采样概率。
- 实际抽样频率偏离理论值。

## 工作原理

将每类的样本数乘以单样本权重，再归一化得到理论概率。用总变差衡量整体偏差，用标准化残差定位各类偏差。还可按同一概率分布运行带种子的参考模拟。

总变差（TV）等于 `max_tv` 时允许通过。例如，理论比例为 `3:2`、实测抽中次数比例为 `4:1` 时，总变差恰好是 `1/5`。阈值设为 `0.2` 时通过，设为 `0.19999999999999998` 时触发复核。程序根据解析后权重的十进制表示构造分数，仅在报告和比较时将总变差转为浮点数。只要有零权重类别被抽中，就必须复核。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python samplerquotalens.py examples/clean.json
python -m pip install .
samplerquotalens examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
samplerquotalens examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="SamplerQuotaLens 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from samplerquotalens import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["observed"]["rare"] = 1
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "draws": 52,
  "classes": 2,
  "total_variation": 0.4807692307692308,
  "impossible_classes": 0
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
samplerquotalens examples/clean.json --json > report.json
```

## 输入与输出

`classes` 按类名提供正整数 `count` 和非负的单样本 `weight`。`observed` 记录非负整数抽中次数，`max_tv` 在 [0, 1] 内。可用 `simulate_draws` 指定最多 100,000 次参考抽样，用 `seed` 固定随机种子。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `classes` | 对象 (2) | 对象 (2) |
| `observed` | 对象 (2) | 对象 (2) |
| `max_tv` | `0.1` | `0.1` |
| `simulate_draws` | `1000` | `1000` |
| `seed` | `42` | `42` |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `draws` | `100` | `100` |
| `classes` | `2` | `2` |
| `total_variation` | `0.01` | `0.45` |
| `impossible_classes` | `0` | `0` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
samplerquotalens [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

模型假设固定权重、有放回抽样。标准化残差只描述偏差，各类别不能视为独立的假设检验。参考模拟也无法证明实际采样器如何工作。

## 相关接口

[PyTorch WeightedRandomSampler](https://docs.pytorch.org/docs/stable/data.html) 按样本权重执行抽样。SamplerQuotaLens 使用导出的各类别抽中次数，核对实际频率与单样本权重推导出的类别概率。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
