"""Calculations: what holds a shoe, how much it can move, what the parts carry. check.py prints them; nothing here was measured.

Units: mm, N, N mm, MPa. Contacts are written in frame S.
"""
import math

import numpy as np
import trimesh
from scipy.optimize import linprog, nnls

import coupling as c
import layout as L
import parts

ST, S, K = L.P["strength"], L.STUB, L.LATCH
TIP_Z = L.ARM["tip_z_mm"] - L.SZ                          # where the standard fingers end, in S


def _facet(z0, z1, i, gaps):
    """Four corners and the outward normal of face i of the stub between two depths."""
    a, b = c.octagon(z0), c.octagon(z1)
    j = (i + 1) % 8
    p = [np.array([*q, z]) for q, z in ((a[i], z0), (a[j], z0), (b[j], z1), (b[i], z1))]
    n = np.cross(p[1] - p[0], p[3] - p[0])
    n /= np.linalg.norm(n)
    if n @ np.array([*(p[0] + p[2])[:2], 0]) < 0:
        n = -n
    return p, n


def contacts():
    """[(point, normal, free space)] of every face that can touch, in both bands, and of the shoulder. Faces: 0 +x, 1 and 7 outer corners, 3 and 5 inner ones."""
    out = []
    outer, inner = (1, 7), (3, 5)
    for band, tight in ((S["band_root_mm"], outer), (S["band_tip_mm"], inner)):
        for i in range(8):
            pts, n = _facet(*band, i, None)
            gap = S["contact_mm"] if i in tight else S["gap_mm"]
            out += [(p, n, gap) for p in pts]
    e = L.SHOE["outer_relief_mm"]
    for x, y, gap in ((-10.0, 5.0, 0), (-10.0, -5.0, 0), (-4.0, 12.0, 0), (-4.0, -12.0, 0), (8.0, 10.0, e), (8.0, -10.0, e)):
        out.append((np.array([x, y, 0.0]), np.array([0, 0, 1.0]), gap))
    return out


def latch_points():
    return [np.array([(c.ring_edge_x() + L.face_x_nose) / 2, y, c.RING[1]]) for y in (3.0, -3.0)]


L.face_x_nose = c.face_x(5.0) + K["nose_out_mm"]


def play(z=None):
    """Largest movement (mm) of a point on the tool's axis at depth z, per direction, with rigid parts and the latch home: a linear program."""
    z = TIP_Z if z is None else z
    rows, lim = [], []
    for p, n, gap in contacts():
        rows.append(-np.concatenate([n, np.cross(p, n)]))                    # n . (t + w x p) = n.t + (p x n).w
        lim.append(gap)
    for p in latch_points():
        n = np.array([0, 0, 1.0])
        rows.append(np.concatenate([n, np.cross(p, n)]))
        lim.append(0.0)
    p, out = np.array([0, 0, z]), {}
    for name, d in (("+x", (1, 0, 0)), ("-x", (-1, 0, 0)), ("+y", (0, 1, 0)), ("-y", (0, -1, 0)), ("+z", (0, 0, 1))):
        d = np.array(d, float)
        r = linprog(-np.concatenate([d, np.cross(p, d)]), A_ub=np.array(rows), b_ub=lim, bounds=[(-5, 5)] * 3 + [(-1, 1)] * 3)
        out[name] = -r.fun
    d = np.array([0, 0, 1.0])
    r = linprog(-np.concatenate([np.zeros(3), d]), A_ub=np.array(rows), b_ub=lim, bounds=[(-5, 5)] * 3 + [(-1, 1)] * 3)
    out["twist_deg"] = math.degrees(-r.fun)
    return out


def six():
    """The six contacts: two outer corners at the root, two inner corners near the end, two shoulder pads. (point, normal)"""
    out = []
    for band, faces in ((S["band_root_mm"], (1, 7)), (S["band_tip_mm"], (3, 5))):
        for i in faces:
            pts, n = _facet(*band, i, None)
            out.append((sum(pts) / 4, n))
    return out + [(np.array([-7.0, y, 0.0]), np.array([0, 0, 1.0])) for y in (8.0, -8.0)]


def reactions(force, at):
    """Forces of the six contacts and of the latch (last) under an outer load on the shoe, no friction. Returns (forces, what is left over)."""
    cols = [np.concatenate([n, np.cross(p, n)]) for p, n in six()]
    p = np.array([L.face_x_nose - 0.7, 0, c.RING[1]])
    cols.append(np.concatenate([[0, 0, -1.0], np.cross(p, [0, 0, -1.0])]))
    load = np.concatenate([force, np.cross(at, force)])
    x, rest = nnls(np.array(cols).T, -load)
    return x, rest


def rank():
    return int(np.linalg.matrix_rank(np.array([np.concatenate([n, np.cross(p, n) / 10]) for p, n in six()]), tol=1e-3))


def grip_force(tool, percent=None):
    """Newton at the end of a tool with LeRobot's torque limit for it."""
    t = L.P["tools"][tool]
    pct = t["grip_percent"] if percent is None else percent
    return ST["motor_stall_nm"] * 1000 * pct / 100 / math.hypot(L.JX, t["tip_z_mm"] - L.JZ)


def latch():
    """Spring rate, forces and strain of the leaf."""
    w, t = K["width_mm"], K["leaf_mm"]
    length = K["foot_z_mm"][0] - 5.0
    rate = 3 * ST["petg_e_mpa"] * (w * t ** 3 / 12) / length ** 3
    import rack
    most = L.face_x_nose + K["preload_mm"] - rack.OUTER
    a = math.radians(K["slope_deg"])
    home = rate * K["preload_mm"]
    pull = [home / math.tan(a + math.atan(mu)) for mu in ST["friction"]]
    ramp = math.atan2(L.face_x_nose - (c.face_x(K["nose_z_mm"][1]) - 0.2), K["nose_z_mm"][1] - 5.2)
    push = [rate * most * math.tan(ramp + math.atan(mu)) for mu in ST["friction"]]
    e = L.face_x_nose - 0.7 - (c.face_x(5.0) - 0.2 - t / 2)
    hold = ST["petg_layer_mpa"] / (1 / (w * t) + e / (w * t * t / 6))
    return {"rate": rate, "most_mm": most, "side_n": rate * most, "strain": 3 * t * most / (2 * length ** 2), "seat_pull_n": pull, "push_in_n": push, "hold_n": hold, "bite_mm": L.face_x_nose - c.ring_edge_x()}


def _mesh(shape):
    v, f = shape.tessellate(0.03, 0.2)
    return trimesh.Trimesh([p.toTuple() for p in v], f)


def _modulus(poly):
    """Section modulus of a shapely polygon for bending in x (grip) and in y."""
    out = []
    for flip in (0, 1):
        area = first = second = 0.0
        for number, ring in enumerate([poly.exterior, *poly.interiors]):
            p = np.array(ring.coords)
            x, y = (p[:, 0], p[:, 1]) if not flip else (p[:, 1], -p[:, 0])
            k = x[:-1] * y[1:] - x[1:] * y[:-1]
            sgn = 1 if (number == 0) == (k.sum() > 0) else -1
            area += sgn * k.sum() / 2
            first += sgn * ((x[:-1] + x[1:]) * k).sum() / 6
            second += sgn * ((x[:-1] ** 2 + x[:-1] * x[1:] + x[1:] ** 2) * k).sum() / 12
        xs = np.array(poly.exterior.coords)[:, flip] * (1 if not flip else 1)
        cen = first / area
        inertia = second - area * cen ** 2
        out.append(inertia / max(xs.max() - cen, cen - xs.min()))
    return out


def moment(force, z_load, z, inside):
    """Bending moment (N mm) at depth z. The stub pushes the shoe outwards at the root and inwards near its end; between them the load moves from
    the shoe into the stub. inside: the stub's share, otherwise the shoe's."""
    za, zb = sum(S["band_root_mm"]) / 2, sum(S["band_tip_mm"]) / 2
    tip = force * (z_load - za) / (zb - za)                                  # force at the inner corners
    root = tip - force
    total = force * (z_load - z)
    if z >= zb:
        return 0.0 if inside else total
    stub = tip * (zb - z) - (root * (za - z) if z < za else 0.0)
    return stub if inside else max(total - stub, 0.0)


def scan(shape, z0, z1, force, z_load, inside=False, step=2.0):
    """Highest bending stress (MPa) between two depths under a force in x at z_load. Returns (stress, depth)."""
    m, worst = _mesh(shape), (0.0, 0.0)
    for z in np.arange(z0, z1, step):
        s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s is None:
            continue
        flat, _ = s.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -z], [0, 0, 0, 1.0]]))
        wx = sum(_modulus(p)[0] for p in flat.polygons_full)                  # separate pieces carry in parallel: the weaker estimate
        assert wx > 0
        worst = max(worst, (moment(force, z_load, z, inside) / wx, float(z)))
    assert worst[0] > 0, "no section found: the scan is wrong, not the part"
    return worst


def stub_stress(tool):
    f = grip_force(tool)
    return scan(c.stub(), 0.6, 26.0, f, L.P["tools"][tool]["tip_z_mm"] - L.SZ, inside=True, step=1.0)


def tool_stress(tool):
    """Across the layers: the shoes print standing. The weaker of both halves, from the end of the stub to 3 mm before the end."""
    out = []
    for side in ("fixed", "moving"):
        s = parts.tool(tool)[side, "shoe"]
        tip = L.P["tools"][tool]["tip_z_mm"] - L.SZ
        end = s.BoundingBox().zmax - 3.0
        out.append(scan(s, 1.0, min(end, tip - 3.0), grip_force(tool), tip))
    return max(out)


def rack_bend(force=8.0):
    """How far a station gives way (mm) when the arm pushes at the height of the slots: plate and two ribs as one beam."""
    r = L.RACK
    rt, rd = r["rib_mm"]
    b, t, h = 2 * r["half_width_mm"] * 0.45, r["plate_mm"], r["seat_z_mm"]     # 0.45: the windows
    a1, a2 = b * t, 2 * rt * rd
    ybar = (a1 * t / 2 + a2 * (t + rd / 2)) / (a1 + a2)
    inertia = b * t ** 3 / 12 + a1 * (ybar - t / 2) ** 2 + 2 * rt * rd ** 3 / 12 + a2 * (t + rd / 2 - ybar) ** 2
    return force * h ** 3 / (3 * ST["petg_e_mpa"] * inertia)


def funnel(force=30.0):
    """Bending stress (MPa) at the foot of the thin posts beside the funnels when the arm comes down on one, `force` across the plate at the very
    top of the narrower post. The plate prints flat, so the stress runs along the layers."""
    import rack
    r = L.RACK
    top, foot = r["funnel_run_mm"], 0.0
    worst = 0.0
    for up in (foot, top / 2):                                                  # the post gets narrower towards the top
        grow = r["funnel_mm"] * up / top
        outer = r["half_width_mm"] - (L.SX + rack.OUTER + grow)
        middle = 2 * (L.SX + rack.INNER - grow)
        b = min(outer, middle)
        assert b > 2, f"a post is only {b:.1f} mm wide"
        worst = max(worst, 6 * force * (top - up) / (b * r["thin_mm"] ** 2))
    return worst
