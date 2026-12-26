"""Does the arm change its tools by itself? The real software (software/so100_tools) drives the simulated arm through LeRobot's two calls.

    uv run python swap.py one [seed]                    one change, step by step
    uv run python swap.py many 45 [set] [first seed]   many, each with its own errors; writes ../docs/design/swap-<set>.json

Every trial changes friction, servo stiffness, servo friction, latch force, gap and encoder zeros, and moves every station away from where it was taught:
    taught      0.8 mm (1 sigma) each way: a rack that is screwed down and was taught
    published   1.8 / 1.3 / 4.1 mm (1 sigma) along the tool, sideways, up and down, never cut off: what others measured on a real SO-101 that plays back a
                taught pose. Their arm could see a part of that error in its encoders. Here it sees none of it: it is the harder reading of those numbers.
"""
import json
import math
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mujoco
import numpy as np

import swap_model as sm
from arm import W_IN_BODY, Arm

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "software"))
from so100_tools import arm as setup_mod
from so100_tools import runner, sequence, tools

# Friction half bands of an SO-101 in degrees, measured by others (github.com/chaseab/so101-toolchanger): pan, lift, elbow, flex, roll; the jaw is our guess.
BAND = np.array([0.5, 1.6, 1.4, 0.1, 0.3, 0.3])
STIFF = 22.0
HIGH_NM = 0.8 * 2.94                                        # 80 % of the servo's stall torque. The longest time over it without a pause goes into the result


OFFSET = {"taught": (0.8, 0.8, 0.8), "published": (1.3, 4.1, 1.8)}      # 1 sigma in mm: sideways, down, outwards


def draw(rng, names, scale=1.0, kind="taught"):
    """The differences of one trial. scale 0: everything as drawn."""
    sd, most = OFFSET[kind], 2.0 if kind == "taught" else 99.0              # "most" in sigmas
    n = lambda sd, most: float(np.clip(rng.normal(0, sd), -most, most)) * scale
    k = STIFF * (1 + n(0.12, 0.25))
    return {"friction": 0.28 + scale * float(rng.uniform(-0.13, 0.12)), "servo_nm_per_rad": k, "servo_damping": 1.6, "servo_friction_nm": (np.radians(BAND) * STIFF * (1 + scale * rng.uniform(-0.3, 0.3, 6))).tolist(),
            "latch": 1 + n(0.12, 0.25), "gap_mm": n(0.03, 0.06), "encoder_deg": [n(0.1, 0.25) for _ in range(6)],
            "station": {t: [*(n(v, most * v) for v in sd), n(0.4, 0.8), n(0.4, 0.8)] for t in names}}


class SimRobot:
    """The two calls of a LeRobot robot, on the simulated arm."""

    def __init__(self, trial):
        self.t = trial

    def get_observation(self):
        q = np.degrees(self.t.d.qpos[self.t.adr]) + self.t.rnd["encoder_deg"]
        return self.t.setup.to_robot(np.round(q / 0.0879) * 0.0879)

    def send_action(self, action):
        q = self.t.setup.from_robot(action)
        self.t.d.ctrl[self.t.act] = np.radians(np.array(q) - self.t.rnd["encoder_deg"])
        return action


class Trial:
    def __init__(self, old, new, rnd, stations=None, say=lambda *_: None):
        self.old, self.new, self.rnd = old, new, rnd
        names = [n for n in (old, new) if n != tools.NONE]
        self.stations = stations or sequence.stations(names, 30.0)
        # A setup that is not the drawing's: other signs and zeros, as on a real arm.
        self.setup = setup_mod.Setup(stations=self.stations, signs=[1, -1, 1, 1, -1], zeros=[3.0, -41.0, 12.0, 5.0, 88.0], percent_at_empty=1.5, percent_per_deg=0.97, taught=True)
        self.ref = Arm()
        b = sm.Build({n: tools.get(n) for n in names}, self.stations, self.seat, rnd)
        self.m = b.spec.compile()
        self.d = mujoco.MjData(self.m)
        self.adr = [self.m.joint(j).qposadr[0] for j in ("Rotation", "Pitch", "Elbow", "Wrist_Pitch", "Wrist_Roll", "Jaw")]
        self.act = [self.m.actuator(j).id for j in ("Rotation", "Pitch", "Elbow", "Wrist_Pitch", "Wrist_Roll", "Jaw")]
        self.frames, self.on_frame, self.peak = [], None, 0.0
        self.hot, self.longest = 0.0, 0.0                        # seconds without a pause over HIGH_NM
        first = sequence.Move("start", 0.19, 0.20, 0.0)
        self.d.qpos[self.adr] = np.radians(first.joints())
        self.d.ctrl[self.act] = self.d.qpos[self.adr]
        mujoco.mj_forward(self.m, self.d)
        if old != tools.NONE:
            self.put_on(old)
        self.run = runner.Runner(self.setup, SimRobot(self), really=True, sleep=self.step, say=say)
        self.step(0.6)

    def seat(self, pan):
        """W in the world with a tool parked at this pan angle."""
        self.ref.set(np.radians([*sequence.kinematics.solve(tools.RACK.seat_u_m, tools.RACK.seat_z_m, pan, 0, 90), 0]))
        o, r = self.ref.w_pose()
        return r, o

    def w(self):
        i = self.m.body("Fixed_Jaw").id
        return self.d.xmat[i].reshape(3, 3) @ W_IN_BODY, self.d.xpos[i]

    def shoe_error(self, name, side):
        """How far a shoe is from its place on its stub: mm at the shoulder, mm along the axis, degrees."""
        a, b = self.m.body(f"stub_{side}").id, self.m.body(f"{name}_{side}").id
        r = self.d.xmat[a].reshape(3, 3).T
        p = 1000 * r @ (self.d.xpos[b] - self.d.xpos[a])
        rel = r @ self.d.xmat[b].reshape(3, 3)
        return float(np.hypot(p[0], p[1])), float(p[2]), math.degrees(math.acos(np.clip((np.trace(rel) - 1) / 2, -1, 1)))

    def put_on(self, name):
        for side in ("fixed", "moving"):
            a, b = self.m.body(f"stub_{side}").id, self.m.body(f"{name}_{side}")
            j = self.m.jnt_qposadr[b.jntadr[0]]
            self.d.qpos[j:j + 3], self.d.qpos[j + 3:j + 7] = self.d.xpos[a], self.d.xquat[a]
        mujoco.mj_forward(self.m, self.d)

    def step(self, seconds):
        for _ in range(max(1, round(seconds / self.m.opt.timestep))):
            mujoco.mj_step(self.m, self.d)
            torque = float(np.abs(self.d.actuator_force[self.act[:5]]).max())
            self.peak = max(self.peak, torque)
            self.hot = self.hot + self.m.opt.timestep if torque > HIGH_NM else 0.0
            self.longest = max(self.longest, self.hot)
        if self.on_frame:
            self.on_frame(self)

    def parked(self, name):
        """Distance (mm) of the old tool's shoes from their place in the station."""
        i = self.m.body(f"station_{name}").id
        r, o = self.d.xmat[i].reshape(3, 3), self.d.xpos[i]
        out = []
        for side in (False, True):
            _, p = sm.s_to_w(side)
            out.append(1000 * float(np.linalg.norm(self.d.xpos[self.m.body(f"{name}_{'moving' if side else 'fixed'}").id] - (o + r @ (p * 0.001)))))
        return max(out)

    def pull(self, name, newton=5.0):
        """Pulls the tool away from the arm for 0.3 s. Returns the largest gap at the shoulder afterwards (mm)."""
        ids = [self.m.body(f"{name}_{s}").id for s in ("fixed", "moving")]
        for _ in range(600):
            for i in ids:
                self.d.xfrc_applied[i, :3] = self.d.xmat[i].reshape(3, 3)[:, 2] * newton
            mujoco.mj_step(self.m, self.d)
        gap = max(self.shoe_error(name, s)[1] for s in ("fixed", "moving"))
        self.d.xfrc_applied[:] = 0
        return gap

    def go(self):
        """Returns a dict with what happened."""
        out = {"ok": False, "why": ""}
        try:
            self.run.run(sequence.change(self.old, self.new, self.stations), self.old, self.new)
        except (runner.Stopped, sequence.kinematics.OutOfReach) as e:
            out["why"] = str(e)
        out["seconds"], out["peak_nm"] = round(self.d.time, 1), round(self.peak, 2)
        out["high_s"] = round(self.longest, 2)
        if self.old != tools.NONE:
            out["parked_mm"] = round(self.parked(self.old), 2)
        if self.new != tools.NONE and not out["why"]:
            e = [self.shoe_error(self.new, s) for s in ("fixed", "moving")]
            out |= {"seat_mm": round(max(x[0] for x in e), 3), "lift_mm": round(max(abs(x[1]) for x in e), 3), "tilt_deg": round(max(x[2] for x in e), 2), "after_pull_mm": round(self.pull(self.new), 3)}
            if out["seat_mm"] > 0.4 or out["lift_mm"] > 0.4 or out["after_pull_mm"] > 0.5:
                out["why"] = "the new tool is not seated"
        if not out["why"] and out.get("parked_mm", 0) > 4.0:
            out["why"] = "the old tool is not in its slots"
        out["ok"] = not out["why"]
        return out


PAIRS = [("fingers", "vee"), ("vee", "grab"), ("grab", "finray"), ("finray", "tweezer"), ("tweezer", "spatula"), ("spatula", "hook"), ("hook", "fingers"), ("none", "fingers"), ("fingers", "none")]


CAUSES = [("over the slots", "never got over the slots"), ("down into the slots", "old tool did not go down into its slots"), ("back, the tool stays", "stuck while leaving the old tool"),
          ("expected none", "old tool came along"), ("in front of the sockets", "stubs touched the new tool too early"), ("into the sockets", "stubs did not enter the sockets"), ("push home", "no click"), ("up a little", "stuck while lifting the new tool"), ("up: ", "stuck while lifting the new tool"),
          ("jaw stopped", "new tool not on, or not the right one"), ("not seated", "new tool not seated"), ("not in its slots", "old tool not in its slots")]


def cause(why):
    return next((text for key, text in CAUSES if key in why), why)


def one(k, kind="taught", scale=1.0):
    """The change with seed k, as a row of the result file."""
    old, new = PAIRS[k % len(PAIRS)]
    rnd = draw(np.random.default_rng(1000 + k), [x for x in (old, new) if x != "none"], scale, kind)
    r = Trial(old, new, rnd).go()
    return {"seed": k, "old": old, "new": new, **r, "friction": round(rnd["friction"], 2), "cause": "" if r["ok"] else cause(r["why"]), "station_off_mm": {t: [round(v, 1) for v in o[:3]] for t, o in rnd["station"].items()}}


def many(n, kind="taught", scale=1.0, first=0, workers=1):
    rows = []
    with ProcessPoolExecutor(workers) as pool:
        for r in pool.map(one, range(first, first + n), [kind] * n, [scale] * n):
            rows.append(r)
            print(f"{r['seed']:3d} {r['old']:>8s} -> {r['new']:8s} {'ok  ' if r['ok'] else 'FAIL'} {r['seconds']:5.1f} s  peak {r['peak_nm']:.2f} Nm  seat {r.get('seat_mm', '-')}  lift {r.get('lift_mm', '-')}  pull {r.get('after_pull_mm', '-')}  parked {r.get('parked_mm', '-')}  off {list(r['station_off_mm'].values())}  {r['why']}", flush=True)
    return rows


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "one"
    if what == "one":
        seed = int(sys.argv[2]) if len(sys.argv) > 2 else None
        rng = np.random.default_rng(0 if seed is None else 1000 + seed)
        old, new = PAIRS[(seed or 0) % len(PAIRS)]
        print(Trial(old, new, draw(rng, [x for x in (old, new) if x != "none"], 0.0 if seed is None else 1.0), say=print).go())
    elif what == "many":
        kind = sys.argv[3] if len(sys.argv) > 3 else "taught"
        first = int(sys.argv[4]) if len(sys.argv) > 4 else 0
        rows = many(int(sys.argv[2]), kind, first=first, workers=3)
        ok = sum(r["ok"] for r in rows)
        why = Counter(r["cause"] for r in rows if not r["ok"])
        print(f"{kind}: {ok} of {len(rows)}; " + "; ".join(f"{c} x {t}" for t, c in why.most_common()))
        (ROOT / "docs" / "design" / f"swap-{kind}.json").write_text(json.dumps({"simulated": True, "offsets_1_sigma_mm": dict(zip(("sideways", "down", "outwards"), OFFSET[kind])), "changes": len(rows), "good": ok, "first_seed": first, "seconds_median": float(np.median([r["seconds"] for r in rows if r["ok"]])), "peak_nm": max(r["peak_nm"] for r in rows), "longest_over_80_percent_s": max(r["high_s"] for r in rows), "causes": dict(why), "trials": rows}, indent=0) + "\n")
