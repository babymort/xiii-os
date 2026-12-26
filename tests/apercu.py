#!/usr/bin/env python3
# OS XIII — la page du projet à côté de la conversation (T5) : servie à part, sans accès à GUSTAVE, rechargée quand un fichier change, et l'élément montré du doigt qui part avec la demande.
#   python3 tests/apercu.py [--vues=dossier]
# Application développée par Matthieu Lamotte.
import http.client, http.server, json, os, sys, tempfile, threading, time
vues = next((a for a in sys.argv[1:] if a.startswith("--vues=")), "")[7:]
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright")); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--") and os.path.isdir(os.path.join(a, "xiii")) or a.endswith(("compat", "windows"))] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = [*map(os.path.abspath, ICI)]; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H); H = os.path.expanduser("~")
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
from xiii import config
P_ = next((d for d in (os.path.join(ICI[0], "partage"), os.path.join(ICI[0], "../../share/xiii")) if os.path.isdir(d)), "")
if P_: config.partage = lambda n: os.path.join(P_, n)
from xiii import apercu as A, cerveau as C, distance as D, gustave as G, page_locale as L, vitesse as V
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Page du projet : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
G.ecrire_etat(actif="standard", ctx=32768, nom="Équilibré", etape="pret", places=1); G.notifier = lambda *a, **k: None; G.pret = G.repond = lambda: True; C.moteur = lambda usage="chat": (G.API, "gustave", ""); V.conseil = lambda: False
S = os.path.join(H, "Site"); os.makedirs(S + "/css"); ec = lambda n, t: open(os.path.join(S, n), "w", encoding="utf-8").write(t)
PAGE = '<!doctype html><html lang="fr"><head><meta charset="utf-8"><link rel="stylesheet" href="/css/s.css"><title>La Marée</title></head><body><header><p class="sur">Court métrage</p></header><main><h1 class="titre">%s</h1><p>Tourné en Bretagne, douze minutes.</p><a href="/deux.html">Les horaires</a><button onclick="document.title=\'cliqué\'">Réserver</button></main></body></html>'
ec("index.html", PAGE % "La Marée"); ec("deux.html", "<h1>Horaires</h1>"); ec("css/s.css", "body{font:18px/1.6 system-ui;margin:0;padding:48px;background:#f7f3ec;color:#1d2a33}.titre{font-size:44px;margin:8px 0}button{padding:12px 20px;margin-left:16px}"); ec(".env", "CLE=secret"); os.makedirs(S + "/.git"); ec(".git/config", "x"); open(H + "/dehors.txt", "w").write("dehors")
f = D.fil("ap-1", True); f.travailler(S); f.d.messages += [{"role": "user", "content": "Fais le site du film"}, {"role": "assistant", "content": "La première page est prête."}]; f.garder()
r = A.ouvrir("ap-1"); port = A._srv[0].server_port; hote = r["origine"][7:]; dire(r["nom"] == "index.html" and r["pages"] == ["index.html", "deux.html"], "la première page du projet s'ouvre, les autres sont proposées", r)
def lire(chemin, h=hote, m="GET", **e): c = http.client.HTTPConnection("127.0.0.1", port, timeout=5); c.request(m, chemin, headers=dict({"Host": h}, **e)); x = c.getresponse(); return x.status, x.read().decode("utf-8", "replace"), dict(x.getheaders())
c, t, _h = lire("/index.html"); dire(c == 200 and "/__gustave/pointer.js" in t and "La Marée" in t, "elle porte le petit script qui montre les éléments"); dire(lire("/index.html", "localhost:%d" % port)[0] == 403 and lire("/index.html", "a" * 20 + ".localhost:%d" % port)[0] == 403, "sans l'adresse tirée au sort, rien ne s'ouvre")
dire([lire(x)[0] for x in ("/.env", "/.git/config", "/../dehors.txt", "/%2e%2e/dehors.txt", "/..%5cdehors.txt")] == [404] * 5, "ni fichier de clés, ni dépôt, ni fichier du dehors"); dire(lire("/index.html", m="POST")[0] == 405, "elle ne reçoit rien"); x = lire("/css/s.css", Range="bytes=0-3"); dire(x[0] == 206 and x[1] == "body", "une vidéo peut se lire par morceaux", x)
class Essai(http.server.BaseHTTPRequestHandler):
    vu = []
    def log_message(self, *a): pass
    def do_GET(self): Essai.vu.append(dict(self.headers)); b = b"<html><head></head><body><h1>Serveur d'essai</h1></body></html>"; self.send_response(200); self.send_header("Content-Type", "text/html"); self.send_header("X-Frame-Options", "DENY"); self.send_header("Content-Security-Policy", "default-src 'none'"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Essai); threading.Thread(target=s.serve_forever, daemon=True).start(); r2 = A.ouvrir("ap-1", "localhost:%d" % s.server_port); c, t, h_ = lire("/", r2["origine"][7:], Referer="http://x"); dire(c == 200 and "pointer.js" in t and "X-Frame-Options" not in h_ and Essai.vu[-1]["Host"] == "localhost:%d" % s.server_port, "un serveur d'essai de ce PC se montre aussi", (c, h_))
for mauvais, dit in (("https://exemple.fr", "Internet"), ("localhost:%d" % port, "GUSTAVE"), ("localhost:%d" % G.PORT, "GUSTAVE")):
    try: A.ouvrir("ap-1", mauvais); dire(False, "« %s » refusé" % mauvais)
    except A.Pas as e: dire(dit in str(e), "« %s » refusé, avec la raison" % mauvais.split(":")[0], str(e))
s.shutdown(); s.server_close(); dire("ne répond pas" in lire("/", r2["origine"][7:])[1], "serveur arrêté : la page le dit")
try: from playwright.sync_api import sync_playwright
except ImportError: sync_playwright = None
if sync_playwright:
    recu = []
    def demander(self, t, contexte=""): self.messages.append({"role": "user", "content": t}); self.arret = C.Arret(); recu.append(t); ec("index.html", PAGE % "Marée haute"); self.messages.append({"role": "assistant", "content": "C'est fait."}); self.ecran.reponse("C'est fait.")
    C.Dialogue.demander = demander; L.ouvrir(0); pg = L.port_ouvert() or L._ici[0].server_port
    with sync_playwright() as w:
        b = w.chromium.launch(); p = b.new_page(viewport={"width": 1360, "height": 860}); E = []; p.on("pageerror", lambda e: E.append(str(e))); p.on("console", lambda m: m.type == "error" and "Failed to load" not in m.text and E.append(m.text)); p.goto(L.adresse(pg)); p.wait_for_selector("#tout:not([hidden])"); p.evaluate("ouvrir('ap-1')"); p.wait_for_selector("#ouvrirapercu:not([hidden])"); p.click("#ouvrirapercu"); g = p.frame_locator(".apv iframe"); g.locator("h1").wait_for()
        vue = lambda n: vues and (os.makedirs(vues, exist_ok=True), p.wait_for_timeout(400), p.screenshot(path="%s/%s.png" % (vues, n))); dire(g.locator("h1").inner_text() == "La Marée" and g.locator("h1").evaluate("e => getComputedStyle(e).fontSize") == "44px", "la page s'affiche à côté, avec son style"); vue("a-cote")
        x = g.locator("h1").evaluate("async () => { const R = []; for (const u of ['http://127.0.0.1:%d/api/etat', 'http://127.0.0.1:%d/api/plus/changements']) try { const r = await fetch(u, { credentials: 'include' }); R.push(r.status); } catch (e) { R.push('refusé'); } try { R.push(parent.document.title); } catch (e) { R.push('refusé'); } return R; }" % (pg, pg)); dire(x == ["refusé"] * 3, "ses scripts ne peuvent ni lire ni commander GUSTAVE", x)
        p.wait_for_timeout(300); p.click("text=Montrer un élément"); g.locator("h1").hover(); vue("viser"); g.locator("button").click(); p.wait_for_selector(".montre"); dire("Réserver" in p.inner_text("#montres") and p.frames[-1].title() == "La Marée", "l'élément touché se joint à la demande, sans que la page réagisse", (p.inner_text("#montres"), p.frames[-1].title())); p.click(".montre button"); dire(not p.locator(".montre").count(), "et se retire")
        p.click("text=Montrer un élément"); g.locator("h1").click(); p.wait_for_selector(".montre"); vue("montre"); p.fill("#texte", "Écris Marée haute à la place"); p.keyboard.press("Enter"); [time.sleep(.05) for _ in range(100) if not recu]; dire(recu and "Élément montré : " in recu[0] and "h1.titre" in recu[0] and "« La Marée »" in recu[0] and "dans index.html" in recu[0], "l'IA sait de quel élément on parle", recu); p.wait_for_timeout(200); dire(not p.locator(".montre").count(), "il part avec la demande")
        g.locator("h1", has_text="Marée haute").wait_for(timeout=6000); dire(True, "le fichier change : la page se recharge toute seule"); p.click(".apv [role=radio]:last-child"); p.wait_for_timeout(300); dire(g.locator("html").evaluate("() => innerWidth") == 390, "vue comme sur un téléphone", g.locator("html").evaluate("() => innerWidth")); vue("telephone")
        ec("index.html", PAGE % "Cassé" + "<script>rien.du.tout()</script>"); p.wait_for_selector("text=L'envoyer à l'IA", timeout=6000); p.click("text=L'envoyer à l'IA"); dire("rien is not defined" in p.input_value("#texte"), "une erreur de la page s'envoie à l'IA", p.input_value("#texte")); p.click("#vifermer"); dire(p.locator("#visuel").is_hidden() and not [e for e in E if "rien is not" not in e and "blocked by CORS" not in e], "la page se ferme, sans erreur dans GUSTAVE", E); b.close()
print("%d raté(s)" % len(rates)); sys.stdout.flush(); os._exit(min(len(rates), 9))
