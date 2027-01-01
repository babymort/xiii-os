# OS XIII — l'équipe d'IA de GUSTAVE (EQ) : qui répond, dans l'ordre choisi par la personne.
#   liste(d)             les IA reliées, dans l'ordre : {id, nom, on, passe}. Celle de cette conversation si elle en a une, sinon celle des réglages
#   mener(d, texte)      parcourt la liste : la première IA cochée, disponible et capable de cette demande la prend. « passe » demander : une carte d'abord ; refus : la suivante
#                        Rend sa réponse, ou None : c'est à GUSTAVE de répondre
#   secours(d, …)        GUSTAVE vient de dire qu'il ne sait pas : les IA placées après lui
#   demander(k, …)       une question à une IA précise, avec un modèle précis (hybride.py, agents.py)
# Le choix se fait par des règles écrites dans aiguillage.py, sans appeler de modèle. Les gestes sur ce PC gardent les accords et le journal de GUSTAVE.
# Au-delà de la réserve (80 % de la limite de Claude), l'accord est toujours demandé. Une confidence reste ici, sauf réglage contraire. Application développée par Matthieu Lamotte.
import re, threading
from . import aiguillage as AG, gustave as G, renfort as RF, pieces
FIL = {"copilot": 12000, "kiro": 12000}                             # caractères de conversation renvoyés à une IA qui ne garde pas le fil ; 24 000 pour les autres
from .francais import plat

NOMS = {"gustave": "GUSTAVE", "claude": "Claude", "chatgpt": "ChatGPT", "gemini": "Gemini", "grok": "Grok", "copilot": "Copilot", "opencode": "OpenCode", "kiro": "Kiro", "hybride": "Hybride"}
CHEZ = {"claude": "Anthropic", "chatgpt": "OpenAI", "gemini": "Google", "grok": "xAI", "copilot": "GitHub", "opencode": "l'éditeur du modèle choisi", "kiro": "Amazon"}
FORT = {"gustave": "Agit sur ton PC, connaît tes fichiers. Rien ne sort.", "claude": "Longues analyses, textes, code. Se sert des outils de GUSTAVE.", "chatgpt": "Polyvalent, crée des images. Ne touche pas à ton PC.", "gemini": "Recherche et actualité, crée des images. Ne touche pas à ton PC.", "grok": "Actualité et ce qui se dit sur X. Ne touche pas à ton PC.", "copilot": "Code et questions courtes, avec un compte GitHub. Ne touche pas à ton PC.", "opencode": "Des modèles gratuits, sans compte. Ce qu'on leur envoie peut servir à les améliorer.", "kiro": "L'agent de code d'Amazon, avec un compte gratuit. Ne touche pas à ton PC.", "hybride": "Plusieurs IA pour une seule réponse."}
PASSES = ("auto", "demander"); PERSO = {"demander": "Me demander avant", "ici": "Garder sur ce PC", "libre": "Comme les autres"}
MODES = {"addition": ("Addition", "Toutes reçoivent la question entière. GUSTAVE réunit leurs réponses en une seule."), "sequence": ("Séquençage", "La question est découpée. Chaque IA traite la part qui lui va le mieux, puis tout est assemblé."), "relecture": ("Relecture", "La première répond, une autre cherche ce qui ne va pas, puis la réponse est corrigée. Deux questions au lieu de quatre."), "comparer": ("Côte à côte", "Toutes répondent à la même question. Tu lis leurs réponses l'une à côté de l'autre, sans résumé.")}

# ---------------------------------------------------------------- réglages
def possibles():
    """Ce qui peut figurer dans la liste en ce moment : GUSTAVE, les IA reliées, et l'hybride s'il est allumé."""
    A = RF.actives(); h = hybride(); return ["gustave", *A] + (["hybride"] if h["on"] and len([x for x in h["avec"] if x == "gustave" or x in A]) > 1 else [])
def hybride():
    h = G.reglage().get("hybride") or {}; A = [x for x in h.get("avec", ["gustave", *RF.IA]) if x in NOMS and x != "hybride"]
    return {"on": h.get("on") is True, "mode": h.get("mode") if h.get("mode") in MODES else "addition", "avec": A, "synthese": h.get("synthese") if h.get("synthese") in NOMS else "auto", "montrer": h.get("montrer") is not False}
def _d_avant(avec):
    """Les réglages d'avant le 26/12 (« GUSTAVE », « Auto », « Claude »), dits comme une liste."""
    p = "auto" if G.reglage().get("renfort") == "auto" or avec else "demander"; reste = [{"id": k, "on": G.reglage().get("renfort") != "non", "passe": p if k != "claude" or not avec else "auto"} for k in RF.reglage()["ia"]]
    g = {"id": "gustave", "on": True, "passe": "auto"}; c = {"id": "claude", "on": True, "passe": "auto"}
    if avec == "claude": return [c, g] + [x for x in reste if x["id"] != "claude"]
    return [g] + ([c] if avec == "auto" and "claude" not in RF.reglage()["ia"] else []) + reste
def _propre(L):
    R = []
    for x in L if isinstance(L, list) else []:
        if isinstance(x, dict) and x.get("id") in NOMS and x["id"] not in [y["id"] for y in R]: R.append({"id": x["id"], "on": x.get("on") is not False, "passe": x.get("passe") if x.get("passe") in PASSES else "demander" if x["id"] != "gustave" else "auto"})
    return R
def generale(): r = G.reglage(); return _propre(r.get("equipe")) or _d_avant(r.get("avec") or "")
def _tout(L):
    """La liste gardée, sans ce qui n'est plus relié, avec ce qui vient de l'être : à la fin, et avec accord."""
    P = possibles(); R = [x for x in L if x["id"] in P]; R += [{"id": k, "on": True, "passe": "auto" if k == "gustave" else "demander"} for k in P if k not in [x["id"] for x in R]]
    if not any(x["on"] for x in R): R = [dict(x, on=x["id"] == "gustave" or x["on"]) for x in R]
    return R
def liste(d=None): return _tout(_propre(getattr(d, "equipe", None)) or generale())
def montrer(d=None):
    """Pour la page : la liste, avec de quoi la comprendre."""
    from . import avec_claude as AC
    L = []
    for x in liste(d):
        k = x["id"]; r = RF.repos(k) if k in RF.IA else 0; m = (G.lire_etat().get("nom") or "") if k == "gustave" else modele(k, True)
        L.append(dict(x, nom=NOMS[k], dit=FORT[k] if k != "hybride" else "%s : %s." % (MODES[hybride()["mode"]][0], ", ".join(NOMS[y] for y in participants())), modele=m, repos=RF.heure(r) if r else ""))
    return {"liste": L, "propre": bool(getattr(d, "equipe", None)), "pretes": pretes(d), "jauge": AG.jauge() if AC.possible() else [], "reserve": AG.reserve(), "hybride": hybride(), "modes": {k: list(v) for k, v in MODES.items()}, "perso": perso(), "persos": PERSO, "noms": {k: NOMS[k] for k in ("gustave", *RF.actives())}, "resume": resume(d)}
def pretes(d=None):
    """Des ordres tout faits, et ceux que la personne a nommés. « la » : c'est celui de cette conversation."""
    A = RF.actives(); ici = [(x["id"], x["on"], x["passe"]) for x in liste(d) if x["on"]]; un = lambda k, p="auto", on=True: {"id": k, "on": on, "passe": p}; R = []
    if A:
        R = [{"id": "econome", "nom": "Économe", "dit": "GUSTAVE d'abord. Les autres seulement avec ton accord, Claude en dernier.", "liste": [un("gustave")] + [un(k, "demander") for k in sorted(A, key=lambda k: k == "claude")]},
             {"id": "qualite", "nom": "Qualité", "dit": "%s prend tout ce qui demande réflexion." % NOMS[sorted(A, key=lambda k: k != "claude")[0]], "liste": [un(k) for k in sorted(A, key=lambda k: k != "claude")] + [un("gustave")]},
             {"id": "ici", "nom": "Hors ligne", "dit": "GUSTAVE seul. Rien ne sort de ce PC.", "liste": [un("gustave")] + [un(k, "demander", False) for k in A]}]
    for n, l in (G.reglage().get("equipes") or {}).items(): R.append({"id": "mien:" + n, "nom": n, "dit": "", "liste": _tout(_propre(l)), "mien": True})
    return [dict(x, la=[(y["id"], y["on"], y["passe"]) for y in x["liste"] if y["on"]] == ici) for x in R]
def nommer(nom, L):
    """Garde cet ordre sous un nom ; liste vide : l'oublie."""
    nom = re.sub(r"\s+", " ", str(nom or "")).strip()[:24]; E = dict(G.reglage().get("equipes") or {})
    if not nom: raise ValueError("Donne-lui un nom.")
    if not L: E.pop(nom, None)
    elif len(E) >= 8 and nom not in E: raise ValueError("Huit équipes au plus : oublies-en une d'abord.")
    else: E[nom] = _propre(L)
    G.regler(equipes=E)
def resume(d=None):
    """En quelques mots, pour le bouton : « GUSTAVE, puis Claude »."""
    L = [NOMS[x["id"]] for x in liste(d) if x["on"]]; return "%s seul" % L[0] if len(L) == 1 else "%s, puis %s" % (L[0], L[1]) + (" et %d autre%s" % (len(L) - 2, "s" * (len(L) > 3)) if len(L) > 2 else "")
def perso(): v = G.reglage().get("equipe_perso", "demander"); return v if v in PERSO else "demander"
def regler(L, d=None):
    """d : seulement cette conversation. L vide : elle reprend les réglages généraux."""
    L = _propre(L)
    if L and not any(x["on"] for x in L): raise ValueError("Garde au moins une IA cochée.")
    if d is not None: d.equipe = L or None
    elif L: G.regler(equipe=L)
    else: raise ValueError("Liste vide")
def regler_hybride(c):
    h = hybride()
    if "on" in c: h["on"] = c["on"] is True
    if c.get("mode") in MODES: h["mode"] = c["mode"]
    if isinstance(c.get("avec"), list): h["avec"] = [x for x in c["avec"] if x in NOMS and x != "hybride"]
    if c.get("synthese") in ("auto", *NOMS): h["synthese"] = c["synthese"]
    if "montrer" in c: h["montrer"] = c["montrer"] is True
    if h["on"] and len(h["avec"]) < 2: raise ValueError("Il faut au moins deux IA pour une réponse hybride.")
    G.regler(hybride=h)
    if h["on"] and "hybride" not in [x["id"] for x in generale()]: L = generale(); G.regler(equipe=L + [{"id": "hybride", "on": True, "passe": "demander"}])
def participants(): A = RF.actives(); return [k for k in hybride()["avec"] if k == "gustave" or k in A]
def avec(d=None):
    """L'ancien mot, pour le téléphone et les versions d'avant : « claude », « auto » ou « »."""
    L = [x["id"] for x in liste(d) if x["on"]]; return "" if not L or L == ["gustave"] else "claude" if L[0] == "claude" else "auto"
def d_avec(v, d):
    if v not in ("", "auto", "claude"): v = ""
    if v == "auto" and _propre(G.reglage().get("equipe")) and avec(): d.equipe = None; return          # la liste générale, telle que la personne l'a réglée
    d.equipe = [{"id": "gustave", "on": True, "passe": "auto"}] + [{"id": k, "on": False, "passe": "demander"} for k in RF.actives()] if not v else _propre(_d_avant(v))

# ---------------------------------------------------------------- les modèles de chacun
def modele(k, dit=False):
    from . import avec_claude as AC
    if k == "claude": return AC.MODELES[AC.modele()][0] if dit else AC.modele()
    v = str((G.reglage().get("ia_modeles") or {}).get(k) or ""); return v
def modeles(k):
    """[(identifiant, nom)] : ce que propose le programme officiel sur ce PC. « » : son choix habituel."""
    from . import avec_claude as AC
    if k == "claude": return [(i, n) for i, (n, _d) in AC.MODELES.items()]
    if k == "gustave": return [("", "Celui qui répond d'habitude")] + [(p[0], p[1]) for p in G.PAR_CLE.tous().values() if G.os.path.exists(G.modele_local(p))]
    return [("", "Son choix habituel")] + RF.modeles(k)

# ---------------------------------------------------------------- une IA, une question
class Refus(Exception):
    """La personne a dit non."""
def demander(d, k, question, mod="", systeme="", tout=True, flux=False, arret=None, lancer=None):
    """La réponse de l'IA k à cette question, en texte. tout : avec la conversation. Lève renfort.Pas si elle ne vient pas. Peut être appelé depuis plusieurs fils."""
    from . import avec_claude as AC
    if k == "gustave": return _local(d, question, mod, systeme, tout, flux)
    from . import methode as ME
    systeme = (systeme + ME.dite(d) + "\n" + (d.messages[-1].get("ton") or "")).strip(); r = AC.raconter(d.messages[1:-1], FIL.get(k, 24000)) if tout else ""; question, vues = pieces.pour(d, question, k in RF.VOIENT, dire=d.ecran.etat); q = ("La conversation jusqu'ici :\n<conversation>\n%s\n</conversation>\n\nLa suite, à laquelle tu réponds :\n" % r if r else "") + question
    if RF.plein(k): raise RF.Pas(RF.plein(k))
    voir = getattr(d.ecran, "ia", None) or (lambda *_a: None); RF._noter(k); voir(k); niveau = d.niveau if getattr(d, "niveau_de", "") in ("dit", "choisi") else ""
    try: return RF.echanger(k, (systeme + "\n\n" if systeme else "") + q, d.ecran.flux if flux else None, arret or d.arret, getattr(d.ecran, "voix", False), niveau=niveau, modele=mod or modele(k), **({"image": vues} if vues else {}))
    except RF.Pas as e:
        if e.repos: RF._noter(k, e.repos)
        prevenir(k, e); raise
    finally: voir(k, False)
def _local(d, question, mod, systeme, tout, flux):
    """Un modèle de ce PC, sans outils : il écrit, c'est tout."""
    from . import alpha, moteurs as MT, methode as ME
    question = pieces.pour(d, question, False, 12000 if d.petit() else 40000, d.ecran.etat)[0]
    o = MT.fiche_moteur(mod, "ecrire") if mod and mod != G.lire_etat().get("actif") and MT.present(mod) else None
    r = alpha.dire(d, o, (systeme or "Tu es GUSTAVE. Tu réponds en français, directement et complètement, sans te présenter.") + ME.dite(d), question, "faible", alpha._fil(d) if tout else (), voir=flux)
    if not r and not d.arret.is_set(): raise RF.Pas("GUSTAVE n'a pas pu répondre")
    return r
def prevenir(k, e):
    """Une IA qui ne répond plus se dit une fois, en haut à droite, avec de quoi réparer."""
    from . import avis
    t = str(e)
    if "reconnecter" in t or "pas installé" in t: avis.dire("%s n'est plus connecté" % NOMS[k], "Reconnecte-le pour qu'il reprenne sa place dans ta liste.", "erreur", "grandes", "ia-" + k)
    elif e.repos: avis.dire("%s se repose" % NOMS[k], "%s. De retour vers %s." % (t.rstrip("."), RF.heure(e.repos)), "alerte", "grandes", "ia-" + k)

# ---------------------------------------------------------------- choisir
DESSIN = re.compile(r"\b(?:dessine\w*|(?:cree|creer|genere|generer|fais|faire|imagine)[- ](?:moi )?(?:une? |des )?(?:image|illustration|photo|affiche|logo|visuel|dessin)\w*)\b")
AVANT = re.compile(r"[\w.+-]+@[\w-]+\.\w+|\b(?:\d[ .-]?){9,}\d\b|\b[a-z]{2}\d{2}(?: ?\w{4}){3,}|\b(?:mots? de passe|mdp|codes? (?:pin|secret|d'acces)|iban|rib|carte bancaire|salaires?|impots?|dettes?|securite sociale|passeport|maladie|ordonnance|diagnostic|psy\w*|confidentiel\w*|secrets?)\b")
def _deja_dit(d, k):
    """Quelque chose de personnel a été dit plus tôt, que cette IA n'a pas encore vu : la conversation part avec la question."""
    vu = d.__dict__.setdefault("perso_vus", {}).get(k, 0); return any(AVANT.search(plat(m["content"])) for m in d.messages[max(1, vu):-1] if m["role"] in ("user", "assistant") and m.get("content"))
def _plein(k=""): return RF.plein(k if k in RF.IA else "")
def besoin(d, texte):
    """Ce que demande cette phrase : difficulté de 0 à 4, et ce qu'il faut savoir faire."""
    from . import chantier as CH, moteurs
    J = pieces.jointes(texte) or pieces.deja(d, texte); nu = pieces.sans(texte); p = plat(nu); x, raison = AG.poids(d, nu or "Résume ce fichier"); A = [m for m in d.messages[1:-1] if m["role"] == "assistant" and m.get("content")]; dernier = A[-1].get("renfort") if A else None
    suite = dernier in RF.IA and len(p.split()) < 60 and not AG.CHOSE_PC.search(p)          # « ajoute les horaires », « et à quelle heure ? » : la suite de sa réponse, pas un geste sur le PC
    geste = bool(AG.GESTE.match(p) or AG.QUESTION_PC.search(p)) and len(p.split()) < 30 and not moteurs.CODE.search(p) and not suite
    if any(f.lower().endswith(pieces.IMAGES + pieces.FILMS) for f in J) and AG._force(G.lire_etat().get("actif")) == 1 and not moteurs.choisi("voir"): x, raison = max(x, 2), "Il y a une image à regarder"
    if dernier in RF.IA and x < 2 and (suite and (AG.GESTE.match(p) or 1 < len(p.split()) < 6 and p.rstrip().endswith("?") and not re.match(r"\W*(?:qui|quel(?:le)?s?|combien|c'est quoi) (?:est|sont|a|de)\b", p)) or RF.SUITE.match(p)) and not geste: x, raison = 2, "La suite de sa réponse"
    return {"x": x, "raison": raison, "geste": geste, "joints": len(J), "fichiers": not J and bool(re.search(r"\b(?:mes|mon|ma|ce|cet|cette|ces|le|les) (?:fichier|dossier|document|photo|agenda|e?-?mail|message|note|tache|rushe?|disque|bureau)s?\b", p)), "projet": bool(d.dossier and CH.de(d.dossier)), "dessin": bool(DESSIN.search(p)), "perso": bool(RF.PERSO.search(p)), "intime": bool(AG.INTIME.search(p)), "dernier": dernier}
def capable(k, b, d):
    """Cette IA sait-elle faire ça ?"""
    if k == "gustave":
        if b["geste"] or not b["x"]: return True
        L = liste(d); I = [x["id"] for x in L]; apres = [x for x in L[I.index("gustave") + 1:] if x["on"]]; t = AG.tension() % 3 if any(x["id"] == "claude" for x in apres) else 0; f = AG._force(G.lire_etat().get("actif"))
        if not any(x["passe"] == "auto" for x in apres): f = max(f, 2)          # après lui, tout demande une carte : pas pour une question moyenne
        return b["x"] < f + (min(t, 2) if b["x"] < 3 else 0)
    if k == "claude": return RF._complet(d)
    if k == "hybride": return b["x"] >= 1 and not (b["geste"] or b["fichiers"] or b["projet"] or b["dessin"])
    return not (b["geste"] or b["fichiers"] or b["projet"] or b["dessin"])          # ChatGPT et Gemini écrivent et cherchent : les outils de ce PC restent à GUSTAVE et à Claude

def _accord(d, k, b, texte):
    """La carte « Confier à Claude ? ». Vrai si la personne accepte. « Ne plus demander » vaut ici pour cette IA et cette conversation, jamais pour les fichiers."""
    qui = ", ".join(NOMS[x] for x in participants()) if k == "hybride" else NOMS[k]; P = []
    if k == "claude" and AG.tension() == 3: P.append("Tu as déjà consommé %d %% de ta limite Claude." % round(100 * max(j["part"] for j in AG.jauge())))
    if b["perso"] or b["intime"]: P.append("Cette question semble personnelle.")
    elif _deja_dit(d, k): P.append("Quelque chose de personnel a été dit plus tôt dans cette conversation.")
    if b["raison"]: P.append(b["raison"] + ".")
    chez = "Elle part chez %s, avec la conversation et ton abonnement." % ", ".join(CHEZ[x] for x in (participants() if k == "hybride" else [k]) if x in CHEZ)
    avant = d.toujours; ok = d.ecran.autoriser("Confier cette question à %s ?\n%s%s\n\n%s" % (qui, " ".join(P) + "\n" if P else "", chez, texte if len(texte) < 900 else texte[:900] + " […]"))
    if d.toujours and not avant: d.toujours = avant; d.__dict__.setdefault("ia_ok", set()).add(k)
    if not ok: _journal(d, k, texte, False)
    return ok
def _journal(d, k, texte, oui=True):
    """Chaque question partie, et chaque refus, se retrouve dans le journal."""
    from . import registre as J
    J.executer(("grande_ia", "Confie une question à une autre IA.", {"properties": {}, "required": []}, False, lambda **_a: "envoyée"), {"question": texte[:2000], "ia": k}, "Question confiée à %s : %s" % (NOMS[k], re.sub(r"\s+", " ", texte)[:160]), None if oui else lambda _t: False, lambda _t: None, d.lot)

def _passer(d, L, b, texte):
    """Essaie ces IA l'une après l'autre. Rend (réponse ou None, vrai si l'une d'elles est GUSTAVE)."""
    refus = d.__dict__.setdefault("refus_ia", {}); dits = d.__dict__.setdefault("repos_dits", set())
    for x in L:
        k = x["id"]
        if not x["on"] or d.arret.is_set(): continue
        if k in RF.IA and RF.repos(k) and k not in dits and capable(k, b, d): dits.add(k); h = RF.heure(RF.repos(k)); d.ecran.outil("%s revient %s. Je passe à la suite de ta liste" % (NOMS[k], h if h.startswith("le ") else "à " + h))
        if k != "gustave" and (refus.get(k, 0) > 1 or k in RF.IA and RF.repos(k) or k == "hybride" and len([y for y in participants() if y == "gustave" or not RF.repos(y)]) < 2): continue
        if not capable(k, b, d): continue
        if k == "gustave": return None, True
        if k != "gustave" and (p := _plein(k)):
            if p not in dits: dits.add(p); d.ecran.outil(p)
            continue
        chef = k == next(y["id"] for y in L if y["on"]) and x["passe"] == "auto"          # placée en tête et sans carte : la personne lui parle directement, « mes documents » n'a rien d'une surprise
        sensible = bool(AVANT.search(plat(texte))) if chef else b["perso"] or b["intime"] or _deja_dit(d, k)
        if sensible and perso() == "ici" or b["intime"] and not chef and perso() != "libre" and any(y["id"] == "gustave" and y["on"] for y in liste(d)): continue          # une confidence reste entre elle et ce PC, sans même une carte
        demande = x["passe"] == "demander" and k not in getattr(d, "ia_ok", ()) or sensible and perso() == "demander" or k == "claude" and AG.tension() == 3
        if demande:
            if getattr(d.ecran, "voix", False): continue              # à la voix, une carte à l'écran couperait la conversation
            if not _accord(d, k, b, texte):
                if d.arret.is_set(): return "", False
                refus[k] = refus.get(k, 0) + 1
                if refus[k] > 1: d.ecran.outil("%s : je ne te le propose plus dans cette conversation" % NOMS[k])
                continue
        if sensible: d.__dict__.setdefault("perso_vus", {})[k] = len(d.messages)
        r = _confier(d, k, b, texte)
        if r is None and k == "claude" and d.relais: return None, True          # il avait commencé à agir : GUSTAVE finit, une autre IA n'aurait pas les outils
        if r is not None or d.arret.is_set(): return r or "", False
    return None, False

def modele_pour(d, b):
    """Le modèle de Claude pour cette question : celui de la personne, ou un plus économe quand Claude n'est qu'en renfort et que la question est moyenne."""
    from . import avec_claude as AC
    m = AC.modele(); return "sonnet" if m == "opus" and (b["x"] < 2 or AG.tension() in (1, 2)) and b["x"] < 3 and next((x["id"] for x in liste(d) if x["on"]), "") != "claude" else m
def _confier(d, k, b, texte):
    """k répond. None s'il n'a pas pu : la suivante prend sa place."""
    from . import avec_claude as AC, registre as J
    if k == "hybride":
        from . import hybride as HY
        return HY.repondre(d, texte)
    if k == "claude" and not getattr(d.ecran, "voix", False):
        d.modele_force = modele_pour(d, b)
        _journal(d, k, texte); return AC.tenter(d, texte)
    issue = {}; from . import visuels as VI
    page = VI.voulue(texte) and not getattr(d.ecran, "voix", False)
    def f(question, ia):
        if page: from .agents import PAGE; question += "\n\n" + PAGE
        issue["r"] = demander(d, ia, question, flux=not page); return issue["r"]
    o = ("grande_ia", "Confie une question à une autre IA.", {"properties": {}, "required": []}, False, f)
    try: r = J.executer(o, {"question": texte, "ia": k}, "Question confiée à %s : %s" % (NOMS[k], re.sub(r"\s+", " ", texte)[:160]), None, lambda _t: None, d.lot)[0]
    except RF.Pas as e: r = "Erreur : %s" % e
    if d.arret.is_set(): return ""
    if issue.get("r"):
        d.renfort = k; m = re.search(r"<!doctype html.*</html>|<html.*</html>", issue["r"], re.S | re.I) if page else None
        if not m or hasattr(d.ecran, "montrer_file"): return issue["r"]          # dans la page, livraison.py range tous les fichiers rendus et ouvre la page à côté
        t = re.search(r"<title[^>]*>(.*?)</title>", m.group(0), re.S | re.I); t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>|&\w+;", " ", t.group(1))).strip()[:80] if t else "Page"; d.montrer_visuel(VI.creer(t, m.group(0)), t); return "Voilà la page « %s »." % t
    d.ecran.outil("%s. Je passe à la suite de ta liste" % (r or "Pas de réponse").removeprefix("Erreur : ").rstrip(".")); return None

def mener(d, texte):
    """Au début d'une demande. La réponse d'une autre IA, ou None : GUSTAVE répond."""
    if d.origine or not RF._complet(d) or d.danger: return None        # une tâche de fond ne confie rien d'elle-même ; un danger se traite ici
    from .cerveau import POLITESSE
    f, d.force = d.force, ""; L = liste(d); perdues = [x["id"] for x in _propre(d.equipe) or generale() if x["on"] and x["id"] in RF.IA and x["id"] in RF.reglage()["ia"] and not RF.programme(x["id"])]
    for k in perdues: prevenir(k, RF.Pas("%s n'est pas installé" % RF.IA[k][3]))
    if f == "gustave": return None
    for k in [x["id"] for x in _propre(d.equipe) if x["on"] and x["id"] in RF.IA and x["id"] not in RF.actives()]:
        if k not in d.__dict__.setdefault("absents_dits", set()): d.absents_dits.add(k); d.ecran.outil("%s n'est plus relié. Pour le remettre : %s" % (NOMS[k], RF.OU))
    if f in possibles(): return _confier(d, f, dict(besoin(d, texte), raison="", x=3), texte)          # « Refaire avec Claude » : pour cette question seulement
    if [x["id"] for x in L if x["on"]] == ["gustave"]: return None
    if POLITESSE.fullmatch(texte.strip()) and next((x["id"] for x in L if x["on"]), "") == "gustave": return None
    b = besoin(d, texte); r, ici = _passer(d, L, b, texte)
    if r is not None or ici or any(x["id"] == "gustave" and x["on"] for x in L): return r
    k = next((x["id"] for x in L if x["on"] and x["passe"] == "auto" and x["id"] in RF.IA and not RF.repos(x["id"]) and not RF.plein(x["id"])), "")
    if k and not (b["geste"] and AG.GESTE.match(plat(texte))): return _confier(d, k, b, texte) or "Aucune IA cochée n'a pu répondre."          # rien ne lui va vraiment, mais il vaut mieux une réponse qu'un refus
    if b["geste"] or b["fichiers"]: return "Cette demande agit sur ton PC, et GUSTAVE est décoché dans cette conversation. Recoche-le au-dessus de la zone de saisie, ou confie-la à Claude."
    return "Aucune IA cochée n'a pu répondre. Ouvre la liste au-dessus de la zone de saisie : tu peux en cocher une autre, ou recocher GUSTAVE."

def secours(d, texte, faible):
    """GUSTAVE dit qu'il ne sait pas, ou n'est pas sûr : celles qui le suivent dans la liste essaient."""
    if d.origine or not RF._complet(d) or d.danger or not RF.IGNORE.search(plat(faible)): return None
    L = liste(d); I = [x["id"] for x in L]; b = dict(besoin(d, texte), raison="GUSTAVE n'est pas sûr de lui")
    if b["geste"] or "gustave" not in I: return None
    b["x"] = max(b["x"], 2); return _passer(d, [x for x in L[I.index("gustave") + 1:]], b, texte)[0]

# ---------------------------------------------------------------- pour la page
def panneau(): return dict(montrer(), fort=FORT, participants=participants(), plafond=RF.reglage()["plafond"], aujourdhui=RF.aujourdhui())
def ordonner(c):
    f = c.get("faire")
    if f == "liste": regler(c.get("liste"))
    elif f == "hybride": regler_hybride(c)
    elif f == "nommer": nommer(c.get("nom"), c.get("liste"))
    elif f == "perso" and c.get("valeur") in PERSO: G.regler(equipe_perso=c["valeur"])
    elif f == "modele" and c.get("ia") in RF.IA:
        k, v = c["ia"], str(c.get("valeur") or "")
        if v and v not in [i for i, _n in modeles(k)]: raise ValueError("Ce modèle n'est plus proposé.")
        G.regler(**({"claude_modele": v or "opus"} if k == "claude" else {"ia_modeles": dict(G.reglage().get("ia_modeles") or {}, **{k: v})}))
    elif f == "modeles": return {"modeles": [{"id": i, "nom": n} for i, n in modeles(str(c.get("ia")))]}
    else: raise ValueError("Demande inconnue")
    return panneau()
