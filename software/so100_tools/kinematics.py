"""Where the SO-100's wrist stands. Exact, without a simulator: the three pitch joints move in one vertical plane through the pan axis.

Angles are those of the arm's MuJoCo model (mujoco_menagerie, trs_so_arm100), in degrees; `arm.py` turns them into LeRobot's. The lengths come from
that model too, and sim/tests checks this file against it.

u is the distance from the pan axis (m), z the height over the table (m), pitch the tool's angle over the horizon (0 level, -90 down). The point is the
origin of the wrist frame: the middle of the roll horn.
"""
import math

SHOULDER = (0.0306, 0.1190)                               # u, z of the lift axis
UPPER, UPPER_AT = 0.11600, -13.9678                       # length to the elbow, and its angle over the horizon with all joints at 0
FORE, FORE_AT = 0.13500, 2.2072 
HAND = 0.0601                                             # wrist flex axis to the roll horn, along the tool
LIMITS = ((-110.0, 110.0), (-190.0, 10.0), (-10.0, 180.0), (-95.0, 95.0), (-160.0, 160.0))      # pan, lift, elbow, flex, roll


class OutOfReach(ValueError):
    pass


def solve(u, z, pan=0.0, pitch=0.0, roll=90.0):
    """The five joints (degrees) that put the wrist there, elbow up."""
    p = math.radians(pitch)
    wu, wz = u - HAND * math.cos(p) - SHOULDER[0], z - HAND * math.sin(p) - SHOULDER[1]
    r = math.hypot(wu, wz)
    if not abs(UPPER - FORE) < r < UPPER + FORE:
        raise OutOfReach(f"u {u:.3f} m, z {z:.3f} m, pitch {pitch:.0f} degrees")
    first = math.atan2(wz, wu) + math.acos((UPPER**2 + r * r - FORE**2) / (2 * UPPER * r))
    second = math.atan2(wz - UPPER * math.sin(first), wu - UPPER * math.cos(first))
    up1, up2 = math.degrees(first) - UPPER_AT, math.degrees(second) - FORE_AT
    q = [pan, -up1, up1 - up2, up2 - pitch, roll]
    for name, v, (lo, hi) in zip(("pan", "lift", "elbow", "flex", "roll"), q, LIMITS):
        if not lo <= v <= hi:
            raise OutOfReach(f"{name} would have to be at {v:.0f} degrees, it goes from {lo:.0f} to {hi:.0f}")
    return q


def forward(q):
    """(u, z, pitch) for five or six joints in degrees."""
    up1 = -q[1]
    up2 = up1 - q[2]
    a, b = math.radians(up1 + UPPER_AT), math.radians(up2 + FORE_AT)
    pitch = up2 - q[3]
    p = math.radians(pitch)
    u = SHOULDER[0] + UPPER * math.cos(a) + FORE * math.cos(b) + HAND * math.cos(p)
    z = SHOULDER[1] + UPPER * math.sin(a) + FORE * math.sin(b) + HAND * math.sin(p)
    return u, z, pitch


def lead(q, fu, fz, m=0.0, nm_per_rad=22.0):
    """How far, in degrees, lift, elbow and flex have to lead for the arm to push with fu and fz (N, outwards and up) and to tilt with m (Nm).

    A servo pushes in proportion to its error. To move down, lift and flex are enough; to push straight down, the elbow has to help.
    The stiffness was measured by others on an SO-101 with LeRobot's settings."""
    up1 = -q[1]
    up2 = up1 - q[2]
    a, b, p = math.radians(up1 + UPPER_AT), math.radians(up2 + FORE_AT), math.radians(up2 - q[3])
    u3, z3 = HAND * math.cos(p), HAND * math.sin(p)
    u2, z2 = u3 + FORE * math.cos(b), z3 + FORE * math.sin(b)
    u1, z1 = u2 + UPPER * math.cos(a), z2 + UPPER * math.sin(a)
    return [math.degrees((z * fu - u * fz - m) / nm_per_rad) for u, z in ((u1, z1), (u2, z2), (u3, z3))]
