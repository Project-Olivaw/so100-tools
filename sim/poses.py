"""Where the arm, its wrist and four stations stand, for hardware/cad/pictures.py: writes ../docs/design/poses.json (mm)."""
import json
import sys

import mujoco
import numpy as np

from arm import HERE, Arm

sys.path.insert(0, str(HERE.parent / "software"))
from so100_tools import sequence
from so100_tools.tools import RACK

HELD = "vee"


def mat(r, p_m):
    t = np.eye(4)
    t[:3, :3], t[:3, 3] = r, 1000 * np.asarray(p_m)
    return np.round(t, 5).tolist()


if __name__ == "__main__":
    a, st = Arm(), sequence.stations(("fingers", "finray", HELD, "grab"), 30.0)
    seat = {}
    for n, pan in st.items():
        a.set(np.radians([*sequence.kinematics.solve(RACK.seat_u_m, RACK.seat_z_m, pan, 0, 90), 0]))
        o, r = a.w_pose()
        seat[n] = mat(r, o)
    a.set(np.radians([*sequence.kinematics.solve(RACK.seat_u_m, RACK.seat_z_m + RACK.up_m + 0.012, st[HELD], 0, 90), 0]))
    o, r = a.w_pose()
    arm, m = [], a.m
    for g in range(m.ngeom):
        body = m.body(m.geom_bodyid[g]).name
        if m.geom_group[g] != 2 or m.geom_type[g] != mujoco.mjtGeom.mjGEOM_MESH or body in ("Fixed_Jaw", "Moving_Jaw"):
            continue
        i = m.geom_dataid[g]                                             # MuJoCo re-centres a mesh: undo that to use the file
        q = np.zeros(9)
        mujoco.mju_quat2Mat(q, m.mesh_quat[i])
        rm, gx = q.reshape(3, 3), a.d.geom_xmat[g].reshape(3, 3)
        rot = gx @ rm.T
        arm.append([f"{m.mesh(i).name}.stl", mat(rot, a.d.geom_xpos[g] - rot @ m.mesh_pos[i]), ""])
    mid = np.mean([np.array(t)[:3, 3] for t in seat.values()], axis=0)
    span = float(np.ptp(m.mesh_vert[:, 0]))
    out = {"stations": list(st), "held": HELD, "seat": seat, "wrist": mat(r, o), "arm": arm, "metres": True, "look_rack": (mid + [0, 0, -30]).tolist(), "look_arm": (mid * [0.55, 0.55, 1] + [0, 0, 15]).tolist()}
    (HERE.parent / "docs" / "design" / "poses.json").write_text(json.dumps(out) + "\n")
    print(len(arm), "arm meshes, vertices span", round(span, 3))
