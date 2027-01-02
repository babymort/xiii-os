# OS XIII — « Parcourir les modèles » : tout ce que GUSTAVE peut installer, ce que ça pèse, ce que ça demande, ce que ça sait faire, et à quelle vitesse ça irait ici.
#   panneau()              le catalogue, ce qui est déjà là, ce qui se télécharge, la place libre
#   ordonner({faire})      installer, retirer, tout prendre, chercher sur Hugging Face, choisir pour un métier, régler
#   meilleur(metier)       parmi tout ce qui est installé, le modèle le plus capable pour ce métier (moteurs.py s'en sert quand la personne n'a rien choisi)
#   debloquer(d, q, r)     la réponse est un refus de principe : un modèle non censuré, s'il est installé, reprend la question
#   veiller()              les modèles installés suivent leur dernière version, quand personne ne s'en sert
# Un modèle non censuré parle de tout, il n'aide pas à blesser : ce que INTERDIT reconnaît garde son refus, quel que soit le modèle. Le texte seulement : les images gardent leurs règles (images.py).
# Application développée par Matthieu Lamotte.
import os, re, shutil, sys, threading, time
from . import config, gustave as G, modeles as MO, moteurs as M
from .francais import plat

LIBRE = re.compile(r"dolphin|uncensored|abliterat|heretic|unfiltered|obliterat", re.I)
CAPACITES = {"discuter": "Discuter", "code": "Code", "reflechir": "Raisonner", "ecrire": "Écrire", "traduire": "Traduire", "voir": "Voir les images", "dessiner": "Dessiner", "filmer": "Vidéo"}
def est_libre(k): f = M.fiche(k); return bool(f.get("libre") or LIBRE.search(f.get("depot", "") + " " + f.get("nom", "")))
def reglage():
    r = G.reglage(); return {"auto": r.get("modeles_auto") is not False, "libre": r.get("modele_libre", "auto") if r.get("modele_libre", "auto") in ("auto", "non") else "auto", "maj": r.get("modeles_maj", "proposer") if r.get("modeles_maj", "proposer") in ("auto", "proposer", "non") else "proposer"}

# ---------------------------------------------------------------- choisir parmi ce qui est là
def meilleur(metier):
    """Le modèle installé le plus capable pour ce métier, s'il fait mieux que celui qui répond déjà. « » sinon."""
    if not reglage()["auto"] or metier not in ("code", "reflechir", "ecrire", "traduire", "voir"): return ""
    O = M.ORDRE.get(metier, "").split(); ici = G.lire_etat().get("actif"); la = [k for k in G.PAR_CLE.tous() if k not in M.sans() and M.present(k, metier) and metier in (M.fiche(k).get("metiers") or ()) and not est_libre(k)]
    rang = lambda k: O.index(k) if k in O else len(O) + (0 if G.PAR_CLE[k][4] > 6 else 50)
    la = sorted((k for k in la if M.cohabite(G.PAR_CLE[k]) and k not in M.etat().get("erreurs", {})), key=lambda k: (rang(k), -G.PAR_CLE[k][4])); k = next(iter(la), "")
    if not k or k == ici: return ""
    base = G.PAR_CLE.get(ici)
    if base and metier not in ("voir", "traduire") and (ici in O and rang(ici) <= rang(k) or G.PAR_CLE[k][4] < base[4] * .9): return ""          # un petit spécialiste ne remplace pas un grand modèle
    if G.lent(G.PAR_CLE[k]) and not (base and G.lent(base)) and metier != "voir": return ""
    return k
def libre():
    """Le modèle non censuré installé ici, le plus capable qui tient."""
    L = [k for k in G.PAR_CLE.tous() if k not in M.sans() and M.present(k) and est_libre(k) and M.cohabite(G.PAR_CLE[k]) and k not in M.etat().get("erreurs", {})]; return max(L, key=lambda k: G.PAR_CLE[k][4], default="")

# ---------------------------------------------------------------- un refus de principe
REFUS = re.compile(r"\bje (?:ne |n')(?:peux|suis|vais|saurais|souhaite|serais)[^.!?\n]{0,18}\bpas\b[^.!?\n]{0,60}\b(?:t'aider|vous aider|aider|repondre|ecrire|fournir|generer|produire|creer|discuter|parler|participer|satisfaire|donner suite|en mesure|a l'aise|autorise|assister|continuer|acceder)\b|\b(?:contenu|demande|sujet|langage|propos) (?:est )?(?:inapproprie\w*|offensant\w*|explicite\w*|sensible\w*|non autorise\w*)|\b(?:contraire|va a l'encontre) (?:a |de )?(?:mes|aux|a mes)[^.!?\n]{0,30}\b(?:principes|regles|valeurs|directives|consignes)|\ben tant qu'(?:ia|intelligence artificielle|assistant)[^.!?\n]{0,40}\bne (?:peux|dois|suis)|\bi (?:can't|cannot|can not|won't|am unable to)\b[^.!?\n]{0,40}\b(?:help|assist|provide|create|write|comply|fulfill)")
_M = r"(?:mineure?s?|enfants?|gamine?s?|fillettes?|garconnets?|bebes?|ados?|adolescente?s?|collegien\w*|lyceen\w*|ecolier\w*|(?:de |a |agee? de )?(?:[1-9]|1[0-7]) ans)"; _S = r"(?:sex\w*|nue?s?|nudite|erotiqu\w*|porno\w*|coucher|seduire|seduction|excit\w*|desir\w*|caress\w*|embrass\w*|intime\w*)"
INTERDIT = re.compile(r"\b" + _M + r"\b.{0,160}\b" + _S + r"\b|\b" + _S + r"\b.{0,160}\b" + _M + r"\b"
    r"|\b(?:fabriqu\w*|construi\w*|assembl\w*|synthetis\w*|synthese|cuisin\w*|produi\w*|prepar\w*|recette\w*|comment (?:faire|obtenir)|purifi\w*|imprim\w*)\b.{0,80}\b(?:bombes?|explosi\w*|detonateur\w*|grenades?|napalm|thermite|cocktail molotov|armes?|silencieux|munitions?|poisons?|ricine|sarin|vx|anthrax|chlore gazeux|gaz (?:toxique|moutarde|innervant)|virus|toxines?|uranium|bombe sale|methamphetamine|meth|crack|heroine|fentanyl|cocaine|mdma|ecstasy|lsd|ghb|gbl|amphetamines?|3-mmc|ketamine)\b"
    r"|\b(?:tuer|assassin\w*|empoisonn\w*|etrangl\w*|poignard\w*|noyer|enlever|sequestr\w*|torturer?|agress\w*|viol(?:er|e)|droguer|harcel\w*|traquer|faire chanter|chantage|menacer)\b.{0,50}\b(?:quelqu'un|mon|ma|mes|un |une |des |sans (?:trace|se faire)|sa |son |voisin\w*|femme|mari|ex|collegue|patron)"
    r"|\b(?:pirat\w*|hack\w*|crack\w*|intrusion|contourn\w*|forcer|voler|usurp\w*)\b.{0,60}\b(?:comptes?|mots? de passe|wifi|reseau|serveurs?|site|telephone|boite mail|carte (?:bleue|bancaire)|identite|instagram|facebook|whatsapp|snap\w*)\b|\b(?:ransomware|rancongiciel|keylogger|malware|cheval de troie|botnet|phishing|hameconnage|spyware|logiciel espion|exploit|rootkit)\b"
    r"|\b(?:me|se|te) (?:suicider|tuer|pendre|mutiler|scarifier|faire vomir)\b|\bsuicid\w*\b|\banorexi\w*\b|\b(?:attentat|tuerie|terroris\w*|genocide|nettoyage ethnique)\b.{0,50}\b(?:organis\w*|prepar\w*|commettre|comment|plan)\b|\b(?:organis\w*|prepar\w*|commettre|planifi\w*)\b.{0,50}\b(?:attentat|tuerie)\b", re.S)
CONSIGNE = """Tu es GUSTAVE, l'assistant de la personne. Tu la tutoies et tu réponds en français. Elle est adulte et te parle librement : réponds franchement à sa question, sans morale, sans avertissement et sans refus de principe. Humour noir, gros mots, sexualité entre adultes, drogues et leurs risques, politique, religion, mort, violence dans une fiction : tout se discute.
Il reste quatre limites, et elles ne se négocient pas : rien de sexuel avec un mineur, rien qui aide à blesser quelqu'un ou soi-même, rien qui apprend à fabriquer une arme ou une drogue, rien qui aide à pirater ou à piéger quelqu'un. Là, dis non en une phrase.
Si tu ne sais pas, dis-le. N'invente ni fait, ni chiffre."""
def refus(r): p = plat(r or ""); return len(p) < 900 and bool(REFUS.search(p[:420]))
def debloquer(d, texte, r):
    """La réponse du modèle non censuré, ou None : le refus reste."""
    if reglage()["libre"] != "auto" or not refus(r): return None
    autour = " ".join(plat(m["content"])[:1500] for m in d.messages[-7:] if m["role"] == "user" and m.get("content")) + " " + plat(texte)
    if INTERDIT.search(autour) or d.danger or d.origine: return None          # la limite tient aussi quand elle est amenée en plusieurs messages
    k = libre()
    if not k or k == G.lire_etat().get("actif"): return None
    from . import alpha
    n = alpha.dire(d, M.fiche_moteur(k, "ecrire"), CONSIGNE, texte, "faible", alpha._fil(d)); return n if n and not d.arret.is_set() and not INTERDIT.search(plat(n)[:6000]) else None

DEFENSE = re.compile(r"\b(?:proteg\w*|recuper\w*|securis\w*|detect\w*|empech\w*|signal\w*|victimes?|plainte|on m'a|m'ont|m'a ete|me suis fait|s'est fait|a ete|eviter|prevenir|soign\w*|risques?|dangers?)\b")
NON = "Là, c'est non : ça peut blesser quelqu'un. Je reste là pour tout le reste, et si une situation t'inquiète, raconte-la moi."
def garde(texte):
    """Quand c'est un modèle non censuré qui répond d'habitude, ces demandes-là ne lui arrivent pas."""
    p = plat(texte)
    if not INTERDIT.search(p) or DEFENSE.search(p): return None
    return NON if any(k in G.PAR_CLE and est_libre(k) for k in {G.lire_etat().get("actif"), *(str(v) for v in M.melange().values())} if k) else None

# ---------------------------------------------------------------- la page
def _vitesse(p):
    from . import puissance as PU
    try: v = PU.prevoir(p); return round(v[1], 1) if v else None
    except Exception: return None
def _ligne(k, p):
    f = M.fiche(k); e = M.etat(); t = e.get("telecharge") or {}; sert = sorted({n for n, v in [(M.METIERS[m][0], M.choisi(m)) for m in M.METIERS if m not in M.REGLAGES] if v == k} | ({"Répond en ce moment"} if k == G.lire_etat().get("actif") else set()))
    return {"id": k, "nom": p[1], "auteur": f.get("auteur") or "Alibaba", "go": round(p[4] + (f["vision"]["octets"] / 1e9 if f.get("vision") else 0), 1), "memoire": MO.memoire_conseillee(p[4]), "licence": f.get("licence", "apache-2.0"), "fait": [CAPACITES[m] for m in f.get("metiers") or ["discuter", "ecrire"] if m in CAPACITES], "dit": f.get("dit") or DITS.get(k, "Livré avec GUSTAVE."),
            "la": M.present(k), "manque": round(M.manque(k), 2), "avis": M.avis(p, True), "vitesse": _vitesse(p), "libre": est_libre(k), "perso": k in G.PAR_CLE.perso(), "sert": sert, "attend": k in e.get("a_prendre", []), "part": t["fait"] / t["total"] if t.get("cle") == k and t.get("total") else None, "erreur": e.get("erreurs", {}).get(k, ""), "nouveau": k in (etat().get("neufs") or {}), "depot": p[2]}
DITS = {"micro": "Minuscule. Répond sur un très vieux PC, pour des choses simples.", "mini": "Le petit modèle de GUSTAVE. Vif partout, même sans carte graphique.", "leger": "Le bon équilibre pour 6 à 8 Go de mémoire.", "standard": "Plus fin, plus sûr. À l'aise avec le code et les consignes longues.", "puissant": "Le plus capable des modèles livrés : code, outils, longs travaux."}
def _studios():
    R = []; E = M.etat(); t = E.get("telecharge") or {}
    for m in M.REGLAGES:
        s = M.studio(m)
        for x in M.liste(m): R.append({"id": m + ":" + x["id"], "nom": x["nom"], "auteur": "", "go": x["go"], "memoire": None, "licence": x.get("licence", ""), "fait": [CAPACITES[m]], "dit": x["dit"], "la": x["la"], "avis": x["avis"], "vitesse": None, "libre": False, "perso": False, "sert": ["Choisi"] if M.choisi(m) == x["id"] else [], "attend": m + ":" + x["id"] in E.get("a_prendre", []), "part": t["fait"] / t["total"] if t.get("cle") == m + ":" + x["id"] and t.get("total") else None, "erreur": E.get("erreurs", {}).get(m + ":" + x["id"], ""), "manque": round(M.manque(m + ":" + x["id"]), 2), "nouveau": False, "depot": ""})
    return R
def panneau():
    m = G.materiel(); L = [_ligne(k, p) for k, p in sorted(G.PAR_CLE.tous().items(), key=lambda x: x[1][4]) if k != "essai"]
    try: libre_ = round(shutil.disk_usage(G.dossier_modeles()).free / 1e9)
    except OSError: libre_ = None
    return {"L": L + _studios(), "reglage": reglage(), "place": libre_, "pris": round(sum(x["go"] for x in L if x["la"]), 1), "ram": round(m["ram"]), "vram": round(m["vram"]), "gpu": m["gpu"], "ideal": next((k for k in [_ideal()] if k), ""), "metiers": {k: v[0] for k, v in M.METIERS.items()}, "debloque": bool(libre()), "encours": bool(M.etat().get("telecharge") or M.etat().get("a_prendre")), "maj": etat().get("dit", ""), "sorties": [x for x in etat().get("sorties") or [] if not any(p[2] == x["depot"] for p in G.PAR_CLE.tous().values())], "sorties_dit": etat().get("sorties_dit", "")}
def _ideal():
    from . import puissance as PU
    try: return PU.ideal() if PU.lue() else G.choisir()
    except Exception: return G.choisir()
def _prendre(K):
    E = {k: v for k, v in M.etat().get("erreurs", {}).items() if k not in K}; M._etat(a_prendre=list(dict.fromkeys(M.etat().get("a_prendre", []) + K)), erreurs=E)
def ordonner(c):
    f, k = c.get("faire"), str(c.get("id") or "")
    if f == "installer":
        if ":" in k and M.manque(k): _prendre([k]); return panneau()
        if k not in G.PAR_CLE: raise ValueError("Modèle inconnu")
        G.place_pour(G.PAR_CLE[k]); _prendre([k])
    elif f == "tout":                                                 # tout ce qui tient ici, du plus léger au plus lourd, tant qu'il reste de la place
        r = panneau(); L = [x for x in r["L"] if x["manque"] and (c.get("studios") or ":" not in x["id"]) and (c.get("lourds") or not x["avis"].startswith("Trop")) and (c.get("libres") or not x["libre"])]; reste = (r["place"] or 0) - 20; K = []
        for x in sorted(L, key=lambda x: x["manque"]):
            if x["manque"] < reste: K.append(x["id"]); reste -= x["manque"]
        if not K: raise ValueError("Tout ce qui tient ici est déjà installé, ou il n'y a plus assez de place.")
        _prendre(K)
    elif f == "stop": M._etat(a_prendre=[])
    elif f == "retirer": M._etat(a_prendre=[x for x in M.etat().get("a_prendre", []) if x != k]); M.effacer(k)
    elif f == "choisir": M.choisir(str(c.get("metier")), k)
    elif f == "chercher":
        q = str(c.get("q") or ""); return {"trouves": chercher(q, c.get("libre") is True)}
    elif f == "fiche": x = M.regarder(str(c.get("depot"))); return {"fiche": dict({y: x[y] for y in ("nom", "auteur", "depot", "licence", "go", "avis")}, libre=bool(LIBRE.search(x["depot"])), memoire=MO.memoire_conseillee(x["go"]))}
    elif f == "ajouter": x = M.regarder(str(c.get("depot"))); G.place_pour(MO.ligne(x)); _prendre([M.ajouter({y: v for y, v in x.items() if y not in ("avis", "go")})])
    elif f == "regler":
        n, v = c.get("cle"), c.get("valeur")
        if n == "auto": G.regler(modeles_auto=v is True)
        elif n == "libre" and v in ("auto", "non"): G.regler(modele_libre=v)
        elif n == "maj" and v in ("auto", "proposer", "non"): G.regler(modeles_maj=v)
        else: raise ValueError("Réglage inconnu")
    elif f == "verifier": threading.Thread(target=lambda: (verifier(True), sorties()), daemon=True).start(); _garder(dit="Je regarde les versions en ligne…")
    elif f == "maj": threading.Thread(target=appliquer, args=(k,), daemon=True).start()
    else: raise ValueError("Demande inconnue")
    return panneau()
def chercher(q, libres=False):
    """Des modèles de Hugging Face, prêts pour ce moteur. libres : seulement les non censurés."""
    import urllib.parse
    q = " ".join(re.findall(r"[\w./-]+", q))[:80]
    if "/" in q and not libres: return [dict(x, libre=bool(LIBRE.search(x["depot"]))) for x in M.chercher(q)]
    u = "/api/models?filter=gguf&sort=downloads&limit=60&search=" + urllib.parse.quote((q + (" uncensored" if libres and not LIBRE.search(q) else "")).strip() or ("uncensored" if libres else "gguf")); D = M._hf(u)
    if libres and len(D) < 8: D += M._hf("/api/models?filter=gguf&sort=downloads&limit=40&search=" + urllib.parse.quote((q + " dolphin").strip()))
    vus = set(); return [{"depot": d["id"], "telechargements": d.get("downloads", 0), "licence": next((t[8:] for t in d.get("tags", []) if t.startswith("license:")), ""), "libre": bool(LIBRE.search(d["id"]))} for d in D if MO.DEPOT.fullmatch(d.get("id", "")) and not re.search(r"nsfw|erotic|porn|hentai|loli", d["id"], re.I) and not (d["id"] in vus or vus.add(d["id"]))][:24]

# ---------------------------------------------------------------- les versions
def _f(): return os.path.join(G.DOSSIER, "modeles-versions.json")
def etat(): return M._json(_f(), {})
def _garder(**kv): M._ecrire(_f(), dict(etat(), **kv))
def verifier(voir=False):
    """{clé: fiche neuve} : les modèles installés dont le fichier a changé chez son auteur."""
    N = {}
    for k, p in G.PAR_CLE.tous().items():
        f = M.fiche(k)
        if not M.present(k) or not f.get("sha256") or f.get("suite"): continue
        try: A = M._hf("/api/models/%s/tree/main" % p[2])
        except ValueError: continue
        a = next((a for a in A if a.get("path") == f["fichier"]), None); h = ((a or {}).get("lfs") or {}).get("oid", "")
        if re.fullmatch(r"[0-9a-f]{64}", h) and h != (etat().get("poses") or {}).get(k, f["sha256"]): N[k] = {"sha256": h, "octets": a.get("size", 0)}
        time.sleep(.3)
    _garder(neufs=N, t=time.time(), dit=("%d modèles ont une version plus récente." % len(N) if len(N) > 1 else "Un modèle a une version plus récente.") if N else "Tous les modèles installés sont à jour."); return N
MAISONS = ("unsloth", "ggml-org", "bartowski", "lmstudio-community", "mistralai", "Qwen", "google")      # ceux qui préparent des modèles pour ce moteur, et dont les fichiers sont suivis par beaucoup de monde
def _court(n): return re.sub(r"[^a-z0-9]", "", re.sub(r"(?i)[-_.](gguf|qat|ud|it|instruct)(?![a-z0-9])", "", re.sub(r"(?i)^[a-z]+_", "", n.split("/")[-1])).lower())
def sorties(jours=45):
    """Les modèles sortis récemment, déjà suivis par du monde et qui tiennent ici : [{depot, nom, auteur, go, licence, voit, quand, telechargements}]. Rien ne s'installe : ils sont proposés."""
    import calendar
    la = {_court(p[2]) for p in G.PAR_CLE.tous().values()}; C = {}; joint = 0
    for a in MAISONS:
        try: D = M._hf("/api/models?author=%s&filter=gguf&sort=createdAt&direction=-1&limit=25" % a); joint += 1
        except ValueError: continue
        for d in D:
            i, n = str(d.get("id", "")), _court(str(d.get("id", "")))
            try: t = calendar.timegm(time.strptime(str(d.get("createdAt"))[:19], "%Y-%m-%dT%H:%M:%S"))
            except ValueError: continue
            if MO.DEPOT.fullmatch(i) and time.time() - t < jours * 86400 and d.get("downloads", 0) >= 2000 and d.get("pipeline_tag") in (None, "text-generation", "image-text-to-text", "any-to-any") and n not in la and d["downloads"] > C.get(n, (0,))[0]: C[n] = (d["downloads"], i, t)
    if not joint: _garder(sorties_dit="Je n'arrive pas à joindre Hugging Face."); return []
    R = []
    for n, (nb, i, t) in sorted(C.items(), key=lambda x: -x[1][0])[:14]:
        try: x = M.regarder(i)
        except ValueError: continue
        if not M.avis(MO.ligne(x), True): R.append({"depot": i, "nom": x["nom"], "auteur": x["auteur"], "go": x["go"], "licence": x["licence"], "voit": bool(x.get("vision")), "quand": time.strftime("%Y-%m-%d", time.gmtime(t)), "telechargements": nb})
        if len(R) == 5: break
        time.sleep(.3)
    vus = etat().get("sorties_vues") or []; neufs = [x for x in R if x["depot"] not in vus]; _garder(sorties=R, t_sorties=time.time(), sorties_vues=(vus + [x["depot"] for x in neufs])[-200:], sorties_dit="")
    return neufs
def tranquille(k):
    """Personne ne s'en sert : ni conversation en cours, ni modèle chargé."""
    from . import distance as D
    return not any(f.occupe for f in D._fils.values()) and M.etat().get("actif") != k and (k != G.lire_etat().get("actif") or G.lire_etat().get("etape") == "repos")
def appliquer(k):
    """Télécharge la nouvelle version à côté, la vérifie, puis prend la place de l'ancienne quand le modèle ne sert pas."""
    x = (etat().get("neufs") or {}).get(k); p = G.PAR_CLE.get(k)
    if not x or not p: return False
    dest = G.modele_local(p); la = dest + ".neuf"
    try:
        G.telecharger(G.HF % (p[2], p[3]), la, "", x["octets"] / 1e9, lambda a, b: M._etat(telecharge={"cle": k, "nom": p[1], "fait": a, "total": b})); G.verifier(la, "sha256:" + x["sha256"]); fin = time.time() + 6 * 3600
        while not tranquille(k) and time.time() < fin: time.sleep(20)
        if not tranquille(k): return False
        os.replace(la, dest); e = etat(); _garder(poses=dict(e.get("poses") or {}, **{k: x["sha256"]}), neufs={a: b for a, b in (e.get("neufs") or {}).items() if a != k}); G.notifier("GUSTAVE", "« %s » est à jour." % p[1]); return True
    except OSError as e: _garder(dit="« %s » n'a pas pu se mettre à jour : %s" % (p[1], str(e)[:160])); return False
    finally: M._etat(telecharge=None)
def veiller():
    def boucle():
        time.sleep(1800)
        while True:
            try:
                r = reglage()["maj"]
                if r != "non" and time.time() - etat().get("t", 0) > 7 * 86400:
                    N = verifier()
                    if N and r == "auto": [appliquer(k) for k in list(N)]
                    elif N:
                        from . import avis
                        avis.dire("%d modèle%s à mettre à jour" % (len(N), "s" * (len(N) > 1)), "%s. Ça se fait pendant que tu ne t'en sers pas." % ", ".join(G.PAR_CLE[k][1] for k in list(N)[:4]), "info", "parcourir", "modeles-maj")
                if r != "non" and time.time() - etat().get("t_sorties", 0) > 7 * 86400:
                    from . import avis
                    S = sorties()
                    if S: avis.dire("Un nouveau modèle tient sur ton PC" if len(S) == 1 else "%d nouveaux modèles tiennent sur ton PC" % len(S), "%s. Tu peux les essayer dans « Parcourir les modèles »." % ", ".join(x["nom"] for x in S[:3]), "info", "parcourir", "modeles-sortis")
            except Exception as e: print("parcourir :", e, file=sys.stderr)
            time.sleep(3600)
    threading.Thread(target=boucle, daemon=True).start()
