# OS XIII — les agents de GUSTAVE (AT) : un projet, des tâches, une IA et un modèle pour chacune. GUSTAVE reconnaît la demande, répartit, puis rend un seul résultat.
#   Exemple : « Météo ». Gemini écrit le bulletin, ChatGPT en fait une image, Claude met le tout en page.
#   agent = {id, nom, mots, quand, consigne, on, passe, taches: [tâche], fin: {ia, modele, genre, consigne}}
#   tâche = {id, nom, ia, modele, genre (texte, image, page), consigne, on, sous: [tâche]}. Une sous-tâche part du résultat de celle qui la porte ; les autres se font en même temps
#   trouver(texte)      l'agent que cette phrase réveille, ou None
#   mener(d, texte)     le travail complet, ou None s'il n'y a pas d'agent pour ça
# Une tâche qui échoue n'arrête pas les autres. Aucun droit de plus : une image ou une page sont créées, rien d'autre n'est changé sur ce PC.
# Application développée par Matthieu Lamotte.
import copy, json, re, secrets, threading, time
from . import equipe as EQ, gustave as G, hybride as HY, renfort as RF
from .francais import plat

GENRES = {"texte": "Un texte", "image": "Une image", "page": "Une page à regarder"}; MAXI_AGENTS, MAXI_TACHES, PROFONDEUR = 40, 16, 3
EXEMPLES = [
    {"nom": "Météo", "mots": "météo, quel temps, bulletin météo", "consigne": "Le lieu est celui de la demande, sinon la ville où je suis d'habitude.", "taches": [{"nom": "Bulletin", "ia": "gemini", "genre": "texte", "consigne": "Cherche la météo du jour et des trois jours suivants. Écris un bulletin court : températures, pluie, vent, et quoi porter.", "sous": [{"nom": "Illustration", "ia": "chatgpt", "genre": "image", "consigne": "Une illustration du temps décrit, sans texte, format paysage."}]}], "fin": {"ia": "claude", "genre": "page", "consigne": "Mets le bulletin et l'image en forme dans une page claire, avec les températures bien visibles."}},
    {"nom": "Recette illustrée", "mots": "recette, menu, qu'est-ce qu'on mange", "consigne": "Pour deux personnes, sauf si je dis autre chose.", "taches": [{"nom": "Recette", "ia": "chatgpt", "genre": "texte", "consigne": "Écris la recette : ingrédients avec quantités, étapes numérotées, temps de préparation et de cuisson.", "sous": [{"nom": "Photo du plat", "ia": "gemini", "genre": "image", "consigne": "Le plat terminé, vu de trois quarts, lumière naturelle, sans texte."}]}], "fin": {"ia": "gustave", "genre": "page", "consigne": ""}},
    {"nom": "Note d'intention", "mots": "note d'intention, dossier de film, présentation de projet", "consigne": "Ton personnel et concret. Pas de grands mots.", "taches": [{"nom": "Références", "ia": "gemini", "genre": "texte", "consigne": "Trouve trois œuvres récentes proches de ce projet et dis en une phrase ce qui les en rapproche."}, {"nom": "Écriture", "ia": "claude", "genre": "texte", "consigne": "Écris la note d'intention, une page, à la première personne.", "sous": [{"nom": "Relecture", "ia": "chatgpt", "genre": "texte", "consigne": "Relis ce texte comme un producteur pressé. Liste les phrases floues et propose mieux."}]}], "fin": {"ia": "claude", "genre": "texte", "consigne": "Rends la note finale, corrigée d'après la relecture, puis les références en trois lignes."}},
    {"nom": "Publication", "mots": "post instagram, publication pour, légende pour", "consigne": "", "taches": [{"nom": "Légende", "ia": "chatgpt", "genre": "texte", "consigne": "Écris trois légendes différentes, courtes, sans hashtag inutile."}, {"nom": "Visuel", "ia": "gemini", "genre": "image", "consigne": "Le visuel de cette publication, format carré, sans texte."}], "fin": {"ia": "gustave", "genre": "texte", "consigne": ""}}]

# ---------------------------------------------------------------- les garder
def _s(v, n): return re.sub(r"[\x00-\x08\x0b-\x1f]", "", str(v or "")).strip()[:n]
def _tache(x, prof=0):
    if not isinstance(x, dict): return None
    return {"id": _s(x.get("id"), 12) if re.fullmatch(r"[0-9a-f]{6,12}", str(x.get("id") or "")) else secrets.token_hex(4), "nom": _s(x.get("nom"), 50) or "Tâche", "ia": x.get("ia") if x.get("ia") in EQ.NOMS and x.get("ia") != "hybride" else "gustave", "modele": _s(x.get("modele"), 80) if re.fullmatch(r"[\w.:/@+-]{0,80}", str(x.get("modele") or "")) else "",
            "genre": x.get("genre") if x.get("genre") in GENRES else "texte", "consigne": _s(x.get("consigne"), 3000), "on": x.get("on") is not False, "sous": [y for y in (_tache(z, prof + 1) for z in (x.get("sous") or [])[:8]) if y] if prof + 1 < PROFONDEUR else []}
def _propre(a):
    f = _tache(dict(a.get("fin") or {}, nom="Assemblage")); f = {k: f[k] for k in ("ia", "modele", "genre", "consigne")}; f["genre"] = f["genre"] if f["genre"] != "image" else "texte"
    return {"id": a["id"] if re.fullmatch(r"[0-9a-f]{8}", str(a.get("id") or "")) else secrets.token_hex(4), "nom": _s(a.get("nom"), 50) or "Nouvel agent", "mots": _s(a.get("mots"), 300), "consigne": _s(a.get("consigne"), 3000), "on": a.get("on") is not False, "passe": a.get("passe") if a.get("passe") in EQ.PASSES else "auto", "taches": [y for y in (_tache(z) for z in (a.get("taches") or [])[:MAXI_TACHES]) if y], "fin": f}
def toutes_taches(L): return [y for x in L for y in [x] + toutes_taches(x["sous"])]
def liste():
    L = G.reglage().get("agents"); return [_propre(a) for a in L if isinstance(a, dict)] if isinstance(L, list) else []
def panneau():
    P = EQ.possibles(); return {"L": liste(), "exemples": [e["nom"] for e in EXEMPLES], "ias": [{"id": k, "nom": EQ.NOMS[k], "la": k in P, "images": k != "claude"} for k in ("gustave", *RF.IA)], "genres": GENRES, "encours": [x for x in _vifs]}
def garder(a):
    a = _propre(a)
    if len(toutes_taches(a["taches"])) > MAXI_TACHES: raise ValueError("%d tâches au plus par agent." % MAXI_TACHES)
    if any(t["genre"] == "image" and t["ia"] == "claude" for t in toutes_taches(a["taches"])): raise ValueError("Claude ne crée pas d'image. Choisis ChatGPT, Gemini ou GUSTAVE pour cette tâche.")
    L = liste(); i = next((k for k, x in enumerate(L) if x["id"] == a["id"]), None)
    if i is None:
        if len(L) >= MAXI_AGENTS: raise ValueError("Tu as déjà %d agents. Effaces-en un d'abord." % MAXI_AGENTS)
        L.append(a)
    else: L[i] = a
    G.regler(agents=L); return a
def effacer(i): G.regler(agents=[x for x in liste() if x["id"] != i])
def exemple(nom):
    e = next((e for e in EXEMPLES if e["nom"] == nom), None)
    if not e: raise ValueError("Exemple inconnu")
    return garder(copy.deepcopy(e))
def ordonner(c):
    f = c.get("faire")
    if f == "garder": return {"agent": garder(c.get("agent") or {})}
    if f == "neuf": return {"agent": garder({"nom": "Nouvel agent", "taches": [{"nom": "Première tâche"}]})}
    if f == "donner": a = next((a for a in liste() if a["id"] == str(c.get("id"))), None); return {"nom": a["nom"], "fichier": json.dumps({"gustave": "agent", "version": 1, "agent": a}, ensure_ascii=False, indent=1)} if a else {}
    if f == "recevoir":                                              # il arrive éteint : ses consignes se relisent avant
        try: x = json.loads(str(c.get("fichier") or "")[:200000]); a = x["agent"] if x.get("gustave") == "agent" and isinstance(x.get("agent"), dict) else None
        except (ValueError, AttributeError): a = None
        if not a: raise ValueError("Ce fichier n'est pas un agent de GUSTAVE.")
        return {"agent": garder(dict(a, id="", on=False))}
    if f == "effacer": effacer(str(c.get("id")))
    elif f == "exemple": return {"agent": exemple(str(c.get("nom")))}
    elif f == "ranger":
        O = [str(x) for x in c.get("ordre") or []]; G.regler(agents=sorted(liste(), key=lambda x: O.index(x["id"]) if x["id"] in O else 99))
    elif f == "modeles": return {"modeles": [{"id": i, "nom": n} for i, n in EQ.modeles(str(c.get("ia")))]}
    elif f != "lire": raise ValueError("Demande inconnue")
    return {}

# ---------------------------------------------------------------- reconnaître
def _mots(p): return [m for m in re.findall(r"[a-z0-9]+", p) if len(m) > 2 or m.isdigit()]
def score(a, texte):
    """Combien de ses mots clés sont dans la phrase. Un mot clé de plusieurs mots doit y être en entier : « recette de film » ne réveille pas « recette »… sauf si la personne l'a écrit ainsi."""
    p = plat(texte); M = _mots(p); s = 0
    for k in re.split(r"[,;\n]+", plat(a["mots"])):
        K = _mots(k)
        if K and all(any(m == x or len(x) > 4 and m.startswith(x) or len(m) > 4 and x.startswith(m) and len(x) - len(m) < 3 for m in M) for x in K): s += 1 + len(K)
    n = _mots(plat(a["nom"])); direct = bool(n) and re.search(r"\b(?:lance|demarre|utilise|fais tourner|avec|appelle)\b.{0,20}\b(?:l'agent|agent|mon agent)?\s*%s\b" % r"\W+(?:\w{1,2}\W+)*".join(map(re.escape, n)), p); return 100 if direct else s
def trouver(texte):
    if len(texte) > 2000: return None
    L = sorted(((score(a, texte), a) for a in liste() if a["on"] and a["taches"]), key=lambda x: -x[0]); return L[0][1] if L and L[0][0] else None

# ---------------------------------------------------------------- travailler
_vifs = []
QUI = "Tu travailles dans une équipe d'IA réunie par GUSTAVE. Fais ta part, et seulement elle, en français. Rends le résultat directement, sans te présenter ni commenter."
PAGE = """Crée une page web complète, prête à être ouverte, qui présente ce résultat.
- Un seul fichier HTML : style et script dedans, aucun lien extérieur, aucune police ni image distante.
- Lisible en clair et en sombre (prefers-color-scheme), sur téléphone et sur grand écran. Texte d'au moins 15 px, contrastes francs, un seul accent de couleur, pas de dégradé violet, pas d'emoji.
- Pour placer une image fournie, écris exactement src="IMAGE_1", src="IMAGE_2"…, avec un texte alternatif.
Rends seulement le HTML, de <!doctype html> à </html>."""
def _image(d, t, texte, avant, k):
    """Le chemin d'une image créée pour cette tâche."""
    q = "%s\n\nCe que la personne a demandé : %s%s" % (t["consigne"] or "Illustre ce qui suit.", texte[:1500], "\n\nCe qui a déjà été écrit, à illustrer :\n" + avant[:3000] if avant else "")
    if k != "gustave": return RF.imager(k, q, d.arret, d.ecran.etat, t["modele"])
    from . import images as IM
    en = EQ.demander(d, "gustave", "Décris en anglais, en une phrase de quarante mots au plus, l'image à dessiner. Rends seulement cette phrase.\n\n" + q, tout=False); return IM.creer(re.sub(r"\s+", " ", en)[:600], "paysage" if "paysage" in plat(t["consigne"]) else "portrait" if "portrait" in plat(t["consigne"]) else "carre", d.ecran.etat, arret=d.arret)
def _faire(d, a, t, texte, avant):
    """Le résultat d'une tâche : {texte} ou {image}. L'IA choisie manque ? GUSTAVE prend sa part, et le dit."""
    k = t["ia"]
    if k != "gustave" and (k not in RF.actives() or RF.repos(k)): d.ecran.outil("%s : %s n'est pas disponible, GUSTAVE s'en charge" % (t["nom"], EQ.NOMS[k])); k = "gustave"
    if t["genre"] == "image":
        L = [k] + [x for x in ("chatgpt", "gemini", "claude", "grok") if x != k and x in RF.actives() and not RF.repos(x)] + (["gustave"] if k != "gustave" else [])
        for x in L:
            if d.arret.is_set(): return None
            try: return {"image": _image(d, t if x == t["ia"] else dict(t, modele=""), texte, avant, x), "par": x}
            except (RF.Pas, OSError, ValueError, RuntimeError) as e: d.ecran.outil("%s, %s : %s" % (t["nom"], EQ.NOMS[x], str(e)[:160]))
        return None
    q = "Le projet : %s\n%s\nCe que la personne a demandé :\n<demande>\n%s\n</demande>\n%s\nTa part, « %s » :\n%s" % (a["nom"], a["consigne"], texte[:4000], "\nLe résultat dont tu pars :\n<resultat>\n%s\n</resultat>\n" % avant[:12000] if avant else "", t["nom"], t["consigne"] or "Réponds à la demande.")
    if t["genre"] == "page": q += "\n\n" + PAGE
    for x in dict.fromkeys([k, "gustave"]):
        if d.arret.is_set(): return None
        try: return {"texte": EQ.demander(d, x, q, t["modele"] if x == t["ia"] else "", QUI, tout=False), "par": x}
        except (RF.Pas, OSError, RuntimeError) as e: d.ecran.outil("%s, %s : %s" % (t["nom"], EQ.NOMS[x], str(e)[:160]))
    return None

def _arbre(d, a, texte, marquer):
    """Toutes les tâches, celles d'un même rang en même temps. Rend {id: résultat}."""
    R = {}; ici = threading.Lock()
    def branche(t, avant):
        if not t["on"] or d.arret.is_set(): return
        marquer(t["id"], "en_cours")
        if t["ia"] == "gustave":
            with ici: r = _faire(d, a, t, texte, avant)                # un seul travail à la fois pour le modèle de ce PC
        else: r = _faire(d, a, t, texte, avant)
        if r: R[t["id"]] = r
        marquer(t["id"], "fait" if r else "rate"); suite = "\n\n".join(x for x in (avant, (r or {}).get("texte", "")) if x)[-14000:]; rang(t["sous"], suite)
    def rang(L, avant):
        F = [threading.Thread(target=branche, args=(t, avant), daemon=True) for t in L]; [f.start() for f in F]; [f.join() for f in F]
    rang(a["taches"], ""); return R

def assembler(d, a, texte, T, R):
    """Le résultat rendu à la personne : un texte, ou une page."""
    from . import visuels as VI
    f = a["fin"]; X = [(t, R[t["id"]]) for t in T if t["id"] in R]; textes = [(t["nom"], r["texte"]) for t, r in X if r.get("texte")]; images = [(t["nom"], r["image"]) for t, r in X if r.get("image")]; k = f["ia"] if f["ia"] == "gustave" or f["ia"] in RF.actives() and not RF.repos(f["ia"]) else "gustave"
    if not X: return None
    if f["genre"] == "page":
        titre = "%s, %s" % (a["nom"], time.strftime("%d/%m")); deja = next((r["texte"] for t, r in X if t["genre"] == "page" and r.get("texte")), ""); d.ecran.etat("%s met en page" % EQ.NOMS[k]); h = ""
        petit = k == "gustave" and not f["modele"] and G.petit(G.lire_etat().get("actif") or "mini")
        if not deja and not petit:
            q = "Projet : %s\n%s\n%s\n\nLa demande : %s\n\nLa matière :\n%s\n%s" % (a["nom"], a["consigne"], f["consigne"], texte[:2000], "\n\n".join("## %s\n%s" % x for x in textes)[:24000], "\nImages fournies : " + ", ".join("IMAGE_%d (%s)" % (i, n) for i, (n, _f) in enumerate(images, 1)) if images else "")
            try: h = EQ.demander(d, k, q + "\n\n" + PAGE, f["modele"] if k == f["ia"] else "", tout=False)
            except (RF.Pas, OSError, RuntimeError) as e: d.ecran.outil("Mise en page par %s : %s. GUSTAVE s'en charge" % (EQ.NOMS[k], str(e)[:120]))
        h = deja or h; m = re.search(r"<!doctype html.*</html>|<html.*</html>", h, re.S | re.I); U = [VI.image_en_ligne(x) for _n, x in images]
        if m:
            h = m.group(0)
            for i, u in enumerate(U, 1): h = re.sub(r"IMAGE_%d\b" % i, lambda _m, u=u: u, h)
            i = VI.creer(titre, h)
        else: i = VI.depuis_texte(titre, "\n\n".join(x for _n, x in textes) if len(textes) == 1 else "\n\n".join("## %s\n%s" % x for x in textes), [(n, u) for (n, _f), u in zip(images, U)])          # la mise en page de GUSTAVE : simple, mais toujours juste
        d.montrer_visuel(i, titre); return "Voilà : « %s »." % a["nom"] + (" Il manque %s." % ", ".join(t["nom"] for t in T if t["id"] not in R) if len(X) < len(T) else "")
    for _n, x in images: d.montrer_image(x)
    if not textes: return "Voilà." if images else None
    if len(textes) == 1 and not f["consigne"] and k == "gustave": return textes[0][1]
    r, _p = HY.reunir(d, texte, [("gustave", "Part « %s » :\n%s" % x) for x in textes], True, k, " ".join(x for x in (a["consigne"], f["consigne"]) if x) or "Rends un tout suivi.", f["modele"]); return r

def mener(d, texte):
    prog = str(d.origine or "").startswith("prog-") and re.search(r"\bl'agent\b", plat(texte))          # « chaque matin à 7 h, lance l'agent Météo » : la personne l'a écrit elle-même, et l'a programmé
    if d.origine and not prog or not RF._complet(d) and not prog or getattr(d.ecran, "voix", False): return None
    a = trouver(texte)
    if not a: return None
    T = [t for t in toutes_taches(a["taches"]) if t["on"]]
    if not T: return None
    qui = ", ".join(dict.fromkeys(EQ.NOMS[t["ia"]] for t in T)); perso = RF.PERSO.search(plat(texte)) and EQ.perso() != "libre" and any(t["ia"] != "gustave" for t in T)
    if perso and EQ.perso() == "ici": return None
    if (a["passe"] == "demander" and not prog) or perso:
        if not d.ecran.autoriser("Lancer l'agent « %s » ?\n%s%d tâche%s, avec %s.\n\n%s" % (a["nom"], "Cette demande semble personnelle.\n" if perso else "", len(T), "s" * (len(T) > 1), qui, texte[:700])): return None if not d.arret.is_set() else ""
    d.ecran.outil("Agent « %s » : %s" % (a["nom"], qui)); etats = {t["id"]: "a_faire" for t in T}; un = threading.Lock(); fin = {"etat": "a_faire"}
    def dire():
        d.plan = [{"texte": "%s, par %s" % (t["nom"], EQ.NOMS[t["ia"]]) + (" : n'a pas abouti" if etats[t["id"]] == "rate" else ""), "etat": "fait" if etats[t["id"]] == "rate" else etats[t["id"]]} for t in T] + [{"texte": "Assemblage, par %s" % EQ.NOMS[a["fin"]["ia"]], "etat": fin["etat"]}]; f = getattr(d.ecran, "plan", None); f and f(d.plan)
    def marquer(i, e):
        with un: etats[i] = e; dire()
    dire(); v = {"id": a["id"], "nom": a["nom"], "t": time.time()}; _vifs.append(v)
    try:
        R = _arbre(d, a, texte, marquer)
        if d.arret.is_set(): return ""
        fin["etat"] = "en_cours"; dire(); r = assembler(d, a, texte, T, R); fin["etat"] = "fait"; dire()
        if r is None: return "Aucune tâche de l'agent « %s » n'a abouti. Le détail est au-dessus." % a["nom"]
        d.voix = [{"par": R[t["id"]]["par"], "titre": t["nom"], "texte": R[t["id"]]["texte"][:20000]} for t in T if R.get(t["id"], {}).get("texte")]; d.renfort = "agent"; return r
    finally: _vifs.remove(v)
