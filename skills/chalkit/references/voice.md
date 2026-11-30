# Voice standards

A narrated series should sound like **one narrator** at **one volume** saying words **one way**.
Each line is voiced as a separate request, so all three must be fixed explicitly; otherwise they
drift from line to line.

## 1. One fixed voice per series

- Choose the provider **and** a named voice at the proposal step. Write both into the session's
  `index.md` (`Voice: say / Samantha`) and pass the same `--provider` and `--voice` for every video.
- Never rely on a provider's "default" voice. For `say`, the default follows macOS settings and can
  change; `voice.py` uses a fixed named voice instead. Zero-shot models (e.g. Higgs) invent a new
  speaker per request unless every request carries the same reference clip; a seed doesn't fix that.
  For `higgs`, `--voice` is the path to a reference clip (10–20 s, one speaker, no music) with its
  exact transcript in a same-name `.txt`. `voice.py` refuses to run without both. Keep series voices
  in `~/.chalkit/voices/`.
- Keep every other setting fixed too (rate, sample rate, server). Changing anything mid-series
  means re-recording the whole series with `--force`; never mix old and new lines.

## 2. One volume

`voice.py` normalises every line to the same loudness (−16 LUFS, mono, 24 kHz) when ffmpeg is
available, so no line jumps out or drops away. Don't skip it for a final render.

## 3. One pronunciation

- Spell hard terms for the ear in `say_as` (`"GGUF"` → `"G G U F"`, `"mmap"` → `"em-map"`,
  `"kv-cache"` → `"K V cache"`). The subtitle keeps the real word.
- Use the **same** `say_as` spelling for a term in every line and every video of the series.
  Keep a small pronunciation list in the session's `index.md` and copy from it.

## 4. Check the result

- `voice.py` warns about lines that are implausibly fast or slow for their word count. That usually
  means a cut-off, garbled or hallucinated line. Re-record those (`--force`) and listen.
- Before rendering, listen to 3 lines from different scenes back to back: same speaker, same volume?
- Write lines for speaking: short sentences, one idea each, and say what's on screen as it appears.
