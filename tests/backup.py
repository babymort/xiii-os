# Copie des rushes : branchement (demander, tout de suite, rien), disque choisi absent, reprise, fichiers illisibles, deux copies.
# Usage : python3 tests/backup.py [/usr/lib/xiii]   (sans vrai disque : les points de montage sont simulés)
import sys, os, json, time, tempfile, shutil
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "/usr/lib/xiii")
H = tempfile.mkdtemp(prefix="xiii-backup-"); os.environ.update(HOME=H, XDG_CONFIG_HOME=H + "/.config", XDG_DATA_HOME=H + "/.local/share")
from gi.repository import GLib
from xiii import config, backup as K, systeme as S
S.DEMO = False; N = [0, 0]; AVIS = []
def dit(ok, quoi): N[0 if ok else 1] += 1; print("OK       " if ok else "ÉCHEC    ", quoi)
S.detacher = lambda c: AVIS.append(c) if isinstance(c, list) and c[0] == "notify-send" else None
S.progres = lambda *a: None

M = H + "/media/"; K.BASES = (M,); MONTES = {}
def disque_de(p):
    for u, pt in MONTES.items():
        if (p + "/").startswith(pt + "/"): return {"uuid": u, "source": "/dev/" + u, "point": pt}
    return {"uuid": "SYSTEME", "source": "/dev/sys", "point": "/"}
K.disque_de = disque_de; K.point_de = lambda d: MONTES.get(d["uuid"]) if d["uuid"] != "SYSTEME" else "/"
def monter(u, nom): MONTES[u] = M + nom; os.makedirs(M + nom, exist_ok=True); return M + nom
def ecrire(p, n=200000, date=1766000000): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(os.urandom(n)); os.utime(p, (date, date))
def sup(u, nom): return {"id": u, "nom": nom, "chemin": MONTES[u], "utilise": 0, "libre": 0, "amovible": True, "mount": None}

class Shell: cfg = dict(config.charger(), backup_vers_suite=False, projet_actif="", backup_nom="J01")
def moteur(**kw): Shell.cfg.update(kw); B = K.Moteur(Shell, ecouter=False); B._apres = lambda t: None; B.ouvertes = []; B.demander = lambda s: B.ouvertes.append(s["nom"]); return B
def attendre(B, n=None):
    fin = time.time() + 30
    while time.time() < fin and any(t["etat"] in K.EN_COURS for t in B.transferts): time.sleep(.02)
    return B.transferts[-1] if B.transferts else None
def tourner(cond, s=5):
    c = GLib.MainContext.default(); fin = time.time() + s
    while time.time() < fin and not cond(): c.iteration(False); time.sleep(.01)

nav = monter("NAV", "NAVETTE"); carte = monter("CARTE", "A001"); cle = monter("CLE", "PAPIERS")
for i in range(3): ecrire("%s/DCIM/A001C00%d.mov" % (carte, i))
ecrire(cle + "/facture.pdf")
B = moteur(); B.poser_destination(nav + "/Rushes", 1, "NAVETTE")
dit(Shell.cfg["backup_destination_disque"]["uuid"] == "NAV" and Shell.cfg["backup_destination_disque"]["rel"] == "Rushes", "le disque choisi est retenu par son identifiant")

# --- branchement
Shell.cfg["mode_bureau"] = "classique"
B.examiner(sup("CARTE", "A001")); tourner(lambda: B.ouvertes)
dit(B.ouvertes == ["A001"] and not B.transferts, "« Me demander » : la fenêtre s'ouvre, même en mode Classique")
vu = []; B.ouvertes.clear(); B.notifieurs[cle] = lambda: vu.append(1); B.examiner(sup("CLE", "PAPIERS")); tourner(lambda: vu)
dit(vu and not B.ouvertes, "une clé sans rushes garde la notification habituelle")
vu.clear(); B.notifieurs[nav] = lambda: vu.append(1); B.examiner(sup("NAV", "NAVETTE")); tourner(lambda: vu)
dit(vu and not B.ouvertes and not B.transferts, "le disque de destination n'est jamais copié sur lui-même")
B.set_branchement("rien"); vu.clear(); B.notifieurs[carte] = lambda: vu.append(1); B.examiner(sup("CARTE", "A001")); tourner(lambda: vu)
dit(vu and not B.transferts, "« Ne rien faire » : rien ne se lance")
B.set_branchement("auto"); B.examiner(sup("CARTE", "A001")); tourner(lambda: B.transferts); t = attendre(B)
dit(t and t["etat"] == "fini" and not B.ouvertes and len(os.listdir(nav + "/Rushes/J01/A001/DCIM")) == 3, "« Copier tout de suite » : copie vérifiée sur le disque choisi, sans question")
dit(open(carte + "/DCIM/A001C000.mov", "rb").read() == open(nav + "/Rushes/J01/A001/DCIM/A001C000.mov", "rb").read() and not [f for _d, _s, F in os.walk(nav) for f in F if f.endswith(".xiii-partiel")], "copies identiques, aucun morceau oublié")

# --- carte rebranchée
B.demarrer(sup("CARTE", "A001")); t = attendre(B)
dit(t.get("rien") and os.listdir(nav + "/Rushes/J01") == ["A001"], "carte rebranchée : rien de nouveau, pas de double")
ecrire(carte + "/DCIM/A001C003.mov"); B.demarrer(sup("CARTE", "A001")); t = attendre(B)
dit(t["etat"] == "fini" and t["deja"] == 3 and len(os.listdir(nav + "/Rushes/J01/A001/DCIM")) == 4, "seul le nouveau plan est copié, dans le même dossier")
ecrire(carte + "/DCIM/A001C000.mov", 1000, 1766090000); B.demarrer(sup("CARTE", "A001")); t = attendre(B)
dit(t["dossier"].endswith("A001_2") and os.path.getsize(nav + "/Rushes/J01/A001/DCIM/A001C000.mov") == 200000, "carte reformatée, mêmes noms : l'ancienne copie n'est pas écrasée")
a = B.analyser(sup("CARTE", "A001")); dit(a["fichiers"] == 4 and a["nouveaux"] == 0, "la fenêtre annonce ce qui est déjà copié")

# --- disque absent, qui change de nom, deuxième copie
del MONTES["NAV"]; os.rename(nav, H + "/debranche"); ecrire(carte + "/DCIM/A001C004.mov"); n = len(B.transferts)
ok, pourquoi = B.demarrer(sup("CARTE", "A001"))
dit(not ok and "NAVETTE" in pourquoi and len(B.transferts) == n and not os.path.exists(nav), "disque choisi débranché : refus clair, rien n'est écrit sur ce PC")
B.ouvertes.clear(); B.examiner(sup("CARTE", "A001")); tourner(lambda: B.ouvertes); dit(B.ouvertes == ["A001"], "et la fenêtre s'ouvre pour choisir un autre disque")
os.rename(H + "/debranche", M + "NAVETTE1"); MONTES["NAV"] = M + "NAVETTE1"
dit(B.cible()["chemin"] == M + "NAVETTE1/Rushes" and B.cible()["present"], "le disque est reconnu même monté sous un autre nom")
d2 = monter("DEUX", "SSD2"); B.poser_destination(d2 + "/Rushes", 2, "SSD2"); B.demarrer(sup("CARTE", "A001")); t = attendre(B)
dit(t["etat"] == "fini" and "2 copies" in t["texte"] and os.path.exists(d2 + "/Rushes/J01/A001/DCIM/A001C001.mov"), "deuxième copie ajoutée après coup : elle reçoit toute la carte")
j = json.load(open(t["lien"]))["data"]; dit(len(j["destinations"]) == 2 and all(x["statut"] == "OK" for x in j["destinations"]) and j["ok"] == len(j["fichiers"]), "rapport BACKUPO : deux destinations vérifiées")
B.poser_destination("", 2); dit(B.cible(2) is None, "deuxième copie retirée")

# --- fichiers illisibles, place, retrait, annulation, réponse retenue
c2 = monter("C2", "B001"); ecrire(c2 + "/ok.mov"); os.symlink("/nulle/part", c2 + "/abime.mov"); B.demarrer(sup("C2", "B001")); t = attendre(B)
dit(t["etat"] == "erreur" and "illisible" in t["texte"] and "N'effacez pas" in t["texte"] and "ILLISIBLE" in open(t["rapport"]).read(), "fichier illisible : signalé, jamais « copie vérifiée »")
c3 = monter("C3", "C001"); ecrire(c3 + "/gros.mov"); vrai = shutil.disk_usage; shutil.disk_usage = lambda p: vrai(p)._replace(free=1000)
B.demarrer(sup("C3", "C001")); t = attendre(B); shutil.disk_usage = vrai
dit(t["etat"] == "erreur" and "place insuffisante" in t["texte"] and not os.path.exists(M + "NAVETTE1/Rushes/J01/C001"), "place insuffisante : dit avant de commencer")
B._tour.acquire(); B.demarrer(sup("C3", "C001")); t = B.transferts[-1]; dit(t["etat"] == "attente" and not B.demarrer(sup("C3", "C001"))[0], "une copie à la fois, pas deux fois la même carte")
B.annuler(t); B._tour.release(); attendre(B); dit(t["etat"] == "annule", "copie annulée")
B.set_branchement("demander"); B.regle(sup("C3", "C001"), "copier"); B.ouvertes.clear(); n = len(B.transferts); B.examiner(sup("C3", "C001")); tourner(lambda: len(B.transferts) > n); t = attendre(B)
dit(t["etat"] == "fini" and not B.ouvertes, "« Ne plus demander » : ce disque est copié sans question")
B.regle(sup("CARTE", "A001"), "ignorer"); vu.clear(); B.notifieurs[carte] = lambda: vu.append(1); B.examiner(sup("CARTE", "A001")); tourner(lambda: vu); dit(bool(vu), "et un disque refusé n'est plus proposé")

shutil.rmtree(H, True); print("%d OK, %d échec(s)" % tuple(N)); sys.exit(1 if N[1] else 0)
