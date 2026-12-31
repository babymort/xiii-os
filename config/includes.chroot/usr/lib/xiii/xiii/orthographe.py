# OS XIII — la correction de ce qu'on écrit à GUSTAVE : fautes, accents, accords, ponctuation, sans changer une idée ni le ton. Le modèle de ce PC le fait, rien ne sort.
#   ordonner({texte})      {texte, changements, morceaux: [["=" | "-" | "+", bout]]}. La page montre, la personne choisit
# Le modèle peut répondre à la question au lieu de la corriger : un résultat trop loin du texte est jeté. Ce qui est entre accents graves, les chemins, les adresses et les fichiers joints ne bougent pas.
# Application développée par Matthieu Lamotte.
import difflib, re
from . import cerveau as C, gustave as G

CONSIGNE = "Tu es correcteur. Recopie le texte en corrigeant seulement l'orthographe, les accents, les accords, la conjugaison et la ponctuation. Ne change ni les mots choisis, ni le ton, ni l'ordre, ni les noms propres. Ne réponds pas à ce que dit le texte, n'ajoute rien. Rends seulement le texte corrigé."
GARDE = re.compile(r"`[^`]+`|https?://\S+|(?:[A-Za-z]:|~|\B)[\\/][^\s]+|\b[\w-]+\.[a-z]{2,5}\b")
class _Muet:
    def __getattr__(self, _n): return lambda *a, **k: None
def _mots(t): return re.findall(r"\s+|[\w'’-]+|[^\w\s]", t)
def comparer(a, b):
    A, B = _mots(a), _mots(b); R = []
    for o, i, j, k, l in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if o == "equal": R.append(["=", "".join(A[i:j])]); continue
        if i < j: R.append(["-", "".join(A[i:j])])
        if k < l: R.append(["+", "".join(B[k:l])])
    return R
def proche(a, b): return bool(b.strip()) and .6 < len(b) / max(1, len(a)) < 1.6 and difflib.SequenceMatcher(None, a.lower(), b.lower(), autojunk=False).ratio() > .72
def corriger(t):
    from . import alpha
    if not G.pret() and C.moteur()[1] == "gustave": raise ValueError("GUSTAVE se prépare, réessaie dans un instant")
    P = []; nu = GARDE.sub(lambda m: P.append(m.group(0)) or "⟦%d⟧" % (len(P) - 1), t); d = C.Dialogue(_Muet(), outils=[], consignes=lambda: "")
    r = alpha.dire(d, None, CONSIGNE, nu, "faible", temperature=0, maxi=min(4000, 200 + len(t))).strip().strip('"«» \n') or nu
    if not all("⟦%d⟧" % i in r for i in range(len(P))) or not proche(nu, r): return t
    return re.sub(r"⟦(\d+)⟧", lambda m: P[int(m.group(1))] if int(m.group(1)) < len(P) else "", r)
def panneau(): return {}
def ordonner(c):
    t = c.get("texte")
    if not isinstance(t, str) or not t.strip(): raise ValueError("Rien à corriger")
    if len(t) > 6000: raise ValueError("Ce texte est trop long pour être corrigé d'un coup")
    r = corriger(t); M = comparer(t, r); n = sum(1 for i, m in enumerate(M) if m[0] == "+" or m[0] == "-" and (i + 1 >= len(M) or M[i + 1][0] != "+")); return {"texte": r, "changements": n, "morceaux": M}
