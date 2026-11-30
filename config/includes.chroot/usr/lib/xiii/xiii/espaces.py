# OS XIII — espaces : les outils qui se ressemblent regroupés dans une seule fenêtre (moins d'applis dans le menu).
# Chaque espace = sections de tuiles ; un clic ouvre l'outil (XIII, ou du Pack conseillé : installé au premier clic).
# Les outils regroupés disparaissent du menu (apps.CACHES) mais restent trouvables : la recherche mène à leur espace,
# et ils s'ouvrent toujours par clic droit (Fichiers) ou par leur commande.
#   xiii-espace CLÉ
# Application développée par Matthieu Lamotte.
import os, sys, subprocess

# clé : (nom, icône Lucide, phrase, [(section, [("app", "xiii-envoi", "Envoi")|("pack", "localsend", None), …])])
ESPACES = {
    "echanges": ("Échanges et transferts", "arrow-left-right", "Envoyer, recevoir et synchroniser des fichiers, des écrans et le presse-papiers", [
        ("Fichiers", [("app", "xiii-envoi", "Appareils proches (LocalSend)"), ("app", "xiii-transferts", "Liens et codes (WeTransfer, Gofile, croc)"),
                      ("pack", "syncthing", None), ("pack", "warpinator", None), ("pack", "localsend", None), ("app", "xiii-somme", "Vérifier une copie")]),
        ("Écrans", [("app", "xiii-diffuser", "Diffuser mon écran"), ("app", "xiii-recevoir", "Recevoir un écran"), ("app", "xiii-tablette", "Tablette en second écran"),
                    ("app", "xiii-assistance", "Assistance à distance")]),
        ("Téléphone", [("app", "xiii-phonebox", "PhoneBox"), ("app", "xiii-miroir", "Écran du téléphone"), ("app", "xiii-presse-telephone", "Presse-papiers")]),
        ("Cloud, NAS et autres PC", [("app", "xiii-lecteurs", "Lecteurs réseau et cloud"), ("pack", "rclone", None), ("pack", "rustdesk", None),
                                     ("pack", "sunshine", None), ("pack", "lanmouse", None)]),
        ("Réseau", [("app", "xiii-debit", "Test de débit"), ("app", "xiii-scanip", "Appareils du réseau"), ("app", "xiii-qrwifi", "QR code Wi-Fi")])]),
    "image": ("Photo, dessin et 3D", "image", "Voir, retoucher, dessiner, modéliser en 3D, agrandir, convertir", [
        ("Créer avec l'IA", [("pack", "canvix", "Design XIII")]),
        ("Voir et retoucher", [("app", "xiii-photos", "Photos XIII (retouche : touche E)"), ("pack", "darktable", None), ("pack", "gimp", None), ("pack", "pinta", None),
                               ("pack", "flameshot", None)]),
        ("Dessin et 3D", [("pack", "krita", None), ("pack", "inkscape", None), ("pack", "synfig", None), ("pack", "blender", None), ("pack", "solidcraft", None),
                          ("pack", "freecad", None), ("pack", "godot", None)]),
        ("Agrandir et convertir", [("app", "xiii-agrandir", "Agrandir (IA)"), ("pack", "upscayl", None), ("app", "xiii-convertir", "Convertir")]),
        ("Couleur et logos", [("app", "xiii-pipette", "Pipette"), ("app", "xiii-icones", "Icônes des applis"), ("app", "xiii-fonds", "Fonds d'écran"), ("app", "xiii-polices", "Polices"),
                              ("app", "xiii-demarrage", "Animation de démarrage"), ("pack", "nwgdock", None)]),
        ("Effets visuels", [("pack", "natron", None)])]),
    "video": ("Vidéo et son", "clapperboard", "Lire, enregistrer, monter, stabiliser, mesurer, transcrire", [
        ("Lire et contrôler", [("app", "xiii-lecteur", "Lecteur XIII"), ("app", "xiii-lut", "LUT"), ("app", "xiii-mires", "Mires"), ("app", "xiii-mesure-audio", "Mesure audio"),
                              ("app", "xiii-vignette", "Vignette flottante"), ("app", "xiii-plex", "Plex")]),
        ("Enregistrer", [("app", "xiii-enregistreur", "Écran et webcam"), ("app", "xiii-dictaphone", "Dictaphone"), ("pack", "obs", None), ("pack", "ardour", None)]),
        ("Monter et traiter", [("pack", "shotcut", None), ("pack", "kdenlive", None), ("pack", "losslesscut", None), ("pack", "handbrake", None),
                               ("pack", "gyroflow", None), ("pack", "audacity", None), ("app", "xiii-resolve", "DaVinci Resolve")]),
        ("Texte et voix", [("app", "xiii-soustitres", "Sous-titres en direct"), ("app", "xiii-synthese", "Transcrire et résumer"), ("pack", "buzz", None),
                           ("pack", "subtitleedit", None), ("pack", "voicestudio", None)])]),
    "plateau": ("Plateau et direct", "radio-tower", "Régie, tally, NDI, intercom, lumière, flux, prompteur", [
        ("Régie", [("app", "xiii-regie", "Écran de régie"), ("app", "xiii-blackmagic", "Blackmagic"), ("app", "xiii-tally", "Tally"), ("app", "xiii-timecode", "Timecode LTC"),
                   ("app", "xiii-prompteur", "Prompteur")]),
        ("Vidéo sur le réseau", [("app", "xiii-ndi", "NDI"), ("app", "xiii-multiview", "Multiview"), ("app", "xiii-retour", "Retour plateau"), ("pack", "mediamtx", None),
                                 ("pack", "distroav", None)]),
        ("Équipe et lumière", [("pack", "mumble", None), ("pack", "ola", None), ("pack", "qlcplus", None)]),
        ("Boutons", [("pack", "companion", None), ("pack", "satellite", None)]),
        ("Repérage", [("app", "xiii-stadiview", "StadiView")])]),
    "documents": ("Documents et PDF", "file-text", "Écrire, numériser, archiver, signer, garder ses mots de passe", [
        ("Écrire", [("app", "xiii-notes", "Notes XIII"), ("app", "xiii-memos", "Mémos"), ("pack", "onlyoffice", None), ("pack", "joplin", None), ("pack", "rnote", None)]),
        ("PDF et numérisation", [("pack", "stirling", None), ("pack", "xournalpp", None), ("app", "xiii-scanner", "Numériser"), ("pack", "gimagereader", None),
                                 ("app", "xiii-archives", "Archives (.zip…)")]),
        ("Classer", [("pack", "paperless", None), ("pack", "immich", None)]),
        ("Mots de passe", [("app", "xiii-coffre", "Coffre XIII"), ("pack", "keepassxc", None), ("pack", "bitwarden", None)]),
        ("Équipe", [("pack", "thunderbird", None), ("pack", "chatwoot", None)])]),
    "entretien": ("Entretien du PC", "heart-pulse", "Santé, sauvegardes, nettoyage, pilotes, dépannage", [
        ("Surveiller", [("app", "xiii-taches", "Moniteur système"), ("pack", "missioncenter", None), ("app", "xiii-sante", "Santé du PC"), ("app", "xiii-bilan", "Bilan matériel"),
                        ("app", "xiii-webcam", "Test webcam")]),
        ("Sauvegarder", [("app", "xiii-sauvegarde", "Sauvegarde XIII"), ("pack", "kopia", None), ("app", "xiii-recuperer", "Récupérer un ancien PC"), ("app", "xiii-cle", "Clé OS XIII")]),
        ("Nettoyer", [("pack", "bleachbit", None), ("pack", "czkawka", None)]),
        ("Commander le PC", [("app", "xiii-controle-vocal", "Contrôle vocal")]),
        ("Dépanner", [("app", "xiii-diagnostic", "Diagnostic"), ("app", "xiii-reparer", "Réparer OS XIII"), ("app", "xiii-pilotes", "Pilotes"), ("pack", "pihole", None)]),
        ("Clés USB", [("pack", "ventoy", None), ("pack", "etcher", None)])]),
    "jeux": ("Jeux", "gamepad-2", "Consoles, boutiques et émulateurs, à la manette", [
        ("Jouer", [("app", "xiii-console", "Console XIII"), ("app", "xiii-barre-jeu", "Barre de jeu"), ("pack", "heroic", None)]),
        ("Émulateurs", [("pack", "pcsx2", None), ("pack", "ppsspp", None), ("pack", "ryujinx", None)])]),
    "suite": ("Suite XIII", "layout-grid", "Tous les outils de production de la Suite XIII, hors ligne", [
        ("Outils", [("glob", "xiii-suite-", None)])]),
    "ailleurs": ("Applis d'ailleurs", "boxes", "Windows, Android, Mac, machines virtuelles, paquets", [
        ("Systèmes", [("app", "xiii-windows", "Applis Windows"), ("app", "xiii-android", "Applis Android"), ("app", "xiii-mac", "Applis Mac"), ("app", "xiii-vm", "Windows en machine virtuelle"),
                      ("pack", "boxes", None)]),
        ("Installer", [("app", "xiii-store-github", "Store GitHub"), ("app", "xiii-paquets", "Fichier .deb"), ("pack", "dyad", None)])]),
}


def _glob(prefixe, dossier="/usr/share/applications"):
    try: return sorted(f for f in os.listdir(dossier) if f.startswith(prefixe) and f.endswith(".desktop"))
    except OSError: return []


def _deplier(L):
    R = []
    for t, i, l in L:
        if t == "glob": R += [("app", f[:-8], None) for f in _glob(i)]
        else: R.append((t, i, l))
    return R


def membres():
    """Identifiants .desktop à cacher du menu (outils XIII et du pack rangés dans un espace, et l'appli une fois installée)."""
    from .pack import PAR_CLE, nom_desktop
    S = set()
    for _n, _i, _d, sections in ESPACES.values():
        for _s, L in sections:
            for t, i, _l in L:
                if t == "app": S.add(i + ".desktop")
                elif t == "glob": S.update(x for x in _glob(i) if x != "xiii-suite-accueil.desktop")
                elif i in PAR_CLE:
                    S.add(nom_desktop(i)); S.update(n + ".desktop" for n in PAR_CLE[i][6])
    return S


def mots_cles(cle):
    from .pack import PAR_CLE
    M = []
    for _s, L in ESPACES[cle][3]:
        for t, i, l in L:
            if t != "glob": M.append((l or (PAR_CLE[i][1] if i in PAR_CLE else i)).split(" (")[0])
    return M


def ouvrir(t, i):
    from . import systeme as S
    if t == "pack": S.detacher(["xiii-pack", i]); return
    S.detacher(["gtk-launch", i])


def main():
    cle = (sys.argv[1:] or ["echanges"])[0]
    if cle not in ESPACES: print("espaces :", " ".join(ESPACES)); return 2
    nom, ic, phrase, sections = ESPACES[cle]
    import gi; gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, Gio
    from .ui import boite, label, ico, gicon_image
    from .appli import preparer
    from .pack import PAR_CLE
    from . import logiciels as LG
    app = Gtk.Application(application_id="fr.xiii.espace." + cle, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
    def act(app):
        if app.get_windows(): app.get_windows()[0].present(); return
        preparer(""".tuile-espace { border-radius: 12px; padding: 12px; min-width: 190px; } .tuile-espace:hover { background: alpha(@accent_bg_color, .16); }""")
        w = Gtk.ApplicationWindow(application=app, title=nom, default_width=980, default_height=680)
        v = boite(True, 14, margin_top=24, margin_bottom=24, margin_start=24, margin_end=24)
        h = boite(False, 12); h.append(ico(ic, 30, "c")); t = boite(True, 2, hexpand=True); t.append(label(nom, "page-titre")); t.append(label(phrase, "attenue")); h.append(t); v.append(h)
        rech = Gtk.SearchEntry(placeholder_text="Chercher un outil dans « %s »" % nom); v.append(rech); blocs = []
        for sec, L in sections:
            tt = label(sec, "groupe-titre"); v.append(tt)
            fb = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=5, min_children_per_line=2, homogeneous=True, row_spacing=6, column_spacing=6)
            for typ, i, lib in _deplier(L):
                if typ == "pack" and i not in PAR_CLE: continue
                if typ == "app" and not Gio.DesktopAppInfo.new(i + ".desktop"): continue
                b = Gtk.Button(); b.add_css_class("plat"); b.add_css_class("tuile-espace"); r = boite(False, 10)
                if typ == "pack":
                    x = PAR_CLE[i]; titre, desc = lib or x[1], x[2]
                    r.append(gicon_image(Gio.ThemedIcon.new("xiii-pack-" + i), 32))
                    if not LG.installe(x[3]): desc += " · installé au premier clic"
                else:
                    a = Gio.DesktopAppInfo.new(i + ".desktop"); titre, desc = lib or a.get_display_name(), a.get_description() or ""
                    r.append(gicon_image(a.get_icon(), 32))
                c = boite(True, 2); c.append(label(titre, "gras", ellipsize=True)); c.append(label(desc, "petit", "attenue", wrap=True, largeur=30)); r.append(c)
                b.set_child(r); b.set_tooltip_text(desc); b.set_size_request(240, 76); b._q = (titre + " " + desc).lower()
                b.connect("clicked", lambda _b, t=typ, i=i: ouvrir(t, i)); fb.append(b)
            v.append(fb); blocs.append((tt, fb))
        def filtrer(e):
            q = e.get_text().strip().lower()
            for tt, fb in blocs:
                n = 0; c = fb.get_first_child()
                while c:
                    ok = not q or q in c.get_child()._q; c.set_visible(ok); n += ok; c = c.get_next_sibling()
                tt.set_visible(n > 0); fb.set_visible(n > 0)
        rech.connect("search-changed", filtrer)
        sc = Gtk.ScrolledWindow(); sc.set_child(v); w.set_child(sc); w.present()
    app.connect("activate", act); sys.exit(app.run([]))


def desktops(dest="/usr/share/applications"):
    """(construction / ZZ) un raccourci par espace, avec les noms des outils comme mots-clés de recherche."""
    for cle, (nom, ic, phrase, _s) in ESPACES.items():
        if cle == "suite": continue          # l'accueil de la Suite XIII (xiii-suite-accueil) reste l'entrée du menu
        open(os.path.join(dest, "xiii-espace-%s.desktop" % cle), "w").write(
            "[Desktop Entry]\nType=Application\nName=%s\nComment=%s\nExec=xiii-espace %s\nIcon=xiii-espace-%s\nCategories=XIII;Utility;\nKeywords=%s;\nTerminal=false\n"
            % (nom, phrase, cle, cle, ";".join(mots_cles(cle))))


if __name__ == "__main__" and "--desktops" in sys.argv: desktops()
