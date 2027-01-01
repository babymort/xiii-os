# OS XIII — l'allure de GUSTAVE dans sa fenêtre (AP) : Visi, son personnage, et le thème. Rien ici ne change ce que GUSTAVE sait ou peut faire.
#   panneau()     ce que la page montre et applique au démarrage
#   ordonner(c)   {visi: {…}} ou {theme: {…}}
# Visi est dessiné par la page (visi.js, de joshkim456, licence MIT). Application développée par Matthieu Lamotte.
from . import gustave as G

FIGURES = {"visitor": "Visiteur", "keeper": "Gardien", "sprout": "Pousse", "sentinel": "Sentinelle", "lantern": "Lanterne", "flame": "Flamme", "warden": "Veilleur"}
TETES = {"small": "Petite", "capsule": "Gélule", "big": "Grande", "block": "Bloc", "pebble": "Galet", "drop": "Goutte", "dome": "Dôme", "loaf": "Miche"}; CORPS = {"slight": "Fin", "column": "Colonne", "taper": "Fuselé", "longneck": "Long cou", "shrug": "Épaules hautes", "square": "Carré", "mountain": "Montagne"}
TEINTES = {"origine": "", "ambre": "#f0a050", "bleu": "#4f8dff", "vert": "#4cc38a", "rose": "#ff6f9f", "violet": "#9b8cff", "rouge": "#ff6b5e", "gris": "#a8a8b3"}
PHASES = ("reflet", "vague", "machine", "souffle", "points", "fixe", "non")          # ce qu'il fait, écrit au-dessus de sa tête (visage.js)
PLACES = {"gauche": "À gauche de la zone de saisie", "non": "Seulement dans les réglages"}
MODES = {"auto": "Comme le système", "clair": "Clair", "sombre": "Sombre"}; ACCENTS = {"cuivre": "Cuivre", "bleu": "Bleu", "vert": "Vert", "rose": "Rose", "gris": "Gris"}; STYLES = {"relief": "Relief", "plat": "Plat"}; TAILLES = {"normal": "Normale", "grand": "Grande", "tres-grand": "Très grande"}
def _bon(v, L, sinon): return v if v in L else sinon
def visi():
    r = G.reglage().get("visi"); r = r if isinstance(r, dict) else {}; e = r.get("expressif")
    return {"place": _bon(r.get("place"), PLACES, "gauche"), "phase": _bon(r.get("phase"), PHASES, "reflet"), "figure": _bon(r.get("figure"), FIGURES, "visitor"), "tete": _bon(r.get("tete"), TETES, ""), "corps": _bon(r.get("corps"), CORPS, ""), "teinte": _bon(r.get("teinte"), TEINTES, "ambre"), "expressif": e if isinstance(e, int) and 0 <= e <= 100 else 60, "boule": r.get("boule") is not False, "vivant": r.get("vivant") is not False, "suivre": r.get("suivre") is not False, "entier": r.get("entier") is not False}
def theme():
    r = G.reglage().get("theme"); r = r if isinstance(r, dict) else {}; return {"mode": _bon(r.get("mode"), MODES, "auto"), "accent": _bon(r.get("accent"), ACCENTS, "cuivre"), "taille": _bon(r.get("taille"), TAILLES, "normal"), "style": _bon(r.get("style"), STYLES, "relief")}
def panneau(): return {"visi": visi(), "theme": theme(), "figures": FIGURES, "tetes": TETES, "corps": CORPS, "teintes": TEINTES, "places": PLACES, "modes": MODES, "accents": ACCENTS, "tailles": TAILLES, "styles": STYLES}
def ordonner(c):
    for k, lire in (("visi", visi), ("theme", theme)):
        v = c.get(k)
        if isinstance(v, dict): G.regler(**{k: {**lire(), **{a: b for a, b in v.items() if a in lire() and isinstance(b, (str, int, bool))}}}); G.regler(**{k: lire()})          # ce qui n'a pas de sens reprend sa valeur d'origine
    return panneau()
