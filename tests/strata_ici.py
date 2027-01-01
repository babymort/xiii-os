#!/usr/bin/env python3
# OS XIII — Strata installé depuis GUSTAVE (strata_ici.py) : ce qu'il annonce, ce qu'il lance, l'arrêt, la reprise, le retrait. Un faux Strata joue le vrai.
#   python3 tests/strata_ici.py [--reel] [--vues=dossier]          --reel : le vrai installateur officiel, et le vrai plan, sans télécharger de modèle
# Application développée par Matthieu Lamotte.
import json, os, re, socket, sys, tempfile, time
vues = next((a for a in sys.argv[1:] if a.startswith("--vues=")), "")[7:]; VRAI = os.path.expanduser("~")
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); os.environ["LOCALAPPDATA"] = os.path.join(H, "AppData", "Local"); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
from xiii import config
P_ = next((d for d in (os.path.join(ICI[0], "partage"), os.path.join(ICI[0], "../../share/xiii")) if os.path.isdir(d)), "")
if P_: config.partage = lambda n: os.path.join(P_, n)
from xiii import emprunt as E, gustave as G, moteur_ici as M, strata_ici as S
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Strata : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
def leve(f, *a):
    try: f(*a); return ""
    except ValueError as e: return str(e)
def attendre(f, s=40):
    fin = time.time() + s
    while time.time() < fin:
        if f(): return True
        time.sleep(.1)
    return False
fini = lambda: attendre(lambda: not S._un.locked())
CARTE = {"ram": 31.8, "avx2": True, "vram": 12.0, "gpu": "NVIDIA GeForce RTX 4070", "coeurs": 8}; G.materiel = lambda: CARTE; G.notifier = lambda *a, **k: None; G.reveiller = lambda: rev.append(1); rev = []; G.ARM = False

if "--reel" in sys.argv:
    G.materiel = lambda: CARTE; t0 = time.time(); S.poser(); dire(bool(S.programme()), "le vrai installateur pose le vrai programme (%d s), version %s" % (time.time() - t0, S.memo().get("version"))); S._garder(modele="Compact"); p = S.plan(); dire(5 < p["go"] < 60 and p["libre"] > 0, "le vrai plan dit sa taille : %s" % p, p)
    avant = os.environ.get("PATH"); S._garder(plan=p); d = S.racine(); S.retirer(); dire(not os.path.exists(d) and not S.memo(), "retiré : il ne reste rien", d)

# --- un faux Strata
FAUX = os.path.join(H, "faux.py"); J = os.path.join(H, "ordres.txt")
with open(FAUX, "w", encoding="utf-8") as f: f.write(r'''
import http.server, json, os, subprocess, sys, time
a = sys.argv[1:]; open(os.environ["JOURNAL"], "a").write(" ".join(a) + "\n"); mode = open(os.environ["MODE"]).read(); v = lambda k: a[a.index(k) + 1] if k in a else ""
class R(http.server.BaseHTTPRequestHandler):
    def log_message(s, *x): pass
    def do_GET(s): b = json.dumps({"data": [{"id": "Qwen4-35B-A3B-Compact", "owned_by": "strata", "context_length": 32768}]}).encode(); s.send_response(200); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_POST(s):
        s.rfile.read(int(s.headers["Content-Length"])); s.send_response(200); s.end_headers()
        for m in "La mer est calme ce matin et les bateaux rentrent au port.".split(" "): s.wfile.write(b"data: " + json.dumps({"choices": [{"delta": {"content": m + " "}}]}).encode() + b"\n\n"); s.wfile.flush(); time.sleep(.01)
        s.wfile.write(b"data: [DONE]\n\n")
if "--serveur" in a: http.server.ThreadingHTTPServer(("127.0.0.1", int(a[1])), R).serve_forever()
elif "--plan" in a: print("[!] note"); print(json.dumps({"ok": True, "plan": {"download": {"gb": 0.004}}} if mode != "refus" else {"ok": False, "error": {"message": "No model fits"}}))
elif "--stop" in a: pass
elif "--yes" in a:
    if mode == "sansmoteur": print("strata: The update feed has no engine for this computer"); sys.exit(5)
    print("    Getting your model ready", flush=True); d = v("--data-dir"); f = open(os.path.join(d, "modele.part"), "ab")
    for i in range(400 if mode == "long" else 8): f.write(b"x" * 500000 if i < 8 else b""); f.flush(); time.sleep(1)
    subprocess.Popen([sys.executable, __file__, "--serveur", v("--port")], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
''')
M_ = os.path.join(H, "mode.txt"); mode = lambda m: open(M_, "w").write(m); mode(""); os.environ.update(JOURNAL=J, MODE=M_); ouvrir = S._ouvrir
S._ouvrir = lambda c, **k: ouvrir([sys.executable, FAUX] + c[1:], **k); S.programme = lambda: FAUX if S.memo().get("pose") else ""; ordres = lambda: open(J).read()
def port():
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); return s.getsockname()[1]
PO = port(); S._port = lambda: PO; S.poser = lambda: S._garder(pose=True, avait=False)
for c, mot in (({"gpu": "", "vram": 0}, "carte graphique"), ({"vram": 4.0}, "trop juste"), ({"ram": 8}, "trop juste")):
    G.materiel = lambda c=c: {**CARTE, **c}; dire(mot in S.possible() and mot in leve(S.ordonner, {"faire": "strata-poser"}), "refusé quand le PC ne s'y prête pas : " + mot, S.possible())
G.materiel = lambda: CARTE
S.ordonner({"faire": "strata-poser"}); fini(); p = S.panneau(); dire(p["la"] and p["plan"]["go"] == 0 and "Compact" in p["plan"]["modele"] and not p["travail"]["etape"] and "--yes" not in ordres() and "--access local" in ordres(), "le programme d'abord, puis la taille du modèle, sans rien télécharger", (p, ordres()))
S.plan = lambda: {"go": 28.1, "libre": 20, "modele": "x", "manque": True}; r = leve(S.ordonner, {"faire": "strata-servir"}); dire("28,1 Go" in r and "--yes" not in ordres(), "pas assez de place : il le dit et ne lance rien", r); S.plan = lambda: {"go": 0.004, "libre": 99, "modele": "x", "manque": False}
mode("long"); S.ordonner({"faire": "strata-servir"}); dire(attendre(lambda: S._T["part"] > 0), "l'avancée se voit", S._T); dire("déjà" in leve(S.ordonner, {"faire": "strata-servir"}), "un seul travail à la fois"); S.ordonner({"faire": "strata-arreter"}); fini(); dire(S._T["etape"] == "rate" and "reprise" in S._T["dit"] and os.listdir(S.dossier()) and rev, "arrêté : ce qui est téléchargé reste, GUSTAVE reprend la main", S._T)
mode("sansmoteur"); S.ordonner({"faire": "strata-servir"}); fini(); dire("no engine" in S._T["dit"] and not M.choisi(), "pas de moteur pour la carte : sa raison est montrée", S._T)
mode(""); S.ordonner({"faire": "strata-servir"}); fini(); c = M.choisi(); dire(c and c["nom"] == "Strata" and c["port"] == PO and c["vitesse"] > 0 and S.memo()["servi"], "mis en service : il répond à une vraie question, puis GUSTAVE s'en sert", (c, S._T))

def page():
    try: from playwright.sync_api import sync_playwright
    except ImportError: return print("SAUTÉ     la page : Playwright n'est pas installé")
    from xiii import page_locale as L
    G.pret = G.repond = lambda: True; G.eveille = lambda *a, **k: True; G.ecrire_etat(actif="standard", ctx=8192, nom="Moyen", etape="pret", places=1); s = L.ouvrir(0); X = []; garde = S.memo(); os.environ["HOME"] = os.environ["USERPROFILE"] = VRAI
    with sync_playwright() as w:
        b = w.chromium.launch(); p = b.new_page(viewport={"width": 1280, "height": 900}); p.on("pageerror", lambda e: X.append(str(e))); p.goto(L.adresse(s.server_port)); p.wait_for_selector("#texte:visible", timeout=15000)
        def vue(n, t, **m): os.remove(S._f()); S._garder(**m); p.evaluate("ouvrirHub('moteurici')"); p.wait_for_selector("#hupage :text(%s)" % json.dumps(t, ensure_ascii=False)); vues and p.screenshot(path=os.path.join(vues, n + ".png"))
        M._garder(None); vue("s1", "Installer Strata d'ici", x=1); p.click("#hupage button:text-is('Installer')"); p.wait_for_selector("dialog.sur"); dire("Niko1221" in p.inner_text("dialog.sur"), "la page demande avant d'installer, et dit de qui vient le programme"); vues and p.screenshot(path=os.path.join(vues, "s2.png")); p.keyboard.press("Escape")
        p.evaluate("document.getElementById('hub').close()"); vue("s3", "28,1 Go à télécharger", pose=True, plan={"go": 28.1, "libre": 214, "modele": "Qwen4-35B-A3B Compact"}); S._T.update(etape="service", dit="Je télécharge le modèle : 12,4 Go sur 28,1.", part=.44); p.evaluate("document.getElementById('hub').close()"); vue("s4", "12,4 Go sur", pose=True); p.set_viewport_size({"width": 390, "height": 860}); p.wait_for_timeout(300); vues and p.screenshot(path=os.path.join(vues, "s5.png"))
        dire(not X and not p.evaluate("document.querySelector('#hupage').scrollWidth > document.querySelector('#hupage').clientWidth + 1"), "la page tient, large ou étroite, sans erreur", X); b.close()
    S._T.update(etape="", dit="", part=0); os.remove(S._f()); S._garder(**garde)
vues and os.makedirs(vues, exist_ok=True); page(); S.ordonner({"faire": "strata-retirer"}); fini(); dire(not M.choisi() and not os.path.exists(S.dossier()) and not S.memo() and "--stop" in ordres(), "retiré : le serveur s'arrête, le modèle et le réglage s'effacent", (S.memo(), ordres()[-200:]))
S._garder(pose=True, avait=True, dossier=""); os.makedirs(S.racine(), exist_ok=True); S.retirer(); dire(os.path.isdir(S.racine()), "un Strata que la personne avait déjà reste chez elle")
print("\n%d raté(s)" % len(rates)); sys.stdout.flush()
if sys.platform != "win32": os.system("pkill -f '%s --serveur'" % FAUX)
os._exit(min(len(rates), 9))
