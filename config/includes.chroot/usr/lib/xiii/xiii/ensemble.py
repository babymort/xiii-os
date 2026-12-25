# OS XIII — ensembles : les outils voisins réunis dans UNE fenêtre à onglets (Santé du PC, Écrans, Envoyer, Notes, Logiciels, Windows).
# Les outils ne sont pas modifiés : chaque onglet fait tourner le sien (hote.embarquer), construit à sa première ouverture.
# Les anciens raccourcis restent (clic droit, « Ouvrir avec », commandes), mais sortent du menu ; leur nom reste trouvable (trouver.py).
#   xiii-ensemble CLÉ [--onglet xiii-pilotes]
# Application développée par Matthieu Lamotte.
import os, sys

# clé : (nom, icône, phrase, [(raccourci, onglet)])
ENSEMBLES = {
    "sante": ("Santé du PC", "xiii-sante", "État, matériel, pilotes, réparation, diagnostic et webcam",
              [("xiii-sante", "État"), ("xiii-bilan", "Matériel"), ("xiii-pilotes", "Pilotes"), ("xiii-reparer", "Réparer"), ("xiii-diagnostic", "Diagnostic"), ("xiii-webcam", "Webcam")]),
    "ecrans": ("Partager un écran", "xiii-diffuser", "Diffuser, recevoir, tablette en second écran, écran du téléphone",
               [("xiii-diffuser", "Diffuser"), ("xiii-recevoir", "Recevoir"), ("xiii-tablette", "Tablette"), ("xiii-miroir", "Téléphone")]),
    "envoyer": ("Envoyer", "xiii-envoi", "Aux appareils proches, par lien ou code, presse-papiers du téléphone",
                [("xiii-envoi", "À proximité"), ("xiii-transferts", "Par lien ou code"), ("xiii-presse-telephone", "Presse-papiers")]),
    "notes": ("Notes", "xiii-notes", "Notes du projet et mémos rapides", [("xiii-notes", "Notes"), ("xiii-memos", "Mémos")]),
    "logiciels": ("Logiciels", "system-software-install", "Installer et mettre à jour : catalogue, GitHub, fichier .deb",
                  [("xiii-logiciels", "Catalogue"), ("xiii-store-github", "GitHub"), ("xiii-paquets", "Fichier .deb")]),
    "windows": ("Windows", "xiii-windows", "Applis Windows, ou un Windows complet", [("xiii-windows", "Applis"), ("xiii-vm", "Windows complet")]),
}
# outils sans fenêtre : l'onglet explique et propose le bouton
ACTIONS = {"xiii-diagnostic": ("file-text", "Rapport de diagnostic", "Rassemble dans un fichier, sur le Bureau, ce qu'il faut pour comprendre une panne : matériel, pilotes, réseau, erreurs récentes. Rien n'est envoyé.", "Créer le rapport"),
           "xiii-webcam": ("webcam", "Tester la webcam", "Affiche l'image de la webcam dans une fenêtre. Fermez-la pour arrêter.", "Voir l'image")}
PRES = "xiii-ensemble-"

def ensemble_de(desktop_id):
    """« xiii-pilotes.desktop » → « sante », ou None."""
    i = (desktop_id or "").removesuffix(".desktop")
    return next((k for k, e in ENSEMBLES.items() if any(i == x for x, _o in e[3])), None)

def remplacer(L):
    """Une liste d'épingles où chaque outil réuni devient son ensemble, sans double."""
    return list(dict.fromkeys(PRES + e + ".desktop" if (e := ensemble_de(x)) else x for x in L))

def main():
    from .appli import preparer
    from .ui import Gtk, GLib, boite, bouton, etat_vide, label
    a = sys.argv[1:]; cle = next((x for x in a if x in ENSEMBLES), "sante"); nom, _ic, _phrase, L = ENSEMBLES[cle]
    voulu = (a[a.index("--onglet") + 1] if "--onglet" in a[:-1] else os.environ.pop("XIII_ONGLET", "")).removesuffix(".desktop")
    if not any(voulu == i for i, _o in L): voulu = L[0][0]
    app = Gtk.Application(application_id="fr.xiii.ensemble." + cle)
    def activer(_a):
        if app.get_active_window(): app.get_active_window().present(); return
        preparer(); w = Gtk.ApplicationWindow(application=app, title=nom, default_width=1120, default_height=760)
        v = boite(True, 0); barre = boite(False, 6, "barre-ensemble", margin_top=10, margin_bottom=10, margin_start=16, margin_end=16); barre.set_halign(Gtk.Align.CENTER)
        pile = Gtk.Stack(vexpand=True, hexpand=True); v.append(barre); v.append(Gtk.Separator()); v.append(pile); w.set_child(v); B = {}
        def montrer(i):
            for k, b in B.items(): (b.add_css_class if k == i else b.remove_css_class)("pilule"); (b.remove_css_class if k == i else b.add_css_class)("fantome")
            if not pile.get_child_by_name(i): pile.add_named(contenu(i), i)
            pile.set_visible_child_name(i)
        def contenu(i):
            if i in ACTIONS:
                ic, titre, texte, bt = ACTIONS[i]; from . import systeme as S
                x = etat_vide(ic, titre, texte, bouton(bt, None, "pilule", rappel=lambda: S.detacher(["gtk-launch", i]))); x.set_vexpand(True); x.set_valign(Gtk.Align.CENTER); return x
            from .espaces import module_de
            from . import hote
            mod, args = module_de(i)
            x = hote.embarquer(mod, args)[0] if mod else None
            return x or etat_vide("triangle-alert", "Cet outil n'a pas pu s'ouvrir ici", None, bouton("L'ouvrir à part", None, "pilule", rappel=lambda: __import__("subprocess").Popen(["gtk-launch", i])))
        for i, o in L:
            B[i] = bouton(o, None, "fantome", rappel=lambda i=i: montrer(i)); barre.append(B[i])
        GLib.idle_add(lambda: (montrer(voulu), False)[1]); w.present()           # après la construction : un ensemble peut lui-même être dans un espace
    app.connect("activate", activer); app.run(sys.argv[:1]); return app

def desktops(dest="/usr/share/applications"):
    """(construction) un raccourci par ensemble ; les noms des outils réunis servent à la recherche."""
    for cle, (nom, ic, phrase, L) in ENSEMBLES.items():
        mots = []
        for i, o in L:
            t = open(os.path.join(dest, i + ".desktop")).read().split("\n")
            v = lambda k: next((x[len(k) + 1:] for x in t if x.startswith(k + "=")), "")
            mots += [v("Name")] + [x for x in v("Keywords").split(";") if x]
        open(os.path.join(dest, PRES + cle + ".desktop"), "w").write("[Desktop Entry]\nType=Application\nName=%s\nComment=%s\nExec=xiii-ensemble %s\nIcon=%s\nCategories=XIII;Utility;\nKeywords=%s;\nTerminal=false\n"
                                                                    % (nom, phrase, cle, ic, ";".join(dict.fromkeys(mots))))

if __name__ == "__main__" and "--desktops" in sys.argv: desktops(sys.argv[-1] if os.path.isdir(sys.argv[-1]) else "/usr/share/applications")
