"""Synthetic weekly field operations data for a forestry company.

Every name and value here is invented. The generator is seeded, so the panels and the tests always see the
same numbers. The data carries the events listed in content/events.yaml, so the annotations on the charts
point at something real in the series:

- heavy rain at Pine Hollow in February 2026 (weather downtime),
- a fuel price increase from June 2026 (cost per ton),
- in the last week, a harvester down at River Bend (mechanical downtime) and a new contractor rate at
  Cedar Flats (contractor cost).
"""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

SITES = {
    "North Ridge": ("NR", 6),
    "Pine Hollow": ("PH", 5),
    "River Bend": ("RB", 7),
    "Cedar Flats": ("CF", 5),
}

FIRST_WEEK = date(2025, 1, 6)   # a Monday
LAST_WEEK = date(2026, 11, 30)  # the last complete week in the sample
PLANNED_AVAILABILITY = 0.86

DROP_SITE = "River Bend"        # a harvester is down in the last week
COST_SITE = "Cedar Flats"       # a new contractor rate in the last week
RAIN_SITE, RAIN_WEEK = "Pine Hollow", date(2026, 2, 16)
FUEL_FROM = date(2026, 6, 1)

CAUSES = ["mechanical", "electrical", "transport", "weather", "operator", "other"]
CAUSE_SHARE = np.array([0.34, 0.10, 0.22, 0.14, 0.10, 0.10])
COST_PARTS = ["contractor", "fuel", "maintenance", "other"]
COST_SHARE = np.array([0.55, 0.25, 0.12, 0.08])


def weeks() -> list[date]:
    out, d = [], FIRST_WEEK
    while d <= LAST_WEEK:
        out.append(d)
        d += timedelta(days=7)
    return out


def generate(seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for site, (code, n_stands) in SITES.items():
        site_cost = rng.uniform(17.5, 23.0)
        # Part of the weekly cost is fixed (crew retainers, equipment leases). When harvest falls, those dollars
        # spread over fewer tons and cost per ton rises. The drivers panel learns this from the history.
        for s in range(1, n_stands + 1):
            stand = f"{code}-{s:02d}"
            base = rng.uniform(320, 720)
            machines = int(rng.integers(2, 4))
            fixed = 0.24 * base * site_cost
            prev_harvest = None
            for wk in weeks():
                wet = wk.month in (1, 2, 3)
                target = round(base * (0.82 if wet else 1.0), 0)
                available_h = machines * 6 * 20
                availability = float(np.clip(rng.normal(PLANNED_AVAILABILITY, 0.035), 0.70, 0.95))
                cpt = site_cost * rng.normal(1.0, 0.03) * (1.05 if wk >= FUEL_FROM else 1.0)
                share = rng.dirichlet(CAUSE_SHARE * 60)
                if wet:
                    share = share * np.array([1, 1, 1, 2.2, 1, 1])
                    share = share / share.sum()
                contractor_bump = 1.0
                if wk == RAIN_WEEK and site == RAIN_SITE:
                    availability = float(rng.uniform(0.70, 0.73))
                    share = np.array([0.15, 0.05, 0.10, 0.60, 0.05, 0.05])
                if wk == LAST_WEEK and site == DROP_SITE:
                    availability = float(rng.uniform(0.62, 0.68))
                    share = np.array([0.66, 0.06, 0.10, 0.06, 0.06, 0.06])
                if wk == LAST_WEEK and site == COST_SITE:
                    contractor_bump = 1.48  # the contractor part of the cost rises, the rest does not
                harvested = target * (availability / PLANNED_AVAILABILITY) * rng.normal(1.0, 0.05)
                # Trucks take part of a week's harvest to the mill the same week and the rest the next week.
                carried = harvested if prev_harvest is None else prev_harvest
                delivered = (0.55 * harvested + 0.45 * carried) * float(rng.normal(1.0, 0.008))
                prev_harvest = harvested
                worked_h = round(available_h * availability, 1)
                down = available_h - worked_h
                dt = np.round(share * down, 1)
                dt[-1] = round(down - dt[:-1].sum(), 1)

                parts = 0.76 * harvested * cpt * rng.dirichlet(COST_SHARE * 200)
                parts[0] *= contractor_bump
                parts[2] += 0.6 * fixed * rng.normal(1.0, 0.02)
                parts[3] += 0.4 * fixed * rng.normal(1.0, 0.02)
                parts = np.round(parts, 2)
                cost = round(float(parts.sum()), 2)

                row = {
                    "week": wk.isoformat(),
                    "site": site,
                    "stand": stand,
                    "target_tons": round(target, 1),
                    "harvested_tons": round(harvested, 1),
                    "delivered_tons": round(delivered, 1),
                    "available_hours": float(available_h),
                    "worked_hours": worked_h,
                    "cost": cost,
                }
                row.update({f"dt_{c}": float(v) for c, v in zip(CAUSES, dt)})
                row.update({f"cost_{p}": float(v) for p, v in zip(COST_PARTS, parts)})
                rows.append(row)
    return pd.DataFrame(rows)


def stand_shapes(seed: int = 11) -> list[dict]:
    """Invented stand outlines for the map: each site is a block, each stand an irregular cell in it."""
    rng = np.random.default_rng(seed)
    origins = {"North Ridge": (0, 0), "Pine Hollow": (1, 0), "River Bend": (0, 1), "Cedar Flats": (1, 1)}
    shapes = []
    for site, (code, n) in SITES.items():
        ox, oy = origins[site]
        cols = 3 if n > 4 else 2
        rows_ = int(np.ceil(n / cols))
        cw, ch = 0.9 / cols, 0.9 / rows_
        for i in range(n):
            c, r = i % cols, i // cols
            x0, y0 = ox + 0.05 + c * cw, oy + 0.05 + r * ch
            j = lambda: rng.uniform(-0.03, 0.03)
            pts = [(x0 + j(), y0 + j()), (x0 + cw + j(), y0 + j()), (x0 + cw + j(), y0 + ch + j()), (x0 + j(), y0 + ch + j())]
            shapes.append({"site": site, "stand": f"{code}-{i + 1:02d}", "points": [[round(x, 3), round(y, 3)] for x, y in pts]})
    return shapes
