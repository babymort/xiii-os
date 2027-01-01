# OS XIII — le point du matin (GL13) : l'agenda du jour, la météo, ce qui est en retard, les messages qui attendent. Tout est lu sur ce PC, sans modèle : rien d'inventé.
#   repondre(d, texte)      « fais-moi le point du matin », à la main ou programmé (« Chaque matin à 8 h, fais-moi le point du matin »)
# Application développée par Matthieu Lamotte.
import datetime as dt, re, sys
from .francais import plat

DEMANDE = re.compile(r"^\W*(?:(?:peux|veux)[- ]tu |tu peux )?(?:(?:fais|donne|dis|prepare)[- ]?(?:moi )?)?(?:le |mon |un )?(?:point|resume|brief|bilan)(?:[- ]moi)? (?:du matin|de ma journee|de la journee|du jour)(?: s'il te plait| stp)?\W*$|^\W*(?:qu'est-ce qui|quoi|c'est quoi ce qui) m'attend aujourd'hui\W*$")
def _part(nom, f):
    try: return f()
    except Exception as e: print("point du matin : %s : %r" % (nom, e), file=sys.stderr); return ""
def _agenda(j):
    from . import agenda_donnees as AG
    a = dt.datetime.combine(j, dt.time(), AG.ICI); L = AG.evenements(a, a + dt.timedelta(1)); h = lambda x: x[11:16].replace(":", " h ").replace(" h 00", " h")
    return "**Aujourd'hui**\n" + "\n".join("- %s%s%s" % ("" if e.get("journee") else h(e["debut"]) + " : ", e["titre"], ", " + e["lieu"] if e.get("lieu") else "") for e in L) if L else "**Aujourd'hui**, rien à ton agenda."
def _demain(j):
    from . import agenda_donnees as AG
    a = dt.datetime.combine(j + dt.timedelta(1), dt.time(), AG.ICI); L = [e for e in AG.evenements(a, a + dt.timedelta(1)) if not e.get("journee") and e["debut"][11:13] < "10"]
    return "Demain commence tôt : %s à %s." % (L[0]["titre"], L[0]["debut"][11:16].replace(":", " h ").replace(" h 00", " h")) if L else ""
def _taches(j):
    from .studio_donnees import Donnees
    T = [x for x in Donnees().taches() if x.get("statut") != "fait" and x.get("echeance")]; R = sorted((x for x in T if x["echeance"][:10] < j.isoformat()), key=lambda x: x["echeance"]); A = [x for x in T if x["echeance"][:10] == j.isoformat()]; t = []
    if A: t.append("**À faire aujourd'hui** : %s." % ", ".join(x["titre"] for x in A[:6]))
    if R: t.append("**En retard** : %s%s." % (", ".join("%s (%s)" % (x["titre"], dt.date.fromisoformat(x["echeance"][:10]).strftime("%d/%m")) for x in R[:5]), " et %d autre%s" % (len(R) - 5, "s" * (len(R) > 6)) if len(R) > 5 else ""))
    return "\n".join(t)
def _messages():
    from . import boite as B
    n = sum(v for v in B.non_lus(B.charger()).values() if v); return "**%d message%s** attend%s une réponse." % (n, "s" * (n > 1), "ent" * (n > 1)) if n else ""
def _meteo(d):
    from . import gustave as G, monde
    if G.reglage().get("web") == "non": return ""
    r = monde.repondre(d, "Quel temps fait-il aujourd'hui ?") or ""; r = re.sub(r"\n+Sources? ?:.*", "", r, flags=re.S).strip(); return r if re.search(r"°", r) else ""
def repondre(d, texte):
    if not DEMANDE.match(plat(texte).strip()): return None
    j = dt.date.today(); L = [_part("agenda", lambda: _agenda(j)), _part("taches", lambda: _taches(j)), _part("messages", _messages), _part("meteo", lambda: _meteo(d)), _part("demain", lambda: _demain(j))]
    if j.day == 1: L.append("Un nouveau mois commence : dis « bilan du mois dernier » pour voir ce que j'ai fait.")
    return "\n\n".join(x for x in L if x)
