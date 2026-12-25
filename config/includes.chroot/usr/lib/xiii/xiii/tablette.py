# OS XIII — Second écran XIII (façon Sidecar de macOS / Duet) : une tablette, un téléphone ou un autre PC du réseau devient
# un écran supplémentaire. labwc-XIII crée un écran virtuel (VirtualOutputAdd), placé à droite de l'écran principal ;
# il est diffusé dans le navigateur de la tablette (même moteur que Diffuser XIII, port 8792) : on y glisse des fenêtres
# avec la souris du PC. Rien à installer sur la tablette. Fermer l'appli retire l'écran.
# Application développée par Matthieu Lamotte.
import os, sys, time, shutil, subprocess, json
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf
from . import systeme as S
from .appli import preparer, page
from .diffusion import Diffusion
from .ui import *

PORT = 8792
NOM = "XIII-Tablette"
TAILLES = [("Tablette 10 pouces (1280 × 800)", 1280, 800), ("Tablette HD (1920 × 1200)", 1920, 1200), ("iPad (2048 × 1536 → 1024 × 768)", 1024, 768),
           ("Téléphone en paysage (1280 × 720)", 1280, 720), ("Écran Full HD (1920 × 1080)", 1920, 1080)]
TOUCHE_AJOUT, TOUCHE_RETRAIT = "W-C-A-F11", "W-C-A-F12"     # raccourcis de rc.xml : VirtualOutputAdd / VirtualOutputRemove


def _wtype(cle):
    p = cle.split("-"); mods = {"W": "logo", "C": "ctrl", "A": "alt", "S": "shift"}
    cmd = ["wtype"]
    for m in p[:-1]: cmd += ["-M", mods[m]]
    cmd += ["-k", p[-1]]
    for m in reversed(p[:-1]): cmd += ["-m", mods[m]]
    subprocess.run(cmd, capture_output=True, timeout=5)


def sorties():
    try: return {e["name"]: e for e in json.loads(subprocess.run(["wlr-randr", "--json"], capture_output=True, text=True, timeout=5).stdout)}
    except Exception: return {}


def ecran_virtuel(on, largeur=1280, hauteur=800):
    """Crée (ou retire) l'écran virtuel et le place à droite des autres ; renvoie son nom ou None."""
    s = sorties()
    if not on:
        if NOM in s: _wtype(TOUCHE_RETRAIT)
        return None
    if NOM not in s:
        _wtype(TOUCHE_AJOUT)
        for _ in range(30):
            time.sleep(.1)
            s = sorties()
            if NOM in s: break
        else: return None
    droite = max([(e.get("position") or {}).get("x", 0) + ((e.get("modes") and next((m["width"] for m in e["modes"] if m.get("current")), 0)) or 0)
                  for n, e in s.items() if n != NOM and e.get("enabled")] or [0])
    subprocess.run(["wlr-randr", "--output", NOM, "--custom-mode", "%dx%d" % (largeur, hauteur), "--pos", "%d,0" % droite], capture_output=True, timeout=5)
    return NOM


class Tablette(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="fr.xiii.tablette"); self.diff = None

    def do_activate(self):
        if getattr(self, "win", None): self.win.present(); return
        preparer(".qr-diff { background: #fff; border-radius: 12px; padding: 8px; } .url-diff { font-family: 'IBM Plex Mono', monospace; font-size: 15px; font-weight: 600; }")
        self.win = Gtk.ApplicationWindow(application=self, title="Tablette en second écran"); self.win.set_default_size(780, 620)
        self.win.connect("close-request", lambda *_: (self.arreter(), False)[1])
        sc, v = page("Tablette en second écran", "Une tablette, un téléphone ou un autre PC du réseau devient un écran de plus, à droite du vôtre", "tablet")
        self.win.set_child(sc)
        c = boite(True, 10, "carte"); v.append(c)
        r = boite(False, 10); c.append(r)
        self.d_t = Gtk.DropDown.new_from_strings([t[0] for t in TAILLES]); r.append(self.d_t)
        self.b = bouton("Créer le second écran", "tablet", "pilule", rappel=self.basculer); r.append(self.b)
        self.etat = boite(False, 18); self.etat.set_visible(False); c.append(self.etat)
        self.qr = Gtk.Picture(); self.qr.set_size_request(180, 180); q = boite(False, 0, "qr-diff"); q.append(self.qr); self.etat.append(q)
        col = boite(True, 6, valign=Gtk.Align.CENTER); self.etat.append(col)
        self.l_url = label("", "url-diff", selectable=True); col.append(self.l_url)
        self.l_info = label("", "petit", "attenue", wrap=True); col.append(self.l_info)
        v.append(label("Sur la tablette : ouvrez l'adresse dans le navigateur (ou scannez le QR code), puis « Plein écran ». Sur le PC, l'écran virtuel est à droite : "
                       "glissez-y une fenêtre avec la souris. La tablette affiche cet écran (quelques dixièmes de seconde de retard) ; le toucher ne pilote pas encore le PC.",
                       "petit", "attenue", wrap=True))
        if "--auto" in sys.argv: GLib.timeout_add(500, lambda: (self.basculer(), False)[1])
        self.win.present()

    def basculer(self):
        if self.diff: self.arreter(); return
        t = TAILLES[self.d_t.get_selected()]
        self.l_info.set_text("Création de l'écran…"); self.etat.set_visible(True)
        def fin(nom):
            if isinstance(nom, Exception) or not nom:
                self.l_info.set_text("Impossible de créer l'écran virtuel : il faut le gestionnaire de fenêtres d'OS XIII (labwc-XIII) et le raccourci %s." % TOUCHE_AJOUT); return
            self.diff = Diffusion(PORT, nom, t[1], 15, None, "Second écran")
            try: url = self.diff.demarrer()
            except OSError as e: self.diff = None; self.l_info.set_text("Impossible de démarrer : %s" % e); return
            self.l_url.set_text(url)
            try:
                png = subprocess.run(["qrencode", "-o", "-", "-s", "8", "-m", "1", url], capture_output=True).stdout
                ld = GdkPixbuf.PixbufLoader(); ld.write(png); ld.close(); self.qr.set_paintable(Gdk.Texture.new_for_pixbuf(ld.get_pixbuf()))
            except Exception: pass
            self.b.set_label("Retirer le second écran"); self.l_info.set_text("Écran « %s » de %d × %d créé à droite de l'écran principal." % (nom, t[1], t[2]))
            try: open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-tablette"), "w").write(url)
            except OSError: pass
        S.en_fond(lambda: ecran_virtuel(True, t[1], t[2]), fin)

    def arreter(self):
        if self.diff:
            try: self.diff.arreter()
            except Exception: pass
            self.diff = None
        ecran_virtuel(False)
        try: os.remove(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-tablette"))
        except OSError: pass
        if getattr(self, "b", None): self.b.set_label("Créer le second écran"); self.etat.set_visible(False)


def main():
    sys.exit(Tablette().run([]))
