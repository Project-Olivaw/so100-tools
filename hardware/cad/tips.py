"""Shared pieces of the tools: how a tip drawn in the closed pose becomes a part, the dovetail for soft tips, the code tile.

A tip is drawn in W as it is when the tool is closed: the fixed half at x > 0, the moving half as its mirror image. `Side` moves the points to
frame S; for the moving half it also turns them back by the angle at which the tool meets.
"""
import math

import cadquery as cq

import coupling as c
import geom as g
import layout as L

V = cq.Vector
END = c.LEN + 0.6 + L.SHOE["floor_mm"]                     # the closed end of a socket, in S
ZE = L.SZ + END                                           # the same in W, fixed side
R = L.P["rail"]
T = L.P["tools"]
OUT = max(p[1] for p in c.core(0, L.SHOE["flange_mm"]))     # how far a ring reaches sideways


class Side:
    """fixed or moving half of a tool that is closed at `deg`."""

    def __init__(self, moving, deg):
        self.moving, self.a = moving, math.radians(deg)

    def pt(self, x, z):
        """From the closed pose in W (x > 0 is this half's own side) to S."""
        if not self.moving:
            return x - L.SX, z - L.SZ
        dx, dz = -x - L.JX, z - L.JZ
        co, si = math.cos(self.a), math.sin(self.a)
        return -(L.JX + dx * co + dz * si + L.SX), L.JZ - dx * si + dz * co - L.SZ

    def pts(self, points):
        """Points in W come as (x, z); points already in S as (x, z, "s")."""
        return [p[:2] if len(p) == 3 else self.pt(*p) for p in points]

    def prism(self, points, half, y0=None):
        return g.xz_prism(self.pts(points), -half if y0 is None else y0, half)


def lean_x(name, z):
    """For tools with two equal halves: their common plane goes through the roll axis at motor 6's height and leans by half the angle."""
    return math.tan(math.radians(-T[name]["meet_deg"] / 2)) * (z - L.JZ)


CARD = L.P["card"]
CARD_Z = END - 1.0 - CARD["size_mm"][1]                     # where the card starts, in S


def frame():
    """A flat place for the code card on the side of the camera."""
    k, (cx, cz, ct) = CARD["gap_mm"], CARD["size_mm"]
    pad = g.box(-cx / 2 - 1.2, cx / 2 + 1.2, -OUT, -7.0, CARD_Z - 2.0, END).cut(
        cq.Workplane("YZ", origin=(-9, 0, 0)).polyline([(-OUT - 1, CARD_Z - 3), (-OUT + 3.4, CARD_Z - 3), (-OUT - 0.01, CARD_Z - 0.6), (-OUT - 1, CARD_Z - 0.6)]).close().extrude(18).val())
    return pad.cut(g.box(-cx / 2 - k, cx / 2 + k, -OUT - 1, -OUT + ct, CARD_Z - k, CARD_Z + cz + k))


def card(code, place=True):
    """Three bars: 1 to 7 in binary, the first bar next to the arm. Returns the white card and its black bars."""
    cx, cz, ct = CARD["size_mm"]
    white = g.box(-cx / 2, cx / 2, 0, ct, 0, cz)
    bars = [g.box(-cx / 2 + 1.0, cx / 2 - 1.0, -0.4, 0.0, 1.6 + 5.0 * i, 5.4 + 5.0 * i) for i in range(3) if code >> (2 - i) & 1]
    bars = cq.Compound.makeCompound(bars)
    if not place:
        return white, bars
    at = V(0, -OUT, CARD_Z)
    return white.translate(at), bars.translate(at)


def rail():
    """The dovetail for soft tips, with the hole for its M3 insert in the end at +y."""
    z0, z1, w = END - R["foot_mm"], END + R["height_mm"], R["width_mm"] / 2
    n, h = R["neck_half_mm"], R["head_half_mm"]
    s = g.xz_prism([(-n, z0), (-n, END), (-h, z1 - 2.0), (-h, z1), (h, z1), (h, z1 - 2.0), (n, END), (n, z0)], -w, w)
    return s.cut(g.cyl((0, w + 0.01, END + 3.6), (0, -1, 0), L.FIT["insert_hole_mm"], L.FIT["insert_depth_mm"]))


def clip():
    """The foot of a soft tip round the rail. Closed at +y, where the screw goes in: on the arm that is +y for the fixed half and -y for the moving one."""
    n, h, w, k = R["neck_half_mm"], R["head_half_mm"], R["width_mm"] / 2, R["gap_mm"]
    z1, t = END + R["height_mm"], R["wall_mm"]
    block = g.xz_prism([(-n - t - 0.6, END + 0.3), (-h - t, z1 - 2.4), (-h - t, z1 + t), (h + t, z1 + t), (h + t, z1 - 2.4), (n + t + 0.6, END + 0.3)], -w, w + 2.6)
    neg = g.xz_prism([(-n - k, END - 1), (-n - k, END), (-h - k, z1 - 2.0), (-h - k, z1 + k), (h + k, z1 + k), (h + k, z1 - 2.0), (n + k, END), (n + k, END - 1)], -w - 1, w + 0.1)
    return block.cut(neg, g.cyl((0, w - 1, END + 3.6), (0, 1, 0), L.FIT["screw_hole_mm"], 9))


WALL_Y = 2.6                                              # the clip's closed wall; the soft tips are as wide, so that they print flat on this side
TOP_CLIP = END + R["height_mm"] + R["wall_mm"]             # end of the clip, in S
CLIP_X = R["head_half_mm"] + R["wall_mm"]
