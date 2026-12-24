# OS XIII — Convertisseur XIII (comme Format Factory) : clic droit sur des fichiers › Convertir, ou glisser des fichiers
# dans la fenêtre. Images (JPEG, PNG, WebP, TIFF, BMP, ICO, GIF, PDF), audio (MP3, M4A, FLAC, WAV, OGG, Opus),
# vidéo (MP4 H.264 / H.265, WebM, MOV ProRes, GIF animé, son seul en MP3, version légère pour l'envoi), documents (PDF,
# PDF → images ou texte). Les originaux ne bougent pas : les fichiers convertis sont rangés à côté.
#   xiii-convertir [--vers FORMAT] FICHIERS…
# Application développée par Matthieu Lamotte.
import os, sys, re, json, time, shutil, tempfile, subprocess, threading
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Gio

EXT = {
    "image": (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".gif", ".heic", ".heif", ".avif", ".ico", ".tga", ".ppm"),
    "audio": (".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg", ".opus", ".wma", ".aif", ".aiff", ".alac", ".ac3"),
    "video": (".mp4", ".mov", ".mkv", ".avi", ".webm", ".wmv", ".mts", ".m2ts", ".m4v", ".mxf", ".mpg", ".mpeg", ".flv", ".3gp", ".ts"),
    "document": (".doc", ".docx", ".odt", ".rtf", ".txt", ".ppt", ".pptx", ".odp", ".xls", ".xlsx", ".ods", ".pdf", ".md", ".html"),
}
# format : (catégorie(s) d'entrée, extension de sortie, nom, description, icône)
FORMATS = {
    "jpg": (("image",), ".jpg", "JPEG", "Photo légère, partout compatible", "image"),
    "png": (("image", "pdf"), ".png", "PNG", "Sans perte, transparence (PDF : une image par page)", "image"),
    "webp": (("image",), ".webp", "WebP", "Très léger, pour le web", "globe"),
    "tiff": (("image",), ".tif", "TIFF", "Impression, archivage", "printer"),
    "bmp": (("image",), ".bmp", "BMP", "Ancien format Windows", "image"),
    "ico": (("image",), ".ico", "ICO", "Icône (16 à 256 px)", "app-window"),
    "gif": (("image", "video"), ".gif", "GIF", "Image ou animation (vidéo → GIF animé)", "film"),
    "pdf": (("image", "document"), ".pdf", "PDF", "Document (images : un PDF avec toutes les pages)", "file-text"),
    "mp3": (("audio", "video"), ".mp3", "MP3", "Musique, partout compatible (vidéo : le son seul)", "music"),
    "m4a": (("audio",), ".m4a", "M4A (AAC)", "Léger, iPhone et Mac", "music"),
    "flac": (("audio",), ".flac", "FLAC", "Sans perte, compressé", "audio-lines"),
    "wav": (("audio", "video"), ".wav", "WAV", "Sans perte, pour le montage", "audio-waveform"),
    "ogg": (("audio",), ".ogg", "OGG Vorbis", "Libre, léger", "music"),
    "opus": (("audio",), ".opus", "Opus", "Le plus léger à qualité égale (voix, podcasts)", "mic"),
    "mp4": (("video",), ".mp4", "MP4 (H.264)", "Partout compatible : téléphones, web, TV", "video"),
    "mp4-h265": (("video",), ".mp4", "MP4 (H.265)", "Deux fois plus léger, appareils récents", "video"),
    "mp4-leger": (("video",), ".mp4", "MP4 léger (envoi)", "720p, petit fichier pour WhatsApp, e-mail…", "send"),
    "webm": (("video",), ".webm", "WebM (VP9)", "Libre, pour le web", "globe"),
    "mov-prores": (("video",), ".mov", "MOV ProRes 422", "Pour le montage (DaVinci Resolve, Final Cut)", "clapperboard"),
    "txt": (("pdf",), ".txt", "Texte", "Le texte du PDF", "file-text"),
}


def categorie(f):
    e = os.path.splitext(f)[1].lower()
    if e == ".pdf": return "pdf"
    return next((c for c, L in EXT.items() if e in L), None)


def formats_pour(fichiers):
    """Formats proposés pour cette sélection (chaque fichier doit pouvoir y aller ; pas de PNG → PNG)."""
    cats = {categorie(f) for f in fichiers}
    if not cats or None in cats: return []
    norm = lambda e: {".jpeg": ".jpg", ".tiff": ".tif"}.get(e.lower(), e.lower())
    exts = {norm(os.path.splitext(f)[1]) for f in fichiers}
    return [k for k, (entrees, ext, *_r) in FORMATS.items()
            if all(c in entrees for c in cats) and not (exts == {ext} and k in ("jpg", "png", "webp", "tiff", "bmp", "ico", "gif", "mp3", "m4a", "flac", "wav", "ogg", "opus", "webm", "pdf"))]


def destination(f, ext, suffixe=""):
    base = os.path.splitext(f)[0] + suffixe; d = base + ext; k = 2
    while os.path.exists(d) or os.path.abspath(d) == os.path.abspath(f): d = "%s (%d)%s" % (base, k, ext); k += 1
    return d


def duree(f):
    try: return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True, timeout=20).stdout.strip() or 0)
    except Exception: return 0


def ffmpeg(f, d, args, progres):
    tot = duree(f)
    p = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", f] + args + ["-progress", "pipe:1", "-nostats", d],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    for l in p.stdout:
        m = re.match(r"out_time_us=(\d+)", l)
        if m and tot: progres(min(.99, int(m.group(1)) / 1e6 / tot))
    err = p.stderr.read(); r = p.wait()
    if r: raise RuntimeError((err.strip().splitlines() or ["ffmpeg a échoué"])[-1])


def convertir(f, cle, progres=lambda x: None, tous=None):
    """Convertit un fichier ; renvoie le(s) chemin(s) créé(s)."""
    _e, ext, *_ = FORMATS[cle]; cat = categorie(f)
    if cat == "image":
        from PIL import Image, ImageOps
        src = f
        if f.lower().endswith((".heic", ".heif")) and shutil.which("heif-convert"):
            src = os.path.join(tempfile.mkdtemp(prefix="xiii-heif-"), "image.png"); subprocess.run(["heif-convert", f, src], capture_output=True, timeout=120)
        im = ImageOps.exif_transpose(Image.open(src)); d = destination(f, ext)
        if cle in ("jpg", "pdf", "bmp") and im.mode in ("RGBA", "LA", "P"):
            fond = Image.new("RGB", im.size, (255, 255, 255)); im = im.convert("RGBA"); fond.paste(im, mask=im.split()[-1]); im = fond
        elif im.mode not in ("RGB", "RGBA", "L"): im = im.convert("RGBA" if "A" in im.mode or im.mode == "P" else "RGB")
        kw = {"jpg": {"quality": 92, "optimize": True}, "webp": {"quality": 88, "method": 5}, "png": {"optimize": True},
              "ico": {"sizes": [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]}, "pdf": {"resolution": 150}}.get(cle, {})
        im.save(d, **kw); progres(1); return [d]
    if cat == "pdf":
        if cle == "png":
            dossier = destination(f, ""); os.makedirs(dossier, exist_ok=True)
            subprocess.run(["pdftoppm", "-r", "150", "-png", f, os.path.join(dossier, "page")], check=True, timeout=1800); progres(1); return [dossier]
        if cle == "txt":
            d = destination(f, ".txt"); subprocess.run(["pdftotext", "-layout", f, d], check=True, timeout=600); progres(1); return [d]
    if cat == "document" and cle == "pdf":
        lo = shutil.which("libreoffice") or shutil.which("soffice")
        if not lo: raise RuntimeError("LibreOffice n'est pas installé (Logiciels › LibreOffice)")
        dossier = os.path.dirname(f) or "."
        tmp = tempfile.mkdtemp(prefix="xiii-conv-")
        subprocess.run([lo, "--headless", "--convert-to", "pdf", "--outdir", tmp, f], capture_output=True, timeout=600)
        g = os.path.join(tmp, os.path.splitext(os.path.basename(f))[0] + ".pdf")
        if not os.path.exists(g): raise RuntimeError("conversion refusée par LibreOffice")
        d = destination(f, ".pdf"); shutil.move(g, d); progres(1); return [d]
    if cat in ("audio", "video"):
        A = {"mp3": ["-vn", "-c:a", "libmp3lame", "-q:a", "2"], "m4a": ["-vn", "-c:a", "aac", "-b:a", "192k"], "flac": ["-vn", "-c:a", "flac"],
             "wav": ["-vn", "-c:a", "pcm_s16le"], "ogg": ["-vn", "-c:a", "libvorbis", "-q:a", "6"], "opus": ["-vn", "-c:a", "libopus", "-b:a", "128k"],
             "mp4": ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"],
             "mp4-h265": ["-c:v", "libx265", "-preset", "fast", "-crf", "24", "-tag:v", "hvc1", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart"],
             "mp4-leger": ["-vf", "scale='min(1280,iw)':-2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "27", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart"],
             "webm": ["-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "33", "-row-mt", "1", "-deadline", "good", "-cpu-used", "4", "-c:a", "libopus", "-b:a", "128k"],
             "mov-prores": ["-c:v", "prores_ks", "-profile:v", "2", "-pix_fmt", "yuv422p10le", "-c:a", "pcm_s16le"],
             "gif": ["-vf", "fps=12,scale='min(720,iw)':-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4", "-an"]}[cle]
        suff = {"mp4-leger": " (léger)", "mp4-h265": " (H.265)", "mov-prores": " (ProRes)"}.get(cle, "")
        d = destination(f, ext, suff); ffmpeg(f, d, A, progres); progres(1); return [d]
    raise RuntimeError("conversion non prévue")


# ------------------------------------------------------------------ fenêtre
class Convertisseur(Gtk.Application):
    def __init__(self, fichiers, vers=None):
        super().__init__(application_id="fr.xiii.convertir", flags=Gio.ApplicationFlags.NON_UNIQUE); self.F = list(fichiers); self.vers = vers

    def do_activate(self):
        from .ui import boite, label, bouton, ico, vider
        from .appli import preparer
        self.U = dict(boite=boite, label=label, bouton=bouton, ico=ico, vider=vider)
        preparer(""".tuile-format { border-radius: 12px; padding: 12px; min-width: 150px; } .tuile-format:hover { background: alpha(@accent_bg_color, .18); }
                    .depot { border: 2px dashed alpha(currentColor, .25); border-radius: 12px; padding: 18px; }""")
        w = Gtk.ApplicationWindow(application=self, title="Convertisseur XIII"); w.set_default_size(760, 560); self.w = w
        v = boite(True, 12, margin_top=20, margin_bottom=16, margin_start=24, margin_end=24); w.set_child(v)
        h = boite(False, 12); h.append(ico("repeat", 30, "c")); h.append(label("Convertisseur XIII", "page-titre", hexpand=True))
        h.append(bouton("Ajouter des fichiers", "plus", "fantome", rappel=self.ajouter)); v.append(h)
        self.liste = boite(True, 6); sc = Gtk.ScrolledWindow(vexpand=True, min_content_height=150); sc.set_child(self.liste); v.append(sc)
        self.titre_f = label("Convertir en :", "groupe-titre"); v.append(self.titre_f)
        self.grille = Gtk.FlowBox(max_children_per_line=4, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, row_spacing=6, column_spacing=6)
        v.append(self.grille)
        self.l = label("", "attenue", wrap=True); v.append(self.l)
        dt = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        dt.connect("drop", lambda t, val, x, y: (self.F.extend(f.get_path() for f in val.get_files() if f.get_path()), self.remplir(), True)[2]); w.add_controller(dt)
        self.remplir(); w.present()
        if self.vers and self.F: GLib.idle_add(lambda: (self.lancer(self.vers), False)[1])

    def remplir(self):
        U = self.U; U["vider"](self.liste); U["vider"](self.grille); self.lignes = {}
        if not self.F:
            d = U["boite"](True, 6, "depot"); d.append(U["label"]("Glissez des fichiers ici (images, sons, vidéos, documents), ou « Ajouter des fichiers ».", "attenue", xalign=.5, wrap=True))
            self.liste.append(d); self.titre_f.set_visible(False); return
        for f in self.F:
            r = U["boite"](False, 10); r.append(U["label"](os.path.basename(f), hexpand=True, ellipsize=True))
            pb = Gtk.ProgressBar(); pb.set_size_request(160, -1); pb.set_valign(Gtk.Align.CENTER); r.append(pb)
            st = U["label"]("", "attenue", "petit"); st.set_size_request(120, -1); r.append(st)
            self.liste.append(r); self.lignes[f] = (pb, st)
        F = formats_pour(self.F); self.titre_f.set_visible(True)
        self.titre_f.set_text("Convertir en :" if F else "Ces fichiers ne peuvent pas être convertis ensemble (mélange de types ?)")
        for k in F:
            _c, ext, nom, desc, ic = FORMATS[k]
            b = Gtk.Button(); b.add_css_class("tuile-format"); b.add_css_class("plat")
            bx = U["boite"](True, 2); hh = U["boite"](False, 8); hh.append(U["ico"](ic, 18, "c")); hh.append(U["label"](nom, "gras")); bx.append(hh)
            bx.append(U["label"](desc, "attenue", "petit", wrap=True)); b.set_child(bx); b.connect("clicked", lambda _b, k=k: self.lancer(k)); self.grille.append(b)

    def ajouter(self):
        d = Gtk.FileDialog(title="Fichiers à convertir")
        def fini(dlg, res):
            try: L = dlg.open_multiple_finish(res)
            except Exception: return
            self.F.extend(L.get_item(i).get_path() for i in range(L.get_n_items())); self.remplir()
        d.open_multiple(self.w, None, fini)

    def lancer(self, cle):
        self.grille.set_sensitive(False); self.l.set_text("Conversion en %s…" % FORMATS[cle][2])
        F = list(self.F)
        def tache():
            faits, err = [], []
            if cle == "pdf" and all(categorie(f) == "image" for f in F) and len(F) > 1:     # plusieurs images → un seul PDF
                from PIL import Image, ImageOps
                ims = [ImageOps.exif_transpose(Image.open(f)).convert("RGB") for f in F]; d = destination(F[0], ".pdf", " (et %d autres)" % (len(F) - 1))
                ims[0].save(d, save_all=True, append_images=ims[1:], resolution=150)
                for f in F: GLib.idle_add(self.maj, f, 1, "✓")
                return [d], []
            for f in F:
                GLib.idle_add(self.maj, f, 0, "en cours…")
                try:
                    faits += convertir(f, cle, lambda x, f=f: GLib.idle_add(self.maj, f, x, "%d %%" % (x * 100)))
                    GLib.idle_add(self.maj, f, 1, "✓")
                except Exception as e:
                    err.append((f, str(e))); GLib.idle_add(self.maj, f, 0, "échec")
            return faits, err
        def fini(r):
            self.grille.set_sensitive(True)
            if isinstance(r, Exception): self.l.set_text("Échec : %s. Réessayez ; si ça persiste, lancez Diagnostic XIII." % r); return
            faits, err = r
            self.l.set_text("%d fichier(s) converti(s), rangés à côté des originaux." % len(faits) + ("  Échecs : " + " ; ".join("%s : %s" % (os.path.basename(f), e) for f, e in err) if err else ""))
            subprocess.Popen(["notify-send", "-a", "Convertisseur XIII", "-i", "emblem-default", "Conversion terminée", "%d fichier(s) en %s" % (len(faits), FORMATS[cle][2])], stderr=subprocess.DEVNULL)
        from . import systeme as S
        S.en_fond(tache, fini)

    def maj(self, f, x, t):
        if f in self.lignes: self.lignes[f][0].set_fraction(x); self.lignes[f][1].set_text(t)
        return False


def main():
    a = sys.argv[1:]; vers = None
    if "--vers" in a:
        i = a.index("--vers"); vers = a[i + 1]; del a[i:i + 2]
    F = [Gio.File.new_for_uri(x).get_path() if x.startswith("file://") else x for x in a]
    sys.exit(Convertisseur([f for f in F if f and os.path.exists(f)], vers).run(sys.argv[:1]))
