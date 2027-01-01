# OS XIII — les chiffres de GUSTAVE : qui a répondu, en combien de temps, à quelle vitesse, avec combien de jetons ; et ce que ça demande au PC. En direct, en moyenne et depuis le début.
#   noter(ia, …)          un échange avec un modèle, d'ici ou d'ailleurs. Les jetons annoncés par le programme quand il les donne, sinon estimés, et c'est dit
#   bilan(f, t0)          ce qu'il faut écrire en petit sous une réponse
#   panneau()             la page « Utilisation » des réglages
# Rien ne sort du PC, et aucune question n'est gardée ici : seulement des nombres, jour par jour. Fichier : ~/.local/share/xiii/gustave/mesures.json. Application développée par Matthieu Lamotte.
import json, os, re, sys, threading, time
from . import config, gustave as G

FICHIER = lambda: os.path.join(G.DOSSIER, "mesures.json"); JOURS = 400
_L, _un = [], threading.RLock(); _d = {}
def _lire():
    if _d.get("f") != FICHIER():
        try: x = json.load(open(FICHIER(), encoding="utf-8")); x = x if isinstance(x, dict) else {}
        except (OSError, ValueError): x = {}
        _d.clear(); _d.update(f=FICHIER(), jours=x.get("jours") or {}, sondes=x.get("sondes") or {}, debut=x.get("debut") or time.strftime("%Y-%m-%d"))
    return _d
def _ecrire():
    os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(FICHIER(), {k: _d[k] for k in ("debut", "jours", "sondes")}, 0o600)
def estimer(t): return max(1, round(len(t) / 3.6)) if t else 0         # en français, un jeton fait un peu moins de quatre lettres
def noter(ia, modele="", entree=0, sortie=0, secondes=0.0, exact=False, arret=None, vitesse=0.0):
    x = {"t": time.time(), "ia": ia, "modele": str(modele or "")[:60], "in": int(entree), "out": int(sortie), "s": round(secondes, 2), "exact": bool(exact), "arret": arret, "v": round(vitesse or (sortie / secondes if secondes > .2 else 0), 1)}
    with _un:
        _L.append(x); del _L[:-200]; d = _lire(); j = d["jours"].setdefault(time.strftime("%Y-%m-%d"), {}); c = j.setdefault(ia, {"n": 0, "in": 0, "out": 0, "s": 0}); c["n"] += 1; c["in"] += x["in"]; c["out"] += x["out"]; c["s"] = round(c["s"] + x["s"], 1)
        for k in sorted(d["jours"])[:-JOURS]: del d["jours"][k]
        try: _ecrire()
        except OSError as e: print("mesures :", e, file=sys.stderr)
def usage(fin):
    """(entrée, sortie) dits par le programme officiel dans son dernier message, ou None."""
    u = next((v for v in ((fin or {}).get("usage"), (fin or {}).get("stats"), ((fin or {}).get("result") or {}).get("usage") if isinstance((fin or {}).get("result"), dict) else None) if isinstance(v, dict)), None)
    if not u: return None
    n = lambda *K: sum(int(u[k]) for k in K if isinstance(u.get(k), (int, float)))
    e, s = n("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "prompt_tokens") or n("inputTokens", "promptTokens"), n("output_tokens", "completion_tokens") or n("outputTokens", "completionTokens"); return (e, s) if e or s else None

def _pleine(d, L):
    """La part de la mémoire de conversation déjà prise, en %, quand c'est le modèle de ce PC qui répond. Au-delà, les plus vieux échanges sont résumés."""
    X = [x for x in L if x["ia"] in ("gustave", "GUSTAVE", "")]
    try: return min(100, round(100 * max(x["in"] + x["out"] for x in X) / max(1, d.ctx()))) if X else 0
    except (TypeError, KeyError, AttributeError): return 0
def bilan(d, t0):
    """{par: [{ia, modele, out, v}], in, out, v, s, skills, exact} pour cette réponse."""
    with _un: L = [x for x in _L if x["t"] >= t0 and (x["arret"] is None or x["arret"] is d.arret or getattr(x["arret"], "de", None) is d.arret)]
    P = {}
    for x in L:
        c = P.setdefault((x["ia"], x["modele"]), {"ia": x["ia"], "modele": x["modele"], "n": 0, "out": 0, "s": 0}); c["n"] += 1; c["out"] += x["out"]; c["s"] += x["s"]
    s, o = time.time() - t0, sum(x["out"] for x in L); K = []
    for c in (getattr(d, "comp", None), *(getattr(d, "comps_servies", None) or [])):
        t = c if isinstance(c, str) else (c or {}).get("titre") if isinstance(c, dict) else ""
        if t and t not in K: K.append(t)
    t = sum(x["s"] for x in L); return {"par": [{"ia": c["ia"], "modele": c["modele"], "n": c["n"]} for c in P.values()], "in": sum(x["in"] for x in L), "out": o, "v": max((x["v"] for x in L), default=0) if len(L) == 1 else round(o / t, 1) if t > .5 else 0, "s": round(s, 1), "exact": all(x["exact"] for x in L), "skills": K[:6], "memoire": _pleine(d, L)}

# ---------------------------------------------------------------- le PC, de temps en temps
_disque = {}
def _debit():
    """Octets lus par seconde sur les disques, depuis la dernière fois."""
    try:
        if sys.platform == "win32":
            import gustave_windows as GW
            f = getattr(GW, "lectures", None); n = f() if f else None
        else: n = sum(int(l.split()[5]) * 512 for l in open("/proc/diskstats") if re.fullmatch(r"(?:sd[a-z]+|nvme\d+n\d+|vd[a-z]|mmcblk\d+|hd[a-z])", l.split()[2]))
    except (OSError, ValueError, IndexError): n = None
    if n is None: return None
    t = time.time(); a, _disque["v"] = _disque.get("v"), (t, n); return max(0, round((n - a[1]) / (t - a[0]))) if a and t - a[0] > .2 else None
def sonder(r=None):
    """Une mesure du PC, ajoutée aux moyennes. Appelée par la page ouverte, et une fois par réponse : jamais en boucle dans le fond."""
    from . import moniteur
    r = r or moniteur.lecture(True); g = r.get("carte") or {}; v = {"cpu": r["cpu"]["part"], "ram": round(100 * r["ram"]["utilise"] / r["ram"]["total"], 1), "gpu": g.get("part"), "vram": round(100 * g["utilise"] / g["total"], 1) if g.get("total") else None, "degres": g.get("degres"), "watts": g.get("watts"), "disque": _debit()}
    with _un:
        S = _lire()["sondes"]
        for k, x in v.items():
            if x is None: continue
            c = S.setdefault(k, {"n": 0, "m": 0, "max": 0}); c["n"] = min(c["n"] + 1, 5000); c["m"] = round(c["m"] + (x - c["m"]) / c["n"], 2); c["max"] = max(c["max"], x)
        if time.time() - _d.get("ecrit", 0) > 30: _d["ecrit"] = time.time(); _ecrire()
    return r, v
def panneau():
    r, v = sonder(); d = _lire(); J = d["jours"]; auj = J.get(time.strftime("%Y-%m-%d"), {}); T = {}
    for j in J.values():
        for ia, c in j.items():
            t = T.setdefault(ia, {"n": 0, "in": 0, "out": 0, "s": 0})
            for k in t: t[k] += c.get(k, 0)
    from . import equipe as EQ
    nom = lambda k: EQ.NOMS.get(k, k); D = [x for x in _L if x["ia"] == "gustave"]; dernier = _L[-1] if _L else None
    return {"pc": r, "ici": v, "moyennes": {k: {"m": c["m"], "max": c["max"]} for k, c in d["sondes"].items()}, "debut": d["debut"],
            "vitesse": {"ici": D[-1]["v"] if D else 0, "moyenne": round(T["gustave"]["out"] / T["gustave"]["s"], 1) if T.get("gustave", {}).get("s") else 0, "max": max((x["v"] for x in D), default=0)}, "dernier": {k: dernier[k] for k in ("ia", "modele", "out", "s", "v")} if dernier else None,
            "jour": {k: sum(c[k] for c in auj.values()) for k in ("n", "in", "out")}, "total": {k: sum(c[k] for c in T.values()) for k in ("n", "in", "out", "s")}, "par": sorted(({"ia": k, "nom": nom(k), **c, "jour": auj.get(k, {}).get("n", 0)} for k, c in T.items()), key=lambda x: -x["out"]),
            "jours": [{"j": k, "n": sum(c["n"] for c in J[k].values()), "out": sum(c["out"] for c in J[k].values())} for k in sorted(J)[-30:]]}
def ordonner(c):
    if c.get("faire") == "zero":                                      # remettre les compteurs à zéro : demandé deux fois par la page
        with _un: _lire(); _d.update(jours={}, sondes={}, debut=time.strftime("%Y-%m-%d")); _ecrire()
        return panneau()
    if c.get("faire") == "liberer": from . import moniteur; moniteur.ordonner(c); return panneau()
    raise ValueError("Demande inconnue")
