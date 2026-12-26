"""The software's kinematics against MuJoCo: prints the reach, and the worst difference between both.

The four joints that place the wrist lie in one vertical plane through the pan axis, so a straight line in that plane with the tool at a constant angle
always exists where the arm reaches. That is why every move of a tool change stays in this plane.
"""
import pathlib
import sys

import numpy as np

from arm import Arm

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "software"))
from so100_tools import kinematics as kin


def constants(arm):
    """The numbers of kinematics.py, read from the model."""
    arm.set(np.zeros(6))
    a = {n: arm.d.xanchor[arm.jid[i]].copy() for i, n in enumerate(("pan", "lift", "elbow", "flex"))}
    w, _ = arm.w_pose()
    f = {k: np.array([-(v[1] - a["pan"][1]), v[2]]) for k, v in (*a.items(), ("w", w))}
    e, g = f["elbow"] - f["lift"], f["flex"] - f["elbow"]
    return {"SHOULDER": tuple(f["lift"]), "UPPER": np.hypot(*e), "UPPER_AT": np.degrees(np.arctan2(e[1], e[0])), "FORE": np.hypot(*g), "FORE_AT": np.degrees(np.arctan2(g[1], g[0])), "HAND": np.hypot(*(f["w"] - f["flex"]))}


def model_pose(arm, q_deg):
    arm.set(np.radians([*q_deg[:5], 0]))
    o, r = arm.w_pose()
    return np.hypot(o[0] - arm.pan[0], o[1] - arm.pan[1]), o[2], np.degrees(np.arcsin(np.clip(r[2, 2], -1, 1)))


if __name__ == "__main__":
    a = Arm()
    print(constants(a))
    worst = 0
    for pitch in (-90, 0, -45):
        print(f"pitch {pitch}: reachable u (cm) for each height of the wrist")
        for z in np.arange(0.06, 0.32, 0.02):
            us = []
            for u in np.arange(0.06, 0.42, 0.01):
                try:
                    q = kin.solve(u, z, 0, pitch)
                except kin.OutOfReach:
                    continue
                got = model_pose(a, q)
                worst = max(worst, abs(got[0] - u), abs(got[1] - z), abs(got[2] - pitch) / 1000)
                us.append(round(100 * u))
            print(f"  z {100 * z:4.0f} cm: {us[0]} to {us[-1]}" if us else f"  z {100 * z:4.0f} cm: none")
    print("worst error against MuJoCo (m, or 1/1000 deg):", worst)
