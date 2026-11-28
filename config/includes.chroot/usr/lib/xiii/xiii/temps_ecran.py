# OS XIII — temps d'écran (comme macOS / Bien-être numérique) : temps passé dans chaque appli au premier plan,
# par jour, sur 30 jours, et limites quotidiennes facultatives (une notification à la limite, rien n'est bloqué).
# La barre compte toutes les 30 s l'appli active ; l'écran verrouillé ou la veille ne comptent pas.
# Tout reste sur ce PC (~/.local/share/xiii/temps-ecran.json). Paramètres › Temps d'écran.
# Application développée par Matthieu Lamotte.
import os, json, datetime

FICHIER = os.path.expanduser("~/.local/share/xiii/temps-ecran.json")
GARDER = 30


def charger():
    try: return json.load(open(FICHIER))
    except Exception: return {}


def ajouter(appli, secondes, jour=None, d=None):
    """Ajoute du temps à l'appli (nom affiché) pour le jour ; renvoie le total du jour pour cette appli (secondes)."""
    d = charger() if d is None else d
    j = (jour or datetime.date.today()).isoformat()
    d.setdefault(j, {}); d[j][appli] = d[j].get(appli, 0) + secondes
    for k in sorted(d)[:-GARDER]: d.pop(k, None)
    os.makedirs(os.path.dirname(FICHIER), exist_ok=True)
    json.dump(d, open(FICHIER + ".tmp", "w"), ensure_ascii=False); os.replace(FICHIER + ".tmp", FICHIER)
    return d[j][appli]


def jour(j=None, d=None):
    d = charger() if d is None else d
    return sorted((d.get((j or datetime.date.today()).isoformat()) or {}).items(), key=lambda x: -x[1])


def semaine(d=None, fin=None):
    d = charger() if d is None else d; fin = fin or datetime.date.today()
    return [(fin - datetime.timedelta(days=k), sum((d.get((fin - datetime.timedelta(days=k)).isoformat()) or {}).values())) for k in range(6, -1, -1)]


def duree(s):
    s = int(s); h, m = s // 3600, s // 60 % 60
    return ("%d h %02d" % (h, m)) if h else ("%d min" % m if m else "< 1 min")
