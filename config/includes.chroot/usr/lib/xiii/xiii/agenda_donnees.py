# OS XIII — l'agenda sans sa fenêtre : rendez-vous de ce PC et leurs répétitions, iCal, jours de tournage, tâches datées, rappels.
# agenda.py (Calendrier) y prend tout ; GUSTAVE aussi, qui s'en sert ainsi sur Windows, Mac et les autres Linux, où il n'y a pas GTK.
# Application développée par Matthieu Lamotte.
import os, sys, json, re, time, hashlib, datetime as dt, urllib.request
from zoneinfo import ZoneInfo
from . import config

LOCAL = os.path.expanduser("~/.local/share/xiii/agenda.json")
CACHE = os.path.expanduser("~/.cache/xiii/agenda")
class _Montre(dt.tzinfo):
    """L'heure de ce PC, été et hiver compris, là où le système ne donne pas le nom du fuseau (Windows)."""
    def _d(self, x):
        try: return time.localtime(time.mktime((x.year, x.month, x.day, x.hour, x.minute, x.second, 0, 0, -1)))
        except (OverflowError, ValueError, OSError): return time.localtime(0)
    def utcoffset(self, x): return dt.timedelta(seconds=self._d(x).tm_gmtoff)
    def dst(self, x): return dt.timedelta(hours=1) if self._d(x).tm_isdst > 0 else dt.timedelta(0)
    def tzname(self, x): return self._d(x).tm_zone
    def fromutc(self, x):
        u = x.replace(tzinfo=dt.timezone.utc)
        try: g = time.localtime(u.timestamp()).tm_gmtoff
        except (OverflowError, ValueError, OSError): g = time.localtime(0).tm_gmtoff
        return (u + dt.timedelta(seconds=g)).replace(tzinfo=self)
def _fuseau():
    try: return ZoneInfo(os.path.realpath("/etc/localtime").split("zoneinfo/", 1)[1])
    except Exception: return _Montre()
ICI = _fuseau()
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
JOURS = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
COUL = {"local": "#f0b378", "tournage": "#ef6b6b", "projet": "#a371f7", "tache": "#4c7ef3"}


def locaux():
    try: return json.load(open(LOCAL, encoding="utf-8"))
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
    open(chemin, "w", encoding="utf-8").write("\r\n".join(L + ["END:VCALENDAR"]) + "\r\n")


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


def rappeler():
    """Hors du bureau d'OS XIII : les rappels de la minute, dans les avis de GUSTAVE."""
    if not os.path.exists(LOCAL): return
    from . import avis
    for e in rappels_a_venir(): h = dt.datetime.fromisoformat(e["debut"]).strftime("%H:%M"); avis.dire("%s à %s" % (e["titre"], h), e.get("lieu") or "Dans %d min" % int(e["rappel"]), "info", "", "rdv-%s-%s" % (e["id"], e["debut"]))
