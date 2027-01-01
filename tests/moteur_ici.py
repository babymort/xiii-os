#!/usr/bin/env python3
# OS XIII — un moteur installé à côté de GUSTAVE sur ce PC (moteur_ici.py) : trouvé, essayé, employé, perdu, repris. Les moteurs sont joués par de petits serveurs qui parlent comme Strata, Ollama et LM Studio.
#   python3 tests/moteur_ici.py [--vues=dossier]          sans Playwright, la partie page est sautée
# Application développée par Matthieu Lamotte.
import http.server, json, os, sys, tempfile, threading, time
vues = next((a for a in sys.argv[1:] if a.startswith("--vues=")), "")[7:]
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright")); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_RUNTIME_DIR")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--") and os.path.isdir(os.path.join(a, "xiii")) or a.endswith(("compat", "windows"))] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H); H = os.path.expanduser("~")
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
from xiii import config
P_ = next((d for d in (os.path.join(ICI[0], "partage"), os.path.join(ICI[0], "../../share/xiii")) if os.path.isdir(d)), "")
if P_: config.partage = lambda n: os.path.join(P_, n)
from xiii import alpha, cerveau as C, emprunt as E, gustave as G, moteur_ici as M, page_locale as L, vitesse as V
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Moteur à côté : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
def leve(f, *a):
    try: return "ACCEPTÉ %r" % (f(*a),)
    except ValueError as e: return str(e)
class Moteur(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def rendre(self, s, d): b = json.dumps(d).encode(); self.send_response(s); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        r = self.server.r
        if r.get("cle") and self.headers.get("Authorization") != "Bearer " + r["cle"]: return self.rendre(401, {"error": "key"})
        self.rendre(200, r["GET"][self.path]) if self.path in r["GET"] else self.rendre(404, {})
    def do_POST(self):
        r = self.server.r; d = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); r["vu"].append((self.path, d, self.headers.get("Authorization")))
        if r.get("strict") and "chat_template_kwargs" in d: return self.rendre(400, {"error": "unknown field"})
        if r.get("panne"): return self.rendre(500, {"error": "boum"})
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers(); W = lambda x: (self.wfile.write(b"data: " + (x if isinstance(x, bytes) else json.dumps(x).encode()) + b"\n\n"), self.wfile.flush())
        if r.get("outil") and d.get("tools") and d["messages"][-1]["role"] == "user": W({"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "a1", "function": {"name": d["tools"][0]["function"]["name"], "arguments": "{}"}}]}}]}); return W(b"[DONE]")
        for m in r["dit"].split(" "): W({"choices": [{"delta": {"content": m + " "}}]}); time.sleep(.004)
        if r.get("coupe"): return
        W(b"[DONE]")
def lancer(**r): s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Moteur); s.r = dict({"vu": [], "GET": {}, "dit": "La mer est calme ce matin et les bateaux rentrent au port."}, **r); threading.Thread(target=s.serve_forever, daemon=True).start(); return s
S = lancer(GET={"/v1/models": {"data": [{"id": "Qwen4-35B-A3B-Compact", "owned_by": "strata", "context_length": 32768}]}}); O = lancer(strict=True, GET={"/v1/models": {"data": [{"id": "qwen3.5:9b", "owned_by": "library"}, {"id": "nomic-embed-text", "owned_by": "library"}, {"id": "gemma4:4b", "owned_by": "library"}]}, "/api/ps": {"models": [{"name": "qwen3.5:9b", "context_length": 4096}]}})
K = lancer(cle="secret-7", GET={"/v1/models": {"data": [{"id": "modele-70B", "meta": {"n_ctx": 20000}}]}}); M.PORTS = ((S.server_port, "Strata"), (O.server_port, "Ollama"), (K.server_port, "Jan"), (1, "Rien")); ps, po, pk = S.server_port, O.server_port, K.server_port
G.ecrire_etat(actif="puissant", ctx=8192, nom="Expert", etape="pret", places=1); G.notifier = lambda *a, **k: None; G.pret = G.repond = lambda: True; G.eveille = lambda *a, **k: True; V.conseil = lambda: False; os.makedirs(G.DOSSIER, exist_ok=True)

T = M.chercher(); dire([(x["nom"], x["cle"], len(x["modeles"])) for x in T] == [("Strata", False, 1), ("Ollama", False, 2), ("Jan", True, 0)], "trouve ceux qui sont ouverts, sans les modèles qui ne parlent pas", T)
dire("4096" in leve(M.prendre_, po, "qwen3.5:9b").replace(" ", "") and "32" in leve(M.prendre_, po, "qwen3.5:9b"), "une tête trop courte est refusée, avec la marche à suivre", leve(M.prendre_, po, "qwen3.5:9b")); dire(all("chat_template_kwargs" not in x[1] for x in O.r["vu"][1::2]), "une option inconnue de lui : redemandé sans elle", O.r["vu"])
dire("clé" in leve(M.prendre_, pk) and "Rien ne répond" in leve(M.prendre_, 1) and "GUSTAVE" in leve(M.prendre_, G.PORT) or "Rien" in leve(M.prendre_, G.PORT), "sans clé, fermé, ou le sien : refusé"); S.r["panne"] = True; dire("garde mon modèle" in leve(M.prendre_, ps), "il échoue à l'essai : rien ne change"); dire(M.choisi() is None and E.prendre() is None, "et GUSTAVE garde le sien"); S.r["panne"] = False
dire(M.prendre_(pk, cle="secret-7")["ctx"] == 20000 and (G.WINDOWS or oct(os.stat(M._f()).st_mode)[-3:] == "600"), "avec sa clé, gardée privée"); d = M.prendre_(ps); o = E.prendre(); dire(d["nom"] == "Strata" and d["ctx"] == 32768 and o and o["par"] == "moteur" and o["modele"] == "Qwen4-35B-A3B-Compact", "essayé puis choisi : il passe devant, même à taille égale", (d, o))
dire(G.cede(), "pendant ce temps, le modèle de GUSTAVE rend la mémoire"); dire([M.rang(x) for x in ("gemma4:4b", "qwen3.5:9b", "Qwen4-35B-A3B", "llama-3.2-1B", "gpt-oss-120b", "sans-taille")] == [E.rang(k) for k in ("leger", "standard", "puissant", "mini", "puissant", "puissant")], "un petit modèle garde les guides")

class Ecran:
    USAGE = ""
    def __init__(s): s.outils = []; s.texte = ""
    def outil(s, t): s.outils.append(t)
    def flux(s, t): s.texte = t
    def __getattr__(s, _n): return lambda *a, **k: None
def conv(): e = Ecran(); d = C.Dialogue(e, outils=[], consignes=lambda: "Tu es GUSTAVE."); d.emprunter(); return e, d
S.r["vu"].clear(); e, d = conv(); m = d.appeler([{"role": "user", "content": "Bonjour"}], None, niveau="faible"); x = S.r["vu"][-1]; dire("La mer est calme" in m["content"] and e.texte and x[1]["model"] == "Qwen4-35B-A3B-Compact" and x[1]["reasoning_effort"] == "none" and x[1]["stream"] and not {"prompt_hints", "niveau", "id_slot"} & set(x[1]), "une question passe par lui, au fil de l'eau, sans réglage propre à GUSTAVE", x)
d.appeler([{"role": "user", "content": "Réfléchis"}], None, niveau="fort"); x = S.r["vu"][-1][1]; dire(x["reasoning_effort"] == "medium" and x["max_tokens"] > 8000, "le niveau de réflexion suit", x); dire(d.local() and not d.petit() and d.ctx() == 32768, "il compte comme un modèle de ce PC, sans guide, avec sa longueur de contexte")
S.r["outil"] = True; m = d.appeler([{"role": "user", "content": "Quelle heure ?"}], [o for o in C.OUTILS[:1]]); S.r["outil"] = False; dire(m.get("tool_calls") and m["tool_calls"][0]["function"]["name"] == C.OUTILS[0][0], "il se sert des outils de GUSTAVE", m)
S.r["vu"].clear(); r = alpha.dire(C.Dialogue(Ecran(), outils=[], consignes=lambda: ""), None, "Résume.", "Un texte", schema={"type": "object"}, temperature=0); dire(len(S.r["vu"]) == 1 and S.r["vu"][0][1]["response_format"]["type"] == "json_schema" and r, "les petits travaux internes ne réveillent pas le modèle de GUSTAVE", S.r["vu"])
vrai = C.appel; ici = []; C.appel = lambda url, L_, modele, *a, **k: vrai(url, L_, modele, *a, **k) if modele == C.PRETE else (ici.append(modele), {"role": "assistant", "content": "Réponse d'ici."})[1]
S.r["coupe"] = True; e, d = conv(); m = d.appeler([{"role": "user", "content": "Encore"}], None); S.r["coupe"] = False; dire(m["content"] == "Réponse d'ici." and ici == ["gustave"] and any("Strata" in t and "continue" in t for t in e.outils), "il s'arrête au milieu : GUSTAVE reprend avec son modèle, sans perdre la question", (m, e.outils)); E._ecartes.clear()
S.shutdown(); S.server_close(); E.relever(True); dire(E.prendre() is None and "ne répond pas" in M.resume() and M.choisi(), "fermé : GUSTAVE revient au sien, et garde le choix", M.resume())
s2 = http.server.ThreadingHTTPServer(("127.0.0.1", ps), Moteur); s2.r = S.r; threading.Thread(target=s2.serve_forever, daemon=True).start(); E.relever(True); dire(M.actif(), "rouvert : il reprend sa place tout seul"); C.appel = vrai

# --- prêter sa puissance à un autre PC de la maison
class Porte:
    def __init__(s): s.b = b""; s.wfile = s; s.code = 0
    def rendre(s, c, d): s.code = c; s.d = d
    def send_response(s, c): s.code = c
    def send_header(s, *a): pass
    def end_headers(s): pass
    def write(s, b): s.b += b
    def flush(s): pass
p = Porte(); E.preter(p, "Portable", {"messages": [{"role": "user", "content": "Bonjour"}], "niveau": "faible"}); dire(p.code == 200 and b"calme" in p.b and b"[DONE]" in p.b, "un autre PC de la maison en profite aussi", (p.code, p.b[:200]))
dire(not any(x["par"] == "moteur" for x in E.autres()) and all(x["par"] != "moteur" for x in E.panneau()["pcs"]), "il n'est pas pris pour un autre ordinateur")

# --- la page
M.utile = lambda: True; G.materiel = lambda: {"ram": 31.8, "avx2": True, "vram": 12.0, "gpu": "NVIDIA GeForce RTX 4070", "coeurs": 8}
def page():
    try: from playwright.sync_api import sync_playwright
    except ImportError: return print("SAUTÉ     la page : Playwright n'est pas installé")
    s = L.ouvrir(0); X = []
    with sync_playwright() as w:
        b = w.chromium.launch(); p = b.new_page(viewport={"width": 1280, "height": 860}); p.on("pageerror", lambda e: X.append(str(e))); p.goto(L.adresse(s.server_port)); p.wait_for_selector("#texte:visible", timeout=15000); p.evaluate("ouvrirHub('moteurici')"); p.wait_for_selector("#hupage :text('Trouvés sur ce PC')"); t = p.inner_text("#hupage")
        dire("Strata" in t and "GeForce RTX 4070" in t and "se repose" in t and "Ollama" in t and "Il demande une clé" in t, "la page dit qui répond, ce qui est trouvé et quoi prendre", t[:900]); vues and p.screenshot(path=os.path.join(vues, "m1.png"))
        p.click("#hupage button:has-text('Revenir à celui de GUSTAVE')"); p.wait_for_function("!document.querySelector('#hupage').innerText.includes('Revenir à celui')"); dire(M.choisi() is None, "retour au moteur de GUSTAVE en un geste"); p.click("#hupage button:has-text(\"S'en servir\") >> nth=0"); p.wait_for_selector("#hupage :text('Il répond en ce moment')", timeout=15000); dire(M.choisi()["nom"] == "Strata", "et on le reprend de même")
        p.set_viewport_size({"width": 390, "height": 800}); p.wait_for_timeout(300); vues and p.screenshot(path=os.path.join(vues, "m2.png")); dire(not p.evaluate("document.querySelector('#hupage').scrollWidth > document.querySelector('#hupage').clientWidth + 1"), "sur un écran étroit, rien ne déborde"); dire(not X, "aucune erreur dans la page", X); b.close()
vues and os.makedirs(vues, exist_ok=True); page(); print("\n%d raté(s)" % len(rates)); sys.stdout.flush(); os._exit(min(len(rates), 9))
