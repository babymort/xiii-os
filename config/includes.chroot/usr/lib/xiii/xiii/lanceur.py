# OS XIII — Lanceur (Alt + Espace) : une barre de recherche au centre de l'écran, la plus légère possible.
# Applications, paramètres, projets, fichiers (index plocate, en arrière-plan) et petits calculs ; flèches pour choisir,
# Entrée pour ouvrir, Échap pour fermer ; « > » pour les commandes (veille, captures, modes…). 5 styles (Paramètres › Personnalisation). La surface est créée une fois puis gardée : l'ouverture est instantanée.
# Application développée par Matthieu Lamotte.
import os, json, threading, subprocess
from gi.repository import Gtk, Gdk, GLib
from gi.repository import Gtk4LayerShell as LS
from . import apps, config, systeme as S
from .ui import boite, label, ico, gicon_image, sans_accents, calculer

MAX = 9
CHOIX = os.path.expanduser("~/.local/share/xiii/lanceur.json")          # {« fi »: {« Fichiers »: 4}} : ce que vous choisissez pour chaque début de mot

def lire_choix():
    try: d = json.load(open(CHOIX)); return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}
def apprendre(q, titre):
    """Retient le choix fait pour cette recherche et pour ses débuts : « fic » apprend aussi « fi »."""
    if len(q) < 2 or len(q) > 24: return
    d = lire_choix()
    for k in range(2, len(q) + 1): x = d.pop(q[:k], {}); x[titre] = x.get(titre, 0) + (2 if k == len(q) else 1); d[q[:k]] = x
    while len(d) > 600: d.pop(next(iter(d)))
    try: os.makedirs(os.path.dirname(CHOIX), exist_ok=True); config.ecrire_json(CHOIX, d, ensure_ascii=False)
    except OSError: pass
def trier(R, q, d):
    """Ce qu'on a déjà choisi pour cette recherche passe devant, le reste garde son ordre."""
    c = d.get(q, {}); return sorted(R, key=lambda x: -c.get(x[2], 0)) if c else R
STYLES = [("centre", "Barre centrée", "Une ligne qui s'élargit avec les résultats (façon PowerToys)"),
          ("spotlight", "Spotlight", "Grand champ, aperçu du résultat à droite"),
          ("commandes", "Commandes", "Les actions proposées dès l'ouverture ; « > » pour les chercher")]
COMMANDES = [("moon", "Mettre en veille", "xiii-ctl veille-maintenant"), ("lock", "Verrouiller", "xiii-verrou"),
             ("camera", "Capture d'une zone", "xiii-capture zone"), ("app-window", "Capture d'une fenêtre", "xiii-capture fenetre"),
             ("video", "Enregistrer l'écran", "xiii-capture video ecran"), ("layout-dashboard", "Mode Classique", "xiii-ctl mode-classique"),
             ("clapperboard", "Mode Production", "xiii-ctl mode-production"), ("film", "Mode Fiction", "xiii-ctl mode-fiction"),
             ("grid-2x2", "Mode Multicam", "xiii-ctl mode-multicam"), ("palette", "Mode Création", "xiii-ctl mode-creation"),
             ("bell-off", "Ne pas déranger", "xiii-ctl ne-pas-deranger"), ("settings", "Paramètres", "xiii-parametres"),
             ("power", "Éteindre", "systemctl poweroff"), ("rotate-ccw", "Redémarrer", "systemctl reboot")]


class Lanceur:
    def __init__(self, shell):
        self.shell = shell; self.w = None; self.gen = 0; self.items = []; self._src = 0; self._index_apps = None

    # ------------------------------------------------------------ surface
    def _construire(self):
        st = self.style = self.shell.cfg.get("lanceur_style", "centre"); self._sections = self.shell.cfg.get("lanceur_sections")
        w = Gtk.Window(application=self.shell); self.w = w
        LS.init_for_window(w); LS.set_namespace(w, "xiii-lanceur"); LS.set_layer(w, LS.Layer.OVERLAY)
        LS.set_anchor(w, LS.Edge.TOP, True); LS.set_margin(w, LS.Edge.TOP, 140 if st == "spotlight" else 180)
        LS.set_keyboard_mode(w, LS.KeyboardMode.EXCLUSIVE); w.add_css_class("xiii-surface")
        v = boite(True, 6, "panneau", "lanceur", "lanceur-" + st); v.set_size_request(560 if st == "spotlight" else 640, -1)
        if st == "spotlight":
            h = boite(False, 0); h.append(v); self.apercu = boite(True, 8, "panneau", "lanceur-apercu"); self.apercu.set_size_request(300, -1); self.apercu.set_visible(False)
            h.append(self.apercu); w.set_child(h)
        else: w.set_child(v)
        self.e = Gtk.Entry(placeholder_text="Rechercher une appli, un fichier, un paramètre…", hexpand=True); self.e.add_css_class("recherche"); self.e.add_css_class("lanceur-champ")
        self.e.connect("changed", self._change); self.e.connect("activate", lambda *_: self._ouvrir(self.liste.get_selected_row()))
        v.append(self.e)
        self.grille = None
        if st == "spotlight":            # champ vide : applis épinglées du menu Démarrer, en grille sobre
            self.grille = Gtk.FlowBox(max_children_per_line=6, min_children_per_line=6, selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, row_spacing=4, column_spacing=4)
            self.grille.add_css_class("lanceur-grille"); v.append(self.grille)
        self.liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE); self.liste.add_css_class("lanceur-liste")
        self.liste.connect("row-activated", lambda _l, r: self._ouvrir(r)); v.append(self.liste)
        if self.shell.cfg.get("lanceur_sections"): self.liste.set_header_func(self._entete)
        if st == "spotlight": self.liste.connect("row-selected", self._apercu)
        k = Gtk.EventControllerKey(); k.set_propagation_phase(Gtk.PropagationPhase.CAPTURE); k.connect("key-pressed", self._touche); w.add_controller(k)
        w.connect("notify::is-active", lambda win, _p: GLib.timeout_add(150, lambda: (self.fermer() if self.w.get_visible() and not self.w.is_active() else None, False)[1]) if not win.is_active() else None)

    def basculer(self):
        if self.w and self.w.get_visible(): self.fermer()
        else: self.ouvrir()

    def ouvrir(self):
        if self.w and (self.style, self._sections) != (self.shell.cfg.get("lanceur_style", "centre"), self.shell.cfg.get("lanceur_sections")): self.w.destroy(); self.w = None
        if not self.w: self._construire()
        self.e.set_text(""); self._afficher(self._commandes("") if self.style == "commandes" else []); self._epinglees(); self.w.present(); self.e.grab_focus()

    def _epinglees(self):
        if not self.grille: return
        from .ui import vider
        vider(self.grille)
        for i in (self.shell.cfg.get("menu_epingles") or [])[:12]:
            a = apps.par_id(i)
            if not a: continue
            b = Gtk.Button(); b.add_css_class("lanceur-tuile"); b.set_tooltip_text(a.get_display_name())
            x = boite(True, 6); x.append(gicon_image(a.get_icon(), 36)); x.append(label(a.get_display_name(), "petit", xalign=.5, ellipsize=True)); b.set_child(x)
            b.connect("clicked", lambda _b, a=a: (self.fermer(), apps.lancer(a))); self.grille.append(b)
        self.grille.set_visible(not self.e.get_text().strip())

    def _commandes(self, q):
        return [(ic, None, n, "Commande", lambda c=c: S.detacher(["sh", "-c", c])) for ic, n, c in COMMANDES if q in sans_accents(n)]

    @staticmethod
    def _section(sous):
        return "Calcul" if sous.startswith("Calcul") else "Applications" if sous == "Application" else "Outils et actions" if sous == "Action" or sous.startswith("Outil") else "Paramètres" if sous.startswith("Paramètres") else "Commandes" if sous == "Commande" else "Fichiers"

    def _entete(self, row, avant):
        i = row.get_index(); s = self._section(self.items[i][3]) if i < len(self.items) else ""
        if avant is None or (avant.get_index() < len(self.items) and self._section(self.items[avant.get_index()][3]) != s):
            row.set_header(label(s.upper(), "petit", "attenue", "lanceur-section", xalign=0))
        else: row.set_header(None)

    def _apercu(self, _l, row):
        from .ui import vider
        vider(self.apercu)
        if not row or row.get_index() >= len(self.items): self.apercu.set_visible(False); return
        ic, gic, titre, sous, _f = self.items[row.get_index()]
        im = gicon_image(gic, 96) if gic is not None else ico(ic or "file", 72, "c"); im.set_halign(Gtk.Align.CENTER); self.apercu.append(im)
        self.apercu.append(label(titre, "titre", xalign=0.5, wrap=True)); self.apercu.append(label(sous, "attenue", xalign=0.5, wrap=True))
        self.apercu.append(label("Entrée pour ouvrir", "petit", "attenue", xalign=0.5)); self.apercu.set_visible(True)

    def fermer(self):
        if self.w: self.w.set_visible(False)

    # ------------------------------------------------------------ recherche
    def _apps(self):
        if self._index_apps is None or getattr(self.shell, "_gen_apps_lanceur", 0) != getattr(self, "_gen", 0):
            self._index_apps = [(sans_accents(a.get_display_name()), sans_accents((a.get_description() or "") + " " + " ".join(a.get_keywords() or [])), a) for a in apps.toutes()]
        return self._index_apps

    def _change(self, *_):
        self.gen += 1; g = self.gen; brut = self.e.get_text().strip(); q = sans_accents(brut)
        if self.grille: self.grille.set_visible(not q)
        if not q: self._afficher(self._commandes("") if self.style == "commandes" else []); return
        if brut.startswith(">"): self._afficher(self._commandes(sans_accents(brut[1:].strip()))); return
        R = []
        r = calculer(brut)
        if r: R.append(("calculator", None, "= " + r, "Calcul · Entrée pour copier", lambda r=r: Gdk.Display.get_default().get_clipboard().set_text(r)))
        A = [(not n.startswith(q), n, a) for n, d, a in self._apps() if q in n or (len(q) > 2 and q in d)]
        try: usage = json.load(open(apps.USAGE))
        except (OSError, ValueError): usage = {}
        for _p, _n, a in sorted(A, key=lambda x: (x[0], -usage.get(x[2].get_id() or "", 0), x[1]))[:6]:
            R.append((None, a.get_icon(), a.get_display_name(), "Application", lambda a=a: apps.lancer(a)))
        from .trouver import chercher
        deja = {x[2] for x in R}; T = [(ic, gic, t, "Outil · " + s if s != "Action" else s, fn) for t, s, ic, gic, fn in chercher(brut) if t not in deja]
        R = R[:4] + T if len(brut.split()) < 2 else T + R                 # plusieurs mots : on décrit ce qu'on veut faire
        R += self._commandes(q)[:2]
        try:
            from .pages_index import INDEX
            for cle, t, ic, chemin, mots in INDEX:
                if q in sans_accents(t + " " + mots):
                    R.append((ic, None, t, chemin if chemin.startswith("Paramètres") else "Paramètres · " + chemin, lambda c=cle: S.detacher(["xiii-parametres", "--page", c])))
                    if sum(1 for x in R if x[3].startswith("Paramètres")) >= 3: break
        except Exception: pass
        self.q = q; R = R[:1] * bool(r) + trier(R[bool(r):], q, lire_choix())
        # GUSTAVE : une question (« ? » ou plusieurs mots) passe en tête, sinon en dernière ligne ; Entrée = réponse dans sa fenêtre
        g_ = ("sparkles", None, "Demander à GUSTAVE", brut, lambda b=brut: S.detacher(["xiii-gustave", "fenetre", "--demander", b]))
        if brut.endswith("?") or (len(brut.split()) >= 3 and not T) or not R: R.insert(0, g_)
        else: R.append(g_)
        self._afficher(R)
        # fichiers : index plocate dans un fil, seulement si on s'arrête de taper (pas de blocage à chaque touche)
        if len(q) >= 3 and not S.DEMO:
            if self._src: GLib.source_remove(self._src)
            self._src = GLib.timeout_add(160, self._fichiers, g, brut, R)

    def _fichiers(self, g, brut, R):
        self._src = 0
        def fil():
            maison = os.path.expanduser("~")
            try: out = subprocess.run(["plocate", "-i", "-l", "60", "--", brut], capture_output=True, text=True, timeout=2).stdout.splitlines()
            except Exception: out = []
            F = [l for l in out if l.startswith(maison + "/") and "/." not in l[len(maison):]][:5]
            GLib.idle_add(lambda: (self._ajouter_fichiers(g, F, R), False)[1])
        threading.Thread(target=fil, daemon=True).start()
        return False

    def _ajouter_fichiers(self, g, F, R):
        if g != self.gen or not F: return
        maison = os.path.expanduser("~")
        self._afficher(R[:MAX - len(F)] + [(None, apps.icone_fichier(f), os.path.basename(f), os.path.dirname(f).replace(maison, "~"), lambda f=f: apps.ouvrir_fichier(f)) for f in F], garder=True)

    # ------------------------------------------------------------ affichage
    def _afficher(self, R, garder=False):
        sel = self.liste.get_selected_row(); i = sel.get_index() if (garder and sel) else 0
        while (c := self.liste.get_first_child()): self.liste.remove(c)
        self.items = R[:MAX]
        for ic, gic, titre, sous, _f in self.items:
            r = boite(False, 12, margin_top=4, margin_bottom=4, margin_start=8, margin_end=8)
            r.append(gicon_image(gic, 28) if gic is not None else ico(ic or "file", 22, "c"))
            v = boite(True, 0); v.append(label(titre, "gras", ellipsize=True)); v.append(label(sous, "petit", "attenue", ellipsize=True)); r.append(v)
            self.liste.append(r)
        self.liste.set_visible(bool(self.items))
        row = self.liste.get_row_at_index(min(i, len(self.items) - 1)) if self.items else None
        if row: self.liste.select_row(row)

    def _ouvrir(self, row):
        if not row or row.get_index() >= len(self.items): return
        x = self.items[row.get_index()]; self.fermer()
        if x[2] != "Demander à GUSTAVE" and not x[3].startswith("Calcul") and self.e.get_text().strip(): apprendre(getattr(self, "q", ""), x[2])
        x[4]()

    def _touche(self, c, kv, code, st):
        if kv == Gdk.KEY_Escape: self.fermer(); return True
        if kv in (Gdk.KEY_Down, Gdk.KEY_Up, Gdk.KEY_Tab):
            sel = self.liste.get_selected_row(); i = sel.get_index() if sel else -1
            i = (i + (-1 if kv == Gdk.KEY_Up else 1)) % max(1, len(self.items))
            r = self.liste.get_row_at_index(i)
            if r: self.liste.select_row(r)
            return True
        return False
