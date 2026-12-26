# The tools

Seven tools share one coupling. Each exists because the standard jaws cannot do its job, or do it badly. Masses, forces and stresses are **calculated** from the CAD ([check report](../hardware/cad/CHECK_REPORT.md)); nothing here has gripped anything yet.

| Tool | Its task | Why the standard jaws fail at it | Plastic | Mass | Tip force | Driven by motor 6? |
| --- | --- | --- | --- | --- | --- | --- |
| `fingers` | everything the arm did before | they do not: this is the old shape on the new coupling | PLA+ or PETG | 24 g | 17 N | yes |
| `finray` | a strawberry, a paper cup, a roll of tape | hard flat jaws touch a round thing in two lines: it turns or gets crushed | TPU tips on a PETG or PLA+ root | 27 g | 12 N | yes |
| `vee` | a pen, a screwdriver, a tube, held on the roll axis so that turning the wrist turns the tool in place | in flat jaws a pen swings and is never in the middle; a screwdriver walks away from its screw | TPU teeth on a hard root | 29 g | 16 N | yes |
| `tweezer` | an M3 screw, a jumper wire, a connector in a narrow place | the standard tips are blunt: they cover what they grip and touch its neighbours | PETG or PLA+ | 17 g | 6 N | yes |
| `spatula` | a card, a coin, a biscuit, a flat part lying on the table | nothing sticks out that a jaw could take | PETG | 25 g | 3 N | yes: a thumb holds the thing on the blade |
| `grab` | loose things: beans, screws, gravel, 27 ml at a time | jaws let everything fall through | PETG or PLA+ | 21 g | 9 N | yes: two shells close |
| `hook` | a bag, a handle, a drawer | the load hangs on the grip force and on a servo that gets hot | PETG | 20 g | none needed | the gate only: the load hangs on plastic, not on the motor |

"Tip force" is what motor 6 may give at the limit of that tool (`grip_percent` in [`params.toml`](../hardware/params.toml), written into the servo's `Max_Torque_Limit` when the tool is taken).

## Is it better? Twenty tries say so

The same test for every tool, so that "better" is a number. Tape a cross on the table. Twenty times: put the thing on the cross, a little different each time, let the arm (by teleoperation, or with a policy) take it, lift it 10 cm, hold it 5 seconds, put it into a bowl 20 cm away. Count. Then the same twenty with the `fingers`. Write both numbers down, also when the tool loses.

| Tool | The thing | A try counts when | The tool earns its place with |
| --- | --- | --- | --- |
| `finray` | a paper cup, half full of dry rice | in the bowl, cup without a dent | 18 of 20, and at least 5 more than the fingers |
| `vee` | a pen, standing in a cup | taken, then a 5 cm line drawn on paper without the pen turning in the jaws | 16 of 20, and at least 5 more |
| `tweezer` | an M3 x 8 screw lying on its side | in the bowl | 15 of 20, and at least 5 more |
| `spatula` | a bank card flat on the table | in the bowl | 15 of 20; the fingers should get close to none |
| `grab` | a spoonful of dry beans, loose | at least 10 beans in the bowl | 18 of 20 |
| `hook` | a bag of 200 g on its handle, 30 seconds instead of 5 | bag in place, motor 6 not warmer than before | 18 of 20 |

## Rules

- **Printed plastic is not food safe.** Layers keep bacteria, and nobody has checked these spools for contact with food. The strawberry, the biscuit and the beans are test pieces: do not eat them afterwards.
- **No knife and no soldering iron.** A learned policy does unexpected things. Nothing sharp and nothing hot goes on an arm that a policy drives.
- The bag of the hook: at most 200 g with the arm at 24 cm reach. The payload table in [`design/coupling.md`](design/coupling.md) is the limit, not the hook.
- Stay out of the way during a change: fingers fit between a tool and the rack.

## A tool of your own

A tool is a socket ([`coupling.shoe()`](../hardware/cad/coupling.py)) with something on it. Copy the function of the tool that is nearest in [`tools.py`](../hardware/cad/tools.py) or [`tools2.py`](../hardware/cad/tools2.py), give it a free `code` and an own `meet_deg` in `params.toml`: at least 2.5 degrees from its neighbours, always below 0, or its halves collide in the rack. Then `hardware/cad/cad.sh`: the check says whether it is free, light and strong enough.
