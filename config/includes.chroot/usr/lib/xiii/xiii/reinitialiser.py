# OS XIII — Réinitialiser ce PC (comme Windows « Réinitialiser ce PC » en gardant les fichiers) :
# les réglages d'OS XIII et du bureau reviennent à ceux d'origine, vos documents, photos, projets et logiciels ne bougent pas.
# Rien n'est effacé : les anciens réglages sont rangés dans ~/.local/share/xiii/avant-reinitialisation/DATE
# et peuvent être remis d'un clic (Paramètres › Système › Réinitialiser ce PC).
# Application développée par Matthieu Lamotte.
import os, shutil, datetime, subprocess

SKEL = "/etc/skel"
# dossiers de réglages remis à neuf (jamais les documents, ni les données des logiciels, ni le Coffre)
REGLAGES = [".config/xiii", ".config/labwc", ".config/gtk-3.0", ".config/gtk-4.0", ".config/fuzzel", ".config/foot", ".config/swaylock", ".config/Thunar"]
SAUVE = os.path.expanduser("~/.local/share/xiii/avant-reinitialisation")


def sauvegardes():
    try: return sorted((os.path.join(SAUVE, d) for d in os.listdir(SAUVE)), reverse=True)
    except OSError: return []


def reinitialiser(maison=None, skel=SKEL, garder=("coffre_fichier", "meteo_ville", "meteo_lat", "meteo_lon")):
    """Range les réglages actuels puis remet ceux d'origine. Renvoie le dossier de sauvegarde."""
    h = maison or os.path.expanduser("~")
    dest = os.path.join(h, ".local/share/xiii/avant-reinitialisation", datetime.datetime.now().strftime("%Y-%m-%d %H%M%S"))
    import json
    try: ancien = json.load(open(os.path.join(h, ".config/xiii/reglages.json")))
    except Exception: ancien = {}
    for r in REGLAGES:
        src = os.path.join(h, r)
        if os.path.exists(src):
            os.makedirs(os.path.dirname(os.path.join(dest, r)), exist_ok=True); shutil.move(src, os.path.join(dest, r))
        if os.path.exists(os.path.join(skel, r)): shutil.copytree(os.path.join(skel, r), src, symlinks=True)
    k = {x: ancien[x] for x in garder if x in ancien}         # quelques choix personnels gardés : où est le Coffre, la ville de la météo
    if k:
        os.makedirs(os.path.join(h, ".config/xiii"), exist_ok=True)
        try: n = json.load(open(os.path.join(h, ".config/xiii/reglages.json")))
        except Exception: n = {}
        from . import config
        n.update(k); config.ecrire_json(os.path.join(h, ".config/xiii/reglages.json"), n, ensure_ascii=False, indent=1)
    os.makedirs(dest, exist_ok=True)
    open(os.path.join(dest, "LISEZ-MOI.txt"), "w").write("Réglages d'OS XIII rangés avant la réinitialisation du %s.\nParamètres › Système › Réinitialiser ce PC › Remettre ces réglages.\n" % datetime.datetime.now().strftime("%d/%m/%Y à %H:%M"))
    return dest


def restaurer(dossier, maison=None):
    """Remet des réglages rangés (les réglages actuels sont rangés à leur tour, rien n'est perdu)."""
    h = maison or os.path.expanduser("~")
    actuel = reinitialiser(h, skel="/nonexistent")
    for r in REGLAGES:
        s = os.path.join(dossier, r)
        if os.path.exists(s):
            d = os.path.join(h, r)
            if os.path.exists(d): shutil.rmtree(d)
            shutil.copytree(s, d, symlinks=True)
    return actuel


def relancer_bureau():
    subprocess.Popen(["sh", "-c", "sleep 1; labwc --reconfigure; xiii-relancer-bureau"], start_new_session=True)
