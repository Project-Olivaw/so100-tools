# The spec: what this is and what was decided

Working title **M.A.N.I.T.A.S.**, *Modular Arm, Nimble Interchangeable Tools, Automatic Swap*. In Spanish, a person who is *manitas* is good with their hands, and the word itself means little hands. The owner chose it as the working title on 26 December 2026; **it is still debated**. It lives in one place, `[project]` in [`hardware/params.toml`](../hardware/params.toml); `scripts/rename.py` writes it everywhere. The repository is called `so100-tools`, so its address survives a change.

| Proposal | Words | Why |
| --- | --- | --- |
| **M.A.N.I.T.A.S.** | Modular Arm, Nimble Interchangeable Tools, Automatic Swap | Spanish for a handy person, and for little hands |
| **P.I.N.Z.O.N.** | Printed Interchangeable Nippers, Zero Other motors Needed | a *pinzón* is a finch, and Darwin's finches are one bird with a beak for every food |
| **T.U.C.A.N.** | Tools Under Computer control, Arm Needs no help | a bird that is mostly beak; the same word in Spanish and English |

One web search for each on 25 December 2026 found no robot tool of that name. That is no trademark check.

## What it is

Tools for the SO-100, a small robot arm made of printed parts and six bus servos, that the arm changes by itself. Two parts replace the standard gripper. Everything is printed; to buy are only M3 and M2 screws and M3 heat-set inserts.

## State

**Designed, calculated and simulated. Nothing is printed, nothing has been on an arm.** The first print bed is a hand test of one coupling: one stub, one latch with a spare, one socket, one slot of the rack. **Everything else waits for its result.** Do not print the wrist, the tools or the rack before it.

## Decisions

| | Decision | Why |
| --- | --- | --- |
| Coupling | Two tapered stubs, a leaf latch in each, opened by the plate of the rack and by nothing else | Lightest of five ways, no length added, motor 6 drives the tool directly, the tool stays on without power: [`design/coupling.md`](design/coupling.md) |
| Mass | Coupling and heaviest tool at most 40 g over the standard gripper | [Payload table](design/coupling.md): at 24 cm every 100 g at the wrist costs almost 100 g of payload |
| Angles | Motor 6 counts from the docking angle. Every tool closes at a negative angle of its own | Halves never collide in the rack, and the angle tells which tool is on |
| Latch | Printed lying on its side, 1 mm leaf, spare parts | The layers must run along the leaf, because it bends at every change. Standing up it would snap between two layers |
| Stub and wrist | Printed lying on their side | The same reason: a grip bends the stub |
| Rack | Tool level, camera on top, 200 mm from the pan axis, 110 mm up | The arm's largest error is up and down, and there the taper and the slot forgive most: [`design/seat.json`](design/seat.json) |
| Change | Leaving a tool: down, back. Taking one: in, up a little, push home, up. All straight, tool level | No wrist turn, no torque from motor 6, easy to check at every step |
| Pushing | A force along the line, spread over three joints by the arm's geometry, 5 to 10 N; no joint more than 5 degrees ahead | "Lower" as a place pushed 10 N outwards and 4 N down (calculated): it wedged tools in the funnel, and leaned on the shoulder servo at its stall torque for seconds |
| Finding the rack | By touch: the arm feels the slot's floor and the stubs' shoulders and counts from there | A real SO-100 stands some millimetres beside its numbers, most of all in height |
| Where the plate is thin | 2.2 mm in the funnel, 4.2 mm below | In the simulator the rim of a socket got caught between funnel and a thick plate |
| Servo | Slides in by hand, held by faces, the door and screws; the free space comes from the arms project's gauge, `sts3215_fit.toml` | So that servos can move between arms |
| Way back | The standard gripper's two parts fit on the same horns again | Nobody has to bet the arm on this |
| Software | LeRobot's two calls and nothing else; dry run unless `--really`; a real arm only after `teach` | A wrong sign on a real arm breaks something |

## Rules

- Numbers only in `hardware/params.toml`; tags `[design]`, `[measure]`, `[official]`, `[owned]`. The servo's fit only in `hardware/cad/olivaw_parts/sts3215_fit.toml`.
- Designed, calculated, simulated, printed and measured are five different words.
- Not food safe. No knife, no soldering iron: [`tools.md`](tools.md).
- No material from SwapBot: its licence is non-commercial, ours is not.
- The torques of the arm come from the masses in the official model, not from a scale.

## Frames

In the head of [`params.toml`](../hardware/params.toml): W is the wrist, S is a socket. The simulator's frames are in [`sim/arm.py`](../sim/arm.py).
