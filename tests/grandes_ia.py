#!/usr/bin/env python3
# OS XIII — les vrais programmes officiels des autres IA (Claude, Gemini, ChatGPT, Grok, Copilot) sur une machine neuve : GUSTAVE les pose, voit qu'aucun compte n'est relié, ouvre leur connexion officielle sans terminal,
# et lit la réponse de Grok et de Copilot face à un faux serveur local. Aucun compte n'est utilisé. Télécharge plusieurs centaines de Mo : passe dans grandes-ia.yml, pas sur le PC de la personne.
#   python3 tests/grandes_ia.py poser          tout, y compris l'installation
#   python3 tests/grandes_ia.py                 seulement ce qui se vérifie sans rien télécharger
# Application développée par Matthieu Lamotte.
import http.server, json, os, subprocess, sys, threading, time
if not hasattr(os, "killpg"): os.killpg = lambda p, s: subprocess.run(["taskkill", "/T", "/F", "/PID", str(p)], capture_output=True)          # l'application le fait dans compat/
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii"); sys.path.insert(0, R); sys.dont_write_bytecode = True
try: import gi
except ImportError:                                                  # Windows et Mac n'ont pas GTK : rien ici ne s'en sert
    from unittest import mock; gi = mock.MagicMock(); sys.modules.update({"gi": gi, "gi.repository": gi.repository})
try: import fcntl
except ImportError: from unittest import mock; sys.modules["fcntl"] = mock.MagicMock()
from xiii import renfort as RF
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Comptes d'IA : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)

# --- sans rien télécharger : ce que disent vraiment les programmes (relevé le 26/12 sur des machines neuves)
def lue(k, t):
    """Une connexion qui a reçu ce texte."""
    c = RF.Connexion.__new__(RF.Connexion); c.k, c.fini, c.url, c.etat, c.dit, c.texte, c.veut, c.montre = k, None, "", "ouvre", "", "", k == "claude", ""; c._ouvrir = lambda: ouvertes.append(k); c._attendre = lambda: None
    r, w = os.pipe(); os.write(w, t.encode()); os.close(w)
    class P: stdout = os.fdopen(r, "rb")
    c.p = P; c._lire(); return c
ouvertes = []
G1 = "Browser sign-in isn't available here (no graphical display available); switching to manual code entry.\n\nOpen this URL in a browser to sign in with Google:\n\n  https://accounts.google.com/o/oauth2/auth?access_type=offline&client_id=1.apps.googleusercontent.com&state=x\n\nPaste the authorization code (or full callback URL) and press Enter:\n"
G2 = "Opening your browser to sign in with Google...\nIf the browser doesn't open automatically, visit:\n\n  https://accounts.google.com/o/oauth2/auth?access_type=offline&redirect_uri=http%3A%2F%2Flocalhost%3A36397%2Fauth%2Fcallback\n\nWaiting for sign-in to complete...\n"
c = lue("gemini", G1); dire(c.etat == "attend" and c.veut and ouvertes == ["gemini"] and c.url.startswith("https://accounts.google.com/"), "Gemini sans écran connu : la page s'ouvre quand même, et le code se colle dans GUSTAVE", (c.etat, c.veut, ouvertes))
c = lue("gemini", G2); dire(c.etat == "attend" and not c.veut and ouvertes == ["gemini"], "Gemini ouvre sa page lui-même : rien à coller, pas de deuxième page", (c.veut, ouvertes))
c = lue("grok", "\nTo sign in, open this URL in your browser:\n\n  https://accounts.x.ai/oauth2/device?user_code=7REC-94NT\n\nConfirm this code in your browser:\n\n  7REC-94NT\n\nWaiting for authorization...\n"); dire(c.montre == "7REC-94NT" and c.url.endswith("7REC-94NT") and not c.veut, "Grok : le code à confirmer s'affiche", (c.montre, c.url))
c = lue("copilot", "To authenticate, visit https://github.com/login/device and enter code C423-2740\nWaiting for authorization...\n"); dire(c.montre == "C423-2740" and c.url == "https://github.com/login/device", "Copilot : le code à recopier s'affiche", (c.montre, c.url))
c = lue("kiro", "\nConfirm the following code in the browser\nCode: PDMC-NXQD\n\nOpen this URL: https://view.awsapps.com/start/#/device?user_code=PDMC-NXQD\n"); dire(c.montre == "PDMC-NXQD" and c.url.endswith("PDMC-NXQD"), "Kiro : le code à confirmer s'affiche", (c.montre, c.url))
c = lue("copilot", "visit https://github.com/faux/depot and enter code C423-2740\n"); dire(c.url == "", "une adresse qui n'est pas la page de connexion n'est jamais ouverte", c.url)
c = lue("gemini", G1)
class E:
    def __init__(s): s.t = b""
    def write(s, b): s.t += b
    def flush(s): pass
c.p.stdin = E(); dire(c.code("https://antigravity.google/oauth-callback?code=4/0Abc%2F-_&state=x") and c.p.stdin.t.endswith(b"state=x\n") and not lue("gemini", G2).code("4/0Abc") , "l'adresse entière de la page se colle aussi")
c = lue("gemini", G1); c.p.stdin = E(); dire(not c.code("4/0A; rm -rf ~") and not c.code("a\nb"), "un texte qui n'est pas un code est refusé")
dire("ne sert qu'une fois" in c._pourquoi('Error: token exchange failed: oauth2: "invalid_grant" "Bad Request"'), "un code périmé s'explique")
s = RF._commande("grok", "grok", False, projet="/x/q.txt")[0]; dire(s[s.index("--tools") + 1] == "web_search" and "dontAsk" in s and "/x/q.txt" in s, "Grok n'a que la recherche web, et la question n'est pas dans ses arguments")
s = RF._commande("copilot", "copilot", False)[0]; dire("--available-tools=web_fetch" in s and "--disable-builtin-mcps" in s and not any("allow-all" in x for x in s), "Copilot n'a ni commande ni fichier")
os.environ.update(XAI_API_KEY="x", GITHUB_TOKEN="x", GEMINI_API_KEY="x", COPILOT_PROVIDER_API_KEY="x"); dire("XAI_API_KEY" not in RF._env("grok") and "GITHUB_TOKEN" not in RF._env("copilot") and "COPILOT_PROVIDER_API_KEY" not in RF._env("copilot") and "GEMINI_API_KEY" not in RF._env("gemini"), "une clé payante posée sur ce PC ne passe jamais devant le compte")
for v in ("XAI_API_KEY", "GITHUB_TOKEN", "GH_TOKEN", "GEMINI_API_KEY", "COPILOT_PROVIDER_API_KEY"): os.environ.pop(v, None)
dire("Il dit : « [ERROR] Unknown parameter" in RF._manque("Usage\n[ERROR] Unknown parameter: --skip-aliases\n"), "si l'installateur refuse, GUSTAVE dit pourquoi")
if "poser" not in sys.argv: print("%d raté(s)" % len(rates)); sys.exit(min(len(rates), 9))

# --- les vrais programmes
T = ["Bon", "jour ", "Matthieu."]; vus = []
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(s, *a): pass
    def rendre(s, b, t="application/json"): s.send_response(200); s.send_header("Content-Type", t); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s): s.rendre(json.dumps({"object": "list", "data": [{"id": "grok-4.6", "object": "model", "created": 1, "owned_by": "x"}]}).encode())
    def do_POST(s):
        try: d = json.loads(s.rfile.read(int(s.headers.get("Content-Length") or 0)))
        except ValueError: d = {}
        o = [x.get("name") or (x.get("function") or {}).get("name") or x.get("type") for x in d.get("tools") or []]; vus.append((s.path, o, json.dumps(d, ensure_ascii=False)))
        if "responses" in s.path:
            b = {"id": "r1", "object": "response", "created_at": 1, "model": d.get("model"), "output": [], "parallel_tool_calls": True, "tool_choice": "auto", "tools": []}; f = {"id": "m1", "type": "message", "role": "assistant", "status": "completed", "content": [{"type": "output_text", "text": "".join(T), "annotations": []}]}
            E = [("response.created", {"response": dict(b, status="in_progress")}), ("response.output_item.added", {"output_index": 0, "item": dict(f, status="in_progress", content=[])}), ("response.content_part.added", {"item_id": "m1", "output_index": 0, "content_index": 0, "part": {"type": "output_text", "text": "", "annotations": []}})]
            E += [("response.output_text.delta", {"item_id": "m1", "output_index": 0, "content_index": 0, "delta": x, "logprobs": []}) for x in T] + [("response.output_text.done", {"item_id": "m1", "output_index": 0, "content_index": 0, "text": "".join(T), "logprobs": []}), ("response.content_part.done", {"item_id": "m1", "output_index": 0, "content_index": 0, "part": f["content"][0]}), ("response.output_item.done", {"output_index": 0, "item": f})]
            E += [("response.completed", {"response": dict(b, status="completed", output=[f], usage={"input_tokens": 5, "output_tokens": 3, "total_tokens": 8, "input_tokens_details": {"cached_tokens": 0}, "output_tokens_details": {"reasoning_tokens": 0}})})]
            return s.rendre("".join("event: %s\ndata: %s\n\n" % (n, json.dumps(dict(x, type=n, sequence_number=i))) for i, (n, x) in enumerate(E)).encode(), "text/event-stream")
        C = [{"choices": [{"index": 0, "delta": {"role": "assistant", "content": x}, "finish_reason": None}]} for x in T] + [{"choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 5, "completion_tokens": 3, "total_tokens": 8}}]
        s.rendre(("".join("data: %s\n\n" % json.dumps(dict(x, id="c", object="chat.completion.chunk", created=1, model="faux")) for x in C) + "data: [DONE]\n\n").encode(), "text/event-stream")
F = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=F.serve_forever, daemon=True).start(); base = "http://127.0.0.1:%d/v1" % F.server_port
for k, (nom, _e, _c, prog) in RF.IA.items():
    t = time.time(); r = RF.installer(k); r or RF._reveiller(k); dire(not r and RF.programme(k), "%s : %s s'installe tout seul (%d s)" % (nom, prog, time.time() - t), r)
    if not RF.programme(k): continue
    if k == "opencode":                                              # il marche sans compte : on lui parle vraiment, devant le faux serveur
        x = RF.compte(k); dire(x[0] and len(RF.modeles(k)) > 1, "OpenCode : ses modèles gratuits sont là (%d)" % len(RF.modeles(k)), x); RF.ESSAI = True; RF.ESSAI_CONFIG = {"provider": {"faux": {"npm": "@ai-sdk/openai-compatible", "options": {"baseURL": base, "apiKey": "x"}, "models": {"m": {}}}}, "model": "faux/m", "small_model": "faux/m"}; L = []; vus.clear(); t = time.time()
        try: r = RF.echanger(k, "Dis bonjour à l'équipe.", L.append)
        except RF.Pas as e: r = "Pas : %s" % e
        dire(r == "Bonjour Matthieu." and len(L) > 1, "OpenCode : la réponse est lue au fil de l'eau, par ACP (%.1f s)" % (time.time() - t), (r, L)); dire(vus and not {"bash", "edit", "write", "patch"} & {o for v in vus for o in v[1]}, "OpenCode : ni commande ni écriture", [v[1] for v in vus]); RF.ESSAI = False; continue
    x = RF.compte(k); dire(x == (False, "Pas encore connecté"), "%s : GUSTAVE voit qu'aucun compte n'est relié" % nom, x)
    if x[1] != "Pas encore connecté" or "--dire" in sys.argv:           # ce que ce programme sait répondre sur cette machine
        for a_ in (["--version"], ["--help"], ["models"]): print("   vu :", a_, RF._demander([RF.programme(k)] + a_, k, 12), flush=True)
        print("   vu :", [os.path.join(c, f_) for c, _d, F_ in os.walk(os.path.expanduser("~/." + k)) for f_ in F_][:30], flush=True)
    RF.Connexion._ouvrir = lambda s: None; c = RF.Connexion(k); t = time.time()
    while c.etat == "ouvre" and time.time() - t < 40: time.sleep(.3)
    time.sleep(1); dire(c.etat == "attend" and c.url.startswith("https://"), "%s : la page officielle est prête (%s%s)" % (nom, c.url.split("?")[0], ", code à confirmer" if c.montre else ", code à coller" if c.veut else ""), (c.etat, c.dit, c.texte[-600:]))
    if k in RF.APPAREIL: dire(bool(c.montre), "%s : son code est lu" % nom, c.texte[-600:])
    if k == "gemini" and c.veut: c.code("4/0AbcDEF_faux"); t = time.time(); [time.sleep(.3) for _ in range(100) if c.etat not in ("rate", "fini")]; dire(c.etat == "rate" and "ne sert qu'une fois" in c.dit, "Gemini : un code faux est refusé par Google, et GUSTAVE dit quoi faire", (c.etat, c.dit))
    c.annuler()
    if k not in ("grok", "copilot"): continue
    RF.ESSAI = True; os.environ.update({"XAI_API_KEY": "xai-faux", "GROK_XAI_API_BASE_URL": base} if k == "grok" else {"COPILOT_PROVIDER_BASE_URL": base, "COPILOT_PROVIDER_API_KEY": "x", "COPILOT_PROVIDER_TYPE": "openai", "COPILOT_MODEL": "faux"}); L = []; vus.clear(); t = time.time()
    try: r = RF.echanger(k, "Dis bonjour à l'équipe.", L.append)
    except RF.Pas as e: r = "Pas : %s" % e
    dire(r == "Bonjour Matthieu." and len(L) > 1, "%s : la réponse est lue au fil de l'eau (%.1f s)" % (nom, time.time() - t), (r, L)); q = [v for v in vus if "Dis bonjour à l'équipe." in v[2] and "session_title" not in v[1]]
    dire(q and not {"run_terminal_command", "read_file", "write", "bash", "edit", "view", "create", "search_replace"} & {o for v in q for o in v[1]}, "%s : aucun outil de fichier ni de commande (%s)" % (nom, ", ".join(q[-1][1]) if q else "?"), [v[1] for v in vus]); dire(any("tutoyant" in v[2] or "français" in v[2] for v in q), "%s : la consigne de GUSTAVE est bien donnée" % nom)
    RF.ESSAI = False; [os.environ.pop(v, None) for v in ("XAI_API_KEY", "GROK_XAI_API_BASE_URL", "COPILOT_PROVIDER_BASE_URL", "COPILOT_PROVIDER_API_KEY", "COPILOT_PROVIDER_TYPE", "COPILOT_MODEL")]
print("%d raté(s)" % len(rates)); sys.stdout.flush(); os._exit(min(len(rates), 9))
