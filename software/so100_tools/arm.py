"""One owner's arm: how the model's angles become LeRobot's, and where the rack stands. Kept in arm.toml (see arm.example.toml)."""
import tomllib
from dataclasses import dataclass, field

from . import kinematics, sequence
from .tools import JAW, RACK

JOINTS = ("shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper")


@dataclass
class Setup:
    stations: dict                                        # tool -> pan angle, model degrees
    signs: list = field(default_factory=lambda: [1, 1, 1, 1, 1])
    zeros: list = field(default_factory=lambda: [0.0] * 5)      # LeRobot's degrees when the model is at 0
    percent_at_empty: float = 0.0                          # LeRobot's gripper value at the bare arm's stop
    percent_per_deg: float = 100 / (JAW.open_deg - JAW.empty_deg)
    trims: dict = field(default_factory=dict)              # tool -> five small corrections (degrees), taught at its station
    taught: bool = False                                  # False: the numbers are only the drawing's; the runner refuses a real arm

    def to_robot(self, q, tool=None):
        t = self.trims.get(tool, [0.0] * 5)
        body = [s * (v + d) + z for s, v, d, z in zip(self.signs, q, t, self.zeros)]
        return {f"{n}.pos": v for n, v in zip(JOINTS, [*body, self.percent(q[5])])}

    def from_robot(self, obs, tool=None):
        t = self.trims.get(tool, [0.0] * 5)
        body = [s * (float(obs[f"{n}.pos"]) - z) - d for s, n, d, z in zip(self.signs, JOINTS, t, self.zeros)]
        return [*body, self.jaw_deg(float(obs["gripper.pos"]))]

    def percent(self, deg):
        """LeRobot's gripper value for an angle from the docking angle."""
        return self.percent_at_empty + (deg - JAW.empty_deg) * self.percent_per_deg

    def jaw_deg(self, percent):
        return JAW.empty_deg + (percent - self.percent_at_empty) / self.percent_per_deg

    def teach_zero(self, obs, tool):
        """The arm stands by hand in the station of `tool`, stubs all the way in: from here on model and robot agree."""
        q = kinematics.solve(RACK.seat_u_m, RACK.seat_z_m, self.stations[tool], 0.0, 90.0)
        self.zeros = [float(obs[f"{n}.pos"]) - s * v for n, s, v in zip(JOINTS, self.signs, q)]
        self.trims = {tool: [0.0] * 5}
        self.taught = True

    def teach_trim(self, obs, tool):
        """The same at another station: only its small difference is kept."""
        q = kinematics.solve(RACK.seat_u_m, RACK.seat_z_m, self.stations[tool], 0.0, 90.0)
        d = [s * (float(obs[f"{n}.pos"]) - z) - v for n, s, v, z in zip(JOINTS, self.signs, q, self.zeros)]
        if max(abs(x) for x in d) > 8:
            raise ValueError(f"{tool}: more than 8 degrees beside the drawing ({[round(x, 1) for x in d]}). Is it the right station, and are the stubs all the way in?")
        self.trims[tool] = d

    def text(self):
        rows = ["# How this arm and this rack differ from the drawing. Written by `python -m so100_tools teach`.", f"taught = {str(self.taught).lower()}", f"signs = {self.signs}",
                f"zeros = {[round(z, 3) for z in self.zeros]}", f"percent_at_empty = {self.percent_at_empty:g}", f"percent_per_deg = {self.percent_per_deg:.5g}", "", "[stations]"]
        rows += [f"{k} = {v:g}" for k, v in self.stations.items()]
        rows += ["", "[trims]"] + [f"{k} = {[round(x, 3) for x in v]}" for k, v in self.trims.items()]
        return "\n".join(rows) + "\n"


def load(path):
    with open(path, "rb") as f:
        return Setup(**tomllib.load(f))


def default(names=("fingers", "finray", "vee", "grab"), first_deg=30.0):
    return Setup(stations=sequence.stations(names, first_deg))
