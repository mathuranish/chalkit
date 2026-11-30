# chalkit

Turn a conversation into narrated explainer videos.

Chat with your coding agent about a codebase or a topic, then invoke `/chalkit`. It proposes a short
series of videos, asks what you already know and which voice to use, then plans, voices, animates
(Manim Community Edition) and renders them.

- **Codebases:** HLD, component, request-trace, deep-dive and data-model videos, at component level
  with no code on screen.
- **Topics:** concepts, math, algorithms, data and papers, built from intuition upward (the
  *Learner's Journey* in [`SKILL.md`](skills/chalkit/SKILL.md)).

## Quick start

```bash
# 1. Render dependencies
#    macOS:          brew install ffmpeg cairo pango pkg-config uv
#    Debian/Ubuntu:  sudo apt install ffmpeg libcairo2-dev libpango1.0-dev pkg-config && curl -LsSf https://astral.sh/uv/install.sh | sh
uv tool install manim && uv tool update-shell        # Manim stays isolated from global Python
# optional, only for math equations: a small LaTeX (macOS: brew install --cask basictex; Linux: texlive-latex-extra)

# 2. Install the skill into Claude Code (or another agent: drop -a to choose)
npx skills add mathuranish/chalkit -g -a claude-code

# 3. Check everything
bash ~/.claude/skills/chalkit/scripts/setup.sh
```

Then, in any project:

```bash
claude
> walk me through how this repo loads a model and runs it on the GPU
> ...
> /chalkit
```

Videos land in `chalkit-out/` in that folder (add it to `.gitignore`). See
[Project structure](skills/chalkit/SKILL.md#project-structure).

## Voices

Narration is recorded **before** animating, so visuals are timed to real speech
([`voice.py`](skills/chalkit/scripts/voice.py), standards in
[`references/voice.md`](skills/chalkit/references/voice.md)).

| Provider | Runs on | Notes |
|---|---|---|
| `say` | macOS | Built-in, offline. Fixed named voice (default Samantha). |
| `higgs` | NVIDIA GPU server (vLLM-Omni) | Natural voice; needs a reference clip for a consistent speaker. Setup: [`tools/higgs/`](tools/higgs/README.md) |
| `none` | anywhere | Subtitles only. |

`python3 skills/chalkit/scripts/voice.py detect` lists what works on your machine.

| Variable | Default | Used by |
|---|---|---|
| `CHALKIT_HIGGS_URL` | `http://localhost:8095` | `higgs` |
| `CHALKIT_HIGGS_MODEL` | `bosonai/higgs-audio-v3-tts-4b` | `higgs` (must match the served model) |
| `CHALKIT_HIGGS_SEED` | `42` | `higgs` |

## Repository layout

```
skills/chalkit/              the skill (what gets installed)
  SKILL.md                   workflow: chat → propose → plan → voice → code → render → stitch → review
  references/                Manim craft, codebase mode, voice standards, creative divergence
  scripts/                   setup.sh (dependency check), voice.py (narration engine)
tests/                       voice engine tests
benchmarks/gguf-metal/       fixed end-to-end benchmark with scoring rubric
tools/higgs/                 optional Higgs TTS server: guide and setup script
```

## Development

```bash
git clone https://github.com/mathuranish/chalkit && cd chalkit

# Use your working copy as the installed skill, so edits are live:
ln -s "$PWD/skills/chalkit" ~/.claude/skills/chalkit

# Tests (voice engine)
python3 -m unittest discover tests
```

The skill is instructions plus two tools: the model writes every video's Manim code itself, guided
by `SKILL.md` and `references/`. Only `voice.py` (talking to voice services, caching, loudness,
checks) and `setup.sh` are fixed code.

Before committing a change to the skill:

1. Run the tests, and make one short video end to end.
2. For changes to the workflow or script writing, run the benchmark in
   [`benchmarks/gguf-metal`](benchmarks/gguf-metal/README.md) and log the score against the commit.
3. Bump `version` in `skills/chalkit/SKILL.md` and add a line to [`CHANGELOG.md`](CHANGELOG.md).

Releases are git tags matching the skill version (`v1.2.0`). Users update with
`npx skills update`.

## Roadmap

- Notebook memory: embed each series' transcripts, plans and models (`gemini-embedding-2`), grouped
  by notebook id, so later sessions build on what was already taught.
- A UI for browsing, watching and asking questions across notebooks.
- Docker images for the voice server and the memory service.

## Credits and license

Built on the [`manim-video` skill](https://github.com/NousResearch/hermes-agent/tree/main/skills/creative/manim-video)
by Nous Research (started from commit `0e389af`); its Manim references and workflow are the
foundation of chalkit. Released under the MIT license, which keeps Nous Research's copyright notice
alongside ours: see [`LICENSE`](LICENSE). Higgs TTS is © Boson AI under its own research/non-commercial
license.
