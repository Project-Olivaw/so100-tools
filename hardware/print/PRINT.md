# Print it

**Print bed 1 only, and try it in the hand. Everything else waits for its result.** Designed, calculated and sliced; no part of this has been printed yet.

Open a file in [OrcaSlicer](https://github.com/SoftFever/OrcaSlicer), slice, upload, print. The settings are inside, for a Creality Ender-3 V3 KE with a 0.4 mm nozzle; with another printer, pick yours after opening. Print in the order of the numbers, and never scale a part. Grams and times are the slicer's, supports included.

| Spool | Grams | Beds |
| --- | --- | --- |
| black PETG | 29 | 3 |
| black PLA+ | 62 | 3 |
| black TPU 95A | 23 | 1 |
| orange PLA+ | 88 | 1 |
| red PETG | 49 | 1 |
| white PLA+ | 162 | 4 |
| white Rapid PETG | 74 | 2 |
| **All** | **487** | **15, 29h 40m** |

## 1 hand test

One stub, one latch and a spare, one socket, one slot of the rack. Screw the latch into the stub and push the socket on: it must click, not rattle, and not come off when you pull. Then slide the slot into the socket's groove: now it must come off with two fingers. Write down what you felt before you print anything else.

| File | Parts | Preset | Plastic | Time |
| --- | --- | --- | --- | --- |
| [black-petg/01-hand-test.3mf](black-petg/01-hand-test.3mf) | test_plate, test_stub, test_shoe, 2 x latch | Olivaw Fit 0.20mm | black PETG, 16 g | 1h 11m |

## 2 other gaps

Only when the socket of bed 1 is too tight or rattles: one dot is 0.10 mm, two dots 0.22 mm, bed 1 is 0.15 mm. Write the good number into [stub] gap_mm of params.toml, run cad.sh and print.sh.

| File | Parts | Preset | Plastic | Time |
| --- | --- | --- | --- | --- |
| [black-petg/02-other-gaps.3mf](black-petg/02-other-gaps.3mf) | test_shoe_loose (optional), test_shoe_tight (optional) | Olivaw Fit 0.20mm | black PETG, 11 g | 0h 47m |

## 3 wrist

WAITS for bed 1. The parts that replace the standard gripper. Keep the old ones: with them the arm is an unchanged SO-100 again.

| File | Parts | Preset | Plastic | Time |
| --- | --- | --- | --- | --- |
| [black-petg/03-wrist.3mf](black-petg/03-wrist.3mf) | 4 x latch | Olivaw Fit 0.20mm | black PETG, 2 g | 0h 14m |
| [white-rapid-petg/04-wrist.3mf](white-rapid-petg/04-wrist.3mf) | wrist_body, wrist_door, knuckle | Olivaw Fit 0.20mm | white Rapid PETG, 54 g | 3h 55m |

## 4 tools

WAITS for bed 1. Standard fingers first: with them the arm does what it did before. Then only the tools you want.

| File | Parts | Preset | Plastic | Time |
| --- | --- | --- | --- | --- |
| [orange-pla/05-tools.3mf](orange-pla/05-tools.3mf) | tweezer_fixed, 2 x fingers_half, 2 x grab_half, 2 x rail_shoe, 2 x rail_shoe_card, tweezer_moving | Olivaw Fit 0.20mm | orange PLA+, 88 g | 5h 58m |

## 5 soft tips

WAITS for bed 1. TPU: dry the spool first, print slowly.

| File | Parts | Preset | Plastic | Time |
| --- | --- | --- | --- | --- |
| [black-tpu-95a/06-soft-tips.3mf](black-tpu-95a/06-soft-tips.3mf) | finray_moving, finray_fixed, vee_fixed, vee_moving | Olivaw Flex 0.20mm TPU | black TPU 95A, 23 g | 2h 45m |

## 6 tough tools

WAITS for bed 1. Blade and hook bend, so they are PETG.

| File | Parts | Preset | Plastic | Time |
| --- | --- | --- | --- | --- |
| [red-petg/07-tough-tools.3mf](red-petg/07-tough-tools.3mf) | spatula_fixed, hook_fixed, spatula_moving, hook_moving | Olivaw Fit 0.20mm | red PETG, 49 g | 3h 47m |

## 7 rack

WAITS for bed 1. One plate and one foot for each tool in the rack, two keys between neighbours.

| File | Parts | Preset | Plastic | Time |
| --- | --- | --- | --- | --- |
| [black-pla/08-rack-1.3mf](black-pla/08-rack-1.3mf) | 2 x rack_foot | Olivaw Fast 0.28mm | black PLA+, 30 g | 0h 51m |
| [black-pla/09-rack-2.3mf](black-pla/09-rack-2.3mf) | 2 x rack_foot | Olivaw Fast 0.28mm | black PLA+, 30 g | 0h 51m |
| [black-pla/10-rack.3mf](black-pla/10-rack.3mf) | 6 x rack_key | Olivaw Fit 0.20mm | black PLA+, 2 g | 0h 10m |
| [white-pla/11-rack-1.3mf](white-pla/11-rack-1.3mf) | 2 x rack_plate | Olivaw Strong 0.20mm | white PLA+, 60 g | 2h 43m |
| [white-pla/12-rack-2.3mf](white-pla/12-rack-2.3mf) | 2 x rack_plate | Olivaw Strong 0.20mm | white PLA+, 60 g | 2h 43m |

## 8 cards

WAITS for bed 1. The printer stops once for black. One card for each tool.

| File | Parts | Preset | Plastic | Time |
| --- | --- | --- | --- | --- |
| [white-pla/13-cards-pause-for-black-pla.3mf](white-pla/13-cards-pause-for-black-pla.3mf) | card_1_hook, card_2_spatula, card_3_tweezer, card_4_fingers, card_5_grab, card_6_vee, card_7_finray **The printer pauses at 1.0 mm: change to black PLA+, then resume.** | Olivaw Fine 0.12mm | white PLA+, 2 g | 0h 08m |

## 9 extras

WAITS for bed 1. The door with a mast for the wrist camera, and the grip that makes a hand tool of the wrist.

| File | Parts | Preset | Plastic | Time |
| --- | --- | --- | --- | --- |
| [white-pla/14-extras.3mf](white-pla/14-extras.3mf) | hand_grip (optional) | Olivaw Show 0.20mm | white PLA+, 40 g | 1h 53m |
| [white-rapid-petg/15-extras.3mf](white-rapid-petg/15-extras.3mf) | wrist_door_camera (optional), hand_trigger (optional) | Olivaw Fit 0.20mm | white Rapid PETG, 20 g | 1h 44m |

## Notes

- `test_stub`: the arm's stub on a handle. Clean the support off the slanted faces.
- `latch`: one and a spare; lies on its SIDE, so that the layers run along the thin leaf: it bends at every change and would snap between layers if it stood up. Never turn it in the slicer.
- `test_shoe`: a bare socket, like the one in every tool.
- `test_plate`: one slot of the rack.
- `test_shoe_tight`: one dot: 0.10 mm.
- `test_shoe_loose`: two dots: 0.22 mm.
- `wrist_body`: supports under the stub and the hub; clean the slanted faces of the stub well.
- `latch`: two and two spares; lies on its SIDE, so that the layers run along the thin leaf: it bends at every change and would snap between layers if it stood up. Never turn it in the slicer.
- `rail_shoe_card`: with a frame for the card: the fixed half of the soft tools.
- `rail_shoe`: the moving half of the soft tools.
- `grab_half`: the sloped floor needs no support.
- `rack_plate`: lies on its flat face, no supports.
- `wrist_door_camera`: takes the place of the door; for a 32 x 32 mm camera board.
- `hand_trigger`: bolts to the knuckle with the same screws.

Made by `olivaw_print/make.py` from [print.toml](print.toml): edit that, then run `./print.sh`. To have the presets in your own OrcaSlicer: close it, then `python3 olivaw_print/orca.py install` (Python 3.11 or newer).
