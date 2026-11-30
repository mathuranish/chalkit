#!/usr/bin/env bash
# Install and start Higgs TTS (via vLLM-Omni) on a Linux machine with an NVIDIA GPU.
#
#   On the GPU machine:      bash setup_server.sh
#   From another machine:    ssh <gpu-host> 'bash -s' < tools/higgs/setup_server.sh
#
# Settings (environment variables, all optional):
#   HIGGS_DIR     install folder                 (default: ~/higgs)
#   HIGGS_PORT    server port                    (default: 8095)
#   HIGGS_MODEL   model to serve                 (default: bosonai/higgs-audio-v3-tts-4b)
#   VLLM_OMNI     pip spec for vLLM-Omni         (default: git+https://github.com/vllm-project/vllm-omni.git)
#
# Safe to re-run: finished steps are skipped. The server listens on 127.0.0.1 only.
set -euo pipefail
DIR="${HIGGS_DIR:-$HOME/higgs}"
PORT="${HIGGS_PORT:-8095}"
MODEL="${HIGGS_MODEL:-bosonai/higgs-audio-v3-tts-4b}"
VLLM_OMNI="${VLLM_OMNI:-git+https://github.com/vllm-project/vllm-omni.git}"

say() { echo; echo "== $* =="; }
mkdir -p "$DIR" && cd "$DIR"

say "GPU"
nvidia-smi --query-gpu=name,memory.total,memory.used,driver_version --format=csv
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
if [ "${used:-0}" -gt 2000 ]; then
  echo "WARNING: ${used} MiB of GPU memory is already in use. Stop other GPU servers if startup fails."
  nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv
fi

say "uv"
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

say "Python environment ($DIR/.venv, separate from any existing vLLM)"
[ -d .venv ] || uv venv .venv --python 3.12 --seed
# shellcheck disable=SC1091
source .venv/bin/activate
if ! python -c "import vllm_omni" 2>/dev/null; then
  uv pip install -U vllm --torch-backend auto
  uv pip install "$VLLM_OMNI"
fi
python -c "import vllm; print('vllm', vllm.__version__)"

say "Model weights"
hf download "$MODEL" >/dev/null && echo "downloaded: $MODEL"

say "Start server on 127.0.0.1:$PORT"
if curl -sf "http://127.0.0.1:$PORT/v1/models" >/dev/null 2>&1; then
  echo "already running"
else
  nohup vllm serve "$MODEL" --omni --trust-remote-code --host 127.0.0.1 --port "$PORT" \
    > server.log 2>&1 &
  echo $! > server.pid
  echo -n "waiting for it to load (up to 10 min)"
  for _ in $(seq 120); do
    curl -sf "http://127.0.0.1:$PORT/v1/models" >/dev/null 2>&1 && break
    if ! kill -0 "$(cat server.pid)" 2>/dev/null; then
      echo; echo "Server exited. Last log lines:"; tail -40 server.log; exit 1
    fi
    echo -n "."; sleep 5
  done
  echo
fi

say "Test"
curl -sf -X POST "http://127.0.0.1:$PORT/v1/audio/speech" -H "Content-Type: application/json" \
  -d "{\"model\": \"$MODEL\", \"input\": \"Higgs is working.\"}" --output test.wav
ls -la test.wav
echo
echo "Done. Log: $DIR/server.log   Stop: kill \$(cat $DIR/server.pid)"
echo "chalkit settings:  CHALKIT_HIGGS_URL=http://localhost:$PORT  CHALKIT_HIGGS_MODEL=$MODEL"
