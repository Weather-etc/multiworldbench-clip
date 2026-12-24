import numpy as np
import pytest
from scipy.spatial.transform import Rotation
from controller.multiworldbench_v3.metrics import coordination_fairness as fairness


def path(x, yaw=(0, 0, 0)):
    p = np.tile(np.eye(4), (3, 1, 1))
    p[:, 0, 3] = x
    p[:, :3, :3] = Rotation.from_euler('y', np.array(yaw)[:, None], degrees=True).as_matrix()
    return p


def score(a, b, translation=True, rotation=False):
    response = {'path_length': 1., 'angular_path_deg': 20.,
                'response_thresholds': {'translation': .01, 'rotation': .1}}
    dist = {'c': {'alpha': [response], 'bravo': [response]}}
    channels = {'c': dict(translation=translation, rotation=rotation)}
    return fairness.score_time_aligned({'c': [(a, b)]}, dist, channels)['score']


def test_local_origin_and_heading():
    a = path([0, 1, 2])
    transform = path([3, 3, 3], [90]*3)[0]
    assert score(a, transform @ a) == pytest.approx(100)


def test_direction_timing_and_symmetry():
    a, b = path([0, 1, 2]), path([0, 0, 2])
    assert score(a, path([0, -1, -2])) == pytest.approx(0)
    assert score(a, b) == pytest.approx(100*(1-1/6))
    assert score(a, b) == score(b, a)


def test_commanded_channels_only():
    a = path([0, 1, 2], [0, 10, 20])
    b = path([0, 1, 2], [0, -10, -20])
    assert score(a, b, False, True) == pytest.approx(0)
    assert score(a, b, True, True) == pytest.approx(50)
    assert score(a, b) == pytest.approx(100)


def test_nonresponse_and_missing():
    p = path([0, 0, 0])
    idle = {'path_length': 0., 'response_thresholds': {'translation': .01}}
    dist = {'c': {'alpha': [idle], 'bravo': [idle]}}
    channels = {'c': dict(translation=True, rotation=False)}
    assert fairness.score_time_aligned({'c': [(p, p)]}, dist, channels)['score'] == 0
    assert fairness.score_time_aligned({}, {}, {})['score'] is None
