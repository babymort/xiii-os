# OS XIII — l'oreille de GUSTAVE (GU13, GL12) : « Gustave, … » sans toucher au clavier, et tout ce qui touche au micro de ce PC.
#   veiller()                  tient le guet en marche quand la personne l'a demandé (ecoute_moteur.py, dans son propre programme)
#   panneau() / ordonner(c)    la page « Micro » des réglages
#   montrer[0](n)              posé par ce qui montre la fenêtre rapide. Elle lit ensuite appel() : ce qui a été demandé, ou qu'il faut écouter la suite
# Éteint au départ. Le son n'est jamais enregistré ni envoyé : il passe en mémoire, et n'en sort que si « Gustave » ouvre la phrase. Un second modèle, plus précis, vérifie alors le nom.
# Le guet s'arrête de lui-même pendant une partie en plein écran, quand GUSTAVE parle et pendant une conversation à voix haute.
# Application développée par Matthieu Lamotte.
import base64, json, os, re, subprocess, sys, threading, time
from . import ecoute, ecoute_moteur, gustave as G
from .francais import plat

SENS = {"basse": "Prudente", "normale": "Normale", "haute": "Sensible"}
_g = {"p": None, "etat": "", "dit": "", "pause": 0.0, "niveau": 0.0, "mesure": 0.0, "muet": False, "essais": 0, "apres": 0.0, "regle": None, "geste": None}; _v = threading.Lock()
# « geste » : le navigateur laisse cette page faire du son ; sinon, c'est le PC qui parle
_a = {"n": 0, "texte": None, "etat": "", "t": 0.0}                       # le dernier appel : n change à chaque fois ; texte None tant que la personne parle
def _ouvrir(_n):
    from . import systeme
    systeme.detacher(["xiii-rapide", "--appel"])
montrer = [_ouvrir]

def reglage():
    r = G.reglage().get("oreille"); r = r if isinstance(r, dict) else {}
    return {"nom": r.get("nom") is True, "sens": r["sens"] if r.get("sens") in SENS else "normale", "micro": str(r.get("micro") or "")[:200], "raccourci": r.get("raccourci") is True, "suite": r.get("suite") is not False}
def regler(**k): G.regler(oreille=dict(reglage(), **k))

def micros():
    """[(nom à garder, nom à montrer)]"""
    if sys.platform == "win32":
        try: return [(n, n) for _i, n in ecoute_moteur.micros_windows()]
        except (OSError, AttributeError): return []
    try: L = json.loads(subprocess.run(["pactl", "-f", "json", "list", "sources"], capture_output=True, text=True, timeout=5).stdout)
    except (OSError, ValueError, subprocess.SubprocessError): return []
    return [(x["name"], x.get("description") or x["name"]) for x in L if not x.get("name", "").endswith(".monitor")]

# ---------------------------------------------------------------- l'appel
def _commun(nom, x=None):
    """Sous OS XIII, la fenêtre rapide est un autre programme : l'appel et la pause passent par un petit fichier en mémoire, propre à ce compte."""
    d = os.environ.get("XDG_RUNTIME_DIR"); f = d and os.path.join(d, "xiii-oreille-%s.json" % nom)
    if G.WINDOWS or not f: return None
    try:
        if x is None: return json.load(open(f, encoding="utf-8"))
        with open(os.open(f + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as o: json.dump(x, o)
        os.replace(f + ".tmp", f)
    except (OSError, ValueError): return None
def appel():
    """Ce que la fenêtre rapide doit faire : rien, écouter, ou poser la question. Oublié au bout de vingt secondes."""
    a = max(_a, _commun("appel") or _a, key=lambda x: x["t"]); return {"n": a["n"], "texte": a["texte"], "etat": a["etat"]} if a["n"] and time.time() - a["t"] < 20 else {"n": 0}
def _noter(**k): _a.update(t=time.time(), **k); _commun("appel", _a)
NOM = re.compile(r"^\W*(?:(?:\w{1,5}\W+){0,3}?[a-z]{0,3}gustav\w*|(?:(?:h?e+h?|hey|ok(?:ay)?|h?o+h?|ah|di[ts]?|bon|bah|alors|salut|bonjour|bonsoir|coucou|allo|donc|ecoute)\W+){0,3}[a-z]{0,3}[gckbpd]o?usta\w*)\b[\W_]*")
def sans_nom(t):
    """La question sans « Gustave » devant ; None si le nom n'y est pas. Le modèle précis l'écrit parfois « Bustave » ou « Digusta »."""
    m = NOM.match("".join((plat(c) or c)[0] for c in t)); return t[m.end():].strip() if m else None
def entendu(son, leger):
    """Une phrase commence par « Gustave » : le modèle précis la relit. Rend la question, vide s'il n'y avait que le nom, None si ce n'était pas un appel."""
    if ecoute.meilleur() != "fine": return leger
    try: t = ecoute.transcrire(son)
    except ecoute.Pas: return leger
    q = sans_nom(t)
    if q is None: return leger if reglage()["sens"] == "haute" or not leger else None          # le nom seul est trop court pour être relu ; dans une phrase, les deux doivent être d'accord
    return q
def _appele(son, leger, suite=False):
    if suite: return _suite(son, leger)
    q = entendu(son, leger)
    if q is None: _noter(etat="erreur", texte=None); return
    q = q.strip(" ,.;:!…"); _noter(texte=q[:1].upper() + q[1:], etat="demande" if len(re.findall(r"\w{2,}", q)) > 1 else "ecoute")
    if _a["etat"] == "ecoute" and leger.strip(): _ordre(suite=90)     # le petit modèle avait cru entendre une phrase : le guet n'attend pas encore la suite
def _suite(son, leger):
    """La phrase d'après, dite sans « Gustave »."""
    try: t = ecoute.transcrire(son) if ecoute.meilleur() == "fine" else leger
    except ecoute.Pas: t = leger
    n = sans_nom(t); t = (t if n is None else n).strip(" ,.;:!…")
    if not re.search(r"\w{2,}", t): _ordre(suite=70); return          # un bruit : il attend toujours
    _noter(n=int(time.time() * 10), texte=t[:1].upper() + t[1:], etat="demande")
def attendre(secondes=12):
    """GUSTAVE vient de répondre : la prochaine phrase est pour lui, sans redire son nom. C'est le guet qui écoute, pas la page : rien ne se perd entre les deux."""
    s = min(30, max(3, float(secondes or 12))); _g["pause"] = 0; _commun("pause", 0); _noter(texte=None, etat="ecoute")
    if _g["p"]: _ordre(pause=False, suite=int(s * 10))
    else: _commun("suite", time.time() + s)
    return appel()

# ---------------------------------------------------------------- le guet
def suspendre(secondes): _g["pause"] = time.time() + min(120, max(0, secondes)); _commun("pause", _g["pause"]); _ordre(pause=True)
def reprendre(): _g["pause"] = time.time() + .6; _commun("pause", _g["pause"])          # le temps que la pièce se taise
def _en_pause(): return time.time() < max(_g["pause"], _commun("pause") or 0)
def _ordre(**k):
    p = _g["p"]
    try: p and (p.stdin.write((json.dumps(k) + "\n").encode()), p.stdin.flush())
    except (OSError, ValueError): pass
def arreter():
    with _v:
        p, _g["p"] = _g["p"], None
        if p: p.kill(); p.wait()
def _lancer():
    r = reglage(); _g.update(etat="demarre", dit="", muet=False, regle=(r["micro"], r["sens"])); c = ecoute.commande("legere"); c = c[:c.index("legere")] + ["guet", c[-2], c[-1], r["micro"], r["sens"]]
    p = _g["p"] = subprocess.Popen(c, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **({"preexec_fn": G.avec_parent})); threading.Thread(target=_suivre, args=(p,), daemon=True).start()
def _suivre(p):
    for l in p.stdout:
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("pret"): _g.update(etat="ecoute", dit="", essais=0)
        elif "niveau" in d: _g["niveau"] = d["niveau"]; _g["muet"] = _g["muet"] and not d["niveau"]
        elif d.get("muet"): _g["muet"] = True
        elif d.get("nom"): _noter(n=int(time.time() * 10), texte=None, etat="entend"); ecoute.chauffer(); time.time() < _g["mesure"] or threading.Thread(target=_montrer, daemon=True).start()          # pendant l'essai des réglages, la réponse se lit dans la page
        elif "phrase" in d: threading.Thread(target=_appele, args=(base64.b64decode(d["phrase"]), d["texte"], d.get("suite") is True), daemon=True).start()
        elif d.get("parle"): _noter()
        elif d.get("rien"): _a["etat"] == "ecoute" and _noter(etat="erreur", texte=None)
        elif d.get("erreur"): _g.update(etat="panne", dit=d["erreur"])
    p.wait()
    if _g["p"] is p: _g["p"] = None; _g["essais"] += 1; _g["apres"] = time.time() + min(120, 5 * 2 ** _g["essais"]); _g["etat"] = "panne"          # un micro débranché revient : on réessaie, de moins en moins souvent
def _montrer():
    try: montrer[0](_a["n"])
    except Exception as e: print("oreille :", e, file=sys.stderr)

def _raison():
    """Pourquoi le guet se tait en ce moment ; vide s'il doit écouter."""
    from . import accords as A, vitesse
    if _en_pause(): return "parle"
    if A.arrete(): return "arret"
    return "jeu" if vitesse.jeu() else ""
def tour():
    """Une fois par seconde : le guet tourne, se tait ou s'arrête, selon les réglages et ce qui se passe."""
    r = reglage(); p = _g["p"]; essai = time.time() < _g["mesure"]
    if not (r["nom"] or essai) or not ecoute.pret("legere"):
        if p: arreter()
        _g["etat"] = "prepare" if r["nom"] and not ecoute.pret("legere") else ""
        if r["nom"]: ecoute.preparer()
        return
    if p and _g["regle"] != (r["micro"], r["sens"]): arreter(); p = None
    q = _raison()
    if q == "jeu" or q == "arret":                                     # plusieurs minutes, sans doute : le micro est lâché, pas seulement ignoré
        if p: arreter()
        _g["etat"] = q; return
    if not p:
        if time.time() > _g["apres"]:
            with _v: _lancer()
        return
    if _g["etat"] in ("ecoute", "parle"): _g["etat"] = q or "ecoute"
    s = _commun("suite") or 0                                         # demandé par la fenêtre rapide d'OS XIII, qui est un autre programme
    if s > time.time() and s != _g.get("suite"): _g["suite"] = s; _g["pause"] = 0; return _ordre(pause=False, suite=int(10 * (s - time.time())))
    _ordre(pause=bool(q), mesure=essai)
def veiller():
    def boucle():
        while True:
            try: tour()
            except Exception as e: print("oreille :", e, file=sys.stderr); time.sleep(20)
            time.sleep(1)
    threading.Thread(target=boucle, daemon=True).start()

# ---------------------------------------------------------------- la page
DITS = {"ecoute": "Il guette « Gustave ».", "parle": "En pause pendant qu'il te parle.", "jeu": "En pause : un jeu occupe l'écran.", "arret": "En pause : tout est arrêté.", "demarre": "Le guet démarre.", "prepare": "L'écoute se télécharge, 57 Mo.", "": "Éteint. Le micro n'est pas ouvert."}
def _panne():
    d = _g["dit"]
    if _g["muet"]: return "Le micro est ouvert mais ne donne que du silence. " + ("Dans Windows : Paramètres, Confidentialité et sécurité, Microphone, puis autorise les applications de bureau." if sys.platform == "win32" else "Vérifie qu'il n'est pas coupé dans le réglage du son.")
    return "%s. GUSTAVE réessaie tout seul." % (d[:1].upper() + d[1:] if d else "Le guet s'est arrêté")
def panneau():
    from . import parole as P
    r = reglage(); e = _g["etat"]; v = P.reglage()["voix"]
    return {"reglage": r, "micros": [{"id": a, "nom": b} for a, b in micros()], "sens": [[k, n] for k, n in SENS.items()], "etat": e, "dit": _panne() if e == "panne" or _g["muet"] else DITS.get(e or ("demarre" if r["nom"] else ""), ""), "alerte": e == "panne" or _g["muet"],
            "niveau": _g["niveau"] if time.time() < _g["mesure"] and _g["p"] else None, "appel": appel(), "voix": bool(v), "nom_voix": P.PAR_ID[v][1] if v in P.PAR_ID else "",
            "ecoute": [{"id": g, "nom": M[0], "go": M[2], "la": ecoute.pret(g), "possible": ecoute.possible(g), "encours": ecoute._m["encours"] == g} for g, M in ecoute.MODELES.items()], "souci": ecoute._m["erreur"]}
def ordonner(c):
    f = c.get("faire")
    if f == "regler":
        k = {x: c[x] is True for x in ("nom", "raccourci", "suite") if x in c}
        if "sens" in c:
            if c["sens"] not in SENS: raise ValueError("Réglage inconnu")
            k["sens"] = c["sens"]
        if "micro" in c:
            m = str(c["micro"] or "")
            if m and m not in [a for a, _b in micros()]: raise ValueError("Ce micro n'est plus branché.")
            k["micro"] = m
        regler(**k); _g.update(apres=0.0, essais=0)
        if k.get("nom"): ecoute.preparer(True)
        tour()
    elif f == "preparer": ecoute.preparer(True)
    elif f == "essayer": ecoute.preparer(True); _g.update(mesure=time.time() + 6, apres=min(_g["apres"], time.time())); tour()          # la page le redemande tant que l'essai est à l'écran
    elif f == "pause": _g["geste"] = c.get("geste", _g["geste"]); suspendre(float(c.get("duree") or 8)); return {}
    elif f == "chauffer": ecoute.chauffer(); return {"pret": ecoute.pret(), "voix": panneau()["voix"]}
    elif f == "reprendre": reprendre(); return {}
    elif f == "suite": return attendre(c.get("duree"))
    else: raise ValueError("Demande inconnue")
    return panneau()
