# Ask Blue v2 · portable Style C studio

Direct original vertical animation with Blue, Red and Pip. A coding agent turns your script into 3D tracks, props, camera moves and sound cues. The local renderer produces 1080 × 1920 MP4s at 30 fps without a hosted model or Blender. The 26 earlier actions remain optional presets.

If you cloned the full repository, first run `cd delivery/ask-blue`. If you unpacked the standalone ZIP, open its ask-blue folder.

[Directing guide](skills/ask-blue/references/directing.md) · [New scene](examples/catch.py) · [Handoff sheet](skills/ask-blue/references/exchange.jpg) · [Landing sheet](skills/ask-blue/references/catch.jpg) · [Action guide](skills/ask-blue/references/actions.md)

## Quick start

Use Linux x86-64 or WSL2 with Python 3.11–3.13. Tested on Linux with Python 3.13. In a Debian or Ubuntu environment install g++, FFmpeg with libx264, Python venv and Lato fonts. From this folder run

```sh
sudo apt-get install g++ ffmpeg python3-venv fonts-lato
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r skills/ask-blue/requirements.txt
d=skills/ask-blue/scripts
python "$d/test_director.py"
python examples/catch.py
python "$d/render.py" examples/catch.json --check
python "$d/mix.py" examples/catch.json jobs/effects/cues.json jobs/sound.wav
python "$d/render.py" examples/catch.json jobs/first.mp4 --audio jobs/sound.wav --jobs 4
python "$d/review.py" jobs/first.mp4 jobs/review --step 1
```

The Little Sun runs four seconds. Blue throws a turquoise ball. Red catches it. Pip flies from one head to the other. The generator writes examples/catch.json and synthetic sound effects under jobs/effects. Use a separate plan for your own film. Two earlier preset examples are in examples/demo.json and examples/landing.json. Choose a new output name on each run. Use `--jobs 1` on limited machines or `--jobs 4` for more CPU parallelism. Use `--draft` for 540 × 960 output. For a different installed font, set ASK_BLUE_FONT to its absolute TTF path.

## Call the skill

- **Claude Code** — from this checkout start `claude --plugin-dir .` and invoke `/ask-blue:ask-blue`. See [Claude Code skills](https://code.claude.com/docs/en/skills).
- **OpenCode** — open the checkout as a project. Ask “Load the ask-blue skill and render examples/catch.json to jobs/test.mp4.” The [project skill](https://opencode.ai/docs/skills/) points at the same instructions.
- **Codex and other file-based agents** — open this directory and ask the agent to follow `skills/ask-blue/SKILL.md`. For a standalone installation copy that entire directory, including scripts, scene and references, into the host’s skills directory. Avoid replacing a full studio skill with the same name.
- **DeepSeek or Grok in a bot** — configure the local bot executor using the steps below. A chat interface without file and command tools can generate the shot JSON, which you render locally.

Try “Use Ask Blue. Pip circles a red paper kite. Blue reaches up to steady it while Red takes a step back. Author new motion and render to jobs/kite.mp4.”

## Bot integration

Run `python skills/ask-blue/scripts/bot.py --schema` to get the function definition. Register it in the provider’s tool format, supply the [directing guide](skills/ask-blue/references/directing.md) as context, and route only approved render calls to the local adapter. For example, test the executor from the portable folder with

```sh
python skills/ask-blue/scripts/bot.py < examples/catch.json
```

The adapter reads the arguments object on stdin and returns a JSON path under jobs/. The host handles authentication, tool approval, rate limits, file delivery and cleanup. Keep API keys outside the repo. Pass JSON as stdin, never as a shell command. Use trusted local workers with bounded CPU, storage and concurrency. This is a local tool, not a public server. See [DeepSeek function calls](https://api-docs.deepseek.com/news/news0725/) and [Grok function calls](https://docs.grok.com/developers/tools/function-calling).

## What travels with the skill

A new shot starts from a single rig pose. The agent authors 3D motion with cubic tracks, inverse kinematics, finger and jaw controls, animated lighting, wing articulation, contact anchors and gravity. Build new environments from shapes and triangle surfaces. Use WAV recordings for dialogue. The audio mixer handles timing and levels. Add jaw keys manually or generate them from timings with your agent.

This is an authoring toolkit. The CLI accepts JSON, so plain-language direction requires an agent or human author. It ships with three characters. New skeletons, cloth simulation, automatic collision resolution, automatic speech and phoneme recognition need additional tools or development. Inspect poses for intersections, weight, finger placement and framing. Bot calls are limited to 8 shots, 48 props per shot, 64 KiB and 900 frames. Render longer work locally.

The portable package includes character and motion data and two contact sheets. Share only where you have permission to distribute those assets. Motion data was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. [CMU Graphics Lab](https://mocap.cs.cmu.edu/). No redistribution license for the studio’s own work is selected here.

## Sharing with Git

The standalone archive can be initialized as its own repository. When working in an existing clone, keep its current Git root. The release .gitignore lists 32 package files explicitly. Review changes before committing. Meshes, motion data and reference sheets are visible to every reader of the repository. Keep local scripts, WAVs, credentials and exports under jobs/ and out of Git.
