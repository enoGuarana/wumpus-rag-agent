"""Real SDK + local HTTP fixture. Never calls an external model."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from src.agents.rag_agent import RAGAgent
from src.core.environment import Percept


def test_openai_sdk_against_local_fixture(monkeypatch):
    pytest.importorskip("openai")
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append(
                (self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            )
            payload = json.dumps(
                {
                    "id": "fixture-1",
                    "object": "chat.completion",
                    "created": 0,
                    "model": "fixture-model",
                    "choices": [
                        {
                            "index": 0,
                            "message": {"role": "assistant", "content": "GRAB"},
                            "finish_reason": "stop",
                        }
                    ],
                    "usage": {"prompt_tokens": 20, "completion_tokens": 1, "total_tokens": 21},
                }
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    monkeypatch.setenv("OPENAI_API_KEY", "local-fixture-key")
    try:
        agent = RAGAgent(
            model="fixture-model", base_url=f"http://127.0.0.1:{server.server_port}/v1"
        )
        try:
            assert agent.act(Percept(glitter=True)) == "GRAB"
            assert agent.tokens == 21
            assert requests[0][0] == "/v1/chat/completions"
            prompt = json.loads(requests[0][1]["messages"][0]["content"])
            assert prompt["context"][0]["id"] == "gold"
        finally:
            agent.client.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
