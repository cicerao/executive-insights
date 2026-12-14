"""The consistency check.

Some numbers appear on more than one panel. Each panel's data file is written by its own code path, so this
check reads the finished files back and compares every shared number. If two panels disagree, the build
fails before anyone sees them, and the result of the check is shown on every panel.
"""

from __future__ import annotations

import json
from pathlib import Path

TOLERANCE = 0.05  # tons, dollars, or percentage points; values are rounded when written


def _load(data_dir: Path, name: str) -> dict:
    return json.loads((data_dir / f"{name}.json").read_text())


def shared_numbers(data_dir: Path) -> list[dict]:
    ex = _load(data_dir, "executive")
    wk = _load(data_dir, "weekly")
    ops = _load(data_dir, "operations")
    cost = _load(data_dir, "cost")
    mnt = _load(data_dir, "maintenance")
    log = _load(data_dir, "logistics")
    brief = _load(data_dir, "brief")
    drv = _load(data_dir, "drivers")
    rows = [dict(zip(ops["columns"], r)) for r in ops["rows"]]

    last, prior = wk["week"], wk["prior_week"]
    ops_last = [r for r in rows if r["week"] == last]
    ops_prior = [r for r in rows if r["week"] == prior]

    def ops_sum(rs, col):
        return round(sum(r[col] for r in rs), 1)

    checks = [
        ("Harvest last week", [("summary", ex["kpis"]["harvest"]["value"]), ("what changed", wk["total"]["current"]),
                               ("operations", ops_sum(ops_last, "harvested_tons")), ("logistics", log["delivered"]["harvested"])]),
        ("Harvest the week before", [("summary", ex["kpis"]["harvest"]["prior"]), ("what changed", wk["total"]["prior"]),
                                     ("operations", ops_sum(ops_prior, "harvested_tons"))]),
        ("Target last week", [("summary", ex["kpis"]["harvest"]["target"]), ("operations", ops_sum(ops_last, "target_tons"))]),
        ("Gap to target last week", [("summary", round(ex["kpis"]["harvest"]["value"] - ex["kpis"]["harvest"]["target"], 1)),
                                     ("what changed", wk["decomposition"]["total"]["gap"]), ("brief", brief["gap"])]),
        ("Delivered last week", [("summary", ex["kpis"]["delivered"]["value"]), ("logistics", log["delivered"]["value"]),
                                 ("operations", ops_sum(ops_last, "delivered_tons"))]),
        ("Cost per ton last week", [("summary", ex["kpis"]["cost_per_ton"]["value"]), ("cost", cost["total"]["cpt"]),
                                    ("operations", round(sum(r["cost"] for r in ops_last) / sum(r["harvested_tons"] for r in ops_last), 2))]),
        ("Machine availability last week, points", [("summary", round(ex["kpis"]["availability"]["value"] * 100, 2)),
                                                    ("maintenance", round(mnt["availability"]["value"] * 100, 2)),
                                                    ("operations", round(sum(r["worked_hours"] for r in ops_last) / sum(r["available_hours"] for r in ops_last) * 100, 2))]),
        ("Harvest year to date", [("brief", brief["ytd_actual"]), ("drivers", drv["baseline"]["ytd_actual"]),
                                  ("operations", ops_sum([r for r in rows if r["week"] >= "2026-01-01"], "harvested_tons"))]),
    ]
    for site in sorted({r["site"] for r in ops_last}):
        checks.append((f"Harvest last week, {site}", [
            ("summary", next(s["harvested"] for s in ex["by_site"] if s["site"] == site)),
            ("what changed", next(b["current"] for b in wk["bridge"] if b["site"] == site)),
            ("operations", ops_sum([r for r in ops_last if r["site"] == site], "harvested_tons")),
        ]))
        checks.append((f"Machine availability last week, {site}, points", [
            ("summary", round(next(s["availability"] for s in ex["by_site"] if s["site"] == site) * 100, 2)),
            ("maintenance", round(next(s["availability"] for s in mnt["by_site"] if s["site"] == site) * 100, 2)),
        ]))

    out = []
    for name, values in checks:
        nums = [v for _, v in values]
        ok = max(nums) - min(nums) <= TOLERANCE
        out.append({"name": name, "ok": ok, "values": {panel: v for panel, v in values}})
    return out


def run(data_dir: Path) -> dict:
    results = shared_numbers(data_dir)
    return {"checked": len(results), "failed": [r for r in results if not r["ok"]], "results": results}
