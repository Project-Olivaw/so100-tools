"""The moves of a tool change, as data. Nothing here talks to a robot.

A tool hangs in its station with the roll axis level. Parking: come from above, go straight down until the slot's floor is felt, go straight back.
Picking: go straight in until the shoulders are felt, press the tool on the slot's floor, go up a little, push home, go straight up. The wrist never turns and motor 6 stays at its docking angle.
"""
from dataclasses import dataclass, replace

from . import kinematics
from .tools import NONE, RACK, get

FAST, SLOW, CREEP = 0.15, 0.05, 0.02                       # m/s, at the wrist
TURN = 45.0                                               # degrees per second


LOOK = ((0, 0), (0, -5), (0, 5), (0, -9), (0, 9))         # where a stub looks for its socket, mm. Down first: over the tool it could slide past and feel the wrong thing

FUNNEL = ((0, 0), (3.5, 0), (-3.5, 0), (6, 0), (-6, 0))    # where a tool looks for its slots. Outwards first: too far out the wrist's shoulder meets the plate, too
#                                                           near the plate can slip behind the lower ring, and that feels like the slot


@dataclass(frozen=True)
class Move:
    name: str
    u: float                 # m from the pan axis
    z: float                 # m over the table
    pan: float | None        # degrees; None: as it stands, so that it does not pull sideways on what holds it
    jaw: float = 0.0         # degrees from the docking angle
    speed: float = SLOW
    tol_mm: float = 3.0      # so near must the encoders be before the next move
    action: str = ""         # "attach" and "release" mark when the tool changes hands
    feel: str = ""           # "down" or "in": goes on past the drawn place until it touches something
    past_mm: float = 0.0     # how far past it at most
    early_mm: float = 0.0    # touching this much too early still counts as being there; earlier means caught at the entrance
    tries: tuple = ((0.0, 0.0),)      # when caught: back to where it began, and again beside it, by (u, z) in mm
    keep: str = ""           # "z", "u" or both: counted from where the last touch was, not from the drawing
    rise_mm: float = 0.0     # with keep z: this much higher
    jiggle: bool = False     # with feel: a jiggle tells the floor of the slots from a tool that hangs in the funnel
    may_miss: bool = False   # with feel: finding nothing is fine
    yields: bool = False     # drives only along its line and gives way across it: the slot or the socket guides
    hold_z: bool = False     # but it keeps its height: the slots guide sideways only, and the latches click only at the right height
    guided_mm: float = 0.0   # the guide begins so far along the line; before it the arm holds its place across the line
    only_z: bool = False     # at the end only the height counts: the rack holds the rest
    gentle: bool = False     # pushes only a little: something light may be in the way

    def joints(self):
        """Pan, lift, elbow, flex, roll in the model's degrees, and the jaw."""
        return [*kinematics.solve(self.u, self.z, self.pan, 0.0, 90.0), self.jaw]


def park(tool, pan, rack=RACK):
    """Leaves the tool in the station at this pan angle."""
    get(tool)
    r, high = rack, rack.seat_z_m + rack.up_m
    return [
        Move("lift the tool", r.seat_u_m - r.back_m, high, None, speed=FAST, tol_mm=6),
        Move("turn to its station", r.seat_u_m - r.back_m, high, pan, speed=FAST, tol_mm=4),
        Move("over the slots", r.seat_u_m + r.aim_m, high, pan, tol_mm=1.5),
        Move("down into the slots", r.seat_u_m + r.aim_m, r.seat_z_m, pan, yields=True, guided_mm=24, speed=CREEP, feel="down", past_mm=18, early_mm=16, jiggle=True, tries=FUNNEL),
        Move("back, the tool stays", r.seat_u_m - r.back_m, r.seat_z_m, None, yields=True, speed=CREEP, tol_mm=3, keep="z", action="release"),
    ]


def pick(tool, pan, rack=RACK):
    """Takes the tool from the station at this pan angle. The jaw must be empty."""
    get(tool)
    r, high = rack, rack.seat_z_m + rack.up_m
    return [
        Move("in front of the sockets", r.seat_u_m - r.back_m, r.seat_z_m, pan, tol_mm=1.5),
        Move("into the sockets", r.seat_u_m, r.seat_z_m, pan, yields=True, guided_mm=20, speed=CREEP, feel="in", past_mm=10, early_mm=8, tries=LOOK, gentle=True, action="attach"),
        Move("down, the tool on the floor", r.seat_u_m, r.seat_z_m, None, yields=True, speed=CREEP, feel="down", past_mm=18, early_mm=14, keep="u"),
        Move("up a little, the latches are free", r.seat_u_m, r.seat_z_m + r.click_m, None, yields=True, speed=CREEP, tol_mm=2.5, only_z=True, keep="uz", rise_mm=1000 * r.click_m),
        Move("push home, click", r.seat_u_m, r.seat_z_m + r.click_m, None, yields=True, speed=CREEP, feel="in", past_mm=10, early_mm=8, keep="z", hold_z=True),
        Move("a little higher", r.seat_u_m, r.seat_z_m + r.click_m, None, yields=True, speed=CREEP, tol_mm=2.5, only_z=True, keep="uz", rise_mm=1.5),
        Move("push once more, for the other latch", r.seat_u_m, r.seat_z_m + r.click_m, None, yields=True, speed=CREEP, feel="in", past_mm=4, early_mm=8, may_miss=True, keep="zu", hold_z=True),
        Move("up", r.seat_u_m, high, None, yields=True, speed=CREEP, tol_mm=5, keep="u"),
        Move("away from the rack", r.seat_u_m - r.back_m, high, pan, tol_mm=6),
    ]


def change(old, new, stations, rack=RACK):
    """The whole way from one tool to another. `stations`: tool name -> pan angle in degrees. old or new may be "none"."""
    if old == new:
        return []
    moves = []
    for name in (old, new):
        if name != NONE and name not in stations:
            raise KeyError(f"{name} has no station; the rack holds {', '.join(stations)}")
    if old != NONE:
        moves += park(old, stations[old], rack)
    if new != NONE:
        if old == NONE:
            moves.append(Move("low and near", rack.seat_u_m - rack.back_m, rack.seat_z_m + rack.up_m, None, speed=FAST, tol_mm=6))
            moves.append(Move("turn to its station", rack.seat_u_m - rack.back_m, rack.seat_z_m + rack.up_m, stations[new], speed=FAST, tol_mm=4))
        moves += pick(new, stations[new], rack)
    return moves


def at_pan(move, pan):
    """A move that keeps the present pan angle (pan None) gets it here."""
    return move if move.pan is not None else replace(move, pan=pan)


def stations(names, first_deg=0.0, rack=RACK):
    """Pan angles of a rack with these tools side by side, the first one at first_deg."""
    return {n: first_deg + i * rack.station_deg for i, n in enumerate(names)}
