# OS XIII — horaires du jour venus de la Suite XIII : feuille de service (CALL SHEETO) et conducteur (CONDUCO).
# La Suite les envoie dès qu'ils changent (suite.py, message « horaires »), sans export à faire ; un fichier exporté ou reçu sert à défaut.
# Ils entrent dans l'agenda : Calendrier, « Ma journée », centre de notifications.
# Application développée par Matthieu Lamotte.
import os, re, glob, json, datetime as dt
from . import config

FICHIER = os.path.expanduser("~/.local/share/xiii/horaires-suite.json")
COUL = {"feuille": "#ef6b6b", "repas": "#8bc34a", "antenne": "#6aa8ff"}


def garder(m):
    """Écrit ce que la Suite envoie. Un outil jamais ouvert (vide) n'efface pas ce qui était connu."""
    d = lire(); f, c = m.get("feuille") or {}, m.get("conducteurs") or []
    if f.get("jours"): d["feuille"] = f
    if c: d["conducteurs"] = c
    if (m.get("scripte") or {}).get("plans"): d["scripte"] = m["scripte"]
    if d: config.ecrire_json(FICHIER, d, 0o600, ensure_ascii=False)


def lire():
    try: return json.load(open(FICHIER))
    except (OSError, ValueError): return {}


def exportes():
    """Dernière feuille de service enregistrée en fichier par CALL SHEETO, et dernier conducteur partagé par CONDUCO."""
    from .widgets import dossiers_xiii, dernier_lien
    L = [f for d in dossiers_xiii() for f in glob.glob(os.path.join(d, "**", "CALL SHEETO XIII*.json"), recursive=True)]; R = {}
    if L:
        try:
            p = json.load(open(max(L, key=os.path.getmtime), encoding="utf-8")).get("project") or {}
            R["feuille"] = {"nom": p.get("name", ""), "jours": [dict(date=d.get("date"), nom=d.get("title") or d.get("name"), times=d.get("times") or {}, lieu=((d.get("locations") or [{}])[0] or {}).get("name", ""), deroule=d.get("schedule") or []) for d in p.get("days") or []]}
        except (OSError, ValueError, AttributeError): pass
    c = (dernier_lien("rundown") or {}).get("conducteur") or {}
    if c.get("date") and c.get("start"): R["conducteurs"] = [{"nom": c.get("name", ""), "projet": "", "date": c["date"], "start": c["start"], "fin": c.get("end", "")}]
    return R


def secondes(h):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})(?::(\d{2}))?", re.sub(r"[hH.]", ":", str(h or "").strip()).rstrip(":")); return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3) or 0) if m else None


def fin_conducteur(c):
    """Fin d'antenne en secondes depuis minuit, calculée comme CONDUCO : heures fixes respectées, réserves et sujets coupés non comptés."""
    d = secondes(c["start"])
    if "items" not in c: f = secondes(c.get("fin")); return d if f is None else f + (86400 if f < d else 0)
    for i in c["items"]:
        if i.get("kind") == "header": continue
        if (h := secondes(i.get("hard"))) is not None: d = h if h >= d or d - h < 43200 else h + 86400          # après minuit
        if not i.get("reserve") and i.get("status") != "cut": d += i.get("dur") or 0
    return d


def jour(f, c, date):
    """Événements d'une date : [(début, fin, titre, sorte, lieu, notes)], en secondes depuis minuit (plus de 86400 : le lendemain)."""
    R = []
    for j in (f or {}).get("jours") or []:
        if (j.get("date") or "")[:10] != date: continue
        T = {k: secondes(v) for k, v in (j.get("times") or {}).items()}; g, p, l, w = (T.get(k) for k in ("general", "pat", "lunch", "wrap")); s0 = next((x for x in (g, p) if x is not None), None)
        if s0 is None: continue
        ap = lambda x: x if x is None or x >= s0 else x + 86400                  # tournage de nuit : la fin tombe le lendemain
        p, l, w = ap(p), ap(l), ap(w); lieu = j.get("lieu") or ""; notes = "\n".join("%s  %s" % (r.get("time", ""), " ".join(x for x in (r.get("seq"), r.get("desc")) if x)) for r in j.get("deroule") or [])
        nom = " — ".join(x for x in ((f or {}).get("nom"), j.get("nom")) if x); w = w if w is not None else max(x for x in (s0, p, l) if x is not None) + 3600
        if g is not None and p is not None and p > g: R.append((g, p, "Convocation, prêt à tourner à %02d:%02d" % (p // 3600 % 24, p // 60 % 60), "feuille", lieu, nom))
        d = p if p is not None else g
        if l is not None and d < l < w: R += [(d, l, "Tournage", "feuille", lieu, notes), (l, min(l + 3600, w), "Repas", "repas", lieu, "")]; d = l + 3600
        if d < w: R.append((d, w, "Tournage", "feuille", lieu, notes))
    for x in c or []:
        if (x.get("date") or "")[:10] == date and (d := secondes(x.get("start"))) is not None:
            e = fin_conducteur(x); R.append((d, max(e, d + 60), "Antenne : %s" % (x.get("projet") or x.get("nom") or "conducteur"), "antenne", "", x.get("nom") or ""))
    return R


def evenements(debut, fin, fuseau):
    d = lire(); L = []
    if not d.get("feuille") or not d.get("conducteurs"): d = dict(exportes(), **d)
    a = debut.astimezone(fuseau).date() - dt.timedelta(days=1)          # la veille : un tournage de nuit déborde
    while a <= fin.astimezone(fuseau).date():
        z = dt.datetime.combine(a, dt.time())
        for s, e, titre, sorte, lieu, notes in jour(d.get("feuille"), d.get("conducteurs"), a.isoformat()):
            d0, d1 = ((z + dt.timedelta(seconds=x)).replace(tzinfo=fuseau) for x in (s, e))
            if d0 < fin and d1 > debut: L.append({"titre": titre, "debut": d0.isoformat(), "fin": d1.isoformat(), "journee": False, "lieu": lieu, "notes": notes, "source": "CONDUCO" if sorte == "antenne" else "CALL SHEETO", "couleur": COUL[sorte]})
        a += dt.timedelta(days=1)
    return L
