"""Diagnose unintended training sampling imbalance from observed class draws."""

from __future__ import annotations

import argparse
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "SamplerQuotaLens"
TAGLINE = "Diagnose unintended training sampling imbalance from observed class draws."


def _coverage(classes, distribution, draws, unique):
    """Expected occupied items after independent draws with equal weights within class."""
    if not isinstance(unique, dict) or unique.keys() - classes.keys():
        raise ValueError("unique_items must map known class IDs to counts")
    observed_total = 0
    for row in distribution:
        name = row["class"]
        size = classes[name]["count"]
        count = row["observed_draws"]
        if count and name not in unique:
            raise ValueError(f"unique_items missing sampled class: {name}")
        observed = integer(unique.get(name, 0), int(count > 0), min(count, size))
        per_item = row["expected_fraction"] / size
        occupied = 1.0 if per_item == 1 else -math.expm1(draws * math.log1p(-per_item))
        row.update(
            expected_unique_items=float(format(size * occupied, ".14g")),
            observed_unique_items=observed,
            repeat_draws=count - observed,
            coverage_fraction=observed / size,
        )
        observed_total += observed
    return observed_total


def analyze(data, base_dir):
    import random
    from collections import Counter

    c = data["classes"]
    o = data["observed"]
    limit = num(data["max_tv"])
    if (
        not isinstance(c, dict)
        or not c
        or not isinstance(o, dict)
        or set(o) - set(c)
        or not 0 <= limit <= 1
    ):
        raise ValueError("invalid class inventory or threshold")
    keys = sorted(c)
    masses = []
    for k in keys:
        n = integer(c[k]["count"], 1, 10**12)
        weight = c[k]["weight"]
        if not k or num(weight) < 0:
            raise ValueError("invalid class")
        # Preserve exact integers and the decimal representation of parsed weights.
        masses.append(n * Fraction(str(weight)))
    total = sum(masses)
    counts = [integer(o.get(k, 0), 0, 10**12) for k in keys]
    draws = sum(counts)
    if not 0 < total <= sys.float_info.max or draws <= 0:
        raise ValueError("need finite positive mass and draws")
    # Put both distributions over the same denominator. Rounding each
    # probability before subtracting can push an exact tie above max_tv.
    distance = sum(abs(m * draws - n * total) for m, n in zip(masses, counts, strict=True))
    tv = float(distance / (2 * total * draws))
    detail = []
    impossible = []
    for k, mass, n in zip(keys, masses, counts, strict=True):
        pr = float(mass / total)
        e = draws * pr
        variance = draws * pr * (1 - pr)
        if not mass and n:
            impossible.append(k)
        detail.append(
            {
                "class": k,
                "expected_fraction": pr,
                "observed_fraction": n / draws,
                "expected_draws": e,
                "observed_draws": n,
                "standardized_residual": (n - e) / math.sqrt(variance) if variance > 0 else None,
            }
        )
    sim_n = integer(data.get("simulate_draws", 0), 0, 100000)
    seed = integer(data.get("seed", 0), 0, 2**32 - 1)
    sim = {}
    if sim_n:
        weights = [float(mass) for mass in masses]
        sim = Counter(random.Random(seed).choices(keys, weights=weights, k=sim_n))
    result = report(
        tv <= limit and not impossible,
        {
            "draws": draws,
            "classes": len(keys),
            "total_variation": tv,
            "impossible_classes": len(impossible),
        },
        {
            "distribution": detail,
            "impossible": impossible,
            "simulation": {k: sim.get(k, 0) for k in keys},
            "simulation_draws": sim_n,
        },
    )
    if "unique_items" in data:
        unique = _coverage(c, detail, draws, data["unique_items"])
        result["summary"].update(unique_items=unique, repeat_draws=draws - unique)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
