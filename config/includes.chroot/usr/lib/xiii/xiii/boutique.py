# OS XIII — la boutique de compétences : des milliers de savoir-faire publiés sur GitHub sous licence libre, cherchés ici sans rien envoyer, ajoutés en un geste. Et celles que Claude a déjà sur ce PC.
#   panneau() / ordonner({faire})   chercher par nom ou par genre, installer, ajouter par lien, reprendre celles de Claude
# La liste (share/xiii/competences/boutique.json.gz) ne contient que des noms et des adresses : la recherche ne passe pas par GitHub, donc pas par sa limite. Une compétence se télécharge fichier par fichier, sans l'archive du dépôt.
# Elle passe le même contrôle que les autres (trouver_competences.py) : un texte, jamais un programme, aucun droit de plus. Ce qui contient des ordres suspects ne s'installe pas d'ici. Application développée par Matthieu Lamotte.
import functools, glob, gzip, hashlib, json, os, re, urllib.error, urllib.parse
from . import competences as K, gustave as G, trouver_competences as TR
from .francais import plat

@functools.lru_cache(1)
def liste():
    try: d = json.loads(gzip.open(os.path.join(K.donnees(), "boutique.json.gz")).read()); return d["L"], d.get("date", "")
    except (OSError, ValueError, KeyError): return [], ""
def _id(x): return TR._cle(x["r"], x["p"])
def installees():
    R = set()
    for x in K._deposees():
        try: o = json.load(open(os.path.join(os.path.dirname(x["fichier"]), ".origine.json"), encoding="utf-8")); R.add((o.get("depot"), o.get("dossier") or ""))
        except (OSError, ValueError, AttributeError): continue
    return R
def chercher(q="", genre="", n=60):
    L, _d = liste(); M = list(dict.fromkeys(TR.mots_cles(q) + [m for m in re.findall(r"[a-z0-9+#.]{3,}", plat(q)) if m not in TR.CREUX])); R = []
    for i, x in enumerate(L):
        if genre and x["g"] != genre: continue
        nom, dit = x["n"], plat(x["d"]); s = sum((6 if m == nom else 4 if re.search(r"(?:^|-)%s" % re.escape(m), nom) else 0) + (1.5 if m in dit else 0) for m in M)
        if M and not s: continue
        R.append((-s, x["r"].startswith("sickn33"), x["s"] > 6, i, x))
    R.sort(key=lambda y: y[:4]); return [y[4] for y in R[:n]], len(R)
def fiche(x, la=()): return {"id": _id(x), "nom": TR_titre(x["n"]), "dit": x["d"], "depot": x["r"], "dossier": x["p"], "licence": x["l"], "genre": x["g"], "programmes": x["s"], "la": (x["r"], x["p"]) in la}
def TR_titre(n): t = n.replace("-", " "); return t[:1].upper() + t[1:]

# ---------------------------------------------------------------- télécharger sans l'archive du dépôt
def _brut(depot, chemin): return TR._lire("https://raw.githubusercontent.com/%s/HEAD/%s" % (depot, urllib.parse.quote(chemin)), K.MAXI_FICHIER)
def prendre(depot, dossier, licence=""):
    """Pose la compétence et les textes qu'elle cite dans la quarantaine, prête pour le contrôle habituel. Rend son identifiant."""
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", depot) or re.search(r"(?:^|/)\.\.(?:/|$)|[\\:\x00-\x1f]", dossier): raise TR.Pas("Adresse incorrecte")
    pre = dossier.strip("/") + "/" if dossier.strip("/") else ""; t = None
    for n in ("SKILL.md", "skill.md"):
        try: t = _brut(depot, pre + n).decode("utf-8", "replace"); break
        except urllib.error.HTTPError: continue
        except OSError as e: raise TR.Pas("Je n'arrive pas à joindre GitHub.") from e
    if not t: raise TR.Pas("Cette compétence a changé de place sur GitHub.")
    C, _c = K.entete(t); F = {"SKILL.md": t}; file = [t]
    while file and len(F) < 40:                                       # les fichiers qu'elle cite, puis ceux que ceux-là citent
        for f in re.findall(r"(?:\]\(|`|\s|^)((?:\./)?(?:[\w-]+/){0,3}[\w.-]+\.(?:md|txt|csv|json|ya?ml))\b", file.pop(0), re.M):
            f = f.removeprefix("./")
            if f in F or len(F) >= 40 or f.lower() in ("readme.md", "package.json", "claude.md", "agents.md") or ".." in f: continue
            try: y = _brut(depot, pre + f).decode("utf-8", "replace"); F[f] = y; file.append(y) if f.endswith(".md") else None
            except OSError: continue
    x = {"id": TR._cle(depot, dossier), "depot": depot, "dossier": dossier, "nom": C.get("name") or os.path.basename(dossier) or depot.split("/")[1], "description": (C.get("description") or "").strip(), "texte": t, "licence": licence or C.get("license") or "", "date": "", "etoiles": 0, "programmes": 0, "autres": 0, "octets": sum(len(y) for y in F.values()),
         "adresse": "https://github.com/%s/tree/HEAD/%s" % (depot, dossier), "version": hashlib.sha256("".join(F[k] for k in sorted(F)).encode()).hexdigest()[:40], "jetes": []}
    x["note"], x["avis"] = TR.convient(x); d = os.path.join(TR.quarantaine(), x["id"])
    import shutil
    with TR._verrou:
        shutil.rmtree(d, ignore_errors=True)
        for f, y in F.items():
            p = os.path.join(d, *f.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as o: o.write(y)
        x["controle"] = TR._examen(x, d); TR._props[x["id"]] = x
    return x["id"]
def installer(depot, dossier, licence="", sur=False):
    i = prendre(depot, dossier, licence); x = TR._props[i]
    if x["controle"]["alerte"] and not sur: return {"arelire": dict(TR.fiche(x), texte=x["texte"][:20000], **x["controle"])}          # des ordres suspects : elle se lit d'abord
    y = TR.installer(i); return {"titre": y["titre"], "avis": x["avis"]}

# ---------------------------------------------------------------- celles de Claude, déjà sur ce PC
def _claude():
    """Les dossiers de compétences de Claude Code et de Claude pour le bureau."""
    h = os.path.expanduser("~"); R = {}
    for m in (".claude/skills/*", ".claude/skills/*/*", ".claude/plugins/**/skills/*", ".claude/plugins/**/.claude/skills/*", ".agents/skills/*", ".codex/skills/*", "AppData/Roaming/Claude/**/skills/*", "Library/Application Support/Claude/**/skills/*"):
        for p in glob.iglob(os.path.join(h, *m.split("/")), recursive=True):
            f = next((os.path.join(p, n) for n in ("SKILL.md", "skill.md") if os.path.isfile(os.path.join(p, n))), "")
            if f and not os.path.islink(p): R.setdefault(os.path.basename(p).lower(), p)
            if len(R) >= 600: return R
    return R
def _titres(): return {K._nom(x["titre"]) for x in K.toutes()}
def claude(): T = _titres(); return [{"nom": TR_titre(n), "id": n, "la": K._nom(n) in T} for n in sorted(_claude())]
def reprendre_claude(noms=None):
    D = _claude(); T = _titres(); R = []; rates = 0
    for n, p in D.items():
        if noms is not None and n not in noms or K._nom(n) in T: continue
        try: R += K.ajouter(p)
        except (OSError, ValueError): rates += 1
    return {"ajoutees": len(R), "rates": rates, "alertes": sum(bool(x["alerte"]) for x in R)}

def panneau(q="", genre=""):
    L, n = chercher(q, genre); la = installees(); A, date = liste(); G_ = {}
    for x in A: G_[x["g"]] = G_.get(x["g"], 0) + 1
    C = claude(); return {"L": [fiche(x, la) for x in L], "n": n, "total": len(A), "date": date, "genres": sorted(G_.items(), key=lambda x: (x[0] == "Autre", -x[1])), "claude": {"n": len(C), "neuves": [x for x in C if not x["la"]][:400]}, "installees": len(la)}
def ordonner(c):
    f = c.get("faire"); q, g = str(c.get("q") or "")[:120], str(c.get("genre") or "")
    from . import accords as A
    if f == "chercher": return panneau(q, g)
    if A.arrete(): raise ValueError("Tout est arrêté")
    if f == "installer": r = installer(str(c.get("depot")), str(c.get("dossier") or ""), str(c.get("licence") or "")[:30], c.get("sur") is True)
    elif f == "lien": R = K.ajouter(str(c.get("lien") or "")); r = {"titre": ", ".join(x["titre"] for x in R[:4]), "avis": "%d ajoutée%s." % (len(R), "s" * (len(R) > 1)) + (" Une ou plusieurs attendent que tu les relises : elles contiennent des ordres suspects." if any(x["alerte"] for x in R) else "")}
    elif f == "claude": r = reprendre_claude(c.get("noms") if isinstance(c.get("noms"), list) else None)
    else: raise ValueError("Demande inconnue")
    if r.get("titre"): A.noter("Ce PC", "Compétence installée", r["titre"])
    return dict(panneau(q, g), fait=r)
