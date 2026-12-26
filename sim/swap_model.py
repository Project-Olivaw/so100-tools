"""The arm with the coupling, the rack and tools as rigid bodies in MuJoCo.

Everything that can touch is made of convex pieces from coupling.json (written by hardware/cad/build.py): the tapered stubs, the noses of the latches on
their springs, the walls and rings of the shoes, the plates of the stations. The arm is MuJoCo Menagerie's SO-100, unchanged, without its own jaws.
Simplified: a nose slides instead of swinging on its leaf, plastic does not bend, and a tool is its two shoes, their mass and one touching point at the tips.
"""
import itertools
import json
import math
from pathlib import Path

import mujoco
import numpy as np

from arm import XML

HERE = Path(__file__).parent
C = json.loads((HERE / "coupling.json").read_text())
MM = 0.001
STUB, SHOE, PLATE, BODY = 1, 2, 4, 8                                     # collision classes
R_W = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])                  # W's axes in the frame of the body Fixed_Jaw
R_MOVING = np.diag([-1.0, 1.0, -1.0])                                     # Moving_Jaw in Fixed_Jaw, at the docking angle
PIVOT = np.array([C["motor6"][0], -C["motor6"][1], 0.0])


def lerp(a, b, k):
    return [[p + (q - p) * k for p, q in zip(u, v)] for u, v in zip(a, b)]


def clip_x(poly, limit):
    """The part of a convex polygon with x <= limit."""
    out = []
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if x0 <= limit:
            out.append((x0, y0))
        if (x0 - limit) * (x1 - limit) < 0:
            k = (limit - x0) / (x1 - x0)
            out.append((limit, y0 + k * (y1 - y0)))
    return out


def core(z, extra=0.0):
    (z0, a), (z1, b) = C["core"]
    p = lerp(a, b, (z - z0) / (z1 - z0))
    if not extra:
        return p
    out = []                                                             # offset of the octagon: its sides are at 0, 45, 90 ... degrees
    n = [(math.cos(i * math.pi / 4), math.sin(i * math.pi / 4)) for i in range(8)]
    for i in range(8):
        q, n0, n1 = p[i], n[i - 1], n[i]
        k = extra / (1 + n0[0] * n1[0] + n0[1] * n1[1])
        out.append([q[0] + k * (n0[0] + n1[0]), q[1] + k * (n0[1] + n1[1])])
    return out


def cavity(z, grow=0.0):
    """The inside of a socket at depth z; near the shoulder with the chamfer of its mouth."""
    for z0, z1, a, b in C["bands"]:
        if z <= z1 + 1e-9:
            p = lerp(a, b, min(1.0, max(0.0, (z - z0) / (z1 - z0))))
            break
    more = max(0.0, C["mouth"] - z) + grow
    if more:
        n = [(math.cos(i * math.pi / 4), math.sin(i * math.pi / 4)) for i in range(8)]
        p = [[q[0] + more / 1.7071 * (n[i - 1][0] + n[i][0]), q[1] + more / 1.7071 * (n[i - 1][1] + n[i][1])] for i, q in enumerate(p)]
    return p


def side(inner, outer, i):
    j = (i + 1) % 8
    return [tuple(inner[i]), tuple(outer[i]), tuple(outer[j]), tuple(inner[j])]


def shoe_pieces(grow=0.0):
    """Convex pieces of a shoe, as lists of points in S (mm). Side 0 looks outwards (+x), the sides are counted round the axis."""
    out, e = [], 1e-6
    r0, r1 = C["ring_z"]
    g1, (w0, w1), end = C["groove_z"][1], C["lower_z"], C["length"] + 0.6
    fl, edge, bev = C["flange"], C["ring_edge_x"], C["ring_bevel"]
    thumb = core(3.0)[0][0]
    prism = lambda polys: [(x, y, z) for z, poly in polys for x, y in poly]
    for i in range(8):
        if i == 0:                                                       # the ring over the nose, with its inner chamfer, cut back for a thumb
            x = cavity(C["mouth"] + e, grow)[0][0]
            y = abs(cavity(2.0, grow)[0][1])
            pr = [(x + C["mouth"], r0), (x, C["mouth"]), (x, r1 - C["ring_edge"]), (edge + grow, r1), (thumb, r1), (thumb, r0)]
            out.append([(a, s * y, z) for a, z in pr for s in (1, -1)])
        else:
            out.append(prism([(z, side(cavity(z, grow), core(z, fl - max(0.0, z - (r1 - bev))), i)) for z in (r0, C["mouth"], r1)]))
            wall = prism([(z, clip_x(side(cavity(z + e, grow), core(z), i), 5.22)) for z in (r1, 4.4)])
            wall2 = prism([(z, clip_x(side(cavity(z + e, grow), core(z), i), 5.22)) for z in (4.4, g1)])
            out += [wall, wall2] if len(wall) >= 6 else []
        inner = lambda z, i=i: cavity(z, grow) if i else [[max(p[0], 5.97), p[1]] if p[0] > 4.9 else p for p in cavity(z, grow)]
        ring = lambda z, i=i: core(z, {w0: fl - bev}.get(z, fl)) if i else core(z)
        out.append(prism([(z, side(inner(z), ring(z), i)) for z in (w0, w0 + bev, w1)]))
        for a, b in ((w1, 20.5), (20.5 + e, 25.5), (25.5 + e, C["length"])):
            out.append(prism([(z, side(cavity(z, grow), core(z), i)) for z in (a, b)]))
    out.append(prism([(end, core(end)), (C["core"][1][0], core(C["core"][1][0]))]))
    return out


def plate_pieces():
    """The upper part of a station's plate, in W (mm): three posts and the piece below the slots."""
    s, (z0, z1) = C["slot"], C["plate_z"]
    top, y0, d, w = s["top"], -s["straight"], s["corner"], s["half_width"]
    near = lambda y: z0 + max(0.0, 0.6 - (y - top))
    far = lambda y: z0 + C["plate_thin"] + (z1 - z0 - C["plate_thin"]) * min(1.0, max(0.0, (y - y0) / C["plate_ramp"]))
    fun = lambda y: s["funnel"] * max(0.0, (y0 - y) / (y0 - top))
    outer = lambda y: min(s["outer"], d - y) + fun(y)
    inner = lambda y: max(s["inner"], y - d) - fun(y)
    ys = sorted({top, top + 0.6, y0, y0 + C["plate_ramp"], d - s["outer"], d + s["inner"], s["bottom"]})
    e, out, x = C["slot_edge"], [], C["side_x"]
    back = lambda z: max(0.0, e - (z - z0), e - (z1 - z))
    for a, b in itertools.pairwise(ys):
        for lo, hi, el, eh in ((lambda y: -w, lambda y: -x - outer(y), 0, 1), (lambda y: -x - inner(y), lambda y: x + inner(y), 1, 1), (lambda y: x + outer(y), lambda y: w, 1, 0)):
            out.append([p for y in (a, b) for z in {near(y), max(near(y), z0 + e), max(min(far(y), z1 - e), near(y)), far(y)} for p in ((lo(y) + el * back(z), y, z), (hi(y) - eh * back(z), y, z))])
    out.append([(q, y, z) for q in (-w, w) for y in (s["bottom"], s["bottom"] + 12) for z in (z0, z1)])
    return out


def quat(r):
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, np.asarray(r, float).ravel())
    return q


def rot(axis, deg):
    a, (x, y, z) = math.radians(deg), axis
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0.0]])
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * k @ k


def s_to_w(moving, deg=0.0):
    """Rotation and origin (mm) of a shoe's frame in W, with the jaw at deg."""
    x, z = C["motor6"]
    if not moving:
        return np.eye(3), np.array([C["side_x"], 0, C["shoulder_z"]])
    r = rot((0, 1, 0), -deg)
    pivot = np.array([x, 0, z])
    return r @ np.diag([-1.0, -1.0, 1.0]), pivot + r @ (np.array([-C["side_x"], 0, C["shoulder_z"]]) - pivot)


class Build:
    """Collects the model. `rnd` holds this trial's differences from the drawing (see swap.py)."""

    def __init__(self, tools, stations, seat, rnd):
        self.spec = s = mujoco.MjSpec.from_file(str(XML))
        self.n, self.rnd, self.friction = 0, rnd, [rnd["friction"], 0.002, 0.0001]
        s.option.timestep = 0.0005
        s.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
        if hasattr(mujoco.mjtEnableBit, "mjENBL_MULTICCD"):               # newer versions always find several contact points
            s.option.enableflags |= mujoco.mjtEnableBit.mjENBL_MULTICCD
        s.visual.global_.offwidth, s.visual.global_.offheight = 1280, 960
        self.arm()
        w = s.worldbody
        w.add_light(pos=[0.4, -0.6, 1.2], dir=[-0.3, 0.4, -1], castshadow=False)
        w.add_geom(type=mujoco.mjtGeom.mjGEOM_PLANE, size=[1, 1, 0.01], rgba=[0.93, 0.95, 0.96, 1], contype=0, conaffinity=0)
        self.poses = {}
        for name in tools:
            pose = seat(stations[name])                                 # rotation and origin (m) of W with the tool parked
            shift = rnd["station"][name]
            r = rot((0, 0, 1), shift[3]) @ rot((1, 0, 0), shift[4]) @ pose[0]
            o = pose[1] + pose[0] @ (np.array(shift[:3]) * MM)               # sideways, down, outwards: the axes of W
            b = w.add_body(name=f"station_{name}", pos=o, quat=quat(r))
            self.pieces(b, plate_pieces(), PLATE, STUB | SHOE | BODY, [0.75, 0.87, 0.93, 1], 0)
            self.poses[name] = (r, o)
        for name, t in tools.items():
            self.tool(name, t)

    def mesh(self, pts):
        self.n += 1
        self.spec.add_mesh(name=f"c{self.n}", uservert=(np.array(pts, float) * MM).ravel())
        return f"c{self.n}"

    def pieces(self, body, pieces, con, aff, rgba, density):
        for p in pieces:
            body.add_geom(type=mujoco.mjtGeom.mjGEOM_MESH, meshname=self.mesh(p), contype=con, conaffinity=aff, rgba=rgba, density=density, friction=self.friction, condim=4,
                          solref=[0.002, 1.0], solimp=[0.97, 0.995, 0.00005, 0.5, 2])

    def arm(self):
        s, r = self.spec, self.rnd
        for j, f in zip(("Rotation", "Pitch", "Elbow", "Wrist_Pitch", "Wrist_Roll", "Jaw"), r["servo_friction_nm"]):
            jt = s.joint(j)
            jt.frictionloss, jt.armature = f, 0.03
            a = s.actuator(j)
            k = r["servo_nm_per_rad"]
            a.gainprm[0], a.biasprm[1], a.biasprm[2] = k, -k, -r["servo_damping"]
            a.forcerange = [-2.94, 2.94] if j != "Jaw" else [-1.47, 1.47]
        fixed, moving = s.body("Fixed_Jaw"), s.body("Moving_Jaw")
        for b in s.bodies:
            for g in list(b.geoms):
                if b.name in ("Fixed_Jaw", "Moving_Jaw") and g.meshname != "Fixed_Jaw_Motor":
                    s.delete(g)
                elif g.contype:
                    g.contype, g.conaffinity = BODY, PLATE
        jaw = s.joint("Jaw")
        jaw.range = [math.radians(-24.0), math.radians(76.0)]
        s.actuator("Jaw").ctrlrange = [math.radians(-40.0), math.radians(76.0)]
        for b, grams in ((fixed, 55.0 + C["arm_side_g"] * 0.78), (moving, C["arm_side_g"] * 0.22)):
            b.mass = grams / 1000
        self.stub(fixed, False)
        self.stub(moving, True)

    def stub(self, body, is_moving):
        """A stub and its nose on one of the arm's jaws."""
        r, o = s_to_w(is_moving)
        r_b, o_b = R_W @ r, R_W @ o                                      # in the frame of Fixed_Jaw
        if is_moving:
            r_b, o_b = R_MOVING.T @ r_b, R_MOVING.T @ (o_b - PIVOT)
        side_ = "moving" if is_moving else "fixed"
        b = body.add_body(name=f"stub_{side_}", pos=o_b * MM, quat=quat(r_b))
        self.pieces(b, [[(x, y, z) for z, poly in C["stub"] for x, y in poly]], STUB, SHOE | PLATE, [0.95, 0.94, 0.92, 1], 0)
        seat = [(-10.5, -5, 0), (-10.5, 5, 0), (-2, -12.5, 0), (-2, 12.5, 0), (-10.5, -5, -6), (-10.5, 5, -6), (-2, -12.5, -6), (-2, 12.5, -6)]
        out = [(-2, -12.5, -C["relief"]), (-2, 12.5, -C["relief"]), (8, 10, -C["relief"]), (8, -10, -C["relief"]), (-2, -12.5, -6), (-2, 12.5, -6), (8, 10, -6), (8, -10, -6)]
        self.pieces(b, [seat, out], STUB, SHOE | PLATE, [0.95, 0.94, 0.92, 1], 0)
        b.mass = 1e-4
        b.inertia = [1e-7] * 3
        b.explicitinertial = True
        n = b.add_body(name=f"nose_{side_}")
        self.pieces(n, [C["nose"]], STUB, SHOE | PLATE, [0.98, 0.78, 0.12, 1], 0)
        n.mass, n.inertia, n.explicitinertial = 3e-4, [1e-8] * 3, True
        n.add_joint(name=f"nose_{side_}", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[1, 0, 0], range=[-3.4 * MM, C["nose_preload"] * MM], springref=C["nose_preload"] * MM,
                    stiffness=C["nose_rate_n_per_m"] * self.rnd["latch"], damping=2.0, armature=0.002)

    def tool(self, name, t):
        """Two shoes as free bodies, parked in their station."""
        r_s, o_s = self.poses[name]
        for is_moving in (False, True):
            r, o = s_to_w(is_moving)
            b = self.spec.worldbody.add_body(name=f"{name}_{'moving' if is_moving else 'fixed'}", pos=o_s + r_s @ (o * MM), quat=quat(r_s @ r))
            b.add_freejoint()
            self.pieces(b, shoe_pieces(self.rnd["gap_mm"]), SHOE, STUB | SHOE | PLATE, [0.976, 0.357, 0.086, 1], 0)
            b.mass, b.ipos, b.inertia, b.explicitinertial = t.mass_kg / 2, [-0.004, 0, 0.026], [t.mass_kg * 1.5e-4] * 3, True
            self.touch(b, t, is_moving)

    def touch(self, b, t, is_moving):
        """Where both halves meet: a ball on the moving half and a flat piece on the fixed one, placed so that they touch at the tool's angle."""
        z = t.tip_z_m / MM - 6.0
        r1, o1 = s_to_w(True, t.meet_deg)
        ball = r1.T @ (np.array([-2.0, 0, z]) - o1)                         # ball centre in S of the moving half; at the meeting angle it is here in W
        arm = np.array([-2.0 - C["motor6"][0], 0, z - C["motor6"][1]])
        way = np.array([arm[2], 0, -arm[0]]) / np.hypot(arm[0], arm[2])      # the way it moves when the jaw closes
        common = {"contype": SHOE, "conaffinity": SHOE, "density": 0, "rgba": [0.2, 0.2, 0.22, 1], "solref": [0.004 if t.soft else 0.002, 1.0],
                  "solimp": [0.95, 0.95, 0.001, 0.5, 2] if t.soft else [0.995, 0.995, 0.001, 0.5, 2]}      # about 5 N/mm for soft tips: a guess
        if is_moving:
            b.add_geom(type=mujoco.mjtGeom.mjGEOM_SPHERE, size=[2.0 * MM, 0, 0], pos=ball * MM, **common)
            b.add_geom(type=mujoco.mjtGeom.mjGEOM_CAPSULE, size=[1.5 * MM, 0, 0], fromto=[0, 0, 0.032, *(ball * MM)], contype=0, conaffinity=0, density=0, rgba=[0.2, 0.2, 0.22, 1])
        else:
            _r0, o0 = s_to_w(False)
            at = np.array([-2.0, 0, z]) + way * (2.0 + 2.0) - o0               # middle of a plate 4 thick
            q = quat(np.column_stack([way, [0, 1.0, 0], np.cross(way, [0, 1.0, 0])]))
            b.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, size=[2 * MM, 6 * MM, 7 * MM], pos=at * MM, quat=q, **common)
            b.add_geom(type=mujoco.mjtGeom.mjGEOM_CAPSULE, size=[1.5 * MM, 0, 0], fromto=[0, 0, 0.032, *(at * MM)], contype=0, conaffinity=0, density=0, rgba=[0.2, 0.2, 0.22, 1])
