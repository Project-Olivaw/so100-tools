"""Carries out a list of moves. Without `really=True` it only prints them.

A robot is anything with LeRobot's two calls, get_observation() and send_action(). The servos have no integral part and stop beside their goal, up to some
millimetres at the wrist. So the runner reads the encoders and moves the goal on until the arm is where it should be. How far the goal may run ahead is limited:
the servos push in proportion to it, so this is also the limit of the force. When the arm does not follow, the path waits. In the rack it goes on with a force
along its line instead: the same correction in joint angles would push sideways as well, and in the simulator that wedged the tool in the funnel.
"""
import math
import time
from dataclasses import replace

from . import kinematics
from .sequence import TURN, at_pan
from .tools import JAW, NONE, band, get, identify

HZ = 30
SETTLE_S = 5.0
GAIN = 0.12                                               # part of the error that is added to the goal, per step
GOOD_MM = 0.5                                             # nearer than this is there
AHEAD_DEG = 4.5                                           # the correction of a joint is never larger
LEASH_MM = 4.0                                            # the path waits when the wrist is further from it than this
GENTLE = (2.0, 2.5)                                       # the same two limits, mm and degrees, while a stub looks for its socket: a tool in the rack is light and tips
LEAD_DEG = 5.0                                            # no joint is ever sent further ahead of where it is: about 1.9 Nm, 65 % of what stalls the servo
UP_N, DOWN_N, IN_N, GENTLE_N = 10.0, 8.0, 8.0, 5.0        # in a guide the arm pushes along its line only, with at most this much, calculated from the servos' stiffness
#                                                           (a part of it, up to 4 N, goes into the friction of the servos: most when it goes up after it went down),
GUIDED_MM = 1.5                                           # and the path waits already when it is this far ahead: that is another 3 to 4 N. More would bring a servo near its stall
PUSH_STEP = 0.3                                           # N more for each mm it is behind, per step
TILT_NM, TILT_STEP = 0.3, 0.015                           # the same for keeping the tool level: Nm, and Nm per degree and step
YIELD_MM = 6.0                                            # a move that is guided by the rack gives way across its line up to this much,
YIELD_FROM_MM = 2.0                                       # but not to the few millimetres that the servos sag in free air
LOOSE_MM = 2.5                                            # moves sideways more than this when jiggled: not down in the slots
SANK_MM = 1.0                                             # and when it sinks more than this by a jiggle, it was not down either
JIGGLES = 5
PATIENCE_S = 20                                           # a move may take this much longer than three times what it should
STALL_S = 0.7                                             # waiting this long without moving is touching something


class Stopped(RuntimeError):
    """The arm is not where it should be. It holds still; a person looks."""


def _give(have, off, most, free):
    """Follows an error across the path slowly, once it is larger than `free`."""
    over = off - math.copysign(free, off) if abs(off) > free else 0.0
    return max(-most, min(most, have + 0.05 * over))


class Runner:
    def __init__(self, setup, robot=None, really=False, sleep=time.sleep, say=print):
        self.setup, self.robot, self.really, self.sleep, self.say = setup, robot, really, sleep, say
        self.trim = [0.0] * 6                               # what the goal is ahead of the wanted joints
        self.tool = None
        self.goal = None
        self.now = None                                     # what the encoders said last
        self.push = None                                    # while it pushes: the correction without the push, along u or not, force (N), tilt (Nm), force that holds the height (N)
        self.left = ()                                      # the tries that the last touch did not need
        if really and robot is None:
            raise ValueError("no robot")
        if really and not setup.taught:
            raise ValueError("this setup was never taught at the rack: run `python -m so100_tools teach` first")

    # ---- talking to the arm
    def read(self):
        self.now = self.setup.from_robot(self.robot.get_observation(), self.tool)
        return self.now

    def send(self, q):
        """One step: sends the goal, waits, reads where the arm is."""
        self.goal = list(q)
        ahead = [a + b for a, b in zip(q, self.trim)]
        if self.now:
            ahead[:5] = [max(n - LEAD_DEG, min(n + LEAD_DEG, a)) for a, n in zip(ahead[:5], self.now)]
        self.robot.send_action(self.setup.to_robot(ahead, self.tool))
        self.sleep(1 / HZ)
        return self.read()

    # ---- one move
    def run(self, moves, old=NONE, new=NONE):
        pan = 0.0 if not self.really else self.read()[0]
        for i, m in enumerate(moves):
            m = at_pan(m, pan)
            pan = m.pan
            q = m.joints()                                 # raises OutOfReach before anything moves
            self.say(f"{i + 1:2d}  {m.name:26s} u {1000 * m.u:4.0f} mm  z {1000 * m.z:4.0f} mm  joints {' '.join(f'{v:7.1f}' for v in q)}")
        if not self.really:
            self.say("nothing was moved: this is the plan (add --really on a taught arm)")
            return
        self.tool = old if old != NONE else new
        released = old == NONE
        for i, m in enumerate(moves):
            if released:
                self.tool = new
            if m.action != "release":
                self.go(at_pan(m, self.read()[0] if self.goal is None else self.goal[0]))
                continue
            while not (free := self.leave(m)) or not self.let_go(old):
                over, down = moves[i - 2], moves[i - 1]
                up = replace(over, name="up again", u=m.u if free else kinematics.forward(self.goal)[0], speed=down.speed)
                for again in (up, over, replace(down, tries=self.left)):
                    self.go(at_pan(again, self.goal[0]))
            released = True
        if new != NONE:
            self.expect(new)

    def go(self, m):
        """One move; with `feel`, several tries."""
        if self.goal is None:
            self.goal = self.read()
        u, z, _ = kinematics.forward(self.goal)
        if "z" in m.keep:
            m = replace(m, z=z + m.rise_mm / 1000)
        if "u" in m.keep:
            m = replace(m, u=u)
        if not m.feel:
            if not self.follow(m):
                raise Stopped(f"{m.name}: the arm does not get further, {self.error_mm(self.goal, self.read()):.1f} mm from its path")
            if m.yields:
                u1, z1, _ = kinematics.forward(self.goal)
                m = replace(m, u=m.u if abs(m.u - u) > abs(m.z - z) else u1, z=z1 if abs(m.u - u) > abs(m.z - z) else m.z, pan=self.goal[0])
            return self.settle(m)
        begin = replace(m, name=f"{m.name}, once more", u=u, z=z, feel="", tol_mm=2.5)
        for i, (du, dz) in enumerate(m.tries):
            du, dz = du / 1000, dz / 1000
            self.left = m.tries[i + 1:]
            if du or dz:
                self.say(f"    once more, {1000 * du:+.1f} mm out and {1000 * dz:+.1f} mm up")
                start = replace(begin, u=begin.u + du, z=begin.z + dz)
                self.follow(begin)
                self.follow(start)
                self.settle(start)
            past = m.past_mm / 1000
            aim = replace(m, u=m.u + past, z=m.z + dz) if m.feel == "in" else replace(m, u=m.u + du, z=m.z - past)
            trim = list(self.trim)
            touched = not self.follow(aim)
            loose = 0.0
            for _ in range(JIGGLES if m.jiggle and touched else 0):
                before = kinematics.forward(self.read())[1]
                loose = self.jiggle()
                touched = not self.follow(replace(aim, guided_mm=0.0))       # and press once more: a jiggle also frees what was wedged
                sank = 1000 * (before - kinematics.forward(self.read())[1])
                if not touched or (loose < LOOSE_MM and sank < SANK_MM):
                    break
            now = self.read()
            u1, z1, _ = kinematics.forward(now)
            short = 1000 * (m.u - u1 if m.feel == "in" else z1 - m.z)
            self.ease(now, trim)                           # stop pushing: from here the arm goes on from where it stands
            if -short > m.past_mm - 1.5 and not m.may_miss:
                raise Stopped(f"{m.name}: found nothing to touch, {-short:.0f} mm past the drawn place. Is the rack where it was taught?")
            if short < m.early_mm and loose < LOOSE_MM:
                self.say(f"    felt {-short:+.1f} mm from the drawn place" if touched else "    felt nothing, at the end of the way")
                return None
        raise Stopped(f"{m.name}: caught {short:.0f} mm before the end, {len(m.tries)} tries")

    def jiggle(self, mm=3.0):
        """Swings the arm a little to both sides, then in and out, while it goes on pressing down. Returns how far it moved sideways, in mm: almost
        nothing when the straight slots hold the tool, millimetres when it hangs in the funnel above them."""
        (u, z, pitch), pan, roll, jaw, seen = kinematics.forward(self.goal), self.goal[0], self.goal[4], self.goal[5], []
        for side, out in ((1, 0), (-1, 0), (0, -1), (0, 1), (0, 0)):
            q = [*kinematics.solve(u + out * mm / 1000, z, pan + side * math.degrees(mm / 1000 / u), pitch, roll), jaw]
            for _ in range(int(0.3 * HZ)):
                now = self.send(q)
                if side:
                    seen.append(now[0])
        return 1000 * math.radians(max(seen) - min(seen)) * u

    def ease(self, q, trim, steps=12):
        """Takes the push away within half a second, without a jump."""
        self.push = None
        q0, t0 = list(self.goal), list(self.trim)
        for i in range(1, steps + 1):
            k = i / steps
            self.trim = [a + (b - a) * k for a, b in zip(t0, trim)]
            self.send([a + (b - a) * k for a, b in zip(q0, q)])

    def follow(self, m):
        """A straight line in the plane, the tool level all the way. False: something is in the way.

        A move that `yields` drives only along its line once the guide has it (guided_mm). Across it the arm gives way to the slot or the socket, up to YIELD_MM.
        """
        start = self.goal
        u0, z0, p0 = kinematics.forward(start)
        dist = math.hypot(m.u - u0, m.z - z0)
        along_u = abs(m.u - u0) > abs(m.z - z0)
        sign = 1 if (m.u - u0 if along_u else m.z - z0) > 0 else -1
        seconds = max(dist / m.speed, abs(m.pan - start[0]) / TURN, abs(m.jaw - start[5]) / 90, 1 / HZ)
        n, i, still, last = max(1, math.ceil(seconds * HZ)), 0, 0, None
        leash, push, held = (*GENTLE, list(self.trim)) if m.gentle else (LEASH_MM, None, None)
        across, turn, open_ = 0.0, 0.0, 0.0                  # how far it gave way: m, and degrees of pan and jaw
        ticks, most_ticks = 0, 3 * n + PATIENCE_S * HZ
        while i < n:
            ticks += 1
            if ticks > most_ticks:                          # neither there nor standing still: it swings
                raise Stopped(f"{m.name}: not there after {ticks / HZ:.0f} s, and it does not stand still either")
            k = (i + 1) / n
            mix = lambda a, b: a + (b - a) * k              # noqa: B023
            u, z, pan = mix(u0, m.u), mix(z0, m.z), mix(start[0], m.pan) + turn
            u, z = (u, z + across) if along_u else (u + across, z)
            rest = mix(p0, 0.0), mix(start[4], 90.0)
            q = [*kinematics.solve(u, z, pan, *rest), mix(start[5], m.jaw) + open_]
            now = self.send(q)
            here = kinematics.forward(now)
            if m.yields and k * dist >= m.guided_mm / 1000:
                off = here[1] - z if along_u else here[0] - u
                if not m.hold_z:
                    across = _give(across, off, YIELD_MM / 1000, YIELD_FROM_MM / 1000)
                turn = _give(turn, now[0] - pan, math.degrees(YIELD_MM / 1000 / u), math.degrees(YIELD_FROM_MM / 1000 / u))
                open_ = _give(open_, now[5] - q[5], 4.0, 0.3)      # the two halves have to fit the distance of the slots
                want = [*kinematics.solve(*((u, here[1]) if along_u else (here[0], z)), now[0], *rest), q[5]]
                if not self.push or self.push[1] != along_u:
                    self.push = (list(self.trim), along_u, 0.0, 0.0, 0.0)          # a second push goes on from the first, it does not come on top
                base, _, force, tilt, lift = self.push
                most = GENTLE_N if m.gentle else IN_N if along_u else UP_N if m.z > z0 else DOWN_N
                force = max(-most, min(most, force + PUSH_STEP * 1000 * (u - here[0] if along_u else z - here[1])))
                tilt = max(-TILT_NM, min(TILT_NM, tilt + TILT_STEP * (rest[0] - here[2])))
                if m.hold_z:
                    lift = max(-UP_N, min(UP_N, lift + PUSH_STEP * 1000 * (z - here[1])))
                self.push = (base, along_u, force, tilt, lift)
                self.trim[1:4] = [t + d for t, d in zip(base[1:4], kinematics.lead(now, *((force, lift) if along_u else (0.0, force)), tilt))]
            else:
                want = q
                self.correct(want, now, push, held)
            behind = 1000 * sign * (u - here[0] if along_u else z - here[1])
            if behind < GUIDED_MM if self.push else self.error_mm(want, now) < leash:       # in a guide the path does not wait for an arm that is ahead
                i, still = i + 1, 0
            else:
                still = still + 1 if last and math.dist(here[:2], last[:2]) < 0.0001 else 0
                if still > STALL_S * HZ:
                    return False
            last = here
        return True

    def correct(self, q, now, push=None, held=None):
        """Moves the goal on by a part of the error. `push`: at most so many degrees away from what held the arm in free air."""
        self.push = None
        for j in range(5):
            want = self.trim[j] + GAIN * (q[j] - now[j])
            if push:
                want = max(held[j] - push, min(held[j] + push, want))
            self.trim[j] = max(-AHEAD_DEG, min(AHEAD_DEG, want))

    def error_mm(self, q, now):
        """Distance of the wrist from where the joints q would put it."""
        (u, z, _), (u1, z1, _) = kinematics.forward(q), kinematics.forward(now)
        return 1000 * math.sqrt((u - u1) ** 2 + (z - z1) ** 2 + (math.radians(q[0] - now[0]) * u) ** 2)

    def settle(self, m):
        """Waits until the wrist is there and stands still."""
        q, good, last = m.joints(), 0, None
        for _ in range(int(SETTLE_S * HZ)):
            now = self.send(q)
            if self.error_mm(q, now) > GOOD_MM:             # nudging on inside this would keep a servo with sticky gears swinging for ever
                self.correct(q, now)
            off = 1000 * abs(kinematics.forward(q)[1] - kinematics.forward(now)[1]) if m.only_z else self.error_mm(q, now)
            calm = last is not None and self.error_mm(last, now) < 0.2
            good, last = good + 1 if off < m.tol_mm and calm else 0, now
            if good >= 6:
                return
        if off < m.tol_mm:
            return
        raise Stopped(f"{m.name}: still {off:.1f} mm away after {SETTLE_S:g} s (allowed {m.tol_mm:g})")

    # ---- which tool
    def feel(self, past_deg=2.0, seconds=4.0):
        """Closes the empty jaw gently until it stands still, and reads where. Opens it to the docking angle again."""
        q, still, last = list(self.goal), 0, None
        for _ in range(int(seconds * HZ)):
            now = self.read()[5]
            q[5] = max(q[5] - 60 / HZ, now - 2.0, JAW.empty_deg - past_deg)          # never more than 2 degrees ahead: a small force
            self.send(q)
            still = still + 1 if last is not None and abs(now - last) < 0.15 else 0
            last = now
            if still > 0.3 * HZ:
                break
        found = self.read()[5]
        while q[5] < 0:
            q[5] = min(0.0, q[5] + 60 / HZ)
            self.send(q)
        for _ in range(HZ // 3):
            self.send(q)
        return found

    def leave(self, m):
        """Goes back out of the parked tool. False: it is held, because the tool hangs in the funnel and a latch is still closed."""
        trim = list(self.trim)
        try:
            self.go(at_pan(m, self.goal[0]))
        except Stopped as e:
            if not self.left:
                raise
            self.say(f"    {e}")
            self.ease(self.read(), trim)
            return False
        return True

    def let_go(self, old):
        """After parking the jaw must be empty. When it still feels the whole old tool, the tool hung in the funnel and came along: there is another try."""
        if self.expect(NONE, or_else=old if self.left else None) == NONE:
            return True
        self.say(f"    {old} is still on the arm")
        return False

    def expect(self, name, or_else=None):
        deg = self.feel()
        found = identify(deg)
        self.say(f"    the jaw stops at {deg:.1f} degrees: {found or 'nothing I know'}")
        if found != name and (or_else is None or found != or_else):
            lo, hi = band(name)
            raise Stopped(f"expected {name} ({lo:.1f} to {hi:.1f} degrees), the jaw stopped at {deg:.1f}")
        return found


def plan(moves):
    """The plan as text, without a robot."""
    out = []
    Runner(None, say=out.append).run(moves)
    return "\n".join(out)


def grip_limit(tool):
    """What to write into the gripper's Max_Torque_Limit (0 to 1000) for this tool."""
    return round(10 * get(tool).grip_percent)
