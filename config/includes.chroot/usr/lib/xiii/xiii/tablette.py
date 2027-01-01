# OS XIII — Second écran XIII (façon Sidecar de macOS / Duet) : une tablette, un téléphone ou un autre PC du réseau devient
# un écran supplémentaire. labwc-XIII crée un écran virtuel (VirtualOutputAdd), placé à droite de l'écran principal ;
# il est diffusé dans le navigateur de la tablette (même moteur que Diffuser XIII, port 8792) : on y glisse des fenêtres
# avec la souris du PC, et le doigt sur la tablette fait la souris. Rien à installer sur la tablette. Fermer l'appli retire l'écran.
# Par le câble USB (tablette ou téléphone Android, débogage USB allumé) : adb ramène l'adresse sur la tablette elle-même, sans Wi-Fi, et y ouvre la page.
# Application développée par Matthieu Lamotte.
import os, re, sys, time, shutil, subprocess, json, threading
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf
from . import systeme as S
from .appli import preparer, page
from .diffusion import Diffusion
from .ui import *
from .parametres_commun import reglage, groupe_titre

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


def adb(serie, *a, delai=10):
    try: r = subprocess.run(["adb", "-s", serie, *a], capture_output=True, text=True, timeout=delai); return r.returncode == 0, r.stdout + r.stderr
    except (OSError, subprocess.TimeoutExpired) as e: return False, str(e)


def taille_usb(texte, maxi=1920):
    """« wm size » d'Android, en paysage, ramené à une largeur que le PC tient sans peine. La taille choisie par la personne (Override) passe avant celle de la dalle."""
    T = dict(re.findall(r"(\w+) size: (\d+x\d+)", texte)); t = T.get("Override") or T.get("Physical")
    if not t: return 1280, 800
    h, l = sorted(int(x) for x in t.split("x")); k = min(1, maxi / l); return int(l * k) // 2 * 2, int(h * k) // 2 * 2


def ouvrir_usb(serie, port, code):
    """La page s'ouvre toute seule sur la tablette. Rend « » ou ce qui n'a pas marché."""
    ok, t = adb(serie, "reverse", "tcp:%d" % port, "tcp:%d" % port)
    if not ok: return "Le câble ne laisse pas passer l'image : " + (t.strip().splitlines() or ["?"])[-1][:120]
    adb(serie, "shell", "input", "keyevent", "KEYCODE_WAKEUP")
    ok, t = adb(serie, "shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", "http://localhost:%d/%s/" % (port, code))
    return "" if ok and "Error" not in t else "Ouvrez http://localhost:%d/%s/ dans le navigateur de la tablette" % (port, code)


class Doigt:
    """Les gestes de la page, rejoués par une souris virtuelle posée sur l'écran de la tablette."""
    def __init__(self, sortie): self.sortie = sortie; self.s = None; self.v = threading.Lock(); self.bas = set()
    def __call__(self, G):
        from . import ecran as E
        n = lambda v, a, b: max(a, min(b, int(v)))
        with self.v:
            if not self.s: self.s = E.Souris(E.prise(), self.sortie); time.sleep(.15)          # les fenêtres découvrent cette souris : sans cela le premier appui se perd
            try:
                self.s.vider()
                for g in G[:200]:
                    if g[0] == "m": self.s.aller(n(g[1], 0, 65535), n(g[2], 0, 65535))
                    elif g[0] == "b": b = E.BOUTONS[n(g[1], 0, 1)]; self.s.bouton(b, bool(g[2])); (self.bas.add if g[2] else self.bas.discard)(b)
                    elif g[0] == "r": self.s.molette(n(g[1], -5, 5))
            except OSError: self.s = None; raise
    def fermer(self):
        with self.v:
            if self.s:
                try: [self.s.bouton(b, 0) for b in self.bas]; self.s.fermer()
                except OSError: pass
            self.s = None


class Tablette(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="fr.xiii.tablette"); self.diff = self.doigt = self.usb = None; self._vus = None

    def do_activate(self):
        if getattr(self, "win", None): self.win.present(); return
        preparer(".qr-diff { background: #fff; border-radius: 12px; padding: 8px; } .url-diff { font-family: 'IBM Plex Mono', monospace; font-size: 15px; font-weight: 600; }")
        self.win = Gtk.ApplicationWindow(application=self, title="Tablette en second écran"); self.win.set_default_size(780, 620)
        self.win.connect("close-request", lambda *_: (self.arreter(), False)[1])
        sc, v = page("Tablette en second écran", "Une tablette, un téléphone ou un autre PC du réseau devient un écran de plus, à droite du vôtre", "tablet")
        self.win.set_child(sc)
        v.append(groupe_titre("Par le câble USB (Android)")); self.liste_usb = boite(True, 8); v.append(self.liste_usb)
        v.append(groupe_titre("Par le Wi-Fi ou le réseau (tout appareil, iPad compris)"))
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
                       "glissez-y une fenêtre avec la souris. Sur la tablette, le doigt fait la souris, deux doigts font défiler, un appui long fait le clic droit.",
                       "petit", "attenue", wrap=True))
        if "--auto" in sys.argv: GLib.timeout_add(500, lambda: (self.basculer(), False)[1])
        self.chercher(); GLib.timeout_add_seconds(3, self.chercher)
        self.win.present()

    def chercher(self):
        """Les tablettes branchées, relues toutes les trois secondes tant que la fenêtre est là."""
        if not self.win.get_visible(): return False
        from .miroir import appareils
        def fin(L):
            if isinstance(L, Exception) or (L, self.usb) == self._vus: return
            self._vus = (L, self.usb); vider(self.liste_usb)
            for serie, nom in L:
                if "non autorisé" in nom: self.liste_usb.append(reglage("tablet", "Tablette branchée", "Elle attend votre accord : touchez « Autoriser » sur son écran")); continue
                ici = self.usb == serie
                self.liste_usb.append(reglage("tablet", nom, "C'est votre second écran" if ici else "Branchée, prête à devenir un écran",
                                              droite=bouton("Arrêter" if ici else "En faire un écran", "x" if ici else "monitor", "fantome", rappel=self.arreter if ici else lambda s=serie, n=nom: self.basculer(s, n))))
            if not L:
                self.liste_usb.append(reglage("usb", "Aucune tablette Android branchée", "Première fois : sur la tablette, Paramètres › À propos, touchez sept fois « Numéro de build », "
                                              "puis Options pour les développeurs › Débogage USB. Branchez-la : elle apparaît ici."))
        S.en_fond(appareils, fin); return True

    def basculer(self, serie=None, nom_usb=""):
        if self.diff: self.arreter(); return
        t = TAILLES[self.d_t.get_selected()]
        if serie: l, h = taille_usb(adb(serie, "shell", "wm", "size")[1]); t = (nom_usb, l, h)
        self.l_info.set_text("Création de l'écran…"); self.etat.set_visible(True)
        def fin(nom):
            if isinstance(nom, Exception) or not nom:
                self.l_info.set_text("Impossible de créer l'écran virtuel : il faut le gestionnaire de fenêtres d'OS XIII (labwc-XIII) et le raccourci %s." % TOUCHE_AJOUT); return
            self.diff = Diffusion(PORT, nom, t[1], 30 if serie else 15, None, "Second écran"); self.doigt = self.diff.geste = Doigt(nom)
            try: url = self.diff.demarrer()
            except OSError as e: self.diff = None; self.l_info.set_text("Impossible de démarrer : %s" % e); return
            self.l_url.set_text(url)
            try:
                png = subprocess.run(["qrencode", "-o", "-", "-s", "8", "-m", "1", url], capture_output=True).stdout
                ld = GdkPixbuf.PixbufLoader(); ld.write(png); ld.close(); self.qr.set_paintable(Gdk.Texture.new_for_pixbuf(ld.get_pixbuf()))
            except Exception: pass
            if serie:
                self.usb = serie; code = self.diff.code; self.chercher()
                S.en_fond(lambda: ouvrir_usb(serie, PORT, code), lambda e: self.l_info.set_text(str(e)) if e else None)
            self.b.set_label("Retirer le second écran"); self.l_info.set_text("Écran « %s » de %d × %d créé à droite de l'écran principal." % (nom, t[1], t[2]))
            try: open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-tablette"), "w").write(url)
            except OSError: pass
        S.en_fond(lambda: ecran_virtuel(True, t[1], t[2]), fin)

    def arreter(self):
        if self.diff:
            try: self.diff.arreter()
            except Exception: pass
            self.diff = None
        if self.doigt: self.doigt.fermer(); self.doigt = None
        if self.usb: s, self.usb = self.usb, None; threading.Thread(target=adb, args=(s, "reverse", "--remove", "tcp:%d" % PORT), daemon=True).start(); self.chercher()
        ecran_virtuel(False)
        try: os.remove(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-tablette"))
        except OSError: pass
        if getattr(self, "b", None): self.b.set_label("Créer le second écran"); self.etat.set_visible(False)


def main():
    sys.exit(Tablette().run([]))
