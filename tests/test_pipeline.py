import json

import pytest

from pipeline import build, consistency, guard, narrative
from pipeline.generate import COST_SITE, DROP_SITE, generate


@pytest.fixture(scope="module")
def built():
    return build.build()


def test_build_passes_both_checks(built):
    assert built["consistency_failures"] == []
    assert built["guard_failures"] == []
    assert built["status"]["shared_numbers_checked"] >= 8


def test_generator_is_repeatable():
    assert generate().equals(generate())


def test_planted_problems_are_flagged(built):
    flags = json.loads((build.DATA / "weekly.json").read_text())["flags"]
    found = {(f["site"], f["metric"]) for f in flags}
    assert (DROP_SITE, "availability") in found
    assert (COST_SITE, "cost_per_ton") in found


def test_headline_names_the_site_that_moved_the_total(built):
    weekly = json.loads((build.DATA / "weekly.json").read_text())
    assert DROP_SITE in weekly["headline"]
    steps = sum(b["change"] for b in weekly["bridge"])
    assert abs(steps - weekly["total"]["change"]) < 0.5


def test_consistency_check_catches_a_panel_that_disagrees(built, tmp_path):
    for path in build.DATA.glob("*.json"):
        (tmp_path / path.name).write_text(path.read_text())
    ex = json.loads((tmp_path / "executive.json").read_text())
    ex["kpis"]["harvest"]["value"] += 120
    (tmp_path / "executive.json").write_text(json.dumps(ex))
    failed = {f["name"] for f in consistency.run(tmp_path)["failed"]}
    # The summary now disagrees with every panel that shows harvest, and so does the gap it reports.
    assert "Harvest last week" in failed
    assert "Gap to target last week" in failed
    assert len(failed) <= 3


def test_guard_accepts_numbers_that_come_from_facts():
    text, facts = narrative.delivery_sentence(10762.4, 11034.3)
    assert guard.check(text, facts) == []


def test_guard_rejects_a_number_nobody_computed():
    text, facts = narrative.delivery_sentence(10762.4, 11034.3)
    rewritten = text + " That is 300 t more than usual."
    assert guard.check(rewritten, facts) == ["300"]


def test_operations_rows_add_up_to_the_executive_total(built):
    ops = json.loads((build.DATA / "operations.json").read_text())
    ex = json.loads((build.DATA / "executive.json").read_text())
    i_week, i_h = ops["columns"].index("week"), ops["columns"].index("harvested_tons")
    total = sum(r[i_h] for r in ops["rows"] if r[i_week] == ex["week"])
    assert abs(total - ex["kpis"]["harvest"]["value"]) <= consistency.TOLERANCE


def test_decomposition_adds_up_to_the_gap(built):
    d = json.loads((build.DATA / "weekly.json").read_text())["decomposition"]
    t = d["total"]
    assert abs(t["availability_effect"] + t["productivity_effect"] - t["gap"]) <= 1
    assert abs(sum(s["gap"] for s in d["sites"]) - t["gap"]) <= 1


def test_learned_relation_is_tested_on_weeks_it_did_not_see(built):
    drv = json.loads((build.DATA / "drivers.json").read_text())
    a = drv["learned"]["attainment"]
    assert a["test_weeks"] == len(drv["backtest"]) == 8
    assert a["slope"] > 0 and a["mape"] < 0.05


def test_forecast_range_contains_the_projection(built):
    fc = json.loads((build.DATA / "drivers.json").read_text())["forecast"]
    assert fc["low"] <= fc["projected"] <= fc["high"]


def test_roadside_stock_never_goes_negative(built):
    lg = json.loads((build.DATA / "logistics.json").read_text())
    assert all(v >= 0 for row in lg["stock_trend"] for k, v in row.items() if k != "week")


def test_every_sentence_on_every_panel_was_checked(built):
    assert built["status"]["narratives_checked"] >= 20
    assert built["status"]["narratives_failed"] == 0


def test_headline_parts_add_up_to_the_total(built):
    import re
    text = json.loads((build.DATA / "weekly.json").read_text())["headline"]
    total, site, rest = (int(n.replace(",", "")) for n in re.findall(r"([\d,]+) t", text))
    assert site + rest == total, text


def test_year_against_plan_agrees_with_the_brief_and_its_sentence(built):
    b = json.loads((build.DATA / "brief.json").read_text())
    y = b["year"]
    # The cumulative gap today is year to date harvest minus year to date plan.
    drv = json.loads((build.DATA / "drivers.json").read_text())["baseline"]
    assert abs(y["now"]["gap"] - (drv["ytd_actual"] - drv["ytd_plan"])) <= 1
    assert y["worst_end"] < y["low_end"] <= y["base_end"] <= y["high_end"]
    # The value of the decision in the sentence is the difference of the two printed ends.
    worth = f"{abs(y['base_end'] - y['worst_end']):,.0f} t"
    assert worth in y["text"] and f"{abs(y['peak']['gap']):,.0f} t" in y["text"]
