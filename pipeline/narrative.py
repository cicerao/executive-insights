"""Narratives written from computed facts.

The pipeline calculates; these functions only choose words. Each one returns the sentence and the facts it
used, so the number guard can prove the sentence says nothing the data does not.
"""

from __future__ import annotations

from .guard import fmt_money, fmt_pct, fmt_tons


def direction(delta: float, up: str = "above", down: str = "below") -> str:
    return up if delta >= 0 else down


def harvest_sentence(value: float, target: float, prior: float, driver: dict | None) -> tuple[str, dict]:
    gap = (value - target) / target * 100
    wow = (value - prior) / prior * 100
    facts = {
        "value": fmt_tons(value),
        "gap": fmt_pct(abs(gap)),
        "wow": fmt_pct(abs(wow)),
    }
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
    facts = {
        "value": fmt_pct(value * 100),
        "avg": fmt_pct(avg8 * 100),
        "low": fmt_pct(low_site["availability"] * 100),
    }
    text = (
        f"Machines were available {facts['value']} of the planned hours, against {facts['avg']} "
        f"over the last eight weeks. The lowest site was {low_site['site']}, at {facts['low']}."
    )
    return text, facts


def cost_sentence(value: float, avg8: float, high_site: dict) -> tuple[str, dict]:
    change = (value - avg8) / avg8 * 100
    facts = {
        "value": fmt_money(value),
        "change": fmt_pct(abs(change)),
        "high": fmt_money(high_site["cpt"]),
    }
    text = (
        f"Cost per ton was {facts['value']}, {facts['change']} {direction(change)} the eight week average. "
        f"{high_site['site']} had the highest, at {facts['high']}."
    )
    return text, facts


def delivery_sentence(delivered: float, harvested: float) -> tuple[str, dict]:
    share = delivered / harvested * 100
    facts = {"delivered": fmt_tons(delivered), "share": fmt_pct(share)}
    text = f"The mill received {facts['delivered']}, {facts['share']} of what was harvested."
    return text, facts


def anomaly_sentence(a: dict) -> tuple[str, dict]:
    if a["metric"] == "availability":
        facts = {"value": fmt_pct(a["value"] * 100), "usual": fmt_pct(a["mean"] * 100)}
        text = (
            f"{a['site']}: machine availability fell to {facts['value']}, where the usual "
            f"level is {facts['usual']}. Check the maintenance log before the planning meeting."
        )
    elif a["metric"] == "cost_per_ton":
        facts = {"value": fmt_money(a["value"]), "usual": fmt_money(a["mean"])}
        text = (
            f"{a['site']}: cost per ton reached {facts['value']}, where the usual level is "
            f"{facts['usual']}. Check contractor invoices and fuel for the week."
        )
    else:
        facts = {"value": fmt_tons(a["value"]), "usual": fmt_tons(a["mean"])}
        text = f"{a['site']}: harvest was {facts['value']}, where the usual level is {facts['usual']}."
    return text, facts
