"""The consistency check.

Some numbers appear on more than one panel. Each panel's data file is written by its own code path, so this
check reads the finished files back and compares every shared number. If two panels disagree, the build
fails before anyone sees them, and the result of the check is shown on every panel.
"""

from __future__ import annotations

import json
from pathlib import Path

TOLERANCE = 0.05  # tons or dollars; values are rounded to one decimal when written


def _load(data_dir: Path, name: str) -> dict:
    return json.loads((data_dir / f"{name}.json").read_text())


def shared_numbers(data_dir: Path) -> list[dict]:
    ex = _load(data_dir, "executive")
    wk = _load(data_dir, "weekly")
    ops = _load(data_dir, "operations")
    ops["rows"] = [dict(zip(ops["columns"], r)) for r in ops["rows"]]

    last, prior = wk["week"], wk["prior_week"]
    ops_last = [r for r in ops["rows"] if r["week"] == last]
    ops_prior = [r for r in ops["rows"] if r["week"] == prior]

    def ops_sum(rows, col):
        return round(sum(r[col] for r in rows), 1)

    checks = [
        ("Harvest last week", [
            ("executive", ex["kpis"]["harvest"]["value"]),
            ("weekly", wk["total"]["current"]),
            ("operations", ops_sum(ops_last, "harvested_tons")),
        ]),
        ("Harvest the week before", [
            ("executive", ex["kpis"]["harvest"]["prior"]),
            ("weekly", wk["total"]["prior"]),
            ("operations", ops_sum(ops_prior, "harvested_tons")),
        ]),
        ("Target last week", [
            ("executive", ex["kpis"]["harvest"]["target"]),
            ("operations", ops_sum(ops_last, "target_tons")),
        ]),
        ("Delivered last week", [
            ("executive", ex["kpis"]["delivered"]["value"]),
            ("operations", ops_sum(ops_last, "delivered_tons")),
        ]),
    ]
    for site in sorted({r["site"] for r in ops_last}):
        checks.append((f"Harvest last week, {site}", [
            ("executive", next(s["harvested"] for s in ex["by_site"] if s["site"] == site)),
            ("weekly", next(b["current"] for b in wk["bridge"] if b["site"] == site)),
            ("operations", ops_sum([r for r in ops_last if r["site"] == site], "harvested_tons")),
        ]))

    out = []
    for name, values in checks:
        nums = [v for _, v in values]
        ok = max(nums) - min(nums) <= TOLERANCE
        out.append({"name": name, "ok": ok, "values": {panel: v for panel, v in values}})
    return out


def run(data_dir: Path) -> dict:
    results = shared_numbers(data_dir)
    return {
        "checked": len(results),
        "failed": [r for r in results if not r["ok"]],
        "results": results,
    }
