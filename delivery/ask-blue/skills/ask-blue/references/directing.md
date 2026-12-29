# Directing original movement

For every new video use [The Little Box v2](The-Little-Box-v2.mp4) as the quality example. Start with [movement rules and the complete library](../library/README.md). Use named moves or author new tracks for the scene.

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

For a silent film omit strength, --music and --audio. Cues are a JSON array like `[{"file":"line.wav","frame":12,"gain":0.85}]`. Use trusted local mono or stereo 16-bit PCM WAV relative to CUES.json. The mixer resamples to 48 kHz and checks duration. The reviewer saves contact sheets and frame differences. Holds and large jumps may be intentional. Check hands, eyes, wing clearance and support visually.

## Captured walking

For a five-second turn, walk and settle use `{"frames":150,"Red":{"walk":"left","origin":[2,0,0]}}`. Use right with origin [-2,0,0] for the reverse take. Blue supports the same track. Keep walk and origin separate from manual actor channels. The take starts facing the viewer, then turns through small steps and travels about four units along X. A longer shot holds the resting pose. Use the [capture notes](../scripts/motion/SOURCES.md) and run `python scripts/walk_test.py NEW.mp4` for the paired fixed-camera grid test.

Keep the eyes ahead of the head, chest, pelvis and stepping feet in a turn. Move weight over the support foot, absorb the landing and rise through passing. Keep flat soles fixed and roll through heel and toe. Let the arms oppose the legs with relaxed thumbs leading. The head follows the weight shift by 2–3 frames. Preserve the anticipatory lean, short final step and settle.

## Named locomotion

Use the walk field with the exact movement name, for example `{"frames":96,"Red":{"walk":"walk_left","origin":[2,0,0]}}`. World X increases to screen right. Negative Y moves toward the default camera. Keep the camera fixed when reviewing. The original left and right five-second takes remain available.

Traveling cycles continue in world space. Extend frames to repeat a stride without resetting the origin. A complete stride takes 32 frames for walk_left, walk_right, walk_forward and walk_away, 40 for walk_backward, 28 for walk_happy, 44 for walk_sad, 50 for walk_tired and 22 for run. Keep the rear view on walk_away, which hides the face. The three expressive walks and run travel right.

Use side_step for just two short right steps over 74 frames. turn_left and turn_right take 60 frames each, turn_around takes 88. start_walk accelerates to the right in 60 frames. Follow with stop_walk for 74 frames at the starting origin plus 1.6375 units on X. These are finite transitions. See [motion sources](../scripts/motion/SOURCES.md). Render all 15 moves with `python scripts/move_reel.py NEW.mp4`.

## Staged actions

Use a complete shot such as `{"performance":"sit_down","frames":111}`. Each supplies Red and the required objects. Set camera, light, shutter, caption or set on the shot as needed. The following values are exclusive end frames at 30 fps. Additional frames hold the last pose.

| Action | Prepare | Move | Settle | Hold |
|---|---:|---:|---:|---:|
| sit_down | 33 | 76 | 97 | 111 |
| sit_idle | 16 | 75 | 91 | 106 |
| stand_up | 26 | 68 | 85 | 99 |
| bow | 20 | 62 | 101 | 114 |
| lie_down | 63 | 138 | 164 | 180 |
| sleep_back | 14 | 134 | 145 | 156 |
| sleep_side | 34 | 154 | 165 | 177 |
| wake_up | 36 | 120 | 144 | 159 |
| kneel | 20 | 67 | 82 | 98 |
| get_up | 18 | 67 | 84 | 98 |
| pick_up | 20 | 75 | 96 | 112 |
| wave | 15 | 61 | 76 | 87 |
| point | 14 | 39 | 59 | 75 |
| nod | 11 | 43 | 54 | 66 |
| shake_head | 11 | 47 | 58 | 69 |
| shrug | 11 | 39 | 55 | 66 |
| clap | 14 | 54 | 69 | 81 |
| laugh | 14 | 63 | 79 | 92 |
| cry | 19 | 76 | 94 | 110 |

### Approved pose locks

Keep lie_down, sleep_back, sleep_side, wake_up and bow unchanged. Run python scripts/test_approved_poses.py from the skill directory. It compares all matrices and props sampled at 60 Hz with the owner-approved tracks. Preserve the original hashes unless the owner explicitly approves a replacement.

### Approved fast reactions

Use a performance shot such as `{"performance":"surprise_big","frames":44}`. The 30 fps library includes `surprise_big`, `double_take`, `hype_jump`, `surprise_small`, `shock_freeze`, `scared_jump`, `realize`, `victory`, `excited_bounce`, `laugh_burst`, `angry_snap` and `high_five`. Red leads all twelve. Blue joins the high five. All 12 default performances are approved. Run `python scripts/test_strength.py` to verify half-frame checksums for the complete rigs, expressions and props, including both actors in the high five and four bounce cycles. Never update the locks to accommodate camera or sound changes.

Use 44 frames except for the 62-frame double take, the 46-frame high five and custom bounce repeats. Present a fixed full-body camera alongside a synchronized close-up, first at normal speed and then at half speed with source frame counters. Sample the rig at half frames. Use `"shutter":0` for a sharp diagnostic pass.

| Phase | Frames, counted from 1 | Duration in frames |
|---|---|---|
| Freeze | 01–04 | 4 |
| Eyes first | 05–06 | 2 |
| Prepare | 07–09 | 3 |
| Snap | 10–14 | 5 |
| Hold with small motion | 15–32 | 18 |
| Settle | 33–44 | 12 |

For new reactions, block a new pose first. Keep the freeze within 2–4 frames, widen eyes over 1–2, prepare over 2–3, overshoot in 3–5, keep a live hold for 10–20, and return in 8–12. Lead with the eyes, then the head, chest, arms and finally the hands. Keep arm and neck lengths constant. Lock planted feet. If head deformation is needed, limit it to 8 percent for 2–3 frames. Check the facial surface and silhouette. Only apply light motion blur during the snap.

For `double_take`, keep the calm look on frames 1–10, turn away on 11–18 and leave the full pause on 19–28. Freeze on 29–31 with unequal eyes on 29–30. Snap the head on 32–35 and let the chest start on 34. Hold the shock through frame 50. Settle on 51–62.

Change the face one or two frames ahead of the body. Paint the expression on visible head geometry only. Surprise eyes widen to 170% in two frames, then ease to 140% with a round mouth. Keep the hype fist separate from the head, arch the eyes at the apex and reopen them on landing as the opposite fist comes down. For `high_five`, show hand detail. Step in and keep the hands behind the shoulders on frames 11–13. Hit on 19, hold on 20–21, release on 22 and let the shoulders and heads follow on 24. Run `python scripts/test_fast_reaction.py` from the skill folder to check timing, limb lengths, feet, head clearance, the bounce seam and contact.

#### End faces and repeats

Choose an optional `end_face` for each reaction shot, for example `{"performance":"scared_jump","frames":44,"end_face":"curious"}`. The default for each action is below. The extra option `neutral` works on any reaction. Close the eyes from above in two frames, hold closed for one frame and open over two frames. Keep their width while blinking.

| Default | Reaction |
|---|---|
| `curious` | surprise_big, surprise_small, double_take |
| `worried` | shock_freeze |
| `nervous` | scared_jump |
| `annoyed` | angry_snap |
| `happy` | hype_jump, victory, excited_bounce, laugh_burst, realize, high_five |

Use `{"performance":"excited_bounce","loops":4,"frames":60}` for four cycles. The entrance takes 14 frames, each heel lift takes 8 frames and the exit takes 14 frames. With an explicit positive integer `loops`, omit `frames` to calculate the length automatically. The default is two cycles. Only repeat the middle section.

#### Reaction strength

For example, use `{"performance":"hype_jump","frames":44,"strength":"big"}`. Omit `strength` to keep the authored camera and add no sound. Apply the effect separately from acting. Keep the pose in frame throughout the push and shake. Never add flashes or exposure changes.

| Value | Camera on arrival | One recorded sound |
|---|---|---|
| `small` | Unchanged | Soft pop |
| `medium` | Push in 8% over four frames | Pop |
| `big` | Push in 15% over three frames and shake slightly for six frames | Strong hit |

The camera reaches the requested magnification at the target plane on the accent frame, then eases back after the hold. The sound begins on that same frame. The first frame is numbered 1 in reviews. The raised hands arrive on frame 14 in surprise_big and the fist peaks on 15 in hype_jump. The other markers are in `scripts/strength.py` as zero-based indices.

Use `python scripts/render.py PLAN.json VIDEO.mp4 --music SCORE.wav --audio DIALOGUE.wav`. The renderer supplies quiet city ambience for all shot types unless a timed audio mix replaces it or the script requests silence via `--silent`. Keep the score separate for the 12-frame music break before a Big hit. The score returns after the hit. Dialogue and effects in --audio keep playing. With these controls, use timed 16-bit mono or stereo PCM WAVs. The renderer mixes at 48 kHz, 1,600 samples per frame. Never add a second copy of the automatic accents. Keep the [CC0 recordings and license](../scripts/sounds/CREDITS.md) with the skill.
