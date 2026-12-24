# OS XIII — fond d'écran animé : l'image dérive lentement (zoom et glissement très doux) sous une lueur de l'accent
# qui se promène ; ou une vidéo en boucle (sans son) si le fond choisi est une vidéo.
# « --vivant LAT LON » : le paysage vivant de paysage.py, qui suit l'heure et la météo ; nuages, oiseaux, pluie et neige bougent, le reste est une image.
# Pause automatique sur batterie, en mode Tournage et quand l'écran est verrouillé / en veille (rien n'est visible).
# Application développée par Matthieu Lamotte.
import os, sys, glob, json, math, time, random, threading, urllib.request
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gtk, Gdk, GLib, Gio, Graphene
from gi.repository import Gtk4LayerShell as LS
from . import config, theme

VIDEOS = (".mp4", ".webm", ".mkv", ".mov", ".m4v")

def sur_batterie():
    secteur = [f for f in glob.glob("/sys/class/power_supply/*/online")]
    if not secteur: return False
    try: return not any(open(f).read().strip() == "1" for f in secteur)
    except OSError: return False

def texture(s):
    s.flush(); return Gdk.MemoryTexture.new(s.get_width(), s.get_height(), Gdk.MemoryFormat.B8G8R8A8_PREMULTIPLIED, GLib.Bytes.new(bytes(s.get_data())), s.get_stride())
def rect(x, y, w, h): return Graphene.Rect().init(x, y, w, h)

class Paysage(Gtk.Widget):
    """Le paysage d'un écran. Ciel et relief sont deux images refaites toutes les deux minutes ; seul ce qui bouge est redessiné, dix fois par seconde (vingt-cinq s'il pleut)."""
    def __init__(self, lat, lon):
        super().__init__(hexpand=True, vexpand=True); self.lat, self.lon = lat, lon; self.im = None; self.cours = False; self.meteo = None; self.t0 = time.monotonic(); self.gele = None; self.eclair = 0; self.vol = None; self.source = 0; self.taille = None
        self.prochain_vol = self.t0 + 20; self.prochain_eclair = self.t0 + 15; self.actif = False; self.refaire_a = 0
    def temps(self): return (self.gele if self.gele is not None else time.monotonic()) - self.t0
    def animer(self, oui):
        if oui and self.gele is not None: self.t0 += time.monotonic() - self.gele; self.gele = None; self.prochain_vol = time.monotonic() + 20
        elif not oui and self.gele is None: self.gele = time.monotonic()
        self.actif = oui; self.cadence()
    def cadence(self):
        """Règle le rythme : rien si c'est en pause, plus vite s'il pleut ou s'il neige."""
        if self.source: GLib.source_remove(self.source); self.source = 0
        if self.actif and self.im: self.source = GLib.timeout_add((40 if self.im["e"]["pluie"] or self.im["e"]["neige"] else 100) * self.frein, lambda: (self.queue_draw(), True)[1])
    frein = 1; mesure = None
    def menager(self):
        """Un PC sans vraie carte graphique dessine tout au processeur : au-delà d'un tiers d'un cœur, on ralentit ; au plus lent et toujours trop, on s'arrête."""
        n, c = time.monotonic(), time.process_time(); v, self.mesure = self.mesure, (n, c)
        if not v or not self.actif or n - v[0] < 5 or (c - v[1]) / (n - v[0]) < .33: return
        if self.frein < 8: self.frein *= 2; self.cadence()
        else: self.animer(False); self.trop = True
    trop = False
    def refaire(self):
        """Repeint les images dans un fil à part."""
        from . import paysage as P
        k = self.get_scale_factor(); W, H = self.get_width() * k, self.get_height() * k
        if self.cours or W < 64 or H < 64: return
        self.cours = True; self.taille = (W, H)
        def fond():
            e = P.etat(None, self.lat, self.lon, self.meteo); r = {"e": e, "ciel": P.ciel(e, W, H), "relief": P.relief(e, W, H), "nuages": [P.nuage(i, e) for i in range(4)], "liste": P.nuages(e), "tuiles": [P.tuile(s, p) for s in ("pluie", "neige") if e[s] for p in (False, True)]}
            GLib.idle_add(pose, r)
        def pose(r):
            for c in ("ciel", "relief"): r[c] = texture(r[c])
            for c in ("nuages", "tuiles"): r[c] = [texture(x) for x in r[c]]
            self.im = r; self.cours = False; self.cadence(); self.queue_draw(); return False
        threading.Thread(target=fond, daemon=True).start()
    def do_size_allocate(self, w, h, b): GLib.idle_add(lambda: (self.taille != (w * self.get_scale_factor(), h * self.get_scale_factor()) and self.refaire(), False)[1])
    def do_measure(self, o, n): return 0, 0, -1, -1
    def do_snapshot(self, s):
        W, H = self.get_width(), self.get_height(); m = self.im
        if not m: return
        e = m["e"]; t = self.temps(); s.append_texture(m["ciel"], rect(0, 0, W, H))
        for i, x, y, l, a, v in m["liste"]: L = l * W; s.push_opacity(a); s.append_texture(m["nuages"][i], rect((((x + v * t) % 1.3) - .3) * W * 1.0, y * H, L, L * 3 / 8)); s.pop()
        if self.actif: self.oiseaux(s, W, H, e)
        s.append_texture(m["relief"], rect(0, 0, W, H))
        for k, tu in enumerate(m["tuiles"]):                          # deux plans : le proche tombe plus vite
            n = 512; f = e["pluie"] or e["neige"]; vy = (620 if k else 430) if e["pluie"] else (52 if k else 30); vx = -vy * .13 if e["pluie"] else 12 * math.sin(t * .35 + k * 2); dx = (vx * t if e["pluie"] else 14 * vx) % n; dy = vy * t % n
            s.push_opacity(min(1, .35 + f)); s.push_repeat(rect(0, 0, W, H), rect(dx, dy, n, n)); s.append_texture(tu, rect(dx, dy, n, n)); s.pop(); s.pop()
        if self.actif and e["orage"]:
            n = time.monotonic()
            if n > self.prochain_eclair: self.eclair = n; self.prochain_eclair = n + random.uniform(25, 70)
            if (d := n - self.eclair) < .5: c = Gdk.RGBA(); c.red = c.green = c.blue = 1; c.alpha = .10 * (1 - d / .5); s.append_color(c, rect(0, 0, W, H))      # une seule lueur douce, jamais de clignotement
    def oiseaux(self, s, W, H, e):
        """De temps en temps, le jour et sans pluie, un petit vol traverse le ciel."""
        n = time.monotonic()
        if e["nuit"] > .3 or e["pluie"] or e["neige"] or e["brume"] > .5: return
        if not self.vol and n > self.prochain_vol: r = random.Random(); self.vol = (n, r.choice((-1, 1)), r.uniform(.16, .42), [(k * r.uniform(.010, .016), abs(k - 2) * .007 + r.uniform(0, .006), r.random() * 6) for k in range(r.randint(4, 7))])
        if not self.vol: return
        t0, sens, y, L = self.vol; a = (n - t0) / 42
        if a > 1.15: self.vol = None; self.prochain_vol = n + random.uniform(60, 160); return
        x = (a * 1.15 - .08 if sens > 0 else 1.08 - a * 1.15) * W; cr = s.append_cairo(rect(x - W * .1, y * H - H * .08, W * .2, H * .16)); cr.set_source_rgba(*(c * .35 for c in e["pal"][1][0]), .75); cr.set_line_width(max(1, H / 760)); u = H * .0055
        for dx, dy, p in L: X, Y, b = x - sens * dx * W, (y + dy + .004 * math.sin(n * .7 + p)) * H, math.sin(n * 7 + p) * .55; cr.move_to(X - u, Y - u * b); cr.curve_to(X - u * .5, Y - u * .45, X - u * .1, Y - u * .1, X, Y); cr.curve_to(X + u * .1, Y - u * .1, X + u * .5, Y - u * .45, X + u, Y - u * b); cr.stroke()

def meteo_actuelle(lat, lon):
    with urllib.request.urlopen("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s&current=weather_code,wind_speed_10m" % (lat, lon), timeout=10) as r: c = json.load(r)["current"]
    return {"code": c["weather_code"], "vent": round(c["wind_speed_10m"])}

class FondAnime(Gtk.Application):
    def __init__(self, chemin, lieu=None):
        super().__init__(application_id="fr.xiii.FondAnime", flags=Gio.ApplicationFlags.NON_UNIQUE); self.chemin = chemin; self.fenetres = []; self.lieu = lieu; self.vivants = []; self.media = None

    def do_activate(self):
        cfg = config.charger(); p = theme.palette(cfg)
        css = Gtk.CssProvider()
        css.load_from_string("""
window.fond-anime { background: #000; }
@keyframes derive { 0% { transform: scale(1.0) translate(0px, 0px); } 50% { transform: scale(1.07) translate(-18px, -10px); } 100% { transform: scale(1.0) translate(0px, 0px); } }
@keyframes lueur { 0% { background-position: 10% 20%; opacity: .55; } 50% { background-position: 80% 70%; opacity: .9; } 100% { background-position: 10% 20%; opacity: .55; } }
.image-fond.anime { animation: derive 48s ease-in-out infinite; }
.lueur { background-image: radial-gradient(circle at center, alpha(ACCENT, .22) 0%, transparent 45%); background-size: 160% 160%; background-repeat: no-repeat; }
.lueur.anime { animation: lueur 30s ease-in-out infinite; }
""".replace("ACCENT", p["accent"]))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, 800)
        moniteurs = Gdk.Display.get_default().get_monitors()
        for i in range(moniteurs.get_n_items()): self.fenetre(moniteurs.get_item(i))
        GLib.timeout_add_seconds(20, self.verifier); self.verifier()
        if self.lieu: self.ciel_du_jour(); GLib.timeout_add_seconds(1200, lambda: (self.ciel_du_jour(), True)[1]); GLib.timeout_add_seconds(120, lambda: ([v.refaire() for v in self.vivants], True)[1])
        self.hold()

    def ciel_du_jour(self):
        """La météo, toutes les vingt minutes, si celle de la barre est active. Sans réseau, le dernier temps connu reste."""
        if not config.charger().get("barre_meteo", True): return
        def recu(m): [(setattr(v, "meteo", m), v.refaire()) for v in self.vivants]; return False
        def fond():
            try: GLib.idle_add(recu, meteo_actuelle(*self.lieu))
            except Exception as e: print("météo du fond :", e, file=sys.stderr)
        threading.Thread(target=fond, daemon=True).start()

    def fenetre(self, mon):
        w = Gtk.Window(application=self); w.add_css_class("fond-anime")
        LS.init_for_window(w); LS.set_namespace(w, "xiii-fond"); LS.set_layer(w, LS.Layer.BACKGROUND); LS.set_monitor(w, mon)
        for b in (LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT): LS.set_anchor(w, b, True)
        LS.set_exclusive_zone(w, -1); LS.set_keyboard_mode(w, LS.KeyboardMode.NONE)
        if self.lieu: v = Paysage(*self.lieu); self.vivants.append(v); w.set_child(v); w.present(); self.vivantes = getattr(self, "vivantes", []) + [w]; return
        ov = Gtk.Overlay()
        if self.chemin.lower().endswith(VIDEOS):
            med = Gtk.MediaFile.new_for_filename(self.chemin); med.set_loop(True); med.set_muted(True); med.play()
            pic = Gtk.Picture.new_for_paintable(med); pic.set_content_fit(Gtk.ContentFit.COVER); self.media = med
        else:
            pic = Gtk.Picture.new_for_filename(self.chemin); pic.set_content_fit(Gtk.ContentFit.COVER); self.media = None
        pic.add_css_class("image-fond"); pic.set_can_shrink(True); ov.set_child(pic)
        lu = Gtk.Box(hexpand=True, vexpand=True); lu.add_css_class("lueur"); lu.set_can_target(False); ov.add_overlay(lu)
        w.set_child(ov); w.present(); self.fenetres.append((w, pic, lu))

    def verifier(self):
        c = config.charger()
        pause = sur_batterie() or c.get("mode_tournage") or c.get("profil") == "tournage" or not c.get("fond_anime", False)
        for v in self.vivants:
            oui = not (sur_batterie() or c.get("mode_tournage") or c.get("profil") == "tournage" or not c.get("animations", True) or theme._leger())
            v.menager(); oui = oui and not v.trop
            if oui != v.actif: v.animer(oui)
        for _w, pic, lu in self.fenetres:
            for x in (pic, lu): (x.remove_css_class if pause else x.add_css_class)("anime")
        if self.media: (self.media.pause if pause else self.media.play)()
        return True

def main():
    if "--vivant" in sys.argv:
        i = sys.argv.index("--vivant"); sys.exit(FondAnime("", (float(sys.argv[i + 1]), float(sys.argv[i + 2]))).run([sys.argv[0]]))
    ch = sys.argv[1] if len(sys.argv) > 1 else config.charger().get("fond", "")
    if not os.path.exists(ch): sys.exit(1)
    sys.exit(FondAnime(ch).run([sys.argv[0]]))
