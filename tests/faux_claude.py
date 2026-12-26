# OS XIII — un faux Claude Code, pour les essais : mêmes options, mêmes lignes en sortie, même relais d'outils (MCP), devant tests/faux_anthropic.py. Garde ses fils comme le vrai.
# Application développée par Matthieu Lamotte.
import json, os, re, subprocess, sys, urllib.error, urllib.request, uuid
sys.stdin.reconfigure(encoding="utf-8"); sys.stdout.reconfigure(encoding="utf-8")
a = sys.argv[1:]; val = lambda n, d="": a[a.index(n) + 1] if n in a else d; dire = lambda **k: print(json.dumps(k), flush=True)
fil = val("--resume") or val("--session-id") or str(uuid.uuid4()); F = os.path.join(os.path.expanduser("~"), ".claude", "projects", re.sub(r"\W", "-", os.getcwd()), fil + ".jsonl")
if "--resume" in a and not os.path.exists(F): print("No conversation found with session ID: " + fil, file=sys.stderr); sys.exit(1)
M = [json.loads(l) for l in open(F)] if os.path.exists(F) else []
c = json.load(open(val("--mcp-config")))["mcpServers"]["gustave"]; p = subprocess.Popen([c["command"], *c["args"]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=dict(os.environ, **c["env"])); n = [0]
def mcp(m, **k):
    n[0] += 1; p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": n[0], "method": m, "params": k}) + "\n"); p.stdin.flush(); return json.loads(p.stdout.readline())["result"]
mcp("initialize", protocolVersion="2025-06-18"); T = [{"name": "mcp__gustave__" + t["name"], "input_schema": t["inputSchema"]} for t in mcp("tools/list")["tools"]] + [{"name": x, "input_schema": {}} for x in val("--tools").split(",") if x]
def garder():
    if "--no-session-persistence" not in a: os.makedirs(os.path.dirname(F), exist_ok=True); open(F + "~", "w").write("\n".join(map(json.dumps, M))); os.replace(F + "~", F)
def lignes():
    """Avec --input-format stream-json, une question par ligne et le programme reste ouvert, comme le vrai."""
    if val("--input-format") != "stream-json": yield sys.stdin.read(); return
    for l in sys.stdin:
        if l.strip(): yield json.loads(l)["message"]["content"]
for q in lignes():
    dire(type="system", subtype="init", apiKeySource="none", session_id=fil); M.append({"role": "user", "content": q})
    while True:
        garder()
        r = urllib.request.Request(os.environ["ANTHROPIC_BASE_URL"] + "/v1/messages", json.dumps({"model": val("--model"), "messages": M, "tools": T}).encode(), {"Content-Type": "application/json"})
        try:
            x = urllib.request.urlopen(r); m = json.load(x); h = lambda k: float(x.headers["anthropic-ratelimit-unified-" + k])
            dire(type="rate_limit_event", rate_limit_info={"status": "allowed", "resetsAt": h("reset"), "rateLimitType": "five_hour", "unifiedWindows": {n: {"utilization": h(k + "-utilization"), "resetsAt": h(k + "-reset")} for n, k in (("five_hour", "5h"), ("seven_day", "7d"))}})
        except urllib.error.HTTPError as e:
            dire(type="rate_limit_event", rate_limit_info={"status": e.headers.get("anthropic-ratelimit-unified-status"), "resetsAt": int(e.headers.get("anthropic-ratelimit-unified-reset"))}); dire(type="result", is_error=True, result="You've hit your limit"); break
        B = m["content"]; M.append({"role": "assistant", "content": B})
        for b in B:
            if b["type"] == "text": dire(type="stream_event", event={"type": "message_start"}); dire(type="stream_event", event={"type": "content_block_delta", "delta": {"type": "text_delta", "text": b["text"]}})
            dire(type="assistant", message={"content": [b]})
        O = [b for b in B if b["type"] == "tool_use"]
        if not O: dire(type="result", is_error=False, result="\n".join(b["text"] for b in B)); break
        R = []
        for b in O:
            i = b["input"]
            if b["name"].startswith("mcp__gustave__"): x = mcp("tools/call", name=b["name"][14:], arguments=i); R.append({"type": "tool_result", "tool_use_id": b["id"], "content": x["content"]}); continue
            if b["name"] == "Edit": t = open(i["file_path"]).read(); open(i["file_path"], "w").write(t.replace(i["old_string"], i["new_string"]))
            R.append({"type": "tool_result", "tool_use_id": b["id"], "content": open(i["file_path"]).read()})
        M.append({"role": "user", "content": R})
    garder()
p.stdin.close(); p.wait(5)
