# OS XIII — essais des améliorations de l'existant : lanceur, films, sites, calculs, retouche, notifications, factures, annotations, Studio.
#   python3 tests/ameliorations.py [DOSSIER_DES_CAPTURES]
import os, sys, json, tempfile, subprocess, datetime
H = tempfile.mkdtemp(); os.environ["HOME"] = H; [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME")]
sys.path.insert(0, "/usr/lib/xiii")
def dire(ok, t): print(("OK        " if ok else "ÉCHEC     ") + "Améliorations : " + t, flush=True); return ok

try:
    import gi; gi.require_version("Gtk4LayerShell", "1.0"); from gi.repository import Gtk4LayerShell          # noqa : présent sur OS XIII
except (ImportError, ValueError):
    import gi.repository, types; m = types.ModuleType("gi.repository.Gtk4LayerShell"); sys.modules[m.__name__] = m; gi.repository.Gtk4LayerShell = m
from xiii import lanceur as LA
R = [("app", None, n, "", None) for n in ("Fichiers", "Firefox", "Fiches")]
LA.apprendre("fir", "Firefox"); LA.apprendre("fi", "Firefox"); d = LA.lire_choix()
dire([x[2] for x in LA.trier(R, "fi", d)] == ["Firefox", "Fichiers", "Fiches"] and LA.trier(R, "zz", d) == R and LA.lire_choix()["fi"]["Firefox"] == 3, "le lanceur propose d'abord ce qu'on a déjà choisi")

from xiii import film as F
va = {"a.mp4": 3.0, "b.mp4": 60.0, "c.jpg": 0}; T = F.durees(list(va), 30, va.get)
dire(abs(sum(T) - 2 * F.FONDU - 30) < .2 and T[0] <= 3 and F.durees(list(va), 0, va.get) == [3.0, 8.0, 4.0], "petit film : durée demandée répartie %s" % [round(x, 1) for x in T])
for i, (c, t) in enumerate((("red", "1200x800"), ("blue", "600x900"))): subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=%s:s=%s" % (c, t), "-frames:v", "1", H + "/%d.jpg" % i])
s = H + "/v.mp4"
try: F.assembler([H + "/0.jpg", H + "/1.jpg"], s, "Vertical", None, lambda *_: None, "vertical", 6)
except Exception as e: print(e)
r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height:format=duration", "-of", "json", s], capture_output=True, text=True).stdout; r = json.loads(r or "{}")
dire(r.get("streams") and (r["streams"][0]["width"], r["streams"][0]["height"]) == (1080, 1920) and abs(float(r["format"]["duration"]) - 6) < .4, "film vertical 1080 × 1920 de 6 s (%s)" % (r.get("format") or {}).get("duration"))

from xiii import sites_web as SW
u = "https://mail.google.com/"
dire(len({SW.ident(u), SW.ident(u, "Pro"), SW.ident(u, "Perso"), SW.ident(u, "日本")}) == 4 and SW.ident(u, "Pro").startswith(SW.ident(u)), "un site, plusieurs comptes : une session par compte")

from xiii import calculs_prod as P
ok = all(P.tc_images(P.tc_texte(n, b), b) == n for b in P.BASES for n in (0, 1, 1799, 1800, 1801, 17981, 17982, 107892, 2589407 if "DF" in b else 1234567))
dire(ok and P.tc_texte(1800, "29,97 DF") == "00:01:00;02" and P.tc_texte(17982, "29,97 DF") == "00:10:00;00" and P.tc_images("01:00:00:00") == 90000, "timecode juste dans toutes les cadences, drop frame compris")
dire(abs(P.go(180, 250, 2) - 675) < .1 and P.cartes(337.5, 160) == 3 and P.batteries(98, 45, 8) == 5 and P.ralenti(100, 25, 4) == (4, 25, 16) and P.lecture("l'été arrive vite", 120) == (3, 1.5), "cartes, batteries, ralenti et durée d'un texte")

from xiii import notifs as N
for p in ("Clip Alpha", "Clip Alpha 2", "Mariage"): os.makedirs(H + "/XIII/" + p)
dire((N.projet_de("Copie finie", "<b>Clip_Alpha 2</b> : 3 cartes"), N.projet_de("Clip Alpha", ""), N.projet_de("Mise à jour", "remariages")) == ("Clip Alpha 2", "Clip Alpha", ""), "une notification retrouve son projet")

r = subprocess.run([sys.executable, "-c", 'import sys; sys.path.insert(0,"/usr/lib/xiii"); sys.argv=["x","--test"]; from xiii.facturo import main; main()'], capture_output=True, text=True)
dire("FACTURO OK" in r.stdout, "FACTURO : trois relances de plus en plus fermes, export FEC équilibré " + r.stderr[-300:])

import cairo
from xiii import annoter as A
im = cairo.ImageSurface(cairo.FORMAT_ARGB32, 800, 500); c = cairo.Context(im); c.set_source_rgb(1, 1, 1); c.paint(); c.set_source_rgb(0, 0, 0)
for x in range(0, 800, 4): c.rectangle(x, 300, 2, 100)
c.fill(); im.write_to_png(H + "/c.png"); im = A.ouvrir(H + "/c.png")
O = [{"type": "fleche", "points": [(50, 50), (200, 150)], "couleur": "#e5484d"}, {"type": "flou", "points": [(100, 290), (300, 410)]}, {"type": "texte", "points": [(400, 100)], "texte": "Ici", "couleur": "#ffffff"},
     {"type": "numero", "points": [(700, 80)], "texte": "1", "couleur": "#3b82f6"}, {"type": "cadre", "points": [(600, 200), (500, 260)], "couleur": "#30a46c"}, {"type": "trait", "points": [(10, 200), (40, 210), (90, 190)], "couleur": "#f0883e"}]
s = A.rendre(im, O); b = bytes(s.get_data()); px = lambda x, y: tuple(b[y * s.get_stride() + 4 * x:][:3]); L = {px(x, 350)[0] for x in range(110, 290)}
dire(px(125, 100)[2] > 200 and px(125, 100)[0] < 120 and min(L) > 60 and max(L) < 200 and {px(x, 350)[0] for x in range(400, 500)} >= {0, 255}, "annoter : flèche rouge, zone floutée illisible, le reste intact")
dire(A.nom_copie(H + "/c.png").endswith("c annotée.png"), "l'original n'est jamais remplacé")

import gi; gi.require_version("Gtk", "4.0")
from xiii import studio as ST
D = ST.Donnees("Mariage"); T = D.taches(); T += [{"id": i, "titre": i, "statut": "a_faire"} for i in "abc"]; D.ecrire("taches")
T[1]["apres"] = ["a"]; D.ecrire("taches"); T[2]["apres"] = ["b"]; D.ecrire("taches")
boucle = D.peut_suivre(T[0], T[2]); T.pop(0); D.ecrire("taches"); seule = D.attend(D.taches()[0]); D.annuler()
dire(not boucle and seule == [] and [t["id"] for t in D.taches()] == ["a", "b", "c"] and D.attend(D.taches()[1])[0]["id"] == "a" and ST.Donnees("Mariage").taches()[0]["id"] == "a", "Studio : une tâche en attend une autre sans boucle, Ctrl+Z rend une tâche supprimée")

# ------------------------------------------------------------------ à l'écran
from gi.repository import Gtk, GLib, Gdk
if not Gtk.init_check(): print("(pas d'écran : fenêtres non essayées)"); sys.exit()
SORTIE = sys.argv[1] if len(sys.argv) > 1 else None
def tourner(s):
    b = GLib.MainLoop(); GLib.timeout_add(int(s * 1000), b.quit); b.run()
def photo(w, nom):
    if not SORTIE: return
    pa = Gtk.WidgetPaintable.new(w); sn = Gtk.Snapshot(); pa.snapshot(sn, w.get_width(), w.get_height()); n = sn.to_node()
    if n: w.get_native().get_renderer().render_texture(n, None).save_to_png(os.path.join(SORTIE, nom + ".png"))
erreurs = []; sys.excepthook = lambda *e: (erreurs.append(str(e[1])), sys.__excepthook__(*e))
from xiii import appli, calculatrice as CA, facturo as FA
app = CA.Calculatrice(); app.register(None); app.activate(); app.modes.set_selected(5); tourner(.6); photo(app.win, "calculatrice")
dire(not erreurs and app.conv.get_visible(), "Calculatrice : mode Production"); app.win.destroy()
ST.css(); w = Gtk.Window(default_width=1100, default_height=760); w.add_css_class("parametres"); V = ST.Studio(projet="Mariage") if hasattr(ST, "Studio") else next(v for v in vars(ST).values() if isinstance(v, type) and hasattr(v, "vue_calendrier"))(projet="Mariage")
V.d.taches()[0]["echeance"] = datetime.date.today().isoformat(); V.d.ecrire("taches"); V.vue_taches = "toutes"; w.set_child(V.page("taches")); w.present(); tourner(.5); photo(w, "studio-taches")
V.vue_taches = "moiscal"; V.remplir("taches"); tourner(.3); photo(w, "studio-mois"); V.mois_vus["taches"] = 2; V.remplir("taches"); tourner(.3)
n = len(V.d.passe); V.annuler(); tourner(.3); dire(not erreurs and len(V.d.passe) == n - 1, "Studio : liste, mois suivant, annuler"); w.destroy()
FA.DOSSIER = H; FA.FICHIER = H + "/f.json"; d = FA.charger(); d["emetteur"]["nom"] = "Moi"
f = FA.nouvelle(d, "facture", {"nom": "Label X"}, [{"libelle": "Clip", "qte": 1, "pu": 900, "tva": 20}], "Clip Alpha"); FA.emettre(d, f); f["echeance"] = "2026-01-15"; f["relances"] = [{"date": "2026-02-01"}]; FA.sauver(d)
from xiii.ui import boite
w = Gtk.Window(default_width=980, default_height=420); w.add_css_class("parametres"); v = boite(True, 10, margin_top=20, margin_start=24, margin_end=24); FA.page(v, lambda: None, w); w.set_child(v); w.present(); tourner(.4); photo(w, "facturo"); dire(not erreurs, "FACTURO : relancer et exporter"); w.destroy()
# ------------------------------------------------------------------ apparence
from xiii import ui, theme as TH, projets as PJ, config as CF, premiers_pas as PP
m = [("x", "Ouvrir", None), ("x", "Ouvrir avec A", None), ("x", "Ouvrir avec B", None), None, ("x", "Envoyer à X", None), None, ("x", "Copier", None)]
g = ui.grouper(m, [("app-window", "Ouvrir avec", ("Ouvrir avec ",)), ("send", "Envoyer", ("Envoyer ",))])
dire([x and x[1] for x in g] == ["Ouvrir", "Ouvrir avec", None, "Envoyer à X", None, "Copier"] and len(g[1][2]) == 2, "menus courts : ce qui se ressemble passe en sous-menu, un élément seul reste direct")
p = TH.palette({"theme": "studio"}); u = TH.unifier("a { font-family: 'IBM Plex Mono', monospace; font-size: 10px; } b { font-family: \"Space Grotesk\"; font-size: 13px; }", p)
dire(p["police"] in u and "Space Grotesk" not in u and "11px" in u and "13px" in u and TH.css_densite(p) == "" and "min-height: 28px" in TH.css_densite(dict(p, densite=.7)), "une seule famille de titres, rien sous 11 px, mode compact")
c1 = PJ.couleur("Clip Alpha", {}); dire(c1 == PJ.couleur("Clip Alpha", {}) and PJ.couleur("Clip Alpha", {"couleurs_projets": {"Clip Alpha": "#d9549a"}}) == "#d9549a", "chaque projet garde sa couleur")
for t in ("studio", "studionuit"):
    q = TH.palette({"theme": t}); pire = min(TH.contraste(q["texte"], TH.melange(q["carte"], h, .16 if q["clair"] else .24)) for _n, h in PJ.COULEURS)
    dire(pire >= 7, "titre lisible sur les 8 couleurs de projet, %s (%.1f:1 au pire)" % (t, pire))
appli.preparer(); w = Gtk.Window(default_width=420, default_height=560); w.add_css_class("parametres"); b = ui.boite(True, 0); w.set_child(b)
b.append(ui.etat_vide("calendar-days", "Rien de prévu", "Double-cliquez sur un jour, ou utilisez « Événement ».", ("Ajouter", "plus", lambda: None))); w.present(); tourner(.3); photo(w, "etat-vide")
fait = []; g[1] = ("app-window", "Ouvrir avec", [("video", "VLC", lambda: fait.append(1)), ("image", "GIMP", lambda: None)]); g[0] = ("folder-open", "Ouvrir", lambda: None); pop = ui.popover_menu(b, g); tourner(.3)
def boutons(x):
    R = []; c = x.get_first_child()
    while c: R += [c] if isinstance(c, Gtk.Button) else boutons(c); c = c.get_next_sibling()
    return R
boutons(pop)[1].emit("clicked"); tourner(.2); n = len(boutons(pop)); photo(pop, "sous-menu"); boutons(pop)[0].emit("clicked"); tourner(.2); r = len(boutons(pop)); boutons(pop)[1].emit("clicked"); tourner(.2); boutons(pop)[1].emit("clicked"); tourner(.2)
dire((n, r, fait) == (3, 4, [1]) and not erreurs, "sous-menu : ouvrir, revenir, choisir"); w.destroy()
a = PP.PremiersPas(); a.register(None); a.activate(); tourner(.4); photo(a.win, "pas-1"); a.suivant(); tourner(.6); photo(a.win, "pas-2"); dire(not erreurs and PP.ETAPES[a.i] == "usage", "premiers pas : apparence Studio, puis votre usage"); a.win.destroy()
