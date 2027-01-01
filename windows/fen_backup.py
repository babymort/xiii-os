# Backup pour Windows : le moteur de copie d'OS XIII (backup.py), sa fenêtre de copie (dechargement.py), et un accueil qui liste cartes et disques.
# Application développée par Matthieu Lamotte.
import sys, types
import gi; gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from xiii import backup as B, config, dechargement as D, systeme as S
from xiii.appli import preparer, page
from xiii.ui import *
try: import compat
except (ImportError, AttributeError): compat = None          # sous Linux, pour dessiner la fenêtre


class Moteur(B.Moteur):
    def supports(self):
        if not compat: return super().supports()
        import shutil; L = []
        for d in compat.disques():
            if d["systeme"] or d["reseau"]: continue
            try: u = shutil.disk_usage(d["point"])
            except OSError: continue
            L.append({"nom": d["nom"], "chemin": d["point"], "utilise": u.used, "libre": u.free, "amovible": d["amovible"], "mount": d["point"], "id": d["uuid"]})
        return L
    def ejecter(self, point): compat.ejecter(point)
    def demander(self, s): self.fenetre.ajouter(s)
    def cible(self, n=1):
        r = super().cible(n)
        if r and n == 1 and not self.shell.cfg.get("backup_destination"): r["nom"] = "Ce PC, dossier Rushes"
        return r


class Cadre(Gtk.Box):
    """La fenêtre de copie de l'OS, posée dans la page."""
    def __init__(self, retour): super().__init__(orientation=Gtk.Orientation.VERTICAL); self.enfant = None; self.retour = retour
    def set_child(self, w):
        if self.enfant: self.remove(self.enfant)
        self.enfant = w; w.set_size_request(-1, -1); self.append(w)
    def present(self): self.set_visible(True)
    def destroy(self): self.set_visible(False); self.retour()


class Copie(D.Fenetre):
    def ouvrir(self):
        if self.w is None: self.w = self.M.cadre
        self.rendu(); self.w.present()
        if not self.src: self.src = GLib.timeout_add(500, self.tic)


def main():
    app = Gtk.Application(application_id="fr.xiii.backup")
    def activer(a):
        if a.get_active_window(): a.get_active_window().present(); return
        cfg = preparer(".carte { padding: 16px; } .w-grand { font-size: 20px; font-weight: 600; }"); w = Gtk.ApplicationWindow(application=a, title="Backup", default_width=820, default_height=760); w.add_css_class("parametres")
        M = Moteur(types.SimpleNamespace(cfg=cfg), ecouter=False); sc, v = page("Backup", "Copie les cartes, relit chaque fichier copié sur le disque, et écrit le rapport (PDF et MHL)", "hard-drive-download"); w.set_child(sc)
        etat = {"vu": None, "ids": None}; M.cadre = Cadre(lambda: dessiner(True)); M.fenetre = Copie(M); M.cadre.set_visible(False); v.append(M.cadre); liste = boite(True, 8); v.append(liste)
        def dessiner(force=False):
            L = M.supports(); cle = [(s["id"], s["nom"], s["libre"]) for s in L] + [t["etat"] for t in M.transferts]
            if cle == etat["vu"] and not force: return
            etat["vu"] = cle; vider(liste); en_cours = {k for k in M.fenetre.lignes}
            X = [s for s in L if s["chemin"] not in en_cours]
            if X or not L: liste.append(groupe_titre("Cartes et disques branchés"))
            if not L: liste.append(reglage("memory-stick", "Aucune carte branchée", "Branchez une carte ou un disque : il apparaît ici."))
            for s in X:
                dest = M.est_destination(s); liste.append(reglage("memory-stick" if s["amovible"] else "hard-drive", s["nom"], "%s occupés, %s libres%s" % (S.humain(s["utilise"]), S.humain(s["libre"]), " · reçoit les rushes" if dest else ""),
                                                                   droite=None if dest else bouton("Copier…", "download", "fantome", rappel=lambda s=s: (M.fenetre.ajouter(s), dessiner(True)))))
            F = [t for t in M.transferts if t["etat"] not in B.EN_COURS and t.get("pdf")]
            if F:
                liste.append(groupe_titre("Copies faites"))
                for t in F[::-1][:8]: liste.append(reglage("circle-check" if t["etat"] == "fini" else "triangle-alert", "%s · %s" % (t["nom_transfert"], t["nom_support"]), t["texte"], droite=bouton("Rapport", "file-text", "fantome", rappel=lambda t=t: S.detacher(["xdg-open", t["pdf"]]))))
            liste.append(groupe_titre("Réglages")); liste.append(reglage("plug", "Quand une carte est branchée", "Backup doit être ouvert", droite=D.choix_quand(M)))
            al = Gtk.DropDown.new_from_strings(["xxHash 64 (rapide)", "MD5", "SHA-256"]); al.set_valign(Gtk.Align.CENTER); K = ["xxh64", "md5", "sha256"]; al.set_selected(K.index(M.algo) if M.algo in K else 0); al.connect("notify::selected", lambda d, *_: M.set_algo(K[d.get_selected()]))
            liste.append(reglage("fingerprint", "Empreinte", "Celle demandée par la postproduction, écrite dans le MHL", droite=al))
            liste.append(reglage("arrow-up-from-line", "Éjecter la carte après une copie vérifiée", None, droite=interrupteur(bool(cfg.get("backup_ejecter")), lambda on: (cfg.update(backup_ejecter=on), config.modifier(_histo=False, backup_ejecter=on)))))
        def veiller():
            ids = {s["id"]: s for s in M.supports()}
            if etat["ids"] is not None:
                for k in ids.keys() - etat["ids"].keys(): M.examiner(ids[k])          # une carte vient d'arriver
            etat["ids"] = ids; dessiner(); return True
        def fermer(*_):
            if not any(t["etat"] in B.EN_COURS for t in M.transferts): return False
            d = Gtk.AlertDialog(message="Une copie est en cours", detail="Fermer maintenant l'arrête. Les fichiers déjà copiés restent, et la prochaine copie reprend là.", buttons=["Laisser finir", "Arrêter et fermer"], cancel_button=0, default_button=0)
            d.choose(w, None, lambda d_, r: ([M.annuler(t) for t in M.transferts], GLib.timeout_add(600, lambda: (w.destroy(), a.quit(), False)[2])) if d_.choose_finish(r) == 1 else None); return True
        w.connect("close-request", fermer); veiller(); GLib.timeout_add_seconds(2, veiller); w.moteur = M; w.present()
    app.connect("activate", activer); sys.exit(app.run([]))
