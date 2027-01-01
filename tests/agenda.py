# OS XIII — Calendrier : rendez-vous qui se répètent (dates, heure d'été, rappels, export .ics, fenêtre). Sans réseau.
#   xvfb-run -a python3 tests/agenda.py
import os, sys, tempfile, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, "/usr/lib/xiii")
T = tempfile.mkdtemp(); os.environ.update(HOME=T, XDG_CONFIG_HOME=T + "/.config", XDG_RUNTIME_DIR=T); os.makedirs(T + "/.config"); KO = 0
def dit(ok, t, info=""):
    global KO; KO += not ok; print(("OK        " if ok else "ÉCHEC     ") + t + (" : %s" % (info,) if info and not ok else ""), flush=True)
from xiii import agenda as A, agenda_donnees as AD
A.ICI = AD.ICI = P = ZoneInfo("Europe/Paris"); d = lambda *x: dt.datetime(*x, tzinfo=P)
ev = lambda a, z, **k: dict({"id": "r", "titre": "Point prod", "debut": a.isoformat(), "fin": z.isoformat(), "journee": False, "lieu": "", "rappel": 15}, **k)
R = ev(d(2027, 3, 15, 10), d(2027, 3, 15, 11), repete="semaine", sauf=["2027-03-22"])
L = A.dates(R, d(2027, 3, 1), d(2027, 4, 13)); dit([(x.day, x.hour) for x, _z in L] == [(15, 10), (29, 10), (5, 10), (12, 10)], "Chaque lundi à 10 h, une date retirée, même heure après le passage à l'heure d'été", L)
dit(len(A.dates(dict(R, jusqu="2027-03-29", sauf=[]), d(2027, 1, 1), d(2028, 1, 1))) == 3, "La série s'arrête à la date choisie, comprise")
dit([x.day for x, _z in A.dates(dict(R, repete="quinzaine", sauf=[]), d(2027, 3, 1), d(2027, 4, 30))] == [15, 29, 12, 26], "Toutes les deux semaines")
dit(len(A.dates(ev(d(2027, 1, 1, 22), d(2027, 1, 2, 2), repete="jour"), d(2027, 1, 5), d(2027, 1, 6))) == 2, "Un rendez-vous qui passe minuit compte pour la nuit d'avant aussi")
dit(A.dates(ev(d(2027, 3, 15, 10), d(2027, 3, 15, 11)), d(2027, 3, 16), d(2027, 4, 1)) == [], "Sans répétition, rien ne change")
A.sauver([R]); J = A.evenements(d(2027, 4, 5), d(2027, 4, 6)); dit([x["debut"][:16] for x in J if x["source"] == "local"] == ["2027-04-05T10:00"], "L'agenda du jour montre la bonne occurrence", J)
dit([len(A.rappels_a_venir(d(2027, 4, 5, 9, m))) for m in (44, 45, 46)] == [0, 1, 0], "Le rappel sonne une fois, à chaque occurrence")
A.exporter_ics(T + "/a.ics"); t = open(T + "/a.ics").read(); X = A.lire_ics(t, d(2027, 3, 1), d(2027, 3, 31), "x", "#fff"); dit("RRULE:FREQ=WEEKLY;INTERVAL=1" in t and [x["debut"][8:10] for x in X] == ["15", "29"], "Export .ics relu : répétition et date retirée gardées", (t, X))
import gi; gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
if Gtk.init_check():
    def tous(x):
        yield x
        e = x.get_first_child()
        while e: yield from tous(e); e = e.get_next_sibling()
    def voir():
        c = GLib.MainContext.default(); fin = dt.datetime.now() + dt.timedelta(seconds=.4)
        while dt.datetime.now() < fin: c.iteration(False)
        w = [x for x in Gtk.Window.get_toplevels() if x.get_title() == "Événement" and x.get_visible()][-1]; return list(tous(w))
    texte = lambda x: next((y.get_text() for y in tous(x) if isinstance(y, Gtk.Label)), "")
    def clic(W, t): next(x for x in W if isinstance(x, Gtk.Button) and texte(x) == t).emit("clicked")
    class C: win = None; jour = dt.date(2027, 5, 3); mois = jour.replace(day=1); rendu = lambda s: None
    c = C(); A.sauver([]); A.Calendrier.editer(c, None); W = voir(); E = [x for x in W if isinstance(x, Gtk.Entry)]; D = [x for x in W if isinstance(x, Gtk.DropDown)]
    dit(not E[-1].get_parent().get_visible(), "« Jusqu'au » reste caché tant que rien ne se répète"); E[0].set_text("Réunion avec Marc"); D[1].set_selected(2); dit(E[-1].get_parent().get_visible(), "« Jusqu'au » apparaît avec la répétition"); E[-1].set_text("31/05/2027"); clic(W, "Enregistrer")
    e = A.locaux()[0]; dit(e.get("repete") == "semaine" and e.get("jusqu") == "2027-05-31", "La fenêtre enregistre la série", e)
    o = [x for x in A.evenements(d(2027, 5, 10), d(2027, 5, 11)) if x["source"] == "local"][0]; A.Calendrier.editer(c, o); W = voir(); dit([x for x in W if isinstance(x, Gtk.Entry)][1].get_text() == "03/05/2027", "Ouvrir une occurrence ouvre la série, à sa première date"); clic(W, "Retirer le 10/05")
    dit([x.day for x, _z in A.dates(A.locaux()[0], d(2027, 5, 1), d(2027, 6, 30))] == [3, 17, 24, 31], "Une seule date se retire, le reste de la série demeure", A.locaux())
print("%d échec(s)" % KO); sys.exit(bool(KO))
