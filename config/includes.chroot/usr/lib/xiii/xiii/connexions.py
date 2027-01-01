# OS XIII — « Connexions extérieures » : tout ce que GUSTAVE peut joindre, au même endroit. Les IA, les mails, l'agenda, les messageries, les réseaux, le bureau, le code, la maison, le téléphone, les PC.
#   Trois façons, de la plus sûre à la plus large : un branchement fait pour GUSTAVE (Drive, GitHub, Gustav0…), un jeton collé une fois (Home Assistant), ou le site lui-même dans le navigateur de GUSTAVE (navigateur.py).
# Chaque ligne dit ce que GUSTAVE pourra faire, et ce qu'il demandera toujours. Application développée par Matthieu Lamotte.
import json, os, re, urllib.error, urllib.request
from . import config, gustave as G, navigateur as N

# genre : (titre, [(nom, adresse, ce qu'il pourra faire)])
CATALOGUE = [("mail", "Mails et agenda", [("Gmail", "https://mail.google.com/mail/u/0/#inbox", "Lire et chercher tes mails. Envoyer demande ton accord."), ("Outlook", "https://outlook.live.com/mail/", "Lire et chercher tes mails. Envoyer demande ton accord."), ("Google Agenda", "https://calendar.google.com/calendar/u/0/r", "Lire ton agenda, préparer un rendez-vous."), ("Agenda Outlook", "https://outlook.live.com/calendar/", "Lire ton agenda, préparer un rendez-vous."), ("Proton Mail", "https://mail.proton.me/", "Lire et chercher tes mails.")]),
    ("message", "Messageries", [("WhatsApp", "https://web.whatsapp.com/", "Tu scannes le code avec ton téléphone. Lire une conversation, préparer une réponse."), ("Messenger", "https://www.messenger.com/", "Lire une conversation, préparer une réponse."), ("Telegram", "https://web.telegram.org/", "Lire une conversation, préparer une réponse."), ("Discord", "https://discord.com/channels/@me", "Lire un salon, préparer un message."), ("Slack", "https://app.slack.com/client", "Lire un canal, préparer un message."), ("Google Messages", "https://messages.google.com/web/", "Les SMS d'un téléphone Android, depuis ce PC.")]),
    ("reseau", "Réseaux sociaux et vidéo", [("YouTube", "https://studio.youtube.com/", "Voir tes chiffres, préparer une mise en ligne."), ("Instagram", "https://www.instagram.com/", "Lire, préparer une publication. Le bouton « Partager » attend ton accord."), ("TikTok", "https://www.tiktok.com/", "Lire, préparer une publication."), ("Facebook", "https://www.facebook.com/", "Lire, préparer une publication."), ("LinkedIn", "https://www.linkedin.com/feed/", "Lire, préparer une publication."), ("X", "https://x.com/home", "Lire, préparer une publication."), ("Twitch", "https://dashboard.twitch.tv/", "Voir tes chiffres, préparer un direct."), ("Vimeo", "https://vimeo.com/", "Retrouver et déposer une vidéo.")]),
    ("bureau", "Bureau et fichiers", [("Google Docs", "https://docs.google.com/document/u/0/", "Lire et préparer un document."), ("Google Sheets", "https://docs.google.com/spreadsheets/u/0/", "Lire et remplir un tableau."), ("Microsoft 365", "https://www.office.com/", "Word, Excel et PowerPoint en ligne."), ("Notion", "https://www.notion.so/", "Lire et compléter tes pages."), ("Canva", "https://www.canva.com/", "Retrouver tes créations."), ("Dropbox", "https://www.dropbox.com/home", "Retrouver un fichier."), ("WeTransfer", "https://wetransfer.com/", "Préparer un envoi.")]),
    ("code", "Sites et code", [("Netlify", "https://app.netlify.com/", "Voir tes sites et leurs mises en ligne."), ("Supabase", "https://supabase.com/dashboard", "Voir tes bases."), ("Vercel", "https://vercel.com/dashboard", "Voir tes projets."), ("Cloudflare", "https://dash.cloudflare.com/", "Voir tes domaines."), ("Hugging Face", "https://huggingface.co/", "Modèles qui demandent un compte."), ("Figma", "https://www.figma.com/files", "Retrouver une maquette.")]),
    ("iaweb", "IA sans programme officiel", [("Perplexity", "https://www.perplexity.ai/", "Poser une question avec ton compte, et rapporter la réponse."), ("Mistral", "https://chat.mistral.ai/", "Poser une question avec ton compte."), ("DeepSeek", "https://chat.deepseek.com/", "Poser une question avec ton compte."), ("Kimi", "https://www.kimi.com/", "Poser une question avec ton compte.")]),
    ("maison", "Maison", [("Google Home", "https://home.google.com/", "Voir et commander tes appareils depuis la page de Google.")])]
PAR_DOMAINE = {N.domaine(u): (n, g, d, u) for g, _t, L in CATALOGUE for n, u, d in L}

# ---------------------------------------------------------------- Home Assistant : une adresse et un jeton, gardés dans un fichier privé
def _fha(): return os.path.join(G.DOSSIER, "maison.json")
def _ha():
    try: d = json.load(open(_fha(), encoding="utf-8")); return d if d.get("url") and d.get("jeton") else {}
    except (OSError, ValueError, AttributeError): return {}
def _maison(chemin, d=None, x=None, delai=8):
    x = x or _ha()
    if not x: raise ValueError("Home Assistant n'est pas relié.")
    r = urllib.request.Request(x["url"].rstrip("/") + "/api/" + chemin, data=None if d is None else json.dumps(d).encode(), headers={"Authorization": "Bearer " + x["jeton"], "Content-Type": "application/json"})
    try: return json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=delai).read(1 << 22) or b"null")
    except urllib.error.HTTPError as e: raise ValueError("Home Assistant refuse ce jeton." if e.code in (401, 403) else "Home Assistant répond une erreur (%d)." % e.code) from e
    except (OSError, ValueError) as e: raise ValueError("Home Assistant ne répond pas à cette adresse.") from e
def relier_maison(url, jeton):
    url = str(url or "").strip().rstrip("/"); jeton = str(jeton or "").strip(); url = url if "//" in url else "http://" + url
    if not re.fullmatch(r"https?://[\w.-]+(?::\d{2,5})?", url): raise ValueError("L'adresse ressemble à http://homeassistant.local:8123")
    if not re.fullmatch(r"[\w.-]{40,400}", jeton): raise ValueError("Colle le jeton de longue durée entier (Home Assistant, ton profil, Sécurité).")
    x = {"url": url, "jeton": jeton}; x["nom"] = str((_maison("config", x=x) or {}).get("location_name") or "Maison")[:40]; config.ecrire_json(_fha(), x, 0o600, ensure_ascii=False); return x["nom"]
GENRES = {"light": "Lumière", "switch": "Prise", "cover": "Volet", "climate": "Chauffage", "media_player": "Son et télé", "lock": "Serrure", "scene": "Scène", "script": "Routine", "fan": "Ventilateur", "vacuum": "Aspirateur", "sensor": "Capteur", "binary_sensor": "Détecteur", "camera": "Caméra", "alarm_control_panel": "Alarme"}
def appareils():
    R = []
    for e in _maison("states") or []:
        g = str(e.get("entity_id", "")).split(".")[0]
        if g in GENRES: R.append({"id": e["entity_id"], "nom": str((e.get("attributes") or {}).get("friendly_name") or e["entity_id"])[:60], "genre": GENRES[g], "etat": str(e.get("state"))[:40], "unite": str((e.get("attributes") or {}).get("unit_of_measurement") or "")})
    return R
GESTES = {"allumer": "turn_on", "eteindre": "turn_off", "basculer": "toggle", "ouvrir": "open_cover", "fermer": "close_cover", "regler": "", "verrouiller": "lock"}
def o_maison(geste="etat", appareil="", valeur=""):
    """Lire ou commander la maison. Une serrure ou une alarme ne se commande pas d'ici."""
    from .francais import plat
    try: L = appareils()
    except ValueError as e: return "Erreur : %s" % e
    M = plat(appareil).split(); T = [x for x in L if all(m in plat(x["nom"] + " " + x["genre"] + " " + x["id"]) for m in M)] if M else L
    if geste == "etat": return "\n".join("%s (%s) : %s %s" % (x["nom"], x["genre"], x["etat"], x["unite"]) for x in T[:60]) or "Aucun appareil de ce nom."
    T = [x for x in T if x["genre"] not in ("Capteur", "Détecteur", "Caméra")]
    if not T: return "Erreur : aucun appareil de ce nom ne se commande"
    if any(x["genre"] in ("Serrure", "Alarme") for x in T): return "Erreur : une serrure ou une alarme se commande depuis Home Assistant, pas par moi"
    if len(T) > 1 and len({x["nom"] for x in T}) > 1 and not re.search(r"\b(?:tout|tous|toutes)\b", plat(valeur)): return "Plusieurs appareils correspondent : %s. Demande lequel, ou rappelle avec valeur=tous." % ", ".join(x["nom"] for x in T[:12])
    if geste not in GESTES: return "Erreur : geste inconnu"
    b = N.bloque()
    if b: return "Erreur : " + b
    for x in T[:30]:
        d = x["id"].split(".")[0]; n = re.search(r"\d+", str(valeur)); s, p = GESTES[geste], {"entity_id": x["id"]}
        if geste == "regler":
            if not n: return "Erreur : donne une valeur"
            v = int(n.group()); s, p = {"light": ("turn_on", dict(p, brightness_pct=min(100, v))), "climate": ("set_temperature", dict(p, temperature=min(26, max(7, v)))), "media_player": ("volume_set", dict(p, volume_level=min(100, v) / 100)), "cover": ("set_cover_position", dict(p, position=min(100, v)))}.get(d, ("", p))
            if not s: return "Erreur : %s ne se règle pas" % x["nom"]
        if d in ("scene", "script"): s = "turn_on"
        if d == "cover" and s in ("turn_on", "turn_off"): s = "open_cover" if s == "turn_on" else "close_cover"
        try: _maison("services/%s/%s" % (d, s), p)
        except ValueError as e: return "Erreur : %s" % e
    return "C'est fait : %s." % ", ".join(x["nom"] for x in T[:8])
ORDRE = re.compile(r"^\W*(?:(?:gustave|stp|s'il te plait|tu peux|peux[- ]tu|est[- ]ce que tu peux)\W+)*(allume[rz]?|eteins|eteindre|eteignez|ouvre|ouvrir|ferme[rz]?|mets?|regle[rz]?|monte[rz]?|baisse[rz]?|lance[rz]?)\b(.+)$")
def repondre(d, texte):
    """« Allume la lumière du salon » : sans modèle, si Home Assistant connaît cet appareil. None sinon."""
    from .francais import plat
    if not _ha() or len(texte) > 120: return None
    m = ORDRE.match(plat(texte).strip(" .!?"))
    if not m: return None
    v, r = m.groups(); n = re.search(r"(\d{1,3})\s*(?:%|pour ?cent|degres?|°)?", r); geste = "regler" if n else {"a": "allumer", "e": "eteindre", "o": "ouvrir", "f": "fermer", "l": "allumer"}.get(v[0], "")
    if not geste: return None
    M = [w for w in re.findall(r"[a-z0-9]{3,}", re.sub(r"\d+.*", "", r)) if w not in ("les", "des", "dans", "toutes", "tous", "tout", "sur", "moi")]; M = [w.rstrip("s") for w in M]
    try: L = appareils() if M else []
    except ValueError: return None
    T = [x for x in L if all(w in plat(x["nom"] + " " + x["genre"] + " " + x["id"]) for w in M)]
    if not T: return None                                            # rien de ce nom dans la maison : ce n'était pas pour elle
    t = o_maison(geste, " ".join(M), ("tous " if re.search(r"\b(?:toutes?|tous|les)\b", r) else "") + (n.group(1) if n else "")); d.ecran.outil("Maison : " + t); return t.removeprefix("Erreur : ")[:1].upper() + t.removeprefix("Erreur : ")[1:]
NOMS = {"site_ouvrir", "site_agir", "site_capture", "maison", "autre_pc", "programme_regarder", "programme_agir"}
def outils(texte="", d=None):
    T = {"type": "string"}
    from . import mains, pilotage
    return N.outils() + pilotage.outils() + mains.outils(texte, d) + ([("maison", "Lit ou commande les appareils de la maison (lumières, prises, volets, chauffage, scènes) par Home Assistant. regler : intensité, température ou volume.", {"type": "object", "properties": {"geste": {"type": "string", "enum": ["etat", *GESTES]}, "appareil": T, "valeur": T}, "required": ["geste"]}, False, lambda **a: o_maison(**a))] if _ha() else [])

# ---------------------------------------------------------------- la page
def panneau():
    from . import drive, renfort as RF, tunnel as TU
    S = N.sites(); ligne = lambda d, n, dit, u: {"id": d, "nom": n, "dit": dit, "url": u, "connecte": bool((S.get(d) or {}).get("connecte")), "attend": bool((S.get(d) or {}).get("attend"))}
    R = [{"id": g, "titre": t, "L": [ligne(N.domaine(u), n, d, u) for n, u, d in L]} for g, t, L in CATALOGUE]; connus = {x["id"] for g in R for x in g["L"]}
    return {"navigateur": os.path.basename(N.programme()).split(".")[0].replace("msedge", "Edge").capitalize() if N.programme() else "", "cache": G.reglage().get("navigateur_cache") is True, "ias": [{"nom": RF.IA[k][0], "ia": k} for k in RF.actives()], "groupes": R, "perso": [ligne(d, x["nom"], x["url"], x["url"]) for d, x in S.items() if d not in connus],
            "maison": {"nom": _ha().get("nom", ""), "url": _ha().get("url", "")}, "telephones": [a["nom"] for a in TU.telephones()], "drive": drive.actif()}
def ordonner(c):
    f, d = c.get("faire"), str(c.get("id") or "")
    if f == "connecter":
        x = PAR_DOMAINE.get(d); N.connecter(x[3] if x else str(c.get("url") or ""), x[0] if x else str(c.get("nom") or ""), x[1] if x else "perso")
    elif f == "fini": N.fini(d)
    elif f == "oublier": N.oublier(d)
    elif f == "voir": N.o_ouvrir((N.sites().get(d) or {}).get("url") or d)
    elif f == "cache": N.fermer(); G.regler(navigateur_cache=c.get("valeur") is True)
    elif f == "maison": relier_maison(c.get("url"), c.get("jeton"))
    elif f == "maison-retirer":
        try: os.remove(_fha())
        except OSError: pass
    elif f == "appareils": return {"appareils": appareils()}
    else: raise ValueError("Demande inconnue")
    return panneau()
def rubriques():
    """Un sous-menu par genre de connexion : (id, nom, ce qui est branché, vers, page)."""
    S = N.sites(); R = []
    for g, t, L in CATALOGUE:
        V = [n for n, u, _d in L if (S.get(N.domaine(u)) or {}).get("connecte")] + ([_ha()["nom"]] if g == "maison" and _ha() else []); R.append(("cx-" + g, t, ", ".join(V) + "." if V else ", ".join(n for n, _u, _d in L[:3]) + "…", "", "connexions"))
    P = [x["nom"] for d, x in S.items() if d not in PAR_DOMAINE]; return R + [("cx-perso", "Connexion personnalisée", ", ".join(P[:4]) + "." if P else "N'importe quel autre site.", "", "connexions")]
