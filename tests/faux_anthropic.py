# OS XIII — un faux serveur d'Anthropic, pour essayer Claude Code (le vrai, ou tests/faux_claude.py) sans compte et sans rien envoyer.
# SCENARIO : les tours à jouer, dans l'ordre. Un texte, une liste de textes et d'appels d'outils, ou (code, genre, message) pour une erreur. RECU : ce qui a été reçu.
# Application développée par Matthieu Lamotte.
import http.server, json, sys, threading, time
RECU = []; SCENARIO = []
def evts(blocs, stop):
    yield "message_start", {"type": "message_start", "message": {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6", "content": [], "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 10, "output_tokens": 1, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}}}
    for i, b in enumerate(blocs):
        if b["type"] == "text":
            yield "content_block_start", {"type": "content_block_start", "index": i, "content_block": {"type": "text", "text": ""}}
            yield "content_block_delta", {"type": "content_block_delta", "index": i, "delta": {"type": "text_delta", "text": b["text"]}}
        else:
            yield "content_block_start", {"type": "content_block_start", "index": i, "content_block": {"type": "tool_use", "id": b["id"], "name": b["name"], "input": {}}}
            yield "content_block_delta", {"type": "content_block_delta", "index": i, "delta": {"type": "input_json_delta", "partial_json": json.dumps(b["input"])}}
        yield "content_block_stop", {"type": "content_block_stop", "index": i}
    yield "message_delta", {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": 20}}
    yield "message_stop", {"type": "message_stop"}
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def rendre(self, code, d):
        b = json.dumps(d).encode(); self.send_response(code); [self.send_header("anthropic-ratelimit-unified-" + k, v) for k, v in jauge().items()]; self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self.rendre(404, {})
    def do_POST(self):
        c = self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0)
        try: c = json.loads(c)
        except ValueError: c = {}
        if "/v1/messages" not in self.path or "count_tokens" in self.path: return self.rendre(200, {"input_tokens": 5})
        principal = bool(c.get("tools")); RECU.append(dict(c, _chemin=self.path, _tete=dict(self.headers)))
        x = SCENARIO.pop(0) if principal and SCENARIO else "ok"
        if isinstance(x, tuple):
            b = json.dumps({"type": "error", "error": {"type": x[1], "message": x[2]}}).encode(); self.send_response(x[0]); r = str(int(time.time() + 7200))
            for k, v in {"Content-Type": "application/json", "Content-Length": str(len(b)), "anthropic-ratelimit-unified-status": "rejected", "anthropic-ratelimit-unified-reset": r, "anthropic-ratelimit-unified-representative-claim": "five_hour", "anthropic-ratelimit-unified-5h-status": "rejected", "anthropic-ratelimit-unified-5h-reset": r, "anthropic-ratelimit-unified-5h-utilization": "1", "anthropic-ratelimit-unified-overage-status": "rejected", "anthropic-ratelimit-unified-overage-disabled-reason": "org_level_disabled"}.items(): self.send_header(k, v)
            self.end_headers(); return self.wfile.write(b)
        if callable(x): x = x(c)
        L = x if isinstance(x, list) else [x]; B = [{"type": "text", "text": y} if isinstance(y, str) else dict(y, type="tool_use", id="toolu_%d_%d" % (len(RECU), k)) for k, y in enumerate(L)]
        stop = "tool_use" if any(b["type"] == "tool_use" for b in B) else "end_turn"
        if not c.get("stream"): return self.rendre(200, {"id": "msg_1", "type": "message", "role": "assistant", "model": c.get("model"), "content": B, "stop_reason": stop, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}})
        b = "".join("event: %s\ndata: %s\n\n" % (n, json.dumps(d)) for n, d in evts(B, stop)).encode(); self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.send_header("Content-Length", str(len(b))); [self.send_header("anthropic-ratelimit-unified-" + k, v) for k, v in jauge().items()]; self.end_headers(); self.wfile.write(b)
JAUGE = [.34, .12]                                                     # la part consommée de la session et de la semaine, annoncée comme le fait Anthropic
def jauge(): n = int(time.time()); return {"status": "allowed", "reset": str(n + 9000), "representative-claim": "five_hour", "5h-status": "allowed", "5h-reset": str(n + 9000), "5h-utilization": str(JAUGE[0]), "7d-status": "allowed", "7d-reset": str(n + 400000), "7d-utilization": str(JAUGE[1])}
def lancer(): s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start(); return "http://127.0.0.1:%d" % s.server_port
