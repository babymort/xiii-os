# OS XIII — « Auto » : qui répond, GUSTAVE ou Claude (ID1). Le simple reste sur ce PC, le difficile part chez Claude, et la limite de l'abonnement dure plus longtemps.
#   choisir(d, texte) → (« claude » ou « ici », raison à montrer ou « », modèle de Claude ou « »)
#   secours(d, texte, faible)   GUSTAVE a répondu qu'il ne savait pas : Claude reprend la question, ou None
#   jauge()                     ce qui est déjà consommé de la limite, d'après la dernière réponse de Claude
# Aucun modèle n'est appelé pour décider : quelques règles, lisibles ici, et le même choix à chaque fois. Ce qui est personnel ne part jamais tout seul.
# Application développée par Matthieu Lamotte.
import re, time
from . import effort as EF, gustave as G, renfort as RF
from .francais import plat

FENETRES = {"five_hour": ("Cette session", 5 * 3600), "seven_day": ("Cette semaine", 7 * 86400)}
RESERVES = (50, 65, 80, 95)                                            # Auto s'arrête là : le reste de la limite est pour la personne
NON = re.compile(r"^\W*(?:non|mais non|c'est (?:pas|faux)|ce n'est pas|faux|pas (?:ca|du tout|bon)|toujours pas|encore (?:faux|rate)|tu (?:te trompes|n'as pas compris)|recommence|refais mieux)\b")
GESTE = re.compile(r"^\W*(?:gustave\W+)?(?:(?:tu )?peux[- ]tu |tu peux |s'il te plait |stp )?(?:ouvre|lance|ferme|quitte|mets|met|monte|baisse|coupe|allume|eteins|range|deplace|copie|renomme|supprime|efface|rappelle|ajoute|capture|imprime|verrouille|redemarre|cherche|trouve|montre|affiche|lis|joue|envoie|annule|retiens|oublie)\b")
QUESTION_PC = re.compile(r"\b(?:quelle heure|quel jour|ce (?:pc|ordinateur)|mon (?:pc|agenda|ordi\w*|ecran|disque|wifi)|mes (?:taches|fichiers|messages|mails|rendez-vous|rdv)|la batterie|la meteo)\b")
INTIME = re.compile(r"\b(?:je (?:suis|me sens) (?:(?:tres|trop|si|un peu|completement) )?(?:stresse\w*|triste\w*|deprime\w*|angoisse\w*|epuise\w*|perdue?|seule?|a bout|mal)|j'(?:arrive (?:plus|pas) a dormir|ai (?:peur|envie de pleurer|le moral))|(?:mon|ma) (?:couple|rupture|divorce|psy\w*)|je vais mal)\b")
FAUTES = re.compile(r"\b(?:fautes?|orthographe|accents?)\b")
IDEES = re.compile(r"\b(?:donne|propose|trouve)\w*[- ](?:moi )?.{0,20}\b(?:idees|titres|noms|concepts|exemples)\b")
CARTES = re.compile(r"\b(?:arduino|esp32|raspberry|micropython|kode dot)\b")
ETAPES = re.compile(r"\b(?:puis|ensuite|apres ca|et enfin|pour finir|en meme temps)\b|^\s*(?:\d+[.)]|[-*•])\s", re.M)
VUE = re.compile(r"^Fichier joint : .+\.(?:png|jpe?g|webp|gif|heic)$", re.M | re.I)

# --- la limite de l'abonnement
def jauge():
    """[{id, nom, part (0 à 1), revient, serre}] : ce que Claude a annoncé avec sa dernière réponse. Vide tant qu'il n'a pas répondu ici. Tient compte de tout ce que consomme ce compte, dans l'appli Claude aussi."""
    R = []; n = time.time()
    for k, (nom, duree) in FENETRES.items():
        x = RF.limites().get(k)
        if not x: continue
        if x["reset"] <= n: R.append({"id": k, "nom": nom, "part": 0.0, "revient": "", "avance": 0.0}); continue        # la fenêtre s'est refermée depuis : elle repart de zéro
        R.append({"id": k, "nom": nom, "part": x["part"], "revient": RF.heure(x["reset"]), "avance": round(x["part"] - (1 - min(1, (x["reset"] - n) / duree)), 3)})
    return R
def reserve(): r = G.reglage().get("auto_reserve", 80); return r if r in RESERVES else 80
def tension():
    """0 : de la marge. 1 et 2 : ça file, Auto devient plus économe. 3 : la réserve est atteinte, Auto n'envoie plus rien."""
    t = 0
    for x in jauge():
        if x["part"] * 100 >= reserve(): return 3
        t = max(t, 2 if x["part"] >= .5 and x["avance"] > .25 else 1 if x["part"] >= .35 and x["avance"] > .1 else 0)
    return t

# --- le choix
def _force(k):
    """Ce que le modèle de ce PC sait porter : 1 petit ou lent, 2 capable, 3 expert ou ALPHA."""
    from . import alpha
    p = G.PAR_CLE.get(k)
    if alpha.actif() or p and p[4] >= 20 and not G.lent(p): return 3
    return 1 if not p or G.guide(k) else 2
def poids(d, texte):
    """(difficulté, raison). 0 : GUSTAVE suffit toujours."""
    from . import competences as K, moteurs
    p = plat(texte); mots = len(p.split()); dit = EF.dit(texte); M = [m for m in d.messages[1:-1] if m["role"] in ("user", "assistant") and m.get("content")]
    x = {"faible": 0, "moyen": 1, "fort": 2, "maximum": 3}[dit or EF.juger(texte)]; raison = {0: "", 1: "", 2: "Question difficile", 3: "Tu veux une réponse approfondie"}[x]
    if NON.match(p) and M and M[-1]["role"] == "assistant" and not M[-1].get("renfort"): return 3, "Ma réponse ne t'allait pas"
    if VUE.search(texte) and _force(G.lire_etat().get("actif")) == 1 and not moteurs.choisi("voir"): x, raison = max(x, 2), "Il y a une image à regarder"
    code = bool(moteurs.CODE.search(p) or CARTES.search(p) and mots > 6)
    if code: x, raison = max(x, 2), "Du code à écrire ou à comprendre"
    elif FAUTES.search(p) and x < 3: return 0, ""                     # corriger des fautes : il a un guide pour ça
    elif not x and IDEES.search(p): x = 1
    if d.dossier and x:
        from . import chantier
        if chantier.de(d.dossier): x, raison = x + 1, "Un vrai projet"
    if x and x < 3 and not code and (GESTE.match(p) or QUESTION_PC.search(p)) and mots < 30: return (1, "Plusieurs choses à enchaîner") if len(ETAPES.findall(p)) > 1 else (0, "")        # une action de tous les jours : GUSTAVE la fait seul, et plus vite
    if x and x < 3:
        L = K.choisir(texte, 1)
        if L and L[0]["origine"] == "apprise": return 0, ""           # il a déjà appris de Claude comment faire (apprendre.py)
    return x, raison

def _permis(d): return RF.reglage()["plafond"] == 0 or RF.aujourdhui() < RF.reglage()["plafond"]
def choisir(d, texte):
    from . import avec_claude as AC
    p = plat(texte); A = [m for m in d.messages[1:-1] if m["role"] == "assistant" and m.get("content")]; vif = A and A[-1].get("renfort") == "claude"
    if INTIME.search(p): return "ici", "", ""                          # une confidence reste entre elle et ce PC (conduite.py), sans commentaire
    if RF.PERSO.search(p): x = poids(d, texte)[0]; return "ici", "C'est personnel : ta question reste sur ce PC" if x > 1 or vif else "", ""
    x, raison = poids(d, texte)
    if vif and x < 2 and RF.SUITE.match(p) and not GESTE.match(p) and not QUESTION_PC.search(p): x, raison = 2, "La suite de sa réponse"          # il a tout en tête : le lui redemander coûte peu
    if not x: return "ici", "", ""
    t = tension(); seuil = _force(G.lire_etat().get("actif"))
    if t == 3 and x >= max(seuil, 2): return "ici", "Tu as consommé %d %% de ta limite Claude : je garde le reste pour toi et je réponds" % round(100 * max(j["part"] for j in jauge())), ""
    if x < seuil + (min(t, 2) if x < 3 else 0): return "ici", "", ""
    if not _permis(d): return "ici", "Tu as atteint ton plafond de %d questions aujourd'hui : je réponds" % RF.reglage()["plafond"], ""
    m = AC.modele(); return "claude", raison, "sonnet" if m == "opus" and (x < 2 or t) and x < 3 else m

def secours(d, texte, faible):
    """En Auto, GUSTAVE dit qu'il ne sait pas, ou n'est pas sûr : Claude reprend, sauf si c'est personnel ou si la réserve est atteinte."""
    from . import avec_claude as AC
    if d.avec != "auto" or not RF.IGNORE.search(plat(faible)) or RF.PERSO.search(plat(texte)) or tension() > 1 or not _permis(d) or not AC.possible() or RF.repos("claude") or d.arret.is_set(): return None
    d.force = "claude"; return AC.tenter(d, texte)
