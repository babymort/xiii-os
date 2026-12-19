# OS XIII — Boîte XIII : une seule boîte de réception pour les mails (Google, Outlook), WhatsApp et Teams, façon Libredesk.
# Étape 1 : l'interface, la réserve locale des conversations et la carte du mode Production. Les comptes se branchent aux étapes suivantes.
# Application développée par Matthieu Lamotte.
import os, sys, json, time, datetime
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Gio
from . import appli, systeme as S
from .ui import *

RESERVE = os.path.expanduser("~/.local/share/xiii/boite/conversations.json")
CANAUX = {"gmail": ("Gmail", "mail"), "outlook": ("Outlook", "mail-open"), "whatsapp": ("WhatsApp", "message-circle"), "teams": ("Teams", "users")}
STATUTS = [("ouverte", "Ouverte"), ("attente", "En attente"), ("resolue", "Résolue")]
TYPES = ["Bien reçu, je reviens vers vous dans la journée.", "Je vous envoie la feuille de service ce soir.",
         "Les rushes sont copiés et vérifiés, je vous partage le lien.", "Pouvez-vous me rappeler quand vous êtes disponible ?"]

def charger():
    if os.environ.get("XIII_DEMO"): return exemple()
    try: return json.load(open(RESERVE))
    except Exception: return []

def enregistrer(L):
    if os.environ.get("XIII_DEMO") or any(c.get("exemple") for c in L): return      # l'exemple n'est jamais écrit sur le disque
    os.makedirs(os.path.dirname(RESERVE), exist_ok=True)
    json.dump(L, open(RESERVE + ".tmp", "w"), ensure_ascii=False, indent=1); os.replace(RESERVE + ".tmp", RESERVE)

def non_lues(L=None):
    """Pour la carte du tableau de bord : nombre de conversations non lues par canal."""
    n = {}
    for c in (charger() if L is None else L):
        if c.get("non_lu"): n[c["canal"]] = n.get(c["canal"], 0) + 1
    return n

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

def initiales(t):
    m = [x for x in t.replace("·", " ").split() if x[:1].isalnum()]
    return ((m[0][:1] + (m[1][:1] if len(m) > 1 else "")) if m else "?").upper()

CSS = """
.bt-liste row { padding: 0; background: transparent; }
.bt-ligne { padding: 10px 12px; border-radius: 12px; }
.bt-liste row:selected .bt-ligne { background: alpha(currentColor, .07); }
.bt-avatar { min-width: 36px; min-height: 36px; border-radius: 999px; background: alpha(currentColor, .08); font-weight: 600; }
.bt-pastille { font-size: 11px; padding: 1px 7px; border-radius: 999px; background: alpha(currentColor, .07); }
.bt-point { min-width: 8px; min-height: 8px; border-radius: 999px; background: @accent_bg_color; }
.bt-bulle { padding: 10px 14px; border-radius: 16px; background: alpha(currentColor, .06); }
.bt-bulle.moi { background: @accent_bg_color; color: @accent_fg_color; }
.bt-bulle.moi label { color: @accent_fg_color; }
.bt-saisie { border-radius: 16px; border: 1px solid alpha(currentColor, .14); padding: 8px; }
.bt-saisie textview, .bt-saisie textview text { background: transparent; }
"""

class Boite(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="fr.xiii.Boite", flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.L = []; self.filtre = "toutes"; self.cherche = ""; self.choisie = None

    def do_activate(self):
        if getattr(self, "w", None): self.w.present(); return
        appli.preparer(CSS); self.L = charger()
        self.w = Gtk.ApplicationWindow(application=self, title="Boîte XIII", default_width=1180, default_height=760); self.w.add_css_class("parametres")
        V = self.volet = appli.Volet("Boîte XIII", "Mails, WhatsApp et Teams au même endroit")
        for cle, ic, nom, sec in (("toutes", "inbox", "Toutes", None), ("non_lues", "mail-warning", "Non lues", None), ("attente", "clock", "En attente", None),
                                  ("resolue", "circle-check", "Résolues", None), ("gmail", "mail", "Gmail", "Comptes"), ("outlook", "mail-open", "Outlook", None),
                                  ("whatsapp", "message-circle", "WhatsApp", None), ("teams", "users", "Teams", None)):
            V.ajouter(cle, ic, nom, rappel=lambda c=cle: self.filtrer(c), section=sec)
        V.pied.prepend(bouton("Connecter un compte", "plus", "fantome", rappel=self.comptes))
        V.pile.add_named(self.principal(), "boite"); self.w.set_child(V.racine)
        V.aller("toutes")
        if os.environ.get("XIII_DEMO"): self.liste.select_row(self.liste.get_row_at_index(1))     # aperçu : une conversation ouverte
        k = Gtk.EventControllerKey(); k.connect("key-pressed", self.touche); self.w.add_controller(k)
        self.w.present()

    # --- colonnes ---
    def principal(self):
        p = Gtk.Paned(position=360, shrink_start_child=False, shrink_end_child=False, resize_start_child=False)
        g = boite(True, 8, margin_top=14, margin_start=12, margin_end=8, margin_bottom=8)
        self.e_cherche = Gtk.SearchEntry(placeholder_text="Rechercher un contact, un sujet…"); self.e_cherche.connect("search-changed", lambda e: (setattr(self, "cherche", e.get_text().lower()), self.remplir()))
        g.append(self.e_cherche)
        self.liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE); self.liste.add_css_class("bt-liste"); self.liste.connect("row-selected", self.ouvrir)
        sc = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER); sc.set_child(self.liste); g.append(sc)
        p.set_start_child(g)
        self.fil = boite(True, 0, hexpand=True); p.set_end_child(self.fil)
        return p

    def filtrer(self, cle):
        self.filtre = cle; self.remplir()

    def visibles(self):
        f, q = self.filtre, self.cherche
        L = [c for c in self.L if (f == "toutes" and c["statut"] != "resolue") or (f == "non_lues" and c.get("non_lu")) or c["statut"] == f or c["canal"] == f]
        if q: L = [c for c in L if q in (c["contact"] + " " + c.get("sujet", "") + " " + c["adresse"] + " " + " ".join(m["texte"] for m in c["messages"])).lower()]
        return sorted(L, key=lambda c: c["messages"][-1]["quand"] if c["messages"] else "", reverse=True)

    def remplir(self):
        vider(self.liste); L = self.visibles()
        for c in L:
            r = Gtk.ListBoxRow(); r.conv = c; r.set_child(self.ligne(c)); self.liste.append(r)
            if self.choisie and c["id"] == self.choisie["id"]: self.liste.select_row(r)
        if not L: self.liste.set_placeholder(self.vide())
        if not self.choisie or self.choisie not in L: self.afficher(None)

    def ligne(self, c):
        nom, ic = CANAUX[c["canal"]]; der = c["messages"][-1] if c["messages"] else {"texte": "", "quand": ""}
        h = boite(False, 10, "bt-ligne"); a = label(initiales(c["contact"]), "bt-avatar", xalign=.5, valign=Gtk.Align.START); h.append(a)
        v = boite(True, 2, hexpand=True); h.append(v)
        l1 = boite(False, 6); l1.append(label(c["contact"], "gras" if c.get("non_lu") else "", hexpand=True, ellipsize=True)); l1.append(label(heure(der["quand"]), "petit", "attenue")); v.append(l1)
        if c.get("sujet"): v.append(label(c["sujet"], "petit", ellipsize=True))
        l3 = boite(False, 6); l3.append(label(("Vous : " if der.get("de") == "moi" else "") + der["texte"], "petit", "attenue", hexpand=True, ellipsize=True))
        if c.get("non_lu"): l3.append(Gtk.Box(css_classes=["bt-point"], valign=Gtk.Align.CENTER))
        v.append(l3)
        p = boite(False, 4, "bt-pastille", halign=Gtk.Align.START); p.append(ico(ic, 12, "d")); p.append(label(nom, "petit")); v.append(p)
        return h

    def vide(self):
        v = boite(True, 10, margin_top=40, margin_start=16, margin_end=16, halign=Gtk.Align.CENTER)
        v.append(ico("inbox", 32, "d")); v.append(label("Rien ici", "gras", xalign=.5))
        if not self.L:
            v.append(label("Aucun compte n'est encore connecté. Les mails, WhatsApp et Teams arriveront ici.", "petit", "attenue", xalign=.5, wrap=True, largeur=32))
            v.append(bouton("Voir un exemple", None, "fantome", rappel=lambda: (setattr(self, "L", exemple()), self.remplir())))
        return v

    # --- conversation ---
    def ouvrir(self, _lb, r):
        if r is None: return
        c = r.conv
        if c.get("non_lu"): c["non_lu"] = False; enregistrer(self.L); GLib.idle_add(lambda: (self.rafraichir_ligne(r), False)[1])
        self.afficher(c)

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
        tv.append(label("%s · %s · %s" % (c["contact"], nom, c["adresse"]), "petit", "attenue", ellipsize=True)); t.append(tv)
        dd = Gtk.DropDown.new_from_strings([n for _, n in STATUTS]); dd.set_selected([k for k, _ in STATUTS].index(c["statut"])); dd.set_tooltip_text("Statut de la conversation")
        dd.connect("notify::selected", lambda d, _p: self.statut(c, STATUTS[d.get_selected()][0])); t.append(dd)
        t.append(bouton(None, "mail-warning", "plat", tip="Marquer comme non lue", rappel=lambda: (c.__setitem__("non_lu", True), enregistrer(self.L), self.remplir())))
        self.fil.append(t); self.fil.append(Gtk.Separator())
        m = boite(True, 10, margin_top=16, margin_bottom=16, margin_start=20, margin_end=20)
        for x in c["messages"]:
            moi = x["de"] == "moi"
            b = boite(True, 4, "bt-bulle", *(["moi"] if moi else []), halign=Gtk.Align.END if moi else Gtk.Align.START)
            b.append(label(x["texte"], wrap=True, largeur=60, selectable=True))
            b.append(label(heure(x["quand"]) + (" · en attente du compte" if x.get("attente") else ""), "petit", "attenue", xalign=1 if moi else 0)); m.append(b)
        sc = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER); sc.set_child(m); self.fil.append(sc)
        GLib.idle_add(lambda: (sc.get_vadjustment().set_value(sc.get_vadjustment().get_upper()), False)[1])
        self.fil.append(self.saisie(c)); GLib.idle_add(lambda: (self.tv.grab_focus(), False)[1])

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
        mi = bouton("Brouillon par MICHEL", "sparkles", "plat", tip="Arrive avec MICHEL, l'IA de l'OS"); mi.set_sensitive(False); b.append(mi)
        b.append(Gtk.Box(hexpand=True)); b.append(label("Ctrl + Entrée", "petit", "attenue", valign=Gtk.Align.CENTER))
        b.append(bouton("Envoyer", "send", "pilule", rappel=lambda: self.envoyer(c))); s.append(b)
        return s

    def envoyer(self, c):
        buf = self.tv.get_buffer(); t = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False).strip()
        if not t: return
        # tant qu'aucun compte n'est branché, la réponse est gardée et marquée « en attente du compte »
        c["messages"].append({"de": "moi", "texte": t, "quand": datetime.datetime.now().replace(microsecond=0).isoformat(), "attente": True})
        enregistrer(self.L); self.remplir(); self.afficher(c)

    def statut(self, c, s):
        if c["statut"] != s: c["statut"] = s; enregistrer(self.L); GLib.idle_add(lambda: (self.remplir(), False)[1])

    def comptes(self):
        d = Gtk.AlertDialog(message="Connexion des comptes", detail="Gmail, Outlook, WhatsApp et Teams se connectent à l'étape suivante de la Boîte XIII. "
                            "En attendant, vos réponses sont gardées et marquées « en attente du compte ».")
        d.show(self.w)

    def touche(self, _c, kv, _k, st):
        if kv == Gdk.KEY_Return and st & Gdk.ModifierType.CONTROL_MASK and self.choisie: self.envoyer(self.choisie); return True
        if kv == Gdk.KEY_f and st & Gdk.ModifierType.CONTROL_MASK: self.e_cherche.grab_focus(); return True
        return False

def main():
    Boite().run(None)
