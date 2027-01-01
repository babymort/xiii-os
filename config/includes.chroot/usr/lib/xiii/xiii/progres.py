# OS XIII — la barre de progression au-dessus du champ de texte (N4).
#   Un projet, ou une réponse qui suit un plan : un point par étape, exact, affiché par défaut. Une réponse simple : un temps estimé d'après les précédentes, donc une option, éteinte au départ.
#   suivre(fil)     l'événement « avance » à montrer, ou None         durer(fil, s)   retient combien de temps a pris cette réponse
# Application développée par Matthieu Lamotte.
import json, os, statistics
from . import config, gustave as G

FORME = ""                                                            # « posee » au-dessus du champ, « collee » à son bord ; vide : pas encore montrée, Matthieu choisit
def reglage():
    r = G.reglage().get("progres"); r = r if isinstance(r, dict) else {}; return {"projet": r.get("projet") is not False, "reponse": r.get("reponse") is True, "forme": FORME}
def panneau(): return reglage()
def ordonner(c):
    k, v = c.get("cle"), c.get("valeur")
    if k not in ("projet", "reponse") or not isinstance(v, bool): raise ValueError("Réglage inconnu")
    r = reglage(); G.regler(progres={"projet": r["projet"], "reponse": r["reponse"], k: v}); return reglage()

def _f(): return os.path.join(G.DOSSIER, "durees.json")
def _lire():
    try: x = json.load(open(_f(), encoding="utf-8")); return x if isinstance(x, dict) else {}
    except (OSError, ValueError): return {}
def _cle(d): return "%s|%s" % (d.niveau or "auto", "oral" if getattr(d.ecran, "oral", False) else "ecrit")
def durer(fil, s):
    """Seulement un nombre de secondes, par effort. Ni la question, ni la réponse."""
    if s < .5 or fil.d.arret.is_set(): return
    x = _lire(); k = _cle(fil.d); x[k] = (x.get(k) or [])[-19:] + [round(s, 1)]; os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), x, 0o600)
def prevoir(fil):
    """Le temps habituel d'une réponse comme celle-ci, en secondes. None tant qu'il n'y en a pas eu trois."""
    L = [v for v in _lire().get(_cle(fil.d)) or [] if isinstance(v, (int, float))]; return round(statistics.median(L), 1) if len(L) > 2 else None
def etapes(fil):
    """[[texte, état]] et la part faite de l'étape en cours : la saison du projet, ou le plan de la réponse."""
    from . import projet_ia as PI
    P = [x for x in getattr(fil.d, "plan", None) or [] if isinstance(x, dict) and x.get("texte")]; p = PI.lire(fil.id) if PI.est(fil.id) else None
    if p and p["saisons"]:
        E = PI.courante(p)["etapes"]; f = sum(x.get("etat") == "fait" for x in P); return [[x["texte"][:120], x["etat"]] for x in E], round(f / len(P), 2) if P and any(x["etat"] == "en_cours" for x in E) else 0
    return [[str(x["texte"])[:120], x.get("etat") or "a_faire"] for x in P], 0
def suivre(fil):
    r = reglage()
    if not r["forme"] or fil.id.startswith("prog-"): return None
    L, part = etapes(fil) if r["projet"] else ([], 0)
    if len(L) > 1: return {"L": L[:40], "part": part, "forme": r["forme"]}
    return {"s": prevoir(fil), "forme": r["forme"]} if r["reponse"] else None
