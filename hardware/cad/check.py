"""Checks of the CAD: collisions, contacts, play, strength, masses. Writes CHECK_REPORT.md and ../../docs/design/coupling.json; fails when a check fails."""
import json
import math
import pathlib
import sys

import cadquery as cq

import coupling as c
import extras
import geom as g
import layout as L
import olivaw_parts as op
import wrist as w

V = cq.Vector
HERE = pathlib.Path(__file__).parent
ROWS, DATA = [], {}


def vol(a, b):
    return a.intersect(b).Volume()


def row(name, ok, text):
    ROWS.append((name, bool(ok), text))
    print(("ok    " if ok else "FAIL  ") + name + ": " + text, flush=True)


def servo():
    """Motor 6 at its place: the case and its horns, without the cables."""
    p = op.get("sts3215")
    keep = [s for n, s in p.subs if not any(k in n for k in ("cable", "wire", "plug"))]
    return [s.rotate(V(0, 0, 0), V(1, 0, 0), -90).translate(V(L.JX, L.JY, L.JZ)) for s in keep]


def case_block():
    """The servo's case from the fit file (the kit's drawing has softer numbers): core and rails, and both horns."""
    a = g.box(*L.CASE_X, *L.Y_CORE, *L.CASE_Z)
    rails = [g.box(*L.CASE_X, *L.Y_RAILS, L.CASE_Z[0], L.CASE_Z[0] + 4), g.box(*L.CASE_X, *L.Y_RAILS, L.CASE_Z[1] - 4, L.CASE_Z[1])]
    y0, y1 = L.JY + L.FITS["z"]["rear_horn_face_mm"], L.JY + L.FITS["z"]["horn_face_mm"]
    return a.fuse(*rails, g.cyl((L.JX, y0, L.JZ), (0, 1, 0), L.HORN["dia_mm"], y1 - y0))


def arm_side():
    B, D, C, N, case = w.body(), w.door(), extras.door_camera(), w.knuckle(), case_block()
    row("servo fits", vol(case, B) + vol(case, D) + vol(case, N) < 0.01 and case.distance(B) < 0.2, f"no overlap; {L.SERVO:g} mm free per side from sts3215_fit.toml; body and door {vol(B, D):.2f} mm3")
    whole = servo()                                                        # the kit's drawing: with ridges, screw heads and the rear shaft
    over = max(vol(q, part) for q in whole for part in (B, D, C, N))
    row("drawn servo fits", over < 0.01, f"the kit's STS3215 with ridges, horn screw and rear shaft: at most {over:.2f} mm3 in any part; the middle of its case stands {L.JY + (L.FITS['z']['core_top_mm'] + L.FITS['z']['core_bottom_mm']) / 2:.2f} mm beside the roll axis")
    e = L.P["jaw"]["empty_deg"]
    hits = {a: vol(L.turn_jaw(N, a), B) + vol(L.turn_jaw(N, a), D) + vol(L.turn_jaw(N, a), C) for a in (e + 0.2, -12, 0, 20, 45, 60, L.P["jaw"]["open_deg"])}
    row("jaw turns free", max(hits.values()) < 0.01, f"from {e:g} to {L.P['jaw']['open_deg']:g} degrees, both doors")
    row("empty stop", vol(L.turn_jaw(N, e - 1), D) > 0.2, f"one degree past {e:g} the knuckle meets the door ({vol(L.turn_jaw(N, e - 1), D):.1f} mm3)")
    slide = max(vol(case.translate(V(0, -d, 0)), B) for d in (3, 8, 15, 25, 38))
    row("motor slides in", slide < 0.01, "from the camera's side, with its horns on")
    gap = min(L.turn_jaw(N, a).distance(case_core()) for a in (e, 0, 40))
    row("knuckle clears the case", gap > 0.5, f"{gap:.1f} mm")
    return B, D, N, case


def case_core():
    return g.box(*L.CASE_X, *L.Y_CORE, *L.CASE_Z)


def coupling():
    import strength as st
    home, shoe, stub = c.latch(False), c.shoe(), c.stub()
    row("stub, latch and shoe", vol(stub, shoe) + vol(home, stub) + vol(home, shoe) < 0.01, "no overlap when home")
    r = st.rank()
    x, rest = st.reactions((18.0, 0, 0), (0, 0, st.TIP_Z))
    row("six contacts", r == 6 and rest < 0.2 and min(x[:4]) > 0, f"independent (rank {r}); 18 N of grip at the tips presses on both V pairs: outer {x[0]:.0f} + {x[1]:.0f} N, inner {x[2]:.0f} + {x[3]:.0f} N, latch at most {x[6]:.1f} N without friction")
    p = st.play()
    DATA["play_mm_at_tip"] = {k: round(v, 3) for k, v in p.items()}
    most = max(p[k] for k in ("+x", "-x", "+y", "-y"))
    row("play at the tips", most < 0.35, f"calculated for the drawn sizes, latch home: x +{p['+x']:.2f} / -{p['-x']:.2f}, y {p['+y']:.2f}, along the axis {p['+z']:.2f} mm, twist {p['twist_deg']:.2f} degrees")
    k = st.latch()
    DATA["latch"] = {a: ([round(q, 2) for q in b] if isinstance(b, list) else round(b, 4)) for a, b in k.items()}
    row("latch bends", k["strain"] < st.ST["petg_strain_max"], f"{k['most_mm']:.1f} mm at a change, strain {100 * k['strain']:.1f} %, {k['side_n']:.1f} N; pushing a shoe on takes {k['push_in_n'][1]:.1f} N per stub")
    import parts
    lie = parts.printed()["latch"][1]
    row("latch lies on its side", lie[2] == 0 and lie[0] == 0, "on the bed the layers run along the leaf, which bends; standing up, each bend would pull layers apart")
    row("latch holds", k["bite_mm"] > 0.8 and k["hold_n"] > 15 and L.LATCH["slope_deg"] < math.degrees(math.atan(st.ST["friction"][1])), f"bites {k['bite_mm']:.1f} mm, holds {k['hold_n']:.0f} N per stub before the leaf is at its limit; slope {L.LATCH['slope_deg']:g} degrees is under the usual friction angle")
    import rack
    held = c.ring_edge_x() - (rack.OUTER + L.RACK["slot_gap_mm"])
    row("plate holds the latch open", held > 0.15, f"{held:.2f} mm left between nose and ring with the shoe at the worst side of the slot")


def click_window(plate):
    """(from, to) in mm above the seat: where the noses are out of the plate, and where a shoe pushed 1 mm along the axis still meets it."""
    nose, ring, push = L.to_fixed(c.latch(out=0.2)), L.to_fixed(c.shoe()), 1.0
    ups = [k / 2 for k in range(12, 48)]
    free = [u for u in ups if vol(nose.translate(V(0, -u, 0)), plate) < 0.01]
    meets = [u for u in ups if vol(ring.translate(V(0, -u, push)), plate) > 0.5]
    return min(free), max(meets)


def tools(B, D, N, case):
    import assemble as A
    import parts
    import rack
    import strength as st
    plate, foot = rack.plate(), rack.foot()
    row("arm at the rack", sum(vol(s, plate) + vol(s, foot) for s in (B, D, N, case)) < 0.01, "wrist clear of plate and foot when a tool is parked")
    back = sum(vol(s.translate(V(0, 0, -L.RACK["back_mm"])), plate) for s in (B, N))
    row("way back", back < 0.01, f"stubs are out of the plate {L.RACK['back_mm']:g} mm further back")
    lo, hi = click_window(plate)
    DATA["click_window_mm"] = [lo, hi]
    row("click", lo + 0.5 <= L.RACK["click_mm"] <= hi - 0.5, f"the arm pushes home {L.RACK['click_mm']:g} mm up: the noses are free of the plate from {lo:g} mm on, and up to {hi:g} mm the plate still stops a ring that is pushed along")
    DATA["tools"] = {}
    for n in parts.TOOLS:
        t, deg = parts.tool(n), L.P["tools"][n]["meet_deg"]
        solids = lambda a, side: [s for k, s in A.place(n, t, a).items() if f"_{side}_" in k and not k.endswith("bars")]      # noqa: E731
        fix, closed, dock = solids(0, "fixed"), solids(deg, "moving"), solids(0, "moving")
        over = sum(vol(a, b) for a in fix for b in closed)
        gap = min(a.distance(b) for a in fix for b in closed)
        free = min(a.distance(b) for a in fix for b in dock)
        body = sum(vol(a, b) for a in fix + dock + closed + solids(60, "moving") for b in (B, D)) + sum(vol(a, L.turn_jaw(N, q)) for a in fix for q in (deg, 0, 60))
        parked = sum(vol(a, b) for a in fix + dock for b in (plate, foot))
        up = V(0, -L.RACK["up_mm"], 0)
        low = max(s.translate(up).BoundingBox().ymax for s in fix + dock)
        grams = parts.tool_grams(n)
        stress = st.tool_stress(n)
        DATA["tools"][n] = {"grams": round(grams, 1), "grip_n": round(st.grip_force(n), 1), "stress_across_layers_mpa": round(stress[0], 1), "docked_gap_mm": round(free, 1)}
        lim = st.ST["petg_across_mpa"] / 2
        row(f"tool {n}", over < (3.0 if n in parts.SOFT else 0.05) and gap < 0.1 and free > 1.0 and body < 0.01 and parked < 0.01 and low < rack.TOP - 5 and stress[0] < lim,
            f"halves meet at {deg:g} degrees, {free:.1f} mm apart when parked; clears the rack by {rack.TOP - low:.0f} mm after {L.RACK['up_mm']:g} mm up; {grams:.0f} g; {st.grip_force(n):.0f} N at the tip gives {stress[0]:.1f} MPa across the layers")
    import tools2
    ml = tools2.grab_volume_ml()
    DATA["grab_ml"] = round(ml, 1)
    row("grab holds", ml > 20, f"{ml:.0f} ml, filled to the brim with both halves closed")
    s = max(st.stub_stress(n) for n in parts.TOOLS)
    row("stub", s[0] < st.ST["petg_layer_mpa"] / 2, f"{s[0]:.1f} MPa along the layers at {s[1]:.0f} mm from the shoulder, at the torque limit of the strongest tool")
    b = st.rack_bend()
    row("rack", b < 1.0, f"gives way {b:.2f} mm under 8 N")
    q = st.funnel()
    row("funnel", q < st.ST["petg_layer_mpa"], f"{q:.0f} MPa along the layers in the {L.RACK['thin_mm']:g} mm posts when the arm comes down on one with 30 N, about what the simulator shows when a tool is caught")


def screw_room():
    """Every screw goes only through its hole, and into the horn or insert that it is meant for."""
    import rack
    import screws
    a, B, D, N = screws.arm_side(), w.body(), w.door(), w.knuckle()
    hit = {n: vol(s, B) + vol(s, D) + vol(s, N) for n, s in a.items() if not n.startswith("m2_")}
    hit |= {n: vol(s, rack.plate()) + vol(s, rack.foot()) for n, s in screws.rack_station().items()}
    inserts = {n: v for n, v in hit.items() if n.startswith("ins_")}                  # they are pressed in: only their knurls touch
    worst = max((v, n) for n, v in hit.items() if n not in inserts)
    row("screws fit their holes", worst[0] < 0.05 and max(inserts.values()) < 30, f"{len(hit)} screws and inserts; heads and threads free of plastic ({worst[0]:.2f} mm3), inserts melt away {max(inserts.values()):.0f} mm3 each")


def identity():
    j, bands = L.P["jaw"], []
    import parts
    for n, t in L.P["tools"].items():
        bands.append((t["meet_deg"] - (j["spread_soft_deg"] if n in parts.SOFT else j["spread_closed_deg"]), t["meet_deg"] + j["spread_rigid_deg"], n))
    bands.append((j["empty_deg"] - j["spread_rigid_deg"], j["empty_deg"] + j["spread_rigid_deg"], "no tool"))
    bands.sort()
    gaps = [b[0] - a[1] for a, b in zip(bands, bands[1:])]
    codes = [t["code"] for t in L.P["tools"].values()]
    row("tools tell themselves apart", min(gaps) > 0.5 and len(set(codes)) == len(codes) and max(b[1] for b in bands) < 0, f"{len(bands)} angles from {bands[0][2]} to {bands[-1][2]}, at least {min(gaps):.1f} degrees between the expected bands")


def arm_grams(B=None, D=None, N=None):
    """The printed parts on the arm with their screws and inserts, without motor 6."""
    import parts
    B, D, N = B or w.body(), D or w.door(), N or w.knuckle()
    screws = 3 * 0.9 + 3 * 0.4 + 2 * 0.15                                     # three M3 x 8 and inserts, two M2 x 5
    return round(sum(parts.grams(s, "PETG") for s in (B, D, N)) + 2 * parts.grams(c.latch(), "PETG") + screws, 1)


def masses(B, D, N):
    import parts
    arm = arm_grams(B, D, N)
    heavy = max(parts.TOOLS, key=parts.tool_grams)
    old = 58.0                                                               # official Wrist_Roll and Moving_Jaw: MuJoCo model's masses less the servo's 55 g
    DATA["mass_g"] = {"arm_side": round(arm, 1), "official_parts": old, "fingers": round(parts.tool_grams("fingers"), 1), "heaviest_tool": heavy, "heaviest_g": round(parts.tool_grams(heavy), 1)}
    extra = arm + parts.tool_grams(heavy) - old
    row("mass", extra < 40, f"arm side {arm:.0f} g, with fingers {arm + parts.tool_grams('fingers'):.0f} g against {old:.0f} g of the standard gripper; heaviest tool ({heavy}) {extra:+.0f} g in all")


def main():
    B, D, N, case = arm_side()
    coupling()
    tools(B, D, N, case)
    screw_room()
    identity()
    masses(B, D, N)
    bad = [r for r in ROWS if not r[1]]
    out = "# Check report\n\nWritten by `check.py`. Do not edit. Everything here is calculated from the drawings; nothing was printed or measured.\n\n| Check | Result | Numbers |\n| --- | --- | --- |\n"
    (HERE / "CHECK_REPORT.md").write_text(out + "\n".join(f"| {a} | {'ok' if b else 'FAILS'} | {t} |" for a, b, t in ROWS) + "\n")
    p = HERE.parents[1] / "docs" / "design" / "coupling.json"
    p.write_text(json.dumps(DATA, indent=1) + "\n")
    print(f"{len(ROWS)} checks, {len(bad)} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
