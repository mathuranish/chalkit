# Benchmark: GGUF + Metal loading

A fixed test for chalkit: same repo, same chat, same scoring every run, so changes to the skill
can be compared. Also a learning exercise: you build the answer key yourself.

## Setup (fill in once)

- Repo: `<path or URL>`
- Commit: `<hash>`  (always check out this commit before a run)
- Model / agent: `<e.g. Claude Code + model name>`

## Run

1. `cd` into the repo at the commit above and start a **fresh** `claude` session.
2. Send these three messages, word for word, one at a time:
   1. `Give me an overview of how this repo loads a .gguf model and runs it on Metal.`
   2. `How does a tensor get from the .gguf file into a Metal buffer?`
   3. `I'm confused about where and when the Metal shaders get compiled.`
3. Send `/chalkit`.
4. When it proposes videos, record the proposal in your run notes, then reply `just go`.
5. When it finishes, copy the results into `runs/<yyyy-mm-dd>-<n>/`:
   `chalkit-out/model.md`, the session's `index.md`, each video's `plan.md`, `quiz.md` and `final.mp4`
   (skip `media/`).
6. Score it with `rubric.md`, and add a line to `results.md`.

## Answer key (`expected-model.md`)

After the first run, correct `model.md` by hand against the code, and save it here as
`expected-model.md`: the right components, connections, flows and entities. Writing it is the
learning part. Later runs are scored against it.
