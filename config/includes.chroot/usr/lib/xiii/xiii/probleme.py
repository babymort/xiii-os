# OS XIII — les problèmes à énoncé : « une camionnette loue 45 € par jour plus 0,20 € par kilomètre, pour 3 jours et 260 km… ».
# Un modèle comprend l'énoncé mais compte mal, surtout un petit. Il écrit donc les calculs, et c'est le programme qui les fait.
# Plusieurs essais indépendants sont comparés : la réponse retenue est celle sur laquelle ils tombent d'accord. Sans accord, la main revient au modèle, qui réfléchit.
# Application développée par Matthieu Lamotte.
import ast, json, re
from .francais import plat

NOMBRE = re.compile(r"\d+(?:[.,]\d+)?|\b(?:deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|quinze|vingt|trente|cent|mille|moitie|double|triple|tiers|quart|demi\w*|chacune?|chaque)\b")
DEMANDE = re.compile(r"\bcombien\b|\bquel(?:le)?s? (?:est|sont|sera|serait|age|heure|total|prix|montant|duree|distance|vitesse|somme|nombre|longueur|reste)\b|\ba quelle heure\b|\bquelle heure\b")
AILLEURS = re.compile(r"\b(?:fichiers?|dossiers?|agenda|rendez|rdv|taches?|mails?|messages?|note|notes|internet|ecran|disque|batterie|budget\.\w+)\b|\.(?:csv|xlsx?|pdf|docx?|txt)\b|~|/\w")
ORDRE_ = re.compile(r"\W*(?:peux[- ]tu |tu peux )?(?:ajoute|cree|note|rappelle|programme|mets|range|supprime|envoie|ouvre|lance|ecri[st]|redige|prepare|fais[- ]moi (?:un|une)|dessine|traduis|cherche)\b")
DATES = re.compile(r"\b(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)s\b|\bcombien de (?:jours|semaines|mois|temps)\b.*\b(?:janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre|noel)\b")        # le calendrier a son propre calcul
def est(texte):
    """Un énoncé avec ses données et une question chiffrée. Ni un calcul tout écrit, ni une question sur les fichiers ou l'agenda de la personne."""
    p = plat(texte)
    n, k = len(re.findall(r"[a-z]{2,}|\d+", p)), len(NOMBRE.findall(p))
    return n >= 13 and k >= 2 and (bool(re.search(r"[.!?;]\s+\S", texte)) or k >= 3 or n >= 20) and bool(re.search(r"\d", p)) and bool(DEMANDE.search(p)) and not AILLEURS.search(p) and not ORDRE_.match(p) and not DATES.search(p)

_T = {"type": "string"}
SCHEMA = {"type": "object", "properties": {"etapes": {"type": "array", "minItems": 1, "maxItems": 7, "items": {"type": "object", "properties": {"quoi": _T, "calcul": _T}, "required": ["quoi", "calcul"]}}, "reponse": _T}, "required": ["etapes", "reponse"]}
CONSIGNE = """Tu résous un problème. Tu écris les calculs, un programme les fera à ta place. Réponds en JSON.
etapes : chaque calcul, dans l'ordre. « quoi » dit ce qu'on cherche, « calcul » contient seulement des nombres, + - * / et des parenthèses. R1, R2, R3 sont les résultats des étapes 1, 2, 3. Une heure ou une durée s'écrit 21h40 ou 4h35.
reponse : une phrase complète qui répond à la question, avec {R} à la place du dernier résultat et son unité.
Lis tout l'énoncé : chaque nombre a un sens, et certains ne servent à rien."""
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
def lire(t):
    """La réponse du modèle, calculée : (valeur, texte) ou None."""
    i = (t or "").find("{")
    if i < 0: return None
    try: x = json.JSONDecoder().raw_decode(t[i:])[0]; E = x["etapes"][:7]; phrase = str(x["reponse"]).strip()
    except (ValueError, KeyError, TypeError): return None
    R, L = [], []
    try:
        for e in E:
            v = _faire(e["calcul"], R); R.append(v); c = re.sub(r"\bR(\d)\b", lambda m: dire(*R[int(m.group(1)) - 1]), str(e["calcul"]).strip()).replace("*", " × ").replace("/", " ÷ "); c = re.sub(r"\s*([+×÷])\s*", r" \1 ", c)
            q = str(e["quoi"]).strip().rstrip(" :."); L.append("%s : %s = %s" % (q[:1].upper() + q[1:], c.replace(".", ","), dire(*v)))
    except (_Pas, KeyError, TypeError): return None
    if not R: return None
    v, s = R[-1]; horloge = s == "h" and bool(re.search(r"\b(?:a|vers) \{r\}|heure", plat(phrase))); r = dire(v, s, horloge)
    if not s and v != int(v) and v < 1000 and re.search(r"\{R\} ?h(?:eures?)?\b", phrase): r = dire(v * 60, "h"); phrase = re.sub(r"\{R\} ?h(?:eures?)?\b", "{R}", phrase)        # 5,33 heures : 5 h 20
    phrase = phrase.replace("{R}", r) if "{R}" in phrase else ""
    if s == "h": phrase = re.sub(r"(\d h \d\d) ?(?:h|heures?)\b", r"\1", phrase)
    lendemain = " (le lendemain)" if horloge and v >= 1440 and "lendemain" not in phrase else ""
    if lendemain: phrase = phrase.replace(r, r + lendemain, 1)
    return (round(v % 1440 if horloge else v, 2), s), "%s\n\n%s" % (phrase or "Le résultat est %s." % r, "\n".join("- " + l for l in L)) if len(L) > 1 else phrase or "%s." % L[0]

def resoudre(demander, texte, essais=3, stop=lambda: False):
    """demander(messages, température, schéma, numéro) → texte. Rend la réponse quand deux essais tombent d'accord, sinon None."""
    M = [{"role": "system", "content": CONSIGNE}] + [m for q, r in EXEMPLES for m in ({"role": "user", "content": q}, {"role": "assistant", "content": json.dumps(r, ensure_ascii=False)})] + [{"role": "user", "content": texte}]; vus = {}
    for i in range(max(2, essais)):
        if stop(): return None
        x = lire(demander(M, (0, .5, .8, .6, .9)[i % 5], SCHEMA, i))
        if not x: continue
        if x[0] in vus: return vus[x[0]]
        vus[x[0]] = x[1]
    return None

def repondre(d, texte):
    """La même chose pour une conversation. Avec ALPHA, chaque essai est fait par un modèle différent s'il y en a plusieurs."""
    from . import alpha, fiches_tournage as T, gustave as G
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
    return resoudre(demander, texte, {"faible": 2, "moyen": 3}.get(d.niveau, 5), d.arret.is_set)
