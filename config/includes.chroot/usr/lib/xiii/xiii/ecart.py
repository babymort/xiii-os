# OS XIII — l'écart avec Claude (AG9) et le contrôle des fiches (ID10).
#   proposer()            des questions prises dans tes conversations, sans rien de personnel ; la personne choisit celles qui partent
#   lancer(questions)     GUSTAVE et Claude répondent à chacune. Les réponses sont montrées sans dire qui a écrit quoi : voter(i, v), puis bilan() par genre
#   fiches()              chaque compétence de la personne, essayée avec et sans elle, notée à l'aveugle par Claude en deux demandes. Celles qui n'aident pas sont signalées, jamais effacées
# Rien ne part sans un clic, et la page dit ce qui part. Application développée par Matthieu Lamotte.
import glob, json, os, random, re, threading, time
from . import config, gustave as G, moteurs as M, renfort as RF
from .francais import plat

MAXI, GENRES = 40, {"discuter": "Discuter", "code": "Code", "reflechir": "Réfléchir", "ecrire": "Écrire", "traduire": "Traduire"}
TON = "Réponds en français, directement, à une personne que tu tutoies. Pas d'introduction ni de conclusion.\n\n"
_e = {"etape": "", "dit": "", "part": 0.0}; _un = threading.Lock(); _stop = threading.Event()
class Pas(ValueError):
    """Une phrase à montrer."""
def _f(): return os.path.join(G.DOSSIER, "ecart.json")
def lire():
    try: d = json.load(open(_f(), encoding="utf-8")); return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}
def _garder(**k): os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), dict(lire(), **k), 0o600, ensure_ascii=False)

# ---------------------------------------------------------------- les questions
def convient(t):
    """Une vraie question, qui se comprend seule, et qui ne dit rien de privé."""
    from . import aiguillage as AG, pouce
    p = plat(t); n = len(p.split())
    return 5 <= n <= 70 and "Fichier joint" not in t and "```" not in t and not (RF.PERSO.search(p) or AG.INTIME.search(p) or AG.GESTE.match(p) or AG.CHOSE_PC.search(p) and not M.ECRIRE.search(p)) and pouce.cacher(t) == t and not re.match(r"\W*(?:et|donc|mais|ok|oui|non|merci|encore|pareil|continue|la suite|on encha)\b", p)
def proposer(maxi=MAXI):
    from . import banc, cerveau as C
    R, vus = [], set()
    for f in sorted(glob.glob(os.path.join(C.HISTO, "*.json")), key=os.path.getmtime, reverse=True)[:120]:
        try: L = [m["content"].strip() for m in json.load(open(f, encoding="utf-8")).get("messages", []) if m.get("role") == "user" and isinstance(m.get("content"), str)]
        except (OSError, ValueError): continue
        for t in L[:3]:
            if convient(t) and plat(t) not in vus: vus.add(plat(t)); R.append(t)
        if len(R) >= maxi: break
    return [{"q": t[:600], "genre": _genre(t), "toi": True} for t in R[:maxi]] + [{"q": t, "genre": g, "toi": False} for g, L in banc.QUESTIONS.items() if g in GENRES for t in L][:max(0, 10 - len(R))]
def _genre(t): g = M.metier(t); return g if g in GENRES else "discuter"

# ---------------------------------------------------------------- les deux réponses
def _gustave(q):
    """GUSTAVE, tel qu'il répond d'habitude, sans outil ni mémoire, et sans se faire aider."""
    from . import cerveau as C, conduite
    class Ecran:
        voix = False
        def __getattr__(self, _n): return lambda *a, **k: None
    d = C.Dialogue(Ecran(), outils=[]); d.origine, d.prive, d.arret = "ecart", True, _Arret(); d.demander(q); r = d.messages[-1]
    return (r.get("content") or "").strip() if r["role"] == "assistant" else ""
_actuel = [None]
def _Arret():
    from .cerveau import Arret
    _actuel[0] = Arret(); return _actuel[0]
def _brut(q, savoir=""):
    """La réponse du modèle seul, avec ou sans une fiche, sans qu'aucune autre ne s'en mêle."""
    from . import alpha, cerveau as C
    class Ecran:
        voix = False
        def __getattr__(self, _n): return lambda *a, **k: None
    d = C.Dialogue(Ecran(), outils=[]); d.arret = _Arret(); return (alpha.dire(d, None, TON.strip(), savoir + q, "faible", ()) or "").strip()
def _claude(q): return RF.echanger("claude", TON + q).strip()
def _pret():
    if "claude" not in RF.actives(): raise Pas("Relie d'abord Claude : Réglages, Comptes d'IA.")
    if RF.repos("claude"): raise Pas("Claude se repose, de retour %s." % (lambda h: h if h.startswith("le ") else "à " + h)(RF.heure(RF.repos("claude"))))
    if not (G.pret() or G.en_repos()): raise Pas("Le modèle de GUSTAVE n'est pas prêt.")
def _fond(f, *a):
    if not _un.acquire(blocking=False): raise Pas("Un essai est déjà en cours.")
    _stop.clear(); _e.update(etape="encours", dit="", part=0.0)
    def faire():
        try: f(*a); _e.update(etape="arrete" if _stop.is_set() else "fini", part=1.0)
        except (ValueError, OSError, RuntimeError) as x: _e.update(etape="rate", dit=str(x)[:200])
        finally: _un.release()
    threading.Thread(target=faire, daemon=True).start()
def _serie(Q):
    S = []
    for i, q in enumerate(Q):
        if _stop.is_set(): break
        _e.update(dit="Question %d sur %d : GUSTAVE répond." % (i + 1, len(Q)), part=i / len(Q)); a = _gustave(q)
        if _stop.is_set(): break
        _e.update(dit="Question %d sur %d : Claude répond." % (i + 1, len(Q)), part=(i + .6) / len(Q))
        try: b = _claude(q)
        except RF.Pas as x:                                          # sa limite est atteinte : ce qui est fait reste
            _garder(t=time.time(), serie=S); raise Pas("Claude s'est arrêté après %d question%s : %s. Tu peux voter pour celles qui sont là." % (len(S), "s" * (len(S) > 1), str(x).rstrip("."))) from x
        if a and b: S.append({"q": q, "genre": _genre(q), "gustave": a[:6000], "claude": b[:6000], "premier": random.choice(("gustave", "claude")), "vote": "", "modele": G.lire_etat().get("nom", "")}); _garder(t=time.time(), serie=S)
def lancer(Q):
    Q = [str(q).strip()[:600] for q in Q if str(q).strip()][:MAXI] if isinstance(Q, list) else []
    if not Q: raise Pas("Coche au moins une question.")
    _pret(); _garder(serie=[], t=time.time()); _fond(_serie, Q)
def arreter(): _stop.set(); _actuel[0] and _actuel[0].arreter()
def voter(i, v):
    S = lire().get("serie") or []
    if not isinstance(i, int) or not 0 <= i < len(S) or v not in ("1", "2", "egal"): raise Pas("Vote inconnu")
    x = S[i]; x["vote"] = "egal" if v == "egal" else x["premier"] if v == "1" else {"gustave": "claude", "claude": "gustave"}[x["premier"]]; _garder(serie=S)
def bilan(S=None):
    """Par genre : combien de fois chacun a été préféré, et ce que ça veut dire."""
    S = lire().get("serie") or [] if S is None else S; R = []
    for g, n in GENRES.items():
        V = [x["vote"] for x in S if x["genre"] == g and x["vote"]]
        if not V: continue
        a, b, e = (V.count(k) for k in ("gustave", "claude", "egal")); t = len(V)
        R.append({"genre": g, "nom": n, "gustave": a, "claude": b, "egal": e, "dit": "Trop peu de questions pour conclure." if t < 4 else "GUSTAVE suffit." if a + e >= .7 * t else "Claude fait nettement mieux." if b >= .7 * t else "Ça dépend de la question.", "confier": t >= 4 and b >= .7 * t and g != "discuter" and M.choisi(g) != "compte:claude"})
    return R
def confier(g):
    """« Confier le code à Claude » : le même réglage que « Un modèle par métier »."""
    if not any(x["genre"] == g and x["confier"] for x in bilan()): raise Pas("Ce genre de demande n'a pas assez de votes.")
    M.choisir(g, "compte:claude")

# ---------------------------------------------------------------- les fiches
def _miennes():
    from . import competences as K
    return [x for x in K._deposees() if not x.get("alerte") and x["id"] != "ma-feuille-de-service"][:20]          # l'exemple livré avec le dossier n'est pas à elle
def _json(t):
    from .alpha import _lire_json
    return _lire_json(t) or {}
def _fiches():
    from . import competences as K
    F = _miennes(); _e.update(dit="Claude écrit une question pour chaque fiche.", part=.05)
    d = _json(_claude("Voici des fiches de savoir-faire, numérotées. Pour chacune, écris une demande courte et réaliste qu'une personne ferait, et que la fiche aiderait à traiter. N'évoque pas la fiche.\n\n%s\n\nRends seulement du JSON : {\"questions\": [\"…\", \"…\"]}, une par fiche, dans l'ordre." % "\n\n".join("Fiche %d : %s\n%s" % (i + 1, x["titre"], K.contenu(x)[:900]) for i, x in enumerate(F))))
    Q = [str(q)[:400] for q in d.get("questions") or []]
    if len(Q) != len(F): raise Pas("Claude n'a pas rendu une question par fiche. Réessaie.")
    P = []
    for i, (x, q) in enumerate(zip(F, Q)):
        if _stop.is_set(): return
        _e.update(dit="Fiche %d sur %d : %s." % (i + 1, len(F), x["titre"]), part=.1 + .8 * i / len(F)); avec = _brut(q, "[Savoir-faire : appuie-toi dessus pour répondre, sans le citer.\n%s]\n\n" % K.extrait(K.contenu(x), q, 5200)); sans = _brut(q); P.append((avec, sans, random.random() < .5))
    if _stop.is_set(): return
    _e.update(dit="Claude compare les réponses, sans savoir laquelle a la fiche.", part=.92)
    d = _json(_claude("Pour chaque demande, deux réponses. Dis laquelle aide le mieux : juste, concrète, complète sans être longue. 1, 2, ou 0 si elles se valent.\n\n%s\n\nRends seulement du JSON : {\"choix\": [1, 0, 2]}, dans l'ordre." % "\n\n".join("Demande %d : %s\nRéponse 1 : %s\nRéponse 2 : %s" % (i + 1, q, *((a, s) if o else (s, a))) for i, (q, (a, s, o)) in enumerate((q, (a[:1800], s[:1800], o)) for q, (a, s, o) in zip(Q, P)))))
    V = d.get("choix") or []
    if len(V) != len(F) or any(v not in (0, 1, 2) for v in V): raise Pas("Claude n'a pas noté toutes les fiches. Réessaie.")
    A = {y["id"]: y for y in lire().get("fiches") or []}; R = []
    for x, q, (_a, _s, o), v in zip(F, Q, P, V): r = "egal" if not v else "aide" if (v == 1) == o else "gene"; n = (A.get(x["id"]) or {}).get("suite", []); R.append({"id": x["id"], "titre": x["titre"], "q": q, "r": r, "suite": (n + [r])[-6:]})
    _garder(fiches=R, fiches_t=time.time())
def fiches():
    if not _miennes(): raise Pas("Tu n'as pas encore de fiche à toi. GUSTAVE en écrit quand tu cliques « Garder la méthode » sous une réponse de Claude.")
    _pret(); _fond(_fiches)
def inutile(x): return x["suite"][-2:] in (["gene", "gene"], ["egal", "gene"], ["gene", "egal"], ["egal", "egal"])          # deux essais de suite sans rien apporter : un seul ne prouve rien

def resume(): n = sum(bool(x["vote"]) for x in lire().get("serie") or []); return "%d réponse%s comparée%s." % (n, "s" * (n > 1), "s" * (n > 1)) if n else "Qui répond le mieux, sans savoir qui a écrit."
def panneau():
    d = lire(); S = d.get("serie") or []
    return dict(_e, serie=[{"i": i, "q": x["q"], "genre": GENRES[x["genre"]], "vote": x["vote"], "premier": x["premier"] if x["vote"] else "", "L": [x["gustave"], x["claude"]] if x["premier"] == "gustave" else [x["claude"], x["gustave"]]} for i, x in enumerate(S)], bilan=bilan(S), fiches=[dict(x, inutile=inutile(x)) for x in d.get("fiches") or []], fiches_t=d.get("fiches_t", 0), nfiches=len(_miennes()), claude="claude" in RF.actives())
def ordonner(c):
    f = c.get("faire")
    if f == "proposer": return {"L": proposer()}
    if f == "lancer": lancer(c.get("questions"))
    elif f == "arreter": arreter()
    elif f == "voter": voter(c.get("i"), str(c.get("v")))
    elif f == "confier": confier(str(c.get("genre")))
    elif f == "fiches": fiches()
    elif f == "effacer": _garder(serie=[])
    else: raise Pas("Demande inconnue")
    return panneau()
