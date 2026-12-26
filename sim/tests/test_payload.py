"""The payload table a second way: every mass times its lever, added up without MuJoCo's own gravity term."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import payload
from arm import Arm, G

POSE = [0, -70, 95, 60, 0, 0]


def shoulder_nm(a, load_kg=0.0):
    first, axis, out = a.m.body("Upper_Arm").id, a.d.xanchor[a.jid[1]], a.d.xaxis[a.jid[1]]
    up = np.array([0, 0, G])
    own = sum(np.cross(a.d.xipos[b] - axis, a.m.body_mass[b] * up) @ out for b in range(first, a.m.nbody))
    return own + np.cross(a.point(payload.GRIP_MM) - axis, load_kg * up) @ out


def test_own_weight():
    a = Arm()
    a.set(np.radians(POSE))
    assert a.gravity()[1] == pytest.approx(shoulder_nm(a), rel=1e-6)


def test_the_load_it_gives_brings_a_servo_to_its_limit():
    a = Arm()
    a.set(np.radians(POSE))
    grams = payload.capacity(a, payload.RATED_NM)
    assert grams > 0
    assert abs(shoulder_nm(a, grams / 1000)) <= payload.RATED_NM * 1.0001
    assert abs(shoulder_nm(a, grams / 1000)) == pytest.approx(payload.RATED_NM, rel=1e-3)      # in this pose the shoulder is the first to give up
