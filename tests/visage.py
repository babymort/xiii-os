#!/usr/bin/env python3
# OS XIII — Visi dans la page de GUSTAVE (VI1 à VI3, RG10) : sa place, ses états, ses gestes, son regard, ses bulles, et le contour des boutons. Vrai navigateur (Playwright), aucune IA.
#   python3 tests/visage.py [dossier pour les images]          sans Playwright, l'essai est sauté
# Application développée par Matthieu Lamotte.
import os, sys, tempfile
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright")); os.environ["HOME"] = os.path.realpath(tempfile.mkdtemp()); vues = sys.argv[1] if len(sys.argv) > 1 else ""
try: from playwright.sync_api import sync_playwright
except ImportError: print("SAUTÉ     Playwright n'est pas installé"); sys.exit(0)
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr"); sys.path.insert(0, R + "/lib/xiii"); sys.dont_write_bytecode = True
from xiii import config; config.partage = lambda n: os.path.join(R, "share/xiii", n)
from xiii import apparence as AP, cerveau as C, gustave as G, page_locale as L, renfort as RF, vitesse as V
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Visi : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
G.ecrire_etat(actif="standard", ctx=32768, nom="Équilibré", etape="pret", places=1); G.notifier = lambda *a, **k: None; G.pret = G.repond = lambda: True; G.guide = lambda k: False; C.moteur = lambda usage="chat": (G.API, "gustave", ""); V.conseil = lambda: False; RF.programme = lambda k: None; G.regler(puissance_vue=1, effort="faible")
G.materiel = lambda: {"ram": 31.2, "avx2": True, "vram": 12.0, "gpu": "", "coeurs": 8}
def tour(s):
    import time
    s.ecran.outil("Chercher sur Internet : la question"); time.sleep(.7)
    for i in range(12): s.ecran.flux("Un 24 mm suffit. " * (i + 1)); time.sleep(.06)
    return {"role": "assistant", "content": "Un 24 mm suffit."}
C.Dialogue.tour = tour; s = L.ouvrir(0); E = []; n = [0]
with sync_playwright() as w:
    b = w.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
    def page(l, h, plus=""): p = b.new_context(viewport={"width": l, "height": h}).new_page(); p.on("pageerror", lambda e: E.append(str(e))); p.goto(L.adresse(s.server_port, plus)); p.wait_for_selector("#visi canvas", state="attached", timeout=20000); p.wait_for_timeout(500); return p
    def photo(p, t): n[0] += 1; vues and p.screenshot(path="%s/v%02d-%s.png" % (vues, n[0], t))
    for l, h, plus in ((1400, 860, ""), (900, 700, ""), (400, 780, ""), (440, 560, "&rapide")):
        p = page(l, h, plus); v, z = p.locator("#visi").bounding_box(), p.locator(".barre").bounding_box(); photo(p, "place-%d" % l); dire(v["x"] + v["width"] <= z["x"] + 1 and v["y"] + v["height"] > z["y"] and v["height"] >= 72 and abs(v["y"] + v["height"] - z["y"] - z["height"]) < 8 and (plus or z["y"] - p.locator("#lieu").bounding_box()["y"] < 60) and z["x"] + z["width"] <= l and not p.evaluate("document.documentElement.scrollWidth > innerWidth"), "à gauche de la zone de saisie, %d de large%s" % (l, ", fenêtre rapide" if plus else ""), (v, z)); p.context.close()
    p = page(1200, 800); p.wait_for_timeout(2600)
    p.click("#texte"); p.keyboard.type("Bonjour"); p.wait_for_timeout(100); x = p.evaluate("[visiNom, regarde[0], $('vipicto').dataset.n]"); p.keyboard.type(" Gustave, ceci est plus long"); p.wait_for_timeout(100); y = p.evaluate("regarde[0]"); z = p.locator("#texte").bounding_box(); dire(x[0] == x[2] == "ecoute" and z["x"] < x[1] < y < z["x"] + z["width"], "il suit le curseur pendant qu'on écrit", (x, y, z)); p.fill("#texte", "")
    p.evaluate("window.S_ = []; new MutationObserver(() => { const k = $('vipicto').dataset.n; if (S_.at(-1) !== k) S_.push(k); }).observe($('vipicto'), { attributes: true, attributeFilter: ['data-n'] })"); p.fill("#texte", "C'est quoi un bon objectif ?"); p.click("#envoyer"); p.wait_for_selector(".rep:has-text('Un 24 mm suffit.') .sous", state="attached", timeout=20000); p.wait_for_timeout(300); x = [k for k in p.evaluate("S_") if k]; i = -1; ordre = all((i := x.index(k, i + 1)) >= 0 if k in x[i + 1:] else False for k in ("reflexion", "cherche", "ecrit", "fini")); dire(ordre, "son pictogramme suit : il réfléchit, cherche, écrit, a fini", x)
    # les bulles
    p.evaluate("carte({ n: 7, texte: 'Confier cette tâche à Claude ?\\nTa question partira.' })"); p.wait_for_timeout(400); photo(p, "accord"); dire(p.locator("#bulles #a7 button").count() == 2 and p.locator("#fil #a7").count() == 0 and p.evaluate("visiNom") == "accord", "un accord sort de Visi"); a, v = p.locator("#a7").bounding_box(), p.locator("#visi").bounding_box(); dire(a["y"] + a["height"] <= v["y"] + 4 and a["x"] <= v["x"] + 50, "la bulle est au-dessus de lui", (a, v))
    p.evaluate("montrer({ t: 'choix', n: 7, ok: true })"); dire(p.locator("#fil #a7:has-text('Autorisé')").count() == 1 and not p.locator("#bulles #a7").count(), "une fois répondu, il reste une trace dans la conversation")
    p.evaluate("$('attente').append(conseilVitesse()); montrer({ t: 'apprend', n: 1, par: 'Claude' }); avertir({ titre: 'Prêt', genre: 'bien' }); avertir({ titre: 'Panne', texte: 'Il manque 6 Go.', genre: 'erreur' })"); p.wait_for_timeout(400); photo(p, "bulles"); t = p.inner_text("#bulles"); dire(all(k in t for k in ("se régler pour ce PC", "a montré comment faire", "Prêt", "Panne")), "tous les messages passent par lui", t); p.wait_for_timeout(7600); t = p.inner_text("#bulles"); dire("Prêt" not in t and "Panne" in t, "une bonne nouvelle s'efface, une erreur attend d'être lue", t)
    p.click("#nouvelle2"); dire("a montré" not in p.inner_text("#bulles"), "les cartes d'une conversation partent avec elle"); p.evaluate("$('attente').replaceChildren()")
    n1 = p.evaluate("visiVue.moi.state.form + visiVue.geste"); p.click("#visi"); p.wait_for_timeout(200); dire(p.evaluate("visiVue.geste") == "rit" and p.locator("#bulles .mot").count() == 1, "un clic sur lui : il réagit", p.evaluate("visiVue.geste"))
    # le menu : chaque bouton agit, même en les enchaînant
    p.evaluate("ouvrirHub('visi')"); p.wait_for_selector(".essaisvisi button"); p.wait_for_timeout(900); photo(p, "menu"); muets = []; B = p.locator(".essaisvisi button"); N = B.count()
    p.evaluate("(() => { const m = jouerVisi; window.J_ = null; jouerVisi = (v, n, f) => { J_ = v; J_.vu = 0; const g = v.f; if (!v.compte) { v.compte = true; v.moi.subscribe(() => v.vu++); } return m(v, n, f); }; })()")
    for i in range(N):
        B.nth(i).click(); p.wait_for_timeout(120); x = p.evaluate("[J_.vu, J_.actif, J_.geste, J_.moi.state.activity !== 'idle' || !!J_.moi.state.feeling || J_.moi.state.form === 'ball']")
        if not (x[0] and x[1] and x[2] and x[3]): muets.append((B.nth(i).inner_text(), x))
    dire(N >= 28 and not muets, "les %d boutons du menu font quelque chose" % N, muets); p.wait_for_timeout(4200); dire(p.evaluate("J_.geste === '' && J_.moi.state.activity === 'idle'"), "puis il revient au repos"); p.keyboard.press("Escape"); p.wait_for_timeout(500)
    # au repos, rien ne tourne
    p.evaluate("visiVue && (visiVue.compteur = 0, humeurVisi('veille'))"); p.wait_for_timeout(5200); dire(p.evaluate("clearTimeout(visiVie), !visiVue.actif || !!visiVue.geste"), "au repos, il ne dessine plus")
    # le contour
    p.mouse.click(600, 300); p.keyboard.press("a"); p.click("#ouvrirmode"); p.wait_for_timeout(300); p.mouse.move(700, 200); c = lambda: p.evaluate("[document.activeElement].map(x => getComputedStyle(x)).filter(x => x.outlineStyle !== 'none' && !/, 0\\)|transparent/.test(x.outlineColor)).length"); dire(c() == 0, "après un clic, aucun contour ne reste"); p.keyboard.press("Tab"); p.keyboard.press("Tab"); dire(c() == 1, "au clavier, le contour revient", c()); p.keyboard.press("Escape")
    AP.ordonner({"visi": {"place": "dessus"}}); dire(AP.visi()["place"] == "gauche", "l'ancienne place « au-dessus » devient « à gauche »"); AP.ordonner({"visi": {"place": "non"}}); p.reload(); p.wait_for_selector("#texte:visible"); p.wait_for_timeout(900); p.evaluate("carte({ n: 8, texte: 'Ouvrir ?' })"); dire(not p.locator("#visi").count() and p.locator("#fil #a8").count() == 1, "sans lui, les cartes restent dans la conversation"); dire(not E, "aucune erreur dans la page", E[:4]); b.close()
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(bool(rates))
