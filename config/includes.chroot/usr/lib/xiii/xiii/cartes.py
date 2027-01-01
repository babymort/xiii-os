# OS XIII — des cartes dans la réponse (GL14) : un quiz à toucher, des fiches à retourner, un petit graphique. Le modèle écrit un bloc simple, la page le dessine (cartes.js).
#   repondre(t)     un graphique dont la personne a donné les chiffres : dessiné tout de suite, exact, sans modèle
#   ecrire(m, t)    un quiz ou des fiches par le petit modèle : il remplit une forme imposée, il ne la dessine pas
#   finir(d, r)     remet d'aplomb un bloc mal écrit : étiquette fausse, question sans bonne réponse, fiches en trop
#   pour(texte)     la forme à donner au bloc, seulement quand la demande en veut un : les autres réponses n'en portent pas le poids
# Application développée par Matthieu Lamotte.
import json, os, re
from .francais import plat

FORMES = (
    (r"\bquiz+\b|\bqcm\b|questionnaire (?:a choix|pour (?:reviser|m'entrainer))|interroge[- ]moi", "Écris le quiz dans un bloc de code nommé quiz, cinq questions sauf demande contraire. Pour chaque question : une ligne « ? la question », puis deux à quatre réponses, une par ligne, « + » devant la bonne (une seule) et « - » devant les autres, puis une ligne « > » qui explique en une phrase. Le quiz porte sur le sujet demandé. Forme :\n```quiz\n? question\n- réponse fausse\n+ réponse juste\n- réponse fausse\n> explication\n```"),
    (r"\b(?:fiches?|cartes?) (?:de |pour )?(?:revision|reviser|memo\w*|apprendre)|flash ?cards?|cartes? memoire a apprendre", "Écris les fiches dans un bloc de code nommé fiches, une par ligne : la question, « :: », puis la réponse, courte. Huit fiches sauf demande contraire, sur le sujet demandé, sans te répéter. Forme :\n```fiches\nquestion :: réponse\n```"),
    (r"\b(?:graphique|diagramme en barres?|histogramme|courbe)s?\b", "Si tu as les chiffres et qu'il y en a vingt au plus, dessine-les dans un bloc de code nommé graphique : le titre, puis une valeur par ligne, « nom : nombre unité ». Écris « courbe » seul sur la première ligne si c'est une évolution dans le temps. N'invente aucun chiffre. Forme :\n```graphique\nTitre\nnom : 12 unité\n```"))
ECRIRE = re.compile(r"\b(?:page|site|fichier|excel|xlsx|tableur|pdf|word|powerpoint|diapo\w*|matplotlib|python|code|lis|analyse|explique)\b|\.(?:csv|xlsx|png|py)\b")
def pour(texte):
    p = plat(texte)
    return "" if len(p) > 1500 or ECRIRE.search(p) else next((f for m, f in FORMES if re.search(m, p)), "")

NOMBRES = {"deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10, "douze": 12, "quinze": 15, "vingt": 20}
def combien(texte, mot):
    m = re.search(r"\b(\d{1,2}|%s)\s+(?:%s)" % ("|".join(NOMBRES), mot), plat(texte)); return None if not m else max(1, int(m.group(1)) if m.group(1).isdigit() else NOMBRES[m.group(1)])
VALEUR = re.compile(r"^\s*(?:(?:et|puis|avec)\s+)?(?:(?:le|la|les|du|de la|des|mes|mon|ma)\s+|l')?([^\d:=]{1,40}?)\s*(?::|=|,|à)?\s*(\d[\d \u00a0\u202f]*(?:[.,]\d+)?)\s*(€|%|euros?|[^\W\d]{1,12})?\s*$", re.I)
def repondre(texte):
    """« En graphique : décor 400 €, son 250 € » : les chiffres sont là, rien à demander à un modèle."""
    p = plat(texte)
    if ECRIRE.search(p) or not re.search(FORMES[2][0], p): return None
    t, _, r = texte.partition(":")
    if not r.strip(): return None
    V = [VALEUR.match(x) for x in re.split(r"\n|;|,(?!\d)|\bet\b", r.strip(" .\n")) if x.strip()]
    if len(V) < 2 or not all(V): return None
    U = {(m.group(3) or "").lower().rstrip("s") for m in V} - {""}
    if len(U) > 1: return None                                       # des unités différentes ne se comparent pas sur le même dessin
    m = re.search(r"\b(?:de|sur|pour)\s+((?:mes|mon|ma|nos|notre|les|la|le|l')\s*[^,.]{3,50})\s*$", t.strip()); titre = m.group(1).strip() if m else ""; titre = titre[:1].upper() + titre[1:]
    L = (["courbe"] if "courbe" in p else []) + [titre or "Tes chiffres"] + ["%s : %s%s" % (m.group(1).strip()[:1].upper() + m.group(1).strip()[1:], m.group(2).strip(), " " + m.group(3).replace("euros", "€").replace("euro", "€") if m.group(3) else "") for m in V]
    n = [float(re.sub(r"\s", "", m.group(2)).replace(",", ".")) for m in V]; s = sum(n); dit = "" if "courbe" in p or "%" in U else "\n\nTotal : **%s%s**." % (("%s" % round(s, 2)).removesuffix(".0").replace(".", ","), " " + V[0].group(3).replace("euros", "€").replace("euro", "€") if V[0].group(3) else "")
    return "```graphique\n%s\n```%s" % ("\n".join(L), dit)

def _quiz(L, n):
    Q = []
    for l in L:
        m = re.match(r"\s*([?+>-])\s*(.+)", l)
        if m and m.group(1) == "?": Q.append([m.group(2), [], ""])
        elif m and Q and m.group(1) == ">": Q[-1][2] = m.group(2)
        elif m and Q: Q[-1][1].append((m.group(1), m.group(2)))
    B = [q for q in Q if len(q[1]) > 1 and sum(a == "+" for a, _t in q[1]) == 1 and len({plat(t) for _a, t in q[1]}) == len(q[1])]          # une question sans bonne réponse, ou avec deux, ne se pose pas
    return "\n".join("\n".join(["? " + q] + ["%s %s" % x for x in R] + (["> " + e] if e else [])) for q, R, e in B[:n or 20])
def _fiches(L, n):
    V, R = set(), []
    for l in L:
        x = re.sub(r"^\s*(?:[-*]|\d+[.)])\s+", "", l).split("::")
        if len(x) != 2 or not x[0].strip() or not x[1].strip() or plat(x[0]) in V: continue
        V.add(plat(x[0])); R.append("%s :: %s" % (x[0].strip(), x[1].strip()))
    return "\n".join(R[:n or 20])
MENEUR = "Tu prépares de quoi réviser, en français. Tu restes sur le sujet demandé. Tu n'écris que des faits dont tu es sûr, courts et exacts. Chaque question est différente des autres. Un mot à plusieurs sens (montage, objectif, cadre) se prend au sens du cinéma, de la photo et de la vidéo."
def _forme(k, n):
    T = {"type": "string", "minLength": 2, "maxLength": 160}; o = {"question": T, "juste": T, "fausses": {"type": "array", "items": T, "minItems": 2, "maxItems": 2}, "pourquoi": T} if k == "quiz" else {"question": T, "reponse": T}
    return {"type": "json_schema", "json_schema": {"name": k, "strict": True, "schema": {"type": "object", "properties": {"L": {"type": "array", "minItems": n, "maxItems": n, "items": {"type": "object", "properties": o, "required": list(o), "additionalProperties": False}}}, "required": ["L"], "additionalProperties": False}}}
def ecrire(m, texte):
    """m : le majordome, qui tient le petit modèle. None si la demande n'en est pas une."""
    from . import pieces
    q = pieces.sans(texte); p = plat(q); k = "" if len(p) > 400 or ECRIRE.search(p) else "quiz" if re.search(FORMES[0][0], p) else "fiches" if re.search(FORMES[1][0], p) else ""
    if not k: return None
    n = min(10, combien(q, "questions?" if k == "quiz" else "fiches?|cartes?") or (5 if k == "quiz" else 6)); J = pieces.jointes(texte)
    t = "\n\n".join(pieces.lire(x, 5000)["texte"] for x in J[:2])[:6000] if J else ""
    try: L = json.loads(m.modele(MENEUR, [{"role": "user", "content": ("Texte :\n<<<\n%s\n>>>\nSers-toi seulement de ce texte.\n\n" % t if t else "") + q}], flux=False, temperature=.3, max_tokens=150 * n + 200, response_format=_forme(k, n)))["L"]
    except (ValueError, KeyError, TypeError): return None
    u = lambda s: re.sub(r"\s+", " ", str(s)).strip()
    if k == "quiz": L = [x for x in L if isinstance(x, dict) and not any(re.match(r"\W*(?:pourquoi|question|justes?|fausses?)\W*$|@", u(f), re.I) for f in x.get("fausses") or [""])]          # il recopie parfois le nom d'une case
    try: B = ["? %s\n+ %s\n%s\n> %s" % (u(x["question"]), u(x["juste"]), "\n".join("- " + u(f) for f in x["fausses"]), u(x["pourquoi"])) if k == "quiz" else "%s :: %s" % (u(x["question"]).replace("::", ":"), u(x["reponse"]).replace("::", ":")) for x in L]
    except (KeyError, TypeError): return None
    return "```%s\n%s\n```" % (k, "\n".join(B)) if B else None
AVIS = "*Écrit par le petit modèle de ce PC, qui se trompe parfois. Vérifie avant d'apprendre, ou demande à une plus grande IA.*"
def finir(d, r):
    if "```" not in r: return r
    q = next((m.get("content") or "" for m in reversed(d.messages) if m["role"] == "user"), "")
    if not re.search(FORMES[0][0] + "|" + FORMES[1][0], plat(q)) and not re.search(r"^```(?:quiz|fiches)", r, re.M): return r
    if r.count("```") % 2: r = r.rstrip() + "\n```"
    fait = []
    def refaire(m):
        L = [l for l in m.group(2).split("\n") if l.strip()]; k = "quiz" if L and L[0].lstrip().startswith("?") else "fiches" if L and sum("::" in l for l in L) > len(L) / 2 and m.group(1) in ("", "fiches", "text", "json") else m.group(1); t = {"quiz": lambda: _quiz(L, combien(q, "questions?")), "fiches": lambda: _fiches(L, combien(q, "fiches?|cartes?"))}.get(k, lambda: "")()
        if not t: return m.group(0)
        fait.append(k); return "```%s\n%s\n```" % (k, t)
    r = re.sub(r"^```(\w*)[ \t]*\n(.*?)\n?^```[ \t]*$", refaire, r, flags=re.M | re.S)
    return r + "\n\n" + AVIS if fait and not d.renfort and d.petit() else r
