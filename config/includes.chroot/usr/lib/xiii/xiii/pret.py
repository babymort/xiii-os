# OS XIII — « Prêt à tourner ? » : ce qu'il faut vérifier avant de partir ou de commencer, sur un seul écran, avec le bouton qui règle chaque point.
#   xiii-pret            la fenêtre
#   xiii-pret --texte    la liste, dans un terminal
# Application développée par Matthieu Lamotte.
import os, sys, json, shutil, subprocess, time, datetime
from . import config, systeme as S

OK, VOIR, KO, INFO = "ok", "voir", "ko", "info"
GO = 1024 ** 3

def moteur(cfg):
    """Le moteur de copie des rushes, sans réagir aux branchements : seulement pour lire les destinations."""
    import types
    from . import backup
    return backup.Moteur(types.SimpleNamespace(cfg=cfg), ecouter=False)

def controles(cfg, M=None):
    """[(état, titre, texte, bouton, commande)] ; le bouton est None quand il n'y a rien à faire."""
    R = []; M = M or moteur(cfg); reglage = lambda p: ["xiii-parametres", "--page", p]
    # projet et horaires
    p = cfg.get("projet_actif")
    R.append((OK, "Projet", p, None, None) if p else (VOIR, "Projet", "Aucun projet actif : les rushes ne seront pas rangés dans un projet.", "Choisir", reglage("projet")))
    try:
        from . import horaires
        t = datetime.datetime.now().astimezone(); j = t.replace(hour=0, minute=0, second=0, microsecond=0)
        E = sorted(horaires.evenements(j, j + datetime.timedelta(days=1), t.tzinfo), key=lambda e: e["debut"])
    except Exception: E = []
    h = lambda x: datetime.datetime.fromisoformat(x).strftime("%H:%M")
    R.append((INFO, "Horaires du jour", " · ".join("%s %s" % (h(e["debut"]), e["titre"].split(",")[0]) for e in E[:4]) + (" · fin %s" % h(max(e["fin"] for e in E)) if E else ""), None, None) if E else
             (INFO, "Horaires du jour", "Rien aujourd'hui dans CALL SHEETO ni CONDUCO.", None, None))
    # rushes
    c1, c2 = M.cible(1), M.cible(2); ici = not cfg.get("backup_destination")
    if not c1["present"]: R.append((KO, "Disque des rushes", "« %s » n'est pas branché." % c1["nom"], "Changer", reglage("autoplay")))
    else:
        g = c1["libre"] / GO; R.append((KO if g < 50 else VOIR if g < 200 or ici else OK, "Disque des rushes", "%s · %s libres%s" % (c1["nom"], S.humain(c1["libre"]), ". Aucun disque choisi : les rushes iront sur ce PC" if ici else ""),
                                        "Choisir un disque" if ici or g < 200 else None, reglage("autoplay")))
    if not c2: R.append((VOIR, "Deuxième copie", "Aucune : une panne du disque ferait perdre les rushes.", "En ajouter une", reglage("autoplay")))
    elif not c2["present"]: R.append((KO, "Deuxième copie", "« %s » n'est pas branché." % c2["nom"], "Changer", reglage("autoplay")))
    else: R.append((OK if c2["libre"] > 200 * GO else VOIR, "Deuxième copie", "%s · %s libres" % (c2["nom"], S.humain(c2["libre"])), None, None))
    # ce PC
    n = shutil.disk_usage(os.path.expanduser("~")).free / GO
    R.append((KO if n < 5 else VOIR if n < 20 else OK, "Place sur ce PC", "%d Go libres" % n, "Faire de la place" if n < 20 else None, reglage("stockage")))
    b = S.batterie()
    if b: x = b["pct"]; sec = b.get("charge"); R.append((OK if sec or x >= 60 else VOIR if x >= 30 else KO, "Batterie", "%d %% · %s" % (x, b["etat"]), None, None))
    prof = cfg.get("profil", "normal"); R.append((OK, "Profil Tournage", "Activé : ni veille, ni mise à jour, ni notification", None, None) if prof in ("tournage", "plateau") else (VOIR, "Profil Tournage", "Pas activé : une mise en veille ou une notification peut tomber en pleine prise.", "Activer", "profil"))
    if shutil.which("timedatectl"):
        sync = S.out(["timedatectl", "show", "-p", "NTPSynchronized", "--value"]).strip()
        if sync: R.append((OK, "Heure", "À l'heure d'Internet, %s" % time.strftime("%H:%M"), None, None) if sync == "yes" else (VOIR, "Heure", "Pas réglée par Internet : %s. Comparez avec vos caméras." % time.strftime("%H:%M:%S"), "Régler", reglage("heure")))
    # sauvegarde du PC
    from . import sauvegarde
    C = sauvegarde.conf(); T = [e.get("t") or 0 for e in (C.get("etat") or {}).values() if e.get("ok", True)]
    if not C.get("destinations"): R.append((VOIR, "Sauvegarde du PC", "Pas réglée.", "Régler", ["xiii-sauvegarde"]))
    else: d = int((time.time() - max(T)) / 86400) if T and max(T) else None; R.append((OK if d is not None and d <= 7 else VOIR, "Sauvegarde du PC", "Jamais faite" if d is None else "Aujourd'hui" if d == 0 else "Il y a %d jour%s" % (d, "s" if d > 1 else ""), None if d is not None and d <= 7 else "Sauvegarder", ["xiii-sauvegarde"]))
    # réseau et appareils
    r = S.etat_reseau(); R.append((OK, "Réseau", "%s%s" % (r["nom"] or "Connecté", " · " + r["ip"] if r["ip"] else ""), None, None) if r["type"] else (VOIR, "Réseau", "Ce PC n'est relié à aucun réseau.", "Ouvrir", reglage("reseau")))
    from . import veille_reseau as V
    L, e = V.liste(), V.etats(); perdus = [a["nom"] for a in L if (e.get(a["ip"]) or {}).get("perdu")]
    if perdus: R.append((KO, "Appareils du plateau", "Ne répond%s pas : %s" % ("ent" if len(perdus) > 1 else "", ", ".join(perdus)), "Voir", ["xiii-scanip"]))
    elif L: R.append((OK, "Appareils du plateau", "%d surveillé%s, aucun en panne" % (len(L), "s" if len(L) > 1 else ""), None, None))
    return R

def verdict(R):
    ko, voir = sum(x[0] == KO for x in R), sum(x[0] == VOIR for x in R)
    if ko: return KO, "Pas encore : %d point%s à régler" % (ko, "s" if ko > 1 else "")
    return (VOIR, "Presque : %d point%s à voir" % (voir, "s" if voir > 1 else "")) if voir else (OK, "Prêt à tourner")

ICONES = {OK: ("circle-check", "#2f9e5b"), VOIR: ("circle-alert", "#d08a1d"), KO: ("circle-x", "#d6453d"), INFO: ("info", "d")}

def main():
    if "--texte" in sys.argv:
        R = controles(config.charger()); print(verdict(R)[1])
        for e, t, x, _b, _c in R: print("%-5s %s : %s" % (e, t, x))
        return 0
    from .appli import preparer
    from .ui import Gtk, GLib, boite, bouton, label, ico, vider, defilant
    app = Gtk.Application(application_id="fr.xiii.pret")
    def activer(_a):
        if app.get_active_window(): app.get_active_window().present(); return
        preparer(); w = Gtk.ApplicationWindow(application=app, title="Prêt à tourner ?", default_width=720, default_height=820)
        v = boite(True, 14, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24); w.set_child(defilant(v))
        def refaire(): S.en_fond(lambda: controles(config.charger()), rendre)
        def agir(c):
            if c == "profil": config.modifier(profil="tournage", mode_tournage=True)
            else: S.detacher(c)
            GLib.timeout_add(700, lambda: (refaire(), False)[1])
        def rendre(R):
            vider(v); h = boite(False, 14); v.append(h)
            if not isinstance(R, list): h.append(label("Vérification impossible : %s" % R, wrap=True)); return
            e, t = verdict(R); h.append(ico(ICONES[e][0], 40, ICONES[e][1])); k = boite(True, 2, hexpand=True); k.append(label(t, "page-titre", wrap=True)); h.append(k)
            k.append(label("Vérifié à %s" % time.strftime("%H:%M"), "petit", "attenue")); h.append(bouton("Revérifier", "refresh-cw", "fantome", rappel=refaire))
            g = boite(True, 8); v.append(g)
            for e, t, x, b, c in sorted(R, key=lambda r: (KO, VOIR, OK, INFO).index(r[0])):           # à régler d'abord
                r = boite(False, 14, "carte"); i = ico(ICONES[e][0], 22, ICONES[e][1]); r.append(i); z = boite(True, 1, hexpand=True); z.append(label(t, "gras")); z.append(label(x, "petit", "attenue", wrap=True)); r.append(z)
                if b: q = bouton(b, None, "fantome", rappel=lambda c=c: agir(c)); q.set_valign(Gtk.Align.CENTER); r.append(q)
                g.append(r)
        v.append(label("Vérification…", "attenue")); refaire()
        w.connect("notify::is-active", lambda w, _p: refaire() if w.is_active() and getattr(w, "_vu", False) else setattr(w, "_vu", True)); w.present()          # on revient d'un réglage : à jour
    app.connect("activate", activer); app.run(sys.argv[:1]); return app
