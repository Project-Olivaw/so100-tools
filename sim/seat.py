"""Where should the rack stand? The pose error of the arm at a seat, for the tool level, tilted and pointing down. Writes ../docs/design/seat.json.

Each servo is a spring (its P gain) with a dead band (friction), so it stops a little beside its goal. The numbers are measurements of others on an
SO-101 (github.com/chaseab/so101-toolchanger, docs); ours are to be measured. The bands add up as independent errors: one standard deviation each is
half the half-band. Gravity sag is a steady part: the software can remove it by reading the encoders, the dead band it can only make smaller.
"""
import json
import pathlib

import numpy as np

from arm import Arm
from ik import kin

STIFF = 22.0                                                # Nm/rad at P = 16
BAND_DEG = np.array([0.5, 1.6, 1.4, 0.1, 0.3, 0.3])           # friction half bands: pan, lift, elbow, flex, roll, gripper
OUT = pathlib.Path(__file__).parent.parent / "docs" / "design" / "seat.json"
POINT = np.array([0.0, 0.0, 62.5])                            # middle of the stubs in W


def look(arm, u, z, pitch):
    try:
        q = kin.solve(u, z, 0, pitch)
    except kin.OutOfReach:
        return None
    arm.set(np.radians([*q, 0]))
    jac = arm.jac(POINT)[0][:, :5]                               # x y z of the world per radian
    tau = arm.gravity()[:5]
    sag = jac @ (tau / STIFF)
    rnd = np.sqrt(((jac * np.radians(BAND_DEG[:5]) / 2) ** 2).sum(axis=1))
    return {"sag_mm": np.round(1000 * np.array([sag[0], -sag[1], sag[2]]), 1).tolist(), "sigma_mm": np.round(1000 * rnd, 2).tolist(),
            "shoulder_nm": round(float(np.abs(tau[1])), 2), "elbow_nm": round(float(np.abs(tau[2])), 2)}


if __name__ == "__main__":
    arm, rows = Arm(), []
    print("pitch  u cm  z cm   sag side/out/up mm        sigma side/out/up mm     torque lift elbow Nm")
    for pitch in (0, -45, -90):
        for z in (0.08, 0.10, 0.11, 0.12, 0.14, 0.17, 0.20):
            for u in (0.17, 0.20, 0.22, 0.24, 0.27):
                r = look(arm, u, z, pitch)
                if r is None:
                    continue
                rows.append({"pitch_deg": pitch, "u_m": u, "z_m": z, **r})
                print(f"{pitch:5d} {100 * u:5.0f} {100 * z:5.0f}   {r['sag_mm']!s:24s}  {r['sigma_mm']!s:24s}  {r['shoulder_nm']:.2f} {r['elbow_nm']:.2f}")
    OUT.write_text(json.dumps(rows))
