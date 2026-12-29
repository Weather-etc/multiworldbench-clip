import unittest
import numpy as np
from controller.multiworldbench_v3.engines.pose_short_gap import fill_action_gaps


class PoseGapTests(unittest.TestCase):
    def test_default_bridges_one_or_two_missing_frames_only(self):
        for fps in (20, 30):
            with self.subTest(fps=fps):
                poses = np.repeat(np.eye(4)[None], 11, axis=0)
                poses[:, 0, 3] = np.arange(11)
                valid = np.ones(11, dtype=bool)
                valid[[1, 3, 4, 6, 7, 8]] = False
                poses[~valid] = np.nan
                out, usable, filled = fill_action_gaps(poses, valid, [(0, 11)], fps)
                self.assertEqual(np.flatnonzero(filled).tolist(), [1, 3, 4])
                np.testing.assert_allclose(out[filled, 0, 3], [1, 3, 4])
                self.assertFalse(usable[6:9].any())
                self.assertTrue(np.isnan(poses[~valid]).all())

    def test_stays_inside_action_and_leaves_idle_untouched(self):
        poses = np.repeat(np.eye(4)[None], 10, axis=0)
        valid = np.ones(10, dtype=bool)
        valid[[1, 4, 5, 8]] = False
        _, _, filled = fill_action_gaps(poses, valid, [(2, 5), (5, 8)])
        self.assertFalse(filled.any())
