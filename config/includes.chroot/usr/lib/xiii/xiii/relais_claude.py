# OS XIII — le fil entre Claude Code et les outils de GUSTAVE. Lancé par Claude Code, il ne fait que transmettre : il ne sait rien faire lui-même.
# Claude lui parle par l'entrée et la sortie (protocole MCP) ; il passe chaque demande à la conversation en cours (avec_claude.py), qui décide, demande l'accord et répond.
# Le numéro de porte et le mot de passe du moment viennent de l'environnement ; tous deux s'éteignent avec la réponse.
# Application développée par Matthieu Lamotte.
import json, os, socket, sys, threading

def transmettre(m, p):
    porte, _s, jeton = os.environ["GUSTAVE_RELAIS"].partition(":")
    with socket.create_connection(("127.0.0.1", int(porte)), 20) as s:
        s.settimeout(None); s.sendall(json.dumps({"jeton": jeton, "m": m, "p": p}).encode() + b"\n")
        with s.makefile("rb") as f: return json.loads(f.readline())

def main():
    ecrire = threading.Lock()
    def dire(d):
        with ecrire: sys.stdout.buffer.write(json.dumps(d).encode() + b"\n"); sys.stdout.buffer.flush()
    def traiter(i, m, p):
        try:
            if m == "initialize": r = {"protocolVersion": p.get("protocolVersion") or "2025-06-18", "capabilities": {"tools": {}}, "serverInfo": {"name": "gustave", "version": "1"}}
            elif m == "ping": r = {}
            elif m in ("tools/list", "tools/call"): r = transmettre(m, p)
            else: return dire({"jsonrpc": "2.0", "id": i, "error": {"code": -32601, "message": "Inconnu : %s" % m}})
        except (OSError, ValueError, KeyError) as e: return dire({"jsonrpc": "2.0", "id": i, "error": {"code": -32000, "message": "GUSTAVE ne répond plus (%s)" % e}})
        dire({"jsonrpc": "2.0", "id": i, "result": r})
    for l in sys.stdin.buffer:
        try: d = json.loads(l)
        except ValueError: continue
        if isinstance(d, dict) and d.get("id") is not None and d.get("method"): threading.Thread(target=traiter, args=(d["id"], d["method"], d.get("params") or {}), daemon=True).start()
if __name__ == "__main__": main()
