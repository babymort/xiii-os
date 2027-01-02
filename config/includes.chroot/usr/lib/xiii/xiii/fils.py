# OS XIII — ce qu'on fait d'une conversation de GUSTAVE en plus d'y répondre, depuis sa page (distance.Fil en est une).
#   chercher("lumière concert")       les conversations qui en parlent, avec le passage
#   etat(f) / ordonner(f, c)          qui répond ici (GUSTAVE ou Claude), voir le plan avant d'agir, sans trace ; reprendre une question, changer de version, renommer, effacer
# Une question reprise garde l'ancienne suite : rien n'est perdu, on passe de l'une à l'autre. Ce que GUSTAVE a déjà fait sur le PC, lui, ne se défait pas ainsi (« annule » le fait).
# Application développée par Matthieu Lamotte.
import glob, json, os, re
from . import config, gustave as G
from .francais import plat

VERSIONS = 6
def chercher(q, n=40):
    """[{id, titre, date, extrait}] : tous les mots doivent s'y trouver, dans le titre ou dans ce qui s'est dit. Les plus récentes d'abord."""
    from .cerveau import HISTO
    M = [m for m in re.findall(r"[\w'’-]+", plat(q)) if len(m) > 1][:8]; R = []
    if not M: return []
    for f in sorted(glob.glob(HISTO + "/*.json"), key=os.path.getmtime, reverse=True)[:2000]:
        try: d = json.load(open(f, encoding="utf-8")); T = [d.get("titre", "")] + [m.get("content") or "" for m in d["messages"] if m["role"] in ("user", "assistant")]
        except (OSError, ValueError, KeyError, TypeError): continue
        P = [plat(t) for t in T]
        if not all(any(m in p for p in P) for m in M): continue
        i = max(range(len(P)), key=lambda k: (sum(m in P[k] for m in M), -k)); k = min((P[i].find(m) for m in M if m in P[i]), default=0); a = max(0, k - 40); t = re.sub(r"\s+", " ", T[i][a:a + 150]).strip()
        R.append({"id": os.path.basename(f)[:-5], "titre": d.get("titre", "Conversation"), "date": int(os.path.getmtime(f)), "extrait": ("…" if a else "") + t + ("…" if a + 150 < len(T[i]) else "")})
        if len(R) >= n: break
    return R

QUI = ("", "claude", "auto")
def defaut():
    """Qui répond dans une conversation neuve, dit avec l'ancien mot (téléphone, versions d'avant)."""
    from . import equipe
    return equipe.avec()

def etat(f=None):
    """Ce que la page montre de la conversation : qui y répond, et comment."""
    from . import aiguillage as AG, avec_claude as AC, equipe, moteurs as MT, renfort as RF
    r = RF.repos("claude") if AC.possible() else 0; d = f.d if f else None
    return {"claude": AC.possible(), "claude_modele": AC.MODELES[AC.modele()][0], "revient": RF.heure(r) if r else "", "defaut": defaut(), "jauge": AG.jauge() if AC.possible() else [], "reserve": AG.reserve(), "avec": d.avec if d else defaut(), "equipe": equipe.montrer(d), "locaux": MT.locaux(d), "plan": bool(d and d.plan_dabord), "prive": bool(d and d.prive)}

def regler(f, c):
    from . import avec_claude as AC, equipe
    d = f.d
    if "equipe" in c: equipe.regler(c["equipe"] or [], d)              # la liste de cette conversation ; vide : elle reprend les réglages
    elif "avec" in c:
        if c["avec"] in ("claude", "auto") and not AC.possible(): raise ValueError("Claude n'est pas encore relié : GUSTAVE › Réglages › Comptes d'IA")
        d.avec = c["avec"] if c["avec"] in QUI else ""
    if "sans" in c: d.ias_hors = [str(x)[:80] for x in c["sans"] if isinstance(x, str)][:60] if isinstance(c["sans"], list) else []          # les modèles décochés ; un modèle installé plus tard est donc coché
    if "plan" in c: d.plan_dabord = c["plan"] is True
    if c.get("prive") is True and len(d.messages) == 1: d.prive = True          # se choisit au début : ce qui est déjà gardé ne s'efface pas en route
    f.garder()

def _tetes(m): return m.get("autres") or []
def _poser(d, i, suites, rang):
    """Met en place la version « rang » de la question i ; les autres attendent, rangées avec elle."""
    s = suites[rang]; q = {k: v for k, v in s[0].items() if k not in ("autres", "rang")}; A = [[{k: v for k, v in x[0].items() if k not in ("autres", "rang")}] + x[1:] for j, x in enumerate(suites) if j != rang]
    if A: q.update(autres=A, rang=rang)
    d.messages[i:] = [q] + s[1:]; d.claude = None                     # le fil de Claude ne vaut plus : la conversation lui sera racontée
def suites(d, i):
    m = d.messages[i]; S = [list(x) for x in _tetes(m)]; S.insert(m.get("rang", len(S)), d.messages[i:]); return S

def reprendre(f, n, texte):
    """Repose la question n, telle quelle ou changée. Rend le texte à demander ; l'ancienne suite est gardée."""
    d = f.d; i = n + 1
    if not 0 < i < len(d.messages) or d.messages[i]["role"] != "user": raise ValueError("Cette question n'est plus là")
    t = texte.strip() or d.messages[i]["content"]; J = re.findall(r"^Fichier joint : .+$", d.messages[i]["content"], re.M)
    if texte.strip() and J and "Fichier joint : " not in t: t += "\n" + "\n".join(J)
    f.versions = suites(d, i)[-(VERSIONS - 1):]; d.messages[i:] = []; d.claude = None; return t
def raccrocher(f, base):
    """Après la nouvelle réponse : les anciennes suites se rangent avec la question."""
    V, f.versions = getattr(f, "versions", None), None
    if V and base < len(f.d.messages) and f.d.messages[base]["role"] == "user": f.d.messages[base].update(autres=V, rang=len(V))
    elif V: _poser(f.d, base, V, len(V) - 1)                          # arrêté avant d'avoir commencé : on remet ce qu'il y avait
def version(f, n, rang):
    d = f.d; i = n + 1
    if not 0 < i < len(d.messages) or not _tetes(d.messages[i]): raise ValueError("Cette question n'a pas d'autre version")
    S = suites(d, i)
    if not isinstance(rang, int) or not 0 <= rang < len(S): raise ValueError("Cette version n'existe pas")
    _poser(d, i, S, rang); f.garder()

def renommer(f, titre):
    t = re.sub(r"\s+", " ", str(titre or "")).strip()[:80]
    if not t: raise ValueError("Donne un nom à cette conversation")
    f.titre = t
    if f.occupe: return                                              # il répond : le nom sera gardé avec la réponse
    m = os.path.getmtime(f.fichier) if os.path.exists(f.fichier) else 0; f.garder()
    if m and os.path.exists(f.fichier): os.utime(f.fichier, (m, m)); f.lu = os.stat(f.fichier).st_mtime_ns          # un nouveau nom ne la fait pas remonter dans la liste

def _epingles(): return os.path.join(G.DOSSIER, "epingles.json")
def epinglees():
    try: L = json.load(open(_epingles(), encoding="utf-8")); return [x for x in L if isinstance(x, str)] if isinstance(L, list) else []
    except (OSError, ValueError): return []
def epingler(i, on):
    """En haut de la liste, dans l'ordre où elles ont été épinglées."""
    L = [x for x in epinglees() if x != i]; os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_epingles(), L + [i] if on else L)
def _rangees(): return os.path.join(G.DOSSIER, "archivees.json")
def archivees():
    try: L = json.load(open(_rangees(), encoding="utf-8")); return [x for x in L if isinstance(x, str)] if isinstance(L, list) else []
    except (OSError, ValueError): return []
def archiver(i, on):
    """Hors de la liste, sans rien effacer. Lui reparler la fait revenir."""
    L = [x for x in archivees() if x != i]; os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_rangees(), L + [i] if on else L)
    if on and i in epinglees(): epingler(i, False)
def _dossiers(): return os.path.join(G.DOSSIER, "rangement.json")
def dossiers():
    """{conversation: nom du dossier}"""
    try: D = json.load(open(_dossiers(), encoding="utf-8")); return {k: v for k, v in D.items() if isinstance(v, str) and v and re.fullmatch(r"[\w-]{1,40}", k)} if isinstance(D, dict) else {}
    except (OSError, ValueError): return {}
def classer(i, nom):
    """Un dossier existe tant qu'il contient quelque chose. Un nom vide : elle en sort."""
    nom = re.sub(r"\s+", " ", str(nom or "")).strip()[:40]; D = dossiers(); nom = next((v for v in D.values() if plat(v) == plat(nom)), nom); D.pop(i, None)
    if nom: D[i] = nom
    os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_dossiers(), D, ensure_ascii=False); return nom
def renommer_dossier(nom, neuf):
    neuf = re.sub(r"\s+", " ", str(neuf or "")).strip()[:40]; D = {k: neuf if v == nom else v for k, v in dossiers().items()}; config.ecrire_json(_dossiers(), {k: v for k, v in D.items() if v}, ensure_ascii=False)
def fusionner(f, autre):
    """Une conversation neuve avec les deux, la plus ancienne d'abord. Les deux d'origine vont dans les archives : rien n'est perdu."""
    from . import distance as D, projet_ia as PI
    import secrets, time
    if autre == f.id or not D.CID.fullmatch(str(autre or "")): raise ValueError("Choisis une autre conversation")
    g = D.fil(autre)
    if not g: raise ValueError("Cette conversation n'est plus là")
    if PI.est(f.id) or PI.est(g.id): raise ValueError("Un projet garde sa propre conversation")
    if g.occupe or f.occupe: raise ValueError("Attends la fin de la réponse en cours")
    if f.d.prive or g.d.prive: raise ValueError("Une conversation sans trace ne se fusionne pas")
    g.relire(); A, B = sorted((f, g), key=lambda x: x.id); n = time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2); h = D.fil(n, True)
    h.d.messages = [h.d.messages[0]] + json.loads(json.dumps(A.d.messages[1:] + B.d.messages[1:])); h.d.dossier = A.d.dossier if A.d.dossier == B.d.dossier else ""; h.titre = ("%s + %s" % (A.titre or "Conversation", B.titre or "Conversation"))[:80]; h.garder()
    c = dossiers(); c.get(f.id) and classer(n, c[f.id])
    from . import espaces_travail; espaces_travail.suivre(f.id, n)
    for x in (A, B): archiver(x.id, True)
    return n
def ranger(L, aussi=()):
    """La liste des conversations, les épinglées devant. Une épinglée trop ancienne pour les cent dernières est relue."""
    from .cerveau import HISTO
    E = epinglees(); la = {x["id"]: x for x in L}; C = dossiers()
    for i in [*E, *C, *aussi]:
        if i in la or not re.fullmatch(r"[\w-]{1,40}", i): continue
        p = os.path.join(HISTO, i + ".json")
        try: la[i] = {"id": i, "titre": json.load(open(p, encoding="utf-8")).get("titre", "Conversation"), "date": int(os.path.getmtime(p)), "occupe": False}
        except (OSError, ValueError, AttributeError): pass
    L = L + [la[i] for i in dict.fromkeys([*C, *aussi]) if i in la and i not in {x["id"] for x in L}]
    from . import projet_ia as PI
    Z = set(archivees()); return [dict(x, **({"projet": True} if PI.est(x["id"]) else {}), **({"archivee": True} if x["id"] in Z else {}), **({"dossier": C[x["id"]]} if x["id"] in C else {})) for x in [dict(la[i], epingle=True) for i in E if i in la] + [x for x in L if x["id"] not in E]]

def dans_copie(i):
    from . import copies
    c = copies.de(i); return c["vers"].replace(os.path.expanduser("~"), "~", 1) if c else ""
def dans_deroule(i):
    from . import deroules
    return any((x.get("cours") or {}).get("fil") == i for x in deroules.lire() if x["id"] in deroules._vifs)
def effacer(f):
    """La conversation, et le fil que Claude Code en gardait sur ce PC. Et sa copie du projet, si elle en avait une."""
    from . import copies, distance as D
    if copies.de(f.id): copies.jeter(f.id, True)
    c = (f.d.claude or {}).get("fil", "")
    if re.fullmatch(r"[0-9a-f-]{36}", c):
        for p in glob.glob(os.path.join(os.path.expanduser("~"), ".claude", "projects", "*", c + ".jsonl")): os.remove(p)
    if os.path.exists(f.fichier): os.remove(f.fichier)
    if f.id in epinglees(): epingler(f.id, False)
    if f.id in archivees(): archiver(f.id, False)
    if f.id in dossiers(): classer(f.id, "")
    from . import espaces_travail; espaces_travail.de(f.id) and espaces_travail.mettre(f.id, "")
    from . import changements, projet_ia; projet_ia.oublier(f.id); changements.oublier(f.id)
    with D._verrou: D._fils.pop(f.id, None)
