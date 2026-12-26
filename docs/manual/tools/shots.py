"""Pictures. Frame W stands upright: the roll axis points up, the camera's side (-y) looks at you. With turn=RACK lifts count in the turned frame, z up.
A lift must be longer than the part, or its arrow points backwards."""
import os
import shutil

from scene import shot as _shot

VIEW = (0.75, -1.0, 0.45)
BACK = (-0.8, -1.0, 0.45)
BODY, MOTOR, KNUCKLE = "arm_body", "motor_6_*", "arm_knuckle"
LATCHES = "arm_latch_* m2_latch_*"
WRIST = f"{BODY} {MOTOR} {KNUCKLE} arm_door {LATCHES}"
RACK = [[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]]       # y of W points down at the rack

THUMBS = {  # picture name -> (patterns, view, turn)
    "tstub": ("test_stub", VIEW, None), "latch": ("test_latch", (1, -1, 0.3), None), "tshoe": ("test_shoe", VIEW, None), "tplate": ("test_plate", (0.6, -1, 0.5), RACK), "m2": ("m2_test", VIEW, None),
    "body": (BODY, VIEW, None), "door": ("arm_door", VIEW, None), "knuckle": (KNUCKLE, BACK, None), "motor": (MOTOR, BACK, None), "plate": ("rack_plate", (0.5, -1, 0.4), RACK), "foot": ("rack_foot", (0.5, -1, 0.8), RACK),
    "key": ("rack_key_0", (0.5, -1, 0.8), RACK), "finray": ("tool_finray_*", VIEW, None), "vee": ("tool_vee_*", VIEW, None), "fingers": ("tool_fingers_*", VIEW, None), "insert": ("ins_door_0", VIEW, None),
}


def shot(*a, **k):
    k.setdefault("lsize", 44)
    return _shot(*a, **k)


def render(P, out, root):
    o = lambda n: os.path.join(out, n + ".png")                               # noqa: E731
    img = os.path.join(root, "docs", "img")
    for src, dst in (("arm-at-rack", "hero"), ("latch-section", "section"), ("tools", "tools")):      # drawn by hardware/cad/pictures.py
        shutil.copy(os.path.join(img, src + ".png"), o(dst))
    for n, (pats, view, turn) in THUMBS.items():
        shot(P, o("part-" + n if n != "insert" else n), old=pats, pale=False, view=view, size=(640, 520), turn=turn)
    size = (1500, 1050)
    shot(P, o("h1"), old="test_stub", new=[("test_latch", (24, 0, 0)), ("m2_test", (44, 0, 0), (0, 0, 0), "none")], view=(1, -0.8, 0.45), size=size)
    shot(P, o("h2"), old="test_stub test_latch m2_test", new=[("test_shoe", (0, 0, 44))], view=(1, -0.8, 0.45), size=size)
    shot(P, o("h3"), old="test_stub test_latch m2_test test_shoe", new=[("test_plate", (0, 58, 0))], view=(1, -0.8, 0.45), size=size)
    shot(P, o("a1"), old=BODY, new=[("ins_door_*", (0, -22, 0), (0, 0, 0), "each")], view=VIEW, size=size)
    shot(P, o("a2"), old="", new=[(f"{BODY} ins_door_*", (0, 0, 0)), ("scr6_roll_*", (0, 0, 34), (0, 0, 0), "each")], view=(-1, -0.7, 0.9), size=size)
    shot(P, o("a3"), old=MOTOR, new=[(KNUCKLE, (0, 0, 46), (0, 0, 0), "none"), ("scr6_knuckle_a_*", (0, -22, 0), (0, 0, 0), "each"), ("scr6_knuckle_b_*", (0, 22, 0), (0, 0, 0), "none")],
         arrows=[((-20.2, -21, 58), (-20.2, -21, 34))], view=BACK, size=size)
    shot(P, o("a4"), old=f"{BODY} ins_door_* scr6_roll_*", new=[(f"{MOTOR} {KNUCKLE} scr6_knuckle_*", (0, -62, 0))], view=VIEW, size=size)
    shot(P, o("a5"), old=f"{BODY} {MOTOR} {KNUCKLE} scr6_knuckle_* ins_door_*", new=[("arm_door", (0, -24, 0)), ("scr8_door_*", (0, -46, 0), (0, 0, 0), "none")], view=VIEW, size=size)
    shot(P, o("a6"), old=f"{BODY} {MOTOR} {KNUCKLE} arm_door scr8_door_* scr6_knuckle_*", new=[("arm_latch_fixed", (22, 0, 0)), ("m2_latch_fixed", (38, 0, 0), (0, 0, 0), "none"), ("arm_latch_moving", (-22, 0, 0)), ("m2_latch_moving", (-38, 0, 0), (0, 0, 0), "none")], view=VIEW, size=size)
    shot(P, o("b1"), old="tool_fingers_fixed_shoe tool_fingers_moving_shoe", new=[("tool_fingers_fixed_card tool_fingers_fixed_bars", (0, -22, 0))], view=(0.35, -1, 0.35), size=size)
    shot(P, o("b2"), old="tool_vee_*_shoe tool_vee_*_card tool_vee_*_bars", new=[("tool_vee_fixed_soft", (0, 40, 0)), ("tool_vee_moving_soft", (0, -40, 0)), ("ins_vee_fixed", (0, 14, 0), (0, 0, 0), "none"), ("scr8_vee_fixed", (0, 60, 0), (0, 0, 0), "none"),
                                                                          ("ins_vee_moving", (0, -14, 0), (0, 0, 0), "none"), ("scr8_vee_moving", (0, -60, 0), (0, 0, 0), "none")], view=(1, -0.5, 0.5), size=size)
    shot(P, o("c1"), old="rack_plate", new=[("ins_rack_*", (0, 0, -20), (0, 0, 0), "each"), ("rack_foot", (0, 0, -42)), ("scr8_rack_*", (0, 0, -66), (0, 0, 0), "none")], view=(0.6, -1, 0.3), turn=RACK, size=(1500, 1250))
    shot(P, o("c2"), old="rack_plate rack_foot scr8_rack_*", new=[("rack_key_*", (0, 0, 26), (0, 0, 0), "each")], view=(0.6, -1, 0.7), turn=RACK, size=size)
