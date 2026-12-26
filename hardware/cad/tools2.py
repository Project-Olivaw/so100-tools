"""The other three tools: hook with gate, spatula with thumb, grab."""
import math

import cadquery as cq

import geom as g
import layout as L
from tips import END, T, ZE, Side, lean_x

S = "s"


def _arc(cx, cz, r, a0, a1, n=14):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def hook():
    """A hook on the fixed side, a gate on the moving side. The load hangs in the bend, on the roll axis: motor 6 does not squeeze anything."""
    t = T["hook"]
    r, w, half, z1 = t["inside_mm"] / 2, 6.0, t["half_y_mm"], t["tip_z_mm"]
    cz = z1 - w - r
    deg = t["meet_deg"]
    inner, outer = _arc(0, cz, r, 0, 180), _arc(0, cz, r + w, 0, 180)
    f = Side(False, deg)
    end = cz - 4.0
    body = f.prism([(-4.0, END - 4, S), (r, cz - 2)] + inner + [(-r, end), (-r - w, end)] + outer[::-1] + [(6.6, END - 10, S)], half)
    m = Side(True, deg)
    q = lambda x, z: (-x, z)                                               # noqa: E731 - Side mirrors the moving half: give it mirrored points
    # The jaw closes almost straight towards +x, so the gate stops with an upright wall against the outside of the hook's end.
    gate = [(-8.6, END - 12, S), q(-1.0, ZE + 1.5), q(r - 1.5, ZE + 1.0), q(r - 1.5, ZE + 4.6), q(-r - w, end - 1.2), q(-r - w, cz + 1.0), q(-r - w - 2.0, cz + 1.0), q(-r - w - 3.6, cz - 1.0), (4.2, END - 3, S), (5.4, END - 12, S)]
    return {"fixed": {"shoe": body, "soft": None}, "moving": {"shoe": m.prism(gate, half), "soft": None}}


def spatula():
    """A thin blade that goes under flat things, and a thumb that holds them on it."""
    t = T["spatula"]
    half, b, z1 = t["half_y_mm"], t["blade_mm"], t["tip_z_mm"]
    tan = math.tan(math.radians(t["lean_deg"]))
    f = Side(False, t["meet_deg"])
    zh = ZE + 10.0                                                         # the heel: from here the blade lies on the table
    xh = 27.0
    low = lambda z: xh - (z - zh) * tan                                     # noqa: E731 - underside of the blade
    up = b / math.cos(math.radians(t["lean_deg"]))
    neck = f.prism([(-4.0, END - 9, S), (-4.6, END, S), (low(zh + 8) - up, zh + 8), (low(zh + 8), zh + 8), (xh, zh), (6.4, END - 9, S)], 8.0)
    blade = f.prism([(low(zh - 2) - up - 0.6, zh - 2), (low(z1 - 4) - up, z1 - 4), (low(z1) - 0.45, z1), (low(z1), z1), (xh + 0.4, zh - 1.0)], half)
    wings = cq.Workplane("YZ", origin=(-60, 0, 0))
    z0 = zh - L.SZ - 6
    for sy in (1, -1):                                                     # the blade widens from the neck, and its front corners are cut
        blade = blade.cut(wings.polyline([(sy * 8, z0), (sy * half, z0 + 16), (sy * (half + 9), z0 + 16), (sy * (half + 9), z0)]).close().extrude(120).val())
        blade = blade.cut(wings.polyline([(sy * (half - 5), z1 - L.SZ + 0.1), (sy * (half + 1), z1 - L.SZ + 0.1), (sy * (half + 1), z1 - L.SZ - 7)]).close().extrude(120).val())
    rib = f.prism([(low(zh + 4) - up - 3.4, zh + 4), (low(z1 - 38) - up + 0.1, z1 - 38), (low(zh + 4) - 0.2, zh + 4)], 1.2)
    m = Side(True, t["meet_deg"])
    q = lambda x, z: (-x, z)                                               # noqa: E731
    top = lambda z: low(z) - up - 0.6 * (z1 - 4 - z) / (z1 - 2 - zh)            # noqa: E731 - the blade is a little thicker towards the neck
    za, zb = z1 - 26, z1 - 8
    thumb = m.prism([(-7.0, END - 10, S), q(-10.0, ZE + 6), q(top(za) - 6, za - 7), q(top(za), za), q(top(zb), zb), q(top(zb) - 2.6, zb + 1.0), q(top(za) - 9.0, za + 1.0), q(-20.0, ZE + 8), (4.6, END - 10, S)], 7.0)
    # The blade bends, so the empty thumb stops on the stiff neck: that keeps the angle by which the arm knows this tool.
    nx = lambda z: L.SX - 4.6 + (z - ZE) * (low(zh + 8) - up - L.SX + 4.6) / 18.0    # noqa: E731 - inner side of the neck
    nose = m.prism([q(-9.0, ZE + 7.5), q(nx(ZE + 5.5), ZE + 5.5), q(nx(ZE + 11), ZE + 11), q(-4.0, ZE + 14)], 4.0)
    return {"fixed": {"shoe": neck.fuse(blade, rib), "soft": None}, "moving": {"shoe": thumb.fuse(nose), "soft": None}}


GRAB_FLOOR = ZE + T["grab"]["floor_up_mm"]                 # here the slope from the socket ends and the straight shell begins


def _funnel(a, za, b, zb):
    """Between two rectangles (x0, x1, half y) in S."""
    rect = lambda r: [(r[0], -r[2]), (r[1], -r[2]), (r[1], r[2]), (r[0], r[2])]      # noqa: E731
    return cq.Workplane("XY", origin=(0, 0, za)).polyline(rect(a)).close().workplane(offset=zb - za).polyline(rect(b)).close().loft(ruled=True).val()


def _shell(z1, x):
    """The curved back of a half, in W (closed pose)."""
    return [(x(z1) + 1.0, z1), (x(z1) + 6.2, z1 - 5.6), (x(z1) + 11.6, z1 - 12.4), (x(z1) + 15.5, z1 - 21.0)]


def grab():
    """Two equal half shells: they dive into loose things and close under them. The floor slopes at 45 degrees from the socket: it prints without
    support, and nothing falls towards the arm."""
    t = T["grab"]
    z1, half, w = t["tip_z_mm"], t["half_y_mm"], t["wall_mm"]
    x = lambda z: lean_x("grab", z)                                         # noqa: E731
    side, zt = Side(False, 0), GRAB_FLOOR
    back = x(z1) + 15.7
    sx, sz = lambda v: v - L.SX, zt - L.SZ                                  # noqa: E731
    r = (-L.STUB["tip_half_x_mm"] - L.SHOE["wall_mm"], L.STUB["tip_half_x_mm"] + L.SHOE["wall_mm"], L.STUB["tip_half_y_mm"] + L.SHOE["wall_mm"])
    outer = side.prism([(x(zt), zt), (x(z1), z1), *_shell(z1, x), (back, zt)], half).fuse(_funnel(r, END - 0.8, (sx(x(zt)), sx(back), half), sz))
    e = 1.45 * w                                                            # a wall of w, measured level on a slope of 45 degrees
    ins = side.prism([(x(zt) - 1, zt + w), (x(z1) - 1, z1), (x(z1) + 0.2, z1 - w), (x(z1) + 6.2 - w * 0.7, z1 - 5.6 - w * 0.75), (x(z1) + 11.6 - w, z1 - 12.8), (x(z1) + 15.5 - w, z1 - 21.2),
                      (back - w, zt), (x(zt) + e, zt)], half - w)
    pit = _funnel((r[0] + e, r[1] - w, r[2] - e), END + 0.6, (sx(x(zt)) + e, sx(back) - w, half - w), sz + 0.01)
    s = outer.cut(ins.fuse(pit))
    return {k: {"shoe": s, "soft": None} for k in ("fixed", "moving")}


def grab_volume_ml():
    """What the closed grab holds up to its rim."""
    t = T["grab"]
    x = lambda z: lean_x("grab", z)                                         # noqa: E731
    z1, zt, half = t["tip_z_mm"], GRAB_FLOOR, t["half_y_mm"]
    r = (-L.STUB["tip_half_x_mm"] - L.SHOE["wall_mm"], L.STUB["tip_half_x_mm"] + L.SHOE["wall_mm"], L.STUB["tip_half_y_mm"] + L.SHOE["wall_mm"])
    full = Side(False, 0).prism([(x(zt), zt), (x(z1), z1), *_shell(z1, x), (x(z1) + 15.7, zt)], half).fuse(_funnel(r, END - 0.8, (x(zt) - L.SX, x(z1) + 15.7 - L.SX, half), zt - L.SZ))
    return 2 * (full.Volume() - grab()["fixed"]["shoe"].Volume()) / 1000


ALL = {"hook": hook, "spatula": spatula, "grab": grab}
