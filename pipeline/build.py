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
from .generate import CAUSES, COST_PARTS, PLANNED_AVAILABILITY, generate, stand_shapes

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "site" / "data"
CONTENT = ROOT / "content"

ANOMALY_Z = 2.5
BASELINE_WEEKS = 12
TREND_WEEKS = 26
SUMS = ["target_tons", "harvested_tons", "delivered_tons", "available_hours", "worked_hours", "cost"] \
    + [f"dt_{c}" for c in CAUSES] + [f"cost_{p}" for p in COST_PARTS]


def r1(x: float) -> float:
    return round(float(x), 1)


def r2(x: float) -> float:
    return round(float(x), 2)


def r4(x: float) -> float:
    return round(float(x), 4)


def add_ratios(g: pd.DataFrame) -> pd.DataFrame:
    g["availability"] = g["worked_hours"] / g["available_hours"]
    g["cpt"] = g["cost"] / g["harvested_tons"]
    return g


def site_week(df: pd.DataFrame) -> pd.DataFrame:
    return add_ratios(df.groupby(["week", "site"], as_index=False)[SUMS].sum())


def total_week(df: pd.DataFrame) -> pd.DataFrame:
    return add_ratios(df.groupby("week", as_index=False)[SUMS].sum())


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


def decompose(g: pd.DataFrame) -> dict:
    """Split harvest minus target into an availability effect and a productivity effect.

    Target assumes the planned availability and the planned tons per worked hour. The two effects add up to the
    gap exactly: availability effect = planned hours lost or gained at planned productivity; productivity effect =
    hours actually worked times the difference between actual and planned tons per hour.
    """
    avail_h, worked, target, harvested = (g[c].sum() for c in ["available_hours", "worked_hours", "target_tons", "harvested_tons"])
    p_plan = target / (avail_h * PLANNED_AVAILABILITY)
    avail_effect = (worked - avail_h * PLANNED_AVAILABILITY) * p_plan
    prod_effect = harvested - worked * p_plan
    return {"gap": r1(harvested - target), "availability_effect": r1(avail_effect), "productivity_effect": r1(prod_effect)}


def ols(x: np.ndarray, y: np.ndarray) -> tuple[float, float, float]:
    """Intercept, slope, and R squared of a straight line fit."""
    slope, intercept = np.polyfit(x, y, 1)
    pred = intercept + slope * x
    ss_res, ss_tot = ((y - pred) ** 2).sum(), ((y - y.mean()) ** 2).sum()
    return float(intercept), float(slope), float(1 - ss_res / ss_tot) if ss_tot else 0.0


def write(name: str, payload: dict) -> None:
    (DATA / f"{name}.json").write_text(json.dumps(payload, separators=(",", ":")))


def load_yaml(name: str):
    return yaml.safe_load((CONTENT / f"{name}.yaml").read_text())


def build() -> dict:
    DATA.mkdir(parents=True, exist_ok=True)
    panels = load_yaml("panels")
    events = load_yaml("events")
    decisions = load_yaml("decisions")
    sources = load_yaml("sources")

    df = generate()
    sw, tw = site_week(df), total_week(df)
    weeks = sorted(tw["week"].unique())
    last, prior = weeks[-1], weeks[-2]
    t_last, t_prior = tw[tw["week"] == last].iloc[0], tw[tw["week"] == prior].iloc[0]
    avg8 = tw[tw["week"].isin(weeks[-9:-1])]
    s_last = sw[sw["week"] == last].copy()
    s_prior = sw[sw["week"] == prior].set_index("site")
    s_last["gap"] = s_last["harvested_tons"] - s_last["target_tons"]
    sites = sorted(s_last["site"])
    trend_weeks = weeks[-TREND_WEEKS:]
    narratives: list[tuple[str, dict]] = []

    def say(pair):
        narratives.append(pair)
        return pair[0]

    # ---------------- Executive summary ----------------
    worst = s_last.sort_values("gap").iloc[0]
    h_text = say(narrative.harvest_sentence(t_last["harvested_tons"], t_last["target_tons"], t_prior["harvested_tons"],
                                            {"site": worst["site"], "gap": worst["gap"], "availability": worst["availability"]}))
    usual_avail = avg8["worked_hours"].sum() / avg8["available_hours"].sum()
    low = s_last.sort_values("availability").iloc[0]
    a_text = say(narrative.availability_sentence(t_last["availability"], usual_avail, {"site": low["site"], "availability": low["availability"]}))
    usual_cpt = avg8["cost"].sum() / avg8["harvested_tons"].sum()
    high = s_last.sort_values("cpt", ascending=False).iloc[0]
    c_text = say(narrative.cost_sentence(t_last["cpt"], usual_cpt, {"site": high["site"], "cpt": high["cpt"]}))
    d_text = say(narrative.delivery_sentence(t_last["delivered_tons"], t_last["harvested_tons"]))

    flags = anomalies(sw, last)
    flagged = {(a["site"], a["metric"]) for a in flags}

    # Same week last year: 52 weeks back.
    week_index = {w: i for i, w in enumerate(weeks)}

    def last_year(w):
        i = week_index[w] - 52
        return weeks[i] if i >= 0 else None

    tw_idx = tw.set_index("week")
    trend = []
    for w in trend_weeks:
        ly = last_year(w)
        trend.append({"week": w, "harvested": r1(tw_idx.loc[w, "harvested_tons"]), "target": r1(tw_idx.loc[w, "target_tons"]),
                      "last_year": r1(tw_idx.loc[ly, "harvested_tons"]) if ly else None})
    yoy_text = say(narrative.yoy_sentence(t_last["harvested_tons"], tw_idx.loc[last_year(last), "harvested_tons"]))

    executive = {
        "week": last,
        "kpis": {
            "harvest": {"value": r1(t_last["harvested_tons"]), "target": r1(t_last["target_tons"]), "prior": r1(t_prior["harvested_tons"]),
                        "text": h_text, "status": "off" if t_last["harvested_tons"] < 0.95 * t_last["target_tons"] else "on"},
            "availability": {"value": r4(t_last["availability"]), "usual": r4(usual_avail), "text": a_text,
                             "status": "off" if any(m == "availability" for _, m in flagged) else "on"},
            "cost_per_ton": {"value": r2(t_last["cpt"]), "usual": r2(usual_cpt), "text": c_text,
                             "status": "off" if any(m == "cost_per_ton" for _, m in flagged) else "on"},
            "delivered": {"value": r1(t_last["delivered_tons"]), "harvested": r1(t_last["harvested_tons"]), "text": d_text, "status": "on"},
        },
        "yoy": yoy_text,
        "trend": trend,
        "by_site": [{"site": r.site, "harvested": r1(r.harvested_tons), "target": r1(r.target_tons), "availability": r4(r.availability),
                     "cpt": r2(r.cpt), "flag": any(fs == r.site for fs, _ in flagged)} for r in s_last.itertuples()],
        "flags": len(flags),
    }

    # ---------------- What changed this week ----------------
    bridge = []
    for s in s_last.itertuples():
        p = s_prior.loc[s.site]
        bridge.append({"site": s.site, "prior": r1(p["harvested_tons"]), "current": r1(s.harvested_tons), "change": r1(s.harvested_tons - p["harvested_tons"])})
    bridge.sort(key=lambda b: b["change"])
    flag_items = [{**a, "text": say(narrative.anomaly_sentence(a))} for a in flags]
    change = t_last["harvested_tons"] - t_prior["harvested_tons"]
    biggest = bridge[0] if change < 0 else bridge[-1]
    # Round the parts the reader will add up, then derive the remainder from them, so the sentence sums exactly.
    change = round(change)
    rest = change - round(biggest["change"])
    w_facts = {"change": guard.fmt_tons(abs(change)), "site_change": guard.fmt_tons(abs(biggest["change"])),
               "rest": guard.fmt_tons(abs(rest)), "others": str(len(bridge) - 1)}
    w_text = say((f"Total harvest went {'down' if change < 0 else 'up'} {w_facts['change']} from the week before. "
                  f"{biggest['site']} alone went {'down' if biggest['change'] < 0 else 'up'} {w_facts['site_change']}, "
                  f"and the other {w_facts['others']} sites together went {'down' if rest < 0 else 'up'} {w_facts['rest']}.", w_facts))

    last_rows = df[df["week"] == last]
    decomp_total = decompose(last_rows)
    decomp_sites = [{"site": s, **decompose(last_rows[last_rows["site"] == s])} for s in sites]
    dec_text = say(narrative.decomposition_sentence(decomp_total["gap"], decomp_total["availability_effect"], decomp_total["productivity_effect"]))
    weekly = {
        "week": last, "prior_week": prior,
        "total": {"prior": r1(t_prior["harvested_tons"]), "current": r1(t_last["harvested_tons"]), "change": r1(change)},
        "headline": w_text,
        "summary": [h_text, dec_text, a_text, c_text],
        "bridge": bridge,
        "decomposition": {"total": decomp_total, "sites": decomp_sites, "text": dec_text},
        "flags": flag_items,
        "events": [e for e in events if e["week"] == last],
    }

    # ---------------- Cost ----------------
    base8 = sw[sw["week"].isin(weeks[-9:-1])]
    cost_trend = [{"week": w, **{s: r2(sw[(sw["week"] == w) & (sw["site"] == s)]["cpt"].iloc[0]) for s in sites}} for w in trend_weeks]
    lines = []
    for s in sites:
        now = s_last[s_last["site"] == s].iloc[0]
        b = base8[base8["site"] == s]
        lines.append({"site": s, "cpt": r2(now["cpt"]),
                      "now": {p: r2(now[f"cost_{p}"] / now["harvested_tons"]) for p in COST_PARTS},
                      "usual": {p: r2(b[f"cost_{p}"].sum() / b["harvested_tons"].sum()) for p in COST_PARTS}})
    jump = max(lines, key=lambda l: max(l["now"][p] - l["usual"][p] for p in COST_PARTS))
    jump_line = max(COST_PARTS, key=lambda p: jump["now"][p] - jump["usual"][p])
    cost_texts = [c_text, say(narrative.cost_line_sentence(jump["site"], jump_line, jump["now"][jump_line], jump["usual"][jump_line]))]

    # ---------------- Drivers: what the history teaches ----------------
    # 1. Harvest against target depends on availability. Fit attainment = a + b * availability on the site weeks
    #    before the last eight, then test the relation on the last eight, which it did not see.
    sw["attain"] = sw["harvested_tons"] / sw["target_tons"]
    test_weeks = weeks[-8:]
    train = sw[~sw["week"].isin(test_weeks)]
    a0, b1, r2_attain = ols(train["availability"].to_numpy(), train["attain"].to_numpy())
    test = sw[sw["week"].isin(test_weeks)]
    pred = (a0 + b1 * test["availability"]) * test["target_tons"]
    mape = float((abs(pred - test["harvested_tons"]) / test["harvested_tons"]).mean())
    # 2. Weekly cost = fixed + variable * tons, per site, learned on the last 26 weeks.
    recent = sw[sw["week"].isin(weeks[-27:-1])]
    cost_model = {}
    for s in sites:
        g = recent[recent["site"] == s]
        f0, v1, rr = ols(g["harvested_tons"].to_numpy(), g["cost"].to_numpy())
        cost_model[s] = {"fixed": r2(f0), "variable": r2(v1), "r2": round(rr, 2)}
    # 3. Delivery ratio.
    deliv = {s: r4(base8[base8["site"] == s]["delivered_tons"].sum() / base8[base8["site"] == s]["harvested_tons"].sum()) for s in sites}

    target_week = {s: float(s_last[s_last["site"] == s]["target_tons"].iloc[0]) for s in sites}
    usual_site_avail = {s: float(base8[base8["site"] == s]["worked_hours"].sum() / base8[base8["site"] == s]["available_hours"].sum()) for s in sites}
    total_target = sum(target_week.values())

    def tons_at(s, a):
        return (a0 + b1 * a) * target_week[s]

    def cost_at(s, tons):
        return cost_model[s]["fixed"] + cost_model[s]["variable"] * tons

    usual_tons = sum(tons_at(s, usual_site_avail[s]) for s in sites)
    usual_cost = sum(cost_at(s, tons_at(s, usual_site_avail[s])) for s in sites)
    minus_tons = sum(tons_at(s, usual_site_avail[s] - 0.01) for s in sites)
    minus_cost = sum(cost_at(s, tons_at(s, usual_site_avail[s] - 0.01)) for s in sites)
    t_per_point = usual_tons - minus_tons
    cpt_per_point = minus_cost / minus_tons - usual_cost / usual_tons
    fixed_share = sum(cost_model[s]["fixed"] for s in sites) / usual_cost
    driver_text = say(narrative.driver_sentence(t_per_point, fixed_share, cpt_per_point))
    backtest_text = say(narrative.backtest_sentence(len(test_weeks), mape))

    chains = []
    for s in sites:
        now = s_last[s_last["site"] == s].iloc[0]
        d_avail = float(now["availability"]) - usual_site_avail[s]
        if abs(d_avail) < 0.05:
            continue
        pred_t = tons_at(s, float(now["availability"])) - tons_at(s, usual_site_avail[s])
        actual_t = float(now["harvested_tons"]) - float(base8[base8["site"] == s]["harvested_tons"].mean())
        t_from, t_to = tons_at(s, usual_site_avail[s]), tons_at(s, float(now["availability"]))
        d_cpt = cost_at(s, t_to) / t_to - cost_at(s, t_from) / t_from
        chains.append({"site": s, "availability_change": r4(d_avail), "predicted_tons": r1(pred_t), "actual_tons": r1(actual_t),
                       "cpt_change": r2(d_cpt), "text": say(narrative.chain_sentence(s, d_avail, pred_t, actual_t, d_cpt))})
    for c in chains:
        b = base8[base8["site"] == c["site"]]
        now = s_last[s_last["site"] == c["site"]].iloc[0]
        weekly_cost = b["cost"].sum() / len(b)
        cost_texts.append(say(narrative.dilution_sentence(c["site"], cost_model[c["site"]]["fixed"] / weekly_cost,
                                                          float(now["cpt"]), float(b["cost"].sum() / b["harvested_tons"].sum()))))

    # Projection: the rest of the year at the recent pace, with a range from the week to week spread.
    ytd = tw[tw["week"] >= "2026-01-01"]
    remaining_weeks = 4  # the weeks of December 7, 14, 21, and 28
    recent8 = tw[tw["week"].isin(weeks[-8:])]
    pace = float(recent8["harvested_tons"].sum() / recent8["target_tons"].sum())
    sd = float((recent8["harvested_tons"] / recent8["target_tons"]).std())
    plan_rest = total_target * remaining_weeks
    plan_year = float(ytd["target_tons"].sum()) + plan_rest
    ytd_actual = float(ytd["harvested_tons"].sum())
    projected = ytd_actual + plan_rest * pace
    lo_, hi_ = ytd_actual + plan_rest * (pace - 1.28 * sd), ytd_actual + plan_rest * (pace + 1.28 * sd)
    fc_text = say(narrative.forecast_sentence(projected, plan_year, lo_, hi_))

    # The year against plan: the cumulative gap week by week, and where it lands under two futures.
    yw = ytd.sort_values("week")
    # Whole tons, rounded once here, so the chart labels and the sentence can never round differently.
    cum = (yw["harvested_tons"] - yw["target_tons"]).cumsum().map(lambda v: float(round(v)))
    year_rows = [{"week": w, "gap": r1(v)} for w, v in zip(yw["week"], cum)]
    peak_i, low_i = int(cum.values.argmax()), int(cum.values[: int(cum.values.argmax()) + 1].argmin())
    now_gap = float(cum.values[-1])
    last_gap = float(yw["harvested_tons"].iloc[-1] - yw["target_tons"].iloc[-1])
    # "Recovers" means the rest of the year at the pace of the eight weeks before the breakdown.
    before = tw[tw["week"].isin(weeks[-9:-1])]
    pace_b = float(before["harvested_tons"].sum() / before["target_tons"].sum())
    sd_b = float((before["harvested_tons"] / before["target_tons"]).std())
    base_end = float(round(now_gap + plan_rest * (pace_b - 1)))
    low_end, high_end = now_gap + plan_rest * (pace_b - 1 - 1.28 * sd_b), now_gap + plan_rest * (pace_b - 1 + 1.28 * sd_b)
    worst_end = float(round(now_gap + remaining_weeks * last_gap))
    drop_site = chains[0]["site"] if chains else "the worst site"
    year_text = say(narrative.year_sentence(float(cum.values[peak_i]), pd.Timestamp(yw["week"].iloc[peak_i]), now_gap, drop_site, base_end, worst_end))
    year = {"rows": year_rows, "end_week": "2026-12-28", "site": drop_site,
            "peak": year_rows[peak_i], "low": year_rows[low_i], "now": year_rows[-1],
            "base_end": r1(base_end), "low_end": r1(low_end), "high_end": r1(high_end), "worst_end": r1(worst_end),
            "text": year_text}

    drivers = {
        "week": last,
        "tree": [
            {"id": "harvest", "name": "Harvest", "formula": "available hours × availability × tons per worked hour"},
            {"id": "availability", "name": "Machine availability", "formula": "worked hours ÷ available hours", "feeds": "harvest"},
            {"id": "productivity", "name": "Tons per worked hour", "formula": "harvest ÷ worked hours", "feeds": "harvest"},
            {"id": "cost_per_ton", "name": "Cost per ton", "formula": "(fixed cost + variable cost × tons) ÷ tons", "from": "harvest"},
            {"id": "delivered", "name": "Delivered to the mill", "formula": "harvest × delivery ratio", "from": "harvest"},
            {"id": "stock", "name": "Roadside stock", "formula": "last week's stock + harvest − delivered", "from": "delivered"},
        ],
        "learned": {
            "attainment": {"intercept": round(a0, 4), "slope": round(b1, 4), "r2": round(r2_attain, 2), "train_weeks": len(train["week"].unique()),
                           "test_weeks": len(test_weeks), "mape": round(mape, 4)},
            "cost": cost_model, "delivery_ratio": deliv,
            "per_point": {"tons": r1(t_per_point), "cpt": r2(cpt_per_point), "fixed_share": r4(fixed_share)},
        },
        "baseline": {"target_week": {s: r1(v) for s, v in target_week.items()}, "availability": {s: r4(v) for s, v in usual_site_avail.items()},
                     "now_availability": {s: r4(s_last[s_last["site"] == s]["availability"].iloc[0]) for s in sites},
                     "ytd_actual": r1(ytd_actual), "ytd_plan": r1(ytd["target_tons"].sum()), "plan_year": r1(plan_year),
                     "remaining_weeks": remaining_weeks},
        "forecast": {"projected": r1(projected), "low": r1(lo_), "high": r1(hi_), "pace": r4(pace), "text": fc_text,
                     "cumulative": [{"week": w, "actual": r1(a), "plan": r1(p)} for w, a, p in
                                    zip(ytd["week"], ytd["harvested_tons"].cumsum(), ytd["target_tons"].cumsum())]},
        "texts": {"driver": driver_text, "backtest": backtest_text},
        "chains": chains,
        "backtest": [{"week": w, "actual": r1(test[test["week"] == w]["harvested_tons"].sum()),
                      "predicted": r1(((a0 + b1 * test[test["week"] == w]["availability"]) * test[test["week"] == w]["target_tons"]).sum())}
                     for w in test_weeks],
        "scatter": [{"site": r.site, "availability": r4(r.availability), "attain": r4(r.attain)} for r in sw[sw["week"].isin(weeks[-52:])].itertuples()],
    }

    cost = {"week": last, "texts": cost_texts, "trend": cost_trend, "sites": sites, "lines": lines, "parts": COST_PARTS,
            "total": {"cpt": r2(t_last["cpt"]), "usual": r2(usual_cpt)},
            "events": [e for e in events if e["kind"] == "cost"]}

    # ---------------- Maintenance ----------------
    dt_cols = [f"dt_{c}" for c in CAUSES]
    pareto_last = sorted([{"cause": c, "hours": r1(t_last[f"dt_{c}"])} for c in CAUSES], key=lambda x: -x["hours"])
    win13 = tw[tw["week"].isin(weeks[-13:])]
    pareto_13 = sorted([{"cause": c, "hours": r1(win13[f"dt_{c}"].sum())} for c in CAUSES], key=lambda x: -x["hours"])
    worst_site_row = s_last.sort_values("availability").iloc[0]
    cause = max(CAUSES, key=lambda c: worst_site_row[f"dt_{c}"])
    down = float(worst_site_row[dt_cols].sum())
    m_texts = [a_text, say(narrative.downtime_sentence(worst_site_row["site"], cause, float(worst_site_row[f"dt_{cause}"]),
                                                       float(worst_site_row[f"dt_{cause}"]) / down))]
    cal = df[df["week"].isin(trend_weeks)].assign(a=lambda d: d["worked_hours"] / d["available_hours"])
    maintenance = {
        "week": last, "texts": m_texts, "causes": CAUSES, "pareto_last": pareto_last, "pareto_13": pareto_13,
        "availability": {"value": r4(t_last["availability"]), "usual": r4(usual_avail)},
        "by_site": [{"site": r.site, "availability": r4(r.availability), "down": r1(sum(getattr(r, c) for c in dt_cols)),
                     **{c: r1(getattr(r, f"dt_{c}")) for c in CAUSES}} for r in s_last.itertuples()],
        "trend": [{"week": w, **{s: r4(sw[(sw["week"] == w) & (sw["site"] == s)]["availability"].iloc[0]) for s in sites}} for w in trend_weeks],
        "calendar": {"weeks": trend_weeks, "rows": [[r.stand, r.site, r.week, r4(r.a)] for r in cal.itertuples()]},
        "events": [e for e in events if e["kind"] in ("machine", "weather")],
    }

    # ---------------- Logistics ----------------
    sw = sw.sort_values(["site", "week"]).reset_index(drop=True)
    sw["stock"] = 300 + (sw["harvested_tons"] - sw["delivered_tons"]).groupby(sw["site"]).cumsum()
    st_last = sw[sw["week"] == last].set_index("site")
    daily_deliv = {s: float(base8[base8["site"] == s]["delivered_tons"].sum()) / (8 * 6) for s in sites}
    stock_total = float(st_last["stock"].sum())
    days_total = stock_total / sum(daily_deliv.values())
    site_days = {s: float(st_last.loc[s, "stock"]) / daily_deliv[s] for s in sites}
    top = max(site_days, key=site_days.get)
    l_texts = [d_text, say(narrative.stock_sentence(stock_total, days_total, top, site_days[top]))]
    logistics = {
        "week": last, "texts": l_texts,
        "delivered": {"value": r1(t_last["delivered_tons"]), "harvested": r1(t_last["harvested_tons"])},
        "trend": [{"week": w, "harvested": r1(tw_idx.loc[w, "harvested_tons"]), "delivered": r1(tw_idx.loc[w, "delivered_tons"])} for w in trend_weeks],
        "stock": [{"site": s, "stock": r1(st_last.loc[s, "stock"]), "days": round(site_days[s], 1)} for s in sites],
        "stock_trend": [{"week": w, **{s: r1(sw[(sw["week"] == w) & (sw["site"] == s)]["stock"].iloc[0]) for s in sites}} for w in trend_weeks],
    }

    # ---------------- Sources, and the executive brief ----------------
    late = []
    for src in sources["sources"]:
        arrived, due = datetime.fromisoformat(src["arrived"]), datetime.fromisoformat(src["due"])
        src["status"] = "partial" if src.get("partial") else ("late" if arrived > due else "on time")
        src["minutes_late"] = max(0, int((arrived - due).total_seconds() // 60))
        if src["status"] != "on time":
            late.append(src)
    best = s_last.assign(r=lambda d: d["harvested_tons"] / d["target_tons"]).sort_values("r", ascending=False).iloc[0]
    risks = [f["text"] for f in flag_items[:3]]
    for s in late:
        if s["status"] == "late":
            risks.append(say((f"{s['name']} arrived {s['minutes_late']} minutes after the promised time. Delivered tons may still change.",
                              {"m": str(s["minutes_late"])})))
        else:
            risks.append(f"{s['name']}: {s['partial']}")
    brief = {
        "week": last,
        "headline": w_text,
        "highlights": [say(narrative.highlight_sentence(best["site"], best["harvested_tons"], best["target_tons"])), yoy_text],
        "risks": risks,
        "decomposition": dec_text,
        "chain": chains[0]["text"] if chains else "",
        "forecast": fc_text,
        "drivers": driver_text,
        "actions": [d for d in decisions if d["status"] == "open"],
        "gap": decomp_total["gap"],
        "ytd_actual": r1(ytd_actual),
        "year": year,
    }

    # ---------------- Operations ----------------
    core = ["week", "site", "stand", "target_tons", "harvested_tons", "delivered_tons", "available_hours", "worked_hours", "cost"]
    ops_rows = df[core].copy()
    for c in ["target_tons", "harvested_tons", "delivered_tons", "worked_hours"]:
        ops_rows[c] = ops_rows[c].round(1)
    operations = {"weeks": weeks, "sites": {s: sorted(g["stand"].unique().tolist()) for s, g in df.groupby("site")},
                  "shapes": stand_shapes(), "events": events, "columns": core, "rows": ops_rows.values.tolist()}

    catalog = {**panels, "events": events, "decisions": decisions, "sources": sources, "sites": operations["sites"]}

    # The guard: every number each generated sentence says must come from its own facts.
    guard_failures = [{"text": t, "unexplained": bad} for t, f in narratives if (bad := guard.check(t, f))]

    for name, payload in [("executive", executive), ("weekly", weekly), ("cost", cost), ("maintenance", maintenance),
                          ("logistics", logistics), ("drivers", drivers), ("brief", brief), ("operations", operations), ("catalog", catalog)]:
        write(name, payload)

    checks = consistency.run(DATA)
    status = {
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "week": last,
        "shared_numbers_checked": checks["checked"],
        "shared_numbers_failed": len(checks["failed"]),
        "narratives_checked": len(narratives),
        "narratives_failed": len(guard_failures),
        "sources_not_on_time": len(late),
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
