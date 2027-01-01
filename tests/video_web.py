# OS XIII — récupérer une vidéo du web (video_web.py) : reconnaître le lien, poser les deux questions, rendre le fichier.
#   python3 tests/video_web.py [CHEMINS DU CERVEAU]            faux site
#   python3 tests/video_web.py --reel                          les vrais yt-dlp, ffmpeg et Deno, sur un petit site monté ici (150 Mo à télécharger)
# Application développée par Matthieu Lamotte.
import functools, http.server, json, os, subprocess, sys, tempfile, threading, time
VRAI = os.path.expanduser("~"); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_RUNTIME_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]; os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(os.environ.get("LOCALAPPDATA", VRAI), "ms-playwright") if sys.platform == "win32" else os.path.join(VRAI, ".cache/ms-playwright"))
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P_ = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P_): config.partage = lambda n: os.path.join(P_, n)
from xiii import cerveau as C, distance as D, gustave as G, navigateur as NV, oreille as O, video_web as V
rates = []
def dire(ok, quoi, plus=""): print("%-10sGUSTAVE, vidéo : %s%s" % ("OK" if ok else "ÉCHEC", quoi, "" if ok else "  → %r" % (plus,)), flush=True); ok or rates.append(quoi)
def attendre(f, n=10):
    t = time.time() + n
    while time.time() < t and not f(): time.sleep(.03)
    return f()
F = lambda i, v, h, tbr, a="none", **k: dict({"format_id": i, "vcodec": v, "acodec": a, "height": h, "width": h * 16 // 9, "vbr": tbr, "fps": 25}, **k)
YT = {"title": "Essai / de : lumière", "duration": 192, "extractor_key": "Youtube", "formats": [{"format_id": "sb0", "ext": "mhtml", "vcodec": "none"}, {"format_id": "140", "vcodec": "none", "acodec": "mp4a", "abr": 128}, F("18", "avc1.42", 360, 500, "mp4a"), F("137", "avc1.64", 1080, 4200), F("248", "vp9", 1080, 2600), F("399", "av01.0.08", 1080, 1900), F("313", "vp9", 2160, 17800), F("401", "av01.0.12", 2160, 9800), F("616", "vp9", 1080, 1700), {"format_id": "9", "vcodec": "avc1", "height": 720, "has_drm": True}]}
v = V.lire(YT); dire(list(v["H"]) == [2160, 1080, 360] and [x["id"] for x in v["H"][1080]] == ["137", "248", "399"], "les définitions, un flux par codec, rien de protégé", v["H"])
a = list(V.choix_h(v)); b = V.choix_d(v, 1080); c = V.choix_d(v, 2160); dire(a == ["4K", "1080p", "360p"], "les boutons de définition", a)
dire(list(b) == ["Pour le montage, H.264, 4,2 Mb/s, 104 Mo", "Le plus léger, AV1, 1,9 Mb/s, 49 Mo", V.AUTRE], "les boutons de débit, avec le codec et la taille", list(b)); dire(list(c)[0].startswith("Pour le montage, converti") and c[list(c)[0]][1] > 16000 and "17,8 Mb/s" in list(c)[1], "pas de H.264 en 4K : il propose de convertir", list(c))
w = V.lire({"title": "Reel", "duration": 20, "formats": [dict(F("1", "avc1", 1920, 5000, "mp4a"), width=1080)]}); dire(list(w["H"]) == [1080], "une vidéo verticale de 1080 sur 1920 est du 1080p", w["H"])
dire([V.voulu(x) for x in ("8", "12,5 Mb/s", "4500 kb/s", "4500", "coucou", "0")] == [8000, 12500, 4500, 4500, 0, 0], "un débit écrit à la main")
R = {"ERROR: [Instagram] x: login required, use --cookies": "compte", "ERROR: This video is DRM protected": "contourne pas", "ERROR: Private video. Sign in": "privée", "ERROR: Unsupported URL: x": "pas de vidéo", "ERROR: Sign in to confirm you’re not a bot": "robot"}; x = [k for k, d in R.items() if d not in V.raison([k])]; dire(not x, "un refus du site se dit en clair", x)

# ---------------------------------------------------------------- la conversation, avec un faux site
G.ecrire_etat(actif="mini", ctx=8192, nom="Rapide", etape="pret", places=1); G.pret = G.repond = lambda: True; G.materiel = lambda: {"ram": 15.8, "avx2": True, "vram": 0, "gpu": "", "coeurs": 4}; O.veiller = lambda: None; NV.adresse = lambda u: u
pris = []; vrai = (V.preparer, V.analyser, V.prendre); V.preparer = lambda d=None: ("", ("", ""), ""); V.analyser = lambda u, o, a=None: V.lire(YT)
def faux(url, v, flux, outils, dit, arret=None, convertir=0): pris.append((url, flux and flux["id"], convertir)); dit("Je télécharge, 40 %"); p = os.path.join(H, "Essai %d.mp4" % len(pris)); open(p, "wb").write(b"0" * 2_000_000); return p
V.prendre = faux; C.Dialogue.tour = lambda s: {"role": "assistant", "content": "Réponse du modèle."}
def parler(t, *R_):
    f = D.Fil("v%d" % time.time_ns()); f.demander(t); R_ = list(R_); Q = []
    while f.occupe:
        for e in list(f.E):
            if e["t"] == "options" and e["n"] not in [q[0] for q in Q]: Q.append((e["n"], e["question"], e["options"])); f.repondre(e["n"], R_.pop(0) if R_ else V.RIEN)
        time.sleep(.03)
    return f, Q, next((e["texte"] for e in reversed(f.E) if e["t"] == "reponse"), "")
f, Q, r = parler("https://www.youtube.com/watch?v=abc", "1080p", list(b)[0]); x = next((e for e in f.E if e["t"] == "fichiers"), None)
dire(len(Q) == 2 and "3 min 12" in Q[0][1] and V.RIEN in Q[0][2] and pris[-1] == ("https://www.youtube.com/watch?v=abc", "137", 0), "un lien tout seul : deux questions, puis le bon flux", (Q, pris)); dire(x and x["L"][0]["nom"] == "Essai 1.mp4" and x["L"][0]["voir"] == "film" and "C'est prêt" in r, "le fichier est rendu avec son bouton", (x, r))
f, Q, r = parler("télécharge cette vidéo https://vimeo.com/123", "4K", V.AUTRE, "20"); dire(len(Q) == 3 and pris[-1][1:] == ("313", 20000), "un débit au choix : converti", (pris[-1], Q)); f, Q, r = parler("télécharge cette vidéo https://vimeo.com/123", "1080p", "6 Mb/s"); dire(pris[-1][1:] == ("137", 6000), "ou écrit tout de suite", pris[-1])
f, Q, r = parler("récupère le son de https://youtu.be/abc en mp3"); dire(not Q and pris[-1][1] is None, "le son seul : aucune question", (Q, pris[-1]))
n = len(pris); f, Q, r = parler("https://www.instagram.com/reel/xyz/", V.RIEN); dire(len(pris) == n and "rien téléchargé" in r, "« ne pas la télécharger »", r)
Z = [q for q in ("Que penses-tu de https://www.youtube.com/watch?v=abc et de son montage ?", "https://fr.wikipedia.org/wiki/Cin%C3%A9ma", "télécharge https://exemple.fr/programme.zip", "https://www.youtube.com/@chaine") if V.repondre(type("D", (), {"ecran": None})(), q) is not None]; dire(not Z, "une question sur une vidéo, une page ou un autre fichier ne déclenchent rien", Z)

# ---------------------------------------------------------------- pour de vrai
def reel():
    import shutil as _s; _w = _s.which; _s.which = lambda n, *a, **k: None if n in ("ffmpeg", "ffprobe") else _w(n, *a, **k)          # le ffmpeg livré, même si ce PC a le sien
    V.preparer, V.analyser, V.prendre = vrai; t = time.time(); o = V.preparer(print); print("INFO      outils prêts en %.0f s" % (time.time() - t), o); dire(all(os.path.exists(x) for x in (o[0], *o[1], o[2])), "yt-dlp, ffmpeg et Deno, empreintes vérifiées", o)
    s = os.path.join(H, "site"); os.makedirs(s); M = ["#EXTM3U"]
    for h, k in ((360, 400), (720, 1500)):
        subprocess.run([o[1][0], "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=%dx%d:d=6" % (h * 16 // 9, h), "-f", "lavfi", "-i", "sine=d=6", "-c:v", "libx264", "-b:v", "%dk" % k, "-pix_fmt", "yuv420p", "-c:a", "aac", "-hls_time", "2", "-hls_playlist_type", "vod", os.path.join(s, "v%d.m3u8" % h)], check=True); M += ['#EXT-X-STREAM-INF:BANDWIDTH=%d,RESOLUTION=%dx%d,CODECS="avc1.64001f,mp4a.40.2"' % (k * 1100, h * 16 // 9, h), "v%d.m3u8" % h]
    open(os.path.join(s, "film.m3u8"), "w").write("\n".join(M)); q = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(type("S", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=s)); threading.Thread(target=q.serve_forever, daemon=True).start(); u = "http://127.0.0.1:%d/film.m3u8" % q.server_port
    v = V.analyser(u, o); dire(list(v["H"]) == [720, 360], "le vrai programme lit les définitions", v); E = []; p = V.prendre(u, v, v["H"][720][0], o, E.append)
    def sonde(p): return json.loads(subprocess.run([o[1][1], "-v", "error", "-show_entries", "stream=codec_name,height,bit_rate:format=duration", "-of", "json", p], capture_output=True, text=True, env=V.env()).stdout)
    x = sonde(p); dire(p.endswith(".mp4") and {y["codec_name"] for y in x["streams"]} == {"h264", "aac"} and max(y.get("height", 0) for y in x["streams"]) == 720 and abs(float(x["format"]["duration"]) - 6) < .5, "la vidéo arrive entière, avec son son", (p, x, E))
    p = V.prendre(u, v, v["H"][720][0], o, E.append, None, 900); x = sonde(p); k = next(int(y["bit_rate"]) for y in x["streams"] if y["codec_name"] == "h264"); dire(600e3 < k < 1200e3 and p.endswith("(2).mp4") and any("convertis" in e for e in E), "convertie au débit demandé, sans écraser l'autre", (p, k, E)); p = V.prendre(u, v, None, o, E.append); dire(p.endswith(".mp3") and sonde(p)["streams"][0]["codec_name"] == "mp3", "le son seul, en MP3", p)
    try: V.analyser("http://127.0.0.1:%d/rien.html" % q.server_port, o); dire(False, "une page sans vidéo")
    except V.Pas as e: dire(True, "une page sans vidéo : %s" % e)
    for u in ("https://vimeo.com/76979871", "https://www.youtube.com/watch?v=aqz-KE-bpKQ"):          # selon le réseau de l'essai, un site peut refuser : c'est écrit, pas compté
        try: v = V.analyser(u, o); print("INFO     ", u, v["titre"], list(V.choix_h(v)), list(V.choix_d(v, max(v["H"]))))
        except V.Pas as e: print("INFO     ", u, "refusé :", e)
if "--reel" in sys.argv: reel()
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(1 if rates else 0)
