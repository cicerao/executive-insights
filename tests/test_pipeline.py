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
    for name in ["executive", "weekly", "operations"]:
        (tmp_path / f"{name}.json").write_text((build.DATA / f"{name}.json").read_text())
    ex = json.loads((tmp_path / "executive.json").read_text())
    ex["kpis"]["harvest"]["value"] += 120
    (tmp_path / "executive.json").write_text(json.dumps(ex))
    failed = consistency.run(tmp_path)["failed"]
    assert [f["name"] for f in failed] == ["Harvest last week"]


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
