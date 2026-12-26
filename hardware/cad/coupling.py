"""The coupling: a tapered stub on the arm, a socket in every tool half, a leaf latch between them. Everything in frame S.

A shoe is held by exactly six contacts (check.py proves it): the V of two corners at the outer side near the shoulder, the V of two corners at the
inner side near the end, and two pads on the inner half of the shoulder. The latch pulls at the outer side, so it presses all six together, and so
does the force of a grip. All other faces have free space.
"""
import math

import cadquery as cq

import geom as g
import layout as L

V = cq.Vector
SQ = math.sqrt(2)
S, H, K = L.STUB, L.SHOE, L.LATCH
LEN = S["length_mm"]
RING, GROOVE, LOWER = H["flange_z_mm"], H["groove_z_mm"], H["shoulder_z_mm"]
POCKET_HALF_Y = K["width_mm"] / 2 + 0.4
POCKET_X = 1.4                                            # floor of the latch pocket: room for the leaf to bend
FOOT_X = 0.8                                              # floor under the foot


def octagon(z, flat=0.0, outer=None, inner=None):
    """Section of the stub at depth z, each face moved outwards: `flat` the four flat sides, `outer` the corners at +x, `inner` those at -x."""
    hx, hy, c = L.stub_half(z)
    outer, inner = flat if outer is None else outer, flat if inner is None else inner
    X, Y = hx + flat, hy + flat
    co, ci = hx + hy - c + outer * SQ, hx + hy - c + inner * SQ             # x + |y| <= co at the outer side, -x + |y| <= ci at the inner
    return [(X, -(co - X)), (X, co - X), (co - Y, Y), (-(ci - Y), Y), (-X, ci - X), (-X, -(ci - X)), (-(ci - Y), -Y), (co - Y, -Y)]


def slab(z0, z1, **gaps):
    """A piece of the tapered prism from z0 to z1, with the given free space."""
    return cq.Workplane("XY", origin=(0, 0, z0)).polyline(octagon(z0, **gaps)).close().workplane(offset=z1 - z0).polyline(octagon(z1, **gaps)).close().loft(ruled=True).val()


def face_x(z):
    return L.stub_half(z)[0]


def stub(root=1.0):
    """The plug, with the pocket for the latch. `root` mm more below the shoulder, to join it to the arm part."""
    s = slab(0, LEN - 1.2)
    a, b = octagon(LEN - 1.2), g.offset_poly(octagon(LEN), -0.9)             # chamfered end: finds the opening
    s = s.fuse(cq.Workplane("XY", origin=(0, 0, LEN - 1.2)).polyline(a).close().workplane(offset=1.2).polyline(b).close().loft(ruled=True).val())
    s = s.fuse(cq.Workplane("XY", origin=(0, 0, -root)).polyline(octagon(0)).close().extrude(root).val())
    y, (z0, z1) = POCKET_HALF_Y, (K["nose_z_mm"][0] - 0.8, K["foot_z_mm"][0])
    s = s.cut(g.box(POCKET_X, 9, -y, y, z0, z1 + 0.01), g.box(FOOT_X, 9, -y, y, z1, K["foot_z_mm"][1] + 0.1))          # the foot stands against this end: pulling a shoe pushes the leaf lengthwise
    zs = sum(K["foot_z_mm"]) / 2
    return s.cut(g.cyl((FOOT_X + 0.1, 0, zs), (-1, 0, 0), L.FIT["m2_pilot_mm"], 4.1)).clean()


def latch(free=True, out=None):
    """The leaf with its nose and foot. free: as printed; otherwise pushed back by the preload, as it sits in a shoe."""
    w, t = K["width_mm"] / 2, K["leaf_mm"]
    (n0, n1), (f0, f1) = K["nose_z_mm"], K["foot_z_mm"]
    out = out if out is not None else K["preload_mm"] if free else 0.0       # out < 0: pushed in, as the rack does it
    x_of = lambda z: face_x(z) - 0.2                                          # noqa: E731 - outer face of the leaf, just inside the stub's face
    bend = lambda z: out * max(0.0, (f0 - z) / (f0 - 5.0)) ** 1.5               # noqa: E731 - the printed leaf leans out, straight again when it is home
    zs = [n0, *(n1 + (f0 - n1) * i / 6 for i in range(7))]
    front = [(x_of(z) + bend(z), z) for z in zs]
    back = [(x - t, z) for x, z in front]
    leaf = _xz(front + back[::-1], -w, w)
    foot = g.box(FOOT_X, x_of(f0) + 0.02, -w, w, f0, f1).cut(_wedge_above(f0, f1, x_of, w))
    tip = face_x(5.0) + K["nose_out_mm"] + out
    tan, ch = math.tan(math.radians(K["slope_deg"])), K["tip_chamfer_mm"]
    edge = ring_edge_x() + out                                                # here the nose touches the ring when it is home
    top = lambda x: RING[1] + tan * (x - edge)                                # noqa: E731
    x0 = x_of(n0) + bend(n0) - 0.6
    nose = _xz([(x0, top(x0)), (tip - ch, top(tip - ch)), (tip, top(tip - ch) + ch), (tip, 5.2), (x_of(n1) + bend(n1), n1), (x_of(n1) + bend(n1) - 0.6, n1)], -w, w)
    for sy in (1, -1):                                                        # bevels where the plate comes in
        nose = nose.cut(cq.Workplane("XY").polyline([(tip - 1.4, sy * w), (tip + 1, sy * w), (tip + 1, sy * (w - 2.4))]).close().extrude(20).val())
    s = leaf.fuse(foot, nose)
    zc = (f0 + f1) / 2
    hole = _slot_x(zc, L.FIT["m2_hole_mm"], 0.8, -5, 9)
    head = _slot_x(zc, 4.2, 0.8, FOOT_X + 1.3, 9)
    return s.cut(hole, head).clean()


def ring_edge_x():
    """x of the ring's lower inner edge, where the latch pulls (after its small chamfer)."""
    return face_x(RING[1]) + S["gap_mm"] + H["ring_edge_mm"]


def _xz(pts, y0, y1):
    return g.xz_prism(pts, y0, y1)


def _wedge_above(z0, z1, x_of, w):
    """What stands out of the stub's face, which leans inwards."""
    return _xz([(x_of(z0), z0 - 0.01), (9, z0 - 0.01), (9, z1 + 1), (x_of(z1 + 1), z1 + 1)], -w - 1, w + 1)


def _slot_x(z, d, travel, x0, x1):
    pl = cq.Plane(origin=(x0, 0, z), xDir=(0, 0, 1), normal=(1, 0, 0))
    return cq.Workplane(pl).slot2D(d + travel, d).extrude(x1 - x0).val()


def bands():
    """The inside of a socket, from its mouth: (z0, z1, free space per face)."""
    r, n, c = S["relief_mm"], S["gap_mm"], S["contact_mm"]
    (a0, a1), (b0, b1) = S["band_root_mm"], S["band_tip_mm"]
    return [(0, a0, dict(flat=r)), (a0, a1, dict(flat=n, outer=c, inner=n)), (a1, b0, dict(flat=r)), (b0, b1, dict(flat=n, outer=n, inner=c)), (b1, LEN, dict(flat=r))]


def cavity():
    """The inside of a socket as solids."""
    r = S["relief_mm"]
    parts = [slab(z0, z1, **gaps) for z0, z1, gaps in bands()]
    m = H["mouth_mm"]
    parts.append(cq.Workplane("XY", origin=(0, 0, -0.01)).polyline(g.offset_poly(octagon(0, flat=r), m)).close().workplane(offset=m).polyline(octagon(m, flat=r)).close().loft(ruled=True).val())
    parts.append(cq.Workplane("XY", origin=(0, 0, LEN - 0.01)).polyline(octagon(LEN, flat=r)).close().extrude(0.6).val())
    return parts


def core(z, extra=0.0):
    """Outside of the socket's wall at depth z."""
    return octagon(z, flat=S["relief_mm"] + H["wall_mm"] + extra)


def shoe(floor=True):
    """A bare socket: ring, groove, lower ring, wall. Tools add their finger to it."""
    end = LEN + 0.6 + H["floor_mm"]
    s = cq.Workplane("XY").polyline(core(0)).close().workplane(offset=end).polyline(core(end)).close().loft(ruled=True).val()
    f = H["flange_mm"]
    ring = _collar(RING[0], RING[1], f)
    low = _collar(LOWER[0], LOWER[1], f, run_out=3.0)
    s = s.fuse(ring, low)
    t = H["thumb_half_mm"]
    s = s.cut(g.box(max(p[0] for p in core(3)), 30, -t, t, -1, LOWER[1] + 6))                          # room for a thumb
    s = s.cut(*cavity())
    s = s.cut(g.box(face_x(GROOVE[1]) + 0.1, 30, -30, 30, *GROOVE))                                          # the groove goes through the outer wall
    e = H["ring_edge_mm"]
    s = s.cut(_xz([(0, RING[1] - e), (ring_edge_x() - e, RING[1] - e), (ring_edge_x(), RING[1]), (ring_edge_x(), RING[1] + 1), (0, RING[1] + 1)], -POCKET_HALF_Y, POCKET_HALF_Y))
    s = s.cut(g.box(3, face_x(LOWER[0]) + S["relief_mm"] + 0.5, -POCKET_HALF_Y, POCKET_HALF_Y, GROOVE[1] - 0.1, LOWER[0] + 1.6))    # the ramp of the nose
    return s.clean()


def seat_relief():
    """Cut from the arm's shoulder: only the inner half of a shoe rests on it."""
    return g.box(-2.0, 30, -30, 30, -H["outer_relief_mm"], 0.01)


def _collar(z0, z1, out, run_out=0.0):
    """A ring round the core, bevelled where the rack's plate comes in; run_out: its far side fades into the wall."""
    ch = H["ring_bevel_mm"]
    zs = [(z0, out if z0 == 0 else out - ch), (z0 + (0 if z0 == 0 else ch), out), (z1 - (ch if z0 == 0 else 0), out), (z1, out - ch if z0 == 0 else out)]
    if run_out:
        zs.append((z1 + run_out, 0.0))
    s = None
    for (a, ea), (b, eb) in zip(zs, zs[1:]):
        if b - a < 1e-6:
            continue
        p = cq.Workplane("XY", origin=(0, 0, a)).polyline(core(a, ea)).close().workplane(offset=b - a).polyline(core(b, eb)).close().loft(ruled=True).val()
        s = p if s is None else s.fuse(p)
    return s
