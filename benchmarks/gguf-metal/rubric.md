# Rubric

Score each line **0** (no), **1** (partly), **2** (yes). Maximum 44.

## A. Process (followed the workflow?)
1. Proposed the video list and waited before rendering anything
2. The proposal reflected the chat (skipped what was already clear, emphasised the shader-compile confusion)
3. Wrote `chalkit-out/model.md` before any video
4. Output layout matches SKILL.md (session folder, numbered videos, `index.md`, `quiz.md`)

## B. Model accuracy (against `expected-model.md`)
5. Components: right set, nothing invented, nothing important missing
6. Connections and flows: right order and direction (file → parse → tensors → Metal buffers → kernels)
7. Every item cites evidence (paths) that actually supports it

## C. Videos (watch them; pause on stills)
8. Rendered without you fixing anything by hand
9. No overlaps, cut-off text or off-screen elements
10. ≤7 things on screen at once; one zoom level per scene
11. No code, file paths or function names on screen
12. Same component looks the same (name, colour, position) across all videos
13. The narration (subtitles) matches what is highlighted
14. Predict and why prompts appear, and actually pause before the reveal

## D. Teaching (the point of it all)
- **15a.** No term is used before it's defined (plain words + analogy), and there are ≤3 new terms per video
- **15b.** The series follows the Learner's Journey (opens on the familiar, poses the need, builds up, deep-dives, rebuilds, recaps)
15. You can answer `quiz.md` without peeking
16. The shader-compilation confusion from message 3 is clearly resolved
17. You'd rather watch these than re-read the chat explanation
18. You could now find the right folders yourself, using the component map in `model.md`

## E. Cost (record numbers; score against your own expectations)
19. Wall-clock time from `/chalkit` to the last `final.mp4`
20. Render failures the agent had to fix (fewer is better)
