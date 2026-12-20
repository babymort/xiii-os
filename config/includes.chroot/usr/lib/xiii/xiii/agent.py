# OS XIII — GUSTAVE (et OpenJarvis) dans le volet IA : conversation façon Claude, et des outils pour agir sur l'ordinateur :
# fichiers, commandes, applis, outils de l'OS (renommer en lot, mélangeur réseau…). Tout ce qui modifie quelque chose
# demande d'abord « Autoriser » dans la conversation ; lire et chercher se font sans demander.
# Moteur : API compatible OpenAI avec appels d'outils (llama-server de GUSTAVE, ou OpenJarvis).
# Application développée par Matthieu Lamotte.
import os, re, json, glob, shlex, threading, datetime, subprocess, urllib.request
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Pango
from . import systeme as S
from .ui import *

MAISON = os.path.expanduser("~")
HISTO = os.path.expanduser("~/.local/share/xiii/gustave/conversations")

def conversations():
    """[(id, titre, date)] les plus récentes d'abord."""
    L = []
    for f in sorted(glob.glob(HISTO + "/*.json"), key=os.path.getmtime, reverse=True)[:100]:
        try: d = json.load(open(f)); L.append((os.path.basename(f)[:-5], d.get("titre", "Conversation"), os.path.getmtime(f)))
        except Exception: pass
    return L

def chemin(p):
    p = os.path.expanduser((p or "~").strip())
    return p if os.path.isabs(p) else os.path.join(MAISON, p)

# --- outils : (nom, description, paramètres, à confirmer, fonction) ---
def o_lister(dossier="~"):
    d = chemin(dossier); L = sorted(os.listdir(d))[:300]
    return "\n".join(("📁 " if os.path.isdir(os.path.join(d, x)) else "") + x for x in L) or "(dossier vide)"

def o_lire(fichier):
    with open(chemin(fichier), errors="replace") as f: t = f.read(20000)
    return t + ("\n[… tronqué]" if len(t) >= 20000 else "")

def o_chercher(dossier="~", motif="*"):
    L = glob.glob(os.path.join(chemin(dossier), "**", motif), recursive=True)[:200]
    return "\n".join(L) or "Aucun fichier trouvé"

def o_ecrire(fichier, contenu):
    p = chemin(fichier); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write(contenu); return "Écrit : %s (%d caractères)" % (p, len(contenu))

def o_deplacer(source, destination):
    import shutil
    d = shutil.move(chemin(source), chemin(destination)); return "Déplacé vers " + d

def o_corbeille(cible):
    r = subprocess.run(["gio", "trash", chemin(cible)], capture_output=True, text=True)
    return "Mis à la corbeille : " + chemin(cible) if r.returncode == 0 else "Échec : " + r.stderr.strip()

def o_commande(commande):
    r = subprocess.run(["bash", "-lc", commande], capture_output=True, text=True, timeout=300, cwd=MAISON)
    return ("code %d\n" % r.returncode + (r.stdout + r.stderr)[-6000:]).strip()

def o_ouvrir(cible):
    S.detacher(["xdg-open", chemin(cible) if not re.match(r"\w+://", cible) else cible]); return "Ouvert : " + cible

def o_appli(nom):
    """Lance une appli par son nom (fichier .desktop) : « Boîte XIII », « Fichiers », « xiii-renommer »…"""
    n = nom.lower().strip()
    for d in ("/usr/share/applications", os.path.expanduser("~/.local/share/applications")):
        for f in sorted(glob.glob(d + "/*.desktop")):
            t = open(f, errors="ignore").read(); m = re.search(r"^Name=(.+)$", t, re.M)
            if n in os.path.basename(f).lower() or (m and n in m.group(1).lower()):
                S.detacher(["gtk-launch", os.path.basename(f)[:-8]]); return "Lancé : " + (m.group(1) if m else f)
    return "Aucune appli ne s'appelle « %s »" % nom

def o_outils():
    L = []
    for f in sorted(glob.glob("/usr/share/applications/xiii-*.desktop")):
        t = open(f, errors="ignore").read(); n = re.search(r"^Name=(.+)$", t, re.M); c = re.search(r"^Comment=(.+)$", t, re.M)
        L.append("%s — %s" % (n.group(1) if n else f, c.group(1) if c else ""))
    return "\n".join(L)

def o_renommer(dossier, modele="{nom}", chercher="", remplacer="", casse="", extensions="", debut=1, chiffres=3, appliquer=False):
    from . import renommage as R
    r = dict(modele=modele, chercher=chercher, remplacer=remplacer, casse=casse, extensions=extensions, debut=int(debut), chiffres=int(chiffres))
    d = chemin(dossier); P = R.plan(R.lister(d, r), r, os.path.basename(d))
    pb = [x for x in P if x[2]]
    if not appliquer:
        return "Aperçu (%d fichiers, %d conflits) :\n" % (len(P), len(pb)) + "\n".join("%s → %s%s" % (os.path.basename(a), os.path.basename(n), " ⚠ " + p if p else "") for a, n, p in P[:12])
    n, csv = R.appliquer(d, P); return "%d fichiers renommés (annulable dans Renommer en lot). Correspondance : %s" % (n, csv)

def o_melangeur(type="atem-mini-pro", ip="", nom="Mélangeur XIII", arreter=False):
    if arreter: return o_commande("xiii-melangeur --stop")
    S.detacher(["xiii-melangeur", "--type", type, "--ip", ip, "--nom", nom])
    import time; time.sleep(2.5)
    from . import melangeur as M
    e = M.lire_etat() or {}
    return e.get("erreur") or "Mélangeur %s en marche sur %s (Companion le voit comme un vrai)." % (M.TYPES.get(type, (type,))[0], ip or "toutes les adresses")

# --- outils d'Organiser, de la Boîte, des réglages ---
def o_taches(toutes=False):
    from .studio import Donnees
    d = Donnees(); L = [x for x in d.taches() if toutes or x.get("statut") != "fait"]
    return "\n".join("- [%s] %s%s" % ("x" if x.get("statut") == "fait" else " ", x["titre"], " (pour le %s)" % x["echeance"] if x.get("echeance") else "") for x in L) or "Aucune tâche"

def o_ajouter_tache(titre, echeance="", priorite="moyenne"):
    import time
    from .studio import Donnees, nid
    d = Donnees(); d.taches().append({"id": nid(), "titre": titre, "priorite": priorite, "statut": "a_faire", "echeance": echeance, "cree": time.time()})
    d.ecrire("taches"); return "Tâche ajoutée dans Organiser : " + titre

def o_agenda(jours=7):
    from . import agenda as AG
    import datetime as dt
    d0 = dt.datetime.now(AG.ICI).replace(hour=0, minute=0, second=0, microsecond=0)
    L = AG.evenements(d0, d0 + dt.timedelta(days=int(jours)))
    return "\n".join("%s %s%s" % (e["debut"][:16].replace("T", " "), e["titre"], " · " + e["lieu"] if e.get("lieu") else "") for e in L) or "Rien à l'agenda"

def o_ajouter_evenement(titre, debut, fin="", lieu="", notes=""):
    from . import agenda as AG, studio
    import datetime as dt
    d0 = dt.datetime.fromisoformat(debut); d1 = dt.datetime.fromisoformat(fin) if fin else d0 + dt.timedelta(hours=1)
    if d0.tzinfo is None: d0, d1 = d0.replace(tzinfo=AG.ICI), d1.replace(tzinfo=AG.ICI)
    L = AG.locaux(); L.append({"id": studio.nid(), "titre": titre, "debut": d0.isoformat(), "fin": d1.isoformat(), "lieu": lieu, "notes": notes, "journee": False})
    AG.sauver(L); return "Rendez-vous ajouté à l'agenda : %s le %s" % (titre, d0.strftime("%d/%m à %H:%M"))

def o_boite():
    from . import boite as B
    L = B.charger(); n = B.non_lues(L)
    for k, v in B.compteurs().items(): n[k] = n.get(k, 0) + v
    lignes = ["%s : %d non lus" % (B.CANAUX[k][0], v) for k, v in n.items() if v] or ["Aucun message non lu"]
    for c in [c for c in L if c.get("non_lu")][:8]:
        lignes.append("- %s (%s) : %s" % (c["contact"], B.CANAUX[c["canal"]][0], c["messages"][-1]["texte"][:120] if c["messages"] else ""))
    return "\n".join(lignes)

def o_reglage(nom, valeur):
    """theme (clair / nuit), ne_pas_deranger (oui / non), volume (0-100), luminosite (0-100)."""
    from . import config
    v = str(valeur).strip().lower()
    if nom == "theme":
        config.modifier(theme="studionuit" if v in ("nuit", "sombre", "studionuit", "dark") else "studio"); return "Thème : " + ("Studio nuit" if "nuit" in v or "sombre" in v else "Studio clair")
    if nom == "ne_pas_deranger":
        on = v in ("oui", "true", "1", "on", "activer"); config.modifier(ne_pas_deranger=on); return "Ne pas déranger " + ("activé" if on else "désactivé")
    if nom == "volume": S.regler_volume(int(float(v))); return "Volume : %d %%" % int(float(v))
    if nom == "luminosite": S.regler_luminosite(int(float(v))); return "Luminosité : %d %%" % int(float(v))
    return "Réglage inconnu : " + nom

def o_capture():
    d = os.path.join(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) or MAISON, "Captures"); os.makedirs(d, exist_ok=True)
    f = os.path.join(d, datetime.datetime.now().strftime("Capture %Y-%m-%d %H.%M.%S.png"))
    r = subprocess.run(["grim", f], capture_output=True, text=True)
    return ("Capture enregistrée : " + f) if r.returncode == 0 else "Échec de la capture : " + r.stderr.strip()

S_ = lambda **p: {"type": "object", "properties": {k: ({"type": v} if isinstance(v, str) else v) for k, v in p.items()}}
OUTILS = [
    ("lister_dossier", "Liste un dossier (chemin absolu ou depuis le dossier personnel).", S_(dossier="string"), False, o_lister),
    ("lire_fichier", "Lit un fichier texte.", S_(fichier="string"), False, o_lire),
    ("chercher_fichiers", "Cherche des fichiers par motif (ex. *.mov) dans un dossier et ses sous-dossiers.", S_(dossier="string", motif="string"), False, o_chercher),
    ("outils_xiii", "Liste les applis et outils d'OS XIII installés.", S_(), False, o_outils),
    ("ecrire_fichier", "Crée ou remplace un fichier texte.", S_(fichier="string", contenu="string"), True, o_ecrire),
    ("deplacer", "Déplace ou renomme un fichier ou un dossier.", S_(source="string", destination="string"), True, o_deplacer),
    ("mettre_a_la_corbeille", "Met un fichier ou un dossier à la corbeille (récupérable).", S_(cible="string"), True, o_corbeille),
    ("executer_commande", "Lance une commande bash sur ce PC et rend sa sortie.", S_(commande="string"), True, o_commande),
    ("ouvrir", "Ouvre un fichier, un dossier ou une adresse web avec l'appli par défaut.", S_(cible="string"), False, o_ouvrir),
    ("lancer_appli", "Lance une appli par son nom.", S_(nom="string"), False, o_appli),
    ("renommer_en_lot", "Outil Renommer en lot d'OS XIII. Balises du modèle : {nom} {n} {date} {heure} {dossier} {projet} {ext}. "
     "Appeler d'abord avec appliquer=false pour l'aperçu, puis appliquer=true.",
     S_(dossier="string", modele="string", chercher="string", remplacer="string", casse={"type": "string", "enum": ["", "minuscules", "majuscules", "titre"]},
        extensions="string", debut="integer", chiffres="integer", appliquer="boolean"), "si_appliquer", o_renommer),
    ("melangeur_reseau", "Outil Mélangeur réseau d'OS XIII : crée un mélangeur virtuel vu par Companion (ATEM ou vMix) sur une adresse IP, ou l'arrête.",
     S_(type={"type": "string", "enum": ["atem-mini-pro", "atem-mini-extreme", "atem-tvs-hd", "atem-constellation-hd", "vmix"]}, ip="string", nom="string", arreter="boolean"),
     True, o_melangeur),
]
OUTILS += [
    ("taches", "Tâches du projet en cours dans Organiser (à faire, ou toutes).", S_(toutes="boolean"), False, o_taches),
    ("ajouter_tache", "Ajoute une tâche dans Organiser (échéance AAAA-MM-JJ facultative).", S_(titre="string", echeance="string",
     priorite={"type": "string", "enum": ["basse", "moyenne", "haute"]}), True, o_ajouter_tache),
    ("agenda", "Rendez-vous, tournages et dates de projet des prochains jours.", S_(jours="integer"), False, o_agenda),
    ("ajouter_evenement", "Ajoute un rendez-vous à l'agenda (début et fin au format AAAA-MM-JJTHH:MM).", S_(titre="string", debut="string", fin="string", lieu="string", notes="string"), True, o_ajouter_evenement),
    ("boite_de_reception", "Messages non lus de la Boîte XIII (mails, WhatsApp, Teams).", S_(), False, o_boite),
    ("reglage_systeme", "Change un réglage : theme (clair ou nuit), ne_pas_deranger (oui ou non), volume (0 à 100), luminosite (0 à 100).",
     S_(nom={"type": "string", "enum": ["theme", "ne_pas_deranger", "volume", "luminosite"]}, valeur="string"), True, o_reglage),
    ("capture_ecran", "Fait une capture de l'écran et l'enregistre dans Images › Captures.", S_(), False, o_capture),
]
PAR_NOM = {o[0]: o for o in OUTILS}
SCHEMAS = [{"type": "function", "function": {"name": n, "description": d, "parameters": p}} for n, d, p, _c, _f in OUTILS]

def systeme():
    return ("Tu es GUSTAVE, l'assistant intégré à OS XIII (Linux Debian, bureau labwc), sur le PC de l'utilisateur. Réponds en français, court et clair. "
            "Tu peux agir sur l'ordinateur avec tes outils : fichiers, commandes, applis, tâches et agenda d'Organiser, Boîte XIII, réglages, "
            "capture d'écran et outils d'OS XIII (Renommer en lot, Mélangeur réseau…). "
            "Quand une demande se fait avec un outil, utilise-le au lieu d'expliquer comment faire. Pour un renommage, montre d'abord l'aperçu. "
            "L'utilisateur confirme lui-même chaque action qui modifie quelque chose. Dossier personnel : %s. Nous sommes le %s."
            % (MAISON, datetime.date.today().strftime("%d/%m/%Y")))

# --- moteur ---
def appel(url, messages, modele):
    corps = {"model": modele, "messages": messages, "tools": SCHEMAS, "chat_template_kwargs": {"enable_thinking": False}}
    q = urllib.request.Request(url.rstrip("/") + "/chat/completions", json.dumps(corps).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(q, timeout=600) as r: return json.load(r)["choices"][0]["message"]

def a_confirmer(o, args):
    return o[3] is True or (o[3] == "si_appliquer" and args.get("appliquer"))

def resume(nom, args):
    """Phrase lisible pour la carte d'autorisation."""
    a = args
    return {"ecrire_fichier": "Écrire le fichier %s" % a.get("fichier"), "deplacer": "Déplacer %s vers %s" % (a.get("source"), a.get("destination")),
            "mettre_a_la_corbeille": "Mettre à la corbeille %s" % a.get("cible"), "executer_commande": "Lancer la commande : %s" % a.get("commande"),
            "renommer_en_lot": "Renommer les fichiers de %s (modèle %s)" % (a.get("dossier"), a.get("modele", "{nom}")),
            "ajouter_tache": "Ajouter la tâche « %s »%s" % (a.get("titre"), " pour le " + a["echeance"] if a.get("echeance") else ""),
            "ajouter_evenement": "Ajouter « %s » à l'agenda le %s" % (a.get("titre"), str(a.get("debut", "")).replace("T", " à ")),
            "reglage_systeme": "Régler %s sur %s" % ({"ne_pas_deranger": "Ne pas déranger", "luminosite": "la luminosité"}.get(a.get("nom"), a.get("nom")), a.get("valeur")),
            "melangeur_reseau": ("Arrêter le mélangeur réseau" if a.get("arreter") else "Créer un %s sur %s" % (a.get("type", "atem-mini-pro"), a.get("ip") or "toutes les adresses"))
            }.get(nom, "%s %s" % (nom, json.dumps(a, ensure_ascii=False)))

# --- interface : conversation façon Claude ---
CSS = """
.ag-moi { background: alpha(currentColor, .07); border-radius: 18px; padding: 8px 14px; }
.ag-code { background: alpha(currentColor, .06); border-radius: 10px; padding: 8px 10px; font-family: "IBM Plex Mono", monospace; font-size: 12.5px; }
.ag-outil { font-size: 12px; opacity: .7; }
.ag-carte { border: 1px solid alpha(currentColor, .16); border-radius: 14px; padding: 12px; }
.ag-saisie { border: 1px solid alpha(currentColor, .16); border-radius: 18px; padding: 8px 10px; background: @view_bg_color; }
.ag-saisie textview, .ag-saisie textview text { background: transparent; }
.ag-idee { border-radius: 999px; padding: 4px 12px; border: 1px solid alpha(currentColor, .16); }
"""

def markup(t):
    t = GLib.markup_escape_text(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t); t = re.sub(r"`([^`\n]+)`", r"<tt>\1</tt>", t)
    return re.sub(r"^#{1,3} (.+)$", r"<b>\1</b>", t, flags=re.M)

class Chat(Gtk.Box):
    def __init__(self, cle, nom, url, modele, pret=lambda: True, attente=lambda: ""):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, vexpand=True)
        self.cle, self.nom, self.url, self.modele, self.pret, self.attente = cle, nom, url, modele, pret, attente
        self.toujours = False; self.occupe = False; self.change = None
        self.liste = boite(True, 14, margin_top=16, margin_bottom=16, margin_start=16, margin_end=16)
        self.sc = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER); self.sc.set_child(self.liste); self.append(self.sc)
        s = boite(True, 6, "ag-saisie", margin_start=12, margin_end=12, margin_bottom=12)
        self.tv = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=4, bottom_margin=4, left_margin=4)
        self.tv.update_property([Gtk.AccessibleProperty.LABEL], ["Message à " + nom]); self.tv.set_size_request(-1, 44)
        k = Gtk.EventControllerKey(); k.connect("key-pressed", self.touche); self.tv.add_controller(k); s.append(self.tv)
        b = boite(False, 6); b.append(bouton(None, "rotate-ccw", "plat", taille=14, tip="Nouvelle conversation", rappel=self.nouvelle))
        self.l_etat = label("", "petit", "attenue", hexpand=True, ellipsize=True); b.append(self.l_etat)
        from . import config, theme
        P = theme.palette(config.charger()); encre = P.get("sur_encre") or theme.sur_accent(P["accent"])     # flèche lisible sur le bouton plein
        self.b_env = bouton(None, "arrow-up", "pilule", taille=14, role=encre, tip="Envoyer (Entrée)", rappel=self.envoyer); b.append(self.b_env); s.append(b)
        self.append(s); self.nouvelle()

    def charger(self, cid):
        """Rouvre une conversation de l'historique."""
        d = json.load(open(os.path.join(HISTO, cid + ".json"))); self.nouvelle(); self.id = cid
        self.messages = [{"role": "system", "content": systeme()}] + [m for m in d["messages"] if m["role"] != "system"]
        for m in self.messages[1:]:
            if m["role"] == "user": self.bulle_moi(m["content"])
            elif m["role"] == "assistant" and m.get("content"): self.reponse(m["content"])

    def garder(self):
        u = [m["content"] for m in self.messages if m["role"] == "user"]
        if not u: return
        os.makedirs(HISTO, exist_ok=True)
        json.dump({"titre": u[0][:60], "messages": self.messages}, open(os.path.join(HISTO, self.id + ".json"), "w"), ensure_ascii=False)
        if self.change: self.change()

    def nouvelle(self):
        self.id = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        self.messages = [{"role": "system", "content": systeme()}]; self.toujours = False; vider(self.liste)
        v = boite(True, 10, margin_top=40, halign=Gtk.Align.CENTER)
        v.append(label("Bonjour, je suis " + self.nom, "page-titre", xalign=.5))
        v.append(label("Je peux agir sur ce PC : fichiers, applis et outils d'OS XIII. Je demande toujours avant de modifier quelque chose.", "attenue", xalign=.5, wrap=True, largeur=40))
        f = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=1, halign=Gtk.Align.CENTER)
        for x in ("Renomme les vidéos de ~/Vidéos en Tournage_{n}", "Crée un ATEM Mini Pro sur 192.168.10.240", "Qu'est-ce que j'ai cette semaine ?", "Des messages non lus ?"):
            bt = Gtk.Button(label=x); bt.add_css_class("ag-idee"); bt.connect("clicked", lambda _b, x=x: (self.tv.get_buffer().set_text(x), self.envoyer())); f.append(bt)
        v.append(f); self.liste.append(v); self.vide = v

    def touche(self, _c, kv, _k, st):
        if kv in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and not st & Gdk.ModifierType.SHIFT_MASK: self.envoyer(); return True
        return False

    def bas(self):
        GLib.timeout_add(60, lambda: (self.sc.get_vadjustment().set_value(self.sc.get_vadjustment().get_upper()), False)[1])

    def ajouter(self, w):
        if self.vide: self.liste.remove(self.vide); self.vide = None
        self.liste.append(w); self.bas(); return w

    def bulle_moi(self, t):
        self.ajouter(label(t, "ag-moi", wrap=True, selectable=True, halign=Gtk.Align.END, largeur=40))

    def reponse(self, t):
        """Texte de l'assistant façon Claude : sans bulle, blocs de code à part avec un bouton Copier."""
        v = boite(True, 8)
        for i, part in enumerate(re.split(r"```[\w+#.-]*\n?", t)):
            if not part.strip(): continue
            if i % 2:
                c = boite(True, 4, "ag-code"); c.append(label(part.rstrip(), selectable=True, wrap=True))
                c.append(bouton("Copier", "copy", "plat", taille=12, rappel=lambda p=part: Gdk.Display.get_default().get_clipboard().set_text(p.rstrip())))
                v.append(c)
            else: v.append(label(markup(part.strip()), markup=True, wrap=True, selectable=True))
        self.ajouter(v)

    def ligne_outil(self, t):
        self.ajouter(label("▸ " + t, "ag-outil", wrap=True))

    def envoyer(self):
        buf = self.tv.get_buffer(); t = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False).strip()
        if not t or self.occupe: return
        if not self.pret():
            self.l_etat.set_text(self.attente() or "%s n'est pas encore prêt" % self.nom); return
        buf.set_text(""); self.bulle_moi(t); self.messages.append({"role": "user", "content": t})
        self.occupe = True; self.b_env.set_sensitive(False); self.l_etat.set_text(self.nom + " réfléchit…")
        threading.Thread(target=self.boucle, daemon=True).start()

    def boucle(self):
        try:
            for _ in range(16):                                  # au plus 16 allers-retours d'outils par demande
                m = appel(self.url, self.messages, self.modele)
                self.messages.append({k: v for k, v in m.items() if k in ("role", "content", "tool_calls")})
                if not m.get("tool_calls"):
                    GLib.idle_add(self.reponse, m.get("content") or "(pas de réponse)"); break
                if m.get("content"): GLib.idle_add(self.reponse, m["content"])
                for tc in m["tool_calls"]:
                    f = tc["function"]; o = PAR_NOM.get(f["name"])
                    try: args = json.loads(f.get("arguments") or "{}")
                    except ValueError: args = {}
                    if not o: res = "Outil inconnu : " + f["name"]
                    elif a_confirmer(o, args) and not self.toujours and not self.autoriser(resume(f["name"], args)):
                        res = "L'utilisateur a refusé cette action."
                    else:
                        GLib.idle_add(self.ligne_outil, resume(f["name"], args) if o[3] else "%s %s" % (f["name"], " ".join(str(v) for v in args.values())))
                        try: res = str(o[4](**args))
                        except Exception as e: res = "Erreur : %s" % e
                    self.messages.append({"role": "tool", "tool_call_id": tc.get("id", ""), "content": res[:8000]})
        except Exception as e:
            GLib.idle_add(self.reponse, "Je n'arrive pas à joindre %s : %s" % (self.nom, e))
        GLib.idle_add(self.fin)

    def fin(self):
        self.occupe = False; self.b_env.set_sensitive(True); self.l_etat.set_text(""); self.garder()

    def autoriser(self, texte):
        """Carte « Autoriser / Refuser » dans la conversation ; le fil de l'agent attend la réponse."""
        ev = threading.Event(); rep = {}
        def carte():
            c = boite(True, 8, "ag-carte"); c.append(label(self.nom + " veut :", "petit", "attenue")); c.append(label(texte, "gras", wrap=True, selectable=True))
            ck = Gtk.CheckButton(label="Ne plus demander dans cette conversation")
            r = boite(False, 6)
            def choix(ok):
                rep["ok"] = ok; self.toujours = ok and ck.get_active(); vider(r); r.append(label("Autorisé" if ok else "Refusé", "petit", "attenue")); ck.set_visible(False); ev.set()
            r.append(bouton("Autoriser", None, "pilule", rappel=lambda: choix(True))); r.append(bouton("Refuser", None, "fantome", rappel=lambda: choix(False)))
            c.append(ck); c.append(r); self.ajouter(c); self.l_etat.set_text("En attente de votre accord")
        GLib.idle_add(carte); ev.wait()
        GLib.idle_add(self.l_etat.set_text, self.nom + " travaille…")
        return rep.get("ok", False)
