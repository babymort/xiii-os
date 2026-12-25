# OS XIII — conversation avec GUSTAVE (et OpenJarvis) dans le volet IA et la fenêtre complète : texte au fil de l'eau, bouton Arrêter,
# choix du modèle, cartes « Autoriser / Refuser », images dans le fil. Tout ce qui réfléchit et agit est dans cerveau.py.
# Application développée par Matthieu Lamotte.
import os, re, json, time, threading, datetime
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Pango
from . import config, systeme as S, cerveau as C
from .cerveau import HISTO, conversations
from .ui import *

# --- interface : conversation façon Claude ---
CSS = """
.ag-moi { background: alpha(currentColor, .07); border-radius: 18px; padding: 8px 14px; }
.ag-code { background: alpha(currentColor, .06); border-radius: 10px; padding: 8px 10px; font-family: "IBM Plex Mono", monospace; font-size: 12.5px; }
.ag-outil { font-size: 12px; opacity: .7; }
.ag-carte { border: 1px solid alpha(currentColor, .16); border-radius: 14px; padding: 12px; }
.ag-saisie { border: 1px solid alpha(currentColor, .16); border-radius: 18px; padding: 8px 10px; background: @view_bg_color; }
.ag-saisie textview, .ag-saisie textview text { background: transparent; outline: none; box-shadow: none; } .ag-saisie:focus-within { border-color: alpha(currentColor, .4); }
.ag-modele { padding: 2px 8px; border-radius: 999px; font-size: 12.5px; }
.ag-choix { padding: 8px 10px; border-radius: 10px; }
.ag-choix:disabled { opacity: .45; }
.ag-image { padding: 0; border-radius: 14px; }
.ag-idee { border-radius: 999px; padding: 4px 12px; border: 1px solid alpha(currentColor, .16); }
"""

def markup(t):
    t = GLib.markup_escape_text(t)
    L = {n: u for n, u in re.findall(r"^\[(\d+)\] \[[^\]\n]*\]\((https?://[^\s)]+)\)", t, re.M)}          # les sources d'une recherche : le numéro et le titre s'ouvrent d'un clic
    t = re.sub(r"\[(\d+)\](?! \[)", lambda m: '<a href="%s">[%s]</a>' % (L[m.group(1)], m.group(1)) if m.group(1) in L else m.group(), t)
    t = re.sub(r"(?<!\])\[([^\]\n]+)\]\((https?://[^\s)]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t); t = re.sub(r"`([^`\n]+)`", r"<tt>\1</tt>", t)
    return re.sub(r"^#{1,3} (.+)$", r"<b>\1</b>", t, flags=re.M)

def differences(t):
    """Lignes ajoutées en vert, retirées en rouge et barrées ; le reste tel quel."""
    def ligne(l):
        e = GLib.markup_escape_text(l)
        return '<span foreground="#1f7a3d">%s</span>' % e if l.startswith("+ ") else '<span foreground="#b3261e"><s>%s</s></span>' % e if l.startswith("- ") else e
    return "\n".join(ligne(l) for l in t.split("\n"))

def flux_bouton(b, icone, tip):
    """Change l'icône d'un bouton sans le recréer (Envoyer ↔ Arrêter)."""
    b.set_child(icone); b.set_tooltip_text(tip); b.update_property([Gtk.AccessibleProperty.LABEL], [tip])

class Chat(Gtk.Box):
    """Écran d'un Dialogue. Les méthodes flux, reponse, outil, autoriser, resultat et etat sont appelées depuis son fil."""
    IDEES = ("Renomme les vidéos de ~/Vidéos en Tournage_{n}", "Dessine un logo de caméra minimaliste", "Crée un ATEM Mini Pro sur 192.168.10.240", "Qu'est-ce que j'ai cette semaine ?")
    ACCUEIL = "Demandez, je fais. Rien n'est modifié sans votre accord."
    USAGE = "chat"                                                   # « code » : l'atelier a son propre choix de modèle

    def __init__(self, cle, nom, url, modele, pret=lambda: True, attente=lambda: "", **dialogue):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, vexpand=True)
        self.cle, self.nom, self.pret, self.attente = cle, nom, pret, attente
        self.d = C.Dialogue(self, moteur=(lambda: C.moteur(self.USAGE)) if modele == "gustave" else (lambda: (url, modele, "")), **dialogue)
        self.occupe = False; self.change = None; self.l_flux = None; self.a_dire = None; self.colle = True; self.vide = None
        self.liste = boite(True, 14, margin_top=16, margin_bottom=16, margin_start=16, margin_end=16)
        self.sc = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER); self.sc.set_child(self.liste); self.append(self.sc)
        va = self.sc.get_vadjustment(); va.connect("changed", lambda a: self.colle and a.set_value(a.get_upper()))
        va.connect("value-changed", lambda a: setattr(self, "colle", a.get_value() + a.get_page_size() > a.get_upper() - 60))        # on suit la réponse, sauf si l'utilisateur est remonté lire
        s = boite(True, 6, "ag-saisie", margin_start=12, margin_end=12, margin_bottom=12)
        self.tv = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=4, bottom_margin=4, left_margin=4)
        self.tv.update_property([Gtk.AccessibleProperty.LABEL], ["Message à " + nom]); self.tv.set_size_request(-1, 44)
        k = Gtk.EventControllerKey(); k.connect("key-pressed", self.touche); self.tv.add_controller(k); s.append(self.tv)
        b = boite(False, 6); b.append(bouton(None, "rotate-ccw", "plat", taille=14, tip="Nouvelle conversation", rappel=self.nouvelle))
        if modele == "gustave": self.b_mod = bouton("", None, "plat", "ag-modele", tip="Choisir le modèle", rappel=self.menu_modeles); b.append(self.b_mod); self.maj_modele(); self.b_eff = bouton("", None, "plat", "ag-modele", tip="Temps de réflexion et ALPHA GUSTAVE", rappel=self.menu_effort); b.append(self.b_eff); self.maj_effort()
        self.b_lieu = None
        if modele == "gustave" and self.USAGE == "chat": self.b_lieu = bouton("", None, "plat", "ag-modele", rappel=self.menu_lieu); b.append(self.b_lieu); self.maj_lieu()
        self.l_etat = label("", "petit", "attenue", hexpand=True, ellipsize=True); b.append(self.l_etat)
        from . import config, theme
        P = theme.palette(config.charger()); self.encre = P.get("sur_encre") or theme.sur_accent(P["accent"])     # flèche lisible sur le bouton plein
        self.b_env = bouton(None, "arrow-up", "pilule", taille=14, role=self.encre, tip="Envoyer (Entrée)", rappel=lambda: self.d.arret.arreter() if self.occupe else self.envoyer())
        b.append(self.b_env); s.append(b); self.append(s); self.nouvelle(); self.connect("map", lambda _w: GLib.idle_add(lambda: (self.tv.grab_focus(), False)[1]))

    # --- dossier de travail ---
    def maj_lieu(self):
        if not self.b_lieu: return
        d = self.d.dossier; x = boite(False, 5); x.append(ico("folder", 13)); x.append(label(os.path.basename(d) if d else "Tout l'ordinateur", "petit", ellipsize=True)); self.b_lieu.set_child(x); self.b_lieu.set_tooltip_text(d or "Travailler dans un dossier")

    def menu_lieu(self):
        """Choisir le dossier où cette conversation cherche, lit et range d'abord."""
        if self.occupe: return
        def poser(d): self.d.dossier = d; self.maj_lieu(); self.garder()
        def choisi(dl, r):
            from .distance import permis
            try: d = os.path.realpath(dl.select_folder_finish(r).get_path() or "")
            except GLib.Error: return
            poser(d) if permis(d) else self.l_etat.set_text("Ce dossier ne peut pas être choisi")
        def ouvrir(): Gtk.FileDialog(title="Travailler dans un dossier", accept_label="Choisir").select_folder(self.get_root(), None, choisi)
        if not self.d.dossier: return ouvrir()
        pop = Gtk.Popover(has_arrow=False, position=Gtk.PositionType.TOP); pop.set_parent(self.b_lieu); v = boite(True, 2)
        v.append(bouton("Choisir un autre dossier", "folder", "plat", taille=13, rappel=lambda: (pop.popdown(), ouvrir()))); v.append(bouton("Revenir à tout l'ordinateur", "x", "plat", taille=13, rappel=lambda: (pop.popdown(), poser(""))))
        pop.set_child(v); pop.connect("closed", lambda p: GLib.idle_add(lambda: (p.unparent(), False)[1])); pop.popup()

    # --- modèle ---
    def maj_modele(self):
        from . import gustave as G
        k = C.choix(self.USAGE)
        t = "OpenJarvis" if k == "openjarvis" else C.EN_LIGNE[k][0] + " (en ligne)" if k in C.EN_LIGNE else (G.PAR_CLE.get(G.lire_etat().get("actif")) or G.palier())[1]
        self.b_mod.set_child(label(t + " ▾", "petit"))

    def maj_effort(self):
        from . import alpha, effort as EF
        self.b_eff.set_child(label(("ALPHA, %s ▾" if alpha.actif() else "Réflexion %s ▾") % EF.nom(EF.choisi()).lower(), "petit"))

    def menu_effort(self):
        """Faible, Moyen, Fort, Maximum ou Auto, et l'équipe d'ALPHA."""
        from . import alpha, effort as EF
        pop = Gtk.Popover(has_arrow=False, position=Gtk.PositionType.TOP); pop.set_parent(self.b_eff); v = boite(True, 2); v.set_size_request(320, -1); ici = EF.choisi()
        def ligne(titre, detail, choisi, faire):
            b = Gtk.Button(); b.add_css_class("plat"); b.add_css_class("ag-choix"); x = boite(False, 8); w = boite(True, 0, hexpand=True); w.append(label(titre, "gras" if choisi else "petit")); w.append(label(detail, "petit", "attenue", wrap=True, largeur=38)); x.append(w)
            if choisi: x.append(ico("check", 14))
            b.set_child(x); b.connect("clicked", lambda _b: (pop.popdown(), faire(), self.maj_effort())); v.append(b)
        for k, (n, dit) in EF.NIVEAUX.items(): ligne(n, dit, k == ici, lambda k=k: EF.regler(k))
        v.append(Gtk.Separator(margin_top=4, margin_bottom=4)); oui = alpha.actif(); ligne("ALPHA GUSTAVE", "Tous tes modèles travaillent ensemble : ils préparent, partagent, relisent et corrigent.", oui, lambda: alpha.regler(not oui))
        pop.set_child(v); pop.connect("closed", lambda p: GLib.idle_add(lambda: (p.unparent(), False)[1])); pop.popup(); return pop

    def menu_modeles(self):
        from . import gustave as G, ia_code as IC
        m = G.materiel(); en_l = C.en_ligne(); k = C.choix(self.USAGE); ici = k if k != "local" else G.reglage().get("palier", "auto")
        pop = Gtk.Popover(has_arrow=False, position=Gtk.PositionType.TOP); pop.set_parent(self.b_mod); v = boite(True, 2); v.set_size_request(320, -1)
        def ligne(cle, titre, detail, ok=True):
            b = Gtk.Button(sensitive=ok); b.add_css_class("plat"); b.add_css_class("ag-choix"); x = boite(False, 8); w = boite(True, 0, hexpand=True)
            w.append(label(titre, "gras" if cle == ici else "petit")); w.append(label(detail, "petit", "attenue", wrap=True, largeur=38)); x.append(w)
            if cle == ici: x.append(ico("check", 14))
            b.set_child(x); b.connect("clicked", lambda _b: (pop.popdown(), self.choisir_modele(cle))); v.append(b)
        a = G.PAR_CLE[G.choisir()]; ligne("auto", "Automatique", "%s, le meilleur équilibre pour ce PC" % a[1])
        for p in G.PALIERS[1:]:
            la = os.path.exists(G.modele_local(p)); tient = G.tient(p)
            ligne(p[0], p[1], "Demande %d Go de mémoire, ce PC en a %.0f" % (p[5], m["ram"]) if not tient else
                  ("Déjà sur ce PC" if la else G.go(p[4]) + " à télécharger") + (", lent sur ce PC" if G.lent(p) else ""), tient)
        v.append(Gtk.Separator(margin_top=4, margin_bottom=4))
        if IC.openjarvis_installe(): ligne("openjarvis", "OpenJarvis", "Sur ce PC, sans Internet")
        for k in en_l: ligne(k, C.EN_LIGNE[k][0] + " (en ligne)", "Votre clé. Vos messages et les fichiers lus partent chez %s" % C.EN_LIGNE[k][2])
        b = bouton("Ajouter une clé Claude, ChatGPT ou Gemini" if len(en_l) < 3 else "Gérer les clés", "key-round", "plat", taille=13, rappel=lambda: (pop.popdown(), S.detacher(["xiii-parametres", "--page", "iacode"]))); v.append(b)
        if self.USAGE == "chat": v.append(bouton("Claude, Gemini et ChatGPT avec votre compte", "zap", "plat", taille=13, rappel=lambda: (pop.popdown(), S.detacher(["xiii-parametres", "--page", "gustaveia"]))))
        pop.set_child(v); pop.connect("closed", lambda p: GLib.idle_add(lambda: (p.unparent(), False)[1])); pop.popup(); return pop

    def choisir_modele(self, k):
        from . import gustave as G
        C.choisir(k if k in C.EN_LIGNE or k == "openjarvis" else "local", self.USAGE)
        if k == "auto" or k in G.PAR_CLE: G.regler(palier=k)
        self.suivre_modele()

    def suivre_modele(self):
        """Après un changement : téléchargement puis bascule, visibles ici, jusqu'à ce que le nouveau modèle réponde."""
        from . import gustave as G
        n = [0]
        def tour():
            n[0] += 1; e = G.lire_etat(); self.maj_modele()
            voulu = G.palier()[0]; fini = C.choix(self.USAGE) != "local" or e.get("refus") or e.get("erreur") or (e.get("actif") == voulu and e.get("etape") == "pret")
            if not self.occupe: self.l_etat.set_text("" if fini and not e.get("refus") and not e.get("erreur") else G.message_etat())
            return self.get_root() is not None and (n[0] < 4 or not fini)
        tour(); GLib.timeout_add_seconds(1, tour)

    # --- conversation ---
    def charger(self, cid):
        """Rouvre une conversation de l'historique."""
        if self.occupe: return
        d = json.load(open(os.path.join(HISTO, cid + ".json"))); self.nouvelle(); self.id = self.id if cid.startswith("prog-") else cid        # le compte rendu d'une tâche programmée se continue dans une nouvelle conversation
        self.d.messages = self.d.messages[:1] + [m for m in d["messages"] if m["role"] != "system"]; self.d.dossier = d.get("dossier", ""); self.maj_lieu()
        for m in self.d.messages[1:]:
            if m["role"] == "user": self.bulle_moi(m["content"])
            elif m["role"] == "assistant" and m.get("content"): self.texte(m["content"])
            elif m["role"] == "tool": self.image(m["content"])

    def garder(self):
        u = [m["content"] for m in self.d.messages if m["role"] == "user"]
        if not u or self.USAGE != "chat": return
        os.makedirs(HISTO, exist_ok=True)
        config.ecrire_json(os.path.join(HISTO, self.id + ".json"), dict({"titre": u[0][:60], "messages": self.d.messages}, **({"dossier": self.d.dossier} if self.d.dossier else {})), 0o600, ensure_ascii=False)
        if self.change: self.change()

    def nouvelle(self):
        if self.occupe: return
        self.id = datetime.datetime.now().strftime("%Y%m%d-%H%M%S"); self.d.vider(); vider(self.liste)
        v = boite(True, 10, margin_top=40, halign=Gtk.Align.CENTER)
        v.append(label(self.nom, "page-titre", xalign=.5)); v.append(label(self.ACCUEIL, "attenue", xalign=.5, wrap=True, largeur=40))
        f = boite(True, 6, halign=Gtk.Align.CENTER)
        for x in self.IDEES:
            bt = Gtk.Button(label=x); bt.add_css_class("ag-idee"); bt.connect("clicked", lambda _b, x=x: (self.tv.get_buffer().set_text(x), self.envoyer())); f.append(bt)
        v.append(f); self.liste.append(v); self.vide = v

    def touche(self, _c, kv, _k, st):
        if kv in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and not st & Gdk.ModifierType.SHIFT_MASK: self.envoyer(); return True
        if kv == Gdk.KEY_Escape and self.occupe: self.d.arret.arreter(); return True
        return False

    def ajouter(self, w):
        if self.vide: self.liste.remove(self.vide); self.vide = None
        self.liste.append(w); return w

    def bulle_moi(self, t):
        self.colle = True; self.ajouter(label(t, "ag-moi", wrap=True, selectable=True, halign=Gtk.Align.END, largeur=40))

    def texte(self, t):
        """Texte de l'assistant : sans bulle, blocs de code à part avec un bouton Copier."""
        v = boite(True, 8)
        for i, part in enumerate(re.split(r"```[\w+#.-]*\n?", t)):
            if not part.strip(): continue
            if i % 2:
                c = boite(True, 4, "ag-code"); c.append(label(part.rstrip(), selectable=True, wrap=True))
                c.append(bouton("Copier", "copy", "plat", taille=12, rappel=lambda p=part: Gdk.Display.get_default().get_clipboard().set_text(p.rstrip())))
                v.append(c)
            else:
                l = label(markup(part.strip()), markup=True, wrap=True, selectable=True); l.connect("activate-link", lambda _l, u: S.detacher(["xdg-open", u]) or True); v.append(l)
        self.ajouter(v)

    def image(self, res):
        """Image créée ou capture : montrée dans la conversation, un clic l'ouvre."""
        from .registre import MONTRE
        m = MONTRE.match(res)
        if not m or not os.path.exists(m.group(1)): return
        if m.group(1).lower().endswith((".mp4", ".avi")):
            v = Gtk.Video.new_for_filename(m.group(1)); v.set_loop(True); v.set_autoplay(True); v.set_size_request(380, 230); v.set_halign(Gtk.Align.START); v.add_css_class("ag-image"); return self.ajouter(v)
        im = Gtk.Picture.new_for_filename(m.group(1)); im.set_size_request(280, 280); im.set_content_fit(Gtk.ContentFit.CONTAIN)
        b = Gtk.Button(child=im, halign=Gtk.Align.START, tooltip_text="Ouvrir l'image", overflow=Gtk.Overflow.HIDDEN); b.add_css_class("ag-image"); b.connect("clicked", lambda _b: S.detacher(["xdg-open", m.group(1)])); self.ajouter(b)

    def contexte(self):
        """Ce que la question emporte avec elle sans l'afficher (l'atelier y met le programme ouvert)."""
        return ""

    def envoyer(self):
        buf = self.tv.get_buffer(); t = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False).strip()
        if not t or self.occupe: return
        from .emprunt import prendre
        if self.d.moteur()[1] == "gustave" and not self.pret() and not prendre() or self.cle != "gustave" and not self.pret():
            self.l_etat.set_text(self.attente() or "%s n'est pas encore prêt" % self.nom); return
        buf.set_text(""); self.bulle_moi(t); self.occupe = True; self.phase = "réfléchit"; t0 = GLib.get_monotonic_time()
        flux_bouton(self.b_env, ico("square", 12, self.encre), "Arrêter (Échap)")
        def compte():
            if self.occupe and self.phase: s = (GLib.get_monotonic_time() - t0) // 1000000; self.l_etat.set_text("%s %s…%s" % (self.nom, self.phase, " %d s" % s if s > 2 else ""))
            from .accords import arrete
            if self.occupe and arrete(): self.d.arret.arreter()
            return self.occupe
        compte(); GLib.timeout_add(1000, compte); joint = self.contexte()
        def fil():
            try: self.d.demander(t, joint)
            except Exception as e: self.reponse("Je n'arrive pas à joindre %s : %s" % (self.nom, e))
            GLib.idle_add(self.fin)
        threading.Thread(target=fil, daemon=True).start()

    def fin(self):
        self.finir_flux(); self.occupe = False; flux_bouton(self.b_env, ico("arrow-up", 14, self.encre), "Envoyer (Entrée)"); self.l_etat.set_text("")
        if hasattr(self, "b_mod"): self.maj_modele()
        self.garder()

    # --- écran du dialogue (appelé depuis son fil) ---
    def flux(self, t):
        deja = self.a_dire is not None; self.a_dire = t
        if not deja: GLib.timeout_add(60, self.ecrire_flux)          # 16 fois par seconde au plus, quel que soit le débit du modèle

    def ecrire_flux(self):
        t, self.a_dire = self.a_dire, None
        if t:
            if not self.l_flux: self.l_flux = self.ajouter(label("", wrap=True))
            self.l_flux.set_text(t); self.phase = "écrit"
        return False

    def finir_flux(self):
        self.a_dire = None
        if self.l_flux: self.liste.remove(self.l_flux); self.l_flux = None

    def reponse(self, t): GLib.idle_add(lambda: (self.finir_flux(), self.texte(t), False)[-1])
    def outil(self, t): self.phase = "travaille"; GLib.idle_add(lambda: (self.finir_flux(), self.ajouter(label("▸ " + t.split("\n")[0], "ag-outil", wrap=True)), False)[-1])
    def resultat(self, _nom, res): self.phase = "réfléchit"; GLib.idle_add(lambda: (self.image(res), False)[-1])
    def etat(self, t): self.phase = ""; GLib.idle_add(lambda: (self.l_etat.set_text(t), False)[-1])

    def autoriser(self, texte, oui="Autoriser"):
        """Carte « Autoriser / Refuser » dans la conversation ; le dialogue attend la réponse (ou le bouton Arrêter)."""
        from . import accords as A
        ev = threading.Event(); rep = {}; n = A.deposer(texte, "Sur le PC", self.id if self.USAGE == "chat" else "")
        def carte():
            self.finir_flux(); c = boite(True, 8, "ag-carte"); titre, _s, reste = texte.partition("\n"); c.append(label(titre, "gras", wrap=True, selectable=True))
            if reste: c.append(label(differences(reste), "ag-code", wrap=True, selectable=True, markup=True))
            ck = Gtk.CheckButton(label="Ne plus demander dans cette conversation"); r = boite(False, 6)
            def choix(ok, ici=True):
                if ev.is_set() or ici and not A.repondre(n, ok): return      # déjà répondu depuis le téléphone
                rep["ok"] = ok; self.d.toujours = self.d.toujours or (ok and ck.get_active()); vider(r); r.append(label({"Autoriser": "Autorisé", "Accepter": "Accepté"}[oui] if ok else "Refusé", "petit", "attenue")); ck.set_visible(False); ev.set()
            rep["choix"] = choix; b = bouton(oui, None, "pilule", rappel=lambda: choix(True)); r.append(b); r.append(bouton("Refuser", None, "fantome", rappel=lambda: choix(False)))
            c.append(r); c.append(ck); self.ajouter(c); self.phase = ""; self.l_etat.set_text("En attente de votre accord"); b.grab_focus()
        GLib.idle_add(carte); t0 = time.time(); dit = False
        try:
            while not ev.wait(0.3):
                if self.d.arret.is_set(): return False
                x = A.reponse(n)
                if x is not None and rep.get("choix"): GLib.idle_add(lambda: (rep["choix"](x, False), False)[1]); ev.wait(3); break
                if not dit and time.time() - t0 > 60:                # une minute sans réponse : la personne n'est plus devant l'écran
                    from . import pousser
                    dit = True; pousser.envoyer("GUSTAVE attend ton accord", texte.split("\n")[0], "/#accords")
        finally: A.retirer(n)
        self.phase = "travaille"; return rep.get("ok", False)
