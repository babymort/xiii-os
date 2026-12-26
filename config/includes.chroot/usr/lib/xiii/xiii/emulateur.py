# OS XIII — l'émulateur de GUSTAVE : voir une page du projet comme sur un ordinateur, une tablette ou un téléphone, sans ouvrir de fenêtre.
#   capturer(cible, appareil)     le chemin d'une image PNG. Se sert du navigateur déjà installé (Edge, Chrome, Chromium, Brave), avec un profil jetable
#   mesurer(dossier)              ce que pèse le projet : fichiers, poids de la page, images trop lourdes
# La page tourne dans le navigateur, isolée comme n'importe quel site. Seuls un fichier du projet, une adresse de ce PC (localhost) ou une adresse https publique s'ouvrent.
# Application développée par Matthieu Lamotte.
import html, os, re, shutil, subprocess, tempfile, time

APPAREILS = {"ordinateur": ("Ordinateur", 1440, 900, ""), "portable": ("Petit portable", 1280, 720, ""), "tablette": ("Tablette", 820, 1180, "Mozilla/5.0 (iPad; CPU OS 19_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/19.0 Safari/604.1"),
             "telephone": ("Téléphone", 390, 844, "Mozilla/5.0 (iPhone; CPU iPhone OS 19_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/19.0 Mobile/15E148 Safari/604.1"), "petit": ("Petit téléphone", 360, 640, "Mozilla/5.0 (Linux; Android 16; Pixel 10) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Mobile Safari/537.36")}
class Pas(ValueError):
    """Une phrase à montrer."""

def navigateurs():
    from . import page_locale
    return page_locale.navigateurs()
def _coin(x):
    """Où ce navigateur a le droit d'écrire. Celui d'Ubuntu (snap) ne voit pas /tmp, seulement son propre dossier."""
    m = re.search(r"/snap/(?:bin/)?([\w-]+)", x + " " + os.path.realpath(x)); b = os.path.expanduser("~/snap/%s/common" % m.group(1)) if m else ""
    return tempfile.mkdtemp(prefix="xiii-ecran-", dir=b if b and os.path.isdir(b) else None)
def adresse(cible):
    """L'adresse à ouvrir. Lève Pas si elle n'a rien à faire là."""
    c = str(cible or "").strip()
    if re.match(r"https?://(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?(?:/|$)", c) or re.match(r"https://[\w-]+(?:\.[\w-]+)+(?::\d+)?(?:/|$)", c): return c
    p = os.path.realpath(os.path.expanduser(c))
    if not os.path.isfile(p) or not p.lower().endswith((".html", ".htm", ".svg", ".png", ".jpg", ".pdf")): raise Pas("Je ne peux ouvrir qu'une page du projet, ou une adresse https.")
    import pathlib
    return pathlib.Path(p).as_uri()
def capturer(cible, appareil="ordinateur", sortie="", arret=lambda: False, attente=3500):
    """Une image de la page, à la taille de cet appareil. Le navigateur refuse les fenêtres de moins de 500 pixels : un petit écran est donc montré dans un cadre à sa vraie largeur."""
    X = navigateurs()
    if not X: raise Pas("Il faut Edge, Chrome, Chromium ou Brave sur ce PC pour regarder la page.")
    u = adresse(cible); fin = time.time() + 60
    for x in X[:4]:                                                   # un navigateur installé mais qui refuse de partir laisse la place au suivant
        g = _photo(x, u, APPAREILS.get(appareil) or APPAREILS["ordinateur"], arret, attente, max(8, fin - time.time()))
        if g:
            if sortie: shutil.move(g, sortie); return sortie
            return g
        if arret() or time.time() > fin: break
    raise Pas("La page n'a pas pu être photographiée.")
def _photo(x, u, a, arret, attente, temps):
    _n, l, h, agent = a; d = _coin(x); s = os.path.join(d, "vue.png")
    try:
        if l < 520:                                                  # le cadre fait la largeur de l'écran voulu : la page se met en page comme sur l'appareil
            f = os.path.join(d, "cadre.html"); L = 520
            with open(f, "w", encoding="utf-8") as o: o.write('<!doctype html><meta charset="utf-8"><style>html,body{margin:0;background:#8a8a90}iframe{display:block;margin:0 auto;width:%dpx;height:%dpx;border:0;background:#fff}</style><iframe src="%s"></iframe>' % (l, h, html.escape(u, True)))
            import pathlib
            u = pathlib.Path(f).as_uri()
        else: L = l
        c = [x, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--hide-scrollbars", "--mute-audio", "--disable-extensions", "--disable-sync", "--user-data-dir=" + os.path.join(d, "profil"), "--window-size=%d,%d" % (L, h), "--virtual-time-budget=%d" % attente, "--screenshot=" + s] + (["--user-agent=" + agent] if agent else []) + (["--no-sandbox"] if hasattr(os, "geteuid") and os.geteuid() == 0 else []) + [u]
        try: p = subprocess.Popen(c, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError: return ""
        t = time.time()
        while p.poll() is None and time.time() - t < min(45, temps) and not arret(): time.sleep(.1)
        if p.poll() is None: p.kill(); p.wait()
        if not os.path.isfile(s) or os.path.getsize(s) < 500: return ""
        g = os.path.join(tempfile.gettempdir(), "xiii-vue-%d.png" % int(time.time() * 1000)); shutil.move(s, g); return g
    finally: shutil.rmtree(d, ignore_errors=True)

IMAGES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".bmp"); IGNORES = {".git", "node_modules", "__pycache__", ".gustave", "dist", "build", ".venv", "venv"}
def fichiers(dossier, maxi=4000):
    """[(chemin relatif, octets)] : les fichiers du projet, sans ce que les outils fabriquent."""
    R = []
    for c, D, F in os.walk(dossier):
        D[:] = sorted(x for x in D if x not in IGNORES and not x.startswith("."))
        for f in sorted(F):
            p = os.path.join(c, f)
            if f.startswith(".") or os.path.islink(p): continue
            try: R.append((os.path.relpath(p, dossier).replace(os.sep, "/"), os.path.getsize(p)))
            except OSError: continue
            if len(R) >= maxi: return R
    return R
def accueil(dossier):
    """La page par laquelle on entre dans le projet, ou « »."""
    P = [f for f, _o in fichiers(dossier) if f.lower().endswith((".html", ".htm"))]; P.sort(key=lambda f: (os.path.basename(f).lower() not in ("index.html", "index.htm"), f.count("/"), f)); return os.path.join(dossier, *P[0].split("/")) if P else ""
def _poids(n): return "%d Ko" % max(1, round(n / 1000)) if n < 1e6 else ("%.1f Mo" % (n / 1e6)).replace(".", ",")
def mesurer(dossier):
    """Des mesures, pas des impressions : ce que l'audit reçoit, et ce que la personne lit."""
    F = fichiers(dossier); L = ["%d fichier%s, %s en tout" % (len(F), "s" * (len(F) > 1), _poids(sum(o for _f, o in F)))] if F else ["Aucun fichier pour l'instant"]
    lourdes = sorted(((o, f) for f, o in F if f.lower().endswith(IMAGES) and o > 500_000), reverse=True)[:5]
    if lourdes: L.append("Images de plus de 500 Ko : " + ", ".join("%s (%s)" % (f, _poids(o)) for o, f in lourdes))
    a = accueil(dossier)
    if a:
        try: t = open(a, encoding="utf-8", errors="replace").read(2_000_000)
        except OSError: t = ""
        R = re.findall(r"""(?:src|href)\s*=\s*["']([^"'#]+\.(?:js|css|png|jpe?g|webp|avif|gif|svg|woff2?|mp4))["']""", t, re.I); T = dict(F); ici = [r for r in R if not re.match(r"(?:https?:)?//|data:", r)]; dehors = sorted({re.sub(r"^(?:https?:)?//([^/]+).*", r"\1", r) for r in R if re.match(r"(?:https?:)?//", r)}); b = os.path.relpath(os.path.dirname(a), dossier).replace(os.sep, "/")
        o = len(t.encode()) + sum(T.get(os.path.normpath((b + "/" if b != "." else "") + r.split("?")[0]).replace(os.sep, "/"), 0) for r in ici); L.append("Page d'accueil %s : %s avec ses %d fichiers liés" % (os.path.relpath(a, dossier).replace(os.sep, "/"), _poids(o), len(ici)))
        if dehors: L.append("Elle charge aussi : " + ", ".join(dehors[:6]))
        m = [n for n, r in (("la balise viewport (téléphones)", r"<meta[^>]+viewport"), ("la langue de la page", r"<html[^>]+lang="), ("un titre", r"<title>\s*\S"), ("un titre principal h1", r"<h1\b")) if not re.search(r, t, re.I)]
        if m: L.append("Il manque : " + ", ".join(m))
        i = len(re.findall(r"<img\b(?![^>]*\balt=)", t, re.I))
        if i: L.append("%d image%s sans texte de remplacement" % (i, "s" * (i > 1)))
    return L
