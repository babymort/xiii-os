# OS XIII — Journal de tournage : notes horodatées au timecode du plateau, marqueurs posés d'une touche, une page par jour et par projet.
# Le timecode retenu est celui du moment où l'on commence à taper, pas celui où l'on valide.
# Export : PDF pour la production, CSV pour un tableur, EDL de marqueurs pour DaVinci Resolve.
#   xiii-journal                                    la fenêtre
#   xiii-journal --note TEXTE [--tc 01:02:03:04] [--fichier RUSH] [--type bon]     ajoute sans ouvrir (Lecteur XIII, touche n)
# Données : ~/XIII/<projet>/03_Documents/Journal/AAAA-MM-JJ.json
# Application développée par Matthieu Lamotte.
import os, sys, csv, json, time, datetime
from . import config, projets

TYPES = [("note", "Note", "message-square", "#8a8a92", "Blue"), ("bon", "Bonne prise", "check", "#2f9e5b", "Green"), ("revoir", "À revoir", "eye", "#e08a2e", "Yellow"),
         ("son", "Son", "mic", "#4c7ef3", "Cyan"), ("raccord", "Raccord", "link", "#8b5cf6", "Purple"), ("incident", "Incident", "triangle-alert", "#d9534f", "Red")]
PAR_TYPE = {t[0]: t for t in TYPES}


def dossier(projet=None):
    p = projet if projet is not None else config.charger().get("projet_actif") or ""
    return os.path.join(projets.BASE, p, "03_Documents", "Journal") if p else os.path.join(projets.BASE, "Journal")


def timecode():
    """(timecode, images par seconde) : le LTC reçu s'il y en a un, sinon l'heure de l'ordinateur."""
    c = config.charger(); fps = int(c.get("timecode_fps", 25) or 25); t = time.time()
    if c.get("timecode_source") == "ltc":
        from . import ltc
        l = ltc.lire_partage(1.5)
        if l: return l, fps
    return time.strftime("%H:%M:%S", time.localtime(t)) + ":%02d" % int(t % 1 * fps), fps


def lire(jour=None, projet=None):
    try: L = json.load(open(os.path.join(dossier(projet), "%s.json" % (jour or datetime.date.today().isoformat())))); return L if isinstance(L, list) else []
    except (OSError, ValueError): return []


def ecrire(L, jour=None, projet=None):
    d = dossier(projet); os.makedirs(d, exist_ok=True); config.ecrire_json(os.path.join(d, "%s.json" % (jour or datetime.date.today().isoformat())), L, ensure_ascii=False, indent=1)


def ajouter(texte, type_="note", tc=None, fichier="", projet=None):
    t, fps = timecode(); n = {"t": time.time(), "tc": tc or t, "ips": fps, "type": type_ if type_ in PAR_TYPE else "note", "texte": texte.strip(), "fichier": fichier}
    L = lire(projet=projet); L.append(n); ecrire(L, projet=projet); return n


def jours(projet=None):
    try: return sorted((f[:-5] for f in os.listdir(dossier(projet)) if len(f) == 15 and f.endswith(".json")), reverse=True)
    except OSError: return []


# ---------------------------------------------------------------- exports
def en_csv(L, f):
    with open(f, "w", newline="", encoding="utf-8-sig") as o:
        w = csv.writer(o, delimiter=";"); w.writerow(["Heure", "Timecode", "Type", "Note", "Fichier"])
        # une cellule qui commence par = + - @ serait lue comme une formule par le tableur
        s = lambda x: "'" + x if x[:1] in ("=", "+", "-", "@") else x
        for n in L: w.writerow([time.strftime("%H:%M:%S", time.localtime(n["t"])), n["tc"], PAR_TYPE[n["type"]][1], s(n["texte"]), s(os.path.basename(n.get("fichier") or ""))])
    return f


def en_edl(L, f, titre="Journal"):
    """Marqueurs pour Resolve : Timelines › Import › Timeline Markers from EDL."""
    from . import calculs_prod as P
    R = ["TITLE: %s" % titre, "FCM: NON-DROP FRAME", ""]
    for i, n in enumerate(sorted(L, key=lambda n: n["tc"]), 1):
        b = str(n.get("ips", 25)); b = b if b in P.BASES else "25"
        try: d = P.tc_images(n["tc"], b)
        except ValueError: continue
        a, z = P.tc_texte(d, b), P.tc_texte(d + 1, b); t = " ".join((n["texte"] or PAR_TYPE[n["type"]][1]).split()).replace("|", "/")
        R += ["%03d  001      V     C        %s %s %s %s  " % (i, a, z, a, z), " |C:ResolveColor%s |M:%s |D:1" % (PAR_TYPE[n["type"]][4], t), ""]
    open(f, "w", encoding="utf-8", newline="").write("\r\n".join(R)); return f


def en_pdf(L, f, jour, projet=""):
    from . import rapport_pdf as R
    P = R.Page(f); D = R.A4[0] - R.M; d = datetime.date.fromisoformat(jour)
    P.texte(R.M, P.y + 14, "Journal de tournage", 20, True); P.texte(0, P.y + 14, d.strftime("%d/%m/%Y"), 11, droite=D); P.y += 34
    P.texte(R.M, P.y, "%s%d entrée(s)" % ((projet + " · ") if projet else "", len(L)), 10, coul=R.ATT); P.y += 24
    for n in L:
        mots = (n["texte"] or PAR_TYPE[n["type"]][1]).split(); lignes = [""]; P.police(10)
        for m in mots:
            if P.c.text_extents(lignes[-1] + " " + m).x_advance > D - R.M - 175 and lignes[-1]: lignes.append(m)
            else: lignes[-1] = (lignes[-1] + " " + m).strip()
        h = 14 * len(lignes) + (12 if n.get("fichier") else 0) + 8; P.place(h)
        P.texte(R.M, P.y + 10, n["tc"], 10, mono=True); P.texte(R.M + 88, P.y + 10, PAR_TYPE[n["type"]][1], 9, True, coul=tuple(int(PAR_TYPE[n["type"]][3][i:i + 2], 16) / 255 for i in (1, 3, 5)))
        for i, l in enumerate(lignes): P.texte(R.M + 170, P.y + 10 + 14 * i, l, 10)
        if n.get("fichier"): P.texte(R.M + 170, P.y + 10 + 14 * len(lignes) - 1, os.path.basename(n["fichier"]), 8, coul=R.ATT, maxl=D - R.M - 175)
        P.y += h
    P.fin(); return f


def exporter(L, jour, projet=None):
    """Les trois fichiers à côté du journal ; renvoie leur dossier."""
    d = dossier(projet); os.makedirs(d, exist_ok=True); b = os.path.join(d, "Journal %s" % jour); nom = projet if projet is not None else config.charger().get("projet_actif") or ""
    en_pdf(L, b + ".pdf", jour, nom); en_csv(L, b + ".csv"); en_edl(L, b + " marqueurs.edl", "Journal %s" % jour); return d


# ---------------------------------------------------------------- fenêtre
def fenetre():
    import gi; gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, Gdk, Gio, GLib
    from .appli import preparer
    from .ui import boite, label, bouton, ico, vider, etat_vide, defilant
    from . import systeme as S
    app = Gtk.Application(application_id="fr.xiii.journal")
    def activer(app):
        if app.get_active_window(): app.get_active_window().present(); return
        preparer(".j-tc { font-family: 'IBM Plex Mono'; font-size: 34px; font-weight: 600; } .j-ligne { padding: 8px 10px; border-radius: 12px; } .j-ligne:hover { background: alpha(currentColor, .04); } .j-champ { font-size: 16px; min-height: 42px; }")
        w = Gtk.ApplicationWindow(application=app, title="Journal de tournage", default_width=860, default_height=680); w.add_css_class("parametres")
        E = {"type": "note", "tc": None, "jour": datetime.date.today().isoformat()}; v = boite(True, 12, margin_start=24, margin_end=24, margin_top=18, margin_bottom=18); w.set_child(v)
        h = boite(False, 12); g = boite(True, 0, hexpand=True); g.append(label("Journal de tournage", "page-titre")); pj = config.charger().get("projet_actif"); g.append(label(pj or "Aucun projet : le journal est rangé dans XIII", "attenue")); h.append(g)
        l_tc = label("", "j-tc"); h.append(l_tc); v.append(h)
        e = Gtk.Entry(placeholder_text="Écrivez une note, puis Entrée"); e.add_css_class("j-champ"); v.append(e)
        puces = boite(False, 6); premier = None; B = {}
        for i, (k, n, ic, coul, _r) in enumerate(TYPES):
            b = Gtk.ToggleButton(active=k == "note", tooltip_text="%s (F%d : marqueur immédiat)" % (n, i + 1)); bx = boite(False, 6); bx.append(ico(ic, 15, coul)); bx.append(label(n)); b.set_child(bx)
            if premier: b.set_group(premier)
            premier = premier or b; b.connect("toggled", lambda b, k=k: b.get_active() and (E.update(type=k), e.grab_focus())); puces.append(b); B[k] = b
        v.append(puces); liste = boite(True, 2); v.append(defilant(liste)); v.get_last_child().set_vexpand(True)
        bas = boite(False, 8); etat = label("", "petit", "attenue", hexpand=True, ellipsize=True); J = Gtk.DropDown(); bas.append(J); bas.append(etat); v.append(bas)
        fr = lambda j: datetime.date.fromisoformat(j).strftime("%d/%m/%Y")
        def remplir():
            vider(liste); L = lire(E["jour"])
            for n in reversed(L):
                r = boite(False, 12, "j-ligne"); r.append(label(n["tc"], "chiffre")); r.append(ico(PAR_TYPE[n["type"]][2], 16, PAR_TYPE[n["type"]][3]))
                c = boite(True, 0, hexpand=True, valign=Gtk.Align.CENTER); c.append(label(n["texte"] or PAR_TYPE[n["type"]][1], wrap=True, xalign=0))
                if n.get("fichier"): c.append(label(os.path.basename(n["fichier"]), "petit", "attenue", ellipsize=True))
                r.append(c)
                if n.get("fichier") and os.path.exists(n["fichier"]): r.append(bouton(None, "play", "plat", tip="Ouvrir le rush", rappel=lambda n=n: S.detacher(["xiii-lecteur", n["fichier"]])))
                r.append(bouton(None, "trash-2", "plat", role="d", tip="Supprimer", rappel=lambda n=n: (ecrire([x for x in lire(E["jour"]) if x["t"] != n["t"]], E["jour"]), remplir()))); liste.append(r)
            if not L: liste.append(etat_vide("notebook-pen", "Rien de noté", "Écrivez, ou posez un marqueur avec F1 à F6. Dans le Lecteur vidéo, la touche n note au timecode du rush."))
        def jours_maj():
            auj = datetime.date.today().isoformat(); E["jours"] = sorted(set(jours()) | {auj}, reverse=True); J.set_model(Gtk.StringList.new(["Aujourd'hui" if j == auj else fr(j) for j in E["jours"]])); J.set_selected(E["jours"].index(E["jour"]))
        def valider(k=None):
            t = e.get_text().strip()
            if not t and not k: return
            ajouter(t, k or E["type"], E["tc"]); E.update(tc=None, jour=datetime.date.today().isoformat()); e.set_text(""); B["note"].set_active(True); jours_maj(); remplir()
        e.connect("changed", lambda *_: E.update(tc=(E["tc"] or timecode()[0]) if e.get_text() else None)); e.connect("activate", lambda *_: valider())
        J.connect("notify::selected", lambda d, _p: E["jours"][d.get_selected()] != E["jour"] and (E.update(jour=E["jours"][d.get_selected()]), remplir()) if d.get_selected() < len(E.get("jours", [])) else None)
        def export():
            L = lire(E["jour"])
            if not L: etat.set_text("Rien à exporter ce jour-là."); return
            d = exporter(L, E["jour"]); etat.set_text("PDF, tableau et marqueurs Resolve rangés dans " + d.replace(os.path.expanduser("~"), "~")); S.detacher(["xiii-fichiers", d])
        bas.append(bouton("Exporter la journée", "file-down", "fantome", tip="PDF, CSV et marqueurs pour DaVinci Resolve", rappel=export))
        k = Gtk.EventControllerKey(); k.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        k.connect("key-pressed", lambda _c, kv, _k, _s: (valider(TYPES[kv - Gdk.KEY_F1][0]), True)[1] if Gdk.KEY_F1 <= kv <= Gdk.KEY_F6 else False); w.add_controller(k)
        def tic(): l_tc.set_text(E["tc"] or timecode()[0]); return True
        GLib.timeout_add(80, tic); tic(); jours_maj(); remplir(); w.present(); e.grab_focus()
        try:      # une note posée depuis le Lecteur arrive tout de suite dans la liste
            os.makedirs(dossier(), exist_ok=True); w._mon = Gio.File.new_for_path(dossier()).monitor_directory(Gio.FileMonitorFlags.NONE, None); w._mon.connect("changed", lambda *_: GLib.idle_add(lambda: (remplir(), False)[1]))
        except (OSError, GLib.Error): pass
    app.connect("activate", activer); return app


def main():
    a = sys.argv[1:]
    if "--note" in a:
        o = {k: a[a.index(k) + 1] for k in ("--note", "--tc", "--fichier", "--type") if k in a[:-1]}
        n = ajouter(o.get("--note", ""), o.get("--type", "note"), o.get("--tc"), o.get("--fichier", "")); print(n["tc"]); return
    sys.exit(fenetre().run([]))
