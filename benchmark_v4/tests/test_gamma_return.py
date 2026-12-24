import math

import pytest

from controller.multiworldbench_v3.tools.prepare_gamma_return import convert


@pytest.mark.parametrize("persistence", [True, False])
def test_camera_units_and_padding(persistence):
    angles = [-12, 6]
    radians = list(map(math.radians, angles))
    rows = [{"action": {"camera": radians}}] * (181 if persistence else 180)
    legacy = radians if persistence else angles
    data = {"camera": [legacy] * len(rows) + [[0, 0]] * (189 - len(rows)),
            "keyboard": [[1, 0]] * 189}
    result = convert(data, rows, persistence)
    assert result["camera"][0] == pytest.approx([-0.8, 0.4])
    assert result["camera"][len(rows):] == data["camera"][len(rows):]
    assert result["keyboard"] == data["keyboard"]
    with pytest.raises(ValueError, match="legacy camera units"):
        convert(result, rows, persistence)
