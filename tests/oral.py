#!/usr/bin/env python3
# OS XIII — essais de GUSTAVE à voix haute (GU13, GL12) : l'appel par son nom, le micro, la conversation parlée dans un vrai navigateur.
#   python3 tests/oral.py [CHEMINS DU CERVEAU]            faux modèles, faux micro ; la page est sautée sans Playwright
#   python3 tests/oral.py --reel     avec les vrais modèles d'écoute et une vraie voix : 130 Mo à télécharger
# Application développée par Matthieu Lamotte.
import array, io, json, math, os, re, subprocess, sys, tarfile, tempfile, threading, time, traceback, wave
VRAI = os.path.expanduser("~"); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_RUNTIME_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]; os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(os.environ.get("LOCALAPPDATA", VRAI), "ms-playwright") if sys.platform == "win32" else os.path.join(VRAI, ".cache/ms-playwright"))
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P_ = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P_): config.partage = lambda n: os.path.join(P_, n)
from xiii import accords as A, cerveau as C, distance as D, ecoute as E, ecoute_moteur as M, gustave as G, oreille as O, page_locale as L, parole as P, regard as V, vitesse as VT
rates = []; VOIX = {"on": True}
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "GUSTAVE, voix haute : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
def attendre(f, s=20):
    fin = time.time() + s
    while time.time() < fin:
        if f(): return True
        time.sleep(.05)
    return False
G.notifier = lambda *a, **k: None

# ---------------------------------------------------------------- l'appel
def phrase(t, trou=None):
    """Des mots et leurs temps, comme les rend le moteur ; trou : un silence d'une seconde avant ce mot."""
    T, Q, q = [], [], 0.0
    for i, m in enumerate(t.split()): q += 1.0 if i == trou else 0; T += [" " + m[:2], m[2:]] if len(m) > 2 else [" " + m]; Q += [q, q + .1][:2 if len(m) > 2 else 1]; q += .3
    return M.mots([x for x in T if x], Q)
OUI = ["Gustave quelle heure est-il", "Dis Gustave lance la musique", "Hé Gustave tu es là", "Bon ben Gustave", "Dégustave lance la musique", "GUSTAVO !"]; NON = ["J'ai vu Gustave hier", "Auguste a vu la vache", "Le buste de Voltaire", "Je demande souvent à Gustave de ranger"]
dire([M.appel(phrase(t)) >= 0 for t in OUI] == [True, True, True, False, True, True], "« Gustave » au début d'une phrase l'appelle", [t for t in OUI if M.appel(phrase(t)) < 0]); dire(not [t for t in NON if M.appel(phrase(t)) >= 0], "parler de lui ne l'appelle pas", [t for t in NON if M.appel(phrase(t)) >= 0]); dire(M.appel(phrase("il pleut encore Gustave ferme la fenêtre", 3)) == 3, "après un silence, son nom l'appelle au milieu d'une discussion")
Q = {"Gustave, quelle heure est-il ?": "quelle heure est-il ?", "Bustard, ouvre mon projet": "ouvre mon projet", "Dig Gustave lance la musique.": "lance la musique.", "Gustave !": "", "Ok Gustave, sors l'œuf du four": "sors l'œuf du four", "Auguste a vu la vache": None, "Le buste de Voltaire": None, "Juste avant midi": None, "Costaud, ce type": None}
dire({t: O.sans_nom(t) for t in Q} == Q, "le nom est retiré de la question, même mal écrit", {t: O.sans_nom(t) for t in Q if O.sans_nom(t) != Q[t]})
O.ecoute.meilleur = lambda: "fine"; dit = [""]; vrai_t = E.transcrire; E.transcrire = lambda s: dit[0]; F = []
for t, leger in (("Gustave, éteins la lumière", "éteint la lumière"), ("Auguste a vu la vache", "a vu la vache"), ("Juste.", ""), ("Mon bus tarde", "tarde")): dit[0] = t; F.append(O.entendu(b"", leger))
dire(F == ["éteins la lumière", None, "", None], "le modèle précis relit la phrase : il corrige, ou dit que ce n'était pas un appel", F); E.transcrire = vrai_t; O.ecoute.meilleur = (lambda: "fine" if E.pret("fine") and E.possible("fine") else "legere" if E.pret("legere") else "")

# le guet, avec un faux moteur : le nom arrive quand on lui a donné assez de son
class Moteur:
    def __init__(s, t, a): s.t, s.a = t, a
    def create_stream(s): return type("F", (), {"n": 0, "accept_waveform": lambda f, _h, x: setattr(f, "n", f.n + len(x))})()
    def is_ready(s, f): return False
    def tokens(s, f): return s.t if f.n > s.a else []
    def timestamps(s, f): return [.5 + .2 * i for i in range(len(s.t))] if f.n > s.a else []
try: import numpy
except ImportError: numpy = None
if numpy:
    sinus = lambda v, n: [array.array("h", [int(v * 32767 * math.sin(i * .3)) for i in range(M.PAS)]).tobytes()] * n
    def guet(t, a, son): g = M.Guet(Moteur(t, a)); return [r for x in son for r in g.entendre(x)], g
    r, g = guet([" Gustave", " quelle", " heure"], 8000, sinus(.0002, 20) + sinus(.2, 15) + sinus(.0002, 12)); dire([sorted(x)[0] for x in r] == ["nom", "phrase"] and r[1]["texte"] == "quelle heure" and len(r[1]["phrase"]) > 20000 and g.s is None, "le nom est annoncé tout de suite, la phrase quand la personne se tait", [{k: str(v)[:20] for k, v in x.items()} for x in r])
    r, g = guet([" il", " pleut"], 8000, sinus(.0002, 5) + sinus(.2, 15) + sinus(.0002, 12)); dire(not r and g.s is None, "une phrase sans son nom est oubliée", r); g = M.Guet(Moteur([], 0)); [g.entendre(x) for x in sinus(.02, 260)]; dire(g.s is None or len(g.son) < 90, "un bruit continu devient le silence de la pièce")
    g = M.Guet(Moteur([" Gustave"], 8000)); r = [y for x in sinus(.0002, 20) + sinus(.2, 9) + sinus(.0002, 12) for y in g.entendre(x)]; dire([sorted(x)[0] for x in r] == ["nom", "phrase"] and r[1]["texte"] == "" and g.suite == 90 - 2 or g.suite > 60, "« Gustave » tout seul : il garde l'oreille ouverte", (g.suite, len(r)))
    g.R = Moteur([" quelle", " heure", " est-il"], 6000); r = [y for x in sinus(.0002, 8) + sinus(.2, 1) + sinus(.0002, 12) + sinus(.2, 12) + sinus(.0002, 12) for y in g.entendre(x)]; dire([sorted(x)[0] for x in r] == ["parle", "phrase"] and r[1]["suite"] and r[1]["texte"] == "quelle heure est-il" and not g.suite, "la phrase d'après est pour lui, sans redire son nom ; une porte qui claque ne compte pas", [{k: str(v)[:20] for k, v in x.items()} for x in r])
    r = [y for x in sinus(.0002, 8) + sinus(.2, 12) + sinus(.0002, 12) for y in g.entendre(x)]; dire(not r, "la suivante, non", r); g.suite = 5; r = [y for x in sinus(.0002, 8) for y in g.entendre(x)]; dire(r == [{"rien": True}], "personne ne parle : il le dit, et se remet à guetter", r)

# ---------------------------------------------------------------- ce qui se dit
from xiii import lecture as LE
for a, b in {"Il est 14 h 30, on a 1 200 € et 21 % de marge.": "Il est quatorze heures trente, on a mille deux cents euros et vingt et un pour cent de marge.", "Le 01/01/2027 à 9:05, il fera -3,5 °C.": "Le premier janvier deux mille vingt-sept à neuf heures cinq, il fera moins trois virgule cinq degrés.",
             "Appelle le 06 12 34 56 78.": "Appelle le zéro six, douze, trente-quatre, cinquante-six, soixante-dix-huit.", "Une image 1920x1080 à 25 fps": "Une image mille neuf cent vingt par mille quatre-vingts à vingt-cinq images par seconde", "Le XIXe siècle, la 2e prise, le 1er mars, Louis XIV.": "Le dix-neuvième siècle, la deuxième prise, le premier mars, Louis quatorze.",
             "La v0.65 pèse 3,05 Go.": "La version zéro point soixante-cinq pèse trois virgule zéro cinq gigas.", "1 min, 21 min, 0,75 L, 45 kWh, 18 m²": "une minute, vingt et une minutes, zéro virgule soixante-quinze litre, quarante-cinq kilowattheures, dix-huit mètres carrés", "10-20 personnes, 3/4 du plan, 16/9": "dix à vingt personnes, trois quarts du plan, seize neuvièmes", "71, 80, 81, 91, 200, 1999": "soixante et onze, quatre-vingts, quatre-vingt-un, quatre-vingt-onze, deux cents, mille neuf cent quatre-vingt-dix-neuf"}.items(): dire(LE.a_dire(a) == b, "se dit « %s »" % b[:60], LE.a_dire(a))
for a, b in {"Paris est belle.\n\nSources :\n- [Le Monde](https://lemonde.fr/x)\n- https://a.b\n": "Paris est belle.", "C'est ouvert [1][2] (source : Wikipédia).": "C'est ouvert.", "Le pont rouvre lundi. Sources : [A](http://a), [B](http://b)": "Le pont rouvre lundi.", "Les sources du Nil sont en Afrique.": "Les sources du Nil sont en Afrique."}.items(): dire(LE.a_dire(a) == b, "ni sources ni renvois : « %s »" % b, LE.a_dire(a))
dire([k for k, _t in LE.morceaux("Il a dit « I would like to have a cup of tea with you », puis il est parti.")] == ["fr", "en", "fr"] and LE.langue("Hola, no es muy difícil para mi") == "es" and LE.langue("Le planning du shooting est prêt") == "fr", "une phrase étrangère garde sa langue")

# ---------------------------------------------------------------- le guet dans son programme, les réglages, la pause
faux = os.path.join(H, "guet.py"); open(faux, "w", encoding="utf-8").write('''import sys, json, time, base64, threading
print(json.dumps({"pret": True}), flush=True)
for l in sys.stdin:
    d = json.loads(l)
    if d.get("mesure"): print(json.dumps({"niveau": .5}), flush=True)
    if "crie" in d: print(json.dumps({"nom": True}), flush=True); print(json.dumps({"phrase": base64.b64encode(b"\\0" * 32000).decode(), "texte": d["crie"]}), flush=True)
    if d.get("meurs"): print(json.dumps({"erreur": "aucun micro"}), flush=True); sys.exit(1)
''')
la = {"on": False}; E.pret = lambda g="": la["on"]; prep = []; E.preparer = lambda vite=False: prep.append(vite); O.ecoute.meilleur = lambda: "legere"; E.commande = lambda g, *s: ["legere", "b", "m"]; vus = []; O.montrer[0] = vus.append
vrai_p = subprocess.Popen; lances = []
class Faux(vrai_p):
    def __init__(s, c, **k): lances.append(list(c)); vrai_p.__init__(s, [sys.executable, "-u", faux] if c[:1] == ["guet"] or "guet" in c else c, **k)
O.subprocess = type("S", (), {"Popen": Faux, "PIPE": subprocess.PIPE, "DEVNULL": subprocess.DEVNULL, "run": staticmethod(subprocess.run), "SubprocessError": subprocess.SubprocessError}); O.micros = lambda: [("rode", "Rode NT-USB")]; VT.jeu = lambda: False
r = O.panneau(); dire(not r["reglage"]["nom"] and "pas ouvert" in r["dit"] and not lances, "éteint au départ : le micro n'est pas ouvert"); r = O.ordonner({"faire": "regler", "nom": True}); dire(prep and r["etat"] == "prepare" and not lances, "allumé sans l'écoute : elle se télécharge d'abord", r["etat"])
la["on"] = True; O.tour(); attendre(lambda: O._g["etat"] == "ecoute"); dire(O.panneau()["dit"] == "Il guette « Gustave »." and len(lances) == 1 and lances[0][-2:] == ["", "normale"], "le guet démarre", lances)
O._ordre(crie="quelle heure est-il ?"); attendre(lambda: O.appel().get("etat") == "demande"); a = O.appel(); dire(vus and a["texte"] == "Quelle heure est-il ?" and a["n"], "« Gustave, quelle heure est-il ? » montre la fenêtre et pose la question", a)
time.sleep(.2); O._ordre(crie=""); attendre(lambda: O.appel().get("etat") == "ecoute"); dire(O.appel().get("etat") == "ecoute" and O.appel()["n"] != a["n"], "le nom seul : il écoute la suite"); O._a["t"] = 1; dire(O.appel() == {"n": 0}, "un vieil appel ne se rejoue pas")
O.ordonner({"faire": "pause", "duree": 9}); O.tour(); dire(O._g["etat"] == "parle" and O._g["p"], "pendant qu'il parle, il ne s'écoute pas"); O.ordonner({"faire": "reprendre"}); time.sleep(.7); O.tour(); dire(O._g["etat"] == "ecoute", "puis il reprend")
VT.jeu = lambda: True; O.tour(); dire(O._g["p"] is None and O._g["etat"] == "jeu", "un jeu en plein écran : le micro est lâché"); VT.jeu = lambda: False; O.tour(); attendre(lambda: O._g["etat"] == "ecoute")
O.ordonner({"faire": "regler", "sens": "haute", "micro": "rode"}); attendre(lambda: O._g["etat"] == "ecoute"); dire(lances[-1][-2:] == ["rode", "haute"], "un autre micro : le guet repart avec lui", lances[-1])
try: O.ordonner({"faire": "regler", "micro": "inconnu"}); dire(False, "un micro débranché est refusé")
except ValueError: dire(True, "un micro débranché est refusé")
n = len(vus); O.ordonner({"faire": "essayer"}); time.sleep(.3); O._ordre(crie="essai"); attendre(lambda: O.appel().get("texte") == "Essai"); dire(len(vus) == n and O.panneau()["niveau"] is not None, "l'essai des réglages n'ouvre pas la fenêtre rapide"); O._g["mesure"] = 0
O._ordre(meurs=True); attendre(lambda: O._g["p"] is None); r = O.panneau(); dire(r["alerte"] and "Aucun micro" in r["dit"] and O._g["apres"] > time.time(), "micro débranché : c'est dit, et il réessaiera", r["dit"]); O.ordonner({"faire": "regler", "nom": False}); O.tour(); dire(O._g["p"] is None and O.panneau()["dit"].startswith("Éteint"), "éteint : le micro est refermé")
os.environ["XDG_RUNTIME_DIR"] = H; O._noter(n=7, texte="Bonjour", etat="demande"); vieux = dict(O._a); O._a.update(n=0, t=0); x = O.appel(); dire(G.WINDOWS or x["texte"] == "Bonjour" and oct(os.stat(H + "/xiii-oreille-appel.json").st_mode)[-3:] == "600", "la fenêtre rapide, dans un autre programme, reçoit l'appel", x); O.suspendre(5); O._g["pause"] = 0; dire(G.WINDOWS or O._en_pause(), "et le fait taire"); os.environ.pop("XDG_RUNTIME_DIR"); O.reprendre()

# ---------------------------------------------------------------- la page
def bip(s=.4, hz=16000):
    o = io.BytesIO(); w = wave.open(o, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(hz); w.writeframes(array.array("h", [int(6000 * math.sin(i * .15)) for i in range(int(s * hz))]).tobytes()); w.close(); return o.getvalue()
vues_ = next((a[7:] for a in sys.argv if a.startswith("--vues=")), ""); vues_ and os.makedirs(vues_, exist_ok=True)
def page():
    try: from playwright.sync_api import sync_playwright
    except ImportError: return print("SAUTÉ     la page : Playwright n'est pas installé")
    from xiii import renfort as RF
    G.ecrire_etat(actif="mini", ctx=8192, nom="Rapide", etape="pret", places=1); G.pret = G.repond = lambda: True; G.guide = lambda k: False; G.materiel = lambda: {"ram": 15.8, "avx2": True, "vram": 0, "gpu": "", "coeurs": 4}; G.regler(puissance_vue=1); RF.programme = lambda k: None; O.veiller = lambda: None
    os.makedirs(P._d("siwis")); open(P._d("siwis", "pret"), "w").close(); P.regler({"voix": "siwis"}); lus = []; entendus = []; TX = ["Quel est le premier jour du tournage ?", "Et le dernier ?", "Merci Gustave."]; tons = []
    def dire_(t, *a, **k):
        if t not in ("Attends, je regarde.", "Laisse-moi deux secondes.", "Hmm, je réfléchis."): lus.append(t)          # sur une machine lente, il prévient qu'il cherche : tests/parle.py s'en occupe
        return bip()
    P.dire = dire_; P.jouer = lambda w: lus.append("PC"); E.transcrire = lambda s: (entendus.append(len(s)), TX[min(len(entendus), len(TX)) - 1])[1]
    REP = "Le tournage commence mardi. Prévois la lumière douce dès huit heures ! Tu veux la liste ?"
    parti = [0]; avant = D.Fil.demander
    def demander(f, *a, **k):                                          # ce que coûte GUSTAVE avant d'écrire son premier mot ; au-delà de trois secondes, on dit où il en est
        parti[0] = time.time()
        def ou():
            if parti[0] and time.time() - parti[0] > 2.9: [print("INFO      lent ici :", " < ".join("%s:%d" % (os.path.basename(x.filename), x.lineno) for x in reversed(traceback.extract_stack(p)[-9:]))) for i, p in sys._current_frames().items() if any("penser" in x.name for x in traceback.extract_stack(p))]
        for s in (3, 6, 10): threading.Timer(s, ou).start()
        return avant(f, *a, **k)
    D.Fil.demander = demander
    def tour(s):
        print("INFO      avant le premier mot : %.1f s" % (time.time() - parti[0]), flush=True); parti[0] = 0
        tons.append(s.messages[-1].get("ton", ""))
        for i in range(0, len(REP), 9): s.ecran.flux(REP[:i]); time.sleep(.02)
        return {"role": "assistant", "content": REP}
    C.Dialogue.tour = tour; mic = os.path.join(H, "micro.wav"); hz = 48000
    with wave.open(mic, "wb") as w:                                    # trois « phrases » : deux secondes de silence, une seconde et demie de son, puis de quoi laisser répondre
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(hz)
        for _ in range(3): w.writeframes(b"\0\0" * int(hz * 3.2)); w.writeframes(array.array("h", [int(9000 * math.sin(i * .05) * (.6 + .4 * math.sin(i * .0009))) for i in range(int(hz * 1.5))]).tobytes()); w.writeframes(b"\0\0" * int(hz * 20))
    s = L.ouvrir(0)
    with sync_playwright() as w:
        args = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-audio-capture=%s" % mic]; b = w.chromium.launch(args=args, channel=os.environ.get("GUSTAVE_NAVIGATEUR") or None, env={**os.environ, "HOME": VRAI, "USERPROFILE": VRAI}); X = []; c = b.new_context(viewport={"width": 1100, "height": 760}, permissions=["microphone"]); g = c.new_page(); g.on("pageerror", lambda e: X.append(str(e)))
        g.goto(L.adresse(s.server_port)); g.wait_for_selector("#ouvriroral:visible", timeout=15000); dire(not g.is_visible("#envoyer"), "zone vide : le bouton propose de parler"); g.fill("#texte", "a"); dire(g.is_visible("#envoyer") and not g.is_visible("#ouvriroral"), "dès qu'on écrit, il redevient « Envoyer »"); g.fill("#texte", ""); g.evaluate("window.essaiVus = []; new MutationObserver(L => L.forEach(r => essaiVus.push(r.oldValue))).observe(document.getElementById('oral'), { attributes: true, attributeFilter: ['data-etat'], attributeOldValue: true })"); g.click("#ouvriroral"); photos = 0          # la page note elle-même chaque étape : une machine lente n'en fait manquer aucune
        fin = time.time() + 150
        while time.time() < fin:
            x = g.evaluate("[document.getElementById('oral').hidden, document.getElementById('oral').dataset.etat]")
            if x[0]: break
            if x[1] == "parle" and photos < 2 and g.locator("#ofil li").count() >= 2 + photos: photos += 1; vues_ and g.screenshot(path=os.path.join(vues_, "oral%d.png" % photos)); photos == 1 and dire(g.locator("#ovisi").bounding_box()["width"] > 280 and "premier jour" in g.inner_text("#ofil .moi-oral"), "Visi en grand au centre, ce qui se dit à droite", g.locator("#ovisi").bounding_box())
            time.sleep(.04)
        vu = [v for v in g.evaluate("[...essaiVus, document.getElementById('oral').dataset.etat]") if v and v not in ("ouvre", "transcrit")]; suite = " ".join(v for i, v in enumerate(vu) if not i or vu[i - 1] != v); q = [m.split("\n")[0] for m in g.locator("#fil .moi").all_inner_texts()]
        dire(re.match(r"ecoute entend (pense )?(parle )+(pense )?(ecoute )?(entend )?(pense )?(parle )+(pense )?(ecoute )?entend", suite) and x[0], "il écoute, répond, écoute la suite, et s'arrête sur « merci »", suite); dire(q == TX[:2] and len(entendus) == 3 and all(20000 < n < 120000 for n in entendus), "chaque phrase est entendue une fois, coupée au silence", (q, entendus))
        dire("".join(lus[:3]).startswith("Le tournage commence mardi.") and "Tu veux la liste" in " ".join(lus[:3]) and all("voix haute" in t for t in tons), "la réponse est lue phrase par phrase, et demandée courte", (lus[:4], tons)); dire(not X, "aucune erreur dans la page", X)
        for l_, h_ in ((957, 560), (1300, 800), (820, 700), (390, 780)):          # capture du 02/01 : la conversation se lisait derrière Visi
            g.set_viewport_size({"width": l_, "height": h_}); g.evaluate("ouvrirOral()"); g.wait_for_timeout(700)
            z = g.evaluate("""() => { const b = q => document.querySelector(q).getBoundingClientRect(), o = b('#oral'), p = b('#page'), v = b('#ovisi canvas'), f = document.getElementById('ofil'), c = (x, y) => x.left < y.right - 1 && y.left < x.right - 1 && x.top < y.bottom - 1 && y.top < x.bottom - 1;
                return [Math.abs(o.top - p.top) < 2 && Math.abs(o.height - p.height) < 2 && Math.abs(o.width - p.width) < 2, getComputedStyle(document.getElementById('fil')).visibility, ['#otexte', '#ogestes', '#ofil'].filter(q => c(v, b(q))), f.children.length, f.scrollHeight - f.clientHeight - f.scrollTop < 3]; }""")
            dire(z[:3] == [True, "hidden", []] and z[3] >= 2 and z[4], "%d × %d : toute la page, rien derrière Visi, la discussion en petit à part" % (l_, h_), z); g.evaluate("fermerOral('')"); g.wait_for_timeout(200)
        g.set_viewport_size({"width": 1200, "height": 800})
        g.evaluate("ouvrirHub('micro')"); g.wait_for_selector("#hupage :text('Répondre à')"); dire("Rode NT-USB" in g.inner_text("#hupage") and "rien n'est enregistré ni envoyé" in g.inner_text("#hupage"), "la page « Micro » dit ce qui se passe avec le son"); c.close(); b.close()
        # la fenêtre rapide, ouverte par le nom, sans un seul clic
        entendus.clear(); lus.clear(); TX[:] = ["C'est bon, merci."]; b = w.chromium.launch(args=args, channel=os.environ.get("GUSTAVE_NAVIGATEUR") or None, env={**os.environ, "HOME": VRAI, "USERPROFILE": VRAI}); c = b.new_context(viewport={"width": 600, "height": 500}, permissions=["microphone"]); g = c.new_page(); g.on("pageerror", lambda e: X.append(str(e))); O._noter(n=99, texte=None, etat="entend"); g.goto(L.adresse(s.server_port, "&rapide")); g.wait_for_selector("#oral[data-etat=appel]", timeout=10000)
        O._noter(texte="Quand commence le tournage ?", etat="demande"); ferme = []; V.fermer[0] = lambda: ferme.append(1); ok = attendre(lambda: (g.wait_for_timeout(50), len([x for x in lus if x != "PC"]) >= 2)[1], 15); dire(ok and g.locator("#fil .moi").count() == 1, "« Gustave, … » : la question part sans toucher au clavier", lus)
        vues_ and g.screenshot(path=os.path.join(vues_, "ile.png")); dire(g.is_visible("body.ile #oral") and not g.is_visible("#ecrire"), "un visage et une phrase, rien d'autre")
        dire(attendre(lambda: (g.wait_for_timeout(50), O._a["etat"] == "ecoute")[1], 20), "sa réponse finie, le guet attend la suite"); n_ = O._a["n"]; O._appele(b"\0\0", "et le dernier jour", True); dire(O._a["n"] != n_ and attendre(lambda: (g.wait_for_timeout(50), g.locator("#fil .moi").count() == 2)[1], 15), "une nouvelle question sans redire « Gustave »", O._a)
        attendre(lambda: (g.wait_for_timeout(50), O._a["etat"] == "ecoute")[1], 20); entendus.append(1); O._appele(b"\0\0", "C'est bon, merci", True)
        dire(attendre(lambda: (g.wait_for_timeout(50), ferme)[1], 40) and entendus, "il écoute la suite, puis la fenêtre se referme", (entendus, ferme)); dire(not X, "aucune erreur dans la fenêtre rapide", X); print("INFO      phrases dites :", lus[:12]); print("INFO      son joué par", "le PC" if "PC" in lus else "la page"); b.close()

# ---------------------------------------------------------------- pour de vrai
def reel():
    """Une voix de synthèse appelle GUSTAVE dans un enregistrement ; le vrai guet doit l'entendre, et le vrai modèle écrire la question."""
    from importlib import reload
    reload(E); reload(O); t = time.time(); E.installer("legere"); print("INFO      écoute légère posée en %.0f s, %d Mo" % (time.time() - t, sum(os.path.getsize(os.path.join(d, f)) for d, _s, F in os.walk(E.dossier("legere")) for f in F) / 1e6)); P.installer("siwis", True); dire(P.present("siwis") and E.pret("legere"), "écoute et voix installées sans rien d'autre", P._e)
    def son(t):
        with wave.open(io.BytesIO(P.dire(t, "siwis", 1, 0))) as w: a = array.array("h", w.readframes(10 ** 9)); h = w.getframerate()
        return array.array("h", [a[int(i * h / 16000)] for i in range(int(len(a) * 16000 / h))]).tobytes()
    vide = b"\0\0" * 24000; S = [("Gustave, quelle heure est-il ?", 1), ("Le train de sept heures arrive en gare de Lyon.", 0), ("Gustave, ouvre mon projet de tournage.", 1), ("Le buste de Voltaire est posé sur une étagère.", 0)]; f = os.path.join(H, "micro.raw"); open(f, "wb").write(vide + b"".join(son(t) + vide for t, _a in S))
    G.materiel = lambda: {"ram": 4.0, "avx2": True, "vram": 0, "gpu": "", "coeurs": 2}; t = time.time(); x = E.transcrire(son(S[1][0])); dire("train" in x and ("gare" in x or "garde" in x and "Lyon" in x), "transcription : « %s », %.1f s chargement compris" % (x, time.time() - t), x); E.arreter()
    q = []; O.montrer[0] = lambda n: None; vrai = O._appele; O._appele = lambda s, l, x=False: (vrai(s, l, x), q.append(O._a["texte"])); O.regler(nom=True); O._g["regle"] = None; r = dict(O.reglage(), micro="fichier:" + f); O.reglage = lambda: r; O.tour(); attendre(lambda: O._g["etat"] == "ecoute", 60); attendre(lambda: O._g["p"] is None or len(q) >= 3, 60); O.arreter()
    dire(len(q) == 2 and "heure" in q[0] and "projet" in q[1], "le guet entend ses deux appels, et rien d'autre", q)
    if G.WINDOWS: n = M.micros_windows(); print("INFO      micros de ce PC :", n); c = E.commande("legere"); c = c[:c.index("legere")] + ["guet", c[-2], c[-1], "", "normale"]; p = subprocess.Popen(c, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); tue = threading.Timer(60, p.kill); tue.start(); r = b"".join(p.stdout.readline() for _ in range(2)); tue.cancel(); p.kill(); dire(b"pret" in r and (n or b"aucun micro" in r), "sans micro, il le dit au lieu de planter", r[-400:])
if "--reel" in sys.argv: reel()
else: page()
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(1 if rates else 0)
