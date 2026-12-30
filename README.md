<div align="center">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/SamplerQuotaLens/actions/workflows/ci.yml)

<img src="assets/banner.svg" alt="SamplerQuotaLens · Eight draws, five distinct items" width="100%">

**Compare class frequencies with a weighted sampling plan and count repeated draws hiding inside a balanced batch.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

## One-minute demo

Each class accounts for four draws. The rare class keeps repeating the same item. The sampler passes its class-mass check, yet only five different items appear in eight draws.

From the checkout with Python 3.11 or later

```bash
python samplerquotalens.py examples/repeats.json --json
```

[Input](examples/repeats.json) → [Full report](examples/repeats.report.json) · `PASS` · exit `0`.

<img src="assets/concept.svg" alt="Both classes receive four draws. The rare class contributes only one distinct item, so three of its draws repeat." width="100%">

> Review unique_items as well as total_variation. A perfect class split can still expose the model to the same rare item repeatedly.

<details>
<summary>Inspect the JSON example</summary>

Reported `summary`

```json
{"draws":8,"classes":2,"total_variation":0.0,"impossible_classes":0,"unique_items":5,"repeat_draws":3}
```

</details>

## Reading distinct-item coverage

Supply `unique_items` as counts of distinct item IDs per sampled class. An undrawn class may be omitted. Each count must fit both its class inventory and its observed draws. `repeat_draws` counts occurrences beyond the first for each item. `coverage_fraction` divides observed distinct items by the class inventory.

For class probability `p`, inventory size `N` and total draws `D`, the expected number of distinct items is `N × (1 − (1 − p/N)^D)`. This assumes equal within-class weights and independent draws with replacement. Coverage is descriptive. The decision still uses total variation and impossible draws.

## Why SamplerQuotaLens?

- Rare examples receive the wrong weight.
- Class counts distort sampling mass.
- A draw histogram drifts from expectation.

## How it works

Multiply the item count by the per-item weight for each class. Compare the resulting distribution with the observed draw frequencies using total variation (TV). Standardized residuals locate class-level deviations. The optional simulation draws from this distribution with a fixed seed.

The `max_tv` limit is inclusive. For example, expected counts in a `3:2` ratio and observed draws in a `4:1` ratio give TV `1/5`. A limit of `0.2` passes, while `0.19999999999999998` triggers review. The calculation uses fractions based on the decimal form of each parsed weight and converts TV to a float once for reporting and comparison. Drawing from a zero-weight class always triggers review.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python samplerquotalens.py examples/clean.json
python -m pip install .
samplerquotalens examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
samplerquotalens examples/flagged.json
```

<img src="assets/demo.svg" alt="SamplerQuotaLens terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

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

Expected summary

```json
{
  "draws": 52,
  "classes": 2,
  "total_variation": 0.4807692307692308,
  "impossible_classes": 0
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
samplerquotalens examples/clean.json --json > report.json
```

## Input and output

classes: name -> {count positive integer,weight per item >=0}; observed: map name to nonnegative integer draws; max_tv in [0,1]; optional simulate_draws<=100000 and seed.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `classes` | object (2) | object (2) |
| `observed` | object (2) | object (2) |
| `max_tv` | `0.1` | `0.1` |
| `simulate_draws` | `1000` | `1000` |
| `seed` | `42` | `42` |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `draws` | `100` | `100` |
| `classes` | `2` | `2` |
| `total_variation` | `0.01` | `0.45` |
| `impossible_classes` | `0` | `0` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
samplerquotalens [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Assumes sampling with replacement and constant weights. Residuals descriptive, not independent hypothesis tests. Simulation is reference, not proof of actual sampler behavior.

## Related API

[PyTorch WeightedRandomSampler](https://docs.pytorch.org/docs/stable/data.html). A sampler executes draws; this package checks exported empirical class draws against per-sample weight mass.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
