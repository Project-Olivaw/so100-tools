"""Manual content. See build_docs.py for the block types."""

# key -> (label, picture name or screw length in mm)
CATALOG = {
    "M3x6": ("M3 x 6", 6), "M3x8": ("M3 x 8", 8), "insert": ("M3 insert", "insert"), "m2": ("M2 x 5 screw", "part-m2"),
    "tstub": ("test stub", "part-tstub"), "latch": ("latch", "part-latch"), "tshoe": ("test socket", "part-tshoe"), "tplate": ("test slot", "part-tplate"),
    "body": ("wrist body", "part-body"), "door": ("door", "part-door"), "knuckle": ("knuckle", "part-knuckle"), "motor": ("motor 6", "part-motor"),
    "plate": ("rack plate", "part-plate"), "foot": ("rack foot", "part-foot"), "key": ("key", "part-key"), "finray": ("finray, both halves", "part-finray"),
    "vee": ("vee, both halves", "part-vee"), "fingers": ("fingers, both halves", "part-fingers"),
}

BLOCKS = [
    ("warn", "**Nothing in this manual has been built.** The pictures come from the CAD, the steps are the plan. Print bed 1, do section H, and stop there. "
             "Everything after it waits for what you felt in your hands."),
    ("h", "How this manual works"),
    ("img", "hero", 0.5),
    ("table", ["", "Section", "What you do"], [
        ["**H**", "Hand test", "one print bed, one screw: does the coupling click, hold and let go?"],
        ["**A**", "Wrist", "waits for H: two parts replace the standard gripper"],
        ["**B**", "Tools", "waits for H: cards and soft tips"],
        ["**C**", "Rack", "waits for H: one station per tool"],
        ["**D**", "First change", "waits for H: calibrate, teach, let the arm do it"]]),
    ("p", "In every picture the **coloured** parts are the ones you add in that step. **Pale** parts are already there. A blue arrow shows the way a part goes on."),
    ("screws",),
    ("note", "**Two kinds of screws.** Pink and blue: M3 machine screws, 6 and 8 mm long. They go into the metal horns and into heat-set inserts, and may be opened as often as you like. "
             "Green: M2 x 5. They cut their thread into printed plastic: turn them until they touch, then a little more, and stop. "
             "The small holes in the servo's own case are not used: a servo that moves between arms would wear them out."),
    ("p", "What to print, in which plastic and which way up: [`hardware/print/PRINT.md`](../../hardware/print/PRINT.md). Screws and inserts: [`hardware/bom.md`](../../hardware/bom.md)."),
    ("warn", "**The latch prints lying on its side, never standing.** It is a leaf that bends at every change of tools. On its side the layers run along the leaf and "
             "bend with it. Standing up, every bend would pull the layers apart until it snaps. The files are turned the right way already: do not let the slicer turn them."),

    ("h", "H  Hand test"),
    ("p", "Four small prints from bed 1, one M2 x 5 screw. The second latch is a spare."),
    ("parts", [(1, "tstub"), (2, "latch"), (1, "tshoe"), (1, "tplate"), (1, "m2")]),
    ("step", "H1", "Latch into the stub", "", [(1, "latch"), (1, "m2")], "h1",
     "Clean the support off the slanted faces of the stub first: they centre the tool. Lay the latch in its pocket, nose outwards and next to the thick end. The screw "
     "sits in a slot: leave it a quarter turn loose.", 6.5),
    ("step", "H2", "Socket on, and set the latch", "", [(1, "tshoe")], "h2",
     "Push the socket on until it clicks and stands on the shoulder. Now push the latch's foot towards the closed end, so that the nose pulls the socket down, and tighten the screw through the "
     "opening. Not too hard: it cuts its own thread in plastic.", 6.5),
    ("good", "**Good:** one clear click. The socket does not rattle, does not turn and does not come off when you pull with some force (calculated: at least 20 N, two bags of sugar)."),
    ("step", "H3", "The slot lets it go", "", [(1, "tplate")], "h3",
     "Slide the slot into the socket's groove from the side, as the arm does it from above. All the way in, the plate holds the nose back. Now pull the stub out with two fingers.", 6.5),
    ("good", "**Good:** the stub comes out almost by itself, and only while the slot is all the way in. Push it in again, pull the slot off sideways: it is latched. Do that fifty times and look at the leaf: no white line, no crack."),
    ("img", "section", 0.95),
    ("table", ["What you feel", "What to change in `hardware/params.toml`, then print bed 1 again"], [
        ["the socket does not go on, or needs a hammer", "bed 2 has sockets with 0.10 and 0.22 mm instead of 0.15: `[stub] gap_mm`"],
        ["it rattles although the latch is home", "`[stub] contact_mm` 0.05 less, or the tight socket of bed 2"],
        ["no click, or it comes off when pulled", "loosen the screw and push the foot further; else `[latch] nose_out_mm` 0.2 more"],
        ["the slot does not open it", "`[latch] nose_out_mm` 0.2 less"],
        ["the slot does not slide into the groove", "clean both; else `[rack] plate_mm` 0.2 less"],
        ["the leaf turns white or cracks", "was it printed on its side? else `[latch] leaf_mm` 0.8 instead of 1.0"]]),
    ("warn", "**Stop here.** Write down what you felt, with the plastic and the printer's preset. The rest of this manual is a plan until this test was good."),

    ("h", "A  Wrist"),
    ("p", "Power off. Take the standard gripper off: its two printed parts and motor 6. Keep both parts and their screws: put back, they make an unchanged SO-100 again. "
          "Motor 6 keeps its number, its horns and its gears."),
    ("p", "**Take every crumb of support out** of the wrist body, above all in the pocket: a small screwdriver, from the side. Turn an M3 screw through each hole once, without a motor behind it."),
    ("step", "A1", "Three inserts", "soldering iron, 230 degrees", [(3, "insert"), (1, "body")], "a1", "Flush with the face or a little below it.", 6.0),
    ("step", "A2", "Wrist body on the arm", "", [(4, "M3x6")], "a2", "From inside the pocket, on the horn of motor 5, with the stub on the side where the fixed jaw was.", 6.5),
    ("step", "A3", "Knuckle on motor 6", "", [(1, "motor"), (1, "knuckle"), (8, "M3x6")], "a3",
     "On the bench. Four screws into the driven horn, four into the free horn behind. The motor can be anywhere in its turn: the calibration finds it.", 6.5),
    ("step", "A4", "Motor into the wrist", "", [], "a4", "It slides in from the side of the camera, by hand, cable first through the open side. If it does not go in, look for a crumb first.", 6.5),
    ("good", "**Good:** the servo slides in by hand, all the way, and does not rattle. If it is too tight or too loose, one number is wrong: the servo gauge of the "
             "[RX Robo Rider arms](https://github.com/Project-Olivaw/RX-Robo-Rider-Arm) tells you which, so that servos can move between arms. "
             "Until somebody has tried the gauge with a real servo, 0.15 mm on each side is a start value."),
    ("step", "A5", "Door", "", [(1, "door"), (3, "M3x8")], "a5", "It presses on the two rails of the motor. The knuckle must turn freely until it meets the door's edge: that stop is the zero of the gripper.", 6.5),
    ("step", "A6", "Latches", "x 2", [(2, "latch"), (2, "m2")], "a6", "As in H1 and H2, with the real tool: click it on, push the foot, tighten.", 6.5),

    ("h", "B  Tools"),
    ("img", "tools", 1.0),
    ("p", "What each one is for and a test with twenty tries: [`docs/tools.md`](../tools.md). Print the fingers first, then only what you need."),
    ("step", "B1", "Card", "for every tool", [], "b1", "A drop of glue, bars outwards, the bar's end with the larger edge next to the arm. The camera and you can read from it which tool this is.", 5.5),
    ("step", "B2", "Soft tips", "`finray` and `vee`", [(2, "insert"), (2, "M3x8")], "b2", "One insert in the end of each rail. Slide the soft tip on from the open side and close it with one screw.", 6.5),
    ("warn", "Printed plastic is **not food safe**. No knife and no soldering iron on an arm that a policy drives."),

    ("h", "C  Rack"),
    ("step", "C1", "Plate on its foot", "for every station", [(1, "plate"), (1, "foot"), (2, "insert"), (2, "M3x8")], "c1", "Inserts into the plate from below, screws through the foot. The thin edge of the plate is up. The pictures show the plate in ice blue; the print file has it in black.", 6.5),
    ("step", "C2", "Side by side", "", [(2, "key")], "c2", "Two keys join neighbours. The feet make a part of a ring: its centre must be the axis on which the arm turns, 218 mm from the inner edges.", 6.0),
    ("p", "Screw the feet to the table or use strong tape. A millimetre or two beside the drawing does not matter, moving afterwards does."),

    ("h", "D  First change"),
    ("table", ["", "Step", "How"], [
        ["1", "By hand", "motors off. Hang a tool into the rack, push the stubs in, lift. Then put it back. Do this before any motor does it"],
        ["2", "Calibrate LeRobot", "with the bare wrist, no tool: closed is the stop at the door"],
        ["3", "Teach", "`python -m so100_tools teach`: the arm stands in every station once, led by your hand"],
        ["4", "Look at the plan", "`python -m so100_tools plan fingers vee`: nothing moves"],
        ["5", "Let it do it", "`python -m so100_tools change fingers vee --really`, one hand on the power switch, no fingers near the rack"]]),
    ("p", "Details, and how the tool's number gets into a dataset: [`docs/software/lerobot.md`](../software/lerobot.md)."),
    ("table", ["If", "Then"], [
        ["the program stops: `found nothing to touch`", "the rack stands much lower or further away than it was taught: teach again"],
        ["`caught ... before the end`", "the rack was moved to the side, or its foot is loose: screw it down, teach again"],
        ["`not there after ... s`, or a servo switches itself off", "it swings or pushes too long: power off, look for what holds the tool, and tell us"],
        ["`expected none, the jaw stopped at ...`", "the tool is still on the arm. Power off, take it off by hand in the rack, look at both latches"],
        ["one half of the tool hangs", "one latch did not click: push it home by hand, then look whether its foot slipped (H2)"]]),
    ("warn", "**When you switch the power off or stop the program, the arm falls.** Hold it, or bring it to its rest position first."),
    ("good", "**Tell us.** Count twenty changes: how many went well, and at which move the others stopped. The program says it."),
]
