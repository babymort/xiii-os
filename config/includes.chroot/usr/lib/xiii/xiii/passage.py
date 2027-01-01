# OS XIII — commenter un passage (GL15) : on le surligne dans une réponse ou dans une page créée, on écrit une remarque, et lui seul est réécrit.
#   situer(source, choisi, page)     où se trouve, dans le texte d'origine, ce qui a été surligné à l'écran (sans ses étoiles, ses tirets ni ses balises)
#   changer(f, n, choisi, remarque)  la réponse n de cette conversation          annuler(f, n)   la remet comme avant
#   page(i, choisi, remarque)        une page de GUSTAVE : une version de plus, l'ancienne reste
# Le modèle ne rend que le passage ; c'est le programme qui le remet à sa place. Rien d'autre ne peut changer. Application développée par Matthieu Lamotte.
import html as H, re
LONG = 6000; AVANT = 8; _BALISE = re.compile(r"<[^>]+>")
SYSTEME = """Tu réécris un passage selon la remarque de la personne. Réponds par le passage réécrit, et rien d'autre : ni guillemets, ni explication, ni titre ajouté.
Garde la langue, le ton et les informations du passage, sauf si la remarque demande autre chose. N'invente aucun fait."""
def situer(s, choisi, page=False):
    """(début, fin), ou None. Un passage présent plusieurs fois demande d'en surligner davantage : ValueError."""
    M = re.findall(r"\w+|[^\w\s]", choisi); M = [m for m in M if m[0].isalnum()] or M
    if not M: return None
    if page: entre = r"(?:\s|<[^>]{0,400}>|&\w{2,8};|&#\d+;|[^\w<&])*?"; mot = lambda m: "".join("(?:%s|%s)" % (re.escape(c), re.escape(H.escape(c))) if c in "<>&\"'" else re.escape(c) for c in m)
    else: entre = r"(?:[^\w]|_)*?(?:\]\([^)\s]{0,500}\)(?:[^\w]|_)*?)?"; mot = re.escape
    zones = s
    if page: zones = re.sub(r"(?is)<(script|style|head|title)\b.*?</\1>|<!--.*?-->", lambda m: "\0" * len(m.group(0)), s)
    L = list(re.finditer(r"(?<!\w)" + entre.join(map(mot, M)) + r"(?!\w)", zones))
    if not L: return None
    if len(L) > 1: raise ValueError("Ce passage est écrit plusieurs fois. Surligne un peu plus de texte autour.")
    a, z = L[0].span(); fin = re.search(r"[.!?…»)]+$", choisi.strip())          # la ponctuation de fin fait partie de ce qui est surligné
    if fin and s[z:z + len(fin.group(0))] == fin.group(0): z += len(fin.group(0))
    tete = re.match(r"[^\w\s*_`#>|-]+\s*", choisi.strip())
    if tete and s[:a].endswith(tete.group(0)): a -= len(tete.group(0))
    if not page:
        while a and z < len(s) and s[a - 1] == s[z] and s[z] in "*_`" and s[a:z].count(s[z]) % 2 == 0: a, z = a - 1, z + 1          # « **mot** » surligné en entier : ses étoiles avec lui
    return a, z
def _modele(d):
    from . import alpha
    o = alpha.chef(d); return None if o and o["par"] == "compte" else o
def reecrire(d, passage, remarque, avant="", apres="", page=False):
    from . import alpha
    remarque = re.sub(r"(?i)^\W*(?:mets[- ](?:le|la|les) )?en (anglais|fran[cç]ais|espagnol|italien|allemand|portugais|n[ée]erlandais|arabe)\W*$", r"Traduis ce passage en \1.", remarque)          # « en anglais » seul : un petit modèle l'ajoutait à la phrase
    r = alpha.dire(d, _modele(d), SYSTEME + ("\nLe passage vient d'une page web : garde exactement les mêmes balises, dans le même ordre." if page and _BALISE.search(passage) else ""),
                   "Ce qui précède, pour comprendre seulement :\n<<<\n%s\n>>>\n\nCe qui suit, pour comprendre seulement :\n<<<\n%s\n>>>\n\nLe passage à réécrire :\n<<<\n%s\n>>>\n\nLa remarque : %s" % (avant[-500:], apres[:300], passage, remarque), maxi=min(3000, 400 + len(passage)), temperature=.3)
    r = re.sub(r"^```\w*\n|\n```$", "", (r or "").strip()).strip(); r = re.sub(r"^<<<\s*|\s*>>>$", "", r).strip()
    if len(r) > 1 and r[0] in "«\"“" and r[-1] in "»\"”" and passage.strip()[:1] not in "«\"“": r = r[1:-1].strip()
    if not r: raise ValueError("Je n'ai pas réussi à réécrire ce passage. Dis-le autrement.")
    if len(r) > 6 * len(passage) + 600: raise ValueError("J'allais réécrire bien plus que ce passage, alors je n'ai rien changé. Dis-le autrement.")
    if page:
        B, N = _BALISE.findall(passage), _BALISE.findall(r)
        if not B: r = H.escape(H.unescape(r), quote=False)
        elif B != N: raise ValueError("Ce passage est à cheval sur plusieurs parties de la page. Surligne-les une par une.")
    return r
def _verifier(choisi, remarque):
    choisi, remarque = str(choisi or "").strip(), re.sub(r"\s+", " ", str(remarque or "")).strip()[:600]
    if not choisi or not remarque: raise ValueError("Surligne un passage et écris ta remarque")
    if len(choisi) > LONG: raise ValueError("Ce passage est trop long : une page au plus")
    return choisi, remarque
ENLEVER = re.compile(r"\W*(?:enl[eè]ve|retire|supprime|efface|vire)(?:[- ](?:le|la|les|[cç]a|ce passage|cette phrase|ces phrases))?\W*", re.I)
def _message(f, n):
    M = f.d.messages
    if not isinstance(n, int) or not 0 <= n < len(M) - 1 or M[n + 1]["role"] != "assistant" or not M[n + 1].get("content"): raise ValueError("Cette réponse n'est plus là")
    return M[n + 1]
def _dialogue(f):
    from . import cerveau as C
    class E:
        def __getattr__(self, _n): return lambda *a, **k: None
    d = C.Dialogue(E(), outils=[]); d.prive = f.d.prive if f else False; return d
def changer(f, n, choisi, remarque, d=None):
    choisi, remarque = _verifier(choisi, remarque); m = _message(f, n); s = m["content"]; o = situer(s, choisi)
    if not o: raise ValueError("Je ne retrouve pas ce passage dans ma réponse. Surligne du texte seulement, sans bouton ni image.")
    a, z = o; r = "" if ENLEVER.fullmatch(remarque) else reecrire(d or _dialogue(f), s[a:z], remarque, s[:a], s[z:])
    if m["content"] != s: raise ValueError("Cette réponse vient de changer. Recommence.")
    m["retouches"] = (m.get("retouches") or [])[-AVANT + 1:] + [s]; m["content"] = re.sub(r"[ \t]{2,}", " ", s[:a].rstrip(" ") + s[z:]) if not r else s[:a] + r + s[z:]; f.garder(); return {"texte": m["content"], "neuf": r, "retouches": len(m["retouches"])}
def annuler(f, n):
    m = _message(f, n); R = m.get("retouches") or []
    if not R: raise ValueError("Il n'y a rien à annuler")
    m["content"] = R.pop(); m["retouches"] = R
    if not R: del m["retouches"]
    f.garder(); return {"texte": m["content"], "retouches": len(R)}
def page(i, choisi, remarque, d=None):
    from . import visuels as VI
    choisi, remarque = _verifier(choisi, remarque); x = VI.trouver(i)
    if not x: raise ValueError("Cette page n'est plus là")
    s = open(x["f"][-1], encoding="utf-8").read(); o = situer(s, choisi, True)
    if not o: raise ValueError("Ce texte est écrit par le programme de la page. Demande-moi plutôt de changer la page.")
    a, z = o; r = "" if ENLEVER.fullmatch(remarque) else reecrire(d or _dialogue(None), s[a:z], remarque, H.unescape(_BALISE.sub(" ", s[max(0, a - 1500):a])), H.unescape(_BALISE.sub(" ", s[z:z + 900])), True)
    return {"id": VI.creer(x["titre"], s[:a] + r + s[z:], i), "neuf": r}
# glissé à la fin d'une page montrée par GUSTAVE : il dit à la fenêtre ce qui est surligné, rien d'autre
SURLIGNE = b"<script>(()=>{let t='';const d=()=>{const s=String(getSelection()).trim().slice(0,6000);if(s!==t){t=s;const r=s&&getSelection().rangeCount?getSelection().getRangeAt(0).getBoundingClientRect():{left:0,bottom:0};parent.postMessage({surligne:s,x:r.left,y:r.bottom},'*')}};addEventListener('mouseup',()=>setTimeout(d,10));addEventListener('keyup',d);addEventListener('touchend',()=>setTimeout(d,300))})()</script>"
