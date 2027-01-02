# OS XIII — ALPHA GUSTAVE : tous les modèles de GUSTAVE au travail ensemble, sous un chef.
# Un modèle seul répond d'un trait. ALPHA fait comme une équipe : il comprend, partage, fait faire, fait relire par un autre, corrige, puis rend.
#   équipe      le chef (le plus fort modèle disponible, ou celui choisi dans « Mon GUSTAVE »), les spécialistes, les PC reliés, et les comptes que la personne a branchés
#   au_besoin   Faible : le modèle de base suffit. Moyen : le meilleur modèle répond. Fort et Maximum : mener()
#   mener       plan, parts, assemblage, relecture par un autre modèle, corrections. Au Maximum, trois versions indépendantes sont comparées.
# ALPHA n'a aucun droit de plus : les outils, les accords et le journal restent ceux de GUSTAVE. Si un modèle lâche, un autre prend sa part.
# Ce qu'il n'est pas : une copie de Claude. Sa force est celle des modèles présents, plus la méthode (methode.py) et la relecture.
# Application développée par Matthieu Lamotte.
import json, os, re, sys, time
from . import config, effort as EF, gustave as G, methode as ME, moteurs as MT
from .francais import plat

NOM = "ALPHA GUSTAVE"
JOURNAL = os.path.join(G.DOSSIER, "alpha.json")
def actif(): return G.reglage().get("alpha") is True
def regler(oui): G.regler(alpha=bool(oui)); return bool(oui)

# du moins au plus fort, d'après la taille, l'âge et l'usage annoncé ; « Comparer deux modèles » permet de le vérifier chez soi
RANG = ("mini gemma-e2b leger gemma-e4b ministral-8b phi-14b ministral-14b gemma-12b standard gpt-oss-20b glm-flash inkling-mini north-code gemma-26b coder-30b devstral-24b puissant gemma-31b muse-30b qwen-27b "
        "coder-next muse15-30b qwen4-35b gpt-oss-120b qwen-122b glm-flash-5 glm-flash-5g deepseek-4 deepseek-4g").split()
def force(k):
    if k in RANG: return RANG.index(k)
    p = G.PAR_CLE.get(k); return 0 if not p else sum(p[4] > G.PAR_CLE[x][4] for x in RANG if x in G.PAR_CLE) - .5        # un modèle ajouté par la personne : à sa taille

# ---------------------------------------------------------------- l'équipe
def _base(): p = G.PAR_CLE.get(G.lire_etat().get("actif")) or G.palier(); return p[0], p[1]
def _compte(metier, d):
    from . import renfort as RF
    v = MT.choisi(metier); i = v[7:] if v.startswith("compte:") else ""
    return {"par": "compte", "id": i, "modele": MT.COMPTES[i]} if i and i in RF.actives() and RF.reglage()["mode"] != "non" and not getattr(d, "origine", "") else None
def chef(d=None):
    """Le modèle qui mène : celui choisi, sinon le plus fort présent ici ou sur un PC relié. None : le modèle de base."""
    x = _compte("chef", d) or MT.prendre("chef")
    if x or MT.choisi("chef"): return x
    ici = force(_base()[0]); L = [k for k in G.PAR_CLE.tous() if k not in MT.sans() and k in RANG and force(k) > ici and MT.present(k) and MT.cohabite(G.PAR_CLE[k]) and k not in MT.etat().get("erreurs", {})]
    from . import emprunt
    if L: return MT.fiche_moteur(max(L, key=force), "chef")
    return emprunt.prendre()
def equipe(d=None):
    """{rôle: moteur ou None pour le modèle de base}"""
    c = chef(d); R = {"chef": c}
    for m in ("code", "reflechir", "ecrire", "voir"): R[m] = _compte(m, d) or (MT.prendre(m) if MT.choisi(m) or m == "voir" or not c else None) or (c if m != "voir" else None)          # sans choix de sa part, le chef garde la main : changer de modèle à chaque étape coûte plus qu'il ne rapporte
    return R
def nom_de(o): return _base()[1] if o is None else o.get("modele") or o.get("nom") or "?"
def _cle(o): return "base" if o is None else o.get("id") or o.get("cle") or nom_de(o)
def capable(E=None):
    """Y a-t-il au moins un modèle assez fort pour mener ? Un petit modèle seul ne sait ni planifier ni relire."""
    E = E or equipe(); return any(o is not None and (o["par"] in ("compte", "ligne") or not G.petit(o.get("cle") or "standard")) for o in E.values()) or not G.petit(_base()[0])
def relecteur(E, auteur):
    """Un autre modèle que l'auteur, le plus réfléchi possible. À défaut, le même : il relit moins bien, mais les calculs et le code sont contrôlés à part."""
    for m in ("reflechir", "chef", "code", "ecrire"):
        if E[m] is not None and E[m]["par"] != "compte" and _cle(E[m]) != _cle(auteur) and not (E[m]["par"] == "ici" and G.petit(E[m]["cle"])): return E[m]
    return None if auteur is not None and not G.petit(_base()[0]) else auteur

# ---------------------------------------------------------------- parler à un membre
def _lire_json(t):
    t = re.sub(r"^```\w*|```$", "", (t or "").strip(), flags=re.M); i = t.find("{")
    if i < 0: return {}
    try: x = json.JSONDecoder().raw_decode(t[i:])[0]; return x if isinstance(x, dict) else {}
    except ValueError: return {}
def dire(d, o, systeme, demande, niveau="faible", fil=(), schema=None, maxi=4000, voir=False, temperature=None):
    """Ce que répond ce membre de l'équipe, en texte. « » s'il n'a pas pu : l'appelant passe à un autre."""
    from . import cerveau as C, emprunt as EM, renfort as RF
    if o is not None and o["par"] == "compte":
        r, raison = RF.confier(d, demande, [o["id"]], RF.reglage()["mode"] != "auto" or bool(RF.PERSO.search(plat(demande))), "ALPHA lui confie une part du travail.\n")
        if not r and raison: d.ecran.outil("%s : je fais cette part sans lui" % (raison if raison != "refus" else "Non"))
        d.renfort = ""; return r or ""                               # la réponse finale est celle de l'équipe
    from . import moteur_ici
    o = o or moteur_ici.actif(); L = [{"role": "system", "content": systeme}, *fil, {"role": "user", "content": demande}]; plus = {} if temperature is None else {"temperature": temperature}
    if schema and (o is None or o["par"] in ("ici", "moteur")): plus["response_format"] = {"type": "json_schema", "json_schema": {"name": "reponse", "schema": schema}}
    d.prete = o
    try: return C.nettoyer(d.appeler(L, None, False, voir, max_tokens=maxi, niveau=niveau, plus=plus).get("content"))
    except EM.Perdu: return ""
    except (OSError, RuntimeError, KeyError, ValueError) as e: d.ecran.outil("%s : %s" % (nom_de(o), str(e)[:160])); return ""
    finally: d.prete = None

# ---------------------------------------------------------------- mener un travail
PARTS = {"chercher": "Recherche", "code": "Code", "reflechir": "Réflexion", "ecrire": "Écriture"}
_T = {"type": "string"}
PLAN = {"type": "object", "properties": {"but": _T, "criteres": {"type": "array", "items": _T, "maxItems": 7}, "etapes": {"type": "array", "minItems": 1, "maxItems": 6, "items": {
    "type": "object", "properties": {"metier": {"type": "string", "enum": list(PARTS)}, "faire": _T, "rendre": _T}, "required": ["metier", "faire", "rendre"]}}}, "required": ["but", "criteres", "etapes"]}
AVIS = {"type": "object", "properties": {"problemes": {"type": "array", "maxItems": 8, "items": {"type": "object", "properties": {"gravite": {"type": "string", "enum": ["bloquant", "important", "detail"]}, "ou": _T, "quoi": _T}, "required": ["gravite", "ou", "quoi"]}}}, "required": ["problemes"]}
CHOIX = {"type": "object", "properties": {"meilleure": {"type": "integer", "minimum": 1, "maximum": 3}, "raison": _T, "a_reprendre": {"type": "array", "items": _T, "maxItems": 5}}, "required": ["meilleure", "raison", "a_reprendre"]}

MENER = "Tu es ALPHA GUSTAVE, le chef d'une équipe de modèles. Tu parles français. Tu organises le travail, tu ne le fais pas encore."
DEMANDER_PLAN = """Voici ce que demande la personne :
<demande>
%s
</demande>

Prépare le travail, en JSON :
- but : ce qu'elle veut obtenir, en une phrase.
- criteres : à quoi on verra que c'est réussi. Reprends chaque contrainte qu'elle a donnée, même petite. Rien d'inventé.
- etapes : de une à six parts, dans l'ordre. Une seule si le travail est simple. Pour chacune : metier (chercher : une information récente ou à vérifier sur Internet ; reflechir : analyser, calculer, comparer, décider ; ecrire : un texte ; code : un programme), faire (la consigne complète pour quelqu'un qui n'a pas lu la demande), rendre (ce qu'il doit donner)."""
PART = """La demande complète de la personne :
<demande>
%s
</demande>
Le but : %s
%s
Ta part, et seulement elle : %s
Ce que tu rends : %s"""
ASSEMBLER = """La demande de la personne :
<demande>
%s
</demande>

Ce que l'équipe a préparé :
%s

Écris maintenant la réponse à lui donner. Elle doit remplir ces critères :
%s
Garde ce qui est juste, enlève les répétitions, ne parle ni de l'équipe ni des étapes. Si deux parts se contredisent, tranche et dis pourquoi en une phrase. Si une information manque, dis-le."""
RELIRE = """Tu relis le travail d'un autre. Ton rôle est de trouver ce qui est faux, ce qui manque et ce qui ne marcherait pas. Le style compte moins.

La demande :
<demande>
%s
</demande>
Les critères :
%s

Le travail à relire :
<travail>
%s
</travail>

Ce qu'il faut regarder :
%s

Rends en JSON la liste « problemes ». Pour chacun : gravite (bloquant : la réponse est fausse ou inutilisable ; important : une contrainte oubliée ou une erreur ; detail), ou (l'endroit, recopié), quoi (ce qui ne va pas et la correction). Une liste vide si tout est bon : n'invente pas de défaut."""
CORRIGER = """La demande :
<demande>
%s
</demande>

Ta version :
<version>
%s
</version>

Un relecteur a trouvé :
%s

Rends la version corrigée, entière. Vérifie chaque remarque : si l'une est fausse, ignore-la. Ne change pas ce qui était bon, et ne parle pas de la relecture."""

COMPLEXE = re.compile(r"\b(?:puis|ensuite|en plus|ainsi que|etape|plan|dossier|etude|strategie|projet|comparatif|budget|planning|cahier des charges|de a a z|complet\w*|detaill\w*)\b")
def complexe(texte, niveau): return niveau == "maximum" or len(texte) > 350 or len(COMPLEXE.findall(plat(texte))) > 1 or len(re.findall(r"(?m)^\s*(?:[-*•]|\d+[.)])\s", texte)) > 1

def _fil(d): 
    L = [{"role": m["role"], "content": m["content"][:3000]} for m in d.messages[1:-1] if m["role"] in ("user", "assistant") and m.get("content")][-6:]
    while L and L[0]["role"] != "user": del L[0]
    return L
def _noter(**kv):
    try: L = json.load(open(JOURNAL, encoding="utf-8"))
    except (OSError, ValueError): L = []
    try: os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(JOURNAL, ([kv] + (L if isinstance(L, list) else []))[:20], 0o600, ensure_ascii=False)
    except OSError as e: print("alpha :", e, file=sys.stderr)

def chercher(d, quoi):
    """Une recherche sur Internet, comme le fait l'outil de GUSTAVE : lecture seule, notée au journal."""
    from . import registre as J
    o = next((o for o in d.outils if o[0] == "chercher_web"), None)
    return J.executer(o, {"question": quoi[:300]}, "ALPHA cherche : " + quoi[:120], None, d.ecran.outil, d.lot)[0] if o else ""

def _versions(d, E, m, systeme, demande, niveau, fil, stop):
    """Au Maximum : trois versions écrites sans se voir, puis le chef garde la meilleure et note ce que les autres ont de mieux."""
    V, vus = [], []
    for o, t in ((E[m], .3), (relecteur(E, E[m]), .5), (E["chef"], .9)):
        if stop() or o is not None and o["par"] == "compte" and V: break
        if _cle(o) in vus and t < .9: continue
        d.ecran.etat("Version %d" % (len(V) + 1)); r = dire(d, o, systeme, demande, niveau, fil, temperature=t); vus.append(_cle(o))
        if r: V.append((o, r))
    if len(V) < 2: return (V[0] if V else (None, "")) + ([],)
    d.ecran.etat("Je compare les versions")
    x = _lire_json(dire(d, relecteur(E, V[0][0]) or E["chef"], MENER, "Demande :\n<demande>\n%s\n</demande>\n\n%s\n\nLaquelle répond le mieux et le plus juste ? Refais les calculs toi-même avant de choisir. Rends en JSON : meilleure (son numéro), raison, a_reprendre (ce que les autres versions ont de juste et que la meilleure n'a pas)." % (
        demande[:6000], "\n\n".join("<version numero=\"%d\">\n%s\n</version>" % (i, r[:7000]) for i, (_o, r) in enumerate(V, 1))), "moyen", schema=CHOIX, maxi=900))
    i = x.get("meilleure"); i = i - 1 if type(i) is int and 0 < i <= len(V) else 0
    return V[i] + ([str(y) for y in x.get("a_reprendre") or [] if str(y).strip()][:5],)

def mener(d, texte, contexte="", E=None):
    """Le travail d'équipe. Rend la réponse, ou None si personne n'a pu."""
    E = E or equipe(d); n = d.niveau; t0 = time.time(); stop = d.arret.is_set; fil = _fil(d); q = "\n\n".join(x for x in (texte, contexte) if x)
    metier = MT.metier(texte, getattr(d, "metier", "")); metier = metier if metier in ("code", "ecrire", "reflechir") else "reflechir"
    d.ecran.outil("ALPHA : %s mène%s" % (nom_de(E["chef"]), "".join(", " + x for x in dict.fromkeys(nom_de(E[m]) for m in ("code", "reflechir", "ecrire")) if x != nom_de(E["chef"]))))
    plan = {}; parts = []; auteur = E[metier]; idees = []
    if complexe(texte, n):
        d.ecran.etat("Je prépare le travail"); plan = _lire_json(dire(d, E["chef"], MENER, DEMANDER_PLAN % q[:9000], "moyen", fil, PLAN, 1600))
    criteres = [str(x) for x in plan.get("criteres") or [] if str(x).strip()][:7]; etapes = [x for x in plan.get("etapes") or [] if isinstance(x, dict) and x.get("metier") in PARTS and str(x.get("faire", "")).strip()][:6]
    if stop(): return None
    if len(etapes) > 1:
        for i, e in enumerate(etapes, 1):
            d.ecran.outil("ALPHA %d sur %d, %s : %s" % (i, len(etapes), PARTS[e["metier"]].lower(), re.sub(r"\s+", " ", str(e["faire"]))[:110])); d.ecran.etat("Part %d sur %d" % (i, len(etapes)))
            if e["metier"] == "chercher": r = chercher(d, str(e["faire"]))[:6000]
            else:
                deja = "\n\n".join("<part numero=\"%d\">\n%s\n</part>" % (j, r[:3500]) for j, _e, r in parts); m = e["metier"]; o = E[m]
                dem = PART % (q[:6000], plan.get("but", ""), "Ce qui est déjà fait :\n" + deja if deja else "", e["faire"], e.get("rendre", ""))
                r = dire(d, o, MT.consignes(m, str(e["faire"]), 16000), dem, "fort" if n == "maximum" else "moyen") or dire(d, None, MT.consignes(m, str(e["faire"]), 8000), dem)
            if stop(): return None
            if r: parts.append((i, e, r))
        if not parts: return None
        d.ecran.etat("J'assemble"); auteur = E["ecrire"] if metier == "ecrire" else E["chef"]
        dem = ASSEMBLER % (q[:6000], "\n\n".join("<part numero=\"%d\" sur=\"%s\">\n%s\n</part>" % (i, str(e["faire"])[:120].replace('"', "'"), r[:6000]) for i, e, r in parts), "\n".join("- " + c for c in criteres) or "- répondre à toute la demande")
        r = dire(d, auteur, MT.consignes(metier, texte, 16000), dem, "moyen", voir=True) or parts[-1][2]
    elif n == "maximum": auteur, r, idees = _versions(d, E, metier, MT.consignes(metier, texte, 16000), q, n, fil, stop)
    else: r = dire(d, auteur, MT.consignes(metier, texte, 16000), q, n, fil, voir=True)
    if stop(): return None
    if not r: return None
    lu = relecteur(E, auteur); corriges = 0
    for tour in range(2 if n == "maximum" else 1):
        d.ecran.etat("%s relit" % nom_de(lu))
        x = _lire_json(dire(d, lu, "Tu es un relecteur exigeant et juste. Tu parles français.", RELIRE % (q[:6000], "\n".join("- " + c for c in criteres) or "- répondre à toute la demande", r[:12000], ME.relecture(texte, metier)), "fort" if n == "maximum" else "moyen", schema=AVIS, maxi=1500))
        P = ["%s : %s" % (str(p.get("ou", ""))[:160], str(p.get("quoi", ""))[:400]) for p in x.get("problemes") or [] if isinstance(p, dict) and p.get("gravite") in ("bloquant", "important") and p.get("quoi")]
        P = ME.fautes(r, texte) + P + (["À reprendre d'une autre version : " + y for y in idees] if not tour else [])
        if stop() or not P: break
        d.ecran.etat("Je corrige")
        neuf = dire(d, auteur, MT.consignes(metier, texte, 16000), CORRIGER % (q[:6000], r[:12000], "\n".join("- " + p for p in P[:8])), "moyen", voir=True)
        if stop(): break
        if not neuf or len(neuf) < .5 * len(r) and not any("long" in p for p in P) or len(ME.fautes(neuf, texte)) > len(ME.fautes(r, texte)): break
        r = neuf; corriges += len(P[:8])
    if stop(): return None
    s = time.time() - t0; d.metier = metier
    d.ecran.outil("ALPHA : relu par %s%s, %s" % (nom_de(lu), ", %d point%s corrigé%s" % (corriges, "s" * (corriges > 1), "s" * (corriges > 1)) if corriges else ", rien à corriger", "%d s" % s if s < 100 else "%d min" % round(s / 60)))
    d.prive or _noter(quand=time.time(), demande=texte[:200], niveau=n, chef=nom_de(E["chef"]), relu=nom_de(lu), parts=[PARTS[e["metier"]] for _i, e, _r in parts], corriges=corriges, duree=round(s)); return ME.polir(r, texte)

def au_besoin(d, texte, contexte=""):
    """La réponse d'ALPHA, ou None : GUSTAVE répond comme d'habitude."""
    from . import renfort as RF, recherche as R
    if not actif() or not RF._complet(d) or d.moteur()[1] != "gustave" or d.danger or getattr(d.ecran, "voix", False) or len(texte.strip()) < 8 or d.niveau == "faible" or R.utile(texte) and d.niveau == "moyen": return None
    p = plat(texte); m = MT.metier(texte, getattr(d, "metier", ""))
    if MT.AGIR.search(re.sub(r"```.*?(?:```|$)", " ", p, flags=re.S)) and m != "code" or m == "traduire": return None
    E = equipe(d)
    if not capable(E): return None
    if d.niveau in ("fort", "maximum"): return mener(d, texte, contexte, E)
    o = E[m if m in ("code", "ecrire", "reflechir") else "chef"]
    if o is None: return None                                        # le modèle de base est déjà le plus fort
    d.ecran.outil("ALPHA : %s" % nom_de(o)); r = dire(d, o, MT.consignes(m if m in MT.CONSIGNES else "reflechir", texte, 16000), "\n\n".join(x for x in (texte, contexte) if x), d.niveau, _fil(d), voir=True)
    if r: d.metier = m
    return d.soigner(texte, r) if r else None

# ---------------------------------------------------------------- ce que montre la page
def panneau():
    E = equipe(); ok = capable(E); L = [{"role": MT.METIERS[m][0] if m != "chef" else "Chef", "nom": nom_de(E[m])} for m in ("chef", "code", "reflechir", "ecrire")]
    try: j = json.load(open(JOURNAL, encoding="utf-8"))[:5]
    except (OSError, ValueError, TypeError): j = []
    dit = "Au niveau Fort ou Maximum, l'équipe prépare, partage, relit et corrige avant de te répondre." if ok else "Ce PC n'a que le petit modèle : ALPHA ne peut pas y diriger une équipe. Relie un PC plus puissant, ou choisis un chef plus grand ci-dessous."
    return {"actif": actif(), "capable": ok, "equipe": L, "dit": dit, "journal": j}
