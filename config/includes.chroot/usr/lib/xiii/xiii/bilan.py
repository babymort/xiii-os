# OS XIII — bilan de la semaine : temps par appli, tâches finies, cartes déchargées, notes de tournage, factures, semaine qui vient.
# Tout est lu sur ce PC, rien n'est envoyé.   xiii-bilan-semaine [--notifier]
# Application développée par Matthieu Lamotte.
import os, sys, json, time, glob, datetime
from . import config, projets


def _json(f, defaut):
    try: return json.load(open(f))
    except (OSError, ValueError): return defaut


def calculer(fin=None):
    """Bilan des sept jours qui finissent hier (ou la veille de « fin »)."""
    fin = fin or datetime.date.today(); J = [(fin - datetime.timedelta(days=k)).isoformat() for k in range(7, 0, -1)]; dans = lambda d: J[0] <= (d or "")[:10] <= J[-1]
    from . import temps_ecran as T
    d = T.charger(); applis = {}
    for j in J:
        for a, s in (d.get(j) or {}).items(): applis[a] = applis.get(a, 0) + s
    faites = []; notes = 0
    for p in [""] + projets.liste():
        faites += [t["titre"] for t in _json(os.path.join(projets.BASE, p, ".studio", "taches.json"), []) if t.get("statut") == "fait" and dans(t.get("fait_le"))]
        notes += sum(len(_json(f, [])) for f in glob.glob(os.path.join(glob.escape(os.path.join(projets.BASE, p, "03_Documents", "Journal") if p else os.path.join(projets.BASE, "Journal")), "????-??-??.json")) if dans(os.path.basename(f)))
    C = [e for e in _json(os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "xiii", "dechargements.json"), []) if dans(e.get("date"))]
    from . import facturo as F
    fa = F.charger()["factures"] if os.path.exists(F.FICHIER) else []; recu = sum(F.r2(p.get("montant")) for f in fa for p in f.get("reglements", []) if dans(p.get("date"))); retard = [f for f in fa if F.retard(f)]
    from . import agenda
    m = datetime.datetime.combine(fin, datetime.time(), agenda.ICI); E = sorted(agenda.evenements(m, m + datetime.timedelta(days=7)), key=lambda e: e["debut"])
    return {"du": J[0], "au": J[-1], "applis": sorted(applis.items(), key=lambda x: -x[1])[:6], "temps": sum(applis.values()), "taches": faites, "notes": notes, "cartes": len(C), "octets": sum(e.get("octets") or e.get("taille") or 0 for e in C),
            "recu": recu, "retard": [(f["numero"], f["client"].get("nom", ""), F.totaux(f)["du"]) for f in retard], "avenir": [(datetime.datetime.fromisoformat(e["debut"]).strftime("%d/%m" if e.get("journee") else "%d/%m %H:%M"), e["titre"]) for e in E[:8]]}


def phrase(b):
    from . import temps_ecran as T
    return " · ".join(x for x in ("%s d'écran" % T.duree(b["temps"]) if b["temps"] else "", "%d tâche(s) finie(s)" % len(b["taches"]) if b["taches"] else "", "%d carte(s) déchargée(s)" % b["cartes"] if b["cartes"] else "", "%d facture(s) en retard" % len(b["retard"]) if b["retard"] else "") if x) or "Semaine calme."


def notifier():
    """Une fois par semaine, au premier passage à partir du lundi 8 h."""
    c = config.charger(); a = datetime.datetime.now(); s = "%d-%d" % a.isocalendar()[:2]
    if not c.get("bilan_semaine", True) or c.get("bilan_vu") == s or (a.weekday() == 0 and a.hour < 8): return False
    config.modifier(_histo=False, bilan_vu=s)
    if not c.get("bilan_vu"): return False          # premier lancement : il n'y a pas encore de semaine à raconter
    import subprocess
    r = subprocess.run(["notify-send", "-a", "Bilan XIII", "-i", "xiii-calendrier", "--action=voir=Voir le bilan", "Votre semaine", phrase(calculer())], capture_output=True, text=True).stdout
    if "voir" in r: subprocess.Popen(["xiii-bilan-semaine"], start_new_session=True)
    return True


def main():
    if "--notifier" in sys.argv: notifier(); return
    import gi; gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk
    from .appli import preparer, page
    from .ui import boite, label, bouton, vider
    from . import temps_ecran as T, facturo as F, systeme as S
    app = Gtk.Application(application_id="fr.xiii.semaine"); fr = lambda j: datetime.date.fromisoformat(j).strftime("%d/%m")
    def activer(app):
        if app.get_active_window(): app.get_active_window().present(); return
        preparer(".b-chiffre { font-size: 26px; font-weight: 600; }"); w = Gtk.ApplicationWindow(application=app, title="Bilan de la semaine", default_width=820, default_height=700); w.add_css_class("parametres"); E = {"fin": datetime.date.today()}
        def remplir():
            b = calculer(E["fin"]); sc, v = page("Votre semaine", "Du %s au %s" % (fr(b["du"]), fr(b["au"])))
            for ic, t, k in (("chevron-left", "Semaine précédente", -7), ("chevron-right", "Semaine suivante", 7)): x = bouton(None, ic, "plat", tip=t, rappel=lambda k=k: (E.update(fin=min(datetime.date.today(), E["fin"] + datetime.timedelta(days=k))), remplir())); v._entete.append(x)
            g = boite(False, 12, homogeneous=True); v.append(g)
            for n, x in ((T.duree(b["temps"]) if b["temps"] else "—", "devant l'écran"), (len(b["taches"]), "tâches finies"), (b["cartes"], "cartes déchargées"), (b["notes"], "notes de tournage"), (F.euros(b["recu"]), "encaissés")):
                c = boite(True, 0, "carte"); c.append(label(str(n), "b-chiffre", ellipsize=True)); c.append(label(x, "petit", "attenue", wrap=True, xalign=0)); g.append(c)
            def bloc(t, L, vide):
                c = boite(True, 6, "carte"); c.append(label(t, "gras"))
                for x in L: c.append(x)
                if not L: c.append(label(vide, "attenue"))
                v.append(c)
            maxi = max([s for _a, s in b["applis"]] or [1]); A = []
            for a, s in b["applis"]: r = boite(False, 10); r.append(label(a, largeur=22, ellipsize=True)); p = Gtk.ProgressBar(fraction=s / maxi, hexpand=True, valign=Gtk.Align.CENTER); r.append(p); r.append(label(T.duree(s), "petit", "attenue")); A.append(r)
            bloc("Applis les plus utilisées", A, "Aucun temps d'écran relevé."); bloc("Fait cette semaine", [label("✓ " + t, wrap=True, xalign=0) for t in b["taches"][:12]], "Aucune tâche cochée dans Studio XIII.")
            if b["retard"]: bloc("Factures en retard", [label("%s · %s · %s" % (n, c, F.euros(x)), xalign=0) for n, c, x in b["retard"]], ""); v.append(bouton("Relancer", "mail", "fantome", rappel=lambda: S.detacher("xiii-facturo")))
            if E["fin"] == datetime.date.today(): bloc("Sept jours à venir", [label("%s  %s" % x, xalign=0, ellipsize=True) for x in b["avenir"]], "Rien à l'agenda.")
            w.set_child(sc)
        remplir(); w.present()
    app.connect("activate", activer); sys.exit(app.run([]))
