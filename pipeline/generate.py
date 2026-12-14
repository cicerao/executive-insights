"""Synthetic weekly field operations data for a forestry company.

Every name and value here is invented. The generator is seeded, so the panels and the tests always see
the same numbers. Two things are planted in the last week so the panels have something to explain:
one site loses machine availability, and another site's cost per ton jumps.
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

DROP_SITE = "River Bend"        # machine availability falls in the last week
COST_SITE = "Cedar Flats"       # cost per ton rises in the last week


def weeks() -> list[date]:
    out, d = [], FIRST_WEEK
    while d <= LAST_WEEK:
        out.append(d)
        d += timedelta(days=7)
    return out


def generate(seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    all_weeks = weeks()
    for site, (code, n_stands) in SITES.items():
        site_cost = rng.uniform(17.5, 23.0)
        for s in range(1, n_stands + 1):
            stand = f"{code}-{s:02d}"
            base = rng.uniform(320, 720)
            machines = int(rng.integers(2, 4))
            for wk in all_weeks:
                # Harvest slows in the wet months.
                season = 0.82 if wk.month in (1, 2, 3) else 1.0
                target = round(base * season, 0)
                available_h = machines * 6 * 20
                availability = float(np.clip(rng.normal(0.86, 0.035), 0.70, 0.95))
                cpt = site_cost * rng.normal(1.0, 0.03)
                if wk == LAST_WEEK and site == DROP_SITE:
                    availability = float(rng.uniform(0.62, 0.68))
                if wk == LAST_WEEK and site == COST_SITE:
                    cpt *= 1.27
                harvested = target * (availability / 0.86) * rng.normal(1.0, 0.05)
                delivered = harvested * float(np.clip(rng.normal(0.975, 0.01), 0.94, 1.0))
                rows.append(
                    {
                        "week": wk.isoformat(),
                        "site": site,
                        "stand": stand,
                        "target_tons": round(target, 1),
                        "harvested_tons": round(harvested, 1),
                        "delivered_tons": round(delivered, 1),
                        "available_hours": float(available_h),
                        "worked_hours": round(available_h * availability, 1),
                        "cost": round(harvested * cpt, 2),
                    }
                )
    return pd.DataFrame(rows)
