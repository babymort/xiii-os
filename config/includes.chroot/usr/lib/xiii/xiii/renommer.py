# OS XIII — Renommer en lot (mode Backup, Fichiers) : réglages à gauche, aperçu ancien → nouveau à droite, annulation.
# xiii-renommer [dossier | fichiers…]   (plusieurs fichiers choisis : eux seuls sont renommés)
# Application développée par Matthieu Lamotte.
import os, sys
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Gio
from . import config, renommage as R, systeme as S
from .ui import *

CASSES = [("", "Inchangée"), ("maj", "MAJUSCULES"), ("min", "minuscules"), ("titre", "Première Lettre En Capitale")]
REGLAGES = "renommer_regles"          # dernières règles, gardées dans la config (clé ajoutée à config.DEFAUTS)


class Renommer(Gtk.Application):
    def __init__(self, dossier, choisis=()):
        super().__init__(application_id="fr.xiii.Renommer", flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.dossier = dossier; self.P = []; self._src = 0; self.choisis = set(choisis); self._tour = 0

    def do_activate(self):
        from .appli import preparer
        cfg = preparer(); self.cfg = cfg
        self.r = dict(R.DEFAUT, **(cfg.get(REGLAGES) or {}))
        if not self.dossier: self.dossier = cfg.get("backup_destination") or (GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_VIDEOS) if os.name == "nt" else "") or os.path.expanduser("~")
        w = self.w = Gtk.ApplicationWindow(application=self, title="Renommer en lot", default_width=1080, default_height=700); w.add_css_class("parametres")
        h = boite(False, 0); w.set_child(h)
        # --- réglages
        g = boite(True, 10, margin_top=22, margin_bottom=16, margin_start=22, margin_end=18); g.set_size_request(380, -1)
        sg = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER); sg.set_child(g); h.append(sg)
        g.append(label("Renommer en lot", "page-titre"))
        g.append(label("Rushes, sons, photos : un nouveau nom pour chaque fichier, vérifié avant de toucher à quoi que ce soit.", "attenue", wrap=True))
        r = boite(False, 6); self.l_dos = label("", "petit", ellipsize=True, hexpand=True); r.append(self.l_dos)
        r.append(bouton("Changer…", "folder-open", "fantome", rappel=self.choisir)); g.append(self.section("Dossier", r))
        if self.choisis:
            self.c_choix = Gtk.CheckButton(label="Seulement les %d fichiers choisis" % len(self.choisis), active=True); self.c_choix.connect("toggled", lambda *_: self.regler()); g.append(self.c_choix)
        self.e_ext = self.entree("extensions", "mov, mp4, braw, wav (vide : tous)")
        sw = self.interrupteur("sous_dossiers", "Inclure les sous-dossiers")
        tri = Gtk.DropDown.new_from_strings(["Par nom", "Par date de tournage"]); tri.set_selected(1 if self.r["tri"] == "date" else 0)
        tri.connect("notify::selected", lambda d, *_: self.regler(tri="date" if d.get_selected() else "nom")); tri.update_property([Gtk.AccessibleProperty.LABEL], ["Ordre des fichiers"])
        b = boite(True, 6); b.append(self.e_ext); b.append(sw); b.append(tri); g.append(self.section("Fichiers", b))
        self.e_mod = self.entree("modele", "{projet}_J01_CAM-A_{n}")
        chips = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=4, column_spacing=4, row_spacing=4)
        for bal, aide in R.BALISES:
            c = Gtk.Button(label=bal, tooltip_text="Insérer : " + aide); c.add_css_class("w-puce")
            c.connect("clicked", lambda _c, bal=bal: (self.e_mod.insert_text(bal, self.e_mod.get_position()), self.e_mod.set_position(self.e_mod.get_position() + len(bal)))); chips.append(c)
        cpt = boite(False, 6)
        for cle, txt, mx in (("debut", "Départ", 99999), ("pas", "Pas", 100), ("chiffres", "Chiffres", 8)):
            s_ = Gtk.SpinButton.new_with_range(0 if cle == "debut" else 1, mx, 1); s_.set_value(int(self.r[cle])); s_.update_property([Gtk.AccessibleProperty.LABEL], [txt])
            s_.connect("value-changed", lambda w_, k=cle: self.regler(**{k: int(w_.get_value())}))
            v_ = boite(True, 2); v_.append(label(txt, "w-id")); v_.append(s_); cpt.append(v_)
        b = boite(True, 6); b.append(self.e_mod); b.append(chips); b.append(cpt); g.append(self.section("Nouveau nom", b))
        self.e_ch = self.entree("chercher", "Chercher"); self.e_re = self.entree("remplacer", "Remplacer par")
        b = boite(True, 6); b.append(self.e_ch); b.append(self.e_re); b.append(self.interrupteur("regex", "Expression régulière")); g.append(self.section("Chercher et remplacer", b))
        cs = Gtk.DropDown.new_from_strings([n for _k, n in CASSES]); cs.set_selected([k for k, _n in CASSES].index(self.r["casse"]) if self.r["casse"] in dict(CASSES) else 0)
        cs.connect("notify::selected", lambda d, *_: self.regler(casse=CASSES[d.get_selected()][0])); cs.update_property([Gtk.AccessibleProperty.LABEL], ["Casse"])
        b = boite(True, 6); b.append(cs); b.append(self.interrupteur("espaces", "Remplacer les espaces par _"))
        b.append(self.interrupteur("lies", "Garder les fichiers liés ensemble (même nom, autre extension)")); g.append(self.section("Mise en forme", b))
        # --- aperçu
        d = boite(True, 10, margin_top=22, margin_bottom=16, margin_start=18, margin_end=22, hexpand=True); h.append(d)
        self.l_res = label("", "w-titre"); d.append(self.l_res)
        self.liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE); self.liste.add_css_class("w-carte")
        sc = Gtk.ScrolledWindow(vexpand=True); sc.set_child(self.liste); d.append(sc)
        self.l_note = label("", "petit", "attenue", wrap=True); d.append(self.l_note)
        bas = boite(False, 8); self.b_annuler = bouton("Annuler le dernier renommage", "undo-2", "fantome", rappel=self.annuler); bas.append(self.b_annuler)
        bas.append(Gtk.Box(hexpand=True)); self.b_go = bouton("Renommer", "check", "pilule", rappel=self.appliquer); bas.append(self.b_go); d.append(bas)
        self.calculer(); w.present()

    # --- petits constructeurs
    def section(self, titre, w):
        b = boite(True, 6, margin_top=8); b.append(label(titre.upper(), "fil")); b.append(w); return b

    def entree(self, cle, ph):
        e = Gtk.Entry(text=self.r.get(cle) or "", placeholder_text=ph); e.update_property([Gtk.AccessibleProperty.LABEL], [ph])
        e.connect("changed", lambda w_: self.regler(**{cle: w_.get_text()})); return e

    def interrupteur(self, cle, txt):
        cb = Gtk.CheckButton(label=txt, active=bool(self.r.get(cle))); cb.connect("toggled", lambda w_: self.regler(**{cle: w_.get_active()})); return cb

    def regler(self, **kw):
        self.r.update(kw)
        if self._src: GLib.source_remove(self._src)
        self._src = GLib.timeout_add(180, self.calculer)        # on attend la fin de la frappe

    # --- calcul et affichage de l'aperçu
    def calculer(self):
        """Le plan se calcule à côté quand il faut ouvrir les fichiers (timecode, bobine) : la fenêtre reste vive."""
        self._src = 0; self._tour += 1; tour = self._tour
        m = os.path.expanduser("~"); self.l_dos.set_text(self.dossier.replace(m, "~")); r = dict(self.r); d = self.dossier; projet = self.cfg.get("projet_actif") or ""
        seuls = self.choisis if self.choisis and self.c_choix.get_active() else None
        def plan():
            try: F = R.lister(d, dict(r, extensions="") if seuls else r)
            except OSError: F = []
            return R.plan([f for f in F if not seuls or f in seuls], r, projet)
        if not R.besoin_meta(r): self.afficher(plan()); return False
        self.l_res.set_text("Lecture des fichiers…"); self.b_go.set_sensitive(False)
        S.en_fond(plan, lambda P: self.afficher(P) if tour == self._tour and isinstance(P, list) else None)
        return False

    def afficher(self, P):
        self.P = P
        vider(self.liste)
        ch = [x for x in self.P if x[0] != x[1] and not x[2]]; pb = [x for x in self.P if x[2]]
        for a, n, p in self.P[:800]:
            row = boite(False, 10, margin_top=6, margin_bottom=6, margin_start=12, margin_end=12)
            row.append(label(os.path.relpath(a, self.dossier), "petit", "attenue", ellipsize=True, hexpand=True, xalign=0))
            row.append(ico("arrow-right", 14, "d"))
            row.append(label(os.path.basename(n), "petit", "gras" if a != n else "attenue", ellipsize=True, hexpand=True, xalign=0))
            if p: ic = ico("triangle-alert", 14, "d"); ic.set_tooltip_text(p); row.append(ic); row.append(label(p, "petit", "w-alerte"))
            self.liste.append(row)
        if len(self.P) > 800: self.liste.append(label("… et %d autres fichiers" % (len(self.P) - 800), "petit", "attenue", margin_top=8, margin_bottom=8))
        if not self.P: self.liste.append(etat_vide("file-search", "Aucun fichier ne correspond", "Élargissez le filtre ou choisissez un autre dossier."))
        self.l_res.set_text("%d fichier%s, %d à renommer" % (len(self.P), "s" if len(self.P) > 1 else "", len(ch)) + (" · %d conflit%s" % (len(pb), "s" if len(pb) > 1 else "") if pb else ""))
        self.b_go.set_sensitive(bool(ch) and not pb)
        self.b_go.get_child().get_last_child().set_text("Renommer %d fichier%s" % (len(ch), "s" if len(ch) > 1 else "") if ch else "Renommer")
        n_ = len(R.rapports(self.dossier))
        self.l_note.set_text(("%s de copie (MHL) : les nouveaux noms y seront reportés. " % ("1 rapport" if n_ == 1 else "%d rapports" % n_) if n_ else "") +
                             "Un tableau ancien → nouveau (renommage-….csv) est ajouté au dossier, et le renommage peut être annulé.")
        self.b_annuler.set_sensitive(R.peut_annuler(self.dossier))

    def appliquer(self):
        config.modifier(_histo=False, **{REGLAGES: self.r})
        try: n, csv = R.appliquer(self.dossier, self.P)
        except OSError as e:
            S.detacher(["notify-send", "-a", "Renommer en lot", "Renommage interrompu", str(e)]); self.calculer(); return
        self.choisis = {dict((a, b) for a, b, _p in self.P).get(x, x) for x in self.choisis}
        S.detacher(["notify-send", "-a", "Renommer en lot", "-i", "edit-rename", "%d fichiers renommés" % n, "Correspondance : " + os.path.basename(csv or "")])
        self.calculer()

    def annuler(self):
        n = R.annuler(self.dossier)
        S.detacher(["notify-send", "-a", "Renommer en lot", "-i", "edit-undo", "Renommage annulé", "%d fichiers ont repris leur nom." % n]); self.calculer()

    def choisir(self):
        d = Gtk.FileDialog(title="Dossier à renommer")
        def fini(dlg, res):
            try: self.dossier = dlg.select_folder_finish(res).get_path(); self.calculer()
            except Exception: pass
        d.select_folder(self.w, None, fini)


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("-")]
    a = [Gio.File.new_for_uri(x).get_path() if x.startswith("file://") else x for x in a]
    a = [os.path.abspath(x) for x in a]; F = [x for x in a if os.path.isfile(x)]
    d = os.path.dirname(F[0]) if F else a[0] if a else ""
    Renommer(d, [f for f in F if os.path.dirname(f) == d] if len(F) > 1 else ()).run(sys.argv[:1])
