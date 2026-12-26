# Check report

Written by `check.py`. Do not edit. Everything here is calculated from the drawings; nothing was printed or measured.

| Check | Result | Numbers |
| --- | --- | --- |
| servo fits | ok | no overlap; 0.15 mm free per side from sts3215_fit.toml; body and door 0.00 mm3 |
| drawn servo fits | ok | the kit's STS3215 with ridges, horn screw and rear shaft: at most 0.00 mm3 in any part; the middle of its case stands -0.10 mm beside the roll axis |
| jaw turns free | ok | from -24 to 76 degrees, both doors |
| empty stop | ok | one degree past -24 the knuckle meets the door (3.1 mm3) |
| motor slides in | ok | from the camera's side, with its horns on |
| knuckle clears the case | ok | 0.7 mm |
| stub, latch and shoe | ok | no overlap when home |
| six contacts | ok | independent (rank 6); 18 N of grip at the tips presses on both V pairs: outer 24 + 24 N, inner 36 + 36 N, latch at most 8.7 N without friction |
| play at the tips | ok | calculated for the drawn sizes, latch home: x +0.11 / -0.03, y 0.06, along the axis 0.02 mm, twist 0.31 degrees |
| latch bends | ok | 2.6 mm at a change, strain 1.4 %, 2.2 N; pushing a shoe on takes 2.9 N per stub |
| latch lies on its side | ok | on the bed the layers run along the leaf, which bends; standing up, each bend would pull layers apart |
| latch holds | ok | bites 1.4 mm, holds 20 N per stub before the leaf is at its limit; slope 10 degrees is under the usual friction angle |
| plate holds the latch open | ok | 0.28 mm left between nose and ring with the shoe at the worst side of the slot |
| arm at the rack | ok | wrist clear of plate and foot when a tool is parked |
| way back | ok | stubs are out of the plate 40 mm further back |
| click | ok | the arm pushes home 16.5 mm up: the noses are free of the plate from 15 mm on, and up to 17 mm the plate still stops a ring that is pushed along |
| tool hook | ok | halves meet at -2 degrees, 1.5 mm apart when parked; clears the rack by 20 mm after 48 mm up; 20 g; 5 N at the tip gives 3.1 MPa across the layers |
| tool spatula | ok | halves meet at -4.5 degrees, 5.5 mm apart when parked; clears the rack by 16 mm after 48 mm up; 25 g; 3 N at the tip gives 8.3 MPa across the layers |
| tool tweezer | ok | halves meet at -7 degrees, 10.7 mm apart when parked; clears the rack by 20 mm after 48 mm up; 17 g; 6 N at the tip gives 4.8 MPa across the layers |
| tool fingers | ok | halves meet at -9.5 degrees, 9.7 mm apart when parked; clears the rack by 20 mm after 48 mm up; 24 g; 17 N at the tip gives 7.0 MPa across the layers |
| tool grab | ok | halves meet at -12 degrees, 13.6 mm apart when parked; clears the rack by 15 mm after 48 mm up; 21 g; 9 N at the tip gives 1.7 MPa across the layers |
| tool vee | ok | halves meet at -14.5 degrees, 11.0 mm apart when parked; clears the rack by 20 mm after 48 mm up; 29 g; 16 N at the tip gives 2.3 MPa across the layers |
| tool finray | ok | halves meet at -18.5 degrees, 11.0 mm apart when parked; clears the rack by 20 mm after 48 mm up; 27 g; 12 N at the tip gives 2.1 MPa across the layers |
| grab holds | ok | 27 ml, filled to the brim with both halves closed |
| stub | ok | 9.6 MPa along the layers at 3 mm from the shoulder, at the torque limit of the strongest tool |
| rack | ok | gives way 0.35 mm under 8 N |
| funnel | ok | 30 MPa along the layers in the 2.2 mm posts when the arm comes down on one with 30 N, about what the simulator shows when a tool is caught |
| screws fit their holes | ok | 22 screws and inserts; heads and threads free of plastic (0.00 mm3), inserts melt away 23 mm3 each |
| tools tell themselves apart | ok | 8 angles from no tool to hook, at least 0.6 degrees between the expected bands |
| mass | ok | arm side 49 g, with fingers 73 g against 58 g of the standard gripper; heaviest tool (vee) +20 g in all |
