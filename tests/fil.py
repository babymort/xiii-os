#!/usr/bin/env python3
# OS XIII — la page de GUSTAVE : la bulle de Visi passe par-dessus le texte, ce qu'il fait s'écrit au-dessus de sa tête, une conversation se renomme et s'épingle, un agent s'efface après une vraie question.
#   python3 tests/fil.py          sans Playwright, l'essai est sauté
# Application développée par Matthieu Lamotte.
import json, os, sys, tempfile, time
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright"))
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--") and os.path.isdir(os.path.join(a, "xiii")) or a.endswith(("compat", "windows"))] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
from xiii import config
P_ = next((d for d in (os.path.join(ICI[0], "partage"), os.path.join(ICI[0], "../../share/xiii")) if os.path.isdir(d)), "")
if P_: config.partage = lambda n: os.path.join(P_, n)
from xiii import agents as AT, cerveau as C, fils, gustave as G, page_locale as L, renfort as RF, vitesse as V
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Fil : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)

# --- les conversations, sans la page
os.makedirs(C.HISTO, exist_ok=True)
for i in range(4): p = os.path.join(C.HISTO, "conv%d.json" % i); json.dump({"titre": "Conversation %d" % i, "messages": [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}]}, open(p, "w")); os.utime(p, (1000 + i, 1000 + i))
liste = lambda: [(x["id"], bool(x.get("epingle"))) for x in fils.ranger([{"id": i, "titre": t, "date": int(d), "occupe": False} for i, t, d in C.conversations()])]
fils.epingler("conv0", True); fils.epingler("conv1", True); dire(liste()[:2] == [("conv0", True), ("conv1", True)] and len(liste()) == 4, "les épinglées restent en haut, sans doublon", liste())
fils.epingler("conv0", False); dire(liste()[0][0] == "conv1" and not liste()[-1][1], "ne plus épingler la rend à sa place", liste())
fils.epingler("../../etc/passwd", True); fils.epingler("perdue", True); dire(len(liste()) == 4, "une épingle vers rien est ignorée", liste()); fils.epingler("../../etc/passwd", False); fils.epingler("perdue", False)

try: from playwright.sync_api import sync_playwright
except ImportError: print("SAUTÉ     Playwright n'est pas installé"); sys.exit(len(rates))
G.ecrire_etat(actif="standard", ctx=32768, nom="Équilibré", etape="pret", places=1); G.notifier = lambda *a, **k: None; G.pret = G.repond = lambda: True; G.guide = lambda k: False; C.moteur = lambda usage="chat": (G.API, "gustave", ""); V.conseil = lambda: False; RF.programme = lambda k: None; G.regler(puissance_vue=1, effort="faible")
E_ = []; G.eveiller = getattr(G, "eveiller", lambda *a, **k: None); C.Dialogue.tour = lambda s: (time.sleep(.3), {"role": "assistant", "content": "**Oui.** Un 24 mm suffit."})[1]
AT.exemple("Météo"); s = L.ouvrir(0); E = []
with sync_playwright() as w:
    b = w.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"]); p = b.new_context(viewport={"width": 1200, "height": 800}).new_page(); p.on("pageerror", lambda e: E.append(str(e))); p.on("dialog", lambda d: (E.append("fenêtre du navigateur : " + d.message), d.dismiss()))
    appels = []; p.on("request", lambda r: appels.append(r.url.split("/api/")[-1]) if "/api/" in r.url else None)
    p.goto(L.adresse(s.server_port, "")); p.wait_for_selector("#visi canvas", state="attached", timeout=20000); p.wait_for_timeout(700)
    vide = lambda: p.evaluate("document.querySelectorAll('#bulles>.message,#attente>*').forEach(x => x.remove())")
    # la bulle par-dessus, avec de l'air sous la réponse
    vide(); p.evaluate("t => { for (let i = 0; i < 6; i++) { montrer({ t: 'moi', texte: 'Question ' + i, n: i }); montrer({ t: 'reponse', texte: t }); } }", "Une réponse.\n\n- un\n- deux\n- trois"); p.wait_for_timeout(300)
    haut = "[...document.querySelectorAll('.rep')].pop().getBoundingClientRect().bottom"; a = p.evaluate(haut); air = p.evaluate("$('ecrire').getBoundingClientRect().top - $('fil').lastElementChild.getBoundingClientRect().bottom"); dire(48 <= air <= 104, "deux à quatre lignes d'air sous la réponse (%d px)" % air, air)
    p.evaluate("avertir({ n: 991, titre: 'Un message', texte: 'Il passe par-dessus.', genre: 'bien' })"); p.wait_for_timeout(500); c = p.evaluate(haut); B = p.locator("#bulles>.message").last.bounding_box(); v = p.locator("#visi").bounding_box()
    dire(abs(a - c) < 1, "une bulle ne déplace pas le texte", c - a); dire(B["y"] + B["height"] <= v["y"] + 4 and B["x"] < v["x"] + 60, "la bulle se pose au-dessus de la tête de Visi", (B, v))
    p.evaluate("$('fil').scrollTop = 1e9"); dire(p.evaluate(haut) < B["y"], "et on peut défiler pour lire ce qu'elle couvrait"); vide()
    # la phase, au-dessus de sa tête
    p.evaluate("occuper(true); montrer({ t: 'etat', texte: 'Recherche sur LinkedIn' })"); p.wait_for_timeout(400); x = p.evaluate("(() => { const e = $('viphase'), s = getComputedStyle(e); return [e.textContent, e.classList.contains('la'), s.color === getComputedStyle($('envoyer')).backgroundColor || s.color, e.getBoundingClientRect().bottom, $('visi').getBoundingClientRect().top]; })()")
    dire(x[0] == "Recherche sur LinkedIn" and x[1] and x[3] <= x[4] + 14, "« Recherche sur LinkedIn » s'écrit au-dessus de sa tête", x)
    T = [p.evaluate("$('viphase').style.transform")]
    for i in range(6): p.mouse.move(1150 if i % 2 else 260, 120 + 80 * i); p.wait_for_timeout(260); T.append(p.evaluate("$('viphase').style.transform"))
    dire(len(set(T)) > 2, "le texte suit sa tête", T)
    p.evaluate("montrer({ t: 'flux', texte: 'Un 24' }); etat('Écrit')"); p.wait_for_timeout(700); dire(not p.evaluate("$('viphase').classList.contains('la')"), "et s'efface dès qu'il écrit la réponse"); p.evaluate("occuper(false)")
    for k in ("vague", "machine", "souffle", "points", "fixe"): p.evaluate("k => { const e = H('span'); document.body.append(e); window.e_ = e; poserPhase(e, 'Réfléchit…', k); }", k); p.wait_for_timeout(500); dire(p.evaluate("e_.textContent").replace("\u00a0", " ").rstrip(".") == "Réfléchit", "l'animation « %s » écrit le texte entier" % k, p.evaluate("e_.textContent")); p.evaluate("e_.remove()")
    # réveillé seulement par la frappe
    appels.clear(); p.click("#ouvrirhub") if p.locator("#ouvrirhub").is_visible() else p.evaluate("ouvrirHub('visi')"); p.wait_for_timeout(500); p.keyboard.press("Escape"); p.wait_for_timeout(200); p.click("#fil"); p.click("#texte"); p.wait_for_timeout(900); r = [a for a in appels if "eveil" in a or "reveil" in a]; dire(not r, "ouvrir les réglages ou cliquer ne le réveille pas", r)
    # le nom, l'épingle, sans fenêtre du navigateur
    p.evaluate("lister()"); p.wait_for_selector(".conv"); d = p.evaluate("[...document.querySelectorAll('.conv')].map(x => x.innerText.trim())"); dire("Conversation 3" in d and not any("\n" in x for x in d), "la liste ne montre que les noms", d)
    l = p.locator(".conv", has_text="Conversation 2"); l.click(button="right"); dire(p.evaluate("[...document.querySelectorAll('.menuici button')].map(x => x.textContent)") == ["Renommer", "Épingler en haut", "Effacer"], "un clic droit ouvre le menu"); p.click(".menuici >> text=Renommer"); p.keyboard.type("Tournage à Lyon"); p.keyboard.press("Enter"); p.wait_for_timeout(500)
    j = json.load(open(os.path.join(C.HISTO, "conv2.json"))); dire(j["titre"] == "Tournage à Lyon" and abs(os.path.getmtime(os.path.join(C.HISTO, "conv2.json")) - 1002) < 1, "le nouveau nom est gardé, à la même place dans la liste", (j["titre"], os.path.getmtime(os.path.join(C.HISTO, "conv2.json"))))
    p.locator(".conv", has_text="Tournage à Lyon").click(button="right"); p.click(".menuici >> text=Épingler en haut"); p.wait_for_timeout(500); dire("conv2" in fils.epinglees() and p.evaluate("document.querySelector('#liste h3').textContent") == "Épinglées", "épinglée, elle passe sous « Épinglées »")
    l = p.locator(".conv", has_text="Conversation 3"); l.hover(); l.locator(".trois").focus(); p.keyboard.press("Enter"); p.wait_for_timeout(100); p.keyboard.press("ArrowDown"); p.keyboard.press("ArrowDown"); p.keyboard.press("Enter"); p.wait_for_selector("dialog.sur"); x = p.evaluate("[document.querySelector('.sur h2').textContent, document.activeElement.textContent]"); dire(x == ["Effacer « Conversation 3 » ?", "Annuler"], "tout se fait au clavier, et « Annuler » attend sous la main", x)
    p.keyboard.press("Enter"); p.wait_for_timeout(300); dire(os.path.exists(os.path.join(C.HISTO, "conv3.json")), "annuler ne touche à rien"); l.click(button="right"); p.click(".menuici >> text=Effacer"); p.click(".sur >> text=Effacer >> nth=-1"); p.wait_for_timeout(500); dire(not os.path.exists(os.path.join(C.HISTO, "conv3.json")), "effacer l'efface")
    # un agent
    p.evaluate("ouvrirHub('agents')"); p.wait_for_selector("[aria-label='Effacer cet agent']"); p.click("[aria-label='Effacer cet agent']"); p.wait_for_selector(".sur"); x = p.evaluate("[document.querySelector('.sur h2').textContent, document.querySelector('.sur p').textContent, document.querySelectorAll('.emporte li').length]"); dire(x[0] == "Effacer « Météo » ?" and "2 tâches" in x[1] and x[2] == 2, "effacer un agent montre ce qui part avec lui", x)
    p.click(".sur >> text=Effacer l'agent"); p.wait_for_timeout(500); dire(not AT.tous() if hasattr(AT, "tous") else p.evaluate("agentR.L.length") == 0, "il est effacé"); p.click("text=Le remettre"); p.wait_for_timeout(600); dire(p.evaluate("agentR.L.map(a => a.nom)") == ["Météo"], "« Le remettre » le rend avec ses tâches")
    # une très longue conversation
    p.keyboard.press("Escape"); json.dump({"titre": "Longue", "messages": [m for i in range(400) for m in ({"role": "user", "content": "Question %d" % i}, {"role": "assistant", "content": "**Réponse %d**\n\n- un\n- deux\n\n| a | b |\n|---|---|\n| 1 | 2 |" % i})]}, open(os.path.join(C.HISTO, "longue.json"), "w")); x = p.evaluate("(async () => { const a = performance.now(); await ouvrir('longue'); $('fil').scrollHeight; return [performance.now() - a, document.querySelectorAll('.rep').length, $('fil').scrollTop + $('fil').clientHeight >= $('fil').scrollHeight - 130, [...document.querySelectorAll('.rep b')].pop().textContent]; })()")
    dire(x[0] < 1500 and x[1] < 60 and x[2] and x[3] == "Réponse 399", "800 messages s'ouvrent par la fin, en %d ms" % x[0], x)
    y = p.evaluate("(async () => { const f = $('fil'), m = [...f.querySelectorAll('.moi')][0]; f.scrollTop = 200; const a = m.getBoundingClientRect().top; await new Promise(r => setTimeout(r, 500)); return [f.querySelectorAll('.rep').length, Math.abs(m.getBoundingClientRect().top - a)]; })()"); dire(y[0] > x[1] and y[1] < 3, "en remontant, les messages d'avant arrivent sans que le texte saute", y)
    p.evaluate("(async () => { while (avant.length) remonter(); })()"); dire(p.evaluate("[$('fil').querySelectorAll('.rep').length, $('fil').querySelector('.moi').textContent.includes('Question 0'), !!$('fil').querySelector('.avant')]") == [400, True, False], "tout en haut, rien ne manque")
    # l'aperçu de Visi
    p.evaluate("ouvrirHub('visi')"); p.wait_for_timeout(1200); V_ = []
    for n in ("Flamme", "Gardien", "Pousse", "Visiteur"): p.click("text=%s >> nth=0" % n); p.wait_for_timeout(450); V_.append(p.evaluate("(() => { const c = document.querySelectorAll('.scene canvas'); return c.length === 1 && c[0].width > 100; })()"))
    dire(all(V_), "changer de personnage garde l'aperçu", V_); p.keyboard.press("Escape")
    p.evaluate("occuper(true); etat('Recherche sur LinkedIn'); humeurVisi('cherche')"); p.wait_for_timeout(300); av = p.evaluate("visiNom"); p.evaluate("plusApi('apparence', { faire: 'visi', corps: 'flamme' }).then(r => poserVisi(r.visi || r.visi_ || allure.visi)).catch(() => poserVisi(allure.visi))"); p.wait_for_timeout(1200); dire(p.evaluate("visiNom") == av and p.evaluate("!!document.querySelector('#visi canvas')"), "changé en pleine réponse, le nouveau Visi reprend ce qui était en cours", (av, p.evaluate("visiNom")))
    dire(not E, "aucune erreur, aucune fenêtre du navigateur", E); b.close()
print("%d raté(s)" % len(rates)); sys.exit(min(len(rates), 9))
