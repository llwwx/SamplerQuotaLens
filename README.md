# SamplerQuotaLens

**Diagnose unintended training sampling imbalance from observed class draws.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Compute expected class mass under per-item weights, compare observed class draw frequencies with total variation and per-class standardized residuals. Optional seeded reference simulation for an exact categorical sampler.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
samplerquotalens examples/clean.json
samplerquotalens examples/flagged.json --json
```

Or run without installing: `python samplerquotalens.py examples/clean.json`.

## Input contract

classes: name -> {count positive integer,weight per item >=0}; observed: map name to nonnegative integer draws; max_tv in [0,1]; optional simulate_draws<=100000 and seed. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from samplerquotalens import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
draws: 100
classes: 2
total_variation: 0.010000000000000009
impossible_classes: 0
exit: 0
```
### Flagged fixture

```text
draws: 100
classes: 2
total_variation: 0.44999999999999996
impossible_classes: 0
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Assumes sampling with replacement and constant weights. Residuals descriptive, not independent hypothesis tests. Simulation is reference, not proof of actual sampler behavior.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.

## Related API

[PyTorch WeightedRandomSampler](https://docs.pytorch.org/docs/stable/data.html). A sampler executes draws; this package checks exported empirical class draws against per-sample weight mass.
