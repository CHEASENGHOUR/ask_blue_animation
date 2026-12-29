# Ask Blue · portable Style C

Turn short scripts into captioned 1080 × 1920 MP4s at 30 fps with Blue, Red and Pip. The native CPU renderer ships with 26 actions from the studio’s approved performance. No API key, Blender installation or hosted model is needed for local rendering.

[Handoff sheet](skills/ask-blue/references/exchange.jpg) · [Landing sheet](skills/ask-blue/references/catch.jpg) · [Action guide](skills/ask-blue/references/actions.md)

## Quick start

Use Linux x86-64 or WSL2 with Python 3.11–3.13. Tested on Linux with Python 3.13. In a Debian or Ubuntu environment install g++, FFmpeg with libx264, Python venv and Lato fonts. From the checkout root run

```sh
sudo apt-get install g++ ffmpeg python3-venv fonts-lato
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r skills/ask-blue/requirements.txt
python skills/ask-blue/scripts/render.py --list
python skills/ask-blue/scripts/render.py examples/demo.json --check
python skills/ask-blue/scripts/render.py examples/demo.json jobs/first.mp4
```

The demo is a 170-frame handoff. Another short example is in `examples/landing.json`. Choose a new output name on each run. Use `--jobs 1` on limited machines or `--jobs 4` for more CPU parallelism. Use `--draft` for 540 × 960 output. For a different installed font, set ASK_BLUE_FONT to its absolute TTF path.

## Call the skill

- **Claude Code** — from this checkout start `claude --plugin-dir .` and invoke `/ask-blue:ask-blue`. See [Claude Code skills](https://code.claude.com/docs/en/skills).
- **OpenCode** — open the checkout as a project. Ask “Load the ask-blue skill and render examples/demo.json to jobs/demo.mp4.” The [project skill](https://opencode.ai/docs/skills/) points at the same instructions.
- **Codex and other file-based agents** — open this directory and ask the agent to follow `skills/ask-blue/SKILL.md`. For a standalone installation copy that entire directory, including scripts, scene and references, into the host’s skills directory. Avoid replacing a full studio skill with the same name.
- **DeepSeek or Grok in a bot** — configure the local bot executor using the steps below. A chat interface without file and command tools can generate the shot JSON, which you render locally.

Try “Use Ask Blue. Blue says ‘Hold her steady.’ Red says ‘I’ve got her.’ Show the offer and handoff. Render to jobs/transfer.mp4.”

## Bot integration

Run `python skills/ask-blue/scripts/bot.py --schema` to get the function definition. Register it in the provider’s tool format, supply the [action guide](skills/ask-blue/references/actions.md) as context, and route only approved render calls to the local adapter. For example, test the executor from the repository root with

```sh
python skills/ask-blue/scripts/bot.py < examples/landing.json
```

The adapter reads the arguments object on stdin and returns a JSON path under jobs/. The host handles authentication, tool approval, rate limits, file delivery and cleanup. Keep API keys outside the repo. Pass JSON as stdin, never as a shell command. Use trusted local workers with bounded CPU, storage and concurrency. This is a local tool, not a public server. See [DeepSeek function calls](https://api-docs.deepseek.com/news/news0725/) and [Grok function calls](https://docs.grok.com/developers/tools/function-calling).

## What travels with the skill

The renderer uses baked 3D meshes, joint motion, camera data, wing motion and cel shading. Each shot has fixed acting and duration. The agent chooses actions and writes new captions. It cannot invent new sets, character models or joint animation from prose. The full Blender authoring studio stays private. Speech generation and new lip sync are not included. The default output is silent. Add an existing PCM WAV with `--audio jobs/voice.wav` matching the planned duration within one frame.

The portable package includes character and motion data and two contact sheets. Share only where you have permission to distribute those assets. Motion data was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. [CMU Graphics Lab](https://mocap.cs.cmu.edu/). No redistribution license for the studio’s own work is selected here.

## Sharing with Git

Use this directory as the Git root. Its .gitignore is an explicit release list. Add new source paths to that list intentionally. Review `git status --short` and `git diff --cached --stat` before committing. The private studio, generated MP4s, third-party tools, model weights and personal scripts are outside this release.

For a new empty remote, start in the folder containing this README. Replace YOUR_REMOTE_URL with your repository URL.

```sh
git init -b main
git add .
git status --short
git diff --cached --stat
git commit -m "Share Ask Blue portable renderer"
git remote add origin YOUR_REMOTE_URL
git push -u origin main
```

This snapshot contains 24 tracked files. The character meshes and animation data under `skills/ask-blue/scripts/scene/` are required for rendering and will be visible to anyone with repository access.
