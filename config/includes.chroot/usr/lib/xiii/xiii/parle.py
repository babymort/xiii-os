# OS XIII — GUSTAVE à l'oral : ce que le modèle a écrit devient ce que dirait quelqu'un qu'on connaît. Des règles, aucun modèle : le même soin pour un petit modèle, un grand ou une IA en ligne.
#   dire(texte, demande, fini)   sans liste ni parenthèse, sans formule de politesse, avec « ça » et « on », et coupé quand c'est long. Une phrase est rendue seulement quand elle est finie : elle est lue pendant que la suite s'écrit
#   EXEMPLES                     un petit échange parlé : un petit modèle imite mieux qu'il n'obéit
# Un texte à écrire pour quelqu'un d'autre, une histoire, une phrase entre guillemets ne sont pas touchés. Application développée par Matthieu Lamotte.
import re
from .francais import plat
from .methode import FERMETURE, OUVERTURE, PRODUIT

EXEMPLES = [
    ("Pff, j'ai monté jusqu'à deux heures du mat", "Aïe. T'as au moins fini, ou il en reste ?"),
    ("Il reste le générique, et j'ai zéro idée", "Fais simple : ton plus beau plan, le titre dessus, dix secondes et c'est réglé."),
    ("C'est quoi un bokeh déjà ?", "C'est le flou derrière ton sujet, surtout les petites lumières qui deviennent des ronds. Plus t'ouvres, plus y en a."),
    ("Ok, et la pellicule, t'en penses quoi ?", "C'est beau, mais je garderais ça pour un projet court. Avec trois caméras, tu pleures au moment de payer.")]

LONG = re.compile(r"\b(?:raconte|histoire|conte|developpe|explique|detaille|en detail|tout dire|liste|etapes?|recette|resume|lis|lire|continue|la suite|vas-y|vas y|quiz|poeme|scenario|scene)\b|^\W*(?:oui|ouais|ok|go)\b")          # la personne a demandé de la longueur, ou la suite
DEBUTS = [(re.compile(m, re.I), v) for m, v in (
    (r"^(?:il est (?:important|essentiel|utile|int[ée]ressant) de (?:noter|savoir|rappeler|pr[ée]ciser|souligner) (?:que |qu')|(?:notons|sachez|sache|notez) (?:que |qu')|en (?:r[ée]sum[ée]|conclusion),? |pour (?:r[ée]sumer|conclure),? |en effet,? |de mani[èe]re g[ée]n[ée]rale,? |en tant qu'(?:ia|assistant)[^,]{0,30}, )", ""),
    (r"^(?:cependant|toutefois|n[ée]anmoins),? ", "Mais "), (r"^(?:par ailleurs|de plus|en outre|[ée]galement),? ", "Et puis "), (r"^(?:ainsi|par cons[ée]quent|en cons[ée]quence),? ", "Du coup, "), (r"^(?:premi[èe]rement|tout d'abord),? ", "D'abord, "))]
MOTS = [(re.compile(m), v) for m, v in (
    (r"\bCela\b", "Ça"), (r"\bcela\b", "ça"), (r"\bCeci\b", "Ça"), (r"\bceci\b", "ça"), (r"\b([Cc])e n'est pas\b", r"\1'est pas"), (r"\b([Cc])e n'était pas\b", r"\1'était pas"), (r"\b([Jj])e ne (sais|peux|pense|crois|vois|connais) pas\b", r"\1e \2 pas"), (r"\bIl n'y a (pas|plus|rien)\b", r"Y a \1"), (r"\bil n'y a (pas|plus|rien)\b", r"y a \1"),
    (r"\b([Tt])u n'(as|es) pas\b", r"\1'\2 pas"), (r"\b([Nn])ous pouvons\b", lambda m: "On peut" if m[1] == "N" else "on peut"), (r"\b([Nn])ous allons\b", lambda m: "On va" if m[1] == "N" else "on va"), (r"\bil convient de\b", "il faut"), (r"\bIl convient de\b", "Il faut"), (r"\bafin de\b", "pour"), (r"\bAfin de\b", "Pour"), (r"\bégalement\b", "aussi"), (r"\bsouhaites\b", "veux"), (r"\bsouhaiterais\b", "voudrais"))]
VIDE = re.compile(r"^(?:voici|voil[àa])\b[^.!?]{0,90}:\s*$|^(?:bien s[ûu]r|absolument|certainement|tout [àa] fait|avec plaisir|excellente question|(?:tr[èe]s )?bonne question)\s*[!.]*$", re.I)
SUITE = "Je continue ?"; _SOURCES = re.compile(r"\n[ \t]*(?:#+[ \t]*|\*\*)?(?:sources?|références?)\b[^\n]{0,24}(?:\n|$|:)", re.I)
_PHRASE = re.compile(r"(?:[^\n]*?[.!?…]+(?:\s?»|[\")])*(?=\s|$)|[^\n]+)\s*")          # un point au milieu d'un mot (« sony.net », « 12.5 ») ne finit rien

def _a_plat(t):
    """Une liste devient des phrases ; titres, gras et parenthèses s'en vont."""
    t = re.sub(r"\*\*|__|`", "", t); L = []
    for l in t.split("\n"):
        m = re.match(r"\s*(?:[-*•]|\d+[.)])\s+(.*)", l); l = re.sub(r"^\s*#+\s*", "", m[1] if m else l).strip()
        if l and m and not re.search(r"[.!?…:;,]$", l): l += "."
        L.append(l)
    return re.sub(r"\s*\((?![^)]*\d{2}[:h]\d)[^()\n]{0,160}\)", "", "\n".join(L))
def _phrase(x):
    """Une phrase écrite, comme elle se dirait. Ce qui est cité reste tel quel."""
    for m, v in DEBUTS:
        y = m.sub(v, x, 1)
        if y != x and len(y) > 8: x = y[0].upper() + y[1:]; break
    P = re.split(r"(«[^»]*»)", x)
    for m, v in MOTS: P[::2] = [m.sub(v, y) for y in P[::2]]
    return "".join(P)
def dire(t, demande="", fini=True):
    """Toujours le même début pour la même réponse, qu'elle soit en cours ou finie : ce qui a déjà été lu ne change plus."""
    if not t or PRODUIT.search(plat(demande)) or "```" in t or re.search(r"^\s*\||\n\s*(?:[-*•]|\d+[.)])\s+\[[^\]]+\]\(", t, re.M): return t          # ni programme, ni tableau, ni liste de liens : ils restent à l'écran
    m = _SOURCES.search(t); fin = ""
    if m: t, fin = t[:m.start()], "\n\n" + t[m.start():].strip()
    if not fini and not m:
        i = max((m.end() for m in re.finditer(r"[.!?…][\"»)]*\s+(?=\S)|\n+(?=\S)", t)), default=0); t = t[:i]
        if not t.strip(): return ""
    libre = bool(m or LONG.search(plat(demande))); R = []; n = 0
    for x in _PHRASE.findall(_a_plat(OUVERTURE.sub("", t, 1))):
        x = x.strip()
        if not x or VIDE.match(x) or FERMETURE.fullmatch(x): continue
        if not libre and len(R) >= 2 and n + len(x) > 330: return " ".join(R) + ("" if not fini or R[-1].endswith("?") else " " + SUITE)
        x = _phrase(x); R.append(x); n += len(x)
    return (" ".join(R) or ("" if not fini else t)) + (fin if fini else "")
def coupee(x):
    """La phrase qu'on lui a coupée, telle que la page la donne : une ligne, sans guillemets."""
    return re.sub(r"[\s«»\"]+", " ", x)[:160].strip() if isinstance(x, str) else ""
def rendre(d, r):
    """La réponse finie de ce dialogue, dite à l'oral : seulement ce qu'un modèle a écrit (« dicte »). Une réponse toute faite (un fichier à choisir, un numéro d'urgence) ne se touche pas."""
    q = next((m.get("content") for m in reversed(d.messages) if m["role"] == "user"), "")
    return dire(r, q if isinstance(q, str) else "") if getattr(d.ecran, "oral", False) is True and getattr(d.ecran, "dicte", False) is True and not getattr(d, "danger", False) else r
