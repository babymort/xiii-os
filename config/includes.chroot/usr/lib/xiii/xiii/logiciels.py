# OS XIII — Logiciels XIII : un catalogue choisi pour la production et le quotidien (paquets Debian, Flathub,
# GitHub), plus toute la logithèque Flathub en recherche. Installer / ouvrir / retirer en un clic, sans terminal.
# Application développée par Matthieu Lamotte.
import os, sys, json, re, shutil, subprocess, threading, urllib.request, urllib.parse, time
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Gio
from . import config, systeme as S
from .ui import *
from .appli import preparer, Volet, page

# clé, nom, description, source (apt:paquet | flatpak:id | github:auteur/projet | web:url | deb:url|paquet), commande ou .desktop, icône
CATALOGUE = {
    "Partage de fichiers": [
        ("localsend", "LocalSend", "Envoyer des fichiers entre téléphones et PC du même réseau, comme AirDrop", "github:localsend/localsend", "localsend_app", "share-2"),
        ("pairdrop", "PairDrop", "AirDrop dans le navigateur (successeur de Snapdrop), rien à installer sur le téléphone", "web:https://pairdrop.net/", None, "globe"),
        ("croc", "croc", "Envoi chiffré par code, n'importe où (aussi dans « Envoyer par lien »)", "github:schollz/croc", "xiii-transferts", "send"),
        ("wormhole", "Magic Wormhole", "Envoi chiffré par code (aussi dans « Envoyer par lien »)", "apt:magic-wormhole", "xiii-transferts", "send"),
        ("transferts", "Envoyer par lien", "Gofile, WeTransfer, Smash, partage local, croc, Wormhole", "inclus", "xiii-transferts", "send"),
    ],
    "Réseau et diagnostic": [
        ("tailscale", "Tailscale", "Réseau privé entre vos appareils, partout dans le monde (réglages : Paramètres › Tailscale)", "apt:tailscale", "xiii-parametres --page tailscale", "shield"),
        ("wireshark", "Wireshark", "Analyse du trafic réseau, paquet par paquet", "apt:wireshark", "wireshark", "activity"),
        ("iperf3", "Test de débit XIII", "Mesure du débit entre deux PC (iperf3), avec une vraie interface", "apt:iperf3", "xiii-debit", "gauge"),
        ("kismet", "Kismet", "Détection des réseaux et appareils Wi-Fi / Bluetooth", "apt:kismet", "kismet", "radar"),
        ("scanip", "Scanner IP XIII", "Tous les appareils du réseau (comme Advanced IP Scanner)", "inclus", "xiii-scanip", "radar"),
        ("qrwifi", "QR Wi-Fi XIII", "QR code d'un réseau Wi-Fi, à imprimer ou partager", "inclus", "xiii-qrwifi", "qr-code"),
        ("wifidb", "WiFiDB", "Base de données collaborative des réseaux Wi-Fi (site web)", "web:https://wifidb.net/", None, "globe"),
    ],
    "Production et régie": [
        ("companion", "Bitfocus Companion", "Stream Deck et boutons de régie (ATEM, vMix, OBS, HyperDeck…) — aussi dans « Plateau et direct »", "companion", "xiii-blackmagic", "layout-grid"),
        ("obs", "OBS Studio", "Enregistrement et diffusion en direct", "apt:obs-studio", "obs", "radio"),
        ("kdenlive", "Kdenlive", "Montage vidéo", "apt:kdenlive", "kdenlive", "film"),
        ("shotcut", "Shotcut", "Montage vidéo simple et léger", "apt:shotcut", "shotcut", "film"),
        ("handbrake", "HandBrake", "Conversion vidéo", "apt:handbrake", "ghb", "file-video"),
        ("audacity", "Audacity", "Montage et nettoyage audio", "apt:audacity", "audacity", "audio-lines"),
        ("ardour", "Ardour", "Studio d'enregistrement multipiste", "apt:ardour", "ardour8", "sliders-horizontal"),
        ("qlcplus", "QLC+", "Console lumière DMX", "apt:qlcplus", "qlcplus", "lightbulb"),
        ("mixxx", "Mixxx", "Logiciel de DJ", "apt:mixxx", "mixxx", "disc"),
        ("blender", "Blender", "3D, animation, montage", "apt:blender", "blender", "box"),
        ("gimp", "GIMP", "Retouche photo", "apt:gimp", "gimp", "image"),
        ("krita", "Krita", "Dessin et peinture", "apt:krita", "krita", "brush"),
        ("inkscape", "Inkscape", "Dessin vectoriel, logos", "apt:inkscape", "inkscape", "pen-tool"),
        ("darktable", "darktable", "Développement des photos RAW", "apt:darktable", "darktable", "aperture"),
    ],
    "Bureau à distance et streaming": [
        ("moonlight", "Moonlight", "Jouer à distance sur un PC avec Sunshine / GeForce", "flatpak:com.moonlight_stream.Moonlight", None, "monitor-play"),
        ("sunshine", "Sunshine", "Diffuser ce PC vers Moonlight (jeux, bureau)", "github:LizardByte/Sunshine", "sunshine", "sun"),
        ("parsec", "Parsec", "Bureau à distance très faible latence", "deb:https://builds.parsec.app/package/parsec-linux.deb|parsec", "parsecd", "monitor"),
        ("rustdesk", "RustDesk", "Bureau à distance libre (alternative à TeamViewer / AnyDesk)", "github:rustdesk/rustdesk", "rustdesk", "monitor"),
        ("remmina", "Remmina", "Connexions RDP, VNC, SSH", "apt:remmina", "remmina", "monitor"),
    ],
    "Clavier, souris et téléphone": [
        ("inputleap", "Input Leap", "Un clavier et une souris pour plusieurs PC (successeur de Barrier)", "flatpak:io.github.input_leap.input-leap", None, "mouse"),
        ("kdeconnect", "KDE Connect", "Téléphone ↔ PC : notifications, fichiers, presse-papiers, télécommande", "apt:kdeconnect", "kdeconnect-app", "smartphone"),
        ("phonebox", "PhoneBox", "Le téléphone en tableau de bord du PC", "inclus", "xiii-phonebox", "smartphone"),
    ],
    "Jeux": [
        ("retroarch", "RetroArch", "Émulateurs rétro (aussi dans « Jeux à la manette »)", "apt:retroarch", "retroarch", "gamepad-2"),
        ("lutris", "Lutris", "Jeux GOG, Epic, Battle.net… sous Linux", "apt:lutris", "lutris", "gamepad-2"),
        ("heroic", "Heroic", "Jeux Epic Games, GOG et Amazon", "flatpak:com.heroicgameslauncher.hgl", None, "gamepad-2"),
        ("prism", "Prism Launcher", "Minecraft Java, plusieurs versions et mods", "flatpak:org.prismlauncher.PrismLauncher", None, "box"),
    ],
    "Internet et quotidien": [
        ("steam", "Steam", "Boutique et bibliothèque de jeux PC (licence de Valve acceptée à l'installation)", "steam", "steam", "gamepad-2"),
        ("vmwindows", "Windows XIII (machine virtuelle)", "Un vrai Windows 11 dans une fenêtre, pour ce qui ne passe pas sous Wine (créé en un clic)", "inclus", "xiii-vm", "app-window"),
        ("polices", "Polices XIII", "Aperçu, activation, import et Google Fonts", "inclus", "xiii-polices", "type"),
        ("wine32", "Wine 32 bits", "Pour les anciens logiciels Windows en 32 bits", "apt:wine32:i386", None, "app-window"),
        ("chromium", "Chromium", "Navigateur web (base de Chrome)", "apt:chromium", "chromium", "globe"),
        ("plex", "Plex", "Vos films, séries et musiques, depuis votre serveur Plex", "inclus", "xiii-plex", "monitor-play"),
        ("plexdesktop", "Plex (application)", "Application Plex complète", "flatpak:tv.plex.PlexDesktop", None, "monitor-play"),
        ("plexserver", "Plex Media Server", "Faire de ce PC un serveur Plex pour la maison", "plexserver", None, "server"),
        ("libreoffice", "LibreOffice", "Traitement de texte, tableur, présentations", "apt:libreoffice", "libreoffice", "file-text"),
        ("thunderbird", "Thunderbird", "Courriel et agenda", "apt:thunderbird", "thunderbird", "mail"),
        ("spotify", "Spotify", "Musique en ligne", "flatpak:com.spotify.Client", None, "music"),
        ("discord", "Discord", "Discussions vocales et texte", "flatpak:com.discordapp.Discord", None, "message-circle"),
        ("signal", "Signal", "Messagerie chiffrée", "flatpak:org.signal.Signal", None, "message-circle"),
        ("obsidian", "Obsidian", "Notes reliées entre elles", "flatpak:md.obsidian.Obsidian", None, "notebook-pen"),
        ("bitwarden", "Bitwarden", "Gestionnaire de mots de passe", "flatpak:com.bitwarden.desktop", None, "key-round"),
    ],
}

# pack conseillé (icônes déjà dans le menu, téléchargés au premier lancement)
try:
    from .pack import PACK as _PACK
    CATALOGUE = {"Pack conseillé XIII": [(p[0], p[1], p[2], p[3], p[4], p[8]) for p in _PACK], **CATALOGUE}
except Exception:
    pass

ICONES_CAT = (["star"] if "Pack conseillé XIII" in CATALOGUE else []) + ["share-2", "network", "clapperboard", "monitor", "mouse", "gamepad-2", "globe"]

def dossier_deb():
    """Dossier au nom imprévisible, lisible par apt : aucun autre compte ne peut y glisser son paquet avant l'installation."""
    import tempfile
    d = tempfile.mkdtemp(prefix="xiii-deb-"); os.chmod(d, 0o755); return d

def tous():
    return [x for L in CATALOGUE.values() for x in L]

def installe(src):
    t, _, v = src.partition(":")
    try:
        if src == "inclus": return True
        if t == "apt": return subprocess.run(["dpkg-query", "-W", "-f=${Status}", v.split()[0]], capture_output=True, text=True).stdout.endswith("installed")
        if t == "flatpak": return subprocess.run(["flatpak", "info", v], capture_output=True).returncode == 0
        if t == "deb": return subprocess.run(["dpkg-query", "-W", "-f=${Status}", v.split("|")[1]], capture_output=True, text=True).stdout.endswith("installed")
        if t == "github":
            from .store_github import suivi
            nom = v.split("/")[1].lower()
            return v in suivi() or any(nom in p.lower() for p in os.listdir("/usr/share/applications") if not p.startswith("xiii-pack-"))      # pas les raccourcis du pack
        if src == "plexserver": return os.path.exists("/usr/lib/plexmediaserver")
        if src == "steam": return bool(shutil.which("steam"))
        if src == "droidcam": return bool(shutil.which("droidcam"))
        if src == "satellite": 
            from .blackmagic import satellite_bin
            return bool(satellite_bin())
        if src == "companion":
            from .blackmagic import companion_bin
            return bool(companion_bin())
        if t == "web": return True
        if t == "conteneur":
            from . import conteneurs
            return conteneurs.installe(v)
    except Exception:
        pass
    return False

def installer(src, progres):
    """Installe, avec la progression affichée aussi dans la barre du haut et sous l'icône de la barre des tâches."""
    S.progres("xiii-logiciels.desktop", 0.03)
    def p2(t):
        m = re.search(r"(\d+)\s*%", t or "")
        if m: S.progres("xiii-logiciels.desktop", int(m.group(1)) / 100)
        progres(t)
    try:
        return _installer(src, p2)
    finally:
        S.progres("xiii-logiciels.desktop", None)

def _installer(src, progres):
    from . import parental
    if parental.soumis(): raise RuntimeError(parental.demander(src, src.partition(":")[2].split("|")[0]))
    t, _, v = src.partition(":")
    if t == "apt":
        progres("Installation (mot de passe administrateur)…")
        r = subprocess.run(["pkexec", "sh", "-c", ("dpkg --add-architecture i386; " if ":i386" in v else "") + "apt-get update -qq; DEBIAN_FRONTEND=noninteractive apt-get install -y " + v], capture_output=True, text=True)
        if r.returncode: raise RuntimeError("installation annulée ou impossible")
    elif t == "flatpak":
        progres("Installation depuis Flathub…")
        subprocess.run(["flatpak", "remote-add", "--user", "--if-not-exists", "flathub", "https://dl.flathub.org/repo/flathub.flatpakrepo"], capture_output=True)
        p = subprocess.Popen(["flatpak", "install", "--user", "-y", "--noninteractive", "flathub", v], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for l in p.stdout:
            m = re.search(r"(\d+)%", l)
            if m: progres("Installation : %s %%" % m.group(1))
        if p.wait(): raise RuntimeError("installation impossible (connexion Internet ?)")
        # Kando refuse les bureaux qu'il ne connaît pas ; son mode « niri » n'emploie que des protocoles que labwc comprend aussi
        if v == "menu.kando.Kando": subprocess.run(["flatpak", "override", "--user", "--env=XDG_CURRENT_DESKTOP=niri", v])
    elif t == "github":
        from .store_github import installer as gh
        gh(v, lambda f, txt: progres(txt))
    elif t == "deb":
        url, paq = v.split("|"); progres("Téléchargement…")
        f = config.telecharger(url, os.path.join(dossier_deb(), paq + ".deb"))
        progres("Installation (mot de passe administrateur)…")
        if subprocess.run(["pkexec", "env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "install", "-y", f]).returncode: raise RuntimeError("installation annulée")
    elif t == "conteneur":
        from . import conteneurs
        conteneurs.installer(v, progres)
    elif src == "droidcam":
        from .miroir import installer_droidcam
        installer_droidcam(progres)
    elif src == "satellite":
        from .blackmagic import installer_satellite
        installer_satellite(progres)
    elif src == "companion":
        from .blackmagic import installer_companion
        installer_companion(lambda f, t: progres(t))
    elif src == "steam":
        progres("Installation de Steam (mot de passe administrateur)…")
        if subprocess.run(["pkexec", "/usr/local/bin/xiii-installer-steam"]).returncode: raise RuntimeError("installation annulée ou impossible")
    elif src == "plexserver":
        progres("Recherche de la dernière version de Plex Media Server…")
        d = json.load(urllib.request.urlopen("https://plex.tv/api/downloads/5.json", timeout=30))
        rel = d["computer"]["Linux"]["releases"]
        u = next(x["url"] for x in rel if x["url"].endswith("_amd64.deb"))
        f = config.telecharger(u, os.path.join(dossier_deb(), "plexmediaserver.deb"))
        progres("Installation (mot de passe administrateur)…")
        if subprocess.run(["pkexec", "env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "install", "-y", f]).returncode: raise RuntimeError("installation annulée")

def retirer(src):
    t, _, v = src.partition(":")
    if t == "apt": return subprocess.run(["pkexec", "apt-get", "remove", "-y"] + v.split()).returncode == 0
    if t == "flatpak": return subprocess.run(["flatpak", "uninstall", "--user", "-y", "--noninteractive", v]).returncode == 0 or subprocess.run(["pkexec", "flatpak", "uninstall", "-y", v]).returncode == 0
    if t == "deb": return subprocess.run(["pkexec", "apt-get", "remove", "-y", v.split("|")[1]]).returncode == 0
    if src == "plexserver": return subprocess.run(["pkexec", "apt-get", "remove", "-y", "plexmediaserver"]).returncode == 0
    if src == "satellite":
        from .blackmagic import SATELLITE
        shutil.rmtree(SATELLITE, ignore_errors=True); return True
    if src == "droidcam": return subprocess.run(["pkexec", "rm", "-f", "/usr/local/bin/droidcam", "/usr/local/bin/droidcam-cli"]).returncode == 0
    if t == "conteneur":
        from . import conteneurs
        return conteneurs.retirer(v)
    if t == "github":
        from .store_github import suivi, desinstaller
        e = suivi().get(v)
        if e: desinstaller(e); return True
    return False

def lancer(src, cmd):
    t, _, v = src.partition(":")
    if t == "web": S.detacher(["xdg-open", v]); return
    if src == "satellite":
        from .blackmagic import satellite_bin
        S.detacher([satellite_bin()]); return
    if t == "flatpak": S.detacher(["xiii-outil", "kando"] if v == "menu.kando.Kando" else ["flatpak", "run", v]); return
    if t == "conteneur":
        from . import conteneurs
        import threading; threading.Thread(target=conteneurs.lancer, args=(v,), daemon=True).start(); return
    if cmd: S.detacher(cmd.split())


class Centre(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="fr.xiii.logiciels", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)

    def do_activate(self):
        if getattr(self, "win", None): self.win.present(); return
        preparer(".logiciel { padding: 12px; } .etat-ok { color: #6fdc8c; }")
        self.win = Gtk.ApplicationWindow(application=self, title="Logiciels"); self.win.set_default_size(1120, 760)
        self.volet = Volet("Logiciels", "Installer, ouvrir, retirer — sans terminal")
        self.volet.ajouter("accueil", "house", "Accueil", rappel=self.p_accueil)
        self.volet.ajouter("partout", "search", "Rechercher partout", rappel=lambda: self.p_partout(""))
        self.volet.ajouter("packs", "package-plus" if os.path.exists("/usr/share/xiii/lucide/package-plus.svg") else "package", "Packs métiers", rappel=self.p_packs)
        for i, cat in enumerate(CATALOGUE):
            self.volet.ajouter("c%d" % i, ICONES_CAT[i % len(ICONES_CAT)], cat, rappel=lambda c=cat, i=i: self.p_cat(c, "c%d" % i), section="Sélection XIII" if i == 0 else None)
        self.volet.ajouter("github", "package", "Store GitHub", rappel=lambda: S.detacher("xiii-store-github"), section="Plus")
        self.volet.ajouter("resolve", "film", "DaVinci Resolve", rappel=lambda: S.detacher(["xiii-resolve"]))
        self.volet.ajouter("maj", "refresh-cw", "Mises à jour", rappel=self.p_maj)
        self.win.set_child(self.volet.racine); self.volet.aller(getattr(self, "_page", None) or "accueil"); self.win.present()
        if getattr(self, "_installer_cle", None): GLib.idle_add(lambda: (self.installer_cle(self._installer_cle), False)[1])

    def do_command_line(self, cl):
        a = cl.get_arguments()[1:]
        if "--maj-nuit" in a:      # lancé par le bureau la nuit : Flathub et GitHub (le système est mis à jour par le service xiii-maj-nuit)
            from .logiciels_plus import tout_mettre_a_jour
            threading.Thread(target=lambda: tout_mettre_a_jour(lambda t: None, nuit=True)).start(); return 0
        if "--installer" in a and a.index("--installer") + 1 < len(a): self._installer_cle = a[a.index("--installer") + 1]
        if "--page" in a and a.index("--page") + 1 < len(a): self._page = a[a.index("--page") + 1]
        self.activate()
        if getattr(self, "win", None) and getattr(self, "_page", None): self.volet.aller(self._page)
        return 0

    def installer_cle(self, cle):
        x = next((x for x in tous() if x[0] == cle), None)
        if not x: return
        d = Gtk.Window(transient_for=self.win, modal=True, title="Installer " + x[1], default_width=460); v = boite(True, 12, margin_top=20, margin_bottom=20, margin_start=20, margin_end=20)
        v.append(self.carte(*x)); d.set_child(v); d.present()

    # ------------------------------------------------------------ accueil, recherche partout, fiches
    def p_accueil(self):
        from .logiciels_plus import PACKS
        sc, v = page("Centre de logiciels", "Une sélection pour la production, et toute la logithèque Linux", "package")
        e = Gtk.SearchEntry(placeholder_text="Rechercher partout : Flathub, Debian, AppImage, GitHub… (ex. montage, VLC, Teams, NDI)"); v.append(e)
        e.connect("activate", lambda *_: self.p_partout(e.get_text().strip()))
        v.append(label("Packs métiers", "section"))
        g = Gtk.FlowBox(max_children_per_line=3, min_children_per_line=1, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True)
        for k, nom, ic, desc, L, _n in PACKS:
            b = Gtk.Button(); b.add_css_class("carte"); b.add_css_class("plat")
            c = boite(False, 10); c.append(ico(ic, 28, "c")); t = boite(True, 0); t.append(label(nom, "gras")); t.append(label(desc, "petit", "attenue", wrap=True, largeur=30)); c.append(t); b.set_child(c)
            b.connect("clicked", lambda _b, k=k: self.p_packs(k)); g.append(b)
        v.append(g)
        v.append(label("À la une pour la production", "section"))
        g2 = Gtk.FlowBox(max_children_per_line=2, min_children_per_line=1, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True)
        for k in ("obs", "companion", "kdenlive", "darktable", "localsend", "qlcplus"):
            x = next((x for x in tous() if x[0] == k), None)
            if x: g2.append(self.carte(*x))
        v.append(g2); self.remplacer("accueil", sc); e.grab_focus()

    def p_partout(self, q):
        from .logiciels_plus import chercher_partout
        sc, v = page("Rechercher partout", "Sélection XIII, Flathub, Debian, AppImage et GitHub en une seule recherche", "search")
        e = Gtk.SearchEntry(text=q, placeholder_text="ex. montage vidéo, VLC, Teams, NDI, timecode…"); v.append(e)
        zone = boite(True, 10); v.append(zone)
        def go(*_):
            qq = e.get_text().strip()
            if not qq: return
            vider(zone); zone.append(label("Recherche dans cinq sources…", "attenue"))
            def fin(R):
                vider(zone)
                if isinstance(R, Exception) or not R: zone.append(label("Aucun résultat (connexion Internet ?).", "attenue")); return
                for origine, L in R:
                    zone.append(label("%s · %d" % (origine, len(L)), "section"))
                    g = Gtk.FlowBox(max_children_per_line=2, min_children_per_line=1, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True)
                    for x in L: g.append(self.carte(x["cle"], x["nom"], x["desc"], x["src"], x["cmd"], x["ic"], x.get("popularite")))
                    zone.append(g)
            S.en_fond(chercher_partout, fin, qq, CATALOGUE)
        e.connect("activate", go); self.remplacer("partout", sc); e.grab_focus()
        if q: go()

    def fiche(self, nom, desc, src, cmd, ic):
        from .logiciels_plus import fiche, image_locale
        d = Gtk.Window(transient_for=self.win, modal=True, title=nom, default_width=760, default_height=640)
        sc, v = page(nom, desc, ic); d.set_child(sc)
        info = boite(True, 6); v.append(info); info.append(label("Lecture de la fiche…", "attenue"))
        caps = boite(False, 10); csc = Gtk.ScrolledWindow(vscrollbar_policy=Gtk.PolicyType.NEVER); csc.set_child(caps); csc.set_size_request(-1, 0); v.append(csc)
        v.append(self.carte(nom.lower(), nom, desc, src, cmd, ic))
        def fin(F):
            vider(info)
            if isinstance(F, Exception): info.append(label(str(F), "attenue")); return
            lignes = [("Version", F.get("version")), ("Taille installée", F.get("taille")), ("Téléchargement", F.get("telechargement")), ("Popularité", F.get("popularite")),
                      ("Licence", F.get("licence")), ("Site", F.get("site"))]
            for k, val in lignes:
                if val:
                    r = boite(False, 10); r.append(label(k, "attenue", "petit")); r.append(label(str(val), "petit", selectable=True, hexpand=True, xalign=1, ellipsize=True)); info.append(r)
            if F.get("description"): info.append(label(F["description"][:2000], wrap=True, margin_top=8))
            if not any(v_ for _, v_ in lignes) and not F.get("description"): info.append(label("Pas d'informations supplémentaires.", "attenue"))
            for u in F.get("captures", []):
                S.en_fond(image_locale, lambda p: (caps.append(vignette(p, 420, 236)), csc.set_size_request(-1, 250)) if isinstance(p, str) else None, u)
        S.en_fond(fiche, fin, src); d.present()

    def p_packs(self, choisi=None):
        from .logiciels_plus import PACKS
        sc, v = page("Packs métiers", "Tout le lot d'applications d'un métier en un clic (ce qui est déjà installé est sauté)", "package")
        for k, nom, ic, desc, L, note in PACKS:
            c = boite(True, 8, "carte", margin_bottom=4)
            h = boite(False, 12); h.append(ico(ic, 30, "c")); t = boite(True, 0, hexpand=True); t.append(label(nom, "gras")); t.append(label(desc, "petit", "attenue")); h.append(t)
            X = [x for x in tous() if x[0] in L]
            etat = label("", "petit", "attenue", wrap=True); pb = Gtk.ProgressBar(visible=False)
            def tout(X=X, etat=etat, pb=pb):
                def fond():
                    manq = [x for x in X if not installe(x[3])]; err = []
                    for n, x in enumerate(manq):
                        GLib.idle_add(lambda n=n, x=x: (pb.set_visible(True), pb.set_fraction(n / max(1, len(manq))), etat.set_text("Installation de %s (%d / %d)…" % (x[1], n + 1, len(manq))), False)[-1])
                        try: installer(x[3], lambda t_: None)
                        except Exception as e_: err.append(x[1])
                    return manq, err
                S.en_fond(fond, lambda r: (pb.set_fraction(1), etat.set_text(("Rien à installer : tout est déjà là ✓" if not r[0] else
                                                                            ("Installé ✓" if not r[1] else "Terminé, sauf : " + ", ".join(r[1]))) if isinstance(r, tuple) else "Échec : %s. Réessayez ; si ça persiste, lancez Diagnostic." % r)))
            h.append(bouton("Tout installer", "download", "fantome", rappel=tout)); c.append(h)
            c.append(label(" · ".join(x[1] for x in X), "petit", wrap=True))
            if note: c.append(label(note, "petit", "attenue", wrap=True))
            c.append(pb); c.append(etat); v.append(c)
            if k == choisi: GLib.idle_add(lambda c=c: (c.grab_focus(), False)[1])
        self.remplacer("packs", sc)

    def remplacer(self, cle, w):
        v = self.volet.pile.get_child_by_name(cle)
        if v: self.volet.pile.remove(v)
        self.volet.pile.add_named(w, cle); self.volet.pile.set_visible_child_name(cle)

    def p_cat(self, cat, cle):
        sc, v = page(cat, None, None)
        g = Gtk.FlowBox(max_children_per_line=2, min_children_per_line=1, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True)
        for x in CATALOGUE[cat]: g.append(self.carte(*x))
        v.append(g); self.remplacer(cle, sc)

    def carte(self, k, nom, desc, src, cmd, ic, popularite=None):
        c = boite(True, 6, "carte", "logiciel")
        h = boite(False, 10); h.append(ico(ic, 26, "c")); col = boite(True, 0, hexpand=True)
        bn = Gtk.Button(); bn.add_css_class("plat"); bn.add_css_class("lien-fiche"); bn.set_child(label(nom, "gras")); bn.set_halign(Gtk.Align.START)
        bn.set_tooltip_text("Fiche détaillée : captures, taille, version")
        if not src.startswith(("web:", "inclus")) and src not in ("steam", "companion", "plexserver"): bn.connect("clicked", lambda *_: self.fiche(nom, desc, src, cmd, ic))
        col.append(bn)
        orig = {"apt": "Debian", "flatpak": "Flathub", "github": "GitHub", "web": "Site web", "deb": "Éditeur", "inclus": "OS XIII", "plexserver": "Plex", "steam": "Valve", "companion": "Bitfocus", "satellite": "Bitfocus", "droidcam": "GitHub", "conteneur": "Conteneur"}.get(src.split(":")[0], "OS XIII")
        col.append(label(orig + (" · %s installations ce mois-ci" % format(popularite, ",").replace(",", " ") if isinstance(popularite, int) and src.startswith("flatpak") else
                                 " · ★ %s" % popularite if isinstance(popularite, int) else ""), "petit", "attenue")); h.append(col)
        zone = boite(False, 6, valign=Gtk.Align.CENTER); h.append(zone); c.append(h)
        c.append(label(desc, "petit", wrap=True))
        etat = label("", "petit", "attenue", wrap=True); c.append(etat)
        def maj(ok):
            vider(zone)
            if src.startswith("web:") or src == "inclus":
                zone.append(bouton("Ouvrir", None, "fantome", rappel=lambda: lancer(src, cmd))); return
            if ok:
                zone.append(bouton("Ouvrir", None, "fantome", rappel=lambda: lancer(src, cmd)))
                zone.append(bouton(None, "trash-2", "plat", tip="Retirer", rappel=lambda: S.en_fond(lambda: retirer(src), lambda r: S.en_fond(lambda: installe(src), maj))))
            else:
                zone.append(bouton("Installer", "download", "fantome", rappel=go))
        def go():
            vider(zone); zone.append(Gtk.Spinner(spinning=True))
            S.en_fond(lambda: installer(src, lambda t: GLib.idle_add(lambda: (etat.set_text(t), False)[1])),
                      lambda r: (etat.set_text(("Échec : %s. Réessayez ; si ça persiste, lancez Diagnostic." % r) if isinstance(r, Exception) else "Installé ✓"), S.en_fond(lambda: installe(src), maj)))
        S.en_fond(lambda: installe(src), maj)
        return c

    def p_flathub(self):
        sc, v = page("Rechercher sur Flathub", "Toute la logithèque Linux : plus de 3 000 applications", "search")
        e = Gtk.SearchEntry(placeholder_text="ex. montage vidéo, VLC, Steam, Teams…"); v.append(e)
        zone = boite(True, 8); v.append(zone)
        def go(*_):
            q = e.get_text().strip()
            if not q: return
            vider(zone); zone.append(label("Recherche…", "attenue"))
            def cherche():
                # 1. API de Flathub (plusieurs formes selon les versions de l'API) ; 2. recherche locale de flatpak
                for corps in ({"query": q}, {"query": q, "filters": []}):
                    try:
                        req = urllib.request.Request("https://flathub.org/api/v2/search", data=json.dumps(corps).encode(),
                                                     headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": "OS-XIII"})
                        H = json.load(urllib.request.urlopen(req, timeout=20)).get("hits", [])
                        if H: return H[:30]
                    except Exception:
                        pass
                subprocess.run(["flatpak", "remote-add", "--user", "--if-not-exists", "flathub", "https://dl.flathub.org/repo/flathub.flatpakrepo"], capture_output=True)
                r = subprocess.run(["flatpak", "search", "--columns=application,name,description", q], capture_output=True, text=True, timeout=120)
                H = []
                for l in r.stdout.splitlines():
                    c = l.split("\t")
                    if len(c) >= 2 and "." in c[0]: H.append({"app_id": c[0], "name": c[1], "summary": c[2] if len(c) > 2 else ""})
                return H[:30]
            def fin(H):
                vider(zone)
                if isinstance(H, Exception) or not H: zone.append(label("Aucun résultat (connexion Internet ?).", "attenue")); return
                g = Gtk.FlowBox(max_children_per_line=2, min_children_per_line=1, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True)
                for h in H:
                    g.append(self.carte(h["app_id"], h.get("name", h["app_id"]), (h.get("summary") or "")[:160], "flatpak:" + h["app_id"], None, "package"))
                zone.append(g)
            S.en_fond(cherche, fin)
        e.connect("activate", go); self.remplacer("flathub", sc); e.grab_focus()

    def p_maj(self):
        from .logiciels_plus import a_mettre_a_jour, tout_mettre_a_jour
        from . import config
        sc, v = page("Mises à jour", "Système (Debian), applications Flathub et logiciels GitHub, au même endroit", "refresh-cw")
        zone = boite(True, 6); v.append(zone); zone.append(label("Recherche des mises à jour…", "attenue"))
        etat = label("", "attenue", wrap=True); pb = Gtk.ProgressBar(visible=False)
        def rendu(R):
            vider(zone)
            if isinstance(R, Exception): zone.append(label(str(R), "attenue")); return
            n = sum(len(x) for x in R.values())
            for k, nom, ic in (("systeme", "Système (paquets Debian)", "monitor"), ("flatpak", "Applications Flathub", "package"), ("github", "Logiciels GitHub", "github" if os.path.exists("/usr/share/xiii/lucide/github.svg") else "package")):
                L = R.get(k) or []
                detail = ", ".join((x if isinstance(x, str) else "%s → %s" % (x[0].split("/")[1], x[2])) for x in L[:6]) + (" et %d autres" % (len(L) - 6) if len(L) > 6 else "")
                r = boite(False, 10, "reglage"); r.append(ico(ic, 20, "c")); t = boite(True, 0, hexpand=True); t.append(label(nom, "gras"))
                t.append(label(("%d à mettre à jour : %s" % (len(L), detail)) if L else "À jour ✓", "petit", "attenue", wrap=True)); r.append(t); zone.append(r)
            zone.append(label(("%d mise%s à jour disponible%s." % (n, "s" if n > 1 else "", "s" if n > 1 else "")) if n else "Tout est à jour.", "gras", margin_top=8))
        S.en_fond(a_mettre_a_jour, rendu)
        def tout():
            pb.set_visible(True); pb.pulse()
            src = GLib.timeout_add(150, lambda: (pb.pulse(), True)[1])
            S.en_fond(lambda: tout_mettre_a_jour(lambda t: GLib.idle_add(lambda: (etat.set_text(t), False)[1])),
                      lambda E: (GLib.source_remove(src), pb.set_fraction(1), etat.set_text("Terminé ✓" if E == [] else "Terminé, avec des erreurs : %s" % (", ".join(E) if isinstance(E, list) else E)),
                                 S.en_fond(a_mettre_a_jour, rendu)))
        v.append(bouton("Tout mettre à jour maintenant", "refresh-cw", "pilule", rappel=tout)); v.append(pb); v.append(etat)
        v.append(label("La nuit", "section"))
        c = config.charger()
        r = boite(False, 10, "reglage"); t = boite(True, 0, hexpand=True); t.append(label("Mettre à jour automatiquement la nuit", "gras"))
        t.append(label("Vers 3 h si l'ordinateur est allumé (sinon au démarrage suivant) : système, Flathub et GitHub. Jamais pendant un tournage (mode Tournage).", "petit", "attenue", wrap=True)); r.append(t)
        def nuit(on):
            config.modifier(maj_nuit=on)
            S.en_fond(lambda: subprocess.run(["pkexec", "sh", "-c", ("touch" if on else "rm -f") + " /etc/xiii/maj-nuit"]).returncode, lambda rc: etat.set_text(("Mises à jour de nuit activées ✓" if on else "Mises à jour de nuit désactivées") if rc == 0 else "Réglage annulé"))
        r.append(interrupteur(c.get("maj_nuit", False), nuit)); v.append(r)
        try:
            d = json.load(open(os.path.expanduser("~/.local/share/xiii/maj-apps.json")))
            v.append(label("Dernière mise à jour des applications : %s%s" % (d["date"], (" (erreurs : %s)" % ", ".join(d["erreurs"])) if d.get("erreurs") else " ✓"), "petit", "attenue"))
        except Exception: pass
        v.append(bouton("Logiciels installés depuis GitHub", "package", "fantome", rappel=lambda: S.detacher("xiii-store-github")))
        self.remplacer("maj", sc)

def main():
    sys.exit(Centre().run(sys.argv))
