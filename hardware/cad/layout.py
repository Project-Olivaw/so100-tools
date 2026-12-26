"""Numbers from ../params.toml and the servo's fit file, and the places that follow from them. All lengths in mm."""
import math
import pathlib
import tomllib

import cadquery as cq

HERE = pathlib.Path(__file__).parent
P = tomllib.loads((HERE.parent / "params.toml").read_text())
FITS = tomllib.loads((HERE / "olivaw_parts" / "sts3215_fit.toml").read_text())
ARM, SIDE, STUB, SHOE, LATCH, RACK, FIT, WRIST, KNUCKLE = (P[k] for k in ("arm", "side", "stub", "shoe", "latch", "rack", "fit", "wrist", "knuckle"))

SX, SZ = SIDE["x_mm"], SIDE["shoulder_z_mm"]
JX, JZ, JY = ARM["motor6_x_mm"], ARM["motor6_z_mm"], ARM["motor6_ridge_y_mm"]
SERVO = FITS["fit"]["servo_fit_mm"]                       # free space per side, owned by the arms' gauge
CASE, HORN = FITS["case"], FITS["horn"]
Y_CORE = (JY + FITS["z"]["core_bottom_mm"], JY + FITS["z"]["core_top_mm"])
Y_RAILS = (JY + FITS["z"]["rails_bottom_mm"], JY + FITS["z"]["rails_top_mm"])
Y_RIDGE = (JY + FITS["z"]["ridge_bottom_mm"], JY)
_span = KNUCKLE["span_extra_mm"] / 2
Y_HORNS = (JY + FITS["z"]["rear_horn_face_mm"] - _span, JY + FITS["z"]["horn_face_mm"] + _span)      # inner faces of the knuckle
CASE_X = (JX - CASE["axis_from_horn_end_mm"], JX - CASE["axis_from_horn_end_mm"] + CASE["length_mm"])
CASE_Z = (JZ - CASE["width_mm"] / 2, JZ + CASE["width_mm"] / 2)
V = cq.Vector


def stub_half(z):
    """Half sizes of the stub at depth z: (x, y, corner)."""
    t = z / STUB["length_mm"]
    a, b = (STUB[f"root_{k}_mm"] for k in ("half_x", "half_y")), (STUB[f"tip_{k}_mm"] for k in ("half_x", "half_y"))
    (x0, y0), (x1, y1) = a, b
    c0, c1 = STUB["root_corner_mm"], STUB["tip_corner_mm"]
    return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, c0 + (c1 - c0) * t


def to_fixed(s):
    """Frame S to W, fixed side."""
    return s.translate(V(SX, 0, SZ))


def to_moving(s, jaw_deg=0.0):
    """Frame S to W, moving side, with motor 6 at jaw_deg (positive opens)."""
    s = s.rotate(V(0, 0, 0), V(0, 0, 1), 180).translate(V(-SX, 0, SZ))
    return turn_jaw(s, jaw_deg)


def turn_jaw(s, jaw_deg):
    """Turns a part of the moving side, given in W at 0, about motor 6."""
    return s.rotate(V(JX, 0, JZ), V(JX, 1, JZ), -jaw_deg) if jaw_deg else s


def jaw_point(p_s, jaw_deg):
    """A point of the moving side, (x, z) in S, in W's x and z."""
    x, z = -p_s[0], SZ - JZ + p_s[1]
    a = math.radians(jaw_deg)
    return JX + x * math.cos(a) - z * math.sin(a), JZ + x * math.sin(a) + z * math.cos(a)
