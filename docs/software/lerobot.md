# With LeRobot

[`software/so100_tools`](../../software/so100_tools) is a small Python package without dependencies. It talks to a robot only through LeRobot's two calls, `get_observation()` and `send_action()`, with LeRobot's names (`shoulder_pan.pos` and so on). Without `--really` it prints and moves nothing. **Tested with a simulated arm, never with a real one.**

```sh
cd software
uv run python -m so100_tools list                        # the tools, their angles and limits
uv run python -m so100_tools plan fingers vee            # every move of a change, nothing moves
uv run python -m so100_tools teach --port /dev/tty.usbmodemXXXX          # once: writes arm.toml
uv run python -m so100_tools change fingers vee --really --port /dev/tty.usbmodemXXXX
```

## Once, for your arm

1. **Calibrate LeRobot with the bare wrist**, no tool on it: closed is the stop of the knuckle against the door, open is the other end. The gripper's 0 to 100 then covers the same 100 degrees with every tool, and policies trained with different tools share one scale.
2. **Screw the rack down** (or tape it), its feet side by side.
3. **`teach`**: the motors are off and you move the arm by hand. It asks for the direction of each joint, then you push the bare stubs into each parked tool once. That one pose per tool removes the errors of the table, the rack and the calibration at the same time.
4. Do it again when the rack was moved or the arm was calibrated again.

## Which tool is on

Two ways, without electronics:

- **By feel.** The empty jaw closes gently. Every tool stops it at an angle of its own, 2.5 degrees or more from the next; no tool at all is the knuckle's stop. `tools.identify(angle)` gives the name, or `None` when the angle lies between two bands. The runner does this after every change and stops the arm when the answer is wrong.
- **By eye.** Each tool has a white card with black bars on the side of the wrist camera: three bits, printed. A policy sees it in every picture of that camera. We have not written a reader for it; the card is there so that data taken today can be sorted later.

## In a dataset and for a policy

- Write the tool's `code` (0 for none) as an extra number into every frame, for example `observation.tool`, next to `observation.state`. A policy with cameras could find it out alone; one number is cheaper and never in the shade.
- Name the tool in the task text as well: "take the card with the spatula".
- **Do not record the change itself as part of a skill.** It is a fixed sequence that can be checked at every step. Let the policy, or a person, only choose the tool: end the episode, call `change`, begin the next one.
- With the tool, set the grip limit: `grip_limit("tweezer")` is the value for the gripper's `Max_Torque_Limit` (LeRobot writes 500 of 1000 itself). Too much for the tweezer bends its tips.
- Two arms: LeRobot's `bi_so_follower` is two followers. Each arm has its own `arm.toml` and its own rack; run the changes one after the other.

```python
from so100_tools import Runner, change, grip_limit, load

setup = load("arm.toml")
Runner(setup, robot, really=True).run(change("fingers", "vee", setup.stations), "fingers", "vee")
robot.bus.write("Max_Torque_Limit", "gripper", grip_limit("vee"))
```

## What the runner does when something is wrong

It reads the encoders 30 times a second and moves the goal on until the arm is where it should be, but never more than a few millimetres ahead: that is also the limit of its force. Where the slot or a socket guides the wrist, it pushes only along its line, with 5 to 10 N, and gives way across it. No joint is ever sent more than 5 degrees ahead of where it is, which is about 65 % of what stalls the servo (82 % in the worst simulated case, a stiffer servo). (Newtons and percent are calculated from a servo stiffness that others measured on an SO-101. Your servos also have a protection of their own that lets go when the load is high for too long; read its values from the servo before the first try `[measure]`.) When it touched the floor of the slots, it jiggles a little: a tool that hangs in the funnel moves, one that is down does not. When the jaw still feels the old tool afterwards, it goes back and tries beside it. The floor of the slot and the shoulders of the stubs are found by touch, not by numbers, and a stub that misses its socket tries again a little beside it. When a move does not arrive within five seconds, when there is nothing to touch, or when the jaw feels another tool than expected, it raises `Stopped`, holds still and says at which move and by how much. A person looks, takes the tool off by hand if needed, and starts again.
