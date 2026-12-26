"""The seven tools. Each function returns the fixed and the moving half: {"shoe": what is fused to the socket, "soft": the part in TPU or None}."""
import math

import cadquery as cq

import geom as g
import layout as L
from tips import CLIP_X, END, T, TOP_CLIP, WALL_Y, ZE, Side, clip, lean_x, rail

S = "s"                                                    # marks a point that is already in frame S


def halves(name, make, deg=None):
    d = T[name]["meet_deg"] if deg is None else deg
    return {"fixed": make(Side(False, d)), "moving": make(Side(True, d))}


def _grooves(side, x_of, zs, half, depth=0.6, wide=0.45):
    return [side.prism([(x_of(z) - 1, z - 2 * wide), (x_of(z) + depth, z), (x_of(z) - 1, z + 2 * wide)], half + 1) for z in zs]


def fingers():
    """The standard gripper's job: same reach, flat ribbed pads. Two equal halves."""
    z1, half = T["fingers"]["tip_z_mm"], T["fingers"]["half_y_mm"]
    x = lambda z: lean_x("fingers", z)                                      # noqa: E731
    side = Side(False, 0)                                                   # both halves are the fixed one, that is what lean_x is for
    s = side.prism([(-9.6, END - 10, S), (x(ZE + 2), ZE + 2), (x(z1), z1), (x(z1) + 3.0, z1), (x(z1) + 6.0, z1 - 5), (4.4, END + 2.0, S), (5.6, END - 7, S)], half)
    s = s.cut(side.prism([(x(ZE + 5) + 2.6, ZE + 5), (x(z1 - 9) + 2.6, z1 - 9), (x(z1 - 9) + 4.0, z1 - 9), (0.8, END + 3.5, S), (-1.0, END + 2.8, S)], half + 1))
    s = s.cut(*_grooves(side, x, [z1 - 2.5 - 2.4 * i for i in range(9)], half))
    return {k: {"shoe": s, "soft": None} for k in ("fixed", "moving")}


def tweezer():
    t = T["tweezer"]
    z1, a, b = t["tip_z_mm"], t["half_y_mm"], t["tip_half_y_mm"]

    def make(side):
        s = side.prism([(-9.0, END - 9, S), (-9.4, END - 5, S), (5.0, z1 - 20), (0.7, z1 - 10), (0.0, z1 - 7), (0.0, z1), (1.8, z1), (8.4, z1 - 18), (3.6, END, S), (4.8, END - 9, S)], a)
        z0, zt = END + 5, side.pt(0, z1)[1]
        for sy in (1, -1):                                                 # seen from the other jaw it narrows to a point
            s = s.cut(cq.Workplane("YZ", origin=(-70, 0, 0)).polyline([(sy * a, z0), (sy * b, zt + 1), (sy * (a + 9), zt + 1), (sy * (a + 9), z0)]).close().extrude(110).val())
        return {"shoe": s.cut(*_grooves(side, lambda z: 0.0, [z1 - 1.4 - 1.2 * i for i in range(4)], a, 0.3, 0.2)), "soft": None}
    return halves("tweezer", make)


def finray():
    """A soft triangle with ribs: pressed in the middle, its end curls round the object."""
    t = T["finray"]
    z1, half = t["tip_z_mm"], t["half_y_mm"]
    zb, front, back, rib, n = ZE + (TOP_CLIP - END) + 0.4, 1.5, 1.7, 1.1, 6

    def make(side):
        xb = 28.0 if not side.moving else 26.0
        back_x = lambda z: xb - (xb - 2.6) * (z - zb) / (z1 - zb)            # noqa: E731
        y0, y1 = -half, half + WALL_Y
        s = side.prism([(0, zb), (0, z1), (2.6, z1), (xb, zb)], y1, y0)
        zs = [zb + 2.6 + (z1 - 5 - zb) * (i / n) ** 0.9 for i in range(n + 1)]
        for za, ze in zip(zs, zs[1:]):
            lo, hi = za + rib / 2, ze - rib / 2
            if back_x(hi + 1.2) - back - front < 1.0:
                break
            s = s.cut(side.prism([(front, lo), (back_x(lo + 1.2) - back, lo + 1.2), (back_x(hi + 1.2) - back, hi + 1.2), (front, hi)], half + 9))
        foot = side.prism([(-CLIP_X, TOP_CLIP - 1.5, S), (0, zb + 0.4), (0, zb + 2.6), (xb - 1.0, zb + 2.6), (xb, zb + 0.4), (CLIP_X, TOP_CLIP - 1.5, S)], y1, y0)
        s = s.fuse(foot, clip()).cut(*_grooves(side, lambda z: 0.0, [z1 - 3 - 2.6 * i for i in range(13)], half + 3, 0.45, 0.4))
        return {"shoe": rail(), "soft": s.clean()}
    return halves("finray", make)


def vee():
    """Soft V jaws along the roll axis, their teeth pass through each other: pens, screwdrivers, probes. What they hold turns with the wrist."""
    t = T["vee"]
    z1, half = t["tip_z_mm"], t["half_y_mm"]
    apex, zb = t["center_dia_mm"] / math.sqrt(2), ZE + (TOP_CLIP - END) + 0.4
    bottom = math.tan(math.radians(t["clamp_deg"] - t["meet_deg"]))            # how far the other half's teeth may enter
    n, pitch = 2, (z1 - zb) / 2.5

    def make(side):
        xo = apex + 5.5
        s = side.prism([(0, zb), (0, z1), (xo, z1), (xo + 1.5, z1 - 3), (CLIP_X, TOP_CLIP - 1.5, S), (-CLIP_X, TOP_CLIP - 1.5, S)], half + 1.6, -half).fuse(clip())
        cutter = cq.Workplane("XY", origin=(0, 0, zb)).polyline([(apex, 0), (apex - 9, 9), (apex - 9, -9)]).close().extrude(60).val()
        groove = [cq.Workplane("XY", origin=(0, 0, z1 - 2.4 - 2.4 * i)).polyline([(apex + 0.6, 0), (apex - 9, 9.6), (apex - 9, -9.6)]).close().extrude(0.8).val() for i in range(10)]
        s = s.cut(*[_place(side, q) for q in (cutter, *groove)])
        for i in range(-1, n + 2):                                          # room for the other half's teeth
            z0 = zb + pitch * (i + (0.5 if not side.moving else 0.0)) - 1.0
            zt = min(z0 + pitch / 2 + 2.0, z1 + 9)
            z0 = max(z0, zb)
            if zt > z0 + 0.5 and z0 < z1:
                s = s.cut(side.prism([(-9, z0), (-9, zt), (bottom * (zt - L.JZ), zt), (bottom * (z0 - L.JZ), z0)], half + 4))
        return {"shoe": rail(), "soft": s.clean()}
    return halves("vee", make, t["clamp_deg"])


def _place(side, s):
    """A solid drawn in the closed pose in W, at x > 0, to S."""
    V = cq.Vector
    if not side.moving:
        return s.translate(V(-L.SX, 0, -L.SZ))
    s = s.rotate(V(0, 0, 0), V(0, 0, 1), 180).rotate(V(L.JX, 0, L.JZ), V(L.JX, 1, L.JZ), math.degrees(side.a))
    return s.translate(V(L.SX, 0, -L.SZ)).rotate(V(0, 0, 0), V(0, 0, 1), 180)
