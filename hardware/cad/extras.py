"""Around the coupling: the door with a mast for the wrist camera, the fit test, the grip that turns the wrist into a hand tool. Frame W."""
import math

import cadquery as cq

import coupling as c
import geom as g
import layout as L
import rack
import wrist as w

V = cq.Vector
FIT = L.FIT


def _camera_plane():
    x, y, z = L.P["camera"]["at_mm"]
    d = V(-x, -y, L.P["camera"]["look_at_z_mm"] - z).normalized()              # looks this way
    return cq.Plane(origin=(x, y, z), xDir=(1, 0, 0), normal=d.toTuple())


def door_camera():
    """The door again, with a mast for the camera. Prints like the door; the camera's plate leans less than 45 degrees."""
    k = L.P["camera"]
    pl, t, half = _camera_plane(), 2.6, k["board_mm"] / 2 + 1.6
    plate = cq.Workplane(pl).workplane(offset=-t).rect(2 * half, 2 * half).extrude(t).val()
    window = cq.Workplane(pl).workplane(offset=-t - 1).rect(20, 20).extrude(t + 2).val()
    y0 = w.DOOR_Y - w.DOOR_T
    low = pl.toWorldCoords((0, -half, -t)), pl.toWorldCoords((0, -half + 12, -t)), pl.toWorldCoords((0, -half + 12, 0)), pl.toWorldCoords((0, -half, 0))
    pts = [(12.0, y0 + 1), (40.0, y0 + 1), *[(p.z, p.y) for p in (low[3], low[2], low[1], low[0])]]
    s = w.door().fuse(plate.cut(window))
    for x0 in (1.0, 14.0):                                                 # two thin walls carry it
        web = cq.Workplane("YZ", origin=(x0, 0, 0)).polyline([(y, z) for z, y in _hull(pts)]).close().extrude(2.4).val()
        s = s.fuse(web.cut(g.cyl((x0 - 1, y0 - 13.0, 22.0), (1, 0, 0), 11.0, 9)))
    h = k["holes_mm"] / 2
    for sx in (1, -1):
        for sy in (1, -1):
            o = pl.toWorldCoords((sx * h, sy * h, 1))
            s = s.cut(g.cyl(o.toTuple(), (-pl.zDir).toTuple(), FIT["m2_pilot_mm"], 9))
    return s.cut(*[g.cyl((x, y0 - 40, z), (0, 1, 0), FIT["screw_head_mm"] + 0.4, 40 + 1.2) for x, z in w.SCREWS]).clean()


def _hull(pts):
    from shapely.geometry import MultiPoint
    return list(MultiPoint(pts).convex_hull.exterior.coords)[:-1]


# ---- the fit test: one stub, one shoe, a piece of the rack
def test_stub():
    """The fixed stub on a handle, standing like in the wrist body: it prints lying on its side."""
    base = cq.Workplane("XY", origin=(0, 0, -5.0)).polyline(c.core(0, L.SHOE["flange_mm"])).close().extrude(5.0).val()
    side = max(p[1] for p in c.core(0, L.SHOE["flange_mm"]))                 # it lies on this side: a flat tab is enough to hold it
    handle = g.xz_prism([(-5, -20), (5, -20), (7, -17), (7, -4), (-7, -4), (-7, -17)], side - 8.0, side, 1.0)
    return base.cut(c.seat_relief()).fuse(c.stub(root=4.0), handle).clean()


def test_shoe(gap=None):
    """A bare socket. With `gap`: the same with another free space, marked by one or two dots on its closed end."""
    if gap is None:
        return c.shoe()
    keep, L.STUB["gap_mm"] = L.STUB["gap_mm"], gap
    try:
        s = c.shoe()
    finally:
        L.STUB["gap_mm"] = keep
    dots = 1 if gap < keep else 2
    return s.cut(*[g.cyl((-2.0 + 4.0 * i, 0, 40), (0, 0, -1), 1.6, 40 - c.LEN - 2.2) for i in range(dots)])


def test_plate():
    """One slot of the rack, short, to hold in the hand."""
    s = rack.plate().intersect(g.box(6.0, L.SX + rack.OUTER + 9.0, -99, rack.BOTTOM + 8.0, 0, rack.Z1))
    return s.clean()


# ---- the hand tool: wrist body + motor 6 without power + these two parts
def grip():
    """Bolts to the wrist body in place of the arm. The hand's axis is y, the trigger finger pulls towards it."""
    disc = g.cyl((0, 0, -7.0), (0, 0, 1), 26.0, 7.0)
    zc, a, b = -22.0, 13.0, 16.0
    def ring(y, k):
        return [(k * a * math.cos(t) * (1.0 if math.cos(t) > 0 else 1.1), zc + k * b * math.sin(t)) for t in [2 * math.pi * i / 16 for i in range(16)]]
    secs = [(-16.0, 0.80), (-8.0, 0.98), (20.0, 1.0), (45.0, 1.08), (75.0, 1.0), (92.0, 1.04), (98.0, 0.9)]
    s = disc
    for (y0, k0), (y1, k1) in zip(secs, secs[1:]):
        p = cq.Workplane(cq.Plane(origin=(0, y0, 0), xDir=(1, 0, 0), normal=(0, 1, 0))).polyline([(x, -z) for x, z in ring(y0, k0)]).close().workplane(offset=y1 - y0).polyline(
            [(x, -z) for x, z in ring(y1, k1)]).close().loft(ruled=True).val()
        s = s.fuse(p)
    s = s.cut(g.box(-6.0, 6.0, 20.0, 99.0, zc - 9.0, zc + 9.0))                       # hollow: room for the cable and a board
    b4 = L.WRIST["horn_bolt_half_mm"]
    for sx in (1, -1):
        for sy in (1, -1):
            s = s.cut(g.cyl((sx * b4, sy * b4, 0.01), (0, 0, -1), FIT["insert_hole_mm"], FIT["insert_depth_mm"]))
    return s.clean()


def trigger():
    """A lever on the knuckle's +y plate, with the same four screws: pulling it towards the hand closes the jaw."""
    y0 = L.Y_HORNS[1] + L.KNUCKLE["plate_mm"]
    t, b = 3.4, L.WRIST["horn_bolt_half_mm"]
    s = g.cyl((L.JX, y0, L.JZ), (0, 1, 0), 20.4, t)
    s = s.fuse(g.xz_prism([(L.JX, L.JZ - 9), (22.0, L.JZ - 9.0), (30.0, L.JZ - 5), (30.0, L.JZ + 3), (22.0, L.JZ + 3), (L.JX, L.JZ + 9)], y0, y0 + t))
    s = s.fuse(g.xz_prism([(20.0, L.JZ - 9.0), (30.0, L.JZ - 5.0), (30.0, L.JZ - 1), (27.0, L.JZ + 1), (20.0, L.JZ - 3.5)], y0, y0 + 46.0, 1.0))
    for sx in (1, -1):
        for sz in (1, -1):
            s = s.cut(g.cyl((L.JX + sx * b, y0 - 1, L.JZ + sz * b), (0, 1, 0), FIT["screw_hole_mm"], 9))
    return s.cut(g.cyl((L.JX, y0 - 1, L.JZ), (0, 1, 0), 7.0, 9)).clean()
