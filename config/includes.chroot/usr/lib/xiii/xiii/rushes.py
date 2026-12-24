# OS XIII — rushes : comparer deux à quatre plans calés sur leur timecode, niveaux de chaque piste son, transcription en sous-titres.
#   xiii-rushes --comparer A.mov B.mov [C D]      côte à côte dans le Lecteur XIII, lus ensemble
#   xiii-rushes --niveaux FICHIER [DÉBUT_S]       niveau de chaque piste sur une minute
#   xiii-rushes --transcrire FICHIER…             texte minuté + sous-titres .srt à côté, sur ce PC, sans Internet
# Application développée par Matthieu Lamotte.
import os, re, sys, json, subprocess


def sonde(f):
    try: d = json.loads(subprocess.run(["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", f], capture_output=True, text=True, timeout=30).stdout or "{}")
    except (OSError, ValueError, subprocess.TimeoutExpired): d = {}
    S = d.get("streams", []); v = next((s for s in S if s.get("codec_type") == "video"), {}); T = [s.get("tags") or {} for s in S] + [(d.get("format") or {}).get("tags") or {}]
    try: n, m = (v.get("avg_frame_rate") or "25/1").split("/"); ips = float(n) / float(m)
    except (ValueError, ZeroDivisionError): ips = 25.0
    return {"tc": next((t["timecode"] for t in T if t.get("timecode")), None), "ips": ips or 25.0, "duree": float((d.get("format") or {}).get("duration") or 0), "sons": [s for s in S if s.get("codec_type") == "audio"], "video": bool(v)}


def tc_s(tc, ips):
    """Timecode → secondes réelles (29,97 et 23,976 comptés à leur vraie vitesse)."""
    from . import calculs_prod as P
    base = {24: "24", 25: "25", 30: "29,97 DF" if tc and (";" in tc or "." in tc) else "30", 50: "50", 60: "60"}.get(round(ips), "25"); return P.tc_images(tc.replace(";", ":"), base) / ips


def calages(I):
    """Secondes à sauter au début de chaque fichier pour que tous partent au même timecode ; None si les timecodes ne se croisent pas."""
    if not all(i["tc"] for i in I): return None
    D = [tc_s(i["tc"], i["ips"]) for i in I]; t = max(D)
    return [t - d for d in D] if all(t < d + i["duree"] for d, i in zip(D, I)) else None


def commande_comparer(F, I):
    """Une seule lecture pour tous : mpv ouvre chaque fichier au bon endroit (edl://) et les pose côte à côte."""
    C = calages(I); src = lambda f, s: f if not s else "edl://%%%d%%%s,start=%.3f" % (len(f.encode()), f, s)
    L = [src(f, C[i] if C else 0) for i, f in enumerate(F)]; n = len(F); ht = 1080 if n == 2 else 720
    noms = "".join("[vid%d]scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p[v%d];" % (i + 1, ht * 16 // 9 // 2 * 2, ht, ht * 16 // 9 // 2 * 2, ht, i + 1) for i in range(n))
    pose = {2: "[v1][v2]hstack[vo]", 3: "[v1][v2][v3]hstack=inputs=3[vo]", 4: "[v1][v2]hstack[h];[v3][v4]hstack[b];[h][b]vstack[vo]"}[n]
    return ["xiii-lecteur", "--title=Comparer : " + " · ".join(os.path.basename(f) for f in F), "--lavfi-complex=" + noms + pose, "--aid=1" if any(i["sons"] for i in I) else "--aid=no"] + ["--external-file=" + x for x in L[1:]] + [L[0]], C is not None


def comparer(F):
    F = [os.path.abspath(f) for f in F][:4]; I = [sonde(f) for f in F]
    if len(F) < 2 or not all(i["video"] for i in I): return "Choisissez deux à quatre vidéos."
    cmd, cale = commande_comparer(F, I); subprocess.Popen(cmd, start_new_session=True)
    return "Calés sur le timecode" if cale else "Sans timecode commun : les plans partent tous de leur début"


def niveaux(f, debut=0.0, longueur=60):
    """[(« Piste 1 · voie 2 », crête dB, moyenne dB)] pour toutes les pistes son du fichier."""
    R = []
    for i, s in enumerate(sonde(f)["sons"]):
        t = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-ss", str(max(0, debut)), "-t", str(longueur), "-i", f, "-map", "0:a:%d" % i, "-af", "astats=measure_overall=none:measure_perchannel=Peak_level+RMS_level", "-f", "null", "-"], capture_output=True, text=True).stderr
        nb = int(s.get("channels") or 1); nom = (s.get("tags") or {}).get("title") or (s.get("tags") or {}).get("handler_name") or ""
        nom = nom if nom and not re.search(r"handler|sound|alias", nom, re.I) else "Piste %d" % (i + 1)
        db = lambda c, b: float("-inf") if not b or "inf" in b.group(1) or "nan" in b.group(1) else float(b.group(1))
        for k, b in enumerate(re.split(r"Channel: \d+", t)[1:]):
            R.append((nom + (" · voie %d" % (k + 1) if nb > 1 else ""), db(0, re.search(r"Peak level dB: (\S+)", b)), db(0, re.search(r"RMS level dB: (\S+)", b))))
    return R


def dire_niveaux(R):
    def l(n, c, m):
        avis = "muette" if c < -70 else "SATURE" if c >= -.1 else "très bas" if c < -30 else ""
        v = max(0, min(20, round((max(m, -60) + 60) / 3))); return "%-22s %s%s  %s  %s" % (n[:22], "█" * v, "·" * (20 - v), "-∞ dB" if c < -200 else ("%.1f dB" % c).replace(".", ","), avis)
    return "\n".join(l(*x) for x in R) if R else "Ce fichier n'a pas de son."


# ---------------------------------------------------------------- transcription
def decouper(mots, ips=25.0, long_=84, duree=6.0, silence=.7):
    """Mots minutés → sous-titres lisibles : coupés aux silences, 6 s et deux lignes de 42 signes au plus."""
    R = []
    for m in mots:
        if R and m["start"] - R[-1][1] < silence and m["end"] - R[-1][0] <= duree and len(R[-1][2]) + 1 + len(m["word"]) <= long_: R[-1] = (R[-1][0], m["end"], R[-1][2] + " " + m["word"])
        else: R.append((m["start"], m["end"], m["word"]))
    return R


def srt(L):
    h = lambda s: "%02d:%02d:%02d,%03d" % (s // 3600, s // 60 % 60, s % 60, round(s % 1 * 1000) % 1000); import textwrap
    return "\n".join("%d\n%s --> %s\n%s\n" % (i, h(a), h(b), "\n".join(textwrap.wrap(t, 42))) for i, (a, b, t) in enumerate(L, 1))


def transcrire(f, progres=lambda x: None):
    from vosk import Model, KaldiRecognizer, SetLogLevel
    from . import synthese as SY, calculs_prod as P
    if not SY.modele(): SY.telecharger_modele()
    SetLogLevel(-1); I = sonde(f); r = KaldiRecognizer(Model(SY.modele()), 16000); r.SetWords(True); mots = []; lu = 0
    p = subprocess.Popen(["ffmpeg", "-loglevel", "quiet", "-i", f, "-vn", "-ar", "16000", "-ac", "1", "-f", "s16le", "-"], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(64000)
        if b and r.AcceptWaveform(b): mots += json.loads(r.Result()).get("result", [])
        if not b: mots += json.loads(r.FinalResult()).get("result", []); break
        lu += len(b); progres(min(.99, lu / 32000 / I["duree"]) if I["duree"] else 0)
    if not mots: raise RuntimeError("aucune parole reconnue")
    base = os.path.splitext(f)[0]; L = decouper(mots); d = tc_s(I["tc"], I["ips"]) if I["tc"] else 0
    open(base + ".srt", "w", encoding="utf-8").write(srt(L)); par = decouper(mots, long_=600, duree=60, silence=1.5)
    h = lambda s: "%02d:%02d:%02d" % (s // 3600 % 24, s // 60 % 60, s % 60)
    open(base + " transcription.txt", "w", encoding="utf-8").write("%s\nTemps : %s\n\n" % (os.path.basename(f), "timecode de la caméra" if I["tc"] else "depuis le début du fichier") + "\n\n".join("[%s] %s" % (h(a + d), t) for a, _b, t in par) + "\n"); return base + ".srt"


def avis(t, c="", ic="xiii-lecteur", remplacer=None):
    try: return subprocess.run(["notify-send", "-a", "Rushes XIII", "-i", ic, "-p"] + (["-r", remplacer] if remplacer else []) + [t, c], capture_output=True, text=True).stdout.strip()
    except OSError: return ""


def main():
    a = sys.argv[1:]
    if a[:1] == ["--comparer"]: avis("Comparer les rushes", comparer(a[1:]))
    elif a[:1] == ["--niveaux"] and len(a) > 1: print(dire_niveaux(niveaux(a[1], float(a[2]) if len(a) > 2 else 0)))
    elif a[:1] == ["--transcrire"]:
        for f in a[1:]:
            i = avis("Transcription en cours", os.path.basename(f)); E = [0.0]
            def pr(x):
                if x - E[0] >= .1: E[0] = x; avis("Transcription : %d %%" % (100 * x), os.path.basename(f), remplacer=i or None)
            try: s = transcrire(f, pr); avis("Transcription prête", "%s et le texte minuté sont à côté du fichier. Relisez les noms propres." % os.path.basename(s), remplacer=i or None)
            except Exception as e: avis("Transcription impossible", "%s : %s" % (os.path.basename(f), e), "dialog-error", i or None)
    else: print("xiii-rushes --comparer | --niveaux | --transcrire FICHIERS"); sys.exit(2)
