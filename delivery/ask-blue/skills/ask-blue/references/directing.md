# Directing original movement

Use 30 frames per second. This complete one-second plan turns Blue toward Pip and raises a hand. All named characters are optional.

```json
{"shots":[{"frames":30,"Blue":{"head":[[0,0,0,0],[19,0.1,0,0.25]],"rightHand":[[0,-0.60,-0.67,2.03],[22,-0.41,-0.71,2.40],[29,-0.44,-0.70,2.33]]},"Pip":{"at":[0.45,-0.6,2.6],"spread":1,"tuck":1,"yaw":-2.9}}]}
```

Each shot resets. Carry the last pose into the next shot for a continuous cut. A value can be a number, an XYZ array or a list of increasing rows [frame, values…]. Use radians. Tracks use cubic interpolation with monotone tangents and flat ends. Set two identical keys to hold. Allow extra time for acceleration and recovery. Position is in world units. X runs right, Y runs away from the default camera, Z runs up. Shoes rest at Z 0.13. Blue stands near X −0.98 and Red near +0.97. Both heads are near Z 3.19 with radius 0.705.

## Shot

- frames is 1–9000. Split long work into shots and reels. pose selects a single starting rig snapshot from 717–886, default 750. Elapsed time never advances the source snapshot. shutter from 0 to 0.5 adds two subframe samples. Start with 0.18 for fast action.
- set selects sky, city, fair, lift or theatre. Use sky with background shapes to build a new set. camera is [eyeX,eyeY,eyeZ,targetX,targetY,targetZ,focal]. Default [0,-6.25,2.65,0,-0.35,2.22,0.85]. light is [x,y,z,radius,strength]. caption is optional, up to 70 characters and 22 characters per second.
- Blue and Red are objects. Use {} to show a still actor. root is an XYZ offset. turn rotates about Z. lean and head are relative XYZ rotations. lids ranges from 1 open to 0 closed. jaw blends from 0 resting to 1 open. Key it to syllables. No phoneme analysis is automatic.
- leftHand and rightHand are absolute palm centers. The default Blue right palm is [-0.60,-0.67,2.03] and Red left palm is [0.61,-0.39,1.35]. leftPole and rightPole set elbow bend directions. leftWrist and rightWrist apply XYZ angles. leftCurl and rightCurl each take five bend values, index through little finger then thumb. Start with 0.2 radians. leftFoot and rightFoot are absolute shoe centers. Move the hips with root and key both feet to avoid sliding. Two-bone IK rejects extreme reaches. Check slight stretching and self-intersection visually.
- Pip needs at, the midpoint under her feet. Animate yaw, pitch, roll, head, look, tail and phase in radians. Phase defaults to 0.44 radians per frame. spread, power, tuck, blink, beak, gap and signal are scalar controls. bob is a vertical offset inside the body. Begin folding wings after toe contact.

## Objects and physics

props is a list of up to 500 shapes. Use shape, at, color as six hex digits and optional background true for softened scenery. orb takes size as XYZ radii, box takes full XYZ dimensions, ring takes [radius,width,depth]. rod and capsule take endpoint to and radius. triangle takes to and third as the two other vertices. Animate each point to rotate or deform custom surfaces. Group shapes by calculating a shared transformation in a plan generator.

For throws, add an arc object with start and end frame numbers and optional gravity (default 9.81). The endpoints come from at. Between them the renderer solves a constant-gravity trajectory. Author impacts, rebounds and collisions explicitly.

Pip and props can have anchors. Each item specifies on (Blue.head, Red.leftHand, Blue.rightFoot and so on), offset in world units and weight from 0 to 1. Anchors apply in order to the origin. Fade weight during approach. Keep weight 1 for planted contact. Release fully before free flight. Example for a perch on Red follows.

```json
{"on":"Red.head","offset":[0,0,0.699],"weight":[[0,0],[78,0],[94,1]]}
```

## Commands

Run from the skill directory with absolute paths for jobs. Use a new output name each time.

```sh
python scripts/render.py PLAN.json --check
python scripts/render.py PLAN.json DRAFT.mp4 --draft
python scripts/mix.py PLAN.json CUES.json SOUND.wav
python scripts/render.py PLAN.json MOVIE.mp4 --audio SOUND.wav
python scripts/review.py MOVIE.mp4 NEW_FOLDER --step 1
```

Omit the mix and audio option for a silent film. Cues are a JSON array like `[{"file":"line.wav","frame":12,"gain":0.85}]`. Use trusted local mono or stereo 16-bit PCM WAV relative to CUES.json. The mixer resamples to 48 kHz and checks duration. The reviewer saves contact sheets and frame differences. Holds and large jumps may be intentional. Check hands, eyes, wing clearance and support visually.
