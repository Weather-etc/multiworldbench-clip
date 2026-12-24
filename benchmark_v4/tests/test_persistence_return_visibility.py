import json
import unittest
from pathlib import Path

from controller.multiworldbench_v3.metrics import shared_state_persistence as metric
from score_shared_world import score_evidence


class ReturnVisibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.cfg = json.loads((root / "configs/shared_world/persistence50.json").read_text())

    def test_missing_region_overrides_positive_change_answers(self):
        for op in ("place", "destroy"):
            case = next(c for c in self.cfg["cases"] if c["operation"] == op)
            values = dict(return_target_visible=0, operator_expected_change_occurred=1,
                          returning_observer_expected_change_occurred=1)
            row = dict(case_id=case["case_id"], checks=[dict(frame=180, output=values)])
            result = score_evidence("persistence", [case], [row])
            self.assertEqual(result["summary"]["score_0_100"], 0)
            self.assertEqual(result["summary"]["eligible_cases"], 1)
            self.assertEqual(result["cases"][0]["status"], "target_not_visible")

    def test_all_three_answers_required(self):
        good = dict(return_target_visible=1, operator_expected_change_occurred=1,
                    returning_observer_expected_change_occurred=1)
        self.assertEqual(metric.score_case([good])["score"], 1)
        for key in good:
            self.assertEqual(metric.score_case([{**good, key: 0}])["score"], 0)
        for invalid in (2, None):
            with self.assertRaises(ValueError):
                metric.score_case([{**good, "return_target_visible": invalid}])
        del good["return_target_visible"]
        with self.assertRaises(ValueError):
            metric.score_case([good])

    def test_prompt_and_config(self):
        self.assertEqual(list(metric.OUTPUT_KEYS), self.cfg["score_protocol"]["questions"])
        prompt = metric.build_prompt(self.cfg["cases"][0])
        self.assertIn("return_target_visible", metric.RETURN_PROMPT)
        self.assertNotIn("return_target_visible", prompt)
        self.assertIn("Image 2", prompt)


    def test_observer_images_only(self):
        from PIL import Image
        panel = Image.new("RGB", (960, 360), "black")
        panel.paste("red", (0, 40, 480, 360))
        panel.paste("blue", (480, 40, 960, 360))
        a, b = metric.return_views(panel)
        self.assertEqual(a.size, (480, 320))
        self.assertEqual(a.getpixel((0, 0)), (255, 0, 0))
        self.assertEqual(b.getpixel((0, 0)), (0, 0, 255))
        with self.assertRaises(ValueError):
            metric.return_views(a)
        with self.assertRaises(ValueError):
            metric.validate_return(dict(operator_expected_change_occurred=1))
