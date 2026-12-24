# OS XIII — Photos XIII : visionneuse rapide. Navigation instantanée (images voisines préchargées), RAW (aperçu intégré
# au fichier : Canon, Nikon, Sony, Fujifilm, DNG…), notation 0 à 5 étoiles (fichier .xmp lu par darktable, Lightroom,
# Bridge, Capture One), comparaison côte à côte, infos de prise de vue, bande de miniatures.
# ← → : photo précédente / suivante · 0-5 : note · C : comparer (↑ ↓ : photo de droite) · Z : 100 % · I : infos · T : texte dans la photo · F : plein écran · Suppr : corbeille
# Application développée par Matthieu Lamotte.
import os, sys, json, subprocess, threading, hashlib, collections
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Gio, GdkPixbuf
from .ui import *
from . import config
from .appli import preparer


def S_detacher(cmd):
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

IMAGES = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".heic", ".heif", ".avif")
RAW = (".cr2", ".cr3", ".nef", ".nrw", ".arw", ".srf", ".sr2", ".raf", ".dng", ".orf", ".rw2", ".pef", ".srw", ".x3f", ".3fr", ".iiq", ".rwl")
CACHE = os.path.expanduser("~/.cache/xiii/photos")


def est_image(p): return p.lower().endswith(IMAGES + RAW)


def source_affichable(p):
    """Fichier lisible par GdkPixbuf : la photo, ou l'aperçu JPEG intégré au RAW (extrait une fois, mis en cache)."""
    if not p.lower().endswith(RAW): return p
    os.makedirs(CACHE, exist_ok=True)
    c = os.path.join(CACHE, hashlib.md5(("%s:%s" % (p, os.path.getmtime(p))).encode()).hexdigest() + ".jpg")
    if not os.path.exists(c):
        for tag in ("-JpgFromRaw", "-PreviewImage", "-OtherImage", "-ThumbnailImage"):
            d = subprocess.run(["exiftool", "-b", tag, p], capture_output=True, timeout=30).stdout
            if len(d) > 20000: open(c, "wb").write(d); break
        else:
            return None
        # orientation de l'appareil appliquée à l'aperçu
        o = subprocess.run(["exiftool", "-n", "-s3", "-Orientation", p], capture_output=True, text=True).stdout.strip()
        if o: subprocess.run(["exiftool", "-overwrite_original", "-n", "-Orientation=" + o, c], capture_output=True)
    return c


def charger(p, l, h):
    s = source_affichable(p)
    if not s: raise OSError("aperçu RAW introuvable")
    pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(s, l, h, True)
    pb = pb.apply_embedded_orientation() or pb
    return Gdk.Texture.new_for_pixbuf(pb)


def xmp(p): return os.path.splitext(p)[0] + ".xmp"


def lire_note(p):
    try: return int(os.getxattr(p, "user.xiii.note"))
    except (OSError, ValueError): pass
    try:
        for f in (xmp(p), p):
            if os.path.exists(f):
                o = subprocess.run(["exiftool", "-s3", "-XMP:Rating", f], capture_output=True, text=True, timeout=10).stdout.strip()
                if o: return int(float(o))
    except Exception: pass
    return 0


def ecrire_note(p, n):
    try: os.setxattr(p, "user.xiii.note", str(n).encode())
    except OSError: pass
    f = xmp(p)
    if os.path.exists(f): subprocess.run(["exiftool", "-overwrite_original", "-XMP:Rating=%d" % n, f], capture_output=True)
    else: subprocess.run(["exiftool", "-XMP:Rating=%d" % n, "-o", f, p], capture_output=True)


def infos(p):
    try:
        d = json.loads(subprocess.run(["exiftool", "-j", "-Model", "-LensModel", "-LensID", "-ISO", "-FNumber", "-ExposureTime", "-FocalLength", "-DateTimeOriginal",
                                       "-ImageSize", "-FileSize", "-Make", p], capture_output=True, text=True, timeout=15).stdout)[0]
    except Exception:
        return []
    mk, md = d.get("Make") or "", d.get("Model") or ""
    L = [("Appareil", md if md.lower().startswith(mk.split(" ")[0].lower()) else (mk + " " + md).strip()),
         ("Objectif", d.get("LensModel") or d.get("LensID")), ("Réglages", " · ".join(x for x in (("ISO %s" % d["ISO"]) if d.get("ISO") else "", ("f/%s" % d["FNumber"]) if d.get("FNumber") else "",
         ("%s s" % d["ExposureTime"]) if d.get("ExposureTime") else "", d.get("FocalLength") or "") if x)), ("Prise le", (d.get("DateTimeOriginal") or "").replace(":", "/", 2)),
         ("Taille", " · ".join(x for x in (d.get("ImageSize"), d.get("FileSize")) if x))]
    return [(k, str(v)) for k, v in L if v]


class Vue:
    """Une photo affichée (ajustée à la fenêtre, ou à 100 % avec défilement)."""
    def __init__(self):
        self.pic = Gtk.Picture(content_fit=Gtk.ContentFit.CONTAIN, can_shrink=True, hexpand=True, vexpand=True)
        self.sc = Gtk.ScrolledWindow(hexpand=True, vexpand=True); self.sc.set_child(self.pic); self.sc.add_css_class("ph-fond")
        self.etoiles = label("", "ph-etoiles"); self.etoiles.set_halign(Gtk.Align.CENTER); self.etoiles.set_valign(Gtk.Align.END); self.etoiles.set_margin_bottom(14)
        self.nom = label("", "ph-nom"); self.nom.set_halign(Gtk.Align.START); self.nom.set_valign(Gtk.Align.START); self.nom.set_margin_start(12); self.nom.set_margin_top(10)
        self.w = Gtk.Overlay(); self.w.set_child(self.sc); self.w.add_overlay(self.etoiles); self.w.add_overlay(self.nom)
        self.reel = False

    def montrer(self, tex, p, note):
        self.pic.set_paintable(tex); self.nom.set_text(os.path.basename(p)); self.afficher_note(note)

    def afficher_note(self, n): self.etoiles.set_text("★" * n + "☆" * (5 - n) if n else "")

    def zoom(self, reel):
        self.reel = reel
        self.pic.set_can_shrink(not reel); self.pic.set_content_fit(Gtk.ContentFit.SCALE_DOWN if reel else Gtk.ContentFit.CONTAIN)


class Photos(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="fr.xiii.photos", flags=Gio.ApplicationFlags.HANDLES_OPEN | Gio.ApplicationFlags.NON_UNIQUE)
        self.L = []; self.i = 0; self.cache = collections.OrderedDict(); self.comparer = False; self.j = None; self.notes = {}

    def do_open(self, files, n, hint):
        p = files[0].get_path(); self.depart(p)

    def do_activate(self):
        self.depart(None)

    def depart(self, p):
        if p and os.path.isdir(p): d, p = p, None
        elif p: d = os.path.dirname(p)
        else:
            d = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) or os.path.expanduser("~")
        try: self.L = sorted((os.path.join(d, x) for x in os.listdir(d) if est_image(x) and not x.startswith(".")), key=lambda x: x.lower())
        except OSError: self.L = []
        self.i = self.L.index(p) if p in self.L else 0
        self.fenetre(); self.afficher()

    def fenetre(self):
        preparer(".ph-fond { background: #0c0b0a; } .ph-etoiles { font-size: 26px; color: #f0b378; text-shadow: 0 1px 4px black; }"
                 " .ph-nom { background: alpha(black, .55); color: white; border-radius: 6px; padding: 3px 8px; font-weight: 600; }"
                 " .ph-bande { background: #141210; padding: 6px; } .ph-mini { padding: 2px; border-radius: 6px; border: 2px solid transparent; background: transparent; }"
                 " .ph-mini.actif { border-color: #f0b378; } .ph-texte, .ph-texte text { background: transparent; } .ph-infos { background: " + theme.palette(config.charger())["panneau_plein"] + "; box-shadow: 0 2px 14px alpha(black, .35); padding: 14px; border-radius: 12px; }")
        w = Gtk.ApplicationWindow(application=self, title="Photos XIII", default_width=1400, default_height=900); self.win = w
        v = boite(True, 0)
        barre = boite(False, 6, margin_start=12, margin_end=12, margin_top=8, margin_bottom=8)
        self.titre = label("", "gras", hexpand=True, ellipsize=True); barre.append(self.titre)
        for ic, tip, f in (("chevron-left", "Précédente (←)", lambda: self.aller(-1)), ("chevron-right", "Suivante (→)", lambda: self.aller(1)),
                           ("columns-2", "Comparer côte à côte (C)", self.basculer_comparer), ("scan", "100 % / ajuster (Z ou double-clic)", self.basculer_zoom),
                           ("info", "Infos de prise de vue (I)", self.basculer_infos), ("scan-text", "Texte dans la photo : sélectionner, copier, liens (T)", self.basculer_texte),
                           ("sliders-horizontal", "Retoucher : recadrer, redresser, lumière, filtres (E)", self.basculer_retouche), ("image-up", "Agrandir ×2 / ×4 par IA (U)", self.agrandir),
                           ("trash-2", "Mettre à la corbeille (Suppr)", self.supprimer),
                           ("external-link", "Ouvrir avec… (darktable, GIMP…)", self.ouvrir_avec), ("maximize", "Plein écran (F)", self.plein_ecran)):
            barre.append(bouton(None, ic, "plat", tip=tip, rappel=f))
        v.append(barre)
        self.a = Vue(); self.b = Vue()
        gd = Gtk.GestureDrag(); dep = [0, 0]                                     # gomme magique : peindre sur la photo
        gd.connect("drag-begin", lambda g, x, y: (dep.__setitem__(slice(0, 2), [x, y]), self.gomme_point(x, y, True) or g.set_state(Gtk.EventSequenceState.DENIED)))
        gd.connect("drag-update", lambda _g, dx, dy: self.gomme_point(dep[0] + dx, dep[1] + dy, False))
        self.a.pic.add_controller(gd)
        self.zone = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL, wide_handle=True, vexpand=True); self.zone.set_start_child(self.a.w); self.zone.set_resize_start_child(True)
        ov = Gtk.Overlay(); ov.set_child(self.zone)
        self.p_infos = boite(True, 4, "ph-infos", halign=Gtk.Align.END, valign=Gtk.Align.START, margin_top=12, margin_end=12); self.p_infos.set_visible(False); ov.add_overlay(self.p_infos)
        # texte dans la photo : cadres des lignes reconnues par-dessus l'image + panneau du texte sélectionnable
        self.texte_on = False; self.ocr = {}; self.ligne_survol = None
        self.calque = Gtk.DrawingArea(hexpand=True, vexpand=True); self.calque.set_draw_func(self.dessiner_texte); self.calque.set_can_target(False)
        self.a.w.add_overlay(self.calque)
        self.p_texte = boite(True, 8, "ph-infos", "ph-panneau-texte", halign=Gtk.Align.END, valign=Gtk.Align.FILL, margin_top=12, margin_end=12, margin_bottom=12)
        self.p_texte.set_size_request(340, -1); self.p_texte.set_visible(False); ov.add_overlay(self.p_texte)
        gt = Gtk.GestureClick(); gt.connect("released", self.clic_texte); self.a.w.add_controller(gt)
        self.p_retouche = boite(True, 8, "ph-infos", "ph-panneau-texte", halign=Gtk.Align.END, valign=Gtk.Align.FILL, margin_top=12, margin_end=12, margin_bottom=12)
        self.p_retouche.set_size_request(320, -1); self.p_retouche.set_visible(False); ov.add_overlay(self.p_retouche); self.retouche = None
        mt = Gtk.EventControllerMotion(); mt.connect("motion", self.survol_texte); self.a.w.add_controller(mt)
        v.append(ov)
        self.bande = boite(False, 4, "ph-bande"); bs = Gtk.ScrolledWindow(vscrollbar_policy=Gtk.PolicyType.NEVER); bs.set_child(self.bande); bs.set_size_request(-1, 96); self.bs = bs
        v.append(bs)
        w.set_child(v)
        k = Gtk.EventControllerKey(); k.connect("key-pressed", self.touche); w.add_controller(k)
        g = Gtk.GestureClick(); g.connect("pressed", lambda g_, n, x, y: self.basculer_zoom() if n == 2 else None); self.a.w.add_controller(g)
        w.present()
        self.construire_bande()

    def texture(self, p):
        if p in self.cache: self.cache.move_to_end(p); return self.cache[p]
        return None

    def precharger(self, p):
        if p in self.cache or not p: return
        def fond():
            try: t = charger(p, 2560, 1600)
            except Exception: t = None
            GLib.idle_add(self.ranger, p, t)
        threading.Thread(target=fond, daemon=True).start()

    def ranger(self, p, t):
        if t is None: return False
        if self.retouche is not None and p == getattr(self, "ret_p", None): self.cache[p] = t; return False     # l'aperçu de la retouche reste affiché
        self.cache[p] = t
        while len(self.cache) > 12: self.cache.popitem(last=False)
        if self.L and self.L[self.i] == p: self.a.montrer(t, p, self.note(p))
        if self.comparer and self.j is not None and self.L[self.j] == p: self.b.montrer(t, p, self.note(p))
        return False

    def note(self, p):
        if p not in self.notes:
            self.notes[p] = 0
            threading.Thread(target=lambda: (self.notes.__setitem__(p, lire_note(p)), GLib.idle_add(self.maj_notes)), daemon=True).start()
        return self.notes[p]

    def maj_notes(self):
        if self.L: self.a.afficher_note(self.notes.get(self.L[self.i], 0))
        if self.comparer and self.j is not None: self.b.afficher_note(self.notes.get(self.L[self.j], 0))
        return False

    def afficher(self):
        if not self.L:
            self.titre.set_text("Aucune photo dans ce dossier"); return
        p = self.L[self.i]
        self.titre.set_text("%s   ·   %d / %d" % (os.path.basename(p), self.i + 1, len(self.L)))
        t = self.texture(p)
        if t: self.a.montrer(t, p, self.note(p))
        else: self.a.pic.set_paintable(None); self.a.nom.set_text(os.path.basename(p) + " — chargement…"); self.precharger(p)
        for d in (1, -1, 2):    # navigation instantanée : les voisines sont déjà prêtes
            k = self.i + d
            if 0 <= k < len(self.L): self.precharger(self.L[k])
        if self.comparer:
            if self.j is None or self.j == self.i: self.j = min(len(self.L) - 1, self.i + 1)
            q = self.L[self.j]; t2 = self.texture(q)
            if t2: self.b.montrer(t2, q, self.note(q))
            else: self.precharger(q)
        if self.p_infos.get_visible(): self.remplir_infos()
        if self.texte_on: self.analyser_texte()
        self.marquer_bande()

    def aller(self, d):
        if not self.L: return
        if self.retouche is not None: self.retouche = None; self.p_retouche.set_visible(False)
        self.i = max(0, min(len(self.L) - 1, self.i + d)); self.afficher()

    def touche(self, c, kv, code, st):
        ch = Gdk.keyval_to_unicode(kv)
        if kv in (Gdk.KEY_Right, Gdk.KEY_space, Gdk.KEY_Page_Down): self.aller(1)
        elif kv in (Gdk.KEY_Left, Gdk.KEY_BackSpace, Gdk.KEY_Page_Up): self.aller(-1)
        elif kv == Gdk.KEY_Home: self.i = 0; self.afficher()
        elif kv == Gdk.KEY_End: self.i = len(self.L) - 1; self.afficher()
        elif ch and chr(ch) in "012345" and not (st & Gdk.ModifierType.CONTROL_MASK): self.noter(int(chr(ch)))
        elif kv in (Gdk.KEY_c, Gdk.KEY_C): self.basculer_comparer()
        elif kv in (Gdk.KEY_i, Gdk.KEY_I): self.basculer_infos()
        elif kv in (Gdk.KEY_t, Gdk.KEY_T): self.basculer_texte()
        elif kv in (Gdk.KEY_e, Gdk.KEY_E): self.basculer_retouche()
        elif kv in (Gdk.KEY_u, Gdk.KEY_U): self.agrandir()
        elif kv in (Gdk.KEY_f, Gdk.KEY_F, Gdk.KEY_F11): self.plein_ecran()
        elif kv == Gdk.KEY_Delete: self.supprimer()
        elif kv in (Gdk.KEY_z, Gdk.KEY_Z): self.basculer_zoom()
        elif kv == Gdk.KEY_Escape:
            if self.win.is_fullscreen(): self.win.unfullscreen()
            else: self.win.close()
        elif kv in (Gdk.KEY_Up, Gdk.KEY_Down) and self.comparer:
            self.j = max(0, min(len(self.L) - 1, (self.j or 0) + (1 if kv == Gdk.KEY_Down else -1))); self.afficher()
        else: return False
        return True

    def noter(self, n):
        if not self.L: return
        p = self.L[self.i]; self.notes[p] = n; self.a.afficher_note(n)
        threading.Thread(target=ecrire_note, args=(p, n), daemon=True).start()
        self.marquer_bande()

    def basculer_comparer(self):
        self.comparer = not self.comparer
        if self.comparer:
            self.zone.set_end_child(self.b.w); self.j = min(len(self.L) - 1, self.i + 1)
            GLib.idle_add(lambda: (self.zone.set_position(self.zone.get_width() // 2), False)[1])
        else:
            self.zone.set_end_child(None)
        self.afficher()

    def basculer_zoom(self):
        for v_ in (self.a, self.b): v_.zoom(not v_.reel)
        if self.a.reel and self.L:     # 100 % : on recharge en pleine définition
            p = self.L[self.i]
            def fond():
                try: t = charger(p, 12000, 12000)
                except Exception: return
                GLib.idle_add(lambda: (self.a.pic.set_paintable(t), False)[1])
            threading.Thread(target=fond, daemon=True).start()

    def agrandir(self):
        if self.L: subprocess.Popen(["xiii-agrandir", self.L[self.i]], start_new_session=True)

    # ---------------------------------------------------------------- retouche (recadrer, redresser, lumière, filtres)
    def basculer_retouche(self):
        if self.retouche is not None:
            self.retouche = None; self.p_retouche.set_visible(False); self.afficher(); return
        if not self.L: return
        from . import retouche as RT
        p = self.L[self.i]
        try: self.ret_img, _ex = RT.ouvrir(source_affichable(p), 1600)
        except Exception as e: self.titre.set_text("Retouche impossible : %s" % e); return
        self.retouche = dict(RT.DEFAUT, gomme=[]); self.avant_apres = None; self.gomme_on = False; self.ret_p = p; self.p_texte.set_visible(False); self.texte_on = False
        self.construire_retouche(); self.p_retouche.set_visible(True); self.apercu_retouche()

    def construire_retouche(self):
        from . import retouche as RT
        v = self.p_retouche; vider(v); r = self.retouche
        h = boite(False, 8); h.append(ico("sliders-horizontal", 18, "c")); h.append(label("Retoucher", "gras", hexpand=True))
        h.append(bouton(None, "x", "plat", tip="Fermer sans enregistrer (E)", rappel=self.basculer_retouche)); v.append(h)
        c = boite(True, 8); sc = Gtk.ScrolledWindow(vexpand=True); sc.set_child(c); v.append(sc)
        rr = boite(False, 6); c.append(rr)
        rr.append(bouton(None, "rotate-ccw", "fantome", tip="Pivoter à gauche", rappel=lambda: self.regler_retouche(rotation=(r["rotation"] - 90) % 360)))
        rr.append(bouton(None, "rotate-cw", "fantome", tip="Pivoter à droite", rappel=lambda: self.regler_retouche(rotation=(r["rotation"] + 90) % 360)))
        fm = Gtk.DropDown.new_from_strings([n for _k, n, _v in RT.FORMATS]); fm.set_selected([k for k, _n, _v in RT.FORMATS].index(r["format"])); fm.set_hexpand(True)
        fm.connect("notify::selected", lambda d, _p: self.regler_retouche(format=RT.FORMATS[d.get_selected()][0])); rr.append(fm)
        for cle, nom, mini, maxi in (("redresser", "Redresser", -15, 15), ("lumiere", "Lumière", -1, 1), ("contraste", "Contraste", -1, 1), ("saturation", "Saturation", -1, 1),
                                     ("chaleur", "Chaleur", -1, 1), ("nettete", "Netteté / flou", -1, 1), ("vignette", "Vignettage", 0, 1)):
            c.append(label(nom, "petit", "attenue"))
            s_ = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, mini, maxi, (maxi - mini) / 100); s_.set_value(r[cle]); s_.set_draw_value(False)
            if mini < 0: s_.add_mark(0, Gtk.PositionType.BOTTOM, None)
            s_.connect("value-changed", lambda s_, cle=cle: self.regler_retouche(**{cle: round(s_.get_value(), 3)})); c.append(s_)
        aa = boite(False, 8); c.append(aa); pos = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, .01); pos.set_value(self.avant_apres if self.avant_apres is not None else .5); pos.set_hexpand(True)
        pos.set_sensitive(self.avant_apres is not None); pos.set_tooltip_text("Position de la séparation"); pos.update_property([Gtk.AccessibleProperty.LABEL], ["Position de la séparation"])
        bt = Gtk.ToggleButton(label="Avant / après", active=self.avant_apres is not None); bt.set_tooltip_text("À gauche l'original, à droite la retouche")
        bt.connect("toggled", lambda b: (setattr(self, "avant_apres", pos.get_value() if b.get_active() else None), pos.set_sensitive(b.get_active()), self.apercu_retouche()))
        pos.connect("value-changed", lambda s: self.avant_apres is not None and (setattr(self, "avant_apres", s.get_value()), self.apercu_retouche())); aa.append(bt); aa.append(pos)
        c.append(label("Filtre", "petit", "attenue"))
        fl = Gtk.FlowBox(max_children_per_line=3, selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, row_spacing=4, column_spacing=4)
        for k, n in RT.FILTRES:
            b = Gtk.ToggleButton(label=n, active=r["filtre"] == k); b.connect("toggled", lambda b, k=k: b.get_active() and self.regler_retouche(filtre=k, _refaire=True)); fl.append(b)
        c.append(fl)
        c.append(label("Gomme magique", "petit", "attenue"))
        gg = boite(False, 6); c.append(gg)
        tg = Gtk.ToggleButton(label="Peindre ce qu'il faut effacer", active=self.gomme_on, hexpand=True); tg.set_tooltip_text("Passez sur l'objet à effacer, il disparaît")
        tg.connect("toggled", lambda b: setattr(self, "gomme_on", b.get_active())); gg.append(tg)
        gg.append(bouton(None, "undo-2", "fantome", tip="Annuler le dernier coup de gomme", rappel=lambda: r.get("gomme") and (r["gomme"].pop(), self.regler_retouche())))
        self.taille_gomme = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0.005, 0.08, 0.005); self.taille_gomme.set_value(0.02)
        self.taille_gomme.set_draw_value(False); self.taille_gomme.set_tooltip_text("Taille de la gomme"); c.append(self.taille_gomme)
        b = boite(False, 6); b.append(bouton("Réinitialiser", None, "fantome", rappel=lambda: (self.retouche.update(RT.DEFAUT, gomme=[]), self.construire_retouche(), self.apercu_retouche())))
        b.append(bouton("Enregistrer une copie", "check", "pilule", rappel=self.enregistrer_retouche)); v.append(b)
        v.append(label("L'original n'est pas modifié.", "attenue", "petit"))

    def gomme_point(self, x, y, nouveau):
        """x, y dans l'image affichée (Gtk.Picture, ajustée « contenir ») → fractions de l'image retouchée"""
        if self.retouche is None or not getattr(self, "gomme_on", False): return False
        pic = self.a.pic; pa = pic.get_paintable()
        if not pa: return False
        W, H = pic.get_width(), pic.get_height(); w, h = pa.get_intrinsic_width(), pa.get_intrinsic_height()
        k = min(W / w, H / h); ox, oy = (W - w * k) / 2, (H - h * k) / 2
        fx, fy = (x - ox) / (w * k), (y - oy) / (h * k)
        if not (0 <= fx <= 1 and 0 <= fy <= 1): return False
        g = self.retouche.setdefault("gomme", []); pt = (round(fx, 4), round(fy, 4), self.taille_gomme.get_value())
        if nouveau or not g or abs(g[-1][0] - fx) + abs(g[-1][1] - fy) > pt[2] / 2: g.append(pt); self.regler_retouche()
        return True

    def regler_retouche(self, _refaire=False, **kw):
        if self.retouche is None: return
        self.retouche.update(kw)
        if _refaire: self.construire_retouche()
        if getattr(self, "_ret_src", None): GLib.source_remove(self._ret_src)
        self._ret_src = GLib.timeout_add(90, lambda: (setattr(self, "_ret_src", None), self.apercu_retouche(), False)[2])

    def apercu_retouche(self):
        from . import retouche as RT
        r = dict(self.retouche); img = self.ret_img; self._ret_n = getattr(self, "_ret_n", 0) + 1; n = self._ret_n
        def fond():
            try:
                im = RT.appliquer(img, r); sep = self.avant_apres
                if sep is not None:          # même cadrage des deux côtés : à gauche l'original, à droite la retouche
                    from PIL import ImageDraw
                    a = RT.appliquer(img, dict(RT.DEFAUT, gomme=[], rotation=r["rotation"], redresser=r["redresser"], format=r["format"])); x = int(im.width * sep)
                    im = im.copy(); im.paste(a.crop((0, 0, x, im.height)), (0, 0)); ImageDraw.Draw(im).line((x, 0, x, im.height), fill=(255, 255, 255), width=max(2, im.width // 500))
            except Exception as e: return GLib.idle_add(self.titre.set_text, "Retouche : %s" % e)
            pb = GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(im.tobytes()), GdkPixbuf.Colorspace.RGB, False, 8, im.width, im.height, im.width * 3)
            GLib.idle_add(lambda: (self.a.pic.set_paintable(Gdk.Texture.new_for_pixbuf(pb)) if n == self._ret_n and self.retouche is not None else None, False)[1])
        threading.Thread(target=fond, daemon=True).start()

    def enregistrer_retouche(self):
        from . import retouche as RT
        p, r = self.ret_p, dict(self.retouche); self.titre.set_text("Enregistrement…")
        def fond():
            try: d = RT.enregistrer_copie(source_affichable(p), r)
            except Exception as e: return GLib.idle_add(self.titre.set_text, "Enregistrement impossible : %s" % e)
            def fini():
                self.retouche = None; self.p_retouche.set_visible(False)
                if os.path.dirname(d) == os.path.dirname(p) and d not in self.L:
                    self.L.insert(self.i + 1, d); self.construire_bande()
                self.i = self.L.index(d) if d in self.L else self.i; self.afficher(); self.titre.set_text("✓ Copie enregistrée : " + os.path.basename(d))
            GLib.idle_add(fini)
        threading.Thread(target=fond, daemon=True).start()

    # ---------------------------------------------------------------- texte dans la photo (Texte en direct)
    def basculer_texte(self):
        self.texte_on = not self.texte_on
        self.p_texte.set_visible(self.texte_on); self.calque.queue_draw()
        if self.texte_on: self.analyser_texte()

    def analyser_texte(self):
        if not self.L: return
        p = self.L[self.i]; vider(self.p_texte)
        h = boite(False, 8); h.append(ico("scan-text", 18, "c")); h.append(label("Texte dans la photo", "gras", hexpand=True))
        h.append(bouton(None, "x", "plat", tip="Fermer (T)", rappel=self.basculer_texte)); self.p_texte.append(h)
        if p in self.ocr: return self.remplir_texte(p)
        self.p_texte.append(Gtk.Spinner(spinning=True, halign=Gtk.Align.CENTER)); self.p_texte.append(label("Lecture du texte…", "attenue", "petit", xalign=.5))
        def fond():
            from . import texte_image
            try:
                src = source_affichable(p)
                pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(src, 2600, 2600, True); pb = pb.apply_embedded_orientation() or pb   # même orientation qu'à l'écran
                tmp = os.path.join(CACHE, "ocr-%d.png" % os.getpid()); os.makedirs(CACHE, exist_ok=True); pb.savev(tmp, "png", [], [])
                r = texte_image.analyser(tmp)
                if r is not None: r["taille"] = (pb.get_width(), pb.get_height())
            except Exception as e:
                r = {"erreur": str(e)}
            GLib.idle_add(fini, r)
        def fini(r):
            self.ocr[p] = r
            if self.texte_on and self.L and self.L[self.i] == p: vider(self.p_texte); self.p_texte.append(h); self.remplir_texte(p)
        threading.Thread(target=fond, daemon=True).start()

    def remplir_texte(self, p):
        r = self.ocr.get(p); self.calque.queue_draw()
        if r is None: self.p_texte.append(label("La reconnaissance de texte (tesseract) n'est pas installée.", "attenue", wrap=True)); return
        if r.get("erreur"): self.p_texte.append(label("Lecture impossible : " + r["erreur"], "attenue", wrap=True)); return
        for sorte, v in r["actions"]:
            ic, t, f = {"lien": ("external-link", "Ouvrir " + v[:40], lambda v=v: S_detacher(["xdg-open", v])),
                        "mail": ("mail", "Écrire à " + v, lambda v=v: S_detacher(["xdg-open", "mailto:" + v])),
                        "tel": ("phone", "Copier le numéro " + v, lambda v=v: self.copier(v, "Numéro copié")),
                        "qr": ("qr-code", "QR code : " + v[:40], lambda v=v: S_detacher(["xdg-open", v]) if v.startswith("http") else self.copier(v, "Contenu du QR code copié"))}[sorte]
            self.p_texte.append(bouton(t, ic, "fantome", rappel=f))
        if not r["texte"]:
            self.p_texte.append(label("Aucun texte trouvé dans cette photo.", "attenue", wrap=True)); return
        tv = Gtk.TextView(editable=False, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR, vexpand=True); tv.get_buffer().set_text(r["texte"])
        tv.add_css_class("ph-texte"); sc = Gtk.ScrolledWindow(vexpand=True); sc.set_child(tv); self.p_texte.append(sc)
        self.p_texte.append(bouton("Tout copier", "copy", "pilule", rappel=lambda: self.copier(r["texte"], "Texte copié")))
        self.p_texte.append(label("Sélectionnez une partie du texte (Ctrl + C), ou cliquez sur une ligne dans la photo pour la copier.", "attenue", "petit", wrap=True))

    def copier(self, t, msg):
        Gdk.Display.get_default().get_clipboard().set_text(t)
        ancien = self.titre.get_text(); self.titre.set_text("✓ " + msg)
        GLib.timeout_add(1600, lambda: (self.titre.set_text(ancien) if self.titre.get_text() == "✓ " + msg else None, False)[1])

    def geometrie(self, r):
        """Échelle et décalage de l'image affichée (ajustée) dans la vue."""
        W, H = self.a.w.get_width(), self.a.w.get_height(); iw, ih = r["taille"]
        if not iw or not ih or self.a.reel: return None
        e = min(W / iw, H / ih); return e, (W - iw * e) / 2, (H - ih * e) / 2

    def dessiner_texte(self, _a, cr, W, H):
        if not self.texte_on or not self.L: return
        r = self.ocr.get(self.L[self.i])
        if not r or not r.get("lignes"): return
        g = self.geometrie(r)
        if not g: return
        e, ox, oy = g
        for k, (t, (x, y, w, h)) in enumerate(r["lignes"]):
            cr.rectangle(ox + x * e - 3, oy + y * e - 2, w * e + 6, h * e + 4)
            cr.set_source_rgba(0.94, 0.70, 0.47, 0.42 if k == self.ligne_survol else 0.16); cr.fill_preserve()
            cr.set_source_rgba(0.94, 0.70, 0.47, 0.85); cr.set_line_width(1.2); cr.stroke()

    def ligne_sous(self, x, y):
        if not self.texte_on or not self.L: return None
        r = self.ocr.get(self.L[self.i])
        if not r or not r.get("lignes"): return None
        g = self.geometrie(r)
        if not g: return None
        e, ox, oy = g
        for k, (t, (lx, ly, w, h)) in enumerate(r["lignes"]):
            if ox + lx * e - 3 <= x <= ox + (lx + w) * e + 3 and oy + ly * e - 2 <= y <= oy + (ly + h) * e + 2: return k
        return None

    def survol_texte(self, c, x, y):
        k = self.ligne_sous(x, y)
        if k != self.ligne_survol: self.ligne_survol = k; self.calque.queue_draw()

    def clic_texte(self, g, n, x, y):
        k = self.ligne_sous(x, y)
        if k is not None:
            self.copier(self.ocr[self.L[self.i]]["lignes"][k][0], "Ligne copiée"); g.set_state(Gtk.EventSequenceState.CLAIMED)

    def basculer_infos(self):
        self.p_infos.set_visible(not self.p_infos.get_visible())
        if self.p_infos.get_visible(): self.remplir_infos()

    def remplir_infos(self):
        vider(self.p_infos); p = self.L[self.i] if self.L else None
        if not p: return
        self.p_infos.append(label("Prise de vue", "gras"))
        S_ = self
        def fin(L):
            if S_.L[S_.i] != p: return
            for k, v_ in L or [("Infos", "aucune")]:
                r = boite(False, 10); r.append(label(k, "petit", "attenue")); r.append(label(v_, "petit", hexpand=True, xalign=1)); S_.p_infos.append(r)
        threading.Thread(target=lambda: (lambda L: GLib.idle_add(fin, L))(infos(p)), daemon=True).start()

    def supprimer(self):
        if not self.L: return
        p = self.L[self.i]
        try: Gio.File.new_for_path(p).trash(None)
        except GLib.Error: return
        x = xmp(p)
        if os.path.exists(x):
            try: Gio.File.new_for_path(x).trash(None)
            except GLib.Error: pass
        self.L.pop(self.i); self.cache.pop(p, None); self.i = min(self.i, len(self.L) - 1); self.construire_bande(); self.afficher()

    def ouvrir_avec(self):
        if not self.L: return
        l = Gtk.FileLauncher.new(Gio.File.new_for_path(self.L[self.i])); l.set_always_ask(True); l.launch(self.win, None, None)

    def plein_ecran(self):
        if self.win.is_fullscreen(): self.win.unfullscreen(); self.bs.set_visible(True)
        else: self.win.fullscreen(); self.bs.set_visible(False)

    # bande de miniatures (chargées petit à petit)
    def construire_bande(self):
        vider(self.bande); self.minis = []
        for k, p in enumerate(self.L[:600]):
            b = Gtk.Button(); b.add_css_class("ph-mini"); pic = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, can_shrink=True); pic.set_size_request(110, 74); b.set_child(pic)
            b.connect("clicked", lambda _b, k=k: (setattr(self, "i", k), self.afficher())); self.bande.append(b); self.minis.append((b, pic))
        def fond():
            for k, p in enumerate(self.L[:600]):
                try: t = charger(p, 220, 148)
                except Exception: continue
                GLib.idle_add(lambda k=k, t=t: (k < len(self.minis) and self.minis[k][1].set_paintable(t), False)[1])
        threading.Thread(target=fond, daemon=True).start()

    def marquer_bande(self):
        for k, (b, _p) in enumerate(getattr(self, "minis", [])):
            (b.add_css_class if k == self.i else b.remove_css_class)("actif")


def main():
    sys.exit(Photos().run(sys.argv))
