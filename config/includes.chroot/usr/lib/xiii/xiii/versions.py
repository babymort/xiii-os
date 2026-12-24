# OS XIII — versions d'un fichier : celles qu'on a gardées à la main et celles des sauvegardes (restic), rouvertes à côté de l'original.
#   xiii-versions FICHIER            la liste      xiii-versions --garder FICHIER…      garder l'état actuel
# Application développée par Matthieu Lamotte.
import os, sys, time, shutil, hashlib, subprocess, tempfile
DOSSIER = os.path.expanduser("~/.local/share/xiii/versions"); MAXI = 20


def _place(f): return os.path.join(DOSSIER, hashlib.sha1(os.path.realpath(f).encode()).hexdigest()[:16])

def _copier(a, b): subprocess.run(["cp", "--reflink=auto", "--preserve=timestamps", "--", a, b], check=True)          # instantané et sans place en plus sur Btrfs

def garder(f):
    d = _place(f); os.makedirs(d, mode=0o700, exist_ok=True); L = sorted(os.listdir(d)); s = os.stat(f)
    if L and os.stat(os.path.join(d, L[-1])).st_mtime_ns == s.st_mtime_ns and os.path.getsize(os.path.join(d, L[-1])) == s.st_size: return None          # rien n'a changé depuis
    n = "%013d %s" % (time.time() * 1000, os.path.basename(f)); _copier(f, os.path.join(d, n))
    for x in (L + [n])[:-MAXI]: os.remove(os.path.join(d, x))
    return os.path.join(d, n)

def lister(f):
    """[(instant, origine, taille, fonction qui rend un chemin lisible)], la plus récente d'abord."""
    d = _place(f); R = []
    for x in os.listdir(d) if os.path.isdir(d) else []: p = os.path.join(d, x); R.append((int(x.split(" ")[0]) / 1000, "Gardée à la main", os.path.getsize(p), lambda p=p: p))
    from . import sauvegarde as SV
    vus = set()
    for dest in SV.conf().get("destinations", []) if os.path.exists(os.path.expanduser("~/.config/xiii/sauvegarde.json")) else []:
        if not SV.disponible(dest): continue
        for snap, chemin, date in SV.chercher(dest, os.path.basename(f)):
            if chemin != os.path.realpath(f) or date in vus: continue
            vus.add(date)
            def sortir(dest=dest, snap=snap, chemin=chemin): t = tempfile.mkdtemp(prefix="xiii-version-"); SV.restaurer(dest, snap, chemin, t); return t + chemin
            try: t = time.mktime(time.strptime(date, "%Y-%m-%d %H:%M"))
            except ValueError: continue
            R.append((t, "Sauvegarde « %s »" % dest["nom"], None, sortir))
    return sorted(R, key=lambda x: -x[0])

def ressortir(f, v):
    """Pose la version à côté de l'original, sans jamais l'écraser."""
    a, e = os.path.splitext(f); b = "%s (version du %s)" % (a, time.strftime("%Y-%m-%d %Hh%M", time.localtime(v[0]))); c = b + e; i = 2
    while os.path.exists(c): c = "%s %d%s" % (b, i, e); i += 1
    _copier(v[3](), c); return c

def main():
    a = sys.argv[1:]
    if a[:1] == ["--garder"]:
        n = sum(bool(garder(f)) for f in a[1:] if os.path.isfile(f))
        subprocess.run(["notify-send", "-a", "Fichiers", "-i", "document-save", "Version gardée" if n else "Déjà gardée", "Clic droit › Versions du fichier pour la retrouver."]); return
    if not a or not os.path.isfile(a[0]): print("xiii-versions FICHIER | --garder FICHIER…"); sys.exit(2)
    import gi; gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, Gio
    from .appli import preparer
    from .ui import boite, label, bouton, vider, etat_vide, defilant
    from . import systeme as S
    f = os.path.abspath(a[0]); app = Gtk.Application(application_id="fr.xiii.versions", flags=Gio.ApplicationFlags.NON_UNIQUE)
    def activer(app):
        preparer(); w = Gtk.ApplicationWindow(application=app, title="Versions · " + os.path.basename(f), default_width=620, default_height=520); w.add_css_class("parametres")
        v = boite(True, 12, margin_start=24, margin_end=24, margin_top=18, margin_bottom=18); w.set_child(v); v.append(label(os.path.basename(f), "page-titre", ellipsize=True)); etat = label("Recherche dans vos sauvegardes…", "attenue", wrap=True, xalign=0); v.append(etat)
        l = boite(True, 6); v.append(defilant(l)); v.get_last_child().set_vexpand(True)
        def remplir(L):
            vider(l)
            if isinstance(L, Exception): etat.set_text("Lecture impossible : %s" % L); return
            etat.set_text("Une version ressort à côté de l'original, qui n'est pas remplacé.")
            for x in L:
                r = boite(False, 10, "carte"); c = boite(True, 0, hexpand=True); c.append(label(time.strftime("%d/%m/%Y à %H:%M", time.localtime(x[0])), "gras")); c.append(label(x[1], "petit", "attenue")); r.append(c)
                b = bouton("Ressortir", "history", "fantome"); b.connect("clicked", lambda b, x=x: (b.set_sensitive(False), S.en_fond(lambda: ressortir(f, x), lambda p: (b.set_sensitive(True), etat.set_text("Échec : %s" % p if isinstance(p, Exception) else "Posée à côté : " + os.path.basename(p)))))); r.append(b); l.append(r)
            if not L: l.append(etat_vide("history", "Aucune version", "Gardez l'état actuel, ou réglez Sauvegarde XIII : chaque sauvegarde donne une version de plus."))
        relire = lambda: S.en_fond(lambda: lister(f), remplir)
        def g():
            try: n = garder(f)
            except (OSError, subprocess.CalledProcessError) as e: etat.set_text("Impossible : %s" % e); return
            relire(); n or etat.set_text("Rien n'a changé depuis la dernière version gardée.")
        v.append(bouton("Garder l'état actuel", "plus", "pilule", rappel=g)); relire(); w.present()
    app.connect("activate", activer); sys.exit(app.run([]))
