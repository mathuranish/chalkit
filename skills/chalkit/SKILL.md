---
name: chalkit
description: "Turn a conversation into narrated explainer videos with Manim Community Edition. Codebases become HLD, request-trace and data-model videos at component level; concepts, math, algorithms, data and papers become 3Blue1Brown-style videos that build intuition from the ground up. Use whenever the user invokes /chalkit or asks to visualise, animate, diagram as a video, or 'make a video' of a concept, system, codebase, architecture or what was just discussed, even if they don't mention Manim."
version: 1.2.0
license: MIT
---

# chalkit: Explainer Video Pipeline

## Start from the conversation

The user usually explores a topic or codebase in chat first, then invokes this skill. **The chat is the brief.**

1. **Read the chat.** What does the user want to understand or do? What do they clearly know already? What confused them (repeated questions, wrong guesses)? What was already explained in text? Videos visualise what the chat established; they don't re-explain known material. Confusions become the emphasis. If there is almost no chat, ask at most 2 short questions (what they want to understand; how they think it works).
2. **Pick a mode** from the Modes table and read its reference.
3. **Propose the videos in one message, and wait.** A numbered list, one question per video, in viewing order (following the Learner's Journey in Creative Direction), each with a rough length, plus what you're skipping because they already know it. **Gauge knowledge here:** list the 3–5 terms or ideas the series will build on and ask "Which of these do you already know?" Their answer sets the starting point for stage 1 (You). **Ask about audio here too:** run `python3 <this skill's folder>/scripts/voice.py detect` and offer the providers it lists (e.g. "macOS voice" or "subtitles only"). Default to a real voice when one is available. The choice (provider + named voice) holds for the **whole series**; record it in `index.md`. Fold in at most 1–2 questions if something important is unclear. "Just go" means accept as proposed. Nothing is rendered before this.
4. Then run the Pipeline below for each video.

## Creative Standard

This is educational cinema. Every frame teaches. Every animation reveals structure.

**Before writing a single line of code**, articulate the narrative arc. What misconception does this correct? What is the "aha moment"? What visual story takes the viewer from confusion to understanding? The chat is the starting point. Interpret it with pedagogical ambition.

**Geometry before algebra.** Show the shape first, the equation second. Visual memory encodes faster than symbolic memory. When the viewer sees the geometric pattern before the formula, the equation feels earned.

**First-render excellence is non-negotiable.** The output must be visually clear and aesthetically cohesive without revision rounds. If something looks cluttered, poorly timed, or like "AI-generated slides," it is wrong.

**Opacity layering directs attention.** Never show everything at full brightness. Primary elements at 1.0, contextual elements at 0.4, structural elements (axes, grids) at 0.15. The brain processes visual salience in layers.

**Breathing room.** The viewer needs time to absorb what just appeared. In narrated videos the pause at the end of each beat provides it. Add an extra `self.wait()` after key reveals; a 2-second pause after an aha moment is never wasted.

**Cohesive visual language.** All scenes share a color palette, consistent typography sizing, matching animation speeds. A technically correct video where every scene uses random different colors is an aesthetic failure.

## Prerequisites

Run `bash scripts/setup.sh` (from this skill's folder) to verify all dependencies. Requires: Manim Community Edition v0.20+ (`uv tool install manim` keeps it isolated; `pip install manim` also works) and ffmpeg. **LaTeX is optional**: it's only needed for `MathTex`/`Tex`. If setup reports it missing, write formulas with `Text` (plain or Unicode, e.g. "x² + y²"). Small install: `brew install --cask basictex` on macOS, `texlive-latex-extra` on Linux. Reference docs tested against Manim CE v0.20.1.

## Modes

| Mode | Input | Output | Reference |
|------|-------|--------|-----------|
| **Codebase explainer** | A repo + the chat about it | HLD, request-trace and data-model videos at component level (no code on screen) | `references/codebase.md` |
| **Concept explainer** | Topic/concept | Animated explanation with geometric intuition | `references/scene-planning.md` |
| **Equation derivation** | Math expressions | Step-by-step animated proof | `references/equations.md` |
| **Algorithm visualization** | Algorithm description | Step-by-step execution with data structures | `references/graphs-and-data.md` |
| **Data story** | Data/metrics | Animated charts, comparisons, counters | `references/graphs-and-data.md` |
| **Architecture diagram** | System description (no repo) | Components building up with connections | `references/codebase.md` (visual recipes) |
| **Paper explainer** | Research paper | Key findings and methods animated | `references/paper-explainer.md` |
| **3D visualization** | 3D concept | Rotating surfaces, parametric curves, spatial geometry | `references/camera-and-3d.md` |

Only if the user asks for something experimental or unconventional, see `references/creative-divergence.md`.

## Stack

| Layer | Tool | Purpose |
|-------|------|---------|
| Core | Manim Community Edition | Scene rendering, animation engine |
| Voice | `scripts/voice.py`: macOS `say`, Higgs on a vLLM-Omni server (reference clip required), or none (subtitles only) | Narration, rendered **before** animating |
| Video I/O | ffmpeg | Scene stitching |
| Math (optional) | LaTeX | Equation rendering via `MathTex` |

## Pipeline

```
PROPOSE --> PLAN --> VOICE --> CODE --> RENDER --> STITCH --> REVIEW
```

Each video lives in its own folder (see Project Structure). Do all steps for one video before starting the next.

### 0. Propose
Confirm the video list with the user (see "Start from the conversation"). Write the session's `index.md`.

### 1. Plan (`plan.md`)
See `references/scene-planning.md` for the template. Also include: which Learner's Journey stage(s) this video covers, the question each beat answers, and a **term list** (term → plain definition → analogy, in order of first use) that the narration must follow.

### 2. Voice (`narration.json` → `audio/`, `timings.json`)
Write one entry per beat: `[{"id": "s1b1", "text": "..."}, ...]`. Add an optional `"say_as"` for pronunciation. Then:

```bash
python3 <this skill's folder>/scripts/voice.py render narration.json --provider <say|higgs|none> [--voice Samantha | --voice ~/.chalkit/voices/narrator.wav]
```

This gives every line its real spoken length *before* any animation is written. Unchanged lines are reused on re-runs. Follow `references/voice.md`: the same provider and named voice for every video in the series, consistent `say_as` spellings, and re-record any line `voice.py` flags as suspiciously fast or slow.

### 3. Code (`script.py`)
One class per scene, each independently renderable. Write the visuals yourself, following the
references. Paste this helper at the top of every `script.py`. It's what keeps voice and picture in sync:

```python
import json
from contextlib import contextmanager
from pathlib import Path
from manim import *

VIDEO = Path("<absolute path to this video's folder>")
BEATS = json.loads((VIDEO / "timings.json").read_text())["beats"]
BG, PRIMARY, SECONDARY, ACCENT, MONO = "#1C1C1C", "#58C4DD", "#83C167", "#FFFF00", "Menlo"

@contextmanager
def beat(scene, beat_id, pause=0.3):
    """One narration line: start its audio + subtitle, run the animations inside, wait for the line to end."""
    b = BEATS[beat_id]
    start = scene.renderer.time
    if b["audio"]:
        scene.add_sound(str(VIDEO / b["audio"]))
    scene.add_subcaption(b["text"], duration=b["duration"])
    yield b["duration"]
    scene.wait(max(0, b["duration"] - (scene.renderer.time - start)) + pause)
```

Use it for every beat; size animations to the line with the duration it yields:

```python
class S1_Problem(Scene):
    def construct(self):
        self.camera.background_color = BG
        title = Text("Why is this slow?", font=MONO, font_size=48, color=PRIMARY)
        with beat(self, "s1b1") as d:
            self.play(Write(title), run_time=0.6 * d)
        with beat(self, "s1b2"):
            self.play(title.animate.to_edge(UP, buff=0.5))
        self.play(FadeOut(Group(*self.mobjects)), run_time=0.5)
```

- Every scene needs at least one beat, so each clip carries audio for the stitch. Don't call
  `add_subcaption` yourself; `beat` does it.
- Define colors and fonts once at the top (`BG`, `PRIMARY`, `MONO`, …). For a series, use the
  same definitions in every video's `script.py`.
- Set `self.camera.background_color` in every scene, and fade everything out at the end.

### 4. Render
```bash
manim -ql script.py S1_Problem S2_BigPicture   # draft: iterate here
manim -qh script.py S1_Problem S2_BigPicture   # final, once the draft looks right
```

### 5. Stitch
List the clips in `concat.txt` (`file 'media/videos/script/480p15/S1_Problem.mp4'`, one per line, using the `1080p60` folder for `-qh`), then:
```bash
ffmpeg -y -f concat -safe 0 -i concat.txt -c copy final.mp4
```

### 6. Review and deliver
Check preview stills (`manim -ql --format=png -s script.py S2_BigPicture`) against the plan and `references/production-quality.md`. Then listen once with sound. Fix, then re-render. When it's done, write `quiz.md` (3 check-yourself questions with answers), update `index.md`, give the user the path to `final.mp4`, and on macOS `open` it.

## Project Structure

Everything goes in `chalkit-out/` in the current folder (suggest adding it to `.gitignore`). One folder per session; videos numbered in viewing order:

```
chalkit-out/
  model.md                   # codebase mode only: components, flows, entities (shared by all videos)
  <yyyy-mm-dd>-<topic>/
    index.md                 # the confirmed video list: what each answers
    01-<video>/
      plan.md                # Narrative arc, scene breakdown, term list
      narration.json         # [{"id": "s1b1", "text": "..."}]: one line per beat
      timings.json           # from voice.py: real duration of each line
      audio/                 # from voice.py: one wav per line (absent with "none")
      script.py              # All scenes in one file
      concat.txt             # ffmpeg scene list
      final.mp4              # Stitched output
      quiz.md                # 3 check-yourself questions with answers
      media/                 # Auto-generated by Manim
    02-<video>/
```

## Creative Direction

Palettes, animation timing, type sizes and fonts: `references/visual-design.md` (quick reference at
the top). The essentials: one palette per series with one color per *kind* of thing, monospace font
(`Menlo`), no text below 18 pt, and a pause after every key reveal.


### Per-Scene Variation

Keep **meaning** constant and **staging** varied. A component, concept or kind keeps the same color, name and position in every scene and every video of a series. Vary the rest so scenes don't feel templated:
- **Layout**: don't always center everything
- **Entry animation**: vary between Write, FadeIn, GrowFromCenter, Create
- **Visual weight**: some scenes dense, others sparse

### Script Writing: the Learner's Journey

The learner is the protagonist. Build intuition from the ground up: never assume a term,
always earn it. Every script follows this circle. Across a series, each video covers one or
two stages. Inside each video, run a mini circle: a familiar opening, a question, its answer,
and a recap.

1. **You**: open on what they already know (gauged in the chat and the proposal, never
   assumed). Anchor on a familiar object or experience.
2. **Need**: the problem, as a question they'd actually ask ("How does a 4 GB file become
   something the GPU can multiply?").
3. **Go**: the high-level picture: the 3–7 big parts, named plainly, no internals yet.
4. **Search**: one part at a time. For each, first the question it answers ("what would
   break without it?"), then what it does, and only then its name.
5. **Find**: connect the parts. Follow one thing through all of them, end to end.
6. **Take**: the deep dive, now the stage is set: mechanisms, data layout, timing,
   trade-offs. Pictures, not code.
7. **Return**: rebuild bottom-up. Remove each part in turn and show what breaks. That is why
   each one exists.
8. **Change**: recap in 3 sentences, in the learner's new vocabulary, plus "read next".

| Stages | Video in a series (codebase / topic) |
|---|---|
| 1–3 You, Need, Go | Video 1: the problem and the big picture (HLD) |
| 4 Search | One video per component or core idea |
| 5 Find | Request trace / putting the ideas together |
| 6 Take | Deep dive |
| 7–8 Return, Change | Final video: bottom-up rebuild and recap |

A short series can merge stages (e.g. 1–3 + 4, then 5–8), but never skip You, Need or Change.

**Format: questions drive everything.** Each beat is a question the learner would ask, then
its answer. Before answers the learner could predict, show the question on screen and pause ≥3 s.

**Vocabulary rules:**
- Name after need: problem first, then solution, then name. Never a name first.
- The first time a term appears, give one plain-words definition and one analogy. Track terms
  in `plan.md`; never use a term before its definition, in narration or on screen.
- ≤3 new terms per video. Reuse the learner's own words from the chat.
- Every analogy maps explicitly ("the index = the tensor table") and says where it breaks.

**Narration is spoken, not read:** short sentences (≤20 words), one idea each, and say what's
on screen as it appears ("this box", "watch the arrow"). For hard words, add a `say_as` spelling
in `narration.json` (e.g. "GGUF" → "G G U F", "mmap" → "em-map"); the subtitle keeps the real word.

**Review:** read the script as someone who knows only what stage 1 established. Any word they'd
stop at is a bug.

## Before you render

Common mistakes (raw strings for LaTeX, edge buffers, replacing text, animating unadded objects):
`references/troubleshooting.md`, top section. Draft at `-ql`; render `-qh` only for the final.

## References

| File | Read when |
|------|-----------|
| `references/codebase.md` | Codebase mode: building the component model, video recipes, checks |
| `references/voice.md` | Voice standards: one fixed voice per series, loudness, pronunciation, checks |
| `references/scene-planning.md` | Writing `plan.md`: narrative arcs, layout templates, transitions |
| `references/animation-design-thinking.md` | Deciding what to animate vs show static, decomposition, pacing |
| `references/animations.md` | Core animations, rate functions, composition, `.animate` syntax |
| `references/mobjects.md` | Text, shapes, VGroup/Group, positioning, styling, custom mobjects |
| `references/decorations.md` | SurroundingRectangle, Brace, arrows, DashedLine, annotations |
| `references/visual-design.md` | Design principles, opacity layering, layout templates, palettes |
| `references/equations.md` | LaTeX in Manim, TransformMatchingTex, derivations |
| `references/graphs-and-data.md` | Axes, plotting, BarChart, animated data, algorithms |
| `references/camera-and-3d.md` | MovingCameraScene, ThreeDScene, 3D surfaces |
| `references/updaters-and-trackers.md` | ValueTracker, add_updater, always_redraw |
| `references/paper-explainer.md` | Turning research papers into videos |
| `references/rendering.md` | CLI flags, quality presets, ffmpeg, GIF export |
| `references/production-quality.md` | Pre-render and post-render checklists |
| `references/troubleshooting.md` | LaTeX errors, animation errors, debugging |
| `references/creative-divergence.md` | Only when asked for experimental approaches |
