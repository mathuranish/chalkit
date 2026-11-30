#!/usr/bin/env python3
"""chalkit audio engine: voice narration BEFORE animating, so visuals are timed to speech.

  python3 voice.py detect
      List voice providers that work on this machine (JSON).

  python3 voice.py voices --provider say
      List available voices for a provider.

  python3 voice.py render narration.json --provider say [--voice Samantha] [--rate 175]
      narration.json: [{"id": "s1b1", "text": "..."}, ...]   (optional "say_as": spoken form)
      Writes audio/<id>.wav next to narration.json and timings.json:
      {"provider": ..., "beats": {"s1b1": {"text": ..., "duration": 2.41, "audio": "audio/s1b1.wav"}}}
      provider "none" writes no audio; durations are estimated from reading speed.

Providers: none (always), say (macOS built-in), higgs (Higgs TTS on a vLLM-Omni server; voice =
path to a reference clip, with its transcript in a same-name .txt file). Add one by writing a synth
function and registering it in PROVIDERS. Standard library only.

Higgs settings (environment): CHALKIT_HIGGS_URL (default http://localhost:8095),
CHALKIT_HIGGS_MODEL (default bosonai/higgs-audio-v3-tts-4b), CHALKIT_HIGGS_SEED (default 42).
"""
import argparse
import base64
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import wave
from pathlib import Path

SAMPLE_RATE = 24000
MIN_BEAT = 1.5  # seconds; very short lines still get time on screen
LOUDNESS = "loudnorm=I=-16:TP=-1.5:LRA=11"  # one volume for every line (see references/voice.md)
WPS_RANGE = (1.2, 4.5)  # plausible spoken words/second; outside means cut-off or garbled audio
DEFAULT_VOICE = {"say": "Samantha"}  # never the system default: it changes with macOS settings


# ---------- providers ----------

def _hardware():
    mac = platform.system() == "Darwin"
    return {
        "os": platform.system(),
        "apple_silicon": mac and platform.machine() == "arm64",
        "nvidia_gpu": shutil.which("nvidia-smi") is not None,
    }


def available_none():
    return True


def synth_none(text, out_path, voice=None, rate=None):
    return None  # no audio


def available_say():
    return platform.system() == "Darwin" and shutil.which("say") is not None


def synth_say(text, out_path, voice=None, rate=None):
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write(text)
        txt = f.name
    cmd = ["say", "-o", str(out_path), "--file-format=WAVE",
           f"--data-format=LEI16@{SAMPLE_RATE}", "-f", txt]
    if voice:
        cmd += ["-v", voice]
    if rate:
        cmd += ["-r", str(rate)]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True)
    finally:
        Path(txt).unlink(missing_ok=True)
    if res.returncode != 0:
        hint = " (list voices with: voice.py voices --provider say)" if voice else ""
        raise RuntimeError(f"say failed{hint}: {res.stderr.strip() or res.stdout.strip()}")
    return out_path


def voices_say():
    out = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, check=True).stdout
    names = []
    for line in out.splitlines():  # "Bad News    en_US    # sample" -> "Bad News"
        m = re.match(r"^(.+?)\s+[a-z]{2,3}[_-][A-Za-z0-9]+\s", line)
        if m:
            names.append(m.group(1).strip())
    return names


HIGGS_URL = os.environ.get("CHALKIT_HIGGS_URL", "http://localhost:8095").rstrip("/")
HIGGS_MODEL = os.environ.get("CHALKIT_HIGGS_MODEL", "bosonai/higgs-audio-v3-tts-4b")
HIGGS_SEED = int(os.environ.get("CHALKIT_HIGGS_SEED", "42"))
AUDIO_MIME = {".wav": "audio/wav", ".mp3": "audio/mpeg", ".flac": "audio/flac"}


def available_higgs():
    try:
        with urllib.request.urlopen(f"{HIGGS_URL}/v1/models", timeout=2) as r:
            return r.status == 200
    except (urllib.error.URLError, OSError, ValueError):
        return False


def higgs_reference(voice):
    """(audio path, transcript) for a reference clip. Higgs invents a new speaker per request
    without one, so a reference is mandatory (see references/voice.md)."""
    if not voice:
        raise RuntimeError("higgs needs --voice <reference clip> (a .wav/.mp3/.flac of one speaker, "
                           "10-20 s, plus its transcript in a same-name .txt file)")
    audio = Path(voice).expanduser().resolve()
    if audio.suffix.lower() not in AUDIO_MIME or not audio.exists():
        raise RuntimeError(f"reference clip not found or not .wav/.mp3/.flac: {audio}")
    transcript = audio.with_suffix(".txt")
    if not transcript.exists() or not transcript.read_text().strip():
        raise RuntimeError(f"missing transcript for the reference clip: {transcript}")
    return audio, transcript.read_text().strip()


def synth_higgs(text, out_path, voice=None, rate=None):
    audio, ref_text = higgs_reference(voice)
    data_uri = f"data:{AUDIO_MIME[audio.suffix.lower()]};base64," + base64.b64encode(audio.read_bytes()).decode()
    payload = {"model": HIGGS_MODEL, "input": text, "response_format": "wav",
               "seed": HIGGS_SEED, "ref_audio": data_uri, "ref_text": ref_text}
    req = urllib.request.Request(f"{HIGGS_URL}/v1/audio/speech", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            Path(out_path).write_bytes(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"higgs server returned {e.code}: {e.read()[:300].decode(errors='replace')}")
    except (urllib.error.URLError, OSError) as e:
        raise RuntimeError(f"cannot reach higgs at {HIGGS_URL} (is the server, or your SSH tunnel, running?): {e}")
    return out_path


def voice_key(provider, voice):
    """What identifies the voice for caching: for reference clips, the clip's content, so a
    replaced clip re-records everything."""
    if provider == "higgs" and voice:
        audio, ref_text = higgs_reference(voice)
        digest = hashlib.sha256(audio.read_bytes() + ref_text.encode()).hexdigest()[:12]
        return f"{audio.name}#{digest}|{HIGGS_MODEL}|seed{HIGGS_SEED}"
    return voice


PROVIDERS = {
    "say": {
        "label": "macOS built-in voice (offline, instant; robotic but clear)",
        "available": available_say, "synth": synth_say, "voices": voices_say,
    },
    "higgs": {
        "label": f"Higgs TTS on a vLLM-Omni server at {HIGGS_URL} (natural; needs a reference clip)",
        "available": available_higgs, "synth": synth_higgs, "voices": lambda: [],
    },
    "none": {
        "label": "No audio: subtitles only, timing estimated from reading speed",
        "available": available_none, "synth": synth_none, "voices": lambda: [],
    },
}


# ---------- helpers ----------

def normalize(path):
    """Loudness-normalise to the series standard (mono, 24 kHz). Returns False if ffmpeg is missing."""
    if not shutil.which("ffmpeg"):
        return False
    tmp = Path(str(path) + ".norm.wav")
    res = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-af", LOUDNESS,
                          "-ar", str(SAMPLE_RATE), "-ac", "1", str(tmp)], capture_output=True, text=True)
    if res.returncode != 0:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"ffmpeg loudnorm failed: {res.stderr.strip()}")
    tmp.replace(path)
    return True


def wav_duration(path):
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def estimate_duration(text, wpm):
    return max(MIN_BEAT, len(text.split()) / wpm * 60.0)


def beat_hash(provider, voice, rate, norm, text):
    return hashlib.sha256(f"{provider}|{voice}|{rate}|{norm}|{text}".encode()).hexdigest()[:16]


def load_narration(path):
    """Read and validate narration.json; exit with a clear message if it's malformed."""
    try:
        beats = json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"cannot read {path}: {e}")
    if not isinstance(beats, list) or not beats:
        sys.exit(f"{path}: expected a non-empty list of {{\"id\", \"text\"}} objects")
    seen = set()
    for i, b in enumerate(beats):
        if not isinstance(b, dict) or not str(b.get("id", "")).strip() or not str(b.get("text", "")).strip():
            sys.exit(f"{path}: entry {i} needs a non-empty \"id\" and \"text\"")
        if b["id"] in seen:
            sys.exit(f"{path}: duplicate id '{b['id']}'")
        seen.add(b["id"])
    return beats


def write_json_atomic(path, data):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(data, indent=2))
    tmp.replace(path)


# ---------- commands ----------

def cmd_detect(_):
    hw = _hardware()
    avail = [{"provider": k, "label": v["label"]} for k, v in PROVIDERS.items() if v["available"]()]
    print(json.dumps({"hardware": hw, "providers": avail}, indent=2))


def cmd_voices(args):
    p = PROVIDERS[args.provider]
    if not p["available"]():
        sys.exit(f"provider '{args.provider}' is not available on this machine")
    print("\n".join(p["voices"]()))


def cmd_render(args):
    p = PROVIDERS[args.provider]
    if not p["available"]():
        sys.exit(f"provider '{args.provider}' is not available on this machine; run: voice.py detect")
    if args.voice is None and args.provider in DEFAULT_VOICE:
        args.voice = DEFAULT_VOICE[args.provider]
    if args.voice and args.provider != "none":
        known = p["voices"]()
        if known and args.voice not in known:
            sys.exit(f"voice '{args.voice}' not found for {args.provider}; see: voice.py voices --provider {args.provider}")
    try:
        vkey = voice_key(args.provider, args.voice)
    except RuntimeError as e:
        sys.exit(str(e))
    norm = args.provider != "none" and not args.no_normalize and shutil.which("ffmpeg") is not None
    if args.provider != "none" and not args.no_normalize and not norm:
        print("warning: ffmpeg not found, so lines are NOT loudness-normalised", file=sys.stderr)
    narration_path = Path(args.narration).resolve()
    base = narration_path.parent
    beats = load_narration(narration_path)
    audio_dir = base / "audio"
    timings_path = base / "timings.json"
    old = json.loads(timings_path.read_text())["beats"] if timings_path.exists() else {}
    if args.provider != "none":
        audio_dir.mkdir(exist_ok=True)

    out = {}
    for b in beats:
        bid, text = b["id"], b["text"]
        spoken = b.get("say_as", text)
        h = beat_hash(args.provider, vkey, args.rate, norm, spoken)
        prev = old.get(bid)
        wav = audio_dir / f"{bid}.wav"
        if args.provider == "none":
            dur = estimate_duration(spoken, args.wpm)
            out[bid] = {"text": text, "duration": round(dur, 3), "audio": None, "hash": h}
            continue
        if prev and prev.get("hash") == h and wav.exists() and not args.force:
            out[bid] = prev  # unchanged: reuse
            continue
        try:
            p["synth"](spoken, wav, voice=args.voice, rate=args.rate)
            if norm:
                normalize(wav)
        except RuntimeError as e:
            sys.exit(f"beat {bid}: {e}")
        dur = max(MIN_BEAT, wav_duration(wav))
        out[bid] = {"text": text, "duration": round(dur, 3),
                    "audio": str(wav.relative_to(base)), "hash": h}
        print(f"  {bid}: {dur:.2f}s")

    write_json_atomic(timings_path, {"provider": args.provider, "voice": args.voice, "voice_key": vkey,
                                     "rate": args.rate,
                                     "normalized": norm, "beats": out})
    total = sum(v["duration"] for v in out.values())
    print(f"wrote {timings_path} ({len(out)} beats, {total:.1f}s narration, voice: {args.voice or 'n/a'})")
    if args.provider != "none":
        suspect = []
        for bid, v in out.items():
            words = len(next(b.get("say_as", b["text"]) for b in beats if b["id"] == bid).split())
            if words >= 4 and v["duration"] > MIN_BEAT:
                wps = words / v["duration"]
                if not WPS_RANGE[0] <= wps <= WPS_RANGE[1]:
                    suspect.append(f"{bid} ({wps:.1f} words/s)")
        if suspect:
            print("check these lines (unusually fast/slow: possibly cut off or garbled): "
                  + ", ".join(suspect), file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("detect").set_defaults(fn=cmd_detect)
    v = sub.add_parser("voices"); v.add_argument("--provider", default="say", choices=PROVIDERS)
    v.set_defaults(fn=cmd_voices)
    r = sub.add_parser("render")
    r.add_argument("narration")
    r.add_argument("--provider", default="none", choices=PROVIDERS)
    r.add_argument("--voice", default=None, help="named voice, fixed for the whole series (say default: Samantha)")
    r.add_argument("--rate", type=int, default=None, help="words per minute for say")
    r.add_argument("--wpm", type=int, default=150, help="reading speed for provider none")
    r.add_argument("--force", action="store_true", help="re-record every line, ignoring the cache")
    r.add_argument("--no-normalize", action="store_true", help="skip loudness normalisation (drafts only)")
    r.set_defaults(fn=cmd_render)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
