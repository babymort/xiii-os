# OS XIII — GUSTAVE et le monde extérieur : il a Internet, par la connexion de ce PC, il le sait et il s'en sert.
#   repondre(d, texte)       la météo, et « tu as accès à Internet ? » : des réponses exactes, avant tout modèle. None si la question est autre
#   a_cherche(r)             vrai si une réponse dit « je n'ai pas accès », « je ne peux pas chercher » : c'est faux, il faut chercher
#   secourir(d, texte, r)    cherche à la place de cette réponse, et répond avec ses sources. None si le web est coupé ou muet
# Météo : Open-Meteo (données libres, sans compte ni clé). Ville : celle de la phrase, sinon celle que la personne a dite, sinon celle de sa connexion, annoncée comme telle.
# Application développée par Matthieu Lamotte.
import datetime, json, re, socket, urllib.parse, urllib.request
from .francais import plat

UA = {"User-Agent": "OS-XIII/1.0 (assistant local)"}
def _lire(u, delai=10):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=delai) as r: return json.load(r)
def en_ligne():
    """Ce PC est-il relié à Internet, là, maintenant ? Deux adresses connues, une seconde et demie au plus chacune."""
    for a in (("1.1.1.1", 443), ("8.8.8.8", 443)):
        try: socket.create_connection(a, 1.5).close(); return True
        except OSError: pass
    return False

# ---------------------------------------------------------------- la météo
METEO = re.compile(r"\bmeteo\b|\bquel(?:le)?s? temps\b(?! (?:de (?:pose|cuisson|trajet|montage|rendu)|ca|cela|il (?:faut|me|te|reste)|faut|dure|prend|met|passe|verbal))|\b(?:le )?temps (?:qu'il )?(?:va|fait|fera|ferait)[- ]?t?[- ']{0,2}(?:il|dehors|aujourd|demain|ce|cet|pour|a)\b"
                   r"|\b(?:il|ca) (?:va |risque de |devrait )?(?:pleuvoir|pleut|pleuvra|neiger|neige|neigera|geler|gele)\b|\bva[- ]?t?[- ']{0,2}il (?:pleuvoir|neiger|faire (?:beau|chaud|froid|gris|moche))\b|\bpleut[- ]il\b"
                   r"|\b(?:il|ca) (?:fait|fera|va faire) (?:beau|chaud|froid|quelle temperature|quel temps)\b|\bil (?:fait|fera|va faire) combien(?= (?:dehors|aujourd|demain|ce |cet|a |en ce)|\W*$)|\bfait[- ]il (?:beau|chaud|froid)\b|\b(?:besoin d'|prendre |prends )(?:un |mon |le )?parapluie\b|\btemperature (?:dehors|exterieure|actuelle|demain|aujourd)|\bcombien (?:fait[- ]il |il fait )?dehors\b")
PASMETEO = re.compile(r"\b(?:ecri[srt]|redige|traduis|corrige|scenario|roman|poeme|chanson|chaud (?:au|a la|aux) |processeur|pc|carte graphique|hier|filmer|tourner|etalonn\w+|explique|pourquoi|comment|je fais quoi|on fait quoi|que faire|quoi faire|fichiers?|dossiers?|tous les|toutes les|chaque|du (?:lundi|mardi|mercredi|jeudi|vendredi) au|par jour|heures?|euros?)\b|\b\d{1,2} ?h\b|\b\d{1,2} ?h ?\d\d")
CIEL = {0: "ciel dégagé", 1: "plutôt dégagé", 2: "partiellement nuageux", 3: "couvert", 45: "brouillard", 48: "brouillard givrant", 51: "bruine légère", 53: "bruine", 55: "forte bruine", 56: "bruine verglaçante", 57: "bruine verglaçante", 61: "pluie faible", 63: "pluie", 65: "forte pluie", 66: "pluie verglaçante", 67: "pluie verglaçante",
        71: "neige faible", 73: "neige", 75: "forte neige", 77: "neige en grains", 80: "averses légères", 81: "averses", 82: "fortes averses", 85: "averses de neige", 86: "fortes averses de neige", 95: "orages", 96: "orages avec grêle", 99: "orages avec grêle"}
JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
def demande_meteo(texte):
    p = plat(texte); return len(p.split()) < 18 and bool(METEO.search(p)) and not PASMETEO.search(p)
VILLE = re.compile(r"(?:\b[àÀ]|\ba|\bsur|\bvers|\bpour|\ben|\bau|\baux)\s+((?:(?:la|le|les|saint|sainte|st|ste)[- ])?[A-ZÀ-Ý][\w'’À-ÿ-]+(?:[- ](?:(?:de|du|des|la|le|les|sur|sous|en|lès|et|d'|l')[- ]?)*[A-ZÀ-Ý][\w'’À-ÿ-]+)*)")
PASVILLE = {"gustave", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche", "demain", "internet", "noel", "aujourd'hui", "aujourd", "quel", "quelle"}
def ville_dite(texte):
    m = VILLE.search(texte); v = m and m.group(1).strip()
    if v and plat(v) not in PASVILLE: return v
    m = re.search(r"\b(?:a|sur|vers) ((?!quelle?\b|partir|cause|peu|midi|minuit|plus|moins|la maison|cette|ce\b|ton|mon)[a-z][a-z'-]{2,}(?:[ -](?:sur|sous|en|les|de|la|le)[ -][a-z-]+)?)\s*(?:aujourd'hui|demain|ce (?:soir|matin|week-?end)|cet apres-?midi|cette (?:nuit|semaine)|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)?\W*$", plat(texte))          # « il fait quoi à lyon demain »
    return m.group(1) if m and m.group(1) not in PASVILLE else ""
def _lieu(nom):
    d = _lire("https://geocoding-api.open-meteo.com/v1/search?" + urllib.parse.urlencode({"name": nom, "count": 5, "language": "fr", "format": "json"})).get("results") or []
    if not d: return None
    x = max(d, key=lambda y: ((y.get("country_code") == "FR") * 1.5 + 1) * (y.get("population") or 1)); return {"nom": x["name"], "lat": x["latitude"], "lon": x["longitude"], "pays": x.get("country", "")}
def _ici():
    """(lieu, comment on le sait). Sans rien savoir, la ville que donne la connexion : l'adresse Internet de la box, rien d'autre, est envoyée."""
    from . import config, gustave as G
    l = G.reglage().get("ville")
    if isinstance(l, dict) and l.get("lat"): return l, "dite"
    c = config.charger()
    if c.get("meteo_ville") and (c["meteo_ville"], round(c.get("meteo_lat", 0), 2)) != ("Paris", 48.86): return {"nom": c["meteo_ville"], "lat": c["meteo_lat"], "lon": c["meteo_lon"]}, "dite"
    for u, v, a, o in (("https://get.geojs.io/v1/ip/geo.json", "city", "latitude", "longitude"), ("https://ipapi.co/json/", "city", "latitude", "longitude")):
        try:
            d = _lire(u, 6)
            if d.get(v) and d.get(a): return {"nom": d[v], "lat": float(d[a]), "lon": float(d[o])}, "devinee"
        except (OSError, ValueError): pass
    return None, ""
def retenir_ville(nom):
    from . import gustave as G
    l = _lieu(nom)
    if l: G.regler(ville=l)
    return l
def _quand(texte):
    """Combien de jours d'ici ; -1 : la semaine, ou le week-end."""
    p = plat(texte); j = datetime.date.today().weekday()
    if re.search(r"\b(?:cette semaine|la semaine|prochains jours|semaine prochaine)\b", p): return list(range(0, 7))
    if re.search(r"\bweek-? ?end\b", p): s = (5 - j) % 7; return [0] if j == 6 else [s, s + 1]
    if "apres-demain" in p or "apres demain" in p: return [2]
    if re.search(r"\bdemain\b", p): return [1]
    for i, n in enumerate(JOURS):
        if re.search(r"\b%s\b" % n, p): return [(i - j) % 7]
    return [0]
def meteo(texte):
    """La réponse, ou lève OSError. Des phrases, pas un tableau."""
    v = ville_dite(texte); l, su = (_lieu(v), "phrase") if v else _ici()
    if not l: return "Je ne trouve pas « %s ». Vérifie son nom, ou donne-moi la ville la plus proche." % v if v else "Dis-moi dans quelle ville tu es, et je te donne la météo. Je m'en souviendrai."
    d = _lire("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode({"latitude": l["lat"], "longitude": l["lon"], "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m,precipitation", "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max,sunrise,sunset", "timezone": "auto", "forecast_days": 9}))
    D, c, R = d["daily"], d["current"], []; Q = _quand(texte); r = lambda x: "%d" % round(x)
    def jour(i):
        n = "Aujourd'hui" if i == 0 else "Demain" if i == 1 else JOURS[datetime.date.fromisoformat(D["time"][i]).weekday()].capitalize(); pl = D["precipitation_probability_max"][i] or 0; v = D["wind_speed_10m_max"][i] or 0
        return "%s : %s, de %s à %s °C%s%s." % (n, CIEL.get(D["weather_code"][i], "temps variable"), r(D["temperature_2m_min"][i]), r(D["temperature_2m_max"][i]), ", %d %% de risque de pluie" % pl if pl >= 10 else "", ", vent jusqu'à %s km/h" % r(v) if v >= 35 else "")
    if Q == [0]:
        x, y = c["temperature_2m"], c.get("apparent_temperature", c["temperature_2m"]); R.append("À %s, il fait %s °C en ce moment%s, %s." % (l["nom"], r(x), ", ressenti %s" % r(y) if abs(x - y) >= 3 else "", CIEL.get(c.get("weather_code"), "temps variable"))); R.append(jour(0)); R.append("Coucher du soleil à %s." % D["sunset"][0][-5:].replace(":", " h "))
    else: R.append("À %s." % l["nom"]); R += [jour(i) for i in Q if i < len(D["time"])]
    p = plat(texte)
    if re.search(r"parapluie|pleu", p) and len(Q) == 1: k = max(D["precipitation_probability_max"][Q[0]] or 0, 40 if D["weather_code"][Q[0]] >= 51 else 0); R.insert(0, "Oui, prévois un parapluie." if k >= 50 else "Peut-être : garde un parapluie pas loin." if k >= 25 else "Non, pas de pluie prévue.")
    if su == "devinee": R.append("J'ai pris la ville de ta connexion. Si tu es ailleurs, dis « j'habite à… » et je m'en souviendrai.")
    return ("\n" if len(Q) > 1 else " ").join(R)

# ---------------------------------------------------------------- « tu as Internet ? »
ACCES = re.compile(r"\b(?:tu (?:n'?\s?)?(?:as|es|peux|sais|vas)|as[- ]tu|t'as|t'es|peux[- ]tu|es[- ]tu|sais[- ]tu)\b.{0,30}\b(?:acces a |connecte\w* a |relie\w* a |aller sur |vas sur |chercher sur |recherches? sur |naviguer sur |consulter |sur )?(?:l')?(?:internet|le web|le net|ligne)\b")
HABITE = re.compile(r"^\W*(?:gustave\W+)?(?:non\W+|en fait\W+)?(?:j'habite|je vis|je suis|on est|je me trouve) (?:maintenant |plutot |plutôt )?(?:a|à|sur|vers|pres de|près de) ([A-Za-zÀ-ÿ][\w'’À-ÿ -]{2,40}?)\W*$", re.I)
def _suite(d, texte):
    """« Et samedi ? », « et à Marseille ? », « je prends un parapluie ? » après la météo : la question entière, ou ''."""
    v = getattr(d, "meteo", None); n = sum(m["role"] == "user" for m in d.messages)
    if not v or n - v[0] > 2 or len(texte) > 90: return ""
    p = plat(texte); w = ville_dite(texte) or (re.search(r"^\W*(?:ok |mais |alors )*et (?:a|à|sur|pour) ([A-ZÀ-Ý][\w'’À-ÿ -]{2,40}?)\W*$", texte, re.I) or [0, ""])[1]; j = re.search(r"\b(?:demain|apres[- ]demain|aujourd'hui|ce soir|week-? ?end|semaine|%s)\b" % "|".join(JOURS), p); w = "" if j and w and plat(w) in p[j.start():j.end()] else w
    if not (re.match(r"\W*(?:ok |mais |alors |bon )*et\b", p) and (j or w) or re.search(r"\bparapluie|\bk-?way|\bveste|\bmanteau|\bpleu", p)): return ""
    return "météo %s%s%s" % (j.group() if j else v[2], " parapluie" if "parapluie" in p else "", " à " + (w or v[1]) if w or v[1] else "")
def repondre(d, texte):
    from . import recherche as R
    p = plat(texte); web = R.mode() != "non"
    m = HABITE.match(texte); avant = next((x["content"] for x in reversed(d.messages[:-1]) if x["role"] == "assistant" and x.get("content")), "")
    if m and ("ville" in avant or re.match(r"^\W*(?:non\W+|en fait\W+)?(?:j'habite|je vis)\b", p)):
        try: l = retenir_ville(m.group(1)) if web else None
        except (OSError, ValueError): l = None
        if l and "ville" in avant and re.search(r"meteo|connexion", plat(avant)): return "C'est noté. " + _dire(d, "météo")
        if l: return None                                              # la mémoire et le modèle répondent ; la météo, elle, sait où
    if re.match(r"\W*(?:\w+ ){0,2}(?:il (?:fait|a fait) (?:\w+ )?(?:beau|bon|froid|chaud|moche|gris|humide|un temps)|il (?:pleut|neige|pleuvait))\b", p) and "?" not in texte or re.search(r"euro|€|\bprix\b|\bcout", p): return None          # il raconte, ou il compte
    texte = _suite(d, texte) or texte
    if demande_meteo(texte): return _dire(d, texte) if web else "Internet est coupé dans mes réglages, donc pas de météo. Tu peux le rouvrir : Réglages, Mémoire et savoir, Internet."
    if len(p.split()) < 16 and ACCES.search(p) and not re.search(r"\b(?:cherche|trouve|regarde|ouvre|prix|combien)\b(?! sur)", p):
        if not web: return "J'y ai accès, mais tu m'as demandé de ne pas m'en servir. Pour le rouvrir : Réglages, Mémoire et savoir, Internet."
        return "Oui, par la connexion de ce PC. Je cherche sur le web, je lis les pages et je te donne mes sources : actualité, prix, horaires, météo. Demande-moi quelque chose." if en_ligne() else "D'habitude oui, par la connexion de ce PC, mais là il n'est pas relié à Internet. Vérifie le câble ou le Wi-Fi."
    return None
def _dire(d, texte):
    d.ecran.etat("Regarde la météo")
    try: r = meteo(texte)
    except (OSError, ValueError, KeyError, IndexError): return "Le service météo ne répond pas en ce moment. Réessaie dans une minute." if en_ligne() else "Ce PC n'est pas relié à Internet, je ne peux pas voir la météo."
    m = re.search(r"\bÀ ([^,.\n]{2,40})[,.]", r); j = re.search(r"\b(?:demain|apres[- ]demain|week-? ?end|semaine|%s)\b" % "|".join(JOURS), plat(texte)); d.meteo = (sum(x["role"] == "user" for x in d.messages), m.group(1) if m else ville_dite(texte) or "", j.group() if j else "aujourd'hui")
    d.ecran.outil("Météo, d'après Open-Meteo"); return r

# ---------------------------------------------------------------- « je n'ai pas accès » : si
SANS = re.compile(r"\bje n'ai (?:pas|aucun) (?:d')?acces (?:a |aux |en |direct)|\bje (?:ne |n')?(?:peux|sais|suis|dispose|puis)(?: \w+)? pas\b.{0,50}\b(?:internet|web|en ligne|temps reel|sites?|actualites?|meteo|navigateur|google)\b|\b(?:pas|sans) (?:de )?(?:connexion|acces) (?:a )?internet\b|\bmes (?:connaissances|donnees|informations) (?:s'arretent|sont limitees|datent|ne sont pas a jour)|\bje tourne (?:uniquement|seulement) sur\b|\b(?:consulte[rz]?|verifie[rz]?|regarde[rz]?) (?:directement )?(?:un |le |les |des )?(?:sites?|applis?|service) (?:de |officiels?|specialise|meteo|d'actualite)")
def a_cherche(r): return bool(r) and bool(SANS.search(plat(r)))
QUESTION = re.compile(r"\?|^\W*(?:qui|que|quoi|quel\w*|quand|ou|combien|comment|pourquoi|est-ce|c'est|donne|dis|cherche|trouve|regarde|verifie|montre|il y a|y a)\b")
def secourir(d, texte, r):
    from . import recherche as R
    if R.mode() == "non" or not a_cherche(r) or not any(o[0] == "chercher_web" for o in d.outils): return None
    p = plat(texte)
    if not QUESTION.search(p) or R.A_MOI.search(p) and not re.search(r"\b(?:prix|actu|horaire|resultat)", p): return "Si, j'ai Internet : je passe par la connexion de ce PC. Dis-moi ce que tu veux savoir, et je cherche."
    d.ecran.etat("Cherche sur Internet"); L = R.enquete(texte, 7000 if not d.petit() else 2800)
    if d.arret.is_set() or not L: return None if d.arret.is_set() else "J'ai cherché sur Internet, sans rien trouver de sûr. Redemande-le avec d'autres mots." if en_ligne() else "Ce PC n'est pas relié à Internet en ce moment, je ne peux pas chercher."
    d.ecran.outil("Cherché sur Internet"); R.derniere = L; R.VUES.update(x["url"] for x in L)
    return R.repondre(texte, lambda c, t, n: d.appeler([{"role": "system", "content": c}, {"role": "user", "content": t}], None, True, True, max_tokens=n).get("content") or "", S=L)[0]
