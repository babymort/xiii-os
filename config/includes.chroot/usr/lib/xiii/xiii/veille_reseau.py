# OS XIII — appareils de plateau surveillés : une notification quand l'un d'eux ne répond plus, une autre quand il revient.
# La liste se remplit dans Scanner IP XIII (clic droit › Surveiller, ou l'onglet Plan) ; la barre appelle veiller() toutes les 20 secondes.
# Application développée par Matthieu Lamotte.
import os, json, time
from . import config

LISTE = os.path.expanduser("~/.config/xiii/reseau-veille.json")
ETAT = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", "xiii-veille-reseau.json")
ESSAIS = 2          # un seul ping perdu n'est pas une panne


def _lire(f, d):
    try: return json.load(open(f))
    except (OSError, ValueError): return d


def liste(): return _lire(LISTE, [])
def etats(): return _lire(ETAT, {})


def basculer(a):
    """Surveille l'appareil, ou cesse de le surveiller. Renvoie True s'il est maintenant surveillé."""
    L = liste(); reste = [x for x in L if x["ip"] != a["ip"]]; neuf = len(reste) == len(L)
    if neuf: reste.append({"ip": a["ip"], "nom": a.get("nom") or a["ip"], "mac": a.get("mac", ""), "type": a.get("type", "")})
    os.makedirs(os.path.dirname(LISTE), exist_ok=True); config.ecrire_json(LISTE, reste, ensure_ascii=False); return neuf


def tour(L, E, repond, branche=True, t=None):
    """Un passage : (nouveaux états, [(titre, texte, grave)]). E : {ip: {"rate": n, "perdu": bool, "depuis": t}}."""
    t = t or time.time(); N, M = {}, []
    if not branche:                         # câble de ce PC débranché : une phrase, pas une alerte par appareil
        if not E.get("_seul"): M.append(("Ce PC n'est plus sur le réseau", "Vérifiez son câble ou son Wi-Fi. Les %d appareils surveillés ne sont plus suivis." % len(L), True))
        return dict(E, _seul=True), M
    for a in L:
        e = dict(E.get(a["ip"]) or {"rate": 0, "perdu": False, "depuis": t})
        if repond.get(a["ip"]):
            if e["perdu"]: d = int((t - e["depuis"]) / 60); M.append(("%s répond de nouveau" % a["nom"], "%s, après %s." % (a["ip"], "moins d'une minute" if d < 1 else "%d min" % d), False)); e["depuis"] = t
            e.update(rate=0, perdu=False)
        else:
            e["rate"] += 1
            if e["rate"] == ESSAIS and not e["perdu"]: e.update(perdu=True, depuis=t); M.append(("%s ne répond plus" % a["nom"], "%s : vérifiez son alimentation et son câble." % a["ip"], True))
        N[a["ip"]] = e
    return N, M


def veiller():
    """À lancer hors de la boucle d'affichage."""
    L = liste()
    if not L: return
    import concurrent.futures as cf, subprocess
    from . import netscan as N
    branche = bool(N.interfaces_reseau())
    with cf.ThreadPoolExecutor(16) as ex: R = dict(zip([a["ip"] for a in L], ex.map(lambda a: N.ping(a["ip"]), L))) if branche else {}
    E, M = tour(L, etats(), R, branche); config.ecrire_json(ETAT, E)
    for titre, texte, grave in M:
        subprocess.Popen(["notify-send", "-a", "Réseau de plateau", "-i", "network-error" if grave else "network-wired"] + (["-u", "critical"] if grave else []) + ["--", titre, texte], stderr=subprocess.DEVNULL)
