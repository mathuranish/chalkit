# Higgs TTS for chalkit

Optional natural-sounding voice for chalkit: [Higgs TTS](https://huggingface.co/bosonai) by
Boson AI, served on an NVIDIA GPU through [vLLM-Omni](https://github.com/vllm-project/vllm-omni).
chalkit's `voice.py` talks to it over the OpenAI-compatible `/v1/audio/speech` endpoint.

```
chalkit (voice.py) ──HTTP :8095──▶ GPU machine (vLLM-Omni + Higgs)
          (directly, or through an SSH tunnel)
```

**License:** Boson's research and non-commercial license. Credit "Higgs Audio by Boson AI" when you
publish videos, and check the model card before any commercial use.

## Requirements

- Linux with an NVIDIA GPU and a recent driver (`nvidia-smi` works). About 20 GB of disk.
- The model needs more GPU memory than its weights alone: vLLM's reference run used an 80 GB H100
  (about 60% for the talker stage and 25% for the decoder). Smaller cards may need vLLM-Omni's
  deploy settings tuned, and nothing else may share the GPU.
- Hugging Face access to the model (`hf auth login` if the download asks).

## 1. Install and start the server

```bash
# on the GPU machine
bash tools/higgs/setup_server.sh
# or from another machine
ssh <gpu-host> 'bash -s' < tools/higgs/setup_server.sh
```

The script installs everything into its own environment (`~/higgs`), downloads the model, starts
the server on `127.0.0.1:8095`, and writes a `test.wav`. To change the defaults, prefix the
command, e.g. `HIGGS_MODEL=... HIGGS_PORT=9000 bash setup_server.sh`; see the top of the script.

To keep it running across logouts, run it in `tmux`, or as a systemd user service:

```ini
# ~/.config/systemd/user/higgs.service
#   systemctl --user daemon-reload && systemctl --user enable --now higgs
#   loginctl enable-linger $USER
[Unit]
Description=Higgs TTS (vLLM-Omni)
[Service]
WorkingDirectory=%h/higgs
ExecStart=%h/higgs/.venv/bin/vllm serve bosonai/higgs-audio-v3-tts-4b --omni --trust-remote-code --host 127.0.0.1 --port 8095
Restart=on-failure
[Install]
WantedBy=default.target
```

## 2. Connect chalkit to it

If chalkit runs on the **same** machine, there's nothing to do. If it runs **elsewhere**, open a
tunnel and leave it running. To make it automatic, add it to `~/.ssh/config`:

```
Host gpu-server
  HostName <address>
  User <you>
  LocalForward 8095 127.0.0.1:8095
```

then run `ssh -N gpu-server`. Point chalkit at the server, and check that it's found:

```bash
export CHALKIT_HIGGS_URL=http://localhost:8095            # default
export CHALKIT_HIGGS_MODEL=bosonai/higgs-audio-v3-tts-4b  # must match the served model
python3 skills/chalkit/scripts/voice.py detect             # should list "higgs"
```

## 3. Create a narrator (makes the voice consistent)

Higgs is zero-shot: **without a reference clip, every request invents a new speaker**, so a video
would change voice from line to line, and a fixed seed doesn't prevent it. chalkit sends the same
reference clip and its transcript with every line (vLLM-Omni's `ref_audio` + `ref_text` fields),
and refuses to run without them.

The reference: 10–20 s of one speaker, no music or noise, natural pace, and a transcript that
matches word for word. Two ways to make one:

- **Record it** (any voice you have the right to use), e.g. on macOS:
  `ffmpeg -f avfoundation -i ":0" -t 15 -ac 1 -ar 24000 ~/.chalkit/voices/narrator.wav`,
  then save the exact words to `~/.chalkit/voices/narrator.txt`.
- **Let Higgs pick one, then freeze it:** generate a few clips of the same paragraph without a
  reference (vary `"seed"` in the request), keep the one you like as `narrator.wav`, and save the
  paragraph as `narrator.txt`.

Never clone a real person's voice without their consent.

## 4. Acceptance test

```bash
mkdir -p /tmp/higgs-test && cd /tmp/higgs-test
cat > narration.json <<'JSON'
[{"id": "n1", "text": "Here is a web app. It's where the user clicks Place order."},
 {"id": "n2", "text": "The click becomes a request, and it travels to the API."},
 {"id": "n3", "text": "Before we follow it further: where do you think it goes next?"},
 {"id": "n4", "text": "It goes to the database, which saves the order so nothing is lost."}]
JSON
python3 <chalkit skill folder>/scripts/voice.py render narration.json --provider higgs \
  --voice ~/.chalkit/voices/narrator.wav
```

Play `audio/n1.wav` … `n4.wav` back to back. All four should sound like one person at one volume.
Then choose **Higgs** at chalkit's proposal step and use the same `--voice` for the whole series.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Speaker changes between lines | Use `--provider higgs --voice <clip>`; never the default voice. |
| Still slightly different speakers | The reference is too short or noisy, has two voices, or the transcript doesn't match it. Pick or record another. |
| `cannot reach higgs` / `higgs` missing from `detect` | Start the server, or the SSH tunnel; check `curl localhost:8095/v1/models`. While the model loads, see `~/higgs/server.log`. |
| HTTP 400/404 mentioning the model | `CHALKIT_HIGGS_MODEL` doesn't match the model the server runs. |
| CUDA out of memory at startup | Another process holds the GPU (`nvidia-smi`), or the card is too small for the default settings. |
| A line is cut off or garbled | `voice.py` lists suspicious lines after rendering; re-run with `--force`, or rephrase the line. |
| Volume jumps between lines | ffmpeg is missing where chalkit runs, so there's no loudness normalisation. |

## Updating

Stop the server, delete `~/higgs/.venv`, and re-run `setup_server.sh`. Re-run the acceptance test;
if the voice changed, re-record the series with `voice.py render --force`.
