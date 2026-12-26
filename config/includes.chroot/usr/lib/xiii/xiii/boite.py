# OS XIII — Boîte XIII : une seule boîte de réception pour les mails (Google, Outlook), WhatsApp et Teams, façon Libredesk.
# Étape 1 : l'interface, la réserve locale des conversations et la carte du mode Production.
# Étape 2 : chaque compte s'ouvre dans son client web officiel (Gmail, Outlook, WhatsApp Web, Teams), dans la Boîte, session gardée,
# comme un navigateur : connexion sur la page officielle du service, les règles de l'organisation s'appliquent telles quelles.
# Les non lus sont lus dans le titre de la page, comme les recettes de Ferdium (ferdium-recipes, MIT).
# Étape 3 : une seule liste. Les pages connectées sont lues sur place par /usr/share/xiii/boite-pages.js (aucune appli à faire valider) ; les mails
# reliés par « Comptes en ligne » ou par mot de passe d'application passent par courrier.py. La réponse part du même endroit.
# Étape 4 : plusieurs comptes par service, chacun avec sa session (« gmail », « gmail-2 »…) et son nom.
# Étape 5 : étiquettes, attribution à quelqu'un de l'équipe, rappels, conversation reliée à un projet, une seule notification pour plusieurs messages.
# Étape 6 (M6) : GUSTAVE propose une réponse, résume un fil, propose des étiquettes, et rappelle une fois par jour les messages laissés sans réponse. Il n'envoie jamais rien.
# Application développée par Matthieu Lamotte.
import os, re, sys, json, copy, time, fcntl, shutil, datetime, urllib.parse
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Gio
from . import aide, appli, courrier, systeme as S
from .ui import *
from .demande import Demande, panneau, ouvrir as ouvrir_panneau, bouton_gustave, logo

DOSSIER = os.path.expanduser("~/.local/share/xiii/boite")
RESERVE = DOSSIER + "/conversations.json"; COMPTEURS = DOSSIER + "/compteurs.json"; COMPTES = os.path.expanduser("~/.config/xiii/boite-comptes.json"); NOMS = os.path.expanduser("~/.config/xiii/boite-noms.json")
WEB = {"gmail": "https://mail.google.com/mail/u/0/", "outlook": "https://outlook.office.com/mail/",
       "whatsapp": "https://web.whatsapp.com/", "teams": "https://teams.microsoft.com/v2/"}
# domaines de connexion et des services : ils restent dans la Boîte ; les autres liens s'ouvrent dans le navigateur
CHEZ_SOI = ("google.com", "gstatic.com", "googleusercontent.com", "microsoftonline.com", "live.com", "microsoft.com", "office.com", "office365.com",
            "cloud.microsoft", "msauth.net", "msftauth.net", "sharepoint.com", "skype.com", "whatsapp.com", "whatsapp.net")
UA = "Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0"     # navigateur pris en charge par les quatre services
CANAUX = {"gmail": ("Gmail", "mail"), "outlook": ("Outlook", "mail-open"), "whatsapp": ("WhatsApp", "message-circle"), "teams": ("Teams", "users"), "mail": ("Mail", "at-sign")}
STATUTS = [("ouverte", "Ouverte"), ("attente", "En attente"), ("resolue", "Résolue")]
REPONSES = [("repondre", "Répondre", "", "reponse"), ("oui", "Dire oui", "oui, c'est d'accord", "reponse"), ("non", "Dire non", "désolé, ce n'est pas possible", "reponse"), ("delai", "Demander un délai", "j'ai besoin d'un peu de temps, je reviens vers vous bientôt", "reponse")]
TYPES = ["Bien reçu, je reviens vers vous dans la journée.", "Je vous envoie la feuille de service ce soir.",
         "Les rushes sont copiés et vérifiés, je vous partage le lien.", "Pouvez-vous me rappeler quand vous êtes disponible ?"]

def charger():
    if os.environ.get("XIII_DEMO"): return exemple()
    try: return json.load(open(RESERVE))
    except Exception: return []

def enregistrer(L):
    if os.environ.get("XIII_DEMO") or any(c.get("exemple") for c in L): return      # l'exemple n'est jamais écrit sur le disque
    from . import config
    config.ecrire_json(RESERVE, L, 0o600, ensure_ascii=False)

def lire_json(f, d):
    try: return json.load(open(f))
    except Exception: return d

def ecrire_json(f, v):
    os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(v, open(f + ".tmp", "w")); os.replace(f + ".tmp", f)

def comptes():
    return lire_json(COMPTES, [])

def canal_de(cle): return cle.split("-")[0]
def nom_compte(cle):
    """« Gmail » s'il n'y en a qu'un ; sinon son nom, ou « Gmail 2 »."""
    n = lire_json(NOMS, {}).get(cle); s = CANAUX[canal_de(cle)][0]
    return "%s · %s" % (s, n) if n else s + (" " + cle.split("-")[1] if "-" in cle else "")
def nommer(cle, nom):
    N = lire_json(NOMS, {}); N.pop(cle, None); N.update({cle: nom.strip()} if nom.strip() else {}); ecrire_json(NOMS, N)
def cle_neuve(canal):
    """« gmail », puis « gmail-2 »… : le premier garde son nom d'avant, sa session aussi."""
    L = comptes(); return next(k for k in [canal] + ["%s-%d" % (canal, i) for i in range(2, 99)] if k not in L)
def source(c): return c.get("compte") or c.get("web") or c["canal"]           # d'où vient une conversation : courrier relié, ou page connectée

def compteurs():
    """Non lus des comptes web, notés par la Boîte pendant qu'elle est ouverte (carte du tableau de bord)."""
    return {k: v for k, v in lire_json(COMPTEURS, {}).items() if k in comptes()}

def non_lus_titre(t):
    m = re.search(r"\((\d+)\)", t or "")         # « (3) WhatsApp », « Boîte de réception (12) - Gmail »
    return int(m.group(1)) if m else 0

def chez_soi(u):
    h = urllib.parse.urlparse(u).netloc.lower()
    return any(h == d or h.endswith("." + d) for d in CHEZ_SOI)

def non_lues(L=None):
    """Nombre de conversations non lues par compte."""
    n = {}
    for c in (charger() if L is None else L):
        if c.get("non_lu"): n[source(c)] = n.get(source(c), 0) + 1
    return n

def non_lus(L=None):
    """Non lus par service, tous comptes réunis (carte du tableau de bord, GUSTAVE)."""
    L = charger() if L is None else L; S_ = {source(c): c["canal"] for c in L}; R = {}
    for k, n in non_lus_comptes(L).items(): c = S_.get(k) or canal_de(k); R[c] = R.get(c, 0) + n
    return R
def non_lus_comptes(L):
    """Non lus par compte : le compteur de la page ou les conversations connues, sans compter deux fois."""
    a, b = non_lues(L), compteurs(); return {k: max(a.get(k, 0), b.get(k, 0)) for k in set(a) | set(b) if a.get(k) or b.get(k)}

# --- travail d'équipe
ETIQUETTES = ("Devis", "Planning", "Matériel", "Urgent")
def etiquettes(L): return sorted({e for c in L for e in c.get("etiquettes") or []}, key=str.lower)
def equipe(L, projet=""):
    """Les personnes à qui confier une conversation : les contacts du projet (Studio › Contacts, importés du CALL SHEETO), puis celles déjà choisies."""
    try:
        from .studio import Donnees
        E = [x.get("nom", "").strip() for x in Donnees(projet or None).lire("contacts", []) if x.get("categorie") != "Lieu"]
    except Exception as e: print("équipe :", e, file=sys.stderr); E = []
    return list(dict.fromkeys([x for x in E if x] + sorted({c["pour"] for c in L if c.get("pour")})))
def moments(n=None):
    """Choix de rappel : [(libellé, date et heure)]."""
    n = (n or datetime.datetime.now()).replace(second=0, microsecond=0); j = lambda d, h: (n + datetime.timedelta(d)).replace(hour=h, minute=0)
    return [("Dans une heure", n + datetime.timedelta(hours=1))] + ([("Ce soir à 18 h", j(0, 18))] if n.hour < 17 else []) + [("Demain à 9 h", j(1, 9))] + ([("Lundi à 9 h", j(7 - n.weekday(), 9))] if n.weekday() != 6 else []) + [("Dans une semaine", j(7, 9))]
def rappels_dus(L, n=None):
    """Rouvre les conversations dont l'heure est venue et les rend."""
    n = (n or datetime.datetime.now()).isoformat(); R = [c for c in L if c.get("rappel") and c["rappel"] <= n]
    for c in R: del c["rappel"]; c.update(statut="ouverte", non_lu=True)
    return R
def notifier(titre, texte): S.detacher(["notify-send", "-a", "Boîte de réception", "-i", "xiii-boite", titre, texte])
def dire_rappels(R):
    if R: notifier("Rappel : " + R[0]["contact"] if len(R) == 1 else "%d conversations à reprendre" % len(R), (R[0].get("sujet") or (R[0]["messages"][-1]["texte"] if R[0]["messages"] else ""))[:120] if len(R) == 1 else ", ".join(c["contact"] for c in R[:5]))
OUBLIS = DOSSIER + "/sans-reponse.json"
def dire_oublis(L, n=None):
    """Une fois par jour, à partir de 9 h : les conversations où quelqu'un attend depuis deux jours. Chacune n'est rappelée qu'une fois."""
    n = n or datetime.datetime.now(); d = lire_json(OUBLIS, {})
    if n.hour < 9 or d.get("jour") == n.date().isoformat() or d.get("non"): return []
    R = aide.sans_reponse(L, n); vus = d.get("dits") or []; N = [c for c in R if c["id"] + c["messages"][-1]["quand"] not in vus]
    ecrire_json(OUBLIS, dict(d, jour=n.date().isoformat(), dits=[c["id"] + c["messages"][-1]["quand"] for c in R]))
    if N: notifier("%s attend une réponse" % N[0]["contact"] if len(N) == 1 else "%d personnes attendent une réponse" % len(N), ", ".join(c["contact"] for c in N[:5]))
    return N
def oublis_a_dire():
    n = datetime.datetime.now(); d = lire_json(OUBLIS, {}); return n.hour >= 9 and not d.get("non") and d.get("jour") != n.date().isoformat()
def veiller():
    """Appelé chaque minute par la barre : les rappels arrivent même quand la Boîte est fermée."""
    try:
        if '"rappel"' not in open(RESERVE).read() and not oublis_a_dire(): return
    except OSError: return
    with open(DOSSIER + "/.ouverte", "w") as v:
        try: fcntl.flock(v, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: return                                        # la fenêtre est ouverte : elle s'en charge
        L = charger(); R = rappels_dus(L)
        if R: enregistrer(L); dire_rappels(R)
        dire_oublis(L)
def resume_nouveaux(N):
    """Une notification pour plusieurs messages : [(contact, texte)] → (titre, texte)."""
    if len(N) == 1: return N[0][0], re.sub(r"\s+", " ", N[0][1])[:140]
    q = list(dict.fromkeys(c for c, _t in N)); return "%d nouveaux messages" % len(N), ", ".join(q[:4]) + (" et %d autre%s" % (len(q) - 4, "s" if len(q) > 5 else "") if len(q) > 4 else "")
def documents_projet(nom):
    """Les documents du projet, du plus récent au plus ancien."""
    d = os.path.expanduser("~/XIII/%s/03_Documents" % nom)
    try: return sorted((e.path for e in os.scandir(d) if e.is_file() and not e.name.startswith(".") and not e.name.endswith((".json", ".xiii"))), key=os.path.getmtime, reverse=True)[:8]
    except OSError: return []

# --- ce que les pages disent, posé dans la liste commune
VOUS = re.compile(r"^(?:vous|you|moi|me) ?: ?", re.I)
def _pareil(a, b):
    a, b = (re.sub(r"[\s…]+", "", x).lower() for x in (a, b)); n = min(len(a), len(b), 60); return a == b or n > 12 and a[:n] == b[:n]
def poser_liste(L, cle, fils):
    """Met à jour les conversations d'un compte web d'après sa liste. La liste ne donne qu'un aperçu du dernier message : le reste vient à l'ouverture."""
    canal = canal_de(cle); P = {c["id"]: c for c in L}; ici = datetime.datetime.now().replace(microsecond=0)
    for i, f in enumerate(fils):
        k = "%s:%s" % (cle, f["cle"]); c = P.get(k); q = f.get("quand") or (ici - datetime.timedelta(seconds=i)).isoformat(); t = VOUS.sub("", f.get("texte") or "")
        x = {"de": "moi" if VOUS.match(f.get("texte") or "") else "eux", "texte": t or f.get("sujet") or "", "quand": q, "apercu": True}
        if not c: c = P[k] = {"id": k, "page": f["cle"], "web": cle, "canal": canal, "contact": f["contact"], "adresse": f.get("adresse", ""), "sujet": f.get("sujet", ""), "statut": "ouverte", "messages": [x]}; L.append(c)
        else:
            d = c["messages"][-1] if c["messages"] else None; c.update(contact=f["contact"], adresse=f.get("adresse") or c.get("adresse", ""), sujet=f.get("sujet") or c.get("sujet", ""))
            if x["texte"] and not (d and _pareil(d["texte"], x["texte"])):
                if d and d.get("apercu") and d["quand"][:16] == q[:16]: c["messages"][-1] = x
                else: c["messages"].append(dict(x, quand=max(q, d["quand"]) if d else q))
                if f.get("non_lu") and c["statut"] == "resolue": c["statut"] = "ouverte"        # un nouveau message rouvre la conversation
        c["non_lu"] = bool(f.get("non_lu")); c["double"] = bool(f.get("double")); c["messages"] = c["messages"][-60:]

def poser_fil(c, M):
    """Les vrais messages, lus dans la conversation ouverte, remplacent les aperçus."""
    if not M: return
    v = c["messages"][-1]["quand"] if c["messages"] else datetime.datetime.now().isoformat()
    N = [dict({k: m[k] for k in ("de", "nom", "texte") if m.get(k)}, quand=m.get("quand") or v) for m in M]; deb = min(m["quand"] for m in N)
    c["messages"] = ([m for m in c["messages"] if not m.get("apercu") and not m.get("attente") and m["quand"] < deb and not any(m["texte"] == n["texte"] for n in N)] + N)[-60:]

def exemple():
    h = datetime.datetime.now().replace(second=0, microsecond=0)
    def q(m): return (h - datetime.timedelta(minutes=m)).isoformat()
    def conv(i, canal, contact, adresse, sujet, msgs, non_lu=True, statut="ouverte"):
        return {"id": "ex%d" % i, "exemple": True, "canal": canal, "contact": contact, "adresse": adresse, "sujet": sujet, "statut": statut, "non_lu": non_lu,
                "messages": [{"de": d, "texte": t, "quand": q(m)} for d, t, m in msgs]}
    return [conv(1, "whatsapp", "Léa · Régie", "+33 6 12 34 56 78", "", [("eux", "On décale le PAT à 14h, la caméra 2 arrive en retard.", 4)]),
            conv(2, "gmail", "Production Lumen", "prod@lumen.fr", "Feuille de service — jour 3",
                 [("eux", "Bonjour, voici la feuille de service de demain. Pouvez-vous confirmer l'heure d'arrivée de l'équipe image ?", 38),
                  ("moi", "Bonjour, l'équipe image sera là à 7h30.", 30), ("eux", "Parfait, merci. Prévoyez aussi deux cartes CFexpress de plus.", 12)]),
            conv(3, "teams", "Hugo Martin", "hugo.martin@studio-b.fr", "", [("eux", "Tu peux m'envoyer le conducteur de ce soir ?", 55)]),
            conv(4, "outlook", "Location Caméras Paris", "contact@lcp.fr", "Devis FX6 + optiques",
                 [("eux", "Veuillez trouver ci-joint le devis pour la location du 6 au 9 janvier.", 180)], False, "attente"),
            conv(5, "gmail", "Mairie du 11e", "tournages@paris11.fr", "Autorisation de tournage",
                 [("eux", "Votre autorisation est accordée pour le 8 janvier, de 6h à 12h.", 1500), ("moi", "Merci beaucoup !", 1490)], False, "resolue")]

def heure(iso):
    try: t = datetime.datetime.fromisoformat(iso)
    except Exception: return ""
    n = datetime.datetime.now()
    return t.strftime("%H:%M") if t.date() == n.date() else ("hier" if (n.date() - t.date()).days == 1 else t.strftime("%d/%m"))

def jour_dit(iso):
    from .francais import dire_date
    try: return dire_date(iso).capitalize()
    except ValueError: return ""

def rappel_dit(iso): j = jour_dit(iso).lower(); return "%s %s" % ("" if j == "aujourd'hui" else j, iso[11:16]) if j else iso[11:16]
def initiales(t):
    m = [x for x in t.replace("·", " ").split() if x[:1].isalnum()]
    return ((m[0][:1] + (m[1][:1] if len(m) > 1 else "")) if m else "?").upper()

LECTEUR = "/usr/share/xiii/boite-pages.js"
CSS = """
.bt-liste, .bt-liste row { background: transparent; } .bt-liste row { padding: 0; background: transparent; }
.bt-ligne { padding: 10px 12px; border-radius: 12px; }
.bt-liste row:selected .bt-ligne { background: alpha(currentColor, .07); }
.bt-avatar { min-width: 36px; min-height: 36px; border-radius: 999px; background: alpha(currentColor, .08); font-weight: 600; }
.bt-pastille { font-size: 11px; padding: 1px 7px; border-radius: 999px; background: alpha(currentColor, .07); }
.bt-etiquette { font-size: 11px; padding: 1px 7px; border-radius: 999px; border: 1px solid alpha(currentColor, .2); }
menubutton.plat > button { background: none; border: none; box-shadow: none; }
menubutton.plat > button:hover { background: alpha(currentColor, .07); }
.bt-point { min-width: 8px; min-height: 8px; border-radius: 999px; background: @accent_bg_color; }
.bt-bulle { padding: 10px 14px; border-radius: 16px; background: alpha(currentColor, .06); }
.bt-bulle.moi { background: @accent_bg_color; color: @accent_fg_color; }
.bt-bulle.moi label { color: @accent_fg_color; }
.bt-saisie { border-radius: 16px; border: 1px solid alpha(currentColor, .14); padding: 8px; }
.bt-alerte { padding: 8px 10px; border-radius: 12px; background: alpha(currentColor, .06); }
.bt-saisie textview, .bt-saisie textview text { background: transparent; }
"""

class Boite(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="fr.xiii.Boite", flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.L = []; self.filtre = "toutes"; self.cherche = ""; self.choisie = None
        self.badges = {}; self.par_cle = {}; self.connues = None; self.a_dire = []; self.minuterie = 0; self.vues = {}; self.nb = {}
        self.etats = {}; self.releves = {}; self.courriers = []; self.occupe = set(); self.en_page = None; self.erreur = None
        self.ouvrir_compte = sys.argv[sys.argv.index("--compte") + 1] if "--compte" in sys.argv[:-1] else None

    def do_activate(self):
        if getattr(self, "w", None): self.w.present(); return
        appli.preparer(CSS); self.L = charger()
        os.makedirs(DOSSIER, exist_ok=True); self.verrou = open(DOSSIER + "/.ouverte", "w")
        try: fcntl.flock(self.verrou, fcntl.LOCK_EX | fcntl.LOCK_NB)      # tant que la fenêtre est ouverte, c'est elle qui relève (voir courrier.tout_relever)
        except OSError: pass
        self.w = Gtk.ApplicationWindow(application=self, title="Boîte de réception", default_width=1180, default_height=760); self.w.add_css_class("parametres")
        V = self.volet = appli.Volet("Boîte de réception", "Mails, WhatsApp et Teams au même endroit")
        for cle, ic, nom, sec in (("toutes", "inbox", "Toutes", None), ("non_lues", "mail-warning", "Non lues", None), ("oubliees", "message-circle-question", "Sans réponse", None), ("attente", "clock", "En attente", None),
                                  ("resolue", "circle-check", "Résolues", None)): V.ajouter(cle, ic, nom, rappel=lambda c=cle: self.filtrer(c), section=sec)
        self.b_plus = boite(True, 2); V.liste.append(self.b_plus); V.rappels["comptes"] = self.page_comptes
        V.pied.prepend(bouton("Gérer les comptes", "plus", "fantome", rappel=lambda: V.aller("comptes")))
        V.pile.add_named(self.principal(), "boite"); self.w.set_child(V.racine)
        V.racine.remove(V.pile); self.toile = Gtk.Overlay(child=V.pile); V.racine.append(self.toile)      # les pages web vivent par-dessus, transparentes : une page masquée ne dessine plus sa liste
        self.menu_comptes(); V.aller("toutes")
        for k in comptes(): self.vue_web(k)
        if not os.environ.get("XIII_DEMO"): self.lire_courriers(); GLib.timeout_add_seconds(180, lambda: (self.lire_courriers(), True)[1]); GLib.timeout_add_seconds(60, self.tour_pages); self.rappeler(); GLib.timeout_add_seconds(30, lambda: (self.rappeler(), True)[1])
        if self.ouvrir_compte in V.rappels: V.aller(self.ouvrir_compte)          # xiii-boite --compte whatsapp
        if os.environ.get("XIII_DEMO"): self.liste.select_row(self.liste.get_row_at_index(1))     # aperçu : une conversation ouverte
        k = Gtk.EventControllerKey(); k.connect("key-pressed", self.touche); self.w.add_controller(k)
        self.w.present()

    # --- colonnes ---
    def principal(self):
        p = Gtk.Paned(position=360, shrink_start_child=False, shrink_end_child=False, resize_start_child=False)
        g = boite(True, 8, margin_top=14, margin_start=12, margin_end=8, margin_bottom=8)
        self.e_cherche = Gtk.SearchEntry(placeholder_text="Rechercher un contact, un sujet…"); self.e_cherche.connect("search-changed", lambda e: (setattr(self, "cherche", e.get_text().lower()), self.remplir()))
        self.e_cherche.set_hexpand(True); h = boite(False, 6); h.append(self.e_cherche); h.append(bouton_gustave(self.trier, "", "Proposer des étiquettes avec GUSTAVE")); g.append(h); self.alertes = boite(True, 6); g.append(self.alertes)
        self.liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE); self.liste.add_css_class("bt-liste"); self.liste.connect("row-selected", self.ouvrir)
        sc = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER); sc.set_child(self.liste); g.append(sc)
        p.set_start_child(g)
        self.fil = boite(True, 0, hexpand=True); p.set_end_child(self.fil)
        return p

    def menu_comptes(self):
        """Le bas du volet : une ligne par compte, puis les étiquettes et les personnes qui ont des conversations."""
        V = self.volet; L = [] if any(c.get("exemple") for c in self.L) and not os.environ.get("XIII_DEMO") else self.L; T = []
        for canal, (nom, ic) in CANAUX.items():
            K_ = [(k, nom_compte(k)) for k in comptes() if canal_de(k) == canal]; I = self.courrier_de(canal)
            T += [(k, ic, n) for k, n in K_] + [(c["id"], ic, c["adresse"] if canal == "mail" or K_ or len(I) > 1 else nom) for c in I] + ([(canal, ic, "Autre adresse" if canal == "mail" else nom)] if not K_ and not I else [])
        T = [("compte", *x) for x in T] + [("etiquette", "e:" + e, "tag", e) for e in etiquettes(L)] + [("pour", "p:" + p, "user", p) for p in sorted({c["pour"] for c in L if c.get("pour") and c["statut"] != "resolue"})]
        if T == self.menu: return
        actif = next((k for k, b in V.boutons.items() if b.has_css_class("actif")), None); self.menu = T; vider(self.b_plus)
        for k in self.badges: V.boutons.pop(k, None); V.rappels.pop(k, None)
        self.badges = {}; liste, V.liste = V.liste, self.b_plus; avant = None
        for sorte, cle, ic, nom in T:
            b = V.ajouter(cle, ic, nom, rappel=(lambda c=cle: self.page_compte(c)) if sorte == "compte" else (lambda c=cle: self.filtrer(c)), section={"compte": "Comptes", "etiquette": "Étiquettes", "pour": "Confiées à"}[sorte] if sorte != avant else None); avant = sorte
            l = label("", "petit", "attenue"); b.get_child().append(l); self.badges[cle] = l
        V.liste = liste
        if actif in V.boutons: V.boutons[actif].add_css_class("actif")
    menu = None

    def page_comptes(self):
        """Tous les comptes au même endroit : les nommer, les retirer, en ajouter un autre du même service."""
        self.montrer(None); V = self.volet; a = V.pile.get_child_by_name("comptes")
        if a: V.pile.remove(a)
        sc, v = appli.page("Comptes", "Plusieurs comptes par service, chacun avec sa propre session.")
        c = boite(True, 0, "carte-liste"); v.append(c)
        for k, ic, nom, web in [(k, CANAUX[canal_de(k)][1], CANAUX[canal_de(k)][0], True) for k in comptes()] + [(x["id"], CANAUX[x["canal"]][1], x["adresse"], False) for x in self.courriers]:
            h = boite(False, 12, margin_top=8, margin_bottom=8, margin_start=4, margin_end=4); h.append(ico(ic, 18, "d")); h.append(label(nom, "gras", hexpand=True, ellipsize=True)); goa = k.startswith("goa:")
            if web:
                e = Gtk.Entry(text=lire_json(NOMS, {}).get(k, ""), placeholder_text="Nom, ex. Pro", width_chars=16); e.update_property([Gtk.AccessibleProperty.LABEL], ["Nom du compte " + nom_compte(k)])
                e.connect("changed", lambda e, k=k: (nommer(k, e.get_text()), self.menu_comptes())); h.append(e); h.append(bouton("Ouvrir", None, "plat", rappel=lambda k=k: V.aller(k)))
            if goa: h.append(bouton("Comptes en ligne", None, "plat", rappel=lambda: S.detacher(["gnome-online-accounts-gtk"])))
            else:
                b = bouton("Retirer", "x", "plat"); b.connect("clicked", lambda b, k=k, w=web: self.retirer(k, w) if getattr(b, "sur", False) else (setattr(b, "sur", True), b.set_label("Retirer et effacer d'ici ?"))); h.append(b)
            c.append(h); c.append(Gtk.Separator())
        if not c.get_first_child(): c.append(label("Aucun compte pour l'instant.", "attenue"))
        h = boite(False, 12, margin_top=12); x = boite(True, 0, hexpand=True); x.append(label("Messages sans réponse", "gras")); x.append(label("Une notification par jour au plus, quand quelqu'un attend depuis deux jours.", "petit", "attenue", wrap=True)); h.append(x)
        h.append(interrupteur(not lire_json(OUBLIS, {}).get("non"), lambda oui: ecrire_json(OUBLIS, dict(lire_json(OUBLIS, {}), non=not oui)))); v.append(h)
        v.append(label("Ajouter", "section", margin_top=12)); f = boite(False, 8); v.append(f)
        for k, (nom, ic) in CANAUX.items(): f.append(bouton("Autre adresse" if k == "mail" else nom, ic, "fantome", rappel=lambda k=k: self.accueillir(k)))
        V.pile.add_named(sc, "comptes")

    def accueillir(self, canal):
        a = self.volet.pile.get_child_by_name("accueil")
        if a: self.volet.pile.remove(a)
        self.volet.pile.add_named(self.accueil_compte(canal), "accueil"); self.volet.pile.set_visible_child_name("accueil")

    def retirer(self, k, web):
        """Efface la session et les conversations d'ici ; rien ne change chez le service."""
        if web:
            ecrire_json(COMPTES, [x for x in comptes() if x != k]); nommer(k, ""); v = self.vues.pop(k, None); self.etats.pop(k, None); self.nb.pop(k, None)
            if self.releves.get(k): GLib.source_remove(self.releves.pop(k))
            if v: self.toile.remove_overlay(v)
            GLib.timeout_add_seconds(2, lambda: (shutil.rmtree(os.path.join(DOSSIER, "web", k), ignore_errors=True), False)[1])     # le temps que WebKit lâche ses fichiers
        else: courrier.retirer(k); self.courriers = [c for c in self.courriers if c["id"] != k]
        self.L[:] = [c for c in self.L if source(c) != k]; enregistrer(self.L); self.dire_etats(); self.menu_comptes(); self.remplir(); self.page_comptes(); self.volet.pile.set_visible_child_name("comptes")

    def filtrer(self, cle):
        self.montrer(None); self.filtre = cle; self.volet.pile.set_visible_child_name("boite"); self.remplir()

    # --- comptes : client web officiel dans la Boîte, ou courrier relié ---
    def courrier_de(self, canal): return [c for c in self.courriers if c["canal"] == canal]

    def page_compte(self, cle):
        if cle in comptes(): self.vue_web(cle); self.montrer(cle); return
        self.montrer(None)
        if any(c["id"] == cle for c in self.courriers): self.filtrer(cle); return
        self.accueillir(cle)

    def montrer(self, cle):
        """Met une page web au premier plan (None : aucune). Les autres restent dessinées mais transparentes, pour que leur liste se tienne à jour."""
        if self.en_page and self.en_page != cle and self.en_page in self.vues: self.bientot(self.en_page, 1)       # on quitte la page : sa liste rejoint la Boîte tout de suite
        self.en_page = cle
        for k, v in self.vues.items(): v.set_opacity(1 if k == cle else 0); v.set_can_target(k == cle); v.set_can_focus(k == cle)
        if cle: self.vues[cle].grab_focus()
        self.volet.pile.set_sensitive(not cle)

    def accueil_compte(self, cle):
        nom, ic = CANAUX[cle]
        v = boite(True, 12, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER, margin_start=24, margin_end=24)
        def dit(x, *c): v.append(label(x, *(c or ("attenue",)), xalign=.5, wrap=True, largeur=52))
        v.append(ico(ic, 40, "d")); v.append(label("Ajouter une autre adresse" if cle == "mail" else "Se connecter à " + nom, "page-titre", xalign=.5))
        if cle == "mail": self.formulaire(v); return v
        dit("La page de connexion officielle de %s s'ouvre ici. Votre mot de passe va directement au service : la Boîte ne le voit pas "
            "et garde seulement la session ouverte, comme un navigateur. Vos conversations rejoignent ensuite la liste commune." % nom)
        if cle == "whatsapp": dit("Sur votre téléphone : WhatsApp › Appareils connectés › Connecter un appareil, puis scannez le code.", "petit", "attenue")
        if cle in ("outlook", "teams"): dit("Compte pro ou perso. Si votre entreprise limite l'accès aux appareils qu'elle gère, la page de Microsoft vous le dira.", "petit", "attenue")
        e = Gtk.Entry(placeholder_text="Nom du compte, ex. Pro (facultatif)", halign=Gtk.Align.CENTER, width_chars=30); e.update_property([Gtk.AccessibleProperty.LABEL], ["Nom du compte"])
        if any(canal_de(k) == cle for k in comptes()): v.append(e)
        v.append(bouton("Se connecter", "log-in", "pilule", rappel=lambda: self.connecter(cle, e.get_text())))
        if cle in ("gmail", "outlook") and courrier.goa_possible():
            v.append(Gtk.Separator(margin_top=8, margin_bottom=8))
            dit("%s ? Passez par votre navigateur : les mails arrivent en entier, sans garder la page ouverte. "
                "%s affichera « GNOME », le composant de Linux qui garde la connexion." % (("Google refuse la page ci-dessus", "Google") if cle == "gmail" else ("Un Outlook ou Hotmail personnel", "Microsoft")), "petit", "attenue")
            v.append(bouton("Relier par le navigateur", "globe", "fantome", rappel=self.relier))
        return v

    def relier(self):
        """Comptes en ligne de Linux : on ouvre leur fenêtre, puis on guette l'arrivée du compte."""
        S.detacher(["gnome-online-accounts-gtk"]); avant = {c["id"] for c in self.courriers}; n = [0]
        def guetter():
            n[0] += 1
            if {c["id"] for c in courrier.comptes()} - avant: self.lire_courriers(); self.volet.aller("toutes"); return False
            return n[0] < 100
        GLib.timeout_add_seconds(3, guetter)

    def formulaire(self, v):
        for c in self.courriers:
            if c["canal"] != "mail" and c.get("goa"): continue
            h = boite(False, 8); h.append(label(c["adresse"], "gras", hexpand=True))
            h.append(bouton("Retirer", "x", "plat", rappel=lambda c=c: (courrier.retirer(c["id"]), self.lire_courriers(), self.volet.aller("toutes"))) if not c.get("goa") else label("Compte en ligne", "petit", "attenue")); v.append(h)
        v.append(label("Orange, Free, SFR, iCloud, Yahoo, OVH… Google, Apple et Yahoo demandent un mot de passe d'application, à créer dans la sécurité du compte.", "attenue", xalign=.5, wrap=True, largeur=52))
        def champ(nom, mdp=False):
            e = Gtk.PasswordEntry(show_peek_icon=True) if mdp else Gtk.Entry(); e.update_property([Gtk.AccessibleProperty.LABEL], [nom]); e.set_size_request(360, -1)
            v.append(label(nom, "petit", "gras")); v.append(e); return e
        a, m = champ("Adresse"), champ("Mot de passe", True); x = Gtk.Expander(label="Serveurs, si la connexion échoue"); w = boite(True, 6, margin_top=6); x.set_child(w); v.append(x)
        i, s = Gtk.Entry(placeholder_text="Réception (IMAP), ex. imap.exemple.fr"), Gtk.Entry(placeholder_text="Envoi (SMTP), ex. smtp.exemple.fr"); w.append(i); w.append(s)
        dit = label("", "petit", xalign=.5, wrap=True, largeur=52)
        def fini(r):
            if isinstance(r, Exception): b.set_sensitive(True); dit.set_text(str(r)); return
            self.lire_courriers(); self.volet.aller("toutes")
        def aller():
            if "@" not in a.get_text() or not m.get_text(): dit.set_text("Il faut l'adresse et le mot de passe."); return
            b.set_sensitive(False); dit.set_text("Essai de la connexion…"); S.en_fond(lambda: courrier.ajouter(a.get_text().strip(), m.get_text(), i.get_text().strip(), s.get_text().strip()), fini)
        b = bouton("Ajouter", "plus", "pilule", rappel=aller); b.set_halign(Gtk.Align.CENTER); m.connect("activate", lambda _e: aller()); v.append(b); v.append(dit)

    def connecter(self, canal, nom=""):
        cle = cle_neuve(canal); ecrire_json(COMPTES, comptes() + [cle]); nommer(cle, nom); self.menu_comptes(); self.vue_web(cle); self.volet.aller(cle)

    def vue_web(self, cle):
        if cle in self.vues: return
        gi.require_version("WebKit", "6.0"); from gi.repository import WebKit
        base = os.path.join(DOSSIER, "web", cle)
        sess = WebKit.NetworkSession.new(base + "/donnees", base + "/cache")
        sess.get_cookie_manager().set_persistent_storage(base + "/cookies.sqlite", WebKit.CookiePersistentStorage.SQLITE)
        ucm = WebKit.UserContentManager(); ucm.add_script(WebKit.UserScript.new_for_world(open(LECTEUR, encoding="utf-8").read(), WebKit.UserContentInjectedFrames.TOP_FRAME, WebKit.UserScriptInjectionTime.END, "xiii", None, None))
        v = WebKit.WebView(network_session=sess, user_content_manager=ucm, vexpand=True, hexpand=True); st = v.get_settings()
        st.set_user_agent(UA); st.set_enable_developer_extras(False); st.set_javascript_can_open_windows_automatically(True)
        for p in ("enable-media-stream", "enable-webrtc"):          # appels Teams et WhatsApp
            try: st.set_property(p, True)
            except Exception: pass
        v.connect("notify::title", lambda w, _p: self.compter(cle, w.get_title()))
        def politique(_v, dec, typ):
            if typ in (WebKit.PolicyDecisionType.NAVIGATION_ACTION, WebKit.PolicyDecisionType.NEW_WINDOW_ACTION):
                u = dec.get_navigation_action().get_request().get_uri() or ""
                if u.startswith("http") and not chez_soi(u):
                    Gtk.UriLauncher.new(u).launch(self.w, None, None, None); dec.ignore(); return True
                if typ == WebKit.PolicyDecisionType.NEW_WINDOW_ACTION: v.load_uri(u); dec.ignore(); return True
            return False
        v.connect("decide-policy", politique)
        # notifications du service autorisées ; caméra et micro seulement pour les appels, demandés par la page officielle
        v.connect("permission-request", lambda _v, req: (req.allow(), True)[1] if isinstance(req, (WebKit.NotificationPermissionRequest, WebKit.UserMediaPermissionRequest)) else False)
        v.connect("show-notification", lambda _v, _n: True)                # une seule notification, celle de la Boîte
        v.connect("load-changed", lambda _v, e: self.bientot(cle, 4) if e == WebKit.LoadEvent.FINISHED else None)
        v.set_opacity(0); v.set_can_target(False); v.set_can_focus(False); self.vues[cle] = v; self.toile.add_overlay(v); v.load_uri(WEB[canal_de(cle)])

    def compter(self, cle, titre):
        n = non_lus_titre(titre); neuf = n > self.nb.get(cle, 0); self.nb[cle] = n
        if neuf: self.bientot(cle, 2)
        try: ecrire_json(COMPTEURS, {**lire_json(COMPTEURS, {}), cle: n})
        except OSError: pass
        if cle in self.badges: self.badges[cle].set_text(str(non_lus_comptes(self.L).get(cle) or ""))

    # --- lecture des pages ---
    def demander(self, cle, fonction, args, rappel):
        """Appelle xiii.<fonction>(…) dans la page et rend sa réponse à rappel(dict)."""
        from gi.repository import WebKit
        v = self.vues.get(cle)
        if v is None: rappel({"etat": "charge"}); return
        def fini(w, res):
            try: x = json.loads(w.call_async_javascript_function_finish(res).to_string())
            except (GLib.Error, ValueError, AttributeError) as e: x = {"etat": "charge", "erreur": str(e)}
            rappel(x if isinstance(x, dict) else {"etat": "charge"})
        code = "if (!window.xiii) return JSON.stringify({etat: 'charge'}); return JSON.stringify(await xiii[f](...JSON.parse(a)));"
        v.call_async_javascript_function(code, -1, GLib.Variant("a{sv}", {"f": GLib.Variant("s", fonction), "a": GLib.Variant("s", json.dumps(args))}), "xiii", None, None, fini)

    def bientot(self, cle, s):
        if self.releves.get(cle): GLib.source_remove(self.releves[cle])
        def go(): self.releves[cle] = 0; self.relever(cle); return False
        self.releves[cle] = GLib.timeout_add_seconds(s, go)

    def tour_pages(self):
        for i, k in enumerate(self.vues): self.bientot(k, 1 + 3 * i)     # l'une après l'autre : un vieux PC ne les lit pas toutes en même temps
        return True

    def relever(self, cle):
        """Lit la liste d'une page, sans y toucher. Une page que la personne est en train d'utiliser est laissée tranquille si elle n'est pas sur sa liste."""
        if cle in self.occupe or cle == self.en_page and canal_de(cle) == "gmail": return
        def recu(r):
            if cle not in self.vues: return                             # compte retiré entre-temps
            e = r.get("etat"); n = self.essais.get(cle, 0) + 1 if e in ("charge", "illisible") else 0; self.essais[cle] = n
            if e == "ok" and cle not in self.occupe: poser_liste(self.L, cle, r.get("fils") or []); self.nouveaux(cle); enregistrer(self.L); self.remplir()
            if e in ("charge", "illisible") and n < 12: self.bientot(cle, 5); e = "charge"         # une minute pour se charger avant d'en parler
            if self.etats.get(cle) != e: self.etats[cle] = e; self.dire_etats()
        self.demander(cle, "lister", [], recu)
    essais = {}

    def dire_etats(self):
        vider(self.alertes)
        for k, e in self.etats.items():
            if e not in ("connexion", "illisible", "coupe"): continue
            nom = nom_compte(k) if canal_de(k) in CANAUX else k; h = boite(False, 8, "bt-alerte"); h.append(ico("triangle-alert", 14, "d"))
            h.append(label({"connexion": "%s attend votre connexion", "illisible": "%s a changé sa page, la liste ne se remplit plus", "coupe": "%s ne répond pas"}[e] % nom, "petit", hexpand=True, wrap=True))
            if e == "illisible": h.append(bouton(None, "copy", "plat", taille=13, tip="Copier de quoi réparer (sans aucun message)", rappel=lambda k=k: self.diagnostic(k)))
            if k in self.vues: h.append(bouton("Ouvrir", None, "plat", rappel=lambda k=k: self.volet.aller(k)))
            self.alertes.append(h)

    def diagnostic(self, cle):
        from gi.repository import WebKit
        def fini(w, res):
            try: Gdk.Display.get_default().get_clipboard().set_text(w.call_async_javascript_function_finish(res).to_string())
            except GLib.Error as e: print("diagnostic :", e.message)
        self.vues[cle].call_async_javascript_function("return xiii.diagnostic();", -1, None, "xiii", None, None, fini)

    # --- courrier relié (IMAP) ---
    def lire_courriers(self):
        if "imap" in self.occupe: return
        self.occupe.add("imap"); C = [copy.deepcopy(c) for c in self.L if c.get("compte")]
        def fond():
            R = []; E = {}
            for c in courrier.comptes():
                R.append(c); N = [x for x in C if x["compte"] == c["id"]]
                try: courrier.relever(c, N); E[c["adresse"]] = ("ok", N)
                except Exception as e: print("courrier %s :" % c["canal"], e, file=sys.stderr); E[c["adresse"]] = ("connexion" if c.get("attention") else "coupe", [])
            return R, E
        def fini(r):
            self.occupe.discard("imap")
            if isinstance(r, Exception): print("courrier :", r, file=sys.stderr); return
            self.courriers, E = r; P = {c["id"]: c for c in self.L}
            for a, (e, N) in E.items():
                self.etats[a] = e
                for n in N:
                    c = P.get(n["id"])
                    if c is None: self.L.append(n)
                    elif len(n["messages"]) != len(c["messages"]) or n["non_lu"] != c.get("non_lu"):
                        c.update(messages=sorted(n["messages"] + [m for m in c["messages"] if not any(m.get("mid") == y.get("mid") for y in n["messages"])], key=lambda m: m["quand"]), non_lu=n["non_lu"] and c is not self.choisie, statut=n["statut"] if n["non_lu"] else c["statut"])
            for a in [a for a in self.etats if "@" in a and a not in E]: del self.etats[a]
            ici = {c["id"] for c in self.courriers}; self.L[:] = [c for c in self.L if not c.get("compte") or c["compte"] in ici]        # compte retiré : ses conversations partent avec lui
            self.nouveaux("courrier"); enregistrer(self.L); self.dire_etats(); self.menu_comptes(); self.remplir()
        S.en_fond(fond, fini)

    # --- prévenir ---
    def nouveaux(self, cle):
        """Garde ce qui vient d'arriver ; quinze secondes plus tard, une seule notification pour tout. La première lecture d'un compte ne prévient pas."""
        ici = {c["id"]: (c, c["messages"][-1]) for c in self.L if c["messages"] and (bool(c.get("compte")) if cle == "courrier" else source(c) == cle)}; vus = self.par_cle.get(cle); self.par_cle[cle] = {i: (m["quand"], m["texte"]) for i, (_c, m) in ici.items()}
        if vus is None: return
        N = [(c["contact"], m["texte"]) for i, (c, m) in ici.items() if c.get("non_lu") and m["de"] == "eux" and (i not in vus or vus[i][1] != m["texte"] and m["quand"] >= vus[i][0]) and not (self.w.is_active() and c is self.choisie)]
        self.a_dire += N
        if self.a_dire and not self.minuterie: self.minuterie = GLib.timeout_add_seconds(self.ATTENTE, self.prevenir)
    ATTENTE = 15
    def prevenir(self):
        N, self.a_dire, self.minuterie = self.a_dire, [], 0
        if N: notifier(*resume_nouveaux(N))
        return False
    def rappeler(self):
        R = rappels_dus(self.L)
        if R: enregistrer(self.L); dire_rappels(R); self.remplir()
        if oublis_a_dire(): dire_oublis(self.L)


    def visibles(self):
        f, q = self.filtre, self.cherche; O = aide.sans_reponse(self.L) if f == "oubliees" else []
        L = [c for c in self.L if (f == "toutes" and c["statut"] != "resolue") or (f == "non_lues" and c.get("non_lu")) or c["statut"] == f or any(c is o for o in O) or source(c) == f or f == "p:" + (c.get("pour") or " ") and c["statut"] != "resolue" or f[:2] == "e:" and f[2:] in (c.get("etiquettes") or [])]
        if q: L = [c for c in L if q in (c["contact"] + " " + c.get("sujet", "") + " " + c["adresse"] + " " + " ".join([c.get("pour") or "", c.get("projet") or ""] + (c.get("etiquettes") or [])) + " " + " ".join(m["texte"] for m in c["messages"])).lower()]
        return sorted(L, key=lambda c: c["messages"][-1]["quand"] if c["messages"] else "", reverse=True)

    def remplir(self):
        vider(self.liste); L = self.visibles(); n = {} if any(c.get("exemple") for c in self.L) else non_lus_comptes(self.L); self.menu_comptes()
        n.update({k: sum(k == "p:" + (c.get("pour") or " ") or k[2:] in (c.get("etiquettes") or []) and k[0] == "e" for c in L_) for L_ in [[c for c in self.L if c["statut"] != "resolue"]] for k in self.badges if k[1:2] == ":" and k[0] in "ep"})
        for k, l in self.badges.items(): l.set_text(str(n.get(k) or ""))
        for c in L:
            r = Gtk.ListBoxRow(); r.conv = c; r.set_child(self.ligne(c)); self.liste.append(r)
            if self.choisie and c["id"] == self.choisie["id"]: self.garde = True; self.liste.select_row(r); self.garde = False
        if not L: self.liste.set_placeholder(self.vide())
        if not self.choisie or self.choisie not in L: self.afficher(None)
        elif self.signe(self.choisie) != self.vu: self.messages(self.choisie)
    garde = False; vu = None
    def signe(self, c): return [(m["texte"], m.get("attente")) for m in c["messages"]]

    def ligne(self, c):
        nom, ic = CANAUX[c["canal"]]; der = c["messages"][-1] if c["messages"] else {"texte": "", "quand": ""}
        h = boite(False, 10, "bt-ligne"); a = label(initiales(c["contact"]), "bt-avatar", xalign=.5, valign=Gtk.Align.START); h.append(a)
        v = boite(True, 2, hexpand=True); h.append(v)
        l1 = boite(False, 6); l1.append(label(c["contact"], *(["gras"] if c.get("non_lu") else []), hexpand=True, ellipsize=True)); l1.append(label(heure(der["quand"]), "petit", "attenue")); v.append(l1)
        if c.get("sujet"): v.append(label(c["sujet"], "petit", ellipsize=True))
        l3 = boite(False, 6); l3.append(label(("Vous : " if der.get("de") == "moi" else "") + re.sub(r"\s+", " ", der["texte"]), "petit", "attenue", hexpand=True, ellipsize=True))
        if c.get("non_lu"): l3.append(Gtk.Box(css_classes=["bt-point"], valign=Gtk.Align.CENTER))
        v.append(l3)
        w = c.get("web") or c["canal"]; nom = nom_compte(w) if w in comptes() else nom; l4 = boite(False, 4); v.append(l4)
        p = boite(False, 4, "bt-pastille"); p.append(ico(ic, 12, "d")); l4.append(p); p.set_tooltip_text(nom); plus = c.get("rappel") or c.get("pour") or c.get("projet") or c.get("etiquettes")
        if not plus or " · " in nom: p.append(label(nom.split(" · ")[-1] if plus else nom, "petit"))         # la place va d'abord au suivi, l'icône dit le service
        for i, t in ([("alarm-clock", rappel_dit(c["rappel"]))] if c.get("rappel") else []) + ([("user", c["pour"])] if c.get("pour") else []) + ([("folder", c["projet"])] if c.get("projet") else []) + [("tag", e) for e in (c.get("etiquettes") or [])[:2]]:
            p = boite(False, 4, "bt-etiquette"); p.append(ico(i, 11, "d")); p.append(label(t if len(t) < 13 else t[:12].rstrip() + "…", "petit")); p.set_tooltip_text(t); l4.append(p)
        return h

    def vide(self):
        v = boite(True, 10, margin_top=40, margin_start=16, margin_end=16, halign=Gtk.Align.CENTER)
        v.append(ico("inbox", 32, "d")); v.append(label("Rien ici", "gras", xalign=.5))
        if comptes() and not self.L:
            v.append(label("Les conversations arrivent dès que la page du compte est chargée.", "petit", "attenue", xalign=.5, wrap=True, largeur=32))
            for k in comptes():
                v.append(bouton("%s%s" % (nom_compte(k), " · %d non lus" % self.nb[k] if self.nb.get(k) else ""), CANAUX[canal_de(k)][1], "fantome", rappel=lambda k=k: self.volet.aller(k)))
        elif not self.L:
            v.append(label("Aucun compte n'est encore connecté. Les mails, WhatsApp et Teams arriveront ici.", "petit", "attenue", xalign=.5, wrap=True, largeur=32))
            v.append(bouton("Voir un exemple", None, "fantome", rappel=lambda: (setattr(self, "L", exemple()), self.remplir())))
        return v

    # --- conversation ---
    def ouvrir(self, _lb, r):
        if r is None or self.garde: return
        c = r.conv; nl = c.get("non_lu")
        if nl: c["non_lu"] = False; enregistrer(self.L); GLib.idle_add(lambda: (self.rafraichir_ligne(r), False)[1])
        self.erreur = None; self.afficher(c)
        if c.get("page") and source(c) in self.vues: self.lire_fil(c)
        elif c.get("compte") and nl: self.marquer(c, True)

    def lire_fil(self, c):
        """Ouvre la conversation dans la page du service, ce qui la marque lue là-bas aussi, et en rapporte les messages."""
        k = source(c)
        if k in self.occupe: self.apres = c; return
        self.occupe.add(k); self.l_etat.set_text("Lecture de la conversation…")
        def recu(r):
            self.occupe.discard(k)
            if r.get("etat") == "ok": poser_fil(c, r.get("messages")); enregistrer(self.L)
            suite, self.apres = self.apres, None
            if c is self.choisie: self.l_etat.set_text("" if r.get("etat") == "ok" else "Seul l'aperçu est disponible. Ouvrez la page pour lire la suite."); self.messages(c)
            if suite and suite is self.choisie: self.lire_fil(suite)
        self.demander(k, "ouvrir", [c["page"], c["contact"]], recu)
    apres = None

    def marquer(self, c, oui):
        a = next((x for x in self.courriers if x["id"] == c.get("compte")), None); f = copy.deepcopy(c)
        if a: S.en_fond(lambda: courrier.lu(a, f, oui), lambda r: print("courrier :", r, file=sys.stderr) if isinstance(r, Exception) else None)

    def rafraichir_ligne(self, r):
        r.set_child(self.ligne(r.conv))

    def afficher(self, c):
        self.choisie = c; vider(self.fil)
        if c is None:
            v = boite(True, 8, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER, vexpand=True)
            v.append(ico("messages-square", 40, "d")); v.append(label("Choisissez une conversation", "attenue", xalign=.5)); self.fil.append(v); return
        nom, ic = CANAUX[c["canal"]]
        t = boite(False, 10, margin_top=14, margin_start=20, margin_end=16, margin_bottom=10)
        tv = boite(True, 0, hexpand=True); tv.append(label(c.get("sujet") or c["contact"], "titre-astoria", ellipsize=True))
        tv.append(label(" · ".join(x for x in (c["contact"] if c.get("sujet") else "", nom, c["adresse"]) if x), "petit", "attenue", ellipsize=True)); t.append(tv)
        dd = Gtk.DropDown.new_from_strings([n for _, n in STATUTS]); dd.set_selected([k for k, _ in STATUTS].index(c["statut"])); dd.set_tooltip_text("Statut de la conversation")
        dd.connect("notify::selected", lambda d, _p: self.statut(c, STATUTS[d.get_selected()][0])); t.append(dd)
        t.append(bouton(None, "mail-warning", "plat", tip="Marquer comme non lue", rappel=lambda: (c.__setitem__("non_lu", True), self.marquer(c, False), enregistrer(self.L), self.remplir())))
        if c.get("page"): t.append(bouton(None, "external-link", "plat", tip="Ouvrir dans la page de " + nom, rappel=lambda: self.volet.aller(source(c))))
        self.fil.append(t); self.b_suivi = boite(False, 6, margin_start=16, margin_end=16, margin_bottom=8); self.fil.append(self.b_suivi); self.suivi(c); self.fil.append(Gtk.Separator())
        self.fil_m = boite(True, 10, margin_top=16, margin_bottom=16, margin_start=20, margin_end=20)
        self.sc_m = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER); self.sc_m.set_child(self.fil_m); self.fil.append(self.sc_m)
        self.l_etat = label("", "petit", "attenue", margin_start=20, margin_end=20, margin_bottom=6, wrap=True); self.fil.append(self.l_etat)
        self.messages(c); self.fil.append(self.saisie(c)); GLib.idle_add(lambda: (self.tv.grab_focus(), False)[1])

    def suivi(self, c):
        """Étiquettes, personne, rappel et projet : un bouton chacun, son état écrit dessus."""
        vider(self.b_suivi)
        def noter(**k):
            c.update(k); [c.pop(x) for x in k if not k[x]]; enregistrer(self.L); self.suivi(c); self.remplir(); return False
        def menu(ic, texte, tip, choix, saisie=None):
            """choix : [(libellé, coché, action)] ; saisie : (invite, action(texte))."""
            pop = Gtk.Popover(); pl = boite(True, 2, margin_top=6, margin_bottom=6, margin_start=6, margin_end=6); fait = lambda f: (pop.popdown(), GLib.idle_add(f))
            for t, oui, f in choix:
                h = boite(False, 8); h.append(ico("check", 14, "d") if oui else Gtk.Box(width_request=14)); h.append(label(t, ellipsize=True, largeur=30)); b = Gtk.Button(child=h); b.add_css_class("plat"); b.connect("clicked", lambda _b, f=f: fait(f)); pl.append(b)
            if saisie: e = Gtk.Entry(placeholder_text=saisie[0], margin_top=4); e.update_property([Gtk.AccessibleProperty.LABEL], [saisie[0]]); e.connect("activate", lambda e: e.get_text().strip() and fait(lambda t=e.get_text().strip(): saisie[1](t))); pl.append(e)
            sc = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True, max_content_height=320); sc.set_child(pl); pop.set_child(sc)
            h = boite(False, 6); h.append(ico(ic, 14, "d")); h.append(label(texte, "petit", ellipsize=True)); m = Gtk.MenuButton(popover=pop, child=h, tooltip_text=tip); m.add_css_class("plat"); m.update_property([Gtk.AccessibleProperty.LABEL], ["%s : %s" % (tip, texte)]); self.b_suivi.append(m)
        E = c.get("etiquettes") or []; bascule = lambda e: noter(etiquettes=[x for x in E if x != e] if e in E else E + [e])
        menu("tag", ", ".join(E) or "Étiquette", "Étiquettes", [(e, e in E, lambda e=e: bascule(e)) for e in dict.fromkeys(etiquettes(self.L) + list(ETIQUETTES))], ("Nouvelle étiquette", lambda t: t in E or bascule(t[:24])))
        p = c.get("pour"); menu("user", p or "Confier", "Confier à quelqu'un de l'équipe", [(x, x == p, lambda x=x: noter(pour=x)) for x in equipe(self.L, c.get("projet") or "")] + ([("Personne", False, lambda: noter(pour=""))] if p else []), ("Autre personne", lambda t: noter(pour=t[:40])))
        r = c.get("rappel"); menu("alarm-clock", rappel_dit(r) if r else "Rappel", "Me le rappeler", [(t, False, lambda d=d: noter(rappel=d.isoformat(), statut="attente")) for t, d in moments()] + ([("Annuler le rappel", False, lambda: noter(rappel="", statut="ouverte"))] if r else []))
        from . import projets
        j = c.get("projet"); menu("folder", j or "Projet", "Relier à un projet", [(x, x == j, lambda x=x: noter(projet=x)) for x in projets.liste()] + ([("Aucun projet", False, lambda: noter(projet=""))] if j else []))
        if j: menu("file-text", "Documents", "Documents du projet", [(os.path.basename(f), False, lambda f=f: S.detacher(["xdg-open", f]) and False) for f in documents_projet(j)] + [("Ouvrir le dossier du projet", False, lambda: S.detacher(["xdg-open", os.path.expanduser("~/XIII/" + j)]) and False)])

    def messages(self, c):
        """Les bulles seulement : la réponse en cours de frappe reste en place."""
        vider(self.fil_m); self.vu = self.signe(c); jour = None; noms = len({m.get("nom") for m in c["messages"] if m["de"] == "eux" and m.get("nom")}) > 1
        for x in c["messages"]:
            if x["quand"][:10] != jour:
                jour = x["quand"][:10]; self.fil_m.append(label(jour_dit(x["quand"]), "petit", "attenue", xalign=.5))
            moi = x["de"] == "moi"
            b = boite(True, 4, "bt-bulle", *(["moi"] if moi else []), halign=Gtk.Align.END if moi else Gtk.Align.START)
            if noms and not moi and x.get("nom"): b.append(label(x["nom"], "petit", "gras"))
            b.append(label(x["texte"], wrap=True, largeur=60, selectable=True))
            for p in x.get("pieces") or []: h = boite(False, 6); h.append(ico("paperclip", 12, "d")); h.append(label(p, "petit", ellipsize=True)); b.append(h)
            b.append(label((x["quand"][11:16]) + (" · envoi…" if x.get("attente") else ""), "petit", "attenue", xalign=1 if moi else 0)); self.fil_m.append(b)
        GLib.timeout_add(60, lambda: (self.sc_m.get_vadjustment().set_value(self.sc_m.get_vadjustment().get_upper()), False)[1])

    def saisie(self, c):
        v = boite(True, 0); s = boite(True, 6, "bt-saisie", margin_start=16, margin_end=16, margin_bottom=14)
        self.aide = panneau(v, Demande(lambda q, mode, suivre, arret: aide.brouillon(c, q, self.mon_nom(c), suivre, arret) if mode == "reponse" else aide.demander("la Boîte", q, aide.fil(c), suivre=suivre, arret=arret),
            lambda t, _m: self.proposer(t), REPONSES + aide.MESSAGE, source=lambda: aide.fil(c) + " " + datetime.date.today().strftime("%d/%m/%Y"), invite="Par exemple : dis oui, mais pas avant 8 h", libelles={"reponse": "Mettre dans la réponse"}, mode="reponse",
            verifier=lambda t, q, mode: aide.pas_dit(t, c, q) if mode == "reponse" else "",
            fermer=lambda: (ouvrir_panneau(self.aide, False), self.tv.grab_focus()), hauteur=200))
        self.aide.set_margin_start(16); self.aide.set_margin_end(16); self.aide.set_margin_bottom(8); v.append(s)
        self.tv = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=4, bottom_margin=4, left_margin=6, right_margin=6); self.tv.set_size_request(-1, 64)
        self.tv.update_property([Gtk.AccessibleProperty.LABEL], ["Réponse à " + c["contact"]]); s.append(self.tv)
        b = boite(False, 6)
        pop = Gtk.Popover(); pl = boite(True, 2, margin_top=6, margin_bottom=6, margin_start=6, margin_end=6)
        for x in TYPES:
            bt = Gtk.Button(child=label(x, wrap=True, largeur=40)); bt.add_css_class("plat")
            bt.connect("clicked", lambda _b, x=x: (self.tv.get_buffer().set_text(x), pop.popdown())); pl.append(bt)
        pop.set_child(pl); mb = Gtk.MenuButton(popover=pop, icon_name="document-edit-symbolic", tooltip_text="Réponses types"); mb.add_css_class("plat"); b.append(mb)
        b.append(bouton_gustave(lambda: ouvrir_panneau(self.aide, not self.aide.get_reveal_child()), "Brouillon", "Proposer une réponse ou résumer, avec GUSTAVE"))
        b.append(Gtk.Box(hexpand=True)); b.append(label("Ctrl + Entrée", "petit", "attenue", valign=Gtk.Align.CENTER))
        self.b_env = bouton("Envoyer", "send", "pilule", rappel=lambda: self.envoyer(c)); b.append(self.b_env); s.append(b)
        return v

    # --- GUSTAVE ---
    def mon_nom(self, c): return next((x.get("nom") or "" for x in self.courriers if x["id"] == c.get("compte")), "")
    def proposer(self, t):
        """La réponse va dans la zone de saisie, à la suite de ce qui y est déjà. C'est la personne qui l'envoie."""
        b = self.tv.get_buffer(); d = b.get_text(b.get_start_iter(), b.get_end_iter(), False); b.begin_user_action(); b.insert(b.get_end_iter(), ("\n" if d.strip() else "") + t); b.end_user_action(); self.tv.grab_focus()
    def trier(self):
        """GUSTAVE propose une étiquette par conversation ; on décoche ce qui ne va pas, puis on les pose toutes d'un coup."""
        from .cerveau import Arret
        w = Gtk.Window(transient_for=self.w, modal=True, title="Étiquettes proposées", default_width=560, default_height=520); v = boite(True, 12, margin_top=16, margin_bottom=16, margin_start=20, margin_end=20); w.set_child(v)
        h = boite(False, 8); h.append(logo(20)); h.append(label("Étiquettes proposées", "page-titre")); v.append(h); e = label("GUSTAVE lit les conversations sans étiquette…", "attenue", wrap=True); v.append(e)
        l = boite(True, 2); sc = defilant(l); sc.set_vexpand(True); v.append(sc); C = []; a = Arret(); w.connect("close-request", lambda *_: (a.arreter(), False)[1])
        def poser():
            for c, t, k in C:
                if k.get_active(): c["etiquettes"] = list(dict.fromkeys((c.get("etiquettes") or []) + [t]))
            enregistrer(self.L); w.close(); self.remplir(); self.choisie and self.suivi(self.choisie)
        r = boite(False, 8, halign=Gtk.Align.END); r.append(bouton("Fermer", None, "fantome", rappel=w.close)); ok = bouton("Poser les étiquettes", None, "pilule", rappel=poser); ok.set_sensitive(False); r.append(ok); v.append(r); w.present()
        def fini(R):
            if a.is_set(): return
            if isinstance(R, Exception): e.set_text(str(R) if isinstance(R, aide.Pas) else "GUSTAVE ne répond pas."); return
            e.set_text("%d proposition%s. Décochez ce qui ne va pas." % (len(R), "s" if len(R) > 1 else "") if R else "Aucune étiquette ne convient."); ok.set_sensitive(bool(R))
            for c, t in R:
                k = Gtk.CheckButton(active=True); g = boite(False, 10); x = boite(True, 0, hexpand=True); x.append(label(c["contact"], "gras", ellipsize=True)); x.append(label(c.get("sujet") or re.sub(r"\s+", " ", c["messages"][-1]["texte"]), "petit", "attenue", ellipsize=True)); g.append(x)
                p = boite(False, 4, "bt-etiquette", valign=Gtk.Align.CENTER); p.append(ico("tag", 11, "d")); p.append(label(t, "petit")); g.append(p); k.set_child(g); g.set_margin_start(8); g.set_margin_top(6); g.set_margin_bottom(6); C.append((c, t, k)); l.append(k)
        L = [c for c in self.L if bool(c.get("exemple")) == bool(os.environ.get("XIII_DEMO"))] or self.L
        S.en_fond(lambda: aide.trier(L, list(dict.fromkeys(etiquettes(self.L) + list(ETIQUETTES))), lambda n, m: GLib.idle_add(lambda: (e.set_text("%d conversations lues sur %d…" % (n, m)), False)[1]), a), fini)

    def envoyer(self, c):
        buf = self.tv.get_buffer(); t = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False).strip()
        if not t or c["id"] in self.envois: return
        a = next((x for x in self.courriers if x["id"] == c.get("compte")), None)
        if c.get("double"): self.l_etat.set_text("Deux conversations portent ce nom. Répondez dans la page, pour ne pas vous tromper de personne."); return
        if not c.get("exemple") and not a and not (c.get("page") and source(c) in self.vues): self.l_etat.set_text("Le compte de cette conversation n'est pas connecté : rien n'est parti."); return
        if c.get("page") and source(c) in self.occupe: self.l_etat.set_text("Un instant, la page est encore en lecture."); return
        x = {"de": "moi", "texte": t, "quand": datetime.datetime.now().replace(microsecond=0).isoformat(), "attente": not c.get("exemple")}
        c["messages"].append(x); buf.set_text(""); self.l_etat.set_text(""); self.remplir()
        if c.get("exemple"): return
        self.envois.add(c["id"])
        def fini(r):
            """r : None si c'est parti, sinon la raison. Un échec remet le texte dans la zone de saisie : rien n'est perdu, rien ne repart tout seul."""
            self.envois.discard(c["id"])
            if r and x in c["messages"]: c["messages"].remove(x)
            x.pop("attente", None); enregistrer(self.L)
            if r and c is self.choisie:
                b = self.tv.get_buffer(); d = b.get_text(b.get_start_iter(), b.get_end_iter(), False); b.set_text(t + ("\n" + d if d.strip() else ""))
            elif r: self.w.get_display().get_clipboard().set_text(t)
            self.remplir()
            if r: self.l_etat.set_text(r + ("" if c is self.choisie else " Le texte est dans le presse-papiers."))
        if a:
            f = copy.deepcopy(c); f["messages"] = [m for m in f["messages"] if not m.get("attente")]
            def recu(r):
                if isinstance(r, dict): x.update({k: v for k, v in r.items() if k != "texte"})
                fini("La réponse n'est pas partie : %s." % r if isinstance(r, Exception) else None)
            S.en_fond(lambda: courrier.repondre(a, f, t), recu); return
        k = source(c); self.occupe.add(k)
        def page(r):
            self.occupe.discard(k)
            fini(None if r.get("etat") == "ok" else (r["erreur"] + "." if r.get("etat") == "erreur" else "La conversation est introuvable dans la page de %s, rien n'est parti." % nom_compte(k) if r.get("etat") == "introuvable" else "La page de %s n'est pas prête, rien n'est parti." % nom_compte(k)))
        self.demander(k, "repondre", [c["page"], c["contact"], t], page)
    envois = set()

    def statut(self, c, s):
        if c["statut"] != s: c["statut"] = s; enregistrer(self.L); GLib.idle_add(lambda: (self.remplir(), False)[1])

    def touche(self, _c, kv, _k, st):
        if kv == Gdk.KEY_Return and st & Gdk.ModifierType.CONTROL_MASK and self.choisie: self.envoyer(self.choisie); return True
        if kv == Gdk.KEY_f and st & Gdk.ModifierType.CONTROL_MASK: self.e_cherche.grab_focus(); return True
        return False

def main():
    Boite().run(None)
