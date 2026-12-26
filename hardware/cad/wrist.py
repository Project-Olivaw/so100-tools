"""The arm side: the wrist body with motor 6 and the fixed stub, its door, and the knuckle that turns with motor 6. Frame W.

Motor 6 slides in along y (from -y, together with the knuckle), stands between the lip, the spine, the floor and the head, and the door closes it.
Its own 2 mm holes are not used. The body replaces the official Wrist_Roll part and the knuckle the Moving_Jaw part; both bolt to the same horns.
"""
import math

import cadquery as cq

import coupling as c
import geom as g
import layout as L

V = cq.Vector
F, W, KN = L.SERVO, L.WRIST, L.KNUCKLE
FIT = L.FIT
FLOOR_Z = (W["hub_mm"], L.CASE_Z[0] - F)
HEAD_Z = L.CASE_Z[1] + F
SPINE_X = (L.CASE_X[1] + F, 27.6)
LIP_X = (L.CASE_X[0] - F - 2.6, L.CASE_X[0] - F)
CHEEK_Y = L.Y_RAILS[1] + F                                # the servo's rails stand on this plane
OUT_Y = 18.4                                              # the knuckle's plate passes just over this face
DOOR_Y = L.Y_RAILS[0] - F                                 # and the door closes this one
DOOR_T = 3.0
SCREWS = [(21.2, 12.2), (21.2, 26.0), (21.2, 39.6)]       # x, z of the door's three M3
EDGE = 2.6                                                # facet along the outer edges
PLATE = 3.4                                               # floor between its two ribs
TOP = L.SZ
HALF = 10.2                                               # half width of the knuckle's plates


def _y(pts, y0, y1, ch=0.0):
    return g.xz_prism(pts, y0, y1, ch)


def _plate_hull(z0, z1, grow=0.0):
    """The shoulder under a shoe: the outline of the ring."""
    pts = c.core(0, L.SHOE["flange_mm"] + grow)
    return cq.Workplane("XY", origin=(L.SX, 0, z0)).polyline(pts).close().extrude(z1 - z0).val()


def body():
    """Prints lying on its +y face: every pocket opens upwards, and the layers run along the stub."""
    x0, x1 = SPINE_X
    hub = g.cyl((0, 0, 0), (0, 0, 1), W["hub_dia_mm"], FLOOR_Z[1])
    floor = _y([(LIP_X[0], FLOOR_Z[0] + 2.0), (LIP_X[0] + 2.0, FLOOR_Z[0]), (x1 - 5, FLOOR_Z[0]), (x1, FLOOR_Z[0] + 5), (x1, FLOOR_Z[1]), (LIP_X[0], FLOOR_Z[1])], DOOR_Y, OUT_Y)
    under = g.box(LIP_X[0] - 1, x1 + 1, DOOR_Y + 2.6, OUT_Y - 2.6, 0, FLOOR_Z[1] - PLATE)
    lip = _y([(LIP_X[0], FLOOR_Z[1] - 1), (LIP_X[1], FLOOR_Z[1] - 1), (LIP_X[1], FLOOR_Z[1] + 7.0), (LIP_X[0] + 1.2, FLOOR_Z[1] + 7.0), (LIP_X[0], FLOOR_Z[1] + 5.5)], DOOR_Y, OUT_Y)
    top = TOP - 3.0
    outline = [(x0, FLOOR_Z[0]), (x1 - 5, FLOOR_Z[0]), (x1, FLOOR_Z[0] + 5), (x1, top), (x0 - 1, top), (x0 - 1, HEAD_Z), (x0, HEAD_Z)]
    spine = _y(outline, DOOR_Y, OUT_Y)
    hollow = _y([(x0 + 2.2, FLOOR_Z[1] - 2.0), (x1 - 2.2, FLOOR_Z[1] - 2.0), (x1 - 2.2, HEAD_Z - 0.5), (x0 + 2.2, HEAD_Z - 0.5)], DOOR_Y - 1, OUT_Y - 2.2)
    posts = [g.cyl((x, DOOR_Y, z), (0, 1, 0), 9.0, OUT_Y - DOOR_Y).intersect(_y(outline, DOOR_Y, OUT_Y)) for x, z in SCREWS]
    spine = spine.cut(hollow).fuse(*posts)
    # The head: over the servo's far end, then up to the shoulder the shoe stands on.
    head = _y([(1.0, HEAD_Z), (x1, HEAD_Z), (x1, top), (9.4, top), (4.4, HEAD_Z + 2.8), (2.4, HEAD_Z + 2.8), (1.0, HEAD_Z + 1.4)], DOOR_Y, OUT_Y)
    block = _plate_hull(HEAD_Z, TOP).intersect(g.box(0, x1, -40, 40, 0, 99))
    # The cheek: two rails of the servo stand on it. It stays under the knuckle and out of its way.
    cheek = _y([(-8.2, FLOOR_Z[1] - 1), (x0 + 1, FLOOR_Z[1] - 1), (x0 + 1, HEAD_Z + 1), (1.0, HEAD_Z + 1), (-6.4, 26.0), (-8.2, 24.0)], CHEEK_Y, OUT_Y)
    ridge = L.FITS["ridge"]["output_half_width_mm"] + 0.4
    ch = 0.8                                                                  # the ridge has square corners at its far end: a larger bevel here would touch them
    window = _y([(-20, L.JZ - ridge), (x0 - ch, L.JZ - ridge), (x0, L.JZ - ridge + ch), (x0, L.JZ + ridge - ch), (x0 - ch, L.JZ + ridge), (-20, L.JZ + ridge)], 0, 40)
    s = g.union(floor.cut(under), hub, lip, spine, head, block, cheek.cut(window))
    core = _y([(8.6, HEAD_Z + 2.0), (15.2, HEAD_Z + 2.0), (15.2, HEAD_Z + 4.4), (11.0, HEAD_Z + 4.4)], DOOR_Y - 1, OUT_Y - 2.2)      # a hollow under the seat
    s = s.cut(core)
    for sy, y_edge in ((1, OUT_Y), (-1, DOOR_Y)):
        s = s.cut(_corner(x1, y_edge, EDGE, sy))
    s = s.cut(L.to_fixed(c.seat_relief())).fuse(L.to_fixed(c.stub(root=6.0)))
    b = W["horn_bolt_half_mm"]
    for sx in (1, -1):
        for sy in (1, -1):
            s = s.cut(g.cyl((sx * b, sy * b, -1), (0, 0, 1), FIT["screw_hole_mm"], 12), g.cyl((sx * b, sy * b, 3.0), (0, 0, 1), FIT["screw_head_mm"], 12))
    s = s.cut(g.cyl((0, 0, -1), (0, 0, 1), 7.0, 20))
    for x, z in SCREWS:
        s = s.cut(g.cyl((x, DOOR_Y - 0.01, z), (0, 1, 0), FIT["insert_hole_mm"], FIT["insert_depth_mm"]), g.cyl((x, DOOR_Y - 0.01, z), (0, 1, 0), 3.2, 12))
    return s.cut(_lead_in()).clean()


def _corner(x, y, ch, sy):
    """Cuts the long outer edge of the spine at 45 degrees; leaves the shoulder alone."""
    return cq.Workplane("XY").polyline([(x - ch, y + sy * 0.01), (x + 9, y + sy * 0.01), (x + 9, y - sy * (ch + 9)), (x + 0.01, y - sy * ch)]).close().extrude(TOP + 1).val()


def _lead_in():
    a = L.FITS["fit"]["lead_in_mm"]
    lo, hi = (L.CASE_X[0] - F, L.CASE_Z[0] - F), (L.CASE_X[1] + F, L.CASE_Z[1] + F)
    r = lambda e: [(lo[0] - e, lo[1] - e), (hi[0] + e, lo[1] - e), (hi[0] + e, hi[1] + e), (lo[0] - e, hi[1] + e)]              # noqa: E731
    return cq.Workplane(cq.Plane(origin=(0, DOOR_Y - 0.01, 0), xDir=(1, 0, 0), normal=(0, 1, 0))).polyline([(x, -z) for x, z in r(a)]).close().workplane(offset=a).polyline(
        [(x, -z) for x, z in r(0)]).close().loft(ruled=True).val()


def _edge(z):
    """Where the inner edge of the knuckle's plate is, at height z, with the jaw at the empty angle."""
    a = math.radians(-L.P["jaw"]["empty_deg"])
    along = (z - L.JZ + HALF * math.sin(a)) / math.cos(a)
    return L.JX + HALF * math.cos(a) + along * math.sin(a), z


def door():
    """Closes the servo's side: it touches both rails; the ridge and the plugs stay free."""
    y0, y1 = DOOR_Y - DOOR_T, DOOR_Y
    rear = L.FITS["ridge"]["rear_half_width_mm"] + 0.4
    x0, x1, zb = SPINE_X[0], SPINE_X[1] - EDGE, FLOOR_Z[1] - 4.0
    stop = [_edge(z) for z in (HEAD_Z + 2.4, HEAD_Z - 4.5)]                   # the knuckle's plate meets this edge at the empty angle
    pts = [(-2.6, zb), (x1 - 3, zb), (x1, zb + 3), (x1, TOP - 4), (9.4, TOP - 4), (3.2, HEAD_Z + 2.4), *stop, (-2.6, HEAD_Z - 8.5)]
    s = g.xz_prism(pts, y0, y1)
    s = s.cut(_y([(-9, L.JZ - rear), (x0 - 4.0, L.JZ - rear), (x0 - 0.6, L.JZ - rear + 3.4), (x0 - 0.6, L.JZ + rear - 3.4), (x0 - 4.0, L.JZ + rear), (-9, L.JZ + rear)], y0 - 1, y1 + 1))
    for x, z in SCREWS:
        s = s.cut(g.cyl((x, y0 - 1, z), (0, 1, 0), FIT["screw_hole_mm"], 9), g.cyl((x, y0 - 1, z), (0, 1, 0), FIT["screw_head_mm"], 1.0 + DOOR_T - 1.8))
    return s.clean()


def knuckle():
    """Two plates on motor 6's horns, a bridge in front of its case, the moving stub. Drawn with motor 6 at 0."""
    (ya, yb), t = L.Y_HORNS, KN["plate_mm"]
    z0, z1 = L.JZ + KN["bridge_z_mm"], TOP
    half = HALF
    def plate(y0):
        ears = g.cyl((L.JX, y0, L.JZ), (0, 1, 0), 2 * half, t)
        arm = _y([(L.JX - half, L.JZ), (L.JX + half, L.JZ), (L.JX + half, z1 - 1.2), (L.JX + half - 1.2, z1), (L.JX - half + 1.2, z1), (L.JX - half, z1 - 1.2)], y0, y0 + t)
        return ears.fuse(arm)
    bridge = _y([(L.JX - half, z0), (L.JX + half, z0), (L.JX + half, z1 - 1.2), (L.JX + half - 1.2, z1), (L.JX - half + 1.2, z1), (L.JX - half, z1 - 1.2)], ya - t, yb + t)
    s = g.union(plate(ya - t), plate(yb), bridge)
    pts = c.core(0, L.SHOE["flange_mm"])
    seat = cq.Workplane("XY", origin=(L.JX, 0, z0 + 1.5)).polyline(pts).close().extrude(z1 - z0 - 1.5).val()
    s = s.fuse(seat).cut(L.to_moving(c.seat_relief())).fuse(L.to_moving(c.stub(root=4.0)))
    # Bevels: the shoulders beside the stub, and the inside corners stay full for strength.
    for sy, y_out in ((1, yb + t), (-1, ya - t)):
        e = 6.5
        s = s.cut(cq.Workplane("YZ", origin=(L.JX - 20, 0, 0)).polyline([(y_out - sy * e, z1 + 0.01), (y_out + sy * 1, z1 + 0.01), (y_out + sy * 1, z1 - e - 1)]).close().extrude(40).val())
        y_in = yb if sy > 0 else ya
        s = s.fuse(cq.Workplane("YZ", origin=(L.JX - half + 1.0, 0, 0)).polyline([(y_in, z0 + 0.5), (y_in - sy * 1.6, z0 + 0.5), (y_in, z0 - 1.6)]).close().extrude(2 * half - 2.0).val())
    b = L.WRIST["horn_bolt_half_mm"]
    for sx in (1, -1):
        for sz in (1, -1):
            s = s.cut(g.cyl((L.JX + sx * b, -40, L.JZ + sz * b), (0, 1, 0), FIT["screw_hole_mm"], 80))
    s = s.cut(g.cyl((L.JX, -40, L.JZ), (0, 1, 0), 7.0, 80))
    return s.clean()


def stub_strength_section(z):
    """Second moments of the stub's section at depth z, pocket taken out: (area, Z for a push along x, Z along y). mm units."""
    f = c.stub().intersect(g.box(-20, 20, -20, 20, z - 0.01, z + 0.01))
    face = max(f.Faces(), key=lambda q: q.Area() if abs(q.normalAt().z) > 0.9 else 0)
    ctr = face.Center()
    m = cq.Shape.matrixOfInertia(face)
    bb = face.BoundingBox()
    return face.Area(), m[1][1] / max(bb.xmax - ctr.x, ctr.x - bb.xmin), m[0][0] / max(bb.ymax - ctr.y, ctr.y - bb.ymin)

