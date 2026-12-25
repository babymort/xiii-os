# OS XIII — copie des rushes : fenêtre qui s'ouvre quand une carte ou un disque est branché, et choix du disque de destination
# (le même partout : cette fenêtre, le mode Backup, Paramètres). Le moteur est dans backup.py.
# Application développée par Matthieu Lamotte.
from gi.repository import Gtk, GLib
from . import systeme as S
from .ui import *
from .backup import EN_COURS

QUAND = [("demander", "Me demander"), ("auto", "Copier tout de suite"), ("rien", "Ne rien faire")]

def choix_quand(M, apres=None):
    """« Quand une carte est branchée » : demander, copier tout de suite, ou rien."""
    dd = Gtk.DropDown.new_from_strings([t for _k, t in QUAND]); dd.set_valign(Gtk.Align.CENTER)
    dd.update_property([Gtk.AccessibleProperty.LABEL], ["Quand une carte est branchée"])
    dd.set_selected([k for k, _t in QUAND].index(M.branchement()))
    dd.connect("notify::selected", lambda d, *_: (M.set_branchement(QUAND[d.get_selected()][0]), apres and apres()))
    return dd

def libres(n): return "%s libres" % S.humain(n)

def choix_disque(M, n=1, apres=None, sauf=(), avant=None):
    """Disque de destination : disques branchés, disque retenu même débranché, ce PC (ou aucune 2e copie), autre dossier."""
    c = M.cible(n); choix = []
    actuel = c["chemin"] if c else ""
    if n == 2: choix.append(("Aucune", None))
    if c and M.shell.cfg.get("backup_destination" + ("2" if n == 2 else "")): choix.append(("%s · %s" % (c["nom"], libres(c["libre"]) if c["present"] else "débranché"), "="))
    if n == 1: choix.append(("Ce PC" + ("" if choix else " · " + libres(c["libre"])), None))
    for s in M.supports():
        if s["chemin"] in sauf or (actuel + "/").startswith(s["chemin"].rstrip("/") + "/"): continue
        choix.append(("%s · %s" % (s["nom"], libres(s["libre"])), s))
    choix.append(("Autre dossier…", "?"))
    dd = Gtk.DropDown.new_from_strings([t for t, _v in choix]); dd.set_valign(Gtk.Align.CENTER)
    dd.update_property([Gtk.AccessibleProperty.LABEL], ["Disque de destination" if n == 1 else "Deuxième copie"])
    dd.set_selected(next((i for i, (_t, v) in enumerate(choix) if v == "="), 0))
    def change(d, *_):
        v = choix[d.get_selected()][1]
        if v == "=": return
        if v == "?":
            if avant: avant()                               # la fenêtre de choix de dossier passe devant
            return (M.choisir_destination if n == 1 else M.choisir_destination2)(apres)
        M.poser_destination(M.dossier_sur(v["chemin"]) if v else "", n, v["nom"] if v else None)
        if apres: GLib.idle_add(lambda: (apres(), False)[1])
    dd.connect("notify::selected", change)
    return dd

def pluriel(n, mot): return "%d %s%s" % (n, mot, "s" if n > 1 else "")

def resume(a):
    """Ce que contient le support, en une phrase."""
    if a["fichiers"] == 0: return "Vide" + (" · %s" % pluriel(a["illisibles"], "fichier illisible") if a["illisibles"] else "")
    if a["nouveaux"] == 0: return "%s, déjà copiés et vérifiés" % pluriel(a["fichiers"], "fichier")
    if a["nouveaux"] < a["fichiers"]: return "%s à copier (%s), %d déjà faits" % (pluriel(a["nouveaux"], "nouveau fichier").replace("nouveau fichiers", "nouveaux fichiers"), S.humain(a["a_copier"]), a["fichiers"] - a["nouveaux"])
    return "%s · %s" % (pluriel(a["fichiers"], "fichier"), S.humain(a["octets"]))


class Fenetre:
    """Une seule fenêtre, même si plusieurs cartes arrivent ensemble : une ligne par carte."""
    def __init__(self, M):
        self.M = M; self.lignes = {}; self.w = None; self.src = 0

    def ajouter(self, s):
        if s["chemin"] in self.lignes and self.lignes[s["chemin"]]["t"] is None: return
        self.lignes[s["chemin"]] = {"s": s, "a": None, "t": None}
        self.ouvrir(); self.compter(s)

    def compter(self, s):
        def fini(a):
            l = self.lignes.get(s["chemin"])
            if l: l["a"] = a if isinstance(a, dict) else {"fichiers": 0, "octets": 0, "nouveaux": 0, "a_copier": 0, "illisibles": 1}; self.rendu()
        S.en_fond(self.M.analyser, fini, s)

    def ouvrir(self):
        if self.w is None:
            from .vues import surface, touches, LS
            self.w = surface(self.M.shell, "xiii-dechargement", ancres="", clavier=LS.KeyboardMode.ON_DEMAND, exclusif=0); touches(self.w, self.fermer)
            self.w.connect("close-request", lambda *_: (self.fermer(), True)[1])
        self.rendu(); self.w.present()
        if not self.src: self.src = GLib.timeout_add(500, self.tic)

    def fermer(self):
        """La copie continue si elle est lancée : on la suit dans la barre des tâches et dans le mode Backup."""
        if self.src: GLib.source_remove(self.src); self.src = 0
        self.lignes = {}
        if self.w: w, self.w = self.w, None; w.destroy()

    def tic(self):
        ici = {x["chemin"] for x in self.M.supports()}
        partis = [k for k, l in self.lignes.items() if k not in ici and l["t"] is None]
        for k in partis: self.lignes.pop(k)
        if not self.lignes: self.src = 0; self.fermer(); return False
        if partis: self.rendu()
        for l in self.lignes.values():
            if l["t"] and l.get("barre"):
                l["barre"].set_fraction(l["t"]["fraction"]); l["texte"].set_label(l["t"]["texte"])
                if l["t"]["etat"] != l.get("vu"): self.rendu(); break
        return True

    # ------------------------------------------------------------------ dessin
    def rendu(self):
        if not self.w: return
        M = self.M; a_lancer = [l for l in self.lignes.values() if l["t"] is None]
        v = boite(True, 14, "carte", margin_top=16, margin_bottom=16, margin_start=16, margin_end=16, valign=Gtk.Align.START); v.set_size_request(500, -1)
        n = len(self.lignes); fini = not a_lancer and all(l["t"]["etat"] not in EN_COURS for l in self.lignes.values())
        h = boite(False, 10); h.append(label("Copie terminée" if fini and all(l["t"]["etat"] == "fini" for l in self.lignes.values()) else "Copie arrêtée" if fini else "Copie en cours" if not a_lancer else
                                             "Copier ce support ?" if n == 1 else "Copier ces %d supports ?" % n, "w-grand", hexpand=True))
        h.append(bouton(None, "x", "plat", tip="Fermer", rappel=self.fermer)); v.append(h)
        for l in self.lignes.values(): v.append(self.ligne(l))
        if a_lancer:
            rien = all(l["a"] and not l["a"]["nouveaux"] for l in a_lancer); sauf = tuple(self.lignes)
            g = boite(True, 8); v.append(g)
            for t, w in (("Copier vers", choix_disque(M, 1, self.recompter, sauf, self.cacher)), ("Deuxième copie", choix_disque(M, 2, self.recompter, sauf, self.cacher))):
                r = boite(False, 10); r.append(label(t, hexpand=True)); r.append(w); g.append(r)
            r = boite(False, 10); r.append(label("Nom du transfert", hexpand=True)); en = Gtk.Entry(text=M.nom, placeholder_text="ex. J03_CAM-A (sinon la date)", width_chars=26)
            en.update_property([Gtk.AccessibleProperty.LABEL], ["Nom du transfert"]); en.connect("changed", lambda w: M.set_nom(w.get_text())); r.append(en); g.append(r)
            self.toujours = Gtk.CheckButton(label="Ne plus demander pour ce disque" if n == 1 else "Ne plus demander pour ces disques"); v.append(self.toujours)
            manque = [r for r in (M.cible(1), M.cible(2)) if r and not r["present"]]
            if manque: v.append(label("« %s » n'est pas branché. Branchez-le ou choisissez un autre disque." % manque[0]["nom"], "petit", wrap=True))
            self.erreur = label("", "petit", wrap=True); self.erreur.set_visible(False); v.append(self.erreur)
            b = boite(False, 8, halign=Gtk.Align.END); b.append(bouton("Ne pas copier", None, "fantome", rappel=self.refuser))
            ok = bouton("Copier" if len(a_lancer) == 1 else "Tout copier", "download", "pilule", rappel=self.lancer); ok.set_sensitive(not manque and not rien); b.append(ok); v.append(b)
        elif not fini:
            b = boite(False, 8, halign=Gtk.Align.END); b.append(label("Vous pouvez fermer : la copie continue.", "petit", "attenue", hexpand=True))
            b.append(bouton("Annuler la copie", None, "fantome", rappel=lambda: [M.annuler(l["t"]) for l in self.lignes.values() if l["t"]])); v.append(b)
        self.w.set_child(v)

    def ligne(self, l):
        s, t = l["s"], l["t"]; l["vu"] = t["etat"] if t else None; l["barre"] = None
        c = boite(True, 6, "w-ligne"); r = boite(False, 12); c.append(r)
        r.append(ico({"fini": "circle-check", "erreur": "triangle-alert"}.get(t["etat"] if t else "", "memory-stick" if s["amovible"] else "hard-drive"), 24, "d"))
        k = boite(True, 0, hexpand=True); k.append(label(s["nom"], "gras", ellipsize=True)); r.append(k)
        if not t:
            k.append(label(resume(l["a"]) if l["a"] else "Lecture du support…", "petit", "attenue", wrap=True))
            r.append(bouton(None, "folder-open", "plat", tip="Ouvrir ce support", rappel=lambda: (S.detacher(["xiii-fichiers", s["chemin"]]), self.fermer())))
            return c
        l["texte"] = label(t["texte"], "petit", "attenue", wrap=True); k.append(l["texte"])
        if t["etat"] in EN_COURS: l["barre"] = Gtk.ProgressBar(fraction=t["fraction"]); l["barre"].add_css_class("w-progres"); c.append(l["barre"])
        elif not t.get("rien"):
            b = boite(False, 6); c.append(b)
            b.append(bouton("Ouvrir les rushes", "folder-open", "fantome", rappel=lambda: S.detacher(["xiii-fichiers", t["dossier"]])))
            if t.get("pdf"): b.append(bouton("Rapport", "file-text", "fantome", rappel=lambda: S.detacher(["xdg-open", t["pdf"]])))
            if t["etat"] == "fini" and s.get("mount") and s["chemin"] in {x["chemin"] for x in self.M.supports()}: b.append(bouton("Éjecter", "arrow-up-from-line", "fantome", rappel=lambda: self.M.ejecter(s["mount"])))
        return c

    # ------------------------------------------------------------------ actions
    def cacher(self): self.w.set_visible(False)

    def recompter(self):
        if not self.w: return
        self.w.set_visible(True)
        for l in self.lignes.values():
            if l["t"] is None: l["a"] = None; self.compter(l["s"])
        self.rendu()

    def lancer(self):
        for l in self.lignes.values():
            if l["t"] is not None or (l["a"] and not l["a"]["nouveaux"]): continue
            ok, pourquoi = self.M.demarrer(l["s"])
            if not ok: self.erreur.set_label(pourquoi[:1].upper() + pourquoi[1:] + "."); self.erreur.set_visible(True); return
            if self.toujours.get_active(): self.M.regle(l["s"], "copier")
            l["t"] = self.M.transferts[-1]
        self.lignes = {k: l for k, l in self.lignes.items() if l["t"]}; self.rendu()

    def refuser(self):
        if self.toujours.get_active():
            for l in self.lignes.values():
                if l["t"] is None: self.M.regle(l["s"], "ignorer")
        self.fermer()
