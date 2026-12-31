# OS XIII — le nom d'une conversation, trouvé tout seul. Des règles donnent tout de suite un nom lisible ; le modèle de ce PC le résume ensuite, quand il a fini de répondre.
# Rien ne part ailleurs : une conversation menée avec Claude ou ChatGPT est nommée ici aussi. Un nom choisi par la personne n'est jamais remplacé.
# Application développée par Matthieu Lamotte.
import re, sys, threading, time
from . import cerveau as C, gustave as G
from .francais import plat

DEBUT = re.compile(r"^(?:(?:bonjour|bonsoir|salut|coucou|hello|hey|ok|bon|alors|dis(?:[- ]moi)?|gustave|stp|svp|s'il te plait|merci de|j'aimerais(?: bien)?(?: que tu)?|je voudrais(?: que tu)?|je veux(?: que tu)?|il faudrait(?: que tu)?|(?:est-ce que )?tu (?:peux|pourrais|saurais)(?: me| m')?|(?:peux|pourrais|saurais)[- ]tu(?: me| m')?|est-ce que|aide[- ]moi a|fais[- ]moi|donne[- ]moi|explique[- ]moi|montre[- ]moi|trouve[- ]moi|cree[- ]moi|me faire|faire)\b[\s,:!.]*)+", re.I)
CONSIGNE = "Tu donnes un titre à une conversation. Réponds seulement par le titre : deux à six mots, en français, qui disent le sujet. Pas de guillemets, pas de point final, pas de « Conversation sur »."
ATTENTE = 6                                                          # secondes de calme avant de prendre le modèle : la question suivante passe toujours avant
class _Muet:
    def __getattr__(self, _n): return lambda *a, **k: None

def regle(texte):
    """Un nom lisible sans modèle : la première phrase, sans les politesses."""
    t = re.sub(r"^\[.*?\]\s*|https?://\S+|```.*?(?:```|$)", " ", str(texte), flags=re.S); t = re.sub(r"\s+", " ", t).strip(); p = plat(t)
    if len(p) == len(t):                                             # plat() garde les longueurs, sauf pour quelques signes : dans ce cas on ne coupe rien
        m = DEBUT.match(p); t = t[m.end():].strip() if m and len(t) - m.end() > 3 else t
    t = re.split(r"(?<=[.!?])\s|\n", t)[0].strip(" .,:;!") or str(texte).strip()[:48]
    if len(t) > 48: t = t[:48].rsplit(" ", 1)[0].rstrip(" ,;:'’-") + "…"
    return t[:1].upper() + t[1:]
def propre(r):
    t = re.sub(r"^(?:titre|title)\s*:\s*|[*#`\"«»“”]", "", (r or "").strip().split("\n")[0], flags=re.I).strip(" .:;,-"); n = len(t.split()); return t[:1].upper() + t[1:] if 1 <= n <= 9 and 3 <= len(t) <= 64 and "<" not in t else ""
def resumer(question, reponse):
    from . import alpha
    if not G.pret() or C.moteur()[1] != "gustave": return ""
    d = C.Dialogue(_Muet(), outils=[], consignes=lambda: ""); return propre(alpha.dire(d, None, CONSIGNE, "La personne : %s\n\nGUSTAVE : %s" % (question[:900], reponse[:700]), "faible", temperature=.2, maxi=40))
def apres(f):
    """Après le premier échange : la règle tout de suite, le résumé ensuite, sans retenir la personne."""
    if f.titre or f.d.prive or getattr(f, "nomme", False): return
    U = [m["content"] for m in f.d.messages if m["role"] == "user" and isinstance(m.get("content"), str)]; R = [m["content"] for m in f.d.messages if m["role"] == "assistant" and isinstance(m.get("content"), str) and m["content"]]
    if not U or len(U) > 4 or not R: return                          # il a pu être trop occupé après le premier échange : il réessaie après les suivants
    if len(U) == 1: f.nom_auto = regle(U[0]); f.garder()
    if max(len(u.split()) for u in U) < 5: return                    # « bonjour » n'a pas de sujet
    def faire():
        from . import distance as D
        time.sleep(ATTENTE)
        if f.occupe or f.titre or any(x.occupe for x in list(D._fils.values())): return
        try: t = resumer("\n".join(u[:300] for u in U), R[-1])
        except Exception as e: return print("nommer :", e, file=sys.stderr)
        if t and not f.titre and not f.d.prive:                      # la personne a pu la nommer entre-temps
            f.nom_auto = t; f.nomme = True
            if not f.occupe:
                try: f.garder()
                except OSError: pass
            f.dire("nom", nom=t)
    threading.Thread(target=faire, daemon=True).start()
