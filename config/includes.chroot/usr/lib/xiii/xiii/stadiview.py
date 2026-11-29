# OS XIII — StadiView (thebuggeddev/football-stadium) : stade 3D, vue depuis chaque place. Utile en repérage de captation
# (placer caméras et public, montrer au client la vue depuis une tribune). Licence PolyForm Noncommercial : rien n'est
# livré avec l'ISO ; au premier lancement OS XIII le télécharge pour vous après affichage de la licence. Usage commercial
# (prestation payée) : licence à demander à l'auteur. Ouvert dans une fenêtre Firefox (Three.js chargé depuis Internet).
# Application développée par Matthieu Lamotte.
import os, sys, io, shutil, zipfile, subprocess, urllib.request

DOSSIER = os.path.expanduser("~/.local/share/xiii/stadiview")
URL = "https://codeload.github.com/thebuggeddev/football-stadium/zip/refs/heads/main"


def installe(): return os.path.exists(os.path.join(DOSSIER, "index.html"))


def installer():
    with urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "OS-XIII"}), timeout=60) as r: z = zipfile.ZipFile(io.BytesIO(r.read()))
    shutil.rmtree(DOSSIER, ignore_errors=True); racine = z.namelist()[0].split("/")[0]
    for n in z.namelist():
        if n.endswith("/") or not n.startswith(racine + "/"): continue
        d = os.path.join(DOSSIER, n[len(racine) + 1:]); os.makedirs(os.path.dirname(d), exist_ok=True)
        open(d, "wb").write(z.read(n))


def main():
    if not installe():
        q = subprocess.run(["zenity", "--question", "--title=StadiView", "--width=460", "--text=StadiView (stade 3D) est sous licence PolyForm "
                            "Noncommercial : gratuit pour un usage non commercial ; pour une prestation payée, une licence est à demander à l'auteur "
                            "(thebuggeddev@gmail.com).\n\nTélécharger StadiView (≈ 0,5 Mo) ?"]) if shutil.which("zenity") else None
        if q is not None and q.returncode != 0: return
        if q is None: subprocess.Popen(["notify-send", "-a", "StadiView", "Licence PolyForm Noncommercial", "Gratuit hors usage commercial ; prestation payée : licence à demander à l'auteur."])
        try: installer()
        except Exception as e:
            subprocess.Popen(["notify-send", "-a", "StadiView", "Téléchargement impossible", str(e)]); return 1
    u = "file://" + os.path.join(DOSSIER, "index.html")
    subprocess.Popen(["firefox-esr", "--new-window", u] if shutil.which("firefox-esr") else ["xdg-open", u], start_new_session=True)
