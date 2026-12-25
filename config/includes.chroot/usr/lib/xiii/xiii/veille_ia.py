# OS XIII — la veille de GUSTAVE (GA12) : une fois par semaine, il regarde s'il existe mieux que ses modèles et ses compétences, et fait une courte liste. Il n'installe rien seul.
#   regarder()   trois questions : une version plus récente d'un modèle employé ici ? une compétence venue de GitHub a-t-elle changé ? un nouveau modèle très suivi tient-il sur ce PC ?
#   ordonner(c)  la page « Mon GUSTAVE » : comparer (banc.py), relire une compétence avant de la mettre à jour (trouver_competences.py), ne plus en parler
# Plus récent ou très téléchargé ne veut pas dire meilleur : c'est écrit, et le banc d'essai est là pour ça.
# Rien de la personne ne part : seulement des noms de modèles vers Hugging Face, et l'adresse des compétences vers GitHub.
# Fichier : ~/.local/share/xiii/gustave/veille.json. Application développée par Matthieu Lamotte.
import hashlib, json, os, re, sys, threading, time, urllib.parse
from . import config, gustave as G, moteurs as M

SEMAINE, MAXI = 7 * 86400, 5
AUTEURS = ("unsloth", "ggml-org", "bartowski")                         # ceux qui convertissent les modèles pour ce moteur, et dont le catalogue vient déjà
SURS = AUTEURS + ("mistralai", "Qwen", "google", "ibm-granite", "microsoft", "openai", "LiquidAI", "HuggingFaceTB", "CohereLabs", "OpenLLM-France")
LIBRES = ("apache-2.0", "mit", "bsd-3-clause", "cc-by-4.0", "gemma")
BRUIT = {"instruct", "it", "chat", "gguf", "qat", "hf", "text", "base", "preview", "v1", "2507", "2512", "2506", "2501"}
_un = threading.Lock()
class Pas(ValueError):
    """Une phrase à montrer."""

def _f(): return os.path.join(G.DOSSIER, "veille.json")
def lire():
    try: d = json.load(open(_f(), encoding="utf-8")); return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}
def _garder(**kv): d = lire(); d.update(kv); os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), d, 0o600, ensure_ascii=False); return d
def active(): return G.reglage().get("veille", True) is not False

def nom(depot):
    """(famille, version, taille en milliards, particularités) d'après le nom d'un dépôt ; None si on ne sait pas lire."""
    n = re.sub(r"[-_.]?gguf$", "", depot.split("/")[-1], flags=re.I).lower(); n = re.sub(r"^(?:mistralai|qwen|google|microsoft|meta-llama|openai)_", "", n)
    m = re.match(r"([a-z]+(?:-[a-z]+)*?)-?v?(\d{1,2}(?:\.\d{1,2})?)(?![\d.]*b\b)(?=[-_. ]|$)", n)
    if not m: return None
    r = n[m.end():]; t = re.search(r"(?:^|[-_])e?(\d+(?:\.\d+)?)b(?=[-_]|$)", r); P = {x for x in re.split(r"[-_ ]+", r) if x and x not in BRUIT and not re.fullmatch(r"[ea]?\d+(?:\.\d+)?b|\d{4}|v?\d(?:\.\d+)?", x)}
    return m.group(1), tuple(int(x) for x in (m.group(2) + ".0").split(".")[:2]), float(t.group(1)) if t else 0, frozenset(P)

def employes():
    """{clé: métiers} des modèles locaux qui servent ici."""
    R = {}; b = G.PAR_CLE.get(G.lire_etat().get("actif")) or G.palier(); R[b[0]] = ["discuter"]
    for m in M.METIERS:
        k = M.choisi(m)
        if m not in ("discuter", *M.REGLAGES) and k in G.PAR_CLE: R.setdefault(k, []).append(m)
    return R
def _connus(): return {p[2].lower() for p in G.PAR_CLE.tous().values()}
def _licence(d): return next((t[8:] for t in d.get("tags", []) if t.startswith("license:")), "")
def _utile(depot):
    """La fiche complète d'un dépôt s'il tient bien ici, sinon None."""
    try: x = M.regarder(depot)
    except ValueError: return None
    return x if not x["avis"] else None

def plus_recents(dire=lambda t: None):
    R = []; vus = {}
    for k, metiers in employes().items():
        a = nom(G.PAR_CLE[k][2])
        if not a: continue
        dire("Je regarde les versions de %s" % a[0].capitalize())
        if a[0] not in vus: vus[a[0]] = [d for qui in AUTEURS for d in M._hf("/api/models?author=%s&filter=gguf&sort=createdAt&direction=-1&limit=60&search=%s" % (qui, urllib.parse.quote(a[0])))]
        C = []
        for d in vus[a[0]]:
            b = nom(d.get("id", ""))
            if b and b[0] == a[0] and b[3] == a[3] and b[1] > a[1] and (not a[2] or not b[2] or .6 <= b[2] / a[2] <= 1.7) and d["id"].lower() not in _connus() and not M.MALVENU.search(d["id"]) and _licence(d) in LIBRES: C.append((b[1], -abs((b[2] or 1) - (a[2] or 1)), d["id"]))
        for _v, _e, depot in sorted(C, reverse=True)[:2]:
            x = _utile(depot)
            if x: R.append({"id": "m:" + depot, "genre": "modele", "titre": x["nom"], "metier": metiers[0], "depot": depot, "go": x["go"], "dit": "Version plus récente de %s, que tu emploies pour « %s »." % (G.PAR_CLE[k][1] if k not in G.PAR_CLE.base else re.sub(r"[-_]?GGUF$", "", G.PAR_CLE[k][2].split("/")[1], flags=re.I).replace("-", " "), M.METIERS[metiers[0]][0].lower())}); break
    return R

def tres_suivis(deja, dire=lambda t: None):
    dire("Je regarde les nouveaux modèles très suivis"); R = []; n = 0
    for d in M._hf("/api/models?filter=gguf&sort=trendingScore&direction=-1&limit=60&full=true"):
        i = d.get("id", ""); a = i.split("/")[0]
        if a not in SURS or i.lower() in _connus() or i in deja or M.MALVENU.search(i) or _licence(d) not in LIBRES or d.get("downloads", 0) < 5000 or d.get("pipeline_tag") not in ("text-generation", "image-text-to-text", None): continue
        t = nom(i); cree = (d.get("createdAt") or "")[:10]
        if re.search(r"embed|rerank|guard|draft|mtp|audio|tts|ocr|0\.\d+b", i, re.I) or cree < time.strftime("%Y-%m-%d", time.gmtime(time.time() - 75 * 86400)) or t and t[2] and t[2] * .62 > G.materiel()["ram"]: continue
        n += 1; x = _utile(i)
        if x: code = re.search(r"cod(?:er|e)|devstral", i, re.I); R.append({"id": "m:" + i, "genre": "modele", "titre": x["nom"], "metier": "code" if code else "discuter", "depot": i, "go": x["go"], "dit": "Nouveau, de %s, très téléchargé en ce moment (%s fois). Rien ne dit qu'il est meilleur pour toi : compare." % (x["auteur"], format(d["downloads"], ",").replace(",", " "))})
        if len(R) >= 2 or n >= 8: break
    return R

def competences(dire=lambda t: None):
    """Les compétences installées depuis GitHub dont le texte a changé depuis."""
    from . import competences as K, trouver_competences as TR
    R = []; dire("Je regarde si tes compétences ont changé")
    for x in K._deposees():
        p = K.provenance(x)
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", p.get("depot", "")): continue
        try:
            o = json.load(open(os.path.join(os.path.dirname(x["fichier"]), ".origine.json"), encoding="utf-8")); dossier = str(o.get("dossier") or "").strip("/")
            if INTERDIT.search(dossier): continue
            neuf = TR._lire("https://raw.githubusercontent.com/%s/HEAD/%s" % (p["depot"], urllib.parse.quote((dossier + "/" if dossier else "") + "SKILL.md")), K.MAXI_FICHIER)
            avant = o.get("texte") or hashlib.sha256(open(x["fichier"], "rb").read()).hexdigest()
        except (OSError, ValueError, AttributeError): continue        # dépôt retiré, renommé, ou hors ligne
        h = hashlib.sha256(neuf).hexdigest()
        if h != avant: R.append({"id": "c:%s:%s" % (x["id"], h[:12]), "genre": "competence", "titre": x["titre"], "competence": x["id"], "depot": p["depot"], "dossier": dossier, "dit": "Son auteur l'a changée depuis que tu l'as installée. Relis-la avant de la mettre à jour."})
    return R
INTERDIT = re.compile(r"(?:^|/)\.\.(?:/|$)|[\\:\x00-\x1f]")

def regarder(dire=lambda t: None):
    """Fait la liste, la garde, et la rend. Lève Pas si rien n'a pu être joint."""
    if not _un.acquire(blocking=False): raise Pas("Je regarde déjà.")
    try:
        R = []; E = 0
        for f in (plus_recents, competences, lambda d: tres_suivis({x["depot"] for x in R if x["genre"] == "modele"}, d)):
            try: R += f(dire)
            except (OSError, ValueError) as e: E += 1; print("veille :", e, file=sys.stderr)
        if E > 1 and not R: raise Pas("Je n'arrive pas à joindre Hugging Face ni GitHub. J'essaierai plus tard.")
        tus = set(lire().get("tus", [])); vus = set(); L = [x for x in R if x["id"] not in tus and not (x["id"] in vus or vus.add(x["id"]))][:MAXI]; _garder(t=time.time(), L=L); return L
    finally: _un.release()

def liste():
    """Ce qui reste à regarder : ce qui a été installé ou écarté entre-temps n'y est plus."""
    d = lire(); c = _connus(); tus = set(d.get("tus", [])); return [x for x in d.get("L", []) if x["id"] not in tus and not (x["genre"] == "modele" and x["depot"].lower() in c and M.present(next((k for k, p in G.PAR_CLE.tous().items() if p[2].lower() == x["depot"].lower()), "")))]
def taire(i): _garder(tus=(lire().get("tus", []) + [str(i)[:200]])[-300:])
def panneau(): d = lire(); return {"active": active(), "t": d.get("t", 0), "liste": [{k: x.get(k) for k in ("id", "genre", "titre", "dit", "metier", "go", "depot")} for x in liste()]}

def ordonner(c):
    """Ce que demande la page de ce PC. Lève ValueError avec une phrase à montrer."""
    q, i = c.get("quoi"), str(c.get("id") or "")
    if q == "regler": G.regler(veille=bool(c.get("valeur")))
    elif q == "maintenant": regarder()
    elif q == "taire": taire(i)
    elif q == "comparer":
        x = next((x for x in liste() if x["id"] == i and x["genre"] == "modele"), None)
        if not x: raise Pas("Cette proposition n'est plus là.")
        return {"metier": x["metier"], "id": M.ajouter(M.regarder(x["depot"]))}        # sa fiche seulement : le téléchargement se demande dans le banc d'essai
    elif q == "relire":
        from . import trouver_competences as TR
        x = next((x for x in liste() if x["id"] == i and x["genre"] == "competence"), None)
        if not x: raise Pas("Cette proposition n'est plus là.")
        return {"id": TR.reprendre(x["depot"], x["dossier"], x["competence"])}
    elif q: raise Pas("Demande inconnue")
    return panneau()

def veiller():
    def boucle():
        time.sleep(600)                                              # le PC vient de s'allumer : il a mieux à faire
        while True:
            try:
                from . import accords as A
                d = lire()
                if not d.get("t"): _garder(t=time.time() - SEMAINE + 86400)               # la première fois, le lendemain de l'installation
                elif active() and not A.arrete() and time.time() - d["t"] > SEMAINE:
                    avant = {x["id"] for x in d.get("L", [])}; N = [x for x in regarder() if x["id"] not in avant]
                    if N: G.notifier("GUSTAVE a trouvé %s" % ("une nouveauté" if len(N) == 1 else "%d nouveautés" % len(N)), "%s. À voir dans « Mon GUSTAVE » ; rien n'est installé." % ", ".join(x["titre"] for x in N[:3]))
            except ValueError: time.sleep(5 * 3600)                  # hors ligne : dans six heures
            except Exception as e: print("veille :", e, file=sys.stderr); time.sleep(5 * 3600)
            time.sleep(3600)
    threading.Thread(target=boucle, daemon=True).start()

DEMANDE = re.compile(r"\b(?:il (?:y a|existe)|y a[- ]t[- ]il|existe[- ]t[- ]il|cherche|regarde|trouve)\b.{0,40}\b(?:mieux|meilleurs?|meilleures?|plus recente?s?|nouveaux?|nouvelles?|versions?)\b.{0,40}\b(?:tes|toi|ton)\b|\b(?:tes|ton) (?:modeles?|competences?|skills?|cerveau)\b.{0,30}\b(?:a jour|mieux|plus recent)|\bmets?[- ](?:toi|tes (?:modeles|competences|skills)) a jour\b|\bfais ta veille\b")
def en_clair(L):
    if not L: return "J'ai regardé : rien de mieux pour ce PC en ce moment. Tes compétences venues de GitHub sont à jour."
    return "Voilà ce que j'ai trouvé :\n\n" + "\n".join("- **%s**%s : %s" % (x["titre"], " (%s Go)" % str(x["go"]).replace(".", ",") if x.get("go") else "", x["dit"]) for x in L) + "\n\nRien n'est installé. Pour comparer ou relire avant de changer : « Mon GUSTAVE », partie « Nouveautés »."
