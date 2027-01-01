# OS XIII — la réponse hybride (HY) : plusieurs IA pour une seule réponse.
#   addition    toutes reçoivent la question entière, en même temps. Une IA réunit leurs réponses en une seule, et signale les désaccords
#   relecture   la première répond, une autre relit, la première corrige
#   comparer    toutes répondent, et rien n'est réuni : les réponses se lisent côte à côte
#   séquençage  la question est découpée en parts ; chaque IA traite celle qui lui va le mieux, en même temps ; puis tout est assemblé
# Une IA qui lâche n'arrête pas les autres. Ce que chacune a répondu reste consultable sous la réponse.
# Application développée par Matthieu Lamotte.
import json, re, threading, time
from . import equipe as EQ, gustave as G, renfort as RF

FORCES = {"gustave": "ce qui touche à la personne, à ses habitudes et à son ordinateur ; les parts simples", "claude": "l'analyse, le raisonnement, les textes longs, le code, la relecture", "chatgpt": "les idées, le ton, les exemples, les explications grand public", "gemini": "les faits récents, les chiffres, les sources, la recherche sur le web", "grok": "l'actualité du jour et ce qui se dit sur X", "copilot": "les questions courtes sur du code", "opencode": "les questions simples", "kiro": "les questions sur du code"}
PART = {"type": "object", "properties": {"parts": {"type": "array", "minItems": 1, "maxItems": 6, "items": {"type": "object", "properties": {"ia": {"type": "string"}, "faire": {"type": "string"}}, "required": ["ia", "faire"]}}}, "required": ["parts"]}
SYNTHESE = """La personne a demandé :
<demande>
%s
</demande>

%s
%s

Écris la réponse à lui donner, en français, en la tutoyant. %s Enlève les répétitions, garde les détails utiles et les chiffres. Si deux réponses se contredisent, dis-le en une phrase et explique laquelle tu retiens. N'invente rien de plus. Ne raconte pas comment la réponse a été faite."""

def synthetiseur(P):
    """Qui réunit : le choix de la personne, sinon la plus capable de celles qui ont répondu. Un petit modèle local perdrait des morceaux en route."""
    v = EQ.hybride()["synthese"]
    if v != "auto" and (v == "gustave" or v in RF.actives() and not RF.repos(v)): return v
    k = G.lire_etat().get("actif")
    if k and not G.petit(k): return "gustave"
    return next((x for x in ("claude", "chatgpt", "gemini", "grok", "copilot", "kiro", "opencode") if x in P and not RF.repos(x)), "gustave")

def _ensemble(d, T):
    """[(ia, question)] posées en même temps. Rend [(ia, réponse)] pour celles qui ont répondu, dans l'ordre. Le modèle de ce PC et les autres ne se gênent pas."""
    R = {}; etats = {i: "réfléchit" for i in range(len(T))}; un = threading.Lock()
    def dire(): d.ecran.etat(", ".join("%s %s" % (EQ.NOMS[T[i][0]], e) for i, e in etats.items()))
    class Coupe(threading.Event):                                    # chaque programme a sa prise ; le bouton Arrêter les coupe tous
        prise = None
    C = [Coupe() for _ in T]
    def un_seul(i):
        k, q = T[i][:2]; mod = T[i][2] if len(T[i]) > 2 else ""
        try: R[i] = EQ.demander(d, k, q, mod, arret=C[i] if k != "gustave" else None)
        except (RF.Pas, OSError, RuntimeError) as e: d.ecran.outil("%s : %s" % (EQ.NOMS[k], str(e)[:160]))
        with un: etats[i] = "a fini" if R.get(i) else "n'a pas répondu"
        dire()
    F = [threading.Thread(target=un_seul, args=(i,), daemon=True) for i in range(len(T))]; dire(); [f.start() for f in F]
    while any(f.is_alive() for f in F):
        if d.arret.is_set():
            for c in C:
                c.set()
                try: c.prise and c.prise.shutdown()
                except OSError: pass
            break
        time.sleep(.1)
    [f.join(5) for f in F]; return [(T[i][0], R[i]) for i in range(len(T)) if R.get(i)]

def decouper(d, texte, P):
    """[(ia, consigne)] : les parts de la question. Vide si elle ne se découpe pas : on additionne alors."""
    chef = synthetiseur(P); q = """Découpe cette demande en parts à confier à des IA différentes, qui travailleront en même temps sans se voir.
<demande>
%s
</demande>
Les IA et ce qu'elles font le mieux :
%s
Règles : une part par IA au plus, de %d à %d parts, sans recouvrement ; ensemble elles couvrent toute la demande. Chaque consigne se comprend seule et rappelle le sujet. Si la demande est trop simple pour être découpée, rends une seule part.
Rends seulement du JSON : {"parts": [{"ia": "%s", "faire": "la consigne complète"}]}""" % (texte[:6000], "\n".join("- %s : %s" % (k, FORCES[k]) for k in P), 2, len(P), P[0])
    d.ecran.etat("Découpe la question")
    try: t = EQ.demander(d, chef, q)
    except (RF.Pas, OSError, RuntimeError): return []
    from .alpha import _lire_json
    L = []
    for x in _lire_json(t).get("parts") or []:
        k = str(x.get("ia", "")).lower().strip() if isinstance(x, dict) else ""
        if k in P and k not in [y[0] for y in L] and str(x.get("faire", "")).strip(): L.append((k, str(x["faire"]).strip()[:4000]))
    return L if len(L) > 1 else []

def reunir(d, texte, R, parts=False, chef=None, consigne="", mod=""):
    """La réponse unique, faite de toutes les autres."""
    if len(R) == 1 and not consigne: return R[0][1], R[0][0]
    chef = chef or synthetiseur([k for k, _r in R]); d.ecran.etat("%s réunit les réponses" % EQ.NOMS[chef])
    q = SYNTHESE % (texte[:6000], "Chaque IA a traité une part de la demande :" if parts else "Plusieurs IA ont répondu, chacune de son côté :", "\n\n".join('<reponse de="%s">\n%s\n</reponse>' % (EQ.NOMS[k], r[:14000]) for k, r in R), "Assemble les parts en un tout suivi." if parts else "Réunis ce que chacune apporte en une seule réponse complète.") + ("\n\nConsigne pour l'assemblage : " + consigne if consigne else "")
    for k in dict.fromkeys([chef] + [k for k, _r in R] + ["gustave"]):
        if d.arret.is_set(): break
        try: return EQ.demander(d, k, q, mod if k == chef else "", tout=False, flux=True), k
        except (RF.Pas, OSError, RuntimeError) as e: d.ecran.outil("%s n'a pas pu réunir les réponses : %s" % (EQ.NOMS[k], str(e)[:120]))
    return "\n\n".join("### %s\n%s" % (EQ.NOMS[k], r) for k, r in R), "gustave"

def repondre(d, texte):
    """La réponse hybride, ou None si moins de deux IA ont répondu à quelque chose."""
    P = [k for k in EQ.participants() if k == "gustave" or not RF.repos(k)]; mode = EQ.hybride()["mode"]
    if len(P) < 2: return None
    if mode == "relecture":
        from . import verifier
        d.ecran.outil("Hybride, relecture : %s écrit, %s relit" % (EQ.NOMS[P[0]], EQ.NOMS[P[1]])); R = _ensemble(d, [(P[0], texte)])
        if d.arret.is_set(): return ""
        if not R: return None
        r, avis = R[0][1], verifier.relire(d, P[1], texte, R[0][1])
        if avis and not verifier.RAS.search(avis): r2, _p = reunir(d, texte, [(P[0], r), (P[1], "Relecture, ce qui ne va pas :\n" + avis)], chef=P[0], consigne="Rends la première réponse, corrigée de ce que la relecture a trouvé de juste. Garde le reste tel quel."); r = r2 or r
        d.renfort = "hybride"
        if EQ.hybride()["montrer"]: d.voix = [{"par": P[0], "texte": R[0][1][:20000]}] + ([{"par": P[1], "texte": avis[:8000]}] if avis else [])
        return r
    d.ecran.outil("Hybride, %s : %s" % (EQ.MODES[mode][0].lower(), ", ".join(EQ.NOMS[k] for k in P))); T = decouper(d, texte, P) if mode == "sequence" else []
    if d.arret.is_set(): return ""
    if T:
        for k, f in T: d.ecran.outil("%s : %s" % (EQ.NOMS[k], re.sub(r"\s+", " ", f)[:140]))
    elif mode == "sequence": d.ecran.outil("Cette question ne se découpe pas : elles y répondent toutes")
    R = _ensemble(d, T or [(k, texte) for k in P])
    if d.arret.is_set(): return ""
    if not R: return None
    if mode == "comparer" and len(R) > 1:
        d.renfort = "hybride"; d.voix = [{"par": k, "texte": t[:20000], "cote": True} for k, t in R]; return "\n\n".join("### %s\n%s" % (EQ.NOMS[k], t) for k, t in R)
    r, _par = reunir(d, texte, R, bool(T)); d.renfort = "hybride"
    if EQ.hybride()["montrer"]: d.voix = [{"par": k, "texte": t[:20000]} for k, t in R]
    return r
