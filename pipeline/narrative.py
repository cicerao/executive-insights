"""Narratives written from computed facts.

The pipeline calculates; these functions only choose words. Each one returns the sentence and the facts it
used, so the number guard can prove the sentence says nothing the data does not.
"""

from __future__ import annotations

from .guard import fmt_money, fmt_pct, fmt_pct1, fmt_tons


def direction(delta: float, up: str = "above", down: str = "below") -> str:
    return up if delta >= 0 else down


def harvest_sentence(value: float, target: float, prior: float, driver: dict | None) -> tuple[str, dict]:
    gap = (value - target) / target * 100
    wow = (value - prior) / prior * 100
    facts = {"value": fmt_tons(value), "gap": fmt_pct(abs(gap)), "wow": fmt_pct(abs(wow))}
    text = (
        f"Harvest was {facts['value']} last week, {facts['gap']} {direction(gap)} target "
        f"and {facts['wow']} {direction(wow, 'up', 'down')} on the week before."
    )
    if driver and gap < 0:
        facts["driver_gap"] = fmt_tons(abs(driver["gap"]))
        facts["driver_avail"] = fmt_pct(driver["availability"] * 100)
        text += (
            f" {driver['site']} explains most of the gap: {facts['driver_gap']} below its own target, "
            f"with machine availability at {facts['driver_avail']}."
        )
    return text, facts


def availability_sentence(value: float, avg8: float, low_site: dict) -> tuple[str, dict]:
    facts = {"value": fmt_pct(value * 100), "avg": fmt_pct(avg8 * 100), "low": fmt_pct(low_site["availability"] * 100)}
    text = (
        f"Machines were available {facts['value']} of the planned hours, against {facts['avg']} "
        f"over the last eight weeks. The lowest site was {low_site['site']}, at {facts['low']}."
    )
    return text, facts


def cost_sentence(value: float, avg8: float, high_site: dict) -> tuple[str, dict]:
    change = (value - avg8) / avg8 * 100
    facts = {"value": fmt_money(value), "change": fmt_pct(abs(change)), "high": fmt_money(high_site["cpt"])}
    text = (
        f"Cost per ton was {facts['value']}, {facts['change']} {direction(change)} the eight week average. "
        f"{high_site['site']} had the highest, at {facts['high']}."
    )
    return text, facts


def delivery_sentence(delivered: float, harvested: float) -> tuple[str, dict]:
    share = delivered / harvested * 100
    facts = {"delivered": fmt_tons(delivered), "share": fmt_pct(share)}
    text = f"The mill received {facts['delivered']}, {facts['share']} of what was harvested."
    if share > 100:
        text += " Trucks drew down the roadside stock from the week before."
    return text, facts


def anomaly_sentence(a: dict) -> tuple[str, dict]:
    if a["metric"] == "availability":
        facts = {"value": fmt_pct(a["value"] * 100), "usual": fmt_pct(a["mean"] * 100)}
        text = (f"{a['site']}: machine availability fell to {facts['value']}, where the usual level is "
                f"{facts['usual']}. Check the maintenance log before the planning meeting.")
    elif a["metric"] == "cost_per_ton":
        facts = {"value": fmt_money(a["value"]), "usual": fmt_money(a["mean"])}
        text = (f"{a['site']}: cost per ton reached {facts['value']}, where the usual level is "
                f"{facts['usual']}. Check the cost lines on the cost panel to see which one moved.")
    else:
        facts = {"value": fmt_tons(a["value"]), "usual": fmt_tons(a["mean"])}
        text = f"{a['site']}: harvest was {facts['value']}, where the usual level is {facts['usual']}."
    return text, facts


def decomposition_sentence(gap: float, avail_effect: float, prod_effect: float) -> tuple[str, dict]:
    facts = {"gap": fmt_tons(abs(gap)), "avail": fmt_tons(abs(avail_effect)), "prod": fmt_tons(abs(prod_effect))}
    text = (
        f"Of the {facts['gap']} {'short of' if gap < 0 else 'over'} target, machine availability accounts for "
        f"{facts['avail']} {'lost' if avail_effect < 0 else 'gained'}, and productivity on the hours worked "
        f"{'lost' if prod_effect < 0 else 'gained'} {facts['prod']}."
    )
    return text, facts


def forecast_sentence(projected: float, plan: float, low: float, high: float) -> tuple[str, dict]:
    gap = (projected - plan) / plan * 100
    facts = {"projected": fmt_tons(projected), "plan": fmt_tons(plan), "gap": fmt_pct1(abs(gap)),
             "low": fmt_tons(low), "high": fmt_tons(high)}
    text = (
        f"At the pace of the last eight weeks, the year closes at {facts['projected']}, {facts['gap']} "
        f"{direction(gap)} the plan of {facts['plan']}. The likely range is {facts['low']} to {facts['high']}."
    )
    return text, facts


def yoy_sentence(this_year: float, last_year: float) -> tuple[str, dict]:
    change = (this_year - last_year) / last_year * 100
    facts = {"ly": fmt_tons(last_year), "change": fmt_pct(abs(change))}
    text = (f"In the same week last year the operation harvested {facts['ly']}. This year is "
            f"{facts['change']} {direction(change, 'higher', 'lower')}.")
    return text, facts


def highlight_sentence(site: str, value: float, target: float) -> tuple[str, dict]:
    over = (value - target) / target * 100
    facts = {"over": fmt_pct(abs(over)), "value": fmt_tons(value)}
    if over >= 0:
        text = f"{site} harvested {facts['value']}, {facts['over']} above its target, the best site of the week."
    else:
        text = f"{site} came closest to plan: {facts['value']}, {facts['over']} below its target."
    return text, facts


def cost_line_sentence(site: str, line: str, now: float, usual: float) -> tuple[str, dict]:
    facts = {"now": fmt_money(now), "usual": fmt_money(usual)}
    text = (f"At {site}, the {line} line is {facts['now']} per ton against {facts['usual']} usually. "
            f"That line explains the jump.")
    return text, facts


def dilution_sentence(site: str, fixed_share: float, cpt_now: float, cpt_usual: float) -> tuple[str, dict]:
    facts = {"share": fmt_pct(fixed_share * 100), "now": fmt_money(cpt_now), "usual": fmt_money(cpt_usual)}
    text = (f"At {site}, cost per ton rose to {facts['now']} from {facts['usual']} with no price change: "
            f"{facts['share']} of the weekly cost is fixed, and it was spread over fewer tons.")
    return text, facts


def downtime_sentence(site: str, cause: str, hours: float, share: float) -> tuple[str, dict]:
    facts = {"hours": f"{hours:,.0f} hours", "share": fmt_pct(share * 100)}
    text = f"{site} lost {facts['hours']} to {cause} downtime last week, {facts['share']} of all its stopped time."
    return text, facts


def stock_sentence(stock: float, days: float, site: str, site_days: float) -> tuple[str, dict]:
    facts = {"stock": fmt_tons(stock), "days": f"{days:.1f} days", "site_days": f"{site_days:.1f} days"}
    text = (f"{facts['stock']} wait at the roadside, {facts['days']} of mill deliveries. "
            f"{site} holds the most, {facts['site_days']} of its own deliveries.")
    return text, facts


def driver_sentence(t_per_point: float, fixed_share: float, cpt_per_point: float) -> tuple[str, dict]:
    facts = {"t": fmt_tons(t_per_point), "share": fmt_pct(fixed_share * 100), "c": fmt_money(cpt_per_point)}
    text = (
        f"Across the operation, each point of machine availability is worth about {facts['t']} of harvest a week. "
        f"Because {facts['share']} of the weekly cost is fixed, each point lost also raises cost per ton by about {facts['c']}."
    )
    return text, facts


def backtest_sentence(weeks: int, mape: float) -> tuple[str, dict]:
    facts = {"weeks": str(weeks), "mape": fmt_pct(mape * 100)}
    text = (f"Tested on the last {facts['weeks']} weeks, which it did not see while learning, the relation "
            f"predicted weekly harvest per site within {facts['mape']} on average.")
    return text, facts


def chain_sentence(site: str, d_avail: float, pred_t: float, actual_t: float, d_cpt: float) -> tuple[str, dict]:
    facts = {"pts": f"{abs(d_avail) * 100:.0f} points", "pred": fmt_tons(abs(pred_t)), "actual": fmt_tons(abs(actual_t)),
             "cpt": fmt_money(abs(d_cpt))}
    text = (
        f"{site}: availability {'fell' if d_avail < 0 else 'rose'} {facts['pts']} from its usual level. The learned relation "
        f"says that is worth {facts['pred']} of harvest; the week {'lost' if actual_t < 0 else 'gained'} {facts['actual']}. "
        f"Through the fixed cost, it moves cost per ton by {facts['cpt']}."
    )
    return text, facts


def _part_of_month(day: int) -> str:
    return "early" if day < 10 else "mid" if day < 20 else "late"


def year_sentence(peak: float, peak_week, now: float, site: str, base_end: float, worst_end: float) -> tuple[str, dict]:
    """The year against plan in three sentences: the high point, what one week did, and what the open decision is worth."""
    facts = {"peak": fmt_tons(abs(peak)), "now": fmt_tons(abs(now)), "base": fmt_tons(abs(base_end)),
             "worst": fmt_tons(abs(worst_end)), "worth": fmt_tons(abs(base_end - worst_end))}
    when = f"{_part_of_month(peak_week.day)} {peak_week.strftime('%B')}"
    text = (
        f"By {when} the operation was {facts['peak']} {'ahead of' if peak >= 0 else 'behind'} plan for the year. "
        f"One week at {site} took it to {facts['now']} {'ahead of' if now >= 0 else 'behind'} plan. "
        f"If {site} recovers, the year closes about {facts['base']} {'above' if base_end >= 0 else 'short of'} plan; "
        f"if last week repeats until the end of December, {facts['worst']} short. "
        f"The difference, {facts['worth']}, is what the open decision on {site} is worth."
    )
    return text, facts
