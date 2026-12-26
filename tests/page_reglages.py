#!/usr/bin/env python3
# OS XIII — la page de GUSTAVE dans un vrai navigateur (Playwright) : réglages en colonnes, liste des priorités, agents, Visi, thème, notifications, pages créées. Aucune IA n'est appelée.
#   python3 tests/page_reglages.py [dossier pour les images]          sans Playwright, l'essai est sauté
# Application développée par Matthieu Lamotte.
import json, os, re, sys, tempfile, threading, time
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright")); H = os.environ["HOME"] = os.path.realpath(tempfile.mkdtemp()); vues = sys.argv[1] if len(sys.argv) > 1 else ""
try: from playwright.sync_api import sync_playwright
except ImportError: print("SAUTÉ     Playwright n'est pas installé"); sys.exit(0)
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr"); sys.path.insert(0, R + "/lib/xiii"); sys.dont_write_bytecode = True; os.makedirs(H + "/Documents")
from xiii import config; config.partage = lambda n: os.path.join(R, "share/xiii", n)
from xiii import agents as AT, alpha, avis as AV, cerveau as C, equipe as EQ, gustave as G, page_locale as L, renfort as RF, visuels as VI, vitesse as V
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
G.ecrire_etat(actif="standard", ctx=32768, nom="Équilibré", etape="pret", places=1); G.notifier = lambda *a, **k: None; G.pret = lambda: True; G.repond = lambda: True; G.guide = lambda k: False; C.moteur = lambda usage="chat": (G.API, "gustave", ""); V.conseil = lambda: False
G.materiel = lambda: {"ram": 31.2, "avx2": True, "vram": 12.0, "gpu": "NVIDIA GeForce RTX 4070", "coeurs": 8}; RF.programme = lambda k: "/x"; RF.compte = lambda k: (True, "Abonnement connecté"); RF.modeles = lambda k: [("gpt-x", "GPT X")] if k == "chatgpt" else []
G.regler(renfort_ia=["claude", "chatgpt", "gemini"], puissance_vue=1, effort="faible")
RF.echanger = lambda k, q, *a, **o: "Synthèse des quatre." if "<reponse de=" in q else "Avis de %s." % k
alpha.dire = lambda d, o, s, q, *a, **k: "Synthèse des quatre." if "<reponse de=" in q else "Avis de gustave."; C.Dialogue.tour = lambda s: {"role": "assistant", "content": "Un 24 mm suffit."}
[AT.exemple(n) for n in ("Météo", "Recette illustrée")]; VI.depuis_texte("Louer ou acheter", "Quarante jours.\n| Solution | Coût |\n|---|---|\n| Location | 6 000 € |\n| Achat | 3 100 € |"); AV.dire("Gemini n'est plus connecté", "Reconnecte-le.", "erreur", "grandes", "ia-gemini")
s = L.ouvrir(0); adr = lambda plus="": L.adresse(s.server_port, plus); DUR = "Compare la location et l'achat d'une caméra pour 40 jours de tournage par an"
with sync_playwright() as w:
    b = w.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"]); E = []
    def page(l, h, sch="light", tel=False):
        p = b.new_context(viewport={"width": l, "height": h}, color_scheme=sch, has_touch=tel).new_page(); p.on("pageerror", lambda e: E.append(str(e))); p.on("console", lambda m: m.type == "error" and E.append(m.text[:200])); return p
    n = [0]
    def photo(p, t): n[0] += 1; vues and p.screenshot(path="%s/r%02d-%s.png" % (vues, n[0], t))
    p = page(1360, 860); p.goto(adr()); p.wait_for_selector("#ouvrirhub:visible"); p.wait_for_selector("#visi canvas", state="attached", timeout=15000); photo(p, "accueil"); dire(p.locator("#visi").count() == 1, "Visi est à côté de la zone de saisie")
    ordre = lambda o="#moliste": p.eval_on_selector_all(o + " .ia", "L => L.map(l => l.dataset.id + ':' + (l.dataset.on || '') + ':' + l.dataset.passe)")
    # la liste, pour cette conversation
    p.click("#ouvrirmode"); p.wait_for_selector("#moliste .ia"); a, z = (p.locator("#moliste [data-id=%s] .poignee" % k).bounding_box() for k in ("gemini", "gustave")); p.mouse.move(a["x"] + 15, a["y"] + 20); p.mouse.down()
    for i in range(14): p.mouse.move(a["x"] + 15, a["y"] + 20 + (z["y"] - 20 - a["y"]) * (i + 1) / 14); p.wait_for_timeout(15)
    p.mouse.up(); p.wait_for_timeout(500); dire(ordre()[0].startswith("gemini:"), "Glisser une IA en tête", ordre()); p.locator("#moliste [data-id=chatgpt] .inter").click(); p.wait_for_timeout(300); p.locator("#moliste [data-id=gemini] [role=radio]:has-text('Auto')").click(); p.wait_for_timeout(300)
    p.locator("#moliste [data-id=claude] .poignee").focus(); p.keyboard.press("ArrowUp"); p.wait_for_timeout(400); o = ordre(); dire([x.split(":")[0] for x in o].index("claude") == 1 and "chatgpt::demander" in o and o[0] == "gemini:1:auto", "Au clavier aussi ; décocher et passer en Auto", o); photo(p, "priorites")
    dire(p.inner_text("#modedit").startswith("Gemini, puis Claude") and EQ.generale()[0]["id"] == "gustave", "Le bouton le résume, l'ordre habituel n'a pas bougé", p.inner_text("#modedit")); p.keyboard.press("Escape"); p.fill("#texte", DUR); p.click("#envoyer"); p.wait_for_selector("text=Avis de gemini.", timeout=20000); dire(True, "Gemini répond, sans carte")
    # réglages : trois colonnes, hybride en tête
    p.click("#nouvelle"); p.click("#ouvrirhub"); p.wait_for_selector("#hub[open]"); C3 = [p.locator(q).bounding_box() for q in ("#hub nav, #hugroupes", "#huliste", "#hupage")] if p.locator("#huliste").count() else []; dire(p.locator("#hupage h3, #hupage h2").count() > 0 and (not C3 or not all(C3) or C3[0]["x"] < C3[1]["x"] < C3[2]["x"] and C3[2]["width"] > .6 * 1360), "Réglages en colonnes, la page à droite prend la place", C3)
    p.evaluate("ouvrirHub('hybride')"); p.wait_for_timeout(600); p.locator("#hupage .inter, #hupage [role=switch]").first.click(); p.wait_for_timeout(600); dire(EQ.hybride()["on"], "Allumer la réponse hybride"); p.evaluate("ouvrirHub('equipe')"); p.wait_for_selector("#hupage [data-id=hybride]")
    for _ in range(4): p.locator("#hupage [data-id=hybride] .poignee").focus(); p.keyboard.press("ArrowUp"); p.wait_for_timeout(300)
    p.locator("#hupage [data-id=hybride] [role=radio]:has-text('Auto')").click(); p.wait_for_timeout(600); dire(EQ.generale()[0] == {"id": "hybride", "on": True, "passe": "auto"}, "La mettre en tête, pour toutes les conversations", EQ.generale()); p.keyboard.press("Escape")
    p.fill("#texte", DUR); p.click("#envoyer"); p.wait_for_selector("text=Synthèse des quatre.", timeout=30000); p.locator(".chacun summary").click(); p.wait_for_timeout(300); dire(all(p.locator("text=Avis de %s." % k).last.is_visible() for k in ("gustave", "claude", "gemini", "chatgpt")), "Une seule réponse, et « Ce que chacun a répondu »"); photo(p, "hybride")
    # agents
    p.evaluate("ouvrirHub('agents')"); p.wait_for_selector(".noeud"); p.locator(".noeud:has-text('Illustration')").first.click(); p.wait_for_timeout(500); photo(p, "agents"); p.locator(".fiche input").first.fill("Dessin du ciel"); p.wait_for_timeout(1200); dire(any(t["nom"] == "Dessin du ciel" for a in AT.liste() for t in AT.toutes_taches(a["taches"])) and p.locator(".noeud:has-text('Dessin du ciel')").count() == 1, "Une tâche se modifie et se garde toute seule, l'arbre suit")
    p.locator("button:has-text('Ajouter une suite')").click(); p.wait_for_timeout(1200); dire(any(y["sous"] for a in AT.liste() for t in a["taches"] for y in t["sous"]), "Une suite s'imbrique sous la tâche"); p.keyboard.press("Escape")
    # page créée, notifications, popup d'apprentissage
    p.evaluate("ouvrirHub('visuels')"); p.locator("#hupage button:has-text('Voir')").first.click(); p.wait_for_selector("#visuel iframe, #visuel:visible", timeout=8000); f = next((x for x in p.frames if x != p.main_frame), None); p.wait_for_timeout(600); dire(f and f.locator("text=Louer ou acheter").count() >= 1, "Une page créée s'ouvre à côté de la conversation"); photo(p, "page"); p.click("#vifermer")
    p.evaluate("avertir({titre: 'Le modèle ne s\\'est pas installé', texte: 'Il manque 6 Go.', genre: 'erreur', vers: 'dossiers'})"); p.locator("text=Régler ça").last.click(); p.wait_for_timeout(700); dire(p.locator("#hupage:has-text('Emplacements')").count() == 1, "Une notification mène à la page qui répare"); p.keyboard.press("Escape")
    p.evaluate("montrer({t: 'apprend', n: 1, par: 'Claude', premier: true, dossier: '~/Documents/GUSTAVE/Compétences'})"); t = [x.strip() for x in p.locator(".rep button, article button, #fil button").all_inner_texts()]; dire(all(x in t for x in ("Non merci", "Voir la méthode", "Ok")), "« A montré comment faire » : trois boutons", t[-8:]); photo(p, "apprend")
    # thème et Visi
    p.evaluate("ouvrirHub('theme')"); p.wait_for_timeout(500); p.locator("[role=radio]:has-text('Sombre')").click(); p.wait_for_timeout(500); f1 = p.evaluate("getComputedStyle(document.body).backgroundColor"); dire(sum(map(int, re.findall(r"\d+", f1)[:3])) < 120, "Thème sombre, tout de suite", f1); p.evaluate("ouvrirHub('visi')"); p.wait_for_timeout(1200); p.locator("text=Flamme").click(); p.wait_for_timeout(700); from xiii import apparence as AP; dire(AP.visi()["figure"] == "flame", "Changer le personnage de Visi"); photo(p, "visi")
    for r in ("personnalite", "voix", "moniteur", "vitesse", "dossiers", "sujets", "avis", "grandes", "modele", "comps", "memoire", "internet", "droits", "programmes", "commun", "voisins", "fenetre", "gustav0", "logiciels", "pc", "melange", "effort"):
        p.evaluate("s => ouvrirHub(s)", r); p.wait_for_timeout(450)
        if len(p.inner_text("#hupage").strip()) < 30: dire(False, "Page de réglages vide : " + r, p.inner_text("#hupage")); photo(p, r)
    dire(not E, "Toutes les pages de réglages s'ouvrent, sans erreur", E[:5]); p.context.close()
    # la file de travaux, et ce que lit un lecteur d'écran
    p = page(1360, 860); p.goto(adr()); p.wait_for_selector("#texte:visible"); p.click("text=Travaux"); p.wait_for_selector("#travaux[open]"); p.fill("#ttexte", "Range les rushes\nFais le devis"); p.locator("#ftravaux button").last.click(); p.wait_for_timeout(900); dire(p.locator("#travaux:has-text('Fais le devis')").count() == 1 and not p.inner_text("#tdit").strip(), "Ajouter des travaux à la file", p.inner_text("#travaux")[:300]); p.keyboard.press("Escape")
    x = p.evaluate("(() => { const I = [...document.querySelectorAll('[id]')].map(e => e.id); return I.filter((i, k) => I.indexOf(i) !== k); })()"); dire(not x, "Aucun identifiant en double : chaque formulaire lit bien ses champs", x); muets = []
    for r in ("equipe", "hybride", "agents", "voix", "visi", "theme", "personnalite", "dossiers", "comps", "grandes"): p.evaluate("s => ouvrirHub(s)", r); p.wait_for_timeout(450); muets += p.evaluate("[...document.querySelectorAll('#hub button, #hub input, #hub select, #hub textarea')].filter(e => e.checkVisibility() && !(e.innerText || e.ariaLabel || e.title || '').trim() && !e.labels?.length && !e.getAttribute('aria-labelledby')).map(e => e.outerHTML.slice(0, 80))")
    dire(not muets, "Chaque bouton et chaque champ a un nom", muets[:4]); p.context.close()
    vrai = RF.programme; RF.programme = lambda k: None; p = page(1360, 860); p.goto(adr()); p.wait_for_selector("#ouvrirhub", state="attached"); p.wait_for_timeout(700); p.evaluate("ouvrirHub('equipe')"); p.wait_for_selector("#hupage .ia"); h = p.locator("#hupage .ia").first.bounding_box(); dire(p.locator("#hupage .ia").count() == 1 and h["height"] < 110 and p.locator("#hupage button:has-text('Relier')").count() == 1, "Sans autre IA : GUSTAVE seul, et de quoi en relier une", h); photo(p, "seul"); RF.programme = vrai; p.context.close()
    # téléphone : une colonne à la fois
    p = page(390, 844, "dark", True); p.goto(adr()); p.wait_for_selector("#ouvrirhub", state="attached"); p.wait_for_timeout(900); p.evaluate("ouvrirHub()"); p.locator("#hub button:has-text(\"Équipe d'IA\")").first.click(); p.wait_for_timeout(300); p.locator("#hub button:has-text('Agents')").first.click(); p.wait_for_timeout(600); a = p.locator(".noeud").count(); p.click("#huretour"); p.wait_for_timeout(300); c = p.locator("#hub button:has-text('Priorités')").first.is_visible(); l = p.evaluate("document.documentElement.scrollWidth"); dire(a > 3 and c and l <= 390, "Fenêtre étroite : une colonne à la fois, et le retour", (a, c, l)); photo(p, "etroit"); p.context.close()
    p = page(440, 560); p.goto(adr("&rapide")); p.wait_for_selector("#texte:visible"); p.wait_for_timeout(600); dire(p.locator("#visi").count() == 0 and not p.locator("#lisere:visible").count(), "La fenêtre rapide reste nue"); dire(not E, "Aucune erreur dans la page", E[:5]); b.close()
print("\n%s" % ("Tout est bon" if not rates else "%d ÉCHEC(S)" % len(rates))); sys.stdout.flush(); os._exit(bool(rates))
