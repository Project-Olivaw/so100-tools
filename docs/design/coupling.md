# Which coupling, and why

The question: how does a tool sit on the arm so that the arm can change it alone, with six motors, printed parts and little weight at the wrist?

## What the wrist can carry

Calculated in [`sim/payload.py`](../../sim/payload.py) from the arm's official masses, not measured. Stretched out level, the arm's own weight takes 0.95 of the 0.98 Nm that the shoulder servo may hold for long.

| Tool pointing down, reach from the pan axis | 16 cm | 20 cm | 24 cm | 28 cm | 32 cm |
| --- | --- | --- | --- | --- | --- |
| payload with the standard gripper | 559 g | 403 g | 254 g | 141 g | 57 g |
| with 50 g more at the wrist | 508 g | 355 g | 206 g | 92 g | 8 g |
| with 100 g more at the wrist | 457 g | 307 g | 157 g | 43 g | 0 g |

At 24 cm every 100 g at the wrist costs almost 100 g of payload, about 40 % of it. So the limit we set: coupling and heaviest tool together at most 40 g more than the standard gripper. Length costs as well: 60 mm more length at the same grams means 60 mm less reach.

## Five ways

| | A. Twist lock behind the gripper | B. Handles for the standard jaws | C. Two stubs with a rack that opens the latch | D. Slide with a spring detent | E. Magnets |
| --- | --- | --- | --- | --- | --- |
| Principle | bayonet, closed by the wrist roll | the jaws hold a block that every tool has | each jaw ends in a tapered stub, each tool half is a socket | dovetail, held by a sprung ball | magnet holds, a cam or coil lets go |
| Grams on the arm | +99 (published by chaseab) | 0 | -9 against the parts it replaces (calculated) | about +25 (estimate) | about +30 with magnets (estimate) |
| Tool in all | +31 for its coupler | the block: about 15 | sockets are the tool's own root: a finger pair is 24 g | about +15 | about +15 |
| Length added | a full plate pair behind the gripper | about 57 mm: the tool starts where the jaws end | 0: the standard fingers end where they always ended | about 15 mm | about 12 mm |
| Does motor 6 drive the tool? | yes, through a rotor | no, it is busy holding | yes, directly: it turns one half of the tool | no | no |
| Play, by geometry | three V seats: small | rubber and friction: large | six contacts, closed by the grip force: 0.03 to 0.11 mm at the tips | the gap of the slide: 0.2 mm and more | small, until it slips |
| Can the arm change alone? | yes, proven by its maker | yes | yes, in simulation only (below) | the detent must be pulled open by the weakest direction of the arm: 10 N and more | needs a peel motion or a coil |
| Moves | in, twist 45 degrees, out | open, close | down, back; in, up a little, push, up | in, pull hard | in, tilt |
| Power fails | stays on | falls off | stays on, only the grip on the object gets weak | stays on | stays on |
| To buy | dowels, balls, springs | nothing | nothing (M3 and M2 screws, M3 inserts) | balls, springs | magnets |

A is the proven one, and for SO-101 owners who want a whole second gripper on the wrist it is the better choice. It lost here because of its weight: with our payload table its 130 g cost half of what the arm can lift at 24 cm. B is a good trick for a spoon with a thick handle and costs nothing, so keep it in mind; but it takes motor 6 away and drops the tool when the power goes. D and E need a force that this arm does not have where it is soft, or parts we would have to buy.

**Chosen: C.** Numbers in the table for C come from [`hardware/cad/CHECK_REPORT.md`](../../hardware/cad/CHECK_REPORT.md); nothing was measured yet.

## How it works

1. **Two stubs.** The wrist body and the knuckle replace the two printed parts of the standard gripper on the same horns. Each ends in a tapered eight-sided stub, 29 mm long. Going back to the unchanged SO-100 means putting the two old parts back.
2. **A shoe touches the stub in six places only**: two 45 degree corners outside near the shoulder, two inside near the end, and two pads on the shoulder. Six is the number that fixes a body without rocking. The force of a grip presses exactly these six.
3. **A leaf latch** sits in a pocket of the stub. Its nose hooks under the shoe's ring and pulls with a 10 degree slope: it takes up tolerance, and a load cannot open it because the slope is under the friction angle.
4. **The rack is the key.** Each shoe has a groove. The rack is a flat plate with U slots; its edge slides into the groove, exactly where the nose is, and pushes the nose in. So the latch is open when, and only when, the plate holds the shoe. The arm cannot drop a tool on the way.
5. **The change is a handful of straight moves**, the tool level all the way. Leaving: down into the slots until the floor is felt, straight back. Taking: straight in until the shoulders are felt, down until the tool stands on the slot's floor, 16.5 mm up, push home, straight up. At that height the plate has let go of the noses but still stands behind the rings, so the push closes the latches: click. The arm's worst direction, up and down, is where the slot is long and where the floor can be felt ([`sim/seat.py`](../../sim/seat.py)).

## Can the arm do it alone? In the simulator

**Simulated, not tried.** [`sim/swap.py`](../../sim/swap.py) lets the real software drive MuJoCo's SO-100 through LeRobot's two calls. Every trial has its own friction, servo stiffness and friction, latch force, printing gap and encoder zeros, and every station stands beside the place where it was taught. The arm is not told.

| Errors of the rack | 1 sigma: outwards, sideways, up and down | Changes that went well | What went wrong | Median time | Highest torque (stall is 2.94) |
| --- | --- | --- | --- | --- | --- |
| screwed down and taught | 0.8 / 0.8 / 0.8 mm | **44 of 45** | 1 x stuck while lifting the new tool | 46 s | 2.42 Nm |
| as others measured on a real SO-101 | 1.8 / 1.3 / 4.1 mm | **88 of 90** | 1 x no click; 1 x stubs did not enter the sockets | 56 s | 2.42 Nm |

The second line is the hard reading of those published numbers: the arm sees none of the error in its encoders, and nothing is cut off, so a rack 10 mm too high or too low is among them. The seeds of both lines (800 and up) were not used while the motion was improved. Every trial is in [`swap-published.json`](swap-published.json) and [`swap-taught.json`](swap-taught.json).

In all three failures the program stopped by itself and said at which move. In 6 of the 135 changes a servo worked at more than 80 % of its stall torque without a pause, for 2.7 s at most: those were trials with servos that are stiffer than the nominal one. Whether a real servo accepts that depends on its own protection `[measure]`.

What the simulator taught us, and what is in the design because of it:

- **The rim of a socket got caught between funnel and plate.** The funnel is now cut into a thin, flat upper part of the plate, and the tool comes down one millimetre nearer to the arm than it will sit.
- **The latches missed the ring** when the arm sagged while it lifted. Now it stops 16.5 mm up, where the noses are free and the plate still holds the tool, and pushes once more: click.
- **"Go lower" is not "push down".** The same correction in joint angles pushed 10 N outwards and 4 N down, and stood on the shoulder servo at its stall torque for seconds. The arm now pushes with a force along its line, and no joint is sent more than 5 degrees ahead.
- **Height tells nothing**, because the rack may stand 10 mm beside it. So the arm feels the slot's floor, jiggles to see whether the tool is really down, and tries again beside it when the jaw still holds the old tool.

What it cannot show: plastic that bends or was printed badly, a cable that pulls, the backlash of worn servos, a servo that protects itself and lets go, a rack that slides on the table. That is why the first thing to print is a coupling for the hand.

## The price

- The standard fingers are now a tool too: two more joints in the way of the force, 14 g more than the bolted ones.
- Motor 6 must stand at its docking angle for a change, so an object cannot be held during it.
- The latch leaves bend at every change (1.4 % strain, calculated). They are 0.4 g each and held by one screw: spare parts, not repairs.
- Calculated is not proven. The first bed is one stub, one shoe and one slot, to try in the hand.
