# OS XIII — espaces : les outils qui se ressemblent regroupés dans UNE application (moins d'applis dans le menu).
# Volet à gauche (sections, outils), l'outil choisi s'affiche à droite, DANS l'espace :
#  • outils XIII : ils tournent dans l'espace (hote.embarquer), restent actifs d'un onglet à l'autre ;
#  • logiciels du Pack conseillé : leur fenêtre est accrochée à la page (labwc-XIII), sans cadre, cachée hors de son onglet ;
#    les services web (Stirling PDF, Immich, Paperless…) s'affichent directement dans la page ;
#  • un logiciel pas encore installé : sa page propose de l'installer, puis il s'ouvre au même endroit.
# Les outils regroupés disparaissent du menu (apps.CACHES) mais restent trouvables : la recherche mène à leur espace,
# et ils s'ouvrent toujours par clic droit (Fichiers) ou par leur commande.
#   xiii-espace CLÉ
# Application développée par Matthieu Lamotte.
import os, sys, subprocess

# clé : (nom, icône Lucide, phrase, [(section, [("app", "xiii-envoi", "Envoi")|("pack", "localsend", None), …])])
ESPACES = {
    "echanges": ("Échanges et transferts", "arrow-left-right", "Envoyer, recevoir et synchroniser des fichiers, des écrans et le presse-papiers", [
        ("Fichiers", [("app", "xiii-ensemble-envoyer", None),
                      ("pack", "syncthing", None), ("pack", "warpinator", None), ("pack", "localsend", None), ("app", "xiii-somme", "Vérifier une copie")]),
        ("Écrans et téléphone", [("app", "xiii-ensemble-ecrans", None), ("app", "xiii-assistance", None), ("app", "xiii-phonebox", None)]),
        ("Cloud, NAS et autres PC", [("app", "xiii-lecteurs", "Lecteurs réseau et cloud"), ("pack", "rclone", None), ("pack", "rustdesk", None),
                                     ("pack", "sunshine", None), ("pack", "lanmouse", None)]),
        ("Réseau", [("app", "xiii-debit", "Test de débit"), ("app", "xiii-scanip", "Appareils du réseau"), ("app", "xiii-qrwifi", "QR code Wi-Fi")])]),
    "image": ("Photo, dessin et 3D", "image", "Voir, retoucher, dessiner, modéliser en 3D, agrandir, convertir", [
        ("Créer avec l'IA", [("pack", "canvix", "Design XIII")]),
        ("Voir et retoucher", [("app", "xiii-photos", "Photos (retouche : touche E)"), ("pack", "digikam", None), ("pack", "darktable", None), ("pack", "gimp", None), ("pack", "pinta", None),
                               ("pack", "flameshot", None)]),
        ("Dessin et 3D", [("pack", "krita", None), ("pack", "inkscape", None), ("pack", "synfig", None), ("pack", "blender", None), ("pack", "solidcraft", None),
                          ("pack", "freecad", None), ("pack", "orcaslicer", None), ("pack", "godot", None)]),
        ("Agrandir et convertir", [("app", "xiii-agrandir", "Agrandir (IA)"), ("pack", "upscayl", None), ("app", "xiii-convertir", "Convertir")]),
        ("Couleur et logos", [("app", "xiii-pipette", "Pipette"), ("app", "xiii-icones", "Icônes des applis"), ("app", "xiii-fonds", "Fonds d'écran"), ("app", "xiii-polices", "Polices"),
                              ("app", "xiii-demarrage", "Animation de démarrage")]),
        ("Effets visuels", [("pack", "natron", None)])]),
    "video": ("Vidéo et son", "clapperboard", "Lire, enregistrer, monter, stabiliser, mesurer, transcrire", [
        ("Lire et contrôler", [("app", "xiii-lecteur", "Lecteur vidéo"), ("app", "xiii-lut", "LUT"), ("app", "xiii-mires", "Mires"), ("app", "xiii-mesure-audio", "Mesure audio"),
                              ("app", "xiii-vignette", "Vignette flottante"), ("app", "xiii-plex", "Plex"), ("pack", "jellyfin", None)]),
        ("Enregistrer", [("app", "xiii-enregistreur", "Écran et webcam"), ("app", "xiii-dictaphone", "Dictaphone"), ("pack", "obs", None), ("pack", "fondobs", None), ("pack", "droidcam", None), ("pack", "ardour", None)]),
        ("Monter et traiter", [("pack", "shotcut", None), ("pack", "kdenlive", None), ("pack", "losslesscut", None), ("pack", "handbrake", None),
                               ("pack", "gyroflow", None), ("app", "xiii-resolve", "DaVinci Resolve")]),
        ("Son", [("app", "xiii-separer", "Séparer voix et musique"), ("pack", "audacity", None), ("pack", "easyeffects", None), ("pack", "qpwgraph", None)]),
        ("Texte et voix", [("app", "xiii-soustitres", "Sous-titres en direct"), ("app", "xiii-synthese", "Transcrire et résumer"), ("pack", "buzz", None),
                           ("pack", "subtitleedit", None), ("pack", "aegisub", None), ("pack", "voicestudio", None)])]),
    "plateau": ("Plateau et direct", "radio-tower", "Régie, tally, NDI, intercom, lumière, flux, prompteur", [
        ("Régie", [("app", "xiii-regie", "Écran de régie"), ("app", "xiii-antenne", "Horloge d'antenne"), ("app", "xiii-journal", "Journal de tournage"), ("app", "xiii-tally", "Tally"), ("app", "xiii-timecode", "Timecode LTC"),
                   ("app", "xiii-prompteur", "Prompteur")]),
        ("Vidéo sur le réseau", [("app", "xiii-ndi", "NDI"), ("app", "xiii-multiview", "Multiview"), ("app", "xiii-retour", "Retour plateau"), ("pack", "mediamtx", None),
                                 ("pack", "distroav", None)]),
        ("Équipe et lumière", [("pack", "mumble", None), ("pack", "ola", None), ("pack", "qlcplus", None)]),
        ("Boutons", [("pack", "companion", None), ("pack", "satellite", None)]),
        ("Repérage", [("app", "xiii-stadiview", "StadiView")])]),
    "organisation": ("Projets et agenda", "calendar-check", "Projets, factures, agenda, heure, calculs et notes : le bureau de production", [
        ("Projets", [("app", "xiii-pret", None), ("app", "xiii-studio", "Studio XIII"), ("app", "xiii-facturo", "FACTURO (factures)")]),
        ("Temps", [("app", "xiii-calendrier", "Calendrier"), ("app", "xiii-horloge", "Horloge, alarmes, minuteurs")]),
        ("Notes et calculs", [("app", "xiii-ensemble-notes", None), ("app", "xiii-calculatrice", "Calculatrice"), ("pack", "appflowy", None), ("pack", "excalidraw", None)])]),
    "documents": ("Documents et PDF", "file-text", "Écrire, numériser, archiver, signer, garder ses mots de passe", [
        ("Écrire", [("pack", "onlyoffice", None), ("pack", "joplin", None), ("pack", "rnote", None)]),
        ("PDF et numérisation", [("pack", "paperbat", "Modifier un PDF"), ("pack", "stirling", None), ("pack", "xournalpp", None), ("app", "xiii-scanner", "Numériser"), ("pack", "gimagereader", None),
                                 ("app", "xiii-archives", "Archives (.zip…)")]),
        ("Classer", [("pack", "paperless", None), ("pack", "immich", None), ("pack", "calibre", None)]),
        ("Mots de passe", [("app", "xiii-coffre", "Mots de passe"), ("pack", "keepassxc", None), ("pack", "bitwarden", None)]),
        ("Équipe", [("pack", "thunderbird", None), ("pack", "chatwoot", None)])]),
    "entretien": ("Entretien du PC", "heart-pulse", "Santé, sauvegardes, nettoyage, pilotes, dépannage", [
        ("Surveiller", [("app", "xiii-taches", "Gestionnaire des tâches"), ("pack", "missioncenter", None), ("app", "xiii-ensemble-sante", None)]),
        ("Sauvegarder", [("app", "xiii-sauvegarde", "Sauvegarde"), ("pack", "kopia", None), ("app", "xiii-recuperer", "Récupérer un ancien PC"), ("app", "xiii-cle", "Clé OS XIII")]),
        ("Nettoyer", [("pack", "bleachbit", None), ("pack", "czkawka", None)]),
        ("Commander le PC", [("app", "xiii-controle-vocal", "Contrôle vocal"), ("pack", "kando", None)]),
        ("Réseau", [("pack", "pihole", None)]),
        ("Clés USB", [("pack", "ventoy", None), ("pack", "etcher", None)])]),
    "jeux": ("Jeux", "gamepad-2", "Consoles, boutiques et émulateurs, à la manette", [
        ("Jouer", [("app", "xiii-console", "Jeux à la manette"), ("app", "xiii-barre-jeu", "Barre de jeu"), ("pack", "heroic", None)]),
        ("Émulateurs", [("pack", "pcsx2", None), ("pack", "ppsspp", None), ("pack", "ryujinx", None)])]),
    "suite": ("Suite XIII", "layout-grid", "Tous les outils de production de la Suite XIII, hors ligne", [
        ("Outils", [("glob", "xiii-suite-", None)])]),
    "ailleurs": ("Applis d'ailleurs", "boxes", "Windows, Android, Mac, machines virtuelles, paquets", [
        ("Systèmes", [("app", "xiii-ensemble-windows", None), ("app", "xiii-android", "Applis Android"), ("app", "xiii-mac", "Applis Mac"),
                      ("pack", "boxes", None)]),
        ("Installer", [("app", "xiii-ensemble-logiciels", None), ("pack", "dyad", None)]),
        ("Intelligence artificielle", [("pack", "openwebui", None)])]),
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
    from .ensemble import ENSEMBLES
    S = {i + ".desktop" for e in ENSEMBLES.values() for i, _o in e[3]}
    for _n, _i, _d, sections in ESPACES.values():
        for _s, L in sections:
            for t, i, _l in L:
                if t == "app":
                    if not i.startswith("xiii-ensemble-"): S.add(i + ".desktop")
                elif t == "glob": S.update(x for x in _glob(i) if x != "xiii-suite-accueil.desktop")
                elif i in PAR_CLE:
                    S.add(nom_desktop(i)); S.update(n + ".desktop" for n in PAR_CLE[i][6])
    return S


def nom_app(i, dossier="/usr/share/applications"):
    """Nom affiché d'un raccourci : la seule référence, les espaces ne le répètent pas."""
    try: return next(l[5:].strip() for l in open(os.path.join(dossier, i + ".desktop")) if l.startswith("Name="))
    except (OSError, StopIteration): return i


def mots_cles(cle, dossier="/usr/share/applications"):
    from .pack import PAR_CLE
    M = []
    for _s, L in ESPACES[cle][3]:
        for t, i, l in L:
            if t != "glob": M.append((l or (PAR_CLE[i][1] if i in PAR_CLE else nom_app(i, dossier))).split(" (")[0])
    return M


def ouvrir(t, i):
    from . import systeme as S
    if t == "pack": S.detacher(["xiii-pack", i]); return
    S.detacher(["gtk-launch", i])


def module_de(desktop_id):
    """Outil XIII derrière un raccourci : (module, arguments) d'après la commande xiii-… (from xiii.X import main)."""
    import re, shlex
    from . import apps
    a = apps.par_id(desktop_id + ".desktop")
    if not a: return None, []
    try: L = shlex.split(a.get_commandline() or "")
    except ValueError: return None, []
    L = [x for x in L if not x.startswith("%")]
    if not L: return None, []
    import shutil
    f = shutil.which(L[0]) or L[0]
    try: s = open(f, errors="replace").read(4000)
    except OSError: return None, []
    m = re.search(r"from xiii\.(\w+) import main", s)
    if m: return m.group(1), L[1:]
    return (f, L[1:] + ["--seul"]) if L[0] == "xiii-bilan" else (None, [])          # programme en un seul fichier : hote l'exécute tel quel


def ident_pack(x):
    """app_id probable de la fenêtre d'un logiciel du pack (le premier de ses noms connus, en préfixe)."""
    return (x[6][0].lower() + "*") if x[6] else None


def widget_pack(i, lib, nom_hote, rouvrir):
    """Page d'un logiciel du pack dans une appli XIII : (widget, sous-titre). Service web → la page web ; logiciel installé →
    sa fenêtre accrochée ; pas installé → page d'installation (sous-titre None), rouvrir() une fois installé."""
    from gi.repository import Gio, GLib
    from .pack import PAR_CLE
    from . import logiciels as LG, hote
    from .ui import label, bouton
    from .appli import page
    x = PAR_CLE[i]; src = x[3]; titre = lib or x[1]
    if not LG.installe(src):
        sc, v = page(titre, x[2], x[8] if len(x) > 8 else "package")
        v.append(label("Pas encore installé sur cet ordinateur.", "attenue")); et = label("", "petit", "attenue")
        def installer():
            et.set_text("Installation en cours… la page s'ouvrira toute seule."); Gio.Subprocess.new(["xiii-pack", i], 0)
            GLib.timeout_add_seconds(3, lambda: (rouvrir(), False)[1] if LG.installe(src) else True)
        v.append(bouton("Installer " + titre, "download", "pilule", rappel=installer)); v.append(et)
        return sc, None
    if src.startswith("conteneur:"):
        from . import conteneurs as CT
        s = CT.SERVICES.get(src.split(":", 1)[1], {}); Gio.Subprocess.new(["xiii-pack", i], 0)
        if s.get("url"): return hote.page_web(s["url"]), "service local"
    ident = ident_pack(x)
    if ident: return hote.Accroche(["xiii-pack", i], ident, titre), "affiché dans « %s »" % nom_hote
    Gio.Subprocess.new(["xiii-pack", i], 0)
    return label("%s s'est ouvert dans sa propre fenêtre." % titre, "attenue"), ""


PLATEAU_PAGES = {"xiii-tally": "tally", "xiii-timecode": "timecode", "xiii-multiview": "multiview", "xiii-retour": "retour", "xiii-prompteur": "prompteur",
                 "xiii-regie": "regie_xiii", "xiii-stadiview": "stadiview", "xiii-ndi": "ndi"}


def main():
    a_ = sys.argv[1:]
    cle = (a_ or ["echanges"])[0]
    outil = a_[a_.index("--outil") + 1] if "--outil" in a_ else None
    if cle not in ESPACES: print("espaces :", " ".join(ESPACES)); return 2
    if cle == "plateau":                       # Plateau et direct = Blackmagic XIII : une seule appli de régie
        o = (outil or "").removesuffix(".desktop")
        if o in PLATEAU_PAGES or o.startswith("xiii-pack-"): os.environ["XIII_PAGE"] = PLATEAU_PAGES.get(o) or ("pack:" + o.removeprefix("xiii-pack-"))
        os.execvp("xiii-blackmagic", ["xiii-blackmagic"])
    nom, ic, phrase, sections = ESPACES[cle]
    import gi; gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, Gio, GLib
    from .ui import boite, label, ico, gicon_image, bouton
    from .appli import preparer, Volet, page
    from .pack import PAR_CLE
    from . import logiciels as LG, hote, apps
    app = Gtk.Application(application_id="fr.xiii.espace." + cle, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
    etat = {"vivants": {}, "w": None}

    def titre_de(typ, i, lib):
        if typ == "pack": return lib or PAR_CLE[i][1]
        a = apps.par_id(i + ".desktop")
        return lib or (a.get_display_name() if a else i)

    def poser(k, contenu, titre, sous=""):
        cont = boite(True, 0); barre = boite(False, 8, "barre-web")
        barre.append(label(titre + (("  ·  " + sous) if sous else ""), "petit", "attenue", hexpand=True, ellipsize=True))
        w = etat["w"]
        barre.append(bouton(None, "maximize", "plat", taille=14, tip="Plein écran", rappel=lambda: w.unfullscreen() if w.is_fullscreen() else w.fullscreen()))
        cont.append(barre); cont.append(Gtk.Separator()); contenu.set_vexpand(True); cont.append(contenu)
        x = V.pile.get_child_by_name(k)
        if x: V.pile.remove(x)
        V.pile.add_named(cont, k); V.pile.set_visible_child_name(k); etat["vivants"][k] = cont

    def montrer(typ, i, lib):
        k = typ + ":" + i
        if k in etat["vivants"]: V.pile.set_visible_child_name(k); return
        if typ == "pack":
            w_, sous = widget_pack(i, lib, nom, lambda: (V.pile.remove(V.pile.get_child_by_name(k)) if V.pile.get_child_by_name(k) else None, montrer(typ, i, lib)))
            if sous is None:                                   # page « à installer » : pas de barre
                x_ = V.pile.get_child_by_name(k)
                if x_: V.pile.remove(x_)
                V.pile.add_named(w_, k); V.pile.set_visible_child_name(k); return
            poser(k, w_, titre_de(typ, i, lib), sous); return
        montrer_app(typ, i, lib)

    def montrer_app(typ, i, lib):
        k = typ + ":" + i
        if k in etat["vivants"]: V.pile.set_visible_child_name(k); return
        k = typ + ":" + i; titre = titre_de(typ, i, lib)
        mod, args = module_de(i)
        w = None
        if mod: w, appli = hote.embarquer(mod, args); etat.setdefault("applis", {})[k] = appli
        if w is not None: poser(k, w, titre); return
        # outil sans fenêtre GTK (capture, script…) : il s'ouvre à part
        Gio.Subprocess.new(["gtk-launch", i], 0)

    def activer(a):
        if etat["w"]: etat["w"].present(); return
        preparer(""".tuile-espace { border-radius: 12px; padding: 12px; min-width: 190px; } .tuile-espace:hover { background: alpha(@accent_bg_color, .16); }
                    .barre-web { padding: 6px 10px; }""")
        w = Gtk.ApplicationWindow(application=a, title=nom, default_width=1240, default_height=800); etat["w"] = w
        global V
        V = Volet(nom, phrase)
        # accueil : toutes les tuiles, avec la recherche
        sc, v = page(nom, phrase, ic)
        rech = Gtk.SearchEntry(placeholder_text="Chercher un outil dans « %s »" % nom); v.append(rech); blocs = []
        V.ajouter("accueil", "house", "Vue d'ensemble", widget=sc)
        # ce qui est prêt d'abord ; les logiciels pas encore installés à la fin, hors de la colonne de gauche
        prets = {i: LG.installe(PAR_CLE[i][3]) for _s, L in sections for t, i, _l in L if t == "pack" and i in PAR_CLE}
        a_installer = [x for _s, L in sections for x in L if x[0] == "pack" and not prets.get(x[1], True)]
        groupes = [(s, [x for x in L if x not in a_installer]) for s, L in sections]
        for sec, L in [g for g in groupes if g[1]] + ([("À installer (%d)" % len(a_installer), a_installer)] if a_installer else []):
            manque = L is a_installer
            tt = label(sec, "groupe-titre"); v.append(tt)
            fb = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=4, min_children_per_line=2, homogeneous=True, row_spacing=6, column_spacing=6)
            premier = True
            for typ, i, lib in _deplier(L):
                if typ == "pack" and i not in PAR_CLE: continue
                if typ == "app" and not apps.par_id(i + ".desktop"): continue
                b = Gtk.Button(); b.add_css_class("plat"); b.add_css_class("tuile-espace"); r = boite(False, 10)
                if typ == "pack":
                    x = PAR_CLE[i]; titre, desc = lib or x[1], x[2]; gic = Gio.ThemedIcon.new("xiii-pack-" + i)
                else:
                    a_ = apps.par_id(i + ".desktop"); titre, desc = lib or a_.get_display_name(), a_.get_description() or ""; gic = a_.get_icon()
                r.append(gicon_image(gic, 32))
                c = boite(True, 2); c.append(label(titre, "gras", ellipsize=True)); c.append(label(desc, "petit", "attenue", wrap=True, largeur=30)); r.append(c)
                b.set_child(r); b.set_tooltip_text(desc); b.set_size_request(240, 76); b._q = (titre + " " + desc).lower()
                kk = typ + ":" + i
                b.connect("clicked", (lambda _b, t=typ, i=i, l=lib: montrer(t, i, l)) if manque else (lambda _b, kk=kk: V.aller(kk))); fb.append(b)
                if not manque: V.ajouter(kk, gic, titre.split(" (")[0], rappel=lambda t=typ, i=i, l=lib: montrer(t, i, l), section=sec if premier else None)
                premier = False
            v.append(fb); blocs.append((tt, fb))
        def filtrer(e):
            q = e.get_text().strip().lower()
            for tt, fb in blocs:
                n = 0; c = fb.get_first_child()
                while c:
                    ok = not q or q in c.get_child()._q; c.set_visible(ok); n += ok; c = c.get_next_sibling()
                tt.set_visible(n > 0); fb.set_visible(n > 0)
        rech.connect("search-changed", filtrer)
        w.set_child(V.racine); V.aller("accueil"); w.present()

    def demarrer(a):
        deja = etat["w"] is not None
        activer(a)
        if outil and not deja:                 # xiii-espace CLÉ --outil xiii-tally : l'outil s'ouvre une fois la fenêtre affichée
            o = outil.removesuffix(".desktop")
            from .ensemble import ensemble_de
            if ensemble_de(o): os.environ["XIII_ONGLET"] = o; o = "xiii-ensemble-" + ensemble_de(o)
            k = next((t + ":" + i for _s, L in sections for t, i, _l in _deplier(L) if o in (i, "xiii-pack-" + i)), None)
            if k: GLib.timeout_add(150, lambda: (V.aller(k) if k in V.boutons else montrer(*k.split(":", 1), None), False)[1])
    app.connect("activate", demarrer)
    sys.exit(app.run(sys.argv[:1]))


def desktops(dest="/usr/share/applications"):
    """(construction / ZZ) un raccourci par espace, avec les noms des outils comme mots-clés de recherche."""
    for cle, (nom, ic, phrase, _s) in ESPACES.items():
        if cle in ("suite", "plateau"): continue   # Suite : son accueil reste l'entrée du menu ; Plateau : c'est Blackmagic XIII
        open(os.path.join(dest, "xiii-espace-%s.desktop" % cle), "w").write(
            "[Desktop Entry]\nType=Application\nName=%s\nComment=%s\nExec=xiii-espace %s\nIcon=xiii-espace-%s\nCategories=XIII;Utility;\nKeywords=%s;\nTerminal=false\n"
            % (nom, phrase, cle, cle, ";".join(mots_cles(cle, dest))))


if __name__ == "__main__" and "--desktops" in sys.argv: desktops(sys.argv[-1] if os.path.isdir(sys.argv[-1]) else "/usr/share/applications")
