"""Builds everything from ../params.toml. Run ../cad.sh.

Writes: so100-tools-assembly.step (every component named), step/ (each printed part where it sits), stl/ (each printed part as it lies on the bed),
CAD_REPORT.md, ../../sim/coupling.json (the coupling as simple bodies for the simulator) and ../../software/so100_tools/tools.toml.
"""
import json
import pathlib
import sys

import cadquery as cq
import trimesh

import assemble as A
import check
import coupling as c
import extras
import layout as L
import parts
import rack
import screws
import strength
import wrist

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parents[1]
BED_MM = 210.0
RGB = {"white": (0.95, 0.94, 0.92), "orange": (1.0, 0.36, 0.1), "black": (0.13, 0.13, 0.14), "yellow": (0.98, 0.78, 0.12), "ice": (0.80, 0.90, 0.95), "motor": (0.2, 0.21, 0.23), "steel": (0.62, 0.66, 0.69)}


def lay(shape, up):
    """Turn `up` to the sky and put the part on z = 0, centred."""
    up = cq.Vector(*up).normalized()
    ref = cq.Vector(1, 0, 0) if abs(up.x) < 0.9 else cq.Vector(0, 1, 0)
    pl = cq.Plane(origin=(0, 0, 0), xDir=(ref - up * ref.dot(up)).normalized(), normal=up)
    s = shape.transformShape(pl.fG)
    b = s.BoundingBox()
    return s.translate(cq.Vector(-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin))


def assembly():
    """The arm side with the fingers docked, the first station round them; the other tools stand in a row beside."""
    a = cq.Assembly(name="so100_tools")
    add = lambda s, name, col: a.add(cq.Workplane(obj=s), name=name, color=cq.Color(*RGB[col]))      # noqa: E731
    add(wrist.body(), "arm_body", "white")
    add(wrist.door(), "arm_door", "white")
    add(wrist.knuckle(), "arm_knuckle", "white")
    add(L.to_fixed(c.latch(False)), "arm_latch_fixed", "yellow")
    add(L.to_moving(c.latch(False)), "arm_latch_moving", "yellow")
    for i, s in enumerate(check.servo()):
        add(s, f"motor_6_{i}", "motor")
    for i, n in enumerate(["fingers"] + [t for t in parts.TOOLS if t != "fingers"]):
        off = cq.Vector(0 if i == 0 else 60 + 110 * i, 0, 0)
        for name, s in A.place(n, parts.tool(n), 0).items():
            col = "black" if name.endswith(("soft", "bars")) else "white" if name.endswith("card") else "orange"
            add(s.translate(off), f"tool_{name}", col)
        for name, s in screws.soft_tool(n).items() if n in parts.SOFT else ():
            add(s.translate(off), name, "steel")
    for name, s in (screws.arm_side() | screws.rack_station()).items():
        add(s, name, "steel")
    add(rack.plate(), "rack_plate", "ice")
    add(rack.foot(), "rack_foot", "white")
    for i, k in enumerate(rack.keys()):
        add(k, f"rack_key_{i}", "yellow")
    at = cq.Vector(-220, 0, 0)
    add(extras.door_camera().translate(at), "cam_door", "white")
    add(extras.grip().translate(at), "hand_grip", "white")
    add(extras.trigger().translate(at), "hand_trigger", "orange")
    at = cq.Vector(0, 300, 0)                                                # the hand test, put together
    add(extras.test_stub().translate(at), "test_stub", "white")
    add(c.latch(False).translate(at), "test_latch", "yellow")
    add(screws.latch_screw().translate(at), "m2_test", "steel")
    add(extras.test_shoe().translate(at), "test_shoe", "orange")
    add(extras.test_plate().translate(cq.Vector(-L.SX, 0, -L.SZ)).translate(at), "test_plate", "ice")
    return a


def sim_file():
    """The coupling for MuJoCo as outlines, in mm: frame S for stub, nose and shoe, W for the plate. sim/swap_model.py makes convex bodies of it."""
    f = lambda pts: [[round(v, 4) for v in p] for p in pts]                  # noqa: E731
    nose = c.latch(False).intersect(c.g.box(-9, 19, -9, 19, 0, L.LATCH["nose_z_mm"][1]))
    out = {"length": c.LEN, "stub": [[z, f(c.octagon(z))] for z in (0.0, c.LEN - 1.2)] + [[c.LEN, f(c.g.offset_poly(c.octagon(c.LEN), -0.9))]],
           "nose": f([v.toTuple() for v in nose.Vertices()]), "nose_rate_n_per_m": round(1000 * strength.latch()["rate"], 1), "nose_preload": L.LATCH["preload_mm"],
           "bands": [[z0, z1, f(c.octagon(z0, **gaps)), f(c.octagon(z1, **gaps))] for z0, z1, gaps in c.bands()], "core": [[z, f(c.core(z))] for z in (0.0, c.LEN + 0.6 + L.SHOE["floor_mm"])],
           "ring_z": c.RING, "groove_z": c.GROOVE, "lower_z": c.LOWER, "flange": L.SHOE["flange_mm"], "mouth": L.SHOE["mouth_mm"], "ring_edge_x": round(c.ring_edge_x(), 4), "ring_edge": L.SHOE["ring_edge_mm"],
           "side_x": L.SX, "shoulder_z": L.SZ, "motor6": [L.JX, L.JZ], "relief": L.SHOE["outer_relief_mm"],
           "slot": {"inner": rack.INNER, "outer": rack.OUTER, "bottom": rack.BOTTOM, "corner": rack.corner_sum(), "straight": L.RACK["straight_mm"], "funnel": L.RACK["funnel_mm"], "top": rack.TOP, "half_width": L.RACK["half_width_mm"]},
           "plate_z": [rack.Z0, rack.Z1], "plate_thin": L.RACK["thin_mm"], "plate_ramp": L.RACK["ramp_mm"], "ring_bevel": L.SHOE["ring_bevel_mm"], "slot_edge": L.RACK["slot_edge_mm"], "arm_side_g": check.arm_grams()}
    (ROOT / "sim" / "coupling.json").write_text(json.dumps(out) + "\n")


def tools_toml():
    """What the software knows about the tools. Written from params.toml and the CAD, so the numbers exist once."""
    j, k = L.P["jaw"], L.RACK
    n_ = lambda v: f"{v:g}"                                                 # noqa: E731
    rows = ["# Written by hardware/cad/build.py from hardware/params.toml. Do not edit: change params.toml and run hardware/cad.sh.", f'project = "{L.P["project"]["name"]}"', "",
            "[jaw]                       # angles of motor 6 from the docking angle, closing is negative", f"empty_deg = {n_(j['empty_deg'])}", f"open_deg = {n_(j['open_deg'])}", f"spread_rigid_deg = {n_(j['spread_rigid_deg'])}", f"spread_closed_deg = {n_(j['spread_closed_deg'])}", f"spread_soft_deg = {n_(j['spread_soft_deg'])}", "",
            "[rack]                      # metres and degrees; the seat is where the wrist frame W stands with a tool parked", f"seat_u_m = {n_(k['seat_u_mm'] / 1000)}", f"seat_z_m = {n_(k['seat_z_mm'] / 1000)}", f"aim_m = {n_(round(rack.AIM / 1000, 5))}          # it comes down into the slots this much beside the seat", f"back_m = {n_(k['back_mm'] / 1000)}", f"click_m = {n_(k['click_mm'] / 1000)}", f"up_m = {n_(k['up_mm'] / 1000)}", f"station_deg = {n_(k['station_deg'])}"]
    for n, t in L.P["tools"].items():
        g = parts.tool_grams(n)
        rows += ["", f"[tools.{n}]", f"code = {t['code']}", f"meet_deg = {n_(t['meet_deg'])}", f"soft = {str(n in parts.SOFT).lower()}", f"tip_z_m = {n_(t['tip_z_mm'] / 1000)}         # from the roll horn, along the roll axis", f"grip_percent = {t['grip_percent']}",
                 f"mass_kg = {g / 1000:.3f}          # calculated"]
    p = ROOT / "software" / "so100_tools" / "tools.toml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(rows) + "\n")


def main():
    for d in ("step", "stl"):
        (HERE / d).mkdir(exist_ok=True)
        for f in (HERE / d).iterdir():
            f.unlink()
    rows, bad = [], []
    for name, (shape, up, plastic, qty) in parts.printed().items():
        cq.exporters.export(cq.Workplane(obj=shape), str(HERE / "step" / f"{name}.step"))
        flat = lay(shape, up)
        path = HERE / "stl" / f"{name}.stl"
        cq.exporters.export(cq.Workplane(obj=flat), str(path), tolerance=0.01, angularTolerance=0.1)
        b = flat.BoundingBox()
        ok = trimesh.load(path).is_watertight and shape.isValid() and len(shape.Solids()) == 1 and max(b.xlen, b.ylen) < BED_MM
        if not ok:
            bad.append(name)
        rows.append(f"| {name} | {qty} | {b.xlen:.1f} x {b.ylen:.1f} x {b.zlen:.1f} | {shape.Volume() / 1000:.1f} | {parts.grams(shape, plastic):.1f} | {plastic} |")
    assembly().export(str(HERE / "so100-tools-assembly.step"))
    sim_file()
    tools_toml()
    (HERE / "CAD_REPORT.md").write_text("# CAD report\n\nWritten by `build.py`. Do not edit. Collisions, play and strength: `CHECK_REPORT.md`. Masses are calculated, with the fill of `[mass]` in `params.toml`.\n\n"
                                      "| Part | Qty for one arm, tool or station | Size as printed (mm) | Volume (cm3) | One, estimated (g) | Plastic |\n| --- | --- | --- | --- | --- | --- |\n" + "\n".join(rows) + "\n")
    print(f"{len(rows)} parts" + (f"; NOT A CLEAN SOLID: {bad}" if bad else ", all closed solids"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
