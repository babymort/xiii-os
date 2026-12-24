# OS XIII — archiver un projet terminé : copie complète vers un disque ou un NAS, chaque fichier relu et comparé, liste des sommes
# jointe (vérifiable plus tard avec « xxhsum -c »). L'original n'est proposé à la corbeille que si tout est identique.
#   xiii-archivage [PROJET]
# Application développée par Matthieu Lamotte.
import os, sys, json, time, shutil
from . import projets, copie
REFAISABLE = ("proxies", "proxy", "cacheclip", ".cache", "render files", "optimized media", "media cache", "peak files", "adobe premiere pro audio previews", "adobe premiere pro video previews")


def plan(projet, sans_refaisable=True):
    """([(relatif, taille)], octets laissés de côté)"""
    d = os.path.join(projets.BASE, projet); L = []; cote = 0
    for r, ds, fs in os.walk(d):
        ds.sort()
        for f in sorted(fs):
            p = os.path.join(r, f); rel = os.path.relpath(p, d)
            if os.path.islink(p) and not os.path.exists(p): continue
            t = os.path.getsize(p)
            if sans_refaisable and any(x.lower() in REFAISABLE for x in rel.split("/")[:-1]): cote += t
            else: L.append((rel, t))
    return L, cote


def archiver(projet, dest, sans_refaisable=True, progres=lambda fait, total, nom: None, arret=lambda: False):
    L, cote = plan(projet, sans_refaisable); total = sum(t for _r, t in L); src = os.path.join(projets.BASE, projet)
    if not L: raise RuntimeError("ce projet ne contient aucun fichier")
    if os.path.realpath(dest).startswith(os.path.realpath(src) + "/") or os.path.realpath(dest) == os.path.realpath(src): raise RuntimeError("choisissez un dossier en dehors du projet")
    libre = shutil.disk_usage(dest).free
    if libre < total * 1.01: raise RuntimeError("il faut %.1f Go, il reste %.1f Go" % (total / 1e9, libre / 1e9))
    cible = os.path.join(dest, "%s (archive %s)" % (projet, time.strftime("%Y-%m-%d"))); k = 2
    while os.path.exists(cible): cible = os.path.join(dest, "%s (archive %s, %d)" % (projet, time.strftime("%Y-%m-%d"), k)); k += 1
    sommes = []; erreurs = []; fait = 0
    for rel, t in L:
        s, d = os.path.join(src, rel), os.path.join(cible, rel); os.makedirs(os.path.dirname(d), exist_ok=True)
        try:
            h = copie._h()
            with open(s, "rb") as a, open(d, "wb") as b:
                while True:
                    if arret(): raise InterruptedError
                    x = a.read(copie.BLOC)
                    if not x: break
                    h.update(x); b.write(x); fait += len(x); progres(fait, total, rel)
                b.flush(); os.fsync(b.fileno())
            shutil.copystat(s, d); h2 = copie._h()
            with open(d, "rb") as b:
                os.posix_fadvise(b.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
                while True:
                    if arret(): raise InterruptedError
                    x = b.read(copie.BLOC)
                    if not x: break
                    h2.update(x)
            if h.digest() != h2.digest(): erreurs.append("%s : la copie diffère" % rel)
            sommes.append("%s  %s" % (h.hexdigest(), rel))
        except InterruptedError: shutil.rmtree(cible, ignore_errors=True); raise RuntimeError("archivage arrêté, rien n'a été gardé")
        except OSError as e: erreurs.append("%s : %s" % (rel, e.strerror))
    open(os.path.join(cible, "SOMMES.%s" % ("xxh64" if copie.ALGO == "xxHash64" else "md5")), "w", encoding="utf-8").write("\n".join(sommes) + "\n")
    R = {"projet": projet, "date": time.strftime("%Y-%m-%d %H:%M"), "fichiers": len(sommes), "octets": total, "laisses_de_cote": cote, "erreurs": erreurs, "dossier": cible}
    json.dump(R, open(os.path.join(cible, "ARCHIVE.json"), "w"), ensure_ascii=False, indent=1); return R


def main():
    import gi; gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, Gio, GLib
    from . import config, systeme as S
    from .appli import preparer
    from .ui import boite, label, bouton, interrupteur, etat_vide
    app = Gtk.Application(application_id="fr.xiii.archivage"); go = lambda o: ("%.1f Go" % (o / 1e9) if o >= 1e9 else "%.0f Mo" % (o / 1e6)).replace(".", ",")
    def activer(app):
        if app.get_active_window(): app.get_active_window().present(); return
        preparer(); w = Gtk.ApplicationWindow(application=app, title="Archiver un projet", default_width=600, default_height=460); w.add_css_class("parametres"); P = projets.liste(); E = {"dest": None, "arret": False, "vieux": 0}
        v = boite(True, 14, margin_start=24, margin_end=24, margin_top=20, margin_bottom=20); w.set_child(v); v.append(label("Archiver un projet terminé", "page-titre"))
        if not P: v.append(etat_vide("archive", "Aucun projet", "Les projets créés dans la barre du haut apparaîtront ici.")); w.present(); return
        v.append(label("Tout est copié, relu et comparé. L'original reste en place tant que vous ne décidez pas du contraire.", "attenue", wrap=True, xalign=0))
        def ligne(t, x): r = boite(False, 12, "carte"); r.append(label(t, hexpand=True)); r.append(x); v.append(r)
        d = Gtk.DropDown.new_from_strings(P); cur = sys.argv[1] if len(sys.argv) > 1 else config.charger().get("projet_actif"); d.set_selected(P.index(cur) if cur in P else 0); ligne("Projet", d)
        sw = interrupteur(True, lambda _on: maj()); ligne("Laisser les proxies et caches, qui se refont", sw)
        b_dest = bouton("Choisir…", "folder", "fantome"); ligne("Vers", b_dest); etat = label("", "attenue", wrap=True, xalign=0); v.append(etat); pb = Gtk.ProgressBar(visible=False); v.append(pb)
        bas = boite(False, 8, halign=Gtk.Align.END, margin_top=6); v.append(bas); b_stop = bouton("Arrêter", "x", "fantome", rappel=lambda: E.update(arret=True)); b_stop.set_visible(False); bas.append(b_stop); b_go = bouton("Archiver", "archive", "pilule"); bas.append(b_go); b_go.set_sensitive(False)
        def maj(*_):
            p = P[d.get_selected()]; g = sw.get_active(); etat.set_text("Calcul de la taille…")
            S.en_fond(lambda: plan(p, g), lambda r: etat.set_text("Lecture impossible : %s" % r if isinstance(r, Exception) else "%d fichier(s), %s%s" % (len(r[0]), go(sum(t for _x, t in r[0])), ", %s laissés de côté" % go(r[1]) if r[1] else "")))
        d.connect("notify::selected", maj); maj()
        def choisir(*_):
            def fini(x, r):
                try: E["dest"] = x.select_folder_finish(r).get_path()
                except GLib.Error: return
                b_dest.get_child().get_last_child().set_text(os.path.basename(E["dest"]) or E["dest"]); b_go.set_sensitive(True)
            Gtk.FileDialog(title="Où ranger l'archive ?").select_folder(w, None, fini)
        b_dest.connect("clicked", choisir)
        def corbeille(p):
            a = Gtk.AlertDialog(message="Mettre « %s » à la corbeille ?" % p, detail="L'archive est complète et vérifiée. Ce qui a été laissé de côté partira aussi. Vous pourrez encore restaurer depuis la corbeille.", buttons=["Garder l'original", "Mettre à la corbeille"], cancel_button=0, default_button=0)
            def rep(a, r):
                try: n = a.choose_finish(r)
                except GLib.Error: return
                if n == 1:
                    try: Gio.File.new_for_path(os.path.join(projets.BASE, p)).trash(None); config.charger().get("projet_actif") == p and config.modifier(projet_actif=""); etat.set_text("Original mis à la corbeille.")
                    except GLib.Error as e: etat.set_text("Corbeille impossible : %s" % e.message)
            a.choose(w, None, rep)
        def lancer(*_):
            p = P[d.get_selected()]; g = sw.get_active(); E["arret"] = False; [x.set_sensitive(False) for x in (b_go, d, sw, b_dest)]; b_stop.set_visible(True); pb.set_visible(True)
            def pr(f, t, n):
                if time.time() - E["vieux"] > .2: E["vieux"] = time.time(); GLib.idle_add(lambda: (pb.set_fraction(f / t if t else 0), etat.set_text("%s sur %s · %s" % (go(f), go(t), n)), False)[2])
            def fini(r):
                [x.set_sensitive(True) for x in (b_go, d, sw, b_dest)]; b_stop.set_visible(False); pb.set_visible(False)
                if isinstance(r, Exception): etat.set_text("Archivage impossible : %s" % r); return
                if r["erreurs"]: etat.set_text("%d erreur(s), gardez l'original. %s" % (len(r["erreurs"]), " ; ".join(r["erreurs"][:3]))); return
                etat.set_text("%d fichier(s) copiés et vérifiés dans %s" % (r["fichiers"], r["dossier"])); corbeille(p)
            S.en_fond(lambda: archiver(p, E["dest"], g, pr, lambda: E["arret"]), fini)
        b_go.connect("clicked", lancer); w.connect("close-request", lambda *_: E.update(arret=True) or False); w.present()
    app.connect("activate", activer); sys.exit(app.run([]))
