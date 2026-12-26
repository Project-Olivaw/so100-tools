# M.A.N.I.T.A.S.: assembly manual

**Juan Manuel Young Hoyos** · [@Youngermaster](https://github.com/Youngermaster) · Project Olivaw

[This project](https://github.com/Project-Olivaw/so100-tools) · [Project Olivaw](https://github.com/Project-Olivaw)

PDF version: [so100-tools-manual.pdf](so100-tools-manual.pdf)

<p align="center"><img src="img/hero.png" width="640"></p>

Two printed parts replace the standard gripper; seven light tools click on and off in a printed rack. No motor, magnet or spring is added. Nothing of this has been printed yet: the manual is drawn from the CAD. Print bed 1, the hand test, and stop there until you have tried it.

> **Warning.** **Nothing in this manual has been built.** The pictures come from the CAD, the steps are the plan. Print bed 1, do section H, and stop there. Everything after it waits for what you felt in your hands.

## How this manual works

<p align="center"><img src="img/hero.png" width="50%"></p>

|  | Section | What you do |
| --- | --- | --- |
| **H** | Hand test | one print bed, one screw: does the coupling click, hold and let go? |
| **A** | Wrist | waits for H: two parts replace the standard gripper |
| **B** | Tools | waits for H: cards and soft tips |
| **C** | Rack | waits for H: one station per tool |
| **D** | First change | waits for H: calibrate, teach, let the arm do it |

In every picture the **coloured** parts are the ones you add in that step. **Pale** parts are already there. A blue arrow shows the way a part goes on.

Screws are colour-coded by length in the pictures (real ones are all the same colour):

| Screw | Colour in the pictures |
| --- | --- |
| M3 x 6 | pink |
| M3 x 8 | blue |

Yellow cylinders are heat-set inserts, light grey discs are washers.

> **Two kinds of screws.** Pink and blue: M3 machine screws, 6 and 8 mm long. They go into the metal horns and into heat-set inserts, and may be opened as often as you like. Green: M2 x 5. They cut their thread into printed plastic: turn them until they touch, then a little more, and stop. The small holes in the servo's own case are not used: a servo that moves between arms would wear them out.

What to print, in which plastic and which way up: [`hardware/print/PRINT.md`](../../hardware/print/PRINT.md). Screws and inserts: [`hardware/bom.md`](../../hardware/bom.md).

> **Warning.** **The latch prints lying on its side, never standing.** It is a leaf that bends at every change of tools. On its side the layers run along the leaf and bend with it. Standing up, every bend would pull the layers apart until it snaps. The files are turned the right way already: do not let the slicer turn them.

## H  Hand test

Four small prints from bed 1, one M2 x 5 screw. The second latch is a spare.

| <img src="img/part-tstub.png" width="150"> | <img src="img/part-latch.png" width="150"> | <img src="img/part-tshoe.png" width="150"> | <img src="img/part-tplate.png" width="150"> |
| :---: | :---: | :---: | :---: |
| **1 x** test stub | **2 x** latch | **1 x** test socket | **1 x** test slot |

| <img src="img/part-m2.png" width="150"> |
| :---: |
| **1 x** M2 x 5 screw |


### H1  Latch into the stub

**You need:** 1 x latch, 1 x M2 x 5 screw

<p align="center"><img src="img/h1.png" width="640"></p>

Clean the support off the slanted faces of the stub first: they centre the tool. Lay the latch in its pocket, nose outwards and next to the thick end. The screw sits in a slot: leave it a quarter turn loose.

### H2  Socket on, and set the latch

**You need:** 1 x test socket

<p align="center"><img src="img/h2.png" width="640"></p>

Push the socket on until it clicks and stands on the shoulder. Now push the latch's foot towards the closed end, so that the nose pulls the socket down, and tighten the screw through the opening. Not too hard: it cuts its own thread in plastic.

> **Good:** one clear click. The socket does not rattle, does not turn and does not come off when you pull with some force (calculated: at least 20 N, two bags of sugar).

### H3  The slot lets it go

**You need:** 1 x test slot

<p align="center"><img src="img/h3.png" width="640"></p>

Slide the slot into the socket's groove from the side, as the arm does it from above. All the way in, the plate holds the nose back. Now pull the stub out with two fingers.

> **Good:** the stub comes out almost by itself, and only while the slot is all the way in. Push it in again, pull the slot off sideways: it is latched. Do that fifty times and look at the leaf: no white line, no crack.

<p align="center"><img src="img/section.png" width="95%"></p>

| What you feel | What to change in `hardware/params.toml`, then print bed 1 again |
| --- | --- |
| the socket does not go on, or needs a hammer | bed 2 has sockets with 0.10 and 0.22 mm instead of 0.15: `[stub] gap_mm` |
| it rattles although the latch is home | `[stub] contact_mm` 0.05 less, or the tight socket of bed 2 |
| no click, or it comes off when pulled | loosen the screw and push the foot further; else `[latch] nose_out_mm` 0.2 more |
| the slot does not open it | `[latch] nose_out_mm` 0.2 less |
| the slot does not slide into the groove | clean both; else `[rack] plate_mm` 0.2 less |
| the leaf turns white or cracks | was it printed on its side? else `[latch] leaf_mm` 0.8 instead of 1.0 |

> **Warning.** **Stop here.** Write down what you felt, with the plastic and the printer's preset. The rest of this manual is a plan until this test was good.

## A  Wrist

Power off. Take the standard gripper off: its two printed parts and motor 6. Keep both parts and their screws: put back, they make an unchanged SO-100 again. Motor 6 keeps its number, its horns and its gears.

**Take every crumb of support out** of the wrist body, above all in the pocket: a small screwdriver, from the side. Turn an M3 screw through each hole once, without a motor behind it.

### A1  Three inserts  (soldering iron, 230 degrees)

**You need:** 3 x M3 insert, 1 x wrist body

<p align="center"><img src="img/a1.png" width="640"></p>

Flush with the face or a little below it.

### A2  Wrist body on the arm

**You need:** 4 x M3 x 6 (pink)

<p align="center"><img src="img/a2.png" width="640"></p>

From inside the pocket, on the horn of motor 5, with the stub on the side where the fixed jaw was.

### A3  Knuckle on motor 6

**You need:** 1 x motor 6, 1 x knuckle, 8 x M3 x 6 (pink)

<p align="center"><img src="img/a3.png" width="640"></p>

On the bench. Four screws into the driven horn, four into the free horn behind. The motor can be anywhere in its turn: the calibration finds it.

### A4  Motor into the wrist

<p align="center"><img src="img/a4.png" width="640"></p>

It slides in from the side of the camera, by hand, cable first through the open side. If it does not go in, look for a crumb first.

> **Good:** the servo slides in by hand, all the way, and does not rattle. If it is too tight or too loose, one number is wrong: the servo gauge of the [RX Robo Rider arms](https://github.com/Project-Olivaw/RX-Robo-Rider-Arm) tells you which, so that servos can move between arms. Until somebody has tried the gauge with a real servo, 0.15 mm on each side is a start value.

### A5  Door

**You need:** 1 x door, 3 x M3 x 8 (blue)

<p align="center"><img src="img/a5.png" width="640"></p>

It presses on the two rails of the motor. The knuckle must turn freely until it meets the door's edge: that stop is the zero of the gripper.

### A6  Latches  (x 2)

**You need:** 2 x latch, 2 x M2 x 5 screw

<p align="center"><img src="img/a6.png" width="640"></p>

As in H1 and H2, with the real tool: click it on, push the foot, tighten.

## B  Tools

<p align="center"><img src="img/tools.png" width="100%"></p>

What each one is for and a test with twenty tries: [`docs/tools.md`](../tools.md). Print the fingers first, then only what you need.

### B1  Card  (for every tool)

<p align="center"><img src="img/b1.png" width="640"></p>

A drop of glue, bars outwards, the bar's end with the larger edge next to the arm. The camera and you can read from it which tool this is.

### B2  Soft tips  (`finray` and `vee`)

**You need:** 2 x M3 insert, 2 x M3 x 8 (blue)

<p align="center"><img src="img/b2.png" width="640"></p>

One insert in the end of each rail. Slide the soft tip on from the open side and close it with one screw.

> **Warning.** Printed plastic is **not food safe**. No knife and no soldering iron on an arm that a policy drives.

## C  Rack

### C1  Plate on its foot  (for every station)

**You need:** 1 x rack plate, 1 x rack foot, 2 x M3 insert, 2 x M3 x 8 (blue)

<p align="center"><img src="img/c1.png" width="640"></p>

Inserts into the plate from below, screws through the foot. The thin edge of the plate is up. The pictures show the plate in ice blue; the print file has it in black.

### C2  Side by side

**You need:** 2 x key

<p align="center"><img src="img/c2.png" width="640"></p>

Two keys join neighbours. The feet make a part of a ring: its centre must be the axis on which the arm turns, 218 mm from the inner edges.

Screw the feet to the table or use strong tape. A millimetre or two beside the drawing does not matter, moving afterwards does.

## D  First change

|  | Step | How |
| --- | --- | --- |
| 1 | By hand | motors off. Hang a tool into the rack, push the stubs in, lift. Then put it back. Do this before any motor does it |
| 2 | Calibrate LeRobot | with the bare wrist, no tool: closed is the stop at the door |
| 3 | Teach | `python -m so100_tools teach`: the arm stands in every station once, led by your hand |
| 4 | Look at the plan | `python -m so100_tools plan fingers vee`: nothing moves |
| 5 | Let it do it | `python -m so100_tools change fingers vee --really`, one hand on the power switch, no fingers near the rack |

Details, and how the tool's number gets into a dataset: [`docs/software/lerobot.md`](../software/lerobot.md).

| If | Then |
| --- | --- |
| the program stops: `found nothing to touch` | the rack stands much lower or further away than it was taught: teach again |
| `caught ... before the end` | the rack was moved to the side, or its foot is loose: screw it down, teach again |
| `not there after ... s`, or a servo switches itself off | it swings or pushes too long: power off, look for what holds the tool, and tell us |
| `expected none, the jaw stopped at ...` | the tool is still on the arm. Power off, take it off by hand in the rack, look at both latches |
| one half of the tool hangs | one latch did not click: push it home by hand, then look whether its foot slipped (H2) |

> **Warning.** **When you switch the power off or stop the program, the arm falls.** Hold it, or bring it to its rest position first.

> **Tell us.** Count twenty changes: how many went well, and at which move the others stopped. The program says it.

## About this manual

The pictures are drawn from `hardware/cad/so100-tools-assembly.step` by the scripts in [`tools/`](tools/); the text lives in `tools/content.py`. To rebuild everything after a CAD change, run `./build.sh` in this folder.
