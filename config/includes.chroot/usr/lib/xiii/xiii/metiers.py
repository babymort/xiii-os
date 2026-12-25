# OS XIII — vue simple : le menu, les espaces et les modes ne montrent que ce qui sert au métier choisi. Rien n'est retiré :
# la recherche trouve toujours tout, et « Tout afficher » (menu Démarrer, Paramètres) rend la vue complète.
# Application développée par Matthieu Lamotte.
from . import config

# clé : (nom, phrase, icône, espaces, modes, applis XIII en plus)
METIERS = {
    "realisation": ("Réalisation", "Tournages, projets, rushes, factures", "clapperboard", {"organisation", "video", "plateau", "echanges", "documents"}, ("production", "fiction", "backup"), {"xiii-suite-accueil", "xiii-pret", "xiii-melangeur", "xiii-renommer", "xiii-archivage", "xiii-bilan-semaine"}),
    "regie": ("Régie multicam", "Direct, tally, NDI, mélangeur", "radio-tower", {"plateau", "video", "echanges", "organisation"}, ("multicam", "production", "backup"), {"xiii-suite-accueil", "xiii-pret", "xiii-melangeur"}),
    "montage": ("Montage et son", "Rushes, conversion, son, sous-titres", "film", {"video", "image", "echanges", "documents"}, ("creation", "backup", "production"), {"xiii-suite-accueil", "xiii-renommer", "xiii-archivage"}),
    "creation": ("Image et 3D", "Photo, dessin, graphisme, code", "palette", {"image", "video", "echanges", "documents"}, ("creation",), {"xiii-claude-code"}),
    "bureau": ("Bureau et famille", "Documents, mails, photos, Internet", "file-text", {"documents", "organisation", "echanges", "image"}, (), set()),
    "jeu": ("Jeux", "Consoles, boutiques, émulateurs", "gamepad-2", {"jeux", "echanges", "ailleurs"}, ("gaming",), set()),
}
# applis XIII spécialisées : seules celles-ci peuvent être masquées, jamais un logiciel que vous avez installé
SPECIALES = {"xiii-suite-accueil", "xiii-pret", "xiii-melangeur", "xiii-renommer", "xiii-archivage", "xiii-bilan-semaine", "xiii-claude-code", "xiii-terminal", "xiii-ia", "xiii-resolve"}

def simple(cfg):
    """Le métier de la vue simple, ou None en vue complète."""
    return METIERS.get(cfg.get("metier")) if cfg.get("vue") == "simple" else None

def visible(desktop_id, cfg):
    m = simple(cfg)
    if not m: return True
    i = (desktop_id or "").removesuffix(".desktop")
    if i == "xiii-blackmagic": return "plateau" in m[3]
    if i.startswith("xiii-espace-"): return i[12:] in m[3] or i[12:] == "entretien"
    return i not in SPECIALES or i in m[5]

def modes(cfg):
    """Modes proposés en haut de l'écran ; celui en cours reste toujours visible."""
    from .modes import MODES
    m = simple(cfg)
    return [x for x in MODES if not m or x[0] in m[4] or x[0] in ("classique", cfg.get("mode_bureau"))]

def choisir(metier): return config.modifier(vue="simple", metier=metier) if metier in METIERS else config.modifier(vue="complete")

def choix(cfg, apres=None):
    """Tuiles de choix : « Tout afficher » et les métiers (Paramètres, premiers pas)."""
    from .ui import Gtk, Gdk, boite, label, ico
    p = Gtk.CssProvider(); p.load_from_string(".choix-carte { padding: 12px; border-radius: 14px; } .choix-carte:checked { outline: 2px solid currentColor; outline-offset: -2px; }")
    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), p, 850)
    g = Gtk.FlowBox(max_children_per_line=4, min_children_per_line=2, selection_mode=Gtk.SelectionMode.NONE, column_spacing=10, row_spacing=10, homogeneous=True); premier = None
    actuel = cfg.get("metier") if simple(cfg) else ""
    for k, nom, sous, ic in [("", "Tout afficher", "Tous les outils et tous les modes", "layout-grid")] + [(k, m[0], m[1], m[2]) for k, m in METIERS.items()]:
        b = Gtk.ToggleButton(active=k == actuel); b.add_css_class("carte"); b.add_css_class("choix-carte")
        if premier: b.set_group(premier)
        premier = premier or b; x = boite(True, 6); x.append(ico(ic, 24, "c")); x.append(label(nom, "gras", xalign=.5)); x.append(label(sous, "petit", "attenue", xalign=.5, wrap=True, largeur=22)); b.set_child(x)
        b.connect("toggled", lambda b, k=k: b.get_active() and (choisir(k), apres and apres())); g.append(b)
    return g
