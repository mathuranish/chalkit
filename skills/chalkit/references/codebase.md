# Codebase explainer mode

Use when the chat explored a codebase (its parts, how a request flows, its data) and the user wants the big picture as videos.

Goal: build the mental model of a project at **component level**: what the parts are, how a
request moves through them, what data they carry. Mapping this to folders and classes is the
user's next step and much easier once the model exists, so **videos never show code, file paths
or function names.**

## Gather

1. From the chat: components and flows already discussed, the user's goal (onboard, change X,
   review), what they understood, and where they got confused.
2. Check the code to confirm and fill gaps. Look for evidence, not guesses:
   - entry points and services: `main`, app factories, `cmd/`, `services/`, `apps/`, Dockerfiles
   - how parts talk: HTTP routes/clients, gRPC, queue/topic names, schedulers/cron, webhooks
   - infrastructure the code names: docker-compose, k8s manifests, `.env` examples
   - data: migrations, schema files, ORM models
3. Write `chalkit-out/model.md` before any video. If it already exists from an earlier session, re-check it against the code and update it rather than starting over; it is shared by every video of this repo:
   - **Components** (≤7 at top level; group the rest into ≤7 clusters): name, kind
     (client, service, worker, queue, cache, database, store, external, scheduler),
     one-line responsibility, evidence paths
   - **Connections**: from → to, sync / async / data, label
   - **Flows**: trigger, then hops (from → to, what it carries); 1–2 "why this design?" points each
   - **Entities**: name, ≤5 key fields, relations, lifecycle states
   - **Where it lives**: component → folders (for the user, never shown in videos)

   Every item needs evidence from the code. Leave out anything you can't find evidence for.

## Videos

Default proposal, following the Learner's Journey (SKILL.md, Creative Direction), trimmed by what
the chat already covered or what the user said they need:

1. **HLD** (You, Need, Go): the problem the system solves and its big parts
2. **Components** (Search): one short video per component the learner doesn't know yet. What
   would break without it, what it does, then its name and vocabulary.
3. **Request trace** (Find): one video per important flow (usually 1–2), connecting the parts
4. **Deep dive** (Take): the mechanism the chat showed most confusion about (data layout, timing,
   memory), still without code
5. **Data model**: core entities and lifecycle. Usually merged into 2 or 4 when the system is
   small.
6. **Rebuild and recap** (Return, Change): remove each part and show what breaks; recap; read next

Offer optionally, never by default: **"What if X fails?"**, which walks one failure through the system.

## Recipes

Lay the system out once: columns as layers (clients → services → queues → data → external), one
color per kind of component. Reuse the **same** names, colors and positions in every video of the
project, so a part never moves between videos. Keep ≤7 things on screen; group the rest.

**HLD (2–4 min)**
1. A title card with the one-line purpose of the system.
2. Reveal components layer by layer, each with its responsibility in the narration. Dim what's
   already explained, so attention stays on what's new.
3. Patterns (queue, cache, retries) are named in the narration, with a short explanation only
   if the chat showed the user was unsure about them.
4. Close on the full picture: "three things to remember".

**Request trace (2–4 min)**
1. The system diagram slightly smaller, with a small "you are here" copy in a corner.
2. A dot travels hop by hop, labelled with what it carries; replies travel back along the same line.
3. Before 2–4 interesting hops, ask "where does it go next?" on screen and pause 3 s, then reveal.
4. 1–2 "why this design?" moments: question, 3 s pause, then the trade-off.
5. End by replaying the whole path quickly.

**Data model (2–3 min)**
1. One card per core entity: ≤5 key fields plus "+N more", relationship lines labelled with
   cardinality ("1 : many").
2. One entity's lifecycle as a row of states. Each step names the component that causes it,
   which ties the data back to the trace.

## Checks

- Every component, hop and entity in the video exists in `model.md` with evidence.
- Names, colors and positions are identical across this project's videos.
- No code, paths or function names on screen.
- Every predict or why pause actually waits (≥3 s) before revealing.
