# Changelog

## 1.2.0 (first public version)

- Built directly on the Nous Research `manim-video` skill.
- Conversation-first workflow: read the chat, gauge what the learner knows, propose a series, wait.
- Codebase mode: component model with evidence, then HLD, component, trace, deep-dive and data-model videos.
- Script writing: the Learner's Journey, vocabulary rules and narration rules.
- Narration-first audio: `voice.py` (say / higgs / none) and a `beat()` sync helper written into each
  script; voice standards (fixed voice per series, loudness normalisation, pronunciation, sanity checks).
- The model writes all Manim code itself from the references; no drawing library.
- `SKILL.md` kept lean: lookup tables moved into `references/` (visual-design, troubleshooting, rendering).
- Benchmark (GGUF + Metal) with rubric; optional Higgs TTS server guide and setup script.
