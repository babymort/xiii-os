#!/usr/bin/env python3
# OS XIII — essais de GUSTAVE à voix haute (GU13, GL12) : l'appel par son nom, le micro, la conversation parlée dans un vrai navigateur.
#   python3 tests/oral.py [CHEMINS DU CERVEAU]            faux modèles, faux micro ; la page est sautée sans Playwright
#   python3 tests/oral.py --reel     avec les vrais modèles d'écoute et une vraie voix : 130 Mo à télécharger
# Application développée par Matthieu Lamotte.
import array, io, json, math, os, re, subprocess, sys, tarfile, tempfile, threading, time, wave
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
def page():
    try: from playwright.sync_api import sync_playwright
    except ImportError: return print("SAUTÉ     la page : Playwright n'est pas installé")
    from xiii import renfort as RF
    G.ecrire_etat(actif="mini", ctx=8192, nom="Rapide", etape="pret", places=1); G.pret = G.repond = lambda: True; G.guide = lambda k: False; G.materiel = lambda: {"ram": 15.8, "avx2": True, "vram": 0, "gpu": "", "coeurs": 4}; G.regler(puissance_vue=1); RF.programme = lambda k: None; O.veiller = lambda: None
    os.makedirs(P._d("siwis")); open(P._d("siwis", "pret"), "w").close(); P.regler({"voix": "siwis"}); lus = []; entendus = []; TX = ["Quel est le premier jour du tournage ?", "Et le dernier ?", "Merci Gustave."]; tons = []
    def dire_(t, *a, **k): lus.append(t); return bip()
    P.dire = dire_; P.jouer = lambda w: lus.append("PC"); E.transcrire = lambda s: (entendus.append(len(s)), TX[min(len(entendus), len(TX)) - 1])[1]
    REP = "Le tournage commence mardi. Prévois la lumière douce dès huit heures ! Tu veux la liste ?"
    def tour(s):
        tons.append(s.messages[-1].get("ton", ""))
        for i in range(0, len(REP), 9): s.ecran.flux(REP[:i]); time.sleep(.02)
        return {"role": "assistant", "content": REP}
    C.Dialogue.tour = tour; mic = os.path.join(H, "micro.wav"); hz = 48000
    with wave.open(mic, "wb") as w:                                    # trois « phrases » : deux secondes de silence, une seconde et demie de son, puis de quoi laisser répondre
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(hz)
        for _ in range(3): w.writeframes(b"\0\0" * int(hz * 3.2)); w.writeframes(array.array("h", [int(9000 * math.sin(i * .05) * (.6 + .4 * math.sin(i * .0009))) for i in range(int(hz * 1.5))]).tobytes()); w.writeframes(b"\0\0" * int(hz * 5.5))
    s = L.ouvrir(0)
    with sync_playwright() as w:
        args = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-audio-capture=%s%%noloop" % mic]; b = w.chromium.launch(args=args, channel=os.environ.get("GUSTAVE_NAVIGATEUR") or None, env={**os.environ, "HOME": VRAI, "USERPROFILE": VRAI}); X = []; c = b.new_context(viewport={"width": 1100, "height": 760}, permissions=["microphone"]); g = c.new_page(); g.on("pageerror", lambda e: X.append(str(e)))
        g.goto(L.adresse(s.server_port)); g.wait_for_selector("#ouvriroral:visible", timeout=15000); dire(not g.is_visible("#envoyer"), "zone vide : le bouton propose de parler"); g.fill("#texte", "a"); dire(g.is_visible("#envoyer") and not g.is_visible("#ouvriroral"), "dès qu'on écrit, il redevient « Envoyer »"); g.fill("#texte", ""); g.click("#ouvriroral"); vu = []
        fin = time.time() + 60
        while time.time() < fin:
            x = g.evaluate("[document.getElementById('oral').hidden, document.getElementById('oral').dataset.etat]")
            if not vu or vu[-1] != x[1]: vu.append(x[1])
            if x[0]: break
            time.sleep(.04)
        suite = " ".join(v for v in vu if v not in ("ouvre", "transcrit")); q = [m.split("\n")[0] for m in g.locator("#fil .moi").all_inner_texts()]
        dire(re.match(r"ecoute entend (pense )?(parle )+(pense )?ecoute entend (pense )?(parle )+(pense )?ecoute entend", suite) and x[0], "il écoute, répond, écoute la suite, et s'arrête sur « merci »", suite); dire(q == TX[:2] and len(entendus) == 3 and all(20000 < n < 120000 for n in entendus), "chaque phrase est entendue une fois, coupée au silence", (q, entendus))
        dire("".join(lus[:3]).startswith("Le tournage commence mardi.") and "Tu veux la liste" in " ".join(lus[:3]) and all("voix haute" in t for t in tons), "la réponse est lue phrase par phrase, et demandée courte", (lus[:4], tons)); dire(not X, "aucune erreur dans la page", X)
        g.evaluate("ouvrirHub('micro')"); g.wait_for_selector("#hupage :text('Répondre à')"); dire("Rode NT-USB" in g.inner_text("#hupage") and "rien n'est enregistré ni envoyé" in g.inner_text("#hupage"), "la page « Micro » dit ce qui se passe avec le son"); c.close(); b.close()
        # la fenêtre rapide, ouverte par le nom, sans un seul clic
        entendus.clear(); lus.clear(); TX[:] = ["C'est bon, merci."]; b = w.chromium.launch(args=args, channel=os.environ.get("GUSTAVE_NAVIGATEUR") or None, env={**os.environ, "HOME": VRAI, "USERPROFILE": VRAI}); c = b.new_context(viewport={"width": 600, "height": 500}, permissions=["microphone"]); g = c.new_page(); g.on("pageerror", lambda e: X.append(str(e))); O._noter(n=99, texte=None, etat="entend"); g.goto(L.adresse(s.server_port, "&rapide")); g.wait_for_selector("#oral[data-etat=appel]", timeout=10000)
        O._noter(texte="Quand commence le tournage ?", etat="demande"); ferme = []; V.fermer[0] = lambda: ferme.append(1); ok = attendre(lambda: (g.wait_for_timeout(50), len([x for x in lus if x != "PC"]) >= 2)[1], 15); dire(ok and g.locator("#fil .moi").count() == 1, "« Gustave, … » : la question part sans toucher au clavier", lus)
        dire(attendre(lambda: (g.wait_for_timeout(50), ferme)[1], 40) and entendus, "il écoute la suite, puis la fenêtre se referme", (entendus, ferme)); dire(not X, "aucune erreur dans la fenêtre rapide", X); print("INFO      son joué par", "le PC" if "PC" in lus else "la page"); b.close()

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
    q = []; O.montrer[0] = lambda n: None; vrai = O._appele; O._appele = lambda s, l: (vrai(s, l), q.append(O._a["texte"])); O.regler(nom=True); O._g["regle"] = None; r = dict(O.reglage(), micro="fichier:" + f); O.reglage = lambda: r; O.tour(); attendre(lambda: O._g["etat"] == "ecoute", 60); attendre(lambda: O._g["p"] is None or len(q) >= 3, 60); O.arreter()
    dire(len(q) == 2 and "heure" in q[0] and "projet" in q[1], "le guet entend ses deux appels, et rien d'autre", q)
    if G.WINDOWS: n = M.micros_windows(); print("INFO      micros de ce PC :", n); c = E.commande("legere"); c = c[:c.index("legere")] + ["guet", c[-2], c[-1], "", "normale"]; p = subprocess.Popen(c, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); tue = threading.Timer(60, p.kill); tue.start(); r = b"".join(p.stdout.readline() for _ in range(2)); tue.cancel(); p.kill(); dire(b"pret" in r and (n or b"aucun micro" in r), "sans micro, il le dit au lieu de planter", r[-400:])
if "--reel" in sys.argv: reel()
else: page()
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(1 if rates else 0)
