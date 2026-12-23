"""Exercise the real launcher, preflight and chat with a loopback Ollama stub."""
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from app_stdlib import DEFAULT_MODEL, ollama_url
from app import make_chat

with patch.dict(os.environ, {}, clear=True):
    assert ollama_url() == "http://127.0.0.1:11434"
    os.environ["OLLAMA_URL"] = "http://localhost:11435/"
    assert ollama_url() == "http://localhost:11435"
    os.environ["OLLAMA_HOST"] = "localhost:9999"
    assert ollama_url() == "http://localhost:9999"
    assert ollama_url("https://example.org/") == "https://example.org"
assert DEFAULT_MODEL == "zhenlm-140m-sft-v2e-30b-q8"


class Stub(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        assert self.path == "/api/tags"
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"models":[{"name":"test:latest"}]}')

    def do_POST(self):
        assert self.path == "/api/chat"
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert payload["model"] == "test" and payload["messages"] == [{"role": "user", "content": "hi"}]
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"message":{"content":"hello"}}')


with ThreadingHTTPServer(("127.0.0.1", 0), Stub) as server:
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    env = dict(os.environ, PYTHON=sys.executable, PORT="0", BIND="127.0.0.1",
               OLLAMA_HOST=f"127.0.0.1:{server.server_port}", OLLAMA_URL="http://127.0.0.1:1",
               MODEL="test", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
    cmd = ["bash", "scripts/run_demo.sh"]
    with patch.dict(os.environ, env):
        assert make_chat(ollama_url(), "test", 0.3, 0.9, 32)("hi", []) == "hello"
    with subprocess.Popen(cmd, env=env, cwd=ROOT, text=True, stdout=subprocess.PIPE) as process:
        try:
            url = process.stdout.readline().split()[1]
            assert json.load(urlopen(url + "/health", timeout=5)) == {"ok": True}
            req = Request(url + "/api/chat", data=b'{"message":"hi"}')
            assert json.load(urlopen(req, timeout=5)) == {"answer": "hello"}
        finally:
            process.terminate()
            process.wait(timeout=5)
    result = subprocess.run(cmd, env={**env, "MODEL": "missing"}, cwd=ROOT, text=True,
                            capture_output=True, timeout=5)
    assert result.returncode != 0 and "missing" in result.stderr
    server.shutdown()
    thread.join()
print("OK demo: host selection, preflight, model override, health and chat")
