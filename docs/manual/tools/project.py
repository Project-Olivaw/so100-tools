"""What this manual is about. Everything project-specific that the shared tools need lives here. NAME and REPO are written by scripts/rename.py."""
NAME = "M.A.N.I.T.A.S."
SUBTITLE = "Tools that an SO-100 robot arm changes by itself"
SUMMARY = ("Two printed parts replace the standard gripper; seven light tools click on and off in a printed rack. No motor, magnet or spring is added. "
           "Nothing of this has been printed yet: the manual is drawn from the CAD. Print bed 1, the hand test, and stop there until you have tried it.")
AUTHOR = "Juan Manuel Young Hoyos"
HANDLE = "@Youngermaster"
VERSION = "0.1"
PLACE_DATE = "Medellín, December 2026"
REPO = "https://github.com/Project-Olivaw/so100-tools"
KEYWORDS = "SO-100, SO-ARM100, LeRobot, tool changer, 3D printing, robot arm"
PDF = "so100-tools-manual.pdf"
STEP = "hardware/cad/so100-tools-assembly.step"          # everything as one STEP file, from the repository root

# (label, link, what is there): cover, About page, top of the Markdown manual
LINKS = [
    ("This project", REPO, "This project: CAD, print files, parts list, software, simulation, this manual"),
    ("Project Olivaw", "https://github.com/Project-Olivaw", "Everything else in Project Olivaw"),
]
FACTS = [("Status", "Designed, calculated and simulated. Not printed yet."), ("First", "Print bed 1 only: the hand test.")]

CONTENT_MODULES = ["content"]      # text, in reading order
SHOT_MODULES = ["shots"]           # pictures

# part-name prefix -> colour, first match wins. Names are the component names in the STEP file (hardware/cad/build.py, screws.py).
COLORS = [
    ("m2_", "#2e9e4f"), ("arm_latch", "print_yellow"), ("arm_", "print_white"), ("motor_6", "#33373c"),
    ("tool_spatula_fixed_shoe", "print_red"), ("tool_spatula_moving_shoe", "print_red"), ("tool_hook_fixed_shoe", "print_red"), ("tool_hook_moving_shoe", "print_red"),
    *[(f"tool_{n}_{s}_{w}", c) for n in ("fingers", "finray", "vee", "grab", "tweezer", "spatula", "hook") for s in ("fixed", "moving")
      for w, c in (("shoe", "print_orange"), ("soft", "tpu_black"), ("card", "print_white"), ("bars", "print_black"))],
    ("rack_plate", "print_iceblue"), ("rack_foot", "print_white"), ("rack_key", "print_yellow"),
    ("cam_door", "print_white"), ("hand_grip", "print_white"), ("hand_trigger", "print_orange"),
    ("test_stub", "print_white"), ("test_shoe", "print_orange"), ("test_plate", "print_iceblue"), ("test_latch", "print_yellow"),
]


def extra_parts(parts):
    """The STEP file has everything, screws and inserts too."""
    return {}
