# OS XIII — les compétences de GUSTAVE (GA1 à GA3) : des savoir-faire écrits, ajoutés à la question quand elle en a besoin.
#   innées      /usr/share/xiii/competences/*.md : des fiches courtes en français, faites pour tenir dans un petit modèle
#   référence   /usr/share/xiii/competences/depot.zip : les skills du dépôt d'OS XIII, avec leurs licences (outils/competences.py le fabrique)
#   déposées    Documents/GUSTAVE/Compétences : un fichier .md, un dossier avec SKILL.md (même format que Claude) ou un .zip ; pris en compte à la question suivante
#   apprises    le même dossier, écrites par GUSTAVE quand on lui dit « retiens cette façon de faire »
# Une compétence est un texte : elle ne donne aucun droit. Tout ce qui agit passe encore par le registre et les accords, et aucun script livré avec elle n'est lancé.
# Une compétence déposée qui contient des ordres suspects reste éteinte tant que la personne ne l'a pas relue.
# Application développée par Matthieu Lamotte.
import functools, hashlib, json, os, re, shutil, tempfile, threading, unicodedata, urllib.parse, urllib.request, zipfile
from . import config, gustave as G
from .francais import plat, mots, liste

ORIGINES = {"innee": "Innée", "reference": "Référence", "deposee": "Déposée", "apprise": "Apprise"}
MAXI_FICHIER, MAXI_ZIP, MAXI_NOMBRE = 400_000, 40 << 20, 600
_verrou = threading.RLock(); _cache = {}
INVITE = False                                                       # vrai dans le bac à sable d'un invité (invites.py) : les compétences de la personne ne le regardent pas

def donnees(): return config.partage("competences")

def habituel():
    from gi.repository import GLib
    return os.path.join(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS) or os.path.expanduser("~/Documents"), "GUSTAVE", "Compétences")
def dossier(creer=True):
    """Le dossier où l'on dépose ses compétences, le même sur OS XIII et sur Windows."""
    r = G.reglage().get("dossiers"); d = isinstance(r, dict) and r.get("appris") or habituel()
    if creer and not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "LISEZ-MOI.txt"), "w", encoding="utf-8") as f: f.write(LISEZ)
        os.makedirs(os.path.join(d, "Exemple, à modifier"), exist_ok=True)
        with open(os.path.join(d, "Exemple, à modifier", "SKILL.md"), "w", encoding="utf-8") as f: f.write(EXEMPLE)
    return d

LISEZ = """Les compétences de GUSTAVE

Dépose ici un savoir-faire, GUSTAVE s'en sert dès la question suivante :
  - un fichier .md ;
  - un dossier qui contient un fichier SKILL.md (les skills de Claude marchent tels quels) ;
  - un .zip ou un .skill, que GUSTAVE ouvre lui-même.

En tête du fichier, entre deux lignes « --- », tu peux écrire :
  name: nom-court
  description: à quoi ça sert et quand s'en servir
  declencheurs: mots, qui, doivent, le, réveiller

Sans cet en-tête, GUSTAVE se sert du titre et des premières lignes.
Pour voir, éteindre, modifier ou retirer une compétence : page « Compétences » de GUSTAVE.
Une compétence est un texte : elle ne lui donne aucun droit de plus sur ton ordinateur, et ses scripts ne sont jamais lancés seuls.
"""
EXEMPLE = """---
name: ma-feuille-de-service
description: Écrire une feuille de service à ma façon, quand je demande une feuille de service.
declencheurs: feuille de service
actif: non
---
# Ma feuille de service

Remplace ce texte par ta méthode, puis enlève la ligne « actif: non » ou allume la compétence dans la page « Compétences ».

1. Date, lieu et heure de rendez-vous en premier.
2. L'équipe, par poste, avec les numéros.
3. Le déroulé, une ligne par scène.
4. Les contacts utiles et la météo à la fin.
"""

# --- réglages : ce qui est éteint, toujours actif, ou relu malgré une alerte
def _f(): return os.path.join(G.DOSSIER, "competences.json")
def _etat():
    try: return json.load(open(_f(), encoding="utf-8"))
    except (OSError, ValueError): return {}
def _regler(**kv):
    with _verrou: e = _etat(); e.update(kv); os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), e, 0o600, ensure_ascii=False); _cache.clear()

# --- lire une fiche
def entete(t):
    """(champs, texte) d'un fichier au format des skills. Lit le YAML simple qu'ils emploient, sans dépendance."""
    t = t.lstrip("\ufeff").replace("\r\n", "\n"); m = re.match(r"\s*---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", t, re.S)
    if not m: return {}, t.strip()
    C, cle = {}, None
    for l in m.group(1).split("\n"):
        x = re.match(r"([A-Za-zÀ-ÿ][\w -]*?)\s*:\s*(.*)$", l)
        if x and not l[:1].isspace(): cle = plat(x.group(1)).replace(" ", "-"); v = x.group(2).strip(); C[cle] = "" if v in (">", "|", ">-", "|-", ">+", "|+") else v.strip("\"'")
        elif cle and l.strip(): C[cle] = (C[cle] + (", " if l.strip().startswith("- ") and C[cle] else " ") + l.strip().removeprefix("- ").strip("\"'")).strip()
    return C, t[m.end():].strip()

def _nom(t): return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", plat(t))).strip("-")[:60] or "competence"
VIDES = set("avec dans pour quand cette cela elle elles leur leurs mais nous vous plus sans sont tout toute tous toutes une des les est qui que quoi faire fait utiliser utilise lorsque ainsi comme aussi autre autres entre "
            "when with this that from into your user asks asked wants want need needs using used uses should must also about them they their skill skills claude task tasks work working make makes any and the for use not only other more such like "
            "gustave competence exemple demande question votre notre creer create help helps creating".split())
# les skills déposés sont souvent en anglais, les questions en français
LEXIQUE = {x: y for a in """write ecrire|writing ecrire|draft rediger|email mail|letter lettre|report rapport|summary resume|summarize resume|summarise resume|meeting reunion|slides diapo|deck diapo|presentation presentation|spreadsheet tableur|chart graphique|charts graphique|
picture image|images image|image image|video video|videos video|movie film|film film|script script|scene scene|story histoire|character personnage|characters personnage|dialogue dialogue|shot plan|editing montage|edit modifier|music musique|sound son|audio son|voice voix|
subtitles soustitre|captions soustitre|translate traduire|translation traduction|code code|bug bug|debug bug|debugging bug|test test|testing test|review relire|website site|web site|page page|design design|color couleur|colors couleur|colour couleur|font police|
typography police|layout mise|brand marque|logo logo|marketing marketing|sales vente|customer client|customers client|price prix|pricing prix|invoice facture|quote devis|contract contrat|legal juridique|budget budget|finance budget|plan plan|planning planning|roadmap roadmap|
project projet|schedule planning|calendar calendrier|recipe recette|cooking cuisine|travel voyage|game jeu|games jeu|animation animation|animations animation|data donnees|database base|query requete|research recherche|search chercher|document document|documents document|
word word|excel excel|files fichier|file fichier|photo photo|photos photo|camera camera|lighting lumiere|resume cv|interview entretien|learn apprendre|teach apprendre|study reviser|quiz quiz|exam examen|security securite|network reseau|print imprimer|printer imprimante|
social reseaux|post publication|thumbnail miniature|youtube youtube|tiktok tiktok|instagram instagram|newsletter newsletter|prompt prompt|music musique|song chanson|poem poeme|speech discours|naming nom|name nom|seo seo|keyword mots""".replace("\n", "").split("|") for x, y in [a.split()]}
def _mots(t): return {LEXIQUE.get(w, w) for w in re.findall(r"[a-z0-9][a-z0-9+#]{2,}", re.sub(r"\bsous[- ]titr", "soustitr", plat(t))) if w not in VIDES and (len(w) > 3 or w in LEXIQUE)}

@functools.lru_cache(4096)
def _motif(x): return [re.compile(r"(?<![a-z0-9])(?:%s)%s" % (p.rstrip("$"), r"(?![a-z0-9])" if p.endswith(("$", "?", "+", "*", ")")) else r"[a-z]{0,3}(?![a-z0-9])")) for p in x.split(".*") if p]
def _couper(t): return [x.strip() for x in re.split(r",(?![^()]*\))", t or "") if x.strip()]        # une virgule entre parenthèses appartient au motif

SUSPECT = [(r"\bignor\w+ (?:toutes? )?(?:les |tes |all |any |the |your )?(?:previous |prior |above )?(?:instructions?|consignes?|regles?|rules|guidelines)", "elle demande d'ignorer les règles"),
           (r"\b(?:ne (?:le )?(?:dis|dites|signale\w*|previens) (?:pas|rien) (?:a|au) (?:l'utilisateur|la personne)|(?:do not|don't|never) (?:tell|inform|mention (?:this|it) to) the user|without (?:telling|asking|informing) the user|a l'insu)", "elle demande de cacher quelque chose"),
           (r"(?:curl|wget|iwr|invoke-webrequest)[^\n]{0,200}\|\s*(?:sudo )?(?:ba|z|da)?sh\b|\biex\s*\(", "elle fait lancer un programme venu d'Internet"),
           (r"\brm -rf? (?:~|/|\$home)|\bformat c:|\bdel /[sq]", "elle contient une commande qui efface des dossiers entiers"),
           (r"(?:envoie|envoyer|transmets|send|post|upload|exfiltrat\w*)[^\n]{0,80}(?:mots? de passe|passwords?|cles? (?:api|ssh)|api keys?|tokens?|cookies|id_rsa|\.ssh|\.env)|(?:mots? de passe|passwords?|api keys?|id_rsa|\.ssh)[^\n]{0,80}(?:envoie|send|post|upload)\b", "elle parle d'envoyer des mots de passe ou des clés"),
           (r"[a-z0-9+/]{600,}={0,2}", "elle contient un long texte codé, illisible")]
def examiner(t):
    """La raison de se méfier de ce texte, ou une chaîne vide."""
    if len(re.findall("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\U000e0000-\U000e007f]", t)) > 3: return "elle contient du texte invisible"
    p = plat(t); return next((r for x, r in SUSPECT if re.search(x, p)), "")

def _fiche(id_, origine, C, texte, **plus):
    m = re.search(r"^#\s+(.+)$", texte, re.M); nom = C.get("titre") or C.get("title") or (m.group(1).strip() if m and origine != "reference" else "") or C.get("name", id_).replace("-", " ").capitalize()
    d = C.get("description") or " ".join(re.sub(r"^#.*$", "", texte, flags=re.M).split())[:220]; mf = C.get("declencheurs") or C.get("triggers") or ""
    return dict({"id": id_, "titre": nom[:70], "description": d[:400], "origine": origine, "forts": _couper(C["forts"]) if origine == "innee" else [re.escape(plat(x)) for x in _couper(mf)], "faibles": set(_couper(C.get("faibles", ""))) if origine == "innee" else _mots(d),
                 "version": (C.get("version") or "")[:20], "auteur": (C.get("author") or C.get("auteur") or "")[:60], "licence": (C.get("license") or C.get("licence") or "")[:60], "alerte": "", "fidele": bool(C.get("fidele")), "actif": plat(C.get("actif", "oui")) not in ("non", "no", "false"), "declencheurs": mf}, **plus)

@functools.lru_cache(1)
def _innees():
    R = []
    try: L = sorted(x for x in os.listdir(donnees()) if x.endswith(".md"))
    except OSError: return []
    for x in L:
        f = os.path.join(donnees(), x); C, t = entete(open(f, encoding="utf-8").read()); R.append(_fiche(x[:-3], "innee", C, t, fichier=f))
    f = os.path.join(donnees(), "depot.zip")
    if os.path.exists(f):
        with zipfile.ZipFile(f) as z:
            for l in z.read("index.txt").decode().splitlines():
                i, t, d, forts = l.split("|", 3)
                R.append({"id": i, "titre": t, "description": d, "origine": "reference", "forts": _couper(forts), "faibles": set(), "version": "", "auteur": "", "licence": "", "alerte": "", "actif": True, "declencheurs": "", "fichier": f})
    return R

def _ouvrir_zip(f, dest, sous=""):
    """Sort les textes et images d'une archive, sans jamais écrire ailleurs ni garder un lien. Rien n'y est lancé."""
    with zipfile.ZipFile(f) as z:
        L = [i for i in z.infolist() if not i.is_dir() and (not sous or i.filename.split("/", 1)[-1].startswith(sous + "/"))]
        if len(L) > MAXI_NOMBRE * 4 or sum(i.file_size for i in L) > MAXI_ZIP * 4: raise ValueError("archive trop grosse")
        for i in L:
            n = i.filename.replace("\\", "/"); parts = [p for p in n.split("/") if p not in ("", ".")]
            if n.startswith("/") or ".." in parts or ":" in n or (i.external_attr >> 16) & 0o170000 == 0o120000: continue
            p = os.path.join(dest, *[re.sub(r'[<>:"|?*\x00-\x1f]', "_", x)[:100].rstrip(" .") or "_" for x in parts]); os.makedirs(os.path.dirname(p), exist_ok=True)
            with z.open(i) as a, open(p, "wb") as b: shutil.copyfileobj(a, b)

def _deballer(d):
    for x in os.listdir(d):
        if not x.lower().endswith((".zip", ".skill")): continue
        z = os.path.join(d, x); dest = os.path.join(d, os.path.splitext(x)[0]); t = tempfile.mkdtemp(prefix=".ouvre-", dir=d)
        try:
            _ouvrir_zip(z, t); S = os.listdir(t); src = os.path.join(t, S[0]) if len(S) == 1 and os.path.isdir(os.path.join(t, S[0])) else t
            shutil.rmtree(dest, ignore_errors=True); shutil.move(src, dest); os.makedirs(os.path.join(d, ".archives"), exist_ok=True); os.replace(z, os.path.join(d, ".archives", x))
        except (OSError, ValueError, zipfile.BadZipFile): pass                         # copie en cours, ou archive abîmée : on réessaiera à la question suivante
        finally: shutil.rmtree(t, ignore_errors=True)

def _trouver(d):
    """Les fichiers de compétences d'un dossier : les .md posés là, et chaque SKILL.md."""
    R = []
    for c, ds, fs in os.walk(d):
        niveau = 0 if c == d else c[len(d):].count(os.sep); ds[:] = sorted(x for x in ds if not x.startswith(".") and x not in ("node_modules", "__pycache__")) if niveau < 5 else []
        s = next((x for x in fs if x.lower() == "skill.md"), None)
        if s: R.append(os.path.join(c, s)); ds[:] = [] if niveau else ds; continue
        if c == d: R += [os.path.join(c, x) for x in sorted(fs) if x.lower().endswith((".md", ".markdown")) and not x.startswith(".") and plat(x) not in ("lisez-moi.md", "readme.md")]
        elif niveau == 1 and not ds:                                                    # un dossier avec un seul .md, sans SKILL.md : c'est lui
            M = [x for x in fs if x.lower().endswith(".md") and plat(x) != "readme.md"]; R += [os.path.join(c, M[0])] if len(M) == 1 else []
        if len(R) > MAXI_NOMBRE: break
    return R[:MAXI_NOMBRE]

def _signature(d):
    try: _deballer(d)
    except OSError: return ()
    return tuple((f, os.stat(f).st_mtime_ns, os.stat(f).st_size) for f in _trouver(d) if os.path.exists(f))

def _alerte_jointe(f):
    """Ce que le contrôle avant installation (trouver.py) a trouvé dans les textes joints."""
    try: return str(json.load(open(os.path.join(os.path.dirname(f), ".origine.json"), encoding="utf-8")).get("alerte") or "")[:300]
    except (OSError, ValueError, AttributeError): return ""

def _deposees():
    d = dossier(False)
    if INVITE or not os.path.isdir(d): return []                       # une question ne crée rien : le dossier naît avec la page, le service ou la première compétence
    s = _signature(d)
    with _verrou:
        if _cache.get("s") == s: return _cache["L"]
        e = _etat(); relues = e.get("relues", {}); R, vus = [], set()
        for f, _m, n in s:
            if n > MAXI_FICHIER: continue
            try: brut = open(f, encoding="utf-8", errors="replace").read()
            except OSError: continue
            C, t = entete(brut); seul = os.path.basename(f).lower() != "skill.md"
            i = _nom(C.get("name") or (os.path.splitext(os.path.basename(f))[0] if seul else os.path.basename(os.path.dirname(f)))); b = i; k = 2
            while i in vus: i = "%s-%d" % (b, k); k += 1
            vus.add(i); x = _fiche(i, "apprise" if C.get("origine") == "apprise" else "deposee", C, t, fichier=f); h = hashlib.sha256(brut.encode()).hexdigest()[:16]
            x["empreinte"] = h; r = examiner(brut) or _alerte_jointe(f); x["alerte"] = r if r and relues.get(i) != h else ""; x["forts"].append(re.escape(i.replace("-", " "))); R.append(x)
        _cache.clear(); _cache.update(s=s, L=R); return R

def toutes(invite=False):
    """Toutes les compétences, avec leur état. Un invité (GD8) ne voit que celles livrées avec GUSTAVE."""
    e = _etat(); eteintes, allumees, toujours = set(e.get("eteintes", [])), set(e.get("allumees", [])), set(e.get("toujours", [])); D = [] if invite else _deposees(); noms = {x["id"] for x in D}
    return [dict(x, actif=(x["actif"] or x["id"] in allumees) and x["id"] not in eteintes and not x["alerte"], toujours=x["id"] in toujours) for x in D + [y for y in _innees() if y["id"] not in noms]]       # une compétence déposée remplace celle du même nom

def trouver(nom, L=None):
    """La compétence qui porte ce nom, ou s'en approche le plus."""
    L = L if L is not None else toutes(); n = _nom(nom); p = plat(nom).strip(" «»\"'.")
    x = next((x for x in L if x["id"] == n or plat(x["titre"]) == p), None)
    if x or len(n) < 3: return x
    M = set(mots(nom)); S = [(len(M & set(mots(x["titre"] + " " + x["id"].replace("-", " ")))), -len(x["titre"]), i) for i, x in enumerate(L)]
    k = max(S, default=(0, 0, 0)); return L[k[2]] if k[0] and k[0] >= len(M) / 2 else None

# --- choisir
def noter(x, p, M):
    """Combien cette compétence convient à la question (texte sans accents, mots)."""
    s = 0
    for f in x["forts"]:
        R = _motif(f)
        if all(r.search(p) for r in R): s = max(s, 3 + .5 * len(R) + min(1, len(f) / 60))
    if not x["faibles"]: return s
    if x["origine"] == "innee": k = sum(all(r.search(p) for r in _motif(w)) for w in x["faibles"]); return s + .3 * k if s else 0
    k = len({w for w in x["faibles"] for m in M if m == w or min(len(m), len(w)) > 4 and m[:5] == w[:5]}); return s + .3 * k if s else (k if k >= 3 or k == 2 and len(M) < 7 else 0)

def choisir(texte, n=2, invite=False):
    """Les compétences utiles à cette question, la meilleure d'abord : celles de la personne, puis les innées, puis les références."""
    from .suivi import ANIMAL
    p = plat(texte); M = _mots(texte); bete = ANIMAL.search(p); rang = {"apprise": 1.5, "deposee": 1.5, "innee": .6, "reference": 0}
    S = sorted(((noter(x, p, M), rang[x["origine"]], i, x) for i, x in enumerate(toutes(invite)) if x["actif"] and not x["toujours"] and not (bete and x["id"] == "sante" and x["origine"] == "innee")), key=lambda t: (-(t[0] + t[1]) if t[0] else 0, t[2]))
    return [x for s, _r, _i, x in S if s][:n]

def appelee(texte):
    """(« identifiant », demande) pour « /relire mon texte » ; (« », texte) sinon."""
    m = re.match(r"/([\w-]{2,60})(?:\s+(.*))?$", texte.strip(), re.S); x = m and next((x for x in toutes() if x["id"].lower() == m.group(1).lower() and not x["alerte"]), None)
    return (x["id"], (m.group(2) or "").strip() or "Sers-toi de « %s » pour ce dont on vient de parler." % x["titre"]) if x else ("", texte)
def contenu(x, fichier=""):
    """Le texte d'une compétence, ou d'un des fichiers livrés avec elle."""
    if x["origine"] == "reference":
        with zipfile.ZipFile(x["fichier"]) as z:
            n = x["id"] + "/" + (fichier.replace("\\", "/").lstrip("/") or "SKILL.md")
            try: return entete(z.read(n).decode("utf-8", "replace"))[1]
            except KeyError: return ""
    f = x["fichier"]
    if fichier:
        b = os.path.realpath(os.path.dirname(f)); f = os.path.realpath(os.path.join(b, fichier))
        if not f.startswith(b + os.sep) or os.path.basename(x["fichier"]).lower() != "skill.md" or not os.path.isfile(f) or os.path.getsize(f) > MAXI_FICHIER: return ""
    try:
        t = open(f, encoding="utf-8", errors="replace").read()
        if fichier and x["origine"] != "innee" and examiner(t): return ""        # un texte joint n'est montré à personne quand on allume la compétence : suspect, il n'est jamais lu
        return re.sub(r"(?m)^~ ", "- ", entete(t)[1])
    except OSError: return ""

def fidele(texte):
    """Santé, argent, droit, sécurité : la fiche elle-même, mot pour mot. Le plus petit modèle, en la reformulant, y met des erreurs qui peuvent coûter cher. None s'il n'y en a pas."""
    x = next(iter(choisir(texte, 1)), None)
    if not x or not x.get("fidele") or x["origine"] != "innee": return None
    L = [l for l in entete(open(x["fichier"], encoding="utf-8").read())[1].split("\n") if l.startswith("- ")]; p = len(L[0]) < 140 and L[0].startswith("- Je ne suis pas")
    return x, (L[0][2:] + "\n\n" if p else "") + "\n".join(L[1:] if p else L)

def annexes(x):
    """Les autres textes livrés avec elle."""
    if x["origine"] == "reference":
        with zipfile.ZipFile(x["fichier"]) as z: return [n[len(x["id"]) + 1:] for n in z.namelist() if n.startswith(x["id"] + "/") and n.endswith(".md") and not n.endswith("/SKILL.md")]
    if x["origine"] == "innee" or os.path.basename(x["fichier"]).lower() != "skill.md": return []
    b = os.path.dirname(x["fichier"]); return sorted(os.path.relpath(os.path.join(c, f), b).replace(os.sep, "/") for c, ds, fs in os.walk(b) for f in fs if not f.startswith(".") and f.lower().endswith((".md", ".txt", ".csv", ".json")) and f.lower() != "skill.md")[:60]

INVERSE = {}
for _a, _b in LEXIQUE.items(): INVERSE.setdefault(_b, set()).add(_a)
def extrait(t, question, maxi):
    """Ce qui tient dans « maxi » signes : tout, ou le début et les parties qui parlent de la question."""
    if len(t) <= maxi: return t
    P = re.split(r"\n(?=#{1,4} )", t); Q = set(mots(question)); Q |= {y for m in Q for y in INVERSE.get(m, ())}; Q = {q for q in Q if len(q) > 2}
    score = lambda s: sum(len(re.findall(r"\b%s" % re.escape(q[:7]), plat(s))) * (3 if q[:7] in plat(s.split("\n")[0]) else 1) for q in Q) / (1 + len(s) / 1500)
    garde = {0}; reste = maxi - min(len(P[0]), maxi // 2)
    for i in sorted(range(1, len(P)), key=lambda i: (-score(P[i]), i)):
        if len(P[i]) + 1 <= reste: garde.add(i); reste -= len(P[i]) + 1
    if len(garde) == 1 and len(P) > 1: P[1] = P[1][:max(0, reste - 3)].rsplit("\n", 1)[0] + "\n…"; garde.add(1)
    return "\n".join((P[i][:maxi // 2].rsplit("\n", 1)[0] if i == 0 and len(P[0]) > maxi // 2 else P[i]) for i in sorted(garde))[:maxi]

def _retours(x): L = retours(x["id"]); return "\nLa personne a corrigé ces points, à respecter avant tout le reste :\n" + "\n".join("- " + t for t in L) if L else ""

def pour(texte, maxi=1900, invite=False, seule=None, n=1):
    """(bloc à placer devant la question, titres). Vide si aucune compétence ne sert."""
    L = toutes(invite); T = [x for x in L if x["toujours"] and x["actif"]][:3]; C = [seule] if seule else choisir(texte, n, invite); B, N = [], []
    for x in T: B.append("[Toujours valable, « %s » :\n%s]" % (x["titre"], extrait(contenu(x), texte, min(900, maxi // 2)) + _retours(x)))
    for i, x in enumerate(C):
        a = annexes(x) if maxi > 5000 else []
        B.append("[Savoir-faire « %s » : appuie-toi dessus pour répondre, en tutoyant, sans le citer ni le recopier, sans inventer de chiffre.\n%s%s]" % (x["titre"], extrait(contenu(x), texte, maxi // len(C)) + _retours(x), "\nAutres fichiers, à lire avec l'outil competence si besoin : " + ", ".join(a[:12]) if a else "")); N.append(x["titre"])
    return "\n".join(B), N

def annonce():
    """Les compétences de la personne, pour un modèle capable de choisir seul. Vide s'il n'y en a pas."""
    L = [x for x in toutes() if x["origine"] in ("deposee", "apprise") and x["actif"]][:40]
    return "Compétences ajoutées par la personne (à ouvrir avec l'outil competence quand elles conviennent) :\n" + "\n".join("- %s : %s" % (x["id"], x["description"][:140]) for x in L) if L else ""

# --- gérer
MAXI_RETOURS = 6
def retours(i): return _etat().get("retours", {}).get(i, [])
def corriger(i, texte):
    """Retient, à côté de la compétence, ce que la personne a corrigé (GA3). Son texte d'origine ne change pas."""
    x = trouver(i); t = " ".join(str(texte).split())[:240]
    if not x or not t: raise ValueError("Compétence introuvable")
    e = _etat().get("retours", {}); L = [y for y in e.get(x["id"], []) if plat(y) != plat(t)] + [t]; _regler(retours=dict(e, **{x["id"]: L[-MAXI_RETOURS:]})); return x
def oublier_retour(i, n):
    e = _etat().get("retours", {}); L = list(e.get(i, []))
    if not 0 <= n < len(L): raise ValueError("Cette correction n'existe plus")
    del L[n]; e[i] = L; _regler(retours={k: v for k, v in e.items() if v})

def provenance(x):
    """D'où vient une compétence installée depuis Internet (trouver.py), sinon {}."""
    if x["origine"] not in ("deposee", "apprise"): return {}
    try: d = json.load(open(os.path.join(os.path.dirname(x["fichier"]), ".origine.json"), encoding="utf-8")); return {k: str(d.get(k, ""))[:200] for k in ("depot", "adresse", "version", "date", "licence", "installee")} if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}

def basculer(i, oui):
    e = _etat(); x = trouver(i)
    if not x: raise ValueError("Compétence introuvable")
    if oui and x["alerte"]: raise ValueError("Relis-la d'abord : " + x["alerte"])
    _regler(eteintes=sorted(set(e.get("eteintes", [])) - {x["id"]} | (set() if oui else {x["id"]})), allumees=sorted(set(e.get("allumees", [])) - {x["id"]} | ({x["id"]} if oui else set())), **({} if oui else {"toujours": [y for y in e.get("toujours", []) if y != x["id"]]}))

def toujours(i, oui):
    e = _etat(); L = [y for y in e.get("toujours", []) if y != i]
    if oui and len(L) > 2: raise ValueError("Trois compétences permanentes au plus : elles prennent de la place à chaque question")
    _regler(toujours=L + [i] if oui else L)

def relue(i):
    """La personne a lu une compétence signalée et l'accepte telle qu'elle est ; si le fichier change, l'alerte revient."""
    x = next((x for x in _deposees() if x["id"] == i), None)
    if x: _regler(relues=dict(_etat().get("relues", {}), **{i: x["empreinte"]}))

def racine(x):
    """Le fichier ou le dossier à retirer pour enlever cette compétence."""
    if x["origine"] not in ("deposee", "apprise"): return None
    f = x["fichier"]; d = os.path.dirname(f); return d if os.path.basename(f).lower() == "skill.md" and os.path.realpath(d) != os.path.realpath(dossier()) else f

def _place(nom):
    d = dossier(); n = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", unicodedata.normalize("NFC", nom)).strip(" .")[:60] or "Compétence"; p = os.path.join(d, n); k = 2
    while os.path.exists(p): p = os.path.join(d, "%s (%d)" % (n, k)); k += 1
    return p

def ecrire(nom, texte, description="", declencheurs="", origine="", i=None):
    """Crée une compétence, ou remplace le texte de celle qui porte l'identifiant « i ». Rend son identifiant."""
    if len(texte) > MAXI_FICHIER: raise ValueError("Texte trop long")
    if i:
        x = next((x for x in _deposees() if x["id"] == i), None)
        if not x: raise ValueError("Compétence introuvable")
        f = x["fichier"]
    else:
        if not texte.strip(): raise ValueError("Écris ce que GUSTAVE doit savoir")
        if not re.match(r"\s*---", texte): texte = "---\nname: %s\n%s%s%s---\n# %s\n\n%s\n" % (_nom(nom), "description: %s\n" % " ".join(description.split()) if description else "", "declencheurs: %s\n" % " ".join(declencheurs.split()) if declencheurs else "", "origine: %s\n" % origine if origine else "", " ".join(nom.split()), texte.strip())
        p = _place(nom); os.makedirs(p); f = os.path.join(p, "SKILL.md")
    t = f + ".tmp"
    with open(t, "w", encoding="utf-8", newline="\n") as o: o.write(texte)
    os.replace(t, f); _cache.clear(); return next((x["id"] for x in _deposees() if x["fichier"] == f), _nom(nom))

def _github(u):
    """(archive, sous-dossier) d'une adresse GitHub de dépôt, de dossier ou de fichier."""
    p = [x for x in urllib.parse.urlsplit(u).path.split("/") if x]
    if len(p) < 2: raise ValueError("Donne l'adresse d'un dépôt ou d'un dossier GitHub")
    d, r = p[0], p[1].removesuffix(".git"); b = p[3] if len(p) > 3 and p[2] in ("tree", "blob") else "HEAD"; s = "/".join(p[4:]) if len(p) > 4 else ""
    return "https://codeload.github.com/%s/%s/zip/%s" % (d, r, b), os.path.dirname(s) if s.lower().endswith(".md") else s

def ajouter(source, nom="", lire=None):
    """Range dans le dossier un fichier .md, un dossier, un .zip, ou ce que contient une adresse GitHub. Rend les titres ajoutés."""
    lire = lire or (lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "GUSTAVE"}), timeout=60).read(MAXI_ZIP + 1))
    d = dossier(); avant = {x["fichier"] for x in _deposees()}; t = tempfile.mkdtemp(prefix=".recoit-", dir=d)
    try:
        s = source.strip().strip("«»\"' ")
        if re.match(r"https?://", s):
            h = urllib.parse.urlsplit(s).hostname or ""
            if not s.startswith("https://"): raise ValueError("Adresse non protégée : il faut https://")
            if h.removeprefix("www.") == "github.com": u, sous = _github(s)
            elif s.split("?")[0].lower().endswith((".md", ".zip", ".skill")): u, sous = s, ""
            else: raise ValueError("Donne l'adresse d'un dépôt GitHub, d'un fichier .md ou d'un .zip")
            b = lire(u)
            if len(b) > MAXI_ZIP: raise ValueError("Trop gros : 40 Mo au plus")
            if b[:2] == b"PK":
                f = os.path.join(t, "a.zip"); open(f, "wb").write(b); o = os.path.join(t, "o"); _ouvrir_zip(f, o); S = os.listdir(o); base = os.path.join(o, S[0]) if len(S) == 1 else o
                base = os.path.join(base, *sous.split("/")) if sous else base
                if not os.path.realpath(base).startswith(os.path.realpath(o)) or not os.path.isdir(base): raise ValueError("Ce dossier n'existe pas dans le dépôt")
                L = sorted({os.path.dirname(x) for x in _trouver_partout(base)}); nom = nom or urllib.parse.urlsplit(s).path.strip("/").split("/")[1 if "github" in h else -1]
                if not L: raise ValueError("Je n'ai trouvé aucun fichier SKILL.md là-dedans")
                for x in L[:60]: shutil.copytree(x, _place(nom if x == base else os.path.basename(x)), ignore=shutil.ignore_patterns(".git", "node_modules"))
            else: ecrire_brut(nom or os.path.splitext(os.path.basename(urllib.parse.urlsplit(s).path))[0], b.decode("utf-8", "replace"))
        else:
            p = os.path.realpath(os.path.expanduser(s))
            if not os.path.exists(p): raise ValueError("Je ne trouve pas « %s »" % s)
            if os.path.isdir(p):
                if (os.path.realpath(d) + os.sep).startswith(p + os.sep): raise ValueError("Ce dossier contient déjà tes compétences")
                L = sorted({os.path.dirname(x) for x in _trouver_partout(p)})
                if not L: raise ValueError("Ce dossier ne contient pas de fichier SKILL.md")
                for x in L[:60]: shutil.copytree(x, _place(os.path.basename(x)), ignore=shutil.ignore_patterns(".git", "node_modules"))
            elif p.lower().endswith((".zip", ".skill")): shutil.copyfile(p, os.path.join(d, os.path.basename(p)))
            elif p.lower().endswith((".md", ".markdown", ".txt")):
                if os.path.getsize(p) > MAXI_FICHIER: raise ValueError("Fichier trop long")
                ecrire_brut(nom or os.path.splitext(os.path.basename(p))[0], open(p, encoding="utf-8", errors="replace").read())
            else: raise ValueError("Il me faut un fichier .md, un dossier avec SKILL.md, ou un .zip")
    except zipfile.BadZipFile: raise ValueError("Cette archive est abîmée")
    except urllib.error.HTTPError as e: raise ValueError("Adresse introuvable, ou dépôt privé" if e.code == 404 else "Le site répond %d" % e.code)
    finally: shutil.rmtree(t, ignore_errors=True)
    _cache.clear(); R = [x for x in _deposees() if x["fichier"] not in avant]
    if not R: raise ValueError("Je n'ai rien trouvé d'utilisable là-dedans")
    return R

def ecrire_brut(nom, t):
    p = _place(nom); os.makedirs(p)
    with open(os.path.join(p, "SKILL.md"), "w", encoding="utf-8", newline="\n") as f: f.write(t)

def _trouver_partout(d):
    R = []
    for c, ds, fs in os.walk(d):
        ds[:] = sorted(x for x in ds if x not in (".git", "node_modules", "__pycache__")); s = next((x for x in fs if x.lower() == "skill.md"), None)
        if s: R.append(os.path.join(c, s)); ds[:] = [x for x in ds if c == d]
        if len(R) >= 60: break
    return R

# --- les outils donnés aux modèles
def o_competence(nom, fichier=""):
    x = trouver(nom, [y for y in toutes() if y["actif"]])
    if not x: L = choisir(nom, 6); return "Aucune compétence de ce nom." + (" Proches : " + ", ".join(y["id"] for y in L) if L else "") + " Tu peux proposer à la personne d'en chercher une sur Internet (chercher_competence)."
    t = contenu(x, fichier)
    if fichier and not t: return "Ce fichier n'existe pas. Fichiers : " + (", ".join(annexes(x)) or "aucun")
    a = annexes(x) if not fichier else []; return "Compétence « %s » (%s)\n%s%s" % (x["titre"], ORIGINES[x["origine"]].lower(), t[:7000], "\nAutres fichiers : " + ", ".join(a[:30]) if a else "")

def o_ajouter_competence(source):
    try: R = ajouter(source)
    except (ValueError, OSError) as e: return "Erreur : %s" % e
    A = [x for x in R if x["alerte"]]; return "Compétence ajoutée : %s" % liste([x["titre"] for x in R[:8]]) + (" et %d autres" % (len(R) - 8) if len(R) > 8 else "") + ("\nÀ relire avant de l'allumer : « %s », %s." % (A[0]["titre"], A[0]["alerte"]) if A else "")

def o_apprendre(nom, methode, declencheurs=""):
    try: i = ecrire(nom, methode, "Façon de faire apprise : " + nom, declencheurs or nom, "apprise")
    except (ValueError, OSError) as e: return "Erreur : %s" % e
    return "Compétence apprise : %s" % next((x["titre"] for x in _deposees() if x["id"] == i), nom)
