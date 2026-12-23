# OS XIII — Paramètres (aussi complets que ceux de Windows 11, aux couleurs de la Suite XIII).
# Lancement : xiii-parametres [--page clé]
# Application développée par Matthieu Lamotte.
import os, sys, re, glob, json, ipaddress, shutil, subprocess, pwd, time, datetime, threading, urllib.request, urllib.parse, grp, shlex
import xml.etree.ElementTree as ET
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Gio, Pango, Graphene
from . import config, theme, systeme as S, apps
from .ui import *
from . import animations as A
from .pages_index import PAGES, PAR_CLE, CATEGORIES, ALIAS, INDEX
from .panneaux import METEO

FONDS_PERSO = os.path.join(GLib.get_user_data_dir(), "xiii", "fonds")
RC = os.path.join(GLib.get_user_config_dir(), "labwc", "rc.xml")
PASTILLES_MAC = ["#8e8e93", "#007aff", "#0a84ff", "#34c759", "#ff9500", "#af52de", "#5856d6", "#ff3b30", "#ff2d55", "#30b0c7", "#ffcc00", "#64d2ff", "#a2845e", "#5ac8fa", "#ff9f0a"]
CLES_THEME = {"theme", "fen_arrondi", "fen_ombres", "fen_bordure", "fen_bordure_accent", "fen_boutons", "police_mono", "contraste", "accent_modes", "icones_style", "curseur_style", "animations_douces", "sons_feutres", "imitation_apparence", "accent", "icones_tierces", "transparence", "animations", "taille_texte", "curseur_taille", "police", "verrou_fond", "theme_perso", "contraste", "densite"}

# ------------------------------------------------------------------------------------------------ rc.xml de labwc
def rc_lire():
    try:
        return ET.parse(RC)
    except Exception:
        return ET.ElementTree(ET.fromstring("<labwc_config/>"))

def rc_noeud(racine, chemin, attrs=None):
    """Trouve/crée racine/a/b ; attrs pour le dernier (ex : device category=touchpad)."""
    n = racine
    parts = chemin.split("/")
    for i, p in enumerate(parts):
        a = attrs if i == len(parts) - 1 else None
        trouve = None
        for e in n.findall(p):
            if not a or all(e.get(k) == v for k, v in a.items()):
                trouve = e; break
        if trouve is None:
            trouve = ET.SubElement(n, p, a or {})
        n = trouve
    return n

def rc_ecrire(modif):
    t = rc_lire(); modif(t.getroot())
    os.makedirs(os.path.dirname(RC), exist_ok=True)
    t.write(RC, encoding="unicode", xml_declaration=True)
    theme.reconfigurer_labwc()

def rc_valeur(chemin, attrs=None, defaut=None):
    t = rc_lire().getroot()
    n = t
    for i, p in enumerate(chemin.split("/")):
        a = attrs if i == len(chemin.split("/")) - 1 else None
        n2 = None
        for e in n.findall(p):
            if not a or all(e.get(k) == v for k, v in a.items()):
                n2 = e; break
        if n2 is None: return defaut
        n = n2
    return (n.text or "").strip() or defaut

# ================================================================================================ application
NOMS_DOIGTS = {"right-index-finger": "Index droit", "left-index-finger": "Index gauche", "right-thumb": "Pouce droit", "left-thumb": "Pouce gauche",
               "right-middle-finger": "Majeur droit", "left-middle-finger": "Majeur gauche"}

class Parametres(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="fr.xiii.Parametres", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.cfg = config.charger(); self.win = None; self.page = "accueil"; self.histo = []; self.resultats = []

    def do_command_line(self, cl):
        args = cl.get_arguments()[1:]
        page = "accueil"
        if "--page" in args:
            i = args.index("--page")
            if i + 1 < len(args): page = args[i + 1]
        self.activate(); self.aller(ALIAS.get(page, page))
        return 0

    def do_activate(self):
        if self.win:
            self.win.present(); return
        couleurs(self.cfg)
        self.css = Gtk.CssProvider(); self.css.load_from_string(theme.css_parametres(self.cfg))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), self.css, Gtk.STYLE_PROVIDER_PRIORITY_USER + 10)
        Gtk.Settings.get_default().set_property("gtk-icon-theme-name", theme.nom_icones(self.cfg))
        w = Gtk.ApplicationWindow(application=self, title="Paramètres", default_width=1180, default_height=780)
        w.add_css_class("parametres"); self.win = w
        corps = boite(False, 0); w.set_child(corps)
        # navigation
        nav = boite(True, 6, "nav"); nav.set_size_request(290, -1)
        nav.set_margin_top(0)
        tete = boite(False, 10, margin_top=16, margin_start=16, margin_end=16)
        tete.append(label("Paramètres", "nav-titre")); nav.append(tete)
        self.carte_compte = Gtk.Button(); self.carte_compte.add_css_class("nav-item"); self.carte_compte.set_margin_start(10); self.carte_compte.set_margin_end(10)
        self.carte_compte.connect("clicked", lambda *_: self.aller("compte")); nav.append(self.carte_compte)
        self.cherche = Gtk.SearchEntry(placeholder_text="Rechercher un paramètre", margin_start=16, margin_end=16, margin_bottom=8)
        self.cherche.connect("search-changed", self.rechercher); nav.append(self.cherche)
        self.cherche.connect("activate", lambda e: self.resultats and (setattr(self, "trouve", sans_accents(e.get_text().strip().lower())), self.aller(self.resultats[0][0])))
        self.nav_liste = boite(True, 2, margin_start=12, margin_end=12)
        nav.append(defilant(self.nav_liste)); self.nav_liste.set_vexpand(True)
        nav.append(label("Application développée par Matthieu Lamotte", "credit", xalign=0.5, margin_bottom=12, margin_top=8))
        corps.append(nav)
        # contenu
        droite = boite(True, 0, hexpand=True)
        self.fil = boite(False, 4, margin_top=24, margin_start=40, margin_end=40, margin_bottom=12); droite.append(self.fil)
        self.defil = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        droite.append(self.defil); corps.append(droite)
        self.remplir_nav(); self.maj_compte()
        self.mon = config.surveiller(self.cfg_change)
        k = Gtk.EventControllerKey(); k.connect("key-pressed", self.touche); w.add_controller(k)
        w.present()
        if not self.page or self.page == "accueil": self.aller("accueil")

    def touche(self, c, kv, code, etat):
        if kv == Gdk.KEY_f and etat & Gdk.ModifierType.CONTROL_MASK:
            self.cherche.grab_focus(); return True
        if kv == Gdk.KEY_BackSpace and etat & Gdk.ModifierType.ALT_MASK or kv == Gdk.KEY_Escape and self.histo:
            self.retour(); return True
        return False

    def cfg_change(self, cfg):
        self.cfg = cfg; couleurs(cfg); theme._cache.clear()
        self.css.load_from_string(theme.css_parametres(cfg))

    def regler(self, **kw):
        """Enregistre des réglages ; propage le thème au système si besoin."""
        if ("fond" in kw and self.cfg.get("accent_fond") and kw.get("accent_fond", True)) or kw.get("accent_fond"):
            a = theme.couleur_dominante(kw.get("fond") or self.cfg.get("fond"))
            if a: kw["accent"] = a
        if {"theme", "accent", "theme_perso", "imitation_apparence"} & set(kw) and "fond" not in kw and theme.fond_par_defaut(self.cfg.get("fond")):
            c2 = dict(self.cfg); c2.update(kw); kw["fond"] = theme.fond_assorti(c2)
        acc_avant = self.cfg.get("accent")
        self.cfg = config.modifier(**kw)
        if {"animations", "animations_fenetres", "accent", "theme", "theme_perso", "fen_transparence_inactives"} & set(kw):
            from . import labwc_xiii as LX
            if LX.present(): S.en_fond(LX.synchro, lambda *_: None, dict(self.cfg))
        if CLES_THEME & set(kw) or self.cfg.get("accent") != acc_avant:
            Gtk.Settings.get_default().set_property("gtk-icon-theme-name", theme.nom_icones(self.cfg))
            theme.appliquer_systeme(self.cfg)
            couleurs(self.cfg); theme._cache.clear(); self.css.load_from_string(theme.css_parametres(self.cfg))
            GLib.idle_add(lambda: (self.remplir_nav(), self.aller(self.page, histo=False), False)[-1])

    # ------------------------------------------------------------------ navigation
    def maj_compte(self):
        u = pwd.getpwuid(os.getuid()); nom = u.pw_gecos.split(",")[0] or u.pw_name
        bx = boite(False, 12, margin_top=8, margin_bottom=8)
        bx.append(avatar(64 if False else 48, nom))
        v = boite(True, 2, valign=Gtk.Align.CENTER); v.append(label(nom, "gras")); v.append(label("Compte local · " + u.pw_name, "attenue", "petit"))
        bx.append(v); self.carte_compte.set_child(bx)

    def remplir_nav(self):
        vider(self.nav_liste); self.boutons_nav = {}
        for cle, titre, ic, _, _, _ in CATEGORIES:
            b = Gtk.Button(); b.add_css_class("nav-item")
            bx = boite(False, 12); barre = Gtk.Box(); barre.add_css_class("nav-barre"); bx.append(barre)
            if theme.imitation(self.cfg) == "macos":     # Réglages Système de macOS : pictogramme blanc sur pastille de couleur
                pa = Gtk.Box(valign=Gtk.Align.CENTER); pa.add_css_class("mac-pastille"); pa.append(ico(ic, 13, "#ffffff"))
                pr = Gtk.CssProvider(); pr.load_from_string(".mac-pastille { background: %s; }" % PASTILLES_MAC[len(self.boutons_nav) % len(PASTILLES_MAC)])
                pa.get_style_context().add_provider(pr, 900); bx.append(pa)
            else: bx.append(ico(ic, 18, "c"))
            bx.append(label(titre)); b.set_child(bx); b._barre = barre
            b.connect("clicked", lambda _b, c=cle: self.aller(c))
            self.nav_liste.append(b); self.boutons_nav[cle] = b
        self.surligner()

    def surligner(self):
        p = PAR_CLE.get(self.page); cat = (p[3] or p[0]) if p else "accueil"
        if self.page == "recherche": cat = None
        for c, b in getattr(self, "boutons_nav", {}).items():
            on = c == cat
            (b.add_css_class if on else b.remove_css_class)("sel")
            (b._barre.add_css_class if on else b._barre.remove_css_class)("sel")

    def aller(self, cle, histo=True):
        cle = ALIAS.get(cle, cle)
        if cle not in PAR_CLE: cle = "accueil"
        if histo and self.page != cle and self.win: self.histo.append(self.page)
        self.page = cle
        if not self.win: return
        p = PAR_CLE[cle]
        vider(self.fil)
        if self.histo and p[3]:
            self.fil.append(bouton(None, "chevron-left", "plat", taille=18, tip="Retour", rappel=self.retour))
        if p[3]:
            pb = Gtk.Button(); pb.add_css_class("fil-lien"); pb.set_child(label(PAR_CLE[p[3]][1], "fil-txt"))
            pb.connect("clicked", lambda *_: self.aller(p[3])); self.fil.append(pb)
            self.fil.append(label("›", "page-titre", "attenue"))
        self.fil.append(label(p[1], "page-titre"))
        contenu = boite(True, 4, margin_start=40, margin_end=40, margin_bottom=40, hexpand=True)
        try:
            getattr(self, "p_" + cle, self.p_categorie)(contenu, cle)
        except Exception as e:
            import traceback; traceback.print_exc()
            contenu.append(label("Erreur dans cette page : %s" % e, "attenue", wrap=True))
        regrouper(contenu, self.cfg)
        self.defil.set_child(contenu)
        self.defil.get_vadjustment().set_value(0)
        self.win.set_title("Paramètres — " + p[1])
        self.surligner()
        if getattr(self, "trouve", None): GLib.timeout_add(250, self.montrer_trouve, contenu, self.trouve); self.trouve = None

    def montrer_trouve(self, contenu, q):
        """Arrivée depuis la recherche : le réglage dont le titre correspond est surligné et amené à l'écran."""
        def chercher(w):
            while w:
                if (w.has_css_class("reglage-titre") or w.has_css_class("groupe-titre")) and q in sans_accents(w.get_text().lower()): return w
                r = chercher(w.get_first_child())
                if r: return r
                w = w.get_next_sibling()
        lb = chercher(contenu.get_first_child()); row = lb
        while row and not row.has_css_class("reglage"): row = row.get_parent()
        row = row or lb     # un titre de groupe : on l'amène à l'écran sans le surligner
        if not row: return False
        ok, pt = row.compute_point(contenu, Graphene.Point())
        if ok: self.defil.get_vadjustment().set_value(max(0, pt.y - 80))
        if row is lb: return False
        row.add_css_class("trouve"); row.grab_focus()
        GLib.timeout_add(2200, lambda: (row.remove_css_class("trouve"), False)[1])
        return False

    def retour(self):
        if self.histo: self.aller(self.histo.pop(), histo=False)

    def rechercher(self, e):
        q = e.get_text().strip().lower()
        if not q:
            self.resultats = []; self.aller("accueil"); return
        q = sans_accents(q)
        res = self.resultats = [x for x in INDEX if q in sans_accents(x[1] + " " + x[4])]
        vider(self.fil); self.fil.append(label("Résultats pour « %s »" % e.get_text().strip(), "page-titre"))
        c = boite(True, 4, margin_start=40, margin_end=40, margin_bottom=40)
        if not res: c.append(label("Aucun paramètre trouvé.", "attenue"))
        for cle, t, ic, ch, _ in res:
            c.append(reglage(ic, t, ch, clic=lambda c=cle, q=q: (setattr(self, "trouve", q), self.aller(c))))
        regrouper(c, self.cfg); self.page = "recherche"; self.surligner(); self.defil.set_child(c)

    # ------------------------------------------------------------------ page catégorie générique
    def p_categorie(self, c, cle):
        for p in PAGES:
            if p[3] == cle:
                c.append(reglage(p[2], p[1], p[4], clic=lambda k=p[0]: self.aller(k)))

    # ================================================================== ACCUEIL
    def p_accueil(self, c, cle):
        i = S.infos_systeme(); cfg = self.cfg
        hero = boite(False, 20, "hero")
        pic = vignette(cfg["fond"], 220, 124)
        f = Gtk.Frame(); f.set_child(pic); f.add_css_class("apercu-theme"); hero.append(f)
        v = boite(True, 4, valign=Gtk.Align.CENTER, hexpand=True)
        v.append(label(i["hote"], "hero-grand")); v.append(label(i["nom"] + (" · " + i["version"] if i["version"] else ""), "attenue"))
        v.append(label(i["cpu"] + " · " + i["ram"], "attenue", "petit", ellipsize=True))
        r = boite(False, 8, margin_top=8); r.append(bouton("Renommer", None, "fantome", rappel=lambda: self.aller("apropos")))
        r.append(bouton("Personnaliser", "palette", "fantome", taille=14, rappel=lambda: self.aller("perso"))); v.append(r)
        hero.append(v); c.append(hero)
        g = Gtk.FlowBox(max_children_per_line=2, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True, margin_top=12)
        c.append(g)
        def carte(ic, titre, sous_fn, page):
            b = Gtk.Button(); b.add_css_class("reglage")
            bx = boite(False, 14); bx.append(ico(ic, 26, "c"))
            vv = boite(True, 2); vv.append(label(titre, "reglage-titre")); sl = label("…", "reglage-sous", ellipsize=True); vv.append(sl); bx.append(vv)
            b.set_child(bx); b.connect("clicked", lambda *_: self.aller(page)); g.append(b)
            S.en_fond(sous_fn, lambda t: sl.set_text(t if isinstance(t, str) else "—"))
        def reseau():
            e = S.etat_reseau()
            return ("Connecté à " + e["nom"]) if e["type"] else "Non connecté"
        carte("globe", "Réseau et Internet", reseau, "reseau")
        carte("bluetooth", "Bluetooth", lambda: ("Activé · %d appareil(s)" % len([d for d in S.bt_appareils() if d["connecte"]])) if S.bt_actif() else "Désactivé", "bluetooth")
        carte("palette", "Personnalisation", lambda: "Thème %s · accent %s" % (theme.NOMS_THEMES.get(cfg["theme"], cfg["theme"]), theme.palette(cfg)["accent"]), "theme")
        carte("battery-full", "Alimentation", lambda: (lambda b: ("%d %% · %s" % (b["pct"], b["etat"])) if b else "Sur secteur")(S.batterie()), "alimentation")
        carte("hard-drive", "Stockage", lambda: (lambda d: "%s libres sur %s" % (S.humain(d[0]["libre"]), S.humain(d[0]["total"])) if d else "—")(S.disques()), "stockage")
        carte("refresh-cw", "Mises à jour", lambda: "Rechercher des mises à jour", "maj")
        c.append(groupe_titre("Réglages fréquents"))
        g2 = Gtk.FlowBox(max_children_per_line=4, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True)
        c.append(g2)
        for ic, t_, s_, pg in (("monitor", "Écran", "Résolution, échelle", "ecran"), ("volume-2", "Son", "Sorties et volume", "son"),
                               ("image", "Fond d'écran", "Fonds XIII ou vos images", "fond"), ("lock", "Écran verrouillé", "Image et widgets", "verrou"),
                               ("languages", "Langue", "Français ou anglais", "langue"), ("clapperboard", "Mode tournage", "Rien ne ralentit le PC", "xiii"),
                               ("wifi", "Wi-Fi par QR code", "Partager le réseau", "wifi"), ("sparkles", "Claude", "Relier OS XIII à Claude", "claude")):
            b = Gtk.Button(); b.add_css_class("reglage"); bx = boite(False, 12); bx.append(ico(ic, 22, "c"))
            vv = boite(True, 2); vv.append(label(t_, "reglage-titre")); vv.append(label(s_, "reglage-sous", ellipsize=True)); bx.append(vv)
            b.set_child(bx); b.connect("clicked", lambda _b, pg=pg: self.aller(pg)); g2.append(b)

    # ================================================================== SYSTÈME
    def p_ecran(self, c, cle):
        cfg = self.cfg
        c.append(groupe_titre("Luminosité et couleur"))
        lum = S.luminosite()
        if lum is not None:
            c.append(reglage("sun-medium", "Luminosité", "Réglez la luminosité de l'écran intégré",
                             droite=dim(curseur(lum, lambda v: S.en_fond(S.regler_luminosite, None, v)), 260)))
        c.append(reglage("moon-star", "Lumière nocturne", "Réduit la lumière bleue pour reposer les yeux",
                         droite=interrupteur(cfg["lumiere_nocturne"], lambda on: self.regler(lumiere_nocturne=on))))
        c.append(reglage("thermometer", "Intensité de la lumière nocturne", "Plus chaud = plus orangé",
                         droite=dim(curseur(cfg["nocturne_temp"], lambda v: self.regler(nocturne_temp=int(v)), 2500, 6000, 100, 400), 260)))
        E = S.ecrans()
        if len(E) > 1: self.plusieurs_ecrans(c, E)
        for e in E:
            c.append(groupe_titre("Écran " + e["nom"] + (" — " + e["desc"] if e["desc"] != e["nom"] else "")))
            modes = sorted({(w, h) for w, h, _ in e["modes"]}, key=lambda m: -m[0] * m[1])
            res = deroulant([("%dx%d" % m, "%d × %d%s" % (m[0], m[1], " (recommandé)" if i == 0 else "")) for i, m in enumerate(modes)],
                            "%dx%d" % (e["w"], e["h"]), lambda v, e=e: self.ecran(e, mode=v))
            c.append(reglage("monitor", "Résolution de l'écran", "", droite=res))
            pr = boite(False, 6)
            ew = Gtk.SpinButton.new_with_range(320, 7680, 2); ew.set_value(e["w"]); eh = Gtk.SpinButton.new_with_range(200, 4320, 2); eh.set_value(e["h"])
            ez = Gtk.SpinButton.new_with_range(20, 360, 1); ez.set_value(round(e["hz"] or 60))
            for x, l in ((ew, None), (eh, "×"), (ez, "Hz")):
                if l == "×": pr.append(label("×"))
                pr.append(x)
                if l == "Hz": pr.append(label("Hz"))
            pr.append(bouton("Essayer", None, "fantome", rappel=lambda e=e, ew=ew, eh=eh, ez=ez: self.ecran_perso(e, int(ew.get_value()), int(eh.get_value()), float(ez.get_value()))))
            c.append(reglage("ruler", "Résolution personnalisée", "Pour un écran ou un vidéoprojecteur mal reconnu", droite=pr))
            hz = sorted({r for w, h, r in e["modes"] if (w, h) == (e["w"], e["h"])}, reverse=True)
            if len(hz) > 1:
                c.append(reglage("gauge", "Fréquence de rafraîchissement", "", droite=deroulant([(str(h), "%.0f Hz" % h) for h in hz], str(e["hz"]),
                                                                                                  lambda v, e=e: self.ecran(e, hz=float(v)))))
            c.append(reglage("move-horizontal", "Mise à l'échelle", "Taille du texte, des applications et des éléments",
                             droite=deroulant([(str(x), "%d %%" % int(x * 100)) for x in (1.0, 1.25, 1.5, 1.75, 2.0)], str(float(e["echelle"])),
                                              lambda v, e=e: self.ecran(e, echelle=float(v)))))
            c.append(reglage("rotate-ccw", "Orientation", "", droite=deroulant([("normal", "Paysage"), ("90", "Portrait"), ("180", "Paysage (retourné)"), ("270", "Portrait (retourné)")],
                                                                                e["rotation"], lambda v, e=e: self.ecran(e, rotation=v))))
        c.append(info("Les réglages d'écran sont mémorisés et réappliqués à chaque ouverture de session."))

    def plusieurs_ecrans(self, c, E):
        """Écran principal, disposition, barre des tâches sur chaque écran et mode de chaque écran."""
        from .modes import MODES
        cfg = self.cfg
        c.append(groupe_titre("Plusieurs écrans"))
        noms = [e["nom"] for e in E]
        defaut = next((n for n in noms if n.startswith(("eDP", "LVDS", "DSI"))), None) or min(E, key=lambda e: (e["x"], e["y"]))["nom"]
        princ = cfg.get("ecran_principal") if cfg.get("ecran_principal") in noms else defaut
        c.append(reglage("star", "Écran principal", "Garde la barre du haut, la barre des tâches, les icônes et le mode choisi",
                         droite=deroulant([(e["nom"], "%s — %s" % (e["nom"], e["desc"]) if e["desc"] != e["nom"] else e["nom"]) for e in E], princ,
                                          lambda v: self.regler(ecran_principal=v), 300)))
        c.append(reglage("panel-bottom", "Barre des tâches sur tous les écrans", "Démarrer, applis et heure sur chaque écran",
                         droite=interrupteur(cfg.get("barre_tous_ecrans", True), lambda on: self.regler(barre_tous_ecrans=on))))
        c.append(reglage("app-window", "Applis affichées dans les barres", "Comme Windows : toutes les applis sur chaque barre, ou chaque appli sur la barre de son écran",
                         droite=deroulant([("toutes", "Toutes les barres"), ("ecran", "La barre de son écran")], cfg.get("barre_applis_ecrans", "toutes"),
                                          lambda v: self.regler(barre_applis_ecrans=v), 220)))
        p = next(e for e in E if e["nom"] == princ)
        pw, ph = S.taille_logique(p)
        modes_e = dict(cfg.get("modes_ecrans") or {})
        for i, e in enumerate([e for e in E if e["nom"] != princ]):
            t = "Écran %d — %s" % (i + 2, e["desc"] if e["desc"] != e["nom"] else e["nom"])
            c.append(reglage("layout-dashboard", t + " : mode", "Un mode à part sur cet écran (ex. Multicam ici, Fiction sur l'écran principal)",
                             droite=deroulant([(k, n) for k, n, *_ in MODES], modes_e.get(e["nom"], "classique"),
                                              lambda v, n=e["nom"]: self.regler(modes_ecrans=dict(self.cfg.get("modes_ecrans") or {}, **{n: v})), 200)))
            ew, eh = S.taille_logique(e)
            if e["x"] >= p["x"] + pw: cote = "droite"
            elif e["x"] + ew <= p["x"]: cote = "gauche"
            elif e["y"] + eh <= p["y"]: cote = "dessus"
            else: cote = "dessous"
            c.append(reglage("move", t + " : position", "Par rapport à l'écran principal (la souris passe d'un écran à l'autre par ce bord)",
                             droite=deroulant([("droite", "À droite"), ("gauche", "À gauche"), ("dessus", "Au-dessus"), ("dessous", "En dessous")], cote,
                                              lambda v, e=e: self.placer_ecran(p, e, v), 200)))

    def placer_ecran(self, p, e, cote):
        pw, ph = S.taille_logique(p); ew, eh = S.taille_logique(e)
        pp, pe = {"droite": ((0, 0), (pw, 0)), "gauche": ((ew, 0), (0, 0)), "dessus": ((0, eh), (0, 0)), "dessous": ((0, 0), (0, ph))}[cote]
        ec = dict(self.cfg.get("ecrans", {}))
        for x, pos in ((p, pp), (e, pe)):
            S.en_fond(S.regler_ecran, None, x["nom"], None, None, None, None, None, None, False, pos)
            d = dict(ec.get(x["nom"], {})); d["pos"] = list(pos); ec[x["nom"]] = d
        self.regler(ecrans=ec)

    def ecran_perso(self, e, w, h, hz):
        """Essaie une résolution personnalisée : retour automatique à l'ancienne au bout de 15 s si on ne confirme pas (écran noir)."""
        ancien = (e["w"], e["h"], e["hz"])
        S.en_fond(S.regler_ecran, None, e["nom"], w, h, hz, None, None, None, True)
        d = Gtk.Window(transient_for=self.win, modal=True, title="Résolution personnalisée", default_width=420); d.add_css_class("parametres")
        v = boite(True, 12, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label("Garder %d × %d à %.0f Hz ?" % (w, h, hz), "page-titre")); msg = label("", "attenue", wrap=True); v.append(msg)
        n = [15]; fini = [False]
        def retour():
            if fini[0]: return
            fini[0] = True; S.en_fond(S.regler_ecran, None, e["nom"], ancien[0], ancien[1], ancien[2]); d.close()
        def garder():
            fini[0] = True
            ec = dict(self.cfg.get("ecrans", {})); dd = dict(ec.get(e["nom"], {})); dd.update(w=w, h=h, hz=hz, perso=True); ec[e["nom"]] = dd; self.regler(ecrans=ec); d.close()
        def tic():
            if fini[0]: return False
            n[0] -= 1; msg.set_text("Retour à l'ancienne résolution dans %d s." % n[0])
            if n[0] <= 0: retour(); return False
            return True
        tic(); GLib.timeout_add_seconds(1, tic)
        r = boite(False, 8, halign=Gtk.Align.END); r.append(bouton("Revenir", None, "fantome", rappel=retour)); r.append(bouton("Garder", None, "pilule", rappel=garder)); v.append(r)
        d.set_child(v); d.connect("close-request", lambda *_: (retour() if not fini[0] else None, False)[1]); d.present()

    def ecran(self, e, mode=None, hz=None, echelle=None, rotation=None):
        w = h = None
        if mode: w, h = map(int, mode.split("x"))
        S.en_fond(S.regler_ecran, None, e["nom"], w, h, hz, echelle, rotation)
        ec = dict(self.cfg.get("ecrans", {})); d = dict(ec.get(e["nom"], {}))
        if mode: d.update(w=w, h=h); d.pop("perso", None)
        if hz: d["hz"] = hz
        if echelle: d["echelle"] = echelle
        if rotation: d["rotation"] = rotation
        ec[e["nom"]] = d; self.regler(ecrans=ec)

    def p_son(self, c, cle):
        so, en, fl = S.sorties(), S.entrees(), S.flux_apps()
        from .osd import STYLES
        c.append(groupe_titre("Indicateur de volume (touches du clavier)"))
        c.append(reglage("sliders-vertical", "Style", "Comme Android : pilule au bord, barre, ligne ou jauge ronde",
                         droite=deroulant(STYLES + [("aucun", "Aucun")], self.cfg.get("osd_style", "android"), lambda v: (self.regler(osd_style=v), S.detacher(["xiii-ctl", "volume"])), 260)))
        c.append(groupe_titre("Sortie"))
        if so:
            d = next((s for s in so if s["defaut"]), so[0])
            c.append(reglage("speaker", "Choisir où lire le son", "", droite=deroulant([(s["nom"], s["desc"]) for s in so], d["nom"],
                                                                                    lambda v: S.en_fond(S.sortie_defaut, lambda _: self.aller("son", False), v), 320)))
            c.append(reglage("volume-2", "Volume", d["desc"], droite=dim(curseur(d["vol"], lambda v: S.en_fond(S.regler_volume, None, v)), 280)))
            c.append(reglage("volume-x", "Couper le son", "", droite=interrupteur(d["muet"], lambda on: S.en_fond(S.basculer_muet))))
            c.append(reglage("audio-lines" if os.path.exists(theme.LUCIDE + "/audio-lines.svg") else "volume-2", "Tester le son", "Joue un son court sur la sortie choisie",
                             droite=bouton("Tester", None, "fantome", rappel=lambda: S.detacher("timeout 2 speaker-test -t sine -f 523 -c 2 -l 1"))))
        else:
            c.append(info("Aucune sortie audio détectée."))
        c.append(groupe_titre("Entrée"))
        if en:
            d = next((s for s in en if s["defaut"]), en[0])
            c.append(reglage("mic", "Choisir un périphérique pour parler ou enregistrer", "", droite=deroulant([(s["nom"], s["desc"]) for s in en], d["nom"],
                                                                                                          lambda v: S.en_fond(S.entree_defaut, None, v), 320)))
            c.append(reglage("mic", "Volume d'entrée", d["desc"], droite=dim(curseur(d["vol"], lambda v: S.en_fond(S.regler_entree, None, v), 0, 150), 280)))
        else:
            c.append(info("Aucun micro détecté."))
        c.append(groupe_titre("Mélangeur de volume"))
        if not fl: c.append(info("Aucune application ne joue de son actuellement."))
        for f in fl:
            c.append(reglage("app-window", f["nom"], "", droite=dim(curseur(f["vol"], lambda v, i=f["idx"]: S.en_fond(S.regler_flux, None, i, v)), 280)))
        c.append(reglage("sliders-horizontal", "Réglages audio avancés", "Profils de carte son, ports, niveaux (pavucontrol)", clic=lambda: S.detacher("pavucontrol")))
        c.append(groupe_titre("Dépannage"))
        c.append(reglage("wrench", "Réparer le son", "Pas de son ? Relance le son et réactive les sorties muettes",
                         droite=bouton("Réparer", None, "pilule", rappel=lambda: (self.toast("Réparation du son…"), S.detacher("xiii-reparer-son")))))
        c.append(reglage("cpu", "Pilotes et firmwares", "Recherche approfondie du matériel son, graphique, Wi-Fi", clic=lambda: S.detacher("xiii-bilan --pilotes")))

        # ---- sons système (thème XIII)
        from . import sons
        c.append(groupe_titre("Sons système"))
        c.append(reglage("bell-ring", "Sons d'OS XIII", "Session, notifications, clés USB, captures, erreurs ; muets en Ne pas déranger",
                         droite=interrupteur(self.cfg.get("sons_systeme", True), lambda on: self.regler(sons_systeme=on))))
        c.append(reglage("volume-1", "Volume des sons système", "", droite=dim(curseur(int(self.cfg.get("sons_volume", 70)), lambda v: self.regler(_histo=False, sons_volume=int(v)), 5, 100, 5), 260)))
        fl = Gtk.FlowBox(max_children_per_line=4, selection_mode=Gtk.SelectionMode.NONE, column_spacing=6, row_spacing=6)
        for k, n in (("desktop-login", "Ouverture"), ("message-new-instant", "Notification"), ("device-added", "Clé branchée"), ("device-removed", "Clé retirée"),
                     ("screen-capture", "Capture"), ("complete", "Terminé"), ("dialog-warning", "Attention"), ("dialog-error", "Erreur"), ("battery-low", "Batterie faible"), ("desktop-logout", "Fermeture")):
            fl.append(bouton(n, "play", "fantome", taille=13, rappel=lambda k=k: sons.jouer(k, self.cfg, force=True)))
        c.append(fl)
    def p_notifications(self, c, cle):
        from . import concentration as CONC
        c.append(groupe_titre("Modes de concentration"))
        c.append(info("Un mode ne laisse passer que les notifications des applis choisies (les urgentes passent toujours). "
                      "Il s'active d'un clic (Centre de contrôle › Concentration), tout seul à des horaires, ou pour une session minutée."))
        act = CONC.actif(self.cfg)
        c.append(reglage("timer", "Mode utilisé par les sessions minutées", "Centre de contrôle › Concentration › Session de 25, 50 ou 90 min",
                         droite=deroulant([(k, n) for k, n, *_ in CONC.MODES], self.cfg.get("concentration_session_mode", "travail"), lambda v: self.regler(concentration_session_mode=v), 160)))
        for k, nom, ic, desc, _ in CONC.MODES:
            r = CONC.reglages(self.cfg, k)
            def ecrire(k=k, **kw):
                m = dict(self.cfg.get("concentration_modes") or {}); d = dict(CONC.reglages(self.cfg, k)); d.update(kw); m[k] = d
                self.regler(concentration_modes=m)
            c.append(reglage(ic, nom + ("  ●" if act and act[0] == k else ""), desc,
                             droite=interrupteur(bool(act and act[0] == k), lambda on, k=k: self.regler(concentration=k if on else None, concentration_fin=0))))
            e = Gtk.Entry(text=", ".join(r.get("apps", [])), placeholder_text="Applis autorisées, séparées par des virgules", hexpand=True)
            e.connect("changed", lambda e, ecrire=ecrire: ecrire(apps=[x.strip() for x in e.get_text().split(",") if x.strip()]))
            c.append(reglage("bell-ring", "Applis autorisées", None, droite=e))
            h = r.get("horaires", {})
            l = boite(False, 6)
            sw = interrupteur(h.get("on"), lambda on, ecrire=ecrire, h=h: ecrire(horaires=dict(h, on=on)))
            de = Gtk.Entry(text=h.get("debut", "09:00"), width_chars=5, max_length=5); fi = Gtk.Entry(text=h.get("fin", "18:00"), width_chars=5, max_length=5)
            def hor(*_, ecrire=ecrire, h=h, de=de, fi=fi, k=k):
                import re
                if re.fullmatch(r"\d\d?:\d\d", de.get_text()) and re.fullmatch(r"\d\d?:\d\d", fi.get_text()):
                    ecrire(horaires=dict(CONC.reglages(self.cfg, k).get("horaires", h), debut=de.get_text(), fin=fi.get_text()))
            de.connect("activate", hor); fi.connect("activate", hor)
            for w in (de, label("→", "attenue"), fi): l.append(w)
            for j, jn in enumerate(["L", "M", "M", "J", "V", "S", "D"]):
                t = Gtk.ToggleButton(label=jn, active=j in h.get("jours", [])); t.add_css_class("fantome")
                def jour(t, j=j, ecrire=ecrire, k=k):
                    hh = dict(CONC.reglages(self.cfg, k).get("horaires", {})); js = set(hh.get("jours", []))
                    (js.add if t.get_active() else js.discard)(j); hh["jours"] = sorted(js); ecrire(horaires=hh)
                t.connect("toggled", jour); l.append(t)
            l.append(sw)
            c.append(reglage("clock", "S'active tout seul", "Heures au format 23:00, puis Entrée", droite=l))
        c.append(groupe_titre("Ne pas déranger automatique"))
        c.append(reglage("monitor-play", "En plein écran et en présentation", "Film, jeu, diaporama : les notifications attendent (les urgentes passent toujours)",
                         droite=interrupteur(self.cfg.get("dnd_auto", True), lambda on: self.regler(dnd_auto=on))))
        c.append(reglage("video", "Pendant une visio ou un enregistrement", "Quand le micro ou la caméra sont utilisés",
                         droite=interrupteur(self.cfg.get("dnd_visio", True), lambda on: self.regler(dnd_visio=on))))
        c.append(reglage("bell-dot", "Pastilles sur les icônes de la barre", "Nombre de notifications en attente de chaque application",
                         droite=interrupteur(self.cfg.get("barre_badges_apps", True), lambda on: self.regler(barre_badges_apps=on))))
        cfg = self.cfg
        c.append(reglage("bell-off", "Ne pas déranger", "Les notifications arrivent en silence dans le volet",
                         droite=interrupteur(cfg["ne_pas_deranger"], lambda on: self.regler(ne_pas_deranger=on))))
        c.append(reglage("bell-dot", "Pastille sur l'icône de notifications", "Nombre de notifications non lues dans la barre des tâches",
                         droite=interrupteur(cfg["barre_badge"], lambda on: self.regler(barre_badge=on))))
        c.append(groupe_titre("Applications bloquées"))
        vues = []
        try: vues = json.load(open(os.path.join(GLib.get_user_cache_dir(), "xiii", "notif-apps.json")))
        except Exception: pass
        for a in sorted(set(vues + cfg["notif_bloquees"])):
            c.append(reglage("app-window", a, "Afficher les notifications de cette application",
                             droite=interrupteur(a not in cfg["notif_bloquees"], lambda on, a=a: self.bloquer(a, not on))))
        if not vues and not cfg["notif_bloquees"]:
            c.append(info("Les applications qui envoient des notifications apparaîtront ici."))
        c.append(reglage("bell", "Envoyer une notification de test", "", droite=bouton("Tester", None, "fantome",
                         rappel=lambda: S.detacher(["notify-send", "-a", "Paramètres", "-i", "preferences-system", "Notification de test", "Tout fonctionne. — OS XIII"]))))

    def bloquer(self, a, on):
        L = list(self.cfg["notif_bloquees"])
        if on and a not in L: L.append(a)
        if not on and a in L: L.remove(a)
        self.regler(notif_bloquees=L)

    def p_alimentation(self, c, cle):
        cfg = self.cfg; b = S.batterie()
        if b:
            h = boite(False, 16, "hero"); h.append(ico(icone_batterie(b), 44, "c"))
            v = boite(True, 2, valign=Gtk.Align.CENTER); v.append(label("%d %%" % b["pct"], "hero-grand")); v.append(label(b["etat"].capitalize() + (" · " + b["temps"] if b["temps"] else ""), "attenue"))
            h.append(v); c.append(h)
        import glob as _g
        seuil = _g.glob("/sys/class/power_supply/BAT*/charge_control_end_threshold")
        if seuil or S.DEMO:
            try: cur = int(open(seuil[0]).read()) if seuil else 100
            except Exception: cur = 100
            def proteger(on):
                S.en_fond(lambda: subprocess.run(["pkexec", "/usr/local/sbin/xiii-batterie-limite", "80" if on else "off"]).returncode == 0,
                          lambda ok: self.toast(("Charge limitée à 80 %" if on else "Charge complète rétablie") if ok is True else "Annulé ou non pris en charge par ce PC"))
            c.append(reglage("battery-charging" if os.path.exists(theme.LUCIDE + "/battery-charging.svg") else "battery", "Protéger la batterie",
                             "Sur secteur, la charge s'arrête à 80 % : la batterie s'use beaucoup moins vite (comme macOS et Windows). Gardé après un redémarrage",
                             droite=interrupteur(cur <= 85, proteger)))
        c.append(groupe_titre("Mode d'alimentation"))
        dispo = S.profils_dispo()
        if dispo:
            c.append(reglage("gauge", "Mode d'alimentation", "Équilibre entre autonomie et performances",
                             droite=deroulant([(k, n) for k, n, _ in S.PROFILS if k in dispo], S.profil(), lambda v: S.en_fond(S.regler_profil, None, v))))
        else:
            c.append(info("Les profils d'alimentation ne sont pas disponibles sur cet ordinateur."))
        c.append(reglage("battery-charging" if os.path.exists(theme.LUCIDE + "/battery-charging.svg") else "battery", "Économie automatique sur batterie",
                         "Mode Économie dès que le portable est débranché, retour au mode Équilibré sur secteur",
                         droite=interrupteur(cfg.get("energie_auto", True), lambda v: self.regler(energie_auto=v))))
        c.append(reglage("monitor", "Fréquence d'écran dynamique", "Écran à 60 Hz sur batterie, à sa fréquence maximale sur secteur",
                         droite=interrupteur(cfg.get("frequence_dynamique", True), lambda v: self.regler(frequence_dynamique=v))))
        c.append(groupe_titre("Démarrage"))
        try:
            L = json.load(open(os.path.expanduser("~/.local/share/xiii/demarrages.json")))
            moy = sum(x["bureau_s"] for x in L[-5:]) / len(L[-5:])
            c.append(reglage("timer", "Temps de démarrage", "Bureau affiché %.0f s après l'allumage (moyenne des derniers démarrages, mot de passe compris)" % moy))
        except Exception: pass
        c.append(reglage("rocket", "Préchargement des applis fréquentes", "Vos 5 applis favorites sont préparées au démarrage et s'ouvrent plus vite",
                         droite=interrupteur(cfg.get("precharge", True), lambda v: self.regler(precharge=v))))
        c.append(groupe_titre("Écran et mise en veille"))
        c.append(reglage("lock", "Verrouiller l'écran après inactivité", "", droite=interrupteur(cfg["verrou_actif"], lambda on: self.regler(verrou_actif=on))))
        c.append(reglage("timer", "Délai avant verrouillage", "", droite=deroulant([(str(s), t) for s, t in ((60, "1 minute"), (120, "2 minutes"), (300, "5 minutes"),
                         (600, "10 minutes"), (900, "15 minutes"), (1800, "30 minutes"), (3600, "1 heure"))], str(cfg["veille_ecran"]), lambda v: self.regler(veille_ecran=int(v)))))
        if b:
            capot = "suspend"
            try:
                capot = re.search(r"HandleLidSwitch=(\w+)", open("/etc/systemd/logind.conf.d/xiii.conf").read()).group(1)
            except Exception: pass
            c.append(reglage("laptop" if os.path.exists(theme.LUCIDE + "/laptop.svg") else "monitor", "Quand je ferme le capot", "",
                             droite=deroulant([("suspend", "Mettre en veille"), ("ignore", "Ne rien faire"), ("poweroff", "Éteindre"), ("lock", "Verrouiller")], capot,
                                              lambda v: S.en_fond(S.admin, None, "mkdir -p /etc/systemd/logind.conf.d && printf '[Login]\\nHandleLidSwitch=%s\\nHandleLidSwitchExternalPower=%s\\n' > /etc/systemd/logind.conf.d/xiii.conf && systemctl kill -s HUP systemd-logind" % (v, v)))))

    def p_stockage(self, c, cle):
        for d in S.disques():
            r = boite(True, 6, "reglage")
            h = boite(False, 10); h.append(ico("hard-drive", 22, "c")); h.append(label(d["nom"], "reglage-titre", hexpand=True))
            h.append(label("%s utilisés sur %s" % (S.humain(d["utilise"]), S.humain(d["total"])), "attenue")); r.append(h)
            lb = Gtk.LevelBar(min_value=0, max_value=1, value=d["utilise"] / max(1, d["total"])); r.append(lb)
            r.append(label("%s libres" % S.humain(d["libre"]), "reglage-sous")); c.append(r)
        c.append(groupe_titre("Dossiers personnels"))
        dossiers = [(GLib.get_user_special_dir(x) or "", n, ic) for x, n, ic in ((GLib.UserDirectory.DIRECTORY_DOCUMENTS, "Documents", "file-text"),
                    (GLib.UserDirectory.DIRECTORY_DOWNLOAD, "Téléchargements", "download"), (GLib.UserDirectory.DIRECTORY_PICTURES, "Images", "image"),
                    (GLib.UserDirectory.DIRECTORY_VIDEOS, "Vidéos", "film"), (GLib.UserDirectory.DIRECTORY_MUSIC, "Musique", "headphones"))]
        dossiers.append((os.path.join(GLib.get_user_data_dir(), "Trash"), "Corbeille", "trash-2"))
        for p, n, ic in dossiers:
            if not p: continue
            l = label("…", "attenue")
            c.append(reglage(ic, n, p.replace(os.path.expanduser("~"), "~"), droite=l, clic=lambda p=p: S.detacher(["thunar", p]) if os.path.isdir(p) else None))
            S.en_fond(S.taille_dossier, lambda t, l=l: l.set_text(S.humain(t) if not isinstance(t, Exception) else "—"), p)
        c.append(groupe_titre("Libérer de l'espace"))
        c.append(reglage("trash-2", "Vider la corbeille", "", droite=bouton("Vider", None, "fantome", rappel=lambda: (S.detacher("gio trash --empty"), self.plus_tard("stockage")))))
        c.append(reglage("image", "Miniatures en cache", "Recréées automatiquement au besoin",
                         droite=bouton("Nettoyer", None, "fantome", rappel=lambda: (shutil.rmtree(os.path.join(GLib.get_user_cache_dir(), "thumbnails"), True), self.plus_tard("stockage")))))
        c.append(reglage("package", "Paquets téléchargés et inutiles", "Nettoyage des fichiers d'installation (mot de passe demandé)",
                         droite=bouton("Nettoyer", None, "fantome", rappel=lambda: S.en_fond(S.admin, lambda r: self.toast("Nettoyage terminé"), "apt-get clean && apt-get -y autoremove"))))
        c.append(reglage("hard-drive", "Disques et partitions", "Formater, vérifier, monter (application Disques)", clic=lambda: S.detacher("gnome-disks")))

    def p_multitache(self, c, cle):
        snap = rc_valeur("snapping/range", defaut="10") != "0"
        c.append(reglage("app-window", "Ancrer les fenêtres", "Glisser une fenêtre contre un bord de l'écran pour la redimensionner (Super + flèches)",
                         droite=interrupteur(snap, lambda on: rc_ecrire(lambda r: setattr(rc_noeud(r, "snapping/range"), "text", "10" if on else "0")))))
        coin = rc_valeur("snapping/cornerRange", defaut="60") != "0"
        c.append(reglage("layout-grid", "Quarts d'écran dans les coins", "Glisser une fenêtre dans un coin de l'écran la cale sur un quart",
                         droite=interrupteur(coin, lambda on: rc_ecrire(lambda r: setattr(rc_noeud(r, "snapping/cornerRange"), "text", "60" if on else "0")))))
        c.append(info("Astuce : en déplaçant une fenêtre, maintenez la touche Super pour la déposer dans une zone (moitiés, tiers, centre…). Super + Alt + F1 à F12 font de même au clavier."))
        n = rc_valeur("desktops/number", defaut=None)
        if n is None:
            t = rc_lire().getroot().find("desktops"); n = t.get("number") if t is not None else "1"
        def bureaux(v):
            def m(r):
                d = rc_noeud(r, "desktops"); d.set("number", v)
            rc_ecrire(m)
        c.append(reglage("layout-dashboard", "Bureaux virtuels", "Nombre de bureaux (Super + Ctrl + ←/→ pour changer)",
                         droite=deroulant([(str(i), str(i)) for i in range(1, 7)], str(n or "1"), bureaux)))
        c.append(reglage("layout-panel-left", "Dispositions des fenêtres", "Moitiés, tiers, quarts… (Super + Z ou clic droit sur la vue des tâches)",
                         droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher(["xiii-ctl", "dispositions"]))))
        from . import labwc_xiii as LX
        if LX.present():
            c.append(groupe_titre("Gestionnaire de fenêtres XIII"))
            oui = lambda cle, d="yes": (LX.lire(cle, d) or d) == "yes"
            c.append(reglage("presentation", "Scène", "Fenêtre active au centre, les autres en vignettes à gauche (Ctrl + Super + S)",
                             droite=interrupteur(LX.scene_active(), lambda on: S.detacher(["xiii-ctl", "scene-on" if on else "scene-off"]))))
            c.append(reglage("group", "Groupes d'ancrage", "Les fenêtres ancrées côte à côte reviennent et se rouvrent ensemble",
                             droite=interrupteur(oui("snapGroups"), lambda on: LX.regler(snapGroups=on))))
            c.append(reglage("move", "Secouer pour réduire les autres", "Secouer une fenêtre réduit les autres ; la secouer encore les ramène",
                             droite=interrupteur(oui("shake"), lambda on: LX.regler(shake=on))))
            c.append(reglage("maximize-2", "Dispositions au survol d'Agrandir", "Laisser la souris sur le bouton Agrandir propose moitiés, tiers et quarts (comme Windows 11)",
                             droite=interrupteur(bool(LX.lire("maximizeHoverCommand", "")), lambda on: LX.regler(maximizeHoverCommand="xiii-ctl dispositions" if on else ""))))
            c.append(reglage("monitor-smartphone" if os.path.exists("/usr/share/xiii/lucide/monitor-smartphone.svg") else "monitor", "Des bureaux propres à chaque écran",
                             "Comme macOS : changer de bureau n'agit que sur l'écran où se trouve la souris ; chaque écran garde ses fenêtres sur ses propres bureaux",
                             droite=interrupteur(oui("desktopsPerOutput", "no"), lambda on: LX.regler(desktopsPerOutput=on))))
            c.append(reglage("monitor", "Bureaux sur l'écran principal seulement", "Changer de bureau n'agit que sur l'écran où se trouve la souris",
                             droite=interrupteur(oui("desktopsPrimaryOnly", "no"), lambda on: LX.regler(desktopsPrimaryOnly=on))))
            c.append(reglage("pin", "Cadre des fenêtres au premier plan", "Un cadre de la couleur d'accent entoure les fenêtres épinglées au premier plan (Ctrl + Super + T)",
                             droite=interrupteur(oui("ontopFrame"), lambda on: LX.regler(ontopFrame=on))))
        c.append(reglage("layout-dashboard", "Vue des tâches", "Toutes les fenêtres en un coup d'œil (Super + Tab)", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher(["xiii-ctl", "vue"]))))
        c.append(reglage("history", "Rouvrir mes applications au démarrage", "Reprend les applications ouvertes lors de la dernière session",
                         droite=interrupteur(self.cfg.get("reprise_session", False), lambda on: self.regler(reprise_session=on))))
        c.append(reglage("layout-template", "Aperçu Alt + Tab", "Afficher la liste des fenêtres en changeant avec Alt + Tab",
                         droite=interrupteur(rc_lire().getroot().find("windowSwitcher") is None or rc_lire().getroot().find("windowSwitcher").get("show", "yes") == "yes",
                                             lambda on: rc_ecrire(lambda r: rc_noeud(r, "windowSwitcher").set("show", "yes" if on else "no")))))

    def p_profils(self, c, cle):
        from . import profils
        cur = profils.courant(self.cfg)[0]
        c.append(info("Un profil règle en un clic le silence des notifications, les performances et la mise en veille. Aussi dans le centre de contrôle et en haut de l'écran."))
        for k, nom, ic, desc, r in profils.PROFILS:
            det = ", ".join(x for x in (("silence" if r.get("dnd") else ""), {"performance": "performances max", "power-saver": "économie", "balanced": ""}.get(r.get("perf"), ""),
                                         ("jamais de veille" if r.get("eveil") else ""), ("lumière nocturne" if r.get("nuit") else "")) if x)
            b = bouton("Actif" if k == cur else "Activer", None, "pilule" if k == cur else "fantome",
                       rappel=lambda k=k: (self.regler(profil=k, mode_tournage=(k == "tournage")), self.aller("profils", False)))
            c.append(reglage(ic, nom, desc, droite=b))
        c.append(reglage("gamepad-2", "Profil Jeu : lancer Steam en mode console", "Big Picture plein écran, à la manette", droite=interrupteur(self.cfg.get("jeu_console", False), lambda on: self.regler(jeu_console=on))))

    def p_historique(self, c, cle):
        h = config.historique()
        if not h: c.append(info("Aucun changement enregistré pour l'instant.")); return
        c.append(info("Chaque changement de réglage peut être annulé ici, même plusieurs jours après."))
        noms = {"theme": "Thème", "accent": "Couleur d'accent", "fond": "Fond d'écran", "barre_alignement": "Alignement de la barre", "transparence": "Transparence",
                "animations": "Animations", "profil": "Profil", "ne_pas_deranger": "Ne pas déranger", "lumiere_nocturne": "Lumière nocturne", "taille_texte": "Taille du texte",
                "police": "Police", "widgets": "Widgets", "coins": "Coins actifs", "timecode": "Timecode", "projet_actif": "Projet actif"}
        def fmt(v):
            if isinstance(v, bool): return "activé" if v else "désactivé"
            if isinstance(v, str) and v.startswith("/"): return os.path.basename(v)
            if isinstance(v, (list, dict)): return "…"
            return str(v)
        for i, e in enumerate(h[:40]):
            t = ", ".join("%s : %s → %s" % (noms.get(k, k.replace("_", " ")), fmt(v), fmt(e["apres"].get(k))) for k, v in e["avant"].items())
            quand = datetime.datetime.fromtimestamp(e["t"]).strftime("%d/%m %H:%M")
            c.append(reglage("undo-2", t, quand, droite=bouton("Annuler", None, "fantome", rappel=lambda e=e: (self.regler(**e["avant"]), self.toast("Réglage rétabli"), self.aller("historique", False)))))

    def p_apropos(self, c, cle):
        c.append(reglage("footprints", "Premiers pas", "Apparence, fichiers de l'ancien ordinateur, comptes en ligne, logiciels", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher("xiii-premiers-pas"))))
        c.append(reglage("folder-input", "Récupérer mes fichiers", "Depuis un ancien Windows ou Mac", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher("xiii-recuperer"))))
        i = S.infos_systeme()
        h = boite(False, 18, "hero")
        h.append(vignette("/usr/share/xiii/logos/xiii-orange.png", 90, 74, couvrir=False))
        v = boite(True, 4, hexpand=True, valign=Gtk.Align.CENTER); v.append(label(i["hote"], "hero-grand")); v.append(label(i["nom"], "attenue")); h.append(v)
        h.append(bouton("Renommer ce PC", None, "fantome", rappel=self.renommer)); c.append(h)
        c.append(groupe_titre("Caractéristiques de l'appareil"))
        txt = []
        for k, n in (("cpu", "Processeur"), ("ram", "Mémoire vive"), ("gpu", "Carte graphique"), ("arch", "Architecture")):
            c.append(reglage(None, n, None, droite=label(i[k], "attenue", xalign=1, selectable=True, ellipsize=True, largeur=60))); txt.append("%s : %s" % (n, i[k]))
        tot, util, zu, zc = S.memoire()
        if tot:
            pb = Gtk.ProgressBar(fraction=min(1, util / tot), valign=Gtk.Align.CENTER, hexpand=True); pb.set_size_request(160, -1)
            c.append(reglage(None, "Mémoire utilisée", "%s sur %s" % (S.humain(util), S.humain(tot)), droite=pb))
            c.append(reglage(None, "Mémoire compressée (zram)",
                             ("Active · %s rangés dans %s" % (S.humain(zu), S.humain(zc))) if zu else ("Active · inutilisée pour l'instant" if S.zram_actif() else "Inactive"),
                             droite=None))
        c.append(groupe_titre("Caractéristiques du système"))
        for k, n in (("nom", "Système"), ("base", "Base"), ("noyau", "Noyau Linux"), ("uptime", "Allumé depuis")):
            c.append(reglage(None, n, None, droite=label(i[k], "attenue", xalign=1, selectable=True))); txt.append("%s : %s" % (n, i[k]))
        r = boite(False, 8, margin_top=12)
        r.append(bouton("Copier", "copy", "fantome", taille=14, rappel=lambda: (Gdk.Display.get_default().get_clipboard().set_text("\n".join(txt)), self.toast("Copié"))))
        r.append(bouton("Bilan matériel", "gauge", "fantome", taille=14, rappel=lambda: S.detacher("xiii-bilan")))
        r.append(bouton("Pilotes", "cpu", "fantome", taille=14, rappel=lambda: S.detacher("xiii-bilan --pilotes"))); c.append(r)
        c.append(info("OS XIII — basé sur Debian. Titres en Space Grotesk et texte en IBM Plex (licence OFL), icônes Lucide (licence ISC). "
                      "NDI® is a registered trademark of Vizrt NDI AB. Application développée par Matthieu Lamotte."))
        c.append(reglage("scale", "Licences des logiciels", "Ce que contient OS XIII et sous quelles conditions", droite=bouton("Lire", None, "fantome",
                         rappel=lambda: S.detacher(["xdg-open", "/usr/share/xiii/LICENCES.md"]))))
        c.append(reglage("usb", "Créer une clé OS XIII", "Clé à emporter en tournage, qui garde vos fichiers et réglages", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher("xiii-cle"))))

    def renommer(self):
        def ok(nom):
            nom = re.sub(r"[^a-zA-Z0-9-]", "-", nom).strip("-")[:63]
            if nom: S.en_fond(S.admin, lambda r: self.aller("apropos", False), ["hostnamectl", "set-hostname", nom])
        demander(self.win, "Renommer ce PC", "Nouveau nom (lettres, chiffres, tirets)", os.uname().nodename, ok)

    # ================================================================== APPAREILS
    def p_bluetooth(self, c, cle):
        if not S.bt_present():
            c.append(info("Aucun adaptateur Bluetooth détecté sur cet ordinateur.")); return
        on = S.bt_actif()
        c.append(reglage("bluetooth", "Bluetooth", "Visible sous le nom « %s »" % os.uname().nodename if on else "Désactivé",
                         droite=interrupteur(on, lambda v: S.en_fond(S.bt_activer, lambda _: self.aller("bluetooth", False), v))))
        if not on: return
        c.append(groupe_titre("Appareils"))
        L = S.bt_appareils()
        if not L: c.append(info("Aucun appareil appairé."))
        for d in L:
            dr = boite(False, 6)
            dr.append(bouton("Déconnecter" if d["connecte"] else "Connecter", None, "fantome",
                             rappel=lambda d=d: S.en_fond(S.bt_connecter, lambda _: self.aller("bluetooth", False), d["mac"], not d["connecte"])))
            dr.append(bouton(None, "trash-2", "plat", taille=16, tip="Supprimer l'appareil", rappel=lambda d=d: S.en_fond(S.bt_oublier, lambda _: self.aller("bluetooth", False), d["mac"])))
            sous = ("Connecté" if d["connecte"] else "Appairé") + (" · batterie %d %%" % d["batterie"] if d["batterie"] is not None else "")
            c.append(reglage(None, d["nom"], sous, droite=dr, gicon=Gio.ThemedIcon.new(d["icone"])))
        c.append(groupe_titre("Ajouter un appareil"))
        zone = boite(True, 4)
        sp = Gtk.Spinner()
        def scan():
            vider(zone); zone.append(sp); sp.start()
            S.en_fond(S.bt_rechercher, trouves)
        def trouves(L):
            vider(zone)
            if isinstance(L, Exception) or not L: zone.append(info("Aucun appareil trouvé. Mettez l'appareil en mode appairage puis relancez.")); return
            for d in L:
                b = bouton("Appairer", None, "pilule")
                b.connect("clicked", lambda _b, d=d: (_b.set_sensitive(False), S.en_fond(S.bt_appairer, lambda r: self.aller("bluetooth", False), d["mac"])))
                zone.append(reglage(None, d["nom"], d["mac"], droite=b, gicon=Gio.ThemedIcon.new(d["icone"])))
        c.append(reglage("plus", "Rechercher des appareils à proximité", "Casques, enceintes, souris, claviers, manettes…", droite=bouton("Rechercher", None, "pilule", rappel=scan)))
        c.append(zone)
        c.append(reglage("settings-2", "Gestionnaire Bluetooth avancé", "Code PIN, transfert de fichiers, profils", clic=lambda: S.detacher("blueman-manager")))

    def p_imprimantes(self, c, cle):
        o = S.out("lpstat -p 2>/dev/null"); d = S.out("lpstat -d 2>/dev/null")
        defaut = d.split(":")[-1].strip() if ":" in d else ""
        L = re.findall(r"^printer (\S+)", o, re.M) if not S.DEMO else ["Brother_HL-L2350DW"]
        c.append(reglage("plus", "Ajouter une imprimante ou un scanner", "Détection automatique des imprimantes réseau et USB", droite=bouton("Ajouter", None, "pilule", rappel=lambda: S.detacher("system-config-printer"))))
        c.append(groupe_titre("Imprimantes"))
        if not L: c.append(info("Aucune imprimante installée."))
        for p in L:
            dr = boite(False, 6)
            if p != defaut:
                dr.append(bouton("Définir par défaut", None, "fantome", rappel=lambda p=p: (S.sh(["lpoptions", "-d", p]), self.aller("imprimantes", False))))
            c.append(reglage("printer", p.replace("_", " "), "Par défaut" if p == defaut else "Prête", droite=dr))
        c.append(reglage("settings-2", "Gérer les imprimantes", "Files d'attente, options, page de test", clic=lambda: S.detacher("system-config-printer")))

    def p_souris(self, c, cle):
        def _li(cat, k, d):
            r = rc_lire().getroot().find("libinput")
            if r is None: return d
            for dev in r.findall("device"):
                if dev.get("category") == cat:
                    e = dev.find(k)
                    if e is not None and e.text: return e.text.strip()
            return d
        def ecrire(cat, k, v):
            def m(r):
                dev = rc_noeud(r, "libinput/device", {"category": cat})
                e = dev.find(k)
                if e is None: e = ET.SubElement(dev, k)
                e.text = v
            rc_ecrire(m)
        c.append(groupe_titre("Souris"))
        c.append(reglage("mouse", "Vitesse du pointeur", "", droite=dim(curseur(float(_li("default", "pointerSpeed", "0")) * 50 + 50,
                         lambda v: ecrire("default", "pointerSpeed", "%.2f" % ((v - 50) / 50)), 0, 100, 1, 400), 260)))
        c.append(reglage("move-horizontal", "Bouton principal", "", droite=deroulant([("no", "Gauche"), ("yes", "Droit (gaucher)")], _li("default", "leftHanded", "no"),
                                                                                       lambda v: ecrire("default", "leftHanded", v))))
        c.append(reglage("chevron-down", "Défilement naturel (souris)", "Le contenu suit le mouvement de la molette",
                         droite=interrupteur(_li("default", "naturalScroll", "no") == "yes", lambda on: ecrire("default", "naturalScroll", "yes" if on else "no"))))
        c.append(groupe_titre("Pavé tactile"))
        c.append(reglage("hand", "Toucher pour cliquer", "", droite=interrupteur(_li("touchpad", "tap", "yes") == "yes", lambda on: ecrire("touchpad", "tap", "yes" if on else "no"))))
        c.append(reglage("chevron-down", "Défilement naturel", "", droite=interrupteur(_li("touchpad", "naturalScroll", "yes") == "yes",
                                                                                      lambda on: ecrire("touchpad", "naturalScroll", "yes" if on else "no"))))
        c.append(reglage("keyboard", "Désactiver pendant la frappe", "", droite=interrupteur(_li("touchpad", "disableWhileTyping", "yes") == "yes",
                                                                                            lambda on: ecrire("touchpad", "disableWhileTyping", "yes" if on else "no"))))
        c.append(reglage("mouse-pointer-2", "Vitesse du pavé tactile", "", droite=dim(curseur(float(_li("touchpad", "pointerSpeed", "0")) * 50 + 50,
                         lambda v: ecrire("touchpad", "pointerSpeed", "%.2f" % ((v - 50) / 50)), 0, 100, 1, 400), 260)))
        c.append(reglage("mouse-pointer-2", "Taille du pointeur", "", clic=lambda: self.aller("curseur")))

        # ---- gestes à plusieurs doigts (service xiii-gestes)
        c.append(groupe_titre("Gestes du pavé tactile"))
        c.append(reglage("hand", "Gestes à 3 et 4 doigts", "Balayez avec plusieurs doigts sur le pavé tactile",
                         droite=interrupteur(self.cfg.get("gestes", True), lambda on: self.regler(gestes=on))))
        from .raccourcis import GESTES
        for g, (_, nom) in GESTES.items():
            t = g.replace("balayage", "Balayer").replace("pincement", "Pincer").replace(" 3 ", " à 3 doigts vers ").replace(" 4 ", " à 4 doigts vers ")
            t = t.replace("vers resserrer", "(resserrer)").replace("vers ecarter", "(écarter)")
            c.append(reglage(None, nom, t))
        if not os.path.exists("/run/xiii/gestes"):
            c.append(info("Le service des gestes n'est pas actif sur cet ordinateur (pas de pavé tactile détecté, ou redémarrage nécessaire après la mise à jour)."))
    def p_clavier(self, c, cle):
        self.p_extraits(c)
        env = os.path.join(GLib.get_user_config_dir(), "labwc", "environment")
        try: lay = re.search(r"XKB_DEFAULT_LAYOUT=(\S+)", open(env).read()).group(1)
        except Exception: lay = "fr"
        def disp(v):
            try: lignes = [l for l in open(env).read().splitlines() if not l.startswith("XKB_DEFAULT_LAYOUT=")]
            except OSError: lignes = []
            lignes.append("XKB_DEFAULT_LAYOUT=" + v)
            open(env, "w").write("\n".join(lignes) + "\n")
            S.en_fond(S.admin, None, ["localectl", "set-x11-keymap", v.split(",")[0]])
            self.toast("Disposition enregistrée — effective à la prochaine connexion")
        c.append(reglage("keyboard", "Disposition du clavier", "Appliquée à la prochaine ouverture de session",
                         droite=deroulant([("fr", "Français (AZERTY)"), ("fr(mac)", "Français (Mac)"), ("be", "Belge"), ("ch(fr)", "Suisse romand"), ("ca", "Canadien français"),
                                           ("us", "Anglais (US, QWERTY)"), ("gb", "Anglais (UK)"), ("de", "Allemand"), ("es", "Espagnol"), ("it", "Italien")], lay, disp, 260)))
        rate = rc_valeur("keyboard/repeatRate", defaut="25"); delay = rc_valeur("keyboard/repeatDelay", defaut="600")
        c.append(reglage("timer", "Délai avant répétition", "", droite=dim(curseur(int(delay), lambda v: rc_ecrire(lambda r: setattr(rc_noeud(r, "keyboard/repeatDelay"), "text", str(int(v)))), 150, 1000, 10, 500), 260)))
        c.append(reglage("gauge", "Vitesse de répétition", "", droite=dim(curseur(int(rate), lambda v: rc_ecrire(lambda r: setattr(rc_noeud(r, "keyboard/repeatRate"), "text", str(int(v)))), 5, 60, 1, 500), 260)))
        c.append(groupe_titre("Raccourcis clavier"))
        c.append(reglage("command", "Tous les raccourcis clavier", "Changer, ajouter ou supprimer n'importe quel raccourci du système", clic=lambda: self.aller("raccourcis")))

    def p_raccourcis(self, c, cle):
        from . import raccourcis as R
        L = R.lire(); lignes = []
        def enregistrer(msg="Raccourcis enregistrés"):
            R.ecrire(L); self.toast(msg); self.aller("raccourcis", False)
        haut = boite(False, 8)
        rech = Gtk.SearchEntry(placeholder_text="Rechercher un raccourci ou une touche…", hexpand=True); haut.append(rech)
        haut.append(bouton("Ajouter", "plus", "pilule", rappel=lambda: self.raccourci_nouveau(L, enregistrer)))
        haut.append(bouton(None, "more-vertical", "fantome", tip="Plus d'options", rappel=lambda: popover_menu(haut, [
            ("download", "Exporter mes raccourcis…", lambda: self.raccourcis_fichier(L, True)),
            ("upload", "Importer des raccourcis…", lambda: self.raccourcis_fichier(L, False)),
            None,
            ("rotate-ccw", "Revenir aux raccourcis d'origine", lambda: confirmer(self.win, "Revenir aux raccourcis d'origine ?", "Tous vos changements de raccourcis seront perdus.", "Réinitialiser",
                                                                            lambda _: (R.reinitialiser(), self.toast("Raccourcis d'origine rétablis"), self.aller("raccourcis", False))))])))
        c.append(haut)
        c.append(info("Cliquez sur une combinaison pour la changer, puis appuyez sur les nouvelles touches. Les changements s'appliquent tout de suite. "
                      "Les raccourcis internes aux applications (Ctrl+C, Ctrl+S…) se règlent dans chaque application."))
        for cat in R.CATEGORIES:
            idx = [i for i, s in enumerate(L) if s["categorie"] == cat]
            if not idx: continue
            t = groupe_titre(cat); c.append(t); grp = []
            for i in sorted(idx, key=lambda i: L[i]["texte"].lower()):
                s = L[i]
                droite = boite(False, 6)
                bk = bouton(R.humain(s["cle"]), None, "fantome", "mono", tip="Changer la combinaison"); bk.connect("clicked", lambda _b, i=i: self.raccourci_capturer(L, i, enregistrer)); droite.append(bk)
                droite.append(bouton(None, "more-vertical", "fantome", tip="Options", rappel=lambda i=i, w=droite: popover_menu(w, [
                    ("keyboard", "Changer la combinaison", lambda: self.raccourci_capturer(L, i, enregistrer)),
                    ("copy-plus", "Ajouter une autre combinaison", lambda: self.raccourci_capturer(L, i, enregistrer, doubler=True)),
                    ("pencil", "Changer l'action", lambda: self.raccourci_nouveau(L, enregistrer, remplacer=i)),
                    None,
                    ("trash-2", "Supprimer ce raccourci", lambda: (L.pop(i), enregistrer("Raccourci supprimé")))])))
                r = reglage(None, s["texte"], None, droite=droite); c.append(r)
                lignes.append((r, (s["texte"] + " " + R.humain(s["cle"]) + " " + s["cle"]).lower(), t)); grp.append(r)
        def filtrer(*_):
            q = rech.get_text().lower().strip(); vis_titres = {}
            for r, txt, t in lignes:
                v = not q or all(m in txt for m in q.split()); r.set_visible(v); vis_titres[t] = vis_titres.get(t, False) or v
            for t, v in vis_titres.items(): t.set_visible(v)
        rech.connect("search-changed", filtrer)

    def raccourci_capturer(self, L, i, enregistrer, doubler=False, nouveau=None):
        """Fenêtre qui attend la nouvelle combinaison. i = index dans L (None si nouveau raccourci → nouveau = dict)."""
        from . import raccourcis as R
        cible = nouveau if nouveau is not None else L[i]
        d = Gtk.Window(transient_for=self.win, modal=True, title="Nouveau raccourci", default_width=460); d.add_css_class("parametres")
        v = boite(True, 12, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label(cible.get("texte") or R.decrire(cible["actions"])[0], "page-titre", wrap=True))
        v.append(label("Appuyez sur la nouvelle combinaison de touches. Échap pour annuler, Retour arrière pour retirer la touche.", "attenue", wrap=True))
        aff = label("…", "hero-grand", xalign=0.5); v.append(aff)
        msg = label("", "attenue", wrap=True, xalign=0.5); v.append(msg)
        res = {"cle": None, "onrelease": False, "super_seul": False}
        # saisie manuelle (si une touche est déjà prise par le système et n'arrive pas ici)
        man = boite(False, 6, halign=Gtk.Align.CENTER)
        cases = {}
        for m, n in (("W", "Super"), ("C", "Ctrl"), ("A", "Alt"), ("S", "Maj")):
            cb = Gtk.CheckButton(label=n); cases[m] = cb; man.append(cb)
        ent = Gtk.Entry(placeholder_text="touche (ex : e, F5, Print)", width_chars=14); man.append(ent)
        def manuel(*_):
            t = ent.get_text().strip()
            if not t: return
            choisir("-".join([m for m in R.ORDRE_MODS if cases[m].get_active()] + [t]), False)
        ent.connect("activate", manuel)
        exp = Gtk.Expander(label="Saisir à la main"); bx = boite(True, 6); bx.append(man); bx.append(bouton("Utiliser", None, "fantome", rappel=manuel)); exp.set_child(bx); v.append(exp)
        r = boite(False, 8, halign=Gtk.Align.END)
        b_ok = bouton("Enregistrer", None, "pilule"); b_ok.set_sensitive(False)
        r.append(bouton("Annuler", None, "fantome", rappel=d.close)); r.append(b_ok); v.append(r)
        conf = [None]
        def choisir(cle, onrel):
            res["cle"], res["onrelease"] = cle, onrel
            aff.set_text(R.humain(cle))
            conf[0] = R.conflit(L, cle, sauf=None if doubler or i is None else i)
            if conf[0] is not None:
                msg.set_text("Déjà utilisé par « %s ». Enregistrer le retirera de cette action." % L[conf[0]]["texte"])
            else: msg.set_text("")
            b_ok.set_sensitive(True)
        def valider(*_):
            if not res["cle"]: return
            j = conf[0]
            if j is not None: L[j] = dict(L[j], cle="")
            if nouveau is not None: L.append(dict(nouveau, cle=res["cle"], onrelease=res["onrelease"]))
            elif doubler: L.append(dict(L[i], cle=res["cle"], onrelease=res["onrelease"]))
            else: L[i] = dict(L[i], cle=res["cle"], onrelease=res["onrelease"])
            L[:] = [s for s in L if s.get("cle")]
            d.close(); enregistrer()
        b_ok.connect("clicked", valider)
        k = Gtk.EventControllerKey(); k.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        def appui(_c, kv, _code, etat):
            if ent.has_focus(): return False
            nom = Gdk.keyval_name(kv) or ""
            if kv == Gdk.KEY_Escape and not (etat & Gtk.accelerator_get_default_mod_mask()): d.close(); return True
            if kv == Gdk.KEY_BackSpace and not (etat & Gtk.accelerator_get_default_mod_mask()):
                if nouveau is None and not doubler:
                    L.pop(i); d.close(); enregistrer("Raccourci retiré")
                return True
            if nom in ("Super_L", "Super_R"): res["super_seul"] = nom; return True
            res["super_seul"] = False
            c2 = R.depuis_gdk(kv, etat)
            if c2: choisir(c2, False)
            return True
        def relache(_c, kv, _code, etat):
            nom = Gdk.keyval_name(kv) or ""
            if res["super_seul"] == nom: choisir(nom, True); res["super_seul"] = False
        k.connect("key-pressed", appui); k.connect("key-released", relache); d.add_controller(k)
        d.set_child(v); d.present()
        # demande au compositeur de laisser passer ses propres raccourcis pendant la saisie
        def inhiber():
            try: d.get_surface().inhibit_system_shortcuts(None)
            except Exception: pass
            return False
        GLib.timeout_add(150, inhiber)
        def liberer(*_):
            try: d.get_surface().restore_system_shortcuts()
            except Exception: pass
            return False
        d.connect("close-request", liberer)

    def raccourci_nouveau(self, L, enregistrer, remplacer=None):
        """Choisir l'action d'un raccourci : application, action du système ou commande libre."""
        from . import raccourcis as R
        d = Gtk.Window(transient_for=self.win, modal=True, title="Action du raccourci", default_width=480); d.add_css_class("parametres")
        v = boite(True, 12, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label("Que doit faire ce raccourci ?", "page-titre"))
        pile = Gtk.Stack(); choix = Gtk.StackSwitcher(stack=pile, halign=Gtk.Align.CENTER); v.append(choix); v.append(pile)
        aps = apps.toutes()
        dd_app = Gtk.DropDown(model=Gtk.StringList.new([a.get_display_name() for a in aps])); dd_app.set_enable_search(True)
        dd_app.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, "string"))
        p1 = boite(True, 8); p1.append(label("Ouvrir une application", "attenue")); p1.append(dd_app); pile.add_titled(p1, "app", "Application")
        dd_act = Gtk.DropDown(model=Gtk.StringList.new(["%s — %s" % (x[3], x[2]) for x in R.ACTIONS])); dd_act.set_enable_search(True)
        dd_act.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, "string"))
        p2 = boite(True, 8); p2.append(label("Fenêtres, bureaux, système, son…", "attenue")); p2.append(dd_act); pile.add_titled(p2, "act", "Action du système")
        e_cmd = Gtk.Entry(placeholder_text="ex : firefox --private-window"); e_nom = Gtk.Entry(placeholder_text="Nom affiché (facultatif)")
        p3 = boite(True, 8); p3.append(label("N'importe quelle commande", "attenue")); p3.append(e_cmd); p3.append(e_nom); pile.add_titled(p3, "cmd", "Commande")
        def suite(*_):
            page = pile.get_visible_child_name()
            if page == "app":
                if not aps: return
                a = aps[dd_app.get_selected()]; acts = [("Execute", {"command": "gio launch " + (a.get_filename() or "")})]; txt = "Ouvrir " + a.get_display_name()
            elif page == "act":
                x = R.ACTIONS[dd_act.get_selected()]; acts = [(x[0], dict(x[1]))]; txt = x[2]
            else:
                cmd = e_cmd.get_text().strip()
                if not cmd: return
                acts = [("Execute", {"command": cmd})]; txt = e_nom.get_text().strip() or "Commande : " + cmd
            d.close()
            if remplacer is not None:
                L[remplacer] = dict(L[remplacer], actions=acts, texte=txt); enregistrer("Action changée")
            else:
                self.raccourci_capturer(L, None, enregistrer, nouveau={"actions": acts, "texte": txt, "categorie": "Personnalisés"})
        r = boite(False, 8, halign=Gtk.Align.END)
        r.append(bouton("Annuler", None, "fantome", rappel=d.close)); r.append(bouton("Valider" if remplacer is not None else "Choisir la touche…", None, "pilule", rappel=suite)); v.append(r)
        d.set_child(v); d.present()

    def raccourcis_fichier(self, L, export):
        from . import raccourcis as R
        fd = Gtk.FileDialog(title="Exporter les raccourcis" if export else "Importer des raccourcis")
        f = Gtk.FileFilter(); f.set_name("Raccourcis OS XIII (.json)"); f.add_pattern("*.json"); st = Gio.ListStore.new(Gtk.FileFilter); st.append(f); fd.set_filters(st)
        def fini(dlg, res):
            try: g = dlg.save_finish(res) if export else dlg.open_finish(res)
            except GLib.Error: return
            try:
                if export: R.exporter(g.get_path(), L); self.toast("Raccourcis exportés")
                else: n = R.importer(g.get_path()); self.toast("%d raccourcis importés" % n); self.aller("raccourcis", False)
            except Exception as e: self.toast("Échec : %s" % e)
        if export: fd.set_initial_name("raccourcis-xiii.json"); fd.save(self.win, None, fini)
        else: fd.open(self.win, None, fini)

    def p_webcam(self, c, cle):
        cams = sorted(glob.glob("/dev/video*")) if not S.DEMO else ["/dev/video0"]
        if not cams: c.append(info("Aucune caméra détectée.")); return
        for v in cams:
            nom = S.out("cat /sys/class/video4linux/%s/name 2>/dev/null" % os.path.basename(v)) or v
            c.append(reglage("webcam", nom, v, droite=bouton("Tester", None, "fantome", rappel=lambda v=v: S.detacher(["mpv", "--title=Test caméra XIII", "--profile=low-latency", "--untimed", "av://v4l2:" + v]))))

    def p_autoplay(self, c, cle):
        c.append(reglage("usb", "Monter automatiquement les clés et disques", "Ils apparaissent dans les fichiers dès leur branchement, avec une notification",
                         droite=interrupteur(self.cfg["montage_auto"], lambda on: self.regler(montage_auto=on))))
        c.append(reglage("hard-drive", "Gérer les disques", "Formater, vérifier, créer des partitions", clic=lambda: S.detacher("gnome-disks")))

    # ================================================================== RÉSEAU
    def p_reseau(self, c, cle):
        e = S.etat_reseau()
        h = boite(False, 16, "hero")
        h.append(ico("ethernet-port" if e["type"] == "ethernet" else icone_wifi(e["signal"]) if e["type"] else "wifi-off", 40, "c"))
        v = boite(True, 2, valign=Gtk.Align.CENTER, hexpand=True)
        v.append(label(e["nom"] or "Non connecté", "hero-grand")); v.append(label(("Connecté · " + e["ip"]) if e["type"] else "Aucune connexion Internet", "attenue"))
        h.append(v); c.append(h)
        for p in PAGES:
            if p[3] == "reseau": c.append(reglage(p[2], p[1], p[4], clic=lambda k=p[0]: self.aller(k)))
        c.append(reglage("plane", "Mode avion", "Coupe le Wi-Fi et le Bluetooth", droite=interrupteur(e["avion"], lambda on: S.en_fond(S.mode_avion, lambda _: self.aller("reseau", False), on))))
        c.append(reglage("settings-2", "Paramètres réseau avancés", "IP fixe, DNS, proxy, 802.1X…", clic=lambda: S.detacher("nm-connection-editor")))

    def p_wifi(self, c, cle):
        on = S.wifi_actif()
        c.append(reglage("wifi", "Wi-Fi", "", droite=interrupteur(on, lambda v: S.en_fond(S.wifi_activer, lambda _: self.aller("wifi", False), v))))
        if not on: return
        e = S.etat_reseau()
        if e["type"] == "wifi":
            c.append(groupe_titre("Réseau actuel"))
            dr = boite(False, 6)
            dr.append(bouton("QR code / mot de passe", "qr-code", "fantome", taille=14, rappel=lambda: self.qr_wifi(e["nom"])))
            dr.append(bouton("Déconnecter", None, "plat", rappel=lambda: S.en_fond(S.wifi_deconnecter, lambda _: self.aller("wifi", False))))
            c.append(reglage(icone_wifi(e["signal"]), e["nom"], "Connecté · %s · signal %d %%" % (e["ip"], e["signal"]), droite=dr))
        cartes = S.cartes_wifi()
        carte = getattr(self, "_carte_wifi", None)
        if carte not in [k["dev"] for k in cartes]: carte = None
        if len(cartes) > 1:
            # XIII Duo : chaque carte Wi-Fi peut être sur son propre réseau
            c.append(groupe_titre("Cartes Wi-Fi"))
            c.append(info("Plusieurs cartes Wi-Fi : choisissez la carte, puis le réseau. Chaque carte garde son réseau (par exemple la carte interne sur la box, la clé USB sur le partage 4G) et XIII Duo les utilise ensemble."))
            for k in cartes:
                c.append(reglage("usb" if k["usb"] and os.path.exists(theme.LUCIDE + "/usb.svg") else "wifi", "%s · %s" % (k["nom"], k["dev"]),
                                 ("Connectée à « %s »" % k["connexion"]) if k["connexion"] else k["etat"].capitalize(),
                                 droite=bouton("Choisir son réseau" if carte != k["dev"] else "Carte choisie", None, "fantome" if carte != k["dev"] else "pilule",
                                               rappel=lambda d=k["dev"]: (setattr(self, "_carte_wifi", d), self.aller("wifi", False)))))
            if not carte: carte = cartes[0]["dev"]; self._carte_wifi = carte
        c.append(groupe_titre("Réseaux disponibles" + ((" pour " + next(k["nom"] for k in cartes if k["dev"] == carte) + " (" + carte + ")") if len(cartes) > 1 else "")))
        zone = boite(True, 3); c.append(zone); zone.append(Gtk.Spinner(spinning=True, halign=Gtk.Align.START))
        def rendu(L):
            vider(zone)
            if isinstance(L, Exception) or not L: zone.append(info("Aucun réseau trouvé.")); return
            for n in L:
                if n["actif"]: continue
                b = bouton("Se connecter", None, "fantome")
                b.connect("clicked", lambda _b, n=n: self.connecter(n, carte if len(cartes) > 1 else None))
                c2 = reglage(icone_wifi(n["signal"]), n["ssid"], ("Enregistré · " if n["connu"] else "") + (n["secu"] or "Ouvert") + " · %d %%" % n["signal"], droite=b)
                zone.append(c2)
        S.en_fond(S.reseaux_wifi, rendu, True, carte if len(cartes) > 1 else None)
        c.append(groupe_titre("Réseaux connus"))
        connus = [l.split(":")[0] for l in S.out(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show"]).splitlines() if l.endswith("802-11-wireless")] if not S.DEMO else ["Studio-XIII", "Plateau-B"]
        for n in connus:
            c.append(reglage("wifi", n, "Enregistré", droite=bouton("Oublier", None, "plat", rappel=lambda n=n: S.en_fond(S.wifi_oublier, lambda _: self.aller("wifi", False), n))))
        c.append(reglage("plus", "Ajouter un réseau masqué ou avancé", "", clic=lambda: S.detacher("nm-connection-editor")))

    def connecter(self, n, carte=None):
        fin = lambda r: (self.toast(("Connecté" + (" avec " + carte if carte else "")) if not isinstance(r, Exception) and r[0] else "Échec de la connexion"), self.aller("wifi", False))
        if n["secu"] and not n["connu"]:
            demander(self.win, "Se connecter à « %s »" % n["ssid"], "Mot de passe du réseau", "",
                     lambda mdp: S.en_fond(S.wifi_connecter, fin, n["ssid"], mdp, carte), secret=True)
        else:
            S.en_fond(S.wifi_connecter, fin, n["ssid"], None, carte)

    def qr_wifi(self, ssid):
        mdp = "motdepasse-demo" if S.DEMO else S.out(["nmcli", "-s", "-g", "802-11-wireless-security.psk", "connection", "show", ssid])
        chemin = os.path.join(GLib.get_user_cache_dir(), "xiii", "wifi-qr.png"); os.makedirs(os.path.dirname(chemin), exist_ok=True)
        esc = lambda s: re.sub(r'([\\;,:"])', r"\\\1", s)
        S.sh(["qrencode", "-o", chemin, "-s", "10", "-m", "2", "WIFI:T:%s;S:%s;P:%s;;" % ("WPA" if mdp else "nopass", esc(ssid), esc(mdp))])
        d = Gtk.Window(transient_for=self.win, modal=True, title="Partager « %s »" % ssid, default_width=420); d.add_css_class("parametres")
        v = boite(True, 12, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label("Partager le Wi-Fi", "page-titre"))
        v.append(label("Scannez ce code avec un téléphone pour rejoindre « %s »." % ssid, "attenue", wrap=True))
        if os.path.exists(chemin):
            v.append(vignette(chemin, 300, 300, couvrir=False))
        else:
            v.append(info("Générateur de QR code indisponible."))
        r = boite(False, 8); r.append(label("Mot de passe :", "attenue")); r.append(label(mdp or "(réseau ouvert)", "mono", "accent", selectable=True)); v.append(r)
        v.append(bouton("Fermer", None, "pilule", rappel=d.close)); d.set_child(v); d.present()

    def p_ethernet(self, c, cle):
        L = [i for i in S.details_interfaces() if i["type"] == "ethernet"]
        if not L: c.append(info("Aucun port Ethernet sur cet ordinateur.")); return
        for i in L:
            c.append(groupe_titre(i["dev"]))
            c.append(reglage("ethernet-port", "État", None, droite=label(i["etat"] + (" · " + i["conn"] if i["conn"] else ""), "attenue")))
            for k, n in (("ip", "Adresse IPv4"), ("passerelle", "Passerelle"), ("dns", "Serveur DNS"), ("mac", "Adresse physique (MAC)")):
                c.append(reglage(None, n, None, droite=label(i[k] or "—", "mono", selectable=True)))
        for i in L:
            c.append(reglage("settings-2", "Régler %s (IP fixe, rôle Internet…)" % i["dev"], "", clic=lambda d=i["dev"]: (setattr(self, "iface_sel", d), self.aller("iface"))))

    def p_extraits(self, c):
        from .outils import EXTRAITS_DEFAUT
        c.append(groupe_titre("Remplacement de texte (Super + Maj + E)"))
        c.append(info("Tapez une abréviation dans la liste qui s'ouvre puis Entrée : le texte est saisi dans l'appli. Champs : {date}, {heure}, {jour}, {presse} (texte copié)."))
        L = [dict(x) for x in (self.cfg.get("extraits") or EXTRAITS_DEFAUT)]
        zone = boite(True, 6); c.append(zone)
        def enregistrer(): self.regler(extraits=[x for x in L if x["a"].strip() and x["t"].strip()])
        def remplir():
            vider(zone)
            for x in L:
                r = boite(False, 6)
                a = Gtk.Entry(text=x["a"], width_chars=10, placeholder_text="abréviation"); t = Gtk.Entry(text=x["t"], hexpand=True, placeholder_text="texte")
                a.connect("changed", lambda e, x=x: x.__setitem__("a", e.get_text())); t.connect("changed", lambda e, x=x: x.__setitem__("t", e.get_text()))
                for e in (a, t): e.connect("activate", lambda *_: (enregistrer(), self.toast("Enregistré")))
                r.append(a); r.append(t); r.append(bouton(None, "trash-2", "plat", tip="Supprimer", rappel=lambda x=x: (L.remove(x), enregistrer(), remplir())))
                zone.append(r)
            b = boite(False, 6); b.append(bouton("Ajouter", "plus", "fantome", rappel=lambda: (L.append({"a": "", "t": ""}), remplir())))
            b.append(bouton("Enregistrer", "check", "pilule", rappel=lambda: (enregistrer(), self.toast("Remplacements enregistrés")))); zone.append(b)
        remplir()
        def auto(on):
            self.regler(extraits_auto=on)
            S.en_fond(lambda: subprocess.run(["pkexec", "/usr/local/sbin/xiii-clavier-reglage", "auto", "on" if on else "off"]).returncode,
                      lambda r: self.toast(("Remplacement pendant la frappe activé" if on else "Remplacement pendant la frappe désactivé") if r == 0 else "Non modifié"))
        c.append(reglage("type", "Remplacer pendant la frappe", "Tapez l'abréviation puis Espace, n'importe où : elle est remplacée par le texte. "
                         "Choisissez des abréviations qui ne sont pas des mots (adr1, sig, …). Lettres et chiffres seulement.",
                         droite=interrupteur(self.cfg.get("extraits_auto", False), auto)))

    def p_ecranconnexion(self, c, cle):
        cfg = self.cfg
        MOD = [("epure", "Épuré (Studio)", "Date puis heure fine en grand, fond flouté, compte en bas avec un champ discret"),
               ("xiii", "XIII", "Grande horloge en haut, compte au centre"), ("onze", "Façon Windows 11", "Horloge large et grasse, compte en bas"),
               ("macos", "Façon macOS", "Date puis heure fine en haut, compte dans une carte en bas"), ("studio", "Studio", "Horloge façon timecode à gauche, widgets en colonne, compte à droite"),
               ("minimal", "Minimal", "Rien que le compte, sur le fond flouté"),
               ("partage", "Partagé", "La photo à gauche, la connexion sur un panneau uni à droite"),
               ("multi", "Plusieurs comptes", "Les comptes en ligne en bas, pour un ordinateur partagé"),
               ("regie", "Régie", "Heure à la seconde, météo et rendez-vous à gauche, connexion à droite")]
        c.append(info("L'écran qui s'affiche au démarrage. Chaque compte a le sien : celui-ci apparaît quand votre compte est choisi."))
        def apercu():
            import json, tempfile
            f = os.path.join(tempfile.gettempdir(), "xiii-ecran-apercu.json")
            json.dump({"modele": self.cfg.get("connexion_modele", "xiii"), "widgets": self.cfg.get("connexion_widgets", ["meteo", "batterie"]), "message": self.cfg.get("connexion_message", ""),
                       "secondes": self.cfg.get("connexion_secondes", False), "fond": self.cfg.get("connexion_fond", "compte"),
                       "meteo": {"t": 14, "icone": "cloud-sun", "ciel": "Éclaircies", "ville": self.cfg.get("meteo_ville", "Paris")},
                       "agenda": [{"titre": "Tournage du clip", "debut": "2999-01-01T09:00", "quand": "demain à 9:00"}]}, open(f, "w"), ensure_ascii=False)
            subprocess.Popen(["env", "XIII_DEMO=1", "XIII_ACCUEIL_ECRAN=" + f, "xiii-accueil"])
        c.append(reglage("monitor", "Aperçu", "Voir l'écran de connexion avec ces réglages (Échap pour quitter)", droite=bouton("Aperçu", None, "pilule", rappel=apercu)))
        c.append(groupe_titre("Modèle"))
        for k, nom, desc in MOD:
            c.append(reglage("layout-template" if os.path.exists(theme.LUCIDE + "/layout-template.svg") else "layout-dashboard", nom, desc,
                             droite=bouton("Choisi" if cfg.get("connexion_modele", "xiii") == k else "Choisir", None,
                                                       "pilule" if cfg.get("connexion_modele", "xiii") == k else "fantome", rappel=lambda k=k: (self.regler(connexion_modele=k), self.aller("ecranconnexion", False)))))
        c.append(groupe_titre("Widgets XIII"))
        W = list(cfg.get("connexion_widgets", ["meteo", "batterie"]))
        def bascule(w, on):
            L = [x for x in self.cfg.get("connexion_widgets", ["meteo", "batterie"]) if x != w] + ([w] if on else []); self.regler(connexion_widgets=L)
        for w, ic, nom, desc in (("meteo", "cloud-sun", "Météo", "Température et ciel de votre ville"), ("batterie", "battery-full", "Batterie", "Charge et branchement"),
                                 ("agenda", "calendar", "Prochain rendez-vous", "Visible par toute personne devant l'écran : à éviter sur un PC partagé"),
                                 ("message", "message-square", "Message", "Le texte ci-dessous (ex. « Studio B — régie »)"), ("machine", "monitor", "Nom et adresse du PC", "Pratique en régie ou en salle machine")):
            c.append(reglage(ic, nom, desc, droite=interrupteur(w in W, lambda on, w=w: bascule(w, on))))
        e = Gtk.Entry(text=cfg.get("connexion_message", ""), placeholder_text="Message affiché sur l'écran de connexion", width_chars=30)
        e.connect("activate", lambda *_: (self.regler(connexion_message=e.get_text().strip()), self.toast("Message enregistré")))
        c.append(reglage("message-square", "Texte du message", "Puis Entrée", droite=e))
        c.append(groupe_titre("Horloge et fond"))
        c.append(reglage("clock", "Afficher les secondes", None, droite=interrupteur(cfg.get("connexion_secondes", False), lambda on: self.regler(connexion_secondes=on))))
        c.append(reglage("image", "Fond", None, droite=deroulant([("compte", "Mon fond d'écran"), ("flou", "Mon fond d'écran, flouté"), ("xiii", "Fond XIII")],
                                                                    cfg.get("connexion_fond", "compte"), lambda v: self.regler(connexion_fond=v), 200)))

    def p_android(self, c, cle):
        from . import android as AN
        h = boite(False, 16, "hero"); h.append(ico("smartphone", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Applis Android", "hero-grand"))
        v.append(label("Double-cliquez sur un .apk : il s'installe et s'ouvre dans sa fenêtre, avec son raccourci dans le menu", "attenue")); h.append(v); c.append(h)
        if not AN.installe() or not AN.initialise():
            c.append(info("La prise en charge Android s'installe au premier .apk (≈ 1 Go, avec ou sans Google Play)."))
            c.append(reglage("download", "Installer maintenant", None, droite=bouton("Installer", None, "pilule", rappel=lambda: S.detacher("xiii-android"))))
            return
        zone = boite(True, 6); c.append(zone); zone.append(Gtk.Spinner(spinning=True, halign=Gtk.Align.START))
        def rendu(e):
            vider(zone)
            on = isinstance(e, dict) and e.get("session")
            zone.append(reglage("power", "Android", "En marche" if on else "Arrêté (il démarre tout seul à l'ouverture d'une appli)",
                                droite=bouton("Arrêter" if on else "Démarrer", None, "fantome", rappel=lambda: S.en_fond(
                                    (lambda: subprocess.run(["waydroid", "session", "stop"], timeout=60)) if on else AN.demarrer_session, lambda _r: self.aller("android", False)))))
            zone.append(reglage("app-window", "Mes applis Android", "Ouvrir, installer un .apk, désinstaller", droite=bouton("Ouvrir", None, "pilule", rappel=lambda: S.detacher("xiii-android"))))
            zone.append(reglage("maximize", "Android en plein écran", "Comme une tablette (Play Store, réglages d'Android)", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher(["waydroid", "show-full-ui"]))))
            zone.append(reglage("trash-2", "Retirer Android", "Supprime Android et toutes ses applis et données",
                                droite=bouton("Retirer", None, "fantome", rappel=lambda: confirmer(self.win, "Retirer Android ?", "Toutes les applis Android et leurs données seront supprimées.", "Retirer",
                                    lambda _: S.en_fond(lambda: subprocess.run(["pkexec", "sh", "-c", "waydroid session stop; systemctl disable --now waydroid-container; "
                                                                                 "apt-get purge -y waydroid; rm -rf /var/lib/waydroid"]), lambda _r: (shutil.rmtree(os.path.expanduser("~/.local/share/waydroid"), True), self.aller("android", False)))))))
        S.en_fond(AN.etat, rendu)

    def p_reinitialiser(self, c, cle):
        from . import reinitialiser as RZ
        h = boite(False, 16, "hero"); h.append(ico("rotate-ccw", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Réinitialiser ce PC", "hero-grand"))
        v.append(label("Vos fichiers, projets et logiciels restent ; les réglages reviennent à ceux d'origine", "attenue")); h.append(v); c.append(h)
        c.append(info("Thème, barre, raccourcis, fonds, panneaux, préférences des applis XIII… tout revient comme au premier démarrage. "
                      "Rien n'est effacé : les réglages actuels sont rangés et peuvent être remis d'un clic ci-dessous."))
        def go(_):
            d = RZ.reinitialiser(); self.toast("Réglages d'origine remis — le bureau redémarre")
            RZ.relancer_bureau(); GLib.timeout_add(1500, lambda: (self.win.close(), False)[1])
        c.append(reglage("rotate-ccw", "Remettre les réglages d'origine", "Le bureau redémarre (les fenêtres ouvertes restent)",
                         droite=bouton("Réinitialiser", None, "pilule", rappel=lambda: confirmer(self.win, "Remettre les réglages d'origine ?",
                                       "Vos fichiers ne bougent pas. Les réglages actuels sont rangés et pourront être remis.", "Réinitialiser", go))))
        L = RZ.sauvegardes()
        if L:
            c.append(groupe_titre("Réglages rangés lors d'une réinitialisation"))
            for d in L[:8]:
                n = os.path.basename(d)
                def remettre(_, d=d): RZ.restaurer(d); self.toast("Réglages remis — le bureau redémarre"); RZ.relancer_bureau(); GLib.timeout_add(1500, lambda: (self.win.close(), False)[1])
                c.append(reglage("history", n.replace(" ", " à ", 1)[:22], d, droite=bouton("Remettre ces réglages", None, "fantome",
                                 rappel=lambda d=d, n=n, remettre=remettre: confirmer(self.win, "Remettre les réglages du %s ?" % n[:10], "Les réglages actuels seront rangés à leur tour.", "Remettre", remettre))))
        c.append(groupe_titre("Tout effacer"))
        c.append(info("Pour repartir d'un ordinateur vide (vente, don), démarrez sur la clé USB d'OS XIII et choisissez « Installer » en effaçant le disque. "
                      "Pensez d'abord à une sauvegarde (Paramètres › Sauvegarde)."))

    def p_automatisations(self, c, cle):
        from . import automatisations as AU
        R = [dict(r) for r in (self.cfg.get("automatisations") or [])]
        c.append(info("Une automatisation fait le travail répétitif à votre place : « quand une capture arrive, la convertir en JPEG et la ranger par mois », "
                      "« chaque soir à 19 h, lancer la sauvegarde »… Elles tournent tant que vous êtes connecté."))
        c.append(reglage("plus", "Nouvelle automatisation", None, droite=bouton("Créer", None, "pilule", rappel=lambda: self.editer_auto(None))))
        if R: c.append(groupe_titre("Mes automatisations"))
        for r in R:
            def bascule(on, r=r):
                L = [dict(x, on=on) if x.get("id") == r.get("id") else x for x in (self.cfg.get("automatisations") or [])]; self.regler(automatisations=L)
            d = boite(False, 6)
            d.append(bouton(None, "play", "plat", tip="Exécuter maintenant (xiii-ctl auto-%s)" % r.get("id"), rappel=lambda r=r: S.detacher(["xiii-ctl", "auto-%s" % r.get("id")])))
            d.append(bouton(None, "pencil", "plat", tip="Modifier", rappel=lambda r=r: self.editer_auto(r)))
            d.append(bouton(None, "trash-2", "plat", tip="Supprimer", rappel=lambda r=r: (self.regler(automatisations=[x for x in (self.cfg.get("automatisations") or []) if x.get("id") != r.get("id")]),
                                                                                         self.aller("automatisations", False))))
            d.append(interrupteur(r.get("on", True), bascule))
            c.append(reglage(next((i for k, _n, i in AU.DECLENCHEURS if k == r.get("quand", {}).get("type")), "bot"), r.get("nom", "Automatisation"), AU.resume(r), droite=d))
        c.append(groupe_titre("Modèles prêts à l'emploi"))
        for m in AU.MODELES:
            c.append(reglage("sparkles", m["nom"], AU.resume(m), droite=bouton("Ajouter", None, "fantome", rappel=lambda m=m: self.editer_auto(dict(m, id=None)))))
        try: j = open(AU.JOURNAL).read().splitlines()[-6:]
        except OSError: j = []
        if j: c.append(groupe_titre("Dernières exécutions")); c.append(info("\n".join(reversed(j))))

    def editer_auto(self, r):
        from . import automatisations as AU, convertir as CV, profils as PR
        neuf = not r or not r.get("id"); r = json.loads(json.dumps(r or {"nom": "", "quand": {"type": "dossier", "chemin": "~/Bureau", "motif": "*"}, "faire": []}))
        d = Gtk.Window(transient_for=self.win, modal=True, title="Automatisation", default_width=620, default_height=640); d.add_css_class("parametres")
        v = boite(True, 10, margin_top=16, margin_bottom=16, margin_start=24, margin_end=24); sc = Gtk.ScrolledWindow(vexpand=True); sc.set_child(v)
        nom = Gtk.Entry(text=r.get("nom", ""), placeholder_text="Nom de l'automatisation"); v.append(label("Nom", "groupe-titre")); v.append(nom)
        v.append(label("Quand…", "groupe-titre"))
        dq = Gtk.DropDown.new_from_strings([n for _k, n, _i in AU.DECLENCHEURS]); ks = [k for k, *_ in AU.DECLENCHEURS]
        dq.set_selected(ks.index(r["quand"].get("type", "dossier")) if r["quand"].get("type") in ks else 0); v.append(dq)
        zq = boite(True, 6); v.append(zq)
        def remplir_q(*_):
            vider(zq); q = r["quand"]; q["type"] = ks[dq.get_selected()]
            if q["type"] == "dossier":
                e = Gtk.Entry(text=q.get("chemin", "~/Bureau"), hexpand=True); e.connect("changed", lambda e: q.__setitem__("chemin", e.get_text()))
                rr = boite(False, 6); rr.append(e)
                def choisir():
                    fd = Gtk.FileDialog(title="Dossier surveillé")
                    def fini(dd, res):
                        try: e.set_text(dd.select_folder_finish(res).get_path())
                        except Exception: pass
                    fd.select_folder(d, None, fini)
                rr.append(bouton("Choisir…", None, "fantome", rappel=choisir)); zq.append(rr)
                m = Gtk.Entry(text=q.get("motif", "*"), placeholder_text="Quels fichiers : *.png;*.jpg  (« * » = tous)"); m.connect("changed", lambda e: q.__setitem__("motif", e.get_text()))
                zq.append(m)
            elif q["type"] == "heure":
                rr = boite(False, 6); h = Gtk.Entry(text=q.get("heure", "19:00"), width_chars=6, max_length=5); h.connect("changed", lambda e: q.__setitem__("heure", e.get_text())); rr.append(h)
                for j, jn in enumerate(["L", "M", "M", "J", "V", "S", "D"]):
                    t = Gtk.ToggleButton(label=jn, active=j in q.get("jours", list(range(7))))
                    def tj(t, j=j):
                        js = set(q.get("jours", list(range(7)))); (js.add if t.get_active() else js.discard)(j); q["jours"] = sorted(js)
                    t.connect("toggled", tj); rr.append(t)
                zq.append(rr)
        dq.connect("notify::selected", remplir_q); remplir_q()
        v.append(label("Alors…", "groupe-titre")); za = boite(True, 6); v.append(za)
        def remplir_a():
            vider(za)
            for i, a in enumerate(r["faire"]):
                rr = boite(False, 6, "reglage"); rr.append(label("%d. %s" % (i + 1, AU.NOMS_A.get(a["type"], a["type"]).rstrip("…")), "gras"))
                t = a["type"]
                def champ(cle, defaut, ph="", a=a):
                    e = Gtk.Entry(text=str(a.get(cle, defaut)), placeholder_text=ph, hexpand=True); a.setdefault(cle, defaut); e.connect("changed", lambda e: a.__setitem__(cle, e.get_text())); return e
                if t == "convertir":
                    F = list(CV.FORMATS); dd = Gtk.DropDown.new_from_strings([CV.FORMATS[k][2] for k in F]); a.setdefault("format", "jpg")
                    dd.set_selected(F.index(a["format"]) if a["format"] in F else 0); dd.connect("notify::selected", lambda x, _p, a=a: a.__setitem__("format", F[x.get_selected()])); rr.append(dd)
                    ck = Gtk.CheckButton(label="Mettre l'original à la corbeille", active=a.get("supprimer", False)); ck.connect("toggled", lambda x, a=a: a.__setitem__("supprimer", x.get_active())); rr.append(ck)
                elif t == "redimensionner": rr.append(champ("largeur", 1920, "largeur en pixels"))
                elif t == "renommer": rr.append(champ("modele", "{date} {nom}", "{date} {heure} {mois} {nom}"))
                elif t in ("deplacer", "copier"): rr.append(champ("vers", "~/Images", "dossier ({mois} possible)"))
                elif t == "notifier": rr.append(champ("texte", "{nom}", "texte ({nom} = le fichier)"))
                elif t == "ouvrir": rr.append(champ("cible", "", "appli (ex. xiii-photos) ou fichier / dossier"))
                elif t == "commande": rr.append(champ("cmd", "", "commande ($1 = le fichier)"))
                elif t == "profil":
                    P = [k for k, *_ in PR.PROFILS]; dd = Gtk.DropDown.new_from_strings([n for _k, n, *_r in PR.PROFILS]); a.setdefault("profil", "tournage")
                    dd.set_selected(P.index(a["profil"]) if a["profil"] in P else 0); dd.connect("notify::selected", lambda x, _p, a=a: a.__setitem__("profil", P[x.get_selected()])); rr.append(dd)
                if not rr.get_last_child() or isinstance(rr.get_last_child(), Gtk.Label): rr.append(Gtk.Box(hexpand=True))
                rr.append(bouton(None, "x", "plat", tip="Retirer", rappel=lambda i=i: (r["faire"].pop(i), remplir_a())))
                za.append(rr)
            ra = boite(False, 6); dd = Gtk.DropDown.new_from_strings([n for _k, n, _i in AU.ACTIONS]); ra.append(dd)
            ra.append(bouton("Ajouter l'action", "plus", "fantome", rappel=lambda: (r["faire"].append({"type": AU.ACTIONS[dd.get_selected()][0]}), remplir_a()))); za.append(ra)
        remplir_a()
        def ok():
            r["nom"] = nom.get_text().strip() or AU.NOMS_D.get(r["quand"]["type"], "Automatisation")
            if not r["faire"]: self.toast("Ajoutez au moins une action"); return
            L = list(self.cfg.get("automatisations") or [])
            if neuf: r["id"] = str(int(time.time() * 1000) % 10 ** 9); r["on"] = True; L.append(r)
            else: L = [r if x.get("id") == r.get("id") else x for x in L]
            self.regler(automatisations=L); d.close(); self.aller("automatisations", False)
        b = boite(False, 8, halign=Gtk.Align.END, margin_top=8, margin_end=24, margin_bottom=16)
        b.append(bouton("Annuler", None, "fantome", rappel=d.close)); b.append(bouton("Enregistrer", "check", "pilule", rappel=ok))
        racine = boite(True, 0); racine.append(sc); racine.append(b); d.set_child(racine); d.present()

    def p_temps(self, c, cle):
        from . import temps_ecran as TE
        d = TE.charger(); auj = TE.jour(d=d); total = sum(v for _, v in auj)
        h = boite(False, 16, "hero"); h.append(ico("hourglass", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label(TE.duree(total), "hero-grand")); v.append(label("devant l'écran aujourd'hui", "attenue")); h.append(v); c.append(h)
        c.append(reglage("hourglass", "Compter le temps d'écran", "Toutes les 30 s, l'appli au premier plan ; écran verrouillé exclu. Tout reste sur ce PC",
                         droite=interrupteur(self.cfg.get("temps_ecran", True), lambda on: self.regler(temps_ecran=on))))
        c.append(groupe_titre("Les 7 derniers jours"))
        sem = TE.semaine(d); mx = max([t for _, t in sem] + [1])
        g = boite(False, 10, halign=Gtk.Align.CENTER, margin_top=8)
        JOURS = ["lun", "mar", "mer", "jeu", "ven", "sam", "dim"]
        for jj, t in sem:
            col = boite(True, 4, valign=Gtk.Align.END)
            b = Gtk.LevelBar(orientation=Gtk.Orientation.VERTICAL, inverted=True, min_value=0, max_value=1, value=t / mx); b.set_size_request(22, 110)
            col.append(label(TE.duree(t) if t else "—", "petit", "attenue", xalign=.5)); col.append(b); col.append(label(JOURS[jj.weekday()], "petit", xalign=.5)); g.append(col)
        c.append(g)
        c.append(groupe_titre("Aujourd'hui, par appli — limite quotidienne (une alerte, rien n'est bloqué)"))
        if not auj: c.append(info("Rien encore aujourd'hui."))
        lim = dict(self.cfg.get("temps_limites") or {})
        for nom, t in auj[:15]:
            def poser(v, nom=nom):
                L = dict(self.cfg.get("temps_limites") or {})
                if v == "0": L.pop(nom, None)
                else: L[nom] = int(v)
                self.regler(temps_limites=L)
            dd = deroulant([("0", "Sans limite"), ("15", "15 min"), ("30", "30 min"), ("60", "1 h"), ("120", "2 h"), ("180", "3 h"), ("240", "4 h")],
                           str(lim.get(nom, 0)), poser, 140)
            c.append(reglage("app-window", nom, TE.duree(t) + (" · limite %s" % TE.duree(lim[nom] * 60) if nom in lim else ""), droite=dd))

    def p_presse(self, c, cle):
        """Presse-papiers partagé : téléphone (QR code, sans appli) et autres PC OS XIII (code de groupe chiffré)."""
        from . import presse_sync as PS
        h = boite(False, 16, "hero"); h.append(ico("clipboard-copy", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Presse-papiers partagé", "hero-grand"))
        v.append(label("Copier sur un appareil, coller sur l'autre — même Wi-Fi ou même réseau", "attenue")); h.append(v); c.append(h)
        c.append(groupe_titre("Avec un téléphone (iPhone ou Android)"))
        c.append(reglage("smartphone", "Ouvrir le partage avec le téléphone", "Un QR code à scanner : texte et photos dans les deux sens, sans appli à installer",
                         droite=bouton("Ouvrir", None, "pilule", rappel=lambda: S.detacher("xiii-presse-telephone"))))
        c.append(groupe_titre("Avec mes autres PC OS XIII"))
        cfg = self.cfg
        c.append(reglage("monitor-smartphone" if os.path.exists(theme.LUCIDE + "/monitor-smartphone.svg") else "monitor", "Synchroniser le presse-papiers",
                         "Chaque texte copié ici est aussitôt prêt à coller sur les PC qui ont le même code (et inversement)",
                         droite=interrupteur(cfg.get("presse_sync"), lambda on: self.regler(presse_sync=on, presse_sync_code=self.cfg.get("presse_sync_code") or PS.nouveau_code()))))
        code = cfg.get("presse_sync_code") or ""
        e = Gtk.Entry(text=code, width_chars=16, placeholder_text="XXXX-XXXX-XXXX"); e.add_css_class("chiffre")
        def poser(*_):
            t = e.get_text().strip().upper()
            if len(t.replace("-", "")) >= 8: self.regler(presse_sync_code=t); self.toast("Code du groupe enregistré")
            else: self.toast("Le code doit faire au moins 8 caractères")
        e.connect("activate", poser)
        r = boite(False, 6); r.append(e); r.append(bouton("Nouveau", None, "fantome", rappel=lambda: (e.set_text(PS.nouveau_code()), poser())))
        c.append(reglage("key-round", "Code du groupe", "Le même code sur chaque PC ; il chiffre aussi les échanges, gardez-le pour vous", droite=r))
        ne = Gtk.Entry(text=cfg.get("presse_sync_nom") or "", placeholder_text=__import__("socket").gethostname(), width_chars=16)
        ne.connect("activate", lambda *_: (self.regler(presse_sync_nom=ne.get_text().strip()), self.toast("Nom enregistré")))
        c.append(reglage("tag", "Nom de ce PC dans le groupe", None, droite=ne))
        z = label("", "attenue", wrap=True); c.append(z)
        def etat():
            if not z.get_root(): return False
            try: d = json.load(open(PS.etat_fichier()))
            except Exception: d = None
            if not self.cfg.get("presse_sync"): z.set_text("Désactivé.")
            elif not d: z.set_text("Démarrage…")
            else: z.set_text(("PC du groupe trouvés : " + ", ".join(d["pairs"])) if d["pairs"] else "Aucun autre PC du groupe trouvé pour l'instant (même réseau, même code ?)")
            return True
        etat(); GLib.timeout_add_seconds(3, etat)
        if S.pare_feu():
            c.append(reglage("flame", "Pare-feu actif", "Autoriser les autres PC à envoyer leur presse-papiers (port UDP 8743)",
                             droite=bouton("Autoriser", None, "pilule", rappel=lambda: subprocess.Popen(["pkexec", "ufw", "allow", "8743/udp"]))))
        c.append(info("Texte seulement (jusqu'à 32 Ko), chiffré. Les mots de passe copiés depuis le Coffre XIII ou un gestionnaire de mots de passe ne sont jamais envoyés."))

    def p_telephone(self, c, cle):
        """Téléphone connecté (KDE Connect) : notifications du téléphone sur l'ordinateur, SMS, presse-papiers partagé, fichiers, sonnerie."""
        h = boite(False, 16, "hero"); h.append(ico("smartphone", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Téléphone connecté", "hero-grand"))
        v.append(label("Android avec l'application gratuite KDE Connect (Play Store, F-Droid), sur le même réseau", "attenue")); h.append(v); c.append(h)
        if not shutil.which("kdeconnect-cli") and not S.DEMO:
            c.append(info("Le module téléphone n'est pas installé (édition légère). Il pèse environ 150 Mo."))
            c.append(reglage("download", "Installer le module téléphone", "KDE Connect, depuis le Centre de logiciels",
                             droite=bouton("Installer", None, "pilule", rappel=lambda: S.detacher(["xiii-logiciels", "--installer", "kdeconnect"]))))
            return
        c.append(info("Sur le téléphone : ouvrez KDE Connect, choisissez cet ordinateur et acceptez le jumelage. Ensuite les notifications du téléphone arrivent ici, "
                      "le presse-papiers est partagé et la musique de l'ordinateur se commande depuis le téléphone."))
        zone = boite(True, 4); c.append(zone); zone.append(Gtk.Spinner(spinning=True, halign=Gtk.Align.START))
        def lister():
            if S.DEMO: return [("a1b2", "Pixel 8 de Matthieu", True, True), ("c3d4", "Galaxy Tab", False, True)]
            S.sh(["kdeconnect-cli", "--refresh"], 8); time.sleep(2)
            L = []
            for l in S.out(["kdeconnect-cli", "-l", "--id-name-only"], 8).splitlines():
                p = l.split(" ", 1)
                if len(p) == 2: L.append((p[0], p[1], None, True))
            app = set(x.split(" ", 1)[0] for x in S.out(["kdeconnect-cli", "-l", "--paired", "--id-name-only"], 8).splitlines())
            return [(i, n, i in app, d) for i, n, _, d in L]
        def rendu(L):
            vider(zone)
            if isinstance(L, Exception) or not L:
                zone.append(info("Aucun téléphone trouvé. Vérifiez que KDE Connect est ouvert sur le téléphone et que les deux sont sur le même Wi-Fi.")); return
            for i, n, apparie, _ in L:
                d = boite(False, 6)
                if apparie:
                    for t_, ic, args in (("Faire sonner", "bell-ring", ["--ring"]), ("Envoyer le presse-papiers", "clipboard", ["--send-clipboard"]), ("Ping", "radio", ["--ping"])):
                        d.append(bouton(None, ic, "plat", tip=t_, rappel=lambda i=i, args=args: S.en_fond(S.sh, lambda r: self.toast("Envoyé au téléphone"), ["kdeconnect-cli", "-d", i] + args)))
                    d.append(bouton("Envoyer un fichier…", None, "fantome", rappel=lambda i=i: self._tel_fichier(i)))
                    d.append(bouton("SMS", None, "fantome", rappel=lambda: S.detacher("kdeconnect-sms")))
                else:
                    d.append(bouton("Jumeler", None, "pilule", rappel=lambda i=i: S.en_fond(S.sh, lambda r: (self.toast("Acceptez le jumelage sur le téléphone"), self.aller("telephone", False)), ["kdeconnect-cli", "-d", i, "--pair"])))
                zone.append(reglage("smartphone", n, "Jumelé" if apparie else "Disponible, pas encore jumelé", droite=d))
        S.en_fond(lister, rendu)
        c.append(reglage("refresh-cw", "Rechercher à nouveau", "", clic=lambda: self.aller("telephone", False)))
        c.append(reglage("send", "Envoyer des fichiers sans KDE Connect", "Envoi XIII marche aussi avec iPhone et Android (application LocalSend)", clic=lambda: S.detacher("xiii-envoi")))

    def _tel_fichier(self, i):
        d = Gtk.FileDialog(title="Fichier à envoyer au téléphone")
        d.open(self.win, None, lambda dd, res: (lambda g: S.en_fond(S.sh, lambda r: self.toast("Fichier envoyé au téléphone"), ["kdeconnect-cli", "-d", i, "--share", g.get_path()], 300) if g else None)(self._fin_fichier(dd, res)))

    def p_vpn(self, c, cle):
        L = S.vpns()
        def importer(chemins):
            for p in chemins:
                S.en_fond(S.vpn_importer, lambda r, p=p: (self.toast(("VPN « %s » ajouté" % r[1]) if not isinstance(r, Exception) and r[0] else "Import impossible : " + (str(r) if isinstance(r, Exception) else r[1])), self.aller("vpn", False)), p)
        def choisir():
            d = Gtk.FileDialog(title="Fichier VPN (.conf WireGuard, .ovpn OpenVPN)")
            f = Gtk.FileFilter(); f.set_name("Configurations VPN"); [f.add_pattern(x) for x in ("*.conf", "*.ovpn", "*.CONF", "*.OVPN")]
            fl = Gio.ListStore.new(Gtk.FileFilter); fl.append(f); d.set_filters(fl)
            d.open(self.win, None, lambda dd, res: (lambda g: importer([g.get_path()]) if g else None)(self._fin_fichier(dd, res)))
        zone = boite(True, 6, "carte", margin_bottom=8); zone.set_size_request(-1, 110)
        zone.append(ico("shield", 30, "c")); zone.append(label("Déposez ici un fichier .conf (WireGuard) ou .ovpn (OpenVPN)", "gras", xalign=0.5))
        zone.append(label("fourni par votre box, votre NAS ou votre entreprise — ou", "attenue", "petit", xalign=0.5))
        bx = boite(False, 8, halign=Gtk.Align.CENTER); bx.append(bouton("Choisir un fichier…", "folder-open", "pilule", rappel=choisir)); zone.append(bx)
        dt = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        dt.connect("drop", lambda t, v, x, y: (importer([g.get_path() for g in v.get_files() if g.get_path()]), True)[1]); zone.add_controller(dt)
        c.append(zone)
        c.append(reglage("shield", "Tailscale", "Joindre le NAS du bureau ou la maison de partout, sans réglage de box", clic=lambda: self.aller("tailscale")))
        c.append(reglage("plus", "Créer une connexion VPN à la main", "Réglages avancés", droite=bouton("Créer", None, "fantome", rappel=lambda: S.detacher("nm-connection-editor"))))
        if not L: c.append(info("Aucun VPN configuré."))
        for v in L:
            c.append(reglage("shield", v["nom"], "Connecté" if v["actif"] else "Déconnecté",
                             droite=interrupteur(v["actif"], lambda on, n=v["nom"]: S.en_fond(S.vpn_basculer, lambda _: self.aller("vpn", False), n, on))))

    def _fin_fichier(self, d, res):
        try: return d.open_finish(res)
        except GLib.Error: return None

    def p_partage(self, c, cle):
        """Partage de connexion en un clic : point d'accès Wi-Fi + QR code à scanner."""
        nom0 = self.cfg.get("partage_nom") or "XIII-" + os.uname().nodename[:12]
        mdp0 = self.cfg.get("partage_mdp") or "xiii" + str(abs(hash(os.uname().nodename)) % 100000).zfill(5)
        nom = Gtk.Entry(text=nom0); mdp = Gtk.PasswordEntry(show_peek_icon=True); mdp.set_text(mdp0)
        actif = S.DEMO and getattr(self, "_partage_demo", False) or (not S.DEMO and "Hotspot" in S.out(["nmcli", "-t", "-f", "NAME", "connection", "show", "--active"]))
        cartes = S.cartes_wifi(); e = S.etat_reseau()
        h = boite(False, 16, "hero"); h.append(ico("radio-tower", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Partage de connexion", "hero-grand"))
        v.append(label(("Actif · « %s »" % nom0) if actif else "Transformez cet ordinateur en point d'accès Wi-Fi", "attenue")); h.append(v)
        def basculer(on):
            if len(mdp.get_text()) < 8: self.toast("Mot de passe : 8 caractères minimum"); return
            self.regler(partage_nom=nom.get_text().strip() or nom0, partage_mdp=mdp.get_text())
            if S.DEMO: self._partage_demo = on
            ch = getattr(self, "_partage_carte", None) or (cartes[-1]["dev"] if len(cartes) > 1 else None)
            S.en_fond(S.point_acces, lambda r: (self.toast(("Point d'accès actif — scannez le QR code" if on else "Point d'accès arrêté") if not isinstance(r, Exception) and r[0]
                                                            else "Impossible : " + (str(r) if isinstance(r, Exception) else r[1])[:120]), self.aller("partage", False)),
                      nom.get_text().strip() or nom0, mdp.get_text(), on, ch)
        h.append(bouton("Arrêter" if actif else "Partager en un clic", "wifi" if not actif else "wifi-off", "pilule", rappel=lambda: basculer(not actif)))
        c.append(h)
        if actif:
            # QR code : les téléphones se connectent en le scannant
            chemin = os.path.join(GLib.get_user_cache_dir(), "xiii", "partage-qr.png"); os.makedirs(os.path.dirname(chemin), exist_ok=True)
            esc = lambda x: re.sub(r'([\\;,:"])', r"\\\1", x)
            S.sh(["qrencode", "-o", chemin, "-s", "9", "-m", "2", "WIFI:T:WPA;S:%s;P:%s;;" % (esc(nom0), esc(mdp0))])
            q = boite(False, 18, "carte", margin_top=8)
            if os.path.exists(chemin): q.append(vignette(chemin, 220, 220, couvrir=False))
            t = boite(True, 6, valign=Gtk.Align.CENTER)
            t.append(label("Scannez pour vous connecter", "gras")); t.append(label("Réseau : " + nom0, "mono")); t.append(label("Mot de passe : " + mdp0, "mono", selectable=True))
            t.append(label("Appareil photo du téléphone → toucher la notification Wi-Fi.", "attenue", "petit", wrap=True)); q.append(t); c.append(q)
        c.append(groupe_titre("Réglages"))
        src = "câble" if e.get("ethernet") else ("Wi-Fi « %s »" % e["nom"] if e.get("type") == "wifi" else "aucune connexion")
        c.append(reglage("globe", "Connexion partagée", "Internet de cet ordinateur : " + src + (". Avec une seule carte Wi-Fi, partager le Wi-Fi coupe la connexion Wi-Fi actuelle : branchez un câble, un téléphone en USB ou une clé Wi-Fi." if len(cartes) < 2 and e.get("type") == "wifi" else "")))
        if len(cartes) > 1:
            ch = getattr(self, "_partage_carte", None) or cartes[-1]["dev"]
            c.append(reglage("wifi", "Carte qui diffuse", "L'autre carte garde sa connexion à Internet",
                             droite=deroulant([(k["dev"], "%s · %s" % (k["nom"], k["dev"])) for k in cartes], ch, lambda d: setattr(self, "_partage_carte", d), 260)))
        c.append(reglage("radio-tower", "Nom du réseau", None, droite=dim(nom, 260)))
        c.append(reglage("lock", "Mot de passe (8 caractères minimum)", None, droite=dim(mdp, 260)))

    # ------------------------------------------------------------------ Réseau XIII (phase 10)
    def p_interfaces(self, c, cle):
        from . import reseau as R
        L = R.interfaces() if not S.DEMO else R.interfaces()
        sortie = R.route_defaut() if not S.DEMO else "wlan0"
        d = R.duo_etat()
        h = boite(False, 16, "hero"); h.append(ico("network", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Interfaces réseau", "hero-grand"))
        v.append(label("Sortie Internet : " + ("XIII Duo (%s)" % " + ".join(d.get("actifs", [])) if sortie == "duo" else (sortie or "aucune")), "attenue")); h.append(v); c.append(h)
        c.append(info("Chaque connexion se règle séparément : par exemple le câble en IP fixe pour piloter la régie, et le Wi-Fi en automatique pour garder Internet, en même temps."))
        c.append(groupe_titre("Interfaces"))
        self._trafic = {}; self._lab_trafic = {}
        for i in L:
            mode = {"auto": "automatique (DHCP)", "manual": "IP fixe"}.get(i["mode"], "—")
            sous = " · ".join(x for x in (i["etat"], i["connexion"], i["ip"], mode if i["uuid"] else "", ("Internet" if i["internet"] else ("réseau local seulement" if i["jamais_defaut"] else "")), i["debit"]) if x)
            r = reglage(R.ICONES.get(i["nature"], "network"), "%s · %s" % (R.NOMS.get(i["nature"], i["nature"]), i["dev"]), sous,
                        droite=self._etiquette_trafic(i["dev"]), clic=lambda dev=i["dev"]: (setattr(self, "iface_sel", dev), self.aller("iface")))
            c.append(r)
        GLib.timeout_add(1000, self._maj_trafic)
        c.append(groupe_titre("Sortie Internet"))
        choix = [("auto", "Automatique (NetworkManager choisit)")] + [(i["dev"], "%s · %s" % (R.NOMS.get(i["nature"]), i["dev"])) for i in L if i["etat"] == "connecté"]
        cur = sortie if any(k == sortie for k, _ in choix) else "auto"
        c.append(reglage("globe", "Interface utilisée pour Internet", "Les autres restent actives pour leur réseau local",
                         droite=deroulant(choix, cur, lambda k: S.en_fond(R.sortie_internet, lambda r: (self.toast("Sortie Internet réglée"), self.aller("interfaces", False)), None if k == "auto" else k), 300)))
        c.append(reglage("git-merge" if os.path.exists(theme.LUCIDE + "/git-merge.svg") else "network", "XIII Duo", "Plusieurs liens ensemble : secours automatique ou répartition", clic=lambda: self.aller("duo")))
        c.append(reglage("bookmark", "Profils réseau", "Réglages enregistrés par lieu, appliqués en un clic", clic=lambda: self.aller("profilsreseau")))
        c.append(reglage("layers", "Réseau de plateau", "Plusieurs adresses sur une même prise, routes vers d'autres réseaux, accès à distance", clic=lambda: self.aller("plateau")))
        # test de la régie
        c.append(groupe_titre("Tester un appareil"))
        r = boite(False, 8, "reglage")
        e = Gtk.Entry(placeholder_text="Adresse de la régie (ex. 192.168.10.240)", hexpand=True, text=getattr(self, "_ping_ip", ""))
        devs = [("", "Toutes interfaces")] + [(i["dev"], i["dev"]) for i in L if i["etat"] == "connecté"]
        sel = {"dev": ""}
        r.append(e); r.append(deroulant(devs, "", lambda k: sel.update(dev=k), 180))
        res = label("", "attenue")
        def tester():
            self._ping_ip = e.get_text().strip()
            if not self._ping_ip: return
            res.set_text("Test en cours…")
            S.en_fond(lambda: R.ping(self._ping_ip, sel["dev"] or None) if not S.DEMO else (True, "0.4 ms", 0),
                      lambda x: res.set_text(("✓ Répond — %s de latence%s" % (x[1], "" if not x[2] else ", %d %% de pertes" % x[2])) if x[0] else "✗ Ne répond pas (câble, adresse ou masque ?)"))
        e.connect("activate", lambda *_: tester()); r.append(bouton("Tester", None, "pilule", rappel=tester)); c.append(r); c.append(res)
        r2 = boite(False, 8, "reglage"); r2.append(label("Trouver les appareils du réseau local", "reglage-titre", hexpand=True))
        dd = {"dev": next((i["dev"] for i in L if i["etat"] == "connecté" and not i["internet"]), next((i["dev"] for i in L if i["etat"] == "connecté"), ""))}
        r2.append(deroulant([(i["dev"], i["dev"]) for i in L if i["etat"] == "connecté"] or [("", "—")], dd["dev"], lambda k: dd.update(dev=k), 180))
        zone = boite(True, 4)
        def chercher():
            vider(zone); zone.append(label("Recherche sur %s…" % dd["dev"], "attenue"))
            def fini(L2):
                vider(zone)
                if isinstance(L2, Exception) or not L2: zone.append(label("Aucun appareil trouvé.", "attenue")); return
                for ip, mac, nom, sv in L2:
                    zone.append(reglage(None, ip + ("  ·  " + nom if nom else ""), " · ".join([mac] + sv),
                                        droite=bouton("Copier", "copy", "plat", taille=14, rappel=lambda ip=ip: (Gdk.Display.get_default().get_clipboard().set_text(ip), self.toast("Copié")))))
            def trouver():         # appareils puis services de régie reconnus (vMix, HyperDeck, NDI, Companion, PTZ…)
                L2 = R.appareils(dd["dev"]) if not S.DEMO else [("192.168.10.240", "7c:2e:0d:11:22:33", "ATEM Mini Pro"), ("192.168.10.60", "00:1b:21:aa:bb:cc", "")]
                return [(ip, mac, nom, R.services(ip)) for ip, mac, nom in L2]
            S.en_fond(trouver, fini)
        r2.append(bouton("Chercher", None, "fantome", rappel=chercher)); c.append(r2); c.append(zone)

    def p_plateau(self, c, cle):
        """Plusieurs réseaux sur un seul câble : adresses en plus, routes par passerelle, partage à distance."""
        from . import reseau as R
        L = [i for i in R.interfaces() if i["nature"] in ("ethernet", "usb", "wifi") and i["etat"] == "connecté"]
        h = boite(False, 16, "hero"); h.append(ico("layers", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Réseau de plateau", "hero-grand"))
        v.append(label("Une prise, plusieurs réseaux : la régie en 192.168.10.x, les caméras en 10.0.0.x, Internet à côté.", "attenue", wrap=True)); h.append(v); c.append(h)
        c.append(info("Chaque adresse ajoutée rend visible un réseau de plus sur le même câble, sans routeur. Une route envoie un réseau précis "
                      "vers une autre passerelle : il peut y en avoir une par réseau, Internet garde la sienne."))
        if not L: c.append(info("Aucune interface connectée.")); return
        dev = getattr(self, "plateau_dev", None)
        if dev not in [i["dev"] for i in L]: dev = next((i["dev"] for i in L if i["nature"] != "wifi"), L[0]["dev"])
        c.append(reglage("ethernet-port", "Interface", None, droite=deroulant([(i["dev"], "%s · %s" % (R.NOMS.get(i["nature"], i["nature"]), i["dev"])) for i in L], dev,
                                                                              lambda k: (setattr(self, "plateau_dev", k), self.aller("plateau", False)), 260)))
        A = R.adresses(dev)
        c.append(groupe_titre("Adresses de ce PC sur cette prise"))
        for k, a in enumerate(A):
            c.append(reglage("hash", a, "adresse principale" if k == 0 else "réseau %s" % ipaddress.ip_interface(a).network,
                             droite=None if k == 0 else bouton("Retirer", None, "fantome", rappel=lambda a=a: S.en_fond(R.retirer_adresse, lambda r: (self.toast("Adresse retirée" if r[0] else "Échec : " + r[1]), self.aller("plateau", False)), dev, a))))
        r = boite(False, 8, "reglage"); e = Gtk.Entry(placeholder_text="ex. 192.168.10.50/24", hexpand=True); e.update_property([Gtk.AccessibleProperty.LABEL], ["Adresse à ajouter"])
        modeles = [("", "Modèles…"), ("192.168.10.50/24", "ATEM réglé d'usine (192.168.10.x)"), ("192.168.0.50/24", "Matériel en 192.168.0.x"),
                   ("10.0.0.50/24", "Caméras PTZ en 10.0.0.x"), ("169.254.10.50/16", "Liaison directe sans DHCP (169.254.x.x)")]
        r.append(e); r.append(deroulant(modeles, "", lambda k: k and e.set_text(k), 250))
        def ajouter():
            try: ipaddress.ip_interface(e.get_text().strip() if "/" in e.get_text() else e.get_text().strip() + "/24")
            except ValueError: self.toast("Adresse invalide (ex. 192.168.10.50/24)"); return
            S.en_fond(R.ajouter_adresse, lambda x: (self.toast("Adresse ajoutée (gardée au redémarrage)" if x[0] else "Échec : " + x[1]), self.aller("plateau", False)), dev, e.get_text().strip())
        e.connect("activate", lambda *_: ajouter()); r.append(bouton("Ajouter", "plus", "pilule", rappel=ajouter)); c.append(r)
        c.append(groupe_titre("Routes vers d'autres réseaux"))
        for n, gw in R.routes(dev):
            c.append(reglage("route", n, "par la passerelle " + gw, droite=bouton("Retirer", None, "fantome",
                     rappel=lambda n=n, gw=gw: S.en_fond(R.retirer_route, lambda x: (self.toast("Route retirée" if x[0] else "Échec : " + x[1]), self.aller("plateau", False)), dev, n, gw))))
        r = boite(False, 8, "reglage")
        en = Gtk.Entry(placeholder_text="Réseau (ex. 10.20.0.0/16)", hexpand=True); eg = Gtk.Entry(placeholder_text="Passerelle (ex. 192.168.1.254)", hexpand=True)
        en.update_property([Gtk.AccessibleProperty.LABEL], ["Réseau à joindre"]); eg.update_property([Gtk.AccessibleProperty.LABEL], ["Passerelle"])
        def route():
            try: ipaddress.ip_network(en.get_text().strip(), strict=False); ipaddress.ip_address(eg.get_text().strip())
            except ValueError: self.toast("Réseau ou passerelle invalide"); return
            S.en_fond(R.ajouter_route, lambda x: (self.toast("Route ajoutée" if x[0] else "Échec : " + x[1]), self.aller("plateau", False)), dev, en.get_text().strip(), eg.get_text().strip())
        r.append(en); r.append(eg); r.append(bouton("Ajouter", "plus", "pilule", rappel=route)); c.append(r)
        c.append(groupe_titre("Depuis un autre lieu"))
        c.append(reglage("shield", "Accéder à ce réseau depuis la maison", "Par Tailscale : ce PC partage ses réseaux de tournage avec vos autres appareils",
                         clic=lambda: self.aller("tailscale")))
        c.append(reglage("search", "Trouver les appareils et leurs services", "ATEM, vMix, HyperDeck, NDI, Companion, PTZ…", clic=lambda: self.aller("interfaces")))

    def _etiquette_trafic(self, dev):
        l = label("", "petit", "attenue"); self._lab_trafic[dev] = l; return l

    def _maj_trafic(self):
        from . import reseau as R
        if self.page != "interfaces" or not self.win: return False
        t = R.trafic(); now = time.time()
        for dev, l in self._lab_trafic.items():
            if dev in t and dev in self._trafic:
                (r0, s0), t0 = self._trafic[dev]; dt = max(.1, now - t0)
                l.set_text("↓ %s/s  ↑ %s/s" % (S.humain((t[dev][0] - r0) / dt), S.humain((t[dev][1] - s0) / dt)))
            if dev in t: self._trafic[dev] = (t[dev], now)
        return True

    def p_iface(self, c, cle):
        from . import reseau as R
        dev = getattr(self, "iface_sel", None) or ("enp3s0" if S.DEMO else None)
        i = next((x for x in R.interfaces() if x["dev"] == dev), None)
        if not i: c.append(info("Interface introuvable.")); return
        h = boite(False, 16, "hero"); h.append(ico(R.ICONES.get(i["nature"], "network"), 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("%s · %s" % (R.NOMS.get(i["nature"]), dev), "hero-grand"))
        v.append(label(" · ".join(x for x in (i["etat"], i["connexion"], i["ip"], i["debit"]) if x), "attenue")); h.append(v); c.append(h)
        conf = R.connexion(i["uuid"]) if i["uuid"] and not S.DEMO else {}
        adr0 = (conf.get("ipv4.addresses", "") or (i["ip"] if i["mode"] == "manual" else "")).split(",")[0].strip()
        etat = {"mode": i["mode"] if i["mode"] in ("auto", "manual") else "auto", "internet": not i["jamais_defaut"]}
        c.append(groupe_titre("Adresse IP"))
        rb = boite(False, 8, "reglage")
        b_auto = Gtk.ToggleButton(label="Automatique (DHCP)"); b_fixe = Gtk.ToggleButton(label="Adresse IP fixe", group=b_auto)
        for b_ in (b_auto, b_fixe): b_.add_css_class("bascule-mode")
        (b_fixe if etat["mode"] == "manual" else b_auto).set_active(True)
        rb.append(b_auto); rb.append(b_fixe); c.append(rb)
        fixe = boite(True, 4); c.append(fixe)
        e_adr = Gtk.Entry(text=adr0.split("/")[0], placeholder_text="ex. 192.168.10.50", hexpand=True)
        e_masque = Gtk.Entry(text=str(ipaddress_masque(adr0)), placeholder_text="255.255.255.0", hexpand=True)
        e_gw = Gtk.Entry(text=(conf.get("ipv4.gateway", "") if conf.get("ipv4.gateway", "") not in ("--",) else "") or ("" if i["jamais_defaut"] else i["passerelle"]), placeholder_text="vide pour un réseau régie", hexpand=True)
        e_dns = Gtk.Entry(text=conf.get("ipv4.dns", "") or "", placeholder_text="ex. 1.1.1.1, 9.9.9.9", hexpand=True)
        for t_, e in (("Adresse", e_adr), ("Masque", e_masque), ("Passerelle", e_gw), ("DNS", e_dns)):
            r = boite(False, 10, "reglage"); r.append(dim(label(t_, "reglage-titre"), 120)); r.append(e); fixe.append(r)
        fixe.set_visible(etat["mode"] == "manual")
        b_fixe.connect("toggled", lambda b: (etat.update(mode="manual" if b.get_active() else "auto"), fixe.set_visible(b.get_active())))
        c.append(groupe_titre("Rôle"))
        sw = interrupteur(etat["internet"], lambda on: etat.update(internet=on))
        c.append(reglage("globe", "Utiliser cette connexion pour Internet", "Désactivé : réseau local seulement ; Internet passe par les autres connexions", droite=sw))
        c.append(groupe_titre("Préréglages"))
        pr = boite(False, 8, "reglage")
        def preset(adr, gw, internet):
            b_fixe.set_active(True); e_adr.set_text(adr); e_masque.set_text("255.255.255.0"); e_gw.set_text(gw); sw.set_active(internet)
        pr.append(bouton("Régie Blackmagic (192.168.10.x)", None, "fantome", rappel=lambda: preset("192.168.10.50", "", False)))
        pr.append(bouton("Régie 192.168.0.x", None, "fantome", rappel=lambda: preset("192.168.0.50", "", False)))
        pr.append(bouton("Liaison directe PC ↔ PC", None, "fantome", rappel=lambda: preset("10.13.13.1", "", False)))
        pr.append(bouton("Box / routeur (DHCP)", None, "fantome", rappel=lambda: (b_auto.set_active(True), sw.set_active(True))))
        c.append(pr)
        def appliquer():
            try:
                adr = e_adr.get_text().strip()
                if etat["mode"] == "manual":
                    adr = "%s/%d" % (adr, prefixe(e_masque.get_text().strip() or "255.255.255.0"))
                args = (dev, i["nature"], etat["mode"], adr, e_gw.get_text(), e_dns.get_text(), etat["internet"])
            except Exception as e:
                self.toast("Adresse invalide : %s" % e); return
            self.toast("Application…")
            def fini(r):
                if isinstance(r, Exception): self.toast("Impossible : %s" % r)
                else: self.toast("Réglage appliqué" if r[0] else "Refusé : %s" % r[1][:120])
                self.aller("iface", False)
            S.en_fond(R.appliquer_ip, fini, *args)
        ap = bouton("Appliquer", None, "pilule", rappel=appliquer); ap.set_halign(Gtk.Align.END); c.append(ap)
        c.append(groupe_titre("Détails"))
        for k, n in (("mac", "Adresse physique (MAC)"), ("passerelle", "Passerelle actuelle"), ("dns", "DNS actuel")):
            c.append(reglage(None, n, None, droite=label(i[k] or "—", "mono", selectable=True)))
        c.append(reglage("settings-2", "Réglages avancés (802.1X, VLAN, IPv6…)", "", clic=lambda: S.detacher("nm-connection-editor")))

    def p_profilsreseau(self, c, cle):
        from . import reseau as R
        L = R.profils()
        if S.DEMO and not L:
            L = [{"nom": "Régie plateau A", "wifi": "Studio-XIII", "auto": True, "interfaces": [{"dev": "enp3s0", "mode": "manual", "adresse": "192.168.10.50/24", "internet": False}, {"dev": "wlan0", "mode": "auto", "internet": True}], "sortie": "wlan0"},
                 {"nom": "Bureau", "wifi": "Box-Maison", "auto": True, "interfaces": [{"dev": "enp3s0", "mode": "auto", "internet": True}], "sortie": None}]
        c.append(info("Un profil retient le réglage de chaque connexion (IP fixe ou automatique, rôle Internet) et la sortie Internet. "
                      "S'il est associé à un Wi-Fi, il s'applique tout seul quand vous rejoignez ce Wi-Fi."))
        if not L: c.append(label("Aucun profil enregistré.", "attenue"))
        for n, p in enumerate(L):
            resume = " · ".join("%s %s" % (x["dev"], "IP fixe " + x.get("adresse", "").split("/")[0] if x.get("mode") == "manual" else "auto") + ("" if x.get("internet", True) else " (local)") for x in p.get("interfaces", []))
            r = reglage("bookmark", p["nom"], (("Wi-Fi « %s » · " % p["wifi"]) if p.get("wifi") else "") + resume,
                        droite=bouton("Appliquer", None, "pilule", rappel=lambda p=p: S.en_fond(R.appliquer_profil, lambda r: self.toast(("Profil « %s » appliqué" % p["nom"]) if not isinstance(r, Exception) and r[0] else "Partiellement appliqué : %s" % (r[1] if not isinstance(r, Exception) else r)), p)))
            c.append(r)
            ar = boite(False, 8, halign=Gtk.Align.END)
            def basc(on, n=n):
                L2 = R.profils(); L2[n]["auto"] = on; R.sauver_profils(L2)
            ar.append(label("Automatique", "petit", "attenue")); ar.append(interrupteur(p.get("auto", True), basc))
            ar.append(bouton(None, "trash-2", "plat", tip="Supprimer", rappel=lambda n=n: (R.sauver_profils([x for k, x in enumerate(R.profils()) if k != n]), self.aller("profilsreseau", False))))
            c.append(ar)
        c.append(groupe_titre("Enregistrer la configuration actuelle"))
        e = Gtk.Entry(placeholder_text="Nom du lieu (ex. Régie plateau A)", hexpand=True)
        w = Gtk.Entry(placeholder_text="Wi-Fi associé (facultatif)", hexpand=True, text=R.wifi_actuel() if not S.DEMO else "Studio-XIII")
        r = boite(False, 8, "reglage"); r.append(e); r.append(w)
        def enregistrer():
            if not e.get_text().strip(): e.grab_focus(); return
            def fond():
                p = R.capturer(e.get_text().strip(), w.get_text().strip()); L2 = [x for x in R.profils() if x["nom"] != p["nom"]] + [p]; R.sauver_profils(L2)
            S.en_fond(fond, lambda _: (self.toast("Profil enregistré"), self.aller("profilsreseau", False)))
        r.append(bouton("Enregistrer", None, "pilule", rappel=enregistrer)); c.append(r)

    def p_duo(self, c, cle):
        from . import reseau as R
        conf = R.duo() if not S.DEMO else {"mode": "repartition", "prefere": "enp3s0", "poids": {}}
        et = R.duo_etat() if not S.DEMO else {"liens": [{"dev": "wlan0", "gw": "192.168.1.1", "ok": True, "latence": 14.2, "type": "wifi"}, {"dev": "usb0", "gw": "172.20.10.1", "ok": True, "latence": 38.5, "type": "ethernet"}], "actifs": ["wlan0", "usb0"]}
        h = boite(False, 16, "hero"); h.append(ico("git-merge" if os.path.exists(theme.LUCIDE + "/git-merge.svg") else "network", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("XIII Duo", "hero-grand"))
        v.append(label({"arret": "Arrêté", "secours": "Secours automatique", "repartition": "Répartition"}[conf["mode"]] + (" · actif sur " + " + ".join(et.get("actifs", [])) if et.get("actifs") else ""), "attenue")); h.append(v); c.append(h)
        c.append(groupe_titre("Mode"))
        for k, t_, s in (("arret", "Arrêt", "Une seule connexion sert Internet, choisie par le système"),
                         ("secours", "Secours automatique", "Une connexion préférée ; si elle tombe, tout bascule sur l'autre en 3 secondes"),
                         ("repartition", "Répartition", "Les connexions sont utilisées ensemble : chaque nouvelle connexion part sur un lien, débits cumulés quand plusieurs transferts tournent")):
            c.append(reglage("circle-check" if conf["mode"] == k else "circle", t_, s, clic=lambda k=k: self._duo(dict(conf, mode=k))))
        liens = et.get("liens", [])
        if conf["mode"] == "secours":
            c.append(reglage("star", "Connexion préférée", "", droite=deroulant([("", "Câble d'abord")] + [(l["dev"], l["dev"]) for l in liens], conf.get("prefere", ""), lambda k: self._duo(dict(conf, prefere=k)), 200)))
        c.append(groupe_titre("Liens Internet"))
        if not liens: c.append(info("Un seul lien (ou aucun) avec Internet. Branchez un câble, un téléphone en partage USB ou une clé 4G en plus du Wi-Fi. Les connexions réglées « réseau local seulement » ne sont jamais utilisées."))
        for l in liens:
            r = reglage("wifi" if l.get("type") == "wifi" else "ethernet-port", l["dev"], "Passerelle %s · %s" % (l["gw"], ("%.0f ms" % l["latence"]) if l.get("ok") and l.get("latence") else "pas d'Internet"),
                        droite=label("● utilisé" if l["dev"] in et.get("actifs", []) else ("● prêt" if l.get("ok") else "● hors service"), "accent" if l.get("ok") else "attenue"))
            c.append(r)
            if conf["mode"] == "repartition":
                sp = Gtk.SpinButton.new_with_range(1, 10, 1); sp.set_value(int(conf.get("poids", {}).get(l["dev"], 1)))
                sp.connect("value-changed", lambda s, d=l["dev"]: self._duo(dict(conf, poids=dict(conf.get("poids", {}), **{d: int(s.get_value())})), recharger=False))
                c.append(reglage(None, "Part du trafic sur " + l["dev"], "Plus le chiffre est grand, plus ce lien reçoit de connexions", droite=sp))
        c.append(groupe_titre("Téléchargements accélérés"))
        plexo = shutil.which("plexo") or os.path.exists("/opt/plexo/Plexo.AppImage") or os.path.exists("/usr/share/applications/plexo.desktop")
        c.append(reglage("download", "Plexo", "Un gros téléchargement utilise toutes les connexions à la fois",
                         droite=bouton("Ouvrir", None, "pilule", rappel=lambda: S.detacher("plexo")) if plexo else bouton("Site", None, "fantome", rappel=lambda: S.detacher(["xdg-open", "https://getplexo.app/"]))))
        c.append(info("La répartition cumule les débits quand plusieurs connexions tournent (plusieurs téléchargements, envois, flux). Un seul téléchargement reste sur un lien : utilisez Plexo pour le découper. "
                      "L'extension Firefox « Download with Plexo » est installée : les téléchargements du navigateur passent par Plexo."))

    def _duo(self, conf, recharger=True):
        from . import reseau as R
        S.en_fond(R.regler_duo, lambda ok: (self.toast("XIII Duo réglé" if ok else "Réglage annulé"), self.aller("duo", False) if recharger else None), conf)

    # ================================================================== PERSONNALISATION
    CATEGORIES_THEMES = [("Studio (par défaut)", ("studio", "studionuit", "studioauto")),
                         ("Essentiels", ("sombre", "clair", "auto", "verre", "sobre", "sobrec")),
                         ("Modernes", ("colloid", "papier", "encre")),
                         ("À la manière d'un autre système", ("onze", "macos", "xp", "w2k", "mac9")),
                         ("Studio et régie", ("regie", "term", "sepia")),
                         ("Fantaisie", ("cyber", "gb", "rainbow", "soleil")),
                         ("Sur mesure", ("perso",))]
    VOLETS = [("theme", "palette", "Thème et couleurs", "Thème, accent, contraste, jour et nuit"),
              ("barre", "panel-bottom", "Barre des tâches", "Style, timecode, épingles, zone de droite, horloge"),
              ("menu", "search", "Menu Démarrer et recherche", "Alt + Espace, colonnes, applis épinglées"),
              ("fenetres", "app-window", "Fenêtres et Alt + Tab", "Coins, ombres, boutons, transparence, Alt + Tab"),
              ("modes", "layout-dashboard", "Modes de travail", "Affichage de Production, Fiction, Multicam et Création"),
              ("bureau", "monitor", "Bureau", "Icônes, tri, widgets"),
              ("texte", "type", "Texte, icônes et curseurs", "Polices, taille, icônes, curseurs, animations, sons"),
              ("notifs", "bell", "Notifications et réglages rapides", "Position, durée, tuiles affichées et leur ordre"),
              ("connexion", "log-in", "Connexion et verrouillage", "Style, message, diaporama, photo du compte"),
              ("sites", "globe", "Sites web épinglés", "Sites ouverts comme des applis, dans la barre"),
              ("profils", "bookmark", "Profils, export et import", "Enregistrer et retrouver toute l'apparence")]

    def p_perso(self, c, cle):
        # en-tête : aperçu du fond et thème actuel
        h = boite(False, 18, "hero")
        f = Gtk.Frame(); f.set_child(vignette(self.cfg["fond"], 240, 135)); h.append(f)
        v = boite(True, 4, valign=Gtk.Align.CENTER)
        nom_t = next((n for k, n, _d in theme.THEMES if k == self.cfg.get("theme")), self.cfg.get("theme"))
        v.append(label("Personnalisation", "titre", xalign=0)); v.append(label("Thème : " + nom_t, "attenue", xalign=0))
        v.append(bouton("Changer de fond d'écran", "image", "fantome", rappel=lambda: self.aller("fond"))); h.append(v); c.append(h)
        V = {}
        for k, ic, titre, desc in self.VOLETS: V[k] = self.volet(c, k, ic, titre, desc)
        self.themes_par_categorie(V["theme"])
        self.p_styles(V)
        c.append(groupe_titre("Autres réglages"))
        self.p_categorie(c, "perso")

    def volet(self, c, cle, ic, titre, desc):
        """Volet déroulant : une ligne (icône, titre, résumé, chevron) ; un clic l'ouvre ou le ferme. Les volets ouverts le restent
        quand la page se redessine après un réglage."""
        ouverts = self.__dict__.setdefault("_volets_ouverts", set(x for x in os.environ.get("XIII_VOLETS", "").split(",") if x))
        bloc = boite(True, 0, "volet")
        tete = Gtk.Button(); tete.add_css_class("volet-tete")
        h = boite(False, 12); h.append(ico(ic, 20, "c"))
        t = boite(True, 0, hexpand=True); t.append(label(titre, "gras", xalign=0)); t.append(label(desc, "petit", "attenue", xalign=0, ellipsize=True)); h.append(t)
        chev = ico("chevron-down" if cle in ouverts else "chevron-right", 16, "d"); h.append(chev); tete.set_child(h)
        corps = boite(True, 6, "volet-corps")
        rv = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN, transition_duration=180, reveal_child=cle in ouverts); rv.set_child(corps)
        if cle in ouverts: bloc.add_css_class("ouvert")
        def basculer(*_):
            on = not rv.get_reveal_child(); rv.set_reveal_child(on)
            (ouverts.add if on else ouverts.discard)(cle)
            (bloc.add_css_class if on else bloc.remove_css_class)("ouvert")
            nouv = ico("chevron-down" if on else "chevron-right", 16, "d"); h.remove(h.get_last_child()); h.append(nouv)
        tete.connect("clicked", basculer)
        bloc.append(tete); bloc.append(rv); c.append(bloc)
        return corps

    def themes_par_categorie(self, c):
        """Les thèmes rangés par famille, en cartes avec un aperçu de leurs couleurs."""
        D = {k: (n, d) for k, n, d in theme.THEMES}
        for titre, cles in self.CATEGORIES_THEMES:
            cles = [k for k in cles if k in D]
            if not cles: continue
            c.append(label(titre, "petit", "attenue", "volet-sous-titre", xalign=0))
            fl = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=3, min_children_per_line=2, column_spacing=8, row_spacing=8, homogeneous=True)
            for k in cles:
                n, d = D[k]
                b = Gtk.Button(); b.add_css_class("carte-style"); b.set_tooltip_text(d)
                if self.cfg.get("theme") == k: b.add_css_class("choisi")
                x = boite(False, 10)
                try: pl = theme.palette(dict(self.cfg, theme=k))
                except Exception: pl = None
                if pl:
                    pa = boite(False, 0, "pastilles", valign=Gtk.Align.CENTER)
                    for coul in (pl["fond"], pl["carte"], pl["accent"]):
                        z = Gtk.Box(); z.set_size_request(12, 24); z.add_css_class("pastille-couleur")
                        pr = Gtk.CssProvider(); pr.load_from_string("box { background: %s; }" % coul); z.get_style_context().add_provider(pr, 800); pa.append(z)
                    x.append(pa)
                x.append(label(n, *(["gras"] if self.cfg.get("theme") == k else []), xalign=0, hexpand=True, ellipsize=True))
                if self.cfg.get("theme") == k: x.append(ico("check", 14, "c"))
                b.set_child(x); b.connect("clicked", lambda _b, k=k: (self.regler(theme=k), self.aller(self.page, False))); fl.append(b)
            c.append(fl)

    # --------------------------------------------------------------- galerie de styles (barre, modes, Alt+Tab, connexion, Alt+Espace)
    BARRES = [("", "Classique", "Toute la largeur, comme réglée dans Barre des tâches"),
              ("pilule", "Flottante en pilule", "Centrée, détachée du bord, icônes seules, trait d'accent sous l'appli active"),
              ("laterale", "Latérale", "Verticale à gauche : idéale sur un écran large")]
    PRESETS_BARRE = {"": dict(barre_forme="classique", barre_position="bas"),
                     "pilule": dict(barre_forme="pilule", barre_masquee=False, barre_style="icones", barre_position="bas"),
                     "laterale": dict(barre_forme="classique", barre_masquee=False, barre_position="gauche")}

    def galerie(self, c, titre, options, actuel, choisir, icone="layout-template"):
        c.append(label(titre, "petit", "attenue", "volet-sous-titre", xalign=0))
        fl = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=3, min_children_per_line=1, column_spacing=10, row_spacing=10, homogeneous=True)
        for k, nom, desc in options:
            b = Gtk.Button(); b.add_css_class("carte-style")
            if k == actuel: b.add_css_class("choisi")
            v = boite(True, 4); h = boite(False, 8); h.append(ico("check" if k == actuel else icone, 16, "c" if k == actuel else "d")); h.append(label(nom, "gras", hexpand=True, xalign=0)); v.append(h)
            v.append(label(desc, "petit", "attenue", wrap=True, xalign=0)); b.set_child(v)
            b.connect("clicked", lambda _b, k=k: (choisir(k), self.aller(self.page, False))); fl.append(b)
        c.append(fl)

    def p_styles(self, V):
        """Personnalisation, rangée en volets (comme les Paramètres de Windows 11) : chaque volet s'ouvre d'un clic."""
        from . import modes as MO, lanceur as LA
        from .vues import AltTab
        cfg = self.cfg
        def champ(cle, aide, largeur=170, valider=None):
            e = Gtk.Entry(text=str(cfg.get(cle) or ""), placeholder_text=aide); e.set_size_request(largeur, -1)
            def ok(*_):
                v = e.get_text().strip()
                if valider and v and not valider(v): self.toast("Format attendu : " + aide); return
                self.regler(**{cle: v})
            e.connect("activate", ok); f = Gtk.EventControllerFocus(); f.connect("leave", ok); e.add_controller(f); return e
        import re as _re
        heures = lambda v: bool(_re.fullmatch(r"\d\d:\d\d-\d\d:\d\d", v))
        def dossier(cle, titre):
            def choisir():
                d = Gtk.FileDialog(title=titre)
                def fin(d, r):
                    try: self.regler(**{cle: d.select_folder_finish(r).get_path()}); self.aller(self.page, False)
                    except Exception: pass
                d.select_folder(self.win, None, fin)
            h = boite(False, 6); h.append(bouton(os.path.basename(cfg.get(cle) or "") or "Choisir…", None, "fantome", rappel=choisir))
            if cfg.get(cle): h.append(bouton(None, "x", "plat", tip="Retirer", rappel=lambda: (self.regler(**{cle: ""}), self.aller(self.page, False))))
            return h
        # ---- barre
        V["barre"].append(reglage("move", "Épingler en glissant", "Glissez une appli du menu Démarrer sur la barre pour l'épingler ; glissez une icône pour la déplacer"))
        V["barre"].append(reglage("monitor", "Barre des autres écrans", None, droite=deroulant([("complete", "Complète"), ("reduite", "Applis ouvertes seulement")],
                                                                                   cfg.get("barre_secondaires", "complete"), lambda v: self.regler(barre_secondaires=v), 210)))
        V["barre"].append(reglage("eye-off", "Masquer la barre quand une fenêtre la touche", "Elle revient quand la souris approche du bord",
                         droite=interrupteur(cfg.get("barre_auto", False), lambda on: self.regler(barre_auto=on))))
        fl = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=5, column_spacing=6, row_spacing=6)
        masq = set(cfg.get("barre_droite_masquee") or [])
        for k, nom in (("etat", "Wi-Fi, son, batterie"), ("date", "Date"), ("heure", "Heure"), ("cloche", "Notifications")):
            tb = Gtk.ToggleButton(label=nom, active=k not in masq)
            tb.connect("toggled", lambda b, k=k: self.regler(barre_droite_masquee=sorted((set(self.cfg.get("barre_droite_masquee") or []) - {k}) if b.get_active() else (set(self.cfg.get("barre_droite_masquee") or []) | {k}))))
            fl.append(tb)
        V["barre"].append(reglage("panel-right", "Zone de droite", "Ce qui s'affiche à droite de la barre")); V["barre"].append(fl)
        V["barre"].append(reglage("clock", "Horloge", None, droite=deroulant([("24", "24 h"), ("24s", "24 h + secondes"), ("12", "12 h"), ("12s", "12 h + secondes")],
                         ("24" if cfg.get("horloge_24h", True) else "12") + ("s" if cfg.get("haut_secondes") else ""),
                         lambda v: self.regler(horloge_24h=v.startswith("24"), haut_secondes=v.endswith("s")), 170)))
        V["barre"].append(reglage("globe", "Deuxième fuseau horaire", "Sous l'heure, ex. America/New_York, Asia/Tokyo", droite=champ("horloge_fuseau2", "Europe/London", 200)))
        V["barre"].append(reglage("scaling", "Taille des icônes de la barre", None, droite=deroulant([("0", "Selon la taille de la barre"), ("24", "24 px"), ("28", "28 px"), ("32", "32 px"), ("40", "40 px"), ("48", "48 px")],
                         str(cfg.get("barre_icones_px") or 0), lambda v: self.regler(barre_icones_px=int(v)), 210)))
        # ---- bureau
        V["bureau"].append(reglage("layout-grid", "Icônes du bureau", None, droite=interrupteur(cfg.get("icones_bureau", True), lambda on: self.regler(icones_bureau=on))))
        V["bureau"].append(reglage("arrow-down-a-z", "Tri des icônes", None, droite=deroulant([("nom", "Nom"), ("date", "Date"), ("type", "Type")], cfg.get("bureau_tri", "nom"), lambda v: self.regler(bureau_tri=v), 150)))
        V["bureau"].append(reglage("scaling", "Taille des icônes", None, droite=deroulant([("petite", "Petites"), ("normale", "Normales"), ("grande", "Grandes")], cfg.get("bureau_taille", "normale"), lambda v: self.regler(bureau_taille=v), 150)))
        V["bureau"].append(reglage("layout-panel-left", "Widgets sur le bureau", "Horloge, météo, agenda, note, timecode", droite=bouton("Choisir…", None, "fantome", rappel=lambda: self.aller("widgets"))))
        # ---- fenêtres
        V["fenetres"].append(reglage("square-round-corner", "Coins des fenêtres", None, droite=deroulant([("", "Selon le thème"), ("0", "Droits"), ("4", "4 px"), ("8", "8 px"), ("12", "12 px")],
                         str(cfg.get("fen_arrondi") or ""), lambda v: self.regler(fen_arrondi=v), 160)))
        V["fenetres"].append(reglage("box", "Ombres", None, droite=deroulant([("", "Selon le thème"), ("aucune", "Aucune"), ("legere", "Légères"), ("marquee", "Marquées")], cfg.get("fen_ombres") or "", lambda v: self.regler(fen_ombres=v), 160)))
        V["fenetres"].append(reglage("app-window", "Boutons des fenêtres", None, droite=deroulant([("", "Selon le thème"), ("droite", "À droite"), ("droite-sans", "À droite, sans réduire"), ("gauche", "À gauche"), ("gauche-sans", "À gauche, sans réduire")],
                         cfg.get("fen_boutons") or "", lambda v: self.regler(fen_boutons=v), 220)))
        V["fenetres"].append(reglage("frame", "Bordure de la fenêtre active", None, droite=deroulant([("", "Selon le thème"), ("aucune", "Aucune"), ("fine", "Fine"), ("marquee", "Marquée")], cfg.get("fen_bordure") or "", lambda v: self.regler(fen_bordure=v), 160)))
        V["fenetres"].append(reglage("palette", "Bordure à la couleur d'accent", None, droite=interrupteur(cfg.get("fen_bordure_accent", True), lambda on: self.regler(fen_bordure_accent=on))))
        V["fenetres"].append(reglage("blend", "Fenêtres inactives transparentes", None, droite=deroulant([("100", "Non"), ("95", "Un peu (95 %)"), ("88", "Moyennement (88 %)"), ("80", "Nettement (80 %)")],
                         str(cfg.get("fen_transparence_inactives") or 100), lambda v: self.regler(fen_transparence_inactives=int(v)), 200)))
        V["fenetres"].append(reglage("layout-panel-top", "Grille d'ancrage", "Zones où poser les fenêtres (Super + Z)", droite=bouton("Régler…", None, "fantome", rappel=lambda: S.detacher(["xiii-ctl", "dispositions"]))))
        # ---- couleurs et texte
        from .modes import MODES
        am = dict(cfg.get("accent_modes") or {})
        for k, nom, ic, _d, _p in MODES:
            if k == "classique": continue
            b = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog(with_alpha=False)); rg = Gdk.RGBA(); rg.parse(am.get(k) or cfg.get("accent", "#f0b378")); b.set_rgba(rg)
            def chg(b, _p, k=k):
                x = b.get_rgba(); d = dict(self.cfg.get("accent_modes") or {}); d[k] = "#%02x%02x%02x" % (int(x.red * 255), int(x.green * 255), int(x.blue * 255)); self.regler(accent_modes=d)
            b.connect("notify::rgba", chg)
            h = boite(False, 6); h.append(b)
            if am.get(k): h.append(bouton(None, "x", "plat", tip="Accent général", rappel=lambda k=k: (self.regler(accent_modes={x: v for x, v in (self.cfg.get("accent_modes") or {}).items() if x != k}), self.aller(self.page, False))))
            V["theme"].append(reglage(ic, "Accent du mode " + nom, None, droite=h))
        V["theme"].append(reglage("sun-moon", "Thème Auto à heures fixes", "Clair entre ces heures, sombre le reste du temps ; vide = selon le soleil", droite=champ("theme_heures", "07:30-19:30", 150, heures)))
        V["theme"].append(reglage("contrast", "Contraste", None, droite=deroulant([("0", "Normal"), ("1", "Renforcé"), ("2", "Élevé")],
                         {False: "0", "moyen": "1", True: "2"}.get(cfg.get("contraste", False), "0"), lambda v: self.regler(contraste={"0": False, "1": "moyen", "2": True}[v]), 150)))
        V["texte"].append(reglage("terminal", "Police à chasse fixe", "Timecode, terminal, journaux", droite=deroulant([("", "IBM Plex Mono"), ("JetBrains Mono", "JetBrains Mono"), ("Noto Sans Mono", "Noto Sans Mono"), ("DejaVu Sans Mono", "DejaVu Sans Mono")],
                         cfg.get("police_mono") or "", lambda v: self.regler(police_mono=v), 190)))
        V["texte"].append(reglage("rows-3", "Espacement des menus", None, droite=deroulant([("compact", "Compact"), ("normal", "Normal"), ("aere", "Aéré")], cfg.get("densite", "normal"), lambda v: self.regler(densite=v), 150)))
        V["theme"].append(reglage("moon-star", "Lumière nocturne programmée", "Plus chaude entre ces heures, ex. 21:00-07:00 ; vide = à la main", droite=champ("nocturne_heures", "21:00-07:00", 150, heures)))
        V["theme"].append(reglage("thermometer", "Intensité", None, droite=deroulant([("5000", "Légère"), ("4000", "Moyenne"), ("3200", "Forte"), ("2600", "Très forte")],
                         str(cfg.get("nocturne_temp", 4000)), lambda v: self.regler(nocturne_temp=int(v)), 150)))
        # ---- menu et panneaux
        V["menu"].append(reglage("layout-grid", "Menu Démarrer", None, droite=deroulant([("epingles", "Épinglés seuls"), ("recents", "Épinglés + récents"), ("categories", "Par catégories")],
                         "categories" if cfg.get("menu_vue") == "categories" else ("recents" if cfg.get("menu_recommandes", True) else "epingles"),
                         lambda v: self.regler(menu_vue="categories" if v == "categories" else "epingles", menu_recommandes=v != "epingles"), 200)))
        V["menu"].append(reglage("columns-3", "Colonnes d'applis", None, droite=deroulant([("0", "Selon la taille"), ("4", "4"), ("5", "5"), ("6", "6"), ("7", "7"), ("8", "8")],
                         str(cfg.get("menu_colonnes") or 0), lambda v: self.regler(menu_colonnes=int(v)), 160)))
        V["menu"].append(reglage("rows-3", "Lignes d'applis épinglées", None, droite=deroulant([("0", "Toutes"), ("2", "2"), ("3", "3"), ("4", "4")], str(cfg.get("menu_lignes") or 0), lambda v: self.regler(menu_lignes=int(v)), 160)))
        from .panneaux import TUILES_RAPIDES
        ordre = [x for x in (cfg.get("centre_ordre") or []) if x in TUILES_RAPIDES] + [x for x in TUILES_RAPIDES if x not in (cfg.get("centre_ordre") or [])]
        V["notifs"].append(reglage("arrow-up-down", "Ordre des réglages rapides", "Flèches pour monter ou descendre une tuile"))
        lb = boite(True, 2)
        for i, n in enumerate(ordre):
            r = boite(False, 6, "reglage"); r.append(label(n, hexpand=True, xalign=0))
            def bouger(d, i=i):
                L = list(ordre); j = i + d
                if 0 <= j < len(L): L[i], L[j] = L[j], L[i]; self.regler(centre_ordre=L); self.aller(self.page, False)
            r.append(bouton(None, "chevron-up", "plat", tip="Monter", rappel=lambda b=bouger: b(-1))); r.append(bouton(None, "chevron-down", "plat", tip="Descendre", rappel=lambda b=bouger: b(1)))
            lb.append(r)
        V["notifs"].append(lb)
        V["notifs"].append(reglage("bell", "Position des notifications", None, droite=deroulant([("bas-droite", "En bas à droite"), ("haut-droite", "En haut à droite"), ("haut-centre", "En haut au centre")],
                         cfg.get("notif_position", "bas-droite"), lambda v: self.regler(notif_position=v), 200)))
        V["notifs"].append(reglage("timer", "Durée des notifications", None, droite=deroulant([("3", "3 s"), ("6", "6 s"), ("10", "10 s"), ("20", "20 s")], str(cfg.get("notif_duree", 6)), lambda v: self.regler(notif_duree=int(v)), 150)))
        # ---- connexion et verrouillage
        V["connexion"].append(reglage("user", "Photo et fond du compte", "Chaque compte a les siens sur l'écran de connexion", droite=bouton("Compte…", None, "fantome", rappel=lambda: self.aller("compte"))))
        V["connexion"].append(reglage("message-square", "Message sur l'écran verrouillé", "Ex. « Si trouvé : 06 12 34 56 78 »", droite=champ("connexion_message", "Message", 240)))
        V["connexion"].append(reglage("images", "Diaporama", "Les photos d'un dossier défilent en fond (12 au plus)", droite=dossier("connexion_diaporama", "Dossier du diaporama")))
        # ---- profils et export
        P = dict(cfg.get("profils_perso") or {})
        for nom in sorted(P):
            h = boite(False, 6)
            h.append(bouton("Appliquer", None, "fantome", rappel=lambda nom=nom: (self.regler(**{k: v for k, v in P[nom].items() if k in config.CLES_PERSO}), self.toast("Profil « %s » appliqué" % nom), self.aller(self.page, False))))
            h.append(bouton(None, "trash-2", "plat", tip="Supprimer", rappel=lambda nom=nom: (self.regler(profils_perso={k: v for k, v in P.items() if k != nom}), self.aller(self.page, False))))
            V["profils"].append(reglage("bookmark", nom, None, droite=h))
        e = Gtk.Entry(placeholder_text="Nom, ex. Régie, Bureau, Présentation"); e.set_size_request(240, -1)
        def garder(*_):
            n = e.get_text().strip()
            if not n: return
            P[n] = {k: self.cfg.get(k) for k in config.CLES_PERSO}; self.regler(profils_perso=P); self.toast("Profil « %s » enregistré" % n); self.aller(self.page, False)
        e.connect("activate", garder)
        h = boite(False, 6); h.append(e); h.append(bouton("Enregistrer", None, "fantome", rappel=garder))
        V["profils"].append(reglage("bookmark-plus", "Enregistrer l'apparence actuelle", None, droite=h))
        def exporter():
            d = Gtk.FileDialog(title="Exporter la personnalisation", initial_name="personnalisation-XIII.json")
            def fin(d, r):
                try:
                    import json; f = d.save_finish(r).get_path()
                    json.dump({"os_xiii_personnalisation": 1, "reglages": {k: self.cfg.get(k) for k in config.CLES_PERSO}, "profils": self.cfg.get("profils_perso") or {}}, open(f, "w"), ensure_ascii=False, indent=1)
                    self.toast("Exporté : " + os.path.basename(f))
                except Exception: pass
            d.save(self.win, None, fin)
        def importer():
            d = Gtk.FileDialog(title="Importer une personnalisation")
            def fin(d, r):
                try:
                    import json; x = json.load(open(d.open_finish(r).get_path()))
                    if not x.get("os_xiii_personnalisation"): self.toast("Ce fichier n'est pas une personnalisation OS XIII"); return
                    kw = {k: v for k, v in x.get("reglages", {}).items() if k in config.CLES_PERSO}
                    kw["profils_perso"] = dict(self.cfg.get("profils_perso") or {}, **x.get("profils", {})); self.regler(**kw)
                    self.toast("Personnalisation importée"); self.aller(self.page, False)
                except Exception: self.toast("Import impossible")
            d.open(self.win, None, fin)
        h = boite(False, 6); h.append(bouton("Exporter…", "download", "fantome", rappel=exporter)); h.append(bouton("Importer…", "upload", "fantome", rappel=importer))
        V["profils"].append(reglage("file-json", "Exporter ou importer", "Toute l'apparence dans un fichier, pour la retrouver sur un autre PC", droite=h))

        self.galerie(V["barre"], "Barre des tâches", self.BARRES, cfg.get("barre_modele", ""), lambda k: self.regler(barre_modele=k, **self.PRESETS_BARRE.get(k, {})), "panel-bottom")
        V["barre"].append(reglage("timer", "Timecode dans la barre", "Heure à l'image près et pastille rouge pendant un enregistrement, quelle que soit la barre",
                         droite=interrupteur(cfg.get("barre_studio", False), lambda on: self.regler(barre_studio=on))))
        self.galerie(V["modes"], "Modes Production, Fiction, Multicam et Création", MO.AFFICHAGES, cfg.get("modes_affichage", "colonnes"), lambda k: self.regler(modes_affichage=k), "layout-dashboard")
        self.galerie(V["fenetres"], "Alt + Tab", AltTab.STYLES, cfg.get("alttab_style", "vignettes"), lambda k: self.regler(alttab_style=k), "app-window")
        self.galerie(V["menu"], "Alt + Espace (recherche)", LA.STYLES, cfg.get("lanceur_style", "centre"), lambda k: self.regler(lanceur_style=k), "search")
        V["menu"].append(reglage("rows-3", "Résultats rangés par sections", "Applications, Paramètres, Fichiers, Calcul, Commandes séparés",
                         droite=interrupteur(cfg.get("lanceur_sections", False), lambda on: self.regler(lanceur_sections=on))))
        CX = [("epure", "Épuré", "Heure fine en grand, fond flouté, compte en bas"), ("partage", "Partagé", "La photo à gauche, la connexion sur un panneau à droite"), ("multi", "Plusieurs comptes", "Les comptes en ligne en bas"),
              ("regie", "Régie", "Heure à la seconde, météo et rendez-vous, connexion à droite"), ("xiii", "XIII", "L'écran d'origine")]
        self.galerie(V["connexion"], "Écran de connexion", CX, cfg.get("connexion_modele", "xiii"), lambda k: self.regler(connexion_modele=k), "log-in")
        V["connexion"].append(reglage("log-in", "Appliquer à l'écran de connexion", "Mot de passe administrateur ; visible au prochain démarrage",
                         droite=bouton("Appliquer", None, "fantome", rappel=lambda: S.en_fond(theme.appliquer_connexion, lambda ok: self.toast("Écran de connexion mis à jour" if ok is True else "Annulé"), dict(self.cfg)))))
        for f in sorted(os.listdir(os.path.expanduser("~/.local/share/applications"))) if os.path.isdir(os.path.expanduser("~/.local/share/applications")) else []:
            if f.startswith("xiii-site-"):
                try: nom = next(l[5:].strip() for l in open(os.path.expanduser("~/.local/share/applications/" + f)) if l.startswith("Name="))
                except Exception: nom = f
                V["sites"].append(reglage("globe", nom, None, droite=bouton("Retirer", None, "fantome", rappel=lambda f=f: (subprocess.run(["xiii-site", "--retirer", f]), self.aller(self.page, False)))))
        V["sites"].append(reglage("pin", "Épingler un site web", "Il s'ouvre dans sa fenêtre, avec son icône et ses notifications dans la barre",
                         droite=bouton("Épingler…", None, "fantome", rappel=lambda: subprocess.Popen(["xiii-ctl", "epingler-site"]))))
        V["theme"].append(reglage("pipette", "Couleur d'accent tirée du fond d'écran", "Comme Windows 11 et Android ; suit chaque changement de fond",
                         droite=interrupteur(cfg.get("accent_fond", False), lambda on: self.regler(accent_fond=on))))
        V["theme"].append(reglage("droplets", "Matière Mica", "Barre et panneaux teintés par le fond d'écran flouté", droite=interrupteur(cfg.get("flou_panneaux", False), lambda on: self.regler(flou_panneaux=on))))
        V["texte"].append(reglage("shapes", "Icônes", "XIII, Fluent (Windows 11) ou Papirus ; les icônes XIII complètent celles qui manquent",
                         droite=deroulant([("xiii", "XIII"), ("fluent", "Fluent"), ("papirus", "Papirus")], cfg.get("icones_style", "xiii"), lambda v: self.regler(icones_style=v), 160)))
        def curseur(v):
            self.regler(curseur_style=v)
            if v == "bibata" and not any(os.path.isdir(d + "/Bibata-Modern-Classic") for d in ("/usr/share/icons", os.path.expanduser("~/.local/share/icons"))):
                S.en_fond(lambda: subprocess.run(["pkexec", "apt-get", "install", "-y", "bibata-cursor-theme"]).returncode,
                          lambda r: (self.regler(curseur_style="bibata"), self.toast("Curseurs Bibata installés")) if r == 0 else self.toast("Curseurs Bibata non installés"))
        V["texte"].append(reglage("mouse-pointer-2", "Curseurs", "XIII, Fluent ou Bibata (nets en 4K)",
                         droite=deroulant([("xiii", "XIII"), ("fluent", "Fluent"), ("bibata", "Bibata")], cfg.get("curseur_style", "xiii"), curseur, 160)))
        V["texte"].append(reglage("type", "Police de l'interface", "Inter, IBM Plex Sans ou Noto Sans",
                         droite=deroulant([("IBM Plex Sans", "IBM Plex Sans"), ("Inter", "Inter"), ("Noto Sans", "Noto Sans")], cfg.get("police", "IBM Plex Sans"), lambda v: self.regler(police=v), 180)))
        V["texte"].append(reglage("a-large-small", "Taille du texte", None, droite=deroulant([("0.9", "Petite"), ("1.0", "Normale"), ("1.15", "Grande")], str(cfg.get("taille_texte", 1.0)),
                                                                                    lambda v: self.regler(taille_texte=float(v)), 160)))
        V["texte"].append(reglage("wand-sparkles", "Animations calmes", "Durées de 150 à 250 ms, mouvement amorti ; « Animations » coupé = aucune animation",
                         droite=interrupteur(cfg.get("animations_douces", False), lambda on: self.regler(animations_douces=on))))
        V["texte"].append(reglage("volume-1", "Sons système feutrés", "Plus bas et plus doux", droite=interrupteur(cfg.get("sons_feutres", False), lambda on: self.regler(sons_feutres=on))))
        from .panneaux import TUILES_RAPIDES
        cach = set(cfg.get("centre_masquees") or [])
        V["notifs"].append(label("Réglages rapides affichés", "petit", "attenue", "volet-sous-titre", xalign=0))
        fl = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=4, column_spacing=6, row_spacing=6)
        for n in TUILES_RAPIDES:
            tb = Gtk.ToggleButton(label=n, active=n not in cach)
            tb.connect("toggled", lambda b, n=n: self.regler(centre_masquees=sorted((set(self.cfg.get("centre_masquees") or []) - {n}) if b.get_active() else (set(self.cfg.get("centre_masquees") or []) | {n}))))
            fl.append(tb)
        V["notifs"].append(fl)
        V["notifs"].append(info("Glisser une notification sur le côté l'efface ; elles sont regroupées par appli. Fonds sobres XIII : Paramètres › Fond d'écran."))


    def p_theme(self, c, cle):
        cfg = self.cfg; p = theme.palette(cfg)
        c.append(groupe_titre("Thème"))
        c.append(label("Les mêmes thèmes que la Suite XIII : un choix s'applique aux applications, aux fenêtres, au terminal, au fond d'écran et au verrouillage.", "attenue", wrap=True))
        g = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=4, min_children_per_line=2, column_spacing=10, row_spacing=10, homogeneous=True)
        for k, n, d in theme.THEMES:
            b = Gtk.Button(); b.add_css_class("vignette"); b.set_tooltip_text(d)
            if cfg["theme"] == k: b.add_css_class("sel")
            v = boite(True, 4)
            v.append(apercu_theme(k, cfg["accent"], cfg))
            v.append(label(n, "gras", xalign=0.5))
            b.set_child(v); b.connect("clicked", lambda _b, k=k: self.regler(theme=k)); g.append(b)
        c.append(g)
        c.append(info(dict((k, d) for k, _, d in theme.THEMES).get(cfg["theme"], "") + ("" if not theme.SKINS.get(cfg["theme"], {}).get("acc") else " — ce thème impose sa couleur d'accent.")))
        im = theme.imitation(cfg)
        if im:
            c.append(reglage("sun-moon", "Apparence", "Mode clair ou sombre, comme dans " + ("Windows 11" if im == "onze" else "macOS") + " ; Auto suit le lever et le coucher du soleil",
                             droite=deroulant([("clair", "Clair"), ("sombre", "Sombre"), ("auto", "Auto")], cfg.get("imitation_apparence", "clair"), lambda v: self.regler(imitation_apparence=v), 160)))
            from . import imitation as IMIT
            ic = IMIT.icones(im, not p["clair"]); cu = IMIT.curseur(im)
            c.append(info(("Barre des tâches centrée, menu Démarrer, réglages rapides en bas à droite, fenêtres à boutons larges. " if im == "onze" else
                           "Barre des menus (Fichier, Édition… envoient les raccourcis à l'appli active), Dock, Launchpad (Super), Spotlight (Super + Espace), pastilles de fenêtre à gauche. ")
                          + "Icônes : %s · curseur : %s · police : %s. " % (ic or "XIII", cu or "XIII", "Selawik" if im == "onze" else "Inter")
                          + "Revenir à un thème XIII rend votre barre des tâches d'avant. Le nouveau curseur s'applique à la prochaine session."))
        # ---- thème perso
        c.append(groupe_titre("Thème perso"))
        tp = dict(cfg.get("theme_perso") or theme.DEPARTS[0])
        def maj(**kw):
            n = dict(tp); n.update(kw); self.regler(theme_perso=n, theme="perso")
        dep = boite(False, 6, "reglage"); dep.append(label("Départs", "reglage-titre", hexpand=True))
        for d_ in theme.DEPARTS:
            dep.append(bouton(d_["name"], None, "fantome", taille=12, rappel=lambda d_=d_: self.regler(theme_perso=dict(d_), theme="perso")))
        c.append(dep)
        def btn_couleur(cle_, titre, sous):
            dlg = Gtk.ColorDialog(with_alpha=False); cb = Gtk.ColorDialogButton(dialog=dlg)
            rg = Gdk.RGBA(); rg.parse(tp.get(cle_, "#888888")); cb.set_rgba(rg)
            def chg(btn, _p):
                x = btn.get_rgba(); hx = "#%02x%02x%02x" % (int(x.red * 255), int(x.green * 255), int(x.blue * 255))
                if hx != tp.get(cle_): maj(**{cle_: hx})
            cb.connect("notify::rgba", chg)
            c.append(reglage("palette", titre, sous, droite=cb))
        btn_couleur("bg", "Fond", "Fond des fenêtres et du bureau")
        btn_couleur("panel", "Panneaux", "Barres, menus, cartes (les teintes secondaires se déduisent)")
        btn_couleur("text", "Texte", "Le texte atténué et les bordures se déduisent")
        btn_couleur("accent", "Accent", "Actions principales, sélection, repères")
        c.append(reglage("square", "Arrondis", "", droite=deroulant([("s", "Petits"), ("m", "Moyens"), ("l", "Grands")], tp.get("radius", "m"), lambda v: maj(radius=v), 160)))
        c.append(reglage("layers", "Ombres", "", droite=deroulant([("s", "Discrètes"), ("m", "Normales"), ("l", "Profondes")], tp.get("shadow", "m"), lambda v: maj(shadow=v), 160)))
        sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 0.6, 0.02); sc.set_value(float(tp.get("glass", 0) or 0)); sc.set_size_request(220, -1)
        sc.connect("value-changed", lambda s: GLib.timeout_add(350, lambda v=s.get_value(): (maj(glass=round(v, 2)) if abs(v - sc.get_value()) < 1e-6 else None, False)[1]))
        c.append(reglage("droplet", "Transparence", "0 = opaque ; au-delà : verre (glassglow)", droite=sc))
        ie = boite(False, 8, "reglage"); ie.append(label("Fichier .xiii-theme.json (compatible avec la Suite XIII)", "reglage-titre", hexpand=True))
        ie.append(bouton("Importer…", None, "fantome", rappel=self.importer_theme)); ie.append(bouton("Exporter…", None, "fantome", rappel=lambda: self.exporter_theme(tp)))
        c.append(ie)
        # ---- accent
        c.append(groupe_titre("Couleur d'accent"))
        r = boite(False, 8, "reglage")
        fl = Gtk.FlowBox(max_children_per_line=14, selection_mode=Gtk.SelectionMode.NONE, column_spacing=6, row_spacing=6, hexpand=True)
        for n, hx in theme.ACCENTS:
            b = Gtk.Button(); b.add_css_class("pastille")
            if hx.lower() == cfg["accent"].lower(): b.add_css_class("sel")
            pr = Gtk.CssProvider(); pr.load_from_string("button { background: %s; }" % hx)
            b.get_style_context().add_provider(pr, 900); b.set_tooltip_text(n)
            b.connect("clicked", lambda _b, hx=hx: self.regler(accent=hx, accent_auto=False)); fl.append(b)
        r.append(fl); c.append(r)
        dlg = Gtk.ColorDialog(with_alpha=False); cb = Gtk.ColorDialogButton(dialog=dlg)
        rg = Gdk.RGBA(); rg.parse(cfg["accent"]); cb.set_rgba(rg)
        def couleur(btn, _p):
            x = btn.get_rgba(); hx = "#%02x%02x%02x" % (int(x.red * 255), int(x.green * 255), int(x.blue * 255))
            if hx != self.cfg["accent"]: self.regler(accent=hx, accent_auto=False)
        cb.connect("notify::rgba", couleur)
        c.append(reglage("palette", "Couleur personnalisée", "Choisissez n'importe quelle couleur", droite=cb))
        c.append(reglage("swatch-book", "Changer le logo d'une application", "Plusieurs milliers d'icônes libres (Lucide, Tabler, Phosphor), couleur, trait et fond, ou une image",
                         droite=bouton("Ouvrir Icônes XIII", None, "fantome", rappel=lambda: S.detacher("xiii-icones"))))
        c.append(reglage("shapes", "Icônes XIII pour les logiciels tiers", "130 logos d'applis redessinés au trait XIII ; désactivez pour les logos d'origine",
                         droite=interrupteur(cfg.get("icones_tierces", True), lambda on: self.regler(icones_tierces=on))))
        c.append(reglage("pipette", "Assortir l'accent au fond d'écran", "L'accent prend la couleur dominante du fond d'écran, toujours lisible",
                         droite=interrupteur(cfg.get("accent_auto", False), lambda on: self.regler(accent_auto=on))))
        # ---- effets, typographie
        c.append(groupe_titre("Effets et typographie"))
        c.append(reglage("sparkles", "Effets de transparence (glassglow)", "Verre teinté, lueur ambre, action principale en pilule lumineuse",
                         droite=interrupteur(cfg["transparence"], lambda on: self.regler(transparence=on))))
        c.append(reglage("wand-sparkles", "Animations", "Ouverture des menus et panneaux, indicateur glissant de la barre des tâches", droite=interrupteur(cfg["animations"], lambda on: self.regler(animations=on))))
        c.append(reglage("app-window", "Animer les fenêtres", "Les fenêtres s'ouvrent depuis leur icône et y retournent",
                         droite=interrupteur(cfg.get("animations_fenetres", True), lambda on: self.regler(animations_fenetres=on))))
        c.append(reglage("droplets", "Flou derrière la barre et les panneaux (effet Mica)", "Le fond d'écran flouté transparaît sous la barre des tâches, la barre du haut et les panneaux, comme Windows 11. "
                         "Désactivé par défaut et sans effet en mode léger (vieux PC)", droite=interrupteur(cfg.get("flou_panneaux", False), lambda on: self.regler(flou_panneaux=on))))
        c.append(reglage("rows-3" if os.path.exists(theme.LUCIDE + "/rows-3.svg") else "list", "Densité", "Espacement des listes et réglages",
                         droite=deroulant([("compact", "Compacte"), ("normal", "Normale"), ("aere", "Aérée")], cfg.get("densite", "normal"), lambda v: self.regler(densite=v), 160)))
        c.append(reglage("type", "Taille et police du texte", "Space Grotesk pour les titres, IBM Plex pour le texte", clic=lambda: self.aller("texte")))
        c.append(groupe_titre("Partout"))
        c.append(reglage("log-in", "Écran de connexion et démarrage", "Aussi sur l'écran de connexion et au démarrage (mot de passe administrateur)",
                         droite=bouton("Appliquer", None, "pilule", rappel=lambda: S.en_fond(theme.appliquer_connexion, lambda ok: self.toast("Écran de connexion et démarrage mis à jour" if ok is True else "Annulé"), dict(self.cfg)))))
        anim = S.out(["plymouth-set-default-theme"]) or "xiii"
        c.append(reglage("clapperboard", "Animation de démarrage", "Appliquée : " + A.nom_lisible(anim), clic=lambda: self.aller("demarrage"),
                         droite=bouton("Aperçu", "play", "fantome", rappel=lambda: A.fenetre_apercu(self.win, A.nom_lisible(anim), theme=anim))))

    def importer_theme(self):
        d = Gtk.FileDialog(title="Importer un thème (.xiii-theme.json)")
        def fini(dlg, res):
            try:
                o = json.load(open(dlg.open_finish(res).get_path(), encoding="utf-8"))
                th = o.get("theme") if isinstance(o, dict) and o.get("format") == "xiii-theme" else o
                if not all(k in th for k in ("bg", "panel", "text", "accent")): raise ValueError
                self.regler(theme_perso={k: th[k] for k in ("name", "bg", "panel", "text", "accent", "radius", "shadow", "glass") if k in th}, theme="perso")
                self.toast("Thème « %s » importé" % th.get("name", "perso"))
            except GLib.Error:
                pass
            except Exception:
                self.toast("Ce fichier n'est pas un thème XIII")
        d.open(self.win, None, fini)

    def exporter_theme(self, tp):
        nom = re.sub(r"[^\w\- ]+", "", tp.get("name") or "theme") or "theme"
        d = Gtk.FileDialog(title="Exporter le thème", initial_name=nom + ".xiii-theme.json")
        def fini(dlg, res):
            try: f = dlg.save_finish(res)
            except GLib.Error: return
            json.dump({"format": "xiii-theme", "version": 1, "theme": tp}, open(f.get_path(), "w"), ensure_ascii=False, indent=2)
            self.toast("Thème exporté — importable dans la Suite XIII (Réglages › Affichage › Thème perso)")
        d.save(self.win, None, fini)

    def p_fond(self, c, cle):
        cfg = self.cfg
        video = cfg["fond"].lower().endswith((".mp4", ".webm", ".mkv", ".mov", ".m4v"))
        if video:
            m = Gtk.MediaFile.new_for_filename(cfg["fond"]); m.set_loop(True); m.set_muted(True); m.play()
            pic = Gtk.Picture.new_for_paintable(m); pic.set_size_request(640, 260); pic.set_content_fit(Gtk.ContentFit.COVER)
        else:
            pic = vignette(cfg["fond"], 640, 260)
        f = Gtk.Frame(); f.set_child(pic); c.append(f)
        c.append(reglage("orbit" if os.path.exists(theme.LUCIDE + "/orbit.svg") else "image", "Choisir en anneau", "Les fonds tournent autour d'un grand aperçu, en plein écran (flèches, molette, Entrée)",
                         droite=bouton("Ouvrir", None, "pilule", rappel=lambda: S.detacher("xiii-fonds"))))
        c.append(groupe_titre("Images récentes et fonds XIII"))
        fl = Gtk.FlowBox(max_children_per_line=5, min_children_per_line=3, selection_mode=Gtk.SelectionMode.NONE, column_spacing=8, row_spacing=8, homogeneous=True)
        for p in sorted(glob.glob(config.FONDS + "/*.png") + glob.glob(config.FONDS + "/*.jpg")) + sorted(glob.glob(FONDS_PERSO + "/*")):
            if "connexion" in p: continue
            b = Gtk.Button(); b.add_css_class("vignette")
            if p == cfg["fond"]: b.add_css_class("sel")
            im = vignette(p, 160, 90)
            b.set_child(im); b.set_tooltip_text(os.path.basename(p)); b.connect("clicked", lambda _b, p=p: self.regler(fond=p)); fl.append(b)
        c.append(fl)
        c.append(reglage("image", "Choisir une photo", "JPG, PNG, WebP…", droite=bouton("Parcourir les photos", None, "pilule", rappel=lambda: self.choisir_image("fond"))))
        c.append(groupe_titre("Fond dynamique"))
        from . import fonds_dynamiques as FD
        th = cfg.get("fond_dynamique") or ""
        c.append(reglage("sunrise" if os.path.exists(theme.LUCIDE + "/sunrise.svg") else "sun", "Fond qui suit le soleil",
                         "Le même paysage à l'aube, le jour, au crépuscule et la nuit, selon le lever et le coucher du soleil à %s" % (cfg.get("meteo_ville") or "votre ville"),
                         droite=deroulant([("", "Désactivé")] + list(FD.THEMES.items()), th, lambda v: self.regler(fond_dynamique=v), 180)))
        if th:
            fl2 = Gtk.FlowBox(max_children_per_line=4, min_children_per_line=4, selection_mode=Gtk.SelectionMode.NONE, column_spacing=8, homogeneous=True)
            actuelle = FD.phase(lat=cfg.get("meteo_lat", 48.85), lon=cfg.get("meteo_lon", 2.35))
            for ph in FD.PHASES:
                v = boite(True, 4); im = Gtk.Picture(); im.set_size_request(150, 84); im.set_content_fit(Gtk.ContentFit.COVER); v.append(im)
                v.append(label(FD.NOMS[ph] + ("  ● maintenant" if ph == actuelle else ""), "petit", "accent" if ph == actuelle else "attenue", xalign=.5)); fl2.append(v)
                S.en_fond(lambda ph=ph: FD.image(ph, th), lambda f, im=im: im.set_filename(f) if isinstance(f, str) else None)
            c.append(fl2)
            lev, cou = FD.soleil(datetime.date.today(), cfg.get("meteo_lat", 48.85), cfg.get("meteo_lon", 2.35))
            if lev is not None:
                c.append(info("Aujourd'hui : lever vers %dh%02d, coucher vers %dh%02d. La ville se règle dans Widgets › Météo." % (int(lev), int(lev % 1 * 60), int(cou), int(cou % 1 * 60))))
        c.append(groupe_titre("Animation"))
        leger = theme._leger()
        c.append(reglage("wind", "Fond animé", ("L'image dérive très lentement sous une lueur de l'accent. " +
                         ("Déconseillé sur ce PC (rendu sans carte 3D) : " if leger else "") + "En pause sur batterie et en mode Tournage."),
                         droite=interrupteur(cfg.get("fond_anime", False), lambda on: self.regler(fond_anime=on))))
        c.append(reglage("clapperboard", "Vidéo en fond d'écran", "Une boucle vidéo (MP4, WebM…) sans le son ; en pause sur batterie",
                         droite=bouton("Choisir une vidéo", None, "fantome", rappel=lambda: self.choisir_image("fond", video=True))))
        c.append(reglage("sparkles", "Fond assorti au thème", "Fond du thème « %s », lueur de l'accent, logo XIII en filigrane — suit les changements de thème" % theme.NOMS_THEMES.get(cfg["theme"], cfg["theme"]),
                         droite=bouton("Utiliser", None, "fantome", rappel=lambda: S.en_fond(theme.fond_theme, lambda f: self.regler(fond=f) if isinstance(f, str) else None, dict(self.cfg)))))
        if not video: c.append(reglage("move-horizontal", "Ajustement", "", droite=deroulant([("fill", "Remplir"), ("fit", "Ajuster"), ("stretch", "Étirer"), ("center", "Centrer"), ("tile", "Mosaïque")],
                                                                                cfg["fond_mode"], lambda v: self.regler(fond_mode=v))))

    def choisir_image(self, cle, video=False):
        d = Gtk.FileDialog(title="Choisir une vidéo" if video else "Choisir une image")
        ff = Gtk.FileFilter(); ff.set_name("Vidéos" if video else "Images"); ff.add_mime_type("video/*" if video else "image/*")
        st = Gio.ListStore.new(Gtk.FileFilter); st.append(ff); d.set_filters(st)
        def fini(dlg, res):
            try: f = dlg.open_finish(res)
            except Exception: return
            os.makedirs(FONDS_PERSO, exist_ok=True)
            dest = os.path.join(FONDS_PERSO, os.path.basename(f.get_path()))
            try: shutil.copy(f.get_path(), dest)
            except Exception: dest = f.get_path()
            self.regler(**{cle: dest})
        d.open(self.win, None, fini)

    def p_verrou(self, c, cle):
        cfg = self.cfg
        pic = vignette(cfg["verrou_fond"], 640, 220)
        f = Gtk.Frame(); f.set_child(pic); c.append(f)
        c.append(reglage("image", "Image de l'écran de verrouillage", "", droite=bouton("Parcourir", None, "pilule", rappel=lambda: self.choisir_image("verrou_fond"))))
        c.append(reglage("image", "Utiliser le fond d'écran actuel", "", droite=bouton("Utiliser", None, "fantome", rappel=lambda: self.regler(verrou_fond=cfg["fond"]))))
        c.append(reglage("timer", "Verrouillage automatique", "Délai et options", clic=lambda: self.aller("alimentation")))
        c.append(reglage("lock", "Verrouiller maintenant", "Super + L", droite=bouton("Verrouiller", None, "fantome", rappel=lambda: S.detacher("xiii-verrou"))))
        c.append(groupe_titre("Widgets sur l'écran verrouillé"))
        dispo = bool(glob.glob("/usr/lib/xiii/gtk4ls/lib/libgtk4-layer-shell.so.*"))
        c.append(reglage("layout-dashboard", "Écran verrouillé XIII", "Horloge, date et widgets ci-dessous" if dispo else "Indisponible sur ce PC : écran verrouillé classique",
                         droite=interrupteur(cfg.get("verrou_xiii", True) and dispo, lambda v: self.regler(verrou_xiii=v))))
        from .verrou import WIDGETS as VW
        choix = cfg.get("verrou_widgets", [k for k, _ in VW])
        for k, nom in VW:
            c.append(reglage({"meteo": "cloud-sun", "agenda": "calendar-clock", "batterie": "battery-medium", "media": "music"}[k], nom, None,
                             droite=interrupteur(k in choix, lambda v, k=k: self.regler(verrou_widgets=[x for x, _ in VW if (x == k and v) or (x != k and x in cfg.get("verrou_widgets", [y for y, _ in VW]))]))))
        # ---- écran de connexion (au démarrage, avant d'ouvrir la session)
        c.append(groupe_titre("Écran de connexion"))
        av = cfg.get("connexion_avatar")
        r = reglage("circle-user-round", "Photo de profil", "Affichée en rond au-dessus du mot de passe",
                    droite=bouton("Choisir…", None, "fantome", rappel=lambda: self.choisir_image("connexion_avatar")))
        if av and os.path.exists(av):
            im = vignette(av, 44, 44); im.add_css_class("avatar-rond"); im.set_overflow(Gtk.Overflow.HIDDEN); r.prepend(im)
        c.append(r)
        c.append(reglage("image", "Image de fond", os.path.basename(cfg.get("connexion_fond") or "") or "Fond d'écran du bureau (ou fond XIII du thème)",
                         droite=bouton("Choisir…", None, "fantome", rappel=lambda: self.choisir_image("connexion_fond"))))
        c.append(reglage("droplets", "Fond flouté", "Image adoucie pour mettre le formulaire en valeur",
                         droite=interrupteur(cfg.get("connexion_flou", False), lambda on: self.regler(connexion_flou=on))))
        c.append(reglage("align-horizontal-justify-center", "Position du formulaire", "",
                         droite=deroulant([("gauche", "À gauche"), ("centre", "Au centre"), ("droite", "À droite")], cfg.get("connexion_position", "centre"), lambda v: self.regler(connexion_position=v))))
        c.append(reglage("clock", "Horloge", "",
                         droite=deroulant([("%H:%M  ·  %a %d %b", "14:30 · dim. 22 nov."), ("%H:%M", "14:30"), ("%H:%M:%S", "14:30:05"), ("%A %d %B  ·  %H:%M", "dimanche 22 novembre · 14:30")],
                                          cfg.get("connexion_horloge", "%H:%M  ·  %a %d %b"), lambda v: self.regler(connexion_horloge=v), 260)))
        c.append(reglage("log-in", "Appliquer à l'écran de connexion", "Mot de passe administrateur ; visible au prochain démarrage",
                         droite=bouton("Appliquer", None, "pilule", rappel=lambda: S.en_fond(theme.appliquer_connexion, lambda ok: self.toast("Écran de connexion mis à jour" if ok is True else "Annulé"), dict(self.cfg)))))

    def p_barre(self, c, cle):
        cfg = self.cfg
        c.append(groupe_titre("Position et forme"))
        c.append(reglage("move", "Position", "Bord de l'écran où se trouve la barre des tâches",
                         droite=deroulant([("bas", "En bas"), ("haut", "En haut"), ("gauche", "À gauche"), ("droite", "À droite")], cfg.get("barre_position", "bas"), lambda v: self.regler(barre_position=v), 180)))
        forme = "sans" if cfg.get("barre_masquee") else cfg.get("barre_forme", "classique")
        def chg_forme(v):
            if v == "sans": self.regler(barre_masquee=True, haut_applis=True)
            else: self.regler(barre_forme=v, barre_masquee=False)
        c.append(reglage("panel-bottom", "Forme", "Classique, Flottante, Dock, Île dynamique ou Sans barre",
                         droite=deroulant([("classique", "Classique"), ("flottante", "Flottante"), ("pilule", "Pilule"), ("dock", "Dock"), ("ile", "Île dynamique"), ("sans", "Sans barre")], forme, chg_forme, 180)))
        if cfg.get("barre_forme") == "dock" and not cfg.get("barre_masquee"):
            c.append(reglage("eye", "Dock : se cacher tout seul", "Il apparaît quand la souris touche le bord de l'écran",
                             droite=interrupteur(cfg.get("dock_masquage", True), lambda on: self.regler(dock_masquage=on))))
            c.append(reglage("zoom-in", "Dock : grossir les icônes au survol", "", droite=interrupteur(cfg.get("dock_grossissement", True), lambda on: self.regler(dock_grossissement=on))))
            c.append(reglage("arrow-up-from-line", "Dock : rebond au lancement", "L'icône sautille jusqu'à l'ouverture de la fenêtre",
                             droite=interrupteur(cfg.get("dock_rebond", True), lambda on: self.regler(dock_rebond=on))))
        if cfg.get("barre_forme") == "ile" and not cfg.get("barre_masquee"):
            c.append(reglage("mouse-pointer", "Île : s'ouvrir au survol", "Sinon, elle s'ouvre d'un clic (ou Super + Maj + I)",
                             droite=interrupteur(cfg.get("ile_survol", True), lambda on: self.regler(ile_survol=on))))
            for k, ic, t, d in (("ile_minuteur", "timer", "Île : minuteur", "+1 / +5 / +15 min, compte à rebours dans la pilule, sonnerie à la fin"),
                                ("ile_tally", "radio-tower", "Île : tally", "Caméra au programme (rouge) et en preview (vert) quand Tally XIII tourne"),
                                ("ile_media", "music", "Île : lecture en cours", "Morceau ou vidéo en cours, avec ses boutons"),
                                ("ile_meteo", "cloud-sun", "Île : météo", "")):
                c.append(reglage(ic, t, d, droite=interrupteur(cfg.get(k, True), lambda on, k=k: self.regler(**{k: on}))))
        c.append(reglage("maximize-2", "Taille", "Hauteur de la barre et taille des icônes d'applications (toutes les formes, Dock compris)",
                         droite=deroulant([("petite", "Petite"), ("normale", "Normale"), ("grande", "Grande")], cfg.get("barre_taille", "normale"), lambda v: self.regler(barre_taille=v), 180)))
        if cfg.get("barre_forme") not in ("dock", "ile") and not cfg.get("barre_masquee"):
            c.append(reglage("eye", "Masquer automatiquement la barre des tâches", "Elle apparaît quand la souris touche le bord de l'écran (comme Windows et macOS)",
                             droite=interrupteur(cfg.get("barre_auto", False), lambda on: self.regler(barre_auto=on))))
        c.append(groupe_titre("Afficher la barre des tâches"))
        c.append(reglage("eye-off", "Cacher complètement la barre des tâches", "Applis par Super + Espace, Alt + Tab, ou leurs icônes dans la barre du haut (option ci-dessous)",
                         droite=interrupteur(cfg.get("barre_masquee", False), lambda on: self.regler(barre_masquee=on, **({"haut_applis": True} if on else {})))))
        c.append(reglage("clapperboard", "Cacher dans les modes Production, Fiction et Multicam", "Les applis ouvertes s'affichent alors en tuiles sur l'accueil du mode",
                         droite=interrupteur(cfg.get("barre_modes_masquee", True), lambda on: self.regler(barre_modes_masquee=on))))
        c.append(reglage("panel-top", "Applis ouvertes dans la barre du haut", "Petites icônes à gauche de Rechercher : un clic réduit ou rouvre la fenêtre",
                         droite=interrupteur(cfg.get("haut_applis", False), lambda on: self.regler(haut_applis=on))))
        c.append(groupe_titre("Éléments de la barre des tâches"))
        c.append(reglage("clapperboard", "Barre Tournage", "En Tournage : timecode, caméra au programme, micro, cartes et batterie dans la barre",
                         droite=interrupteur(cfg.get("barre_tournage", True), lambda on: self.regler(barre_tournage=on))))
        c.append(info("Glissez une icône de la barre (ou du menu Démarrer) sur une autre pour changer l'ordre des applis épinglées."))
        c.append(reglage("search", "Recherche", "Bouton de recherche à côté de Démarrer", droite=interrupteur(cfg["barre_recherche"], lambda on: self.regler(barre_recherche=on))))
        c.append(reglage("cloud-sun", "Météo", "Température et ciel à gauche de la barre", droite=interrupteur(cfg["barre_meteo"], lambda on: self.regler(barre_meteo=on))))
        c.append(reglage("bell-dot", "Pastille de notifications", "", droite=interrupteur(cfg["barre_badge"], lambda on: self.regler(barre_badge=on))))
        c.append(reglage("app-window", "Aperçu des fenêtres au survol", "Liste des fenêtres d'une application en passant la souris", droite=interrupteur(cfg.get("apercu_survol", True), lambda on: self.regler(apercu_survol=on))))
        c.append(groupe_titre("Comportement"))
        c.append(reglage("panel-bottom", "Alignement", "Position du bouton Démarrer et des applications",
                         droite=deroulant([("centre", "Centré"), ("gauche", "À gauche")], cfg["barre_alignement"], lambda v: self.regler(barre_alignement=v))))
        c.append(reglage("app-window", "Style de la barre des tâches", "Icônes seules (Windows 11) ou onglets avec le titre de la fenêtre",
                         droite=deroulant([("icones", "Icônes"), ("onglets", "Onglets")], cfg.get("barre_style", "icones"), lambda v: self.regler(barre_style=v))))
        c.append(groupe_titre("Applications épinglées"))
        self.liste_epingles(c, "epingles")

    def liste_epingles(self, c, cle):
        L = list(self.cfg[cle])
        for i, idd in enumerate(L):
            a = apps.par_id(idd)
            if not a: continue
            dr = boite(False, 4)
            def bouger(i=i, d=0):
                L2 = list(self.cfg[cle]); j = i + d
                if 0 <= j < len(L2): L2[i], L2[j] = L2[j], L2[i]; self.regler(**{cle: L2}); self.aller(self.page, False)
            def retirer(idd=idd):
                L2 = [x for x in self.cfg[cle] if x != idd]; self.regler(**{cle: L2}); self.aller(self.page, False)
            dr.append(bouton(None, "chevron-up", "plat", taille=14, tip="Monter", rappel=lambda i=i: bouger(i, -1)))
            dr.append(bouton(None, "chevron-down", "plat", taille=14, tip="Descendre", rappel=lambda i=i: bouger(i, 1)))
            dr.append(bouton(None, "pin-off", "plat", taille=14, tip="Désépingler", rappel=retirer))
            c.append(reglage(None, a.get_display_name(), None, droite=dr, gicon=a.get_icon()))
        c.append(info("Pour épingler : clic droit sur une application dans le menu Démarrer."))

    def p_demarrer(self, c, cle):
        cfg = self.cfg
        c.append(reglage("maximize-2", "Taille du menu", "Plus grand : plus d'applications épinglées visibles d'un coup",
                         droite=deroulant([("compact", "Compacte"), ("normal", "Normale"), ("grand", "Grande")], self.cfg.get("menu_taille", "normal"), lambda v: self.regler(menu_taille=v))))
        c.append(reglage("history", "Afficher les fichiers récents (Recommandés)", "", droite=interrupteur(cfg["menu_recommandes"], lambda on: self.regler(menu_recommandes=on))))
        c.append(reglage("layout-grid", "Affichage de « Toutes les applications »", "",
                         droite=deroulant([("categories", "Par catégories"), ("az", "Liste A – Z")], cfg["menu_vue"], lambda v: self.regler(menu_vue=v))))
        c.append(groupe_titre("Épinglées dans le menu"))
        self.liste_epingles(c, "menu_epingles")

    def p_widgets(self, c, cle):
        from .widgets import WIDGETS
        actifs = list(self.cfg["widgets"]); noms = {w[0]: w for w in WIDGETS}
        c.append(info("Les widgets s'ouvrent d'un clic sur la météo, à gauche de la barre des tâches. Les widgets Suite XIII lisent les fichiers .xiii.json exportés depuis la suite (dossiers ~/XIII, Téléchargements, Documents)."))
        c.append(groupe_titre("Widgets affichés"))
        for i, k in enumerate(actifs):
            if k not in noms: continue
            _, nom, ic, desc = noms[k]
            dr = boite(False, 4)
            def bouger(i=i, d=0):
                L = list(self.cfg["widgets"]); j = i + d
                if 0 <= j < len(L): L[i], L[j] = L[j], L[i]; self.regler(widgets=L); self.aller("widgets", False)
            dr.append(bouton(None, "chevron-up", "plat", taille=14, tip="Monter", rappel=lambda i=i: bouger(i, -1)))
            dr.append(bouton(None, "chevron-down", "plat", taille=14, tip="Descendre", rappel=lambda i=i: bouger(i, 1)))
            dr.append(interrupteur(True, lambda on, k=k: (self.regler(widgets=[x for x in self.cfg["widgets"] if x != k]), self.aller("widgets", False))))
            c.append(reglage(ic, nom, desc, droite=dr))
        autres = [w for w in WIDGETS if w[0] not in actifs]
        if autres:
            c.append(groupe_titre("Autres widgets"))
            for k, nom, ic, desc in autres:
                c.append(reglage(ic, nom, desc, droite=interrupteur(False, lambda on, k=k: (self.regler(widgets=self.cfg["widgets"] + [k]), self.aller("widgets", False)))))
        c.append(reglage("cloud-sun", "Ville de la météo", self.cfg["meteo_ville"], clic=lambda: self.aller("meteo")))
        # ---- widgets posés sur le bureau
        c.append(groupe_titre("Sur le bureau"))
        c.append(info("Épinglez des widgets en colonne, en haut à droite du bureau : toujours visibles, sous les fenêtres."))
        sb = list(self.cfg.get("widgets_bureau", []))
        for k, nom, ic, desc in WIDGETS:
            c.append(reglage(ic, nom, None, droite=interrupteur(k in sb, lambda on, k=k: (self.regler(widgets_bureau=[x for x in self.cfg.get("widgets_bureau", []) if x != k] + ([k] if on else []))))))
        c.append(groupe_titre("Compte à rebours"))
        e_nom = Gtk.Entry(text=self.cfg.get("compte_nom") or "", placeholder_text="Nom (ex. Tournage Concert Dôme)", hexpand=True)
        e_date = Gtk.Entry(text=self.cfg.get("compte_date") or "", placeholder_text="AAAA-MM-JJ", width_chars=12)
        def ok(*_):
            d = e_date.get_text().strip()
            try:
                if d: datetime.date.fromisoformat(d)
            except ValueError:
                self.toast("Date à écrire sous la forme 2026-12-31"); return
            self.regler(compte_nom=e_nom.get_text().strip(), compte_date=d); self.toast("Compte à rebours enregistré")
        r = boite(False, 8, "reglage"); r.append(e_nom); r.append(e_date); r.append(bouton("Enregistrer", None, "pilule", rappel=ok)); c.append(r)
        c.append(info("Laissez la date vide pour compter jusqu'au premier jour du projet actif (fiche projet de la Suite XIII)."))

    def p_bureau(self, c, cle):
        from .vues import ACTIONS_COINS
        cfg = self.cfg
        c.append(groupe_titre("Bureau"))
        c.append(reglage("monitor", "Icônes sur le bureau", "Contenu du dossier Bureau, glisser-déposer, clic droit", droite=interrupteur(cfg.get("icones_bureau", True), lambda on: self.regler(icones_bureau=on))))
        c.append(groupe_titre("Coins actifs"))
        coins = dict(cfg.get("coins", {}))
        for k, n in (("hg", "Coin supérieur gauche"), ("hd", "Coin supérieur droit"), ("bg", "Coin inférieur gauche"), ("bd", "Coin inférieur droit")):
            c.append(reglage("mouse-pointer-click", n, None, droite=deroulant(ACTIONS_COINS, coins.get(k, "rien"),
                                                                                lambda v, k=k: self.regler(coins=dict(self.cfg.get("coins", {}), **{k: v})), 220)))
        c.append(groupe_titre("Écran de veille"))
        c.append(reglage("timer", "Écran de veille", "Affiché après inactivité, avant le verrouillage",
                         droite=deroulant([("aucun", "Aucun"), ("horloge", "Horloge plateau"), ("mire", "Mire de barres"), ("conducteur", "Conducteur CONDUCO"), ("flip", "Horloge à volets"), ("logo", "Logo XIII flottant"), ("video", "Vidéo en boucle")],
                                          cfg.get("veille_mode", "horloge"), lambda v: self.regler(veille_mode=v), 220)))
        def choisir_video(dossier):
            d = Gtk.FileDialog(title="Vidéo de l'écran de veille" if not dossier else "Dossier de vidéos (une au hasard)")
            fin = (lambda d, r: self.regler(veille_video=d.select_folder_finish(r).get_path())) if dossier else (lambda d, r: self.regler(veille_video=d.open_finish(r).get_path()))
            def ok(d, r):
                try: fin(d, r); self.toast("Vidéo de veille : " + os.path.basename(self.cfg.get("veille_video", "")))
                except Exception: pass
            (d.select_folder if dossier else d.open)(self.win, None, ok)
        vv = boite(False, 6); vv.append(bouton("Un fichier…", None, "fantome", rappel=lambda: choisir_video(False))); vv.append(bouton("Un dossier…", None, "fantome", rappel=lambda: choisir_video(True)))
        c.append(reglage("film", "Vidéo de veille", os.path.basename(cfg.get("veille_video") or "") or "Aucune vidéo choisie", droite=vv))
        c.append(reglage("timer", "Délai", None, droite=deroulant([(str(s), t) for s, t in ((60, "1 minute"), (180, "3 minutes"), (300, "5 minutes"), (600, "10 minutes"))],
                                                                  str(cfg.get("veille_delai", 300)), lambda v: self.regler(veille_delai=int(v)))))
        c.append(reglage("eye", "Aperçu", None, droite=bouton("Voir", None, "fantome", rappel=lambda: S.detacher(["xiii-veille", self.cfg.get("veille_mode", "horloge")]))))

    def p_jeux(self, c, cle):
        from . import jeux
        self.bloc_console(c)
        vp, ram, vk = jeux.vieux_pc()
        h = boite(False, 16, "hero"); h.append(ico("gamepad-2", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER)
        v.append(label("Steam + Proton", "hero-grand"))
        v.append(label(("Steam installé" + (" · Proton activé pour tous les jeux" if jeux.proton_actif() else " · Proton pas encore activé")) if jeux.steam_installe() else "Steam non installé", "attenue"))
        h.append(v)
        h.append(bouton("Lancer Steam", None, "pilule", rappel=lambda: S.detacher("steam"))); c.append(h)
        c.append(groupe_titre("Proton (jeux Windows)"))
        def proton():
            ok, m = jeux.activer_proton(); self.toast(m); self.aller("jeux", False)
        c.append(reglage("zap", "Proton pour tous les jeux Windows", "Proton Experimental par défaut (Steam doit être fermé ; à faire après la première connexion)",
                         droite=label("Activé ✓", "accent") if jeux.proton_actif() else bouton("Activer", None, "pilule", rappel=proton)))
        c.append(groupe_titre("Mode console"))
        c.append(reglage("monitor-play" if os.path.exists(theme.LUCIDE + "/monitor-play.svg") else "monitor", "Steam en plein écran (Big Picture)", "Pour jouer à la manette sur la télé",
                         droite=bouton("Lancer", None, "fantome", rappel=lambda: S.detacher(["steam", "-gamepadui"]))))
        c.append(reglage("gamepad-2", "Lancer le mode console avec le profil Jeu", "", droite=interrupteur(self.cfg.get("jeu_console", False), lambda on: self.regler(jeu_console=on))))
        c.append(reglage("clapperboard", "Profil Jeu", "Performances max, silence, pas de veille", clic=lambda: self.aller("profils")))
        c.append(groupe_titre("Performances"))
        c.append(reglage("gauge", "GameMode", "Optimise le processeur pendant le jeu (automatique avec Steam : gamemoderun %command%)",
                         droite=label("Installé ✓" if jeux.gamemode_ok() else "Absent", "accent" if jeux.gamemode_ok() else "attenue")))
        c.append(reglage("activity", "Compteur d'images (MangoHud)", "IPS, températures, mémoire — appliqué à la prochaine connexion",
                         droite=interrupteur(self.cfg.get("mangohud", False), lambda on: (self.regler(mangohud=on), jeux.mangohud(on, self.cfg.get("jeu_30ips"))))))
        c.append(reglage("timer", "Limiter à 30 images/s", "Plus stable et plus frais sur un vieux PC",
                         droite=interrupteur(self.cfg.get("jeu_30ips", False), lambda on: (self.regler(jeu_30ips=on, mangohud=True if on else self.cfg.get("mangohud")), jeux.mangohud(True if on else self.cfg.get("mangohud"), on)))))
        if vp:
            c.append(info("Profil vieux PC : %.1f Go de mémoire%s. Conseils : limiter à 30 i/s, jouer en 720p, préférer Proton 8 si un jeu plante au lancement (Propriétés du jeu › Compatibilité)."
                          % (ram, "" if vk else ", pas de Vulkan (jeux Windows en mode compatibilité, plus lent)")))
        c.append(info("Les jeux protégés par certains anti-triche (Valorant, Fortnite…) ne fonctionnent pas sous Linux. Vérifiez la compatibilité d'un jeu sur protondb.com."))

    def p_claude(self, c, cle):
        from . import claude as CL, gustave as G
        demo = S.DEMO
        e = G.lire_etat()
        c.append(reglage("sparkles", "GUSTAVE", ("Prêt : " + e.get("nom", "")) if e.get("etape") == "pret" else "IA locale qui agit sur ce PC, dans le volet IA (Super + J)", clic=lambda: self.aller("gustave")))
        c.append(reglage("code-xml", "Assistants pour le code", "GUSTAVE, Claude, ChatGPT, Gemini ou OpenJarvis dans l'Atelier de code", clic=lambda: self.aller("iacode")))
        c.append(groupe_titre("Claude"))
        vd = "5.11492.5" if demo else CL.version_paquet("claude-desktop")
        vc = "2.1.311" if demo else (CL.version_code() if CL.code_installe() else None)
        h = boite(False, 16, "hero"); h.append(gicon_image(Gio.ThemedIcon.new("claude-desktop"), 48) if (vd or demo) else ico("sparkles", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER)
        v.append(label("Claude", "hero-grand"))
        v.append(label(" · ".join(x for x in (("Claude Desktop " + vd) if vd else "Claude Desktop non installé", ("Claude Code " + vc) if vc else "Claude Code non installé") if x), "attenue"))
        h.append(v)
        if vd: h.append(bouton("Ouvrir Claude", None, "pilule", rappel=lambda: CL.ouvrir()))
        else:
            def installer():
                S.en_fond(lambda: subprocess.run(["pkexec", "sh", "-c", "apt-get update && apt-get install -y --no-install-recommends claude-desktop claude-code " + ("qemu-system-x86 ovmf virtiofsd" if os.uname().machine == "x86_64" else "")]).returncode,
                          lambda r: (self.toast("Claude installé" if r == 0 else "Installation impossible (connexion Internet ?)"), self.aller("claude", False)))
                self.toast("Installation de Claude…")
            h.append(bouton("Installer", None, "pilule", rappel=installer))
        c.append(h)

        c.append(groupe_titre("Outils XIII dans les IA"))
        c.append(reglage("plug", "Brancher les outils XIII à toutes les IA installées", "Claude Desktop, Claude Code, Gemini CLI, Codex (ChatGPT) : PC, projet, Suite XIII, Design XIII",
                         droite=bouton("Brancher", None, "fantome", rappel=lambda: S.en_fond(lambda: __import__("xiii.ia_liens", fromlist=["x"]).resume(__import__("xiii.ia_liens", fromlist=["x"]).brancher()), lambda r: self.toast(str(r))))))
        c.append(groupe_titre("Claude Desktop"))
        c.append(reglage("message-square", "Nouvelle conversation", "Discuter, joindre des fichiers, créer des documents — raccourci Super+C",
                         clic=lambda: CL.ouvrir("claude://claude.ai/new?surface=chat&source=desktop_action")))
        c.append(reglage("code-xml", "Nouvelle session Claude Code dans l'app", "Sessions en parallèle, revue des modifications, terminal et aperçu intégrés",
                         clic=lambda: CL.ouvrir("claude://code/new?source=desktop_action")))
        c.append(reglage("bot", "Cowork", "Confiez une tâche longue : Claude travaille dans une machine virtuelle sécurisée", clic=lambda: CL.ouvrir()))

        c.append(groupe_titre("Claude Code"))
        pj = self.cfg.get("projet_actif")
        c.append(reglage("square-terminal", "Ouvrir Claude Code" + (" dans « %s »" % pj if pj else ""),
                         ("Dans le dossier du projet XIII actif" if pj else "Dans votre dossier personnel") + " — raccourci Super+Maj+C", clic=lambda: CL.code_dans()))
        def dossier():
            d = Gtk.FileDialog(title="Ouvrir Claude Code dans…")
            d.select_folder(self.win, None, lambda dlg, res: (lambda f: f and CL.code_dans(f.get_path()))(self._fichier_ou_rien(dlg.select_folder_finish, res)))
        c.append(reglage("folder-open", "Ouvrir Claude Code dans un dossier…", "Aussi en clic droit sur un dossier dans Fichiers", clic=dossier))
        c.append(reglage("user-round-key", "Compte", "Connecté" if (demo or CL.connecte_code()) else "La connexion est proposée au premier lancement (abonnement Pro ou Max, ou clé API)",
                         droite=label("✓", "accent") if (demo or CL.connecte_code()) else None))

        c.append(groupe_titre("Relier OS XIII à Claude"))
        c.append(info("Claude peut alors voir l'état de l'ordinateur et votre écran, lire le projet XIII actif et les fichiers de la Suite XIII (fiche projet, conducteur, plan de travail), "
                      "appliquer un profil de travail, changer le thème, ouvrir une application, un dossier ou une page des Paramètres, et vous envoyer une notification. "
                      "Claude demande votre accord avant chaque action."))
        c.append(reglage("plug-zap", "Dans Claude Desktop", "Pris en compte au prochain lancement de Claude",
                         droite=interrupteur(demo or CL.mcp_desktop(), lambda on: (CL.regler_mcp_desktop(on), self.toast("Relancez Claude pour appliquer")))))
        def code_mcp(on):
            S.en_fond(CL.regler_mcp_code, lambda ok: self.toast(("OS XIII relié à Claude Code" if on else "Lien retiré") if ok else "Claude Code est absent"), on)
        c.append(reglage("plug", "Dans Claude Code", "Outils « os-xiii » disponibles dans toutes vos sessions",
                         droite=interrupteur(demo or CL.mcp_code(), code_mcp)))

        c.append(groupe_titre("Cowork sur ce PC"))
        conds = [(t, True, a) for t, _, a in CL.cowork()] if demo else CL.cowork()
        for t, ok, conseil in conds:
            c.append(reglage("circle-check" if ok else "circle-x", t, None if ok else conseil, droite=label("OK" if ok else "À régler", "accent" if ok else "attenue")))
        if not all(ok for _, ok, _ in conds[2:]):
            c.append(reglage("wrench", "Réparer Cowork", "Active la virtualisation et installe QEMU (mot de passe administrateur)",
                             droite=bouton("Réparer", None, "pilule", rappel=lambda: S.en_fond(CL.reparer_cowork, lambda ok: (self.toast("Fermez puis rouvrez la session" if ok else "Réparation annulée"), self.aller("claude", False))))))

        c.append(groupe_titre("Mises à jour"))
        c.append(reglage("refresh-cw", "Claude se met à jour avec OS XIII", "Dépôts officiels d'Anthropic (canal stable), comme le reste du système", clic=lambda: self.aller("maj")))
        c.append(info("Pas encore dans la version Linux de Claude : le contrôle de l'écran (Computer Use) et la dictée vocale. "
                      "La capture d'écran d'OS XIII permet déjà à Claude de voir ce qui est affiché."))

    def _fichier_ou_rien(self, fin, res):
        try: return fin(res)
        except GLib.Error: return None

    def p_gustave(self, c, cle):
        """GUSTAVE : état du moteur local, matériel vu, palier (automatique ou choisi), test."""
        from . import gustave as G
        h = boite(False, 16, "hero"); h.append(ico("sparkles", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("GUSTAVE", "hero-grand"))
        l_etat = label("", "attenue", wrap=True); v.append(l_etat); h.append(v); c.append(h)
        pb = Gtk.ProgressBar(show_text=True, visible=False, margin_top=4); c.append(pb)
        c.append(info("GUSTAVE tourne sur ce PC : rien ne part sur Internet, sauf si vous choisissez un modèle en ligne dans le chat. Au premier démarrage, l'OS télécharge le moteur (llama.cpp) et un modèle "
                      "adapté à la machine, une seule fois, puis le branche à l'Atelier de code et au chat. Rien à installer."))
        m = G.materiel(); auto = G.PAR_CLE[G.choisir(m)]
        vu = "%.0f Go de mémoire%s%s" % (m["ram"], ", carte graphique %s (%.0f Go)" % (m["gpu"], m["vram"]) if m["vram"] else ", sans carte graphique dédiée",
                                         "" if m["avx2"] else ", processeur sans AVX2")
        c.append(reglage("cpu", "Ce PC", vu))
        r = G.reglage()
        def choisir(k):
            G.regler(palier=k, cerveau="local"); p = G.PAR_CLE.get(k)
            self.toast("%s demande %d Go de mémoire : ce PC en a %.0f, GUSTAVE garde un modèle plus léger" % (p[1], p[5], m["ram"]) if p and not G.tient(p, m)
                       else "%s : GUSTAVE change de modèle%s" % (p[1] if p else "Automatique", " après le téléchargement, l'actuel répond en attendant" if p and not os.path.exists(G.modele_local(p)) else ""))
        def nom_palier(p):
            return "%s · %s%s" % (p[1], G.go(p[4]), " (demande %d Go de mémoire)" % p[5] if not G.tient(p, m) else " (lent ici)" if G.lent(p, m) else "")
        c.append(reglage("brain", "Modèle", "Automatique ici : %s (%s). Le changement se fait tout de suite, sans redémarrer." % (auto[1], G.go(auto[4])),
                         droite=deroulant([("auto", "Automatique")] + [(p[0], nom_palier(p)) for p in G.PALIERS[1:]], r.get("palier", "auto"), choisir, 280)))
        from . import images as IM
        c.append(reglage("image", "Images", "« Dessine-moi… » dans le chat. Automatique ici : %s. Téléchargé à la première image." % IM.MODELES[IM.choisir()][0],
                         droite=deroulant([("auto", "Automatique")] + [(k, "%s · %s" % (v[0], G.go(v[2]))) for k, v in IM.MODELES.items()], r.get("images", "auto"),
                                          lambda k: (G.regler(images=k), self.toast("Images : " + (IM.MODELES[k][0] if k in IM.MODELES else "automatique"))), 280)))
        def tester():
            self.toast("Question posée à GUSTAVE…")
            S.en_fond(lambda: G.demander("Dis bonjour en une phrase courte."), lambda x: self.toast(("GUSTAVE : " + x.strip()[:80]) if isinstance(x, str) else "GUSTAVE ne répond pas encore : %s" % x))
        c.append(reglage("message-circle", "Essayer", "Une question courte pour vérifier qu'il répond", droite=bouton("Tester", None, "fantome", rappel=tester)))
        c.append(reglage("plug", "Pour les autres logiciels", "Adresse compatible OpenAI : %s (modèle « gustave », sans clé)" % G.API))
        def maj():
            if not l_etat.get_mapped() and l_etat.get_root() is None: return False
            e = G.lire_etat(); et = e.get("etape", ""); txt = G.message_etat()
            l_etat.set_text(txt)
            enc = et in ("moteur", "modele") and e.get("total")
            pb.set_visible(bool(enc))
            if enc: pb.set_fraction(min(1, e["fait"] / e["total"])); pb.set_text("%.1f / %.1f Go" % (e["fait"] / 1073741824, e["total"] / 1073741824))
            return True
        maj(); GLib.timeout_add_seconds(2, maj)

    def p_iacode(self, c, cle):
        """Clés des assistants pour l'atelier de code (mode Création) ; OpenJarvis en local à défaut."""
        from . import ia_code as IC
        r = IC.reglages()
        h = boite(False, 16, "hero"); h.append(ico("code-xml", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Assistants pour le code", "hero-grand"))
        pr = IC.prets(r)
        v.append(label(("Prêts : " + ", ".join(IC.NOMS[k] for k in pr)) if pr else "Aucun assistant prêt : ajoutez une clé ou installez OpenJarvis", "attenue")); h.append(v); c.append(h)
        c.append(info("Une clé donne à GUSTAVE un modèle en ligne bien plus capable que ceux qui tiennent sur ce PC, dans le chat et dans l'atelier de code. Vous le choisissez en bas de la conversation. "
                      "Les clés restent sur ce PC, lisibles par vous seul. Sans clé, GUSTAVE répond en local, sans Internet."))
        c.append(reglage("sparkles", "Assistant par défaut", None, droite=deroulant([(k, n) for k, n, _m in IC.FOURNISSEURS], r["fournisseur"],
                                                                                     lambda k: (r.update(fournisseur=k), IC.sauver(r), self.toast("Assistant par défaut : " + IC.NOMS[k])), 220)))
        liens = {"claude": "https://console.anthropic.com/settings/keys", "chatgpt": "https://platform.openai.com/api-keys", "gemini": "https://aistudio.google.com/apikey"}
        for k, n, m in IC.FOURNISSEURS[1:4]:
            c.append(groupe_titre(n))
            r_ = boite(False, 8, "reglage")
            e = Gtk.PasswordEntry(show_peek_icon=True, hexpand=True, text=r["cles"].get(k, "")); e.set_property("placeholder-text", "Clé d'API %s" % n)
            e.update_property([Gtk.AccessibleProperty.LABEL], ["Clé d'API %s" % n])
            em = Gtk.Entry(text=r["modeles"].get(k, ""), placeholder_text=m); em.set_size_request(200, -1); em.update_property([Gtk.AccessibleProperty.LABEL], ["Modèle %s" % n])
            def garder(_w=None, k=k, e=e, em=em):
                r["cles"][k] = e.get_text().strip(); r["modeles"][k] = em.get_text().strip(); IC.sauver(r); self.toast("%s enregistré" % IC.NOMS[k])
            e.connect("activate", garder); em.connect("activate", garder)
            r_.append(e); r_.append(em); r_.append(bouton("Enregistrer", None, "pilule", rappel=garder)); c.append(r_)
            def tester(k=k):
                self.toast("Test de %s…" % IC.NOMS[k])
                S.en_fond(lambda: IC.demander(k, "Réponds en un mot.", "Dis « prêt »."), lambda x: self.toast(("%s répond : %s" % (IC.NOMS[k], x.strip()[:40])) if isinstance(x, str) else "%s : %s" % (IC.NOMS[k], x)))
            c.append(reglage("key-round", "Obtenir une clé", "Gratuite avec des limites, sans carte bancaire ; à éviter pour des données sensibles" if k == "gemini" else "Sur le site de %s (facturation à l'usage, séparée de l'abonnement)" % n,
                             droite=self._deux(bouton("Tester", None, "fantome", rappel=tester), bouton("Ouvrir le site", None, "fantome", rappel=lambda u=liens[k]: S.detacher(["xdg-open", u])))))
        c.append(groupe_titre("OpenJarvis (sur ce PC)"))
        if IC.openjarvis_installe():
            eu = Gtk.Entry(text=r["openjarvis_url"], hexpand=True); eu.update_property([Gtk.AccessibleProperty.LABEL], ["Adresse du serveur OpenJarvis"])
            eu.connect("activate", lambda w: (r.update(openjarvis_url=w.get_text().strip()), IC.sauver(r), self.toast("Adresse enregistrée")))
            r_ = boite(False, 8, "reglage"); r_.append(label("Serveur", "reglage-titre")); r_.append(eu); c.append(r_)
            c.append(reglage("play", "Démarrer le serveur OpenJarvis", "« jarvis serve » : l'atelier s'y connecte comme à ChatGPT, sans Internet",
                             droite=bouton("Démarrer", None, "fantome", rappel=lambda: S.detacher(["sh", "-c", 'export PATH="$HOME/.local/bin:$PATH"; exec jarvis serve']))))
        else:
            c.append(reglage("download", "Installer OpenJarvis", "Assistant local et libre (Ollama), sans compte ni envoi de données : volet IA › OpenJarvis › Installer", clic=lambda: S.detacher(["xiii-ia"])))

    def _deux(self, a, b):
        x = boite(False, 6); x.append(a); x.append(b); return x

    def p_suite(self, c, cle):
        from . import suite as SU
        rac = SU.racine(); L = SU.outils()
        try: ver = open(os.path.join(rac, "version-os.txt")).read().strip()
        except OSError: ver = "—"
        maj = rac == SU.UTIL
        h = boite(False, 16, "hero"); h.append(gicon_image(Gio.ThemedIcon.new("xiii-suite"), 56))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Suite XIII", "hero-grand"))
        v.append(label("%d outils hors ligne · version %s%s" % (len(L), ver, " (mise à jour)" if maj else " (livrée avec OS XIII)"), "attenue")); h.append(v)
        h.append(bouton("Ouvrir la Suite", None, "pilule", rappel=lambda: S.detacher(["xiii-suite"]))); c.append(h)
        c.append(info("Chaque outil s'ouvre dans sa propre fenêtre, sans navigateur ni connexion. Les outils partagent leurs données entre eux (projets, annuaire, échanges) "
                      "mais pas avec le site en ligne : utilisez les fichiers .xiii.json pour passer de l'un à l'autre."))
        c.append(groupe_titre("Fichiers"))
        c.append(reglage("file-json" if os.path.exists(theme.LUCIDE + "/file-json.svg") else "file", "Double-clic sur un fichier .xiii.json", "Ouvre le bon outil et importe le fichier ; une fiche projet peut aussi devenir le projet XIII de l'ordinateur"))
        c.append(reglage("folder-kanban", "Exports rangés dans le projet actif", ("Projet « %s » : 03_Documents et 06_Exports" % self.cfg["projet_actif"]) if self.cfg.get("projet_actif") else "Sans projet actif : dossier Téléchargements", clic=lambda: self.aller("projet")))
        c.append(reglage("send", "Envoyer à DOSSIER XIII", "Clic droit sur un document dans Fichiers : il rejoint le dossier en cours"))
        c.append(reglage("refresh-cw", "Convertir avec ENCODO XIII", "Clic droit sur une vidéo, un son, une image ou un PDF"))
        c.append(groupe_titre("Passerelles avec l'ordinateur"))
        c.append(reglage("palette", "Même thème pour l'ordinateur et la Suite", "Clair ou sombre choisi d'un côté s'applique de l'autre",
                         droite=interrupteur(self.cfg.get("suite_theme_commun", True), lambda v: self.regler(suite_theme_commun=v))))
        c.append(reglage("bell", "Garder les outils fermés en arrière-plan", "Rappels PLANO, échéances, messages d'équipe : notifiés même après avoir fermé l'outil (4 outils au plus)",
                         droite=interrupteur(self.cfg.get("suite_arriere_plan", True), lambda v: self.regler(suite_arriere_plan=v))))
        c.append(reglage("folder-kanban", "Fichiers s'ouvre sur le projet actif", "Avec « Récents du projet » dans les dossiers intelligents",
                         droite=interrupteur(self.cfg.get("fichiers_depart_projet", True), lambda v: self.regler(fichiers_depart_projet=v))))
        c.append(reglage("bell", "Notifications de la Suite", "Rappels, échéances et messages d'équipe en notifications"))
        c.append(reglage("mouse-pointer-2" if os.path.exists(theme.LUCIDE + "/mouse-pointer-2.svg") else "move", "Glisser-déposer", "Faites glisser des fichiers depuis Fichiers dans un outil ; ce que la Suite exporte arrive dans le projet"))
        c.append(groupe_titre("Mise à jour"))
        def mettre_a_jour():
            self.toast("Téléchargement de la Suite XIII…")
            def fond():
                from . import suite_prep
                try:
                    tmp = SU.UTIL + ".prep"
                    suite_prep.preparer(tmp, journal=lambda *_: None)
                    import shutil
                    if os.path.exists(SU.UTIL): shutil.rmtree(SU.UTIL)
                    os.rename(tmp, SU.UTIL); return True
                except Exception as e:
                    return str(e)
            S.en_fond(fond, lambda r: (self.toast("Suite XIII à jour — rouvrez les outils" if r is True else "Mise à jour impossible : %s" % r), self.aller("suite", False)))
        c.append(reglage("download", "Mettre à jour la Suite XIII", "Dernière version publiée sur suite-xiii.netlify.app (environ 30 Mo)", droite=bouton("Mettre à jour", None, "pilule", rappel=mettre_a_jour)))
        if maj:
            c.append(reglage("rotate-ccw", "Revenir à la version livrée avec OS XIII", "", droite=bouton("Revenir", None, "plat", rappel=lambda: (__import__("shutil").rmtree(SU.UTIL, ignore_errors=True), self.aller("suite", False)))))
        c.append(groupe_titre("Outils"))
        for o in L:
            c.append(reglage(None, o["nom"], o["role"], gicon=Gio.ThemedIcon.new("xiii-suite-" + o["id"]), clic=lambda o=o: S.detacher(["xiii-suite", o["id"]])))

    def p_ndi(self, c, cle):
        from . import ndi
        ok = ndi.disponible() or S.DEMO
        v_ndi = (ndi.version() if ndi.disponible() else ("NDI SDK 6.2 (démo)" if S.DEMO else None))
        h = boite(False, 16, "hero"); h.append(ico("radio-tower", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("NDI", "hero-grand"))
        v.append(label(("Runtime installé · " + (v_ndi or "")) if ok else "Runtime NDI non installé", "attenue")); h.append(v); c.append(h)
        c.append(groupe_titre("Runtime NDI"))
        if not ok:
            c.append(info("Le runtime NDI est gratuit, mais sa licence ne permet pas de le livrer dans OS XIII. Il se télécharge depuis le site officiel de NDI, "
                          "puis s'installe après acceptation de son contrat de licence."))
            etat = {"dossier": None}
            zone = boite(True, 8); c.append(zone)
            def etape1():
                self.toast("Téléchargement du kit NDI…")
                S.en_fond(lambda: subprocess.run(["xiii-ndi-runtime", "telecharger"], capture_output=True, text=True),
                          lambda r: afficher_licence(r.stdout.strip()) if r.returncode == 0 else self.toast("Téléchargement impossible (connexion Internet ?)"))
            def afficher_licence(d):
                etat["dossier"] = d; vider(zone)
                txt = subprocess.run(["xiii-ndi-runtime", "licence"], capture_output=True, text=True).stdout.strip() or "Contrat de licence du NDI SDK : voir ndi.video."
                tv = Gtk.TextView(editable=False, wrap_mode=Gtk.WrapMode.WORD, monospace=False); tv.get_buffer().set_text(txt)
                sc = Gtk.ScrolledWindow(min_content_height=260, max_content_height=360, propagate_natural_height=True); sc.set_child(tv); sc.add_css_class("reglage"); zone.append(sc)
                cb = Gtk.CheckButton(label="J'ai lu et j'accepte le contrat de licence NDI"); zone.append(cb)
                bi = bouton("Installer le runtime NDI", None, "pilule", rappel=lambda: installer() if cb.get_active() else self.toast("Acceptez d'abord la licence")); zone.append(bi)
            def installer():
                S.en_fond(lambda: subprocess.run(["pkexec", "xiii-ndi-runtime", "installer", etat["dossier"]], capture_output=True, text=True).returncode,
                          lambda r: (self.toast("Runtime NDI installé" if r == 0 else "Installation annulée ou impossible"), self.aller("ndi", False)))
            zone.append(reglage("download", "Installer le runtime NDI", "Téléchargement depuis downloads.ndi.tv, puis lecture du contrat de licence", droite=bouton("Commencer", None, "pilule", rappel=etape1)))
        else:
            c.append(reglage("check", "Runtime NDI", v_ndi or "", droite=label("Installé ✓", "accent")))
            c.append(reglage("trash-2", "Désinstaller le runtime NDI", "", droite=bouton("Désinstaller", None, "plat", "danger",
                             rappel=lambda: S.en_fond(lambda: subprocess.run(["pkexec", "xiii-ndi-runtime", "retirer"]).returncode, lambda r: self.aller("ndi", False)))))
        c.append(groupe_titre("Module NDI XIII"))
        mod = os.path.exists("/opt/ndi-xiii/node_modules/electron/dist/electron") or S.DEMO
        c.append(reglage("radio-tower", "NDI XIII", "GRAPHICO, MELANGO et le son en NDI ; diffusion RTMP et SRT",
                         droite=bouton("Lancer", None, "pilule", rappel=lambda: S.detacher("xiii-ndi")) if mod else label("Absent", "attenue")))
        auto = os.path.join(GLib.get_user_config_dir(), "autostart", "xiii-ndi.desktop")
        def auto_ndi(on):
            os.makedirs(os.path.dirname(auto), exist_ok=True)
            if on: open(auto, "w").write("[Desktop Entry]\nType=Application\nName=NDI XIII\nExec=xiii-ndi\nIcon=xiii-ndi\n")
            elif os.path.exists(auto): os.unlink(auto)
        c.append(reglage("rocket", "Lancer NDI XIII à l'ouverture de session", "", droite=interrupteur(os.path.exists(auto), auto_ndi)))
        c.append(groupe_titre("Retour plateau"))
        c.append(reglage("monitor-play", "Retour plateau", "Une source NDI en plein écran : ce PC devient un écran de retour", droite=bouton("Ouvrir", None, "pilule", rappel=lambda: S.detacher("xiii-retour"))))
        rr = os.path.join(GLib.get_user_config_dir(), "autostart", "xiii-retour.desktop")
        def auto_retour(on):
            os.makedirs(os.path.dirname(rr), exist_ok=True)
            if on: open(rr, "w").write("[Desktop Entry]\nType=Application\nName=Retour plateau\nExec=sh -c 'sleep 6; xiii-retour --dernier'\nIcon=xiii-retour\n")
            elif os.path.exists(rr): os.unlink(rr)
        c.append(reglage("tv", "Retour plateau au démarrage", "Dernière source en plein écran dès l'ouverture de session (PC dédié)", droite=interrupteur(os.path.exists(rr), auto_retour)))
        c.append(info("NDI passe par le réseau local : le PC et le mélangeur doivent être sur le même réseau (ou indiquez l'IP du mélangeur dans le retour plateau). "
                      "NDI® est une marque déposée de Vizrt NDI AB."))

    def p_sauvegarde(self, c, cle):
        c.append(info("Deux protections complémentaires : vos dossiers (photos, documents, projets) sur un disque externe ou en ligne, et des instantanés du système pour revenir en arrière après une mauvaise mise à jour."))
        c.append(reglage("archive", "Sauvegarde de mes dossiers", "Automatique, chiffrée, sur disque externe ou en ligne (Déjà Dup)", droite=bouton("Configurer", None, "pilule", rappel=lambda: S.detacher("deja-dup"))))
        c.append(reglage("rotate-ccw", "Restaurer un fichier", "Retrouver une version précédente d'un fichier ou d'un dossier", droite=bouton("Restaurer", None, "fantome", rappel=lambda: S.detacher(["deja-dup", "--restore"]))))
        c.append(groupe_titre("Instantanés du système"))
        etat = (S.out("/usr/local/sbin/xiii-instantanes etat 2>/dev/null") or "? 0").split()
        fs = etat[0] if etat else "?"
        if fs == "btrfs" and os.path.exists("/etc/snapper/configs/root"):
            c.append(info("Un instantané est pris avant chaque installation ou mise à jour, et chaque jour. Ils ne copient rien : ils ne prennent presque pas de place. "
                          "Si l'ordinateur ne démarre plus, choisissez « Revenir à un état précédent » dans le menu de démarrage ; après trois démarrages ratés, OS XIII revient tout seul en arrière. "
                          "Vos fichiers personnels ne sont jamais touchés."))
            c.append(reglage("camera", "Créer un point de retour maintenant", "Avant une manipulation risquée", droite=bouton("Créer", "plus", "pilule", rappel=lambda: demander(self.win, "Nouveau point de retour", "Description (facultative)", "",
                     lambda t: S.en_fond(lambda: subprocess.run(["pkexec", "/usr/local/sbin/xiii-instantanes", "creer", t or "Point de retour manuel"]).returncode,
                                         lambda r: (self.toast("Point de retour créé" if r == 0 else "Création annulée"), self.aller("sauvegarde", False)))))))
            L = [l.split("|", 3) for l in (S.out("/usr/local/sbin/xiii-instantanes liste 2>/dev/null") or "").splitlines() if l.count("|") >= 3]
            TY = {"pre": "Avant installation", "post": "Après installation", "single": "Point de retour"}
            for n, d, t, de in reversed(L[-15:]):
                try: dd = datetime.datetime.strptime(d, "%Y-%m-%d %H:%M:%S").replace(tzinfo=datetime.timezone.utc).astimezone().strftime("%d/%m/%Y à %H:%M")
                except ValueError: dd = d
                if "timeline" in de: de = "Instantané quotidien"
                c.append(reglage("history", dd, "%s — %s" % (TY.get(t, t), de), droite=bouton("Revenir", None, "fantome", rappel=lambda n=n, dd=dd: confirmer(self.win, "Revenir à l'état du %s ?" % dd,
                         "Le système (logiciels et réglages) redeviendra tel qu'il était. Vos fichiers personnels ne changent pas. Le système actuel est gardé 7 jours. L'ordinateur redémarrera.", "Revenir et redémarrer",
                         lambda _: S.en_fond(lambda: subprocess.run(["pkexec", "/usr/local/sbin/xiii-instantanes", "restaurer", n, "manuel"]).returncode,
                                             lambda r: S.detacher(["systemctl", "reboot"]) if r == 0 else self.toast("Retour annulé ou impossible"))))))
            if not L: c.append(info("Aucun instantané pour le moment : le premier sera créé au prochain démarrage."))
        elif fs == "btrfs":
            c.append(info("Les instantanés seront activés automatiquement une minute après le prochain démarrage."))
        else:
            if fs in ("overlay", "squashfs", "tmpfs"):
                c.append(info("Vous utilisez OS XIII depuis la clé : rien n'est modifié sur l'ordinateur. Les instantanés seront actifs une fois OS XIII installé (en Btrfs, le choix par défaut)."))
            else:
                c.append(info("Le disque système de cet ordinateur est formaté en %s. Les instantanés rapides demandent Btrfs, le choix par défaut des nouvelles installations d'OS XIII "
                              "(il faudrait réinstaller pour en profiter). En attendant, Timeshift peut faire des copies du système (plus lentes, elles prennent de la place) "
                              "et le menu de démarrage propose toujours un démarrage de secours." % fs))
            c.append(reglage("history", "Copies du système (Timeshift)", "Restaurer le système à une date précédente", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher("pkexec timeshift-launcher"))))
        c.append(groupe_titre("Si l'ordinateur ne démarre plus"))
        c.append(info("Au démarrage, le menu OS XIII propose : démarrage de secours (dernier noyau qui a fonctionné), mode sans échec graphique, Réparer OS XIII (menu de réparation sans bureau) "
                      "et Revenir à un état précédent. Depuis la clé OS XIII, l'outil « Réparer OS XIII » refait aussi le démarrage."))

    def p_evenements(self, c, cle):
        from . import fiabilite as F
        c.append(info("Tout ce qui est arrivé au système ces 30 derniers jours, en clair."))
        haut = boite(False, 8)
        filtre = [None]; liste = boite(True, 0)
        TY = F.TYPES
        def remplir():
            vider(liste); n = 0
            for d, t, msg in EV:
                if filtre[0] and t != filtre[0]: continue
                ic, nom = TY.get(t, ("info", t))
                sous = d.strftime("%d/%m/%Y à %H:%M") + " · " + nom
                droite = None
                if t == "plantage":
                    f = os.path.join(os.path.expanduser("~/Rapports XIII"), msg.split("rapport : ")[-1])
                    droite = bouton("Voir", None, "fantome", rappel=lambda f=f: S.detacher(["xdg-open", f]))
                liste.append(reglage(ic, msg, sous, droite=droite)); n += 1
                if n >= 200: break
            if not n: liste.append(info("Rien à signaler."))
        EV = []
        types = [(None, "Tout"), ("echec", "Démarrages ratés"), ("arret", "Arrêts brutaux"), ("restauration", "Retours arrière"), ("plantage", "Plantages"),
                 ("logiciel", "Logiciels"), ("maj", "Mises à jour"), ("disque", "Disque"), ("demarrage", "Démarrages")]
        haut.append(dim(deroulant(types, None, lambda v: (filtre.__setitem__(0, v or None), remplir())), 220))
        haut.append(boite(False, 0, hexpand=True))
        haut.append(bouton("Dossier des rapports", "folder-open", "fantome", rappel=lambda: (os.makedirs(os.path.expanduser("~/Rapports XIII"), exist_ok=True), S.detacher(["xdg-open", os.path.expanduser("~/Rapports XIII")]))))
        c.append(haut)
        c.append(groupe_titre("Santé des disques"))
        sd = boite(True, 0); c.append(sd); sd.append(info("Vérification…"))
        def sante(L):
            vider(sd)
            if not L: sd.append(info("L'état de santé des disques n'est pas disponible sur cet ordinateur.")); return
            IC = {"bon": ("circle-check", "Bon état"), "attention": ("triangle-alert", "À surveiller"), "critique": ("octagon-alert", "En danger"), "inconnu": ("circle-help", "Inconnu")}
            for d in L:
                ic, et = IC.get(d["etat"], IC["inconnu"])
                plus = []
                if d.get("temperature"): plus.append("%d °C" % d["temperature"])
                if d.get("heures"): plus.append("%d h d'utilisation" % d["heures"])
                sd.append(reglage(ic, "%s (%s) — %s" % (d["nom"], d["taille"], et), d["detail"] + ((" · " + " · ".join(plus)) if plus else "")))
        S.en_fond(F.sante_disques, sante)
        c.append(groupe_titre("Événements"))
        c.append(liste); liste.append(info("Chargement…"))
        def charge(L): EV[:] = L; remplir()
        S.en_fond(F.evenements, charge)

    def p_projet(self, c, cle):
        base = os.path.expanduser("~/XIII"); cur = self.cfg.get("projet_actif", "")
        SOUS = ["01_Rushes", "02_Son", "03_Documents", "04_Graphismes", "05_Montage", "06_Exports", "07_Livraison"]
        def activer(nom):
            nom = re.sub(r'[\\/:*?"<>|]', "-", nom).strip()
            if not nom: return
            d = os.path.join(base, nom)
            for x in SOUS: os.makedirs(os.path.join(d, x), exist_ok=True)
            bm = os.path.join(GLib.get_user_config_dir(), "gtk-3.0", "bookmarks"); os.makedirs(os.path.dirname(bm), exist_ok=True)
            try: L = [l for l in open(bm).read().splitlines() if "/XIII/" not in l]
            except OSError: L = []
            L.insert(0, "file://%s Projet %s" % (GLib.uri_escape_string(d, "/", False), nom)); open(bm, "w").write("\n".join(L) + "\n")
            self.regler(projet_actif=nom); self.aller("projet", False)
        h = boite(False, 16, "hero"); h.append(ico("folder-kanban", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label(cur or "Aucun projet actif", "hero-grand"))
        v.append(label(os.path.join(base, cur).replace(os.path.expanduser("~"), "~") if cur else "Le projet actif s'affiche en haut de l'écran, avec ses dossiers prêts.", "attenue")); h.append(v)
        if cur:
            h.append(bouton("Ouvrir", "folder-open", "pilule", taille=14, rappel=lambda: S.detacher(["thunar", os.path.join(base, cur)])))
            h.append(bouton("Désactiver", None, "plat", rappel=lambda: (self.regler(projet_actif=""), self.aller("projet", False))))
        c.append(h)
        c.append(groupe_titre("Nouveau projet"))
        e = Gtk.Entry(placeholder_text="Nom du projet (ex. Concert Dôme de Paris)", hexpand=True)
        r = boite(False, 8, "reglage"); r.append(e); r.append(bouton("Créer et activer", None, "pilule", rappel=lambda: activer(e.get_text()))); c.append(r)
        e.connect("activate", lambda *_: activer(e.get_text()))
        c.append(label("Dossiers créés : " + ", ".join(SOUS), "attenue", "petit", wrap=True))
        try:
            from .widgets import dernier_lien
            o = dernier_lien("project")
            if o:
                n = (o.get("fiche") or {}).get("title") or (o.get("project") or {}).get("name")
                if n: c.append(reglage("download", "Depuis la Suite XIII : « %s »" % n, "Dernière fiche projet exportée (.xiii.json)", droite=bouton("Activer", None, "fantome", rappel=lambda n=n: activer(n))))
        except Exception:
            pass
        exist = sorted(d for d in os.listdir(base) if os.path.isdir(os.path.join(base, d))) if os.path.isdir(base) else []
        if exist:
            c.append(groupe_titre("Projets existants"))
            for d in exist:
                c.append(reglage("folder", d, None, droite=bouton("Actif" if d == cur else "Activer", None, "pilule" if d == cur else "fantome", rappel=lambda d=d: activer(d))))

    def p_tailscale(self, c, cle):
        """Tailscale à la souris : connexion, appareils, sortie Internet."""
        if not shutil.which("tailscale"):
            c.append(info("Tailscale n'est pas installé.")); c.append(reglage("download", "Installer Tailscale", "Logiciels XIII", droite=bouton("Ouvrir", None, "pilule", rappel=lambda: S.detacher("xiii-logiciels")))); return
        try: st = json.loads(S.out(["tailscale", "status", "--json"], 6) or "{}")
        except Exception: st = {}
        etat = st.get("BackendState", "Stopped"); moi = st.get("Self") or {}
        h = boite(False, 16, "hero"); h.append(ico("shield", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Tailscale", "hero-grand"))
        v.append(label({"Running": "Connecté · " + ", ".join(moi.get("TailscaleIPs", [])[:1]), "NeedsLogin": "Connexion au compte nécessaire", "Stopped": "Arrêté"}.get(etat, etat), "attenue")); h.append(v); c.append(h)
        u = pwd.getpwuid(os.getuid()).pw_name
        def connecter():
            self.toast("Connexion à Tailscale…")
            def t():
                # le service ne tourne pas tant qu'on ne s'en sert pas (vieux PC) : il est allumé et gardé au démarrage ici
                S.admin(["sh", "-c", "systemctl enable --now tailscaled && sleep 2 && tailscale set --operator=" + shlex.quote(u)])
                p = subprocess.run(["tailscale", "up", "--timeout=8s"], capture_output=True, text=True, timeout=20)
                m = re.search(r"https://login\.tailscale\.com/\S+", p.stdout + p.stderr)
                return m.group(0) if m else None
            S.en_fond(t, lambda url: (S.detacher(["xdg-open", url]) if isinstance(url, str) else None, GLib.timeout_add_seconds(8, lambda: (self.aller("tailscale", False), False)[1])))
        if etat == "Running":
            c.append(reglage("power", "Tailscale actif", "Ce PC est joignable par vos autres appareils", droite=interrupteur(True, lambda on: S.en_fond(lambda: subprocess.run(["tailscale", "down"]), lambda r: self.aller("tailscale", False)) if not on else None)))
            pairs = list((st.get("Peer") or {}).values())
            c.append(groupe_titre("Vos appareils (%d)" % len(pairs)))
            for p_ in sorted(pairs, key=lambda x: not x.get("Online")):
                c.append(reglage("monitor" if p_.get("OS") in ("linux", "windows", "macOS") else "smartphone", p_.get("HostName", "?"),
                                 "%s · %s · %s" % (", ".join(p_.get("TailscaleIPs", [])[:1]), p_.get("OS", ""), "en ligne" if p_.get("Online") else "hors ligne"),
                                 droite=bouton("Copier l'IP", None, "fantome", rappel=lambda ip=(p_.get("TailscaleIPs") or [""])[0]: Gdk.Display.get_default().get_clipboard().set_text(ip))))
            sorties = [p_ for p_ in pairs if p_.get("ExitNodeOption")]
            if sorties:
                c.append(reglage("globe", "Sortie Internet par un autre appareil", "Comme un VPN : votre trafic passe par cet appareil",
                                 droite=deroulant([("", "Aucune")] + [((p_.get("TailscaleIPs") or [""])[0], p_.get("HostName")) for p_ in sorties], "",
                                                  lambda ip: S.en_fond(lambda: subprocess.run(["tailscale", "set", "--exit-node=" + ip]), lambda r: self.toast("Sortie Internet modifiée")))))
            c.append(reglage("share-2", "Proposer ce PC comme sortie Internet", "Vos appareils peuvent passer par la connexion de ce PC",
                             droite=interrupteur(False, lambda on: S.en_fond(lambda: subprocess.run(["tailscale", "set", "--advertise-exit-node=" + ("true" if on else "false")]), None))))
            from . import reseau as R
            c.append(groupe_titre("Réseau de tournage à distance"))
            nets = R.reseaux_locaux(); annonces = (st.get("Self") or {}).get("PrimaryRoutes") or []
            prefs = json.loads(S.out(["tailscale", "debug", "prefs"], 6) or "{}") if not S.DEMO else {}
            annonces = annonces or prefs.get("AdvertiseRoutes") or []
            c.append(reglage("radio-tower", "Partager le réseau de tournage de ce PC",
                             ("Partagés : " + ", ".join(annonces)) if annonces else ("Réseaux branchés : " + ", ".join(nets) if nets else "Aucun réseau en câble branché"),
                             droite=interrupteur(bool(annonces), lambda on: S.en_fond(R.partager_a_distance, lambda r: (self.toast(("Réseaux partagés : approuvez-les une fois dans la console Tailscale" if on else "Partage arrêté") if r[0] else "Échec : " + r[1]), self.aller("tailscale", False)), nets if on else []))))
            c.append(reglage("house", "Utiliser les réseaux partagés par mes autres PC", "À activer sur le PC de la maison : les appareils du plateau deviennent joignables à leur adresse habituelle",
                             droite=interrupteur(bool(prefs.get("RouteAll")), lambda on: S.en_fond(R.utiliser_reseaux_partages, lambda r: self.toast(("Activé" if on else "Désactivé") if r[0] else "Échec : " + r[1]), on))))
            c.append(info("Une fois le partage activé, ouvrez la console Tailscale › Machines › ce PC › Edit route settings et cochez les réseaux. "
                          "Sous Windows et macOS, les réseaux partagés sont utilisés sans réglage."))
        else:
            c.append(reglage("log-in", "Se connecter à Tailscale", "Le navigateur s'ouvre pour vous connecter (Google, Microsoft, GitHub, Apple…)", droite=bouton("Connecter", None, "pilule", rappel=connecter)))
        c.append(reglage("external-link", "Console Tailscale", "Gérer les appareils et les accès", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher(["xdg-open", "https://login.tailscale.com/admin/machines"]))))

    def p_acquisition(self, c, cle):
        from . import acquisition as A
        bm = A.cartes_blackmagic() if not S.DEMO else ["Blackmagic Design DeckLink Mini Recorder 4K"]
        pil = A.pilote_blackmagic() or S.DEMO
        h = boite(False, 16, "hero"); h.append(ico("video", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Cartes d'acquisition", "hero-grand"))
        v.append(label(" · ".join(bm) if bm else "Aucune carte Blackmagic détectée", "attenue", wrap=True)); h.append(v); c.append(h)
        c.append(groupe_titre("Entrées vidéo reconnues"))
        per = A.peripheriques_video() if not S.DEMO else [("/dev/video0", "USB Video: HDMI Capture"), ("/dev/video42", "Carte d acquisition (OS XIII)")]
        if not per: c.append(info("Aucune entrée vidéo. Les boîtiers HDMI → USB (UVC) et les webcams fonctionnent sans pilote : branchez-les, ils apparaissent ici."))
        for d, n in per:
            c.append(reglage("webcam" if d != A.VIRTUELLE else "cast", n, d + ("  · caméra virtuelle d'OS XIII" if d == A.VIRTUELLE else "  · prête à l'emploi"), droite=label("✓", "accent")))
        c.append(groupe_titre("Blackmagic DeckLink / UltraStudio / Intensity"))
        if not pil:
            c.append(info("Le pilote Blackmagic « Desktop Video » est gratuit mais ne peut pas être livré avec OS XIII. "
                          "1. Téléchargez « Desktop Video pour Linux » sur le site de Blackmagic Design (archive .tar). "
                          "2. Choisissez l'archive ci-dessous : OS XIII installe le pilote et ses dépendances, puis demande un redémarrage."))
            c.append(reglage("external-link", "Page de téléchargement Blackmagic", "blackmagicdesign.com › Support › Desktop Video",
                             droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher(["xdg-open", "https://www.blackmagicdesign.com/support/family/capture-and-playback"]))))
            def choisir():
                d = Gtk.FileDialog(title="Archive Desktop Video (Linux)")
                ff = Gtk.FileFilter(); ff.set_name("Archive Desktop Video"); [ff.add_pattern(p) for p in ("*.tar", "*.tar.gz", "*.tgz", "*.tar.xz")]
                st = Gio.ListStore.new(Gtk.FileFilter); st.append(ff); d.set_filters(st)
                def fini(dlg, res):
                    try: f = dlg.open_finish(res).get_path()
                    except Exception: return
                    self.toast("Installation du pilote Blackmagic… (quelques minutes)")
                    S.en_fond(lambda: subprocess.run(["pkexec", "xiii-acquisition", "desktop-video", f], capture_output=True, text=True),
                              lambda r: (self.toast("Pilote installé : redémarrez le PC" if r.returncode == 0 else (r.stdout.strip().splitlines() or ["Installation annulée ou impossible"])[-1]), self.aller("acquisition", False)))
                d.open(self.win, None, fini)
            c.append(reglage("download", "Installer le pilote Desktop Video", "Depuis l'archive téléchargée chez Blackmagic", droite=bouton("Choisir l'archive…", None, "pilule", rappel=choisir)))
        else:
            c.append(reglage("check", "Pilote Desktop Video", "Installé", droite=bouton("Désinstaller", None, "plat", "danger",
                             rappel=lambda: S.en_fond(lambda: subprocess.run(["pkexec", "xiii-acquisition", "retirer-desktop-video"]).returncode, lambda r: self.aller("acquisition", False)))))
            if os.path.exists("/usr/bin/BlackmagicDesktopVideoSetup"):
                c.append(reglage("settings", "Réglages Blackmagic", "Format vidéo, connecteur d'entrée, mise à jour du firmware", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher("BlackmagicDesktopVideoSetup"))))
        c.append(groupe_titre("Pont vers la caméra virtuelle"))
        c.append(info("MELANGO XIII, OBS, les visioconférences et les navigateurs ne savent lire que des webcams. Le pont recopie l'entrée DeckLink "
                      "dans une caméra virtuelle « Carte d'acquisition (OS XIII) »."))
        if not A.camera_virtuelle() and not S.DEMO:
            c.append(reglage("cast", "Caméra virtuelle", "Module v4l2loopback (installé à la demande)",
                             droite=bouton("Installer", None, "pilule", rappel=lambda: (self.toast("Installation de la caméra virtuelle…"),
                                           S.en_fond(lambda: subprocess.run(["pkexec", "xiii-acquisition", "camera-virtuelle"], capture_output=True).returncode,
                                                     lambda r: (self.toast("Caméra virtuelle prête" if r == 0 else "Installation annulée ou impossible"), self.aller("acquisition", False)))))))
        elif not pil:
            c.append(info("Installez d'abord le pilote Desktop Video pour activer le pont."))
        else:
            n = max(1, A.nb_entrees_decklink()) if not S.DEMO else 2
            etat = {"entree": str(self.cfg.get("decklink_entree", 0)), "mode": self.cfg.get("decklink_mode", "auto")}
            c.append(reglage("plug", "Entrée de la carte", None, droite=deroulant([(str(i), "Entrée %d" % (i + 1)) for i in range(n)], etat["entree"],
                             lambda v: (etat.__setitem__("entree", v), self.regler(decklink_entree=int(v))))))
            c.append(reglage("film", "Format du signal", None, droite=deroulant(A.MODES, etat["mode"], lambda v: (etat.__setitem__("mode", v), self.regler(decklink_mode=v)))))
            actif = A.pont_actif() or (S.DEMO and False)
            def basculer(on):
                if on:
                    if not A.gst_decklink(): self.toast("Module GStreamer DeckLink absent"); return
                    A.pont_demarrer(int(etat["entree"]), etat["mode"]); self.toast("Pont actif : choisissez « Carte d'acquisition (OS XIII) » comme caméra")
                else:
                    A.pont_arreter()
                self.regler(decklink_pont=on)
            c.append(reglage("cast", "Envoyer la carte vers la caméra virtuelle", "Relancé automatiquement à l'ouverture de session",
                             droite=interrupteur(bool(actif), basculer)))

    def p_outilsprod(self, c, cle):
        cfg = self.cfg
        c.append(groupe_titre("Horloge timecode"))
        c.append(reglage("clock", "Afficher le timecode en haut de l'écran", "HH:MM:SS:II calé sur l'heure système (synchronisée par Internet)",
                         droite=interrupteur(cfg.get("timecode", False), lambda on: self.regler(timecode=on))))
        c.append(reglage("film", "Images par seconde", None, droite=deroulant([(str(f), "%s i/s" % f) for f in (24, 25, 30, 50, 60)], str(cfg.get("timecode_fps", 25)),
                                                                              lambda v: self.regler(timecode_fps=int(v)))))
        c.append(reglage("radio", "Source du timecode", "Horloge synchronisée ou LTC reçu, partagé avec la Suite XIII",
                         droite=deroulant([("horloge", "Horloge de l'ordinateur"), ("ltc", "LTC reçu (sinon horloge)")], cfg.get("timecode_source", "horloge"), lambda v: self.regler(timecode_source=v))))
        c.append(info("Pour caler plusieurs PC d'un plateau : activez « Régler l'heure automatiquement » (Heure et langue) sur chacun."))
        c.append(groupe_titre("Timecode LTC (entrée audio)"))
        c.append(reglage("audio-waveform", "Lire le timecode d'une entrée son", "LTC d'une caméra ou d'un générateur : grand affichage et widget",
                         droite=bouton("Ouvrir", None, "pilule", rappel=lambda: S.detacher("xiii-timecode"))))
        c.append(groupe_titre("Vérification des copies de rushes"))
        c.append(reglage("hash", "Vérifier une copie de cartes", "Sommes de contrôle et rapport MHL ; aussi au clic droit sur un dossier",
                         droite=bouton("Ouvrir", None, "pilule", rappel=lambda: S.detacher("xiii-somme"))))
        c.append(groupe_titre("Santé du PC"))
        c.append(reglage("heart-pulse", "Note de forme et conseils", "Mémoire, disque, température, batterie…", droite=bouton("Voir", None, "fantome", rappel=lambda: S.detacher(["xiii-bilan", "--sante"]))))

    def p_haut(self, c, cle):
        cfg = self.cfg
        c.append(reglage("layout-grid", "Applis ouvertes", "Petites icônes à gauche de Rechercher : un clic réduit ou rouvre la fenêtre",
                         droite=interrupteur(cfg.get("haut_applis", False), lambda on: self.regler(haut_applis=on))))
        c.append(reglage("app-window", "Titre de la fenêtre active", "Affiché à gauche de la barre du haut", droite=interrupteur(cfg["haut_titre"], lambda on: self.regler(haut_titre=on))))
        c.append(reglage("clock", "Afficher les secondes", "", droite=interrupteur(cfg["haut_secondes"], lambda on: self.regler(haut_secondes=on))))
        c.append(reglage("clock", "Format 24 heures", "", droite=interrupteur(cfg["horloge_24h"], lambda on: self.regler(horloge_24h=on))))
        c.append(reglage("battery-full", "Pourcentage de batterie", "", droite=interrupteur(cfg["haut_pourcentage"], lambda on: self.regler(haut_pourcentage=on))))
        c.append(reglage("wifi", "Style des indicateurs", "Wi-Fi, son et batterie : icône, rond (jauge), barre, pourcentage ou minimal",
                         droite=deroulant([("icone", "Icône"), ("rond", "Rond"), ("barre", "Barre"), ("pourcentage", "Pourcentage"), ("minimal", "Minimal")],
                                          cfg.get("indic_style", "icone"), lambda v: self.regler(indic_style=v))))
        c.append(reglage("minimize-2", "Petites icônes de notification", "Wi-Fi, son, batterie et icônes des applis en fond (Discord, Steam…) plus discrètes",
                         droite=interrupteur(cfg.get("notif_petites", True), lambda on: self.regler(notif_petites=on))))
        c.append(reglage("film", "Horloge timecode", "HH:MM:SS:II au centre de la barre", droite=interrupteur(cfg.get("timecode", False), lambda on: self.regler(timecode=on))))
        c.append(info("Clic gauche sur une icône de la barre du haut : réglage rapide. Clic droit : la page complète des paramètres."))

    def p_polices(self, c, cle):
        cfg = self.cfg
        fams = sorted({f.get_name() for f in Gtk.Label().get_pango_context().list_families()})
        choix = [f for f in ("IBM Plex Sans", "Noto Sans", "DejaVu Sans", "Cantarell", "Liberation Sans", "Ubuntu") if f in fams] or fams[:10]
        if cfg["police"] not in choix: choix.insert(0, cfg["police"])
        c.append(reglage("type", "Police de l'interface", "", droite=deroulant([(f, f) for f in choix], cfg["police"], lambda v: self.regler(police=v), 240)))
        self.p_texte(c, cle)

    def p_texte(self, c, cle):
        cfg = self.cfg
        ex = label("Aperçu : Portez ce vieux whisky au juge blond qui fume.", wrap=True); c.append(boite(False, 0, "reglage")); c.get_last_child().append(ex)
        c.append(reglage("type", "Taille du texte", "Agrandit le texte des applications", droite=dim(curseur(cfg["taille_texte"] * 100, lambda v: self.regler(taille_texte=round(v / 100, 2)), 80, 160, 5, 600), 280)))

    def p_curseur(self, c, cle):
        c.append(reglage("mouse-pointer-2", "Taille du pointeur", "Appliquée à la prochaine connexion pour toutes les applications",
                         droite=deroulant([(str(s), n) for s, n in ((24, "Normale"), (32, "Grande"), (48, "Très grande"), (64, "Énorme"))], str(self.cfg["curseur_taille"]),
                                          lambda v: self.regler(curseur_taille=int(v)))))

    def p_demarrage(self, c, cle):
        cur = S.out(["plymouth-set-default-theme"]) or "xiii"
        # animation appliquée : son nom, une image et l'aperçu en grand
        h = boite(False, 14, "carte")
        vg = A.vignette(cur)
        if vg:
            pic = Gtk.Picture.new_for_filename(vg); pic.set_content_fit(Gtk.ContentFit.CONTAIN); pic.set_size_request(200, 112); pic.add_css_class("miniature"); pic.add_css_class("apercu-noir"); h.append(pic)
        col = boite(True, 4, valign=Gtk.Align.CENTER, hexpand=True)
        col.append(label("Animation de démarrage appliquée", "petit", "attenue")); col.append(label(A.nom_lisible(cur), "gras"))
        col.append(label("Elle s'affiche au prochain démarrage, avant l'écran de connexion.", "petit", "attenue", wrap=True))
        rb = boite(False, 6); rb.append(bouton("Aperçu", "play", "pilule", rappel=lambda: A.fenetre_apercu(self.win, A.nom_lisible(cur), theme=cur)))
        rb.append(bouton("Importer une vidéo ou un GIF…", "upload", "fantome", rappel=lambda: S.detacher("xiii-demarrage"))); col.append(rb); h.append(col)
        c.append(h)
        from .lancement_boot import VARIANTES as LANCEMENTS
        c.append(groupe_titre("Lancement XIII"))
        g0 = Gtk.FlowBox(max_children_per_line=3, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True)
        for nom, titre, desc in LANCEMENTS:
            th = "xiii-lancement-" + nom; d = "/usr/share/plymouth/themes/" + th
            imgs = sorted(glob.glob(d + "/f-*.png"))
            if not imgs: continue
            carte = boite(True, 6, "carte")
            pic = Gtk.Picture.new_for_filename(imgs[len(imgs) * 3 // 4]); pic.set_content_fit(Gtk.ContentFit.COVER); pic.set_size_request(220, 124); pic.add_css_class("miniature"); carte.append(pic)
            carte.append(label(titre + ("  ✓" if cur == th else ""), "gras")); carte.append(label(desc, "petit", "attenue", wrap=True))
            rb = boite(False, 6)
            rb.append(bouton("Aperçu", "play", "fantome", rappel=lambda th=th, t=titre: A.fenetre_apercu(self.win, t, theme=th)))
            rb.append(bouton("Actuelle" if cur == th else "Utiliser", None, "pilule" if cur == th else "fantome", rappel=lambda th=th: self.appliquer_animation(th)))
            carte.append(rb); g0.append(carte)
        c.append(g0)
        from .ascii_boot import VARIANTES
        c.append(groupe_titre("Logo XIII en ASCII"))
        g = Gtk.FlowBox(max_children_per_line=3, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True)
        for nom, titre, desc in VARIANTES:
            th = "xiii-ascii-" + nom; d = "/usr/share/plymouth/themes/" + th
            imgs = sorted(glob.glob(d + "/f-*.png"))
            carte = boite(True, 6, "carte")
            if imgs:
                pic = Gtk.Picture.new_for_filename(imgs[len(imgs) * 2 // 3]); pic.set_content_fit(Gtk.ContentFit.COVER); pic.set_size_request(220, 124); pic.add_css_class("miniature"); carte.append(pic)
            carte.append(label(titre + ("  ✓" if cur == th else ""), "gras")); carte.append(label(desc, "petit", "attenue", wrap=True))
            rb = boite(False, 6)
            rb.append(bouton("Aperçu", "play", "fantome", rappel=lambda th=th, t=titre: A.fenetre_apercu(self.win, t, theme=th)))
            rb.append(bouton("Actuelle" if cur == th else "Utiliser", None, "pilule" if cur == th else "fantome", rappel=lambda th=th: self.appliquer_animation(th)))
            carte.append(rb); g.append(carte)
        c.append(g)
        # ---- store d'animations (façon Bazzite)
        cat = A.catalogue()
        c.append(groupe_titre("Store d'animations (%d)" % len(cat)))
        if not cat:
            c.append(info("Le catalogue d'animations n'est pas disponible sur cette version : faites une mise à jour d'OS XIII."))
            return
        c.append(info("Animations libres de la collection adi1090x (licence GPL). Survolez une vignette pour la voir bouger, « Aperçu » pour la voir en grand."))
        g2 = Gtk.FlowBox(max_children_per_line=3, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True)
        for t in cat:
            carte = boite(True, 6, "carte")
            lec = A.Lecteur(220, 124); lec.add_css_class("miniature"); carte.append(lec)
            def charger(lec=lec, url=t["apercu"]):
                S.en_fond(A.apercu_local, lambda f, lec=lec: lec.gif(f, jouer=False) if isinstance(f, str) else None, url)
            charger()
            mv = Gtk.EventControllerMotion()
            mv.connect("enter", lambda *_ , lec=lec, url=t["apercu"]: lec.gif(os.path.join(A.CACHE, os.path.basename(url))) if os.path.exists(os.path.join(A.CACHE, os.path.basename(url))) else None)
            mv.connect("leave", lambda *_ , lec=lec, url=t["apercu"]: (lec.stop(), lec.gif(os.path.join(A.CACHE, os.path.basename(url)), jouer=False)) if os.path.exists(os.path.join(A.CACHE, os.path.basename(url))) else None)
            lec.add_controller(mv)
            ok = A.installe(t["dossier"])
            carte.append(label(t["nom"] + ("  ✓" if cur == t["dossier"] else ""), "gras"))
            rb = boite(False, 6)
            rb.append(bouton("Aperçu", "play", "fantome", rappel=lambda t=t: S.en_fond(A.apercu_local, lambda f, t=t: A.fenetre_apercu(self.win, t["nom"], gif=f) if isinstance(f, str) else self.toast("Aperçu indisponible (connexion Internet ?)"), t["apercu"])))
            if ok: rb.append(bouton("Actuelle" if cur == t["dossier"] else "Utiliser", None, "pilule" if cur == t["dossier"] else "fantome", rappel=lambda d=t["dossier"]: self.appliquer_animation(d)))
            else: rb.append(bouton("Installer", "download", "pilule", rappel=lambda d=t["dossier"], n=t["nom"]: self.installer_animation(d, n)))
            carte.append(rb); g2.append(carte)
        c.append(g2)

    def appliquer_animation(self, th):
        self.toast("Application de l'animation… (une minute)")
        S.en_fond(S.admin, lambda r: (self.toast("Animation appliquée au prochain démarrage" if r[0] else "Annulé"), self.aller("demarrage", False)), ["xiii-demarrage-appliquer", th])

    def installer_animation(self, d, nom):
        self.toast("Téléchargement de « %s »… (mot de passe administrateur)" % nom)
        S.progres("xiii-parametres.desktop", 0.05)
        def t():
            p = subprocess.Popen(["pkexec", "/usr/local/sbin/xiii-animation-installer", d], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for l in p.stdout:
                m = re.match(r"PROGRES (\d+) (\d+)", l)
                if m: S.progres("xiii-parametres.desktop", int(m.group(1)) / int(m.group(2)))
            return p.wait()
        S.en_fond(t, lambda r: (S.progres("xiii-parametres.desktop", None), self.toast(("« %s » installée et appliquée" % nom) if r == 0 else "Installation annulée ou impossible"), self.aller("demarrage", False)))

    # ================================================================== APPLICATIONS
    def p_apps(self, c, cle):
        from .windows import applis_windows, desinstaller as des_win
        L = applis_windows()
        c.append(groupe_titre("Applications Windows"))
        c.append(reglage("app-window", "Installer un logiciel Windows", "Double-cliquez sur un .exe ou un .msi, ou choisissez-le ici", droite=bouton("Choisir…", None, "pilule", rappel=lambda: S.detacher("xiii-windows"))))
        for a in L:
            def suppr(a=a):
                confirmer(self.win, "Désinstaller « %s » ?" % a["nom"], "Le logiciel, ses réglages et ses fichiers dans son disque C: seront supprimés.", "Désinstaller",
                          lambda _: S.en_fond(des_win, lambda r: (self.toast("%s désinstallé" % a["nom"]), self.aller("apps", False)), a))
            dr = boite(False, 6)
            dr.append(bouton(None, "folder", "plat", taille=15, tip="Ouvrir son disque C:", rappel=lambda a=a: S.detacher(["xdg-open", os.path.join(a["prefixe"], "drive_c")])))
            dr.append(bouton("Désinstaller", None, "fantome", rappel=suppr))
            gi_ = Gio.FileIcon.new(Gio.File.new_for_path(a["icone"])) if a.get("icone") and os.path.exists(a["icone"]) else None
            c.append(reglage("app-window" if not gi_ else None, a["nom"], "Application Windows · " + ("installée" if a.get("type") == "installeur" else "portable"), droite=dr, gicon=gi_))
        c.append(groupe_titre("Applications Linux"))
        e = Gtk.SearchEntry(placeholder_text="Rechercher une application"); c.append(e)
        zone = boite(True, 3); c.append(zone)
        tous = apps.toutes()
        def rendu(*_):
            vider(zone); q = e.get_text().lower()
            for a in tous:
                if q and q not in a.get_display_name().lower(): continue
                dr = boite(False, 6)
                dr.append(bouton(None, "app-window", "plat", taille=15, tip="Ouvrir", rappel=lambda a=a: apps.lancer(a)))
                if not (a.get_id() or "").startswith("xiii-"):
                    dr.append(bouton("Désinstaller", None, "fantome", rappel=lambda a=a: self.desinstaller(a)))
                else:
                    dr.append(label("Intégrée à OS XIII", "attenue", "petit"))
                zone.append(reglage(None, a.get_display_name(), a.get_description() or a.get_id(), droite=dr, gicon=a.get_icon()))
        e.connect("search-changed", rendu); rendu()

    def desinstaller(self, a):
        f = a.get_filename() or ""
        pq = S.out(["dpkg", "-S", f]).split(":")[0] if f else ""
        if not pq:
            self.toast("Impossible de trouver le paquet de cette application"); return
        def ok(_):
            self.toast("Désinstallation de %s…" % a.get_display_name())
            S.en_fond(S.admin, lambda r: (self.toast("Désinstallée" if not isinstance(r, Exception) and r[0] else "Échec"), self.aller("apps", False)),
                      ["apt-get", "remove", "-y", pq])
        confirmer(self.win, "Désinstaller « %s » ?" % a.get_display_name(), "Le paquet %s sera supprimé." % pq, "Désinstaller", ok)

    def p_defaut(self, c, cle):
        for ic, nom, mime in (("globe", "Navigateur web", "x-scheme-handler/https"), ("folder", "Fichiers", "inode/directory"),
                              ("file-text", "Éditeur de texte", "text/plain"), ("image", "Visionneuse d'images", "image/png"),
                              ("film", "Lecteur vidéo", "video/mp4"), ("headphones", "Lecteur audio", "audio/mpeg"), ("file-text", "Lecteur PDF", "application/pdf")):
            L = Gio.AppInfo.get_all_for_type(mime); d = Gio.AppInfo.get_default_for_type(mime, False)
            if not L: continue
            def poser(v, mime=mime, L=L):
                for x in L:
                    if x.get_id() == v:
                        x.set_as_default_for_type(mime)
                        if mime.startswith("x-scheme-handler/https"): x.set_as_default_for_type("x-scheme-handler/http"); x.set_as_default_for_type("text/html")
                        if mime == "image/png":
                            for m in ("image/jpeg", "image/webp", "image/gif"): x.set_as_default_for_type(m)
                        if mime == "video/mp4":
                            for m in ("video/x-matroska", "video/quicktime", "video/webm"): x.set_as_default_for_type(m)
            c.append(reglage(ic, nom, mime, droite=deroulant([(x.get_id(), x.get_display_name()) for x in L], d.get_id() if d else L[0].get_id(), poser, 260)))

    def p_autostart(self, c, cle):
        perso = os.path.join(GLib.get_user_config_dir(), "autostart"); os.makedirs(perso, exist_ok=True)
        vus = {}
        for p in sorted(glob.glob("/etc/xdg/autostart/*.desktop")) + sorted(glob.glob(perso + "/*.desktop")):
            vus[os.path.basename(p)] = p
        if not vus: c.append(info("Aucune application au démarrage."))
        for b, p in sorted(vus.items()):
            try: a = Gio.DesktopAppInfo.new_from_filename(p)
            except Exception: a = None
            if not a: continue
            kf = GLib.KeyFile()
            try: kf.load_from_file(p, GLib.KeyFileFlags.NONE); cache = kf.get_boolean("Desktop Entry", "Hidden")
            except Exception: cache = False
            def bascule(on, b=b, p=p):
                dest = os.path.join(perso, b)
                txt = open(p).read()
                txt = re.sub(r"(?m)^Hidden=.*\n?", "", txt).rstrip("\n") + ("\n" if on else "\nHidden=true\n")
                open(dest, "w").write(txt)
            c.append(reglage(None, a.get_display_name(), a.get_description() or b, droite=interrupteur(not cache, bascule), gicon=a.get_icon()))

    # ================================================================== COMPTES
    def p_compte(self, c, cle):
        u = pwd.getpwuid(os.getuid()); nom = u.pw_gecos.split(",")[0] or u.pw_name
        h = boite(False, 20, "hero"); h.append(avatar(96, nom))
        v = boite(True, 4, valign=Gtk.Align.CENTER); v.append(label(nom, "hero-grand")); v.append(label("Compte local · administrateur", "attenue")); h.append(v); c.append(h)
        c.append(reglage("image", "Votre photo", "Utilisée dans le menu Démarrer et à la connexion",
                         droite=bouton("Choisir une photo", None, "pilule", rappel=self.photo)))
        c.append(reglage("user", "Nom affiché", nom, droite=bouton("Modifier", None, "fantome", rappel=lambda: demander(self.win, "Nom affiché", "Votre nom", nom,
                         lambda n: S.en_fond(S.admin, lambda r: (self.maj_compte(), self.aller("compte", False)), ["usermod", "-c", n, u.pw_name])))))
        c.append(reglage("lock", "Options de connexion", "Mot de passe, connexion automatique", clic=lambda: self.aller("connexion")))

    def photo(self):
        d = Gtk.FileDialog(title="Choisir une photo")
        ff = Gtk.FileFilter(); ff.set_name("Images"); ff.add_mime_type("image/*")
        st = Gio.ListStore.new(Gtk.FileFilter); st.append(ff); d.set_filters(st)
        def fini(dlg, res):
            try: f = dlg.open_finish(res)
            except Exception: return
            try:
                from gi.repository import GdkPixbuf
                pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(f.get_path(), 256, 256, True); pb.savev(os.path.expanduser("~/.face"), "png", [], [])
            except Exception:
                shutil.copy(f.get_path(), os.path.expanduser("~/.face"))
            self.maj_compte(); self.aller("compte", False); self.toast("Photo mise à jour")
        d.open(self.win, None, fini)

    def p_connexion(self, c, cle):
        u = pwd.getpwuid(os.getuid()).pw_name
        c.append(reglage("lock", "Mot de passe", "Changer le mot de passe de votre compte", droite=bouton("Modifier", None, "pilule", rappel=lambda: self.mdp(u))))
        auto = False
        for f in glob.glob("/etc/lightdm/lightdm.conf.d/*.conf"):
            try:
                if re.search(r"^autologin-user=%s" % u, open(f).read(), re.M): auto = True
            except OSError: pass
        c.append(groupe_titre("Écran de connexion"))
        c.append(info("Au démarrage, choisissez votre compte puis connectez-vous au choix par mot de passe, empreinte ou visage "
                      "(enregistrés plus bas). Le mot de passe marche toujours. L'écran affiche votre fond d'écran et votre photo de compte."))
        c.append(reglage("monitor", "Voir l'écran de connexion", "Aperçu avec des comptes fictifs (mot de passe « xiii »), Échap ou une connexion pour quitter",
                         droite=bouton("Aperçu", None, "fantome", rappel=lambda: subprocess.Popen(["env", "XIII_DEMO=1", "xiii-accueil"]))))
        c.append(reglage("log-out", "Connexion automatique", "Ouvrir la session sans passer par l'écran de connexion au démarrage",
                         droite=interrupteur(auto, lambda on: S.en_fond(S.admin, lambda r: self.toast("Enregistré"),
                                                                       ("printf '[Seat:*]\\nautologin-user=%s\\nautologin-session=xiii\\n' > /etc/lightdm/lightdm.conf.d/60-autologin.conf" % u) if on
                                                                       else "rm -f /etc/lightdm/lightdm.conf.d/60-autologin.conf"))))
        sans = False
        try: sans = S.out(["passwd", "-S", u]).split()[1] == "NP"
        except Exception: pass
        c.append(reglage("lock-open", "Sans mot de passe", "Ouvrir la session et déverrouiller sans mot de passe (déconseillé sur un portable)",
                         droite=interrupteur(sans, lambda on: S.en_fond(S.admin, lambda r: self.toast("Compte sans mot de passe" if on else "Choisissez un mot de passe"),
                                                                      ["passwd", "-d", u]) if on else self.mdp(u))))
        c.append(reglage("timer", "Verrouillage automatique", "", clic=lambda: self.aller("alimentation")))
        # empreinte digitale
        c.append(groupe_titre("Empreinte digitale"))
        lecteur = S.DEMO or (shutil.which("fprintd-list") and "no devices" not in S.out(["fprintd-list", u], 4).lower() and S.out(["fprintd-list", u], 4).strip() != "")
        if not shutil.which("fprintd-enroll"):
            c.append(info("Le service d'empreinte (fprintd) n'est pas installé."))
        elif not lecteur:
            c.append(info("Aucun lecteur d'empreinte détecté sur ce PC."))
        else:
            doigts = [l.split("-", 1)[1].strip() if "-" in l else l.strip() for l in S.out(["fprintd-list", u], 4).splitlines() if l.strip().startswith("-")]
            c.append(reglage("fingerprint", "Empreintes enregistrées", ", ".join(NOMS_DOIGTS.get(d, d) for d in doigts) or "Aucune",
                             droite=bouton("Ajouter un doigt", None, "pilule", rappel=lambda: self.empreinte(u))))
            if doigts:
                c.append(reglage("trash-2", "Effacer mes empreintes", "", droite=bouton("Effacer", None, "plat", "danger",
                                 rappel=lambda: S.en_fond(lambda: S.sh(["fprintd-delete", u]), lambda r: self.aller("connexion", False)))))
            c.append(info("L'empreinte sert à la connexion, au déverrouillage et aux demandes administrateur."))
        # visage (webcam)
        c.append(groupe_titre("Reconnaissance du visage"))
        try:
            import importlib.util; cv = importlib.util.find_spec("cv2") is not None
        except Exception: cv = False
        modeles = all(os.path.exists("/usr/share/xiii/visage/" + m) for m in ("face_detection_yunet_2023mar.onnx", "face_recognition_sface_2021dec.onnx"))
        cam = bool(glob.glob("/dev/video[0-9]*")) or S.DEMO
        if not (cv or S.DEMO):
            def inst():
                self.toast("Installation de la reconnaissance du visage…")
                S.en_fond(lambda: subprocess.run(["pkexec", "sh", "-c", "apt-get update -qq; DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends python3-opencv python3-numpy"]).returncode,
                          lambda r: (self.toast("Installé" if r == 0 else "Installation annulée ou impossible"), self.aller("connexion", False)))
            c.append(reglage("scan-face" if os.path.exists(theme.LUCIDE + "/scan-face.svg") else "user", "Installer la reconnaissance du visage", "OpenCV, environ 100 Mo",
                             droite=bouton("Installer", None, "pilule", rappel=inst)))
        elif not modeles and not S.DEMO:
            c.append(info("Les modèles de reconnaissance sont absents : relancez une mise à jour d'OS XIII (Paramètres › Mises à jour)."))
        elif not cam:
            c.append(info("Aucune webcam détectée sur ce PC."))
        else:
            fait = os.path.exists(os.path.expanduser("~/.local/share/xiii/visage.npy"))
            c.append(reglage("scan-face" if os.path.exists(theme.LUCIDE + "/scan-face.svg") else "user", "Mon visage", "Enregistré" if fait else "Pas encore enregistré",
                             droite=bouton("Recommencer" if fait else "Enregistrer mon visage", None, "pilule", rappel=self.visage)))
            if fait:
                c.append(reglage("trash-2", "Effacer mon visage", "", droite=bouton("Effacer", None, "plat", "danger",
                                 rappel=lambda: S.en_fond(lambda: S.sh(["xiii-visage", "effacer"]), lambda r: self.aller("connexion", False)))))
            c.append(info("Avec une webcam ordinaire, une photo de vous pourrait suffire à tromper la reconnaissance : gardez un mot de passe sur un PC qui sort du bureau."))
        c.append(groupe_titre("Au verrouillage"))
        c.append(info("Tapez votre mot de passe, ou appuyez simplement sur Entrée : OS XIII regarde alors la caméra (visage), puis attend votre doigt sur le lecteur (empreinte)."))
        c.append(reglage("shield-check", "Tester le déverrouillage", "Essai comme sur l'écran verrouillé : visage, puis empreinte",
                         droite=bouton("Tester", None, "fantome", rappel=self.tester_verrou)))
        c.append(info("Quoi qu'il arrive, le mot de passe reste accepté immédiatement : la caméra ou le lecteur ne peuvent plus bloquer l'écran verrouillé."))

    def tester_verrou(self):
        d = Gtk.Window(transient_for=self.win, modal=True, title="Test du déverrouillage", default_width=420); d.add_css_class("parametres")
        v = boite(True, 12, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label("Test du déverrouillage", "page-titre"))
        msg = label("Regardez la caméra, puis posez un doigt enregistré sur le lecteur si on vous le demande…", "attenue", wrap=True); v.append(msg)
        sp = Gtk.Spinner(spinning=True, halign=Gtk.Align.CENTER); sp.set_size_request(32, 32); v.append(sp)
        r = boite(False, 8, halign=Gtk.Align.END); r.append(bouton("Fermer", None, "fantome", rappel=d.close)); v.append(r)
        d.set_child(v); d.present()
        def essai():
            t = time.time()
            env = dict(os.environ, PAM_USER=pwd.getpwuid(os.getuid()).pw_name)
            try: rc = subprocess.run(["/usr/local/lib/xiii/verrou-biometrie"], env=env, timeout=25, capture_output=True).returncode
            except subprocess.TimeoutExpired: rc = 99
            return rc, time.time() - t
        def fin(res):
            sp.set_spinning(False); sp.set_visible(False)
            if isinstance(res, Exception): msg.set_text("Le test n'a pas pu se lancer : %s" % res); return
            rc, dt = res
            if rc == 0: msg.set_text("Reconnu en %.1f s : le déverrouillage par visage ou empreinte fonctionne." % dt)
            elif rc == 99: msg.set_text("Pas de réponse au bout de 25 s : la caméra ou le lecteur ne répond pas. Le mot de passe, lui, marche toujours.")
            else: msg.set_text("Non reconnu (%.1f s). Vérifiez l'éclairage ou réenregistrez votre visage / votre empreinte. Le mot de passe marche toujours." % dt)
        S.en_fond(essai, fin)

    def empreinte(self, u):
        d = Gtk.Window(transient_for=self.win, modal=True, title="Empreinte digitale", default_width=420); d.add_css_class("parametres")
        v = boite(True, 12, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label("Ajouter une empreinte", "page-titre"))
        choix = list(NOMS_DOIGTS.items()); etat = {"doigt": "right-index-finger"}
        v.append(deroulant([(k, n) for k, n in choix], etat["doigt"], lambda x: etat.__setitem__("doigt", x)))
        im = ico("fingerprint", 72, "d"); v.append(im)
        msg = label("Choisissez le doigt, puis « Commencer ».", "attenue", wrap=True, xalign=0.5); v.append(msg)
        pb = Gtk.ProgressBar(); v.append(pb)
        r = boite(False, 8, halign=Gtk.Align.END)
        def lancer():
            import subprocess
            p = subprocess.Popen(["fprintd-enroll", "-f", etat["doigt"], u], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            n = [0]
            def lire(src, cond):
                l = p.stdout.readline()
                if not l: return False
                if "enroll-stage-passed" in l: n[0] += 1; pb.set_fraction(min(1, n[0] / 8)); msg.set_text("Encore… levez puis reposez le doigt.")
                elif "enroll-retry" in l or "enroll-swipe-too-short" in l or "finger-not-centered" in l: msg.set_text("Recommencez : doigt bien à plat, au centre.")
                elif "enroll-completed" in l: pb.set_fraction(1); msg.set_text("Empreinte enregistrée ✓"); GLib.timeout_add(1200, lambda: (d.close(), self.aller("connexion", False), False)[2])
                elif "enroll-failed" in l or "error" in l.lower(): msg.set_text("Échec de l'enregistrement. Réessayez.")
                return True
            GLib.io_add_watch(p.stdout, GLib.IO_IN | GLib.IO_HUP, lire)
            msg.set_text("Posez le doigt sur le lecteur.")
        r.append(bouton("Fermer", None, "fantome", rappel=d.close)); r.append(bouton("Commencer", None, "pilule", rappel=lancer)); v.append(r)
        d.set_child(v); d.present()

    def visage(self):
        d = Gtk.Window(transient_for=self.win, modal=True, title="Reconnaissance du visage", default_width=420); d.add_css_class("parametres")
        v = boite(True, 12, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label("Enregistrer mon visage", "page-titre"))
        v.append(ico("scan-face" if os.path.exists(theme.LUCIDE + "/scan-face.svg") else "user", 72, "d"))
        msg = label("Placez-vous face à la caméra, bien éclairé, puis « Commencer ».", "attenue", wrap=True, xalign=0.5); v.append(msg)
        pb = Gtk.ProgressBar(); v.append(pb)
        r = boite(False, 8, halign=Gtk.Align.END)
        def lancer():
            p = subprocess.Popen(["xiii-visage", "enregistrer"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            def lire(src, cond):
                l = p.stdout.readline()
                if not l: return False
                if l.startswith("ETAPE "): msg.set_text(l[6:].strip())
                elif l.startswith("PROGRES "): a, b = l.split()[1:3]; pb.set_fraction(int(a) / int(b))
                elif l.startswith("ERREUR "): msg.set_text("Échec : " + l[7:].strip())
                elif l.startswith("FINI"): pb.set_fraction(1); msg.set_text("Visage enregistré"); GLib.timeout_add(1200, lambda: (d.close(), self.aller("connexion", False), False)[2])
                return True
            GLib.io_add_watch(p.stdout, GLib.IO_IN | GLib.IO_HUP, lire)
        r.append(bouton("Fermer", None, "fantome", rappel=d.close)); r.append(bouton("Commencer", None, "pilule", rappel=lancer)); v.append(r)
        d.set_child(v); d.present()

    def p_utilisateurs(self, c, cle):
        moi = pwd.getpwuid(os.getuid()).pw_name
        admins = set(grp.getgrnam("sudo").gr_mem) if "sudo" in [g.gr_name for g in grp.getgrall()] else set()
        L = [u for u in pwd.getpwall() if 1000 <= u.pw_uid < 60000 and u.pw_shell not in ("/usr/sbin/nologin", "/bin/false")] if not S.DEMO else []
        c.append(info("Chaque personne a son compte : ses fichiers, ses réglages, son thème, son mot de passe. Les comptes apparaissent sur l'écran de connexion."))
        for u in L:
            nom = u.pw_gecos.split(",")[0] or u.pw_name
            r = reglage("user", nom, "%s · %s" % (u.pw_name, "administrateur" if u.pw_name in admins else "standard") + (" · vous" if u.pw_name == moi else ""),
                        droite=None if u.pw_name == moi else bouton("Supprimer", None, "plat", "danger", rappel=lambda n=u.pw_name: self.supprimer_compte(n)))
            c.append(r)
        c.append(reglage("user-plus", "Ajouter un compte", "Pour un membre de la famille, de l'équipe, ou un compte invité", droite=bouton("Ajouter", None, "pilule", rappel=self.nouveau_compte)))

    def p_famille(self, c, cle):
        from . import parental as PA
        moi = pwd.getpwuid(os.getuid()).pw_name
        admins = set(grp.getgrnam("sudo").gr_mem) if "sudo" in [g.gr_name for g in grp.getgrall()] else set()
        L = [u for u in pwd.getpwall() if 1000 <= u.pw_uid < 60000 and u.pw_shell not in ("/usr/sbin/nologin", "/bin/false") and u.pw_name != moi and u.pw_name not in admins]
        if S.DEMO: L = [pwd.struct_passwd(("lea", "x", 1001, 1001, "Léa", "/home/lea", "/bin/bash"))]
        c.append(info("Pour les comptes standard (non administrateurs) : heures où l'ordinateur peut être utilisé, temps maximum par jour (5 min de préavis, "
                      "puis la session se ferme), sites pour adultes bloqués et recherche sûre imposée. Seul un administrateur peut changer ces réglages."))
        c.append(reglage("user-plus", "Créer un compte enfant", "Un compte standard, puis activez le contrôle parental ci-dessous", droite=bouton("Créer", None, "pilule", rappel=self.nouveau_compte)))
        if not L: c.append(info("Aucun compte standard pour l'instant.")); return
        conf = PA.charger()
        for u in L:
            nom = u.pw_gecos.split(",")[0] or u.pw_name; r = json.loads(json.dumps(PA.DEFAUT)); r.update(conf.get(u.pw_name, {})); actif = u.pw_name in conf and r.get("on", True)
            c.append(groupe_titre(nom))
            auj = PA.usage().get(u.pw_name, 0)
            zone = boite(True, 6)
            def enregistrer(u=u, r=r, on=None):
                if on is not None: r["on"] = on
                S.en_fond(lambda: subprocess.run(["pkexec", "/usr/local/bin/xiii-parental", "--regler", u.pw_name, json.dumps(r)]).returncode,
                          lambda code: (self.toast("Contrôle parental enregistré" if code == 0 else "Non enregistré"), self.aller("famille", False)))
            c.append(reglage("shield", "Contrôle parental", "Aujourd'hui : %s devant l'écran" % PA.duree(auj) + ((" · reste %s" % PA.duree(PA.restant(u.pw_name))) if actif and PA.restant(u.pw_name) else ""),
                             droite=interrupteur(actif, lambda on, enregistrer=enregistrer: enregistrer(on=on))))
            if not actif: continue
            for k, nomk in (("semaine", "Du lundi au vendredi"), ("weekend", "Samedi et dimanche")):
                hb = boite(False, 6); de = Gtk.Entry(text=r["horaires"][k][0], width_chars=5, max_length=5); fi = Gtk.Entry(text=r["horaires"][k][1], width_chars=5, max_length=5)
                def poser(*_, k=k, de=de, fi=fi, r=r):
                    if re.fullmatch(r"\d\d:\d\d", de.get_text()) and re.fullmatch(r"\d\d:\d\d", fi.get_text()): r["horaires"][k] = [de.get_text(), fi.get_text()]
                de.connect("changed", poser); fi.connect("changed", poser); hb.append(de); hb.append(label("→", "attenue")); hb.append(fi)
                c.append(reglage("clock", nomk, "Heures où l'ordinateur peut être utilisé", droite=hb))
            dd = deroulant([("0", "Sans limite"), ("30", "30 min"), ("60", "1 h"), ("90", "1 h 30"), ("120", "2 h"), ("180", "3 h"), ("240", "4 h")], str(r.get("limite", 120)),
                           lambda v, r=r: r.__setitem__("limite", int(v)), 160)
            c.append(reglage("hourglass", "Temps d'écran par jour", "Cinq minutes de préavis, puis la session se ferme", droite=dd))
            ck = Gtk.Switch(active=r.get("web", True), valign=Gtk.Align.CENTER); ck.connect("notify::active", lambda s_, _p, r=r: r.__setitem__("web", s_.get_active()))
            c.append(reglage("globe", "Filtrage web", "Sites pour adultes bloqués et recherche sûre (Google, Bing, YouTube)", droite=ck))
            sem = []
            for k_ in range(6, -1, -1):
                j = datetime.date.today() - datetime.timedelta(days=k_); sem.append("%s %s" % (["lun", "mar", "mer", "jeu", "ven", "sam", "dim"][j.weekday()], PA.duree(PA.usage(j).get(u.pw_name, 0))))
            c.append(info("Activité des 7 derniers jours : " + " · ".join(sem)))
            c.append(reglage("check", "Enregistrer ces réglages pour %s" % nom, "Un mot de passe administrateur est demandé", droite=bouton("Enregistrer", None, "pilule", rappel=enregistrer)))

    def nouveau_compte(self):
        d = Gtk.Window(transient_for=self.win, modal=True, title="Nouveau compte", default_width=440); d.add_css_class("parametres")
        v = boite(True, 10, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label("Nouveau compte", "page-titre"))
        nom = Gtk.Entry(placeholder_text="Nom complet"); ident = Gtk.Entry(placeholder_text="Identifiant (minuscules, sans espace)")
        a = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text="Mot de passe (vide = sans mot de passe)")
        adm = Gtk.CheckButton(label="Administrateur (peut installer des logiciels et changer les réglages du système)")
        def auto(*_):
            if not ident.get_text() or getattr(ident, "_auto", False):
                ident.set_text(re.sub(r"[^a-z0-9]", "", sans_accents(nom.get_text().lower().split(" ")[0]))[:24]); ident._auto = True
        nom.connect("changed", auto)
        msg = label("", "attenue", "petit")
        for w in (nom, ident, a, adm, msg): v.append(w)
        def ok(*_):
            i = ident.get_text().strip()
            if not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", i): msg.set_text("Identifiant invalide."); return
            cmd = "useradd -m -s /bin/bash -c %s -G audio,video,plugdev,netdev,bluetooth,kvm,dialout%s %s" % (shlex.quote(nom.get_text().strip() or i), ",sudo" if adm.get_active() else "", i)
            cmd += " && " + ("printf '%%s:%%s\\n' %s %s | chpasswd" % (i, shlex.quote(a.get_text())) if a.get_text() else "passwd -d " + i)
            S.en_fond(S.admin, lambda r: (d.close(), self.toast("Compte créé" if r[0] else "Échec : " + r[1][-80:]), self.aller("utilisateurs", False)), cmd)
        r = boite(False, 8, halign=Gtk.Align.END); r.append(bouton("Annuler", None, "fantome", rappel=d.close)); r.append(bouton("Créer", None, "pilule", rappel=ok)); v.append(r)
        d.set_child(v); d.present()

    def supprimer_compte(self, n):
        confirmer(self.win, "Supprimer le compte « %s » ?" % n, "Ses fichiers personnels seront supprimés. Cette action est définitive.", "Supprimer",
                  lambda: S.en_fond(S.admin, lambda r: (self.toast("Compte supprimé" if r[0] else "Échec"), self.aller("utilisateurs", False)), ["userdel", "-r", n]))

    def bloc_console(self, c):
        """Console XIII : ouverture, jaquettes ScreenScraper."""
        from . import scraper
        c.append(groupe_titre("Console XIII"))
        c.append(reglage("gamepad-2", "Console XIII", "Toutes vos consoles en plein écran, à la manette (mode Gaming)", droite=bouton("Ouvrir", None, "pilule", rappel=lambda: S.detacher("xiii-console"))))
        c.append(reglage("folder", "Dossier des jeux", "~/Jeux — un sous-dossier par console, BIOS dans ~/Jeux/bios", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher(["thunar", os.path.expanduser("~/Jeux")]))))
        cf = scraper.conf()
        c.append(groupe_titre("Jaquettes et fiches des jeux"))
        c.append(info("Sans compte : jaquettes et captures libres (libretro-thumbnails), pour les jeux dont le fichier porte son nom officiel. "
                      "Avec ScreenScraper : jaquettes, captures, année, genre, éditeur, joueurs et résumé en français, même pour les fichiers mal nommés. "
                      "ScreenScraper demande un compte gratuit (screenscraper.fr) et des identifiants développeur, à demander sur leur forum."))
        champs = {}
        for k, t, secret in (("ssid", "Identifiant ScreenScraper", False), ("sspassword", "Mot de passe ScreenScraper", True),
                             ("devid", "Identifiant développeur", False), ("devpassword", "Mot de passe développeur", True)):
            e = Gtk.PasswordEntry(show_peek_icon=True) if secret else Gtk.Entry()
            e.set_text(cf.get(k, "")); e.set_size_request(260, -1); champs[k] = e
            c.append(reglage("key-round" if secret else "user", t, None, droite=e))
        def sauver():
            scraper.enregistrer_conf({k: e.get_text().strip() for k, e in champs.items()}); self.toast("Identifiants ScreenScraper enregistrés")
        c.append(reglage("save", "Enregistrer", "Les jaquettes se récupèrent depuis le menu de la Console XIII", droite=bouton("Enregistrer", None, "pilule", rappel=sauver)))
        c.append(reglage("external-link", "Créer un compte ScreenScraper", "screenscraper.fr", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher(["xdg-open", "https://www.screenscraper.fr/membreinscription.php"]))))
        c.append(groupe_titre("Steam"))

    def mdp(self, u):
        d = Gtk.Window(transient_for=self.win, modal=True, title="Mot de passe", default_width=420); d.add_css_class("parametres")
        v = boite(True, 10, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label("Nouveau mot de passe", "page-titre"))
        a = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text="Nouveau mot de passe"); b = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text="Confirmer")
        msg = label("", "attenue", "petit"); v.append(a); v.append(b); v.append(msg)
        r = boite(False, 8, halign=Gtk.Align.END)
        def ok(*_):
            if len(a.get_text()) < 4: msg.set_text("4 caractères minimum."); return
            if a.get_text() != b.get_text(): msg.set_text("Les mots de passe ne correspondent pas."); return
            S.en_fond(lambda: S.admin(["chpasswd"], entree="%s:%s\n" % (u, a.get_text())), lambda r: (d.close(), self.toast("Mot de passe modifié" if not isinstance(r, Exception) and r[0] else "Échec")))
        r.append(bouton("Annuler", None, "fantome", rappel=d.close)); r.append(bouton("Enregistrer", None, "pilule", rappel=ok)); v.append(r)
        d.set_child(v); d.present()

    # ================================================================== HEURE ET LANGUE
    def p_heure(self, c, cle):
        n = label("", "hero-grand")
        h = boite(False, 16, "hero"); h.append(ico("clock", 40, "c")); h.append(n); c.append(h)
        def tic():
            if n.get_root() is None: return False
            d = datetime.datetime.now(); n.set_text(d.strftime("%H:%M:%S") + "  ·  " + d.strftime("%d/%m/%Y")); return True
        tic(); GLib.timeout_add_seconds(1, tic)
        c.append(reglage("refresh-cw", "Régler l'heure automatiquement", "Synchronisation par Internet (NTP)",
                         droite=interrupteur(S.ntp(), lambda on: S.en_fond(S.admin, None, ["timedatectl", "set-ntp", "true" if on else "false"]))))
        # réglage à la main (plateau sans Internet) : la synchronisation automatique est coupée d'abord
        man = boite(False, 8, valign=Gtk.Align.CENTER)
        d0 = datetime.datetime.now()
        e_date = Gtk.Entry(text=d0.strftime("%d/%m/%Y"), width_chars=10); e_h = Gtk.Entry(text=d0.strftime("%H:%M:%S"), width_chars=8)
        def appliquer_heure():
            try: d = datetime.datetime.strptime(e_date.get_text().strip() + " " + e_h.get_text().strip(), "%d/%m/%Y %H:%M:%S")
            except ValueError:
                try: d = datetime.datetime.strptime(e_date.get_text().strip() + " " + e_h.get_text().strip(), "%d/%m/%Y %H:%M")
                except ValueError: self.toast("Format attendu : 27/11/2026 et 14:30 (ou 14:30:00)"); return
            # la synchronisation automatique met un instant à s'arrêter (sinon « Automatic time synchronization is enabled ») ;
            # sans timesyncd, « set-ntp » échoue : on continue quand même, et « date -s » prend le relais si timedatectl refuse
            t = d.strftime("%Y-%m-%d %H:%M:%S")
            cmd = ("timedatectl set-ntp false 2>/dev/null; systemctl stop systemd-timesyncd chrony ntpsec 2>/dev/null; "
                   "for i in 1 2 3 4 5; do timedatectl set-time '%s' 2>/tmp/xiii-heure.err && break; sleep 1; done "
                   "|| date -s '%s' >/dev/null; hwclock --systohc 2>/dev/null; true") % (t, t)
            def fin(r):
                ecart = abs((datetime.datetime.now() - d).total_seconds())
                self.toast("Date et heure réglées : " + datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S") if ecart < 120
                           else "Réglage impossible : %s" % ((r[1] if not isinstance(r, Exception) else str(r)) or "mot de passe refusé ?")[-120:])
                self.aller(cle, False)
            S.en_fond(S.admin, fin, cmd)
        man.append(e_date); man.append(e_h); man.append(bouton("Régler", None, "pilule", rappel=appliquer_heure))
        c.append(reglage("calendar-clock" if os.path.exists(theme.LUCIDE + "/calendar-clock.svg") else "calendar", "Régler la date et l'heure à la main",
                         "Coupe la synchronisation automatique (plateau sans Internet, horloge à caler sur un timecode…)", droite=man))
        fz = S.fuseaux()
        dd = deroulant([(z, z.replace("_", " ")) for z in fz], S.fuseau(), lambda v: S.en_fond(S.admin, lambda r: self.toast("Fuseau horaire : " + v), ["timedatectl", "set-timezone", v]), 300, recherche=True)
        c.append(reglage("globe", "Fuseau horaire", "", droite=dd))
        c.append(reglage("clock", "Format 24 heures", "", droite=interrupteur(self.cfg["horloge_24h"], lambda on: self.regler(horloge_24h=on))))

    def p_langue(self, c, cle):
        cur = os.environ.get("LANG", "fr_FR.UTF-8")
        c.append(reglage("languages", "Langue d'affichage", "Appliquée à la prochaine connexion",
                         droite=deroulant([("fr_FR.UTF-8", "Français (France)"), ("fr_BE.UTF-8", "Français (Belgique)"), ("fr_CA.UTF-8", "Français (Canada)"),
                                           ("fr_CH.UTF-8", "Français (Suisse)"), ("en_US.UTF-8", "English (US)"), ("en_GB.UTF-8", "English (UK)"),
                                           ("es_ES.UTF-8", "Español"), ("de_DE.UTF-8", "Deutsch"), ("it_IT.UTF-8", "Italiano")], cur,
                                          lambda v: S.en_fond(S.admin, lambda r: self.toast("Langue enregistrée — reconnectez-vous"),
                                                              "sed -i 's/^# *%s/%s/' /etc/locale.gen && locale-gen && localectl set-locale LANG=%s" % (v.replace(".", "\\."), v.replace(".", "\\."), v)), 260)))
        c.append(reglage("languages", "Interface d'OS XIII", "Anglais partiel ; s'applique au prochain lancement des applis",
                         droite=deroulant([("", "Comme la langue du système"), ("fr", "Français"), ("en", "English")], self.cfg.get("langue", ""), lambda v: self.regler(langue=v), 220)))
        c.append(reglage("keyboard", "Clavier", "Disposition et raccourcis", clic=lambda: self.aller("clavier")))

    # ---- Phase L : aides (vision, audition, saisie)
    def p_vision(self, c, cle):
        from . import acces as AC
        e = AC.etat()
        c.append(groupe_titre("Lecteur d'écran"))
        c.append(reglage("speech" if os.path.exists(theme.LUCIDE + "/speech.svg") else "volume-2", "Lire l'écran à voix haute (Orca)",
                         "Annonce les fenêtres, boutons et textes sous le focus clavier. Super + Alt + S partout, même sans voir l'écran." if e["orca_installe"] else "Orca n'est pas installé sur cette édition : Applications › Logiciels › « orca ».",
                         droite=interrupteur(e["lecteur_ecran"], lambda on: AC.lecteur(on)) if e["orca_installe"] else None))
        c.append(groupe_titre("Loupe"))
        c.append(reglage("zoom-in", "Zoomer autour du pointeur", "Super + = zoomer, Super + - dézoomer, Super + Alt + M couper",
                         droite=bouton("Essayer", None, "pilule", rappel=lambda: S.detacher(["wtype", "-M", "logo", "-M", "alt", "-k", "m", "-m", "alt", "-m", "logo"]))))
        c.append(groupe_titre("Lisibilité"))
        c.append(reglage("contrast", "Contraste renforcé", "Super + Alt + C. Bordures marquées, texte plus gras, avec n'importe quel thème",
                         droite=interrupteur(self.cfg.get("contraste", False), lambda on: self.regler(contraste=on))))
        c.append(reglage("sun", "Thème Plein soleil", "Contraste maximal (noir sur blanc)", clic=lambda: self.regler(theme="soleil")))
        c.append(reglage("type", "Taille du texte", "%d %%" % round(self.cfg["taille_texte"] * 100), clic=lambda: self.aller("texte")))
        c.append(reglage("mouse-pointer-2", "Taille du pointeur", "", clic=lambda: self.aller("curseur")))
        c.append(reglage("wand-sparkles", "Réduire les animations", "Rien ne bouge ni ne clignote à l'écran",
                         droite=interrupteur(not self.cfg["animations"], lambda on: self.regler(animations=not on))))

    def p_audition(self, c, cle):
        from . import acces as AC
        c.append(groupe_titre("Sous-titres en direct"))
        c.append(reglage("captions", "Sous-titrer ce qui se dit", "Super + Ctrl + L. Vidéos, visios, appels : le texte s'affiche en bas de l'écran, "
                         "par-dessus toutes les fenêtres. Tout est reconnu sur ce PC, rien n'est envoyé.",
                         droite=bouton("Arrêter" if AC.actif_st() else "Lancer", None, "pilule", rappel=lambda: (S.detacher(["xiii-acces", "--soustitres"]), GLib.timeout_add(800, lambda: (self.aller(cle, False), False)[1])))))
        c.append(reglage("audio-lines", "Ce qu'on sous-titre", "",
                         droite=deroulant([("pc", "Le son du PC"), ("micro", "Le micro (personne en face)")], self.cfg.get("soustitres_source", "pc"), lambda v: self.regler(soustitres_source=v), 230)))
        c.append(reglage("type", "Taille des sous-titres", "", droite=dim(curseur(self.cfg.get("soustitres_taille", 28), lambda v: self.regler(soustitres_taille=int(v)), 18, 56, 2, 400), 260)))
        c.append(info("La reconnaissance est en français. Le copier, en haut à droite des sous-titres, met toute la transcription dans le presse-papiers."))
        # reconnaissance des sons (modèle YAMNet, sur ce PC)
        from . import ecoute_sons as ES
        c.append(groupe_titre("Reconnaissance des sons"))
        if not os.path.exists(ES.MODELE):
            c.append(info("Le modèle de reconnaissance des sons n'est pas encore installé : faites une mise à jour d'OS XIII (Paramètres › Mises à jour)."))
        else:
            c.append(reglage("ear", "Prévenir quand un son est reconnu", "Notification et écran qui clignote : sonnette, bébé, alarme incendie… Le micro écoute en continu ; "
                             "tout est reconnu sur ce PC, aucun son n'est enregistré ni envoyé", droite=interrupteur(self.cfg.get("sons_actif", False), lambda on: self.regler(sons_actif=on))))
            actives = set(self.cfg.get("sons_categories") or ES.DEFAUT)
            g = Gtk.FlowBox(max_children_per_line=3, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=6, row_spacing=4)
            for k, (nom, _ic, _c) in ES.CATEGORIES.items():
                cb = Gtk.CheckButton(label=nom, active=k in actives)
                def bascule(w, k=k):
                    a = set(self.cfg.get("sons_categories") or ES.DEFAUT); (a.add if w.get_active() else a.discard)(k); self.regler(sons_categories=sorted(a))
                cb.connect("toggled", bascule); g.append(cb)
            c.append(g)
        c.append(groupe_titre("Son"))
        c.append(reglage("volume-2", "Son mono, sons d'alerte, volume", "", clic=lambda: self.aller("son")))
        c.append(reglage("bell", "Notifications", "Durée d'affichage, ne pas déranger", clic=lambda: self.aller("notifications")))

    def p_saisie(self, c, cle):
        from . import acces as AC
        e = AC.etat()
        c.append(groupe_titre("Contrôle vocal"))
        c.append(reglage("mic-vocal", "Piloter l'ordinateur à la voix", "Super + Alt + V. « Clique sur Enregistrer », « tape bonjour », « défile vers le bas », « ferme la fenêtre », "
                         "« ouvre Fichiers », « arrête l'écoute »… Reconnu sur ce PC, hors ligne",
                         droite=bouton("Activer / couper", None, "pilule", rappel=lambda: S.detacher("xiii-controle-vocal"))))
        c.append(groupe_titre("Clavier"))
        rem = os.path.exists("/etc/keyd/xiii-remanentes.conf")
        c.append(reglage("keyboard", "Touches rémanentes", "Maj, Ctrl, Alt et Super restent appuyées jusqu'à la touche suivante",
                         droite=interrupteur(rem, lambda on: S.en_fond(lambda: subprocess.run(["pkexec", "/usr/local/sbin/xiii-touches-remanentes", "on" if on else "off"]).returncode,
                                                                       lambda r: self.toast(("Touches rémanentes activées" if on else "Touches rémanentes désactivées") if r == 0 else "Non modifié")))))
        try: lentes = int(__import__("json").load(open("/etc/xiii/clavier.json")).get("lentes") or 0)
        except Exception: lentes = 0
        CHOIX = [(0, "Désactivées"), (200, "0,2 s"), (400, "0,4 s"), (700, "0,7 s"), (1000, "1 s")]
        dl = Gtk.DropDown.new_from_strings([n for _v, n in CHOIX]); dl.set_selected(min(range(len(CHOIX)), key=lambda i: abs(CHOIX[i][0] - lentes)))
        dl.connect("notify::selected", lambda d, _p: S.en_fond(lambda: subprocess.run(["pkexec", "/usr/local/sbin/xiii-clavier-reglage", "lentes", str(CHOIX[d.get_selected()][0])]).returncode,
                                                              lambda r: self.toast("Touches lentes : " + CHOIX[d.get_selected()][1] if r == 0 else "Non modifié")))
        c.append(reglage("keyboard", "Touches lentes", "Une touche ne compte que si elle reste appuyée ce temps-là (évite les frappes accidentelles)", droite=dl))
        c.append(groupe_titre("Dictée partout"))
        c.append(reglage("mic", "Écrire en parlant", "Super + Alt + H dans n'importe quelle application : parlez, le texte s'écrit là où est le curseur. "
                         "Dites « virgule », « point », « à la ligne », « point d'interrogation ». Hors ligne.",
                         droite=bouton("Essayer", None, "pilule", rappel=lambda: S.detacher(["xiii-acces", "--dicter"]))))
        c.append(reglage("audio-lines", "Commandes vocales", "Super + H : « ouvre CONDUCO », « mode production », « cherche les vidéos de cette semaine »",
                         droite=bouton("Essayer", None, "fantome", rappel=lambda: S.detacher(["xiii-voix"]))))
        c.append(groupe_titre("Clavier visuel"))
        c.append(reglage("keyboard", "Clavier à l'écran", "Super + Alt + K. Pour un écran tactile, ou si le clavier est difficile à utiliser"
                         if e["clavier_installe"] else "wvkbd n'est pas installé sur cette édition",
                         droite=interrupteur(e["clavier_visuel"], lambda on: AC.clavier(on)) if e["clavier_installe"] else None))
        c.append(groupe_titre("Traduction"))
        c.append(reglage("languages", "Traduire le texte sélectionné", "Super + Alt + T : sélectionnez un texte dans n'importe quelle appli, "
                         "l'IA choisie en haut de l'écran le traduit (français ↔ anglais). Le texte part vers cette IA.",
                         droite=bouton("Essayer", None, "fantome", rappel=lambda: S.detacher(["xiii-acces", "--traduire"]))))
        c.append(groupe_titre("Tous les raccourcis d'accessibilité"))
        for k, t in AC.RACCOURCIS:
            r = boite(False, 12, "reglage"); r.append(label(k, "gras", width_chars=24)); r.append(label(t, "attenue", wrap=True)); c.append(r)

    # ================================================================== ACCESSIBILITÉ
    def p_effets(self, c, cle):
        cfg = self.cfg
        def leger(on):
            self.regler(vieux_pc=on, animations=not on, transparence=not on)
        c.append(reglage("feather" if os.path.exists(theme.LUCIDE + "/feather.svg") else "gauge", "Mode léger (vieux PC)",
                         "Sans transparence ni animation, état du réseau et de la batterie relu moins souvent. Activé tout seul sur les PC de 3 Go ou moins.",
                         droite=interrupteur(cfg.get("vieux_pc", False), leger)))
        c.append(reglage("sparkles", "Effets de transparence", "", droite=interrupteur(cfg["transparence"], lambda on: self.regler(transparence=on))))
        c.append(reglage("wand-sparkles", "Effets d'animation", "", droite=interrupteur(cfg["animations"], lambda on: self.regler(animations=on))))
        c.append(reglage("contrast", "Contraste renforcé", "Texte atténué et bordures plus marqués, texte en demi-gras — avec n'importe quel thème",
                         droite=interrupteur(cfg.get("contraste", False), lambda on: self.regler(contraste=on))))
        c.append(reglage("sun", "Thème Plein soleil", "Contraste maximal pour l'extérieur ou une vue fatiguée", clic=lambda: self.regler(theme="soleil")))
        c.append(reglage("rows-3" if os.path.exists(theme.LUCIDE + "/rows-3.svg") else "list", "Densité", "Aérée : cibles plus grandes, plus faciles à toucher",
                         droite=deroulant([("compact", "Compacte"), ("normal", "Normale"), ("aere", "Aérée")], cfg.get("densite", "normal"), lambda v: self.regler(densite=v), 160)))
        c.append(reglage("mouse-pointer-2", "Taille du pointeur", "", clic=lambda: self.aller("curseur")))

    # ================================================================== SÉCURITÉ
    def p_parefeu(self, c, cle):
        """Qui peut se connecter à ce PC : pare-feu activé par défaut, exceptions nommées, ouvertes au réseau local seulement."""
        on = S.pare_feu()
        if on is None: c.append(info("Le pare-feu n'est pas installé.")); return
        try: E = json.load(open("/etc/xiii/parefeu.json"))
        except Exception: E = {"exceptions": {}, "ouvert": {}}
        if S.DEMO: E = {"actif": True, "ouvert": {"envoi": True, "kdeconnect": True, "ndi": True, "decouverte": True, "tally": True},
                        "exceptions": {"decouverte": {"nom": "Découverte des appareils", "description": "Imprimantes, NAS (mDNS)", "ports": ["5353/udp"]},
                                       "envoi": {"nom": "Envoi XIII / LocalSend", "description": "Recevoir des fichiers", "ports": ["53317/tcp"]},
                                       "ssh": {"nom": "Connexion à distance (SSH)", "description": "Ligne de commande à distance", "ports": ["22/tcp"]}}}
        h = boite(False, 16, "hero"); h.append(ico("shield-check" if on else "shield-alert", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Ce PC est protégé" if on else "Pare-feu désactivé", "hero-grand"))
        v.append(label("Personne ne peut se connecter à cet ordinateur, sauf les exceptions ci-dessous — et seulement depuis votre réseau local, jamais depuis Internet." if on
                       else "Tout le monde sur le réseau peut tenter de se connecter aux services de ce PC.", "attenue", wrap=True)); h.append(v)
        h.append(interrupteur(bool(on), lambda val: S.en_fond(lambda: subprocess.run(["pkexec", "xiii-parefeu", "activer" if val else "desactiver"]).returncode,
                                                            lambda r: self.aller("parefeu", False))))
        c.append(h)
        c.append(groupe_titre("Qui peut se connecter à ce PC"))
        for k, x in (E.get("exceptions") or {}).items():
            ouvert = bool((E.get("ouvert") or {}).get(k))
            c.append(reglage("door-open" if ouvert and os.path.exists(theme.LUCIDE + "/door-open.svg") else ("unlock" if ouvert else "lock"), x["nom"],
                             "%s · %s" % (x["description"], ", ".join(x["ports"])),
                             droite=interrupteur(ouvert, lambda val, k=k: S.en_fond(lambda: subprocess.run(["pkexec", "xiii-parefeu", "ouvrir" if val else "fermer", k]).returncode,
                                                                                   lambda r: (self.toast("Exception %s" % ("ouverte" if val else "fermée")) if r == 0 else self.toast("Annulé"), self.aller("parefeu", False))))))
        c.append(groupe_titre("En ce moment, à l'écoute sur ce PC"))
        L = []
        for l in (S.out(["ss", "-tulnpH"]) if not S.DEMO else "tcp LISTEN 0 128 0.0.0.0:53317 0.0.0.0:* users:((\"python3\",pid=1,fd=3))").splitlines():
            p = l.split()
            if len(p) < 5: continue
            adr = p[4]; port = adr.rsplit(":", 1)[-1]
            if adr.startswith(("127.", "[::1]", "::1")) or "%lo" in adr: continue
            m = re.search(r'\(\("([^"]+)"', l); L.append((p[0], port, m.group(1) if m else "service du système"))
        vus = set()
        for proto, port, qui in L:
            if (proto, port) in vus: continue
            vus.add((proto, port))
            c.append(reglage("radio", "%s — port %s/%s" % (qui, port, proto), "Écoute sur le réseau" + ("" if on else " (aucun filtrage)")))
        if not L: c.append(info("Aucun service n'attend de connexion venant du réseau."))
        c.append(info("Les applications qui se connectent vers l'extérieur (navigateur, Suite XIII, mises à jour, ATEM, NDI en réception) ne sont jamais bloquées."))

    def p_antivol(self, c, cle):
        """Antivol : verrouiller, afficher un message, faire sonner, localiser ce PC depuis son téléphone (canal ntfy privé)."""
        on = bool(self.cfg.get("antivol")); canal = self.cfg.get("antivol_canal") or ""
        serveur = (self.cfg.get("antivol_serveur") or "https://ntfy.sh").rstrip("/")
        h = boite(False, 16, "hero"); h.append(ico("map-pin", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Antivol", "hero-grand"))
        v.append(label("Si ce PC est perdu ou volé : le verrouiller, afficher un message, le faire sonner ou le localiser depuis votre téléphone.", "attenue", wrap=True)); h.append(v)
        def basculer(val):
            kw = {"antivol": val}
            if val and not canal:
                import secrets as _s
                kw["antivol_canal"] = "xiii-" + "".join(ch for ch in _s.token_urlsafe(24) if ch.isalnum())[:24]
            self.regler(**kw); GLib.timeout_add(300, lambda: (self.aller("antivol", False), False)[1])
        h.append(interrupteur(on, basculer)); c.append(h)
        if not on:
            c.append(info("Aucun compte nécessaire. OS XIII écoute un canal privé (24 caractères aléatoires) sur le service gratuit ntfy.sh, ou sur votre propre serveur ntfy.")); return
        url = "%s/%s" % (serveur, canal)
        chemin = os.path.join(GLib.get_user_cache_dir(), "xiii", "antivol-qr.png"); os.makedirs(os.path.dirname(chemin), exist_ok=True)
        S.sh(["qrencode", "-o", chemin, "-s", "8", "-m", "2", url])
        q = boite(False, 18, "carte")
        if os.path.exists(chemin): q.append(vignette(chemin, 200, 200, couvrir=False))
        t = boite(True, 6, valign=Gtk.Align.CENTER)
        t.append(label("Sur votre téléphone", "gras"))
        t.append(label("Installez l'application gratuite « ntfy » et abonnez-vous à ce canal en scannant le code (ou ouvrez l'adresse dans un navigateur). Gardez cette adresse secrète.", "petit", "attenue", wrap=True))
        t.append(label(url, "mono", "petit", selectable=True, wrap=True))
        t.append(label("Écrivez dans le canal : verrouiller · message <texte> · sonner · localiser · etat", "petit", "accent", wrap=True))
        q.append(t); c.append(q)
        c.append(reglage("send", "Envoyer un message d'essai", "Vérifie que le téléphone le reçoit",
                         droite=bouton("Essayer", None, "pilule", rappel=lambda: S.en_fond(lambda: subprocess.run(["xiii-antivol", "--essai"], capture_output=True).returncode,
                                                                                         lambda r: self.toast("Message envoyé ✓" if r == 0 else "Envoi impossible (connexion ?)")))))
        e = Gtk.Entry(text=self.cfg.get("antivol_serveur", ""), placeholder_text="https://ntfy.sh (par défaut)"); e.connect("activate", lambda w: self.regler(antivol_serveur=w.get_text().strip()))
        c.append(reglage("server", "Serveur ntfy", "Votre propre serveur (NAS…) : plus privé", droite=dim(e, 260)))
        c.append(reglage("refresh-cw", "Changer d'adresse secrète", "L'ancienne cesse de fonctionner",
                         droite=bouton("Changer", None, "fantome", rappel=lambda: (self.regler(antivol_canal=""), basculer(True)))))
        c.append(info("La position est approximative (déduite de l'adresse Internet, souvent la ville) ; la liste des réseaux Wi-Fi visibles est jointe pour la police ou l'assurance. "
                      "L'ordinateur doit être allumé et connecté à Internet. Chiffrez le disque à l'installation pour que vos fichiers restent illisibles."))

    def p_permissions(self, c, cle):
        """Permissions des applis : qui utilise la caméra et le micro en ce moment ; caméra, micro, fichiers, réseau des applis Flathub."""
        c.append(groupe_titre("En ce moment"))
        qui = {"camera": set(), "micro": set()}
        if S.DEMO: qui = {"camera": {"OBS Studio"}, "micro": {"Firefox"}}
        else:
            for d in glob.glob("/dev/video*"):
                for pid in os.listdir("/proc"):
                    if not pid.isdigit(): continue
                    try:
                        if any(os.readlink("/proc/%s/fd/%s" % (pid, fd)) == d for fd in os.listdir("/proc/%s/fd" % pid)):
                            qui["camera"].add(open("/proc/%s/comm" % pid).read().strip())
                    except OSError: pass
            for l in S.out(["pactl", "list", "source-outputs"]).splitlines():
                if "application.name" in l: qui["micro"].add(l.split("=", 1)[1].strip().strip('"'))
        c.append(reglage("camera", "Caméra", ", ".join(sorted(qui["camera"])) or "Personne ne l'utilise"))
        c.append(reglage("mic", "Micro", ", ".join(sorted(qui["micro"])) or "Personne ne l'utilise"))
        c.append(groupe_titre("Applications Flathub (isolées)"))
        apps_f = []
        if S.DEMO: apps_f = [("com.spotify.Client", "Spotify"), ("org.signal.Signal", "Signal")]
        elif shutil.which("flatpak"):
            apps_f = [tuple(l.split("\t")[:2]) for l in S.out(["flatpak", "list", "--app", "--columns=application,name"]).splitlines() if "\t" in l]
        if not apps_f: c.append(info("Aucune application Flathub installée."))
        for app_id, nom in apps_f:
            perm = S.out(["flatpak", "info", "--show-permissions", app_id]) if not S.DEMO else "sockets=pulseaudio;\ndevices=all;\nfilesystems=home;\nshared=network;"
            ov = S.out(["flatpak", "override", "--user", "--show", app_id]) if not S.DEMO else ""
            def a(mot, txt): return re.search(r"(^|;|=)%s(;|$)" % re.escape(mot), txt, re.M) is not None
            etat = {"camera": a("all", perm.split("devices=")[-1].split("\n")[0] if "devices=" in perm else "") and not a("!all", ov),
                    "micro": a("pulseaudio", perm) and not a("!pulseaudio", ov),
                    "fichiers": (a("home", perm) or a("host", perm)) and not (a("!home", ov) or a("!host", ov)),
                    "reseau": a("network", perm) and "network" not in ov.split("unshare=")[-1] if "unshare=" in ov else a("network", perm)}
            d = boite(False, 4)
            for k, ic, tip, on_, off_ in (("camera", "camera", "Caméra et périphériques", ["--device=all"], ["--nodevice=all"]),
                                          ("micro", "mic", "Micro et son", ["--socket=pulseaudio"], ["--nosocket=pulseaudio"]),
                                          ("fichiers", "folder", "Vos fichiers", ["--filesystem=home"], ["--nofilesystem=home", "--nofilesystem=host"]),
                                          ("reseau", "globe", "Internet", ["--share=network"], ["--unshare=network"])):
                b = Gtk.ToggleButton(active=bool(etat[k]), tooltip_text=tip); b.set_child(ico(ic, 16, "c" if etat[k] else "d")); b.add_css_class("plat")
                b.connect("toggled", lambda w, app_id=app_id, on_=on_, off_=off_: S.en_fond(S.sh, lambda r: self.toast("Réglé — relancez l'application"),
                                                                                        ["flatpak", "override", "--user"] + (on_ if w.get_active() else off_) + [app_id]))
                d.append(b)
            c.append(reglage("package", nom, app_id, droite=d))
        c.append(groupe_titre("Suite XIII"))
        c.append(reglage("app-window", "Caméra et micro dans les outils de la Suite", "Visio, enregistrement, prompteur, tally",
                         droite=interrupteur(self.cfg.get("suite_media", True), lambda v: self.regler(suite_media=v))))
        c.append(info("Les applications installées autrement (Debian, GitHub, Windows) ont les mêmes droits que vous : préférez la version Flathub d'un logiciel quand vous voulez pouvoir le limiter."))

    def p_confidentialite(self, c, cle):
        xbel = os.path.join(GLib.get_user_data_dir(), "recently-used.xbel")
        c.append(reglage("history", "Fichiers récents", "Affichés dans « Recommandés » du menu Démarrer", droite=interrupteur(self.cfg["menu_recommandes"], lambda on: self.regler(menu_recommandes=on))))
        c.append(reglage("trash-2", "Effacer l'historique des fichiers récents", "", droite=bouton("Effacer", None, "fantome", rappel=lambda: (os.path.exists(xbel) and os.remove(xbel), self.toast("Historique effacé")))))
        c.append(reglage("cloud-sun", "Localisation pour la météo", "Seule la ville choisie est utilisée — aucune géolocalisation", clic=lambda: self.aller("meteo")))

    # ================================================================== MISES À JOUR
    def p_maj(self, c, cle):
        """Une seule page, un seul bouton : OS XIII (depuis GitHub) et logiciels Debian, vérifiés dès l'ouverture."""
        from . import maj
        v = maj.version(); i = S.infos_systeme()
        etat = {"canal": "stable" if v.get("branche") in ("main", "stable") else "beta", "xiii": None, "deb": None}
        h = boite(False, 16, "hero"); h.append(ico("refresh-cw", 40, "c"))
        col = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER)
        self.maj_titre = label("Recherche des mises à jour…", "hero-grand"); col.append(self.maj_titre)
        col.append(label("OS XIII %s · canal %s · %s" % (v.get("version", "?"), "Stable" if etat["canal"] == "stable" else "Beta", i["base"]), "attenue", wrap=True))
        h.append(col)
        b_tout = bouton("Tout mettre à jour", "download", "pilule", rappel=lambda: tout()); b_tout.set_visible(False); h.append(b_tout); c.append(h)
        zone = boite(True, 6); c.append(zone)
        suivi = boite(True, 6); c.append(suivi)

        def verifier():
            vider(zone); vider(suivi); b_tout.set_visible(False); self.maj_titre.set_text("Recherche des mises à jour…")
            etat["xiii"] = etat["deb"] = None
            S.en_fond(lambda: maj.verifier(etat["canal"]), lambda r: (etat.__setitem__("xiii", r), rendu()))
            S.en_fond(lambda: S.maj_disponibles(False), lambda r: (etat.__setitem__("deb", r), rendu()))

        def rendu():
            if etat["xiii"] is None or etat["deb"] is None: return
            vider(zone); x, d = etat["xiii"], etat["deb"]
            xi = isinstance(x, dict) and x.get("dispo"); di = isinstance(d, list) and len(d) > 0
            if isinstance(x, Exception):
                zone.append(reglage("cloud-off" if os.path.exists(theme.LUCIDE + "/cloud-off.svg") else "cloud", "OS XIII : vérification impossible", "Pas de connexion à GitHub ? (%s)" % str(x)[:80]))
            elif xi:
                zone.append(reglage("sparkles", "OS XIII : nouvelle version disponible", "%d nouveauté(s) — interface, applis XIII, corrections" % len(x["nouveautes"])))
                ex = Gtk.Expander(label="Voir les nouveautés"); lb = boite(True, 2, margin_start=12)
                for dt, m in x["nouveautes"][:40]: lb.append(label("• %s — %s" % (dt, m), "petit", wrap=True))
                ex.set_child(lb); zone.append(ex)
            elif x.get("plus_ancien"):
                zone.append(reglage("check", "OS XIII : rien de plus récent sur le canal Stable", "Votre version Beta est plus récente que la version Stable actuelle"))
            else:
                zone.append(reglage("check", "OS XIII est à jour", "Dernière version du canal : %s (%s)" % (x["distant"], x["date"])))
            if di:
                zone.append(reglage("package", "Logiciels et système Debian : %d mise(s) à jour" % len(d), ", ".join(p for p, _ in d[:6]) + ("…" if len(d) > 6 else "")))
            elif isinstance(d, list):
                zone.append(reglage("check", "Logiciels et système Debian à jour", "Selon la dernière recherche du système"))
            if xi or di:
                self.maj_titre.set_text("Mises à jour disponibles"); b_tout.set_visible(True)
            else:
                self.maj_titre.set_text("Tout est à jour")

        def tout():
            x = etat["xiii"]; xi = isinstance(x, dict) and x.get("dispo")
            b_tout.set_visible(False); vider(suivi)
            if xi: suivi.append(info("Un instantané du système est créé d'abord : en cas de souci, revenez en arrière depuis le menu de démarrage ou Paramètres › Sauvegardes. "
                                     "Vos fichiers, projets, jeux et réglages ne sont pas touchés."))
            pb = Gtk.ProgressBar(pulse_step=.04); suivi.append(pb); journal = label("", "petit", "attenue", wrap=True); suivi.append(journal)
            src = GLib.timeout_add(120, lambda: (pb.pulse(), True)[1])
            cmd = ["pkexec", "xiii-maj-systeme", "appliquer", x["canal"] if xi else etat["canal"], x["distant"] if xi else "-"] + (["--avec-debian"] if xi else [])
            self.maj_titre.set_text("Mise à jour en cours…")
            p_ = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            def lire(src_, cond):
                l = p_.stdout.readline()
                if l: journal.set_text(l.strip()[20:] or l.strip()); return True
                GLib.source_remove(src); pb.set_fraction(1); ok = p_.wait() == 0
                if not ok:
                    self.maj_titre.set_text("Mise à jour interrompue"); journal.set_text("Rien n'a été perdu. Détails : journal des mises à jour (bouton ci-dessous)."); return False
                self.maj_titre.set_text("Tout est à jour ✓")
                if xi:
                    S.detacher(["xiii-relancer-bureau"])        # barre, panneaux et modes relancés avec le nouveau code, fenêtres gardées
                    journal.set_text("OS XIII est à jour : la barre, les panneaux et les modes du bureau viennent d'être relancés avec la nouvelle version "
                                     "(vos fenêtres restent ouvertes). Les applis XIII déjà ouvertes, dont ces Paramètres, se mettent à jour en les rouvrant.")
                    r = boite(False, 8)
                    r.append(bouton("Rouvrir les Paramètres", None, "pilule", rappel=lambda: (S.detacher(["xiii-parametres", "--page", "maj"]), self.win.close())))
                    r.append(bouton("Redémarrer la session", None, "fantome", rappel=lambda: S.detacher(["labwc", "--exit"])))
                    suivi.append(r)
                else:
                    journal.set_text("Logiciels et système Debian à jour.")
                return False
            GLib.io_add_watch(p_.stdout, GLib.IO_IN | GLib.IO_HUP, lire)

        c.append(groupe_titre("Réglages"))
        def chg_canal(x): etat["canal"] = x; verifier()
        c.append(reglage("git-branch", "Canal d'OS XIII", "Stable : versions publiées · Beta : nouveautés en avant-première",
                         droite=deroulant([("stable", "Stable"), ("beta", "Beta")], etat["canal"], chg_canal)))
        c.append(reglage("bell", "Vérifier automatiquement", "Une fois par jour, notification quand une nouvelle version d'OS XIII est disponible",
                         droite=interrupteur(self.cfg.get("maj_auto", True), lambda on: self.regler(maj_auto=on))))
        r = boite(False, 8)
        r.append(bouton("Rechercher à nouveau", "refresh-cw", "fantome", rappel=verifier))
        if os.path.exists("/usr/share/xiii/NOUVEAUTES.md"): r.append(bouton("Nouveautés de la version", "sparkles", "fantome", rappel=lambda: S.detacher(["xdg-open", "/usr/share/xiii/NOUVEAUTES.md"])))
        r.append(bouton("Journal des mises à jour", "scroll-text" if os.path.exists(theme.LUCIDE + "/scroll-text.svg") else "file-text", "fantome",
                        rappel=lambda: S.detacher(["xdg-open", "/var/log/xiii-maj.log"])))
        c.append(r)
        verifier()

    # ================================================================== SUITE XIII
    def p_xiii(self, c, cle):
        cfg = self.cfg
        h = boite(False, 16, "hero")
        h.append(vignette("/usr/share/xiii/logos/suite-xiii-a.png", 150, 94, couvrir=False))
        v = boite(True, 4, valign=Gtk.Align.CENTER); v.append(label("OS XIII × Suite XIII", "hero-grand")); v.append(label("Outils de production audiovisuelle intégrés au système", "attenue")); h.append(v); c.append(h)
        c.append(groupe_titre("Suite XIII sur ce PC"))
        c.append(reglage("layout-grid", "Outils de la Suite XIII", "Hors ligne, chacun dans sa fenêtre — fichiers .xiii.json, envoi à DOSSIER, mises à jour", clic=lambda: self.aller("suite")))
        c.append(reglage("radio-tower", "NDI", "Runtime NDI, module NDI XIII, retour plateau", clic=lambda: self.aller("ndi")))
        c.append(reglage("siren", "Tally XIII", "Tally des mélangeurs ATEM, vMix, TriCaster sur les téléphones et boîtiers des cadreurs",
                         droite=bouton("Ouvrir", None, "pilule", rappel=lambda: S.detacher("xiii-tally"))))
        c.append(groupe_titre("Mode tournage"))
        c.append(reglage("clapperboard", "Mode tournage", "Performances maximales, notifications en silence, jamais de mise en veille — pour le plateau",
                         droite=interrupteur(cfg["mode_tournage"], lambda on: self.regler(mode_tournage=on))))
        c.append(reglage("cloud-sun", "Météo de la barre des tâches", cfg["meteo_ville"], clic=lambda: self.aller("meteo")))
        c.append(reglage("sparkles", "Revoir la visite guidée", "Le tour du bureau en une minute", droite=bouton("Lancer", None, "pilule",
                         rappel=lambda: S.detacher(["xiii-ctl", "visite"]))))
        c.append(groupe_titre("Réglages d'OS XIII"))
        c.append(reglage("download", "Exporter mes réglages", "Fichier .xiii.json réutilisable sur un autre PC", droite=bouton("Exporter", None, "fantome", rappel=self.exporter)))
        c.append(reglage("plus", "Importer des réglages", "", droite=bouton("Importer", None, "fantome", rappel=self.importer)))
        c.append(reglage("rotate-ccw", "Réinitialiser l'apparence", "Thème Sombre, accent cuivre, fond XIII",
                         droite=bouton("Réinitialiser", None, "plat", "danger", rappel=lambda: self.regler(theme="sombre", accent="#f0b378", fond=config.DEFAUTS["fond"], transparence=True, animations=True))))
        c.append(reglage("globe", "Suite XIII en ligne", "suite-xiii.netlify.app", clic=lambda: S.detacher(["xdg-open", "https://suite-xiii.netlify.app/"])))

    def exporter(self):
        d = Gtk.FileDialog(title="Exporter les réglages", initial_name="reglages-os-xiii.xiii.json")
        def fini(dlg, res):
            try: f = dlg.save_finish(res)
            except Exception: return
            json.dump({"format": "os-xiii-reglages", "version": 1, "reglages": self.cfg}, open(f.get_path(), "w"), ensure_ascii=False, indent=2)
            self.toast("Réglages exportés")
        d.save(self.win, None, fini)

    def importer(self):
        d = Gtk.FileDialog(title="Importer des réglages")
        def fini(dlg, res):
            try: f = dlg.open_finish(res); data = json.load(open(f.get_path()))
            except Exception: self.toast("Fichier illisible"); return
            r = data.get("reglages", data)
            self.regler(**{k: v for k, v in r.items() if k in config.DEFAUTS and k != "ecrans"}); self.toast("Réglages importés")
        d.open(self.win, None, fini)

    def p_meteo(self, c, cle):
        e = Gtk.Entry(text=self.cfg["meteo_ville"], placeholder_text="Ville")
        zone = boite(True, 3)
        def chercher(*_):
            vider(zone); zone.append(Gtk.Spinner(spinning=True, halign=Gtk.Align.START))
            S.en_fond(geocoder, rendu, e.get_text())
        def rendu(L):
            vider(zone)
            if isinstance(L, Exception) or not L: zone.append(info("Aucune ville trouvée (connexion Internet ?).")); return
            for v in L:
                zone.append(reglage("map-pin" if os.path.exists(theme.LUCIDE + "/map-pin.svg") else "globe", v["name"], ", ".join(x for x in (v.get("admin1"), v.get("country")) if x),
                                    droite=bouton("Choisir", None, "pilule", rappel=lambda v=v: (self.regler(meteo_ville=v["name"], meteo_lat=v["latitude"], meteo_lon=v["longitude"]), self.aller("meteo", False)))))
        e.connect("activate", chercher)
        c.append(reglage("cloud-sun", "Ville actuelle", "%s (%.2f, %.2f)" % (self.cfg["meteo_ville"], self.cfg["meteo_lat"], self.cfg["meteo_lon"])))
        r = boite(False, 8, "reglage"); e.set_hexpand(True); r.append(e); r.append(bouton("Rechercher", None, "pilule", rappel=chercher)); c.append(r)
        c.append(zone)
        c.append(reglage("cloud-sun", "Afficher la météo dans la barre des tâches", "", droite=interrupteur(self.cfg["barre_meteo"], lambda on: self.regler(barre_meteo=on))))
        c.append(info("Données Open-Meteo, sans compte ni clé. Seule la ville choisie est envoyée."))

    # ------------------------------------------------------------------ utilitaires
    def plus_tard(self, page):
        GLib.timeout_add(800, lambda: (self.aller(page, False), False)[1])

    def toast(self, msg):
        S.detacher(["notify-send", "-a", "Paramètres", "-i", "preferences-system", "-t", "3000", "Paramètres", msg])

def geocoder(ville):
    if S.DEMO: return [dict(name="Paris", admin1="Île-de-France", country="France", latitude=48.85, longitude=2.35)]
    q = urllib.parse.urlencode(dict(name=ville, count=6, language="fr", format="json"))
    return json.load(urllib.request.urlopen("https://geocoding-api.open-meteo.com/v1/search?" + q, timeout=10)).get("results", [])

# ================================================================================================ composants de page
def prefixe(masque):
    import ipaddress
    masque = masque.strip().lstrip("/")
    if masque.isdigit(): return int(masque)
    return ipaddress.ip_network("0.0.0.0/" + masque).prefixlen


def ipaddress_masque(adr):
    import ipaddress
    try: return ipaddress.ip_interface(adr if "/" in adr else adr + "/24").network.netmask if adr else "255.255.255.0"
    except ValueError: return "255.255.255.0"


def regrouper(racine, cfg):
    """Studio, façon Réglages : les réglages qui se suivent dans une même colonne forment une seule carte à lignes séparées."""
    if not str(cfg.get("theme", "")).startswith("studio"): return
    def passe(b):
        w = b.get_first_child(); suite = []
        while w is not None:
            n = w.get_next_sibling()
            if w.has_css_class("reglage") and not w.has_css_class("groupe-studio"): suite.append(w)
            else:
                fermer(b, suite); suite = []
                if isinstance(w, Gtk.Box) and not w.has_css_class("groupe-studio"): passe(w)
            w = n
        fermer(b, suite)
    def fermer(b, suite):
        if len(suite) < 2 or not (isinstance(b, Gtk.Box) and b.get_orientation() == Gtk.Orientation.VERTICAL): return
        g = boite(True, 0, "groupe-studio"); b.insert_child_after(g, suite[-1])
        for w in suite: b.remove(w); g.append(w)
    passe(racine)

def groupe_titre(t):
    return label(t, "groupe-titre")

def reglage(icone, titre, sous=None, droite=None, clic=None, gicon=None):
    bx = boite(False, 16)
    if gicon is not None: bx.append(gicon_image(gicon, 26))
    elif icone: bx.append(ico(icone, 20, "c"))
    v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER)
    v.append(label(titre, "reglage-titre", wrap=True))
    if sous: v.append(label(sous, "reglage-sous", wrap=True))
    bx.append(v)
    if droite is not None:
        droite.set_valign(Gtk.Align.CENTER); bx.append(droite)
    if clic:
        bx.append(ico("chevron-right", 16, "d"))
        b = Gtk.Button(); b.add_css_class("reglage"); b.set_child(bx); b.connect("clicked", lambda *_: clic()); return b
    bx.add_css_class("reglage")
    return bx

def info(t):
    b = boite(False, 10, "info-bulle", margin_top=8); b.append(ico("info", 16, "c")); b.append(label(t, wrap=True, hexpand=True)); return b

def dim(w, largeur):
    w.set_size_request(largeur, -1); return w

def deroulant(options, courant, rappel, largeur=200, recherche=False):
    sl = Gtk.StringList.new([o[1] for o in options])
    d = Gtk.DropDown(model=sl)
    if recherche:
        d.set_enable_search(True)
        d.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, "string"))
    idx = next((i for i, o in enumerate(options) if str(o[0]) == str(courant)), 0)
    d.set_selected(idx); d.set_size_request(largeur, -1)
    dernier = [str(courant)]
    def chg(dd, _p):
        i = dd.get_selected()
        if 0 <= i < len(options) and str(options[i][0]) != dernier[0]:
            dernier[0] = str(options[i][0]); rappel(options[i][0])
    d.connect("notify::selected", chg)
    return d

def avatar(taille, nom):
    face = os.path.expanduser("~/.face")
    ov = Gtk.Overlay(); ov.add_css_class("avatar"); ov.set_size_request(taille, taille)
    if os.path.exists(face):
        p = vignette(face, taille, taille)
        fr = Gtk.Frame(); fr.set_child(p); fr.set_overflow(Gtk.Overflow.HIDDEN)
        pr = Gtk.CssProvider(); pr.load_from_string("frame { border-radius: 50%%; border: none; min-width: %dpx; min-height: %dpx; }" % (taille, taille))
        fr.get_style_context().add_provider(pr, 900); ov.set_child(fr)
    else:
        l = label(nom[:1].upper(), xalign=0.5)
        pr = Gtk.CssProvider(); pr.load_from_string("label { font-size: %dpx; }" % int(taille * 0.42)); l.get_style_context().add_provider(pr, 900)
        ov.set_child(l)
    ov.set_halign(Gtk.Align.START); ov.set_valign(Gtk.Align.CENTER)
    return ov

def apercu_theme(cle, accent, cfg=None):
    c = dict(cfg or {}); c.update(theme=cle, accent=accent, transparence=True)
    if cle in ("auto", "studioauto"): c["theme"] = theme.theme_effectif(c)
    p = theme.palette(c); accent = p["accent"]
    da = Gtk.DrawingArea(); da.set_size_request(168, 94); da.add_css_class("apercu-theme")
    def dessin(area, cr, w, h):
        def rgb(hx): hx = theme.couleur_pleine(hx, p["panneau_plein"]); return tuple(int(hx.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
        cr.set_source_rgb(*rgb(p["fond"])); cr.rectangle(0, 0, w, h); cr.fill()
        im = p.get("imitation")
        if im == "onze":        # barre des tâches centrée, pas de barre en haut
            cr.set_source_rgb(*rgb(p["panneau_plein"])); cr.rectangle(0, h - 14, w, 14); cr.fill()
            for i in range(5):
                cr.set_source_rgb(*rgb(accent if i == 0 else p["attenue"])); cr.rectangle(w / 2 - 26 + i * 11, h - 10, 7, 7); cr.fill()
        elif im == "macos":     # barre des menus fine + Dock flottant
            cr.set_source_rgb(*rgb(p["panneau_plein"])); cr.rectangle(0, 0, w, 7); cr.fill()
            cr.rectangle(w / 2 - 36, h - 15, 72, 11); cr.fill()
            for i, col in enumerate(("#4dabf7", "#ff6b6b", "#ffd43b", "#69db7c", "#da77f2")):
                cr.set_source_rgb(*rgb(col)); cr.rectangle(w / 2 - 31 + i * 13, h - 13, 8, 7); cr.fill()
        else:
            cr.set_source_rgb(*rgb(p["panneau_plein"])); cr.rectangle(0, h - 16, w, 16); cr.fill()
            cr.rectangle(0, 0, w, 9); cr.fill()
        cr.set_source_rgb(*rgb(p["carte"])); cr.rectangle(w * 0.28, h * 0.22, w * 0.44, h * 0.52); cr.fill()
        cr.set_source_rgb(*rgb(accent)); cr.rectangle(w * 0.33, h * 0.30, w * 0.16, 6); cr.fill()
        if not im: cr.rectangle(w / 2 - 6, h - 12, 12, 8); cr.fill()
        cr.set_source_rgb(*rgb(p["attenue"]))
        for i in range(3): cr.rectangle(w * 0.33, h * 0.42 + i * 9, w * 0.32, 4); cr.fill()
    da.set_draw_func(dessin)
    return da

def demander(parent, titre, sous, valeur, rappel, secret=False):
    d = Gtk.Window(transient_for=parent, modal=True, title=titre, default_width=420); d.add_css_class("parametres")
    v = boite(True, 10, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
    v.append(label(titre, "page-titre", wrap=True)); v.append(label(sous, "attenue"))
    e = Gtk.PasswordEntry(show_peek_icon=True) if secret else Gtk.Entry(text=valeur)
    v.append(e)
    r = boite(False, 8, halign=Gtk.Align.END)
    def ok(*_): d.close(); rappel(e.get_text())
    e.connect("activate", ok)
    r.append(bouton("Annuler", None, "fantome", rappel=d.close)); r.append(bouton("Valider", None, "pilule", rappel=ok)); v.append(r)
    d.set_child(v); d.present(); e.grab_focus()

def confirmer(parent, titre, sous, action, rappel):
    d = Gtk.Window(transient_for=parent, modal=True, title=titre, default_width=420); d.add_css_class("parametres")
    v = boite(True, 10, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
    v.append(label(titre, "page-titre", wrap=True)); v.append(label(sous, "attenue", wrap=True))
    r = boite(False, 8, halign=Gtk.Align.END)
    r.append(bouton("Annuler", None, "fantome", rappel=d.close)); r.append(bouton(action, None, "pilule", rappel=lambda: (d.close(), rappel(True)))); v.append(r)
    d.set_child(v); d.present()

def main():
    Parametres().run(sys.argv)
