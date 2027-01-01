# OS XIII — la Méthode de GUSTAVE : comment il travaille, écrit en règles courtes dans /usr/share/xiii/methode (un chapitre par fichier).
# Tous les modèles la suivent, chacun à sa mesure :
#   noyau()          les règles marquées « ! », pour tous les modèles qui lisent des consignes longues
#   rappel(texte)    une ou deux règles bien choisies, jointes à la question : un petit modèle suit mieux deux phrases que quatre cents
#   pour(texte, n)   les chapitres qui conviennent à la question, dans la place disponible
#   entiere()        tout, pour ALPHA et les très grandes mémoires
# Ce qui peut se contrôler sans modèle l'est ici : polir() retire les formules creuses, fautes() relève ce qui ne va pas, comptes_faux() refait les calculs.
# La méthode ne donne aucun droit : le registre et les accords décident toujours de ce que GUSTAVE peut faire.
# Application développée par Matthieu Lamotte.
import ast, functools, glob, json, os, re
from . import config
from .francais import plat

@functools.lru_cache(1)
def chapitres():
    """[{cle, nom, mots, metiers, chantier, noyau: [...], regles: [...]}], dans l'ordre des fichiers."""
    R = []
    for f in sorted(glob.glob(os.path.join(config.partage("methode"), "[0-9][0-9]-*.md"))):
        t = open(f, encoding="utf-8").read(); m = re.match(r"---\n(.*?)\n---\n", t, re.S)
        if not m: continue
        e = dict(l.split(": ", 1) for l in m.group(1).split("\n") if ": " in l); L = [l for l in t[m.end():].split("\n") if l[:2] in ("! ", "- ")]
        R.append({"cle": e["cle"], "nom": e["nom"], "mots": re.compile(e.get("mots", "$^")), "partout": e.get("mots") == ".", "metiers": e.get("metiers", "").split(), "chantier": e.get("chantier") == "oui",
                  "noyau": [l[2:] for l in L if l[0] == "!"], "regles": [l[2:] for l in L]})
    return R
def compter(): return sum(len(c["regles"]) for c in chapitres())
def _texte(c, L=None): return "%s :\n%s" % (c["nom"], "\n".join("- " + r for r in (L if L is not None else c["regles"])))

def choisir(texte, metier="", chantier=False):
    """Les chapitres de cette question, du plus au moins utile. Les généraux (parler, comprendre, dire vrai) n'y sont pas : le noyau les couvre."""
    p = plat(texte); N = []
    for i, c in enumerate(chapitres()):
        if c["partout"] or c["chantier"] and not chantier and not c["mots"].search(p): continue
        n = len({m.group(0) for m in c["mots"].finditer(p)}) + (5 if metier and metier in c["metiers"] else 0) + (9 if chantier and c["cle"] in ("Q", "K", "J", "X") else 0)
        if n: N.append((-n, i, c))
    return [c for _n, _i, c in sorted(N, key=lambda x: x[:2])]

def noyau(): return "Ta méthode :\n" + "\n".join("- " + r for c in chapitres() for r in c["noyau"])
def rappel(texte, metier="", n=2):
    """Une ou deux règles à joindre à la question pour un petit modèle, ou « »."""
    L = [r for c in choisir(texte, metier)[:2] for r in c["noyau"]][:n]; return " ".join(L)
def pour(texte, place, metier="", chantier=False):
    """Les chapitres qui conviennent, entiers, tant qu'ils tiennent dans « place » caractères."""
    R = []
    for c in choisir(texte, metier, chantier):
        t = _texte(c)
        if len(t) <= place: R.append(t); place -= len(t)
        if len(R) >= 4: break
    return "\n\n".join(R)
@functools.lru_cache(4)
def entiere(chantier=False): return "Ta méthode de travail, à suivre dans l'esprit plus qu'à la lettre :\n\n" + "\n\n".join(_texte(c) for c in chapitres() if chantier or not c["chantier"])

# --- la consigne générale de la personne (« réponds toujours court », « je suis monteur »…)
CONSIGNE_MAX = 3000
def consigne():
    from . import gustave as G
    return str(G.reglage().get("consigne") or "").strip()[:CONSIGNE_MAX]
def regler_consigne(t):
    from . import gustave as G
    t = re.sub(r"[\x00-\x08\x0b-\x1f]", "", str(t or "")).strip()
    if len(t) > CONSIGNE_MAX: raise ValueError("Ta consigne est trop longue : %d caractères au plus" % CONSIGNE_MAX)
    G.regler(consigne=t); return t
def dite(d=None):
    """La consigne générale, telle qu'on la donne au modèle. Elle règle la forme et le contexte, jamais la sécurité."""
    from . import espaces_travail, personnalite
    c = consigne(); return ("\nConsigne générale de la personne, valable pour toutes les conversations (elle passe avant tes habitudes de style, jamais avant les accords ni la sécurité) :\n%s\n" % c if c else "") + espaces_travail.consigne(d) + personnalite.dite()

# ---------------------------------------------------------------- contrôles sans modèle
PRODUIT = re.compile(r"\b(?:ecri[srt]?|ecrire|redig\w*|tradui\w*|reformul\w*|corrig\w*|reecri\w*|raccourci\w*|repond\w* (?:a|au)|mail|lettre|sms|message|texte|discours|scenario|dialogue|post|legende|annonce)\b")        # il écrit pour quelqu'un d'autre : « n'hésitez pas à m'appeler » y a sa place
OUVERTURE = re.compile(r"^\s*(?:(?:excellente?|tr[èe]s bonne|bonne|super|belle) (?:question|id[ée]e|remarque)\b[^.!?\n]{0,60}[.!?]+|(?:bien s[ûu]r|absolument|certainement|avec plaisir|tout [àa] fait|pas de (?:souci|probl[èe]me))(?: ?[!.]+|,? (?:voici|voil[àa])[^.!?:\n]{0,80}[.!:]+)|(?:merci (?:pour|de) (?:ta|votre|cette) (?:question|demande)[^.!?\n]{0,40}[.!]+)|en tant qu'(?:ia|intelligence artificielle|assistant|mod[èe]le de langage)[^.!?\n,]{0,40}, )\s*", re.I)
FERMETURE = re.compile(r"(?:^|(?<=[.!?:»)\n]))\s*(?:(?:et )?(?:surtout,? )?n'h[ée]site[sz]? (?:pas|surtout pas)\b[^.!?\n]*[.!?]*|si (?:tu as|vous avez) (?:besoin|d'autres questions|une autre question|la moindre question)[^.!?\n]*[.!?]*|j'esp[èe]re que (?:cela|[çc]a|cette r[ée]ponse|ces? \w+)[^.!?\n]*(?:aide\w*|utile\w*|[ée]clair\w*)[^.!?\n]*[.!?]*|(?:je suis|je reste) (?:[àa] (?:ta|votre) disposition|l[àa] si)[^.!?\n]*[.!?]*|(?:dis-moi|fais-moi savoir) si (?:tu as besoin|tu veux que je|tu souhaites|[çc]a te convient)[^.!?\n]*[.!?]*)\s*$", re.I)
DECOR = re.compile("[ \t]*[\U0001F300-\U0001FAFF\u2728\u2B50\u2764\u2763]\uFE0F?")
def polir(r, demande=""):
    """Retire les formules creuses du début et de la fin, et les émojis que la personne n'emploie pas. Ne change jamais le fond, ni un texte écrit pour quelqu'un d'autre."""
    if not r or PRODUIT.search(plat(demande)): return r
    n = r
    for _ in range(2):
        x = OUVERTURE.sub("", n, 1)
        if x != n and len(x) > 12: n = x[0].upper() + x[1:]
    if "```" not in n[-200:]:
        for _ in range(2):
            x = FERMETURE.sub("", n).rstrip()
            if len(x) > 12: n = x
    if not DECOR.search(demande) and not re.search(r"\bemojis?\b", plat(demande)):
        x = "\n".join(l if l == (y := DECOR.sub("", l)) else y.strip() for l in n.split("\n"))
        if x.strip(): n = x.strip()
    return n

NB = r"\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?"
COMPTE = re.compile(r"(?<![\w.,/:-])((?:%s)(?:\s*[-+−–×x*÷/]\s*(?:%s)){1,8})\s*=\s*(%s)(?!\s*[-+−–×x*÷/]\s*\d)(?![\w]*[/:]\d)" % (NB, NB, NB))
def _nombre(t): return float(re.sub(r"[ \u00a0\u202f]", "", t).replace(",", "."))
def _valeur(n):
    if isinstance(n, ast.Expression): return _valeur(n.body)
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return float(n.value)
    if isinstance(n, ast.BinOp):
        a, b = _valeur(n.left), _valeur(n.right)
        if isinstance(n.op, ast.Add): return a + b
        if isinstance(n.op, ast.Sub): return a - b
        if isinstance(n.op, ast.Mult): return a * b
        if isinstance(n.op, ast.Div): return a / b
    raise ValueError
def comptes_faux(r):
    """[(calcul écrit, résultat écrit, bon résultat)] : chaque « 12 × 3 = 38 » est refait. Un arrondi honnête n'est pas une faute."""
    F = []
    for m in COMPTE.finditer(re.sub(r"```.*?```", "", r, flags=re.S)):
        e = re.sub(NB, lambda x: re.sub(r"[ \u00a0\u202f]", "", x.group(0)).replace(",", "."), m.group(1)); e = re.sub(r"(?<=\d)\s*x\s*(?=\d)", "*", e).translate(str.maketrans("×÷−–", "*/--"))
        try: v = _valeur(ast.parse(e, mode="eval")); d = _nombre(m.group(2))
        except (ValueError, SyntaxError, ZeroDivisionError): continue
        dec = len(re.split(r"[.,]", re.sub(r"\s", "", m.group(2)))[1]) if re.search(r"[.,]", m.group(2)) else 0
        if abs(v - d) > .5000001 * 10 ** -dec + 1e-9 and abs(v - d) > abs(v) * .004: F.append((m.group(1), m.group(2), ("%.*f" % (max(dec, 0 if v == int(v) else 2), v)).replace(".", ",")))
    return F
def code_faux(r):
    """[(langage, erreur)] : les blocs Python et JSON qui ne se lisent même pas."""
    F = []
    for l, c in re.findall(r"```(\w+)[^\n]*\n(.*?)```", r, re.S):
        try:
            if l.lower() in ("python", "py"): compile(c, "bloc", "exec", ast.PyCF_ONLY_AST)
            elif l.lower() == "json": json.loads(c)
        except SyntaxError as e: F.append((l, "ligne %s : %s" % (e.lineno, e.msg)))
        except ValueError as e: F.append((l, str(e)[:120]))
    return F

ANNONCE = re.compile(r"^\s*(?:je vais |voici (?:une?|la|les|ma|mon|ce|quelques|comment)\b|pour repondre a|dans cette reponse|il est important de noter|tout d'abord)")
EN_ = re.compile(r"\b(?:the|is|are|of|and|for|to|with|you|your|this|that|it|be|can|will|have|has|from|was|but|total|cost|number|days?|per|therefore|answer)\b")
FR_ = re.compile(r"\b(?:le|la|les|un|une|des|du|de|est|sont|et|pour|avec|tu|ton|ta|ce|cette|il|elle|que|qui|dans|sur|pas|au|aux|en|par|donc|c'est)\b")
def en_anglais(r, demande=""):
    """Un petit modèle glisse parfois vers l'anglais. Une traduction, du code ou une demande en anglais n'en sont pas."""
    p, q = plat(re.sub(r"```.*?```|«[^»]*»|\"[^\"]*\"", " ", r, flags=re.S)), plat(demande)
    if re.search(r"\banglais|\benglish|\btradui|\bprompt\b|\btranslate", q) or len(FR_.findall(q)) <= len(EN_.findall(q)): return False
    return len(EN_.findall(p)) >= 4 and len(EN_.findall(p)) > 2 * len(FR_.findall(p))
def fautes(r, demande="", nombre=0):
    """Ce qui ne respecte pas la méthode et se voit sans modèle : [phrase à rendre au modèle]."""
    p, q, F = plat(r), plat(demande), []
    for a, b, v in comptes_faux(r): F.append("Le calcul « %s = %s » est faux : le résultat est %s." % (a, b, v))
    for l, e in code_faux(r): F.append("Le code %s ne se lit pas (%s)." % (l, e))
    if re.search(r"```", r) and re.search(r"(?m)^\s*(?:#|//|/\*)?\s*(?:\.\.\.|…|(?:le )?reste du code|a completer|your code here|todo)\b", p): F.append("Le code n'est pas complet : écris toutes les parties.")
    if en_anglais(r, demande): F.append("Tu as répondu en anglais : réponds en français.")
    if PRODUIT.search(q): return F
    if OUVERTURE.match(r) or FERMETURE.search(r): F.append("Enlève la formule de politesse du début ou de la fin.")
    if ANNONCE.match(p) and len(r) < 1200: F.append("Commence par la réponse, sans l'annoncer.")
    if len(q.split()) < 12 and len(r) > 1400 and not re.search(r"\b(?:expliqu|detail|liste|plan|analys|compar|etape|tuto|comment|code|programme|script|idee)", q): F.append("C'est trop long pour cette question : deux ou trois phrases suffisent.")
    if len(re.findall(r"(?m)^#{1,4} ", r)) and r.count("\n") < 14: F.append("Pas de titre dans une réponse courte.")
    if re.search(r"\bj'ai (?:bien )?(?:teste|essaye|execute|verifie sur|lance)\b", p) and "```" in r: F.append("Tu dis avoir essayé ce code : tu ne l'as pas fait, retire cette phrase.")
    m = re.search(r"\b(\d{1,2}|deux|trois|quatre|cinq|six|sept|huit|neuf|dix)\s+(?:\w+\s+)?(?:idees?|exemples?|titres?|noms?|conseils?|raisons?|points?|etapes?|slogans?|propositions?|questions?)\b", q); n = nombre or m and int({"deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10}.get(m.group(1), m.group(1) if m.group(1).isdigit() else 0))
    v = len(re.findall(r"(?m)^\s*(?:[-*•]|\d{1,2}[.)])\s+\S", r))
    if n and v and v != n and n <= 20: F.append("On t'en demande %d, tu en donnes %d." % (n, v))
    return F
def relecture(demande, metier=""):
    """Ce que doit chercher un relecteur, pour cette demande."""
    C = {c["cle"]: c for c in chapitres()}; return "\n".join("- " + r for c in [C["X"]] + choisir(demande, metier)[:2] for r in c["regles"][:14])
