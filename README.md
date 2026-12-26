<a href="https://github.com/Project-Olivaw"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/olivaw-lockup-project-dark.png">
  <img src="docs/brand/olivaw-lockup-project-light.png" alt="Project Olivaw" width="300">
</picture></a>

# M.A.N.I.T.A.S.

> **Modular Arm, Nimble Interchangeable Tools, Automatic Swap.** In Spanish, a person who is *manitas* is good with their hands, and the word itself means little hands.
> This is one robot arm, the SO-100, with a small hand for every job, and it is made to change them by itself.

![An SO-100 taking its next tool from the rack](docs/img/arm-at-rack.png)

Part of [Project Olivaw](https://github.com/Project-Olivaw). The name is a working title and may still change; the address of this repository stays.

**Status: work in progress. Designed, calculated and simulated; nothing is printed, and nothing has been on an arm.** Print [bed 1](hardware/print/PRINT.md), a hand test of one coupling. Everything else waits for its result.

## What it does

Two parts replace the standard gripper of the SO-100. Each jaw now ends in a tapered stub, and every tool is a pair of light sockets on those stubs. Motor 6 still moves the tool directly. No motor, magnet, spring or cable is added.

![The seven tools on the wrist](docs/img/tools.png)

What each tool is for, why the standard jaws fail there, and how to test that with twenty tries: [`docs/tools.md`](docs/tools.md).

## How a change works

A thin latch in each stub holds the tool. The only thing that opens it is the plate of the rack: it slides into a groove of the tool and pushes the latch in. So the arm cannot lose a tool on the way, also when the power fails.

![Section: latched on the arm, open in the rack](docs/img/latch-section.png)

1. Down into the slots: the plate opens both latches and holds the tool.
2. Straight back: the stubs come out, the tool stays.
3. Turn to the next station, straight in, a little up, push: the latches click. Then up and away.

![The rack with four tools](docs/img/rack.png)

**In the simulator the arm changes its tools by itself**: 44 of 45 changes with a rack that was taught well, 88 of 90 with the errors that others measured on a real arm. Simulated, not tried: how, what went wrong, and what a simulator cannot show, is in [`docs/design/coupling.md`](docs/design/coupling.md#can-the-arm-do-it-alone-in-the-simulator). The pictures show the rack in ice blue; the print files have it in black.

## Try the software without an arm

```sh
cd software
uv run python -m so100_tools list
uv run python -m so100_tools plan fingers vee
```

It prints every move and moves nothing. With LeRobot and a real arm: [`docs/software/lerobot.md`](docs/software/lerobot.md).

## Build one

1. [Print bed 1](hardware/print/PRINT.md) and try it in the hand. Tell us what you felt.
2. Only then: [parts](hardware/bom.md), the other beds, the [assembly manual](docs/manual/README.md).

The two old gripper parts fit again at any time: this is no one-way street.

## Not the first, and why another one

[chaseab/so101-toolchanger](https://github.com/chaseab/so101-toolchanger) has changed tools on a real SO-101 a hundred times in a row. If you want something proven today, build that. Ours puts less weight on the wrist and leaves motor 6 connected to the tool, but it has yet to touch plastic. Who else did what: [`docs/design/prior-art.md`](docs/design/prior-art.md). The idea that a robot should have a toolbox comes from [SwapBot](https://personalrobotics.cs.washington.edu/SwapBot-Wild/); nothing of their design is used here.

## Where things are

| Path | What |
| --- | --- |
| [`docs/spec.md`](docs/spec.md) | State, decisions, rules, the name |
| [`docs/design/coupling.md`](docs/design/coupling.md) | Five couplings compared, and why this one |
| [`hardware/params.toml`](hardware/params.toml) | Every number, one source of truth |
| [`hardware/cad/`](hardware/cad) | The model in CadQuery and its [check report](hardware/cad/CHECK_REPORT.md) |
| [`software/`](software) | The Python package: tools, moves, checks |
| [`sim/`](sim) | Payload, error at the rack, and the change in MuJoCo |
| [`docs/handheld.md`](docs/handheld.md) | The same tools in the hand, for collecting data. Design only |

`scripts/verify.sh` checks everything, `--quick` without CAD and simulation.

**Printed plastic is not food safe**, and nothing sharp or hot belongs on an arm that a policy drives.

## Licence and credit

You may build it, change it, share it and sell it, under the [CERN Open Hardware Licence v2, permissive](LICENSE). In short, the licence itself decides:

- **Keep the credit.** The [`NOTICE`](NOTICE) stays with copies and with changed versions, and you add a line that says what you changed and when.
- **Products too.** Whoever gets a tool or a kit made from this must be able to find that notice: on the product's page, in its manual or on the box.

The line to copy:

> Based on M.A.N.I.T.A.S. by Juan Manuel Young Hoyos, Project Olivaw: https://github.com/Project-Olivaw/so100-tools

If you post a video or a remix, please put the line where people see it. I would love to see what you build.

The arm is the [SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100) by TheRobotStudio, and its MuJoCo model in `sim/so100/` comes from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie); both are
Apache-2.0 and keep their own notice. [SwapBot](https://personalrobotics.cs.washington.edu/SwapBot-Wild/) by the Personal Robotics Lab gave the idea of a toolbox for a robot; nothing of it is in here, because its hardware has a
non-commercial licence. The arm's model, the fonts and the Olivaw logo are not covered by our licence, see [`NOTICE`](NOTICE).
