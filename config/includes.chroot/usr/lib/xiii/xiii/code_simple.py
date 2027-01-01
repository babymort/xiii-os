# OS XIII — changer du code avec le petit modèle (GU8, T420 compris) : le programme choisit le fichier et le passage, le modèle ne réécrit que ce passage,
# le programme le remet à sa place, contrôle que le fichier se lit, lance l'essai. Un fichier qui ne se lit plus revient comme avant.
#   repondre(d, ch, texte) → la réponse, ou None quand il ne sait pas quel passage changer (l'appelant dit alors quoi faire)
# Application développée par Matthieu Lamotte.
import ast, json, os, re, textwrap
from . import chantier as CH, codeur, francais as F
from .francais import plat

LONG = 150                                                            # lignes qu'un petit modèle relit et réécrit sans se perdre
ECRIRE = """Tu es programmeur. On te donne un passage de « %s » et une demande.
Réponds par ce passage réécrit en entier, dans un seul bloc ```, sans rien avant ni après. Garde tout ce qui marche déjà, change seulement ce qui est demandé."""
EXPLIQUER = "Tu expliques un programme à quelqu'un qui débute. Réponds en français, en tutoyant, en trois à six phrases simples. N'écris pas de nouveau programme."
ENLEVER = re.compile(r"\b(?:enlev|retir|supprim|efface|vire)\w*")
def _mots(t): return {m for m in re.findall(r"[a-z_][a-z0-9_]{2,}", plat(t))} - set("les des une dans pour avec sur que qui est pas fait fais fonction fichier code corrige ajoute change modifie explique bug erreur script programme".split())
def _morceaux(f, t):
    """[(nom, première ligne, dernière ligne)] : les fonctions et les classes d'un fichier Python, méthodes comprises."""
    if not f.endswith(".py"): return []
    try: A = ast.parse(t)
    except (SyntaxError, ValueError): return []
    return [(n.name, min([n.lineno] + [x.lineno for x in n.decorator_list]), n.end_lineno) for n in ast.walk(A) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
def _est_essai(f): return bool(re.search(r"(?:^|/)(?:tests?/|test_|.*_test\.|.*\.(?:test|spec)\.)", f))
def viser(ch, texte):
    """(fichier, première ligne, dernière ligne) du passage dont parle la demande, ou None."""
    p = plat(texte); M = _mots(texte); C = []
    for f in CH.git(ch.racine, "ls-files", "-c", "-o", "--exclude-standard")[1].split("\n"):
        if not CH.CODES.search(f) or len(C) > 400: continue
        try: q = ch.fichier(f); t = CH._texte(q) if os.path.getsize(q) < 300_000 else ""
        except (OSError, ValueError): continue
        if not t: continue
        nom = plat(os.path.basename(f)); D = _morceaux(f, t); cite = [x for x in D if re.search(r"\b%s\b" % re.escape(plat(x[0])), p)]
        C.append(((100 if re.search(r"(?<![\w.-])%s\b" % re.escape(nom), p) else 0) + 50 * bool(cite) + 3 * bool(re.search(r"\b%s\b" % re.escape(nom.rsplit(".", 1)[0]), p)) - 5 * _est_essai(f), f, t, D, cite))
    if not C: return None
    C.sort(key=lambda x: (-x[0], x[1])); utiles = [x for x in C if not _est_essai(x[1])]
    if C[0][0] <= 0 and len(utiles) != 1 or len(C) > 1 and C[0][0] > 0 and C[0][0] == C[1][0]: return None
    _s, f, t, D, cite = C[0] if C[0][0] > 0 else utiles[0]; n = len(t.split("\n"))
    if cite: x = min(cite, key=lambda x: x[2] - x[1]); return (f, x[1], x[2]) if x[2] - x[1] < LONG else None
    if n <= LONG: return f, 1, n
    if D:                                                             # un long fichier, sans nom cité : la fonction qui parle le plus de la demande
        L = t.split("\n"); N = sorted(((len(M & _mots("\n".join(L[a - 1:z]))), -(z - a), a, z) for _n, a, z in D if z - a < LONG), reverse=True)
        if N and N[0][0] >= 2 and (len(N) < 2 or N[0][0] > N[1][0] or N[0][2] >= N[1][2] and N[0][3] <= N[1][3]): return f, N[0][2], N[0][3]
    return None
def greffer(f, t, a, z, neuf, texte):
    """Le fichier avec ce passage remplacé. Lève ValueError si le modèle en a perdu une partie."""
    L = t.split("\n"); avant = "\n".join(L[a - 1:z]); marge = re.match(r"[ \t]*", L[a - 1]).group(0) if a > 1 or z < len(L) else ""; neuf = textwrap.dedent(neuf.replace("\r\n", "\n")).strip("\n")
    if a == 1 and z == len(L):
        vieux, rendu = {n: (x, y) for n, x, y in _morceaux(f, t)}, _morceaux(f, neuf); manque = [n for n in vieux if n not in {r[0] for r in rendu}]
        if manque and rendu and f.endswith(".py"):                    # il n'a rendu que la fonction changée : elle seule est remplacée
            R = neuf.split("\n"); haut = [r for r in rendu if not any(o != r and o[1] <= r[1] and r[2] <= o[2] for o in rendu)]
            for n, x, y in sorted((r for r in haut if r[0] in vieux), key=lambda r: -vieux[r[0]][0]): i, j = vieux[n]; m = re.match(r"[ \t]*", L[i - 1]).group(0); L[i - 1:j] = [m + l if l.strip() else l for l in R[x - 1:y]]
            plus = ["\n".join(R[x - 1:y]) for n, x, y in haut if n not in vieux]; tete = [l for l in R[:haut[0][1] - 1] if re.match(r"(?:import|from) ", l) and l not in L]
            if not plus and not any(r[0] in vieux for r in haut): raise ValueError("il manque une partie du fichier")
            return "\n".join(tete + L).rstrip("\n") + "\n" + "".join("\n" + x + "\n" for x in plus)
        if manque and not ENLEVER.search(plat(texte)) or len(neuf) < .6 * len(avant.strip()) and not ENLEVER.search(plat(texte)): raise ValueError("il manque une partie du fichier")
        return neuf + "\n"
    if f.endswith(".py"):
        R = _morceaux(f, neuf); nom = re.search(r"(?:def|class)\s+(\w+)", avant)
        if not R and nom:
            try: ast.parse(neuf)
            except SyntaxError: pass                                  # mal écrit : il sera posé, contrôlé, retiré, et l'erreur exacte lui revient
            else: raise ValueError("ce n'est pas la fonction demandée")
        r = next((r for r in R if nom and r[0] == nom.group(1)), None)
        if r:                                                         # il recopie parfois le haut du fichier ou la fonction voisine : seule la sienne compte
            N = neuf.split("\n"); plus = [l for l in N[:r[1] - 1] if re.match(r"(?:import|from) ", l) and l not in L]; neuf = textwrap.dedent("\n".join(N[r[1] - 1:r[2]])); L = L[:a - 1] + [marge + l if l.strip() else l for l in neuf.split("\n")] + L[z:]; return "\n".join(plus + L)
    return "\n".join(L[:a - 1] + [marge + l if l.strip() else l for l in neuf.split("\n")] + L[z:])
def _essai(ch, f):
    """L'essai qui parle de ce fichier, ou « »."""
    E = [k for k in CH.essais(ch) if not k.startswith(("lancer ", "npm build", "npm lint"))]; s = os.path.basename(f).rsplit(".", 1)[0].lower(); return next((k for k in E if s in k.lower()), E[0] if len(E) == 1 else "")
def echecs(r):
    """Les essais qui échouent, par leur nom ; « ? » quand le programme d'essai ne les nomme pas."""
    return list(dict.fromkeys(a or b for a, b in re.findall(r"(?m)^(?:FAIL|ERROR): (\w+)|^FAILED \S*?(\w+)(?= - |$)", r))) or ["?"] if r.startswith("ÉCHEC") else []
def _dire(r, N):
    """Le détail des seuls essais qui regardent ce changement."""
    if not N: return ""
    B = [x for x in re.split(r"={20,}", r.split("\n…\n")[-1]) if any(re.search(r"(?:FAIL|ERROR): %s\b" % n, x) for n in N)]; return "\n".join(B)[-900:] or r[-900:]
def _agir(d, nom, **a): return d.agir({"name": nom, "arguments": json.dumps(a, ensure_ascii=False)}, {})
def repondre(d, ch, texte):
    v = viser(ch, texte)
    if not v: return None
    f, a, z = v; p = ch.fichier(f); depart = CH._texte(p).replace("\r\n", "\n"); ou = f if (a, z) == (1, len(depart.split("\n"))) else "%s, lignes %d à %d" % (f, a, z); passage = lambda t: "\n".join(t.split("\n")[a - 1:z])
    d.ecran.outil("Lit %s" % ou)
    def modele(consigne, q, maxi, flux=False): return d.appeler([{"role": "system", "content": consigne}, {"role": "user", "content": q}], flux=flux, plus={"temperature": .2, "max_tokens": maxi}).get("content") or ""
    if codeur.QUESTION.match(plat(texte)): return modele(EXPLIQUER, "Passage de %s :\n```\n%s\n```\n\n%s" % (ou, passage(depart), texte), 400, True)
    essai = _essai(ch, f); faute = ""; bon = None; lance = None
    avant = _agir(d, "projet_essayer", essai=essai) if essai else ""          # ce qui échouait déjà ne doit pas pousser le modèle à tout changer
    essai_ok = avant.startswith(("RÉUSSI", "ÉCHEC"))
    nom = re.search(r"(?:def|class|function)\s+(\w+)", passage(depart)) if (a, z) != (1, len(depart.split("\n"))) else None; cible = plat(nom.group(1)) if nom else ""; deja = echecs(avant)
    repare = bool(codeur.VERIF.match(plat(texte)) or re.search(r"\b(?:repar|corrig|bug|bogue|faux|fausse|plante)", plat(texte)))
    def reste(r): return [n for n in echecs(r) if n not in deja or repare and (not cible or cible in plat(n) or n == "?")]          # les échecs qui regardent ce changement
    faute = _dire(avant, reste(avant)); sale = passage(depart); tete = "\n".join(l for l in depart.split("\n")[:a - 1] if re.match(r"(?:import|from) |[A-Za-z_]\w* *= *\S", l))[:900] if cible else ""
    for tour in range(3):
        d.ecran.etat("Corrige" if tour else "Écrit le changement")
        r = codeur.bloc(modele(ECRIRE % f, "%sPassage actuel :\n```\n%s\n```\n\n%sDemande : %s" % ("Plus haut dans le fichier, à ne pas recopier :\n%s\n\n" % tete if tete else "", sale, "L'essai du projet donne ceci :\n%s\n\n" % faute if faute else "", texte), 2600))
        if d.arret.is_set(): break
        if not r: faute = "Ta réponse ne contenait pas de bloc ```."; continue
        try: t = greffer(f, depart, a, z, r, texte)
        except ValueError as e: faute = "Refusé : %s. Rends le passage en entier." % e; continue
        if t.rstrip() == depart.rstrip(): faute = "Le passage est resté pareil. Fais le changement demandé."; continue
        e = CH._ecrire(ch, p, t)
        if e: CH._ecrire(ch, p, bon or depart); faute = e.strip()[:600]; continue
        bon = t; sale = r
        if not essai_ok: break
        lance = _agir(d, "projet_essayer", essai=essai)
        if not reste(lance): break
        faute = _dire(lance, reste(lance))
    if d.arret.is_set(): return ""
    if bon is None: return "Je n'ai pas réussi à changer %s sans l'abîmer, alors je n'y ai rien laissé. Dis-moi plus précisément quoi changer, ou choisis un modèle plus capable en bas du chat." % f
    if lance and reste(lance):
        CH._ecrire(ch, p, depart); return "Je n'y suis pas arrivé : l'essai « %s » échoue encore%s. J'ai remis %s comme avant. Décris-moi plus précisément le résultat attendu, ou choisis un modèle plus capable en bas du chat." % (essai, " (%s)" % F.liste(reste(lance)[:3]) if reste(lance) != ["?"] else "", f)
    fin = " L'essai « %s » passe." % essai if lance and lance.startswith("RÉUSSI") else " L'essai « %s » échoue encore, mais pour ce qui échouait déjà avant%s." % (essai, " : " + F.liste(echecs(lance)[:3]) if echecs(lance) != ["?"] else "") if lance and lance.startswith("ÉCHEC") and not reste(lance) else " Je n'ai pas d'essai pour le prouver : regarde le changement sous ma réponse." if not essai else " L'essai « %s » n'a pas été lancé." % essai
    d.chantier_fait = "Changement dans %s : %s" % (f, texte[:300]); return "C'est changé dans %s.%s" % (ou, fin)
