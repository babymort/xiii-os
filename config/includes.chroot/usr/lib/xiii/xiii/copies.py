# OS XIII — essayer dans une copie du projet (T9), et la même demande à plusieurs IA, chacune dans sa copie (T10).
# La copie est un vrai dossier, à côté : Documents/GUSTAVE/Copies. Le projet n'est pas touché tant que la personne ne garde pas une copie. Dans un dépôt Git, c'est un « worktree » : rapide, et sans doublon de l'historique.
# Garder : seuls les fichiers changés dans la copie reviennent dans le projet. Si l'un d'eux a changé des deux côtés, rien n'est écrasé : GUSTAVE dit lesquels.
#   creer(f) → Fil    garder(f) → {faits}    jeter(f)        duel(f, question, IA) / etat_duel / choisir        Application développée par Matthieu Lamotte.
import json, os, re, secrets, shutil, threading, time
from . import changements as X, config, gustave as G
MAXI = 4                                                             # IA au plus dans un duel
_verrou = threading.RLock()
class Pas(ValueError):
    """Impossible, avec la raison."""

def _fic(): return os.path.join(G.DOSSIER, "copies.json")
def lire():
    with _verrou:                                                    # lire pendant une écriture : sous Windows, le fichier semblerait vide
        try: d = json.load(open(_fic(), encoding="utf-8")); return {"copies": dict(d.get("copies") or {}), "duels": dict(d.get("duels") or {})}
        except (OSError, ValueError): return {"copies": {}, "duels": {}}
def _ecrire(d): os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_fic(), d, 0o600, ensure_ascii=False)
def racine():
    from . import projet_ia as PI
    return os.path.join(os.path.dirname(PI.racine()), "Copies")
def de(i): return lire()["copies"].get(i)

def _dossier(ou, git, nom):
    """La copie elle-même, et l'état de départ."""
    from . import chantier as CH
    os.makedirs(racine(), exist_ok=True); b = re.sub(r"[^\w .()-]", "", os.path.basename(ou))[:40].strip(" .") or "Projet"; v = next(p for n in range(1, 1000) for p in [os.path.join(racine(), "%s, %s%s" % (b, nom, "" if n == 1 else " %d" % n))] if not os.path.exists(p)); ph = X._photo(ou, git)
    if ph is None: raise Pas("Ce dossier est trop gros pour être copié : plus de %d Mo ou de %d fichiers" % (X.TOTAL >> 20, X.NOMBRE))
    if git:
        if not ph["tete"]: raise Pas("Ce dépôt n'a encore aucun enregistrement : fais-en un premier")
        ok, t = CH.git(ou, "worktree", "add", "--detach", v, ph["tete"])
        if not ok: raise Pas("Git n'a pas pu faire la copie : %s" % t[-200:])
    else: os.makedirs(v)
    for r, e in ph["F"].items():                                     # dans un dépôt : seulement ce qui n'est pas encore enregistré
        p = os.path.join(v, *r.split("/"))
        if e is None:
            if git and os.path.exists(p): os.remove(p)
            continue
        os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(X.contenu(e))
    return v, X._photo(v, git)

def creer(f, nom="essai", messages=True):
    """Une conversation jumelle, dans une copie du projet."""
    from . import distance as D
    if f.occupe: raise Pas("Attends la fin de sa réponse")
    if de(f.id): raise Pas("Cette conversation travaille déjà dans une copie")
    ou, git = X.dossier(f)
    if not ou: raise Pas("Choisis d'abord un dossier de travail : c'est lui qui sera copié")
    v, base = _dossier(ou, git, nom); i = time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2); n = D.fil(i, True)
    n.d.messages = json.loads(json.dumps(f.d.messages)) if messages else n.d.messages; n.d.equipe = f.d.equipe; n.d.ias_hors = getattr(f.d, "ias_hors", None); n.d.dossier = v; n.titre = ("%s, %s" % (f.titre or os.path.basename(ou), nom))[:80]
    for m in n.d.messages: m.pop("changements", None)                # ils parlent des fichiers du projet, pas de la copie
    with _verrou: d = lire(); d["copies"][i] = {"de": f.id, "ou": v, "vers": ou, "git": git, "base": base, "n0": len(n.d.messages), "t": time.time()}; _ecrire(d)
    n.garder(); from . import espaces_travail; espaces_travail.suivre(f.id, i); return n

def bilan(c):
    """{fichier: [au départ, dans la copie]}, et ceux qui ont aussi changé dans le projet."""
    N = X._photo(c["ou"], c["git"])
    if N is None: raise Pas("La copie est devenue trop grosse pour être comparée")
    F = X._comparer(c["ou"], c["base"], N); C = []
    for r, (a, b) in F.items():
        x = X._disque({"ou": c["vers"]}, r); e = X._poser(x) if x is not None else None
        if e not in (a, b): C.append(r)
    return F, C
def garder(i, force=False):
    """Les changements de la copie reviennent dans le projet. Notés dans la conversation d'origine, donc annulables."""
    from . import distance as D
    c = de(i); f = D.fil(i)
    if not c: raise Pas("Cette conversation n'est pas dans une copie")
    if f and f.occupe: raise Pas("Attends la fin de sa réponse")
    with _verrou:
        F, C = bilan(c)
        if C and not force: raise Pas("Changé aussi dans le projet depuis : %s. Rien n'a été touché." % ", ".join(C[:6]))
        E = {}; p = {"ou": c["vers"]}
        for r, (_a, b) in F.items():
            x = X._disque(p, r); a = X._poser(x) if x is not None else None
            if a != b: E[r] = [a, b]
        o = D.fil(c["de"]) if E else None; k = X._creer(o.id, c["vers"], E) if o else None
        for r, (_a, b) in E.items(): X._mettre(p, r, X.contenu(b))
        if o:
            Z = [X._compte(*x) for x in E.values()]; n = {"id": k["id"], "n": len(E), "plus": sum(z[0] for z in Z), "moins": sum(z[1] for z in Z), "noms": [r.rsplit("/", 1)[-1] for r in list(E)[:3]]}
            M = [{k_: v for k_, v in m.items() if k_ not in ("changements", "duel", "coupe")} for m in f.d.messages[c.get("n0", len(f.d.messages)):]] if f else []          # ce qui s'est dit dans la copie rejoint la conversation
            if not M or M[-1]["role"] != "assistant": M += [{"role": "user", "content": "Garde la copie"}, {"role": "assistant", "content": "Les fichiers de la copie sont dans le projet."}]
            M[-1]["changements"] = n; o.d.messages += M; o.d.claude = None; o.garder()
    jeter(i); return {"faits": list(E), "vers": c["de"]}

def jeter(i, garde_fil=False):
    """La copie disparaît. Le projet, lui, n'a jamais changé."""
    from . import chantier as CH, distance as D, fils
    with _verrou:
        d = lire(); c = d["copies"].pop(i, None)
        if not c: raise Pas("Cette copie n'existe plus")
        r = os.path.realpath(c["ou"])
        if not r.startswith(os.path.realpath(racine()) + os.sep): raise Pas("Ce dossier n'est pas une copie")          # jamais autre chose que ce que GUSTAVE a créé
        f = D.fil(i)
        if f and f.occupe: f.d.arret.arreter()
        if c["git"]: CH.git(c["vers"], "worktree", "remove", "--force", c["ou"])
        shutil.rmtree(r, ignore_errors=True); _ecrire(d)
        if f and not garde_fil: fils.effacer(f)
        elif f: f.d.dossier = c["vers"] if os.path.isdir(c["vers"]) else ""; f.garder()

# --- la même demande à plusieurs
def possibles():
    from . import equipe as EQ, renfort as RF
    return [{"id": k, "nom": EQ.NOMS[k]} for k in ["gustave"] + [x for x in RF.actives() if not RF.repos(x)]]
def duel(f, question, L):
    """Chaque IA reçoit la même demande, dans sa copie si la conversation travaille dans un dossier. Elles avancent deux par deux."""
    from . import equipe as EQ, distance as D
    ok = {x["id"] for x in possibles()}; L = [k for k in dict.fromkeys(L) if k in ok][:MAXI]; q = question.strip()[:20000]
    if len(L) < 2: raise Pas("Choisis au moins deux IA")
    if not q: raise Pas("Écris ta demande")
    if f.occupe: raise Pas("Attends la fin de sa réponse")
    ou, _g = X.dossier(f); N = []
    for k in L:
        if ou: n = creer(f, EQ.NOMS[k])
        else:
            n = D.fil(time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2), True); n.d.messages = json.loads(json.dumps(f.d.messages)); n.titre = ("%s, %s" % (f.titre or q[:40], EQ.NOMS[k]))[:80]
        N.append({"fil": n.id, "ia": k})
    i = secrets.token_hex(5)
    with _verrou: d = lire(); d["duels"][i] = {"de": f.id, "q": q, "L": N, "t": time.time(), "fini": ""}; d["duels"] = dict(sorted(d["duels"].items(), key=lambda x: -x[1]["t"])[:20]); _ecrire(d)
    f.d.messages += [{"role": "user", "content": q}, {"role": "assistant", "content": "J'ai posé la question à %s." % EQ_liste([EQ.NOMS[k] for k in L]), "duel": i}]; f.garder(); f.E.clear()
    passe = threading.Semaphore(2)
    def un(x):
        with passe:
            n = D.fil(x["fil"], True); n.d.force = x["ia"]; n.demander(q, True)
            while n.occupe: time.sleep(.3)
    for x in N: threading.Thread(target=un, args=(x,), daemon=True).start()
    return {"id": i}
def EQ_liste(L): return L[0] if len(L) < 2 else ", ".join(L[:-1]) + " et " + L[-1]
def etat_duel(i):
    from . import distance as D, equipe as EQ
    d = lire()["duels"].get(i)
    if not d: raise Pas("Ce duel n'est plus là")
    R = []
    for x in d["L"]:
        f = D.fil(x["fil"]); M = f.d.messages if f else []; fait = bool(f and not f.occupe and M and M[-1]["role"] == "assistant" and any(m["role"] == "user" and m["content"] == d["q"] for m in M[-6:])); c = next((m["changements"] for m in reversed(M[-6:]) if m.get("changements")), None) if fait else None; dernier = next((e["texte"] for e in reversed(f.E) if e["t"] in ("outil", "etat")), "") if f and f.occupe else ""
        R.append({"fil": x["fil"], "ia": x["ia"], "nom": EQ.NOMS[x["ia"]], "etat": "parti" if not f else "attend" if f.attend else "travaille" if f.occupe else "fini" if fait else "file", "texte": M[-1]["content"][:20000] if fait else "", "dit": dernier[:120], "changements": c, "copie": x["fil"] in lire()["copies"], "garde": d["fini"] == x["fil"]})
    return {"id": i, "L": R, "fini": d["fini"]}
def choisir(i, fil):
    """La réponse gardée rejoint la conversation, ses fichiers le projet ; les autres copies sont jetées."""
    from . import distance as D, fils
    d = lire(); u = d["duels"].get(i)
    if not u or u["fini"]: raise Pas("Le choix est déjà fait")
    if fil not in [x["fil"] for x in u["L"]]: raise Pas("Cette réponse n'est pas dans ce duel")
    o, f = D.fil(u["de"]), D.fil(fil)
    if not o or not f: raise Pas("Cette conversation n'existe plus")
    if f.occupe: raise Pas("Elle n'a pas fini")
    r = {k: v for k, v in f.d.messages[-1].items() if k in ("content", "role", "renfort", "vues", "images", "plan")}; p = next((k for k, m in enumerate(o.d.messages) if m.get("duel") == i), None)
    if fil in d["copies"]:
        n = len(o.d.messages); garder(fil)
        if len(o.d.messages) > n: r["changements"] = o.d.messages[-1]["changements"]; o.d.messages[n:] = []
    if p is not None: o.d.messages[p] = r
    else: o.d.messages += [{"role": "user", "content": u["q"]}, r]
    o.d.claude = None; o.garder()
    for x in u["L"]:
        try: jeter(x["fil"]) if x["fil"] in lire()["copies"] else (lambda z: z and fils.effacer(z))(D.fil(x["fil"]))
        except (Pas, OSError): pass
    with _verrou: d = lire(); d["duels"].get(i, {})["fini"] = fil; _ecrire(d)
    return {"fil": o.id}

def panneau(): return {"ias": possibles(), "copies": {k: {"vers": c["vers"].replace(os.path.expanduser("~"), "~", 1), "de": c["de"]} for k, c in lire()["copies"].items()}}
def ordonner(c):
    from . import distance as D
    q = c.get("faire"); i = str(c.get("fil") or ""); f = D.fil(i) if re.fullmatch(r"[\w-]{1,40}", i) else None
    if q == "etat": return etat_duel(str(c.get("id")))
    if q == "choisir": return choisir(str(c.get("id")), i)
    if not f: raise Pas("Cette conversation n'existe plus")
    if q == "creer": return {"fil": creer(f).id}
    if q == "bilan": x = de(i); F, C = bilan(x) if x else ({}, []); return {"L": sorted(F), "conflits": C}
    if q == "garder": return garder(i, c.get("force") is True)
    if q == "jeter": x = de(i); jeter(i); return {"fil": x["de"]}
    if q == "duel": return duel(f, str(c.get("texte") or ""), [str(x) for x in c.get("ias") or []])
    raise Pas("Demande inconnue")
