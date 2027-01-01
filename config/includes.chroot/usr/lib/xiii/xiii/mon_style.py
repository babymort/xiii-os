# OS XIII — « Mon style d'écriture » (GL10) : GUSTAVE lit quelques textes que la personne choisit, mesure comment elle écrit, et rédige comme elle quand elle lui demande un mail ou un message.
#   mesurer(textes)   les habitudes, comptées et non devinées : tu ou vous, longueur des phrases, bonjour et au revoir, points d'exclamation, émojis, mots qui reviennent
#   pour(texte)       ce qu'il faut joindre à une demande de rédaction ; « » pour tout le reste
# Les textes ne sont pas gardés : seulement les habitudes et deux courts extraits, sans adresse, numéro ni lien. Rien ne part, sauf avec la demande quand c'est une IA en ligne qui rédige.
# Application développée par Matthieu Lamotte.
import json, os, re, statistics
from . import config, gustave as G
from .francais import plat

def _f(): return os.path.join(G.DOSSIER, "mon-style.json")
def lire():
    try: d = json.load(open(_f(), encoding="utf-8")); return d if isinstance(d, dict) and d.get("texte") else {}
    except (OSError, ValueError): return {}
BONJOUR = re.compile(r"^\W*((?:bonjour|bonsoir|salut|coucou|hello|hey|cher|chere|yo)\b[^\n,!.]{0,30})[,!. ]*$", re.I | re.M); BONJOUR1 = re.compile(r"^\W*(bonjour|bonsoir|salut|coucou|hello|hey|yo)\b", re.I)
FIN = re.compile(r"^\W*((?:bien a (?:toi|vous)|cordialement|bien cordialement|a (?:bientot|plus|tres vite|demain|toute)|bonne (?:journee|soiree|fin de)|merci (?:d'avance|encore|a toi|a vous)|bises?|bisous?|amities|amicalement|belle journee|des bises|ciao|tchao|au plaisir)\b.{0,30})$", re.M)
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]"); LIENS = ("du coup", "en fait", "donc", "voila", "bref", "d'ailleurs", "par contre", "en effet", "toutefois", "n'hesite pas", "n'hesitez pas", "au final", "franchement", "super", "nickel", "parfait", "tranquille", "carrement", "je me permets", "suite a")
def _propre(t):
    t = re.sub(r"(?m)^(?:>.*|(?:De|À|A|Objet|Envoyé|Date|Cc|From|To|Sent|Subject) ?:.*|Le .{5,60} a écrit ?:.*)$", "", t.replace("\r", "")); t = re.sub(r"\n-- ?\n.*", "", t, flags=re.S); return re.sub(r"\n{3,}", "\n\n", t).strip()
def _cache(t): return re.sub(r"\+?\d[\d .-]{5,}\d", "[numéro]", re.sub(r"(?:https?://|www\.)\S+", "[lien]", re.sub(r"[\w.+-]+@[\w.-]+", "[adresse]", t)))
def mesurer(T):
    T = [x for x in map(_propre, T) if len(x) > 20]
    if sum(len(x.split()) for x in T) < 45: raise ValueError("Il me faut un peu plus de matière : trois ou quatre messages que tu as écrits, une cinquantaine de mots en tout.")
    t = "\n\n".join(T); p = plat(t); n = len(p.split()); P = [x for x in re.split(r"[.!?…]+\s+|\n+", t) if len(x.split()) > 1]; L = [len(x.split()) for x in P]; H = []; m = statistics.median(L)
    tu, vous = len(re.findall(r"\b(?:tu|t'|te|toi|ton|ta|tes)\b", p)), len(re.findall(r"\b(?:vous|votre|vos)\b", p))
    if tu + vous > 1: H.append("Tutoie." if tu > 3 * vous else "Vouvoie." if vous > 3 * tu else "Tutoie ses proches, vouvoie les autres : regarde à qui le message s'adresse.")
    H.append("Phrases %s, %d mots en général." % ("courtes" if m < 10 else "moyennes" if m < 18 else "longues", m)); k = statistics.median(len(x.split()) for x in T); H.append("Messages %s, environ %d mots." % ("brefs" if k < 50 else "de taille moyenne" if k < 130 else "développés", k))
    def souvent(R):
        R = [re.sub(r"\s+", " ", x).strip(" ,!.") for x in R]
        if not R: return ""
        c = max(set(map(plat, R)), key=[plat(x) for x in R].count); return next(x for x in R if plat(x) == c)
    b = souvent([(BONJOUR1.match(x) or [None, ""])[1] for x in T if BONJOUR1.match(x)]); H.append("Commence par « %s »." % b.capitalize() if b else "Entre directement dans le sujet, sans bonjour.")
    f = souvent([l.strip() for x in T for l in x.split("\n")[-4:] if FIN.match(plat(l))]); f and H.append("Finit par « %s »." % f)
    e, x_ = len(re.findall(r"!", t)) * 100 / n, len(EMOJI.findall(t)); H.append("Beaucoup de points d'exclamation." if e > 3 else "Presque jamais de point d'exclamation." if e < .5 else "Quelques points d'exclamation."); H.append("Met des émojis : %s." % " ".join(dict.fromkeys(EMOJI.findall(t)[:5])) if x_ > 1 else "Pas d'émoji.")
    M = [x for x in LIENS if len(re.findall(r"\b%s\b" % re.escape(x), p)) > 1]; M and H.append("Dit souvent : %s." % ", ".join("« %s »" % x for x in M[:5]))
    if len(re.findall(r"(?m)^\s*[-•*]\s", t)) > 2: H.append("Fait des listes à tirets.")
    if len(re.findall(r"\b(?:j|t|c|qu|d|s)'", p)) and re.search(r"\b(?:jsuis|chuis|ya|tkt|stp|svp|pcq|bcp|rdv|dispo|asap)\b", p): H.append("Écrit avec des abréviations : %s." % ", ".join(dict.fromkeys(re.findall(r"\b(?:tkt|stp|svp|pcq|bcp|rdv|dispo|asap)\b", p)[:4])))
    return {"texte": "\n".join(H), "extraits": [_cache(x)[:420] for x in sorted(T, key=lambda x: abs(len(x) - 300))[:2]], "nombre": len(T), "on": True}

DEMANDE = re.compile(r"\b(?:ecri[srt]\w*|redige\w*|prepare\w*|formule\w*|reponds?|repondre|fais|faire|propose\w*|brouillon)\b.{0,60}\b(?:mail|mails|e-?mail|courriel|message|sms|texto|post|publication|legende|lettre|reponse|annonce|mot pour)\b|\b(?:comme moi|avec mon style|dans mon style|a ma facon|comme si c'etait moi)\b|\b(?:mail|message|sms|post|lettre)\b.{0,20}\b(?:pour|a) (?:dire|prevenir|annoncer|remercier|relancer|demander|refuser|accepter)\b")
def pour(texte):
    d = lire()
    if not d.get("on") or not DEMANDE.search(plat(texte)) or re.search(r"\b(?:officiel|administratif|juridique|mise en demeure|scenario|dialogue|personnage)\b", plat(texte)): return ""
    return "Ce texte sera envoyé par la personne : écris-le comme elle écrit, à la première personne, sans dépasser sa longueur habituelle.\nSes habitudes :\n%s%s" % (d["texte"], "".join("\nUn exemple d'elle, pour le ton seulement, n'en reprends ni les faits ni les noms :\n« %s »" % x for x in (d.get("extraits") or [])[:1]))

def panneau(): d = lire(); return {"la": bool(d), "on": bool(d.get("on")), "texte": d.get("texte", ""), "extraits": d.get("extraits") or [], "nombre": d.get("nombre", 0)}
def _garder(d): os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), d, 0o600, ensure_ascii=False)
def ordonner(c):
    f = c.get("faire"); d = lire()
    if f == "apprendre":
        t = str(c.get("texte") or "")[:200000]; _garder(mesurer(re.split(r"\n\s*(?:-{3,}|={3,}|\*{3,})\s*\n", t) if re.search(r"\n\s*(?:-{3,}|={3,}|\*{3,})\s*\n", t) else [x for x in re.split(r"\n{3,}", t.replace("\r", ""))]))
    elif f == "on" and d: _garder(dict(d, on=c.get("valeur") is True))
    elif f == "changer" and d:
        t = str(c.get("texte") or "").strip()[:2000]
        if not t: raise ValueError("Garde au moins une habitude, ou oublie tout.")
        _garder(dict(d, texte=t))
    elif f == "extrait" and d: _garder(dict(d, extraits=[x for i, x in enumerate(d.get("extraits") or []) if i != c.get("n")]))
    elif f == "oublier": os.path.exists(_f()) and os.remove(_f())
    else: raise ValueError("Demande inconnue")
    return panneau()
def resume(): d = lire(); return "Appris sur %d message%s%s." % (d["nombre"], "s" * (d["nombre"] > 1), "" if d.get("on") else ", éteint") if d else "Qu'il écrive tes mails comme toi."
