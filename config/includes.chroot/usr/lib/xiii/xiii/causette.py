# OS XIII — GUSTAVE en conversation : tout ce que l'audit du 26/12/2026 a appris (50 conversations de tout et de rien, tests/causerie.py).
#   lisible(t)        « jsp jmennuie tfk » → « je sais pas je m'ennuie tu fais quoi »
#   parle(…)          une phrase qui raconte ou réagit : on en parle, on ne cherche pas une action à faire sur l'ordinateur
#   reprise(…)        la suite d'un texte qu'il vient d'écrire : « plus court », « signe Matthieu », « pour le 12 janvier »
#   jeu(d, t)         quiz et devinettes : questions, réponses et score tenus ici, un petit modèle invente les trois
# Aucun modèle n'est appelé ici. Application développée par Matthieu Lamotte.
import random, re
from .francais import plat

# ---------------------------------------------------------------- les abréviations
SMS = {"cc": "coucou", "slt": "salut", "bjr": "bonjour", "bsr": "bonsoir", "tfk": "tu fais quoi", "tfq": "tu fais quoi", "kestufe": "tu fais quoi", "jsp": "je sais pas", "jsuis": "je suis", "chui": "je suis", "chuis": "je suis", "jai": "j'ai", "jte": "je te", "jme": "je me", "jpeux": "je peux", "jveux": "je veux", "jpp": "j'en peux plus",
       "jmennuie": "je m'ennuie", "jmen": "je m'en", "jcrois": "je crois", "jpense": "je pense", "ct": "c'était", "cété": "c'était", "stp": "s'il te plaît", "svp": "s'il te plaît", "dsl": "désolé", "pk": "pourquoi", "pkoi": "pourquoi", "pq": "pourquoi", "pcq": "parce que", "psk": "parce que", "tkt": "t'inquiète", "tkl": "tranquille", "osef": "on s'en fiche",
       "bcp": "beaucoup", "tjrs": "toujours", "tjs": "toujours", "qd": "quand", "qqn": "quelqu'un", "qqch": "quelque chose", "msg": "message", "rdv": "rdv", "mtn": "maintenant", "ajd": "aujourd'hui", "dmn": "demain", "wknd": "week-end", "we": "week-end", "vrmt": "vraiment", "nn": "non", "ouai": "ouais", "ptetre": "peut-être", "ptet": "peut-être", "askip": "à ce qu'il paraît", "g": "j'ai", "c": "c'est", "koi": "quoi", "maider": "m'aider", "peu": "peu", "semene": "semaine", "kelke": "quelque", "jme": "je me", "taf": "travail", "kan": "quand", "fo": "faut", "ya": "il y a", "yaura": "il y aura", "tas": "tu as", "ta": "ta"}
def lisible(t):
    """La même phrase sans ses abréviations. Une seule lettre (« c », « g ») ne compte que si le reste est déjà du langage SMS."""
    if len(t) > 160 or "\n" in t or re.search(r"[/\\`{}=<>@]", t): return t
    M = re.findall(r"[^\W_]+", t); vus = [m for m in M if m.lower() in SMS and len(m) > 1 and m.lower() not in ("rdv", "ta", "tas", "we", "ct")]
    if not vus: return t
    t = re.sub(r"(?i)\b(tu|je) peu\b", r"\1 peux", t); return re.sub(r"(?<![\w'’.-])[^\W\d_]+(?![\w'’.-])", lambda m: SMS.get(m.group().lower(), m.group()) if len(m.group()) > 1 or len(vus) > 1 else m.group(), t)

# ---------------------------------------------------------------- parler n'est pas commander
_AVANT = r"\W*(?:(?:mais|et|bon|ben|bah|oui|ouais|non|nan|ah|oh|moi|en fait|franchement|du coup|allez|sinon|ok|pff+|mdr|lol|haha+|voila|enfin|tiens|figure[- ]toi que|tu sais(?: que)?)[ ,!.]+)*"
_CONJ = r"(?:est|sont|a|ont|va|vont|fait|font|etait|marche|marchent|change|parle|dort|veut|peut|doit|vient|aime|adore|deteste|dit|m'a|m'ont|m'enerve|me|m'|s'|se|joue|travaille|habite|sort|sera|arrive|commence|finit|manque|n'est|n'a|ne|refait|repete|ment|pese|coute|tourne|filme|donne|prend|reste|tient|passe|avance|bouge|grandit|dure|tombe)"
_SUJET = r"(?:je|j'|tu|t'|il|elle|on|nous|ils|elles|c'est|c'etait|ca|cela|(?:mon|ma|mes|ton|ta|tes|son|sa|notre|nos|la|le|les|l'|ce|cette|ces|un|une|des)\s*[\w' -]{2,40}?\b" + _CONJ + r"|(?:demain|hier|aujourd'hui|ce (?:soir|matin)|cette semaine)[ ,]+(?:je|j'|on|il|elle|c'est|ca)|(?!%s)[a-z]{3,}\s+(?:est|sont|a|ont|va|vont|fait|etait))\b"
_ORDRE = re.compile(r"\b(?:tu (?:peux|pourrais|veux bien)|peux[- ]tu|pourrais[- ]tu|je (?:veux|voudrais|veut|souhaite|dois|cherche)|j'(?:aimerais|ai (?:besoin|un rendez|rendez|un rdv|rdv))|il (?:faut|faudrait|me faut)|faut|faudrait|devrait|devrais|deviendrait|oublier|rappel\w*|note|mets|met|ajoute|retire|enleve|vire|supprime|efface|range|trie|ouvre|lance|ferme|copie|deplace|renomme|imprime|envoie|poubelle|corbeille|m'eblouit|mal aux yeux|trop (?:fort|bas|sombre|clair|lumineux)|entends?|saute|poussif|lente?|rame|chauffe|bug\w*|plante)\b")
_DATE = re.compile(r"\b\d{1,2} ?h(?:\d\d)?\b|\b(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)\b|\b\d{1,2}[/ ](?:\d{1,2}\b|janv|fev|mars|avr|mai|juin|juil|aout|sept|oct|nov|dec)")
_QUESTION = re.compile(r"\?\s*$|^\W*(?:qui|que|qu'|quoi|quel\w*|quand|ou|combien|comment|pourquoi|est-ce|c'est (?:quoi|qui|ou|quand|combien|lequel))\b")
def affirme(texte):
    """Une phrase qui raconte (« la barre de son marche enfin »), sans rien demander."""
    p = plat(texte).strip(); return bool(not _QUESTION.search(p) and not re.search(r"\bca (?:fait|donne) combien|\bcombien\b|\bquel(?:le)?s?\b", p) and not _ORDRE.search(p) and re.match(_AVANT + _SUJET.replace("%s", r"mets\b|note\b"), p) and len(p.split()) > 1)
_ACTION = re.compile(r"\b(?:%s)" % r"cre[ez]|fai[st]\b|prepar|ajout|not[ez]|mets|mett|planif|inscri|deplac|bouge|rang|copi|envoi|supprim|effac|vir[ez]|jet|enlev|ouvr|lanc|demarr|affich|montr|va sur|joue\b|trouv|cherch|ou (?:est|sont)|decal|report|repouss|renomm|dessin|baiss|mont[ez]|coup|activ|rappel|ecri|annul|arret|tri[ez]|verrouill|eteins|redemarr|imprim|remplac|vid[ez]|lis\b|resum|combien|fichier|dossier|bureau|corbeille|tache|agenda|rdv|rendez|volume|luminosite|ecran|batterie|disque|wi-?fi|capture|sauvegard|telecharg")
def parle(texte, fil, geste):
    """Vrai quand il faut répondre à la personne, pas chercher quoi faire sur l'ordinateur. geste : la dernière chose faite."""
    p = plat(texte)
    if affirme(texte): return not (_DATE.search(p) and re.search(r"\b(?:rdv|rendez|reunion|tourn\w+|train|vol|dentiste|medecin|concert|repet\w*|livraison|visio)\b", p)) and not re.search(r"\bplus (?:besoin|en vouloir)\b|\b(?:est|sont|c'est) (?:fait|faite|regle|fini|termine|ok|bon)e?s?\b", p)
    return bool(fil) and geste in ("discuter", "web", "meteo", "jeu") and len(p.split()) <= 6 and not _ACTION.search(p) and not _ORDRE.search(p)

# ---------------------------------------------------------------- retoucher le texte qu'il vient d'écrire
_TEXTE = re.compile(r"\b(?:ecri\w*|redige\w*|mail|sms|message|lettre|post|legende|titres?|noms?|slogan|histoire|scene|dialogue|poeme|script|synopsis|pitch|accroche|discours|invente)\b")
_RETOUCHE = re.compile(r"^\W*(?:(?:non|ok|oui|bof|mouais|et|mais|pas mal|bien|super|merci|voila|la|alors|maintenant|juste)[ ,!.]+)*(?:(?:un peu |beaucoup |encore |en )?(?:plus|moins)\b.{0,30}|en (?:anglais|espagnol|italien|allemand|francais|vers|une phrase|\d+ lignes?)\b.{0,20}|(?:signe|ajoute|enleve|retire|raccourci\w*|allonge|coupe|change|remplace|garde|refais|recommence|mets|precise|developpe|tutoie|vouvoie)\b.{0,60}|"
                       r"(?:un|deux|trois|quatre|cinq|d')\s?autres?\b.{0,20}|pour (?:le|la|un|une|dans)\b.{0,50}|avec\b.{0,50}|sans\b.{0,40}|(?:le|la|les|mon|ma|l')\s?.{2,30} (?:parle|s'appelle|est|dit|fait)\b.{0,40}|(?:c'est )?trop (?:long|court|formel|froid|plat|mou|dur|sec|gentil)\b.{0,20})\W*$")
def reprise(texte, H):
    """Le texte qu'il vient d'écrire et que cette phrase retouche, ou ''."""
    U = [m["content"] for m in H if m["role"] == "user"][-4:]; A = next((m["content"] for m in reversed(H) if m["role"] == "assistant"), "")
    p = plat(texte); return A if A and len(texte) < 120 and "?" not in texte and _RETOUCHE.match(p) and any(_TEXTE.search(plat(u)) for u in U) else ""

# ---------------------------------------------------------------- jouer
QUIZ = [("Qui a réalisé « Pulp Fiction » ?", "Quentin Tarantino", r"tarantino"), ("Dans « Le Seigneur des anneaux », qui porte l'Anneau jusqu'au Mordor ?", "Frodon", r"frodo"), ("Quel film de 1997 a remporté onze Oscars ?", "Titanic", r"titanic"), ("Qui a réalisé « Les Dents de la mer » ?", "Steven Spielberg", r"spielberg"),
        ("Quel réalisateur a signé « Shining » et « Orange mécanique » ?", "Stanley Kubrick", r"kubrick"), ("Qui joue Jack Sparrow dans « Pirates des Caraïbes » ?", "Johnny Depp", r"depp"), ("Quel est le métier d'Amélie Poulain ?", "Serveuse", r"serveuse|bar|cafe"), ("Qui compose la musique de « Star Wars » ?", "John Williams", r"williams"),
        ("Dans quel film entend-on « Je suis ton père » ?", "« L'Empire contre-attaque »", r"empire|star wars|episode (?:5|v)\b"), ("Combien d'images par seconde a le cinéma, d'habitude ?", "24", r"\b24\b|vingt[- ]quatre"), ("Qui a réalisé « Inception » ?", "Christopher Nolan", r"nolan"), ("Quel film raconte la vie de Truman, filmé à son insu ?", "« The Truman Show »", r"truman"),
        ("Qui a réalisé « La Haine » ?", "Mathieu Kassovitz", r"kassovitz"), ("Dans « Matrix », quelle pilule Neo choisit-il ?", "La rouge", r"rouge"), ("Quel studio a produit « Le Voyage de Chihiro » ?", "Ghibli", r"ghibli"), ("Quelle est la première règle du Fight Club ?", "Ne pas parler du Fight Club", r"pas parler|jamais (?:en )?parler|interdi"),
        ("Dans quel jeu vidéo joue-t-on Link ?", "« Zelda »", r"zelda"), ("Quel animal est Sonic ?", "Un hérisson", r"herisson"), ("Quel studio a fait « The Binding of Isaac » : Edmund McMillen ou Hideo Kojima ?", "Edmund McMillen", r"mcmillen|edmund"), ("Dans quel jeu se bat-on contre Malenia ?", "« Elden Ring »", r"elden"),
        ("Quel est le métier de Mario ?", "Plombier", r"plombier"), ("Dans quel jeu construit-on avec des blocs en évitant les Creepers ?", "« Minecraft »", r"minecraft"), ("Quel dieu est le père de Zagreus dans « Hades » ?", "Hadès", r"hades"), ("Quelle est la planète la plus proche du Soleil ?", "Mercure", r"mercure"),
        ("Combien de côtés a un hexagone ?", "Six", r"\b(?:6|six)\b"), ("Quelle est la capitale de l'Australie ?", "Canberra", r"canberra"), ("Quel est le plus long fleuve de France ?", "La Loire", r"loire"), ("Qui a peint « La Joconde » ?", "Léonard de Vinci", r"vinci|leonard"), ("En quelle année l'homme a-t-il marché sur la Lune ?", "1969", r"1969|\b69\b"),
        ("Quel métal est liquide à température ambiante ?", "Le mercure", r"mercure"), ("Combien d'os a un adulte, à dix près ?", "206", r"\b(?:19[6-9]|20\d|21[0-6])\b"), ("Quel instrument mesure la lumière sur un plateau ?", "La cellule, ou posemètre", r"cellule|posemetre|luxmetre")]
DEVINETTES = [("Plus j'ai de gardiens, moins je suis gardé. Qui suis-je ?", "Un secret", r"secret", "On me confie, on ne me montre pas."), ("Je commence la nuit et je finis le matin. Qui suis-je ?", "La lettre N", r"lettre n|\bn\b", "Regarde les mots eux-mêmes."), ("Plus je suis chaud, plus je suis frais. Qui suis-je ?", "Le pain", r"\bpain\b", "On m'achète le matin."),
              ("J'ai des villes mais pas de maisons, des forêts mais pas d'arbres. Qui suis-je ?", "Une carte", r"carte|plan\b", "On me déplie."), ("Qu'est-ce qui monte et descend sans jamais bouger ?", "Un escalier", r"escalier", "Il y en a dans les immeubles."), ("Je parle toutes les langues sans en avoir appris une. Qui suis-je ?", "L'écho", r"echo", "On me trouve en montagne."),
              ("Plus on m'enlève, plus je grandis. Qui suis-je ?", "Un trou", r"\btrou\b", "Prends une pelle."), ("J'ai des dents mais je ne mords pas. Qui suis-je ?", "Un peigne", r"peigne|scie|fermeture", "Je passe tous les matins dans les cheveux."), ("Qu'est-ce qui est à toi, mais que les autres utilisent plus que toi ?", "Ton prénom", r"prenom|\bnom\b", "On te l'a donné à la naissance."),
              ("Je fais le tour de la maison sans bouger. Qui suis-je ?", "Le mur", r"\bmurs?\b|cloture|haie", "Je porte le toit."), ("Tu me vois une fois dans une minute, deux fois dans un moment et jamais dans une heure. Qui suis-je ?", "La lettre M", r"lettre m|\bm\b", "Relis les mots, pas leur sens."), ("Je peux voler sans ailes et pleurer sans yeux. Qui suis-je ?", "Un nuage", r"nuage", "Lève la tête.")]
_LANCE = re.compile(r"\b(quizz?|devinettes?|enigmes?)\b"); _FIN = re.compile(r"\b(?:stop|arrete|on arrete|j'arrete|fini|ca suffit|laisse tomber|autre chose)\b"); _SUIVANTE = re.compile(r"\b(?:suivante?|une autre|encore|prochaine|la suite|continue|vas[- ]y)\b"); _SAIT_PAS = re.compile(r"\b(?:sais pas|aucune idee|langue au chat|abandonne|passe|je seche|reponse|dis[- ]moi)\b")
THEMES = {"cinema": range(0, 16), "film": range(0, 16), "jeu": range(16, 23), "game": range(16, 23)}
def _tire(j):
    L = QUIZ if j["genre"] == "quiz" else DEVINETTES; tout = [i for i in range(len(L)) if i in THEMES.get(j.get("theme"), range(99))]; reste = [i for i in tout if i not in j["vus"]]
    if not reste: j["vus"] = []; reste = tout
    j["n"] = random.choice(reste); j["vus"].append(j["n"]); j["attend"] = True; j["indice"] = False; return L[j["n"]][0]
def jeu(d, texte):
    """La réponse du jeu en cours, ou d'un jeu qui commence ; None si ce n'en est pas un."""
    p = plat(texte); j = getattr(d, "jeu", None); m = _LANCE.search(p)
    if m and len(p.split()) < 14 and re.search(r"\b(?:fais|fait|lance|pose|donne|joue\w*|envie|veux|voudrais|encore|autre|une|un)\b", p) and not re.search(r"\b(?:ecri\w*|prepare|cree|invente|fichier|page|pour (?:mes|les|ma|mon))\b", p):
        j = d.jeu = {"genre": "quiz" if m.group(1).startswith("qui") else "devinette", "vus": (j or {}).get("vus", []) if j and (j["genre"] == "quiz") == m.group(1).startswith("qui") else [], "bon": 0, "pose": 0, "theme": next((k for k in THEMES if k in p), "") if m.group(1).startswith("qui") else ""}; return ("C'est parti. " if j["genre"] == "quiz" else "") + _tire(j)
    if not j or not j.get("genre"): return None
    if len(p.split()) > 12 or _FIN.search(p): d.jeu = None if _FIN.search(p) else j; return "D'accord, on s'arrête là%s." % (" : %d sur %d" % (j["bon"], j["pose"]) if j["pose"] else "") if _FIN.search(p) else None
    if re.search(r"\bcombien\b.{0,30}\b(?:bonnes?|points?|reponses?)|\bscore\b", p): return "%d sur %d%s." % (j["bon"], j["pose"], ", pas encore de réponse à la dernière" if j["attend"] else "")
    q, rep, motif, *aide = (QUIZ if j["genre"] == "quiz" else DEVINETTES)[j["n"]]
    if not j["attend"]: return _tire(j) if _SUIVANTE.search(p) or re.fullmatch(r"\W*(?:oui|ok|go|ouais|allez)\W*", p) else None
    if "indice" in p or "aide" in p: j["indice"] = True; return aide[0] if aide else "La réponse a %d lettres et commence par « %s »." % (len(re.sub(r"\W", "", rep)), re.sub(r"^(?:Le |La |Les |Un |Une |L'|« )", "", rep)[0])
    j["attend"] = False; j["pose"] += 1
    if re.search(motif, p): j["bon"] += 1; return "Oui, %s ! %d sur %d. Une autre ?" % (rep[0].lower() + rep[1:] if rep.split()[0] in ("Un", "Une", "Le", "La", "Ton", "Ne") else rep, j["bon"], j["pose"])
    return ("" if _SAIT_PAS.search(p) or _SUIVANTE.search(p) else "Non. ") + "C'était : %s. Une autre ?" % (rep[0].lower() + rep[1:] if rep.split()[0] in ("Un", "Une", "Le", "La", "Ton", "Ne", "Serveuse", "Plombier") else rep)

PROVERBES = ("Petit à petit, l'oiseau fait son nid.", "Qui vole un œuf vole un bœuf.", "Il ne faut pas vendre la peau de l'ours avant de l'avoir tué.", "Rien ne sert de courir, il faut partir à point.", "Après la pluie, le beau temps.", "L'habit ne fait pas le moine.", "Mieux vaut tard que jamais.", "Pierre qui roule n'amasse pas mousse.", "C'est en forgeant qu'on devient forgeron.", "Qui ne tente rien n'a rien.",
             "Tout vient à point à qui sait attendre.", "Les cordonniers sont les plus mal chaussés.", "À cœur vaillant, rien d'impossible.", "La nuit porte conseil.", "Chat échaudé craint l'eau froide.", "On ne fait pas d'omelette sans casser des œufs.")
def exact(d, texte):
    """Ce qu'un petit modèle rate toujours et que la conversation contient déjà : répéter, se rappeler le début, dire ce qu'il est."""
    p = plat(texte).strip(" ?!."); M = [m for m in d.messages[1:-1] if m["role"] in ("user", "assistant") and m.get("content")]; A = next((m["content"] for m in reversed(M) if m["role"] == "assistant"), "")
    if A and re.fullmatch(r"(?:tu peux )?(?:repete[rz]?|redis|redire)(?:[- ](?:le|ca|moi ca|la|stp|un peu))*(?: s'il te plait)?|(?:pardon|comment|hein|quoi)", p): return A
    if M and re.search(r"\b(?:de quoi|on) (?:on )?(?:parl\w+|discut\w+|disai\w+)\b.{0,14}\b(?:au (?:tout )?debut|avant|tout a l'heure|en premier)|\bc'etait quoi (?:ma|la) premiere question", p): u = next((m["content"] for m in M if m["role"] == "user"), ""); return "Tu as commencé par : « %s »" % u.strip()[:200]
    if re.search(r"\b(?:donne|dis|cite|raconte|envoie)\w*\b.{0,12}\bproverbe|^(?:un |encore un )?(?:autre )?proverbe$", p) or p in ("un autre", "encore un", "un autre stp") and A.strip(" «»\u00a0") in PROVERBES: d.proverbe = (getattr(d, "proverbe", random.randrange(len(PROVERBES))) + 1) % len(PROVERBES); return "« %s »" % PROVERBES[d.proverbe]
    if re.search(r"\b(?:qu'est-ce que|quoi|que|ce que) tu (?:ne )?(?:sais|peux|arrives?)(?: a)? pas (?:faire|a faire)|\btes (?:limites|defauts|points? faibles?)\b", p): return "Je me trompe sur les faits précis (dates, prix, noms, fiches techniques) quand je ne cherche pas sur Internet, et mon humour est inégal. Je ne paie rien, je ne commande rien et je ne change rien sur le PC sans ton accord. Pour un raisonnement long ou un gros programme, Claude ou un modèle plus gros fera mieux : je te le propose quand c'est le cas."
    m = re.search(r"\b(?:t'es|tu es|c'est|t'es pas|tu serais) (?:pas |un peu |en fait )*(chatgpt|chat gpt|claude|gemini|siri|copilot|gpt|alexa)\b", p)
    if m and "?" in texte or m and "en fait" in p: return "Non, je suis GUSTAVE. Je tourne sur ce PC, avec un modèle libre installé ici. ChatGPT, Claude et Gemini ne répondent que si tu les as reliés, et leur nom s'affiche alors au-dessus de la réponse."
    if re.search(r"\btu (?:te souviens|te souviendras|te rappelles|te rappelleras|vas te souvenir|vas m'oublier|m'oublieras)\b.{0,24}\b(?:demain|plus tard|la prochaine fois)|\btu vas m'oublier", p): return "Oui. Je garde ton prénom et ce que tu me demandes de retenir, sur ce PC, d'une conversation à l'autre. Dis « qu'est-ce que tu sais de moi ? » pour tout voir, ou « oublie ça » pour effacer."
    return None

CREUX = re.compile(r"^\W*(?:(?:Ah|Oh|Oui|Super|Ok)[ ,!]+)?(?:(?:[Cc]'est|[Ça]a) (?:vraiment |tout à fait |une? |très |là )*(?:(?:excellent|bon|super|beau|bel|très bon|très bonne|belle|bonne|superbe)e? (?:idée|question|choix|plan(?: de travail)?|approche|configuration|base|projet|point de départ|combo|setup|niveau de jeu|scénario|séquence)|(?:possible|normal|logique|compréhensible|intéressant|correct)|(?:scénario|détail|sujet|projet) (?:très )?(?:intéressant|passionnant|ambitieux)|(?:problème|défi) classique)[^.!?\n]{0,60}[.!]|(?:Pas de panique|Pas de problème|Excellente question|Bonne question)\s*[,.!])\s*")
def franc(r):
    """« C'est une excellente idée ! » en tête de chaque réponse : la formule s'en va s'il reste de quoi répondre."""
    m = CREUX.match(r); s = r[m.end():].lstrip(" ,\n") if m else ""; return s[0].upper() + s[1:] if len(re.findall(r"\w+", s)) >= 5 else r

# ---------------------------------------------------------------- la dernière lecture : vouvoiement et parenthèses
_IMPERATIFS = {"faites": "fais", "dites": "dis", "prenez": "prends", "mettez": "mets", "choisissez": "choisis", "voyez": "vois", "allez": "va", "soyez": "sois", "ayez": "aie", "lisez": "lis", "écrivez": "écris", "venez": "viens", "tenez": "tiens", "attendez": "attends", "réduisez": "réduis", "suivez": "suis", "buvez": "bois", "ouvrez": "ouvre", "offrez": "offre"}
def tutoyer(r, texte=""):
    """« Essayez ce film » → « Essaie ce film ». Un texte écrit pour quelqu'un d'autre n'est pas touché."""
    r = re.sub(r"(?<=[a-zé])\((?:e|ne)\)(s?)", r"\1", r)
    if _TEXTE.search(plat(texte)) or "```" in r or re.search(r"\b(?:objet :|bonjour,|cordialement)", r, re.I): return r
    def un(m):
        v = m.group(2); w = _IMPERATIFS.get(v.lower()) or (re.sub(r"yez$", "ie", v.lower()) if v.lower().endswith("yez") else v.lower()[:-1]); return m.group(1) + (w[0].upper() + w[1:] if v[0].isupper() else w)
    r = franc(r); r = re.sub(r"((?:^|[.!?:;,]\s+|\n\s*(?:[-*•]|\d+[.)])?\s*|\bet\s+|\bpuis\s+))([A-Za-zÀ-ÿ]{3,}(?:ez)|[Ff]aites|[Dd]ites)\b(?!-)(?=\s)", lambda m: un(m) if m.group(2).lower() not in ("chez", "assez", "nez", "rez") else m.group(), r)
    return r
