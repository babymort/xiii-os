# OS XIII — ce que GUSTAVE signale en haut à droite de sa fenêtre (NO), et les téléchargements en cours, montrés par le liseré du bas.
#   dire(titre, texte, genre, vers, cle)   genre : info, bien, alerte, erreur. vers : la page qui répare (« grandes », « modele »…). cle : le même sujet se remplace au lieu de s'empiler
#   liste() / lus()                        les derniers, gardés d'une session à l'autre
#   avance(cle, nom, fait, total)          un téléchargement avance ; fini(cle) ; telechargements()
# Jamais une fenêtre qui bloque : on lit, ou on continue. Application développée par Matthieu Lamotte.
import json, os, threading, time
from . import config, gustave as G

GENRES = ("info", "bien", "alerte", "erreur"); MAXI = 60
_un = threading.RLock(); _T = {}
def _f(): return os.path.join(G.DOSSIER, "avis.json")
def _lire():
    try: d = json.load(open(_f(), encoding="utf-8")); return d if isinstance(d, dict) and isinstance(d.get("L"), list) else {"n": 0, "vu": 0, "L": []}
    except (OSError, ValueError): return {"n": 0, "vu": 0, "L": []}
def dire(titre, texte="", genre="info", vers="", cle=""):
    with _un:
        d = _lire(); n = time.time(); pareil = next((x for x in d["L"] if cle and x["cle"] == cle and x["titre"] == titre and x["texte"] == texte and n - x["t"] < 1800), None)
        if pareil: return pareil["n"]                                  # déjà dit il y a peu : le répéter lasse
        d["n"] += 1; d["L"] = ([{"n": d["n"], "t": n, "titre": str(titre)[:90], "texte": str(texte)[:320], "genre": genre if genre in GENRES else "info", "vers": vers, "cle": cle}] + [x for x in d["L"] if not cle or x["cle"] != cle])[:MAXI]
        try: os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), d, 0o600, ensure_ascii=False)
        except OSError: pass
        return d["n"]
def retirer(cle):
    """Le souci est réglé : l'avis n'a plus lieu d'être."""
    with _un:
        d = _lire(); L = [x for x in d["L"] if x["cle"] != cle]
        if len(L) != len(d["L"]): config.ecrire_json(_f(), dict(d, L=L), 0o600, ensure_ascii=False)
def liste(): d = _lire(); return {"L": d["L"], "neufs": sum(x["n"] > d["vu"] for x in d["L"]), "dernier": d["n"]}
def lus():
    with _un: d = _lire(); d["vu"] = d["n"]; config.ecrire_json(_f(), d, 0o600, ensure_ascii=False) if d["L"] else None
def vider():
    with _un: d = _lire(); config.ecrire_json(_f(), dict(d, L=[], vu=d["n"]), 0o600, ensure_ascii=False)

# ---------------------------------------------------------------- téléchargements
def nom_de(dest):
    """« Qwen3.5-9B-Q4_K_M.gguf » → « Capable (code) »."""
    b = os.path.basename(str(dest)); b = b[:-6] if b.endswith(".verif") else b[:-5] if b.endswith(".neuf") else b
    for p in G.PAR_CLE.tous().values():
        if os.path.basename(G.modele_local(p)) == b: return "Modèle « %s »" % p[1]
    if b.startswith(("llama-", "cudart-")): return "Moteur de GUSTAVE"
    if b.startswith("koboldcpp"): return "Moteur d'images"
    if "images" in str(dest).lower(): return "Modèle d'images"
    return b
def avance(cle, nom, fait, total):
    with _un: _T[cle] = {"nom": nom, "fait": int(fait), "total": int(total or 0), "t": time.time()}
def fini(cle):
    with _un: _T.pop(cle, None)
def telechargements():
    """[{nom, part}] : ce qui se télécharge en ce moment. Un téléchargement muet depuis une minute et demie est oublié : la coupure, elle, se dit ailleurs."""
    with _un:
        for k in [k for k, x in _T.items() if time.time() - x["t"] > 90]: del _T[k]
        L = [{"nom": x["nom"], "part": round(min(1, x["fait"] / x["total"]), 4) if x["total"] else None, "go": round(x["total"] / 1e9, 2)} for x in _T.values()]
    e = G.lire_etat()                                                  # commencé par un autre programme de ce compte
    if not L and e.get("etape") in ("moteur", "modele") and e.get("total") and time.time() - e.get("maj", 0) < 60: L.append({"nom": "Modèle « %s »" % e.get("nom", "") if e["etape"] == "modele" else "Moteur de GUSTAVE", "part": round(min(1, e["fait"] / e["total"]), 4), "go": round(e["total"] / 1e9, 2)})
    return L
def panneau(): return dict(liste(), telechargements=telechargements())
def ordonner(c):
    f = c.get("faire")
    if f == "lus": lus()
    elif f == "vider": vider()
    elif f == "eveil": G.en_repos() and G.reveiller()                  # la personne commence à écrire : le modèle revient pendant qu'elle tape
    else: raise ValueError("Demande inconnue")
    return panneau()
