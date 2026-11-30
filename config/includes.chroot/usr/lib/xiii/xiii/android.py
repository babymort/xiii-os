# OS XIII — Applications Android : un double-clic sur un .apk l'installe puis l'ouvre dans sa propre fenêtre, comme les .exe.
# Les applis tournent dans Waydroid (Android complet isolé, accéléré par la carte graphique), installé une seule fois au premier
# .apk (≈ 1 Go à télécharger, avec ou sans Google Play). Chaque appli Android reçoit son raccourci dans le menu Démarrer.
#   xiii-android [fichier.apk]     installer / ouvrir ; sans fichier : la liste des applis Android
# Gestion : Paramètres › Applications › Applis Android.
# Application développée par Matthieu Lamotte.
import os, sys, re, time, shutil, subprocess, threading
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Gio
from . import config, theme, systeme as S
from .ui import *

INSTALLEUR = "/usr/local/sbin/xiii-android-installer"
APK = (".apk",)


def installe(): return bool(shutil.which("waydroid"))
def initialise(): return os.path.exists("/var/lib/waydroid/images/system.img") or os.path.exists("/var/lib/waydroid/waydroid.cfg")


def binder_ok():
    """Le noyau sait-il faire tourner Android (pilote binder) ?"""
    if os.path.exists("/dev/binder") or os.path.isdir("/dev/binderfs"): return True
    try: return "binder" in open("/proc/filesystems").read() or subprocess.run(["modinfo", "binder_linux"], capture_output=True).returncode == 0
    except Exception: return False


def etat():
    """{"container": bool, "session": bool} d'après « waydroid status »."""
    if not installe(): return {"container": False, "session": False}
    o = subprocess.run(["waydroid", "status"], capture_output=True, text=True, timeout=10).stdout
    return {"session": bool(re.search(r"Session:\s*RUNNING", o)), "container": bool(re.search(r"Container:\s*(RUNNING|FROZEN)", o))}


def applis():
    """[(nom, paquet)] des applis Android installées."""
    try: o = subprocess.run(["waydroid", "app", "list"], capture_output=True, text=True, timeout=20).stdout
    except Exception: return []
    L, nom = [], None
    for l in o.splitlines():
        m = re.match(r"\s*Name:\s*(.+)", l)
        if m: nom = m.group(1).strip(); continue
        m = re.match(r"\s*packageName:\s*(\S+)", l)
        if m: L.append((nom or m.group(1), m.group(1))); nom = None
    return L


def demarrer_session(attendre=90, avis=lambda t: None):
    if etat()["session"]: return True
    avis("Démarrage d'Android…")
    subprocess.Popen(["waydroid", "session", "start"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    t = time.time()
    while time.time() - t < attendre:
        time.sleep(2)
        if etat()["session"]:
            time.sleep(3)
            c = config.charger()
            if not c.get("android_fenetres"):           # chaque appli Android dans sa propre fenêtre (pas tout Android plein écran)
                subprocess.run(["waydroid", "prop", "set", "persist.waydroid.multi_windows", "true"], capture_output=True, timeout=20)
                config.modifier(_histo=False, android_fenetres=True)
            return True
    return False


def installer_apk(apk, avis=lambda t: None):
    """Installe l'apk ; renvoie le nom du paquet ajouté (ou None s'il était déjà là)."""
    if not demarrer_session(avis=avis): raise RuntimeError("Android ne démarre pas (voir Paramètres › Applis Android)")
    avant = {p for _, p in applis()}
    avis("Installation de %s…" % os.path.basename(apk))
    r = subprocess.run(["waydroid", "app", "install", apk], capture_output=True, text=True, timeout=300)
    if r.returncode: raise RuntimeError(((r.stderr or r.stdout).strip().splitlines() or ["installation refusée"])[-1])
    t = time.time()
    while time.time() - t < 60:
        nouveaux = [p for _, p in applis() if p not in avant]
        if nouveaux: return nouveaux[0]
        time.sleep(2)
    return None


def lancer(paquet): subprocess.Popen(["waydroid", "app", "launch", paquet], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


class AppAndroid(Gtk.Application):
    def __init__(self, fichier):
        super().__init__(application_id="fr.xiii.Android", flags=Gio.ApplicationFlags.NON_UNIQUE); self.fichier = fichier

    def do_activate(self):
        from .appli import preparer
        preparer(".journal { font-family: 'IBM Plex Mono', monospace; font-size: 13px; }")
        self.w = Gtk.ApplicationWindow(application=self, title="Applications Android", default_width=680, default_height=520)
        self.v = boite(True, 12, margin_top=24, margin_bottom=20, margin_start=30, margin_end=30); self.w.set_child(defilant(self.v))
        h = boite(False, 12); h.append(ico("smartphone", 34, "c")); h.append(label("Applications Android", "page-titre")); self.v.append(h)
        self.corps = boite(True, 12); self.v.append(self.corps)
        if not installe() or not initialise(): self.page_module()
        elif self.fichier: self.page_installer(self.fichier)
        else: self.page_liste()
        self.w.present()

    def vider(self): vider(self.corps)

    # ---- 1er .apk : installer le module Android
    def page_module(self):
        self.vider(); c = self.corps
        c.append(label("Pour ouvrir les applis Android (.apk), OS XIII installe d'abord un Android complet et isolé, une seule fois "
                       "(environ 1 Go à télécharger, quelques minutes). Un mot de passe administrateur est demandé.", "attenue", wrap=True))
        if not binder_ok():
            c.append(label("⚠ Le noyau de ce PC ne semble pas avoir le pilote Android (binder). L'installation peut échouer : "
                           "faites d'abord une mise à jour d'OS XIII.", wrap=True))
        gp = Gtk.CheckButton(label="Avec Google Play (Play Store, services Google) — sinon Android libre, sans compte Google"); c.append(gp)
        if self.fichier: c.append(label("Ensuite : %s sera installé et ouvert." % os.path.basename(self.fichier), "attenue", "petit"))
        pb = Gtk.ProgressBar(show_text=False); pb.set_visible(False); c.append(pb)
        etat_l = label("", wrap=True); c.append(etat_l)
        jr = Gtk.TextView(editable=False, monospace=True, vexpand=True); jr.add_css_class("journal"); sc = Gtk.ScrolledWindow(min_content_height=140); sc.set_child(jr); sc.set_visible(False); c.append(sc)
        b = bouton("Installer la prise en charge Android", "download", "pilule"); c.append(b)
        def go(_b):
            b.set_sensitive(False); gp.set_sensitive(False); pb.set_visible(True); sc.set_visible(True); etat_l.set_text("Installation en cours…")
            src = GLib.timeout_add(150, lambda: (pb.pulse(), True)[1])
            def tache():
                p = subprocess.Popen(["pkexec", INSTALLEUR] + (["gapps"] if gp.get_active() else []), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                for l in p.stdout:
                    GLib.idle_add(lambda l=l: (jr.get_buffer().insert(jr.get_buffer().get_end_iter(), l), False)[1])
                return p.wait()
            def fini(code):
                GLib.source_remove(src); pb.set_visible(False)
                if code == 0 and installe():
                    if self.fichier: self.page_installer(self.fichier)
                    else: self.page_liste()
                else:
                    etat_l.set_text("Installation annulée." if code in (126, 127) else "Installation impossible : voir le journal ci-dessous (connexion Internet ? pilote binder ?)")
                    b.set_sensitive(True); gp.set_sensitive(True)
            S.en_fond(tache, fini)
        b.connect("clicked", go)

    # ---- installer un .apk puis l'ouvrir
    def page_installer(self, apk):
        self.vider(); c = self.corps
        c.append(label(os.path.basename(apk), "groupe-titre"))
        pb = Gtk.ProgressBar(); c.append(pb); l = label("Préparation…", "attenue", wrap=True); c.append(l)
        src = GLib.timeout_add(150, lambda: (pb.pulse(), True)[1])
        r = boite(False, 8, halign=Gtk.Align.END); c.append(r)
        def tache(): return installer_apk(apk, lambda t: GLib.idle_add(l.set_text, t))
        def fini(p):
            GLib.source_remove(src); pb.set_fraction(1)
            if isinstance(p, Exception):
                l.set_text("Installation impossible : %s" % p); r.append(bouton("Fermer", None, "fantome", rappel=self.w.close)); return
            if p:
                l.set_text("Installée ✓ — ouverture… (elle est aussi dans le menu Démarrer)"); lancer(p)
                GLib.timeout_add(2500, lambda: (self.w.close(), False)[1])
            else:
                l.set_text("Installée (mise à jour d'une appli déjà présente). Retrouvez-la dans le menu Démarrer.")
                r.append(bouton("Voir mes applis Android", None, "pilule", rappel=self.page_liste))
        S.en_fond(tache, fini)

    # ---- sans fichier : la liste
    def page_liste(self):
        self.vider(); c = self.corps
        c.append(label("Double-cliquez sur un fichier .apk pour l'installer, ou choisissez-le ici.", "attenue", wrap=True))
        r = boite(False, 8); r.append(bouton("Choisir un .apk…", "folder-open", "pilule", rappel=self.choisir))
        r.append(bouton("Android en plein écran", "maximize", "fantome", rappel=lambda: S.detacher(["waydroid", "show-full-ui"]))); c.append(r)
        c.append(label("Installées", "groupe-titre")); zone = boite(True, 6); c.append(zone); zone.append(Gtk.Spinner(spinning=True))
        def rendu(L):
            vider(zone)
            if isinstance(L, Exception) or not L: zone.append(label("Aucune appli Android pour l'instant (ou Android est arrêté).", "attenue")); return
            for nom, p in L:
                x = boite(False, 10, "reglage"); t = boite(True, 0, hexpand=True); t.append(label(nom, "reglage-titre")); t.append(label(p, "reglage-sous")); x.append(t)
                x.append(bouton("Ouvrir", None, "fantome", rappel=lambda p=p: lancer(p)))
                x.append(bouton(None, "trash-2", "plat", tip="Désinstaller", rappel=lambda p=p: S.en_fond(lambda: subprocess.run(["waydroid", "app", "remove", p], timeout=120), lambda _r: self.page_liste())))
                zone.append(x)
        S.en_fond(lambda: (demarrer_session(), applis())[1], rendu)

    def choisir(self):
        d = Gtk.FileDialog(title="Choisir une appli Android")
        ff = Gtk.FileFilter(); ff.set_name("Applis Android (.apk)"); ff.add_suffix("apk"); ff.add_suffix("APK")
        st = Gio.ListStore.new(Gtk.FileFilter); st.append(ff); d.set_filters(st)
        def fini(dlg, res):
            try: f = dlg.open_finish(res)
            except Exception: return
            self.fichier = f.get_path(); self.page_installer(self.fichier)
        d.open(self.w, None, fini)


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("-")]
    f = a[0] if a else None
    if f and f.startswith("file://"): f = Gio.File.new_for_uri(f).get_path()
    sys.exit(AppAndroid(f).run(sys.argv[:1]))
