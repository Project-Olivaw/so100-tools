"""What the SO-100 can carry, by calculation: grams at the fingertips against reach. Nothing here was measured on an arm.

Static: joint torques that hold the arm's own weight (official masses) plus a load at the grip point, for every pose that puts the grip point
at that distance from the pan axis. Checked twice: MuJoCo's gravity term, and a second sum by hand over the link masses (tests/test_payload.py).

    uv run python payload.py            prints the table and writes ../docs/design/payload.json
"""
import json
from pathlib import Path

import numpy as np

from arm import Arm, G

RATED_NM = 0.98          # Waveshare ST3215 table: rated load 10 kg cm at 12 V. What a servo may hold for long
SHORT_NM = 1.47          # half of the 2.94 Nm stall torque: a lift of a few seconds. LeRobot also caps the gripper at half
GRIP_MM = (3.0, 0.0, 90.0)   # between the pads of the standard jaws, frame W
LIFT, ELBOW, FLEX = 1, 2, 3


def capacity(arm, limit, grip=GRIP_MM, extra_g=0.0, extra_at=(0.0, 0.0, 55.0)):
    """Grams at the grip point until the first of the three pitch servos reaches `limit`, in the arm's present pose."""
    own = arm.gravity()
    down = np.array([0, 0, -G])
    per_kg = -arm.jac(grip)[0].T @ down                       # Nm that one kilogram at the grip asks from each servo
    own = own - arm.jac(extra_at)[0].T @ down * extra_g / 1000
    best = np.inf
    for j in (LIFT, ELBOW, FLEX):
        a, b = own[j], per_kg[j]
        if abs(a) > limit:
            return 0.0
        if abs(b) > 1e-9:
            best = min(best, ((limit if b > 0 else -limit) - a) / b)
    return 1000 * best


def poses(arm, tool, step=3.0):
    """Every pose of the three pitch joints on a grid, with the tool pointing down (within 15 degrees), level, or anyhow."""
    lo, hi = np.degrees(arm.lo), np.degrees(arm.hi)
    for lift in np.arange(lo[LIFT], 1, step):
        for elbow in np.arange(0, hi[ELBOW], step):
            free = lift + elbow                               # pitch of the forearm; the tool points down when the three add up to 90
            if tool == "down":
                flexes = 90 - free + np.arange(-15, 16, 5)
            elif tool == "level":
                flexes = -free + np.arange(-15, 16, 5)
            else:
                flexes = np.arange(-90, 91, 10)
            for flex in flexes:
                if lo[FLEX] <= flex <= hi[FLEX]:
                    yield np.radians([0, lift, elbow, flex, 0, 0])


def table(arm, tool, limit, reaches, heights=(0.02, 0.15), **kw):
    """Best capacity over all poses, per 2 cm of reach. heights: where the grip point is, metres over the base."""
    best = {r: 0.0 for r in reaches}
    for q in poses(arm, tool):
        arm.set(q)
        p = arm.point(GRIP_MM)
        reach = np.hypot(p[0] - arm.pan[0], p[1] - arm.pan[1])
        if p[1] > arm.pan[1] or not heights[0] <= p[2] <= heights[1]:
            continue
        if arm.d.xanchor[arm.jid[FLEX]][2] < 0.05:              # forearm on the table
            continue
        k = min(reaches, key=lambda r: abs(r - reach))
        if abs(k - reach) <= 0.01:
            best[k] = max(best[k], capacity(arm, limit, **kw))
    return best


def main():
    arm = Arm()
    reaches = [round(0.14 + 0.02 * i, 2) for i in range(15)]
    out = {"rated_nm": RATED_NM, "short_nm": SHORT_NM, "reach_m": reaches, "rows": {}}
    for tool in ("down", "level"):
        for name, limit in (("rated", RATED_NM), ("short", SHORT_NM)):
            for extra in (0, 50, 100):
                t = table(arm, tool, limit, reaches, extra_g=extra)
                out["rows"][f"{tool}/{name}/+{extra} g"] = [round(t[r]) for r in reaches]
    print("grams at the grip point, best pose at each reach (0 = not reachable or no torque left)")
    print("reach cm".ljust(22), *(f"{100 * r:5.0f}" for r in reaches))
    for k, v in out["rows"].items():
        print(k.ljust(22), *(f"{x:5d}" for x in v))
    arm.set(np.zeros(6))
    out["stretched_own_nm"] = [round(float(abs(x)), 3) for x in arm.gravity()]
    print("own weight, stretched level, Nm per joint:", out["stretched_own_nm"])
    Path(__file__).parents[1].joinpath("docs/design").mkdir(parents=True, exist_ok=True)
    Path(__file__).parents[1].joinpath("docs/design/payload.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
