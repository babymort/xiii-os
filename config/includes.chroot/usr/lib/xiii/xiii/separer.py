# OS XIII — Séparer XIII : isole la voix du reste (musique, ambiance) d'un son ou d'une vidéo, hors ligne.
# Moteur : Demucs (adefossez/demucs, licence MIT) avec PyTorch pour processeur, installé au premier usage dans ~/.local/share/xiii/demucs.
# Les originaux ne bougent pas : « interview (voix).wav » et « interview (sans voix).wav » sont posés à côté.
#   xiii-separer [--cli] [--4] FICHIERS…      --4 : voix, batterie, basse et reste
# Application développée par Matthieu Lamotte.
import os, re, sys, shutil, subprocess, tempfile, urllib.request

DOSSIER = os.path.expanduser("~/.local/share/xiii/demucs")
PY = os.path.join(DOSSIER, "bin", "python")
MARQUE = os.path.join(DOSSIER, "pret")
NOMS = {"vocals": "voix", "no_vocals": "sans voix", "drums": "batterie", "bass": "basse", "other": "reste"}


def pret(): return os.path.exists(MARQUE)


def installer(progres=lambda t: None):
    """PyTorch vient de son dépôt « processeur » : la version ordinaire ajoute plusieurs Go pour les cartes NVIDIA."""
    if shutil.disk_usage(os.path.expanduser("~")).free < 4e9: raise RuntimeError("il faut 4 Go libres pour le moteur")
    shutil.rmtree(DOSSIER, ignore_errors=True)
    if subprocess.run([sys.executable, "-c", "import ensurepip"], capture_output=True).returncode:
        progres("Préparation (mot de passe administrateur)…")
        subprocess.run(["pkexec", "sh", "-c", "apt-get update -qq; DEBIAN_FRONTEND=noninteractive apt-get install -y python3-venv"], capture_output=True)
    for texte, c in (("Préparation du moteur…", [sys.executable, "-m", "venv", DOSSIER]),
                     ("Téléchargement de PyTorch (environ 200 Mo)…", [PY, "-m", "pip", "install", "-q", "torch", "--index-url", "https://download.pytorch.org/whl/cpu"]),
                     ("Téléchargement de Demucs…", [PY, "-m", "pip", "install", "-q", "demucs>=4.1", "numpy"])):
        progres(texte); r = subprocess.run(c, capture_output=True, text=True)
        if r.returncode: raise RuntimeError(((r.stderr or r.stdout).strip().splitlines() or ["installation impossible"])[-1][:200])
    open(MARQUE, "w").close()


def destination(f, piste):
    base = "%s (%s)" % (os.path.splitext(f)[0], NOMS[piste]); d = base + ".wav"; n = 2
    while os.path.exists(d): d = "%s %d.wav" % (base, n); n += 1
    return d


def separer(f, quatre=False, avance=lambda x: None):
    """Renvoie les fichiers créés à côté de f."""
    t = tempfile.mkdtemp(prefix="xiii-separer-", dir=os.path.dirname(os.path.abspath(f)) if os.access(os.path.dirname(os.path.abspath(f)), os.W_OK) else None)
    try:
        son = os.path.join(t, "son.wav")        # ffmpeg lit tout (vidéo, MXF…) ; Demucs travaille en 44,1 kHz
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-map", "0:a:0", "-ac", "2", "-ar", "44100", son], capture_output=True, text=True)
        if r.returncode: raise RuntimeError("pas de piste son lisible dans « %s »" % os.path.basename(f))
        p = subprocess.Popen([PY, "-m", "demucs", "-d", "cpu", "-o", t] + ([] if quatre else ["--two-stems=vocals"]) + [son], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        fin = []
        for l in p.stderr:                       # retours à la ligne universels : chaque pas de la barre arrive comme une ligne
            if l.strip(): fin = (fin + [l.strip()])[-3:]
            if m := re.match(r"\s*(\d+)%\|.*seconds", l): avance(int(m.group(1)) / 100)
        if p.wait(): raise RuntimeError(fin[-1][:200] if fin else "séparation impossible")
        F = []
        for d, _s, L in os.walk(t):
            for n in sorted(L):
                if (k := n[:-4]) in NOMS and n.endswith(".wav"): x = destination(f, k); shutil.move(os.path.join(d, n), x); F.append(x)
        if not F: raise RuntimeError("aucune piste produite")
        return F
    finally: shutil.rmtree(t, ignore_errors=True)


def main():
    a = sys.argv[1:]; quatre = "--4" in a
    F = [urllib.request.url2pathname(x[7:]) if x.startswith("file://") else x for x in a if not x.startswith("--")]
    if "--cli" in a:
        if not pret(): installer(lambda t: print(t, file=sys.stderr))
        for f in F: print(*separer(f, quatre), sep="\n")
        return
    import gi; gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, GLib, Gio
    from .ui import boite, label, bouton, ico
    from .appli import preparer
    from . import systeme as S

    class App(Gtk.Application):
        def __init__(s): super().__init__(application_id="fr.xiii.separer", flags=Gio.ApplicationFlags.NON_UNIQUE)
        def do_activate(s):
            preparer(); s.F = F
            w = Gtk.ApplicationWindow(application=s, title="Séparer voix et musique", default_width=560); s.w = w
            v = boite(True, 12, margin_top=20, margin_bottom=16, margin_start=24, margin_end=24); w.set_child(v)
            h = boite(False, 12); h.append(ico("mic-vocal", 28, "c")); h.append(label("Séparer la voix du reste", "page-titre", hexpand=True)); v.append(h)
            r = boite(False, 8); s.quoi = label("", "attenue", wrap=True, hexpand=True); r.append(s.quoi); r.append(bouton("Choisir…", "folder-open", "fantome", rappel=s.choisir)); v.append(r)
            s.mode = Gtk.DropDown.new_from_strings(["Voix et reste", "Voix, batterie, basse et reste"]); s.mode.set_selected(int(quatre))
            r = boite(False, 8); r.append(label("Pistes", hexpand=True)); r.append(s.mode); v.append(r)
            v.append(label("Sans carte graphique, comptez à peu près la durée du son, davantage sur un ordinateur ancien." + ("" if pret() else " Au premier usage, le moteur est téléchargé (environ 300 Mo, 1 Go une fois installé)."), "petit", "attenue", wrap=True))
            s.pb = Gtk.ProgressBar(); v.append(s.pb); s.etat = label("", "attenue", wrap=True); v.append(s.etat)
            r = boite(False, 8, halign=Gtk.Align.END); v.append(r)
            r.append(bouton("Fermer", None, "fantome", rappel=w.close)); s.go = bouton("Séparer", "mic-vocal", "pilule", rappel=s.lancer); r.append(s.go)
            s.montrer(); w.present()

        def montrer(s):
            s.quoi.set_text(", ".join(os.path.basename(f) for f in s.F[:4]) + ("…" if len(s.F) > 4 else "") if s.F else "Aucun fichier choisi"); s.go.set_sensitive(bool(s.F))

        def choisir(s):
            def fini(d, res):
                try: s.F = [x.get_path() for x in d.open_multiple_finish(res)]; s.montrer()
                except GLib.Error: pass
            Gtk.FileDialog(title="Sons ou vidéos à séparer").open_multiple(s.w, None, fini)

        def lancer(s):
            q, L = bool(s.mode.get_selected()), list(s.F); s.go.set_sensitive(False); dire = lambda t: GLib.idle_add(s.etat.set_text, t)
            def tache():
                if not pret(): installer(dire)
                faits = []
                for n, f in enumerate(L):
                    dire("Séparation de %s…" % os.path.basename(f))
                    faits += separer(f, q, lambda x, n=n: GLib.idle_add(s.pb.set_fraction, (n + x) / len(L)))
                return faits
            def fini(r):
                s.go.set_sensitive(True)
                if isinstance(r, Exception): s.etat.set_text("Échec : %s." % r); return
                s.pb.set_fraction(1); s.etat.set_text("Terminé, à côté des originaux : " + ", ".join(os.path.basename(x) for x in r))
                S.detacher(["notify-send", "-a", "Séparer voix et musique", "-i", "xiii-separer", "Voix séparée", os.path.basename(r[0])])
            S.en_fond(tache, fini)
    sys.exit(App().run(sys.argv[:1]))
