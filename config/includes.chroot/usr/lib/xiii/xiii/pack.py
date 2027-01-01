# OS XIII — Pack conseillé : les logiciels libres choisis par Matthieu Lamotte, présents dans le menu dès l'installation
# (nom, icône, description) mais téléchargés seulement au premier lancement : l'ISO reste légère, rien n'est installé
# pour rien. Au premier clic : téléchargement et installation (paquet Debian, Flathub ou GitHub), puis l'appli s'ouvre ;
# ensuite elle s'ouvre directement.
#   xiii-pack CLÉ            ouvrir (et installer au premier lancement)
#   xiii-pack --icones DIR   (construction de l'ISO) icônes du pack dans DIR/hicolor
# Application développée par Matthieu Lamotte.
import os, sys, glob, shutil, threading

# clé, nom, description, source (comme le Centre de logiciels), commande après installation, catégories du menu,
# noms d'icône à chercher dans les thèmes installés (Papirus…), couleur et pictogramme Lucide si aucune icône n'existe
PACK = [
    ("obs", "OBS Studio", "Enregistrement et diffusion en direct", "apt:obs-studio", "obs", "AudioVideo;Recorder;",
     ["com.obsproject.Studio", "obs", "obs-studio"], "#302e31", "radio"),
    ("shotcut", "Shotcut", "Montage vidéo simple et léger", "apt:shotcut", "shotcut", "AudioVideo;Video;",
     ["org.shotcut.Shotcut", "shotcut"], "#2e6db4", "film"),
    ("kdenlive", "Kdenlive", "Montage vidéo complet", "apt:kdenlive", "kdenlive", "AudioVideo;Video;",
     ["org.kde.kdenlive", "kdenlive"], "#1d99f3", "film"),
    ("audacity", "Audacity", "Montage et nettoyage audio", "apt:audacity", "audacity", "AudioVideo;Audio;",
     ["audacity", "org.audacityteam.Audacity"], "#0000cc", "audio-lines"),
    ("handbrake", "HandBrake", "Conversion et compression vidéo", "apt:handbrake", "ghb", "AudioVideo;Video;",
     ["fr.handbrake.ghb", "handbrake", "ghb"], "#d8553b", "file-video"),
    ("losslesscut", "LosslessCut", "Couper et assembler des vidéos sans perte ni réencodage", "flatpak:no.mifi.losslesscut", None, "AudioVideo;Video;",
     ["no.mifi.losslesscut", "losslesscut"], "#2b2b2b", "scissors"),
    ("subtitleedit", "Subtitle Edit", "Créer, synchroniser et traduire des sous-titres", "github:SubtitleEdit/subtitleedit", None, "AudioVideo;Video;",
     ["subtitleedit", "subtitle-edit", "subtitleeditor"], "#4a90d9", "captions"),
    ("companion", "Bitfocus Companion", "Stream Deck et boutons de régie (ATEM, vMix, OBS…)", "companion", "xiii-blackmagic", "AudioVideo;",
     ["companion", "bitfocus-companion"], "#d50215", "layout-grid"),
    ("fondobs", "Fond virtuel pour OBS", "Retirer ou flouter l'arrière-plan dans OBS, sans fond vert", "deb:https://github.com/royshil/obs-backgroundremoval/releases/download/1.3.7/obs-backgroundremoval-1.3.7-x86_64-linux-gnu.deb|obs-backgroundremoval", "obs", "AudioVideo;",
     ["obs-backgroundremoval"], "#3b6ea5", "person-standing"),
    ("droidcam", "DroidCam", "iPhone ou Android en webcam, par le Wi-Fi ou le câble (appli DroidCam sur le téléphone)", "droidcam", "droidcam -dev=/dev/video42", "AudioVideo;Video;",
     ["droidcam"], "#4caf50", "webcam"),
    ("distroav", "NDI pour OBS (DistroAV)", "Sources et sorties NDI dans OBS Studio", "github:DistroAV/DistroAV", "obs", "AudioVideo;",
     ["distroav", "ndi"], "#6b2bd9", "cast"),
    ("sunshine", "Sunshine", "Diffuser ce PC vers Moonlight (jeux, bureau à distance)", "github:LizardByte/Sunshine", "sunshine", "Network;RemoteAccess;",
     ["sunshine", "dev.lizardbyte.app.Sunshine"], "#f4a71d", "sun"),
    ("rustdesk", "RustDesk", "Assistance et bureau à distance par Internet (comme TeamViewer)", "flatpak:com.rustdesk.RustDesk", None, "Network;RemoteAccess;",
     ["com.rustdesk.RustDesk", "rustdesk"], "#024eff", "life-buoy"),
    ("lanmouse", "Lan Mouse", "Une souris et un clavier pour plusieurs ordinateurs (Windows, macOS, Linux), par le réseau", "github:feschber/lan-mouse", None, "Network;Utility;",
     ["de.feschber.LanMouse", "lan-mouse"], "#3b82f6", "mouse-pointer-2"),
    ("localsend", "LocalSend", "Envoyer des fichiers entre téléphones et PC du même réseau", "github:localsend/localsend", "localsend_app", "Network;FileTransfer;",
     ["localsend", "org.localsend.localsend_app", "localsend_app"], "#008080", "share-2"),
    ("ventoy", "Ventoy", "Clé USB qui démarre plusieurs ISO (Windows, Linux…)", "github:ventoy/Ventoy", None, "System;Utility;",
     ["ventoy"], "#2b8a3e", "usb"),
    ("etcher", "balenaEtcher", "Écrire une image ISO sur une clé USB ou une carte SD", "github:balena-io/etcher", "balena-etcher", "System;Utility;",
     ["balena-etcher", "balena-etcher-electron", "etcher"], "#4d5057", "hard-drive-download"),
    ("rclone", "rclone", "Clouds et NAS montés comme des dossiers (dans Lecteurs réseau)", "apt:rclone", "xiii-lecteurs", "Network;Utility;",
     ["rclone", "rclone-browser"], "#3f79ad", "cloud"),
    ("xournalpp", "Xournal++", "Annoter, dessiner et signer des PDF au stylet ou à la souris", "apt:xournalpp", "xournalpp", "Office;Graphics;",
     ["com.github.xournalpp.xournalpp", "xournalpp"], "#3d6dd8", "pen-tool"),
    ("paperbat", "Paperbat", "Modifier un PDF pour de vrai : textes, images, pages, signature, OCR, export Word, sans Internet", "github:TargetZero1/paperbat", "paperbat-desktop", "Office;",
     ["paperbat-desktop", "paperbat"], "#d3194c", "file-pen"),
    ("plugged", "Plugged", "Inspecteur de matériel complet : plan de la carte mère, santé des disques, journal (demande Vulkan). L'essentiel est déjà dans Santé du PC › Branchements", "github:TriptoAfsin/plugged", "plugged", "System;",
     ["dev.t21.Plugged", "plugged"], "#3a6df0", "plug"),
    ("rnote", "Rnote", "Tableau blanc infini : notes manuscrites, formes, schémas, images (stylet ou souris)", "flatpak:com.github.flxzt.rnote", None, "Office;Graphics;",
     ["com.github.flxzt.rnote", "rnote"], "#2e7d6b", "presentation"),
    ("czkawka", "Czkawka", "Trouver les doublons, fichiers vides et photos semblables", "flatpak:com.github.qarmin.czkawka", None, "Utility;",
     ["com.github.qarmin.czkawka", "czkawka"], "#e26d1c", "copy"),
    ("upscayl", "Upscayl", "Agrandir et nettoyer des images par IA, hors ligne", "flatpak:org.upscayl.Upscayl", None, "Graphics;",
     ["org.upscayl.Upscayl", "upscayl"], "#6f3cff", "image-up"),
    ("thunderbird", "Thunderbird", "Courriel, agenda et contacts", "apt:thunderbird thunderbird-l10n-fr", "thunderbird", "Network;Email;",
     ["thunderbird", "org.mozilla.Thunderbird"], "#0a84ff", "mail"),
    ("gyroflow", "Gyroflow", "Stabiliser les rushes avec les données gyroscopiques de la caméra", "github:gyroflow/gyroflow", None, "AudioVideo;Video;",
     ["xyz.gyroflow", "gyroflow"], "#1c9bd7", "move-3d"),
    ("buzz", "Buzz (Whisper)", "Transcrire et sous-titrer audio et vidéo, hors ligne (Whisper)", "flatpak:io.github.chidiwilliams.Buzz", None, "AudioVideo;Audio;",
     ["io.github.chidiwilliams.Buzz", "buzz"], "#4b3f9e", "captions"),
    ("syncthing", "Syncthing", "Synchroniser rushes et projets entre vos PC, sans cloud", "apt:syncthing", "xiii-syncthing", "Network;FileTransfer;",
     ["syncthing", "syncthing-gtk"], "#0891d1", "refresh-cw"),
    ("natron", "Natron", "Compositing et effets visuels (nœuds, comme Nuke)", "flatpak:fr.natron.Natron", None, "AudioVideo;Graphics;",
     ["fr.natron.Natron", "natron"], "#3b3b3b", "layers"),
    ("paperless", "Paperless-ngx", "Archiver devis, factures et contrats avec recherche dans le texte (OCR)", "conteneur:paperless", None, "Office;",
     ["paperless-ngx", "paperless"], "#17541f", "archive"),
    ("immich", "Immich", "Photothèque auto-hébergée (comme Google Photos) : photos de plateau, téléphones", "conteneur:immich", None, "Graphics;Photography;",
     ["immich"], "#4250af", "images"),
    ("solidcraft", "SolidCraft", "CAO 3D paramétrique (comme Fusion 360) ; l'IA peut modéliser avec vous", "github:tangency-labs/solidcraft", None, "Graphics;Engineering;",
     ["solidcraft"], "#2563eb", "box"),
    ("blender", "Blender", "3D, animation, effets visuels, montage", "flatpak:org.blender.Blender", None, "Graphics;3DGraphics;",
     ["org.blender.Blender", "blender"], "#e87d0d", "box"),
    ("krita", "Krita", "Peinture numérique, illustration, storyboard", "flatpak:org.kde.krita", None, "Graphics;",
     ["org.kde.krita", "krita"], "#3babff", "brush"),
    ("inkscape", "Inkscape", "Dessin vectoriel : logos, affiches, schémas", "flatpak:org.inkscape.Inkscape", None, "Graphics;",
     ["org.inkscape.Inkscape", "inkscape"], "#000000", "pen-tool"),
    ("gimp", "GIMP", "Retouche photo avancée", "flatpak:org.gimp.GIMP", None, "Graphics;",
     ["org.gimp.GIMP", "gimp"], "#5c5543", "image"),
    ("darktable", "darktable", "Développement des photos RAW", "flatpak:org.darktable.Darktable", None, "Graphics;Photography;",
     ["org.darktable.Darktable", "darktable"], "#3c3c3c", "aperture"),
    ("freecad", "FreeCAD", "Modélisation 3D technique, décors, pièces", "flatpak:org.freecad.FreeCAD", None, "Graphics;Engineering;",
     ["org.freecad.FreeCAD", "freecad"], "#cb333b", "drafting-compass"),
    ("godot", "Godot", "Créer des jeux 2D et 3D", "flatpak:org.godotengine.Godot", None, "Development;Game;",
     ["org.godotengine.Godot", "godot"], "#478cbf", "gamepad-2"),
    ("synfig", "Synfig", "Animation 2D vectorielle", "flatpak:org.synfig.SynfigStudio", None, "Graphics;",
     ["org.synfig.SynfigStudio", "synfig"], "#4f6bed", "pen-line"),
    ("canvix", "Design XIII (Canvix)", "Visuels, affiches, posts, présentations ; Claude, Gemini ou ChatGPT créent et modifient avec vous", "conteneur:canvix", None, "Graphics;",
     ["canvix"], "#7d2ae8", "pen-tool"),
    ("stirling", "Stirling PDF", "Boîte à outils PDF : fusionner, découper, OCR, compresser, signer, convertir", "conteneur:stirling", None, "Office;",
     ["stirling-pdf", "stirlingpdf"], "#c62828", "file-stack"),
    ("pihole", "Pi-hole", "Bloqueur de pubs et de pisteurs pour tout le réseau de la maison", "conteneur:pihole", None, "Network;",
     ["pi-hole", "pihole"], "#96060c", "shield-ban"),
    ("chatwoot", "Chatwoot", "Messagerie clients : site, WhatsApp, Instagram et e-mail dans une seule boîte", "conteneur:chatwoot", None, "Network;Office;",
     ["chatwoot"], "#1f93ff", "messages-square"),
    ("voicestudio", "VoiceStudio", "Clonage de voix, doublage vidéo, dictée, livres audio — en local", "github:debpalash/VoiceStudio", None, "AudioVideo;Audio;",
     ["voicestudio", "omnivoice-studio"], "#7c3aed", "audio-waveform"),
    ("dyad", "Dyad", "Créer des applications avec l'IA, en local (alternative libre à Lovable / Bolt)", "github:dyad-sh/dyad", None, "Development;",
     ["dyad"], "#111827", "wand-sparkles"),
    ("mumble", "Intercom XIII (Mumble)", "Intercom de plateau : canaux régie, cadreurs, son ; casques et talkies sur le réseau", "apt:mumble mumble-server", "mumble", "AudioVideo;Network;",
     ["mumble", "info.mumble.Mumble"], "#2b7bb9", "headset"),
    ("ola", "DMX (Open Lighting)", "Piloter les projecteurs en DMX, Art-Net, sACN ; interface web", "apt:ola", "xiii-service-web olad http://127.0.0.1:9090", "AudioVideo;",
     ["ola"], "#d97706", "lamp-ceiling"),
    ("qlcplus", "QLC+", "Console lumière DMX (scènes, chasers, pupitre)", "apt:qlcplus", "qlcplus", "AudioVideo;",
     ["qlcplus"], "#2f5fa7", "lightbulb"),
    ("ardour", "Ardour", "Enregistrement et mixage multipiste du son de captation", "apt:ardour", "ardour", "AudioVideo;Audio;",
     ["ardour", "ardour8"], "#c0392b", "audio-lines"),
    ("satellite", "Companion Satellite", "Boutons Stream Deck à distance (tablette, autre PC) reliés à Companion", "satellite", None, "AudioVideo;",
     ["companion-satellite", "companion"], "#d50215", "layout-grid"),
    ("mediamtx", "Serveur de flux (MediaMTX)", "Recevoir et renvoyer des flux SRT, RTMP, WebRTC pour le direct", "github:bluenviron/mediamtx", "xiii-service-web mediamtx http://127.0.0.1:9997/v3/paths/list", "AudioVideo;Network;",
     ["mediamtx"], "#0f766e", "radio-tower"),
    ("flameshot", "Flameshot", "Capture avec annotations (flèches, flou, texte)", "apt:flameshot", "flameshot gui", "Graphics;",
     ["flameshot", "org.flameshot.Flameshot"], "#c62f3a", "scan"),
    ("bleachbit", "BleachBit", "Nettoyer caches, historiques et fichiers temporaires", "apt:bleachbit", "bleachbit", "System;",
     ["bleachbit", "org.bleachbit.BleachBit"], "#c2410c", "brush-cleaning"),
    ("missioncenter", "Mission Center", "Moniteur système détaillé : processeur, carte graphique, disques, réseau", "flatpak:io.missioncenter.MissionCenter", None, "System;Monitor;",
     ["io.missioncenter.MissionCenter"], "#1e40af", "activity"),
    ("keepassxc", "KeePassXC", "Mots de passe KeePass avec extension navigateur (même fichier que Mots de passe)", "apt:keepassxc", "keepassxc", "Utility;Security;",
     ["keepassxc", "org.keepassxc.KeePassXC"], "#4f8a3a", "key-round"),
    ("bitwarden", "Bitwarden", "Gestionnaire de mots de passe synchronisé", "flatpak:com.bitwarden.desktop", None, "Utility;Security;",
     ["com.bitwarden.desktop", "bitwarden"], "#175ddc", "shield-check"),
    ("onlyoffice", "ONLYOFFICE", "Documents, tableurs, présentations compatibles Word / Excel / PowerPoint", "flatpak:org.onlyoffice.desktopeditors", None, "Office;",
     ["org.onlyoffice.desktopeditors", "onlyoffice-desktopeditors"], "#ff6f3d", "file-text"),
    ("joplin", "Joplin", "Notes synchronisées (OneDrive, Nextcloud…), Markdown", "flatpak:net.cozic.joplin_desktop", None, "Office;",
     ["net.cozic.joplin_desktop", "joplin"], "#1071d3", "notebook-pen"),
    ("kopia", "Kopia", "Sauvegardes chiffrées avec interface (disque, NAS, cloud)", "github:kopia/kopia", None, "System;",
     ["kopia-ui", "kopia"], "#2c3e50", "database-backup"),
    ("warpinator", "Warpinator", "Transferts entre PC Linux du réseau", "flatpak:org.x.Warpinator", None, "Network;FileTransfer;",
     ["warpinator", "org.x.Warpinator"], "#3a7d44", "send"),
    ("pinta", "Pinta", "Retouche rapide (calques, recadrage, effets), comme Paint.NET", "flatpak:com.github.PintaProject.Pinta", None, "Graphics;",
     ["com.github.PintaProject.Pinta", "pinta"], "#5b3c88", "paintbrush"),
    ("boxes", "GNOME Boxes", "Machines virtuelles simples (Linux, Windows)", "flatpak:org.gnome.Boxes", None, "System;",
     ["org.gnome.Boxes", "gnome-boxes"], "#c64600", "monitor"),
    ("gimagereader", "gImageReader", "Texte des documents scannés et PDF (OCR)", "apt:gimagereader", "gimagereader-gtk", "Office;Graphics;",
     ["gimagereader", "gimagereader-gtk"], "#305060", "scan-text"),
    ("aegisub", "Aegisub", "Sous-titres soignés : calage sur la forme d'onde, styles, karaoké", "flatpak:org.aegisub.Aegisub", None, "AudioVideo;Video;",
     ["org.aegisub.Aegisub", "aegisub"], "#c0392b", "captions"),
    ("qpwgraph", "qpwgraph", "Câbler le son à la souris : quel logiciel entre dans quel autre", "apt:qpwgraph", "qpwgraph", "AudioVideo;Audio;",
     ["org.rncbc.qpwgraph", "qpwgraph"], "#5b6ee1", "cable"),
    ("easyeffects", "EasyEffects", "Égaliseur, compresseur et réduction de bruit sur tout le son du PC", "apt:easyeffects", "easyeffects", "AudioVideo;Audio;",
     ["com.github.wwmm.easyeffects", "easyeffects"], "#7b61c9", "sliders-vertical"),
    ("digikam", "digiKam", "Ranger des milliers de photos : visages, étiquettes, notes, lieux", "apt:digikam", "digikam", "Graphics;Photography;",
     ["digikam", "org.kde.digikam"], "#2a7ab8", "images"),
    ("orcaslicer", "OrcaSlicer", "Préparer les impressions 3D (Bambu Lab, Prusa, Creality, Klipper…)", "flatpak:com.orcaslicer.OrcaSlicer", None, "Graphics;Engineering;",
     ["com.orcaslicer.OrcaSlicer", "OrcaSlicer", "orcaslicer"], "#009688", "printer"),
    ("excalidraw", "Excalidraw", "Schémas et plans dessinés à main levée, sur ce PC", "conteneur:excalidraw", None, "Graphics;Office;",
     ["excalidraw"], "#6965db", "pencil-ruler"),
    ("appflowy", "AppFlowy", "Notes, bases et tableaux façon Notion, gardés sur ce PC", "flatpak:io.appflowy.AppFlowy", None, "Office;",
     ["io.appflowy.AppFlowy", "appflowy"], "#8427e0", "layout-list"),
    ("calibre", "Calibre", "Bibliothèque de livres numériques, conversion et envoi vers une liseuse", "apt:calibre", "calibre", "Office;",
     ["calibre-gui", "calibre"], "#8b5a2b", "library"),
    ("kando", "Kando", "Menu en cercle sous la souris pour lancer applis et raccourcis (Super + Alt + Espace)", "flatpak:menu.kando.Kando", None, "Utility;",
     ["menu.kando.Kando", "kando"], "#e0662f", "circle-dot-dashed"),
    ("openwebui", "Open WebUI et Ollama", "Discuter avec des modèles d'IA libres dans le navigateur, tout reste sur ce PC", "conteneur:openwebui", None, "Office;Network;",
     ["open-webui", "openwebui"], "#111111", "bot-message-square"),
    ("jellyfin", "Jellyfin", "Vos films, rushes et musiques sur la télé, le téléphone et les autres PC de la maison", "conteneur:jellyfin", None, "AudioVideo;Video;",
     ["jellyfin", "org.jellyfin.JellyfinServer"], "#00a4dc", "monitor-play"),
    ("heroic", "Heroic", "Jeux Epic Games, GOG et Amazon", "flatpak:com.heroicgameslauncher.hgl", None, "Game;",
     ["com.heroicgameslauncher.hgl", "heroic"], "#1f2933", "gamepad-2"),
    ("pcsx2", "PCSX2", "Émulateur PlayStation 2", "flatpak:net.pcsx2.PCSX2", None, "Game;Emulator;",
     ["net.pcsx2.PCSX2", "pcsx2", "PCSX2"], "#0051a8", "gamepad-2"),
    ("ppsspp", "PPSSPP", "Émulateur PSP", "flatpak:org.ppsspp.PPSSPP", None, "Game;Emulator;",
     ["org.ppsspp.PPSSPP", "ppsspp"], "#3b88c3", "gamepad"),
    ("ryujinx", "Ryujinx (Ryubing)", "Émulateur Nintendo Switch", "flatpak:io.github.ryubing.Ryujinx", None, "Game;Emulator;",
     ["io.github.ryubing.Ryujinx", "org.ryujinx.Ryujinx", "ryujinx"], "#c4252d", "gamepad-2"),
]
PAR_CLE = {p[0]: p for p in PACK}
CACHES = os.path.expanduser("~/.local/share/applications")


def nom_desktop(cle):
    return "xiii-pack-%s.desktop" % cle


# --------------------------------------------------------------------------------------------- construction de l'ISO
def icones(racine="/usr/share/icons", dest="/usr/share/icons/hicolor", apps="/usr/share/applications"):
    """Icône de chaque logiciel du pack (prise dans les thèmes installés, sinon dessinée) + son raccourci de menu."""
    from . import icones_perso as IP
    os.makedirs(os.path.join(dest, "scalable", "apps"), exist_ok=True)
    for cle, nom, desc, src, cmd, cats, noms, coul, glyphe in PACK:
        trouve = None
        for n in noms:
            for th in ["Papirus", "hicolor", "Adwaita"] + sorted(os.listdir(racine)):
                for sz in ("scalable", "512x512", "256x256", "128x128", "96x96", "64x64", "48x48"):
                    for ext in ("svg", "png"):
                        for sous in ("apps", ""):
                            p = os.path.join(racine, th, sz, sous, "%s.%s" % (n, ext)) if sous else None
                            if p and os.path.exists(p): trouve = p; break
                        if trouve: break
                    if trouve: break
                if trouve: break
            if trouve: break
        if trouve:
            ext = trouve.rsplit(".", 1)[1]
            d = os.path.join(dest, "scalable" if ext == "svg" else "256x256", "apps"); os.makedirs(d, exist_ok=True)
            shutil.copy(os.path.realpath(trouve), os.path.join(d, "xiii-pack-%s.%s" % (cle, ext)))
        else:
            svg = IP.dessiner("lucide", glyphe, "#ffffff", 2, "degrade", coul) or IP.dessiner("lucide", "package", "#ffffff", 2, "degrade", coul)
            open(os.path.join(dest, "scalable", "apps", "xiii-pack-%s.svg" % cle), "w").write(svg)
        open(os.path.join(apps, nom_desktop(cle)), "w").write(
            "[Desktop Entry]\nType=Application\nName=%s\nComment=%s — téléchargé au premier lancement (pack conseillé XIII)\n"
            "Exec=xiii-pack %s %%U\nIcon=xiii-pack-%s\nCategories=%s\nKeywords=%s;pack;xiii;\nX-XIII-Pack=%s\nTerminal=false\n"
            % (nom, desc, cle, cle, cats, nom.lower(), src))
        print(cle, "→", trouve or "icône dessinée")


# --------------------------------------------------------------------------------------------- premier lancement
def masquer_raccourci(cle):
    """Une fois installé, l'appli a son propre raccourci : celui du pack disparaît du menu (pas de doublon)."""
    os.makedirs(CACHES, exist_ok=True)
    src = os.path.join("/usr/share/applications", nom_desktop(cle))
    try: txt = open(src).read()
    except OSError: return
    open(os.path.join(CACHES, nom_desktop(cle)), "w").write(txt.rstrip("\n") + "\nNoDisplay=true\n")


def ouvrir(cle, fichiers=()):
    from . import logiciels as L
    x = PAR_CLE.get(cle)
    if not x: print("logiciel inconnu :", cle); return 2
    _, nom, desc, src, cmd, *_r = x
    if L.installe(src):
        masquer_raccourci(cle); lancer(src, cmd, fichiers); return 0
    return fenetre(x, fichiers)


def lancer(src, cmd, fichiers=()):
    from . import logiciels as L, systeme as S
    t, _, v = src.partition(":")
    if t == "github" and not cmd:
        from .store_github import suivi
        e = suivi().get(v) or {}
        if e.get("lanceur") and os.path.exists(e["lanceur"]):
            S.detacher(["gtk-launch", os.path.basename(e["lanceur"])] + list(fichiers)); return
        if e.get("flatpak_id"):
            S.detacher(["flatpak", "run", e["flatpak_id"]] + list(fichiers)); return
    if t == "flatpak" and v != "menu.kando.Kando": S.detacher(["flatpak", "run", v] + list(fichiers)); return
    L.lancer(src, cmd)


def fenetre(x, fichiers):
    import gi
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, GLib, Gio
    from .appli import preparer
    from .ui import boite, label, bouton
    from . import logiciels as L, systeme as S
    cle, nom, desc, src, cmd = x[:5]

    class App(Gtk.Application):
        def __init__(self):
            super().__init__(application_id="fr.xiii.pack." + cle, flags=Gio.ApplicationFlags.NON_UNIQUE)

        def do_activate(self):
            preparer(".pack-ico { margin: 6px; }")
            w = Gtk.ApplicationWindow(application=self, title=nom); w.set_default_size(460, -1); self.w = w
            v = boite(True, 12, margin_top=24, margin_bottom=20, margin_start=24, margin_end=24); w.set_child(v)
            h = boite(False, 16); im = Gtk.Image.new_from_icon_name("xiii-pack-" + cle); im.set_pixel_size(64); im.add_css_class("pack-ico"); h.append(im)
            c = boite(True, 4, valign=Gtk.Align.CENTER); c.append(label(nom, "page-titre")); c.append(label(desc, "attenue", wrap=True)); h.append(c); v.append(h)
            v.append(label("Premier lancement : %s est téléchargé et installé une seule fois, puis il s'ouvre." % nom, wrap=True))
            self.pb = Gtk.ProgressBar(show_text=False); self.pb.pulse(); v.append(self.pb)
            self.l = label("Préparation…", "petit", "attenue", wrap=True); v.append(self.l)
            r = boite(False, 8, halign=Gtk.Align.END); self.b = bouton("Annuler", None, "fantome", rappel=w.close); r.append(self.b); v.append(r)
            w.present()
            self._src = GLib.timeout_add(120, lambda: (self.pb.pulse(), True)[1])
            threading.Thread(target=self.installer, daemon=True).start()

        def installer(self):
            try:
                L.installer(src, lambda t: GLib.idle_add(self.l.set_text, t))
                GLib.idle_add(self.fini, None)
            except Exception as e:
                GLib.idle_add(self.fini, str(e) or e.__class__.__name__)

        def fini(self, err):
            GLib.source_remove(self._src)
            if err:
                if "No such file" in err and "flatpak" in err: err = "Flatpak manque sur ce PC (faites une mise à jour d'OS XIII)"
                self.pb.set_fraction(0); self.l.set_text("Installation impossible : %s. Vérifiez la connexion Internet, puis relancez." % err)
                t, _, v = src.partition(":")
                if t == "github":
                    self.b.get_parent().prepend(bouton("Page du projet", "external-link", "fantome", rappel=lambda: S.detacher(["xdg-open", "https://github.com/" + v])))
                self.b.set_label("Fermer"); return
            self.pb.set_fraction(1); self.l.set_text("%s est installé ✓ — ouverture…" % nom)
            masquer_raccourci(cle); lancer(src, cmd, fichiers)
            GLib.timeout_add(1500, lambda: (self.w.close(), False)[1])

    return App().run(sys.argv[:1])


def main():
    a = sys.argv[1:]
    if a and a[0] == "--icones":
        icones(dest=a[1] if len(a) > 1 else "/usr/share/icons/hicolor"); return
    if a and a[0] == "--liste":
        for p in PACK: print(p[0], p[1], p[3]); return
    if not a: print("usage : xiii-pack CLÉ | --icones [dossier] | --liste"); sys.exit(2)
    sys.exit(ouvrir(a[0], a[1:]) or 0)
