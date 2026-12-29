# Ask Blue movement library

Use [The Little Box v2](../references/The-Little-Box-v2.mp4) as the quality example for every new video. Check the first look, invitation, point, staggered jumps, two-frame contact, shared laugh and last glint against its [frame timing](../references/box-v2-timing.json). That film blends the actions. Playing a list of standalone shots creates cuts. Match poses, gaze, foot plants and supports across cuts or blend the rig tracks for continuous action.

## Direct every scene

- Face the direction of travel. Use the backward walk and short side step only when the script specifies them.
- Make a visible change within every 30 frames, including quiet holds.
- Give every other character a reaction 3–6 frames after the cue.
- Keep ambience running throughout unless the script requests silence.
- Stage important hands and faces clear of props.
- Use BIG at most twice per video. Count accents across separately rendered sections.

## Use a move

Run `python scripts/render.py --list-moves` from the skill directory. A shot can select any file below by name. Check the plan with `python scripts/render.py PLAN.json --check`. Use the [directing guide](../references/directing.md) for new choreography, settings and original tracks. Keep authoring actions beyond this library when the story needs them. The [26 preset shots](../references/actions.md) use the separate `action` field.

```json
{"shots":[
  {"move":"walk_left","actor":"Blue","origin":[2,0,0]},
  {"move":"realize","strength":"small","end_face":"curious"},
  {"move":"excited_bounce","loops":4,"strength":"medium"}
]}
```

The renderer reads the JSON file for the named move and calls the existing rig. Keep each card with its skill. Travel accepts Blue or Red. The staged performances use Red, with Blue joining the high five. The example above cuts from Blue to Red. Use `first_frame` and `last_frame` for the default cast's head, hip, hand and shoe coordinates and torso forward axis. These samples use world XYZ at frames 0 and length minus one. For a changed origin, sample the resolved shot again.

### Repeats

- Extend the duration of travelling cycles with `frames` in multiples of `cycle_frames`. Keep the origin fixed in one continuous shot. Each stride advances by `stride_displacement`. The default start and stop marks line up.
- For `excited_bounce`, use `loops` to repeat only the eight-frame middle. The entrance and exit each take 14 frames. Two cycles are the default.
- For `sleep_back`, the rig has a complete 120-frame breath between zero-based frames 14 and 134. Repeat [14, 134) with the sampler when extending a shot. Its first and last poses also match. Extending a raw performance with extra frames only holds its last pose. The side roll and seated weight shift have different endpoints.
- A loop flag describes repeatable motion. A return to standing alone does not make an action a loop.

### Strength, sound and faces

| strength | Camera | Recorded accent |
|---|---|---|
| small | Fixed | [Soft pop](../scripts/sounds/small.wav) |
| medium | 8% push over 4 frames | [Pop](../scripts/sounds/medium.wav) |
| big | 15% push over 3 frames and 6 frames of light shake | [Hit](../scripts/sounds/big.wav) |

The strength setting is optional on all 12 reactions. The accent lands at zero-based `accent_frame`. Supply a separate score with `--music` for the 12-frame pre-hit break. The name `surprise_big` selects body motion and does not spend a BIG accent by itself. Choose `end_face` per reaction from `happy`, `curious`, `nervous`, `worried`, `annoyed` and `neutral`. The card records the default.

All shots get a soft city bed unless you supply a timed `--audio` mix or request `--silent`. Use ambience suited to the scene in the supplied mix. The [v2 sound folder](../scripts/sounds/box-v2/) includes roof air, box touch, hinge creak, shimmer, four footstep variants, palm clap, final sparkle and ukulele. Place them with [mix.py](../scripts/mix.py) at the actual contacts. For the v2 high five, omit the automatic accent and place one clap at first contact. See the [CC0 credits](../scripts/sounds/CREDITS.md).

## Inventory at 30 fps

### Travel

| Move | Frames | Seconds | Loop | Start | End |
|---|---:|---:|---|---|---|
| [run](moves/run.json) | 44 | 1.47 | Yes | Run right, stride entry | Run right, last frame before next stride |
| [side_step](moves/side_step.json) | 74 | 2.47 | No | Standing front, feet apart | Facing front, two short steps right |
| [start_walk](moves/start_walk.json) | 60 | 2.00 | No | Standing facing right | Walking right, stride in progress |
| [stop_walk](moves/stop_walk.json) | 74 | 2.47 | No | Walking right, stride in progress | Standing balanced, facing right |
| [turn_around](moves/turn_around.json) | 88 | 2.93 | No | Standing front | Standing facing away |
| [turn_left](moves/turn_left.json) | 60 | 2.00 | No | Standing front | Standing left, feet replanted |
| [turn_right](moves/turn_right.json) | 60 | 2.00 | No | Standing front | Standing right, feet replanted |
| [walk_away](moves/walk_away.json) | 96 | 3.20 | Yes | Walk away, back visible, stride entry | Walk away, back visible, last frame before next stride |
| [walk_backward](moves/walk_backward.json) | 120 | 4.00 | Yes | Facing front, stepping backward, stride entry | Facing front, stepping backward, last frame before next stride |
| [walk_forward](moves/walk_forward.json) | 96 | 3.20 | Yes | Walk toward camera, stride entry | Walk toward camera, last frame before next stride |
| [walk_happy](moves/walk_happy.json) | 84 | 2.80 | Yes | Buoyant walk right, stride entry | Buoyant walk right, last frame before next stride |
| [walk_left](moves/walk_left.json) | 96 | 3.20 | Yes | Leftward walk, stride entry | Leftward walk, last frame before next stride |
| [walk_right](moves/walk_right.json) | 96 | 3.20 | Yes | Rightward walk, stride entry | Rightward walk, last frame before next stride |
| [walk_sad](moves/walk_sad.json) | 88 | 2.93 | Yes | Head bowed, walking right, stride entry | Head bowed, walking right, last frame before next stride |
| [walk_tired](moves/walk_tired.json) | 100 | 3.33 | Yes | Slumped walk right, stride entry | Slumped walk right, last frame before next stride |

### Acting

| Move | Frames | Seconds | Loop | Start | End |
|---|---:|---:|---|---|---|
| [bow](moves/bow.json) | 114 | 3.80 | No | Upright, hands beside legs | Upright, feet together |
| [clap](moves/clap.json) | 81 | 2.70 | No | Hands apart | Hands lowered after applause |
| [cry](moves/cry.json) | 110 | 3.67 | No | Standing, hands down | Head bowed slightly, hands near chest after wiping eyes |
| [get_up](moves/get_up.json) | 98 | 3.27 | No | One knee down, front foot planted | Standing balanced |
| [kneel](moves/kneel.json) | 98 | 3.27 | No | Standing balanced | One knee down, front foot planted |
| [laugh](moves/laugh.json) | 92 | 3.07 | No | Standing relaxed | Upright after laughter |
| [lie_down](moves/lie_down.json) | 180 | 6.00 | No | Standing at bed edge | On back, eyes closed, head supported |
| [nod](moves/nod.json) | 66 | 2.20 | No | Standing, head level | Head level after nod |
| [pick_up](moves/pick_up.json) | 112 | 3.73 | No | Standing over ball | Upright, ball held in both hands |
| [point](moves/point.json) | 75 | 2.50 | No | Standing, arm lowered | Right arm extended, index finger pointing |
| [shake_head](moves/shake_head.json) | 69 | 2.30 | No | Facing ahead | Facing ahead after head shake |
| [shrug](moves/shrug.json) | 66 | 2.20 | No | Shoulders relaxed | Shoulders lowered, hands relaxed |
| [sit_down](moves/sit_down.json) | 111 | 3.70 | No | Standing in front of chair | Seated, hands on lap |
| [sit_idle](moves/sit_idle.json) | 106 | 3.53 | No | Seated, hands on lap | Seated after a weight shift |
| [sleep_back](moves/sleep_back.json) | 156 | 5.20 | Yes | On back, hand on belly | On back, hand on belly |
| [sleep_side](moves/sleep_side.json) | 177 | 5.90 | No | Asleep on back | Asleep on side, knees stacked |
| [stand_up](moves/stand_up.json) | 99 | 3.30 | No | Seated, feet under knees | Upright in front of chair |
| [wake_up](moves/wake_up.json) | 159 | 5.30 | No | Asleep on side | Sitting on bed, feet on floor |
| [wave](moves/wave.json) | 87 | 2.90 | No | Standing, arm lowered | Arm lowered after wave |

### Fast reactions

| Move | Frames | Seconds | Loop | Start | End |
|---|---:|---:|---|---|---|
| [angry_snap](moves/angry_snap.json) | 44 | 1.47 | No | Standing still | Upright after pointing · annoyed |
| [double_take](moves/double_take.json) | 62 | 2.07 | No | Calm gaze at object | Looking back at object · curious |
| [excited_bounce](moves/excited_bounce.json) | 44 | 1.47 | Yes | Standing ready | Feet flat after final bounce · happy |
| [high_five](moves/high_five.json) | 46 | 1.53 | No | Two partners apart, arms down | Both closer, hands released · happy |
| [hype_jump](moves/hype_jump.json) | 44 | 1.47 | No | Standing ready | Balanced after jump, fists down · happy |
| [laugh_burst](moves/laugh_burst.json) | 44 | 1.47 | No | Upright, holding in laugh | Standing after forward bend · happy |
| [realize](moves/realize.json) | 44 | 1.47 | No | Standing attentive | Upright, finger lowered · happy |
| [scared_jump](moves/scared_jump.json) | 44 | 1.47 | No | Feet planted | Balanced after low landing · nervous |
| [shock_freeze](moves/shock_freeze.json) | 44 | 1.47 | No | Holding ball in two hands | Hands empty, looking down · worried |
| [surprise_big](moves/surprise_big.json) | 44 | 1.47 | No | Standing attentive | Landed one step back · curious |
| [surprise_small](moves/surprise_small.json) | 44 | 1.47 | No | Standing relaxed | Upright after quick turn · curious |
| [victory](moves/victory.json) | 44 | 1.47 | No | Standing ready | Standing after fist pull · happy |

### Earlier turn, walk and stop sequences

| Move | Frames | Seconds | Loop | Start | End |
|---|---:|---:|---|---|---|
| [left](sequences/left.json) | 150 | 5.00 | No | Standing front | Stopped after walking left |
| [right](sequences/right.json) | 150 | 5.00 | No | Standing front | Stopped after walking right |
