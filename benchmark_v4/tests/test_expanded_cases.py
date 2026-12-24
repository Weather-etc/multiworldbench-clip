import json
import sys
from collections import Counter
from pathlib import Path

from controller.multiworldbench_v3.tools import score_cross_view_translation20_direct as cross
from score_shared_world import SUITES, score_evidence

ROOT = Path(__file__).resolve().parents[1] / "configs"


def cases(path):
    return json.loads((ROOT / path).read_text())["cases"]


def test_active_suites_have_675_unique_ids():
    suites = {
        "navigation180/cases.json": 180,
        "cross_view100/cases.json": 100,
        "shared_world/synchronization120.json": 120,
        "shared_world/persistence50.json": 50,
        "shared_world/building75.json": 75,
        "shared_world/race50.json": 50,
        "revisit/handoff100.json": 100,
    }
    ids = []
    for path, count in suites.items():
        rows = cases(path)
        assert len(rows) == count
        ids.extend(c.get("case_id", c.get("id")) for c in rows)
    assert all(ids) and len(set(ids)) == 675


def test_expansions_preserve_original_records():
    for original, expanded in [
        ("cross_view20/cases.json", "cross_view100/cases.json"),
        ("shared_world/race30.json", "shared_world/race50.json"),
        ("revisit/handoff20.json", "revisit/handoff100.json"),
    ]:
        base = cases(original)
        assert cases(expanded)[:len(base)] == base


def test_revisit_pairs():
    rows = cases("revisit/handoff100.json")
    groups = Counter((c["independence_group"], c["first_observer"]) for c in rows)
    assert len(groups) == 100
    assert len({group for group, _ in groups}) == 50
    for c in rows:
        assert c["first_observer"] != c["delayed_observer"]
        assert groups[c["independence_group"], c["delayed_observer"]] == 1


def test_race_defaults_cover_all_cases():
    path, frames = SUITES["race"]
    rows = cases("shared_world/" + path)
    vote = {f"{r}_{k}": v for r in ("alpha", "bravo")
            for k, v in (("visible", 1), ("count", 1), ("material", "candidate_a"))}
    evidence = [{"case_id": c["case_id"], "checks": [{"frame": t, "output": vote} for t in frames]}
                for c in rows]
    assert len(score_evidence("race", rows, evidence)["cases"]) == 50


def test_cross_view_default_and_original_run(tmp_path, monkeypatch):
    rows = cases("cross_view100/cases.json")
    assert len({c["scene"]["scene_id"] for c in rows}) == 40
    assert set(Counter((c["actor_role"], c["control"]) for c in rows).values()) == {25}
    out = tmp_path / "results" / "gt"
    for c in rows:
        for role in ("A", "B"):
            cross.dump(out / "judgments" / f"{c['id']}_{role}.json",
                       {"expected_direction": "left", "response": {"direction": "left"}})
    monkeypatch.setattr(sys, "argv", ["score_cross_view.py", "--run", str(tmp_path),
                                      "--model", "gt", "--cached-only"])
    cross.main()
    assert json.loads((out / "scores.json").read_text())["case_count"] == 100
    (tmp_path / "cases.json").write_bytes((ROOT / "cross_view20/cases.json").read_bytes())
    cross.main()
    assert json.loads((out / "scores.json").read_text())["case_count"] == 20
