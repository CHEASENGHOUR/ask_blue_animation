# Directing the available shots

Each action plays once at the original 30 fps. The renderer computes geometry, depth, lighting and edges for each frame. The poses and camera paths are baked. Captions are independent of mouth shapes. Pacing comes from shot choice, not stretching the contact frames.

| Actions in natural sequence | Visible action |
| --- | --- |
| repair, listen, inspect, pip, smile | A gold clockwork bird at Blue’s bench. Close views of the bird and Blue. |
| meet, question, answer | Blue and Red with Pip. A change of attention and a reply. |
| lift, latch | The lift and a glove trying the gate. |
| offer, handoff | Blue extends Pip. Red steadies her, both support her, Blue withdraws. Pair these for a complete transfer. |
| open, pedal, leaving | The gate opens, Red operates the lift and leaves Blue behind. |
| present, invite, red | Red presents Pip on the theatre stage. |
| replay, realize, regret, blue | Pip responds, Red reacts and Blue looks up. |
| launch, glide, landing | Pip departs from Red, crosses the stage and settles on Blue’s palm. |
| empty | Red is left holding out an empty glove. |

Use the two contact sheets in this folder to judge anticipation, overlap and settling. A caption can be omitted to leave a quiet beat. One short caption per shot, at most two lines. Split longer lines across adjacent shots. Do not imply a new on-screen action by describing it in a caption alone.

Example plan

```json
{"shots":[{"action":"offer","caption":"Hold her steady."},{"action":"handoff","caption":"I’ve got her."}]}
```
