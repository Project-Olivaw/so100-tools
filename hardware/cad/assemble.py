"""Puts sockets and tips together and places the tools on the arm."""
import cadquery as cq

import coupling as c
import geom as g
import layout as L
import tips
import tools
import tools2

MAKE = {"hook": tools2.hook, "spatula": tools2.spatula, "tweezer": tools.tweezer, "fingers": tools.fingers, "grab": tools2.grab, "vee": tools.vee, "finray": tools.finray}
SAME = {"fingers", "grab"}                                  # both halves are one part, printed twice


def tool(name):
    """{(side, what): solid in S}, what = shoe, soft, card, bars. The code card sits on the camera's side of the fixed half."""
    out, keep = {}, keep_clear()
    for side, d in MAKE[name]().items():
        s = c.shoe().fuse(d["shoe"].cut(keep))
        if side == "fixed" or name in SAME:
            s = s.fuse(tips.frame().cut(keep)).cut(card_room())
        if side == "fixed":
            out[side, "card"], out[side, "bars"] = tips.card(L.P["tools"][name]["code"])
        out[side, "shoe"] = s.clean()
        if d["soft"] is not None:
            out[side, "soft"] = d["soft"]
    return out


def card_room():
    """Nothing of a tip may stand in front of the card."""
    (cx, cz, ct), k = tips.CARD["size_mm"], tips.CARD["gap_mm"]
    return g.box(-cx / 2 - k, cx / 2 + k, -40, -tips.OUT + ct, tips.CARD_Z - k, tips.CARD_Z + cz + k)


def keep_clear():
    """What no tip may fill: the inside of the socket and the groove with the plate's way in."""
    cav = c.cavity()
    return g.union(*cav[:5], cav[-1], g.box(-40, 40, -40, 40, -9, L.SHOE["shoulder_z_mm"][1]))


def place(name, parts, jaw_deg):
    """The tool on the arm: {name: solid in W}."""
    return {f"{name}_{side}_{what}": (L.to_fixed(s) if side == "fixed" else L.to_moving(s, jaw_deg)) for (side, what), s in parts.items()}
