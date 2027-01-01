# OS XIII — récupérer une vidéo du web : on donne un lien, GUSTAVE demande la définition et le débit, puis rend le fichier avec son bouton.
#   repondre(d, texte)     un lien de vidéo seul, ou « télécharge cette vidéo https://… ». Rend la réponse, ou None si ce n'en est pas une
#   analyser(url) · prendre(url, choix, …)
# Le travail est fait par yt-dlp (domaine public, plus de mille sites), ffmpeg et, pour YouTube, Deno : pris chez leurs auteurs au premier usage, empreinte vérifiée, lancés à part.
# Ce qui est privé, payant ou protégé contre la copie le reste : ni compte, ni cookie, ni contournement. Application développée par Matthieu Lamotte.
import gzip, json, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request, zipfile
from . import gustave as G
from .francais import plat

SITES = re.compile(r"(?:^|\.)(?:youtube\.com|youtu\.be|instagram\.com|tiktok\.com|vimeo\.com|dailymotion\.com|dai\.ly|twitch\.tv|facebook\.com|fb\.watch|x\.com|twitter\.com|reddit\.com|streamable\.com|soundcloud\.com|arte\.tv|loom\.com|threads\.(?:net|com)|pinterest\.(?:fr|com)|bsky\.app)$")
VIDEO = re.compile(r"/(?:watch|shorts|live|reels?|p|tv|video|videos|clip|status|embed|v|comments|share|stories)\b|[?&]v=|youtu\.be/|vimeo\.com/\d|dai\.ly/|fb\.watch/|streamable\.com/\w|soundcloud\.com/[^/]+/[^/]+|vm\.tiktok|arte\.tv/\w+/videos", re.I)
VEUT = re.compile(r"\b(?:telecharge\w*|recupere\w*|enregistre\w*|sauvegarde\w*|download|rapatrie\w*|aspire\w*|extrai\w*)\b"); LIEN = re.compile(r"https?://[^\s<>\"'«»]+", re.I)
RIEN = "Ne pas la télécharger"; SON = "Le son seul, en MP3"; AUTRE = "Choisir un débit"
FF = "https://github.com/eugeneware/ffmpeg-static/releases/download/b6.1.1/%s-%s.gz"
EMPREINTES = {"win32-x64": ("8883a3dffbd0a16cf4ef95206ea05283f78908dbfb118f73c83f4951dcc06d77", "f309e6223ad89d2fe54bccd420a7709b66fd27540674e92309578ed491a43c8d"), "linux-x64": ("bfe8a8fc511530457b528c48d77b5737527b504a3797a9bc4866aeca69c2dffa", "25d9b6ccb05e3d9de9e04e31e2506d8dd7f9f0418981965ac6df12e8d3afd067"),
              "linux-arm64": ("754a678672298bc68156adff58aa7385a592c2b30b1d0ae8750c45c915c4bac0", "2ab6aba60ee84412dff9188720703376cb4e7aaf7e0b5e43aa8249f2acae5bf8"), "darwin-arm64": ("8923876afa8db5585022d7860ec7e589af192f441c56793971276d450ed3bbfa", "d986a8ec7b030899fe66a8a288ed809a3543338705a3ce178cfb85869c5d80be"),
              "darwin-x64": ("929b375c1182d956c51f7ac25e0b2b0411fb01f6f407aa15c9758efeb4242106", "d4da574d6e2e197bd259b47d69cf262df9e312af24ad960444f6d806d3d4c186")}
WIN = sys.platform == "win32"; EXE = ".exe" if WIN else ""
class Pas(Exception): pass
def _d(*a): return os.path.join(G.DOSSIER, "video", *a)
def _machine(): return ("win32" if WIN else "darwin" if sys.platform == "darwin" else "linux") + ("-arm64" if G.ARM and not WIN else "-x64")

# ---------------------------------------------------------------- les trois outils
def _lire(u, n=1 << 20):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "OS-XIII-GUSTAVE"}), timeout=40) as r: return r.read(n)
def _prendre(url, nom, sha):
    os.makedirs(_d(), exist_ok=True); f = _d(nom + ".neuf"); G.telecharger(url, f, "", suivre=lambda a, b: None); G.verifier(f, "sha256:" + sha.lower()); return f
def ffmpeg():
    """(ffmpeg, ffprobe) : ceux du PC, sinon les nôtres."""
    P = [shutil.which(n) for n in ("ffmpeg", "ffprobe")]
    if all(P): return P
    P = [_d(n + EXE) for n in ("ffmpeg", "ffprobe")]
    for n, p, sha in zip(("ffmpeg", "ffprobe"), P, EMPREINTES[_machine()]):
        if os.path.exists(p): continue
        z = _prendre(FF % (n, _machine()), n, sha)
        with gzip.open(z) as a, open(p + ".part", "wb") as b: shutil.copyfileobj(a, b)
        os.chmod(p + ".part", 0o755); os.replace(p + ".part", p); os.remove(z)
    return P
def deno():
    """YouTube fait calculer un petit programme à chaque lecture : Deno l'exécute sans accès au PC. Absent, les autres sites marchent quand même."""
    p = shutil.which("deno") or _d("deno" + EXE)
    if os.path.exists(p): return p
    n = "deno-%s-%s.zip" % ("aarch64" if G.ARM and not WIN else "x86_64", "pc-windows-msvc" if WIN else "apple-darwin" if sys.platform == "darwin" else "unknown-linux-gnu"); u = "https://github.com/denoland/deno/releases/latest/download/" + n
    sha = re.search(r"\b[0-9a-fA-F]{64}\b", _lire(u + ".sha256sum").decode("utf-8", "replace")).group(0); z = _prendre(u, "deno", sha)
    with zipfile.ZipFile(z) as a, a.open("deno" + EXE) as s, open(p + ".part", "wb") as b: shutil.copyfileobj(s, b)
    os.chmod(p + ".part", 0o755); os.replace(p + ".part", p); os.remove(z); return p
def ytdlp(neuf=False):
    """Les sites changent souvent : le programme est repris s'il a plus d'une semaine, ou si un site vient de le refuser."""
    p = _d("yt-dlp"); vieux = not os.path.exists(p) or time.time() - os.path.getmtime(p) > (600 if neuf else 7 * 86400)
    if vieux:
        try:
            u = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/"; sha = re.search(r"^([0-9a-f]{64})\s+\*?yt-dlp$", _lire(u + "SHA2-256SUMS").decode(), re.M).group(1); z = _prendre(u + "yt-dlp", "yt-dlp", sha); os.replace(z, p); os.utime(p)
        except (OSError, AttributeError, ValueError):
            if not os.path.exists(p): raise
    return p
def preparer(dit=lambda t: None):
    if not os.path.exists(_d("yt-dlp")): dit("Je prépare de quoi récupérer des vidéos, une seule fois")
    y = ytdlp(); f = ffmpeg()
    try: j = deno()
    except (OSError, AttributeError, KeyError, zipfile.BadZipFile) as e: print("vidéo : deno :", e, file=sys.stderr); j = ""
    return y, f, j
def _base(outils):
    y, f, j = outils; py = os.path.join(os.path.dirname(sys.executable), "python.exe") if WIN else sys.executable
    return [py if os.path.exists(py) else sys.executable, "-I", "-X", "utf8", y, "--ignore-config", "--no-plugin-dirs", "--no-playlist", "--no-cache-dir", "--no-colors", "--socket-timeout", "25", "--ffmpeg-location", f[0]] + (["--no-js-runtimes", "--js-runtimes", "deno:" + j] if j else [])
def env():
    """Le ffmpeg livré pour Linux plante en cherchant les tables de caractères du système, qui ne vont pas avec lui : on lui montre un dossier vide."""
    if sys.platform != "linux": return None
    os.makedirs(_d("vide"), exist_ok=True); return dict(os.environ, GCONV_PATH=_d("vide"))
def _lancer(c): return subprocess.Popen(c, env=env(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **({"creationflags": 0x08000000} if WIN else {"start_new_session": True}))
def _tuer(p):
    if WIN: subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True, creationflags=0x08000000)
    else:
        try: os.killpg(p.pid, 15)
        except OSError: pass
def _suivre(c, ligne, arret=None):
    """Lance, donne chaque ligne à « ligne », s'arrête si la personne arrête. Rend (code, dernières lignes)."""
    import threading
    p = _lancer(c); fini = threading.Event(); L = []
    def garde():
        while not fini.wait(.4):
            if arret is not None and arret.is_set(): return _tuer(p)
    threading.Thread(target=garde, daemon=True).start()
    try:
        for l in p.stdout: l = l.decode("utf-8", "replace").rstrip(); L.append(l); del L[:-30]; ligne(l)
        return p.wait(), L
    finally: fini.set()

def raison(L):
    """Pourquoi le site refuse, en clair."""
    t = " ".join(x for x in L if "ERROR" in x) or " ".join(L[-3:]); p = plat(t)
    for m, dit in ((r"drm", "Cette vidéo est protégée contre la copie. Je ne contourne pas ça."), (r"private|members.only|premium|subscri|paid|purchase", "Cette vidéo est privée ou réservée à des abonnés : je ne peux pas la prendre."), (r"confirm your age|age.restrict", "Le site demande de prouver son âge avec un compte, et je n'en utilise aucun."),
                   (r"not a bot|captcha|429|too many requests", "Le site me prend pour un robot. Réessaie dans une heure, ou depuis un autre réseau."), (r"login|log in|sign in|cookies|registered users|empty media response", "Le site veut un compte pour montrer cette vidéo, et je n'en utilise aucun."), (r"unsupported url|no video|no media", "Je ne trouve pas de vidéo à cette adresse."),
                   (r"unavailable|removed|404|not exist", "Cette vidéo n'existe plus, ou n'est pas visible depuis la France."), (r"getaddrinfo|resolve|timed? ?out|connection|unreachable", "Le site ne répond pas. Vérifie ta connexion, puis renvoie le lien.")):
        if re.search(m, p): return dit
    return "Le site a refusé : %s" % (re.sub(r"^.*?ERROR:\s*", "", t)[:200] or "sans dire pourquoi")

# ---------------------------------------------------------------- ce que le site propose
FAMILLES = (("avc", r"^(?:avc|h264)", "H.264"), ("hevc", r"^(?:hev|hvc|h265)", "H.265"), ("vp9", r"^vp0?9", "VP9"), ("av1", r"^av01|^av1", "AV1"))
def _famille(v): return next((n for n, m, _d_ in FAMILLES if re.match(m, v or "")), "avc" if v in ("unknown", None, "") else "autre")
def lire(info):
    """Les définitions et leurs flux, du plus lourd au plus léger : {titre, duree, son, H: {1080: [{id, codec, debit, poids, ips}]}}."""
    dur = info.get("duration") or 0; F = info.get("formats") or [info]; poids = lambda f: f.get("filesize") or f.get("filesize_approx") or int((f.get("tbr") or f.get("vbr") or 0) * 125 * dur); son = max((f.get("abr") or f.get("tbr") or 0 for f in F if f.get("vcodec") == "none" and f.get("acodec") not in (None, "none")), default=0); H = {}
    for f in F:
        if f.get("vcodec") == "none" or not f.get("format_id") or f.get("ext") == "mhtml" or f.get("has_drm"): continue
        l, h = f.get("width") or 0, f.get("height") or 0; c = min(l, h) if l and h else h          # une vidéo verticale de 1080 sur 1920 est du 1080p
        H.setdefault(c, []).append({"id": str(f["format_id"]), "codec": _famille(f.get("vcodec")), "debit": f.get("vbr") or f.get("tbr") or (poids(f) / 125 / dur if dur else 0), "poids": poids(f), "ips": round(f.get("fps") or 0), "muet": f.get("acodec") == "none", "hdr": (f.get("dynamic_range") or "SDR") != "SDR"})
    for c, X in H.items():
        V = {}                                                       # un seul flux par codec : le meilleur
        for x in sorted(X, key=lambda x: (-x["debit"], -x["ips"])): V.setdefault((x["codec"], x["hdr"]), x)
        H[c] = sorted(V.values(), key=lambda x: -x["debit"])
    return {"titre": re.sub(r"\s+", " ", info.get("title") or "Vidéo")[:120], "duree": dur, "son": son, "H": dict(sorted(H.items(), reverse=True)), "site": info.get("extractor_key") or "", "direct": bool(info.get("is_live"))}
def analyser(url, outils, arret=None):
    for essai in (0, 1):
        T = []; code, L = _suivre(_base(outils) + ["-J", "--no-warnings", "--", url], T.append, arret); j = next((x for x in T if x.startswith("{")), "")
        if arret is not None and arret.is_set(): raise Pas("")
        if not code and j:
            i = json.loads(j)
            if i.get("_type") == "playlist": i = next((x for x in i.get("entries") or [] if x), {})          # une publication à plusieurs vidéos : la première
            v = lire(i)
            if v["direct"]: raise Pas("C'est un direct en cours : attends qu'il soit fini.")
            if not v["H"] and not v["son"]: raise Pas("Je ne trouve pas de vidéo à cette adresse.")
            return v
        r = raison(L)
        if essai or not r.startswith("Le site a refusé"): raise Pas(r)
        ytdlp(True)                                                  # le site a peut-être changé hier : on reprend la dernière version, une fois

# ---------------------------------------------------------------- les questions
NOMS = {4320: "8K", 2160: "4K", 1440: "1440p", 0: "Taille d'origine"}
def nom_h(h): return NOMS.get(h) or "%dp" % h
def mo(o): return ("%.1f Go" % (o / 1e9)).replace(".", ",") if o >= 1e9 else "%d Mo" % max(1, round(o / 1e6)) if o else ""
def debit(k): return ("%.1f Mb/s" % (k / 1000)).replace(".", ",") if k >= 100 else ""
def duree(s): s = int(s); return "%d h %02d" % (s // 3600, s % 3600 // 60) if s >= 3600 else "%d min %02d" % (s // 60, s % 60) if s >= 60 else "%d s" % s
def choix_h(v):
    """{texte du bouton: hauteur}"""
    R = {}
    for h, X in list(v["H"].items())[:6]:
        i = max(x["ips"] for x in X); R[", ".join(x for x in (nom_h(h), "%d images par seconde" % i if i > 31 else "", "HDR" if any(x["hdr"] for x in X) else "") if x)] = h
    return R
def choix_d(v, h):
    """{texte du bouton: (flux, convertir)} : convertir vaut 0, ou le débit voulu en kb/s."""
    X = v["H"][h]; R = {}; son = v["son"] * 125 * v["duree"]; C = {n: d for n, _m, d in FAMILLES}
    dit = lambda t, x: ", ".join(y for y in (t, C.get(x["codec"], ""), debit(x["debit"]), mo(x["poids"] + (son if x["muet"] else 0))) if y)
    avc = next((x for x in X if x["codec"] == "avc"), None); haut = X[0]; bas = X[-1]
    if avc: R[dit("Pour le montage", avc)] = (avc, 0)
    else: R["Pour le montage, converti en H.264, plus long"] = (haut, max(4000, int(haut["debit"] * 1.6)))
    if haut is not avc: R[dit("Le plus de détails", haut)] = (haut, 0)
    if bas is not haut and bas is not avc: R[dit("Le plus léger", bas)] = (bas, 0)
    R[AUTRE] = (haut, -1); return R
def voulu(t):
    """« 8 », « 8 Mb/s », « 4500 kb/s » → kb/s, ou 0."""
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*([km]?)", plat(t)); x = float(m.group(1).replace(",", ".")) if m else 0
    k = x if m and (m.group(2) == "k" or not m.group(2) and x > 200) else x * 1000; return int(k) if 100 <= k <= 400000 else 0

# ---------------------------------------------------------------- prendre
def dossier():
    from gi.repository import GLib
    d = os.path.join(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or os.path.expanduser("~/Téléchargements"), "GUSTAVE"); os.makedirs(d, exist_ok=True); return d
def _libre(p):
    b, e = os.path.splitext(p); i = 2
    while os.path.exists(p): p = "%s (%d)%s" % (b, i, e); i += 1
    return p
def _pct(dit, quoi):
    etat = [-9]
    def f(l):
        m = re.match(r"XIII\s+([\d.]+)%", l)
        if m and (float(m.group(1)) - etat[0] >= 2 or float(m.group(1)) < etat[0]): etat[0] = float(m.group(1)); dit("%s, %d %%" % (quoi, etat[0]))
    return f
def prendre(url, v, flux, outils, dit, arret=None, convertir=0):
    """flux : {id, muet}, ou None pour le son seul. Rend le fichier."""
    d = dossier(); nom = re.sub(r"\s+", " ", re.sub(r"[^\w .,()'-]", " ", v["titre"])).strip(" .")[:80] or "Video"; t = os.path.join(_d("encours"), "%d" % (time.time() * 1000)); os.makedirs(t)
    try:
        q = ["-x", "--audio-format", "mp3", "--audio-quality", "0", "-f", "ba/b"] if flux is None else ["-f", "%s+ba[ext=m4a]/%s+ba/%s" % ((flux["id"],) * 3) if flux["muet"] else flux["id"], "--merge-output-format", "mp4/mkv", "--remux-video", "mp4/mkv"]
        code, L = _suivre(_base(outils) + q + ["--newline", "--progress-template", "download:XIII %(progress._percent_str)s", "--no-mtime", "--no-part", "-o", os.path.join(t, "v.%(ext)s"), "--", url], _pct(dit, "Je télécharge"), arret)
        F = [os.path.join(t, x) for x in os.listdir(t)]; f = max(F, key=os.path.getsize, default="")
        if arret is not None and arret.is_set(): raise Pas("")
        if code or not f: raise Pas(raison(L))
        if convertir:
            s = os.path.join(t, "converti.mp4"); dur = v["duree"] or 1
            def avance(l, vu=[-9]):
                m = re.match(r"out_time_(?:us|ms)=(\d+)", l); x = min(99, int(int(m.group(1)) / 1e4 / dur)) if m else -9
                if x >= vu[0] + 2: vu[0] = x; dit("Je convertis, %d %%" % x)
            k = convertir; code, L = _suivre([outils[1][0], "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", f, "-c:v", "libx264", "-preset", "medium", "-b:v", "%dk" % k, "-maxrate", "%dk" % (k * 3 // 2), "-bufsize", "%dk" % (k * 2), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-progress", "pipe:1", s], avance, arret)
            if arret is not None and arret.is_set(): raise Pas("")
            if code: raise Pas("La conversion s'est arrêtée : %s" % " ".join(L[-2:])[:200])
            f = s
        p = _libre(os.path.join(d, nom + os.path.splitext(f)[1])); shutil.move(f, p); return p
    finally: shutil.rmtree(t, ignore_errors=True)

def repondre(d, texte):
    m = LIEN.search(texte)
    if not m or len(LIEN.findall(texte)) > 1: return None
    url = m.group(0).rstrip(".,;:!?)»"); p = plat(texte.replace(m.group(0), " ")); h = (urllib.parse.urlsplit(url).hostname or "").lower(); seul = len(p.split()) < 2; veut = bool(VEUT.search(p)); site = bool(SITES.search(h)) and bool(VIDEO.search(url))
    if not (site and (seul or veut) or veut and re.search(r"\b(?:video|film|clip|reel|short|musique|son|audio|mp3|mp4)s?\b", p)) or len(p.split()) > 25: return None
    from . import accords as A, navigateur
    if A.arrete(): return None
    try: url = navigateur.adresse(url)                               # Internet seulement : ni ce PC, ni la box
    except ValueError as e: return str(e)
    e = d.ecran; demander = getattr(e, "choisir", None); dit = e.etat
    try:
        outils = preparer(dit); dit("Je regarde ce que le site propose"); v = analyser(url, outils, d.arret); tete = "« %s »%s" % (v["titre"], ", " + duree(v["duree"]) if v["duree"] else "")
        H = choix_h(v); flux, conv, h = None, 0, 0; son_seul = not H or bool(re.search(r"\b(?:mp3|son|audio|musique)\b", p))
        if not son_seul:
            r = demander("%s\nQuelle définition ? Garde-la seulement si tu en as le droit." % tete, list(H) + ([SON] if v["son"] else []) + [RIEN]) if demander else next((k for k, n in H.items() if n <= 1080), list(H)[-1])
            if not r or r == RIEN or plat(r).strip(" .!") in ("non", "rien", "laisse", "annule"): return "D'accord, je n'ai rien téléchargé. Si tu veux, je peux aussi te résumer la page." if r else ""
            if r == SON or re.search(r"\b(?:son|audio|mp3)\b", plat(r)): son_seul = True
            else:
                n = re.search(r"\d{3,4}", r); n = 2160 if re.search(r"\b4k\b", plat(r)) else int(n.group(0)) if n else 1080; h = H.get(r) if r in H else min(H.values(), key=lambda x: abs(x - n))
                D_ = choix_d(v, h); r = demander("%s. Quel débit ?" % nom_h(h), list(D_)) if demander else next(iter(D_))
                if not r: return ""
                if r not in D_: conv = voulu(r); flux = v["H"][h][0]
                else: flux, conv = D_[r]
                if conv == -1:
                    conv = voulu(demander("Quel débit, en mégabits par seconde ? YouTube conseille environ %d pour cette définition. Écris un nombre si aucun ne convient." % (8 if h <= 1080 else 16 if h <= 1440 else 40), ["%d Mb/s" % x for x in ((4, 8, 16) if h <= 1080 else (12, 24, 40))])) if demander else 0
                    if not conv: return "Je n'ai pas compris ce débit. Renvoie le lien, et écris par exemple « 8 »."
        f = prendre(url, v, None if son_seul else flux, outils, dit, d.arret, conv)
    except Pas as x: return str(x)
    except OSError as x: return "Je n'ai pas pu aller au bout : %s" % G._simple(x)
    d.a_rendre = [*getattr(d, "a_rendre", []), f]
    return "C'est prêt : **%s**, %s. Le fichier est aussi dans Téléchargements, dossier GUSTAVE." % (os.path.splitext(os.path.basename(f))[0], ", ".join(x for x in ("" if son_seul else nom_h(h), "MP3" if son_seul else "H.264 à %s" % debit(conv) if conv else "", mo(os.path.getsize(f))) if x))
