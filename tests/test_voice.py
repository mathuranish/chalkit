"""Tests for scripts/voice.py (stdlib only; the 'say' tests run on macOS only)."""
import io
import json
import os
import platform
import subprocess
import threading
import wave
from http.server import BaseHTTPRequestHandler, HTTPServer
import sys
import tempfile
import unittest
from pathlib import Path

VOICE = Path(__file__).resolve().parents[1] / "skills/chalkit/scripts/voice.py"


def run(*args, env=None):
    return subprocess.run([sys.executable, str(VOICE), *args], capture_output=True, text=True,
                          env={**os.environ, **(env or {})})


def silent_wav(seconds=2.0, rate=24000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(b"\x00\x00" * int(seconds * rate))
    return buf.getvalue()


class FakeHiggs(BaseHTTPRequestHandler):
    """Mimics vLLM-Omni's /v1/models and /v1/audio/speech; records request bodies."""
    requests = []

    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200 if self.path == "/v1/models" else 404); self.end_headers()
        self.wfile.write(b'{"data": []}')

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FakeHiggs.requests.append(body)
        audio = silent_wav(2.0)
        self.send_response(200); self.send_header("Content-Type", "audio/wav")
        self.send_header("Content-Length", str(len(audio))); self.end_headers()
        self.wfile.write(audio)


class TestVoice(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def write(self, beats):
        p = self.tmp / "narration.json"
        p.write_text(json.dumps(beats))
        return p

    def test_detect_lists_none(self):
        out = run("detect")
        self.assertEqual(out.returncode, 0, out.stderr)
        providers = [p["provider"] for p in json.loads(out.stdout)["providers"]]
        self.assertIn("none", providers)

    def test_none_estimates_durations_with_minimum(self):
        p = self.write([{"id": "a", "text": "one two three four five six seven eight nine ten"},
                        {"id": "b", "text": "Hi."}])
        out = run("render", str(p), "--provider", "none", "--wpm", "150")
        self.assertEqual(out.returncode, 0, out.stderr)
        beats = json.loads((self.tmp / "timings.json").read_text())["beats"]
        self.assertAlmostEqual(beats["a"]["duration"], 4.0, places=2)
        self.assertEqual(beats["b"]["duration"], 1.5)        # MIN_BEAT
        self.assertIsNone(beats["a"]["audio"])

    def test_rejects_duplicate_ids(self):
        p = self.write([{"id": "a", "text": "x"}, {"id": "a", "text": "y"}])
        out = run("render", str(p), "--provider", "none")
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("duplicate id", out.stderr)

    def test_rejects_empty_text(self):
        p = self.write([{"id": "a", "text": "  "}])
        out = run("render", str(p), "--provider", "none")
        self.assertNotEqual(out.returncode, 0)

    def test_rejects_unavailable_provider(self):
        p = self.write([{"id": "a", "text": "hello"}])
        if platform.system() == "Darwin":
            self.skipTest("say is available on macOS")
        out = run("render", str(p), "--provider", "say")
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("not available", out.stderr)

    @unittest.skipUnless(platform.system() == "Darwin", "macOS only")
    def test_say_records_and_caches(self):
        p = self.write([{"id": "a", "text": "Hello there.", "say_as": "Hello there"}])
        first = run("render", str(p), "--provider", "say")
        self.assertEqual(first.returncode, 0, first.stderr)
        beats = json.loads((self.tmp / "timings.json").read_text())["beats"]
        self.assertTrue((self.tmp / beats["a"]["audio"]).exists())
        self.assertGreater(beats["a"]["duration"], 0.5)
        second = run("render", str(p), "--provider", "say")
        self.assertNotIn("  a:", second.stdout)            # cached, not re-recorded


class TestHiggsProvider(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), FakeHiggs)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.env = {"CHALKIT_HIGGS_URL": f"http://127.0.0.1:{cls.server.server_port}"}

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        FakeHiggs.requests.clear()
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "narration.json").write_text(json.dumps([
            {"id": "a", "text": "First line of the narration here."},
            {"id": "b", "text": "Second line, voiced separately."}]))
        self.ref = self.tmp / "narrator.wav"
        self.ref.write_bytes(silent_wav(1.0))
        self.ref.with_suffix(".txt").write_text("This is the narrator.")

    def test_detect_sees_server(self):
        out = run("detect", env=self.env)
        self.assertIn("higgs", [p["provider"] for p in json.loads(out.stdout)["providers"]])

    def test_requires_reference_clip(self):
        out = run("render", str(self.tmp / "narration.json"), "--provider", "higgs", env=self.env)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("reference clip", out.stderr)
        self.assertEqual(FakeHiggs.requests, [])

    def test_requires_transcript(self):
        self.ref.with_suffix(".txt").unlink()
        out = run("render", str(self.tmp / "narration.json"), "--provider", "higgs",
                  "--voice", str(self.ref), env=self.env)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("transcript", out.stderr)

    def test_every_line_uses_the_same_reference(self):
        out = run("render", str(self.tmp / "narration.json"), "--provider", "higgs",
                  "--voice", str(self.ref), "--no-normalize", env=self.env)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(len(FakeHiggs.requests), 2)
        refs = {(r["ref_audio"], r["ref_text"], r["seed"]) for r in FakeHiggs.requests}
        self.assertEqual(len(refs), 1)                                 # identical for every line
        self.assertTrue(FakeHiggs.requests[0]["ref_audio"].startswith("data:audio/wav;base64,"))
        beats = json.loads((self.tmp / "timings.json").read_text())["beats"]
        self.assertAlmostEqual(beats["a"]["duration"], 2.0, places=2)

    def test_changing_the_reference_rerecords(self):
        args = ["render", str(self.tmp / "narration.json"), "--provider", "higgs",
                "--voice", str(self.ref), "--no-normalize"]
        run(*args, env=self.env); FakeHiggs.requests.clear()
        run(*args, env=self.env)
        self.assertEqual(FakeHiggs.requests, [])                       # cached
        self.ref.with_suffix(".txt").write_text("A different narrator.")
        run(*args, env=self.env)
        self.assertEqual(len(FakeHiggs.requests), 2)                   # new voice: all lines redone


if __name__ == "__main__":
    unittest.main()
