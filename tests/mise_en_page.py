#!/usr/bin/env python3
# OS XIII — la mise en page des réponses de GUSTAVE : la forme choisie selon la question, un point par source, un bloc aéré sans changer un mot, et ce que la page en dessine.
#   python3 tests/mise_en_page.py          sans Playwright, la partie page est sautée
# Application développée par Matthieu Lamotte.
import os, re, sys, tempfile
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright"))
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--") and os.path.isdir(os.path.join(a, "xiii")) or a.endswith(("compat", "windows"))] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
from xiii import config
P_ = next((d for d in (os.path.join(ICI[0], "partage"), os.path.join(ICI[0], "../../share/xiii")) if os.path.isdir(d)), "")
if P_: config.partage = lambda n: os.path.join(P_, n)
from xiii import conduite, mise_en_page as M, methode
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Mise en page : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
mots = lambda t: re.findall(r"\w+", re.sub(r"(?m)^\s*(?:\d+\.|-) ", "", t.replace("*", "")))

for q, f in (("Comment installer DaVinci Resolve ?", "etapes"), ("Sony FX3 ou FX30 ?", "comparer"), ("Compare la FX3 et la FX30", "comparer"), ("Mon Wi-Fi marche plus", "panne"), ("Résume ce texte", "resume"), ("Donne-moi 5 idées de court métrage", "idees"),
             ("Que sais-tu de Matthieu Lamotte ?", "personne"), ("C'est quoi le ratio 4:2:2 ?", "explique"), ("Un conseil pour éclairer un visage ?", "conseil"), ("Fais le planning de mon tournage", "planning"),
             ("Salut", ""), ("Raconte une blague", ""), ("Écris un mail à mon producteur pour comparer deux devis", ""), ("En une phrase, c'est quoi le bokeh ?", ""), ("Quelle heure est-il ?", "")):
    dire(M.forme(q) == f, "« %s » : %s" % (q, f or "une phrase, sans forme imposée"), M.forme(q))
dire(all(M.consigne(q) for q in ("Comment installer OBS ?", "FX3 ou FX30 ?")) and not M.consigne("Merci"), "la consigne suit la forme")

S = [{"n": 1, "url": "https://fr.linkedin.com/in/x"}, {"n": 2, "url": "https://www.allocine.fr/personne/x"}, {"n": 3, "url": "https://www.malt.fr/profile/x"}, {"n": 4, "url": "https://news.bbc.co.uk/x"}]
bloc = "C'est un réalisateur multicam. Il réalise des captations de concerts depuis 2014 [1]. Il a tourné deux courts métrages [2]. L'un d'eux a été primé en 2024 [2]. Il a mené 22 missions [3]."
r = M.par_source(bloc, S); dire(r.startswith("C'est un réalisateur multicam.\n\n- **LinkedIn** : ") and "\n- **AlloCiné** : Il a tourné deux courts métrages [2]. L'un d'eux" in r and "\n- **Malt** : " in r and r.count("\n- ") == 3, "une recherche : une synthèse, puis un point par source, son nom en gras", r)
dire(mots(re.sub(r"\*\*(LinkedIn|AlloCiné|Malt)\*\* : ", "", r)) == mots(bloc), "aucun mot n'a changé")
dire(M.par_source("Il pleut demain [1].", S) == "Il pleut demain [1]." and M.par_source("- a [1]\n- b [2]" + " c" * 100, S).startswith("- a"), "une réponse courte, ou déjà rangée, reste telle quelle")
dire([M.nom_du_site(s["url"]) for s in S] == ["LinkedIn", "AlloCiné", "Malt", "BBC"] and M.nom_du_site("https://ma-boutique.fr/a") == "Ma Boutique", "le nom du site, pas son adresse")

b = "Le Wi-Fi peut tomber pour plusieurs raisons et la plus fréquente est la box. D'abord, éteins la box pendant dix secondes. Ensuite, rallume-la et attends le voyant vert. Puis relance le Wi-Fi du PC. Enfin, essaie avec un câble."
r = M.embellir(b, "Mon Wi-Fi marche plus"); dire(re.findall(r"(?m)^\d\.", r) == ["1.", "2.", "3.", "4."] and r.startswith("Le Wi-Fi peut tomber"), "des étapes écrites en bloc deviennent une liste numérotée", r)
b = "Trois pistes : 1. Loue la caméra pour le week-end. 2. Achète-la d'occasion sur un site sérieux. 3. Emprunte-la à un ami du métier qui ne tourne pas en ce moment, contre un coup de main sur ton prochain tournage de l'hiver."
r = M.embellir(b, "Que faire ?"); dire(r.count("\n") >= 4 and re.findall(r"(?m)^\d\.", r) == ["1.", "2.", "3."], "une liste écrite sur une seule ligne passe à la ligne", r)
b = " ".join("Voici la phrase numéro %d, assez longue pour compter dans un paragraphe qui prend vraiment trop de place." % i for i in range(9)); r = M.embellir(b, "Pourquoi le ciel est bleu ?")
dire(r.count("\n\n") >= 2 and max(map(len, r.split("\n\n"))) < 420 and mots(r) == mots(b), "un gros bloc est coupé en paragraphes, sans perdre un mot", r)
code = "Voici :\n```python\n" + "print('a'); " * 40 + "\n```"; dire(M.embellir(code, "comment faire") == code, "un programme n'est jamais touché")
lettre = b; dire(M.embellir(lettre, "Écris un mail à mon producteur") == lettre, "un texte écrit pour quelqu'un d'autre reste tel quel")
dire("mise en page" in methode.__doc__.lower() if methode.__doc__ else True, "la Méthode se lit"); C = open(config.partage("methode/24-mise-en-page.md"), encoding="utf-8").read(); n = len(re.findall(r"(?m)^[-!] ", C)); dire(n >= 40, "la Méthode compte %d règles de mise en page" % n)
P = conduite.CHARTE + conduite.PETITE; dire(not re.search(r"(?i)\bjamais de (?:liste|titre)|sans liste\b(?!.*voix)", P), "plus aucune règle n'interdit les listes")

from xiii import recherche as RE_                                    # relu avec de vrais modèles le 26/12 : sans pages lues, ils inventaient les sites et les chiffres
RE_.mode = lambda: "auto"
dire(RE_.demandee("Compare ce que disent plusieurs sites sur la Sony FX3") == "la Sony FX3", "« ce que disent plusieurs sites » : il va lire les sites")
dire(RE_.utile("Compare la Sony FX3 et la FX30 pour un tournage de nuit") and not RE_.utile("Compare mes deux fichiers V1 et V2") and not RE_.utile("Compare le train et l'avion"), "deux appareils précis : leurs chiffres se lisent, ils ne se devinent pas")
S_ = [{"n": 1, "titre": "a", "url": "https://a.fr", "passages": ["Coucher à 16h54 à Paris"]}, {"n": 2, "titre": "b", "url": "https://b.fr", "passages": ["Boydton, Virginie"]}]
x = RE_.verifier("Le soleil se couche à 16h54 à Paris [1].\nLes données concernent uniquement la ville de Boydton, et non la France [2].\nL'extrait ne fournit pas d'heures précises [2].", S_); dire(x == ("Le soleil se couche à 16h54 à Paris [1].", [1]), "une source qui n'apprend rien n'a pas de point", x)
RE_.lire_page = lambda u, delai=10: ("La vraie page", ["Coucher du soleil à 16 h 54 à Paris en décembre."]); y = RE_.enquete("coucher du soleil décembre Paris", R=[{"titre": "Plus d’informations sur a.fr", "url": "https://a.fr/x", "extrait": ""}, {"titre": "b.fr b.fr › accueil › page", "url": "https://b.fr/y", "extrait": ""}]); dire(y and {z["titre"] for z in y} == {"La vraie page"}, "une source porte le titre de sa page, pas celui du moteur", y)
x, _s = RE_.repondre("le coucher du soleil", lambda *a: "Il se couche à 16 h 54 [1] [1].", S=y); dire("[1] [1]" not in x and "[1]" in x, "un numéro de source n'est pas doublé", x)
from xiii import majordome as MJ_
x = "C'est un choix qui offre une flexibilité en montage mais demande plus de puissance.\n\n**Avantages**\n- Plus de marge pour recadrer l'image\n- Une image plus nette sur un grand écran\n\n**Inconvénients**\n- Des fichiers beaucoup plus lourds à stocker\n- Un ordinateur plus puissant pour monter"; dire(MJ_.sans_coupure(x) == x, "une liste sans points finaux reste entière", MJ_.sans_coupure(x))
dire(MJ_.sans_coupure("Première idée. Deuxième idée.\nLa troisième commence bien. Mais la quatr") == "Première idée. Deuxième idée.\nLa troisième commence bien." and MJ_.sans_coupure("- Un point fini.\n- Un autre fini.\n- Un coup") == "- Un point fini.\n- Un autre fini.", "une phrase coupée en plein milieu s'en va, elle seule")
dire(M.embellir("- - Un point\n- **Un autre**") == "- Un point\n- **Un autre**", "un tiret doublé redevient un point")
dire(M.forme("Quels sont les avantages et les inconvénients de la 4K ?") == "pour_contre" and "Pas de tableau" in M.consigne("les avantages et les inconvénients de la 4K"), "avantages et inconvénients : deux listes, pas un tableau")
dire(M.embellir("**Forme :** La FX3 est mieux.") == "La FX3 est mieux.", "le nom de la consigne ne se voit jamais")
try: from playwright.sync_api import sync_playwright
except ImportError: print("SAUTÉ     Playwright n'est pas installé"); sys.exit(len(rates))
from xiii import cerveau, gustave as G, page_locale as L, vitesse as V
G.ecrire_etat(actif="standard", ctx=32768, nom="Équilibré", etape="pret", places=1); G.notifier = lambda *a, **k: None; G.pret = G.repond = lambda: True; G.guide = lambda k: False; cerveau.moteur = lambda usage="chat": (G.API, "gustave", ""); V.conseil = lambda: False; G.regler(puissance_vue=1); s = L.ouvrir(0)
T = """Il est **réalisateur**, et *monteur*.

- **LinkedIn** : depuis `2014` [1].
- **Malt** : 22 missions.
   - dont 4 en 2026

| Caméra | Prix |
|---|---|
| FX3 | 4 200 € |

### Ensuite

1. Appelle-le.
2. Écris-lui.

- [x] fait
- [ ] à faire

> Une citation.

<img src=x onerror=alert(1)> 2 * 3 * 4 et mon_fichier_final.txt"""
with sync_playwright() as w:
    b = w.chromium.launch(); p = b.new_page(); E = []; p.on("pageerror", lambda e: E.append(str(e))); p.goto(L.adresse(s.server_port, "")); p.wait_for_selector("#texte", state="attached"); p.wait_for_timeout(800)
    x = p.evaluate("t => { const e = mise(t), n = s => e.querySelectorAll(s).length; return { gras: n('b'), it: n('em'), ul: n('ul'), li: n('li'), table: n('table'), th: n('th'), h: n('h3,h4'), ol: n('ol'), cases: n('.pcoche'), fait: n('.faite'), cite: n('blockquote'), img: n('img'), texte: e.textContent }; }", T)
    dire(x["gras"] == 3 and x["it"] == 1 and x["table"] == 1 and x["th"] == 2 and x["h"] == 1 and x["ol"] == 1 and x["cases"] == 2 and x["fait"] == 1 and x["cite"] == 1 and x["ul"] == 2 and x["li"] == 7, "la page dessine gras, listes, tableau, titre, cases et citation", x)
    dire(x["img"] == 0 and "<img src=x" in x["texte"] and "2 * 3 * 4" in x["texte"] and "mon_fichier_final.txt" in x["texte"], "du HTML reste du texte, un calcul et un nom de fichier aussi")
    v = p.evaluate("""t => new Promise(ok => { occuper(true); let i = 0, vu = false; const f = setInterval(() => { i += 7; montrer({ t: 'flux', texte: t.slice(0, i) }); if (brouillon?.querySelector('b') && i < t.length) vu = true; if (i >= t.length) { clearInterval(f); setTimeout(() => { const h = brouillon.innerHTML === mise(t).innerHTML; occuper(false); ok([h, vu]); }, 400); } }, 12); })""", T)
    dire(v == [True, True], "pendant qu'il écrit, la mise en page est déjà là, et la fin est identique", v)
    t = p.evaluate("t => { const g = (t + '\\n\\n').repeat(60), a = performance.now(); mise(g); return performance.now() - a; }", T); dire(t < 400, "une réponse de %d lignes se dessine en %d ms" % (60 * len(T.split("\n")), t), t); dire(not E, "la page n'a pas d'erreur", E); b.close()
print("%d raté(s)" % len(rates)); sys.exit(min(len(rates), 9))
