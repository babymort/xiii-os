# OS XIII — dialogue avec labwc-XIII (le gestionnaire de fenêtres d'OS XIII) :
#   réglages <xiii>…</xiii> de rc.xml (animations, couleur du cadre « au premier plan », secouer, groupes d'ancrage, écrans),
#   Scène (façon Stage Manager) : fichier $XDG_RUNTIME_DIR/xiii-scene + signal SIGUSR1 au gestionnaire de fenêtres.
# Application développée par Matthieu Lamotte.
import os, subprocess
import xml.etree.ElementTree as ET
from gi.repository import GLib

RC = os.path.join(GLib.get_user_config_dir(), "labwc", "rc.xml")
SCENE = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-scene")
_present = None


def present():
    """labwc-XIII est-il le gestionnaire installé ? (sinon : labwc de Debian, sans ces ajouts)"""
    global _present
    if _present is None:
        try: _present = "xiii" in subprocess.run(["labwc", "--version"], capture_output=True, text=True, timeout=3).stdout
        except Exception: _present = False
    return _present


def _loc(t): return t.split("}")[-1]


def lire(cle, defaut=None, rc=RC):
    try:
        x = next((e for e in ET.parse(rc).getroot() if _loc(e.tag) == "xiii"), None)
        v = next((e.text for e in x if _loc(e.tag) == cle), None) if x is not None else None
        return defaut if v is None else v
    except Exception: return defaut


def regler(rc=RC, recharger=True, **kv):
    """Écrit <xiii><cle>valeur</cle></xiii> ; True/False → yes/no. Ne recharge labwc que si quelque chose change."""
    try: t = ET.parse(rc)
    except Exception: return False
    r = t.getroot(); x = next((e for e in r if _loc(e.tag) == "xiii"), None)
    if x is None: x = ET.SubElement(r, "xiii")
    change = False
    for k, v in kv.items():
        v = ("yes" if v else "no") if isinstance(v, bool) else str(v)
        e = next((e for e in x if _loc(e.tag) == k), None)
        if e is None: e = ET.SubElement(x, k)
        if e.text != v: e.text = v; change = True
    if change:
        t.write(rc, encoding="UTF-8", xml_declaration=True)
        if recharger:
            try: subprocess.Popen(["labwc", "--reconfigure"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError: pass
    return change


def synchro(cfg, rc=RC, recharger=True):
    """Aligne labwc-XIII sur les réglages d'OS XIII : animations (Paramètres › Apparence et Accessibilité), couleur d'accent."""
    return regler(rc, recharger, animations=bool(cfg.get("animations", True) and cfg.get("animations_fenetres", True)),
                  ontopColor=cfg.get("accent") or "#f0b378", rememberPlaces=bool(cfg.get("fen_memoire", True)), inactiveOpacity=int(cfg.get("fen_transparence_inactives") or 100))


def _demander(lettre):
    """Écrit une demande d'une lettre pour labwc-XIII, le réveille, puis remet l'état de la Scène."""
    import signal, time
    try: avant = open(SCENE).read()
    except OSError: avant = "0"
    open(SCENE, "w").write(lettre); subprocess.run(["pkill", "-USR1", "-x", "labwc"]); time.sleep(.15); open(SCENE, "w").write(avant)


def vignette(): _demander("v")


def scene_active():
    try: return open(SCENE).read(1) == "1"
    except Exception: return False


def scene(on):
    try:
        with open(SCENE, "w") as f: f.write("1" if on else "0")
    except OSError: return False
    try: subprocess.run(["pkill", "-USR1", "-x", "-u", str(os.getuid()), "labwc"], timeout=3)
    except Exception: return False
    return True


GROUPES = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-groupes.json")


def groupes(fenetres, chemin=GROUPES):
    """Groupes d'ancrage (écrits par labwc-XIII) traduits en listes de fenêtres de la barre (objets fenetres.Fenetre).
    Une fenêtre est reconnue par appli + titre, ou par l'appli seule si elle n'a qu'une fenêtre ouverte."""
    import json
    try: G = json.load(open(chemin))
    except Exception: return []
    r = []
    for g in G:
        membres = []
        for m in g:
            c = [f for f in fenetres if f.app_id == m.get("app_id") and f.titre == m.get("title")]
            if not c:
                c = [f for f in fenetres if f.app_id == m.get("app_id")]
                c = c if len(c) == 1 else []
            if c and c[0] not in membres: membres.append(c[0])
        if len(membres) >= 2: r.append(membres)
    return r
