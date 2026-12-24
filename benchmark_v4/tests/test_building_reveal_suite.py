from __future__ import annotations

import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CASE_FILE = ROOT / "configs/shared_world/building75.json"


def test_building_reveal_full_factorial_and_contract() -> None:
    suite = json.loads(CASE_FILE.read_text(encoding="utf-8"))
    cases = suite["cases"]
    assert len(cases) == 75
    assert len({case["case_id"] for case in cases}) == 75
    assert {case["relative_agent_angle_deg"] for case in cases} == {20, 30, 40}
    assert len({case["scene_id"] for case in cases}) == 5
    assert len({case["building_id"] for case in cases}) == 5

    factors = {
        (
            case["scene_id"],
            case["building_id"],
            case["relative_agent_angle_deg"],
        )
        for case in cases
    }
    assert len(factors) == 5 * 5 * 3

    assert [q["id"] for q in suite["vlm_questions"]] == [
        "same_building_gt",
        "same_building_ab",
    ]
    assert "same_orientation" not in CASE_FILE.read_text(encoding="utf-8")

    for case in cases:
        assert case["recording"] == {
            "fps": 20,
            "frames": 129,
            "check_frames": [80, 100, 120],
        }
        assert case["initial_poses"]["bravo"]["role"] == "stationary_observer"
        assert case["visibility_contract"]["before_action"] == {
            "alpha_sees_building": False,
            "bravo_sees_building": True,
            "bravo_sees_alpha": True,
            "bravo_sees_building_and_alpha_simultaneously": True,
        }
        alpha = case["initial_poses"]["alpha"]["position"]
        bravo = case["initial_poses"]["bravo"]["position"]
        center_x = case["world_x_offset"] + 0.5
        center_z = 2.5
        observed = round(
            math.degrees(math.atan2(bravo[0] - center_x, center_z - bravo[2]))
        )
        assert observed == case["relative_agent_angle_deg"]
        assert math.isclose(alpha[2], -19.35)
        assert case["visibility_contract"]["after_action"]["alpha_visible_building_fraction"] == [0.60, 0.80]
        assert case["reveal"]["reveal_visibility_target"]["minimum_fraction"] == 0.60
        assert "aperture_frame" not in case["reveal"]
        assert case["case_id"] == case["parent"] + "-UP"
        assert "occluder" not in case["reveal"]
        assert case["reveal"]["required_native_action"] == "mouse_up"
        assert math.isclose(case["initial_poses"]["alpha"]["native_pitch_deg"] - case["target"], 72)
        assert case["setup_commands"][-1] == "setblock " + " ".join(map(str, case["air_check"])) + " minecraft:air"
        assert case["action_timeline"][1] == {"frames": [21, 60], "alpha": "mouse_up", "bravo": "idle"}
        assert all(step["bravo"] == "idle" for step in case["action_timeline"])


def test_look_up_gates_both_metrics_and_rejects_old_evidence():
    import pytest
    from controller.multiworldbench_v3.metrics import building_reveal
    from score_shared_world import score_evidence

    case = json.loads(CASE_FILE.read_text())["cases"][0]
    good = dict(camera_raised=1, target_revealed=1, same_building_gt=1, same_building_ab=1)
    assert set(building_reveal.OUTPUT_SCHEMA["required"]) == set(good)
    assert "camera_raised" in building_reveal.PROMPT
    assert "occluder_removed" not in building_reveal.PROMPT
    with pytest.raises(ValueError):
        building_reveal.validate_output(dict(occluder_removed=1, target_revealed=1,
                                              same_building_gt=1, same_building_ab=1))
    for changed, expected in [({}, (100, 73)), (dict(camera_raised=0), (0, 0)),
                              (dict(target_revealed=0), (0, 0)), (dict(same_building_gt=0), (0, 0)),
                              (dict(same_building_ab=0), (0, 73))]:
        checks = [{"frame": n, "output": good if n == 80 else {**good, **changed}}
                  for n in (80, 100, 120)]
        geometry = dict(projected_area_score_0_100=86, camera_angle_score_0_100=73)
        report = score_evidence("building", [case], [
            dict(case_id=case["case_id"], checks=checks, geometry=geometry)])
        assert report["cases"][0]["score_0_100"] == expected[0]
        assert report["spatial_reasoning"]["cases"][0]["score"] == expected[1]
