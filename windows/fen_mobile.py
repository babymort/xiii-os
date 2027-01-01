# Applications mobiles : les QR codes à scanner pour avoir GUSTAVE, la Suite XIII et le tally sur le téléphone.
# Application développée par Matthieu Lamotte.
import os, subprocess, sys, tempfile
import gi; gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
from xiii import systeme as S
from xiii.appli import preparer, page
from xiii.ui import *

APPLIS = [("GUSTAVE", "Android", "Parler à GUSTAVE et commander votre PC depuis le téléphone. Android demande d'autoriser l'installation depuis le navigateur : c'est normal, l'appli n'est pas sur le Play Store.", "https://github.com/babymort/suite-xiii/raw/beta/gustave/telephone/GUSTAVE.apk"),
          ("Suite XIII", "iPhone et Android", "Tous les outils de préparation et de tournage. Ouvrez la page, puis « Ajouter à l'écran d'accueil ».", "https://suite-xiii.netlify.app"),
          ("Tally", "iPhone et Android", "Rien à installer : ouvrez Tally sur ce PC, chaque cadreur scanne le QR code de sa caméra.", None)]

def main():
    app = Gtk.Application(application_id="fr.xiii.mobile")
    def activer(a):
        if a.get_active_window(): a.get_active_window().present(); return
        preparer(".qr { background: #fff; border-radius: 12px; padding: 8px; }"); w = Gtk.ApplicationWindow(application=a, title="Applications mobiles", default_width=760, default_height=640); w.add_css_class("parametres")
        sc, v = page("Applications mobiles", "Scannez le code avec l'appareil photo du téléphone", "smartphone"); w.set_child(sc); d = tempfile.mkdtemp(prefix="xiii-qr-")
        for i, (nom, pour, texte, url) in enumerate(APPLIS):
            c = boite(False, 18, "carte"); v.append(c)
            if url:
                f = os.path.join(d, "%d.png" % i); subprocess.run(["qrencode", "-o", f, "-s", "5", "-m", "2", url], capture_output=True)
                if os.path.exists(f): q = boite(False, 0, "qr"); p = Gtk.Picture.new_for_filename(f); p.set_size_request(140, 140); q.append(p); q.set_valign(Gtk.Align.CENTER); c.append(q)
            t = boite(True, 4, hexpand=True, valign=Gtk.Align.CENTER); c.append(t); t.append(label(nom, "gras")); t.append(label(pour, "petit", "attenue")); t.append(label(texte, wrap=True)); b = boite(False, 8, margin_top=6); t.append(b)
            if url: b.append(bouton("Copier l'adresse", "copy", "fantome", rappel=lambda u=url: Gdk.Display.get_default().get_clipboard().set_text(u))); b.append(bouton("Ouvrir ici", "external-link", "fantome", rappel=lambda u=url: S.detacher(["xdg-open", u])))
            else: b.append(bouton("Ouvrir Tally", "radio-tower", "fantome", rappel=lambda: S.detacher(["xiii-tally"])))
        w.present()
    app.connect("activate", activer); sys.exit(app.run([]))
