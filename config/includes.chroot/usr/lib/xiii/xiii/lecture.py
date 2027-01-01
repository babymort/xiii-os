# OS XIII — ce qui se dit à voix haute. Un texte écrit pour l'œil devient un texte pour l'oreille : les nombres en toutes lettres, les heures, les dates, les unités, les mots anglais comme on les prononce ici.
#   a_dire(texte)     le texte à lire, sans mise en forme, sans code, sans adresses et sans sources
#   morceaux(texte)   [(langue, texte)] : une phrase dans une autre langue garde sa langue, pour les voix qui la parlent
# Des règles, aucun modèle : le même résultat à chaque fois, tout de suite, même sur un vieux PC. Application développée par Matthieu Lamotte.
import re
from .francais import plat

UN = "zéro un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize dix-sept dix-huit dix-neuf".split(); DIX = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante", 8: "quatre-vingt"}
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
def _cent(n):
    if n < 20: return UN[n]
    if n < 100:
        d, u = divmod(n, 10)
        if d in (7, 9): d, u = d - 1, u + 10
        if d == 8: return "quatre-vingts" if not u else "quatre-vingt-" + UN[u]
        return DIX[d] if not u else DIX[d] + (" et " if u in (1, 11) else "-") + UN[u]
    c, r = divmod(n, 100); t = "cent" if c == 1 else UN[c] + (" cent" if r else " cents"); return t + (" " + _cent(r) if r else "")
def entier(n):
    if n < 0: return "moins " + entier(-n)
    if n < 1000: return _cent(n)
    if n < 1_000_000:
        m, r = divmod(n, 1000); t = "mille" if m == 1 else re.sub(r"(cent|vingt)s$", r"\1", _cent(m)) + " mille"; return t + (" " + _cent(r) if r else "")
    for v, nom in ((10 ** 12, "billion"), (10 ** 9, "milliard"), (10 ** 6, "million")):
        if n >= v: m, r = divmod(n, v); return "%s %s%s" % (entier(m), nom, "s" * (m > 1)) + (" " + entier(r) if r else "")
def nombre(t):
    """« 1 234,5 » en toutes lettres."""
    t = re.sub(r"[\s  ]", "", t).replace("−", "-"); a, _s, b = t.replace(".", ",").partition(","); e = entier(int(a)) if len(a.lstrip("-")) < 16 else " ".join(UN[int(c)] for c in a if c.isdigit())
    if a.startswith("-") and int(a) == 0: e = "moins zéro"
    if not b: return e
    z = len(b) - len(b.lstrip("0")); return e + " virgule " + " ".join(["zéro"] * z + ([entier(int(b))] if b.strip("0") and len(b) - z < 4 else [UN[int(c)] for c in b[z:]]))
def _feminin(t): return re.sub(r"\bun$", "une", t)

# unité : (au singulier, au pluriel, féminin)
U = {"€": "euro", "$": "dollar", "£": ("livre", 1), "%": "pour cent", "‰": "pour mille", "°C": "degré", "°F": "degré fahrenheit", "°": "degré", "km/h": "kilomètre-heure", "m/s": "mètre par seconde", "Mo/s": "méga-octet par seconde", "Go/s": "giga-octet par seconde", "Mbit/s": "mégabit par seconde", "Gbit/s": "gigabit par seconde", "Mb/s": "mégabit par seconde",
     "To": "téra-octet", "Go": "giga", "Mo": "méga", "Ko": "kilo-octet", "GHz": "gigahertz", "MHz": "mégahertz", "kHz": "kilohertz", "Hz": "hertz", "kWh": "kilowattheure", "kW": "kilowatt", "W": "watt", "V": "volt", "mA": "milliampère", "mAh": "milliampèreheure", "Ah": "ampèreheure", "A": "ampère", "dB": "décibel", "lux": "lux", "lm": "lumen", "K": "kelvin",
     "km": "kilomètre", "cm": "centimètre", "mm": "millimètre", "m²": "mètre carré", "m³": "mètre cube", "m": "mètre", "kg": "kilo", "mg": "milligramme", "g": "gramme", "L": "litre", "l": "litre", "cl": "centilitre", "ml": "millilitre", "ms": "milliseconde", "fps": "images par seconde", "i/s": "images par seconde", "px": "pixel", "min": ("minute", 1), "s": ("seconde", 1), "j": "jour", "Md€": "milliard d'euros", "M€": "million d'euros", "k€": "mille euros"}
SANS_S = {"pour cent", "pour mille", "gigahertz", "mégahertz", "kilohertz", "hertz", "lux", "images par seconde", "mille euros"}
def _pluriel(m): t, _e, r = m.partition(" "); return t + ("" if t.endswith(("s", "x", "z")) else "s") + (" " + (r + "s" if r in ("carré", "cube") else r) if r else "")
def _unite(q, u):
    x = U[u]; nom, fem = x if isinstance(x, tuple) else (x, 0); v = abs(float(re.sub(r"[\s  ]", "", q).replace(",", ".").replace("−", "-"))); n = nombre(q)
    if nom == "méga" or nom == "giga": nom += "s" if v >= 2 else ""
    elif nom not in SANS_S and v >= 2: nom = "-heure".join(_pluriel(y) if y else "" for y in nom.split("-heure")) if "-heure" in nom else _pluriel(nom)
    if v >= 1e6 and v % 1e6 == 0 and nom[0] not in "aeiouéh" and nom not in SANS_S: nom = "de " + nom
    elif v >= 1e6 and v % 1e6 == 0 and nom not in SANS_S: nom = "d'" + nom
    return (_feminin(n) if fem else n) + " " + nom
N = r"[-−]?\d{1,3}(?:[   ]\d{3})+(?:,\d+)?|[-−]?\d+(?:[.,]\d+)?"
_U = "|".join(re.escape(u) for u in sorted(U, key=len, reverse=True))
ROMAIN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
def _romain(t): return sum(-ROMAIN[a] if ROMAIN[a] < ROMAIN.get(b, 0) else ROMAIN[a] for a, b in zip(t, t[1:] + " "))
def ordinal(n):
    if n == 1: return "premier"
    t = entier(n); t = {"cinq": "cinqu", "neuf": "neuv"}.get(t, t); t = re.sub(r"cinq$", "cinqu", re.sub(r"neuf$", "neuv", t)); return re.sub(r"(?:e|s)$", "", t) + "ième"
def _heure(h, m=None): h, m = int(h), int(m or 0); return "%s heure%s" % (_feminin(_cent(h)), "s" * (h > 1)) + (" " + _feminin(_cent(m)) if m else "")
def _date(j, m, a=None): return "%s %s" % ("premier" if int(j) == 1 else entier(int(j)), MOIS[int(m) - 1]) + (" " + entier(int(a) + (2000 if len(a) == 2 else 0)) if a else "")
def nombres(t):
    R = lambda m, f, x: re.sub(m, f, x)
    t = R(r"(\b(?:le|du|au|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|jusqu'au|dès le)\s)?\b(\d{1,2})/(\d{1,2})(?:/(\d{4}|\d\d))?\b(?!/)", lambda m: (m[1] or "") + _date(m[2], m[3], m[4]) if (m[1] or m[4]) and 0 < int(m[2]) < 32 and 0 < int(m[3]) < 13 else m[0], t)
    t = R(r"(?<![\d/])(\d{1,2})\s?/\s?([2-9]|10)\b(?!/)", lambda m: "%s %s%s" % (entier(int(m[1])), {2: "demi", 3: "tiers", 4: "quart"}.get(int(m[2]), ordinal(int(m[2]))), "s" * (int(m[1]) > 1 and m[2] != "3")), t)
    t = R(r"\b(\d{4})-(\d\d)-(\d\d)\b", lambda m: _date(m[3], m[2], m[1]) if 0 < int(m[2]) < 13 else m[0], t)
    t = R(r"\b([01]?\d|2[0-4])\s?(?:h|H|:)\s?([0-5]\d)(?::[0-5]\d)?\b(?!\s?%)", lambda m: _heure(m[1], m[2]), t); t = R(r"\b(\d{1,3})\s?h\b", lambda m: _heure(m[1]), t)
    t = R(r"(?<![\d.,])0[1-9](?:[ .-]?\d\d){4}\b", lambda m: ", ".join(("zéro " if x[0] == "0" else "") + (UN[int(x[1])] if x[0] == "0" else entier(int(x))) for x in re.findall(r"\d\d", m[0])), t)
    t = R(r"\b([IVX]{2,}|[VX])(?:e|ᵉ|ème)\b", lambda m: ordinal(_romain(m[1])), t); t = R(r"\b1(?:er)\b", "premier", t); t = R(r"\b1(?:re|ère)\b", "première", t); t = R(r"\b(\d{1,4})(?:e|ᵉ|ème|nd)\b", lambda m: ordinal(int(m[1])), t)
    t = R(r"\b(Louis|Henri|François|Charles|Napoléon|Philippe|Jean|Pie|Benoît|Léon|chapitre|tome|partie|acte|saison|épisode|Rocky|Star Wars)\s([IVX]+)\b", lambda m: m[1] + " " + ("premier" if m[2] == "I" and m[1][0].isupper() else entier(_romain(m[2]))), t)
    t = R(r"\bv(\d+)((?:\.\d+)+)\b", lambda m: "version " + " point ".join(entier(int(x)) for x in (m[1] + m[2]).split(".")), t); t = R(r"\b\d+(?:\.\d+){2,}\b", lambda m: " point ".join(entier(int(x)) for x in m[0].split(".")), t)
    t = R(r"(\d)\s?[x×]\s?(?=\d)", r"\1 par ", t); t = R(r"(\d)\s?[–—-]\s?(?=\d)", r"\1 à ", t); t = R(r"(\d)\s?/\s?(\d+)\b", r"\1 sur \2", t)
    t = R(r"(%s)\s?(%s)(?![\w²³/])" % (N, _U), lambda m: _unite(m[1], m[2]), t); t = R(r"([$£€])\s?(%s)" % N, lambda m: _unite(m[2], m[1]), t)
    t = R(r"(?<=\s)\+(?=\s?\d)", "plus ", " " + t)[1:]; t = R(r"\s=\s", " égale ", t); t = R(r"\s\+\s", " plus ", t); t = R(r"≈|~(?=\d)", "environ ", t); t = R(r"\s?→\s?", ", ", t); t = R(r"≥\s?", "au moins ", t); t = R(r"≤\s?", "au plus ", t)
    t = R(r"\b(\d+)([A-Za-z]+\d*)\b", r"\1 \2", t); t = R(r"(?<=[A-Za-z])(?=\d)", " ", t)
    return R(r"(?<![\w,.])(?:%s)(?!\w)|\d+" % N, lambda m: nombre(m[0]) if not re.fullmatch(r"0\d+", m[0]) else " ".join(UN[int(c)] for c in m[0]), t)

# Les mots anglais du plateau et de l'informatique, écrits comme on les dit ici : une voix française lirait « workflow » lettre à lettre.
MOTS = {"workflow": "ouorkflo", "github": "guite-hub", "google": "gougueule", "youtube": "youtoube", "gmail": "djimèle", "whatsapp": "ouatsappe", "facebook": "féïcebouc", "windows": "ouindoze", "bluetooth": "bloutouce", "wifi": "ouifi", "wi-fi": "ouifi", "streaming": "strimingue", "stream": "strime", "live": "laïve", "brief": "brife", "timecode": "taïmecode", "timeline": "taïmelaïne", "frame": "fréïme", "frames": "fréïmes",
        "rushes": "reuches", "rush": "reuche", "making-of": "mékingue ofe", "voice-over": "voïce oveur", "feedback": "fidebac", "deadline": "dèdelaïne", "mail": "mèle", "mails": "mèles", "email": "imèle", "e-mail": "imèle", "download": "daounelode", "upload": "eupelode", "update": "eupedète", "software": "softouère", "hardware": "hardouère", "framework": "fréïmeouorque", "backup": "baqueupe", "cloud": "claoude", "browser": "braozeur",
        "raspberry": "rasebéri", "pi": "pi", "arduino": "ardouino", "chatgpt": "tchatte djipiti", "gpt": "djipiti", "openai": "opène éaï", "claude": "claude", "gemini": "djéminaï", "copilot": "copilote", "perplexity": "pèrplexiti", "netflix": "nètflixe", "premiere": "première", "after effects": "afteur ifèktse", "photoshop": "fotochope", "lightroom": "laïteroume", "davinci resolve": "davinetchi rizolve", "resolve": "rizolve", "blackmagic": "blacmagique", "sony": "soni",
        "gameplay": "guéïmeplé", "gamer": "guéïmeur", "game": "guéïme", "the binding of isaac": "ze baïndingue ofe aïzaque", "open source": "opène source", "smartphone": "smartefone", "team": "time", "meeting": "mitingue", "planning": "planingue", "casting": "castingue", "shooting": "choutingue", "travelling": "travelingue", "steadicam": "stédicame", "gimbal": "guimebale", "clap": "clape", "green screen": "grine scrine", "storyboard": "storiborde", "teaser": "tizeur", "trailer": "trèleur",
        "thread": "srède", "python": "pitone", "javascript": "djavascripte", "json": "djizonne", "html": "achetéèmelle", "css": "céèsse èsse", "api": "a pé i", "usb": "u èsse bé", "ssd": "èsse èsse dé", "gpu": "jé pé u", "cpu": "cé pé u", "ram": "rame", "led": "lède", "hdmi": "achedéèmi", "sdi": "èsse dé i", "ndi": "ène dé i", "pdf": "pé dé èfe", "url": "u èrre elle", "qr code": "cu èrre code"}
_MOTS = re.compile(r"(?<![\w-])(%s)(?![\w-])" % "|".join(re.escape(m) for m in sorted(MOTS, key=len, reverse=True)), re.I)
ABREGES = [(r"\bM\.\s(?=[A-ZÉ])", "monsieur "), (r"\bMme\b\.?", "madame"), (r"\bMlle\b\.?", "mademoiselle"), (r"\bDr\b\.?(?=\s[A-ZÉ])", "docteur"), (r"\betc\.?(?=\W|$)", "et cétéra"), (r"\bcf\.", "voir"), (r"\bp\.\s?ex\.", "par exemple"), (r"\bex\.\s?:", "exemple :"), (r"\bn°\s?", "numéro "), (r"\bvs\b\.?", "contre"), (r"\benv\.", "environ"), (r"\bmax\.", "au plus"), (r"\bmin\.(?=\s)", "au moins"), (r"\bRDV\b", "rendez-vous"), (r"\bSt\b(?=[- ][A-Z])", "saint"), (r"&", " et "), (r"@", " arobase "), (r"\bN\.?B\.?\s?:", "à noter :")]

# ---------------------------------------------------------------- ce qui ne se lit pas
SOURCES = re.compile(r"(?:^|\n|(?<=[.!?])[ \t]+(?=sources?\s*:))[ \t]*(?:#{1,6}\s*|\*\*|__)?(?:sources?|références?|liens?|pour aller plus loin|bibliographie)(?:\s+(?:consultées?|utilisées?|utiles))?(?:\*\*|__)?\s*:?\s*(?:\*\*)?\s*(?:\n(?:[ \t]*(?:[-*•]|\d+[.)]|\[|https?:|<).*(?:\n|$)|[ \t]*\n)*|(?=\[|https?:|<).*(?:\n|$))", re.I)
def propre(t):
    t = str(t); t = SOURCES.sub("\n", t); t = re.sub(r"^\s*(?:sources?|d'après|via)\s*:\s*\S.*$", "", t, flags=re.I | re.M)
    t = re.sub(r"```.*?(?:```|$)", " Le programme est à l'écran. ", t, flags=re.S); t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)
    t = re.sub(r"\s*\((?:source|sources|voir|via|d'après)\s*:?\s*[^()]*(?:\([^()]*\)[^()]*)*\)", "", t, flags=re.I); t = re.sub(r"\s*\(\s*(?:\[[^\]]+\]\([^)]+\)[\s,;]*)+\)", "", t)          # « (source : …) » et les parenthèses qui ne tiennent que des liens
    t = re.sub(r"\s*\[\^?\d+(?:\s*[,-]\s*\d+)*\](?:\([^)]*\))?", "", t); t = re.sub(r"[¹²³⁴⁵⁶⁷⁸⁹⁰]+(?=[\s.,;:]|$)", lambda m: m[0] if m[0] in "²³" else "", t); t = re.sub(r"【[^】]*】", "", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t); t = re.sub(r"<?https?://\S+>?|\bwww\.\S+", " le lien à l'écran ", t)
    if re.search(r"^\s*\|.*\|\s*$", t, flags=re.M): t = re.sub(r"(?:^\s*\|.*\|\s*$\n?)+", "\nLe tableau est à l'écran.\n", t, flags=re.M)
    t = re.sub(r"^\s*(?:[-*_]\s*){3,}$", "", t, flags=re.M); t = re.sub(r"^\s*(?:[-*•]|\d+[.)]|#{1,6}|>)\s+", "", t, flags=re.M); t = re.sub(r"[*_`~#]+", "", t); t = re.sub(r"[\U0001F000-\U0001FAFF☀-➿⬀-⯿️‍]", "", t)
    t = re.sub(r"\s*\n+\s*", ". ", t.strip()); t = re.sub(r"([.!?:;,…])\s*\.(?=\s|$)", r"\1", re.sub(r"[ \t  ]+", " ", t)); return re.sub(r"\s+([.,])", r"\1", t).strip()

# ---------------------------------------------------------------- la langue de chaque phrase
VIDES = {"fr": "le la les un une des du de et est sont dans pour que qui pas vous je tu il elle nous avec sur ce cette mais ou où au aux plus par se en ton ta tes mon ma mes c'est ne on y a", "en": "the of and to is are was were you your that this it in for with not have has be on at by from they we he she his her will would can what which there i'm it's don't do does an as", "es": "el los las una unos y es son está con para por que no se del al como más pero su sus yo tú muy hola gracias qué lo mi", "de": "der die das und ist sind nicht ein eine ich du er sie wir mit für auf den dem zu im von es auch was wie guten danke sich", "it": "il gli lo una e è sono con per che non si del della come più ma suo io ciao grazie di questo mi", "pt": "o os as uma e é são com para por que não se do da como mais mas seu eu você obrigado em muito"}
_V = {k: set(v.split()) for k, v in VIDES.items()}
def langue(p):
    M = re.findall(r"[a-zà-ÿ']+", p.lower())
    if len(M) < 3: return "fr"
    S = {k: sum(m in v for m in M) for k, v in _V.items()}; k = max(S, key=lambda x: (S[x], x == "fr")); return k if k != "fr" and S[k] >= 2 and S[k] > 1.4 * S["fr"] and S[k] / len(M) > .22 else "fr"
def _finir(t):
    for a, b in ABREGES: t = re.sub(a, b, t)
    t = nombres(t); return re.sub(r"\s+", " ", _MOTS.sub(lambda m: MOTS[m[1].lower()], t)).strip()
def morceaux(texte):
    R = []
    for p in re.findall(r"«[^»]{12,}»|(?:(?!«[^»]{12,}»)(?:[^.!?…]|[.!?…]+(?![\s.!?…»]|$)))+(?:[.!?…]+[\s»]*|$|(?=«))", propre(texte)):
        if not re.search(r"\w", p): continue
        k = langue(p); s = p.strip() if k != "fr" else p
        if R and R[-1][0] == k: R[-1][1] += (" " if not R[-1][1].endswith(" ") else "") + s
        else: R.append([k, s])
    return [(k, _finir(t) if k == "fr" else re.sub(r"[«»]", "", t).strip()) for k, t in R if t.strip()]
def a_dire(texte): return " ".join(t for _k, t in morceaux(texte))
