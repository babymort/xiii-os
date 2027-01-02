# OS XIII — les niveaux de réflexion de GUSTAVE : Faible, Moyen, Fort, Maximum, ou Auto.
# Un niveau règle quatre choses : le temps passé à réfléchir avant de répondre, le nombre d'allers-retours avec les outils, la relecture, et l'effort demandé aux grandes IA.
# Le temps de réflexion se compte en secondes, pas en mots : un T420 et une tour avec carte graphique ne réfléchissent pas à la même vitesse.
#   choisi()            le réglage de la personne
#   pour(d, texte)      le niveau de cette demande : ce qu'elle dit (« réfléchis bien »), sinon la conversation, sinon le réglage, sinon juger()
#   moteur(n, …)        ce qu'il faut envoyer au moteur
# Application développée par Matthieu Lamotte.
import re
from .francais import plat

NIVEAUX = {"auto": ("Auto", "GUSTAVE choisit selon la question."),
           "faible": ("Faible", "Répond tout de suite. Pour les questions simples."),
           "moyen": ("Moyen", "Réfléchit un peu quand la question le demande."),
           "fort": ("Fort", "Réfléchit moins d'une minute, puis relit sa réponse."),
           "maximum": ("Maximum", "Prend tout son temps : plusieurs pistes, puis une relecture par un autre modèle.")}
ORDRE = ("faible", "moyen", "fort", "maximum")
SECONDES = {"faible": 0, "repris": 12, "moyen": 6, "fort": 45, "maximum": 600}      # de réflexion avant de répondre, au plus. Jusqu'au 26/12 : 20 et 90, et chaque question un peu longue attendait vingt secondes sans un mot
SANS = ("micro", "mini")        # mesuré le 25/12, trois fois de suite : en réfléchissant, ce modèle trouve moins de bonnes réponses (0 contre 1, 2 contre 3, 4 contre 6), et met deux fois plus de temps
PLAFOND = {"faible": 0, "repris": 1500, "moyen": 1500, "fort": 6000, "maximum": 24000}        # en mots-machine, même sur un PC très rapide
TOURS = {"faible": 8, "moyen": 16, "fort": 30, "maximum": 60}         # allers-retours avec les outils
EN_LIGNE = {"faible": "low", "moyen": "medium", "fort": "high", "maximum": "max"}        # Claude Code : --effort
CODEX = {"faible": "low", "moyen": "medium", "fort": "high", "maximum": "high"}          # Codex : le plus haut que tous ses modèles acceptent

def choisi():
    from . import gustave as G
    n = G.reglage().get("effort", "auto"); return n if n in NIVEAUX else "auto"
def regler(n):
    from . import gustave as G
    if n not in NIVEAUX: raise ValueError("Niveau de réflexion inconnu")
    G.regler(effort=n); return n
def nom(n): return NIVEAUX[n][0]

_N = r"(faible|leger|legere|bas|basse|moyen|moyenne|normale?|fort|forte|eleve|elevee|haut|haute|maximum|maximale?|max|a fond|auto|automatique)"
VERS = {"leger": "faible", "legere": "faible", "bas": "faible", "basse": "faible", "moyenne": "moyen", "normal": "moyen", "normale": "moyen", "forte": "fort", "eleve": "fort", "elevee": "fort", "haut": "fort", "haute": "fort", "maximal": "maximum", "maximale": "maximum", "max": "maximum", "a fond": "maximum", "automatique": "auto"}
REGLER = re.compile(r"\W*(?:gustave\W+)?(?:(?:mets?|met|regle|passe|change|choisis|garde)[- ]?(?:toi|moi)? )?(?:(?:la |le |ta |ton |en |au )*(?:niveau de |mode )?(?:reflexion|effort|raisonnement)(?: de reflexion)?|(?:en |au )?niveau)(?: (?:sur|a|au|en|:|niveau))* " + _N + r"\W*(?:s'il te plait|stp|desormais|maintenant)?\W*")
def demande_reglage(texte):
    """« Mets la réflexion au maximum » : le niveau voulu, ou « »."""
    m = REGLER.fullmatch(plat(texte).strip()); return VERS.get(m.group(1), m.group(1)) if m else ""

BEAUCOUP = re.compile(r"\b(?:reflechis (?:a fond|le plus|au maximum|tres (?:bien|longuement))|prends tout (?:ton|le) temps|le meilleur de toi|donne[- ]toi a fond|effort maximum)\b")
BIEN = re.compile(r"\b(?:reflechis (?:bien|longuement|avant|serieusement)|prends (?:ton|le) temps|verifie bien|analyse en (?:detail|profondeur)|raisonne)\b")
VITE = re.compile(r"\b(?:reponds? (?:vite|rapidement|en un mot|en une phrase)|en (?:un|deux|trois) mots?|en une phrase|en bref|vite fait|rapidement\W*$)\b")
def dit(texte):
    """Le niveau que la question demande elle-même, ou « »."""
    p = plat(texte); return "maximum" if BEAUCOUP.search(p) else "fort" if BIEN.search(p) else "faible" if VITE.search(p) else ""

ENIGME = re.compile(r"\b(?:si|sachant)\b.*\d.*\bcombien\b|\b(?:combien (?:de|d'|en|y a|reste|faut)\b.*\b(?:si|sachant|chacun|chaque|reste|total)\b|enigme|probleme (?:de|a)|sachant que|quelle est la probabilite|resou\w*|demontr\w*|prouv\w*|contradiction|logiquement|optimis\w*|pourquoi .* (?:alors que|malgre)|quel est le meilleur (?:choix|moyen))\b", re.S)
PENSER = re.compile(r"\b(?:pourquoi|comment|expliqu\w*|compar\w*|differences?|conseil\w*|idees?|choisir|lequel|laquelle|mieux|vaut[- ]il|faut[- ]il|penses?|avis|calcul\w*|combien .* (?:pour|par|avec)|organis\w*|prepar\w*|planning|plan)\b")
def juger(texte):
    """Auto : simple, ordinaire ou difficile. Jamais « maximum » de lui-même : c'est long, la personne le demande."""
    from . import cerveau as C, moteurs, renfort as RF
    p = plat(texte); n = len(p.split())
    if C.POLITESSE.fullmatch(texte.strip()) or n < 5: return "faible"
    if RF.DIFFICILE.search(p) or ENIGME.search(p) or len(texte) > 900: return "fort"
    if moteurs.CODE.search(p): return "fort" if n > 25 else "moyen"
    return "moyen" if PENSER.search(p) or n > 40 else "faible"
def pour(d, texte):
    """(niveau, « dit » | « choisi » | « auto »)"""
    x = dit(texte)
    if getattr(getattr(d, "ecran", None), "voix", False) or getattr(getattr(d, "ecran", None), "oral", False): return ("fort" if x in ("fort", "maximum") else "faible"), "dit" if x else "auto"        # à la voix, on n'attend pas
    if x: return x, "dit"
    n = getattr(d, "effort", "") or choisi()
    return (juger(texte), "auto") if n == "auto" else (n, "choisi")

def vitesse(p=None, m=None):
    """Mots-machine par seconde de ce modèle sur ce PC : mesurés à chaque réponse, sinon estimés."""
    from . import gustave as G
    p = p or G.PAR_CLE.get(G.lire_etat().get("actif")) or G.palier(); v = (G.lire_etat().get("vitesses") or {}).get(p[0])
    if v: return v
    m = m or G.materiel(); return 40 if m["vram"] >= p[4] else (12 if m["avx2"] else 6) / max(.6, p[4] / 2)
def mesurer(cle, infos):
    """Retient la vitesse vue, en lissant : une réponse courte ou un PC occupé ne doivent pas tout changer."""
    from . import gustave as G
    v, n = (infos or {}).get("predicted_per_second"), (infos or {}).get("predicted_n") or 0
    if not cle or not v or n < 40: return
    V = dict(G.lire_etat().get("vitesses") or {}); a = V.get(cle); neuf = round(v if not a else .7 * a + .3 * v, 1)
    if a is None or abs(neuf - a) > .05 * a: V[cle] = neuf; G.ecrire_etat(vitesses=V)

def budget(n, p=None, ctx=8192, m=None):
    """Mots-machine de réflexion permis à ce niveau, sur ce PC. 0 : il répond directement (moins de 256 ne servirait à rien)."""
    from . import gustave as G
    if (p or G.PAR_CLE.get(G.lire_etat().get("actif")) or G.palier())[0] in SANS: return 0
    b = int(min(SECONDES[n] * vitesse(p, m), PLAFOND[n], ctx // 2 - 600)); return b if b >= 256 else 256 if n in ("fort", "maximum") and b >= 100 else 0
def moteur(n, p=None, ctx=8192, m=None):
    """Ce qu'on ajoute à la demande faite au moteur local."""
    b = budget(n, p, ctx, m)
    if not b: return {"chat_template_kwargs": {"enable_thinking": False}}
    return {"chat_template_kwargs": {"enable_thinking": True, "reasoning_effort": {"repris": "low", "moyen": "low", "fort": "medium", "maximum": "high"}[n]}, "reasoning_budget_tokens": b, "reflexion": b}

def panneau():
    from . import alpha, gustave as G, methode as ME
    seul = (G.PAR_CLE.get(G.lire_etat().get("actif")) or G.palier())[0] in SANS and not alpha.actif()
    return {"niveau": choisi(), "note": "Ton modèle est le plus petit : il répond moins bien quand il réfléchit, alors il s'en passe. Un niveau plus haut lui fait refaire ses calculs plusieurs fois." if seul else "", "niveaux": [{"id": k, "nom": a, "dit": b} for k, (a, b) in NIVEAUX.items()], "alpha": alpha.actif(), "equipe": alpha.panneau(), "consigne": ME.consigne()}
def ordonner(c):
    """Ce que change la page : le niveau, ALPHA ou la consigne générale. Lève ValueError avec une phrase à montrer."""
    from . import alpha, methode as ME
    if "niveau" in c: regler(str(c["niveau"]))
    if "alpha" in c: alpha.regler(c["alpha"] is True)
    if "consigne" in c: ME.regler_consigne(c["consigne"])
    return panneau()
