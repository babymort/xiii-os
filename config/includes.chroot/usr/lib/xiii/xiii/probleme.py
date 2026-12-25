# OS XIII — les problèmes à énoncé : « une camionnette loue 45 € par jour plus 0,20 € par kilomètre, pour 3 jours et 260 km… ».
# Un modèle comprend l'énoncé mais compte mal, surtout un petit. Il écrit donc les calculs, et c'est le programme qui les fait.
# Plusieurs essais indépendants sont comparés : la réponse retenue est celle sur laquelle ils tombent d'accord. Sans accord, la main revient au modèle, qui réfléchit.
# Application développée par Matthieu Lamotte.
import ast, datetime, json, math, re
from .francais import JOURS, MOIS, MOIS_VRAI, plat

NOMBRE = re.compile(r"\d+(?:[.,]\d+)?|\b(?:deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|quinze|vingt|trente|cent|mille|moitie|double|triple|tiers|quart|demi\w*|chacune?|chaque)\b")
DEMANDE = re.compile(r"\bcombien\b|\bquel(?:le)?s? (?:est|sont|sera|serait|age|heure|total|prix|montant|duree|distance|vitesse|somme|nombre|longueur|reste)\b|\ba quelle heure\b|\bquelle heure\b")
AILLEURS = re.compile(r"\b(?:fichiers?|dossiers?|agenda|rendez|rdv|taches?|mails?|messages?|note|notes|internet|ecran|(?:mon|ce) (?:disque|ssd)|batterie|budget\.\w+)\b|\.(?:csv|xlsx?|pdf|docx?|txt)\b|~|/\w")
ORDRE_ = re.compile(r"\W*(?:peux[- ]tu |tu peux )?(?:ajoute|cree|note|rappelle|programme|mets|range|supprime|envoie|ouvre|lance|ecri[st]|redige|prepare|fais[- ]moi (?:un|une)|dessine|traduis|cherche)\b")
DATES = re.compile(r"\b(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)s\b|\bcombien de (?:jours|semaines|mois|temps)\b.*\b(?:janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre|noel)\b")        # le calendrier a son propre calcul
def est(texte):
    """Un énoncé avec ses données et une question chiffrée. Ni un calcul tout écrit, ni une question sur les fichiers ou l'agenda de la personne."""
    p = plat(texte)
    n, k = len(re.findall(r"[a-z]{2,}|\d+", p)), len(NOMBRE.findall(p))
    return n >= 13 and k >= 2 and (bool(re.search(r"[.!?;]\s+\S", texte)) or k >= 3 or n >= 20) and bool(re.search(r"\d", p)) and bool(DEMANDE.search(p)) and not AILLEURS.search(p) and not ORDRE_.match(p) and not DATES.search(p)

_LEQUEL = r"(?P<%s>\d{1,2}|1er)"; _DU = r"(?: (?P<%s>" + "|".join(MOIS) + r"))?(?: (?P<%s>\d{4}))?"
PERIODE = re.compile(r"\b(?:entre le|du) (?:(?:%s) )?%s%s (?:et le|au) (?:(?:%s) )?%s (?P<mb>%s)(?: (?P<ab>\d{4}))?\b" % ("|".join(JOURS), _LEQUEL % "ja", _DU % ("ma", "aa"), "|".join(JOURS), _LEQUEL % "jb", "|".join(MOIS)))
AU_MOIS = re.compile(r"\b(?:en|au mois d[e']|dans le mois d[e']|de|d') ?(?P<m>%s)(?: (?P<a>\d{4}))?\b" % "|".join(MOIS))
COMPTE_J = re.compile(r"\bcombien (?:(?:y a-t-il|il y a|y a) )?(?:de |d')(%s|week-?ends?|jours ouvr(?:es|ables)|jours)\b" % "|".join(j + "s" for j in JOURS))
def calendrier(texte, auj=None):
    """« Combien de dimanches en janvier 2027 ? » : compté sur le calendrier, jamais deviné."""
    p = plat(texte); q = COMPTE_J.search(p); auj = auj or datetime.date.today()
    if not q or re.search(r"\blibres?\b|\bagenda\b|\btravaill|\bfichiers?\b", p): return None
    m = PERIODE.search(p); n = m or AU_MOIS.search(p)
    if not n or not re.fullmatch(r"(?:[\s,]|y a-t-il|il y a|y a|ca fait|on a|j'ai|reste-t-il|compte-t-on|trouve-t-on|exactement)*", p[q.end():n.start()]): return None        # « combien de jours pour tourner en janvier » n'est pas une question de calendrier
    try:
        if m:
            g = m.groupdict(); mb = MOIS.index(g["mb"]) + 1; ma = MOIS.index(g["ma"]) + 1 if g["ma"] else mb; J = [1 if g[x] == "1er" else int(g[x]) for x in ("ja", "jb")]
            ab = int(g["ab"] or 0) or (auj.year if datetime.date(auj.year, mb, J[1]) >= auj else auj.year + 1); aa = int(g["aa"] or 0) or (ab if (ma, J[0]) <= (mb, J[1]) else ab - 1)
            a, b = datetime.date(aa, ma, J[0]), datetime.date(ab, mb, J[1]); ou = "du %s%s au %s %s %d" % ("1er" if a.day == 1 else a.day, "" if (a.year, a.month) == (b.year, b.month) else " " + MOIS_VRAI[a.month - 1] + ("" if a.year == b.year else " %d" % a.year), "1er" if b.day == 1 else b.day, MOIS_VRAI[b.month - 1], b.year)
        else:
            k = MOIS.index(n["m"]) + 1; an = int(n["a"] or 0) or (auj.year if k >= auj.month else auj.year + 1); a = datetime.date(an, k, 1); b = datetime.date(an + k // 12, k % 12 + 1, 1) - datetime.timedelta(1); ou = "en %s %d" % (MOIS_VRAI[k - 1], an)
    except ValueError: return None
    if not 0 <= (b - a).days < 4000: return None
    T = [a + datetime.timedelta(i) for i in range((b - a).days + 1)]; quoi = q[1]
    if quoi == "jours": return "Il y a **%d jours** %s%s." % (len(T) if n is not m else (b - a).days, ou, "" if n is not m else ", et %d en comptant le premier et le dernier" % len(T))
    if quoi.startswith("jours"): return "Il y a **%d jours %s** %s, jours fériés non retirés." % (sum(x.weekday() < (5 if quoi.endswith("vres") else 6) for x in T), "ouvrés" if quoi.endswith("vres") else "ouvrables", ou)
    L = [x for x in T if x.weekday() == (5 if quoi.startswith("week") else JOURS.index(quoi[:-1]))]; nom = "week-end" if quoi.startswith("week") else quoi[:-1]
    if not L: return "Il n'y a aucun %s %s." % (nom, ou)
    D = ["1er" if x.day == 1 else str(x.day) for x in L]; liste = " : %s %s%s" % ("les" if len(D) > 1 else "le", ", ".join(D[:-1]) + (" et " if len(D) > 1 else ""), D[-1]) if a.month == b.month and a.year == b.year else ""
    return "Il y a **%d %s%s** %s%s." % (len(L), nom, "s" if len(L) > 1 else "", ou, liste)

_T = {"type": "string"}
SCHEMA = {"type": "object", "properties": {"etapes": {"type": "array", "minItems": 1, "maxItems": 7, "items": {"type": "object", "properties": {"quoi": _T, "calcul": _T}, "required": ["quoi", "calcul"]}}, "reponse": _T}, "required": ["etapes", "reponse"]}
CONSIGNE = """Tu résous un problème. Tu écris les calculs, un programme les fera à ta place. Réponds en JSON.
etapes : chaque calcul, dans l'ordre. « quoi » dit ce qu'on cherche, « calcul » contient seulement des nombres, + - * / et des parenthèses. R1, R2, R3 sont les résultats des étapes 1, 2, 3. Une heure ou une durée s'écrit 21h40 ou 4h35.
reponse : une phrase complète qui répond à la question, avec {R} à la place du dernier résultat et son unité.
1 To vaut 1000 Go. Un prix par jour se multiplie par le nombre de jours, un prix par kilomètre par le nombre de kilomètres.
Lis tout l'énoncé : presque tous les nombres servent."""
EXEMPLES = [("Une salle coûte 80 € par jour et 15 € par heure de technicien. Pour 2 jours et 6 heures de technicien, combien je paie ?", {"etapes": [{"quoi": "la salle", "calcul": "80*2"}, {"quoi": "le technicien", "calcul": "15*6"}, {"quoi": "le total", "calcul": "R1+R2"}], "reponse": "Tu paies {R} € en tout."}),
            ("Léa a 4 ans de plus que Paul. À eux deux, ils ont 30 ans. Quel âge a Paul ?", {"etapes": [{"quoi": "deux fois l'âge de Paul", "calcul": "30-4"}, {"quoi": "l'âge de Paul", "calcul": "R1/2"}], "reponse": "Paul a {R} ans."}),
            ("On part à 22h50 et la route dure 3h25. À quelle heure arrive-t-on ?", {"etapes": [{"quoi": "l'heure d'arrivée", "calcul": "22h50+3h25"}], "reponse": "On arrive à {R}."})]

class _Pas(ValueError): pass
def _valeur(n):
    if isinstance(n, ast.Expression): return _valeur(n.body)
    if isinstance(n, ast.Constant) and type(n.value) in (int, float): return float(n.value)
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)): return -_valeur(n.operand) if isinstance(n.op, ast.USub) else _valeur(n.operand)
    if isinstance(n, ast.BinOp):
        a, b = _valeur(n.left), _valeur(n.right)
        if isinstance(n.op, ast.Add): return a + b
        if isinstance(n.op, ast.Sub): return a - b
        if isinstance(n.op, ast.Mult): return a * b
        if isinstance(n.op, ast.Div) and b: return a / b
    raise _Pas
HEURE = re.compile(r"\b(\d{1,3}) ?[hH:] ?(\d{2})\b|\b(\d{1,3}) ?h\b")
def _faire(calcul, R):
    """(valeur, sorte) : « h » si le calcul porte sur des heures, compté en minutes."""
    t = str(calcul).strip().rstrip("=").replace("×", "*").replace("÷", "/").replace("−", "-").replace("–", "-").replace("\u202f", " ").replace("\u00a0", " "); h = bool(HEURE.search(t)); vus = []
    t = HEURE.sub(lambda m: str(int(m.group(1) or m.group(3)) * 60 + int(m.group(2) or 0)), t)
    def un(m):
        i = int(m.group(1)) - 1
        if not 0 <= i < len(R): raise _Pas
        vus.append(R[i][1]); return "(%r)" % R[i][0]
    t = re.sub(r"\bR(\d)\b", un, t); t = re.sub(r"(?<=\d) (?=\d{3}\b)", "", t); t = re.sub(r"(?<=\d),(?=\d)", ".", t); t = re.sub(r"\s*(?:€|euros?|%|Go|km|min\w*|jours?|heures?|personnes?)\s*", " ", t)
    if len(t) > 300 or re.search(r"[^\d\s.+*/()-]|\*\*", t): raise _Pas
    try: v = _valeur(ast.parse(t.strip(), mode="eval"))
    except (SyntaxError, RecursionError, MemoryError) as e: raise _Pas from e
    if abs(v) > 1e15: raise _Pas
    return v, "h" if h or "h" in vus and not re.search(r"[*/]", t) else ""
def dire(v, sorte="", horloge=False):
    if sorte == "h": v = v % 1440 if horloge else v; return "%d h %02d" % divmod(round(abs(v)), 60)
    n = round(v, 2); t = "%d" % n if n == int(n) else ("%.2f" % n).rstrip("0"); e, _p, d = t.partition("."); return re.sub(r"(?<=\d)(?=(?:\d{3})+$)", " ", e) + ("," + d if d else "")
def arrondir(v, texte):
    """« Combien de jours entiers ? » 7,56 → 7. « Combien de cartes faut-il ? » 7,56 → 8."""
    p = plat(texte)
    if v == int(v) or v < 0: return v
    if re.search(r"\bcombien d[e'][^.?]*\b(?:entiers?|entieres?|complets?|completes?|pleins?|pleines?|au maximum|au plus)\b", p): return float(math.floor(v))
    if re.search(r"\bcombien d[e'] ?(?!heures?|temps|litres?|kilos?|euros?|metres?|km|kilometres?|go|to|minutes?|l |g )[a-z-]+[^.?]*\b(?:faut|faudra|faudrait|besoin|necessaires?|prevoir|louer|acheter|au minimum|au moins)\b", p): return float(math.ceil(v))
    return v
def oublies(t, texte):
    """Les nombres de l'énoncé qu'aucun calcul n'utilise, et les résultats calculés puis laissés de côté."""
    N = lambda x: {float(a.replace(",", ".")) for a in re.findall(r"\d+(?:[.,]\d+)?", re.sub(r"(?<=\d)[ \u202f\u00a0](?=\d{3}\b)", "", HEURE.sub(" ", x)))}
    try: C = [str(e["calcul"]) for e in json.JSONDecoder().raw_decode(t[t.index("{"):])[0]["etapes"][:7]]
    except (ValueError, KeyError, TypeError): return []
    vus = N(" ; ".join(C)); R = []; perdus = []
    try:
        for c in C: R.append(_faire(c, R))
    except _Pas: return []
    for i, c in enumerate(C[:-1]):
        apres = " ; ".join(C[i + 1:]); v = R[i][0]
        if re.search(r"\d\D*[-+*/×÷]", c) and not re.search(r"\bR%d\b" % (i + 1), apres) and not R[i][1] and not any(abs(x - abs(v)) < .01 for x in N(apres)): perdus.append(v)
    return [a for a in sorted(N(texte)) if a not in vus and not any(abs(b - x) < 1e-9 for x in vus for b in (a / 100, 1 - a / 100, 1 + a / 100, 100 - a))] + perdus
def poser(texte):
    """L'énoncé tel que le modèle le lit : une seule unité quand il en mélange deux."""
    if re.search(r"\d ?Go\b", texte): texte = re.sub(r"(\d+(?:[.,]\d+)?) ?To\b", lambda m: "%d Go" % round(float(m.group(1).replace(",", ".")) * 1000), texte)
    return texte
def lire(t, texte=""):
    """La réponse du modèle, calculée : (valeur, texte) ou None."""
    i = (t or "").find("{")
    if i < 0: return None
    try: x = json.JSONDecoder().raw_decode(t[i:])[0]; E = x["etapes"][:7]; phrase = str(x["reponse"]).strip()
    except (ValueError, KeyError, TypeError): return None
    R, L = [], []; fait = False
    try:
        for e in E:
            v = _faire(e["calcul"], R); R.append(v); c = re.sub(r"\bR(\d)\b", lambda m: dire(*R[int(m.group(1)) - 1]), str(e["calcul"]).strip()).replace("*", " × ").replace("/", " ÷ "); c = re.sub(r"(?<=[\d)])\s*[-−–]\s*(?=[\d(])", " - ", re.sub(r"\s*([+×÷])\s*", r" \1 ", c))
            if not re.search(r"[-+*/×÷−–]", str(e["calcul"]).strip(" -")): continue        # « 45 = 45 » : une donnée recopiée, pas un calcul
            q = str(e["quoi"]).strip().rstrip(" :."); fait = True; L.append("%s : %s = %s" % (q[:1].upper() + q[1:], c.replace(".", ","), dire(*v)))
    except (_Pas, KeyError, TypeError): return None
    if not fait or not re.search(r"[-+*/×÷−–]|\bR\d", str(E[-1]["calcul"]).strip(" -")): return None        # il finit sur une donnée de l'énoncé, pas sur un résultat
    v, s = R[-1]
    if v < 0 and not re.search(r"\b(?:temperature|degres?|solde|decouvert|difference|perte|negatif|manque)\b", plat(texte)): return None        # « -3,54 jours »
    if not s and (n := arrondir(v, texte)) != v: L.append("Arrondi à l'entier %s : %s" % ("au-dessus" if n > v else "en dessous", dire(n))); v = n
    horloge = s == "h" and bool(re.search(r"\b(?:a|vers) \{r\}|heure", plat(phrase))); r = dire(v, s, horloge)
    if not s and v != int(v) and v < 1000 and re.search(r"\{R\} ?h(?:eures?)?\b", phrase): r = dire(v * 60, "h"); phrase = re.sub(r"\{R\} ?h(?:eures?)?\b", "{R}", phrase)        # 5,33 heures : 5 h 20
    if not s and v == int(v) and v >= 60 and re.search(r"\{R\} ?min(?:utes?)?\b", phrase): r = dire(v, "h"); phrase = re.sub(r"\{R\} ?min(?:utes?)?\b", "{R}", phrase)        # 320 minutes : 5 h 20
    phrase = phrase.replace("{R}", r) if "{R}" in phrase else ""
    if s == "h": phrase = re.sub(r"(\d h \d\d) ?(?:h|heures?|min(?:utes?)?)\b", r"\1", phrase)
    lendemain = " (le lendemain)" if horloge and v >= 1440 and "lendemain" not in phrase else ""
    if lendemain: phrase = phrase.replace(r, r + lendemain, 1)
    return (round(v % 1440 if horloge else v, 2), s), "%s\n\n%s" % (phrase or "Le résultat est %s." % r, "\n".join("- " + l for l in L)) if len(L) > 1 else phrase or "%s." % L[0]

def resoudre(demander, texte, essais=3, stop=lambda: False):
    """demander(messages, température, schéma, numéro) → texte. Rend la réponse quand deux essais tombent d'accord, sinon None."""
    texte = poser(texte); M = [{"role": "system", "content": CONSIGNE}] + [m for q, r in EXEMPLES for m in ({"role": "user", "content": q}, {"role": "assistant", "content": json.dumps(r, ensure_ascii=False)})] + [{"role": "user", "content": texte}]; vus = {}
    rappel = ""
    for i in range(max(2, essais)):
        if stop(): return None
        t = demander(M[:-1] + [{"role": "user", "content": texte + rappel}], (0, .5, .8, .6, .9)[i % 5], SCHEMA, i); x = lire(t, texte)
        if not x: continue
        o = oublies(t, texte)                                        # il a sauté une donnée : l'essai suivant le sait
        if o: rappel = "\n\n(Un premier calcul n'utilisait pas %s. Vérifie s'il le faut.)" % " ni ".join(dire(a) for a in o[:4])
        if len(o) > 1: continue                                      # deux données ignorées : ce compte-là est faux, même répété
        if x[0] in vus: return vus[x[0]]
        vus[x[0]] = x[1]
    return None

def repondre(d, texte):
    """La même chose pour une conversation. Avec ALPHA, chaque essai est fait par un modèle différent s'il y en a plusieurs."""
    from . import alpha, fiches_tournage as T, gustave as G
    c = calendrier(texte)
    if c: return c
    if not est(texte) or not d.local() or T.fiche(texte, ""): return None        # un débit, une durée de carte : la fiche vérifiée passe devant
    E = list({alpha._cle(o): o for o in alpha.equipe(d).values() if o is None or o["par"] == "ici" and not G.petit(o["cle"])}.values()) if alpha.actif() else [d.prete]
    d.ecran.etat("Je pose le problème"); avant = d.prete
    def demander(M, t, schema, i):
        d.prete = E[i % len(E)] if E else avant
        try: return d.appeler(M, None, False, False, max_tokens=500, plus={"temperature": t, "response_format": {"type": "json_schema", "json_schema": {"name": "probleme", "schema": schema}}}).get("content") or ""
        except Exception as e:                                       # ce modèle a lâché : les autres essais peuvent suffire
            if d.arret.is_set(): return ""
            print("problème :", e); return ""
        finally: d.prete = avant
    return resoudre(demander, texte, {"faible": 3, "moyen": 3}.get(d.niveau, 5), d.arret.is_set)
