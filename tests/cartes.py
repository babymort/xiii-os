# OS XIII — les cartes dans la réponse (GL14), un dossier joint entier (GU17) et la barre de progression (N4), dans la vraie page.
#   python3 tests/cartes.py [CHEMINS DU CERVEAU] [--vues=DOSSIER]
# Application développée par Matthieu Lamotte.
import json, os, re, sys, tempfile, time
VRAI = os.path.expanduser("~"); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_RUNTIME_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]; os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(os.environ.get("LOCALAPPDATA", VRAI), "ms-playwright") if sys.platform == "win32" else os.path.join(VRAI, ".cache/ms-playwright"))
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P_ = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P_): config.partage = lambda n: os.path.join(P_, n)
import threading
from xiii import cartes as K, cerveau as C, distance as D, gustave as G, oreille as O, page_locale as L, pieces as P, progres as PG, projet_ia as PI
rates = []
def dire(ok, quoi, plus=""): print("%-10sGUSTAVE, cartes : %s%s" % ("OK" if ok else "ÉCHEC", quoi, "" if ok else "  → %r" % (plus,)), flush=True); ok or rates.append(quoi)
G.ecrire_etat(actif="mini", ctx=8192, nom="Rapide", etape="pret", places=1); G.pret = G.repond = lambda: True; G.materiel = lambda: {"ram": 15.8, "avx2": True, "vram": 0, "gpu": "", "coeurs": 4}; O.veiller = lambda: None; G.regler(puissance_vue=1)
dire("```quiz" in K.pour("Fais-moi un quiz sur les optiques") and "::" in K.pour("prépare des fiches de révision sur le son") and "graphique" in K.pour("Montre-moi ces dépenses en graphique : décor 400 €, son 200 €"), "la forme n'est donnée que si la demande en veut une"); dire(not any(map(K.pour, ("Fais un graphique dans un fichier Excel", "Écris une page avec un quiz", "Quelle heure est-il ?", "Explique cette courbe"))), "et jamais sinon", [K.pour(x)[:30] for x in ("Fais un graphique dans un fichier Excel", "Écris une page avec un quiz", "Explique cette courbe")])

r = K.repondre("Montre-moi en graphique : décor 400 €, son 250,50 €, repas 180 € et location 1 200 €"); dire(r.startswith("```graphique\nTes chiffres\nDécor : 400 €\nSon : 250,50 €\nRepas : 180 €\nLocation : 1 200 €\n```") and "2030,5 €" in r, "les chiffres sont dans la demande : dessinés sans modèle, total juste", r); r = K.repondre("Fais une courbe de mes vues : lundi 120, mardi 340, mercredi 280"); dire(r == "```graphique\ncourbe\nMes vues\nLundi : 120\nMardi : 340\nMercredi : 280\n```", "une courbe, avec son titre", r)
dire([K.repondre(x) for x in ("Fais un graphique : des ventes", "Fais un graphique Excel : a 1, b 2", "graphique : son 200 €, durée 3 h", "Voici : a 1, b 2")] == [None] * 4, "sinon, il laisse faire le modèle")
M_ = type("M", (), {"modele": lambda s, c, m, **k: (setattr(s, "vu", (m, k)), json.dumps({"L": [{"question": "Q%d ?" % i, "juste": "a", "fausses": ["b", "c"], "pourquoi": "car"} for i in range(k["response_format"]["json_schema"]["schema"]["properties"]["L"]["maxItems"])]}))[1]})(); note = os.path.join(H, "cours.txt"); open(note, "w", encoding="utf-8").write("Le Nagra date de 1951.")
r = K.ecrire(M_, "Fais un quiz de trois questions sur ce cours\nFichier joint : " + note); dire(r.count("? Q") == 3 and r.startswith("```quiz\n? Q0 ?\n+ a\n- b\n- c\n> car") and "1951" in M_.vu[0][0]["content"], "le petit modèle remplit une forme imposée, à partir du fichier joint", r); dire(K.ecrire(M_, "Quelle heure est-il ?") is None, "et seulement pour ça")
D_ = lambda q, petit=True: type("D", (), {"messages": [{"role": "user", "content": q}], "renfort": "", "petit": lambda s: petit})()
r = K.finir(D_("Prépare un quiz de deux questions"), "Voici.\n```json\n? Une ?\n- a\n+ b\n> oui\n\n? Sans réponse ?\n- a\n- b\n? Deux bonnes ?\n+ a\n+ b\n? Autre ?\n+ c\n- d\n? Trop ?\n+ e\n- f"); dire(r == "Voici.\n```quiz\n? Une ?\n- a\n+ b\n> oui\n? Autre ?\n+ c\n- d\n```\n\n" + K.AVIS, "un quiz bancal est remis d'aplomb, et un petit modèle le dit", r)
r = K.finir(D_("fais trois fiches de révision", False), "```fiches\nA :: 1\nA :: 2\nB :: 3\nC :: 4\nD :: 5\n```"); dire(r == "```fiches\nA :: 1\nB :: 3\nC :: 4\n```", "les fiches : autant que demandé, sans doublon", r); dire(K.finir(D_("Écris un script"), "```python\nx = 1\n```") == "```python\nx = 1\n```", "du code reste du code")

# --- un dossier
d = os.path.join(H, "Film"); os.makedirs(os.path.join(d, "textes", "node_modules")); [open(os.path.join(d, n), "w", encoding="utf-8").write(t) for n, t in (("note.md", "Tournage mardi"), ("textes/scene.txt", "INT. NUIT"), ("textes/node_modules/x.js", "non"), (".env", "CLE=secret"))]; t = P.lire(d)["texte"]
dire("2 fichiers" in t and "Tournage mardi" in t and "INT. NUIT" in t and "secret" not in t and "node_modules" not in t, "un dossier joint se lit en entier, sous-dossiers compris, sans ses clés", t)
B_ = lambda b: (lambda n, _b=[b]: (_b[0][:n], _b.__setitem__(0, _b[0][n:]))[0]); p = D.recevoir("a.txt", 3, B_(b"abc"), None, "Mon film/../../etc/sous", "ab1"); dire(p.replace("\\", "/").endswith("GUSTAVE/Mon film ab1/etc/sous/a.txt") and ".." not in p, "reçu, il garde sa forme et ne sort pas de son dossier", p)

# --- la barre : ce que dit le serveur
class F_:
    id = "c1"
    def __init__(s): s.d = type("D", (), {"plan": [], "niveau": "moyen", "arret": threading.Event(), "ecran": None})()
f = F_(); f.d.plan = [{"texte": "Lire", "etat": "fait"}, {"texte": "Écrire", "etat": "en_cours"}]; FORME_ = PG.FORME; PG.FORME = ""; dire(PG.suivre(f) is None and FORME_ == "collee", "elle est collée au champ ; tant que sa forme n'est pas choisie, elle ne se montre pas"); PG.FORME = "collee"
dire(PG.suivre(f)["L"] == [["Lire", "fait"], ["Écrire", "en_cours"]], "un plan : ses étapes", PG.suivre(f)); f.d.plan = []; dire(PG.suivre(f) is None and PG.reglage()["reponse"] is False, "une réponse simple : rien par défaut"); PG.ordonner({"cle": "reponse", "valeur": True}); dire(PG.suivre(f)["s"] is None, "en option : pas de durée inventée tant qu'il n'a pas d'exemple"); [PG.durer(f, s) for s in (8, 10, 30)]; dire(PG.suivre(f)["s"] == 10, "puis la durée habituelle", PG.suivre(f)); PG.ordonner({"cle": "projet", "valeur": False}); f.d.plan = [{"texte": "a", "etat": "fait"}] * 3; dire("L" not in PG.suivre(f), "les étapes s'éteignent aussi"); PG.ordonner({"cle": "projet", "valeur": True}); PG.ordonner({"cle": "reponse", "valeur": False})
p = PI.creer("c2", "Jeu", ""); p["saisons"] = [{"nom": "Une", "but": "", "audit": {}, "etapes": [dict(PI._etape({"texte": x}), etat=e) for x, e in (("Salles", "fait"), ("Tirs", "en_cours"), ("Boss", "a_faire"))]}]; PI.garder(p); f.id = "c2"; f.d.plan = [{"texte": "Code, par Claude", "etat": "fait"}, {"texte": "Images, par GUSTAVE", "etat": "en_cours"}]; r = PG.suivre(f); dire([x[1] for x in r["L"]] == ["fait", "en_cours", "a_faire"] and r["part"] == .5, "un projet : sa feuille de route, et la part faite de l'étape", r)

REPONSE = """Voilà.

```quiz
? Combien d'images par seconde au cinéma ?
- 30
+ 24
- 50
> La cadence des salles depuis le parlant.
? Que règle le diaphragme ?
+ La lumière
- Le son
```

```fiches
f/1,4 :: Beaucoup de lumière
f/16 :: Peu de lumière
```

```graphique
Dépenses de mars
Location : 1 200 €
Décor : 450,50 €
Repas : 300 €
```

```graphique
courbe
Vues par semaine
S1 : 120
S2 : 340
S3 : 280
```

```quiz
pas un quiz
```

| Poste | Prix | Date |
|---|---|---|
| Son | 200 € | 12/03 |
| Décor | 1 450 € | 02/03 |
| Image | 90 € | 25/02 |
| Repas | 300 € | 01/04 |
"""
def page():
    try: from playwright.sync_api import sync_playwright
    except ImportError: return print("SAUTÉ     la page : Playwright n'est pas installé")
    vues = next((a[7:] for a in sys.argv if a.startswith("--vues=")), ""); vues and os.makedirs(vues, exist_ok=True); s = L.ouvrir(0); va = threading.Event()
    def tour(d):
        if "plan" in d.messages[-1]["content"]:
            for k in range(3): d.plan = [{"texte": x, "etat": "fait" if i < k else "en_cours" if i == k else "a_faire"} for i, x in enumerate(("Lire les notes", "Écrire le découpage", "Ranger le tout"))]; d.ecran.plan(d.plan); k == 1 and va.wait(60)
            return {"role": "assistant", "content": "Fini."}
        return {"role": "assistant", "content": REPONSE}
    C.Dialogue.tour = tour; C.Dialogue.petit = lambda s: False
    with sync_playwright() as w:
        b = w.chromium.launch(channel=os.environ.get("GUSTAVE_NAVIGATEUR") or None, env={**os.environ, "HOME": VRAI, "USERPROFILE": VRAI}); X = []; g = b.new_context(viewport={"width": 1240, "height": 1000}).new_page(); g.on("pageerror", lambda e: X.append(str(e))); photo = lambda n: vues and (g.wait_for_timeout(500), g.screenshot(path=os.path.join(vues, n + ".png")))
        g.goto(L.adresse(s.server_port)); g.wait_for_selector("#ouvriroral", state="attached", timeout=15000); g.fill("#texte", "Écris ma fiche"); g.press("#texte", "Enter"); g.wait_for_selector(".carte-rep.quiz", timeout=20000); g.wait_for_selector(".mesure, .rep .tableau-bloc")
        dire([g.locator(".carte-rep." + k).count() for k in ("quiz", "fiches", "graphe")] == [1, 1, 2] and g.locator(".rep pre").count() == 1, "quiz, fiches et graphiques se dessinent ; un bloc mal écrit reste du texte"); photo("cartes-bas"); g.locator(".carte-rep.quiz").scroll_into_view_if_needed()
        g.click(".quiz-r:text-is('30')"); dire("Non, c'est « 24 »" in g.inner_text(".quiz-dit") and "parlant" in g.inner_text(".quiz-dit"), "une erreur s'explique"); photo("cartes-quiz"); g.click("text=Question suivante"); g.click(".quiz-r:text-is('La lumière')"); g.click("text=Voir le résultat"); dire(g.inner_text(".quiz h4") == "1 sur 2", "le score est juste", g.inner_text(".quiz h4"))
        g.click(".fiche-face"); dire("Beaucoup de lumière" in g.inner_text(".fiche-face"), "une fiche se retourne"); g.click("text=Je la sais"); dire("f/16" in g.inner_text(".fiche-face") and "1 à revoir sur 2" in g.inner_text(".fiches"), "celles qu'on sait s'en vont"); dire("450,5 €" in g.inner_text(".graphe dl"), "les nombres restent justes", g.inner_text(".graphe dl"))
        col = lambda: g.evaluate("[...document.querySelectorAll('.tableau-bloc tbody tr')].map(r => r.cells[0].textContent)"); g.click(".tri:has-text('Prix')"); a = col(); g.click(".tri:has-text('Prix')"); c = col(); g.click(".tri:has-text('Date')"); e = col(); dire(a == ["Image", "Son", "Repas", "Décor"] and c == a[::-1] and e == ["Image", "Décor", "Son", "Repas"], "un tableau se trie, prix et dates compris", (a, c, e)); photo("cartes-tableau")
        g.evaluate("""() => { const f = (n, t) => ({ name: n, isDirectory: false, file: ok => ok(new File([t], n)) }), d = (n, L) => ({ name: n, isDirectory: true, createReader: () => { let fini = false; return { readEntries: ok => { ok(fini ? [] : L); fini = true; } }; } }); return joindreDossier(d("Repérages", [f("lieux.txt", "Lille"), d("photos", [f("a.txt", "img")]), d(".git", [f("x", "y")])])); }"""); dire("Repérages, 2 fichiers" in g.inner_text("#joints"), "un dossier déposé se joint d'un bloc", g.inner_text("#joints")); q = os.path.expanduser(g.evaluate("joints[0].chemin")); dire(sorted(os.listdir(q)) == ["lieux.txt", "photos"] and "Lille" in P.lire(q)["texte"], "il arrive entier et se lit", q); g.evaluate("joints = []; dessinerJoints()")
        for forme in ("collee", "posee"):
            PG.FORME = forme; va.clear(); g.fill("#texte", "Suis un plan"); g.press("#texte", "Enter"); g.wait_for_selector(".pt.ici", timeout=15000); g.wait_for_selector("#progres >> text=1 sur 3"); dire(g.locator(".pt").count() == 3 and "Écrire le découpage" in g.inner_text("#progres") and g.locator(".pt.fait").count() == 1, "la barre « %s » suit le plan" % forme); photo("barre-" + forme); g.set_viewport_size({"width": 390, "height": 800}); photo("barre-tel-" + forme); g.wait_for_timeout(300); dire(g.evaluate("document.documentElement.scrollWidth <= innerWidth"), "sans déborder sur un téléphone", g.evaluate("[...document.querySelectorAll('*')].filter(e => e.getBoundingClientRect().right > innerWidth + 1).slice(0, 6).map(e => e.tagName + '#' + e.id + '.' + e.className)")); g.set_viewport_size({"width": 1240, "height": 1000}); va.set(); g.wait_for_selector("#progres", state="hidden", timeout=15000); dire(g.locator(".bord, .lisere").count() == 0, "elle disparaît à la fin")
        dire(not X, "aucune erreur dans la page", X); b.close()
page()
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(1 if rates else 0)
