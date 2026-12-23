# OS XIII — petit film en 3 clics (comme les souvenirs de Photos) : on choisit des vidéos et des photos dans Fichiers,
# clic droit › Créer un petit film, on choisit un titre et une musique (ou pas), c'est fini. Chaque vidéo garde ses
# 8 premières secondes, chaque photo dure 4 s avec un lent zoom ; fondus enchaînés ; titre au début ; la musique
# (si choisie) remplace le son et s'éteint en fondu. Résultat en 1080p dans Vidéos › Films XIII.
#   xiii-film [--titre "Vacances"] [--musique fichier.mp3] [--sortie film.mp4] FICHIERS…
# Application développée par Matthieu Lamotte.
import os, re, subprocess, sys, tempfile, datetime

PHOTO = re.compile(r"\.(jpe?g|png|webp|heic|bmp|tiff?)$", re.I)
L, H, IPS, FONDU = 1920, 1080, 30, 0.6


def duree(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True)
    try: return float(r.stdout.strip())
    except ValueError: return 0.0


def a_du_son(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", f], capture_output=True, text=True)
    return bool(r.stdout.strip())


def segment(f, sortie, maxi=8.0):
    """Chaque morceau ramené au même format (1080p, 30 i/s, son stéréo) pour pouvoir les enchaîner."""
    cadre = "scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps=%d,format=yuv420p" % (L, H, L, H, IPS)
    if PHOTO.search(f):
        d = 4.0
        v = ["-loop", "1", "-t", str(d), "-i", f]
        flt = "scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2:black,setsar=1,zoompan=z='min(zoom+0.0008,1.12)':d=%d:s=%dx%d:fps=%d,format=yuv420p" % (
            L * 2, H * 2, L * 2, H * 2, int(d * IPS), L, H, IPS)
        son = ["-f", "lavfi", "-t", str(d), "-i", "anullsrc=r=48000:cl=stereo"]
    else:
        d = min(maxi, duree(f) or maxi)
        v = ["-t", str(d), "-i", f]; flt = cadre
        son = [] if a_du_son(f) else ["-f", "lavfi", "-t", str(d), "-i", "anullsrc=r=48000:cl=stereo"]
    cmd = ["ffmpeg", "-loglevel", "error", "-y"] + v + son + ["-filter_complex", "[0:v]%s[v]" % flt, "-map", "[v]", "-map", "1:a" if son else "0:a",
                                                               "-t", str(d), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-ar", "48000", "-ac", "2", sortie]
    subprocess.run(cmd, check=True)
    return duree(sortie) or d


def assembler(fichiers, sortie, titre="", musique=None, progression=lambda x, t: None):
    t = tempfile.mkdtemp(prefix="xiii-film-"); morceaux = []
    for i, f in enumerate(fichiers):
        progression(i / (len(fichiers) + 1), "Préparation de %s" % os.path.basename(f))
        m = os.path.join(t, "%03d.mp4" % i); morceaux.append((m, segment(f, m)))
    progression(len(fichiers) / (len(fichiers) + 1), "Assemblage du film…")
    entrees = sum((["-i", m] for m, _d in morceaux), [])
    fv, fa, pos = "[0:v]", "[0:a]", morceaux[0][1]
    flt = []
    for i, (_m, d) in enumerate(morceaux[1:], 1):
        flt.append("%s[%d:v]xfade=transition=fade:duration=%s:offset=%.3f[v%d]" % (fv, i, FONDU, pos - FONDU, i))
        if not musique: flt.append("%s[%d:a]acrossfade=d=%s[a%d]" % (fa, i, FONDU, i))
        fv, fa = "[v%d]" % i, "[a%d]" % i; pos += d - FONDU
    if titre:
        t_ = titre.replace("\\", "").replace("'", "’").replace(":", "\\:")
        flt.append("%sdrawtext=text='%s':fontfile=/usr/share/fonts/truetype/xiii/SpaceGrotesk.ttf:fontsize=96:fontcolor=white:"
                   "borderw=3:bordercolor=black@0.5:x=(w-tw)/2:y=(h-th)/2:alpha='if(lt(t,0.5),t/0.5,if(lt(t,2.5),1,max(0,(3.2-t)/0.7)))'[vt]" % (fv, t_))
        fv = "[vt]"
    cmd = ["ffmpeg", "-loglevel", "error", "-y"] + entrees
    if musique:
        cmd += ["-stream_loop", "-1", "-i", musique]; n = len(morceaux)
        flt.append("[%d:a]atrim=0:%.3f,afade=t=out:st=%.3f:d=2[am]" % (n, pos, max(0, pos - 2))); fa = "[am]"
    if not flt: flt, fv = ["[0:v]null[vx]"], "[vx]"
    brut = lambda x: x.strip("[]") if re.fullmatch(r"\[\d+:[av]\]", x) else x
    cmd += ["-filter_complex", ";".join(flt), "-map", brut(fv), "-map", brut(fa),
            "-t", "%.3f" % pos, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", sortie]
    subprocess.run(cmd, check=True)
    for m, _d in morceaux: os.remove(m)
    os.rmdir(t); progression(1, "Terminé")
    return sortie


def dossier_sortie():
    import gi
    gi.require_version("GLib", "2.0")
    from gi.repository import GLib
    d = os.path.join(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_VIDEOS) or os.path.expanduser("~/Vidéos"), "Films XIII")
    os.makedirs(d, exist_ok=True)
    return d


def fenetre(fichiers):
    """Les 3 clics : (1) clic droit › Créer un petit film, (2) titre et musique, (3) Créer."""
    import gi, threading
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, GLib
    from .appli import preparer
    from .ui import boite, label, bouton
    app = Gtk.Application(application_id="fr.xiii.film")
    def activer(a):
        preparer("")
        w = Gtk.ApplicationWindow(application=a, title="Petit film XIII"); w.set_default_size(460, -1)
        v = boite(True, 10, margin_start=18, margin_end=18, margin_top=16, margin_bottom=16); w.set_child(v)
        v.append(label("Petit film", "titre")); v.append(label("%d éléments, dans l'ordre choisi. Photos 4 s, vidéos 8 s maximum, fondus enchaînés." % len(fichiers), "attenue", wrap=True))
        e = Gtk.Entry(placeholder_text="Titre (facultatif)"); v.append(e)
        mus = {"f": None}; lm = label("Pas de musique : le son des vidéos est gardé", "attenue", wrap=True)
        def choisir():
            d = Gtk.FileDialog(title="Musique")
            def ok(d, r):
                try: mus["f"] = d.open_finish(r).get_path(); lm.set_text("Musique : " + os.path.basename(mus["f"]))
                except Exception: pass
            d.open(w, None, ok)
        h = boite(False, 6); h.append(bouton("Choisir une musique…", "music", "fantome", rappel=choisir)); v.append(h); v.append(lm)
        pr = Gtk.ProgressBar(show_text=True); pr.set_visible(False); v.append(pr)
        go = bouton("Créer le film", "clapperboard", "pilule"); v.append(go)
        def creer(*_):
            go.set_sensitive(False); pr.set_visible(True)
            nom = (e.get_text().strip() or "Film") + " " + datetime.datetime.now().strftime("%Y-%m-%d %H%M") + ".mp4"
            sortie = os.path.join(dossier_sortie(), nom.replace("/", "-"))
            def fond():
                try:
                    assembler(fichiers, sortie, e.get_text().strip(), mus["f"], lambda x, t: GLib.idle_add(lambda: (pr.set_fraction(x), pr.set_text(t), False)[2]))
                    GLib.idle_add(lambda: (subprocess.Popen(["xdg-open", sortie]), w.close(), False)[2])
                except Exception as ex:
                    GLib.idle_add(lambda ex=ex: (pr.set_text("Échec : %s" % ex), go.set_sensitive(True), False)[2])
            threading.Thread(target=fond, daemon=True).start()
        go.connect("clicked", creer); w.present()
    app.connect("activate", activer); app.run([])


def main():
    a = sys.argv[1:]; titre, musique, sortie = "", None, None
    while a and a[0].startswith("--"):
        o = a.pop(0)
        if o == "--titre": titre = a.pop(0)
        elif o == "--musique": musique = a.pop(0)
        elif o == "--sortie": sortie = a.pop(0)
    if not a: print(__doc__ or "xiii-film FICHIERS…"); sys.exit(2)
    if sortie: assembler(a, sortie, titre, musique, lambda x, t: print("%3d %% %s" % (x * 100, t)))
    else: fenetre(a)
