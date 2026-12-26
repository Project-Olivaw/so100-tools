"""Every printed part: its shape where it sits, which way it lies on the bed, its plastic. build.py, check.py and strength.py read this list."""
from functools import lru_cache

import assemble as A
import coupling as c
import extras
import layout as L
import rack
import tips
import wrist

UPRIGHT = (0, 0, 1)                                         # shoes stand on their mouth
SOFT = {"vee", "finray"}
TOOLS = list(L.P["tools"])


@lru_cache(maxsize=None)
def tool(name):
    return A.tool(name)


def printed():
    """name -> (shape in its own frame, up on the bed, plastic, how many for one arm / one tool)."""
    out = {"wrist_body": (wrist.body(), (0, -1, 0), "PETG", 1), "wrist_door": (wrist.door(), (0, 1, 0), "PETG", 1), "wrist_door_camera": (extras.door_camera(), (0, -1, 0), "PETG", 1),
           "knuckle": (wrist.knuckle(), (0, -1, 0), "PETG", 1), "latch": (c.latch(), (0, 1, 0), "PETG", 2)}
    for n in TOOLS:
        t = tool(n)
        if n in A.SAME:
            out[f"{n}_half"] = (t["fixed", "shoe"], UPRIGHT, "PETG", 2)
        elif n in SOFT:
            for side in ("fixed", "moving"):
                out[f"{n}_{side}"] = (t[side, "soft"], (0, -1, 0), "TPU", 1)
        else:
            for side in ("fixed", "moving"):
                out[f"{n}_{side}"] = (t[side, "shoe"], UPRIGHT, "PETG", 1)
    out["rail_shoe_card"] = (tool("vee")["fixed", "shoe"], UPRIGHT, "PETG", len(SOFT))
    out["rail_shoe"] = (tool("vee")["moving", "shoe"], UPRIGHT, "PETG", len(SOFT))
    out |= {"rack_plate": (rack.plate(), (0, 0, 1), "PLA", 1), "rack_foot": (rack.foot(), (0, -1, 0), "PLA", 1), "rack_key": (rack.keys()[0], (0, -1, 0), "PLA", 2)}
    for n in TOOLS:
        white, bars = tips.card(L.P["tools"][n]["code"], place=False)
        out[f"card_{L.P['tools'][n]['code']}_{n}"] = (white.fuse(*bars.Solids()).clean(), (0, -1, 0), "PLA", 1)
    out |= {"test_stub": (extras.test_stub(), (0, -1, 0), "PETG", 1), "test_shoe": (extras.test_shoe(), UPRIGHT, "PETG", 1), "test_plate": (extras.test_plate(), (0, 0, 1), "PETG", 1),
            "test_shoe_tight": (extras.test_shoe(0.10), UPRIGHT, "PETG", 1), "test_shoe_loose": (extras.test_shoe(0.22), UPRIGHT, "PETG", 1),
            "hand_grip": (extras.grip(), (0, 0, -1), "PLA", 1), "hand_trigger": (extras.trigger(), (0, 1, 0), "PETG", 1)}
    return out


def grams(shape, plastic):
    m = L.P["mass"]
    return shape.Volume() / 1000 * m[f"{plastic.lower()}_g_cm3"] * (m["fill_tpu"] if plastic == "TPU" else m["fill_rigid"])


def tool_grams(name):
    return sum(grams(s, "TPU" if what == "soft" else "PETG") for (_, what), s in tool(name).items() if what != "bars")
