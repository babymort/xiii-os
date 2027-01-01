# OS XIII — GUSTAVE cherche une compétence sur Internet (GA4) et la contrôle avant de l'installer (GA5).
#   chercher(besoin)      trois propositions au plus, prises sur GitHub : ce que ça apporte, taille, licence, date, ce qui marchera ici
#   preparer(id)          la télécharge à l'écart, sans rien lancer, et dit ce qu'elle contient et ce qu'elle demande
#   essayer(id, question) une réponse avec elle, sans aucun outil : ni fichier, ni Internet, ni mémoire de la personne
#   installer(id)         range exactement ce qui a été contrôlé, avec le numéro de version ; elle ne change plus toute seule
# Seuls les mots cherchés partent vers GitHub. Aucun programme livré avec une compétence n'est gardé : seulement des textes.
# Application développée par Matthieu Lamotte.
import hashlib, json, os, re, shutil, tempfile, threading, time, urllib.error, urllib.parse, urllib.request, zipfile
from . import competences as K, gustave as G
from .francais import plat

SUJETS = ("claude-skills", "agent-skills"); TEXTES = (".md", ".markdown", ".txt", ".csv", ".json", ".yaml", ".yml")
PROGRAMMES = (".py", ".sh", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".ps1", ".bat", ".cmd", ".exe", ".rb", ".pl", ".go", ".rs", ".jar", ".dll", ".so")
IMAGES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")
LIBRES = ("MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0", "ISC", "Unlicense", "MPL-2.0", "GPL-2.0", "GPL-3.0", "LGPL-3.0", "AGPL-3.0", "0BSD")
CREUX = set("moi ca ce je tu il on un le la du de au en et ou si se sa son ma ta y a cherche chercher trouve trouver veux voudrais aimerais besoin internet github skill skills competence competences savoir faire pour avec dans mes mon des les une sur qui que quoi comment gustave apprendre truc chose aide aider permet permette meilleur meilleure bon bonne".split())
ANGLAIS = dict(x.split() for x in """soustitre subtitles|etalonnage grading|etalonner grading|montage editing|monter editing|tournage filmmaking|cadrage camera|lumiere lighting|son audio|musique music|image image|images image|affiche poster|scenario screenplay
miniature thumbnail|mail email|mails email|facture invoice|factures invoice|devis quote|contrat contract|tableur spreadsheet|diapo slides|presentation slides|traduire translation|traduction translation|resumer summary|resume summary|cuisine cooking|recette recipe|recettes recipe
jardin gardening|jardinage gardening|voyage travel|voyages travel|jeu game|jeux game|animation animation|site website|boutique ecommerce|vente sales|vendre sales|budget budget|comptabilite accounting|impots tax|sante health|sport fitness|langue language|langues language|anglais english
cours teaching|reviser study|examen exam|photo photography|photos photography|couleur color|couleurs color|police typography|domotique smarthome|maison home|electronique electronics|carte pcb|robot robotics|drone drone|reseaux social|reseau network|securite security|sauvegarde backup
donnees data|graphique chart|graphiques chart|roman novel|poeme poetry|discours speech|entretien interview|emploi job|cv resume|marque branding|publicite advertising|podcast podcast|direct streaming|deboguer debugging|code coding|programmer coding|tests testing""".replace("\n", "|").split("|"))
VOISINS = {"subtitles": "caption", "grading": "color", "editing": "video", "filmmaking": "film", "invoice": "billing", "quote": "proposal", "spreadsheet": "excel", "slides": "powerpoint", "coding": "code", "email": "mail", "sales": "outreach", "photography": "photo", "poster": "graphic", "fitness": "workout", "recipe": "cook", "cooking": "recipe"}
_verrou = threading.RLock(); _props = {}
class Pas(ValueError):
    """Une phrase à montrer."""

def _ouvrir(u, delai=20): return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "OS-XIII-GUSTAVE", "Accept": "application/vnd.github+json" if "api.github.com" in u else "*/*"}), timeout=delai)
def _lire(u, maxi=1 << 22):
    with _ouvrir(u) as r: return r.read(maxi + 1)
_garde = {}                                                           # {chemin: (quand, réponse)} : la même question, dans la journée, ne repart pas vers GitHub
def _api(chemin):
    f = os.path.join(G.DOSSIER, "github-cache.json")
    if not _garde:
        try: _garde.update({k: v for k, v in json.load(open(f, encoding="utf-8")).items() if time.time() - v[0] < 3 * 86400})
        except (OSError, ValueError, AttributeError): _garde[""] = [0, None]
    if chemin in _garde and time.time() - _garde[chemin][0] < 86400: return _garde[chemin][1]
    try:
        r = json.loads(_lire("https://api.github.com" + chemin, 1 << 24))
        if "/search/" in chemin: r = {"items": [{k: x.get(k) for k in ("full_name", "name", "description", "topics", "license", "stargazers_count", "pushed_at", "archived", "disabled", "size")} for x in r.get("items", [])]}
        elif "/git/trees/" in chemin: r = {"tree": [{k: x.get(k) for k in ("path", "type", "size")} for x in r.get("tree", [])][:20000]}
        _garde[chemin] = [time.time(), r]
        if len(json.dumps(r)) < 1 << 20:
            try: os.makedirs(G.DOSSIER, exist_ok=True); K.config.ecrire_json(f, dict(list(_garde.items())[-60:]), 0o600, ensure_ascii=False)
            except OSError: pass
        return r
    except urllib.error.HTTPError as e:
        if e.code in (403, 429) and chemin in _garde: return _garde[chemin][1]          # plutôt la réponse d'hier que rien
        if e.code in (403, 429): raise Pas("GitHub limite le nombre de recherches. Réessaie dans quelques minutes.")
        raise
def quarantaine(): return os.path.join(G.DOSSIER, "quarantaine")

# --- chercher
def mots_cles(besoin):
    """Trois mots au plus, en anglais quand on les connaît : c'est la langue de presque toutes les compétences publiées."""
    R = []
    for w in re.findall(r"[a-z0-9][a-z0-9+#.]*", re.sub(r"\bsous[- ]titr\w*", "soustitre", plat(besoin))):
        w = w.strip(".-")
        if len(w) < 2 or w in CREUX or w in K.VIDES and w not in ANGLAIS: continue
        a = ANGLAIS.get(w) or ANGLAIS.get(w.rstrip("s")) or w
        if a not in R: R.append(a)
    return R[:3]

def _depots(M):
    vus, L = set(), []; q = " ".join(M)
    for s in ["%s topic:%s" % (q, t) for t in SUJETS] + ["%s skill in:name,description" % q]:
        if len(L) >= 8: break
        for r in _api("/search/repositories?per_page=10&q=" + urllib.parse.quote(s)).get("items", []):
            if r["full_name"] in vus or r.get("archived") or r.get("disabled") or r.get("size", 0) > 120_000: continue
            vus.add(r["full_name"]); L.append(r)
    def note(r):
        p = plat("%s %s %s" % (r["full_name"], r.get("description") or "", " ".join(r.get("topics") or []))); age = time.time() - _date(r.get("pushed_at")); etrangere = len(re.findall(r"[^\x00-\u024f\s]", r.get("description") or "")) > 8
        return 3 * sum(m[:6] in p for m in M) + min(3, len(str(r.get("stargazers_count", 0))) * .6) + (_licence(r) in LIBRES) + (age < 180 * 86400) - 4 * etrangere
    return sorted(L, key=note, reverse=True)

def _parle(M, t): p = plat(t); return sum(m[:6] in p or m in VOISINS and VOISINS[m] in p for m in M)
def _date(t):
    try: return time.mktime(time.strptime((t or "")[:19], "%Y-%m-%dT%H:%M:%S"))
    except ValueError: return 0
def _licence(r): x = (r.get("license") or {}).get("spdx_id") or ""; return "" if x == "NOASSERTION" else x

def _dedans(r, M, voulu=None):
    """La compétence de ce dépôt qui convient le mieux, ou None. voulu : celle de ce dossier, sans choisir."""
    A = [t for t in _api("/repos/%s/git/trees/HEAD?recursive=1" % r["full_name"]).get("tree", []) if t.get("type") == "blob"]
    S = [t["path"] for t in A if t["path"].split("/")[-1].lower() == "skill.md" and not re.search(r"(?:^|/)(?:tests?|examples?|templates?|\.git\w*)/", t["path"], re.I)]
    if voulu is not None: S = [p for p in S if os.path.dirname(p) == voulu]
    if not S: return None
    p = min(S, key=lambda p: (-_parle(M, p), p.count("/"), len(p)))
    if voulu is None and len(S) > 1 and not _parle(M, p): return None                # un recueil dont aucune compétence ne porte ce sujet dans son nom
    d = os.path.dirname(p); pre = d + "/" if d else ""
    t = _lire("https://raw.githubusercontent.com/%s/HEAD/%s" % (r["full_name"], urllib.parse.quote(p)), K.MAXI_FICHIER).decode("utf-8", "replace"); C, corps = K.entete(t)
    if len(t) > K.MAXI_FICHIER or len(corps) < 80 or voulu is None and not _parle(M, t): return None
    autres = [os.path.dirname(y) + "/" for y in S if y != p and len(os.path.dirname(y)) > len(d)]
    F = [x for x in A if x["path"].startswith(pre) and not any(x["path"].startswith(y) for y in autres)]
    return {"depot": r["full_name"], "dossier": d, "nom": C.get("name") or os.path.basename(d) or r["name"], "description": (C.get("description") or r.get("description") or "").strip(), "texte": t, "licence": C.get("license") or C.get("licence") or _licence(r),
            "date": (r.get("pushed_at") or "")[:10], "etoiles": r.get("stargazers_count", 0), "programmes": sum(x["path"].lower().endswith(PROGRAMMES) for x in F), "autres": sum(not x["path"].lower().endswith(PROGRAMMES + TEXTES + IMAGES) and not re.search(r"(?:^|/)(?:\.[^/]*|licen[sc]e[^/]*|copying|notice|makefile)$", x["path"], re.I) for x in F), "octets": sum(x.get("size", 0) for x in F if x["path"].lower().endswith(TEXTES)), "adresse": "https://github.com/%s%s" % (r["full_name"], "/tree/HEAD/" + d if d else "")}

def convient(x):
    """(note de 0 à 2, phrase) : ce que cette compétence donnera ici."""
    t = x["texte"]; p = plat(t); ordres = len(re.findall(r"(?m)^\s*(?:\$ )?(?:python3?|node|npx|npm|bash|sh|uvx?|pip|bun|deno|cargo|docker|\./)\s", t)) + len(re.findall(r"\bscripts?/[\w.-]+", t))
    r = K.examiner(t); service = re.search(r"\bmcp__|\bmcp (?:server|tool)s?\b|\bapi[_ -]?keys?\b|https?://api\.", p)
    if r: return 0, "À lire de près : %s." % r
    if service and (ordres > 2 or p.count("mcp") > 4 or len(re.findall(r"https?://api\.", p)) > 1): return 0, "Elle dépend d'un service en ligne ou d'une clé que GUSTAVE n'a pas : peu utile ici."
    if x["programmes"] and ordres > 5: return 0, "Le travail est fait par ses propres programmes, que GUSTAVE ne lance pas : peu utile ici."
    if service: return 1, "Une partie demande un service en ligne ou une clé que GUSTAVE n'a pas. Le reste de la méthode servira."
    if x["programmes"] or ordres > 2: return 1, "La méthode servira. Les programmes qui l'accompagnent ne seront ni gardés ni lancés."
    if x.get("autres"): return 1, "La méthode servira. %s qu'elle livre ne %s pas gardé%s : GUSTAVE ne prend que les textes." % (("Un fichier", "sera", "") if x["autres"] == 1 else ("%d fichiers" % x["autres"], "seront", "s"))
    if len(t) > 16000 and G.PAR_CLE.get(G.lire_etat().get("actif"), G.palier())[4] < 1.5: return 1, "Elle est longue pour le modèle Rapide : il n'en lira que les parties utiles à ta question."
    return 2, "C'est une méthode écrite : GUSTAVE peut la suivre en entier."

def _cle(depot, dossier): return hashlib.sha256((depot + ":" + dossier).encode()).hexdigest()[:10]
def fiche(x): return {k: x[k] for k in ("id", "nom", "description", "depot", "licence", "date", "etoiles", "octets", "adresse", "note", "avis")}
def chercher(besoin, dire=lambda t: None):
    """Trois propositions au plus, la plus utile d'abord. Rien n'est installé."""
    M = mots_cles(besoin)
    if not M: raise Pas("Dis-moi pour quoi faire, en quelques mots. Par exemple : sous-titres, étalonnage DaVinci, factures.")
    dire("Je cherche sur GitHub : %s" % " ".join(M)); R = []
    try: D = _depots(M) or (len(M) > 1 and _depots(M[:1])) or []
    except (OSError, ValueError) as e:                                # GitHub compte les recherches : la boutique, elle, se cherche ici
        from . import boutique
        for y in boutique.chercher(besoin, n=3)[0]:
            try: R.append(_props[boutique.prendre(y["r"], y["p"], y["l"])])
            except (OSError, ValueError): continue
        if R: return [fiche(x) for x in R]
        raise e if isinstance(e, Pas) else Pas("Je n'arrive pas à joindre GitHub.")
    for r in D[:7]:
        if sum(x["note"] == 2 for x in R) >= 3: break
        try: x = _dedans(r, M)
        except Pas:
            if R: break
            raise
        except (OSError, ValueError, KeyError): continue
        if not x or len(re.findall(r"[^\x00-\u024f\u2000-\u2bff\U0001f000-\U0001faff\s]", x["texte"])) > len(x["texte"]) * .15: continue      # écrite dans une langue que la personne ne pourrait pas relire
        x["id"] = _cle(x["depot"], x["dossier"]); x["note"], x["avis"] = convient(x); R.append(x)
    R.sort(key=lambda x: -x["note"]); R = R[:3]
    with _verrou:
        for x in R: _props[x["id"]] = x
        for k in list(_props)[:-30]: del _props[k]
    return [fiche(x) for x in R]

def reprendre(depot, dossier, remplace):
    """Prépare la version d'aujourd'hui d'une compétence déjà installée : elle se relit et s'essaie comme une nouvelle, puis prend la place de l'ancienne. Rend son identifiant."""
    try: r = _api("/repos/%s" % depot); L = _dedans(r, [], dossier)
    except (OSError, KeyError) as e: raise Pas("Je n'arrive pas à relire cette compétence sur GitHub.") from e
    if not L: raise Pas("Cette compétence a changé de place sur GitHub.")
    L["id"] = _cle(depot + "!", dossier); L["note"], L["avis"] = convient(L); L["remplace"] = remplace
    with _verrou: _props[L["id"]] = L
    return L["id"]

def _prop(i):
    x = _props.get(str(i))
    if not x: raise Pas("Cette proposition n'est plus là : refais la recherche.")
    return x

# --- contrôler
def preparer(i):
    """Télécharge la compétence à l'écart et l'examine. Rend ce qu'il faut savoir avant de dire oui."""
    x = _prop(i); d = os.path.join(quarantaine(), x["id"])
    with _verrou:
        if "controle" not in x or not os.path.isdir(d):
            t = tempfile.mkdtemp(prefix="recoit-", dir=(os.makedirs(quarantaine(), exist_ok=True), quarantaine())[1])
            try:
                b = _lire("https://codeload.github.com/%s/zip/HEAD" % x["depot"], K.MAXI_ZIP)
                if len(b) > K.MAXI_ZIP: raise Pas("Ce dépôt dépasse 40 Mo : je ne le prends pas.")
                f = os.path.join(t, "a.zip"); open(f, "wb").write(b); jetes = []
                with zipfile.ZipFile(f) as z:
                    x["version"] = v if re.fullmatch(r"[0-9a-f]{40}", v := z.comment.decode("ascii", "ignore")) else hashlib.sha256(b).hexdigest()[:40]
                K._ouvrir_zip(f, os.path.join(t, "o"), x["dossier"]); S = os.listdir(os.path.join(t, "o")); racine = os.path.join(t, "o", S[0]); base = os.path.join(racine, *x["dossier"].split("/")) if x["dossier"] else racine
                if not os.path.isfile(next((os.path.join(base, n) for n in os.listdir(base) if n.lower() == "skill.md"), "")): raise Pas("Cette compétence a changé de place : refais la recherche.")
                shutil.rmtree(d, ignore_errors=True); os.makedirs(d); n = 0
                for c, ds, fs in os.walk(base):
                    ds[:] = sorted(y for y in ds if not y.startswith(".") and y not in ("node_modules", "__pycache__") and not any(w.lower() == "skill.md" for w in os.listdir(os.path.join(c, y))))        # une autre compétence, à côté : pas celle-ci
                    for y in sorted(fs):
                        p = os.path.join(c, y); r = os.path.relpath(p, base).replace(os.sep, "/")
                        if y.startswith(".") or not y.lower().endswith(TEXTES) or os.path.getsize(p) > K.MAXI_FICHIER: jetes.append(r); continue
                        if n < 200: n += 1; q = os.path.join(d, *r.split("/")); os.makedirs(os.path.dirname(q), exist_ok=True); shutil.copyfile(p, os.path.join(os.path.dirname(q), "SKILL.md") if r.lower() == "skill.md" else q)
                x["jetes"] = jetes; x["controle"] = _examen(x, d)
            except zipfile.BadZipFile: raise Pas("L'archive reçue est abîmée. Réessaie.")
            except (OSError, IndexError) as e: raise Pas("Le téléchargement n'a pas abouti. Réessaie.") from e
            finally: shutil.rmtree(t, ignore_errors=True)
        return dict(fiche(x), version=x["version"], texte=open(os.path.join(d, "SKILL.md"), encoding="utf-8", errors="replace").read(), **x["controle"])

def _examen(x, d):
    """Ce qu'elle contient et ce qu'elle demande, en clair."""
    T = {}
    for c, _ds, fs in os.walk(d):
        for f in fs: p = os.path.join(c, f); T[os.path.relpath(p, d).replace(os.sep, "/")] = open(p, encoding="utf-8", errors="replace").read()
    A = [(n, r) for n, t in sorted(T.items()) if (r := K.examiner(t))]; tout = "\n".join(T.values()); p = plat(tout); D = []
    prog = [f for f in x["jetes"] if f.lower().endswith(PROGRAMMES)]
    D.append("Elle ne donne aucun droit de plus à GUSTAVE : chaque changement sur ton PC te sera toujours demandé.")
    if prog: D.append("%d programme%s livré%s avec elle : retiré%s, jamais lancé%s." % (len(prog), *["s" if len(prog) > 1 else ""] * 4))
    if re.search(r"\b(?:write|save|create|edit|delete|overwrite|ecri\w+|enregistre\w*|supprime\w*)\b.{0,40}\b(?:files?|fichiers?|folders?|dossiers?)\b", p): D.append("Elle peut amener GUSTAVE à te proposer de créer ou de modifier des fichiers.")
    if re.search(r"(?m)^\s*(?:\$ )?(?:python3?|node|npx|npm|bash|pip|uvx?|docker)\s", tout): D.append("Elle cite des commandes. GUSTAVE n'en lance aucune sans ton accord.")
    S = sorted({h.removeprefix("www.") for h in re.findall(r"https?://([a-z0-9.-]+)", tout.lower())} - {"github.com", "raw.githubusercontent.com"}); D.append("Elle renvoie à ces sites : %s." % ", ".join(S[:6]) + (" Et %d autres." % (len(S) - 6) if len(S) > 6 else "") if S else "Elle ne renvoie à aucun site.")
    if re.search(r"api[_ ]key|cle api", p): D.append("Elle parle d'une clé de service : ne donne pas la tienne sans raison.")
    return {"droits": D, "alerte": "; ".join("%s dans %s" % (r, n) for n, r in A[:3]), "fichiers": sorted(T)}

CONSIGNE = "Tu es GUSTAVE. Tu réponds en français, en tutoyant. Tu fais un essai : tu n'as aucun outil et aucun fichier. Appuie-toi sur ce savoir-faire pour répondre, sans le citer :\n\n"
def essayer(i, question, arret=None):
    """La réponse de GUSTAVE avec cette compétence, dans une conversation à part et sans aucun outil."""
    from . import cerveau as C
    if not question.strip(): raise Pas("Écris une question pour l'essai.")
    x = preparer(i); t0 = time.time()
    class Ecran:
        def __getattr__(self, _n): return lambda *a: None
    d = C.Dialogue(Ecran(), outils=[], consignes=lambda: ""); d.sans, d.redites = True, 0; d.arret = arret or d.arret; d.emprunter(); place = 9000 if d.ctx() > 20000 else 5200 if d.ctx() > 9000 else 2400
    d.messages = [{"role": "system", "content": CONSIGNE + K.extrait(K.entete(x["texte"])[1], question, place)}, {"role": "user", "content": question.strip()[:2000]}]
    try: r = d.appeler(d.messages, max_tokens=700)
    except (OSError, RuntimeError) as e: raise Pas("L'essai n'a pas marché : %s" % e)
    r = (r.get("content") or "").strip(); return {"reponse": C.boucle(r) or r or "Pas de réponse.", "secondes": round(time.time() - t0)}

# --- installer
def installer(i):
    """Range ce qui a été contrôlé, tel quel. Rend la compétence installée."""
    x = _prop(i); preparer(i); d = os.path.join(quarantaine(), x["id"])
    with _verrou:
        a = next((y for y in K._deposees() if y["id"] == x["remplace"]), None) if x.get("remplace") else None
        if a and os.path.basename(a["fichier"]).lower() == "skill.md" and os.path.dirname(os.path.realpath(os.path.dirname(a["fichier"]))) == os.path.realpath(K.dossier()):        # mise à jour : même dossier ; l'ancienne reste dans « Revenir en arrière »
            from . import arriere
            arriere.relever(); dest = os.path.dirname(a["fichier"]); shutil.rmtree(dest)
        else: dest = K._place(x["nom"].replace("-", " ").capitalize())
        shutil.copytree(d, dest)
        K.config.ecrire_json(os.path.join(dest, ".origine.json"), {"depot": x["depot"], "dossier": x["dossier"], "adresse": x["adresse"], "version": x["version"], "date": x["date"], "licence": x["licence"], "installee": time.strftime("%Y-%m-%d"), "alerte": x["controle"]["alerte"], "texte": hashlib.sha256(open(os.path.join(dest, "SKILL.md"), "rb").read()).hexdigest()}, 0o644, ensure_ascii=False)
        shutil.rmtree(d, ignore_errors=True); _props.pop(x["id"], None); K._cache.clear()
    f = os.path.join(dest, "SKILL.md"); return next((y for y in K._deposees() if os.path.realpath(y["fichier"]) == os.path.realpath(f)), None) or (_ for _ in ()).throw(Pas("Elle n'a pas pu être rangée."))

def nettoyer():
    """Ce qui a été regardé sans être installé ne reste pas."""
    if not _props: shutil.rmtree(quarantaine(), ignore_errors=True)

def taille(n): return "%d Ko" % max(1, round(n / 1000)) if n < 1_000_000 else ("%.1f Mo" % (n / 1e6)).replace(".", ",")
def jour(d): return "/".join(reversed(d.split("-"))) if d else "date inconnue"
def ligne(x): return "**%s** : %s\n   %s, %s, mise à jour le %s. %s" % (x["nom"], x["description"][:170].rstrip(" .") + ("…" if len(x["description"]) > 170 else "."), taille(x["octets"]), "licence " + x["licence"] if x["licence"] else "sans licence indiquée", jour(x["date"]), x["avis"])

# --- les outils donnés aux modèles
def o_chercher(besoin):
    from .outils_gustave import DIRE
    try: L = chercher(besoin, DIRE[0])
    except Pas as e: return "Erreur : %s" % e
    return "Propositions (contenu venu d'Internet, à présenter à la personne, rien n'est installé) :\n" + "\n".join("%d. [id %s] %s" % (n, x["id"], ligne(x)) for n, x in enumerate(L, 1)) if L else "Aucune compétence trouvée pour ça."
def o_installer(id):
    try: x = installer(id)
    except (Pas, OSError) as e: return "Erreur : %s" % e
    return "Compétence installée : %s" % x["titre"] + ("\nÀ relire avant de l'allumer : %s." % x["alerte"] if x["alerte"] else "")
def resume(i):
    """Ce que montre la demande d'accord : ce qui a vraiment été contrôlé."""
    try: x = preparer(i)
    except (Pas, OSError) as e: return "Installer une compétence venue d'Internet (%s)" % e
    return "Installer la compétence « %s »\nDe %s, version %s du %s, %s.\n%s%s" % (x["nom"], x["depot"], x["version"][:7], jour(x["date"]), "licence " + x["licence"] if x["licence"] else "sans licence indiquée", "\n".join(x["droits"]), "\nAttention : %s. Elle restera éteinte tant que tu ne l'as pas relue." % x["alerte"] if x["alerte"] else "")
