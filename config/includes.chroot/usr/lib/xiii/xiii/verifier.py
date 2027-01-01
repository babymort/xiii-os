# OS XIII — « Faire vérifier » (ID3) : une autre IA relit la dernière réponse et dit ce qui ne va pas. Le bouton est sous chaque réponse ; « fais vérifier ta réponse » marche aussi.
#   repondre(d, texte)      la relecture de la dernière réponse, ou None si ce n'est pas la demande        relire(d, k, question, reponse)
# Qui relit : une autre IA reliée, avec l'accord habituel ; sinon un autre modèle de ce PC ; sinon le même, à froid, et c'est dit. Application développée par Matthieu Lamotte.
import re
from . import equipe as EQ, gustave as G, renfort as RF
from .francais import plat

DEMANDE = re.compile(r"^\W*(?:(?:peux|veux)[- ]tu |tu peux |s'il te plait,? )?(?:fai[st]|faire)(?: |-)(?:la |ca |le )?(?:verifier|relire|controler)(?: (?:cette|ta|la|ca)(?: derniere)?(?: reponse)?)?(?: par (?P<qui>\w+))?\W*$")
RAS = re.compile(r"^\W*(?:rien a (?:corriger|redire|signaler)|ras\b)", re.I)
CONSIGNE = "Tu relis la réponse d'une autre IA. Cherche seulement ce qui est faux, douteux, oublié ou contradictoire : faits, chiffres, dates, calculs, étapes manquantes. Réponds en français, en cinq points courts au plus, le plus grave d'abord, chacun avec la correction. Ne commente ni le style, ni ce qui est juste. Si tout est bon, écris seulement : Rien à corriger."
def relire(d, k, question, reponse, mod=""):
    try: return EQ.demander(d, k, "La question :\n<question>\n%s\n</question>\n\nLa réponse à relire :\n<reponse>\n%s\n</reponse>" % (question[:6000], reponse[:16000]), mod, systeme=CONSIGNE, tout=False)
    except (RF.Pas, OSError, RuntimeError) as e: d.ecran.outil("%s n'a pas pu relire : %s" % (EQ.NOMS[k], str(e)[:120])); return ""
def _autre_ici():
    from . import moteurs as MT
    a = G.lire_etat().get("actif"); L = [k for k, _p in ((k, G.PAR_CLE[k]) for k in G.PAR_CLE.tous()) if k != a and MT.present(k) and MT.cohabite(G.PAR_CLE[k])]; return max(L, key=lambda k: G.PAR_CLE[k][4], default="")
def repondre(d, texte):
    m = DEMANDE.match(plat(texte).strip())
    if not m: return None
    M = [x for x in d.messages[1:-1] if x["role"] in ("user", "assistant") and isinstance(x.get("content"), str) and x["content"].strip()]; i = next((i for i in range(len(M) - 1, 0, -1) if M[i]["role"] == "assistant" and len(M[i]["content"]) > 60), 0)
    if not i: return "Je n'ai pas encore de réponse à faire vérifier ici."
    q = next((x["content"] for x in reversed(M[:i]) if x["role"] == "user"), ""); par = M[i].get("renfort") or "gustave"; A = [k for k in RF.actives() if k != par and not RF.repos(k) and not RF.plein(k)]
    v = next((k for k, n in EQ.NOMS.items() if m.group("qui") and plat(n) == m.group("qui")), ""); A = [v] if v in A else A
    for k in A:
        passe = next((x["passe"] for x in EQ.liste(d) if x["id"] == k and x["on"]), "demander")
        if passe != "auto" and not d.ecran.autoriser("Faire relire cette réponse par %s ?\nLa question et la réponse partent chez %s, avec ton abonnement.\n\n%s" % (EQ.NOMS[k], EQ.CHEZ[k], M[i]["content"][:700])): continue
        d.ecran.etat("%s relit" % EQ.NOMS[k]); r = relire(d, k, q, M[i]["content"])
        if d.arret.is_set(): return ""
        if r: d.renfort = k; return "**Rien à corriger**, d'après %s." % EQ.NOMS[k] if RAS.search(r) else r + "\n\nDis « corrige » et je reprends ma réponse avec ces points."
    mod = _autre_ici() if par == "gustave" else ""; d.ecran.etat("%s relit" % (G.PAR_CLE[mod][1] if mod else "GUSTAVE")); r = relire(d, "gustave", q, M[i]["content"], mod)
    if not r: return "" if d.arret.is_set() else "Je n'ai pas réussi à la faire relire. Réessaie, ou relie une autre IA."
    qui = G.PAR_CLE[mod][1] if mod else ""; bas = "Relu par %s, un autre modèle de ce PC." % qui if mod else "Relu par le même modèle : il peut refaire la même erreur. Une autre IA reliée serait plus sûre." if par == "gustave" else "Relu par GUSTAVE."
    return ("**Rien à corriger.**" if RAS.search(r) else r) + "\n\n" + bas
