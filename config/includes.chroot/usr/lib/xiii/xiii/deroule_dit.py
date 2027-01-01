# OS XIII — créer un déroulé en le disant (NV4). « Chaque vendredi à 18 h, trie les rushes, puis demande-moi avant de les déplacer. »
#   comprendre(texte)   {nom, quand, etapes} ou None : le moment, puis les étapes, séparées par « puis », « ensuite », « enfin ». Sans modèle : ce qui est dit est gardé mot pour mot
#   repondre(d, texte)  montre les étapes, et ne crée rien sans un oui. Application développée par Matthieu Lamotte.
import re
from . import programmes as P
from .francais import plat

EXPLICITE = re.compile(r"^\W*(?:gustave\W+)?(?:(?:peux|veux)[- ]tu |tu peux )?(?:cree|creer|fais|faire|prepare|preparer|ajoute|programme)[- ]?(?:moi )?(?:un |une |ce |le )?(?:nouveau |nouvelle )?(?:deroule|automatisation|enchainement)s?\b(?: (?:qui|pour|ou) | ?[:,] ?)?")
CARTE = re.compile(r"\b(?:quand|lorsque|des que|a chaque fois que|chaque fois que|si) (?:je |j'|on )?(?:branche|insere|connecte|mets|met)s?(?: dans le lecteur)? (?:une|la|ma|mes|des|les) cartes?(?: (?:sd|cf|cfexpress|memoire|de tournage|de rushes?))*(?: dans (?:le|mon) lecteur)?\b|\b(?:quand|des que|lorsque) (?:une|la|ma) carte(?: (?:sd|cf|cfexpress|memoire))* (?:est |arrive|s')(?:branchee|inseree|connectee)?|\ba chaque carte(?: (?:sd|memoire))?(?: (?:inseree|branchee))?\b")
COUPE = re.compile(r"\s*[,;.:]?\s*\b(?:et )?(?:puis|ensuite|apr[eè]s [cç]a|apr[eè]s quoi|enfin|pour finir)\b\s*[,:]?\s*(?:tu )?|\s*,?\s+et (?=(?:fais|dis|pr[eé]pare|r[eé]sume|demande|envoie|[eé]cris|range|montre|attends?|vide|efface)\b)|\s*[,;.]\s+(?=(?:demande|redemande|attends)\b)", re.I)
ACCORD = re.compile(r"^(?:re)?demande[- ]?moi(?: (?:mon accord|confirmation|si c'est bon|l'autorisation))?(?: (?:avant (?:de |d')|pour |si (?:tu peux|je veux|on peut) )(?P<x>.+))?$|^attends? (?:que je (?:dise|valide|confirme)|mon (?:accord|feu vert|ok)).*$")
ATTENTE = re.compile(r"^attends? (?:pendant )?(\d{1,4}|une?|deux|trois|cinq|dix|quinze|vingt|trente)(?: |-)?(minutes?|min|heures?|h)\b"); NB = {"un": 1, "une": 1, "deux": 2, "trois": 3, "cinq": 5, "dix": 10, "quinze": 15, "vingt": 20, "trente": 30}
VIDER = re.compile(r"\b(?:vide|effac|format|nettoi)\w*(?: \w+)? (?:la |ma |cette )?carte\b|^(?:de )?(?:l'|la )?(?:effacer|vider|formater)$"); COPIER = re.compile(r"\b(?:copi|sauvegard|decharg|import|verifi|tri\w* (?:\w+ )?par camera)\w*")
IA = re.compile(r"\b(?:demande(?:r)? a|avec|par) (claude|chatgpt|gemini|grok)\b")
def _grand(t): t = t.strip(" ,;.:"); return t[:1].upper() + t[1:]
def _infinitif(t):
    """« d'effacer la carte » → « effacer la carte »"""
    return re.sub(r"(?i)^(?:de |d'|pour )", "", t.strip(" ?.,"))
def comprendre(texte):
    t = re.sub(r"\s+", " ", texte).strip(); p = plat(t); m = EXPLICITE.match(p); dit = bool(m)
    if m: t, p = t[m.end():].strip(" :,"), p[m.end():].strip(" :,")
    quand = None; m = CARTE.search(p)
    if m: quand = {"carte": True}; t = (t[:m.start()] + " " + t[m.end():]).strip(" ,:.")
    else:
        x = P.moment(t) if t else None
        if x and x[0]["type"] == "jours": quand, t = {"jours": x[0]["jours"], "heure": x[0]["heure"]}, x[1]
        elif x and x[0]["type"] == "une" and (dit or len(COUPE.split(t)) > 1): quand, t = {"une": x[0]["quand"]}, x[1]
        elif x: return None                                            # toutes les dix minutes, chaque mois : les tâches programmées savent le faire
    M = [x for x in COUPE.split(t) if x and x.strip(" ,;.")]; E = []; copie = False
    if not M or not quand and not dit or len(M) < 2 and not dit and not (quand or {}).get("carte"): return None
    for x in M:
        x = x.strip(" ,;."); q = plat(x); a = ACCORD.match(q); w = ATTENTE.match(q)
        if w: n = NB.get(w.group(1)) or int(w.group(1)); E.append({"g": "attente", "t": str(min(1440, n * (60 if w.group(2)[0] == "h" else 1)))}); continue
        if a:
            y = _infinitif(x[a.start("x"):]) if a.group("x") else ""
            if (quand or {}).get("carte") and y and VIDER.search(plat(y)): E.append({"g": "effacer", "t": ""})          # cette étape demande déjà l'accord, avec la liste
            else: E.append({"g": "accord", "t": "Je peux %s ?" % y if y else "Je continue ?"}); y and E.append({"g": "demande", "t": _grand(y) + ". Tu as mon accord pour cette étape."})
            continue
        if (quand or {}).get("carte") and VIDER.search(q): E.append({"g": "effacer", "t": ""}); continue
        if (quand or {}).get("carte") and COPIER.search(q) and len(q) < 140:
            if not copie: E.append({"g": "copier", "t": _ou(x)}); copie = True
            continue
        i = IA.search(q); E.append({"g": "demande", "t": _grand(re.sub(r"(?i)^(?:tu |demande[rz]? [aà] (?:claude|chatgpt|gemini|grok) (?:de |d'|s')?)", "", x)), "ia": i.group(1) if i else ""})
    if (quand or {}).get("carte") and not copie: E.insert(0, {"g": "copier", "t": ""})
    if not any(e["g"] in ("demande", "copier") for e in E): return None
    nom = "Décharger une carte" if (quand or {}).get("carte") else next(e["t"] for e in E if e["g"] == "demande"); return {"nom": " ".join(nom.split()[:6]).rstrip(" ,.")[:60], "quand": quand, "etapes": E}
def _ou(x):
    """Un dossier dit clairement : « dans D:\\Rushes », « sur ~/Films »."""
    m = re.search(r"(?:dans|sur|vers) ((?:[A-Za-z]:[\\/]|~?/)[^,;]*)", x); return m.group(1).strip() if m else ""
def ligne(k, e): return "%d. %s" % (k + 1, {"accord": "Je te demande : " + e["t"], "attente": "J'attends %s minute%s." % (e["t"], "s" * (e["t"] != "1")), "copier": "Je copie la carte, je vérifie chaque fichier et je range par caméra%s." % (" dans " + e["t"] if e["t"] else ""), "effacer": "Je te demande si je peux vider la carte."}.get(e["g"], e["t"] + (" (avec %s)" % {"claude": "Claude", "chatgpt": "ChatGPT", "gemini": "Gemini", "grok": "Grok"}[e["ia"]] if e.get("ia") else "")))
def repondre(d, texte):
    if len(texte) > 900 or "Fichier joint :" in texte: return None
    x = comprendre(texte)
    if not x: return None
    from . import deroules as DE
    if not d.ecran.autoriser("Créer le déroulé « %s » ?\n%s\n%s" % (x["nom"], DE.dite(x["quand"]), "\n".join(ligne(k, e) for k, e in enumerate(x["etapes"])))): return "D'accord, je n'ai rien créé. Redis-le autrement si une étape n'allait pas."
    try: DE.enregistrer(dict(x, dossier=getattr(d, "dossier", "") or ""))
    except DE.Pas as e: return "Je n'ai pas pu le créer : %s." % str(e).rstrip(".")
    return "Le déroulé **%s** est prêt. %s. Tu peux le changer ou l'arrêter dans Réglages, « Déroulés »." % (x["nom"], DE.dite(x["quand"]))
