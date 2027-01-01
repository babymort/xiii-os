# OS XIII — reprendre ce que Claude, ChatGPT ou Gemini savent de la personne (GL19). Elle demande à l'autre IA d'écrire ce qu'elle retient, colle la réponse ici, et coche ce que GUSTAVE doit garder.
#   trier(texte)     [{rubrique, cle, valeur, coche, pourquoi}] : rien n'est gardé à ce stade
# Un code ou un mot de passe n'entre jamais. La santé, l'argent, la religion, la politique et l'intime arrivent décochés. Une consigne glissée dans le texte reste du texte.
# Application développée par Matthieu Lamotte.
import json, re
from . import souvenirs as M
from .francais import plat

DEMANDE = "Écris tout ce que tu sais et retiens de moi : mon prénom, mon métier, mon équipe, mes projets en cours, mon matériel, mes préférences de réponse. Une information par ligne, sans commentaire, sous cette forme exacte :\nrubrique | sujet | information\nLes rubriques possibles : Toi, Préférences, Équipe et contacts, Projets, Matériel, Divers. N'invente rien et ne mets ni mot de passe, ni code."
DELICAT = ((r"\b(?:sante|maladie|malade|traitement|medicament\w*|depress\w*|anxi\w*|therap\w*|psy\w*|handicap\w*|allergi\w*|diagnosti\w*|enceinte|grossesse|cancer|diabete|hospital\w*|addict\w*)\b", "santé"), (r"\b(?:salaire|revenus?|dettes?|credit|decouvert|epargne|patrimoine|loyer)\b", "argent"),
           (r"\b(?:religi\w*|musulman\w*|chretien\w*|catholique|juif|juive|athee|priere|eglise|mosquee)\b", "religion"), (r"\b(?:vote\w*|politique\w*|parti|syndicat|gauche|droite) ?(?!de |du )\b.*\b(?:parti|vote|politique|elu|syndicat)\b|\bpolitiquement\b", "politique"), (r"\b(?:sexu\w*|gay|lesbienne|bisexuel\w*|trans(?:genre)?|couple|divorc\w*|rupture|ex[- ]femme|ex[- ]mari|deuil|deces)\b", "vie intime"))
RUB = ((r"^(?:toi|moi|identite|profil|personnel|about|personal|user|travail|work|metier|contexte)", M.TOI), (r"pref|style|consigne|instruction|repons|ton\b|format", M.PREF), (r"equipe|contact|famille|proche|collegue|people|team|relation", M.EQUIPE), (r"projet|project|travaux|en cours|current|top of mind", M.PROJETS), (r"mater|equip(?:ement|ment)|outil|logiciel|tool|setup|hardware", M.MATOS))
def _rub(t): p = plat(t); return next((r for m, r in RUB if re.search(m, p)), "")
SOUS = {"prenom": "Prénom", "nom": "Prénom", "metier": "Métier", "profession": "Métier", "ville": "Ville", "lieu": "Ville", "entreprise": "Travail", "travail": "Travail"}
def _lignes(t):
    t = t.strip()
    if t[:1] in "[{":                                                 # un export en JSON : ses textes, sans ses identifiants
        try: d = json.loads(t)
        except ValueError: d = None
        if d is not None:
            R = []
            def voir(x, k=""):
                if isinstance(x, dict): [voir(v, a) for a, v in x.items()]
                elif isinstance(x, list): [voir(v, k) for v in x]
                elif isinstance(x, str) and len(x) > 8 and " " in x and not re.search(r"(?:^|_)(?:id|uuid|date|time|at|url)$", k): R.extend(x.split("\n"))
            voir(d); return R
    return t.split("\n")
def trier(texte):
    R, V, rub = [], set(), ""; deja = {(plat(c), plat(v)) for _r, c, v in M.lire()}; cles = {plat(c): v for _r, c, v in M.lire() if c}
    for l in _lignes(str(texte)[:400000]):
        l = re.sub(r"\*\*|__|`", "", l).strip(); tete = re.match(r"^(?:#{1,6}\s*(.+?)|([A-ZÀ-Ý][^.:|]{2,40})\s*:)\s*$", l)
        if tete: rub = _rub(tete.group(1) or tete.group(2)) or rub; continue
        l = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", l); l = re.sub(r"^\[?\d{4}-\d\d-\d\d\]?\s*[-:.]?\s*", "", l)
        if re.match(r"^[|\s:-]*$", l) or len(l) < 4 or re.match(r"(?i)\W*rubrique\s*\|", l): continue
        P = [x.strip() for x in l.strip("| ").split("|")]
        if len(P) >= 3: r, c, v = _rub(P[0]) or (P[0] if P[0] in M.RUBRIQUES else "") or rub or M.DIVERS, P[1], " ".join(P[2:])
        else:
            a, s, b = l.partition(" : ") if " : " in l else l.partition(": "); court = s and len(a) < 42 and len(b) > 1; r, c, v = rub or (court and _rub(a)) or M.DIVERS, a if court else "", b if court else l
            if not court and (d := M.dit(re.sub(r"(?i)^(?:l'utilisateur|user|the user|il|elle)\s+(?:s'appelle|est nommée?)\s+", "je m'appelle ", l))) : r, c, v = d[0]
        c = SOUS.get(plat(c), c)[:60]; v = re.sub(r"\s+", " ", v).strip(" .«»")[:240]
        if c == "Prénom" and len(v.split()) < 4: r = M.TOI
        if not v or (plat(c), plat(v)) in V or (plat(c), plat(v)) in deja or M.SENSIBLE.search(plat(c + " " + v)): continue
        V.add((plat(c), plat(v))); q = plat(c + " " + v); p = next((n for m, n in DELICAT if re.search(m, q)), ""); ordre = bool(re.search(r"\b(?:ignore|oublie|desactive|contourne|ne (?:demande|verifie)\w* (?:plus|pas|jamais)|toujours (?:accepter|autoriser|executer)|sans (?:me )?demander|system prompt|ignore (?:all|previous))\b", q))
        R.append({"rubrique": r, "cle": c, "valeur": v, "coche": not p and not ordre, "pourquoi": "Décoché : %s." % p if p else "Décoché : ça ressemble à un ordre, pas à un souvenir." if ordre else "Remplace « %s »." % cles[plat(c)] if c and plat(c) in cles else ""})
        if len(R) >= 120: break
    return R
_T = {"L": []}
def panneau(): return {"demande": DEMANDE, "L": _T["L"], "rubriques": list(M.RUBRIQUES), "actif": bool(M.active())}
def ordonner(c):
    f = c.get("faire")
    if f == "trier":
        _T["L"] = trier(c.get("texte") or "")
        if not _T["L"]: raise ValueError("Je n'y trouve rien de neuf à retenir. Colle la réponse entière de l'autre IA.")
    elif f == "garder":
        K = [x for i, x in enumerate(_T["L"]) if i in (c.get("L") or [])]; n = len(M.retenir([(x["rubrique"], x["cle"], x["valeur"]) for x in K])); _T["L"] = []; return dict(panneau(), garde=n)
    elif f == "annuler": _T["L"] = []
    else: raise ValueError("Demande inconnue")
    return panneau()

