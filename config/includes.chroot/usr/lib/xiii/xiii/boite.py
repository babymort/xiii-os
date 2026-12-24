# OS XIII — Boîte XIII : une seule boîte de réception pour les mails (Google, Outlook), WhatsApp et Teams, façon Libredesk.
# Étape 1 : l'interface, la réserve locale des conversations et la carte du mode Production.
# Étape 2 : chaque compte s'ouvre dans son client web officiel (Gmail, Outlook, WhatsApp Web, Teams), dans la Boîte, session gardée,
# comme un navigateur : connexion sur la page officielle du service, les règles de l'organisation s'appliquent telles quelles.
# Les non lus sont lus dans le titre de la page, comme les recettes de Ferdium (ferdium-recipes, MIT).
# Étape 3 : une seule liste. Les pages connectées sont lues sur place par /usr/share/xiii/boite-pages.js (aucune appli à faire valider) ; les mails
# reliés par « Comptes en ligne » ou par mot de passe d'application passent par courrier.py. La réponse part du même endroit.
# Application développée par Matthieu Lamotte.
import os, re, sys, json, copy, time, fcntl, datetime, urllib.parse
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Gio
from . import appli, courrier, systeme as S
from .ui import *

DOSSIER = os.path.expanduser("~/.local/share/xiii/boite")
RESERVE = DOSSIER + "/conversations.json"; COMPTEURS = DOSSIER + "/compteurs.json"; COMPTES = os.path.expanduser("~/.config/xiii/boite-comptes.json")
WEB = {"gmail": "https://mail.google.com/mail/u/0/", "outlook": "https://outlook.office.com/mail/",
       "whatsapp": "https://web.whatsapp.com/", "teams": "https://teams.microsoft.com/v2/"}
# domaines de connexion et des services : ils restent dans la Boîte ; les autres liens s'ouvrent dans le navigateur
CHEZ_SOI = ("google.com", "gstatic.com", "googleusercontent.com", "microsoftonline.com", "live.com", "microsoft.com", "office.com", "office365.com",
            "cloud.microsoft", "msauth.net", "msftauth.net", "sharepoint.com", "skype.com", "whatsapp.com", "whatsapp.net")
UA = "Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0"     # navigateur pris en charge par les quatre services
CANAUX = {"gmail": ("Gmail", "mail"), "outlook": ("Outlook", "mail-open"), "whatsapp": ("WhatsApp", "message-circle"), "teams": ("Teams", "users"), "mail": ("Mail", "at-sign")}
STATUTS = [("ouverte", "Ouverte"), ("attente", "En attente"), ("resolue", "Résolue")]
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
    """Pour la carte du tableau de bord : nombre de conversations non lues par canal."""
    n = {}
    for c in (charger() if L is None else L):
        if c.get("non_lu"): n[c["canal"]] = n.get(c["canal"], 0) + 1
    return n

def non_lus(L=None):
    """Non lus par canal : le compteur de la page ou les conversations connues, sans compter deux fois."""
    a, b = non_lues(L), compteurs(); return {k: max(a.get(k, 0), b.get(k, 0)) for k in set(a) | set(b) if a.get(k) or b.get(k)}

# --- ce que les pages disent, posé dans la liste commune
VOUS = re.compile(r"^(?:vous|you|moi|me) ?: ?", re.I)
def _pareil(a, b):
    a, b = (re.sub(r"[\s…]+", "", x).lower() for x in (a, b)); n = min(len(a), len(b), 60); return a == b or n > 12 and a[:n] == b[:n]
def poser_liste(L, canal, fils):
    """Met à jour les conversations d'un compte web d'après sa liste. La liste ne donne qu'un aperçu du dernier message : le reste vient à l'ouverture."""
    P = {c["id"]: c for c in L}; ici = datetime.datetime.now().replace(microsecond=0)
    for i, f in enumerate(fils):
        k = "%s:%s" % (canal, f["cle"]); c = P.get(k); q = f.get("quand") or (ici - datetime.timedelta(seconds=i)).isoformat(); t = VOUS.sub("", f.get("texte") or "")
        x = {"de": "moi" if VOUS.match(f.get("texte") or "") else "eux", "texte": t or f.get("sujet") or "", "quand": q, "apercu": True}
        if not c: c = P[k] = {"id": k, "page": f["cle"], "canal": canal, "contact": f["contact"], "adresse": f.get("adresse", ""), "sujet": f.get("sujet", ""), "statut": "ouverte", "messages": [x]}; L.append(c)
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
        self.compte_bt = {}; self.badges = {}; self.vues = {}; self.nb = {}
        self.etats = {}; self.releves = {}; self.courriers = []; self.occupe = set(); self.en_page = None; self.erreur = None
        self.ouvrir_compte = sys.argv[sys.argv.index("--compte") + 1] if "--compte" in sys.argv[:-1] else None

    def do_activate(self):
        if getattr(self, "w", None): self.w.present(); return
        appli.preparer(CSS); self.L = charger()
        os.makedirs(DOSSIER, exist_ok=True); self.verrou = open(DOSSIER + "/.ouverte", "w")
        try: fcntl.flock(self.verrou, fcntl.LOCK_EX | fcntl.LOCK_NB)      # tant que la fenêtre est ouverte, c'est elle qui relève (voir courrier.tout_relever)
        except OSError: pass
        self.w = Gtk.ApplicationWindow(application=self, title="Boîte XIII", default_width=1180, default_height=760); self.w.add_css_class("parametres")
        V = self.volet = appli.Volet("Boîte XIII", "Mails, WhatsApp et Teams au même endroit")
        for cle, ic, nom, sec in (("toutes", "inbox", "Toutes", None), ("non_lues", "mail-warning", "Non lues", None), ("attente", "clock", "En attente", None),
                                  ("resolue", "circle-check", "Résolues", None), ("gmail", "mail", "Gmail", "Comptes"), ("outlook", "mail-open", "Outlook", None),
                                  ("whatsapp", "message-circle", "WhatsApp", None), ("teams", "users", "Teams", None), ("mail", "at-sign", "Autre adresse", None)):
            if cle in CANAUX: self.compte_bt[cle] = V.ajouter(cle, ic, nom, rappel=lambda c=cle: self.page_compte(c), section=sec)
            else: V.ajouter(cle, ic, nom, rappel=lambda c=cle: self.filtrer(c), section=sec)
        for cle, b in self.compte_bt.items():
            l = label("", "petit", "attenue"); b.get_child().append(l); self.badges[cle] = l
        V.pied.prepend(bouton("Connecter un compte", "plus", "fantome", rappel=lambda: self.volet.aller(next((k for k in CANAUX if k not in comptes() and not self.courrier_de(k)), "gmail"))))
        V.pile.add_named(self.principal(), "boite"); self.w.set_child(V.racine)
        V.racine.remove(V.pile); self.toile = Gtk.Overlay(child=V.pile); V.racine.append(self.toile)      # les pages web vivent par-dessus, transparentes : une page masquée ne dessine plus sa liste
        V.aller("toutes")
        for k in comptes(): self.vue_web(k)
        if not os.environ.get("XIII_DEMO"): self.lire_courriers(); GLib.timeout_add_seconds(180, lambda: (self.lire_courriers(), True)[1]); GLib.timeout_add_seconds(60, self.tour_pages)
        if self.ouvrir_compte in WEB: V.aller(self.ouvrir_compte)          # xiii-boite --compte whatsapp
        if os.environ.get("XIII_DEMO"): self.liste.select_row(self.liste.get_row_at_index(1))     # aperçu : une conversation ouverte
        k = Gtk.EventControllerKey(); k.connect("key-pressed", self.touche); self.w.add_controller(k)
        self.w.present()

    # --- colonnes ---
    def principal(self):
        p = Gtk.Paned(position=360, shrink_start_child=False, shrink_end_child=False, resize_start_child=False)
        g = boite(True, 8, margin_top=14, margin_start=12, margin_end=8, margin_bottom=8)
        self.e_cherche = Gtk.SearchEntry(placeholder_text="Rechercher un contact, un sujet…"); self.e_cherche.connect("search-changed", lambda e: (setattr(self, "cherche", e.get_text().lower()), self.remplir()))
        g.append(self.e_cherche); self.alertes = boite(True, 6); g.append(self.alertes)
        self.liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE); self.liste.add_css_class("bt-liste"); self.liste.connect("row-selected", self.ouvrir)
        sc = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER); sc.set_child(self.liste); g.append(sc)
        p.set_start_child(g)
        self.fil = boite(True, 0, hexpand=True); p.set_end_child(self.fil)
        return p

    def filtrer(self, cle):
        self.montrer(None); self.filtre = cle; self.volet.pile.set_visible_child_name("boite"); self.remplir()

    # --- comptes : client web officiel dans la Boîte, ou courrier relié ---
    def courrier_de(self, canal): return [c for c in self.courriers if c["canal"] == canal]

    def page_compte(self, cle):
        if cle in comptes(): self.vue_web(cle); self.montrer(cle); return
        self.montrer(None)
        if self.courrier_de(cle): self.filtrer(cle); return
        a = self.volet.pile.get_child_by_name(cle)
        if a: self.volet.pile.remove(a)
        self.volet.pile.add_named(self.accueil_compte(cle), cle)

    def montrer(self, cle):
        """Met une page web au premier plan (None : aucune). Les autres restent dessinées mais transparentes, pour que leur liste se tienne à jour."""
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
        v.append(bouton("Se connecter", "log-in", "pilule", rappel=lambda: self.connecter(cle)))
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

    def connecter(self, cle):
        L = comptes()
        if cle not in L: L.append(cle); ecrire_json(COMPTES, L)
        self.vue_web(cle); self.montrer(cle)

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
        v.connect("load-changed", lambda _v, e: self.bientot(cle, 4) if e == WebKit.LoadEvent.FINISHED else None)
        v.set_opacity(0); v.set_can_target(False); v.set_can_focus(False); self.vues[cle] = v; self.toile.add_overlay(v); v.load_uri(WEB[cle])

    def compter(self, cle, titre):
        n = non_lus_titre(titre); neuf = n > self.nb.get(cle, 0); self.nb[cle] = n
        if neuf: self.bientot(cle, 2)
        try: ecrire_json(COMPTEURS, {**lire_json(COMPTEURS, {}), cle: n})
        except OSError: pass
        self.badges[cle].set_text(str(non_lus(self.L).get(cle) or ""))

    # --- lecture des pages ---
    def demander(self, cle, fonction, args, rappel):
        """Appelle xiii.<fonction>(…) dans la page et rend sa réponse à rappel(dict)."""
        from gi.repository import WebKit
        v = self.vues[cle]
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
        if cle in self.occupe or cle == self.en_page and cle == "gmail": return
        def recu(r):
            e = r.get("etat"); n = self.essais.get(cle, 0) + 1 if e in ("charge", "illisible") else 0; self.essais[cle] = n
            if e == "ok" and cle not in self.occupe: poser_liste(self.L, cle, r.get("fils") or []); enregistrer(self.L); self.remplir()
            if e in ("charge", "illisible") and n < 12: self.bientot(cle, 5); e = "charge"         # une minute pour se charger avant d'en parler
            if self.etats.get(cle) != e: self.etats[cle] = e; self.dire_etats()
        self.demander(cle, "lister", [], recu)
    essais = {}

    def dire_etats(self):
        vider(self.alertes)
        for k, e in self.etats.items():
            if e not in ("connexion", "illisible", "coupe"): continue
            nom = CANAUX[k][0] if k in CANAUX else k; h = boite(False, 8, "bt-alerte"); h.append(ico("triangle-alert", 14, "d"))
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
            enregistrer(self.L); self.dire_etats(); self.remplir()
        S.en_fond(fond, fini)

    def visibles(self):
        f, q = self.filtre, self.cherche
        L = [c for c in self.L if (f == "toutes" and c["statut"] != "resolue") or (f == "non_lues" and c.get("non_lu")) or c["statut"] == f or c["canal"] == f]
        if q: L = [c for c in L if q in (c["contact"] + " " + c.get("sujet", "") + " " + c["adresse"] + " " + " ".join(m["texte"] for m in c["messages"])).lower()]
        return sorted(L, key=lambda c: c["messages"][-1]["quand"] if c["messages"] else "", reverse=True)

    def remplir(self):
        vider(self.liste); L = self.visibles(); n = {} if any(c.get("exemple") for c in self.L) else non_lus(self.L)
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
        p = boite(False, 4, "bt-pastille", halign=Gtk.Align.START); p.append(ico(ic, 12, "d")); p.append(label(nom, "petit")); v.append(p)
        return h

    def vide(self):
        v = boite(True, 10, margin_top=40, margin_start=16, margin_end=16, halign=Gtk.Align.CENTER)
        v.append(ico("inbox", 32, "d")); v.append(label("Rien ici", "gras", xalign=.5))
        if comptes() and not self.L:
            v.append(label("Les conversations arrivent dès que la page du compte est chargée.", "petit", "attenue", xalign=.5, wrap=True, largeur=32))
            for k in comptes():
                v.append(bouton("%s%s" % (CANAUX[k][0], " · %d non lus" % self.nb[k] if self.nb.get(k) else ""), CANAUX[k][1], "fantome", rappel=lambda k=k: self.volet.aller(k)))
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
        if c.get("page") and c["canal"] in self.vues: self.lire_fil(c)
        elif c.get("compte") and nl: self.marquer(c, True)

    def lire_fil(self, c):
        """Ouvre la conversation dans la page du service, ce qui la marque lue là-bas aussi, et en rapporte les messages."""
        k = c["canal"]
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
        if c.get("page"): t.append(bouton(None, "external-link", "plat", tip="Ouvrir dans la page de " + nom, rappel=lambda: self.volet.aller(c["canal"])))
        self.fil.append(t); self.fil.append(Gtk.Separator())
        self.fil_m = boite(True, 10, margin_top=16, margin_bottom=16, margin_start=20, margin_end=20)
        self.sc_m = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER); self.sc_m.set_child(self.fil_m); self.fil.append(self.sc_m)
        self.l_etat = label("", "petit", "attenue", margin_start=20, margin_end=20, margin_bottom=6, wrap=True); self.fil.append(self.l_etat)
        self.messages(c); self.fil.append(self.saisie(c)); GLib.idle_add(lambda: (self.tv.grab_focus(), False)[1])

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
        s = boite(True, 6, "bt-saisie", margin_start=16, margin_end=16, margin_bottom=14)
        self.tv = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=4, bottom_margin=4, left_margin=6, right_margin=6); self.tv.set_size_request(-1, 64)
        self.tv.update_property([Gtk.AccessibleProperty.LABEL], ["Réponse à " + c["contact"]]); s.append(self.tv)
        b = boite(False, 6)
        pop = Gtk.Popover(); pl = boite(True, 2, margin_top=6, margin_bottom=6, margin_start=6, margin_end=6)
        for x in TYPES:
            bt = Gtk.Button(child=label(x, wrap=True, largeur=40)); bt.add_css_class("plat")
            bt.connect("clicked", lambda _b, x=x: (self.tv.get_buffer().set_text(x), pop.popdown())); pl.append(bt)
        pop.set_child(pl); mb = Gtk.MenuButton(popover=pop, icon_name="document-edit-symbolic", tooltip_text="Réponses types"); mb.add_css_class("plat"); b.append(mb)
        mi = bouton("Brouillon par GUSTAVE", "sparkles", "plat", tip="Arrive avec GUSTAVE, l'IA de l'OS"); mi.set_sensitive(False); b.append(mi)
        b.append(Gtk.Box(hexpand=True)); b.append(label("Ctrl + Entrée", "petit", "attenue", valign=Gtk.Align.CENTER))
        self.b_env = bouton("Envoyer", "send", "pilule", rappel=lambda: self.envoyer(c)); b.append(self.b_env); s.append(b)
        return s

    def envoyer(self, c):
        buf = self.tv.get_buffer(); t = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False).strip()
        if not t or c["id"] in self.envois: return
        a = next((x for x in self.courriers if x["id"] == c.get("compte")), None)
        if c.get("double"): self.l_etat.set_text("Deux conversations portent ce nom. Répondez dans la page, pour ne pas vous tromper de personne."); return
        if not c.get("exemple") and not a and not (c.get("page") and c["canal"] in self.vues): self.l_etat.set_text("Le compte de cette conversation n'est pas connecté : rien n'est parti."); return
        if c.get("page") and c["canal"] in self.occupe: self.l_etat.set_text("Un instant, la page est encore en lecture."); return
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
        k = c["canal"]; self.occupe.add(k)
        def page(r):
            self.occupe.discard(k)
            fini(None if r.get("etat") == "ok" else (r["erreur"] + "." if r.get("etat") == "erreur" else "La conversation est introuvable dans la page de %s, rien n'est parti." % CANAUX[k][0] if r.get("etat") == "introuvable" else "La page de %s n'est pas prête, rien n'est parti." % CANAUX[k][0]))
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
