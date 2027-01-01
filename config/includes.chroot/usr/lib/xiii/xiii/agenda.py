# OS XIII — Calendrier XIII : agenda local (avec rappels), comptes Google, Outlook et CalDAV (iCloud, Nextcloud, Synology)
# en lecture et écriture, agendas en lecture seule par adresse iCal, jours de tournage du plan de travail de la Suite
# (PLANO / DECOUP), horaires de la feuille de service et du conducteur (horaires.py), dates du projet actif. Vue mois + liste du jour, export .ics.
# Application développée par Matthieu Lamotte.
import os, sys, json, re, time, uuid, hashlib, datetime as dt, urllib.request, threading
from zoneinfo import ZoneInfo
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib
from . import config, systeme as S
from .ui import *
from .appli import preparer

LOCAL = os.path.expanduser("~/.local/share/xiii/agenda.json")
CACHE = os.path.expanduser("~/.cache/xiii/agenda")
def _fuseau():
    try: return ZoneInfo(os.path.realpath("/etc/localtime").split("zoneinfo/", 1)[1])
    except Exception: return dt.datetime.now().astimezone().tzinfo
ICI = _fuseau()
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
JOURS = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
COUL = {"local": "#f0b378", "tournage": "#ef6b6b", "projet": "#a371f7", "tache": "#4c7ef3"}


def locaux():
    try: return json.load(open(LOCAL))
    except Exception: return []


def sauver(L):
    os.makedirs(os.path.dirname(LOCAL), exist_ok=True); config.ecrire_json(LOCAL, L, ensure_ascii=False, indent=1)


# ------------------------------------------------------------------ rendez-vous qui se répètent : "repete" (clé de REPETE), "jusqu" (date ISO, facultative), "sauf" (dates retirées)
REPETE = {"jour": ("Chaque jour", "DAILY", 1), "semaine": ("Chaque semaine", "WEEKLY", 1), "quinzaine": ("Toutes les deux semaines", "WEEKLY", 2), "mois": ("Chaque mois", "MONTHLY", 1), "an": ("Chaque année", "YEARLY", 1)}

def _passages(d0, freq, pas, a, z):
    """Les répétitions de d0 entre a et z. Sans dépendance : GUSTAVE sous Windows s'en sert aussi. Un 31 n'existe pas chaque mois : il est sauté, comme dans les autres agendas."""
    if freq in ("DAILY", "WEEKLY"):
        n = pas * (7 if freq == "WEEKLY" else 1); k = max(0, -((d0 - a).days) // n - 1)
        while (x := d0 + dt.timedelta(days=k * n)) <= z:
            if x >= a: yield x
            k += 1
        return
    n = pas * (12 if freq == "YEARLY" else 1); k = max(0, ((a.year - d0.year) * 12 + a.month - d0.month) // n - 1)
    while True:
        m = d0.month - 1 + k * n; y, m = d0.year + m // 12, m % 12 + 1; k += 1
        if dt.datetime(y, m, 1) > z: return
        try: x = d0.replace(year=y, month=m)
        except ValueError: continue
        if a <= x <= z: yield x

def dates(e, debut, fin):
    """Débuts et fins d'un rendez-vous local entre debut et fin. L'heure reste celle de la montre quand on passe à l'heure d'été."""
    d0, d1 = (dt.datetime.fromisoformat(e[k]).astimezone(ICI).replace(tzinfo=None) for k in ("debut", "fin")); duree = d1 - d0; nu = lambda x: x.astimezone(ICI).replace(tzinfo=None)
    L = [d0]
    if e.get("repete") in REPETE:
        _n, freq, pas = REPETE[e["repete"]]; u = dt.datetime.combine(dt.date.fromisoformat(e["jusqu"]), dt.time.max) if e.get("jusqu") else None
        L = [x for x in _passages(d0, freq, pas, nu(debut) - duree, min(nu(fin), u) if u else nu(fin)) if x.date().isoformat() not in (e.get("sauf") or [])]
    return [(x.replace(tzinfo=ICI), (x + duree).replace(tzinfo=ICI)) for x in L if x < nu(fin) and x + duree > nu(debut)]


# ------------------------------------------------------------------ iCal (Google, Outlook…)
def _dt(v, params):
    v = v.strip()
    if re.fullmatch(r"\d{8}", v): return dt.datetime.strptime(v, "%Y%m%d").replace(tzinfo=ICI), True
    t = dt.datetime.strptime(v[:15], "%Y%m%dT%H%M%S")
    if v.endswith("Z"): t = t.replace(tzinfo=dt.timezone.utc)
    else:
        tz = re.search(r"TZID=([^;:]+)", params or "")
        try: t = t.replace(tzinfo=ZoneInfo(tz.group(1))) if tz else t.replace(tzinfo=ICI)
        except Exception: t = t.replace(tzinfo=ICI)
    return t.astimezone(ICI), False


def lire_ics(texte, debut, fin, source, couleur):
    """Événements entre debut et fin (répétitions comprises, via python3-dateutil)."""
    texte = re.sub(r"\r?\n[ \t]", "", texte); out = []
    for bloc in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", texte, re.S):
        P = {}; ex = []
        for l in bloc.strip().splitlines():
            if ":" not in l: continue
            k, v = l.split(":", 1); nom, _, params = k.partition(";")
            if nom == "EXDATE": ex += [(x, params) for x in v.split(",")]
            else: P[nom] = (v, params)
        if "DTSTART" not in P: continue
        try:
            d0, journee = _dt(*P["DTSTART"])
            d1 = _dt(*P["DTEND"])[0] if "DTEND" in P else d0 + (dt.timedelta(days=1) if journee else dt.timedelta(hours=1))
        except Exception:
            continue
        duree = d1 - d0
        dec = lambda s: s.replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";")
        base = {"titre": dec(P.get("SUMMARY", ("(sans titre)",))[0]), "lieu": dec(P.get("LOCATION", ("",))[0]), "journee": journee, "source": source, "couleur": couleur}
        debuts = [d0]
        if "RRULE" in P:
            try:
                from dateutil.rrule import rrulestr
                r = rrulestr(P["RRULE"][0], dtstart=d0, ignoretz=False)
                exs = set()
                for x, pr in ex:
                    try: exs.add(_dt(x, pr)[0])
                    except Exception: pass
                debuts = [x for x in r.between(debut - duree, fin, inc=True) if x not in exs]
            except Exception:
                pass
        for x in debuts:
            if x < fin and x + duree > debut: out.append(dict(base, debut=x.isoformat(), fin=(x + duree).isoformat()))
    return out


def abonnements():
    return config.charger().get("agenda_abonnements") or []


def maj_abonnements(force=False):
    """→ liste des agendas injoignables"""
    os.makedirs(CACHE, exist_ok=True); err = []
    for a in abonnements():
        f = os.path.join(CACHE, hashlib.md5(a["url"].encode()).hexdigest() + ".ics")
        if not force and os.path.exists(f) and time.time() - os.path.getmtime(f) < 1800: continue
        try:
            u = a["url"].replace("webcal://", "https://")
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "OS-XIII"}), timeout=30) as r: d = r.read()
            if b"BEGIN:VCALENDAR" in d: open(f, "wb").write(d)
            else: err.append(a["nom"])
        except Exception:
            err.append(a["nom"])
    return err


def evenements(debut, fin):
    L = []
    for e in locaux():
        try:
            L += [dict(e, debut=a.isoformat(), fin=z.isoformat(), source="local", couleur=COUL["local"]) for a, z in dates(e, debut, fin)]
        except Exception: pass
    for a in abonnements():
        f = os.path.join(CACHE, hashlib.md5(a["url"].encode()).hexdigest() + ".ics")
        try: L += lire_ics(open(f, encoding="utf-8", errors="replace").read(), debut, fin, a["nom"], a.get("couleur") or "#6aa8ff")
        except OSError: pass
    try:
        from . import agenda_sync
        L += agenda_sync.en_cache(debut, fin)
    except Exception: pass
    # jours de tournage (plan de travail de la Suite) et dates du projet actif
    try:
        from .widgets import dernier_lien
        o = dernier_lien("workplan") or {}
        for j in o.get("days") or []:
            d = dt.datetime.fromisoformat(j["date"]).replace(tzinfo=ICI)
            if debut <= d < fin:
                sc = ", ".join("%s %s" % (s.get("seq", ""), s.get("decor", "")) for s in (j.get("scenes") or [])[:4])
                L.append({"titre": "Tournage J%s%s" % (j.get("n", "?"), (" — " + (o.get("project") or {}).get("name", "")) if o.get("project") else ""), "debut": d.isoformat(),
                          "fin": (d + dt.timedelta(days=1)).isoformat(), "journee": True, "lieu": j.get("lieu") or "", "notes": sc, "source": "Plan de travail", "couleur": COUL["tournage"]})
    except Exception: pass
    # tâches et cartes datées d'Organiser (projet actif), tant qu'elles ne sont pas faites
    try:
        from . import studio_donnees as SD
        D = SD.Donnees(); A = [(t.get("echeance"), t.get("titre")) for t in D.taches() if t.get("statut") != "fait"]
        A += [(k.get("echeance"), k.get("titre")) for t in D.tableaux()["tableaux"] for c in t["colonnes"][:-1] for k in c["cartes"] if not str(k.get("id", "")).startswith("wp-")]
        for e, titre in A:
            j = SD.lire_date(e or "")
            if not j: continue
            d = dt.datetime.combine(j, dt.time(), ICI)
            if debut <= d < fin: L.append({"titre": titre or "Tâche", "debut": d.isoformat(), "fin": (d + dt.timedelta(days=1)).isoformat(), "journee": True, "lieu": "", "notes": D.projet, "source": "Organiser", "couleur": COUL["tache"]})
    except Exception as e: print("tâches dans l'agenda :", e, file=sys.stderr)
    # horaires de la feuille de service (CALL SHEETO) et du conducteur (CONDUCO)
    try:
        from . import horaires
        L += horaires.evenements(debut, fin, ICI)
    except Exception as e: print("horaires de la Suite :", e, file=sys.stderr)
    try:
        from . import projets
        pj = config.charger().get("projet_actif")
        f = projets.fiche_de(pj) if pj else None
        if f and f.get("debut"):
            d0 = dt.datetime.fromisoformat(f["debut"]).replace(tzinfo=ICI); d1 = dt.datetime.fromisoformat(f.get("fin") or f["debut"]).replace(tzinfo=ICI) + dt.timedelta(days=1)
            if d0 < fin and d1 > debut:
                L.append({"titre": "Projet « %s »" % (f.get("title") or pj), "debut": d0.isoformat(), "fin": d1.isoformat(), "journee": True, "lieu": f.get("lieu") or "", "source": "Projet XIII", "couleur": COUL["projet"]})
    except Exception: pass
    return sorted(L, key=lambda e: (not e.get("journee"), e["debut"]))


def exporter_ics(chemin):
    def f(x): return dt.datetime.fromisoformat(x).astimezone(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//OS XIII//Calendrier//FR"]
    for e in locaux():
        L += ["BEGIN:VEVENT", "UID:%s@os-xiii" % e["id"], "DTSTAMP:" + f(dt.datetime.now(ICI).isoformat()),
              ("DTSTART;VALUE=DATE:" + e["debut"][:10].replace("-", "")) if e.get("journee") else "DTSTART:" + f(e["debut"]),
              ("DTEND;VALUE=DATE:" + e["fin"][:10].replace("-", "")) if e.get("journee") else "DTEND:" + f(e["fin"]),
              "SUMMARY:" + e["titre"].replace(",", "\\,"), "LOCATION:" + (e.get("lieu") or "").replace(",", "\\,")]
        if e.get("repete") in REPETE:
            _n, freq, pas = REPETE[e["repete"]]; a = dt.datetime.fromisoformat(e["debut"]); nj = lambda x: x.replace("-", "")
            heure = lambda j: f(dt.datetime.combine(dt.date.fromisoformat(j), a.time(), ICI).isoformat())
            L += ["RRULE:FREQ=%s;INTERVAL=%d%s" % (freq, pas, ";UNTIL=" + (nj(e["jusqu"]) if e.get("journee") else heure(e["jusqu"])) if e.get("jusqu") else "")]
            L += [("EXDATE;VALUE=DATE:" + nj(x)) if e.get("journee") else "EXDATE:" + heure(x) for x in e.get("sauf") or []]
        L += ["END:VEVENT"]
    open(chemin, "w").write("\r\n".join(L + ["END:VCALENDAR"]) + "\r\n")


def rappels_a_venir(maintenant=None):
    """Événements locaux dont le rappel tombe dans la minute (utilisé par le bureau)."""
    n = maintenant or dt.datetime.now(ICI); R = []
    for e in locaux():
        if e.get("rappel") is None or e.get("journee"): continue
        try:
            avant = dt.timedelta(minutes=int(e["rappel"])); une = dt.timedelta(seconds=60)
            R += [dict(e, debut=a.isoformat(), fin=z.isoformat()) for a, z in dates(e, n + avant - une, n + avant + une) if n - une < a - avant <= n]
        except Exception: continue
    return R


class Calendrier(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="fr.xiii.calendrier"); a = dt.date.today(); self.mois = a.replace(day=1); self.jour = a

    def do_activate(self):
        if getattr(self, "win", None): self.win.present(); return
        preparer(".case-jour { border-radius: 12px; padding: 4px; min-height: 92px; background: alpha(currentColor, .035); }"
                 " .case-jour:hover { background: alpha(currentColor, .07); } .case-jour.choisi { background: alpha(@accent_bg_color, .2); }"
                 " .case-jour.hors { opacity: .45; } .num-jour { font-weight: 700; } .num-jour.auj { color: @accent_bg_color; text-decoration: underline; }"
                 " .pastille-ev { border-radius: 5px; padding: 0 5px; font-size: 13px; color: #111; }")
        self.win = Gtk.ApplicationWindow(application=self, title="Calendrier", default_width=1240, default_height=780)
        r = boite(False, 0); self.win.set_child(r)
        g = boite(True, 8, hexpand=True, margin_start=16, margin_end=12, margin_top=12, margin_bottom=12); r.append(g)
        h = boite(False, 8); self.l_mois = label("", "page-titre", hexpand=True); h.append(self.l_mois)
        h.append(bouton(None, "chevron-left", "plat", tip="Précédent", rappel=lambda: self.decaler(-1))); h.append(bouton("Aujourd'hui", None, "fantome", rappel=self.aujourdhui))
        h.append(bouton(None, "chevron-right", "plat", tip="Suivant", rappel=lambda: self.decaler(1))); h.append(bouton("Événement", "plus", "pilule", rappel=lambda: self.editer(None)))
        h.append(bouton(None, "settings", "plat", tip="Agendas Google, Outlook… et export", rappel=self.reglages)); g.append(h)
        self.grille = Gtk.Grid(column_homogeneous=True, row_homogeneous=True, column_spacing=6, row_spacing=6, vexpand=True); g.append(self.grille)
        r.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
        d = boite(True, 8, margin_start=12, margin_end=16, margin_top=16, margin_bottom=12); d.set_size_request(330, -1); r.append(d)
        self.l_jour = label("", "gras"); d.append(self.l_jour)
        sc = Gtk.ScrolledWindow(vexpand=True); self.liste = boite(True, 6); sc.set_child(self.liste); d.append(sc)
        self.etat = label("", "petit", "attenue", wrap=True); d.append(self.etat)
        k = Gtk.EventControllerKey(); k.connect("key-pressed", self.touche); self.win.add_controller(k)
        self.win.present(); self.rendu()
        self.synchro(False)
        GLib.timeout_add_seconds(900, lambda: (self.synchro(False), True)[1])

    def synchro(self, force=True):
        from . import agenda_sync
        S.en_fond(lambda: maj_abonnements(force) + agenda_sync.synchroniser(force),
                  lambda e: (self.etat.set_text(("Problème : " + " ; ".join(e)) if isinstance(e, list) and e else ("Synchronisé à " + time.strftime("%H:%M") if agenda_sync.comptes() else "")), self.rendu()))

    def touche(self, c, kv, *a):
        if kv == Gdk.KEY_Page_Up: self.decaler(-1)
        elif kv == Gdk.KEY_Page_Down: self.decaler(1)
        elif kv in (Gdk.KEY_Left, Gdk.KEY_Right, Gdk.KEY_Up, Gdk.KEY_Down):
            self.jour += dt.timedelta(days={Gdk.KEY_Left: -1, Gdk.KEY_Right: 1, Gdk.KEY_Up: -7, Gdk.KEY_Down: 7}[kv])
            self.mois = self.jour.replace(day=1); self.rendu()
        elif kv in (Gdk.KEY_n, Gdk.KEY_N): self.editer(None)
        else: return False
        return True

    def decaler(self, n):
        m = self.mois.month - 1 + n; self.mois = dt.date(self.mois.year + m // 12, m % 12 + 1, 1); self.rendu()

    def aujourdhui(self):
        self.jour = dt.date.today(); self.mois = self.jour.replace(day=1); self.rendu()

    def rendu(self):
        self.l_mois.set_text("%s %d" % (MOIS[self.mois.month - 1].capitalize(), self.mois.year))
        c = self.grille.get_first_child()
        while c: n = c.get_next_sibling(); self.grille.remove(c); c = n
        for i, j in enumerate(JOURS): self.grille.attach(label(j, "petit", "attenue", xalign=0.5), i, 0, 1, 1)
        d0 = self.mois - dt.timedelta(days=self.mois.weekday())
        deb = dt.datetime.combine(d0, dt.time(), ICI); fin = deb + dt.timedelta(days=42)
        E = evenements(deb, fin); self.E = E
        auj = dt.date.today()
        for k in range(42):
            jour = d0 + dt.timedelta(days=k)
            b = Gtk.Button(); b.add_css_class("case-jour"); b.add_css_class("plat")
            if jour.month != self.mois.month: b.add_css_class("hors")
            if jour == self.jour: b.add_css_class("choisi")
            v = boite(True, 2, valign=Gtk.Align.START); v.append(label(str(jour.day), *(("num-jour", "auj") if jour == auj else ("num-jour",)), xalign=0))
            ev = self.du_jour(jour)
            for e in ev[:3]:
                p = label(("" if e.get("journee") else dt.datetime.fromisoformat(e["debut"]).strftime("%H:%M ")) + e["titre"], "pastille-ev", ellipsize=True, xalign=0)
                css = Gtk.CssProvider(); css.load_from_string("label { background: %s; }" % e["couleur"]); p.get_style_context().add_provider(css, 800); v.append(p)
            if len(ev) > 3: v.append(label("+ %d" % (len(ev) - 3), "petit", "attenue"))
            b.set_child(v); b.connect("clicked", lambda _b, jour=jour: (setattr(self, "jour", jour), self.rendu()))
            g = Gtk.GestureClick(); g.connect("pressed", lambda g_, n, x, y, jour=jour: (setattr(self, "jour", jour), self.editer(None)) if n == 2 else None); b.add_controller(g)
            self.grille.attach(b, k % 7, 1 + k // 7, 1, 1)
        self.rendu_jour()

    def du_jour(self, jour):
        a = dt.datetime.combine(jour, dt.time(), ICI); z = a + dt.timedelta(days=1)
        return [e for e in self.E if dt.datetime.fromisoformat(e["debut"]) < z and dt.datetime.fromisoformat(e["fin"]) > a]

    def rendu_jour(self):
        j = self.jour; self.l_jour.set_text("%s %d %s %d" % (["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"][j.weekday()], j.day, MOIS[j.month - 1], j.year))
        vider(self.liste); L = self.du_jour(j)
        if not L: self.liste.append(etat_vide("calendar-days", "Rien de prévu", "Double-cliquez sur un jour, ou utilisez « Événement »."))
        for e in L:
            c = boite(True, 2, "carte")
            h = boite(False, 8); d = Gtk.DrawingArea(); d.set_size_request(10, 10); rg = Gdk.RGBA(); rg.parse(e["couleur"])
            d.set_draw_func(lambda a, cr, w, hh, rg=rg: (cr.set_source_rgba(rg.red, rg.green, rg.blue, 1), cr.arc(5, 5, 5, 0, 6.3), cr.fill())); h.append(d)
            h.append(label(e["titre"], "gras", hexpand=True, wrap=True))
            if e["source"] == "local" or e.get("modifiable"): h.append(bouton(None, "pencil", "plat", tip="Modifier", taille=13, rappel=lambda e=e: self.editer(e)))
            c.append(h)
            quand = "Toute la journée" if e.get("journee") else "%s – %s" % (dt.datetime.fromisoformat(e["debut"]).strftime("%H:%M"), dt.datetime.fromisoformat(e["fin"]).strftime("%H:%M"))
            c.append(label(quand + " · " + ("Mon agenda (cet ordinateur)" if e["source"] == "local" else e["source"]), "petit", "attenue"))
            if e.get("lieu"): c.append(label("📍 " + e["lieu"], "petit", wrap=True))
            if e.get("notes"): c.append(label(e["notes"], "petit", "attenue", wrap=True))
            self.liste.append(c)

    def editer(self, e):
        ce_jour = e["debut"][:10] if e and e.get("repete") else None          # un rendez-vous qui se répète s'ouvre sur toute la série
        if ce_jour: e = next((x for x in locaux() if x.get("id") == e.get("id")), e)
        d = Gtk.Window(transient_for=self.win, modal=True, title="Événement", default_width=440); v = boite(True, 10, margin_top=16, margin_bottom=16, margin_start=16, margin_end=16); d.set_child(v)
        jour = dt.datetime.fromisoformat(e["debut"]).date() if e else self.jour
        titre = Gtk.Entry(text=e["titre"] if e else "", placeholder_text="Titre (ex. Repérage, Réunion de prod…)"); v.append(titre)
        date = Gtk.Entry(text=jour.strftime("%d/%m/%Y"), placeholder_text="JJ/MM/AAAA"); v.append(date)
        journee = Gtk.CheckButton(label="Toute la journée", active=bool(e and e.get("journee"))); v.append(journee)
        h = boite(False, 8); h0 = Gtk.Entry(text=dt.datetime.fromisoformat(e["debut"]).astimezone(ICI).strftime("%H:%M") if e and not e.get("journee") else "09:00", width_chars=6)
        h1 = Gtk.Entry(text=dt.datetime.fromisoformat(e["fin"]).astimezone(ICI).strftime("%H:%M") if e and not e.get("journee") else "10:00", width_chars=6)
        h.append(label("De")); h.append(h0); h.append(label("à")); h.append(h1); v.append(h)
        journee.connect("toggled", lambda w: h.set_sensitive(not w.get_active())); h.set_sensitive(not journee.get_active())
        lieu = Gtk.Entry(text=(e or {}).get("lieu", ""), placeholder_text="Lieu"); v.append(lieu)
        rap = Gtk.DropDown.new_from_strings(["Pas de rappel", "5 min avant", "15 min avant", "1 h avant", "1 jour avant"]); R = [None, 5, 15, 60, 1440]
        rap.set_selected(R.index((e or {}).get("rappel", 15)) if (e or {}).get("rappel", 15) in R else 2); v.append(rap)
        CR = [None] + list(REPETE); rep = Gtk.DropDown.new_from_strings(["Ne se répète pas"] + [x[0] for x in REPETE.values()]); rep.set_selected(CR.index((e or {}).get("repete")) if (e or {}).get("repete") in CR else 0); v.append(rep)
        jusqu = Gtk.Entry(text=dt.date.fromisoformat(e["jusqu"]).strftime("%d/%m/%Y") if e and e.get("jusqu") else "", placeholder_text="JJ/MM/AAAA (facultatif)", hexpand=True); h_j = boite(False, 8); h_j.append(label("Jusqu'au")); h_j.append(jusqu); v.append(h_j)
        from . import agenda_sync
        cibles = [("local", None, None, "Mon agenda (sur cet ordinateur)")]
        for c in agenda_sync.comptes():
            for ag in c.get("agendas") or []:
                if ag.get("ecriture"): cibles.append(("compte", c, ag["id"], "%s · %s" % (c["nom"], ag["nom"])))
        if e and e.get("compte"):
            cibles = [x for x in cibles if x[1] and x[1]["id"] == e["compte"] and x[2] == e["cal"]] or cibles
        dd_cal = Gtk.DropDown.new_from_strings([x[3] for x in cibles])
        pref = config.charger().get("agenda_defaut")
        if not e: dd_cal.set_selected(next((k for k, x in enumerate(cibles) if x[1] and "%s|%s" % (x[1]["id"], x[2]) == pref), 0))
        if len(cibles) > 1: v.append(dd_cal)
        def voir_rep(*_a): loc = cibles[dd_cal.get_selected()][0] == "local"; rep.set_visible(loc); h_j.set_visible(loc and rep.get_selected() > 0)          # Google, Outlook… : la série se crée chez eux
        rep.connect("notify::selected", voir_rep); dd_cal.connect("notify::selected", voir_rep); voir_rep()
        err = label("Vos changements s'appliquent à toute la série." if ce_jour else "", "petit", "attenue"); v.append(err)
        def ok():
            try:
                j = dt.datetime.strptime(date.get_text().strip(), "%d/%m/%Y").date()
                if journee.get_active(): a = dt.datetime.combine(j, dt.time(), ICI); z = a + dt.timedelta(days=1)
                else:
                    a = dt.datetime.combine(j, dt.datetime.strptime(h0.get_text().strip(), "%H:%M").time(), ICI); z = dt.datetime.combine(j, dt.datetime.strptime(h1.get_text().strip(), "%H:%M").time(), ICI)
                    if z <= a: z += dt.timedelta(days=1)
                fin_s = dt.datetime.strptime(jusqu.get_text().strip(), "%d/%m/%Y").date() if h_j.get_visible() and jusqu.get_text().strip() else None
                if fin_s and fin_s < j: err.set_text("La série finit avant de commencer."); return
            except ValueError:
                err.set_text("Date (JJ/MM/AAAA) ou heure (HH:MM) à corriger."); return
            ev = {"titre": titre.get_text().strip() or "Sans titre", "debut": a.isoformat(), "fin": z.isoformat(), "journee": journee.get_active(), "lieu": lieu.get_text().strip(), "rappel": R[rap.get_selected()]}
            cib = cibles[dd_cal.get_selected()]; self.jour = j; self.mois = j.replace(day=1)
            if cib[0] == "local":
                if rep.get_selected(): ev.update({"repete": CR[rep.get_selected()], "sauf": (e or {}).get("sauf") or []}, **({"jusqu": fin_s.isoformat()} if fin_s else {}))
                L = [x for x in locaux() if not e or x.get("id") != e.get("id")]
                L.append(dict(ev, id=(e or {}).get("id") or uuid.uuid4().hex[:12])); sauver(L); d.close(); self.rendu(); return
            config.modifier(_histo=False, agenda_defaut="%s|%s" % (cib[1]["id"], cib[2]))
            err.set_text("Enregistrement dans %s…" % cib[1]["nom"])
            def fond(): agenda_sync.enregistrer(cib[1], cib[2], ev, (e or {}).get("ext")); return agenda_sync.synchroniser(True)
            S.en_fond(fond, lambda r: err.set_text("Échec : %s. Réessayez ; si ça persiste, lancez Diagnostic." % r) if isinstance(r, Exception) else (d.close(), self.rendu()))
        b = boite(False, 8, halign=Gtk.Align.END)
        def suppr():
            if not e.get("compte"): sauver([x for x in locaux() if x.get("id") != e.get("id")]); d.close(); self.rendu(); return
            c = next((x for x in agenda_sync.comptes() if x["id"] == e["compte"]), None)
            if not c: return
            err.set_text("Suppression…")
            S.en_fond(lambda: (agenda_sync.supprimer(c, e["cal"], e["ext"]), agenda_sync.synchroniser(True)), lambda r: err.set_text("Échec : %s. Réessayez ; si ça persiste, lancez Diagnostic." % r) if isinstance(r, Exception) else (d.close(), self.rendu()))
        def sauf():
            L = locaux(); x = next(x for x in L if x.get("id") == e.get("id")); x["sauf"] = sorted(set(x.get("sauf") or []) | {ce_jour}); sauver(L); d.close(); self.rendu()
        if ce_jour: b.append(bouton("Retirer le " + dt.date.fromisoformat(ce_jour).strftime("%d/%m"), None, "plat", rappel=sauf))
        if e: b.append(bouton("Supprimer la série" if ce_jour else "Supprimer", "trash-2", "plat", rappel=suppr))
        b.append(bouton("Annuler", None, "fantome", rappel=d.close)); b.append(bouton("Enregistrer", None, "pilule", rappel=ok)); v.append(b)
        d.present(); titre.grab_focus()

    def reglages(self):
        d = Gtk.Window(transient_for=self.win, modal=True, title="Agendas", default_width=560); v = boite(True, 10, margin_top=16, margin_bottom=16, margin_start=16, margin_end=16); d.set_child(v)
        from . import agenda_sync
        v.append(label("Comptes connectés (lecture et écriture)", "gras"))
        zc = boite(True, 4); v.append(zc); ec = label("", "petit", "attenue", wrap=True)
        def lister_c():
            vider(zc)
            for c in agenda_sync.comptes():
                r = boite(False, 8, "reglage"); t = boite(True, 0, hexpand=True); t.append(label(c["nom"], "gras"))
                t.append(label(", ".join(a["nom"] for a in c.get("agendas") or []), "petit", "attenue", wrap=True)); r.append(t)
                r.append(bouton("Déconnecter", None, "plat", rappel=lambda c=c: (agenda_sync.sauver_comptes([x for x in agenda_sync.comptes() if x["id"] != c["id"]]), lister_c(), self.rendu()))); zc.append(r)
        lister_c()
        ids = agenda_sync.identifiants()
        def connecter(f):
            ec.set_text("Connexion dans le navigateur… (revenez ici après avoir accepté)")
            S.en_fond(agenda_sync.oauth, lambda r: (ec.set_text(("Échec : %s. Réessayez ; si ça persiste, lancez Diagnostic." % r) if isinstance(r, Exception) else "Connecté : %s ✓" % r["nom"]), lister_c(), self.synchro(True)), f)
        b = boite(False, 8)
        bg = bouton("Google Agenda", "calendar-days", "pilule", rappel=lambda: connecter("google")); bg.set_sensitive(bool(ids.get("google_client_id"))); b.append(bg)
        bo = bouton("Outlook / Microsoft 365", "calendar-days", "pilule", rappel=lambda: connecter("outlook")); bo.set_sensitive(bool(ids.get("microsoft_client_id"))); b.append(bo); v.append(b)
        if not ids.get("google_client_id") or not ids.get("microsoft_client_id"):
            ex = Gtk.Expander(label="Préparer la connexion Google / Outlook (une seule fois)"); ev = boite(True, 6, margin_top=8); ex.set_child(ev); v.append(ex)
            ev.append(label("Google et Microsoft demandent qu'une application déclare son identifiant avant de pouvoir écrire dans un agenda. Tant qu'OS XIII n'est pas publié avec le sien, "
                            "créez le vôtre (gratuit, 5 minutes) :\n• Google : console.cloud.google.com › nouveau projet › activer « Google Calendar API » › Identifiants › "
                            "« ID client OAuth » de type « Application de bureau » ; écran de consentement en mode Test avec votre adresse comme testeur.\n"
                            "• Microsoft : entra.microsoft.com › Inscriptions d'applications › Nouvelle › « Comptes de n'importe quel annuaire et comptes Microsoft personnels » ; "
                            "Authentification › plateforme « Applications mobiles et de bureau » › URI http://localhost ; « Autoriser les flux clients publics » : Oui.", "petit", "attenue", wrap=True))
            gid = Gtk.Entry(placeholder_text="Google : ID client (….apps.googleusercontent.com)", text=ids.get("google_client_id", "")); ev.append(gid)
            gsec = Gtk.PasswordEntry(show_peek_icon=True); gsec.set_text(ids.get("google_client_secret", "")); gsec.set_property("placeholder-text", "Google : code secret du client"); ev.append(gsec)
            mid = Gtk.Entry(placeholder_text="Microsoft : ID d'application (client)", text=ids.get("microsoft_client_id", "")); ev.append(mid)
            ev.append(bouton("Enregistrer", None, "fantome", rappel=lambda: (config.modifier(google_client_id=gid.get_text().strip(), google_client_secret=gsec.get_text().strip(),
                                                                                              microsoft_client_id=mid.get_text().strip()), d.close(), self.reglages())))
        v.append(label("iCloud, Nextcloud, Synology Calendar, Fastmail (CalDAV)", "petit", "gras"))
        hc = boite(False, 6); typ = Gtk.DropDown.new_from_strings(["iCloud", "Nextcloud", "Synology", "Fastmail", "Autre (adresse CalDAV)"]); hc.append(typ)
        hote = Gtk.Entry(placeholder_text="Adresse du serveur (Nextcloud, Synology ou autre)", hexpand=True); hc.append(hote); v.append(hc)
        hc2 = boite(False, 6); util = Gtk.Entry(placeholder_text="Identifiant / adresse e-mail", hexpand=True); mdp = Gtk.PasswordEntry(show_peek_icon=True, hexpand=True)
        mdp.set_property("placeholder-text", "Mot de passe (iCloud : mot de passe pour app)"); hc2.append(util); hc2.append(mdp); v.append(hc2)
        def caldav():
            k = ["icloud", "nextcloud", "synology", "fastmail", "autre"][typ.get_selected()]; h = hote.get_text().strip().replace("https://", "").rstrip("/")
            serveur = agenda_sync.SERVEURS.get(k, "https://{hote}/").format(hote=h) if k != "autre" else hote.get_text().strip()
            if "{" in serveur or (k in ("nextcloud", "synology", "autre") and not h): ec.set_text("Indiquez l'adresse du serveur."); return
            ec.set_text("Connexion…")
            S.en_fond(agenda_sync.caldav_connecter, lambda r: (ec.set_text(("Échec : %s. Réessayez ; si ça persiste, lancez Diagnostic." % r) if isinstance(r, Exception) else "Connecté : %s ✓" % r["nom"]), lister_c(), self.synchro(True)),
                      serveur, util.get_text().strip(), mdp.get_text(), ["iCloud", "Nextcloud", "Synology", "Fastmail", None][typ.get_selected()])
        v.append(bouton("Connecter", None, "fantome", rappel=caldav)); v.append(ec)
        v.append(Gtk.Separator(margin_top=8, margin_bottom=8))
        v.append(label("Agendas en lecture seule (adresse iCal)", "gras"))
        v.append(label("Collez l'adresse iCal de l'agenda : Google Agenda › Paramètres de l'agenda › « Adresse secrète au format iCal » ; "
                       "Outlook › Paramètres › Calendriers partagés › « Publier un calendrier » › lien ICS. Affichés en lecture seule, mis à jour toutes les 30 minutes.", "petit", "attenue", wrap=True))
        zone = boite(True, 4); v.append(zone)
        def lister():
            vider(zone)
            for a in abonnements():
                r = boite(False, 8, "reglage"); r.append(label(a["nom"], "gras", hexpand=True))
                r.append(bouton(None, "trash-2", "plat", tip="Supprimer", rappel=lambda a=a: (config.modifier(agenda_abonnements=[x for x in abonnements() if x["url"] != a["url"]]), lister(), self.rendu()))); zone.append(r)
        lister()
        nom = Gtk.Entry(placeholder_text="Nom (ex. Agenda Google pro)"); url = Gtk.Entry(placeholder_text="https://calendar.google.com/calendar/ical/…/basic.ics"); v.append(nom); v.append(url)
        etat = label("", "petit", "attenue", wrap=True)
        def ajouter():
            u = url.get_text().strip()
            if not u.startswith(("http", "webcal")): etat.set_text("Adresse iCal attendue (https://… ou webcal://…)."); return
            couleurs = ["#6aa8ff", "#5fd39a", "#ef6b6b", "#a371f7", "#ffca28"]
            config.modifier(agenda_abonnements=abonnements() + [{"nom": nom.get_text().strip() or "Agenda", "url": u, "couleur": couleurs[len(abonnements()) % 5]}])
            etat.set_text("Lecture de l'agenda…"); nom.set_text(""); url.set_text(""); lister()
            S.en_fond(maj_abonnements, lambda e: (etat.set_text("Ajouté ✓" if not e else "Agenda injoignable : vérifiez l'adresse"), self.rendu()), True)
        v.append(bouton("Ajouter cet agenda", "plus", "pilule", rappel=ajouter)); v.append(etat)
        v.append(label("Mon agenda", "gras"))
        def export():
            p = os.path.join(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS) or os.path.expanduser("~"), "Agenda XIII.ics"); exporter_ics(p)
            etat.set_text("Exporté : %s — à importer dans Google Agenda, Outlook ou la Suite XIII." % p)
        v.append(bouton("Exporter mon agenda (.ics)", "download", "fantome", rappel=export))
        d.present()


def main():
    sys.exit(Calendrier().run(sys.argv[:1]))
