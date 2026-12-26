"""No arm, no simulator: data, kinematics, the moves, and the runner against a stand-in arm."""
import itertools
import math

import pytest

from so100_tools import __main__ as cli
from so100_tools import arm, kinematics, runner, sequence, tools
from so100_tools.tools import JAW, NONE, RACK, TOOLS


# ---- which tool
def test_every_tool_is_felt_at_its_own_angle():
    for t in TOOLS.values():
        assert tools.identify(t.meet_deg) == t.name
        assert JAW.empty_deg < t.meet_deg < 0                 # or its halves would collide in the rack
    assert tools.identify(JAW.empty_deg) == NONE
    assert len({t.code for t in TOOLS.values()}) == len(TOOLS)


def test_bands_do_not_touch():
    b = sorted(tools.band(n) for n in (*TOOLS, NONE))
    assert all(y[0] - x[1] > 0.5 for x, y in itertools.pairwise(b))
    middle = (b[0][1] + b[1][0]) / 2
    assert tools.identify(middle) is None                    # between two bands it says that it does not know


# ---- kinematics
@pytest.mark.parametrize("u,z,pan,pitch", [(0.2, 0.11, 30, 0), (0.16, 0.158, 70, 0), (0.24, 0.08, -20, -90), (0.2, 0.2, 0, -45)])
def test_there_and_back(u, z, pan, pitch):
    q = kinematics.solve(u, z, pan, pitch)
    assert kinematics.forward(q) == pytest.approx((u, z, pitch), abs=1e-9)


def test_out_of_reach_is_said():
    with pytest.raises(kinematics.OutOfReach):
        kinematics.solve(0.45, 0.1)


# ---- the moves
def test_a_change_parks_before_it_picks_and_stays_in_reach():
    st = sequence.stations(("fingers", "vee"), 30)
    moves = sequence.change("fingers", "vee", st)
    act = [m.action for m in moves if m.action]
    assert act == ["release", "attach"]
    for m in moves:
        q = sequence.at_pan(m, 0.0).joints()
        assert all(lo <= v <= hi for v, (lo, hi) in zip(q, kinematics.LIMITS))
        assert m.jaw == 0


def test_the_wrist_leaves_the_slots_only_backwards():
    """Between letting go and the next pan move the tool must stay where it is: same height, straight back."""
    down, back = sequence.park("vee", 50)[-2:]
    assert back.pan is None and abs(back.z - down.z) < 0.0015
    assert down.u - RACK.aim_m - back.u == pytest.approx(RACK.back_m)


def test_nothing_to_do_and_unknown_station():
    assert sequence.change("vee", "vee", {}) == []
    with pytest.raises(KeyError):
        sequence.change("vee", "hook", {"vee": 30})


# ---- this arm's numbers
def test_model_and_robot_agree_after_teaching():
    s = arm.default()
    s.signs = [1, -1, 1, -1, 1]
    true = arm.Setup(stations=s.stations, signs=s.signs, zeros=[4.0, -30.0, 20.0, 7.0, 91.0])
    seat = lambda n: [*kinematics.solve(RACK.seat_u_m, RACK.seat_z_m, s.stations[n]), 0.0]
    s.teach_zero(true.to_robot(seat("fingers")), "fingers")
    assert s.zeros == pytest.approx(true.zeros)
    q = seat("vee")
    q[1] += 1.5                                             # this station stands a little lower
    s.teach_trim(true.to_robot(q), "vee")
    assert s.trims["vee"] == pytest.approx([0, 1.5, 0, 0, 0], abs=1e-9)
    assert s.from_robot(s.to_robot(q, "vee"), "vee") == pytest.approx(q)
    q[1] += 20
    with pytest.raises(ValueError):
        s.teach_trim(true.to_robot(q), "vee")


def test_setup_survives_its_file(tmp_path):
    s = arm.default()
    s.taught, s.zeros = True, [1.0, 2.0, 3.0, 4.0, 5.0]
    f = tmp_path / "arm.toml"
    f.write_text(s.text())
    assert arm.load(f) == s


def test_a_push_is_a_force_and_not_a_way():
    """To push straight down the elbow has to help, although it hardly turns on a way straight down. Checked against the arm's geometry by small steps."""
    q = [*kinematics.solve(0.2, 0.11), 0.0]
    for fu, fz in ((0, -12), (8, 0), (3, -5)):
        for j, deg in zip((1, 2, 3), kinematics.lead(q, fu, fz)):
            up, down = list(q), list(q)
            up[j], down[j] = q[j] + 0.01, q[j] - 0.01
            (u1, z1, _), (u0, z0, _) = kinematics.forward(up), kinematics.forward(down)
            work = (fu * (u1 - u0) + fz * (z1 - z0)) / math.radians(0.02)
            assert math.isclose(math.degrees(work / 22), deg, abs_tol=0.01)


# ---- the runner
class Arm:
    """Servos that stop `sag` degrees beside their goal, a rack that they can touch, and a jaw that meets something at `stops`."""

    def __init__(self, setup, stops, sag=0.8, stuck_after=None, solid=True):
        self.s, self.stops, self.sag, self.stuck, self.solid, self.n = setup, stops, sag, stuck_after, solid, 0
        self.q = [*kinematics.solve(0.19, 0.2, 0.0), 0.0]
        self.sent, self.ahead = [], 0.0

    def get_observation(self):
        return self.s.to_robot(self.q)

    @staticmethod
    def pressed(q, way, at):
        """The nearest joints at which the wrist does not go past `at` (way 0: out, 1: up). The wall pushes back at a right angle, as a real one."""
        for _ in range(4):
            to = kinematics.lead(q, *((1, 0) if way == 0 else (0, 1)))
            moved = [a + (b if 0 < i < 4 else 0) for i, (a, b) in enumerate(zip(q, [0, *to, 0, 0]))]
            k = (at - kinematics.forward(q)[way]) / (kinematics.forward(moved)[way] - kinematics.forward(q)[way])
            q = [a + k * (b - a) for a, b in zip(q, moved)]
        return q

    def send_action(self, a):
        g = self.s.from_robot(a)
        self.sent.append(g)
        self.ahead = max(self.ahead, *(abs(x - y) for x, y in zip(g[:5], self.q[:5])))
        self.n += 1
        if self.stuck and self.n > self.stuck:
            return a
        q = [v + (self.sag if i in (1, 2) else 0) for i, v in enumerate(g)]
        u, z, _ = kinematics.forward(q)
        seat_u, seat_z = RACK.seat_u_m, RACK.seat_z_m
        if self.solid and z < seat_z and abs(u - seat_u) < 0.02:              # the tool stands on the slot's floor, and the slot holds it sideways
            q = [self.q[0], *self.pressed(q, 1, seat_z)[1:]]
        if self.solid and z < seat_z + 0.03 and kinematics.forward(q)[0] > seat_u:                  # the shoulders stand on the socket
            q = self.pressed(q, 0, seat_u)
        self.q = q
        self.q[5] = max(g[5], self.stops[0])
        if g[5] < self.stops[0] - 1:
            self.felt = True
        elif g[5] >= 0 and getattr(self, "felt", False):      # opened again: the next closing meets the next thing
            self.felt = False
            if len(self.stops) > 1:
                self.stops.pop(0)
        return a


def go(stops, old="fingers", new="vee", **kw):
    s = arm.default()
    s.taught = True
    a = Arm(s, stops, **kw)
    log = []
    r = runner.Runner(s, a, really=True, sleep=lambda _: None, say=log.append)
    r.run(sequence.change(old, new, s.stations), old, new)
    return a, r, log


def test_a_good_change_ends_with_the_new_tool():
    a, _, log = go([JAW.empty_deg, TOOLS["vee"].meet_deg])
    assert "vee" in log[-1]
    steps = [max(abs(x - y) for x, y in zip(p[:5], q[:5])) for p, q in zip(a.sent, a.sent[1:])]
    assert max(steps) < 5                                     # degrees per tick of 1/30 s: no jump anywhere


def test_it_stops_when_the_tool_did_not_stay_in_the_rack():
    """After all tries, or because the stand-in swings: in any case it ends, and does not go to the next tool."""
    with pytest.raises(runner.Stopped):
        go([TOOLS["fingers"].meet_deg])


def test_it_stops_when_something_strange_stays_on():
    with pytest.raises(runner.Stopped, match="expected none"):
        go([-1.0])


def test_a_tool_that_hung_in_the_funnel_gets_another_try():
    _, _, log = go([TOOLS["fingers"].meet_deg, JAW.empty_deg, TOOLS["vee"].meet_deg])
    assert any("still on the arm" in line for line in log)
    assert "vee" in log[-1]


def test_no_joint_is_sent_far_ahead():
    """The servos push in proportion to it: this is what protects them."""
    a, _, _ = go([JAW.empty_deg, TOOLS["vee"].meet_deg])
    assert a.ahead <= runner.LEAD_DEG + 0.01


def test_it_stops_when_the_new_tool_is_missing():
    with pytest.raises(runner.Stopped, match="expected vee"):
        go([JAW.empty_deg, JAW.empty_deg])


def test_it_stops_when_the_arm_is_stuck():
    with pytest.raises(runner.Stopped, match="does not get further"):
        go([JAW.empty_deg, TOOLS["vee"].meet_deg], stuck_after=60)


def test_it_stops_when_there_is_no_rack():
    """The stand-in arm above touches nothing, so it must not let go of the tool in the air."""
    s = arm.default()
    s.taught = True
    r = runner.Runner(s, Arm(s, [JAW.empty_deg], sag=0.0, solid=False), really=True, sleep=lambda _: None, say=lambda _: None)
    with pytest.raises(runner.Stopped, match="nothing to touch"):
        r.run(sequence.park("fingers", 30.0), "fingers", NONE)


def test_nothing_moves_without_really():
    s = arm.default()
    a = Arm(s, [JAW.empty_deg])
    lines = []
    runner.Runner(s, a, say=lines.append).run(sequence.change("fingers", "vee", s.stations), "fingers", "vee")
    assert a.sent == [] and "nothing was moved" in lines[-1]


def test_an_arm_that_was_never_taught_is_refused():
    s = arm.default()
    with pytest.raises(ValueError, match="never taught"):
        runner.Runner(s, Arm(s, [0]), really=True)


def test_command_line(capsys, tmp_path):
    assert cli.main(["--arm", str(tmp_path / "no.toml"), "list"]) == 0
    assert "fingers" in capsys.readouterr().out
    cli.main(["--arm", str(tmp_path / "no.toml"), "plan", "none", "finray"])
    out = capsys.readouterr().out
    assert "into the sockets" in out and "nothing was moved" in out
    cli.main(["tool", str(TOOLS["hook"].meet_deg)])
    assert capsys.readouterr().out.strip() == "hook"


def test_grip_limit_is_what_lerobot_expects():
    assert runner.grip_limit("fingers") == 500                 # the value LeRobot writes itself
    assert all(0 < runner.grip_limit(n) <= 500 for n in TOOLS)
    assert math.isclose(arm.default().percent(JAW.open_deg), 100)
