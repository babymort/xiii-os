# OS XIII — la première question ne doit pas attendre que GUSTAVE se lise lui-même. Sur un PC Windows lent, 9 secondes passaient à charger ses programmes, une fois par lancement.
# Une fois la fenêtre ouverte, ils se chargent en arrière-plan, un par un, sans gêner l'affichage. Rien n'est exécuté ni envoyé. Application développée par Matthieu Lamotte.
import importlib, os, re, sys, threading, time
ICI = os.path.dirname(os.path.abspath(__file__)); SOURCES = ("cerveau", "majordome", "distance"); _fait = []
def noms():
    """Ce que le cerveau va chercher en pleine question, lu dans son propre texte. Ce qui ouvre une fenêtre du bureau (GTK) reste à sa place."""
    L = []
    for s in SOURCES:
        for m in re.findall(r"^[ \t]+(?:try: )?from \. import ([\w, ]+)", open(os.path.join(ICI, s + ".py"), encoding="utf-8").read(), re.M): L += [x.split(" as ")[0].strip() for x in m.split(",")]
    def leger(n):
        try: return "Gtk" not in open(os.path.join(ICI, n + ".py"), encoding="utf-8").read(4000)
        except OSError: return False
    return [n for n in dict.fromkeys(L) if leger(n)]
def faire(pause=.02):
    for n in noms():
        if __package__ + "." + n in sys.modules: continue
        try: importlib.import_module("." + n, __package__)
        except Exception as e: print("préchauffe :", n, e, file=sys.stderr)          # il se chargera, ou se plaindra, au moment voulu
        time.sleep(pause)
    from . import competences
    try: competences.choisir("comment régler la lumière d'un entretien")
    except Exception as e: print("préchauffe :", e, file=sys.stderr)
def lancer(apres=1.5):
    """Une seule fois par programme."""
    if _fait: return
    _fait.append(1); t = threading.Timer(apres, faire); t.daemon = True; t.start()
