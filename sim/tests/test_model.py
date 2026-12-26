"""The software's kinematics against the simulated arm."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
import ik
from arm import Arm


def test_software_and_model_agree():
    a = Arm()
    for q in ([0, -83, 145, -62, 90], [30, -120, 160, -40, 90], [-45, -60, 90, 10, 0]):
        (u, z, pitch), (u2, z2, pitch2) = ik.kin.forward(q), ik.model_pose(a, q)
        assert abs(u - u2) < 1e-5 and abs(z - z2) < 1e-5                       # metres
        assert abs(pitch - pitch2) < 0.01                                      # degrees
