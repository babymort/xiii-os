# OS XIII — parler à n'importe quel agent qui comprend le protocole ACP (T13) : OpenCode, Kiro, et ceux qui viendront. Une question part, la réponse arrive au fil de l'eau.
# L'agent travaille dans un dossier vide et n'a rien d'autre : ni fichiers, ni terminal, ni outils de GUSTAVE. S'il demande la permission de faire quelque chose, c'est non.
#   echanger(cmd, question, env, flux, arret, ou, images)  Application développée par Matthieu Lamotte.
import base64, json, subprocess, tempfile, threading, time
SILENCE = 180
class Rate(Exception):
    """L'agent n'a pas répondu : ce qu'il a dit."""

def echanger(cmd, question, env, ou, flux=None, arret=None, prise=None, silence=SILENCE, images=()):
    err = tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace"); p = subprocess.Popen(cmd, cwd=ou, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err, text=True, encoding="utf-8", errors="replace", start_new_session=True, env=env); P = prise(p); vu = [time.time()]; fini = threading.Event(); muet = []
    if arret is not None:
        arret.prise = P
        if arret.is_set(): P.shutdown()
    def veiller():
        while not fini.wait(2):
            if time.time() - vu[0] > silence: muet.append(1); P.shutdown(); return
    threading.Thread(target=veiller, daemon=True).start()
    def dire(**k):
        try: p.stdin.write(json.dumps(dict({"jsonrpc": "2.0"}, **k), ensure_ascii=False) + "\n"); p.stdin.flush()
        except OSError: pass
    texte, fin, voit = "", None, False
    try:
        dire(id=1, method="initialize", params={"protocolVersion": 1, "clientCapabilities": {"fs": {"readTextFile": False, "writeTextFile": False}, "terminal": False}, "clientInfo": {"name": "gustave", "title": "GUSTAVE", "version": "1"}})
        for l in p.stdout:
            vu[0] = time.time()
            try: m = json.loads(l)
            except ValueError: continue
            if not isinstance(m, dict): continue
            q, i = m.get("method"), m.get("id")
            if q == "session/update":
                u = (m.get("params") or {}).get("update") or {}; c = u.get("content") if isinstance(u.get("content"), dict) else {}
                if u.get("sessionUpdate") == "agent_message_chunk" and c.get("type") == "text": texte += str(c.get("text") or ""); flux and flux(texte)
                elif u.get("sessionUpdate") == "tool_call": texte = ""          # ce qui précède n'était qu'une annonce
            elif q == "session/request_permission":
                o = next((x["optionId"] for g in ("reject_once", "reject_always") for x in (m.get("params") or {}).get("options") or [] if x.get("kind") == g), None); dire(id=i, result={"outcome": {"outcome": "selected", "optionId": o} if o else {"outcome": "cancelled"}})
            elif q and i is not None: dire(id=i, error={"code": -32601, "message": "Pas disponible ici"})
            elif i in (1, 2, 3) and m.get("error"): raise Rate(str((m["error"] or {}).get("message") or m["error"])[:400])
            elif i == 1: voit = bool((((m.get("result") or {}).get("agentCapabilities") or {}).get("promptCapabilities") or {}).get("image")); dire(id=2, method="session/new", params={"cwd": ou, "mcpServers": []})
            elif i == 2: dire(id=3, method="session/prompt", params={"sessionId": m["result"]["sessionId"], "prompt": ([{"type": "image", "mimeType": g, "data": base64.b64encode(b).decode()} for g, b in images] if voit else []) + [{"type": "text", "text": question + ("" if voit or not images else "\n[Cette IA ne reçoit pas les images. Dis-le si la réponse en dépend.]")}]})
            elif i == 3: fin = (m.get("result") or {}).get("stopReason") or "end_turn"; break
    finally:
        fini.set(); P.shutdown()
        try: p.wait(5)
        except subprocess.TimeoutExpired: p.kill(); p.wait()
        try: p.stdin.close()
        except OSError: pass
        p.stdout.close(); err.seek(0); e = err.read()[-600:]; err.close()
    if arret is not None and arret.is_set(): return ""
    if muet: raise Rate("silence")
    if not fin or not texte.strip(): raise Rate("refus" if fin == "refusal" else e or "sans réponse")
    return texte.strip()
