# OS XIII — le bilan du mois (GL23) : ce que GUSTAVE a fait, le temps gagné à peu près, et ce qui revient souvent et pourrait se faire tout seul.
#   repondre(d, texte)   « bilan du mois », « bilan du mois dernier », « bilan de décembre »        compter(a, m, espace)   les chiffres
# Tout est lu sur ce PC, sans modèle. Le temps gagné est une estimation, et le calcul est montré. Application développée par Matthieu Lamotte.
import datetime as dt, glob, json, os, re, time
from . import francais as F
from .francais import plat

MOIS = ("janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout", "septembre", "octobre", "novembre", "decembre"); NOMS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")
DEMANDE = re.compile(r"^\W*(?:(?:peux|veux)[- ]tu |tu peux )?(?:(?:fais|donne|montre|dis|prepare)[- ]?(?:moi )?)?(?:le |mon |ton |un )?bilan (?:(?:du |de ce |de mon )?mois(?P<avant> dernier| passe| precedent)?|(?:du mois )?d(?:e |')(?P<m>%s)(?: (?P<a>20\d\d))?)(?: s'il te plait| stp)?\W*$" % "|".join(MOIS))
# minutes épargnées par geste, à la louche : (motif du nom d'outil, ce que c'est, minutes)
GAGNE = [(re.compile(r), n, m) for r, n, m in ((r"document|presentation|diapo|tableur|devis|feuille", "documents écrits", 12), (r"renommer_en_lot|ranger|trier", "rangements", 6), (r"image|retouch", "images", 5), (r"creer_page|programme|projet_", "pages et code", 8), (r"convert|video|extraire", "conversions", 4), (r"evenement|tache|memo|rappel", "rendez-vous et tâches", 1), (r"", "autres gestes", .5))]
COURT = re.compile(r"^\W*(?:oui|non|ok|merci|continue|vas[- ]y|salut|bonjour|bonsoir|encore|stop|parfait|super)\b.{0,20}$"); VIDES = set("avec dans pour cette moi mon mes les des une est que qui sur fais fait peux veux plait tout toute plus".split())
def _mots(t): return frozenset(m for m in re.findall(r"[a-z]{3,}", plat(t)) if m not in VIDES)
def compter(a, m, espace=""):
    from . import cerveau as C, espaces_travail as ET, mesures, registre
    deb = dt.datetime(a, m, 1); fin = dt.datetime(a + m // 12, m % 12 + 1, 1); dans = ET.tous(); Q = []; convs = set()
    for f in sorted(glob.glob(os.path.join(C.HISTO, "%04d%02d*.json" % (a, m)))):
        i = os.path.basename(f)[:-5]
        if dans.get(i, "") != espace: continue
        try: M = json.load(open(f, encoding="utf-8"))["messages"]; j = dt.datetime.strptime(i[:8], "%Y%m%d").date()
        except (OSError, ValueError, KeyError, TypeError): continue
        L = [x["content"] for x in M if isinstance(x, dict) and x.get("role") == "user" and x.get("content")]; Q += [(j, re.sub(r"\n?^Fichier joint : .+$", "", t, flags=re.M).strip()) for t in L]; L and convs.add(i)
    G_ = {}; n = 0
    for x in [] if espace else registre.lire(n=100000):               # le journal ne sait pas de quel espace vient un geste
        if x.get("etat") == "fait" and not x.get("annule") and deb.timestamp() <= x["t"] < fin.timestamp() and x.get("outil") != "grande_ia": n += 1; k = next(g for g in GAGNE if g[0].search(x.get("outil") or "")); G_[k[1]] = G_.get(k[1], 0) + 1
    I = {}
    if not espace:
        with mesures._un:
            for j, c in mesures._lire()["jours"].items():
                if j.startswith("%04d-%02d" % (a, m)):
                    for k, v in c.items(): I[k or "gustave"] = I.get(k or "gustave", 0) + v.get("n", 0)
    return {"convs": len(convs), "questions": len(Q), "gestes": G_, "n": n, "minutes": sum(G_[g[1]] * g[2] for g in GAGNE if g[1] in G_), "ias": sorted(I.items(), key=lambda x: -x[1]), "Q": Q}
def repetees(Q):
    """[(phrase, fois, jour de la semaine ou None)] : la même demande, trois jours différents au moins."""
    P = []
    for j, t in Q:
        if COURT.match(plat(t)) or not 8 < len(t) < 220: continue
        M = _mots(t)
        if len(M) < 2: continue
        g = next((g for g in P if len(M & g["M"]) >= .7 * len(M | g["M"])), None)
        if g: g["L"].append((j, t))
        else: P.append({"M": M, "L": [(j, t)]})
    R = []
    for g in P:
        J = sorted({j for j, _t in g["L"]})
        if len(J) < 3: continue
        W = [j.weekday() for j in J]; w = max(set(W), key=W.count); R.append((g["L"][-1][1], len(J), w if W.count(w) >= .7 * len(W) else None))
    return sorted(R, key=lambda x: -x[1])[:3]
def _duree(m): return "%d min" % round(m) if m < 60 else "%d h" % round(m / 60) if m >= 600 else "%d h %02d" % (m // 60, round(m % 60)) if round(m % 60) else "%d h" % (m // 60)
def ecrire(a, m, x, nom=""):
    from . import equipe as EQ, programmes as P
    t = "## %s%s %d" % ("Bilan de " if NOMS[m - 1][0] not in "ao" else "Bilan d'", NOMS[m - 1], a) + (", espace « %s »" % nom if nom else "")
    if not x["questions"] and not x["n"]: return t + "\n\nRien ce mois-là : je n'ai pas de conversation ni de geste à compter."
    s = lambda n: "s" * (n > 1); T = [t, "**%d question%s** dans %d conversation%s%s." % (x["questions"], s(x["questions"]), x["convs"], s(x["convs"]), ", et **%d geste%s** sur ton PC" % (x["n"], s(x["n"])) if x["n"] else "")]
    if x["gestes"]: T.append("**Ce que j'ai fait**\n" + "\n".join("- %s : %d" % (k[:1].upper() + k[1:], v) for k, v in sorted(x["gestes"].items(), key=lambda y: -y[1])))
    if x["minutes"] >= 5: T.append("**Temps gagné : environ %s.** C'est une estimation : %s." % (_duree(x["minutes"]), ", ".join("%s min par %s" % (("%g" % g[2]).replace(".", ","), {"documents écrits": "document", "rangements": "rangement", "images": "image", "pages et code": "page ou programme", "conversions": "conversion", "rendez-vous et tâches": "rendez-vous ou tâche", "autres gestes": "autre geste"}[g[1]]) for g in GAGNE if g[1] in x["gestes"])))
    I = [(EQ.NOMS.get(k, "GUSTAVE" if k.lower() == "gustave" else k), v) for k, v in x["ias"]][:5]
    if len(I) > 1: T.append("**Qui a répondu**\n\n```graphique\n%s\n```" % "\n".join("%s : %d" % y for y in I))
    R = repetees(x["Q"])
    if R: T.append("**Ce qui revient souvent**\n" + "\n".join("- « %s », %d fois. Je peux le faire tout seul : dis « %s, %s »." % (q.rstrip(" .?!")[:110], n, "Chaque %s à 9 h" % P.JOURS[w] if w is not None else "Chaque jour à 9 h", q[:1].lower() + q[1:].rstrip(" .?!")[:110]) for q, n, w in R))
    return "\n\n".join(T)
def repondre(d, texte):
    k = DEMANDE.match(plat(texte).strip())
    if not k: return None
    n = dt.date.today(); a, m = n.year, n.month
    if k.group("avant"): a, m = (a - 1, 12) if m == 1 else (a, m - 1)
    elif k.group("m"): m = MOIS.index(k.group("m")) + 1; a = int(k.group("a") or (a if m <= n.month else a - 1))
    from . import espaces_travail as ET
    e = ET.courant(); return ecrire(a, m, compter(a, m, e), next((x["nom"] for x in ET.liste() if x["id"] == e), ""))
