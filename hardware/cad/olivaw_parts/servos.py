# Olivaw makerkit file. Do not edit it in a project: change it in olivaw-makerkit and run `kit apply`.
"""Servos: Tower Pro MG90S micro servo with its horn, Feetech STS3215 bus servo with both horns and its
cable. Each docstring gives the frame. Sources: SOURCES.md, section "Servos".
"""
import math
import pathlib
import tomllib

import cadquery as cq

from .bits import Bag
from .core import Hole, Part, Point, check_leaves, frame_of
from .geom import box, cbox, cut, cylz, lathe, prism, soft, tube, wire

MG = dict(len=22.8, wid=12.2, hgt=22.5, tab_span=32.5, tab_pitch=27.8, tab_t=2.5, tab_z=15.9,
          shaft_from_end=5.9, boss_d=11.8, boss_h=4.0, horn_hub_d=7.6, horn_h=4.5, arm_t=1.6,
          root_w=5.6, tip_w=4.0, arm_len=16.0, holes_r=(10.0, 13.5))


def _horn_arm(hub_d, root_w, tip_w, length, t, z0, angle=0.0):
    """Flat tapered arm from the axis along +x, rounded tip, `t` thick from z0."""
    pts = [(0, -root_w / 2), (length - tip_w / 2, -tip_w / 2), (length - tip_w / 2, tip_w / 2), (0, root_w / 2)]
    arm = prism(pts, z0, t).fuse(cylz(length - tip_w / 2, 0, z0, z0 + t, tip_w)).clean()
    return arm.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), angle) if angle else arm


def mg90s(detail="full", horn="single", lead_mm=40.0):
    """Tower Pro MG90S. z = 0 on the underside of the mounting tabs; the output shaft on the z axis
    pointing +z; the case runs along +x (the shaft sits near the -x end); the cable leaves the +x end."""
    m = MG
    b = Bag()
    x0, x1 = -m["shaft_from_end"], m["len"] - m["shaft_from_end"]
    zb, zt = -m["tab_z"], m["hgt"] - m["tab_z"]
    w = m["wid"] / 2
    b.add("plastic_black.case", box(x0, x1, -w, w, zb + 3.0, zt - 4.0))
    b.add("plastic_black.bottom", box(x0, x1, -w, w, zb, zb + 2.9))
    b.add("plastic_black.top", box(x0, x1, -w, w, zt - 3.9, zt))
    xc = (x0 + x1) / 2
    for sx in (1, -1):                                             # the two tabs, outside the case
        hx = xc + sx * m["tab_pitch"] / 2
        end = xc + sx * m["tab_span"] / 2
        tab = box(min(end, x0 if sx < 0 else x1), max(end, x0 if sx < 0 else x1), -w, w, 0.0, m["tab_t"])
        slot = box(hx, hx + 4, -0.6, 0.6, -1, 4) if sx > 0 else box(hx - 4, hx, -0.6, 0.6, -1, 4)
        b.add("plastic_black.tabs", cut(tab, cylz(hx, 0, -1, 4, 2.2), slot))   # hole, slot to the tab end
    holes = [Hole(xc + sx * m["tab_pitch"] / 2, 0.0, 0.0, 2.2, (0, 0, -1), "tab hole, 2 mm screw") for sx in (1, -1)]
    b.add("plastic_black.boss", lathe([(0, zt), (m["boss_d"] / 2, zt), (m["boss_d"] / 2, zt + 1.6),
                                       (3.0, zt + 2.2), (0, zt + 2.2)]))
    b.add("plastic_black.idler", cylz(10.0, 0, zt, zt + 1.2, 6.0))                 # second gear bump
    b.add("brass.spline", cylz(0, 0, zt + 2.2, zt + m["boss_h"], 4.8))
    if detail == "full":
        for sx in (1, -1):
            for sy in (1, -1):
                b.add("steel_dark.screw", cylz(xc + sx * 9.6, sy * 4.4, zb - 0.6, zb, 2.6))
        b.add("wrap_blue.label", box(x0 + 2.0, x1 - 2.0, -w - 0.05, -w, zb + 4.0, -1.0))
    if horn:
        zh = zt + m["boss_h"]
        hub = cylz(0, 0, zh, zh + m["horn_h"], m["horn_hub_d"])
        arms = [_horn_arm(m["horn_hub_d"], m["root_w"], m["tip_w"], m["arm_len"], m["arm_t"], zh, a)
                for a in ({"single": (0,), "double": (0, 180), "cross": (0, 90, 180, 270)}[horn])]
        shape = hub
        for a in arms:
            shape = shape.fuse(a)
        b.add("plastic_white.horn", shape.clean())
        b.add("steel_dark.horn_screw", cylz(0, 0, zh + m["horn_h"], zh + m["horn_h"] + 0.8, 3.8))
        if detail == "full":
            for r in m["holes_r"]:
                b.add("lens", cylz(r, 0, zh + m["arm_t"], zh + m["arm_t"] + 0.02, 1.2))
    zc = zb + 2.0
    for i, f in enumerate(("wire_brown", "wire_red", "wire_orange")):
        y = (i - 1) * 1.1
        b.add(f, wire([(x1 - 0.5, y, zc), (x1 + lead_mm, y, zc)], 1.0))
    b.add("plastic_black.plug", box(x1 + lead_mm, x1 + lead_mm + 14.0, -3.9, 3.9, zc - 1.25, zc + 1.25))
    subs = check_leaves(b.subs(["plastic_black.case"]))
    return Part(
        key="mg90s", title="Tower Pro MG90S micro servo", prefix="ref_",
        frame=frame_of(mg90s.__doc__),
        subs=subs, nominal=(m["tab_span"], m["wid"], None), nominal_src="mg90s", mass_g=13.4,
        mass_src="[measure] the usual listing value",
        holes=holes,
        points={"shaft": Point((0, 0, zt + m["boss_h"]), (0, 0, 1), "horn seat on the spline"),
                "cable": Point((x1, 0, zc), (1, 0, 0))},
        dims={"body_mm": ((m["len"], m["wid"], m["hgt"]), "mg90s"), "tab_span_mm": (m["tab_span"], "mg90s"),
              "tab_hole_pitch_mm": (m["tab_pitch"], "mg90s"), "shaft_from_end_mm": (m["shaft_from_end"], "mg90s [measure]"),
              "boss_mm": ((m["boss_d"], m["boss_h"]), "[measure]")},
        detail=detail, body_leaves=["plastic_black.case", "plastic_black.bottom", "plastic_black.top", "plastic_black.tabs"])


FIT_FILE = pathlib.Path(__file__).with_name("sts3215_fit.toml")
FIT_SRC = "sts3215_fit.toml"


def sts3215(detail="full", rear_horn=True, cable_mm=60.0):
    """Feetech STS3215 bus servo. z = 0 on the highest face of the output side (the ridge); the output axis is the z
    axis (horn up, +z); the case runs along +x away from the horn end; the two 3-pin connectors are on the rear side.
    Every size comes from sts3215_fit.toml, the file the printed pockets are cut from. The case screws sit on the
    strips beside the ridges, 1.1 and 1.9 mm deeper than the ridges. The point `middle` is the middle of the case: it
    is not halfway between the two ridges."""
    f = tomllib.loads(FIT_FILE.read_text())
    c, z, r, h, hn, sh, cn = (f[k] for k in ("case", "z", "ridge", "holes", "horn", "shaft", "connector"))
    b = Bag()
    near, far, W = -c["axis_from_horn_end_mm"], c["length_mm"] - c["axis_from_horn_end_mm"], c["width_mm"] / 2
    ztop, zbot = z["core_top_mm"], z["core_bottom_mm"]
    ch, end = c["horn_end_chamfer_mm"], far - c["draft_mm"]
    core = prism([(near, W - ch), (near + ch, W), (far, W), (far, -W), (near + ch, -W), (near, -W + ch)], zbot, ztop - zbot)
    b.add("plastic_black.case", soft(core, c["far_end_radius_mm"], "|Z and >X"))

    def cover(z_core, z_rail, z_ridge, x0, x1, half):
        """One cover: the plate with the flat strips, and the ridge on it. Both are cut away round the horn."""
        lo, hi = sorted((z_core, z_rail))
        plate = soft(box(c["cover_from_axis_mm"], end, -W, W, lo, hi), c["far_end_radius_mm"], "|Z and >X")
        lo2, hi2 = sorted((z_rail, z_ridge))
        horn = cylz(0, 0, z["ridge_bottom_mm"] - 1, z["ridge_top_mm"] + 1, c["horn_clearance_dia_mm"])
        return cut(plate, horn), cut(box(x0, x1, -half, half, lo2, hi2), horn)

    b.add("plastic_black.cover", *cover(ztop, z["rails_top_mm"], z["ridge_top_mm"], c["cover_from_axis_mm"],
                                        r["output_end_from_axis_mm"], r["output_half_width_mm"]))
    plate, ridge = cover(zbot, z["rails_bottom_mm"], z["ridge_bottom_mm"], *r["rear_x_mm"], r["rear_half_width_mm"])
    cx, wx, wy = cn["centre_from_axis_mm"], cn["window_x_mm"], cn["window_half_width_mm"]
    b.add("plastic_black.cover", cut(plate, box(cx - wx / 2, cx + wx / 2, -wy, wy, z["rails_bottom_mm"] - 1, zbot)), ridge)

    face, back = z["horn_face_mm"], z["horn_back_mm"]
    b.add("steel.spline", cylz(0, 0, ztop, back, sh["spline_dia_mm"]))
    rs, rh, rd = sh["spline_dia_mm"] / 2, hn["hub_dia_mm"] / 2, hn["dia_mm"] / 2
    b.add("alu.horn", lathe([(rs, ztop + 0.3), (rh, ztop + 0.3), (rh, back), (rd, back), (rd, face), (0, face), (0, back), (rs, back)]))
    b.add("steel_dark.horn_screw", cylz(0, 0, face, face + hn["screw_head_proud_mm"], hn["screw_head_dia_mm"]))
    holes = []
    for zs, axis, second, what in ((z["rails_top_mm"], (0, 0, -1), h["output_second_row_from_axis_mm"], "output face, 2 mm self-tapping"),
                                   (z["rails_bottom_mm"], (0, 0, 1), h["rear_second_row_from_axis_mm"], "rear face, 2 mm self-tapping")):
        for x in (second, h["first_row_from_axis_mm"]):
            for sy in (1, -1):
                holes.append(Hole(x, sy * h["across_mm"] / 2, zs, h["dia_mm"], axis, what))
    for o in holes:
        z0, z1 = (o.z, o.z + 0.02) if o.axis[2] < 0 else (o.z - 0.02, o.z)       # decal just proud of the face
        b.add("lens", cylz(o.x, o.y, z0, z1, o.dia))
    rear_end = zbot - sh["rear_proud_mm"]
    b.add("steel.rear_shaft", cylz(0, 0, rear_end, zbot, sh["rear_dia_mm"]))
    rear_face, rear_back = z["rear_horn_face_mm"], z["rear_horn_back_mm"]
    if rear_horn:                                        # the idle horn is a ring on the rear shaft
        b.add("alu.rear_horn", tube((0, 0, rear_face), (0, 0, 1), hn["dia_mm"], sh["rear_dia_mm"], rear_back - rear_face))
    if detail == "full":
        for i in range(4):
            x, y = (hn["bolt_circle_mm"] / 2 * g(math.radians(45 + 90 * i)) for g in (math.cos, math.sin))
            b.add("lens", cylz(x, y, face, face + 0.02, 2.5))
            if rear_horn:
                b.add("lens", cylz(x, y, rear_face - 0.02, rear_face, 2.5))
        b.add("wrap_grey.label", box(12.0, far - 5.0, -W - 0.05, -W, zbot + 6.0, ztop - 6.0))
    # The two 5264 sockets stand in the window of the rear cover; how far out, and the plug, are drawn, not measured.
    zp, yp = z["rails_bottom_mm"], cn["socket_from_middle_mm"]
    for sy in (1, -1):
        b.add("plastic_white.socket", cbox(cx, sy * yp, zp, wx - 0.4, 7.6, zbot - zp))
    b.add("plastic_white.plug", cbox(cx, yp, zp - 6.9, wx - 0.4, 7.6, 6.9))
    for i, w in enumerate(("wire_white", "wire_red", "wire_black")):
        y, zw = yp + (i - 1) * 2.5, zp - 6.9
        b.add(w, wire([(cx, y, zw), (cx, y, zw - 3.0), (cx + cable_mm, y, zw - 3.0)], 1.2))
    subs = check_leaves(b.subs(["plastic_black.case"]))
    src = FIT_SRC if f["fit"]["state"] == "measured" else FIT_SRC + " [measure]"
    return Part(
        key="sts3215", title="Feetech STS3215 bus servo (12 V, 30 kg cm)", prefix="ref_",
        frame=frame_of(sts3215.__doc__),
        subs=subs, nominal=(c["length_mm"], c["width_mm"], c["overall_height_mm"]), nominal_src=src, mass_g=55.0,
        mass_src="sts3215 [measure]",
        holes=holes,
        points={"output": Point((0, 0, face), (0, 0, 1), "outer face of the output horn; 4 holes on a 14 mm circle"),
                "rear": Point((0, 0, rear_face), (0, 0, -1), "outer face of the rear horn"),
                "connector": Point((cx, 0.0, z["ridge_bottom_mm"]), (0, 0, -1), "between the two sockets"),
                "middle": Point((0, 0, (ztop + zbot) / 2), (0, 0, 1), "on the output axis, halfway up the main case")},
        dims={k: (v, src) for t in (c, z, r, h, sh, cn) for k, v in t.items()}
        | {"horn_" + k: (v, src) for k, v in hn.items()},
        detail=detail, body_leaves=["plastic_black.case", "plastic_black.cover"])
