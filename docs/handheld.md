# A hand tool with the same coupling

**Designed only. Not simulated, not printed, and one part of the idea is not solved: see below.**

Collecting demonstrations by hand, without moving an arm, is quicker and works outside the lab. SwapBot, UMI and its copies for this arm do that. Our coupling allows the same: the wrist body holds motor 6 without power, two printed parts make it a hand tool.

| Part | What it does |
| --- | --- |
| `hand_grip` | bolts to the wrist body where the arm's roll horn sits; hollow, for the cable |
| `hand_trigger` | bolts to the knuckle; the finger closes the jaw |
| motor 6, no torque | its encoder records how far the jaw is open, with the same numbers as on the arm |
| the same wrist camera, the same tools | the pictures look the same in the hand and on the arm |

So the jaw, the tool and the camera picture match the arm exactly. The gears stay in the servo; turning it by hand through its gearbox is stiff, so the trigger is long.

**What is missing: where the hand is.** A policy needs the pose of the tool, not only its picture. The others solve it with a fisheye camera and visual SLAM (UMI) or a tracker you have to buy. Papers about such systems report errors of several millimetres and degrees with that. We have built nothing for it, and a wrist camera of this kind has a narrow view that makes it harder.

**Our recommendation, honestly:** begin with an arm. Put this wrist on a follower whose motors are off and lead it by hand: its five encoders give the pose for free, with the arm's own errors. That covers most of what the hand tool is good for. Print the grip when you want to collect data where no arm can stand, and solve the tracking first.
