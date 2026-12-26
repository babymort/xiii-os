# OS XIII — GUSTAVE apprend de Claude (ID2). Quand Claude (ou une autre grande IA reliée) réussit quelque chose, sa façon de faire peut rester : écrite en étapes, relue par la personne,
# puis rangée avec ses compétences. La fois suivante, le modèle de ce PC s'en sert seul, sans Internet et sans entamer l'abonnement.
#   merite(M, i)          cette réponse contient-elle une méthode qui servira encore ? Rend une raison, ou « »
#   preparer(f, n)        demande la méthode à l'IA qui a répondu ; etat(f.id) dit où elle en est, et la montre
#   garder(cid, c)        la range comme compétence, avec ce que la personne a corrigé
# Rien n'est gardé sans que la personne l'ait lu et accepté. Une méthode ne contient ni nom, ni adresse, ni chemin, ni fichier : ils sont remplacés, et le remplacement est dit.
# Ce n'est pas l'entraînement d'un modèle : ses « neurones » ne changent pas. C'est une fiche, qu'on peut relire, corriger ou jeter. Application développée par Matthieu Lamotte.
import os, re, threading, time
from . import competences as K, gustave as G, renfort as RF
from .francais import plat

MAXI = 1800                                                            # un petit modèle n'en lit pas plus : au-delà, la fin se perdrait
_E = {}; _verrou = threading.Lock()
class Pas(ValueError):
    """Une phrase à montrer."""

CONSIGNE = """Tu viens de répondre à une demande que GUSTAVE, un modèle bien plus petit qui tourne sur l'ordinateur de la personne, réussirait mal tout seul.
Écris pour lui la méthode, afin qu'il refasse ce GENRE de travail, pas cette demande précise.

Réponds exactement sous cette forme, sans rien avant ni après :
Titre : (trois à six mots)
Quand : (une phrase : dans quel cas s'en servir)
Mots : (quatre à huit mots ou expressions que la personne emploierait, séparés par des virgules)
---
(la méthode : étapes numérotées et courtes, ce qu'il faut vérifier avant de répondre, l'erreur à éviter ; %d caractères au plus)

Règles :
- Écris à l'impératif, en français simple. Une idée par étape.
- Aucun nom de personne, de société, de lieu, de fichier ou de dossier, aucun chiffre propre à cette demande : écris « le client », « le dossier », « la date ».
- N'invente pas de connaissances. Si tu as appliqué une règle précise (calcul, format, norme), donne-la.
- Si cette demande n'a pas de méthode qui resservira, réponds seulement : AUCUNE"""

def actif(): return G.reglage().get("apprendre") is not False
def _question(M, i): return next((k for k in range(i - 1, 0, -1) if M[k]["role"] == "user"), 0)
ETAPES = re.compile(r"^\s*(?:\d+[.)]|[-*•]|#{1,4}|\|)\s*\S", re.M)

def merite(M, i):
    """Pourquoi proposer d'apprendre cette réponse. « » : ne rien proposer."""
    m = M[i]; k = m.get("renfort")
    if k not in RF.IA or m.get("enroute") or not (m.get("content") or "").strip(): return ""
    q = _question(M, i)
    if not q or K.choisir(M[q]["content"], 1) and K.choisir(M[q]["content"], 1)[0]["origine"] == "apprise": return ""          # il a déjà une fiche là-dessus
    if M[q].get("autres") and any(x.get("role") == "assistant" and not x.get("renfort") and x.get("content") for S in M[q]["autres"] for x in S): return "GUSTAVE avait essayé avant"
    avant = [x for x in M[max(1, q - 4):q] if x["role"] == "assistant" and x.get("content")]
    if avant and not avant[-1].get("renfort") and re.search(r"\b(?:non|faux|pas ca|c'est pas|mauvais|recommence|toujours pas|encore faux|claude|mieux)\b", plat(M[q]["content"])): return "GUSTAVE n'y était pas arrivé"
    if len(m["content"]) > 700 and len(ETAPES.findall(m["content"])) >= 4 and len(plat(M[q]["content"]).split()) > 5: return "Il a suivi une vraie méthode"
    return ""

# --- ce qui est à la personne ne part pas dans une fiche
def _prives():
    """Les noms que GUSTAVE retient sur la personne et son équipe."""
    from . import souvenirs as S
    par = {S.TOI: "la personne", S.EQUIPE: "quelqu'un", S.PROJETS: "le projet"}; R = {}
    for rub, _c, v in S.lire() if S.active() else []: R.update({w: par[rub] for w in re.findall(r"\b[A-ZÀ-Þ][\w'’-]{2,}\b", v) if rub in par and w not in ("Mon", "Ton", "Les", "Des", "Une", "XIII")})
    return R
CACHER = [("une adresse mail", re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "l'adresse"), ("un lien", re.compile(r"https?://\S+"), "le lien"), ("un chemin de fichier", re.compile(r"(?:~|[A-Za-z]:)?(?:[\\/][\w .()-]+){2,}[\\/]?|\b[A-Za-z]:\\\S*"), "le dossier"),
          ("un numéro", re.compile(r"(?<!\w)(?:\+\d{2}[ .]?|0)\d(?:[ .-]?\d{2}){4}\b|\b(?:\d[ .-]?){13,}\b"), "le numéro"), ("une adresse de réseau", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "l'adresse")]
def nettoyer(t, noms=None):
    """(texte, [ce qui a été remplacé])"""
    R = []
    for n, x, par in CACHER:
        t, k = x.subn(par, t)
        if k: R.append(n)
    N = _prives() if noms is None else noms
    for w in sorted(N, key=len, reverse=True):
        t, k = re.subn(r"\b%s\b" % re.escape(w), N[w], t)
        if k: R.append("« %s »" % w)
    return t, R

def lire(t):
    """La fiche écrite par l'IA : {titre, quand, mots, texte}. Lève Pas si elle n'a pas la forme voulue."""
    t = re.sub(r"^```\w*\n|\n```\s*$", "", t.strip())
    if re.match(r"\W*AUCUNE\b", t): raise Pas("Il n'y a pas là de méthode qui resservirait : c'était une réponse à cette question-là.")
    c = lambda n: next((x.group(1).strip().strip("*") for x in [re.search(r"^\W*%s\W*:\s*\**\s*(.+)$" % n, t, re.M | re.I)] if x), "")
    corps = re.split(r"^\s*-{3,}\s*$", t, maxsplit=1, flags=re.M); corps = corps[1].strip() if len(corps) > 1 else ""
    if not c("Titre") or len(corps) < 80: raise Pas("La méthode n'est pas arrivée sous une forme utilisable. Réessaie.")
    if len(corps) > MAXI: corps = corps[:MAXI].rsplit("\n", 1)[0].rstrip()
    return {"titre": " ".join(c("Titre").split())[:60], "quand": " ".join(c("Quand").split())[:240], "mots": ", ".join(w.strip() for w in c("Mots").split(",") if 2 < len(w.strip()) < 40)[:240], "texte": corps}

def etat(cid, n=None):
    e = _E.get(cid) or {}; return {k: v for k, v in e.items() if k != "arret"} if e and (n is None or e["n"] == n) else {"etape": ""}

def preparer(f, n):
    """n : la place de la réponse dans la conversation, comme la page la connaît."""
    M = f.d.messages; i = n + 1
    if f.d.prive: raise Pas("Cette conversation est sans trace : rien n'en est gardé.")
    if not 0 < i < len(M) or M[i]["role"] != "assistant" or M[i].get("renfort") not in RF.IA: raise Pas("Cette réponse ne vient pas d'une grande IA.")
    k = M[i]["renfort"]; nom = RF.IA[k][0]
    if k not in RF.actives(): raise Pas("%s n'est plus relié : c'est lui qui écrit la méthode." % nom)
    if RF.repos(k): raise Pas("%s se repose, sa limite est atteinte. Réessaie plus tard : la conversation est gardée." % nom)
    from .cerveau import Arret
    with _verrou:
        if _E.get(f.id, {}).get("etape") == "encours": return etat(f.id)
        e = _E[f.id] = {"etape": "encours", "n": n, "par": nom, "dit": "%s écrit sa méthode." % nom, "arret": Arret()}
        while len(_E) > 12: del _E[next(iter(_E))]
    q = _question(M, i); faits = M[i].get("entame") or M[q].get("entame") or []
    texte = "La demande :\n%s\n\n%sTa réponse :\n%s\n\n%s" % (M[q]["content"][:6000], "Ce que tu as fait sur l'ordinateur :\n%s\n\n" % "\n".join("- " + str(x)[:200] for x in faits[:20]) if faits else "", M[i]["content"][:12000], CONSIGNE % MAXI)
    def faire():
        try:
            RF._noter(k); d = lire(RF.echanger(k, texte, arret=e["arret"], niveau="moyen")); R = []
            for c in ("titre", "quand", "mots", "texte"): d[c], r = nettoyer(d[c]); R += r
            e.update(etape="pret", dit="", fiche=d, retire=list(dict.fromkeys(R)), alerte=K.examiner(d["texte"]))
        except (RF.Pas, ValueError, OSError) as x: e.update(etape="rate", dit=str(x)[:300])
    threading.Thread(target=faire, daemon=True).start(); return etat(f.id)

def garder(cid, c):
    """Range la fiche relue. Rend {id, titre}."""
    e = _E.get(cid) or {}
    if e.get("etape") != "pret": raise Pas("Cette méthode n'est plus là. Demande-la de nouveau.")
    v = {k: str(c.get(k) if c.get(k) is not None else e["fiche"][k]).strip() for k in ("titre", "quand", "mots", "texte")}
    if len(v["titre"]) < 3 or len(v["texte"]) < 20: raise Pas("Il faut un titre et une méthode.")
    if len(v["texte"]) > 4 * MAXI: raise Pas("C'est trop long pour qu'un petit modèle s'en serve : garde l'essentiel.")
    a = K.examiner(v["texte"])
    if a: raise Pas("Je ne garde pas cette méthode : %s." % a)
    i = K.ecrire(v["titre"][:60], v["texte"], v["quand"] or "Façon de faire apprise : " + v["titre"], v["mots"] or v["titre"], "apprise"); e.update(etape="gardee", id=i); G.regler(appris=(G.reglage().get("appris") or 0) + 1, refus_apprendre=0)
    return {"id": i, "titre": v["titre"][:60]}
def refuser():
    """« Non merci ». Au bout de trois de suite, GUSTAVE cesse de proposer de lui-même ; « Garder la méthode » reste sous chaque réponse."""
    n = (G.reglage().get("refus_apprendre") or 0) + 1; G.regler(refus_apprendre=n, **({"apprendre": False} if n >= 3 else {})); return n >= 3

def apres(f):
    """La réponse est finie : faut-il proposer ? Rend la place de la réponse, ou None."""
    try:
        d = f.d
        if d.prive or not actif() or d.arret.is_set(): return None
        i = len(d.messages) - 1; r = merite(d.messages, i) if i > 1 and d.messages[i]["role"] == "assistant" else ""
        from . import emplacements as EM
        premier = not G.reglage().get("appris") and "appris" not in (G.reglage().get("dossiers") or {})          # la toute première fois : dire où ce sera rangé, et laisser choisir
        return dict({"n": i - 1, "raison": r, "par": RF.IA[d.messages[i]["renfort"]][0]}, **({"premier": True, "dossier": EM.appris().replace(os.path.expanduser("~"), "~", 1)} if premier else {})) if r and d.messages[i]["renfort"] in RF.actives() else None
    except (KeyError, IndexError, TypeError): return None

def directe(f, n):
    """« Ok » : la méthode est écrite puis gardée sans autre question. Le résultat arrive en haut à droite. Une méthode signalée comme douteuse n'est jamais gardée seule."""
    from . import avis
    preparer(f, n)
    def faire():
        fin = time.time() + 900
        while _E.get(f.id, {}).get("etape") == "encours" and time.time() < fin: time.sleep(.3)
        e = _E.get(f.id, {})
        try:
            if e.get("etape") != "pret": raise Pas(e.get("dit") or "La méthode n'est pas arrivée.")
            if e.get("alerte"): raise Pas("À relire d'abord : %s. Ouvre « Garder la méthode » sous la réponse." % e["alerte"])
            r = garder(f.id, {}); avis.dire("Méthode gardée", "« %s ». GUSTAVE s'en servira seul." % r["titre"], "bien", "comps", "apprendre")
        except (Pas, ValueError, OSError) as x: avis.dire("Méthode non gardée", str(x), "alerte", "", "apprendre")
    threading.Thread(target=faire, daemon=True).start(); return {"etape": "encours"}

def ordonner(f, c):
    v = c.get("faire")
    if v == "direct": return directe(f, int(c.get("n", -1)))
    if v == "preparer": return preparer(f, int(c.get("n", -1)))
    if v == "etat": return etat(f.id)
    if v == "garder": return garder(f.id, c)
    if v == "refuser": return {"fini": refuser()}
    raise Pas("Demande inconnue")
