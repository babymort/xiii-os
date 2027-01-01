# Thèmes Glace et Relief : lisibilité, disposition inchangée par rapport au Studio, fonds d'écran, bascule jour / nuit, retour en arrière.
# Usage : xvfb-run python3 tests/glace.py [/usr/lib/xiii]
import sys, os, re, tempfile
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "/usr/lib/xiii")
H = tempfile.mkdtemp(prefix="xiii-glace-"); os.environ.update(HOME=H, XDG_CONFIG_HOME=H + "/.config", XDG_DATA_HOME=H + "/.local/share", XDG_CACHE_HOME=H + "/.cache")
import gi; gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
N = [0, 0]
def dit(ok, quoi, info=""): N[0 if ok else 1] += 1; print(("OK        " if ok else "ÉCHEC     ") + quoi + ((" : %s" % (info,)) if info and not ok else ""))
from xiii import config, theme as T, glace, relief, mcp
K = ("glace", "glacenuit"); KR = ("relief", "reliefnuit"); K2 = K + KR

# --- présent partout où un thème se choisit, sans devenir celui par défaut
from xiii.pages_perso import PagesPerso
rang = [k for _t, c in PagesPerso.CATEGORIES_THEMES for k in c]
dit(all(k in T.NOMS_THEMES and k in rang and k in mcp.REGLABLES["theme"][0] for k in K2 + ("glaceauto", "reliefauto")), "Glace et Relief, jour, nuit et auto : dans les Paramètres")
dit(config.DEFAUTS["theme"] == "studio" and T.theme_effectif({"theme": "glaceauto"}) in K and T.theme_effectif({"theme": "reliefauto"}) in KR, "le Studio reste le thème par défaut ; les versions auto choisissent jour ou nuit")

# --- lisible (WCAG 4,5:1), y compris avec les autres accents
for t in K2:
    p = T.palette({"theme": t}); f = {"%s/%s" % (a, b): round(T.contraste(p[a], p[b]), 2) for a in ("texte", "attenue", "accent_lien") for b in ("fond", "panneau", "carte") + (("carte2",) if t in KR else ())}
    f.update({"bouton " + k: round(T.contraste(p["sur_accent"], p[k]), 2) for k in ("accent", "accent_haut", "accent_bas")})
    dit(min(f.values()) >= 4.5, t + " : textes et boutons au-dessus de 4,5:1", {k: v for k, v in f.items() if v < 4.5})

# --- l'habillage seulement : mêmes indicateurs de disposition, et rien de Glace dans les autres thèmes
dit(all(T.palette({"theme": t})["studio"] for t in K2) and all(T.palette({"theme": t}).get("glace") for t in K) and all(T.palette({"theme": t}).get("relief") for t in KR) and not T.palette({"theme": "studio"}).get("glace"), "Glace et Relief gardent la disposition du Studio")
dit(all(glace.css(T.palette({"theme": t})) == "" for t, _n, _d in T.THEMES if not t.startswith("glace")) and all(relief.css(T.palette({"theme": t})) == "" for t, _n, _d in T.THEMES if not t.startswith("relief")), "aucun autre thème n'est touché")
e = []
for t in K2:
    for g in (T.css_shell, T.css_parametres):
        for c in ({"theme": t}, {"theme": t, "animations": False, "transparence": False, "accent": "#d4e157"}):
            pr = Gtk.CssProvider(); pr.connect("parsing-error", lambda _p, s, er: e.append((t, s.get_start_location().lines, er.message))); pr.load_from_string(g(c))
dit(not e, "feuilles de style sans erreur", e[:4])
dit("transition" not in glace.css(T.palette({"theme": "glace", "animations": False})) + relief.css(T.palette({"theme": "relief", "animations": False})), "animations coupées : plus aucun mouvement")

# --- fonds d'écran : fournis, assortis, et le paysage vivant revient
dit(all(os.path.exists(T.FONDS_XIII[t]) and T.fond_theme({"theme": t, "accent": "#d4e157"}) == T.FONDS_XIII[t] for t in K2), "un fond par version, quel que soit l'accent")
config.modifier(theme="studio", fond_dynamique="vivant", fond=T.FONDS_XIII["studio"])
c = config.modifier(theme="glace"); c = config.modifier(fond=T.fond_assorti(c)); a = (c["fond"].endswith("glace-clair.jpg"), c["fond_dynamique"])
c = config.modifier(theme="glacenuit"); c = config.modifier(fond=T.fond_assorti(c)); b = c["fond"].endswith("glace-nuit.jpg")
c = config.modifier(theme="reliefnuit"); c = config.modifier(fond=T.fond_assorti(c)); b = b and c["fond"].endswith("relief-nuit.jpg")
c = config.modifier(theme="studio"); dit(a == (True, "") and b and c["fond_dynamique"] == "vivant", "le paysage vivant s'efface avec Glace et revient ensuite", (a, b, c["fond_dynamique"]))
config.modifier(theme="glace", fond="/tmp/ma-photo.jpg"); c = config.modifier(theme="studio"); dit(c["fond"] == "/tmp/ma-photo.jpg" and not c["fond_dynamique"], "une photo choisie sous Glace reste en place", c["fond_dynamique"])

# --- verre des barres : la teinte s'épaissit sur un fond difficile, le texte reste lisible
try: from xiii import mica
except (ImportError, ValueError): mica = None; print("SAUTÉ     barres lisibles : Gtk4LayerShell absent ici")
if mica:
    from gi.repository import GdkPixbuf
    R = {}
    for nom, coul in (("noir", 0x000000ff), ("blanc", 0xffffffff)):
        f = H + "/%s.png" % nom; pb = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 240, 140); pb.fill(coul); pb.savev(f, "png", [], [])
        for t in K: p = T.palette({"theme": t}); o = mica.opacite_lisible(f, p, .46); R[nom, t] = (round(o, 2), round(T.contraste(p["attenue"], T.melange("#000000" if nom == "noir" else "#ffffff", p["panneau_plein"], o)), 2))
    dit(all(v[1] >= 4.5 for v in R.values()) and R["blanc", "glace"][0] < R["noir", "glace"][0], "barres lisibles sur fond noir comme sur fond blanc", R)
print("%d OK, %d échec(s)" % tuple(N)); sys.exit(bool(N[1]))
