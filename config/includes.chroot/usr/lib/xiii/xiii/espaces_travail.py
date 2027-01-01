# OS XIII — les espaces de travail de GUSTAVE (GL3) : un par client ou par film. Chacun a ses conversations, son dossier, sa consigne et sa mémoire, séparés du reste.
#   entrer(d)          au début d'une demande : l'espace de cette conversation vaut pour ce fil d'exécution
#   memoire()          le fichier de mémoire de l'espace en cours, ou « » hors d'un espace          consigne(d)   sa consigne, jointe à la consigne générale
#   mettre(i, e)       range la conversation i dans l'espace e (« » : hors des espaces)              suivre(de, vers)   une copie reste dans le même espace
# (espaces.py, lui, regroupe les applications du bureau.) Application développée par Matthieu Lamotte.
import json, os, re, secrets, shutil, threading
from . import config, gustave as G
from .francais import plat

MAXI, LONGUE = 40, 2000; _verrou = threading.RLock(); _ici = threading.local(); ID = re.compile(r"[0-9a-f]{8}")
def _f(): return os.path.join(G.DOSSIER, "espaces-travail.json")
def _lire():
    try: d = json.load(open(_f(), encoding="utf-8")); return {"E": {k: v for k, v in dict(d.get("E") or {}).items() if ID.fullmatch(k) and isinstance(v, dict)}, "C": {k: v for k, v in dict(d.get("C") or {}).items() if v in d["E"]}}
    except (OSError, ValueError, TypeError, KeyError, AttributeError): return {"E": {}, "C": {}}
def _garder(d): os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), d, 0o600, ensure_ascii=False)
def liste(): return sorted(({"id": k, "nom": v.get("nom") or "Espace"} for k, v in _lire()["E"].items()), key=lambda x: plat(x["nom"]))
def tous(): return _lire()["C"]
def de(i): return _lire()["C"].get(i, "")
def dossier(e): p = (_lire()["E"].get(e) or {}).get("dossier") or ""; return p if p and os.path.isdir(p) else ""
def mettre(i, e):
    with _verrou:
        d = _lire(); d["C"].pop(i, None)
        if e and e not in d["E"]: raise ValueError("Cet espace n'existe plus")
        if e: d["C"][i] = e
        _garder(d); return e
def suivre(vieux, neuf): e = de(vieux); e and mettre(neuf, e)

# --- pendant une demande
def entrer(d): _ici.e = de(getattr(d.ecran, "id", "") or ""); return _ici.e
def courant(): return getattr(_ici, "e", "")
def sortir(): _ici.e = ""
def _memoire(e): return os.path.join(G.DOSSIER, "espaces-travail", e, "memoire.md")
def memoire(): return _memoire(courant()) if courant() else ""
def consigne(d=None):
    e = de(getattr(d.ecran, "id", "") or "") if d is not None else courant(); x = _lire()["E"].get(e) if e else None
    return "\nTu travailles dans l'espace « %s »%s\n" % (x["nom"], " :\n" + x["consigne"] if x.get("consigne") else ".") if x else ""

# --- pour la page de ce PC
def _propre(c, x):
    if "nom" in c:
        x["nom"] = re.sub(r"\s+", " ", str(c["nom"] or "")).strip()[:40]
        if not x["nom"]: raise ValueError("Donne un nom à cet espace")
    if "consigne" in c:
        x["consigne"] = re.sub(r"[\x00-\x08\x0b-\x1f]", "", str(c["consigne"] or "")).strip()
        if len(x["consigne"]) > LONGUE: raise ValueError("Cette consigne est trop longue : %d caractères au plus" % LONGUE)
    if "dossier" in c:
        from . import distance as D
        p = os.path.realpath(os.path.expanduser(str(c["dossier"]))) if c["dossier"] else ""
        if p and not D.permis(p): raise ValueError("Ce dossier ne peut pas être choisi")
        x["dossier"] = p
    return x
def _souvenirs(e):
    from . import souvenirs as SV
    return [SV.phrase(x) for x in SV.lire(_memoire(e))]
def panneau(): d = _lire(); return {"L": [dict(x, consigne=d["E"][x["id"]].get("consigne", ""), dossier=d["E"][x["id"]].get("dossier", ""), n=sum(v == x["id"] for v in d["C"].values()), memoire=_souvenirs(x["id"])) for x in liste()], "maxi": LONGUE}
def ordonner(c):
    q, e = c.get("faire"), str(c.get("id") or "")
    with _verrou:
        d = _lire()
        if q == "creer":
            if len(d["E"]) >= MAXI: raise ValueError("Quarante espaces au plus")
            x = _propre({"nom": c.get("nom"), **{k: c[k] for k in ("consigne", "dossier") if k in c}}, {})
            if any(plat(v["nom"]) == plat(x["nom"]) for v in d["E"].values()): raise ValueError("Un espace porte déjà ce nom")
            e = secrets.token_hex(4); d["E"][e] = x; _garder(d); return dict(panneau(), id=e)
        if e not in d["E"]: raise ValueError("Cet espace n'existe plus")
        if q == "changer":
            x = _propre(c, d["E"][e])
            if any(k != e and plat(v["nom"]) == plat(x["nom"]) for k, v in d["E"].items()): raise ValueError("Un espace porte déjà ce nom")
            _garder(d)
        elif q == "oublier":                                          # une ligne de sa mémoire, ou toute
            from . import souvenirs as SV
            R = SV.lire(_memoire(e)); SV.ecrire([x for x in R if c.get("quoi") is not None and SV.phrase(x) != c["quoi"]], _memoire(e))
        elif q == "effacer": d["E"].pop(e); d["C"] = {k: v for k, v in d["C"].items() if v != e}; _garder(d); shutil.rmtree(os.path.dirname(_memoire(e)), ignore_errors=True)
        else: raise ValueError("Demande inconnue")
    return panneau()
