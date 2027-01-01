# OS XIII — « Mon activité » : les chiffres sur un jeu de factures, ce qui attend, et la vraie page affichée dans Studio XIII. Sans réseau.
#   xvfb-run -a python3 tests/activite.py
import os, sys, json, tempfile, datetime
sys.path.insert(0, "/usr/lib/xiii")
T = tempfile.mkdtemp(); os.environ.update(HOME=T, XDG_CONFIG_HOME=T + "/.config", XDG_RUNTIME_DIR=T); os.makedirs(T + "/.config"); os.makedirs(T + "/XIII")
KO = 0
def dit(ok, t, info=""):
    global KO; KO += not ok; print(("OK        " if ok else "ÉCHEC     ") + t + (" : %s" % (info,) if info and not ok else ""), flush=True)
from xiii import activite as A, facturo as F
J = datetime.date
def fac(num, client, ht, date, ech, regl=(), typ="facture"):
    return {"id": num or "b", "numero": num, "type": typ, "date": date, "echeance": ech, "client": {"nom": client}, "projet": "", "lignes": [{"libelle": "x", "qte": 1, "pu": ht, "tva": 20}], "reglements": [{"date": d, "montant": m} for d, m in regl]}
L = [fac("F1", "Label X", 1000, "2027-02-01", "2027-03-01", [("2027-02-20", 1200)]), fac("F2", "Théâtre", 500, "2027-03-01", "2027-03-31", [("2027-03-02", 100)]), fac("F3", "Label X", 200, "2027-03-02", "2027-04-01", typ="avoir"),
     fac("F4", "Mairie", 300, "2026-01-10", "2026-02-10", [("2026-02-01", 360)]), fac("", "Mairie", 50, "2027-03-05", "2027-04-05"), fac("F5", "Théâtre", 100, "2026-04-01", "2026-05-01", [("2026-04-30", 120)])]
c = A.chiffres(L, J(2027, 3, 15))
dit([x for x, _m in c["mois"]][0] == (2026, 4) and c["mois"][-1] == ((2027, 3), 100) and c["mois"][-2][1] == 1200 and c["mois"][0][1] == 120 and len(c["mois"]) == 12, "Encaissements : douze mois, rangés à la date du règlement", c["mois"])
dit(c["annee"] == 1300 and c["avant"] == 360, "L'année en cours est comparée à la même date de l'an passé", (c["annee"], c["avant"]))
dit(c["du"] == 500 and c["brouillons"] == 60, "Reste dû sans les avoirs ni les brouillons", (c["du"], c["brouillons"]))
dit([(n, x) for n, x, _p in c["clients"]] == [("Label X", 800), ("Théâtre", 600)] and abs(sum(p for *_x, p in c["clients"]) - 1) < 1e-9, "Clients sur un an : avoir déduit, année passée laissée de côté", c["clients"])
dit(A.chiffres([], J(2028, 2, 29))["clients"] == [] and A.chiffres([], J(2028, 2, 29))["avant"] == 0, "Aucune facture, un 29 février : pas d'erreur")
auj = J.today(); hier = lambda n: (auj - datetime.timedelta(n)).isoformat()
L = [fac("F1", "Label X", 1000, hier(40), hier(10)), fac("F2", "Théâtre", 500, hier(90), hier(60), [(hier(30), 100)]), fac("F3", "Mairie", 300, hier(3), (auj + datetime.timedelta(27)).isoformat()), fac("", "Festival", 50, hier(1), hier(-29))]
L[1]["relances"] = [{"date": hier(20)}]; d = F.charger(); d["factures"] = L; F.sauver(d)
t = A.attend(L, [{"titre": "Louer le FX6", "statut": "a_faire", "echeance": hier(2)}, {"titre": "Fait", "statut": "fait", "echeance": hier(2)}])
dit([x[1] for x in t] == ["Théâtre doit 500,00 €", "Label X doit 1 200,00 €", "Facture à envoyer : Festival", "Louer le FX6"] and "relancée 1 fois" in t[0][2], "Ce qui attend : le plus vieux retard d'abord, puis brouillons et tâches", t)
import gi; gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
if Gtk.init_check():
    from xiii.studio import Studio
    from xiii import studio
    vu = []; s = Studio(ouvrir_page=vu.append); w = Gtk.Window(default_width=1180, default_height=760); sc = s.page("activite"); dit(sc.get_child() is None, "Rien n'est lu tant que la page n'est pas ouverte")
    w.set_child(sc); w.present(); b = GLib.MainLoop(); GLib.timeout_add(900, b.quit); b.run()
    def tous(x):
        yield x
        e = x.get_first_child()
        while e: yield from tous(e); e = e.get_next_sibling()
    W = list(tous(sc)); txt = [x.get_text() for x in W if isinstance(x, Gtk.Label)]; B = [x for x in W if isinstance(x, Gtk.Button)]
    dit("Théâtre doit 500,00 €" in txt and "Vos clients sur un an" in txt and sum("act-barre" in x.get_css_classes() for x in W) == 12, "La page s'affiche : liste, clients, douze barres", txt)
    larg = sc.get_child().measure(Gtk.Orientation.HORIZONTAL, -1)[0]; dit(larg <= 800, "La page tient sur un écran de 1024 pixels, menu compris", larg)
    next(x for x in B if any(isinstance(y, Gtk.Label) and y.get_text() == "Relancer" for y in tous(x))).emit("clicked"); dit(vu == ["factures"], "« Relancer » mène aux factures", vu)
    d["factures"] = []; F.sauver(d)
    s.remplir("activite"); dit(any(isinstance(x, Gtk.Label) and x.get_text() == "Faire une facture" for x in tous(sc)), "Sans aucune facture : la page dit quoi faire")
print("%d échec(s)" % KO); sys.exit(bool(KO))
