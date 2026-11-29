# OS XIII — Applications Mac (.dmg, .pkg, .app, .app.zip) : double-clic sur un fichier d'appli Mac.
# Une appli macOS ne peut pas tourner telle quelle sur un PC Linux (pas de traducteur comme Wine pour macOS : le projet
# Darling ne fait tourner que des outils en ligne de commande). OS XIII lit donc le paquet (nom, identifiant, version dans
# Info.plist), puis propose la meilleure solution, dans l'ordre :
#   1. la même appli en version Linux (Flathub, Debian) — installée en un clic, elle s'ouvre comme les autres ;
#   2. sa version Windows, lancée par Applications Windows (Wine) — quand l'éditeur en publie une ;
#   3. des équivalents libres connus (Final Cut → Kdenlive / DaVinci Resolve, Logic → Ardour…).
#   xiii-mac FICHIER        (double-clic)          xiii-mac --infos FICHIER    (vérifications : JSON)
# Application développée par Matthieu Lamotte.
import os, sys, re, json, glob, shutil, plistlib, tempfile, subprocess, threading

# identifiant Mac → (Flathub, paquet Debian, page Windows) ; complété par une recherche Flathub sur le nom
CONNUES = {
    "com.spotify.client": ("com.spotify.Client", None, None),
    "com.hnc.Discord": ("com.discordapp.Discord", None, None),
    "com.microsoft.VSCode": ("com.visualstudio.code", None, None),
    "org.videolan.vlc": (None, "vlc", None),
    "com.obsproject.obs-studio": (None, "obs-studio", None),
    "org.mozilla.firefox": (None, "firefox-esr", None),
    "com.google.Chrome": ("com.google.Chrome", None, None),
    "com.blackmagic-design.DaVinciResolve": (None, None, "https://www.blackmagicdesign.com/fr/products/davinciresolve"),
    "com.blackmagic-design.DaVinciResolveLite": (None, None, "https://www.blackmagicdesign.com/fr/products/davinciresolve"),
    "org.blender.blender": ("org.blender.Blender", None, None),
    "org.inkscape.Inkscape": (None, "inkscape", None),
    "org.gimp.gimp-2.10": (None, "gimp", None),
    "org.audacityteam.audacity": (None, "audacity", None),
    "fr.handbrake.HandBrake": (None, "handbrake", None),
    "org.libreoffice.script": (None, "libreoffice", None),
    "com.tinyspeck.slackmacgap": ("com.slack.Slack", None, None),
    "us.zoom.xos": ("us.zoom.Zoom", None, None),
    "com.microsoft.teams2": ("com.github.IsmaelMartinez.teams_for_linux", None, None),
    "notion.id": (None, None, "https://www.notion.so/desktop"),
    "com.figma.Desktop": ("io.github.Figma_Linux.figma_linux", None, None),
    "com.bitwarden.desktop": ("com.bitwarden.desktop", None, None),
    "md.obsidian": ("md.obsidian.Obsidian", None, None),
    "com.valvesoftware.steam": (None, "steam-installer", None),
    "com.adobe.Reader": (None, None, None),
}
EQUIVALENTS = {      # mots du nom → équivalents conseillés (clé du Centre de logiciels / pack)
    "final cut": ["DaVinci Resolve (version Linux officielle)", "Kdenlive", "Shotcut"],
    "imovie": ["Kdenlive", "Shotcut"],
    "logic": ["Ardour", "LMMS", "Audacity"], "garageband": ["LMMS", "Audacity"],
    "motion": ["Natron", "Blender"], "compressor": ["HandBrake", "FFmpeg"],
    "photoshop": ["GIMP", "Krita", "Photopea (dans le navigateur)"], "lightroom": ["darktable", "RawTherapee"],
    "illustrator": ["Inkscape"], "indesign": ["Scribus"], "premiere": ["DaVinci Resolve", "Kdenlive"],
    "after effects": ["Natron", "Blender"], "keynote": ["LibreOffice Impress"], "pages": ["LibreOffice Writer"],
    "numbers": ["LibreOffice Calc"], "xcode": ["Visual Studio Code"], "sketch": ["Penpot (dans le navigateur)", "Inkscape"],
    "pro tools": ["Ardour"], "qlab": ["Linux Show Player"], "capture one": ["darktable"],
}


def _plist(data):
    try: return plistlib.loads(data)
    except Exception: return {}


def infos(chemin):
    """{nom, id, version, type, windows, linux_natif} lus dans le paquet Mac sans l'installer."""
    r = {"fichier": os.path.basename(chemin), "nom": None, "id": None, "version": None, "type": os.path.splitext(chemin)[1].lower().lstrip(".")}
    tmp = tempfile.mkdtemp(prefix="xiii-mac-")
    try:
        if os.path.isdir(chemin):                      # dossier .app
            p = os.path.join(chemin, "Contents", "Info.plist")
            if os.path.exists(p): d = _plist(open(p, "rb").read()); r.update(nom=d.get("CFBundleName") or d.get("CFBundleDisplayName"), id=d.get("CFBundleIdentifier"), version=d.get("CFBundleShortVersionString"))
        else:
            # .dmg (HFS+/APFS), .pkg (xar), .zip : 7-Zip sait lire ces formats ; on n'extrait que les Info.plist des .app
            lst = subprocess.run(["7z", "l", "-slt", "-ba", chemin], capture_output=True, text=True, timeout=120).stdout
            plists = [l[7:] for l in lst.splitlines() if l.startswith("Path = ") and re.search(r"\.app/Contents/Info\.plist$", l)]
            if plists:
                cible = min(plists, key=lambda p: p.count("/"))
                subprocess.run(["7z", "x", "-y", "-o" + tmp, chemin, cible], capture_output=True, timeout=300)
                f = os.path.join(tmp, cible)
                if os.path.exists(f):
                    d = _plist(open(f, "rb").read()); r.update(nom=d.get("CFBundleName") or d.get("CFBundleDisplayName"), id=d.get("CFBundleIdentifier"), version=d.get("CFBundleShortVersionString"))
                r["app"] = cible.split(".app/")[0].split("/")[-1] + ".app"
            elif r["type"] == "pkg":
                lst2 = [l[7:] for l in lst.splitlines() if l.startswith("Path = ")]
                dist = next((p for p in lst2 if p.endswith("Distribution")), None)
                if dist:
                    subprocess.run(["7z", "x", "-y", "-o" + tmp, chemin, dist], capture_output=True, timeout=120)
                    t = open(os.path.join(tmp, dist), errors="replace").read()
                    m = re.search(r"<title>([^<]+)</title>", t); r["nom"] = m.group(1).strip() if m else None
                    m = re.search(r'id="([a-zA-Z0-9.\-]+)"', t); r["id"] = m.group(1) if m else None
    except Exception as e:
        r["erreur"] = str(e)[:200]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if not r["nom"]: r["nom"] = re.sub(r"[-_ ]?(v?\d[\d.]*.*)?$", "", os.path.splitext(os.path.basename(chemin))[0]).replace("-", " ").strip() or "Application"
    return r


def solutions(inf, en_ligne=True):
    """[(sorte, titre, détail, source)] dans l'ordre conseillé ; sorte = linux | windows | equivalent | info."""
    S_ = []; nom = (inf.get("nom") or ""); n = nom.lower()
    fl, deb, win = CONNUES.get(inf.get("id") or "", (None, None, None))
    if deb: S_.append(("linux", "%s pour Linux" % nom, "Paquet Debian « %s » — la même appli, en version Linux" % deb, "apt:" + deb))
    if fl: S_.append(("linux", "%s pour Linux" % nom, "Flathub (%s) — la même appli, en version Linux" % fl, "flatpak:" + fl))
    if not (fl or deb) and en_ligne:
        try:
            from .logiciels_plus import _flathub
            for h in _flathub(nom)[:6]:
                hn = (h["nom"] or "").lower()
                if hn and (hn == n or hn.split(" ")[0] == n.split(" ")[0] and len(n) > 3):
                    S_.append(("linux", "%s pour Linux" % h["nom"], "Flathub (%s) — %s" % (h["cle"], h.get("desc") or "version Linux"), h["src"])); break
        except Exception: pass
    if win: S_.append(("windows", "%s pour Windows (avec Wine)" % nom, "L'éditeur publie une version Windows : téléchargez le .exe, il s'ouvrira avec Applications Windows", win))
    for k, L in EQUIVALENTS.items():
        if k in n:
            for e in L: S_.append(("equivalent", e, "Équivalent pour « %s »" % nom, None))
            break
    if not S_:
        S_.append(("info", "Aucune version Linux trouvée pour « %s »" % nom,
                   "Cherchez une version Windows (.exe) sur le site de l'éditeur : OS XIII l'ouvrira avec Applications Windows ; ou un équivalent dans le Centre de logiciels.", None))
    return S_


def main():
    if "--infos" in sys.argv:
        i = infos(sys.argv[sys.argv.index("--infos") + 1]); i["solutions"] = solutions(i, en_ligne="--hors-ligne" not in sys.argv)
        print(json.dumps(i, ensure_ascii=False, indent=1)); return
    import gi
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, GLib
    from . import systeme as S
    from .appli import preparer, page
    from .ui import boite, label, bouton, ico
    fichier = next((a for a in sys.argv[1:] if not a.startswith("-")), None)
    app = Gtk.Application(application_id="fr.xiii.mac")
    def activer(app):
        preparer("")
        w = Gtk.ApplicationWindow(application=app, title="Applications Mac"); w.set_default_size(680, 560)
        sc, v = page("Application Mac", os.path.basename(fichier) if fichier else "Ouvrez un fichier .dmg, .pkg ou .app", "app-window")
        w.set_child(sc)
        etat = label("Lecture du paquet…", "attenue"); v.append(etat)
        zone = boite(True, 10); v.append(zone)
        v.append(label("Les applis Mac ne tournent pas directement sur un PC : macOS et Linux n'utilisent pas les mêmes briques. OS XIII cherche donc la "
                       "version Linux de la même appli, sinon sa version Windows (qui s'ouvre avec Applications Windows), sinon un équivalent.",
                       "petit", "attenue", wrap=True))
        def rendu(res):
            if isinstance(res, Exception): etat.set_text("Lecture impossible : %s" % res); return
            inf, sol = res
            etat.set_text("%s%s%s" % (inf["nom"], (" " + inf["version"]) if inf.get("version") else "", (" · " + inf["id"]) if inf.get("id") else ""))
            for sorte, titre, detail, src in sol:
                c = boite(False, 12, "carte")
                c.append(ico({"linux": "circle-check", "windows": "app-window", "equivalent": "replace", "info": "info"}.get(sorte, "info"), 24, "c"))
                col = boite(True, 2, hexpand=True); col.append(label(titre, "gras", wrap=True)); col.append(label(detail, "petit", "attenue", wrap=True)); c.append(col)
                if sorte == "linux" and src:
                    def inst(b, src=src):
                        b.set_sensitive(False); b.set_label("Installation…")
                        from . import logiciels as L
                        S.en_fond(lambda: L.installer(src, lambda t: GLib.idle_add(b.set_label, t[:30])), lambda r: b.set_label("Installé ✓" if not isinstance(r, Exception) else "Échec : %s" % r))
                    bt = Gtk.Button(label="Installer"); bt.add_css_class("pilule"); bt.connect("clicked", inst); c.append(bt)
                elif sorte == "windows" and src:
                    c.append(bouton("Site de l'éditeur", "external-link", "fantome", rappel=lambda u=src: S.detacher(["xdg-open", u])))
                elif sorte == "equivalent":
                    c.append(bouton("Chercher", "search", "fantome", rappel=lambda t=titre: S.detacher(["xiii-logiciels"])))
                zone.append(c)
        if fichier:
            S.en_fond(lambda: (lambda i: (i, solutions(i)))(infos(fichier)), rendu)
        else: etat.set_text("Aucun fichier.")
        w.present()
    app.connect("activate", activer)
    app.run([])
