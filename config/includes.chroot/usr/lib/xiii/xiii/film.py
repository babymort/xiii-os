# OS XIII — petit film en 3 clics (comme les souvenirs de Photos) : on choisit des vidéos et des photos dans Fichiers,
# clic droit › Créer un petit film, on choisit un titre et une musique (ou pas), c'est fini. Chaque vidéo garde ses
# 8 premières secondes, chaque photo dure 4 s avec un lent zoom ; fondus enchaînés ; titre au début ; la musique
# (si choisie) remplace le son et s'éteint en fondu. Résultat en 1080p dans Vidéos › Films XIII.
#   xiii-film [--titre "Vacances"] [--musique fichier.mp3] [--format paysage|vertical|carre] [--duree 30] [--sortie film.mp4] FICHIERS…
# Application développée par Matthieu Lamotte.
import os, re, subprocess, sys, tempfile, datetime

PHOTO = re.compile(r"\.(jpe?g|png|webp|heic|bmp|tiff?)$", re.I)
L, H, IPS, FONDU = 1920, 1080, 30, 0.6
FORMATS = {"paysage": ("Paysage 16:9", 1920, 1080), "vertical": ("Vertical 9:16 (Reels, TikTok, Shorts)", 1080, 1920), "carre": ("Carré 1:1", 1080, 1080)}

def durees(fichiers, total=0, duree_de=None):
    """Durée de chaque morceau. Sans total : 8 s par vidéo, 4 s par photo. Avec un total : réparti, une vidéo plus courte laisse son temps aux autres."""
    D = [4.0 if PHOTO.search(f) else min(8.0, (duree_de or duree)(f) or 8.0) for f in fichiers]
    if not total: return D
    M = [60.0 if PHOTO.search(f) else (duree_de or duree)(f) or 8.0 for f in fichiers]; reste = total + FONDU * (len(fichiers) - 1); R = [0.0] * len(M); libres = list(range(len(M)))
    while libres and reste > .01:
        part = reste / len(libres); courts = [i for i in libres if M[i] - R[i] <= part]
        for i in courts or libres: x = min(part, M[i] - R[i]); R[i] += x; reste -= x
        if not courts: break
        libres = [i for i in libres if i not in courts]
    return [max(1.3, x) for x in R]


def duree(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True)
    try: return float(r.stdout.strip())
    except ValueError: return 0.0


def a_du_son(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", f], capture_output=True, text=True)
    return bool(r.stdout.strip())


def segment(f, sortie, maxi=8.0, fmt="paysage"):
    """Chaque morceau ramené au même format (30 i/s, son stéréo) pour pouvoir les enchaîner. Une image d'une autre forme garde tout son cadre, sur elle-même floutée."""
    _n, L, H = FORMATS[fmt]
    remplir = lambda l, h: "split[f][g];[f]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,scale=iw/8:-2,gblur=sigma=6,scale=%d:%d,eq=brightness=-0.12[f2];[g]scale=%d:%d:force_original_aspect_ratio=decrease[g2];[f2][g2]overlay=(W-w)/2:(H-h)/2,setsar=1" % (l, h, l, h, l, h, l, h)
    cadre = remplir(L, H) + ",fps=%d,format=yuv420p" % IPS
    if PHOTO.search(f):
        d = maxi if maxi != 8.0 else 4.0
        v = ["-loop", "1", "-t", str(d), "-i", f]
        flt = remplir(L * 2, H * 2) + ",zoompan=z='min(zoom+0.0008,1.12)':d=%d:s=%dx%d:fps=%d,format=yuv420p" % (int(d * IPS), L, H, IPS)
        son = ["-f", "lavfi", "-t", str(d), "-i", "anullsrc=r=48000:cl=stereo"]
    else:
        d = min(maxi, duree(f) or maxi)
        v = ["-t", str(d), "-i", f]; flt = cadre
        son = [] if a_du_son(f) else ["-f", "lavfi", "-t", str(d), "-i", "anullsrc=r=48000:cl=stereo"]
    cmd = ["ffmpeg", "-loglevel", "error", "-y"] + v + son + ["-filter_complex", "[0:v]%s[v]" % flt, "-map", "[v]", "-map", "1:a" if son else "0:a",
                                                               "-t", str(d), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-ar", "48000", "-ac", "2", sortie]
    subprocess.run(cmd, check=True)
    return duree(sortie) or d


def assembler(fichiers, sortie, titre="", musique=None, progression=lambda x, t: None, fmt="paysage", total=0):
    t = tempfile.mkdtemp(prefix="xiii-film-"); morceaux = []; D = durees(fichiers, total)
    for i, f in enumerate(fichiers):
        progression(i / (len(fichiers) + 1), "Préparation de %s" % os.path.basename(f))
        m = os.path.join(t, "%03d.mp4" % i); morceaux.append((m, segment(f, m, D[i], fmt)))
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
        flt.append("%sdrawtext=text='%s':fontfile=/usr/share/fonts/truetype/xiii/SpaceGrotesk.ttf:fontsize=%d:fontcolor=white:"
                   "borderw=3:bordercolor=black@0.5:x=(w-tw)/2:y=(h-th)/2:alpha='if(lt(t,0.5),t/0.5,if(lt(t,2.5),1,max(0,(3.2-t)/0.7)))'[vt]" % (fv, t_, max(36, min(96, int(FORMATS[fmt][1] * .9 / max(1, len(titre)) / .56)))))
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
        v.append(label("Petit film", "titre")); v.append(label("%d éléments, dans l'ordre choisi, avec des fondus enchaînés." % len(fichiers), "attenue", wrap=True))
        e = Gtk.Entry(placeholder_text="Titre (facultatif)"); v.append(e)
        cf = Gtk.DropDown.new_from_strings([n for n, _l, _h in FORMATS.values()]); cd = Gtk.DropDown.new_from_strings(["Libre (4 s par photo, 8 s par vidéo)", "15 secondes", "30 secondes", "1 minute", "1 min 30", "3 minutes"])
        for t_, w_ in (("Format", cf), ("Durée du film", cd)): h_ = boite(False, 8); h_.append(label(t_, hexpand=True)); w_.update_property([Gtk.AccessibleProperty.LABEL], [t_]); h_.append(w_); v.append(h_)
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
            sortie = os.path.join(dossier_sortie(), nom.replace("/", "-")); fmt = list(FORMATS)[cf.get_selected()]; total = (0, 15, 30, 60, 90, 180)[cd.get_selected()]
            def fond():
                try:
                    assembler(fichiers, sortie, e.get_text().strip(), mus["f"], lambda x, t: GLib.idle_add(lambda: (pr.set_fraction(x), pr.set_text(t), False)[2]), fmt, total)
                    GLib.idle_add(lambda: (subprocess.Popen(["xdg-open", sortie]), w.close(), False)[2])
                except Exception as ex:
                    GLib.idle_add(lambda ex=ex: (pr.set_text("Échec : %s" % ex), go.set_sensitive(True), False)[2])
            threading.Thread(target=fond, daemon=True).start()
        go.connect("clicked", creer); w.present()
    app.connect("activate", activer); app.run([])


def main():
    a = sys.argv[1:]; titre, musique, sortie, fmt, total = "", None, None, "paysage", 0
    while a and a[0].startswith("--"):
        o = a.pop(0)
        if o == "--titre": titre = a.pop(0)
        elif o == "--musique": musique = a.pop(0)
        elif o == "--sortie": sortie = a.pop(0)
        elif o == "--format": fmt = a.pop(0)
        elif o == "--duree": total = float(a.pop(0))
    if not a: print(__doc__ or "xiii-film FICHIERS…"); sys.exit(2)
    if sortie: assembler(a, sortie, titre, musique, lambda x, t: print("%3d %% %s" % (x * 100, t)), fmt, total)
    else: fenetre(a)
