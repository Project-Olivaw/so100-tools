"""python -m so100_tools list | plan OLD NEW | tool ANGLE | teach | change OLD NEW --really

Everything but `teach` and `change --really` works without an arm. `change` without --really prints the plan and moves nothing.
"""
import argparse
import pathlib
import sys

from . import arm, runner, sequence, tools


def lerobot(port, robot_id):
    """LeRobot's own follower class. Imported here, so the rest works without LeRobot."""
    from lerobot.robots.so_follower import SO100Follower, SO100FollowerConfig
    # The motors stay on when the program ends: an arm that lets go falls onto the table, with the tool.
    robot = SO100Follower(SO100FollowerConfig(port=port, id=robot_id, disable_torque_on_disconnect=False))
    robot.connect(calibrate=False)
    return robot


def table():
    rows = ["tool      code  jaw stops at   LeRobot %   grip limit   length    mass (calculated)"]
    s = arm.default()
    for t in tools.TOOLS.values():
        rows.append(f"{t.name:9s} {t.code:3d}  {t.meet_deg:8.1f} deg  {s.percent(t.meet_deg):8.1f}   {runner.grip_limit(t.name):8d}   {1000 * t.tip_z_m:4.0f} mm   {1000 * t.mass_kg:4.0f} g")
    rows.append(f"{'none':9s}   -  {tools.JAW.empty_deg:8.1f} deg  {s.percent(tools.JAW.empty_deg):8.1f}")
    return "\n".join(rows)


def teach(setup, robot, path, ask=input):
    """Six questions for the directions, then the arm stands in each station once. Motors without torque, the arm moved by hand."""
    robot.bus.disable_torque()
    hints = ["turn the whole arm to its left, seen from behind it", "lean the upper arm forward and down", "bend the elbow so that the forearm goes down", "tilt the wrist down", "turn the wrist clockwise, seen from behind the arm"]
    # Positive in the model: pan to the left, lift, elbow and flex downwards, roll clockwise seen along the tool.
    for i, (name, hint) in enumerate(zip(arm.JOINTS, hints)):
        ask(f"{name}: hold the arm still and press Enter")
        a = robot.get_observation()[f"{name}.pos"]
        ask(f"  now {hint}, by about 20 degrees, and press Enter")
        b = robot.get_observation()[f"{name}.pos"]
        if abs(b - a) < 5:
            raise SystemExit(f"{name} moved only {abs(b - a):.1f} degrees: start again")
        setup.signs[i] = 1 if b > a else -1
    ask("Close the bare knuckle by hand to its stop, press Enter")
    setup.percent_at_empty = robot.get_observation()["gripper.pos"]
    ask("Open it until both stubs stand parallel (put a parked tool on them), press Enter")
    span = robot.get_observation()["gripper.pos"] - setup.percent_at_empty
    if span < 5:
        raise SystemExit("the gripper value hardly changed: calibrate LeRobot with the bare wrist first")
    setup.percent_per_deg = span / -tools.JAW.empty_deg
    for i, name in enumerate(setup.stations):
        ask(f"{name}: push the bare stubs all the way into this tool while it hangs in its station, press Enter")
        (setup.teach_zero if i == 0 else setup.teach_trim)(robot.get_observation(), name)
    path.write_text(setup.text())
    print(f"written: {path}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="so100_tools", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--arm", default="arm.toml", help="your arm's file (written by teach)")
    p.add_argument("--port", help="serial port of the follower")
    p.add_argument("--id", default="follower", help="LeRobot's id of the follower (its calibration file)")
    p.add_argument("--rack", default="fingers,finray,vee,grab", help="tools in the rack, in order")
    p.add_argument("--first", type=float, default=30.0, help="pan angle of the first station, for plan and teach")
    sub = p.add_subparsers(dest="do", required=True)
    sub.add_parser("list")
    for name in ("plan", "change"):
        q = sub.add_parser(name)
        q.add_argument("old")
        q.add_argument("new")
        if name == "change":
            q.add_argument("--really", action="store_true", help="move the arm")
    q = sub.add_parser("tool")
    q.add_argument("angle", type=float, help="where the closed jaw stopped, degrees from the docking angle")
    sub.add_parser("teach")
    a = p.parse_args(argv)
    path = pathlib.Path(a.arm)
    names = tuple(a.rack.split(","))
    setup = arm.load(path) if path.exists() and a.do != "teach" else arm.default(names, a.first)
    if a.do == "list":
        print(table())
    elif a.do == "tool":
        print(tools.identify(a.angle) or "nothing I know")
    elif a.do == "teach":
        teach(setup, lerobot(a.port, a.id), path)
    else:
        moves = sequence.change(a.old, a.new, setup.stations)
        really = getattr(a, "really", False)
        robot = lerobot(a.port, a.id) if really else None
        runner.Runner(setup, robot, really).run(moves, a.old, a.new)
    return 0


if __name__ == "__main__":
    sys.exit(main())
