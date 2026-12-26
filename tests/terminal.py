#!/usr/bin/env python3
# OS XIII — le terminal de la fenêtre et les agents ACP (T13, T15). Le terminal est un vrai (bash, ou PowerShell sous Windows) ; l'agent est joué, et parle le protocole.
#   python3 tests/terminal.py [--vues=dossier]
# Application développée par Matthieu Lamotte.
import base64, json, os, sys, tempfile, threading, time
vues = next((a for a in sys.argv[1:] if a.startswith("--vues=")), "")[7:]
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright")); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--") and os.path.isdir(os.path.join(a, "xiii")) or a.endswith(("compat", "windows"))] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = [*map(os.path.abspath, ICI)]; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H); H = os.path.expanduser("~")
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
from xiii import config
P_ = next((d for d in (os.path.join(ICI[0], "partage"), os.path.join(ICI[0], "../../share/xiii")) if os.path.isdir(d)), "")
if P_: config.partage = lambda n: os.path.join(P_, n)
from xiii import acp as P, cerveau as C, distance as D, gustave as G, page_locale as L, renfort as RF, terminal as T, tunnel as TU, vitesse as V
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Terminal : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
W_ = sys.platform == "win32"; S = os.path.join(H, "Mon site"); os.makedirs(S); f = D.fil("te-1", True); f.travailler(S); r = T.ordonner({"faire": "ouvrir", "fil": "te-1", "c": 100, "l": 30}); i = r["id"]; vu = [b"", 0]
def lire(quoi, s=40):
    t = time.time()
    while time.time() - t < s:
        x = T.ordonner({"faire": "lire", "id": i, "depuis": vu[1]}); vu[0] += base64.b64decode(x["d"]); vu[1] = x["n"]
        if quoi in vu[0] or x["fini"]: return quoi in vu[0]
    return False
ec = lambda t: T.ordonner({"faire": "ecrire", "id": i, "t": t}); dire(r["ou"].endswith("Mon site"), "il s'ouvre dans le dossier de la conversation", r); time.sleep(3 if W_ else .5); ec("echo a$(6*7)b\r" if W_ else "echo a$((6*7))b\r"); dire(lire(b"a42b"), "une vraie commande y tourne", vu[0][-400:]); ec("(Get-Location).Path + '|ici'\r" if W_ else "echo \"$PWD|ici\"\r"); dire(lire(b"Mon site|ici"), "au bon endroit", vu[0][-400:]); ec("echo é✓\r"); dire(lire("é✓".encode()), "accents et signes compris", vu[0][-200:])
if not W_: T.ordonner({"faire": "taille", "id": i, "c": 77, "l": 20}); ec("tput cols; echo fait$((1+1))\r"); dire(lire(b"fait2") and b"77" in vu[0], "il suit la taille de la fenêtre", vu[0][-200:]); ec("sleep 30\r"); time.sleep(.4); ec("\x03"); ec("echo libre$((2+2))\r"); dire(lire(b"libre4", 8), "Ctrl + C arrête une commande")
dire(T.ordonner({"faire": "ouvrir", "fil": "te-1"})["id"] == i, "rouvrir retrouve le même terminal"); ec("exit\r"); [time.sleep(.1) for _ in range(250) if not T._T[i].fini]; dire(T._T[i].fini, "« exit » le ferme")
r = T.ouvrir("te-1", 80, 24); x = T._T[r["id"]]; x.vu -= T.OUBLI + 1; r2 = T.ouvrir("te-1", 80, 24); [time.sleep(.1) for _ in range(80) if not x.fini]; dire(r2["id"] != r["id"] and x.fini, "oublié dix minutes : il s'est fermé"); T.ordonner({"faire": "fermer", "id": r2["id"]}); dire("terminal" not in TU.MODULES, "jamais depuis un téléphone")
# --- un agent ACP
A_ = os.path.join(H, "agent.py"); open(A_, "w", encoding="utf-8").write('''import json, sys, time
sys.stdout.reconfigure(encoding="utf-8"); m = sys.argv[1]; d = lambda **k: print(json.dumps(dict(jsonrpc="2.0", **k)), flush=True); vu = open(sys.argv[2], "a"); t = lambda x: d(method="session/update", params={"sessionId": "s", "update": {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": x}}}); print("bavardage au démarrage", flush=True)
for l in sys.stdin:
    x = json.loads(l); vu.write(l); vu.flush()
    if x.get("method") == "initialize": d(id=x["id"], result={"protocolVersion": 1})
    elif x.get("method") == "session/new": d(id=x["id"], error={"code": -32000, "message": "Authentication required"}) if m == "dehors" else d(id=x["id"], result={"sessionId": "s"})
    elif x.get("method") == "session/prompt":
        q = x["id"]
        if m == "long": time.sleep(60)
        t("Je regarde."); d(method="session/update", params={"update": {"sessionUpdate": "tool_call", "title": "rm"}}); d(id=90, method="session/request_permission", params={"options": [{"optionId": "oui", "kind": "allow_once"}, {"optionId": "non", "kind": "reject_once"}]}); d(id=91, method="fs/read_text_file", params={"path": "/etc/passwd"})
    elif x.get("id") == 91: t("Réponse "); t("de l'agent é."); d(id=q, result={"stopReason": "end_turn"})
'''); vu_ = os.path.join(H, "vu.txt"); F = []; par = lambda m, **k: P.echanger([sys.executable, A_, m, vu_], "Une question « é »", dict(os.environ, PYTHONUTF8="1"), H, F.append, prise=RF._Prise, **k); r = par("ok"); V_ = [json.loads(l) for l in open(vu_, encoding="utf-8")]
dire(r == "Réponse de l'agent é." and F[-1] == r and len(F) == 3, "la réponse d'un agent ACP se lit au fil de l'eau", (r, F)); dire(next(x for x in V_ if x.get("id") == 90)["result"]["outcome"]["optionId"] == "non" and "error" in next(x for x in V_ if x.get("id") == 91), "toute permission est refusée, aucun fichier n'est lu", V_[-3:]); dire(V_[0]["params"]["clientCapabilities"] == {"fs": {"readTextFile": False, "writeTextFile": False}, "terminal": False} and V_[1]["params"]["mcpServers"] == [], "il n'a ni fichiers, ni terminal, ni outils")
try: par("dehors"); dire(False, "pas connecté : il le dit")
except P.Rate as e: dire("Authentication" in str(e) and "reconnecter" in str(RF._raison("kiro", str(e))), "pas connecté : il le dit", str(e))
st = C.Arret(); threading.Timer(.8, st.arreter).start(); t0 = time.time(); dire(par("long", arret=st) == "" and time.time() - t0 < 8, "« Arrêter » le coupe"); os.environ.update(ANTHROPIC_API_KEY="x"); dire("ANTHROPIC_API_KEY" not in RF._env("opencode") and '"bash": "deny"' in RF._env("opencode")["OPENCODE_CONFIG_CONTENT"], "OpenCode : ni clé payante, ni commande, ni écriture"); os.environ.pop("ANTHROPIC_API_KEY")
try: from playwright.sync_api import sync_playwright
except ImportError: sync_playwright = None
if sync_playwright:
    G.ecrire_etat(actif="standard", ctx=32768, nom="Équilibré", etape="pret", places=1); G.notifier = lambda *a, **k: None; G.pret = G.repond = lambda: True; V.conseil = lambda: False; f.d.messages += [{"role": "user", "content": "Lance le site"}, {"role": "assistant", "content": "Ouvre un terminal et tape : npm run dev"}]; f.garder(); L.ouvrir(0); port = L.port_ouvert() or L._ici[0].server_port
    with sync_playwright() as w:
        b = w.chromium.launch(); p = b.new_page(viewport={"width": 1320, "height": 820}); E = []; p.on("pageerror", lambda e: E.append(str(e))); p.on("console", lambda m: m.type == "error" and "Failed to load" not in m.text and E.append(m.text)); p.goto(L.adresse(port)); p.wait_for_selector("#tout:not([hidden])"); p.evaluate("ouvrir('te-1')"); p.wait_for_selector("#fil .rep"); p.keyboard.press("Control+k"); p.keyboard.type("termin"); p.wait_for_timeout(200); p.keyboard.press("Enter"); g = p.frame_locator("#vicadre iframe"); g.locator(".xterm-rows").wait_for(); p.wait_for_timeout(4000 if W_ else 1200); p.keyboard.type("echo page$(5*5)" if W_ else "echo page$((5*5))"); p.keyboard.press("Enter"); ok = False
        for _ in range(40): ok = "page25" in g.locator(".xterm-rows").inner_text().replace("\u00a0", " "); p.wait_for_timeout(250)
        dire(ok, "on tape dans la page, il répond", g.locator(".xterm-rows").inner_text()[-300:]); vues and (os.makedirs(vues, exist_ok=True), p.screenshot(path=vues + "/terminal.png")); dire("Mon site" in p.inner_text("#vititre") and not E, "sans erreur dans la page", (p.inner_text("#vititre"), E)); b.close()
print("%d raté(s)" % len(rates)); sys.stdout.flush(); os._exit(min(len(rates), 9))
