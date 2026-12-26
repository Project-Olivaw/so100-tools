"""The rack: one station per tool, a plate with two U slots whose edges go into the grooves of the shoes. Drawn in W with a tool parked:
x sideways, y DOWN (the arm comes with its camera on top), z away from the arm. The feet are sectors of a ring round the arm's pan axis.
"""
import math

import cadquery as cq

import coupling as c
import geom as g
import layout as L

V = cq.Vector
R = L.RACK
Z0 = L.SZ + L.SHOE["groove_z_mm"][0] + (L.SHOE["groove_z_mm"][1] - L.SHOE["groove_z_mm"][0] - R["plate_mm"]) / 2       # the plate's face towards the arm
Z1 = Z0 + R["plate_mm"]
TOP = -(R["straight_mm"] + R["funnel_run_mm"])              # upper edge of the plate
TABLE = R["seat_z_mm"]                                     # y of the table
FOOT = TABLE - R["foot_mm"]                                # y of the foot's upper face
INNER = -(max(p[0] for p in c.core(L.SHOE["groove_z_mm"][0])) + R["slot_gap_mm"])       # slot edges in S
AIM = Z0 + R["thin_mm"] / 2 - L.SZ - sum(L.SHOE["groove_z_mm"]) / 2       # the tool comes down this much beside its seat (negative: nearer to the arm), so that the thin part meets the middle of the groove
OUTER = c.face_x(L.SHOE["groove_z_mm"][0]) + 0.32
BOTTOM = max(p[1] for p in c.core(L.SHOE["groove_z_mm"][0])) + R["slot_gap_mm"]


def corner_sum():
    """The slot's 45 degree corners lie on |x| + y = this."""
    return max(x + y for x, y in c.core(L.SHOE["groove_z_mm"][0])) + R["slot_gap_mm"] * math.sqrt(2)


def slot(sign, grow=0.0):
    """Outline of one slot in x, y of W, `grow` wider on every side; sign +1 for the fixed side."""
    f, y0 = R["funnel_mm"], -R["straight_mm"]
    d, OUTER, INNER, BOTTOM = corner_sum() + grow * math.sqrt(2), globals()["OUTER"] + grow, globals()["INNER"] - grow, globals()["BOTTOM"] + grow
    pts = [(OUTER, y0), (OUTER, d - OUTER), (d - BOTTOM, BOTTOM), (BOTTOM - d, BOTTOM), (INNER, d + INNER), (INNER, y0), (INNER - f, TOP), (INNER - f, TOP - 9), (OUTER + f, TOP - 9), (OUTER + f, TOP)]
    return [(sign * (L.SX + x), y) for x, y in pts]


def _loft(a, z0, b, z1):
    return cq.Workplane("XY", origin=(0, 0, z0)).polyline(a).close().workplane(offset=z1 - z0).polyline(b).close().loft(ruled=True).val()


def _xy(pts, z0, z1):
    return cq.Workplane("XY", origin=(0, 0, z0)).polyline(pts).close().extrude(z1 - z0).val()


def plate():
    """Prints lying on its face towards the arm, ribs up, no support."""
    w, (rt, rd) = R["half_width_mm"], R["rib_mm"]
    ch = 5.0
    s = _xy([(-w, FOOT), (-w, TOP + ch), (-w + ch, TOP), (w - ch, TOP), (w, TOP + ch), (w, FOOT)], Z0, Z1)
    s = s.cut(_xy(slot(1), Z0 - 1, Z1 + 1), _xy(slot(-1), Z0 - 1, Z1 + 1))
    e = R["slot_edge_mm"]
    for sign in (1, -1):
        a, b = slot(sign), slot(sign, e)
        s = s.cut(_loft(b, Z0 - 0.01, a, Z0 + e), _loft(a, Z1 - e, b, Z1 + 0.01))
    # The funnel is cut into a thin, flat upper part; below it the plate grows to its full thickness. A small bevel on top. No support anywhere.
    y0, t = -R["straight_mm"], R["thin_mm"]
    cutter = lambda pts: cq.Workplane("YZ", origin=(-60, 0, 0)).polyline(pts).close().extrude(120).val()       # noqa: E731
    s = s.cut(cutter([(TOP - 1, Z0 + t), (y0, Z0 + t), (y0 + R["ramp_mm"], Z1 + 0.01), (TOP - 1, Z1 + 0.01)]))
    s = s.cut(cutter([(TOP - 0.01, Z0 - 0.01), (TOP + 0.6, Z0 - 0.01), (TOP - 0.01, Z0 + 0.6)]))
    # Windows below the slots: less plastic, and the arm's camera sees the table.
    ya, yb = BOTTOM + 13.0, FOOT - 15.0
    for sx in (1, -1):
        s = s.cut(_xy([(sx * 3.2, ya + 9), (sx * 3.2, yb), (sx * (w - rt - 3.0), yb), (sx * (w - rt - 3.0), ya + 2), (sx * 14.0, ya)], Z0 - 1, Z1 + 1))
    ribs = []
    for sx in (1, -1):
        x0, x1 = sorted((sx * (w - rt), sx * w))
        ribs.append(cq.Workplane("YZ", origin=(x0, 0, 0)).polyline([(BOTTOM + 2, Z1 - 0.01), (BOTTOM + 2 + rd, Z1 + rd - 3), (FOOT - 30, Z1 + rd), (FOOT, Z1 + rd + 9), (FOOT, Z1 - 0.01)]).close().extrude(x1 - x0).val())
    toe = g.box(-w, w, FOOT - 9.0, FOOT, Z0, Z1 + 5.0)
    s = s.fuse(*ribs, toe)
    for x in (-24.0, 24.0):
        s = s.cut(g.cyl((x, FOOT + 0.01, (Z0 + Z1 + 5.0) / 2), (0, -1, 0), L.FIT["insert_hole_side_mm"], L.FIT["insert_depth_mm"]))
    return s.clean()


def foot():
    """A sector of a ring: feet side by side place the tools at equal pan angles. Keys join them; two holes for screws, or tape under it."""
    a, (r0, r1) = math.radians(R["station_deg"] / 2), R["foot_r_mm"]
    u = R["seat_u_mm"]                                                       # W's origin is this far from the pan axis: z = r - u
    pts = [(-r0 * math.tan(a), r0 - u), (-r1 * math.tan(a), r1 - u), (r1 * math.tan(a), r1 - u), (r0 * math.tan(a), r0 - u)]
    s = _xz(pts, FOOT, TABLE)
    s = s.cut(_xz([(-19, 26.0), (-15, 22.0), (15, 22.0), (19, 26.0), (19, Z0 - 6), (-19, Z0 - 6)], FOOT - 1, TABLE + 1))       # less plastic
    zc = (Z0 + Z1 + 5.0) / 2
    for x in (-24.0, 24.0):
        s = s.cut(g.cyl((x, FOOT - 1, zc), (0, 1, 0), L.FIT["screw_hole_mm"], 9), g.cyl((x, TABLE + 0.01, zc), (0, -1, 0), L.FIT["screw_head_mm"], 2.02))
        s = s.cut(g.cyl((x * 1.05, FOOT - 1, r1 - u - 8.0), (0, 1, 0), 4.4, 9))
    for sx in (1, -1):
        for r in (r0 + 14, r1 - 14):
            s = s.cut(_place_key(key(0.12), sx, r - u, a))
    return s.clean()


def _xz(pts, y0, y1):
    return g.xz_prism(pts, y0, y1)


def key(grow=0.0):
    """A bow tie that joins two feet. Centred on the joint, in x and z."""
    n, w, t = 2.4 + grow, 5.0 + grow, 7.0 + grow
    return _xz([(0, -n), (t, -w), (t, w), (0, n), (-t, w), (-t, -w)], FOOT - (0 if grow == 0 else 1), TABLE - 0.8 + (0 if grow == 0 else 0))


def _place_key(k, sx, z, a):
    return k.rotate(V(0, 0, 0), V(0, 1, 0), sx * math.degrees(a)).translate(V(sx * (z + R["seat_u_mm"]) * math.tan(a), 0, z))


def keys(sx=1):
    a, (r0, r1) = math.radians(R["station_deg"] / 2), R["foot_r_mm"]
    return [_place_key(key(), sx, r - R["seat_u_mm"], a) for r in (r0 + 14, r1 - 14)]
