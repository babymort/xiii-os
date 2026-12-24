# OS XIII — annoter une capture ou une image : flèche, cadre, trait, texte, numéros d'étapes, flou (visage, mot de passe).
#   xiii-annoter IMAGE        Ctrl+Z annule, Ctrl+C copie, Ctrl+S enregistre une copie « … annotée.png » ; l'original n'est pas modifié
# Application développée par Matthieu Lamotte.
import os, sys, math

OUTILS = [("fleche", "move-up-right", "Flèche"), ("cadre", "square", "Cadre"), ("trait", "pencil", "Dessin à main levée"), ("texte", "type", "Texte"), ("numero", "circle-dot", "Numéro d'étape"), ("flou", "eye-off", "Flouter une zone")]
COULEURS = [("Rouge", "#e5484d"), ("Orange", "#f0883e"), ("Vert", "#30a46c"), ("Bleu", "#3b82f6"), ("Noir", "#111111"), ("Blanc", "#ffffff")]

def rvb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))

def dessiner(c, image, objets):
    """Dessine l'image et ses annotations (coordonnées de l'image) dans le contexte Cairo. Sert à l'écran et à l'enregistrement."""
    import cairo
    W, H = image.get_width(), image.get_height(); u = max(1, max(W, H) / 1600)          # traits lisibles quelle que soit la taille de l'image
    c.set_source_surface(image, 0, 0); c.paint(); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    for o in sorted(objets, key=lambda o: o["type"] != "flou"):                         # les flous d'abord : une flèche posée dessus reste nette
        P = o["points"]; (x, y), (x2, y2) = P[0], P[-1]; r, v, b = rvb(o.get("couleur", COULEURS[0][1])); e = 5 * u
        if o["type"] == "flou":
            x0, y0, l, h = int(min(x, x2)), int(min(y, y2)), int(abs(x2 - x)), int(abs(y2 - y))
            if l < 2 or h < 2: continue
            k = max(14 * u, min(l, h) / 7); pl, ph = max(1, round(l / k)), max(1, round(h / k))
            s = cairo.ImageSurface(cairo.FORMAT_RGB24, pl, ph); d = cairo.Context(s); d.scale(pl / l, ph / h); d.set_source_surface(image, -x0, -y0); d.get_source().set_filter(cairo.FILTER_GOOD); d.paint()
            c.save(); c.rectangle(x0, y0, l, h); c.clip(); c.translate(x0, y0); c.scale(l / pl, h / ph); c.set_source_surface(s); c.get_source().set_filter(cairo.FILTER_NEAREST); c.get_source().set_extend(cairo.EXTEND_PAD); c.paint(); c.restore(); continue
        c.set_source_rgb(r, v, b); c.set_line_width(e)
        if o["type"] == "cadre": c.rectangle(min(x, x2), min(y, y2), abs(x2 - x), abs(y2 - y)); c.stroke()
        elif o["type"] == "trait":
            c.move_to(x, y)
            for p in P[1:]: c.line_to(*p)
            c.stroke()
        elif o["type"] == "fleche":
            a = math.atan2(y2 - y, x2 - x); t = min(26 * u, math.hypot(x2 - x, y2 - y) * .6)
            c.move_to(x, y); c.line_to(x2 - t * .7 * math.cos(a), y2 - t * .7 * math.sin(a)); c.stroke()
            c.move_to(x2, y2)
            for s in (-1, 1): c.line_to(x2 - t * math.cos(a + s * .45), y2 - t * math.sin(a + s * .45))
            c.close_path(); c.fill()
        else:
            clair = .299 * r + .587 * v + .114 * b > .6; c.select_font_face("IBM Plex Sans", 0, 1); c.set_font_size(26 * u)
            t = o.get("texte", ""); m = c.text_extents(t)
            if o["type"] == "numero": c.arc(x, y, 21 * u, 0, 7); c.fill(); px, py = x - m.width / 2 - m.x_bearing, y - m.height / 2 - m.y_bearing
            else: c.rectangle(x - 10 * u, y - 30 * u, m.x_advance + 20 * u, 42 * u); c.fill(); px, py = x, y
            c.set_source_rgb(*((.07,) * 3 if clair else (1, 1, 1))); c.move_to(px, py); c.show_text(t)

def ouvrir(p):
    """Image quelconque → surface Cairo (passe par GdkPixbuf : jpg, png, webp…, orientation de l'appareil comprise)."""
    import cairo, gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    pb = GdkPixbuf.Pixbuf.new_from_file(p).apply_embedded_orientation(); ok, png = pb.save_to_bufferv("png", ["compression"], ["1"])
    import io; return cairo.ImageSurface.create_from_png(io.BytesIO(bytes(png)))

def rendre(image, objets):
    import cairo
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, image.get_width(), image.get_height()); dessiner(cairo.Context(s), image, objets); return s

def nom_copie(p):
    r = os.path.splitext(p)[0]; f = r + " annotée.png"; i = 2
    while os.path.exists(f): f = "%s annotée %d.png" % (r, i); i += 1
    return f

def main():
    if len(sys.argv) < 2 or not os.path.isfile(sys.argv[1]): print("xiii-annoter IMAGE"); sys.exit(2)
    import io, gi
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, Gdk, Gio, GLib
    from .appli import preparer
    from .ui import boite, label, bouton, ico
    chemin = os.path.abspath(sys.argv[1]); E = {"outil": "fleche", "couleur": COULEURS[0][1], "objets": [], "enregistre": True}
    app = Gtk.Application(application_id="fr.xiii.annoter", flags=Gio.ApplicationFlags.NON_UNIQUE)
    def activer(app):
        preparer("button.plat.an-outil:checked { background: alpha(@accent_bg_color, .18); } .an-couleur { min-width: 24px; min-height: 24px; padding: 0; border-radius: 99px; border: 1px solid alpha(currentColor, .35); } .an-couleur:checked { outline: 2px solid @accent_bg_color; outline-offset: 2px; }"
                 + "".join(".an-%s { background: %s; }" % (h[1:], h) for _n, h in COULEURS))
        try: image = ouvrir(chemin)
        except Exception as e: print("image illisible : %s" % e, file=sys.stderr); app.quit(); return
        w = Gtk.ApplicationWindow(application=app, title="Annoter · " + os.path.basename(chemin), default_width=1080, default_height=720)
        v = boite(True, 0); b = boite(False, 6, margin_start=12, margin_end=12, margin_top=10, margin_bottom=10); v.append(b)
        premier = None
        for k, ic, n in OUTILS:
            t = Gtk.ToggleButton(tooltip_text=n, active=k == "fleche"); t.set_child(ico(ic, 18)); t.add_css_class("plat"); t.add_css_class("an-outil"); t.update_property([Gtk.AccessibleProperty.LABEL], [n])
            if premier: t.set_group(premier)
            premier = premier or t; t.connect("toggled", lambda t, k=k: t.get_active() and E.update(outil=k)); b.append(t)
        b.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL, margin_start=6, margin_end=6)); premier = None
        for n, h in COULEURS:
            t = Gtk.ToggleButton(tooltip_text=n, active=h == E["couleur"], valign=Gtk.Align.CENTER); t.add_css_class("an-couleur"); t.add_css_class("an-" + h[1:]); t.update_property([Gtk.AccessibleProperty.LABEL], [n])
            if premier: t.set_group(premier)
            premier = premier or t; t.connect("toggled", lambda t, h=h: t.get_active() and E.update(couleur=h)); b.append(t)
        etat = label("", "attenue", "petit", hexpand=True, xalign=1, ellipsize=True); b.append(etat)
        z = Gtk.DrawingArea(hexpand=True, vexpand=True, margin_start=12, margin_end=12, margin_bottom=12); v.append(z)
        def vue():
            l, h = z.get_width(), z.get_height(); e = min(l / image.get_width(), h / image.get_height(), 1); return e, (l - image.get_width() * e) / 2, (h - image.get_height() * e) / 2
        def peindre(_a, c, l, h):
            e, dx, dy = vue(); c.translate(dx, dy); c.scale(e, e); c.rectangle(0, 0, image.get_width(), image.get_height()); c.clip(); dessiner(c, image, E["objets"])
        z.set_draw_func(peindre)
        def pt(x, y): e, dx, dy = vue(); return min(max((x - dx) / e, 0), image.get_width()), min(max((y - dy) / e, 0), image.get_height())
        def ajouter(o): E["objets"].append(dict(o, couleur=E["couleur"])); E["enregistre"] = False; etat.set_text(""); z.queue_draw()
        def ecrire(x, y):
            pop = Gtk.Popover(); pop.set_parent(z); r = Gdk.Rectangle(); r.x, r.y, r.width, r.height = int(x), int(y), 1, 1; pop.set_pointing_to(r); en = Gtk.Entry(placeholder_text="Texte, puis Entrée"); pop.set_child(en)
            en.connect("activate", lambda *_: (en.get_text().strip() and ajouter({"type": "texte", "texte": en.get_text().strip(), "points": [pt(x, y)]}), pop.popdown()))
            pop.connect("closed", lambda p: GLib.idle_add(lambda: (p.unparent(), False)[1])); pop.popup(); en.grab_focus()
        g = Gtk.GestureDrag()
        def debut(g, x, y):
            if E["outil"] == "texte": return ecrire(x, y)
            if E["outil"] == "numero": return ajouter({"type": "numero", "texte": str(1 + sum(o["type"] == "numero" for o in E["objets"])), "points": [pt(x, y)]})
            ajouter({"type": E["outil"], "points": [pt(x, y), pt(x, y)]}); E["cours"] = E["objets"][-1]
        def bouge(g, dx, dy):
            o = E.get("cours")
            if not o: return
            _ok, x, y = g.get_start_point(); p = pt(x + dx, y + dy)
            if o["type"] == "trait": o["points"].append(p)
            else: o["points"][1] = p
            z.queue_draw()
        def fin(g, dx, dy):
            if E.pop("cours", None) and abs(dx) + abs(dy) < 4: E["objets"].pop(); z.queue_draw()          # simple clic : rien à dessiner
        g.connect("drag-begin", debut); g.connect("drag-update", bouge); g.connect("drag-end", fin); z.add_controller(g)
        def annuler():
            if E["objets"]: E["objets"].pop(); E["enregistre"] = not E["objets"]; z.queue_draw()
        def copier():
            o = io.BytesIO(); rendre(image, E["objets"]).write_to_png(o); w.get_clipboard().set(Gdk.Texture.new_from_bytes(GLib.Bytes.new(o.getvalue()))); E["enregistre"] = True; etat.set_text("Image copiée")
        def enregistrer():
            f = nom_copie(chemin)
            try: rendre(image, E["objets"]).write_to_png(f)
            except OSError as e: etat.set_text("Enregistrement impossible : %s" % e); return
            E["enregistre"] = True; etat.set_text("Enregistré : " + os.path.basename(f))
        b.append(bouton(None, "undo-2", "plat", tip="Annuler (Ctrl+Z)", rappel=annuler)); b.append(bouton("Copier", "copy", "fantome", tip="Copier l'image (Ctrl+C)", rappel=copier)); b.append(bouton("Enregistrer", "check", "pilule", tip="Enregistrer une copie (Ctrl+S)", rappel=enregistrer))
        k = Gtk.EventControllerKey(); k.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        def touche(_c, kv, _code, st):
            f = {Gdk.KEY_z: annuler, Gdk.KEY_c: copier, Gdk.KEY_s: enregistrer}.get(Gdk.keyval_to_lower(kv)) if st & Gdk.ModifierType.CONTROL_MASK else None
            if f and not isinstance(w.get_focus(), Gtk.Text): f(); return True
            return False
        k.connect("key-pressed", touche); w.add_controller(k)
        def fermer(_w):
            if E["enregistre"]: return False
            d = Gtk.AlertDialog(message="Fermer sans enregistrer ?", detail="Vos annotations seront perdues.", buttons=["Continuer", "Fermer", "Enregistrer"], cancel_button=0, default_button=2)
            def rep(d, r):
                try: n = d.choose_finish(r)
                except GLib.Error: return
                if n == 2: enregistrer()
                if n: E["enregistre"] = True; w.close()
            d.choose(w, None, rep); return True
        w.connect("close-request", fermer); w.set_child(v); w.present()
    app.connect("activate", activer); sys.exit(app.run([]))

if __name__ == "__main__": main()
