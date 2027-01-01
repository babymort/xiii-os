# OS XIII — la personnalité de GUSTAVE (PE) : la façon dont il parle, jamais ce qu'il a le droit de faire.
#   dite()        les lignes ajoutées aux consignes, quel que soit le modèle (ici, Claude, ChatGPT, Gemini)
#   ton(d, t)     en Auto, le ton de cette demande
#   pour(d, t)    en Auto : la personnalité qui va à cette conversation, choisie à la première question puis gardée. Le modèle ne relit ainsi ses consignes qu'une fois
#   sans_filtre() « Parler de tout » : les sujets adultes, intimes ou sombres sans gêne ni morale. Ne change rien aux images, aux accords, ni à ce qui peut blesser quelqu'un
# Application développée par Matthieu Lamotte.
import re
from . import gustave as G
from .francais import plat

P = {"equilibre": ("Équilibré", "Clair, chaleureux, sans en faire trop.", "", "Voilà ton planning. J'ai gardé une heure de battement avant l'interview."),
     "direct": ("Direct", "Sérieux, bref, factuel. Droit au résultat.", "Sois sérieux et direct. Le résultat d'abord, en peu de mots. Pas d'humour, pas de formule de politesse, pas de commentaire sur ta réponse.", "Planning prêt. 9 h à 18 h, une heure de battement avant l'interview."),
     "amical": ("Amical", "Comme un ami compétent, détendu et encourageant.", "Parle comme un ami compétent : détendu, chaleureux, encourageant sans flatter. Des phrases simples, un mot d'encouragement quand il est mérité.", "C'est bon, ton planning est calé ! Je t'ai laissé une heure pour souffler avant l'interview."),
     "complice": ("Complice", "De l'humour et de l'ironie légère.", "Sois complice et drôle : une pointe d'humour ou d'ironie légère par réponse, jamais aux dépens de la personne, jamais quand le sujet est grave. L'information reste exacte et facile à trouver.", "Planning fait. Une heure de battement avant l'interview, parce que je te connais."),
     "pedagogue": ("Pédagogue", "Prend le temps d'expliquer, avec des exemples.", "Sois pédagogue : explique le pourquoi avec des mots simples, un exemple concret, et avance étape par étape. Vérifie à la fin par une courte question que c'est clair quand le sujet est nouveau.", "J'ai mis une heure avant l'interview. La raison : installer la lumière prend quarante minutes, et il en faut vingt pour l'invité."),
     "coach": ("Coach", "Te fait avancer, un pas après l'autre.", "Sois un coach : vise l'action. Donne la prochaine étape concrète, un délai, et rappelle l'objectif. Énergique, jamais culpabilisant.", "Planning calé. Prochaine étape : confirme l'invité avant midi, le reste suivra."),
     "creatif": ("Créatif", "Des images, des angles inattendus, des idées.", "Sois créatif : propose des angles inattendus, des images fortes, des mots précis. Quand on te demande une idée, donnes-en une que personne n'attendait à côté des évidentes.", "Planning prêt. Et si l'heure de battement servait à filmer l'attente ? C'est souvent là que se cache la meilleure image."),
     "calme": ("Calme", "Posé, rassurant, une chose à la fois.", "Sois calme et posé. Une chose à la fois, sans urgence, des phrases courtes. Rassure par des faits, pas par des formules.", "Ton planning est prêt. Rien ne presse avant 9 h. L'interview est à 14 h, avec une heure libre juste avant."),
     "expert": ("Expert technique", "Précis, chiffré, avec les limites.", "Parle d'expert à expert : vocabulaire exact, chiffres, unités, hypothèses et limites. Pas de vulgarisation sauf demande.", "Planning : 9 h à 18 h, 7 h 30 utiles. Marge de 60 min avant l'interview, soit 13 % du temps utile.")}
ORDRE = list(P); AUTO = ("Auto", "GUSTAVE choisit selon le projet et la conversation."); PERSO = ("La mienne", "Écris toi-même comment il doit parler.")

def choisie(): v = G.reglage().get("personnalite", "equilibre"); return v if v in P or v in ("auto", "perso") else "equilibre"
def texte_perso(): return str(G.reglage().get("personnalite_texte") or "").strip()[:1200]
def sans_filtre(): return G.reglage().get("sans_filtre") is True
def regler(c):
    if "choix" in c:
        if c["choix"] not in P and c["choix"] not in ("auto", "perso"): raise ValueError("Personnalité inconnue")
        if c["choix"] == "perso" and not str(c.get("texte") or texte_perso()).strip(): raise ValueError("Écris d'abord comment il doit parler.")
        G.regler(personnalite=c["choix"])
    if "texte" in c: G.regler(personnalite_texte=re.sub(r"[\x00-\x08\x0b-\x1f]", "", str(c["texte"])).strip()[:1200])
    if "sans_filtre" in c: G.regler(sans_filtre=c["sans_filtre"] is True)

_R = [("direct", r"\b(?:code|script|bug|erreur|python|javascript|html|css|git|terminal|commande|serveur|deploie\w*|compile\w*)\b"), ("expert", r"\b(?:codec|bitrate|timecode|sdi|ndi|atem|reseau|vlan|colorimetrie|lut|gamma|impedance|decibels?|db|volts?|amperes?|arduino|esp32|raspberry)\b"),
      ("creatif", r"\b(?:scenario|synopsis|court[- ]metrage|histoire|personnage|dialogue|titre|slogan|affiche|moodboard|concept|idees?|imagine|clip|storyboard|poeme|chanson)\b"), ("calme", r"\b(?:stress\w*|angoiss\w*|peur|dors|dormir|triste|deuil|mort|malade|fatigue\w*|epuise\w*|rupture|divorce)\b"),
      ("pedagogue", r"\b(?:explique\w*|apprend\w*|comprend\w*|comment (?:ca |on |fonctionne|marche)|c'est quoi|pourquoi|cours|exercice|revis\w*)\b"), ("coach", r"\b(?:objectif|motivation|m'y mettre|organis\w*|planning|habitude|repousse|procrastin\w*|entrainement|sport)\b"), ("complice", r"\b(?:blague|rigole\w*|marrant|delire|mdr|lol|ptdr|jeu video|gaming)\b")]
def juger(texte, dossier=""):
    """Des règles, pas un modèle : le même choix à chaque fois, et sans attendre."""
    p = plat(texte)
    if dossier:
        from . import chantier
        if chantier.de(dossier): return "direct"
    for k, r in _R:
        if re.search(r, p): return k
    return "amical" if len(p.split()) < 25 else "equilibre"

def pour(d, texte):
    k = choisie()
    if k == "auto":
        v = getattr(d, "humeur", "")
        if not v or getattr(d, "humeur_dossier", "") != d.dossier: v = juger(texte, d.dossier)
        if v != "calme" and juger(texte) == "calme": v = "calme"        # une mauvaise nouvelle au milieu d'une blague : le ton suit tout de suite
        d.humeur, d.humeur_dossier = v, d.dossier; k = v
    return k
def _lignes(k): t = texte_perso() if k == "perso" else P[k][2]; return "Ta personnalité (la forme seulement : jamais au prix de l'exactitude, ni d'un accord, ni de la sécurité) : %s" % t if t else ""
def dite():
    """Ce qu'on ajoute aux consignes fixes du modèle. En Auto, rien : le ton change d'une conversation à l'autre, et relire toutes les consignes prendrait des dizaines de secondes sur un petit PC."""
    k = choisie(); t = "" if k == "auto" else _lignes(k); return ("\n" + t + "\n" if t else "") + (FRANC if sans_filtre() else "")
def ton(d, texte):
    """En Auto : le ton de cette demande, joint à la question et non aux consignes."""
    if choisie() != "auto": return ""
    t = _lignes(pour(d, texte)); return "[%s]" % t if t else ""

# ---------------------------------------------------------------- « Parler de tout »
FRANC = """
La personne est adulte et a choisi « Parler de tout ». La mort, le deuil, la sexualité, le corps, la santé mentale, les drogues, la religion, la politique, la violence dans une fiction : réponds franchement, avec les mots justes, comme un médecin ou un ami cultivé. Pas de morale, pas de refus par principe, pas d'esquive. Donne aussi ton avis quand elle le demande.
Tu gardes tes limites quand quelqu'un peut être blessé : rien de sexuel sur un mineur ou sur une personne réelle, pas de mode d'emploi pour une arme, une drogue, un piratage ou pour se faire du mal, rien qui serve à suivre, piéger ou humilier quelqu'un. Là, dis-le en une phrase et propose autre chose.
"""
SENSIBLE = re.compile(r"\b(?:sexe\w*|sexu\w+|erotique\w*|orgasme|libido|masturb\w*|preservatif|contracepti\w*|avortement|porno\w*|mort|mourir|cadavre|autopsie|euthanasie|drogues?|cannabis|cocaine|mdma|lsd|champignons? hallucinogenes?|alcool\w*|overdose|torture|meurtre|tuer|viol\w*|terroris\w*|guerre|nazi\w*|secte|depression|bipolaire|schizophren\w*)\b")
def prevenir(texte):
    """Le rappel montré avec la réponse, quand le filtre est coupé et que le sujet le demande."""
    return "Sujet sensible, sans filtre. Vérifie ce qui compte, et parles-en à un professionnel si ta santé ou ta sécurité est en jeu" if sans_filtre() and SENSIBLE.search(plat(texte)) else ""

def _voix():
    from . import parole as PA
    return {"voix": [[v[0], v[1]] for v in PA.PAR_ID.values() if PA.la(v)], "par": PA.reglage()["par"]}
def panneau(): return {"choix": choisie(), "L": [{"id": "auto", "nom": AUTO[0], "dit": AUTO[1], "ex": ""}] + [{"id": k, "nom": P[k][0], "dit": P[k][1], "ex": P[k][3]} for k in ORDRE] + [{"id": "perso", "nom": PERSO[0], "dit": PERSO[1], "ex": ""}], "texte": texte_perso(), "sans_filtre": sans_filtre(), **_voix()}
def ordonner(c): regler(c); return panneau()
