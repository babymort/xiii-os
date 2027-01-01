# Mélangeur virtuel : un faux ATEM, vMix ou OBS sur le réseau, pour préparer Companion, un Stream Deck ou le tally sans la régie. Le moteur est melangeur.py d'OS XIII.
# Application développée par Matthieu Lamotte.
import subprocess, sys
import gi; gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from xiii import melangeur as M, systeme as S
from xiii.appli import preparer, page
from xiii.ui import *

def adresses():
    L = []
    for l in subprocess.run(["ip", "-4", "-o", "addr"], capture_output=True, text=True).stdout.splitlines():
        a = l.split()[3].split("/")[0]
        if not a.startswith("127."): L.append(a)
    return L

def main():
    app = Gtk.Application(application_id="fr.xiii.melangeur")
    def activer(a):
        if a.get_active_window(): a.get_active_window().present(); return
        preparer(""".bus button { min-width: 44px; min-height: 40px; border-radius: 10px; font-weight: 700; } .bus button.air { background: #d50000; color: #fff; } .bus button.air label, .bus button.prevu label { color: #fff; }
                    .bus button.prevu { background: #00823a; color: #fff; }"""); w = Gtk.ApplicationWindow(application=a, title="Mélangeur", default_width=900, default_height=720); w.add_css_class("parametres")
        sc, v = page("Mélangeur", "Un faux mélangeur sur le réseau : Companion, Stream Deck, tablettes et tally le voient comme un vrai", "layout-grid"); w.set_child(sc)
        c = boite(True, 10, "carte"); v.append(c); r = boite(False, 10); c.append(r); T = list(M.TYPES); A = [""] + adresses()
        ty = Gtk.DropDown.new_from_strings([M.TYPES[k][0] for k in T]); ou = Gtk.DropDown.new_from_strings(["Toutes les adresses de ce PC"] + A[1:]); nom = Gtk.Entry(placeholder_text="Nom (ex. Régie)", hexpand=True); n = Gtk.SpinButton.new_with_range(2, 20, 1)
        n.set_value(M.TYPES[T[0]][2]); ty.connect("notify::selected", lambda d, *_: n.set_value(M.TYPES[T[d.get_selected()]][2]))
        for x, t in ((ty, "Modèle"), (ou, "Adresse"), (nom, "Nom"), (n, "Nombre d'entrées")): x.update_property([Gtk.AccessibleProperty.LABEL], [t]); x.set_valign(Gtk.Align.CENTER)
        r.append(ty); r.append(nom); r.append(label("Entrées", "attenue")); r.append(n); r2 = boite(False, 10); c.append(r2); r2.append(ou); erreur = label("", "petit", wrap=True, hexpand=True); r2.append(erreur)
        def demarrer():
            k = T[ty.get_selected()]; num = M.libre()
            if not num: erreur.set_text("Huit mélangeurs tournent déjà."); return
            S.detacher(["xiii-melangeur", "--type", k, "--ip", A[ou.get_selected()], "--entrees", str(int(n.get_value())), "--nom", nom.get_text().strip() or M.TYPES[k][0], "--id", str(num)])
            def voir():
                e = M.lire_etat(num); erreur.set_text((e or {}).get("erreur") or ("" if e else "Le mélangeur n'a pas démarré.")); return False
            GLib.timeout_add(2500, voir)
        r2.append(bouton("Démarrer", "play", "pilule", rappel=demarrer)); zone = boite(True, 10); v.append(zone); vu = {"e": None}
        def dessiner():
            L = M.en_marche(); cle = repr({k: (e["programme"], e["preview"], e["noir"], e["clients"], e["journal"][:1]) for k, e in L.items()})
            if cle == vu["e"]: return True
            vu["e"] = cle; vider(zone)
            if not L: zone.append(label("Aucun mélangeur en marche.", "attenue"))
            for k, e in sorted(L.items()):
                b = boite(True, 10, "carte"); zone.append(b); h = boite(False, 10); b.append(h); t = boite(True, 0, hexpand=True); h.append(t); t.append(label(e["nom"] or e["nom_type"], "gras"))
                t.append(label("%s · %s, port %s · %s" % (e["nom_type"], "toutes les adresses" if e["ip"] == "toutes" else e["ip"], e["port"], "%d appareil(s) relié(s)" % len(e["clients"]) if e["clients"] else "aucun appareil relié"), "petit", "attenue", wrap=True))
                h.append(bouton("Arrêter", "power", "fantome", rappel=lambda k=k: (M.commande("stop", k), GLib.timeout_add(400, dessiner))))
                for titre, cmd, actif, cls in (("Antenne", "pgm", e["programme"], "air"), ("Preview", "pvw", e["preview"], "prevu")):
                    l = boite(False, 6, "bus"); b.append(l); l.append(label(titre, "petit", "attenue", largeur=9))
                    for i in range(1, e["entrees"] + 1):
                        x = bouton(str(i), None, "fantome", tip=e["noms"].get(str(i)) or "Caméra %d" % i, rappel=lambda i=i, k=k, cmd=cmd: (M.commande("%s %d" % (cmd, i), k), GLib.timeout_add(120, dessiner)))
                        if i == actif: x.add_css_class(cls)
                        l.append(x)
                l = boite(False, 8); b.append(l)
                for titre, cmd in (("CUT", "cut"), ("AUTO", "auto"), ("Noir", "noir")): l.append(bouton(titre, None, "fantome", rappel=lambda cmd=cmd, k=k: (M.commande(cmd, k), GLib.timeout_add(120, dessiner))))
                if e["journal"]: l.append(label("%s  %s : %s" % (e["journal"][0]["t"], e["journal"][0]["qui"], e["journal"][0]["quoi"]), "petit", "attenue", ellipsize=True, hexpand=True))
            return True
        dessiner(); GLib.timeout_add(500, dessiner); w.present()
    app.connect("activate", activer); sys.exit(app.run([]))
