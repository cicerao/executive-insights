"""Build the data behind every panel.

python -m pipeline.build

Writes one JSON file per panel into site/data, then reads them back to check the numbers they share and the
numbers their narratives say. Exits with an error if either check fails.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import consistency, guard, narrative
from .generate import generate

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "site" / "data"
CONTENT = ROOT / "content" / "panels.yaml"

ANOMALY_Z = 2.5
BASELINE_WEEKS = 12


def r1(x: float) -> float:
    return round(float(x), 1)


def site_week(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["week", "site"], as_index=False)[
        ["target_tons", "harvested_tons", "delivered_tons", "available_hours", "worked_hours", "cost"]
    ].sum()
    g["availability"] = g["worked_hours"] / g["available_hours"]
    g["cpt"] = g["cost"] / g["harvested_tons"]
    return g


def total_week(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("week", as_index=False)[
        ["target_tons", "harvested_tons", "delivered_tons", "available_hours", "worked_hours", "cost"]
    ].sum()
    g["availability"] = g["worked_hours"] / g["available_hours"]
    g["cpt"] = g["cost"] / g["harvested_tons"]
    return g


def anomalies(sw: pd.DataFrame, last: str) -> list[dict]:
    out = []
    weeks = sorted(sw["week"].unique())
    base_weeks = weeks[-(BASELINE_WEEKS + 1):-1]
    for site, g in sw.groupby("site"):
        base = g[g["week"].isin(base_weeks)]
        now = g[g["week"] == last].iloc[0]
        for metric, col in [("availability", "availability"), ("cost_per_ton", "cpt"), ("harvest", "harvested_tons")]:
            mean, sd = base[col].mean(), base[col].std()
            z = (now[col] - mean) / sd if sd else 0.0
            if abs(z) >= ANOMALY_Z:
                out.append({"site": site, "metric": metric, "value": float(now[col]), "mean": float(mean), "z": round(float(z), 1)})
    return sorted(out, key=lambda a: -abs(a["z"]))


def write(name: str, payload: dict) -> None:
    (DATA / f"{name}.json").write_text(json.dumps(payload, separators=(",", ":")))


def build() -> dict:
    DATA.mkdir(parents=True, exist_ok=True)
    content = yaml.safe_load(CONTENT.read_text())
    df = generate()
    sw, tw = site_week(df), total_week(df)
    weeks = sorted(tw["week"].unique())
    last, prior = weeks[-1], weeks[-2]
    t_last = tw[tw["week"] == last].iloc[0]
    t_prior = tw[tw["week"] == prior].iloc[0]
    avg8 = tw[tw["week"].isin(weeks[-9:-1])]
    s_last = sw[sw["week"] == last].copy()
    s_prior = sw[sw["week"] == prior].set_index("site")
    s_last["gap"] = s_last["harvested_tons"] - s_last["target_tons"]

    narratives: list[tuple[str, dict]] = []

    # Executive summary.
    worst = s_last.sort_values("gap").iloc[0]
    driver = {"site": worst["site"], "gap": worst["gap"], "availability": worst["availability"]}
    h_text, h_facts = narrative.harvest_sentence(t_last["harvested_tons"], t_last["target_tons"], t_prior["harvested_tons"], driver)
    low = s_last.sort_values("availability").iloc[0]
    a_text, a_facts = narrative.availability_sentence(
        t_last["availability"], avg8["worked_hours"].sum() / avg8["available_hours"].sum(),
        {"site": low["site"], "availability": low["availability"]})
    high = s_last.sort_values("cpt", ascending=False).iloc[0]
    c_avg = avg8["cost"].sum() / avg8["harvested_tons"].sum()
    c_text, c_facts = narrative.cost_sentence(t_last["cpt"], c_avg, {"site": high["site"], "cpt": high["cpt"]})
    d_text, d_facts = narrative.delivery_sentence(t_last["delivered_tons"], t_last["harvested_tons"])
    narratives += [(h_text, h_facts), (a_text, a_facts), (c_text, c_facts), (d_text, d_facts)]

    flags = anomalies(sw, last)
    flagged = {(a["site"], a["metric"]) for a in flags}

    trend = tw[tw["week"].isin(weeks[-26:])]
    executive = {
        "week": last,
        "kpis": {
            "harvest": {"value": r1(t_last["harvested_tons"]), "target": r1(t_last["target_tons"]), "prior": r1(t_prior["harvested_tons"]),
                        "text": h_text, "status": "off" if t_last["harvested_tons"] < 0.95 * t_last["target_tons"] else "on"},
            "availability": {"value": round(float(t_last["availability"]), 4), "usual": round(float(avg8["worked_hours"].sum() / avg8["available_hours"].sum()), 4),
                             "text": a_text, "status": "off" if any(m == "availability" for _, m in flagged) else "on"},
            "cost_per_ton": {"value": round(float(t_last["cpt"]), 2), "usual": round(float(c_avg), 2),
                             "text": c_text, "status": "off" if any(m == "cost_per_ton" for _, m in flagged) else "on"},
            "delivered": {"value": r1(t_last["delivered_tons"]), "harvested": r1(t_last["harvested_tons"]), "text": d_text, "status": "on"},
        },
        "trend": [{"week": w, "harvested": r1(h), "target": r1(t)} for w, h, t in trend[["week", "harvested_tons", "target_tons"]].itertuples(index=False)],
        "by_site": [{"site": s, "harvested": r1(h), "target": r1(t), "availability": round(float(a), 4), "cpt": round(float(c), 2),
                     "flag": any(fs == s for fs, _ in flagged)}
                    for s, h, t, a, c in s_last[["site", "harvested_tons", "target_tons", "availability", "cpt"]].itertuples(index=False)],
        "flags": len(flags),
    }

    # What changed this week.
    bridge = []
    for s in s_last.itertuples():
        p = s_prior.loc[s.site]
        bridge.append({"site": s.site, "prior": r1(p["harvested_tons"]), "current": r1(s.harvested_tons), "change": r1(s.harvested_tons - p["harvested_tons"])})
    bridge.sort(key=lambda b: b["change"])
    flag_items = []
    for a in flags:
        text, facts = narrative.anomaly_sentence(a)
        narratives.append((text, facts))
        flag_items.append({**a, "text": text})
    change = t_last["harvested_tons"] - t_prior["harvested_tons"]
    biggest = bridge[0] if change < 0 else bridge[-1]
    rest = change - biggest["change"]
    w_facts = {"change": guard.fmt_tons(abs(change)), "site_change": guard.fmt_tons(abs(biggest["change"])),
               "rest": guard.fmt_tons(abs(rest)), "others": str(len(bridge) - 1)}
    w_text = (f"Total harvest went {'down' if change < 0 else 'up'} {w_facts['change']} from the week before. "
              f"{biggest['site']} alone went {'down' if biggest['change'] < 0 else 'up'} {w_facts['site_change']}, "
              f"and the other {w_facts['others']} sites together went {'down' if rest < 0 else 'up'} {w_facts['rest']}.")
    narratives.append((w_text, w_facts))
    weekly = {
        "week": last, "prior_week": prior,
        "total": {"prior": r1(t_prior["harvested_tons"]), "current": r1(t_last["harvested_tons"]), "change": r1(change)},
        "headline": w_text,
        "summary": [h_text, a_text, c_text],
        "bridge": bridge,
        "flags": flag_items,
    }

    # Operations: weekly rows per stand, rounded once here, so every panel reads the same values.
    ops_rows = df.copy()
    for c in ["target_tons", "harvested_tons", "delivered_tons", "worked_hours"]:
        ops_rows[c] = ops_rows[c].round(1)
    operations = {
        "weeks": weeks,
        "sites": {site: sorted(g["stand"].unique().tolist()) for site, g in df.groupby("site")},
        # Columns once, then one array per row: the file stays small enough to open fast in the field.
        "columns": list(ops_rows.columns),
        "rows": ops_rows.values.tolist(),
    }

    # The guard: every number each narrative says must come from its own facts.
    guard_failures = []
    for text, facts in narratives:
        bad = guard.check(text, facts)
        if bad:
            guard_failures.append({"text": text, "unexplained": bad})

    write("executive", executive)
    write("weekly", weekly)
    write("operations", operations)
    write("catalog", content)

    # Sums for the shared numbers come from the rounded operations rows, as any reader of that panel would see them.
    # The executive and weekly totals are rounded from unrounded sums, so a small tolerance applies.
    checks = consistency.run(DATA)
    status = {
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "week": last,
        "shared_numbers_checked": checks["checked"],
        "shared_numbers_failed": len(checks["failed"]),
        "narratives_checked": len(narratives),
        "narratives_failed": len(guard_failures),
        "details": checks["results"],
    }
    write("status", status)
    return {"status": status, "guard_failures": guard_failures, "consistency_failures": checks["failed"]}


def main() -> int:
    out = build()
    s = out["status"]
    print(f"week {s['week']}: {s['shared_numbers_checked']} shared numbers checked, {s['shared_numbers_failed']} failed; "
          f"{s['narratives_checked']} narratives checked, {s['narratives_failed']} failed")
    for f in out["consistency_failures"]:
        print("MISMATCH", f["name"], f["values"])
    for f in out["guard_failures"]:
        print("UNEXPLAINED NUMBER", f["unexplained"], "in:", f["text"])
    return 1 if out["consistency_failures"] or out["guard_failures"] else 0


if __name__ == "__main__":
    sys.exit(main())
