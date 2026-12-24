# OS XIII — sites web épinglés dans la barre des tâches, comme des applis.
#   xiii-site --epingler URL [NOM]   crée l'appli (icône du site, entrée de menu) et l'épingle à la barre
#   … --compte NOM                 un autre compte du même site, avec sa propre session (« Gmail · Pro »)
#   xiii-site --retirer ID           retire un site épinglé
#   xiii-site URL                    ouvre le site dans sa propre fenêtre (session gardée : on reste connecté)
# Chaque site a sa fenêtre, son icône dans la barre et ses notifications (ex. WhatsApp Web, Gmail, Slack).
# Le nombre entre parenthèses du titre de la page (« (3) Messages ») devient la pastille de l'icône.
# Les liens vers d'autres sites s'ouvrent dans le navigateur par défaut.
# Application développée par Matthieu Lamotte.
import hashlib, json, os, re, subprocess, sys, urllib.parse, urllib.request

APPS = os.path.expanduser("~/.local/share/applications")
ICONES = os.path.expanduser("~/.local/share/xiii/sites")


def ident(url, compte=""):
    """Un compte de plus = une autre clé, donc une autre session et une autre icône."""
    if compte: return ident(url) + "-" + (re.sub(r"[^a-z0-9]+", "-", compte.lower()).strip("-") or hashlib.sha1(compte.encode()).hexdigest()[:4])
    d = urllib.parse.urlparse(url).netloc.lower().removeprefix("www.")
    return "xiii-site-" + re.sub(r"[^a-z0-9]+", "-", d).strip("-")[:40] + "-" + hashlib.sha1(url.encode()).hexdigest()[:6]


def normaliser(url):
    url = url.strip()
    return url if re.match(r"https?://", url) else "https://" + url


def favicon(url, cle):
    """Icône du site : apple-touch-icon / favicon déclarés dans la page, sinon /favicon.ico. Rien si hors ligne."""
    os.makedirs(ICONES, exist_ok=True); dest = os.path.join(ICONES, cle + ".png")
    ua = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) OS-XIII"}
    cand = []
    try:
        html = urllib.request.urlopen(urllib.request.Request(url, headers=ua), timeout=6).read(300000).decode("utf-8", "ignore")
        for m in re.finditer(r'<link[^>]+>', html, re.I):
            tag = m.group(0)
            if re.search(r'rel=["\'][^"\']*(apple-touch-icon|icon)', tag, re.I):
                h = re.search(r'href=["\']([^"\']+)', tag)
                if h: cand.append((("apple" in tag.lower()) * 2 + ("192" in tag or "180" in tag), urllib.parse.urljoin(url, h.group(1))))
    except Exception: pass
    cand = [u for _p, u in sorted(cand, reverse=True)] + [urllib.parse.urljoin(url, "/favicon.ico")]
    for u in cand:
        try:
            b = urllib.request.urlopen(urllib.request.Request(u, headers=ua), timeout=6).read(2_000_000)
            if u.endswith(".svg") or b.lstrip().startswith(b"<"): continue
            from PIL import Image
            import io
            im = Image.open(io.BytesIO(b)); im = im.convert("RGBA")
            if max(im.size) < 16: continue
            im.thumbnail((128, 128)); im.save(dest); return dest
        except Exception: continue
    return None


def epingler(url, nom=None, compte=""):
    compte = re.sub(r"[^\w .-]", "", compte).strip(); url = normaliser(url); cle = ident(url, compte)
    nom = (nom or urllib.parse.urlparse(url).netloc.removeprefix("www.").split(".")[0].capitalize()) + (" · " + compte if compte else "")
    ic = favicon(url, cle) or "globe"
    os.makedirs(APPS, exist_ok=True)
    with open(os.path.join(APPS, cle + ".desktop"), "w") as f:
        f.write("[Desktop Entry]\nType=Application\nName=%s\nComment=Site épinglé : %s\nExec=xiii-site %s%s\nIcon=%s\n"
                "StartupWMClass=fr.xiii.%s\nCategories=Network;WebBrowser;\nX-XIII-Site=%s\n" % (nom, url, '--compte "%s" ' % compte if compte else "", url, ic, cle.replace("-", "_"), url))
    sys.path.insert(0, "/usr/lib/xiii")
    from xiii import config
    c = config.charger(); L = list(c.get("epingles", []))
    if cle + ".desktop" not in L: L.append(cle + ".desktop")
    config.modifier(epingles=L)
    subprocess.run(["update-desktop-database", APPS], capture_output=True)
    return cle + ".desktop"


def retirer(cle):
    cle = cle if cle.endswith(".desktop") else cle + ".desktop"
    try: os.remove(os.path.join(APPS, cle))
    except OSError: pass
    try: os.remove(os.path.join(ICONES, cle[:-8] + ".png"))
    except OSError: pass
    sys.path.insert(0, "/usr/lib/xiii")
    from xiii import config
    config.modifier(epingles=[e for e in config.charger().get("epingles", []) if e != cle])


def ouvrir(url, compte=""):
    import gi
    gi.require_version("Gtk", "4.0"); gi.require_version("WebKit", "6.0")
    from gi.repository import Gtk, Gio, GLib, WebKit
    from .appli import preparer
    cle = ident(url, compte); hote = urllib.parse.urlparse(url).netloc.removeprefix("www.")
    base = os.path.expanduser("~/.local/share/xiii/sites-donnees/" + cle)
    app = Gtk.Application(application_id="fr.xiii." + cle.replace("-", "_"), flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

    def activer(a):
        if a.get_windows(): a.get_windows()[0].present(); return
        preparer("")
        w = Gtk.ApplicationWindow(application=a, title=hote); w.set_default_size(1200, 820)
        sess = WebKit.NetworkSession.new(base + "/donnees", base + "/cache")
        sess.get_cookie_manager().set_persistent_storage(base + "/cookies.sqlite", WebKit.CookiePersistentStorage.SQLITE)
        v = WebKit.WebView(network_session=sess); w.set_child(v)
        st = v.get_settings(); st.set_enable_developer_extras(False); st.set_javascript_can_open_windows_automatically(True)
        st.set_user_agent_with_application_details("OS-XIII", "1.0")

        def titre(*_):
            t = v.get_title() or hote; w.set_title(t + (" · " + compte if compte else ""))
            m = re.match(r"\s*\((\d+)\)", t)                       # « (3) Messages » → pastille 3 sur l'icône de la barre
            try:
                f = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-badges.json")
                d = json.load(open(f)) if os.path.exists(f) else {}
                d[cle + ".desktop"] = int(m.group(1)) if m else 0; json.dump(d, open(f, "w"))
            except Exception: pass
        v.connect("notify::title", titre)

        def decision(_v, dec, typ):
            if typ in (WebKit.PolicyDecisionType.NAVIGATION_ACTION, WebKit.PolicyDecisionType.NEW_WINDOW_ACTION):
                u = dec.get_navigation_action().get_request().get_uri() or ""
                h = urllib.parse.urlparse(u).netloc.removeprefix("www.")
                meme = h == hote or h.endswith("." + hote) or hote.endswith("." + h)
                if u.startswith("http") and not meme and dec.get_navigation_action().is_user_gesture():
                    Gtk.UriLauncher.new(u).launch(w, None, None, None); dec.ignore(); return True
                if typ == WebKit.PolicyDecisionType.NEW_WINDOW_ACTION: v.load_uri(u); dec.ignore(); return True
            return False
        v.connect("decide-policy", decision)

        def permission(_v, req):
            if isinstance(req, WebKit.NotificationPermissionRequest): req.allow(); return True
            return False
        v.connect("permission-request", permission)

        def notif(_v, n):
            g = Gio.Notification.new(n.get_title() or hote); g.set_body(n.get_body() or "")
            a.send_notification(None, g); return True
        v.connect("show-notification", notif)
        dl = v.get_network_session()
        def destination(d, nom):
            from .outils_gustave import _arrivee
            d.set_destination(_arrivee(os.path.basename(nom or "") or "fichier", GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or os.path.expanduser("~"))); return True
        dl.connect("download-started", lambda _s, d: d.connect("decide-destination", destination))
        v.load_uri(url); w.present()
    app.connect("activate", activer); app.run([])


def main():
    a = sys.argv[1:]; compte = ""
    if "--compte" in a: i = a.index("--compte"); compte = a[i + 1]; del a[i:i + 2]
    if not a: print("xiii-site URL | --epingler URL [NOM] | --retirer ID"); sys.exit(2)
    if a[0] == "--epingler": print(epingler(a[1], " ".join(a[2:]) or None, compte))
    elif a[0] == "--retirer": retirer(a[1])
    else: ouvrir(normaliser(a[0]), compte)
