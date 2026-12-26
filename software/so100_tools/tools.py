"""The tools and what the arm feels of them. Data: tools.toml, written by the CAD."""
import tomllib
from dataclasses import dataclass
from importlib.resources import files

NONE = "none"


@dataclass(frozen=True)
class Tool:
    name: str
    code: int                # bars on its card, 1 to 7
    meet_deg: float          # motor 6, from the docking angle, when the empty tool is closed
    soft: bool
    tip_z_m: float           # from the roll horn to the working point, along the roll axis
    grip_percent: float      # of the motor's stall torque: LeRobot's Max_Torque_Limit / 10
    mass_kg: float


@dataclass(frozen=True)
class Jaw:
    empty_deg: float         # the stop of the bare arm
    open_deg: float
    spread_rigid_deg: float
    spread_closed_deg: float
    spread_soft_deg: float


@dataclass(frozen=True)
class Rack:
    seat_u_m: float
    seat_z_m: float
    aim_m: float
    back_m: float
    click_m: float
    up_m: float
    station_deg: float


_raw = tomllib.loads(files("so100_tools").joinpath("tools.toml").read_text())
PROJECT = _raw["project"]
JAW = Jaw(**_raw["jaw"])
RACK = Rack(**_raw["rack"])
TOOLS = {n: Tool(name=n, **t) for n, t in _raw["tools"].items()}


def get(name):
    if name not in TOOLS:
        raise KeyError(f"no tool called {name!r}; there are: {', '.join(TOOLS)}")
    return TOOLS[name]


def band(name):
    """(lowest, highest) angle at which the closing jaw should stop."""
    if name == NONE:
        return JAW.empty_deg - JAW.spread_rigid_deg, JAW.empty_deg + JAW.spread_rigid_deg
    t = get(name)
    return t.meet_deg - (JAW.spread_soft_deg if t.soft else JAW.spread_closed_deg), t.meet_deg + JAW.spread_rigid_deg


def identify(deg):
    """The tool that stops the closed, empty jaw at this angle; "none" for the bare arm; None when the angle fits nothing."""
    hits = [n for n in (*TOOLS, NONE) if band(n)[0] <= deg <= band(n)[1]]
    return hits[0] if len(hits) == 1 else None
