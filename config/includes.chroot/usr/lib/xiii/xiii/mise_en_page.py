# OS XIII, GUSTAVE — la mise en page de ses réponses. Le guide complet est dans usr/share/xiii/methode/24-mise-en-page.md ; ici, ce qui choisit et ce qui répare.
#   forme(texte)            la forme qui convient à cette question : « etapes », « comparer », « sources »…
#   consigne(texte)         cette forme en une ou deux phrases, jointe à la question : un petit modèle suit mieux ça que quarante règles
#   par_source(t, S)        une recherche : une synthèse, puis un point par site, son nom en gras
#   embellir(r, texte)      ce que le modèle a rendu en bloc est aéré sans changer un mot : étapes, points, paragraphes courts
# Application développée par Matthieu Lamotte.
import re
from .francais import plat

# (nom, ce qui la reconnaît dans la question sans accents, consigne). La première qui convient l'emporte.
FORMES = [(n, re.compile(r), c) for n, r, c in [
    ("rien", r"^\W*(?:salut|bonjour|bonsoir|coucou|hello|merci|ok|d'accord|oui|non|super|cool|bonne nuit)\b.{0,20}$|\b(?:blague|poeme|haiku|chanson|raconte|histoire drole)\b", ""),
    ("pour_contre", r"\b(?:avantages?|points? forts?) (?:et|ou) (?:les |des |ses )?(?:inconvenients?|defauts?|points? faibles?)|\b(?:le )?pour et (?:le )?contre\b",
     "Forme : ton avis en une phrase. Puis « **Avantages** » seul sur sa ligne et deux à quatre points avec « - ». Puis « **Inconvénients** » seul sur sa ligne et deux à quatre points. Pas de tableau. Un point n'est que d'un seul côté."),
    ("comparer", r"\b(?:compar\w*|difference\w*|versus|vs|plutot que|lequel (?:est|choisir|prendre)|laquelle (?:est|choisir|prendre)|ou bien)\b|\b\w+ ou \w+ ?\?",
     "Forme : ton choix en une phrase. Puis, s'il y a au moins trois critères, un tableau avec des « | » : la première colonne nomme le critère, puis une colonne par chose, avec son nom en haut, des cases courtes. Un chiffre dont tu n'es pas sûr ne s'écrit pas. Termine par « Prends plutôt … si … »."),
    ("etapes", r"\b(?:comment (?:on |je |tu |faire|installer|mettre|creer|changer|activer|brancher|configurer|regler|nettoyer|reparer|exporter|importer|utiliser|filmer|monter)|etapes?|pas a pas|tuto\w*|marche a suivre|mode d'emploi|procedure|recette)\b",
     "Forme : une phrase d'introduction au plus, puis des étapes numérotées « 1. », une action par ligne, qui commence par un verbe."),
    ("panne", r"\b(?:marche (?:pas|plus)|fonctionne (?:pas|plus)|bug\w*|plante\w*|erreur|bloque\w*|panne|ne (?:s'allume|demarre|repond|s'ouvre) (?:pas|plus))\b",
     "Forme : la cause la plus probable en une phrase, puis les essais dans une liste numérotée, du plus simple au plus long. Une ligne à la fin : quoi faire si rien ne marche."),
    ("resume", r"\b(?:resume\w*|synthese|en bref|points? cles?|l'essentiel|que retenir|compte rendu)\b",
     "Forme : la conclusion en une phrase, puis trois à cinq points avec « - », chacun commençant par son mot clé en gras (**mot** : …)."),
    ("planning", r"\b(?:planning|programme de|emploi du temps|deroule|conducteur|organise\w* (?:ma|mon|la|le) (?:journee|semaine|tournage)|horaires?)\b",
     "Forme : une ligne par moment, qui commence par l'heure ou le jour en gras (**9 h** : …)."),
    ("idees", r"\b(?:idees?|propose\w*|suggere\w*|brainstorm\w*|liste\w*|exemples?|quels? (?:sont|seraient)|quelles? (?:sont|seraient)|donne(?:-| )moi (?:\d+|des|trois|quatre|cinq|dix))\b",
     "Forme : un point par élément avec « - », son nom en gras, puis deux points et une phrase concrète."),
    ("personne", r"\b(?:qui (?:est|sont|etait)|c'est qui|que (?:fait|sais[- ]tu (?:de|sur))|parle(?:-| )moi de|presente(?:-| )moi|biographie|parcours de|infos? sur|renseignements? sur)\b",
     "Forme : une phrase qui dit l'essentiel, puis un point par sujet avec « - », le sujet en gras."),
    ("conseil", r"\b(?:conseil\w*|tu (?:ferais|prendrais|choisirais)|que faire|quoi faire|mieux vaut|vaut mieux|ameliorer|bonnes? pratiques?|astuces?)\b",
     "Forme : ton conseil principal en une phrase. Puis deux à quatre points avec « - », le mot clé en gras au début."),
    ("explique", r"\b(?:explique\w*|pourquoi|c'est quoi|qu'est-ce (?:que|qu)|comment (?:ca |fonctionne|marche)|a quoi (?:ca )?sert|definition|que veut dire)\b",
     "Forme : l'idée en une phrase, seule sur sa ligne. Une ligne vide. Le fonctionnement en deux ou trois phrases. Une ligne vide. Puis un exemple qui commence par « Par exemple »."),
]]
CONTRE = re.compile(r"\b(?:en une (?:phrase|ligne)|en (?:un|deux|trois) mots?|sans liste|en un paragraphe|tres court|juste (?:le|la|un|une|dis)|traduis|traduc\w*|ecri[srt]|ecrire|redige\w*|mail|sms|lettre|reponds (?:juste|seulement))\b")
def forme(texte):
    p = plat(texte or "")
    if CONTRE.search(p): return ""
    return next((n for n, r, _c in FORMES if r.search(p) and n != "rien"), "") if not FORMES[0][1].search(p) else ""
def consigne(texte):
    n = forme(texte); return next((c for m, _r, c in FORMES if m == n), "")

# ---------------------------------------------------------------- une recherche, un point par source
NOMS = {"linkedin": "LinkedIn", "youtube": "YouTube", "wikipedia": "Wikipédia", "lemonde": "Le Monde", "lefigaro": "Le Figaro", "liberation": "Libération", "leparisien": "Le Parisien", "github": "GitHub", "instagram": "Instagram", "facebook": "Facebook", "tiktok": "TikTok", "x": "X", "twitter": "X", "reddit": "Reddit", "imdb": "IMDb", "allocine": "AlloCiné", "francetvinfo": "franceinfo", "franceinfo": "franceinfo", "bfmtv": "BFMTV", "20minutes": "20 Minutes", "ouest-france": "Ouest-France", "lesechos": "Les Échos", "latribune": "La Tribune", "service-public": "Service-Public", "societe": "Societe.com", "pappers": "Pappers", "malt": "Malt", "sony": "Sony", "apple": "Apple", "microsoft": "Microsoft", "lesnumeriques": "Les Numériques", "frandroid": "Frandroid", "01net": "01net", "clubic": "Clubic", "numerama": "Numerama", "cnrtl": "CNRTL", "larousse": "Larousse", "legifrance": "Légifrance", "ameli": "Ameli", "insee": "Insee", "stackoverflow": "Stack Overflow", "stackexchange": "Stack Exchange", "vimeo": "Vimeo", "spotify": "Spotify", "steampowered": "Steam", "bbc": "BBC", "nytimes": "New York Times", "theguardian": "The Guardian", "rfi": "RFI", "arte": "Arte", "radiofrance": "Radio France"}
def nom_du_site(url):
    """« https://fr.linkedin.com/in/… » → « LinkedIn »."""
    h = re.sub(r"^www\d?\.", "", re.sub(r"^https?://", "", url or "").split("/")[0].split(":")[0].lower()); P = h.split(".")
    if len(P) < 2: return h or "Page"
    k = P[-3] if len(P) > 2 and P[-2] in ("co", "com", "gouv", "org", "asso", "ac") else P[-2]
    return NOMS.get(k) or (k.upper() if len(k) <= 3 else " ".join(x[:1].upper() + x[1:] for x in k.split("-")))
CITE = re.compile(r"\s*\[(\d+)\]")
def par_source(t, S):
    """« Il vit à Lyon [1]. Il a tourné trois films [2]. » → une phrase de tête, puis un point par site. Le texte ne change pas ; il est rangé."""
    if re.search(r"(?m)^\s*(?:[-*•]|\d+[.)]) |^\s*\||```", t): return t
    U = {s["n"]: s["url"] for s in S}; P = [x.strip() for x in re.split(r"\n+|(?<=[.!?…])\s+(?=[A-ZÀ-Ý0-9«\"])", t.strip()) if x.strip()]; tete, G = [], []
    if "\n" in t.strip() and len(P) > 2 and len(P[0]) < 260: tete.append(P.pop(0))          # la synthèse demandée au modèle
    for x in P:
        n = [int(k) for k in CITE.findall(x) if int(k) in U]
        if not n and not G: tete.append(x); continue
        if not n: G[-1][1].append(x); continue
        k = tuple(dict.fromkeys(nom_du_site(U[i]) for i in n)); g = next((g for g in G if g[0] == k), None)
        if g: g[1].append(x)
        else: G.append((k, [x]))
    if len(G) < 2 or len(t) < 150: return t
    if not tete and len(G) > 2 and len(G[0][1]) == 1 and len(G[0][1][0]) < 220: tete = G.pop(0)[1]          # la première phrase répond : elle reste devant
    return ("%s\n\n" % " ".join(tete) if tete else "") + "\n".join("- **%s** : %s" % (" et ".join(k), " ".join(L)) for k, L in G)

# ---------------------------------------------------------------- aérer ce qui a été rendu en bloc
SUITE = re.compile(r"^(?:ensuite|puis|enfin|en revanche|par contre|cependant|toutefois|d'un autre cote|de plus|en plus|par exemple|concretement|attention|pour (?:finir|commencer|aller)|cote \w+|autre \w+|si tu|en pratique|resultat|bref)\b")
ORDRE = re.compile(r"^(?:d'abord|premierement|pour commencer|commence|ensuite|deuxiemement|puis|apres (?:ca|cela)|troisiemement|enfin|pour finir|termine)\b,?")
def _phrases(l): return [x for x in re.split(r"(?<=[.!?…])\s+(?=[A-ZÀ-Ý«\"*\[])", l.strip()) if x]
def _ligne(l, etapes):
    """Une ligne trop longue, rendue en plusieurs ; la même sinon."""
    N = re.split(r"\s*(?<![\w.,/:])\(?([1-9])[.)] (?=[A-ZÀ-Ý*])", l)
    if len(N) > 5 and [int(x) for x in N[1::2]] == list(range(1, len(N[1::2]) + 1)): return ([N[0].strip(), ""] if N[0].strip() else []) + ["%s. %s" % (a, b.strip().rstrip(";")) for a, b in zip(N[1::2], N[2::2])]
    if l.count(" • ") > 1: a = [x.strip() for x in l.split("•")]; return ([a[0], ""] if a[0] else []) + ["- " + x for x in a[1:] if x]
    P = _phrases(l)
    if etapes and len(P) > 2 and sum(bool(ORDRE.match(plat(x))) for x in P) > 2:
        R, n, vu = [], 0, False
        for x in P:
            m = ORDRE.match(plat(x))
            if m: n += 1; vu = True; y = x[m.end():].strip() if re.match(r"(?:d'abord|premierement|deuxiemement|troisiemement|ensuite|puis|enfin|pour (?:commencer|finir)|apres (?:ca|cela))", plat(x)) else x; R.append("%d. %s" % (n, y[:1].upper() + y[1:]))
            elif vu: R[-1] += " " + x
            else: R.append(x)
        return ([R[0], ""] + R[1:]) if not re.match(r"\d\. ", R[0]) else R
    if len(l) < 420 or len(P) < 4: return [l]
    R, b = [], []
    for i, x in enumerate(P):
        if b and (len(b) > 2 or len(" ".join(b)) > 300 or i == 1 and len(P[0]) < 170 or SUITE.match(plat(x)) and len(" ".join(b)) > 90): R += [" ".join(b), ""]; b = []
        b.append(x)
    return R + [" ".join(b)]
def embellir(r, texte=""):
    """Aère la réponse sans changer un mot. Un programme, un tableau, une liste ou un texte écrit pour quelqu'un d'autre restent tels quels."""
    r = re.sub(r"^\s*\**(?:Forme|Choix|Réponse|Avis|Conclusion)\s?:\**\s*", "", r or "")                   # le nom de la consigne, recopié par un petit modèle
    r = re.sub(r"(?m)^(\s*)[-*•] [-*•] (?=\S)", r"\1- ", r)          # « - - Un point »
    if not r or len(r) < 200 or CONTRE.search(plat(texte)): return r
    e = forme(texte) in ("etapes", "panne"); R = []
    for i, b in enumerate(re.split(r"(```.*?(?:```|$))", r, flags=re.S)):
        if i % 2: R.append(b); continue
        L = []
        for l in b.split("\n"):
            if not l.strip() or re.match(r"\s*(?:[-*•>#|]|\d+[.)] )", l) or re.search(r"\]\(https?:", l): L.append(l)
            else: L += _ligne(l, e)
        t = "\n".join(L); E = [x for x in t.split("\n") if x.strip()]
        if len(E) > 1 and all(re.match(r"[A-ZÀ-Ý][^:.!?*|]{1,38} ?: \S", x) for x in E): t = "\n".join(re.sub(r"^([^:]+?) ?: ", r"- **\1** : ", x) if x.strip() else x for x in t.split("\n"))          # « Prix : … / Poids : … » : des points
        R.append(t)
    return re.sub(r"\n{3,}", "\n\n", "".join(R)).strip()
