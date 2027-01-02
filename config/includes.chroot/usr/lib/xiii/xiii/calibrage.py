# OS XIII — la calibration (OP14) : GUSTAVE regarde ce PC, se mesure, choisit ses modèles et ses réglages, vérifie, et rend son rapport. Un clic, sur n'importe quel PC.
#   plan()               ce qui convient à cette machine : le modèle de base, un modèle par métier, leur poids. Rien n'est téléchargé
#   lancer(c)            {telecharger: bool, modeles: [identifiants]}     arreter()     revenir() : les réglages d'avant
# Les étapes existaient séparément : puissance.py (mesurer, prévoir), vitesse.py (le moteur et ses options), moteurs.py (un modèle par métier). Ici, elles s'enchaînent, et le résultat est comparé au départ : si GUSTAVE est moins bon après, tout revient.
# Un choix fait par la personne n'est jamais remplacé. Application développée par Matthieu Lamotte.
import os, re, sys, threading, time
from . import gustave as G, moteurs as M, puissance as PU, vitesse as V
from .francais import plat

PHASES = (("pc", "Regarder ce PC"), ("mesure", "Mesurer la vitesse"), ("base", "Choisir le modèle de base"), ("reglages", "Régler le moteur"), ("metiers", "Un modèle par métier"), ("verif", "Vérifier"))
SAISIES = ("code", "reflechir", "ecrire", "traduire", "voir", "dessiner")
_e = {"etape": "", "phase": "", "dit": "", "part": 0.0, "faites": {}}; _un = threading.Lock(); _stop = threading.Event()
class Arret(Exception):
    """La personne a dit stop."""

# ---------------------------------------------------------------- ce qui va à ce PC
SERIE = re.compile(r"\b(?:RTX|GTX|T)\s*(?:A|PRO )?(\d)(\d)\d\d\b", re.I); ANS = {"2": "Turing", "3": "Ampere", "4": "Ada", "5": "Blackwell"}
def pc():
    """Ce PC, en clair, et ce qui l'empêche d'aller plus vite."""
    m = G.materiel(); nv = bool(re.search(r"nvidia|geforce|rtx|gtx|quadro", m["gpu"], re.I)); c = V.cuda() if nv else 0; L = []
    if nv and V.GPU_NVIDIA.search(m["gpu"]) and c < 12.4: L.append("Le pilote de ta carte NVIDIA est ancien ou absent. Mets-le à jour depuis nvidia.com : GUSTAVE pourra employer son moteur le plus rapide.")
    if m["vram"] and m["vram"] < 4: L.append("Ta carte graphique a %.0f Go : trop peu pour un modèle entier. Le processeur fera l'essentiel." % m["vram"])
    if m["ram"] < 7.5: L.append("%.0f Go de mémoire : GUSTAVE reste sur ses petits modèles." % m["ram"])
    try: libre = round(__import__("shutil").disk_usage(G.dossier_modeles()).free / 1e9)
    except OSError: libre = None
    return {"gpu": m["gpu"], "vram": m["vram"], "ram": m["ram"], "coeurs": m["coeurs"], "cuda": c, "libre": libre, "conseils": L}
def _specialistes(base):
    """{métier: modèle} : le meilleur qui tient à côté du modèle de base, sans ramer. Un modèle déjà capable du métier évite un téléchargement."""
    from . import images as IM, parcourir as P
    R = {}; p = G.PAR_CLE[base]
    for m in SAISIES:
        if m == "dessiner":
            k = next((k for k in M.ORDRE[m].split() if k in IM.MODELES and not IM.avis(k)), "")
            if k and not IM.SANS_IMAGES: R[m] = "dessiner:" + k
            continue
        bon = [k for k in M.ORDRE[m].split() if k in G.PAR_CLE and not P.est_libre(k) and not M.avis(G.PAR_CLE[k]) and (m in ("voir", "traduire") or G.PAR_CLE[k][4] >= p[4] * .9)]; deja = next((k for k in bon if M.present(k, m)), "") or next((k for k in bon[:3] if k in R.values()), "")
        if bon: R[m] = deja or bon[0]
    return R
def plan():
    m = G.materiel(); a = G.lire_etat().get("actif"); i = PU.ideal(m); S = _specialistes(i); L = []
    def ligne(k, role): n, go = (M.studio(k.partition(":")[0]).nom(k.partition(":")[2]), M.manque(k)) if ":" in k else (G.PAR_CLE[k][1], M.manque(k)); return {"id": k, "nom": n, "role": role, "go": round(go, 1), "la": not go}
    L.append(ligne(i, "Modèle de base"))
    for k in dict.fromkeys(S.values()):
        if k != i: L.append(ligne(k, ", ".join(M.METIERS[x][0] for x in S if S[x] == k)))
    return {"pc": pc(), "base": i, "actif": a, "L": L, "metiers": S}

# ---------------------------------------------------------------- le travail
def en_cours(): return _e["etape"] == "encours"
def _dire(t, part=None):
    _e["dit"] = t
    if part is not None: _e["part"] = part
    if _stop.is_set(): raise Arret()
def _phase(k): i = [x for x, _n in PHASES].index(k); _e.update(phase=k); _dire("", i / len(PHASES))
def _fait(k, t): _e["faites"][k] = t
def _dans(k, x): return ([y for y, _n in PHASES].index(k) + min(1, max(0, x))) / len(PHASES)
def _attendre(ok, dire, delai):
    """Attend, en disant où ça en est. Le délai repart tant que ça avance : 20 Go sur une petite connexion prennent des heures."""
    vu, t0 = None, time.time()
    while not ok():
        x = dire()
        if x != vu: vu, t0 = x, time.time()
        if time.time() - t0 > delai: return False
        if _stop.wait(.5): raise Arret()
    return True
def _base(k, telecharger):
    """Passe au modèle k et attend qu'il réponde. Faux s'il n'est pas là et qu'on ne télécharge pas, ou s'il ne démarre pas."""
    if k == G.lire_etat().get("actif"): return True
    if not M.present(k) and not telecharger: return False
    if not M.present(k): G.place_pour(G.PAR_CLE[k])
    M.choisir("discuter", k)
    def dire():
        e = G.lire_etat(); f, t = e.get("fait") or 0, e.get("total") or 0; n = G.PAR_CLE[k][1]
        _dire("« %s » arrive : %d %%." % (n, 100 * f / t) if e.get("etape") in ("modele", "moteur") and t else "« %s » démarre." % n, _dans("base", f / t if t else .9)); return e.get("etape"), f
    return _attendre(lambda: G.lire_etat().get("actif") == k and G.lire_etat().get("etape") == "pret" and G.pret(), dire, 900)
def _prendre(K):
    """Télécharge les spécialistes, l'un après l'autre. Rend ceux qui ne sont pas venus."""
    from . import parcourir as P
    P._prendre(K); tout = sum(M.manque(k) for k in K) or 1
    def dire():
        t = M.etat().get("telecharge") or {}; r = sum(M.manque(k) for k in K); _dire("« %s » arrive : %d %%." % (t.get("nom", ""), 100 * t["fait"] / t["total"]) if t.get("total") else "Téléchargement des modèles.", _dans("metiers", 1 - r / tout)); return t.get("cle"), t.get("fait"), r
    E = lambda: M.etat().get("erreurs", {}); _attendre(lambda: all(not M.manque(k) or k in E() for k in K), dire, 900); return [k for k in K if M.manque(k)]
def _regler():
    """L'essai du moteur. Une question de la personne l'interrompt : il reprend une minute après, trois fois au plus."""
    for i in range(3):
        suivre = threading.Event()
        def relire():
            while not suivre.wait(.5): x = V.etat(); _e.update(dit=x["dit"], part=_dans("reglages", x["part"])); _stop.is_set() and V.interrompre()
        threading.Thread(target=relire, daemon=True).start()
        try: return V.regler()
        except ValueError as x:
            if _stop.is_set(): raise Arret() from x
            if "tu avais une question" not in str(x) and "occupé" not in str(x) or i == 2: _e["faites"]["reglages"] = str(x); return None
        finally: suivre.set()
        _dire("Je reprends dans une minute, quand tu n'as plus besoin de moi.")
        if _stop.wait(PAUSE): raise Arret()
PAUSE = 60
def _mesure():
    for i in range(3):
        try: return PU.mesurer()
        except ValueError:
            if i == 2: raise
            if _stop.wait(min(5, PAUSE)): raise Arret() from None
def _vite(k): v = PU.lue().get("vus", {}).get(k); return V.attente(*v) if v else 0
def _photo(): r = G.reglage(); return {"palier": r.get("palier", "auto"), "moteur": r.get("moteur", "auto"), "repos": r.get("repos", "10"), "profils": dict(G.lire_etat().get("profils") or {})}
def _remettre(x): G.ecrire_etat(profils=x["profils"]); G.regler(palier=x["palier"], moteur=x["moteur"], repos=x["repos"], relance=time.time())

def calibrer(telecharger=False, modeles=None):
    """Tout, dans l'ordre. Rend le rapport, et le garde. Lève ValueError avec une phrase à montrer."""
    if not _un.acquire(blocking=False): raise ValueError("La calibration est déjà en cours.")
    _stop.clear(); _e.update(etape="encours", phase="", dit="", part=0.0, faites={}); photo = _photo(); t0 = time.time()
    try:
        _phase("pc"); x = pc(); _fait("pc", "%s, %.0f Go de mémoire, %d cœurs." % ("%s, %.0f Go" % (x["gpu"], x["vram"]) if x["vram"] else "Pas de carte graphique à part", x["ram"], x["coeurs"]))
        _phase("mesure"); _dire("GUSTAVE lit et écrit un texte d'essai."); _mesure(); depart = G.lire_etat().get("actif"); avant = _vite(depart); _fait("mesure", "Une réponse ordinaire en %s avec « %s »." % (_sec(avant), G.PAR_CLE[depart][1]))
        _phase("base"); k = PU.ideal(); voulu = k
        if modeles is not None and k not in modeles and not M.present(k): k = depart
        if not telecharger and not M.present(k):                       # sans rien télécharger : le plus capable de ceux qui sont là et restent confortables
            B = [p[0] for p in PU.bases()]; k = next((y for y in reversed(B[:B.index(k) + 1]) if M.present(y)), depart)
        if not (telecharger and modeles and voulu in modeles) and photo["palier"] not in ("auto", "") and photo["palier"] == depart and G.reglage().get("calibre_base") != depart: k = depart; _fait("base", "« %s » : c'est ton choix, je le garde." % G.PAR_CLE[depart][1])          # choisi à la main : on n'y touche pas
        elif not _base(k, telecharger): _remettre(photo); k = depart; _fait("base", "« %s » n'a pas démarré ici. Je garde « %s »." % (G.PAR_CLE[voulu][1], G.PAR_CLE[depart][1])); _base(depart, False)
        elif k != depart:
            _dire("Je mesure le nouveau."); _mesure(); v = PU.lue().get("vus", {}).get(k)
            if v and (v[1] < 5 or v[0] < 30 or V.attente(*v) > 45): _remettre(photo); _base(depart, False); _fait("base", "« %s » est trop lent ici, mesure faite. Je garde « %s »." % (G.PAR_CLE[k][1], G.PAR_CLE[depart][1])); k = depart
            else: G.regler(calibre_base=k); _fait("base", "« %s » remplace « %s »." % (G.PAR_CLE[k][1], G.PAR_CLE[depart][1]))
        else: _fait("base", "« %s » convient déjà à ce PC." % G.PAR_CLE[k][1] + (" « %s » irait mieux, mais il faudrait le télécharger." % G.PAR_CLE[voulu][1] if voulu != k else ""))
        _phase("reglages"); r = _regler()
        if r: _fait("reglages", "%s%s" % (V.bilan(r), " Les conversations peuvent être %d fois plus longues." % (r["ctx"] // 16384) if r.get("ctx") else ""))
        _phase("metiers"); S = _specialistes(k); K = [y for y in dict.fromkeys(S.values()) if M.manque(y) and y != k and (modeles is None or y in modeles)]; rate = []
        if telecharger and K: rate = _prendre(K)
        la = [y for y in dict.fromkeys(S.values()) if not M.manque(y)]; nom = lambda y: M.studio(y.partition(":")[0]).nom(y.partition(":")[2]) if ":" in y else G.PAR_CLE[y][1]
        _fait("metiers", ("Prêts : %s." % ", ".join(nom(y) for y in la) if la else "« %s » fait tout lui-même." % G.PAR_CLE[k][1]) + (" Pas venus : %s." % ", ".join(nom(y) for y in rate) if rate else ""))
        if sans_ecran() and "repos" not in G.reglage(): G.regler(repos="0"); _fait("metiers", _e["faites"]["metiers"] + " Ce PC n'a pas d'écran : GUSTAVE y reste toujours éveillé.")
        _phase("verif"); _dire("Je réponds à une question, et je me remesure."); _attendre(lambda: G.lire_etat().get("etape") == "pret" and G.pret(), lambda: G.lire_etat().get("etape"), 400); juste = _juste(); _mesure(); apres = _vite(k)
        if not juste: _remettre(photo); raise ValueError("Après ces réglages, GUSTAVE répondait faux. J'ai remis ceux d'avant.")
        if k == depart and avant and apres > 1.15 * avant: _remettre(photo); _fait("verif", "Pas mieux qu'avant : j'ai remis tes réglages."); apres = avant
        else: _fait("verif", "Une réponse ordinaire en %s%s." % (_sec(apres), ", au lieu de %s" % _sec(avant) if k == depart and round(avant) > round(apres) else ""))
        R = {"t": time.time(), "pc": V.signature(), "duree": round(time.time() - t0), "base": k, "avant": round(avant, 1), "apres": round(apres, 1), "faites": dict(_e["faites"]), "conseils": x["conseils"], "photo": photo}
        G.ecrire_etat(calibrage=R); _e.update(etape="fini", dit="C'est réglé pour ce PC.", part=1.0); return R
    except Arret: _remettre(photo); _e.update(etape="arrete", dit="Arrêté. Tes réglages d'avant sont revenus ; ce qui est téléchargé reste."); return None
    except (ValueError, OSError) as x: _e.update(etape="rate", dit=str(x)); raise ValueError(str(x)) from x
    finally: _un.release()
def _sec(s): n = max(1, round(s)); return "%d seconde%s" % (n, "s" * (n > 1))
def sans_ecran(): return sys.platform == "linux" and not G.lire_etat().get("fenetre_vue") and not any(os.environ.get(x) for x in ("DISPLAY", "WAYLAND_DISPLAY", "XDG_CURRENT_DESKTOP"))
def _juste():
    import json, urllib.request
    q = urllib.request.Request(G.API + "/chat/completions", json.dumps({"model": "gustave", "messages": [{"role": "user", "content": "Quelle est la capitale de la France ? Un seul mot."}], "max_tokens": 12, "temperature": 0, "chat_template_kwargs": {"enable_thinking": False}}).encode(), G.entetes())
    try:
        with urllib.request.urlopen(q, timeout=180) as r: return "paris" in (json.load(r)["choices"][0]["message"].get("content") or "").lower()
    except (OSError, ValueError, KeyError, IndexError): return False

def _sans_bruit(c):
    from . import avis
    try: r = calibrer(**c); r and avis.dire("GUSTAVE est calibré pour ce PC", r["faites"]["verif"], "bien", "calibrage", "calibrage")
    except ValueError as x: avis.dire("La calibration n'est pas allée au bout", str(x), "alerte", "calibrage", "calibrage")
    except Exception as x: _e.update(etape="rate", dit="La calibration s'est arrêtée : %s" % str(x)[:160]); print("calibrage :", repr(x), file=sys.stderr)
def lancer(c=None):
    c = c or {}; K = c.get("modeles"); K = [str(k) for k in K][:20] if isinstance(K, list) else None
    if en_cours() or V.en_cours(): raise ValueError("La calibration est déjà en cours.")
    if G.lire_etat().get("etape") not in ("pret", "repos"): raise ValueError("Attends que GUSTAVE soit prêt : son premier modèle arrive encore.")
    if c.get("telecharger") is True:
        p = plan(); go = sum(x["go"] for x in p["L"] if K is None or x["id"] in K)
        if p["pc"]["libre"] is not None and go + 10 > p["pc"]["libre"]: raise ValueError("Il faut %d Go, et il en reste %d. Décoche un modèle ou fais de la place." % (round(go + 10), p["pc"]["libre"]))
    _e.update(etape="encours", phase="pc", dit="", part=0.0, faites={}); G.regler(vitesse_vue=V.signature()); threading.Thread(target=_sans_bruit, args=({"telecharger": c.get("telecharger") is True, "modeles": K},), daemon=True).start()
def arreter(): _stop.set(); V.interrompre()
def revenir():
    r = G.lire_etat().get("calibrage") or {}
    if not r.get("photo"): raise ValueError("Il n'y a rien à annuler.")
    _remettre(r["photo"]); G.regler(calibre_base=""); G.ecrire_etat(calibrage={}); _e.update(etape="", dit="", faites={})
def rapport(): r = G.lire_etat().get("calibrage") or {}; return r if r.get("pc") == V.signature() else {}
def resume(): r = rapport(); return "En cours." if en_cours() else "Calibré pour ce PC." if r else "GUSTAVE se règle tout seul pour cette machine."
def demandee(t): return bool(re.fullmatch(r"\W*(?:gustave\W+)?(?:(?:lance|fais) (?:ta|la|une) (?:auto[- ]?)?calibration|(?:calibre|optimise|regle)[- ]toi(?: (?:tout seul|bien))?(?: (?:pour|sur|a) (?:ce|mon|cette|ma) (?:pc|ordinateur|ordi|machine|serveur|carte)\w*)?)\W*", plat(t)))
def panneau():
    r = rapport(); return dict({k: v for k, v in _e.items()}, phases=[{"id": k, "nom": n, "fait": _e["faites"].get(k) or (r.get("faites") or {}).get(k, "") * (not en_cours())} for k, n in PHASES], rapport={k: v for k, v in r.items() if k != "photo"}, peut_revenir=bool(r.get("photo")), **({} if en_cours() else {"plan": plan()}))
def ordonner(c):
    f = c.get("faire")
    if f == "lancer": lancer(c)
    elif f == "arreter": arreter()
    elif f == "revenir": revenir()
    else: raise ValueError("Demande inconnue")
    return panneau()
