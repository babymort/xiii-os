# OS XIII — les métiers d'un projet : pour chaque travail, quelle IA et quel modèle. Proposés par GUSTAVE selon les comptes reliés, changés par la personne dans Réglages › Projets.
#   qui(m)               (ia, modèle) pour ce métier : le choix de la personne, sinon le meilleur de ce qui est relié
#   avis(m, ia, modele)  « oui » (recommandé), « bien » (possible), « non » (déconseillé), et pourquoi en une phrase
# Application développée par Matthieu Lamotte.
import re
from . import equipe as EQ, gustave as G, renfort as RF

FAMILLES = {"penser": "Penser et préparer", "concevoir": "Concevoir", "creer": "Créer", "regarder": "Regarder et essayer", "verifier": "Vérifier", "recevoir": "Réunir"}
# métier : (nom, ce qu'il fait, famille, exigeant, les IA dans l'ordre conseillé, ce qu'une IA absente de cette liste ne sait pas faire)
METIERS = {
    "feuille": ("Feuille de route", "Découpe le projet en saisons et en étapes, pose les questions de départ.", "penser", True, ("claude", "chatgpt", "gemini", "gustave", "grok"), ""),
    "skills": ("Analyse des compétences", "Choisit sur GitHub les compétences utiles au projet, et écarte les autres.", "penser", False, ("claude", "chatgpt", "gemini", "gustave", "grok"), ""),
    "recherche": ("Recherche internet", "Trouve les faits, les chiffres et leurs sources.", "penser", False, ("gemini", "claude", "chatgpt", "grok", "gustave"), "Il ne va pas sur Internet dans GUSTAVE."),
    "calcul": ("Calcul avancé", "Budgets, statistiques, formules, conversions.", "penser", True, ("claude", "chatgpt", "gemini", "gustave", "grok"), ""),
    "identite": ("Identité visuelle", "Le nom, le logo, les couleurs, les polices et le ton du projet.", "concevoir", True, ("claude", "chatgpt", "gemini", "gustave", "grok"), ""),
    "design_web": ("Design web", "La maquette du site : mise en page, composants, états, du téléphone au grand écran.", "concevoir", True, ("claude", "chatgpt", "gemini", "gustave", "grok"), ""),
    "design_app": ("Design d'application", "Les écrans d'une application et le chemin de l'un à l'autre.", "concevoir", True, ("claude", "chatgpt", "gemini", "gustave", "grok"), ""),
    "animation": ("Animation", "Transitions, génériques et mouvements, faits en code.", "concevoir", True, ("claude", "chatgpt", "gemini", "gustave", "grok"), ""),
    "redaction": ("Rédaction", "Textes, scénarios, mails, pages de présentation.", "creer", False, ("claude", "chatgpt", "gemini", "gustave", "grok"), ""),
    "traduction": ("Traduction", "D'une langue à l'autre, en gardant le ton.", "creer", False, ("claude", "gemini", "chatgpt", "gustave", "grok"), ""),
    "code": ("Code", "Écrit et corrige les fichiers dans le dossier du projet.", "creer", True, ("claude", "chatgpt", "gemini", "copilot", "gustave", "grok", "opencode", "kiro"), ""),
    "artefact": ("Pages et artefacts", "Une page à regarder : maquette, tableau de bord, outil.", "creer", True, ("claude", "chatgpt", "gemini", "gustave", "grok"), ""),
    "donnees": ("Données", "Tables, formats, base de données, import et export.", "creer", True, ("claude", "chatgpt", "gemini", "copilot", "gustave", "grok", "opencode", "kiro"), ""),
    "image": ("Images", "Illustrations, affiches, visuels.", "creer", False, ("chatgpt", "gemini", "gustave"), "Il ne crée pas d'image."),
    "video": ("Vidéos", "De courts plans, faits sur ce PC avec sa carte graphique.", "creer", False, ("gustave",), "Son abonnement ne donne pas accès aux vidéos depuis GUSTAVE."),
    "captures": ("Captures d'écran", "Photographie le projet et dit ce qu'il voit.", "regarder", False, ("claude", "chatgpt", "copilot"), "Il ne voit pas les images depuis GUSTAVE."),
    "web": ("Émulateur web", "Ouvre la page comme sur un ordinateur et une tablette, puis la critique.", "regarder", False, ("claude", "chatgpt", "copilot"), "Il ne voit pas les images depuis GUSTAVE."),
    "tel": ("Émulateur téléphone", "La même page aux tailles d'un téléphone.", "regarder", False, ("claude", "chatgpt", "copilot"), "Il ne voit pas les images depuis GUSTAVE."),
    "audit": ("Audit technique et performance", "Solidité, vitesse, poids, ce qui cassera plus tard.", "verifier", True, ("claude", "chatgpt", "gemini", "gustave", "grok"), ""),
    "essais": ("Essais automatiques", "Écrit les essais qui prouvent que le projet marche.", "verifier", True, ("claude", "chatgpt", "copilot", "gemini", "gustave", "grok", "opencode", "kiro"), ""),
    "ergonomie": ("Audit ergonomie et design", "Clarté, fluidité, lisibilité, accessibilité.", "verifier", True, ("claude", "chatgpt", "gemini", "gustave", "grok"), ""),
    "securite": ("Sécurité et vie privée", "Failles, données personnelles, clés oubliées dans un fichier.", "verifier", True, ("claude", "chatgpt", "gemini", "gustave", "grok"), ""),
    "relecture": ("Relecture", "Fautes, phrases floues, promesses non tenues.", "verifier", False, ("chatgpt", "claude", "gemini", "gustave", "grok"), ""),
    "partage": ("Référencement et partage", "Titres, descriptions, aperçus de lien : ce qu'on voit du projet ailleurs.", "verifier", False, ("chatgpt", "claude", "gemini", "gustave", "grok"), ""),
    "controle": ("Réception, contrôle et synthèse", "Reçoit le travail des autres IA, corrige les contradictions, te rend une seule réponse.", "recevoir", True, ("claude", "chatgpt", "gemini", "gustave", "grok"), ""),
}
# l'arbre : GUSTAVE au centre, la feuille de route au-dessus, la synthèse en dessous, et des chaînes de travaux qui se suivent. (branche, côté, [chaînes])
ARBRE = (("penser", "gauche", (("recherche", "calcul"), ("skills",))), ("regarder", "gauche", (("captures", "web", "tel"),)), ("verifier", "gauche", (("audit", "essais", "securite"), ("ergonomie", "relecture", "partage"))),
         ("concevoir", "droite", (("identite", "design_web", "design_app"), ("animation",))), ("creer", "droite", (("code", "donnees", "artefact"), ("redaction", "traduction"), ("image", "video"))))
FICHIERS = ("code", "identite", "design_web", "design_app", "animation", "donnees", "essais", "partage")          # ces travaux rendent des fichiers, rangés dans le dossier du projet
FORCES = {"claude": "Le plus sûr sur les longs raisonnements, le code et les textes.", "chatgpt": "Polyvalent, bon en idées et en images.", "gemini": "Le plus à jour : il s'appuie sur la recherche de Google.", "grok": "Bon sur l'actualité et ce qui se dit sur X.", "copilot": "Pensé pour le code. Son abonnement gratuit s'épuise vite.", "opencode": "Des modèles gratuits, corrects pour du code simple.", "kiro": "Pensé pour le code, avec un compte Amazon gratuit.", "gustave": "Rien ne sort de ce PC et rien ne se consomme."}
LEGER = re.compile(r"haiku|(?<![a-z])mini|nano|lite|flash|luna|micro|leger|fast|small", re.I); FIN = re.compile(r"opus|fable|\bpro\b|-pro|astra|\bsol\b|-sol|max|ultra|codex", re.I)

def _force_ici(mod=""): return G.lire_etat().get("actif") if not mod else mod
def petit_ici(mod=""):
    k = _force_ici(mod); return not k or k in ("micro", "mini", "leger") or bool(re.search(r"1\.5b|[234]b\b", str(k)))
def avis(m, ia, mod=""):
    """(« oui », « bien » ou « non », pourquoi)."""
    nom, _d, _f, exigeant, ordre, manque = METIERS[m]
    if ia not in ordre: return "non", manque or "Ce travail ne lui convient pas."
    if ia == "gustave":
        if m == "video": return "oui", "Tout se fait sur ce PC. Il faut une carte graphique."
        if m == "image": return "bien", "Gratuit et privé, mais moins précis que ChatGPT."
        if petit_ici(mod): return "non" if exigeant else "bien", "Le modèle de ce PC est trop petit pour ce travail." if exigeant else "Suffisant pour un travail court, et rien ne se consomme."
        return "bien", FORCES["gustave"]
    r = ordre.index(ia)
    if mod and exigeant and LEGER.search(mod): return "non", "Ce modèle va vite, mais il rate des étapes sur un travail difficile."
    if mod and not exigeant and FIN.search(mod): return "bien", "Très bon, mais il use ta limite pour un travail qu'un modèle plus léger fait aussi bien."
    if mod and not exigeant and LEGER.search(mod): return "oui" if r < 3 else "bien", "Rapide, et ta limite dure plus longtemps."
    if r == 0 or r == 1: return "oui", FORCES[ia]
    return "bien", FORCES[ia]
def modele_auto(m, ia):
    """Le modèle proposé : le meilleur pour ce qui est difficile, un plus léger ailleurs."""
    if ia == "claude": return "opus" if METIERS[m][3] else "sonnet"
    if ia in ("gustave", "copilot", "opencode", "kiro"): return ""
    L = [i for i, _n in EQ.modeles(ia) if i]
    return next((i for i in L if (FIN if METIERS[m][3] else LEGER).search(i)), "")

def choix(): c = G.reglage().get("projet_metiers"); return c if isinstance(c, dict) else {}
def dispo(ia): return ia == "gustave" or ia in RF.actives() and not RF.repos(ia)
def conseil(m):
    """(ia, modèle) proposés d'office, avec ce qui est relié sur ce PC."""
    A = set(RF.actives()) | {"gustave"}; L = [k for k in METIERS[m][4] if k in A]; k = next((x for x in L if avis(m, x)[0] == "oui"), None) or next((x for x in L if avis(m, x)[0] == "bien"), None) or (L[0] if L else "gustave"); return k, modele_auto(m, k)
def qui(m):
    """(ia, modèle) pour ce travail, maintenant. Une IA choisie qui se repose laisse sa place à la suivante."""
    c = choix().get(m) or {}; k = c.get("ia")
    if k in EQ.NOMS and dispo(k): return k, c.get("modele") or modele_auto(m, k)
    L = [x for x in METIERS[m][4] if dispo(x) and x != k]; k = next((x for x in L if avis(m, x)[0] == "oui"), None) or next((x for x in L if avis(m, x)[0] == "bien"), None) or "gustave"; return k, modele_auto(m, k)
def regler(m, ia, modele=""):
    if m not in METIERS: raise ValueError("Travail inconnu")
    C = dict(choix())
    if not ia: C.pop(m, None)
    else:
        if ia not in EQ.NOMS or ia == "hybride": raise ValueError("IA inconnue")
        if modele and modele not in [i for i, _n in EQ.modeles(ia)]: raise ValueError("Ce modèle n'est plus proposé.")
        if avis(m, ia)[0] == "non" and ia not in METIERS[m][4]: raise ValueError("%s ne sait pas faire ça : %s" % (EQ.NOMS[ia], avis(m, ia)[1]))
        C[m] = {"ia": ia, "modele": modele}
    G.regler(projet_metiers=C)
def panneau():
    A = set(RF.actives()) | {"gustave"}; R = []
    for m, (nom, dit, fam, _e, ordre, _x) in METIERS.items():
        c = choix().get(m) or {}; k, mod = conseil(m); vrai = qui(m)
        R.append({"id": m, "nom": nom, "dit": dit, "famille": fam, "ia": c.get("ia", ""), "modele": c.get("modele", ""), "conseil": {"ia": k, "modele": mod, "nom": EQ.NOMS[k]}, "qui": {"ia": vrai[0], "modele": vrai[1]}, "ias": [{"id": i, "nom": EQ.NOMS[i], "la": i in A, "avis": avis(m, i)[0], "pourquoi": avis(m, i)[1], "sait": i in ordre} for i in ("gustave", *RF.IA)]})
    return {"metiers": R, "familles": FAMILLES, "arbre": [{"famille": f, "cote": c, "chaines": ch} for f, c, ch in ARBRE]}
def modeles(m, ia): return [{"id": i, "nom": n, "avis": avis(m, ia, i or modele_auto(m, ia))[0], "pourquoi": avis(m, ia, i or modele_auto(m, ia))[1]} for i, n in EQ.modeles(ia)]
