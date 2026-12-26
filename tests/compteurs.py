#!/usr/bin/env python3
# OS XIII — « Mes limites » (T4) : les compteurs des abonnements, lus dans de faux programmes qui parlent comme les vrais (relevé le 26/12 : Claude Code 2.1, Codex 0.180, Grok Build 1.0), et la page.
#   python3 tests/compteurs.py [--vues=dossier]
# Application développée par Matthieu Lamotte.
import json, os, sys, tempfile, time
vues = next((a for a in sys.argv[1:] if a.startswith("--vues=")), "")[7:]
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright")); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--") and os.path.isdir(os.path.join(a, "xiii")) or a.endswith(("compat", "windows"))] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = [*map(os.path.abspath, ICI)]; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H); H = os.path.expanduser("~")
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
from xiii import config
P_ = next((d for d in (os.path.join(ICI[0], "partage"), os.path.join(ICI[0], "../../share/xiii")) if os.path.isdir(d)), "")
if P_: config.partage = lambda n: os.path.join(P_, n)
from xiii import aiguillage as AG, cerveau as C, compteurs as K, distance as D, gustave as G, page_locale as L, renfort as RF, vitesse as V
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Limites : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
F = os.path.join(H, "faux.py"); open(F, "w", encoding="utf-8").write('''import json, os, sys, time
a = sys.argv[1:]; k = a.pop(0); m = open(os.path.join(os.path.dirname(__file__), "mode")).read(); open(os.path.join(os.path.dirname(__file__), "vu"), "a").write(k + " " + " ".join(a) + "\\n"); n = time.time(); d = lambda x: print(json.dumps(x), flush=True)
if k == "grok":
    if m == "rien": print("Error: can't show your plan's usage here yet", file=sys.stderr); sys.exit(1)
    d({"usage": {"weekly": {"used_percent": 12.5, "resets_at": n + 3 * 86400}}}); sys.exit()
for l in sys.stdin:
    x = json.loads(l)
    if x.get("type") == "user" or x.get("method") == "turn/start": open(os.path.join(os.path.dirname(__file__), "vu"), "a").write("MESSAGE\\n")
    if x.get("request_id") == "u": d({"type": "control_response", "response": {"subtype": "success", "request_id": "u", "response": {"rate_limits_available": m != "rien", "rate_limits": None if m == "rien" else {"five_hour": {"utilization": 91, "resets_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(n + 1800))}, "seven_day": {"utilization": 34.2, "resets_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(n + 200000))}, "model_scoped": [{"display_name": "Opus", "utilization": 72, "resets_at": None}]}}}})
    if x.get("id") == 2: d({"id": 2, "error": {"message": "auth"}} if m == "rien" else {"id": 2, "result": {"rateLimits": {"primary": {"usedPercent": 8, "windowDurationMins": 300, "resetsAt": int(n + 9000)}, "secondary": {"usedPercent": 41, "windowDurationMins": 10080, "resetsAt": int(n + 400000)}}}})
''')
def faux(k):
    if sys.platform == "win32": p = os.path.join(H, k + ".cmd"); open(p, "w").write('@"%s" "%s" %s %%*\r\n' % (sys.executable, F, k))
    else: p = os.path.join(H, k); open(p, "w").write('#!/bin/sh\nexec "%s" "%s" %s "$@"\n' % (sys.executable, F, k)); os.chmod(p, 0o755)
    return p
P = {k: faux(k) for k in ("claude", "chatgpt", "grok", "gemini")}; RF.programme = P.get; mode = lambda m: open(os.path.join(H, "mode"), "w").write(m); G.regler(renfort_ia=["claude", "chatgpt", "gemini", "grok"]); mode("ok"); t0 = time.time(); r = K.panneau(); X = {x["id"]: x for x in r["L"]}
dire([(y["nom"], y["part"]) for y in X["claude"]["L"]] == [("Cette session", .91), ("Cette semaine", .342), ("Opus, cette semaine", .72)] and X["claude"]["L"][0]["revient"].startswith("dans "), "Claude : la session, la semaine et le modèle", X["claude"]); dire([(y["nom"], y["part"]) for y in X["chatgpt"]["L"]] == [("Cette session", .08), ("Cette semaine", .41)], "ChatGPT : lu dans Codex", X["chatgpt"]); dire([(y["nom"], y["part"]) for y in X["grok"]["L"]] == [("Cette semaine", .125)], "Grok, quand son programme le donne", X["grok"])
dire(not X["gemini"]["L"] and "ne donne pas" in X["gemini"]["dit"], "Gemini : on dit qu'on ne sait pas, sans rien inventer"); dire("MESSAGE" not in open(os.path.join(H, "vu")).read(), "aucune question n'est envoyée pour lire un compteur"); dire({x["nom"]: x["part"] for x in AG.jauge()} == {"Cette session": .91, "Cette semaine": .342}, "« Auto » connaît la limite avant même la première réponse", AG.jauge())
n = len(open(os.path.join(H, "vu")).read().split("\n")); K.panneau(); dire(len(open(os.path.join(H, "vu")).read().split("\n")) == n, "gardé quelques minutes : rien n'est relancé à chaque ouverture"); dire("91 %" in K.resume(), "le plus entamé se lit dans la liste des réglages", K.resume())
mode("rien"); r = K.ordonner({"faire": "relire"}); X = {x["id"]: x for x in r["L"]}; dire(len(X["claude"]["L"]) == 2 and not X["chatgpt"]["L"] and X["chatgpt"]["dit"], "un programme qui ne répond pas : la dernière mesure de Claude, et une phrase pour les autres", X); mode("ok"); K.panneau(True)
try: from playwright.sync_api import sync_playwright
except ImportError: sync_playwright = None
if sync_playwright:
    G.ecrire_etat(actif="standard", ctx=32768, nom="Équilibré", etape="pret", places=1); G.notifier = lambda *a, **k: None; G.pret = G.repond = lambda: True; V.conseil = lambda: False; RF.compte = lambda k: (True, "Connecté"); L.ouvrir(0); port = L.port_ouvert() or L._ici[0].server_port
    with sync_playwright() as w:
        b = w.chromium.launch(); p = b.new_page(viewport={"width": 1200, "height": 860}); E = []; p.on("pageerror", lambda e: E.append(str(e))); p.goto(L.adresse(port)); p.wait_for_selector("#tout:not([hidden])"); p.evaluate("ouvrirHub('compteurs')"); p.wait_for_selector(".cpt >> nth=3"); t = p.inner_text("#hupage").replace("\u00a0", " "); dire("91 %" in t and "Opus, cette semaine" in t and "Voir sur son site" in t, "la page les montre tous", t)
        if vues: os.makedirs(vues, exist_ok=True); p.wait_for_timeout(500); p.screenshot(path=vues + "/limites.png")
        p.click("text=Actualiser"); p.wait_for_timeout(1500); p.set_viewport_size({"width": 390, "height": 800}); p.wait_for_timeout(300); dire(p.evaluate("document.documentElement.scrollWidth") <= 390 and not E, "et sur un téléphone", E); vues and p.screenshot(path=vues + "/limites-tel.png"); b.close()
print("%d raté(s)" % len(rates)); sys.stdout.flush(); os._exit(min(len(rates), 9))
