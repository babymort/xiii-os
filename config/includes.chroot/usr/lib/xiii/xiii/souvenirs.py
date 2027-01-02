# OS XIII — la mémoire de GUSTAVE : ce que la personne a dit d'elle, de son équipe, de son matériel et de ses projets, gardé d'une conversation à l'autre.
# Un seul fichier texte, lisible et modifiable : ~/.local/share/xiii/gustave/memoire.md (« ## rubrique », puis « - clé : valeur » dans les mots de la personne).
# Rien n'est deviné : on ne garde que ce qui est dit clairement. Codes et mots de passe n'y entrent jamais (ils vont dans les Mémos).
# GUSTAVE › Réglages › Mémoire montre tout, retire une ligne ou tout, et coupe la mémoire. Avec un modèle en ligne, elle part avec la question.
# Application développée par Matthieu Lamotte.
import os, re, threading
from . import gustave as G
from .francais import plat, mots, _proche, quand

RUBRIQUES = ("Toi", "Préférences", "Équipe et contacts", "Projets", "Matériel", "Divers")
TOI, PREF, EQUIPE, PROJETS, MATOS, DIVERS = RUBRIQUES
MAXI = 200
SENSIBLE = re.compile(r"\b(?:codes?|mots? de passe|mdp|password|pin|digicode|iban|rib|carte (?:bleue|bancaire|de credit)|cvv|cle (?:wifi|api|de licence)|numero de secu\w*)\b|\b(?:\d[ .-]?){13,}\b")
METIERS = (r"realisat(?:eur|rice)|mont(?:eur|euse)|cadr(?:eur|euse)|chef(?:fe)? op\w*|directeur (?:de la )?photo\w*|directrice (?:de la )?photo\w*|photographe|videaste|youtubeur|youtubeuse|inge(?:nieure?)?[ -](?:du )?son|preneu(?:r|se) de son|"
           r"assistante?|script(?:e)?|regisseu(?:r|se)|electro|machino|machiniste|etalonn(?:eur|euse)|product(?:eur|rice)|journaliste|scenariste|comedien(?:ne)?|act(?:eur|rice)|technicien(?:ne)?|developpeu(?:r|se)|graphiste|independante?|intermittente?|"
           r"etudiante?|enseignante?|prof(?:esseure?)?|musicien(?:ne)?|motion designer|truquiste|decorat(?:eur|rice)|maquill(?:eur|euse)")
NOM = r"([A-ZÀ-Ý][\wà-ÿ'-]+(?: [A-ZÀ-Ý][\wà-ÿ'-]+)?)"
CHOSE = {"mail": "mail", "email": "mail", "e-mail": "mail", "adresse mail": "mail", "numero": "numéro", "numero de telephone": "numéro", "tel": "numéro", "telephone": "numéro", "portable": "numéro", "adresse": "adresse", "anniversaire": "anniversaire", "site": "site"}
_CHOSE = r"(adresse mail|e-?mail|mail|numero de telephone|numero|tel(?:ephone)?|portable|adresse|anniversaire|site)"
OUTILS_ = {"camera": "Caméra", "cam": "Caméra", "appareil": "Appareil photo", "appareil photo": "Appareil photo", "objectif": "Objectifs", "objectifs": "Objectifs", "optiques": "Objectifs", "micro": "Micro", "drone": "Drone", "enregistreur": "Enregistreur",
           "logiciel de montage": "Logiciel de montage", "melangeur": "Mélangeur", "ordinateur": "Ordinateur", "pc": "Ordinateur", "cadence": "Cadence", "format": "Format"}

def _general(): return os.path.join(G.DOSSIER, "memoire.md")
def fichier():
    from . import espaces_travail
    return espaces_travail.memoire() or _general()                    # dans un espace de travail (GL3), sa mémoire à lui
_ici = threading.local()
def sans_trace(oui): _ici.prive = bool(oui)                           # une conversation privée : la mémoire n'est ni lue ni remplie, dans ce fil
def active(): return G.reglage().get("memoire", True) and not getattr(_ici, "prive", False)

def lire(f=None):
    """[(rubrique, clé, valeur)] ; la clé est vide pour une phrase gardée telle quelle."""
    R = []; rub = DIVERS
    try: L = open(f or fichier(), encoding="utf-8", errors="replace").read().splitlines()
    except OSError: return []
    for l in L:
        if l.startswith("## "): rub = l[3:].strip() if l[3:].strip() in RUBRIQUES else DIVERS
        elif l.startswith("- ") and l[2:].strip():
            c, s, v = l[2:].strip().partition(" : "); R.append((rub, c, v) if s and "«" not in c else (rub, "", l[2:].strip().strip("«» ")))
    return R

def ecrire(R, f=None):
    f = f or fichier(); os.makedirs(os.path.dirname(f), exist_ok=True); t = "%s.tmp%d" % (f, os.getpid())
    with open(os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as o:
        o.write("# Ce que GUSTAVE retient\nTu peux corriger ou effacer une ligne ici, ou dans GUSTAVE › Réglages › Mémoire.\n")
        for r in RUBRIQUES:
            L = [x for x in R if x[0] == r]
            if L: o.write("\n## %s\n" % r + "".join("- %s\n" % ("%s : %s" % (c, v) if c else "« %s »" % v) for _r, c, v in L))
    os.replace(t, f)

def retenir(faits):
    """Ajoute ces faits ; une même clé remplace l'ancienne valeur. Rend ceux qui sont nouveaux."""
    R = lire(); N = []
    for rub, c, v in faits:
        c, v = (" ".join(x.split())[:n] for x, n in ((c, 60), (v, 240))); v = v.strip(" .!«»")
        if not v or SENSIBLE.search(plat(c + " " + v)): continue
        if any(plat(x[1]) == plat(c) and plat(x[2]) == plat(v) for x in R): continue
        if c: R = [x for x in R if plat(x[1]) != plat(c)]
        R.append((rub, c, v)); N.append((rub, c, v))
    if N: ecrire(R[-MAXI:])
    return N

def retirer(faits): ecrire([x for x in lire() if x not in faits])
def vider():
    if os.path.exists(fichier()): os.remove(fichier())

def a_toi(v):
    """« ma comédienne » → « ta comédienne »."""
    return re.sub(r"^(mon|ma|mes)\b", lambda m: {"mon": "ton", "ma": "ta", "mes": "tes"}[m.group(1).lower()], v, flags=re.I)
def phrase(x): return "%s : %s" % (x[1], a_toi(x[2])) if x[1] else "« %s »" % x[2]

# --- ce qui est dit clairement
def dit(texte, force=False):
    """Les faits que contient cette phrase, ou []. force : la personne a demandé de retenir ; à défaut de mieux, sa phrase est gardée telle quelle."""
    if "?" in texte or len(texte) > 400: return []
    if not force and re.search(r"\b(?:quel(?:le)?s?|combien|comment|pourquoi|est-ce qu\w*|qu'est-ce|conseille\w*|tu (?:peux|crois|penses))\b", plat(texte)): return []        # une question sans point d'interrogation
    P = [x for x in re.split(r"(?i)\s*(?:[,.;!]\s+(?:et\s+)?|\bet\s+)(?=(?:je|j'|j’|mon|ma|mes|le (?:mail|num)|l'adresse|[A-ZÀ-Ý]\w+ (?:c'est|est) (?:mon|ma)\b))", texte.strip()) if x.strip()]; R = []
    for x in P: R += _un(x.strip(" .!"))
    return R or ([(DIVERS, "", texte.strip(" .!"))] if force else [])

def _un(o):
    p = plat(o); n = len(p.split())
    def m(x): return re.match(x, p)
    def v(k, i=1): return o[k.start(i):k.end(i)].strip(" .!,")
    k = m(r"(?:je m'appelle|mon (?:pre)?nom (?:c'est|est)|moi,? c'est|appelle[- ]moi|tu peux m'appeler)\s+([\w' -]{2,30})$")
    if k and (p.startswith("je m'app") or v(k)[:1].isupper()) and len(v(k).split()) < 4: return [(TOI, "Prénom", " ".join(w[:1].upper() + w[1:] for w in v(k).split()))]
    k = m(r"(?:je suis|je bosse comme|je travaille comme)\s+(?:une? |aussi |actuellement )*((?:%s)\b.*)$" % METIERS)
    if k and n < 14 and not quand(v(k))[0]: return [(TOI, "Métier", v(k))]
    k = m(r"(?:(?:non|mais|en fait|gustave)\W+)*j'habite (?:actuellement |maintenant )?(?:a |au |aux |en |sur |pres de |dans )(.+)$")
    if k and n < 14 and not re.match(r"cote|deux|l'etranger|\d|quelques|proximite", plat(v(k))):
        from . import monde
        x, ou = monde.separer(v(k))
        if x: return [(TOI, "Ville", x[:1].upper() + x[1:] + (" (%s)" % ou if ou else ""))]
    k = m(r"je (?:travaille|bosse) (?:chez|pour) (?!l'instant|le moment|toi|moi|rien)(.+)$")
    if k and n < 9 and not quand(v(k))[0]: return [(TOI, "Travail", v(k))]
    k = m(r"mon %s (?:c'est|est|:)\s*(?:le )?(.+)$" % _CHOSE)
    if k and re.search(r"[\d@]|\.\w", v(k, 2)): return [(TOI, CHOSE[k.group(1)].capitalize(), v(k, 2))]
    k = m(r"(?:le |l'|la )?%s (?:de |d')" % _CHOSE)
    if k:
        c = re.match(NOM + r" (?:c'est|c’est|est|:)\s*(?:le )?(.+)$", o[k.end():])
        if c and re.search(r"[\d@]|\.\w", c.group(2)): return [(EQUIPE, "%s, %s" % (c.group(1), CHOSE[k.group(1)]), c.group(2).strip())]
    k = m(r"(mon|ma) ([a-z' -]{3,40}?) (?:s'appelle|c'est|est) ")
    if k:
        c = re.match(NOM + r"$", o[k.end():])
        role = o[k.start(1):k.end(2)].lower()
        if c and re.match(r"(?:projet|film|court[- ]metrage|documentaire|doc|clip|serie|emission|chaine|spectacle)\b", k.group(2)): return [(PROJETS, c.group(1), role)]
        if c and not re.match(r"(?:%s)\b" % "|".join(OUTILS_), k.group(2)): return [(EQUIPE, c.group(1), role)]
    c = re.match(NOM + r",? (?:c'est|c’est|est) ((?:mon|ma) .{3,60})$", o)
    if c: return [(EQUIPE, c.group(1), c.group(2))]
    k = m(r"(?:mon|ma|mes) (%s)(?: principale?)? (?:c'est|est|sont|ce sont) (?:une? |des |le |la |l')?(.+)$" % "|".join(sorted(OUTILS_, key=len, reverse=True)))
    if k and re.search(r"\d|[A-ZÀ-Ý]", v(k, 2)) and n < 14: return [(MATOS, OUTILS_[k.group(1)], v(k, 2))]
    k = m(r"je (?:tourne|filme|monte)\s+(?:(toujours|d'habitude|souvent|en general|presque toujours)\s+)?((?:en|avec|sur|a) .+)$")
    if k and (k.group(1) or re.search(r"\d|[A-ZÀ-Ý]{2}|resolve|premiere|kdenlive|avid|final cut", p + " " + v(k, 2))) and not any(quand(v(k, 2))[:2]) and n < 12: return [(MATOS, "Montage" if p.startswith("je monte") else "Tournage", v(k, 2))]
    k = m(r"(?:mon|ma) (projet|film|court[- ]metrage|documentaire|doc|clip|serie|emission|chaine)(?: actuel(?:le)?| en cours| youtube)? (?:s'appelle|c'est|est|:)\s*(.+)$")
    if k and n < 14 and (v(k, 2)[:1].isupper() or "s'appelle" in p): return [(PROJETS, v(k, 2).strip("«» \"")[:60], "mon " + o[k.start(1):k.end(1)] if k.group(1) not in ("serie", "emission", "chaine") else "ma " + o[k.start(1):k.end(1)])]
    k = m(r"(?:a partir de maintenant|desormais|dorenavant|a l'avenir|d'habitude|en general|en regle generale),?\s+(.+)$")
    if k and n > 3: return [(PREF, "", o)]
    k = m(r"(?:moi )?(?:je prefere|j'aime (?:pas|mieux|beaucoup)|je n'aime pas|je deteste|je veux (?:toujours|jamais))\s+(.+)$")
    if k and 3 < n < 25 and not re.match(r"(?:ce|cette|ces|celui|celle|celles|ca|comme|(?:l[ea]s? )?(?:premiere?|deuxieme|seconde?|troisieme|derniere?|meme|version|autre|\d)|l'autre)\b", k.group(1)) and not any(quand(v(k))[:2]): return [(PREF, "", o)]
    return []

# --- s'en servir
def moi(cle): return next((v for r, c, v in lire() if r == TOI and c == cle), "") or (next((v for r, c, v in lire(_general()) if r == TOI and c == cle), "") if cle in ("Prénom", "Ville") else "")          # le prénom et la ville valent partout, même dans un espace
def prenom(): return moi("Prénom").split(" ")[0] if active() else ""

VAGUE = {"quoi", "moi", "deja", "sais", "souviens", "connais", "connait", "rappelle", "habite", "retenu", "tete", "mon", "ma", "mes", "tu", "te", "qui", "est", "dit", "avait", "actuel", "principal", "principale"}
def cherche(t, partout=False):
    """Les faits dont tous les mots de la question se retrouvent (dans la clé et la rubrique ; dans la valeur aussi pour une phrase, ou si « partout »)."""
    M = [m for m in mots(t) if m not in VAGUE]
    return [x for x in lire() if M and all(any(_proche(m, k) for k in mots(x[1] + ("" if x[1] and not partout else " " + x[2]))) for m in M)]

def question(texte):
    """Réponse tirée de la mémoire, ou None."""
    o = texte.strip(" ?!."); p = plat(o); R = lire()
    if re.search(r"\b(?:qu'est-ce que tu|que|tu) (?:sais|as retenu|retiens|connais|te souviens)\b.{0,14}\b(?:de|sur|a propos de) moi\b|\btu te souviens de (?:moi|quoi)\b|\b(?:montre|affiche|ouvre|dis)[- ]?(?:moi )?(?:ta memoire|ce que tu (?:sais|retiens))|\bt'as retenu quoi\b", p):
        return "\n".join("**%s**\n%s" % (r, "\n".join("- " + phrase(x) for x in R if x[0] == r)) for r in RUBRIQUES if any(x[0] == r for x in R)) if R else "Rien pour l'instant. Dis-moi par exemple « je m'appelle… », « ma caméra c'est… » ou « retiens que… »."
    if re.search(r"\b(?:comment je m'appelle|(?:c'est quoi|quel est|tu (?:connais|sais)) mon (?:pre)?nom|(?:qui suis-je|je suis qui)$)", p): return "Tu t'appelles **%s**%s." % (moi("Prénom"), ", " + moi("Métier") if moi("Métier") and "qui" in p else "") if moi("Prénom") else "Tu ne me l'as pas encore dit. Dis « je m'appelle… » et je m'en souviendrai."
    if not R: return None
    if re.match(r"ou (?:est-ce que )?j'habite|j'habite ou|dans quelle ville", p): return "Tu habites à **%s**." % moi("Ville") if moi("Ville") else None
    if re.match(r"(?:je fais quoi dans la vie|c'est quoi mon (?:metier|travail|boulot))", p) and moi("Métier"): return "Tu es %s." % moi("Métier")
    if re.search(r"\b(?:mes|mon) (?:projets?|films?)(?: en cours| actuels?)?$", p) and re.match(r"c'est quoi|quel|rappelle|je (?:bosse|travaille) sur", p) and any(x[0] == PROJETS for x in R): return "\n".join("- **%s**, %s" % (x[1], a_toi(x[2])) if x[1] else "- « %s »" % x[2] for x in R if x[0] == PROJETS)
    k = re.match(r"(?:c'est qui|qui (?:est|c'est)|tu (?:connais|te souviens d[e'])|(?:qu'est-ce que )?tu sais quoi (?:de|sur)|qu'est-ce que tu sais (?:de|d'|sur))\s*(.+)$", p)
    if k:
        L = [x for x in R if mots(k.group(1)) and all(any(_proche(m, n) for n in mots(x[1] + " " + x[2])) for m in mots(k.group(1)))]
        return ("\n".join("- " + phrase(x) for x in L) if len(L) > 1 else phrase(L[0]) + ".") if L else None
    if re.match(r"(?:c'est quoi|c'est quand|quel(?:le)?s? (?:est|sont|etait)|rappelle[- ]moi|donne[- ]moi|tu te souviens|tu sais|c'est combien|j'ai quoi comme|t'as|tu as|c'est ou)\b", p) and not re.search(r"\b(?:fichier|dossier|note|pdf|devis|contrat|facture)\b", p):
        L = cherche(re.sub(r"^(?:c'est quoi|c'est quand|quel(?:le)?s? (?:est|sont|etait)|rappelle[- ]moi|donne[- ]moi|tu te souviens|tu sais|c'est combien|j'ai quoi comme|c'est ou)\s*", "", p))
        if L: return "\n".join(phrase(x) for x in L[:5]) + ("." if len(L) == 1 and L[0][1] else "")
    return None

def pour(texte):
    """Ce qu'il est utile de rappeler à un petit modèle pour cette demande, et rien d'autre : un fait sans rapport le ferait dévier."""
    if not active(): return ""
    M = mots(texte); R = lire(); p = plat(texte); L = [x for x in R if x[0] != TOI and any(len(m) > 2 and any(_proche(m, k) for k in mots(x[1] or x[2])) for m in M)]
    if re.search(r"\b(?:mail|message|sms|lettre|ecri[srt]|redige|reponds?)\b", p): L += [x for x in R if (x[0] == PREF and re.search(r"mail|message|sms|ecri|ton\b|tutoi|vouvoi|sign", plat(x[2]))) or x[1] in ("Prénom", "Métier")]
    if re.search(r"\bchez moi\b|\bd'ici\b|\bdans le coin\b|\bautour de moi\b|\bma (?:ville|region|commune)\b|\bsort(?:ir|ie)\b|\bbalade\b|\btrajet\b", p): L += [x for x in R if x[1] == "Ville"]
    if re.search(r"\b(?:filmer|tourner|cadrer|reglages?|camera|iso|obturateur|objectif|optique|monter|montage|export)\w*\b", p): L += [x for x in R if x[0] == MATOS]
    return "; ".join("%s : %s" % x[1:] if x[1] else x[2] for x in dict.fromkeys(L[:8]))

def depuis(vus):
    """Ce qui a été retenu depuis le début de cette conversation, ici ou dans une autre : il le sait tout de suite, pas à la prochaine."""
    N = [x for x in tout().split("\n")[1:] if x not in vus]; return "Ce que tu sais aussi de l'utilisateur, plus récent que le reste :\n" + "\n".join(N) if N else ""

def tout():
    """Pour un modèle capable : toute la mémoire, en tête de conversation."""
    R = lire() if active() else []
    return "Ce que l'utilisateur t'a dit les fois d'avant, dans ses mots (sers-t'en seulement si c'est utile) :\n" + "\n".join("- %s : %s" % x[1:] if x[1] else "- « %s »" % x[2] for x in R)[:4000] if R else ""
