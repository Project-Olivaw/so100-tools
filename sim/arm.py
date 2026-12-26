"""The SO-100 as MuJoCo sees it, in the frames this project uses.

Model: so100/ (google-deepmind/mujoco_menagerie, trs_so_arm100, Apache-2.0, unchanged), built from the official URDF.
Wrist frame W (hardware/params.toml): origin on the outer face of the roll horn, z forward along the roll axis, y along motor 6's axis, x towards the fixed jaw.
"""
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).parent
XML = HERE / "so100" / "so_arm100.xml"
JOINTS = ["Rotation", "Pitch", "Elbow", "Wrist_Pitch", "Wrist_Roll", "Jaw"]
LEROBOT = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper"]
G = 9.81

# W axes written in the frame of the MuJoCo body "Fixed_Jaw": x stays, y_w = z, z_w = -y.
W_IN_BODY = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])


class Arm:
    def __init__(self, xml=XML):
        self.m = mujoco.MjModel.from_xml_path(str(xml))
        self.d = mujoco.MjData(self.m)
        self.jid = [self.m.joint(j).id for j in JOINTS]
        self.lo, self.hi = self.m.jnt_range[self.jid].T
        self.hand = self.m.body("Fixed_Jaw").id
        self.set(np.zeros(6))
        # The pan axis: horizontal distances are counted from it.
        self.pan = self.d.xanchor[self.jid[0]].copy()

    def set(self, q):
        self.d.qpos[:6] = q
        self.d.qvel[:] = 0
        mujoco.mj_forward(self.m, self.d)

    def w_pose(self):
        """Position (m) and rotation of the wrist frame W in the world."""
        return self.d.xpos[self.hand].copy(), self.d.xmat[self.hand].reshape(3, 3) @ W_IN_BODY

    def point(self, p_mm):
        """World position of a point given in W, in mm."""
        o, r = self.w_pose()
        return o + r @ (np.asarray(p_mm, float) / 1000)

    def jac(self, p_mm):
        jp, jr = np.zeros((3, self.m.nv)), np.zeros((3, self.m.nv))
        mujoco.mj_jac(self.m, self.d, jp, jr, self.point(p_mm), self.hand)
        return jp[:, :6], jr[:, :6]

    def gravity(self):
        """Joint torques (Nm) that hold the arm's own weight, as the official masses give it."""
        return self.d.qfrc_bias[:6].copy()
