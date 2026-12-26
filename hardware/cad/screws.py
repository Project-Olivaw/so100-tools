"""Screws and inserts at their places, for the assembly and the manual: {name: solid in W}. scr<length>_, ins_ and m2_ are the names the manual colours."""
import coupling as c
import geom as g
import layout as L
import rack
import tips
import wrist as w


def _at(p, out, length, dia=3.0, head=5.7):
    """`p`: under the head. `out`: towards the head."""
    into = tuple(-v for v in out)
    return g.cyl(p, into, dia, length).fuse(g.cyl(p, out, head, 0.29 * head))


def _insert(p, into):
    return g.cyl(p, into, 4.6, 5.7).cut(g.cyl(p, into, 3.0, 5.7))


def arm_side():
    b, out = L.WRIST["horn_bolt_half_mm"], {}
    (ya, yb), t = L.Y_HORNS, L.KNUCKLE["plate_mm"]
    four = [(sx * b, sy * b) for sx in (1, -1) for sy in (1, -1)]
    for i, (p, q) in enumerate(four):
        out[f"scr6_roll_{i}"] = _at((p, q, 3.0), (0, 0, 1), 6)
        out[f"scr6_knuckle_a_{i}"] = _at((L.JX + p, ya - t, L.JZ + q), (0, -1, 0), 6)
        out[f"scr6_knuckle_b_{i}"] = _at((L.JX + p, yb + t, L.JZ + q), (0, 1, 0), 6)
    for i, (x, z) in enumerate(w.SCREWS):
        out[f"scr8_door_{i}"] = _at((x, w.DOOR_Y - 1.8, z), (0, -1, 0), 8)
        out[f"ins_door_{i}"] = _insert((x, w.DOOR_Y, z), (0, 1, 0))
    m2 = latch_screw()
    return out | {"m2_latch_fixed": L.to_fixed(m2), "m2_latch_moving": L.to_moving(m2)}


def latch_screw():
    """In S."""
    return _at((c.FOOT_X + 1.3, 0, sum(L.LATCH["foot_z_mm"]) / 2), (1, 0, 0), 5, 2.0, 3.8)


def rack_station():
    z, out = (rack.Z0 + rack.Z1 + 5.0) / 2, {}
    for i, x in enumerate((-24.0, 24.0)):
        out[f"scr8_rack_{i}"] = _at((x, rack.TABLE - 2.0, z), (0, 1, 0), 8)
        out[f"ins_rack_{i}"] = _insert((x, rack.FOOT, z), (0, -1, 0))
    return out


def soft_tool(name):
    y, z = L.P["rail"]["width_mm"] / 2, tips.END + 3.6
    s, i = _at((0, y + tips.WALL_Y, z), (0, 1, 0), 8), _insert((0, y, z), (0, -1, 0))
    return {f"scr8_{name}_fixed": L.to_fixed(s), f"scr8_{name}_moving": L.to_moving(s), f"ins_{name}_fixed": L.to_fixed(i), f"ins_{name}_moving": L.to_moving(i)}
