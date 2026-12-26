# OS XIII, GUSTAVE — sa version, et les mises à jour : ce que montre « Version et mise à jour », et ce que Visi annonce (MJ1).
# Application (Windows, Mac, Linux) : miseajour.py, à côté de ce dossier, cherche dans le dépôt, vérifie la signature et installe ; ici on demande et on raconte.
# OS XIII : GUSTAVE fait partie du système (maj.py). Il annonce, et l'installation passe par Paramètres › Mises à jour, avec le mot de passe.
#   tableau() / ordonner(c)    la page des réglages
#   annonce()                  la carte de Visi : une version à installer, ou celle qui vient de l'être ; None s'il n'y a rien à dire
#   seule(), libre(), attendre(), annoncer()   pour la boucle de l'application (demarrer.py)
#   repondre(d, texte)         « quelle version ? », « mets-toi à jour »
# Application développée par Matthieu Lamotte.
import json, os, re, sys, threading, time
from . import gustave as G
from .francais import plat

JOUR = 86400; _touche = [time.time()]; _os = threading.Lock(); _cherche = [False]
def _app():
    """Le module de mise à jour de l'application, ou None sous OS XIII."""
    try: import miseajour; return miseajour
    except ImportError: return None
def seule(): return G.reglage().get("maj_seule") is True
def touche(): _touche[0] = time.time()
def occupe():
    """Une réponse s'écrit, on lui parle, ou un gros fichier arrive."""
    from . import avis, distance as D, oreille
    return any(f.occupe for f in list(D._fils.values())) or bool(avis.telechargements()) or time.time() < float(getattr(oreille, "_g", {}).get("pause") or 0)
def libre(): return not occupe() and time.time() - _touche[0] > 600
def attendre(maxi=600):
    from . import distance as D
    fin = time.time() + maxi
    while any(f.occupe for f in list(D._fils.values())) and time.time() < fin: time.sleep(.5)

# ---------------------------------------------------------------- OS XIII
def _f(): return os.path.join(G.DOSSIER, "version-os.json")
def _lire_os():
    try: d = json.load(open(_f(), encoding="utf-8")); return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}
def _chercher_os():
    """Demande au dépôt s'il y a du neuf. Lecture seule : rien n'est téléchargé."""
    from . import maj
    with _os:
        _cherche[0] = True
        try:
            r = maj.verifier(); L = [str(m)[:300] for _d, m in r.get("nouveautes", [])][:12]
            d = {"quand": int(time.time()), "resultat": "dispo" if r.get("dispo") else "a_jour", "detail": "", "distant": r.get("distant", ""), "date": r.get("date", ""), "lignes": L}
        except Exception as x: d = dict(_lire_os(), quand=int(time.time()), resultat="attente", detail="Pas de connexion au dépôt (%s)" % str(x)[:120])
        finally: _cherche[0] = False
        os.makedirs(G.DOSSIER, exist_ok=True); json.dump(d, open(_f() + ".tmp", "w", encoding="utf-8"), ensure_ascii=False); os.replace(_f() + ".tmp", _f()); return d
def veiller():
    """OS XIII : deux minutes après le démarrage, puis toutes les six heures. L'application a sa propre boucle."""
    if _app(): return                                                # maj.py n'existe pas dans l'application
    from . import maj
    if not os.path.exists(maj.VERSION): return
    def boucle():
        time.sleep(120)
        while True: d = _chercher_os(); annoncer(d["resultat"], d.get("distant", "")); time.sleep(6 * 3600)
    threading.Thread(target=boucle, daemon=True).start()

# ---------------------------------------------------------------- où on en est
def _num(v): return [int(x) for x in re.findall(r"\d+", str(v))]
def etat():
    """{app, nom, version, date, resultat, detail, quand, dispo: {version, lignes} ou None, passees, avant, etape, dit, part}"""
    M = _app()
    if M:
        e = M.etat(); r = e.get("derniere_recherche") or {}; v = str(e.get("version") or ""); L = e.get("nouveautes") or []; p = e.get("proposee") or {}
        p = p if p.get("numero", 0) > e.get("numero", 0) else {}; neuf = [x for x in L if v and _num(x["version"]) > _num(v) and p and _num(x["version"]) <= _num(p["version"])]
        avant = e.get("precedente_version") if e.get("precedente") and os.path.isdir(M.chemin_version(M.dossier(), e["precedente"])) else ""
        d = {"app": True, "nom": "GUSTAVE", "version": v, "canal": "essais" if e.get("canal") == "beta" else "public", "dispo": {"version": p["version"], "lignes": [l for x in neuf for l in x["lignes"]][:12]} if p else None, "passees": [x for x in L if not v or _num(x["version"]) <= _num(v)][:8], "avant": avant or "", **M.SUIVI}
    else:
        from . import maj
        o = maj.version(); r = _lire_os(); la = str(o.get("commit") or "")[:7]; neuf = r.get("resultat") == "dispo" and r.get("distant") and r["distant"][:7] != la
        d = {"app": False, "nom": "OS XIII", "version": "" if o.get("version") == "inconnue" else str(o.get("version") or ""), "canal": "public" if o.get("branche") == "main" else "essais", "dispo": {"version": "du %s" % _jour(r.get("date", "")) if r.get("date") else r["distant"], "cle": r["distant"], "lignes": r.get("lignes") or []} if neuf else None, "passees": [], "avant": "", "etape": "cherche" if _cherche[0] else "", "dit": "Je regarde le dépôt" if _cherche[0] else "", "part": None}
    x = next((x for x in d["passees"] if x["version"] == d["version"]), None)
    return dict(d, date=x["date"] if x else "", resultat=r.get("resultat", ""), detail=r.get("detail", ""), quand=int(r.get("quand") or 0))
def _jour(t):
    try: return time.strftime("%d/%m", time.strptime(t[:10], "%Y-%m-%d"))
    except ValueError: return t
def _cle(x): return x.get("cle") or x["version"]
def resume():
    e = etat(); return "%s est disponible." % ("La " + e["dispo"]["version"] if e["app"] else "Une nouvelle version") if e["dispo"] else ("Version %s." % e["version"] if e["version"] else "")
def tableau(): return dict(etat(), seule=seule())
def panneau(): return tableau()
def ordonner(c):
    f = c.get("faire"); M = _app(); e = etat()
    if f == "chercher":
        if M: M.DEMANDE[:] = ["chercher"]; M.SUIVI.update(etape="cherche", dit="Je regarde le dépôt", part=None)
        elif not _cherche[0]: _cherche[0] = True; threading.Thread(target=_chercher_os, daemon=True).start()
    elif f == "installer":
        if not e["dispo"]: raise ValueError("Tu as déjà la dernière version.")
        if M: M.DEMANDE[:] = ["installer"]; M.SUIVI.update(etape="installe", dit="J'attends la fin de la réponse en cours" if occupe() else "Je prépare la version %s" % e["dispo"]["version"], part=None)
        else:
            from . import systeme as S
            S.detacher(["xiii-parametres", "--page", "maj"])
    elif f == "revenir":
        if not M or not e["avant"]: raise ValueError("Il n'y a pas de version précédente à reprendre.")
        try: v = M.revenir()
        except M.Refus as x: raise ValueError(str(x)) from None
        M.SUIVI.update(etape="relance", dit="Retour à la version %s" % v, part=None); G.regler(version_vue=v); M.DEMANDE[:] = ["relancer"]
    elif f == "seule": G.regler(maj_seule=c.get("on") is True)
    elif f == "plus-tard": G.regler(maj_tard={"cle": _cle(e["dispo"]), "t": time.time()}) if e["dispo"] else None
    elif f == "vue": G.regler(version_vue=e["version"])
    else: raise ValueError("Je ne connais pas cette action.")
    return tableau()

# ---------------------------------------------------------------- ce que Visi annonce
def annonce():
    e = etat()
    if e["etape"] in ("installe", "relance"): return None
    r = G.reglage(); vue = r.get("version_vue")
    if e["app"] and e["version"] and vue != e["version"]:
        if vue or e["avant"]: x = next((x for x in e["passees"] if x["version"] == e["version"]), None); return {"genre": "faite", "version": e["version"], "lignes": (x or {}).get("lignes", [])[:3], "app": True}
        G.regler(version_vue=e["version"])                            # première installation : rien à annoncer
    d = e["dispo"]; t = r.get("maj_tard") or {}
    if not d or seule() and e["app"] or t.get("cle") == _cle(d) and time.time() - t.get("t", 0) < JOUR: return None
    return {"genre": "dispo", "version": d["version"], "lignes": d["lignes"][:3], "app": e["app"]}
def annoncer(quoi, version):
    """Après chaque passage : la cloche et une notification, une seule fois par version. Une version refusée se dit aussi."""
    from . import avis
    if quoi != "dispo": avis.retirer("version") if quoi == "a_jour" else None; return
    if seule() and _app() or G.reglage().get("maj_dite") == version: return
    G.regler(maj_dite=version); e = etat(); L = (e["dispo"] or {}).get("lignes") or []
    G.notifier("GUSTAVE %s est disponible" % version if e["app"] else "Une nouvelle version d'OS XIII est disponible", L[0] if L else "Ouvre GUSTAVE pour l'installer.", "info", "version")

VERSION = re.compile(r"\b(?:quelle|c'est quoi (?:ta|la)|numero de) (?:est (?:ta|la) )?version\b(?! (?:de |d'|du |des )(?!gustave))|\bta version\b|\btu es (?:en )?quelle version\b")
MAJ = re.compile(r"\b(?:mets?|mettre)[- ]toi a jour\b|\bte mettre a jour\b|\b(?:tu (?:es|as)|es-tu|t'es) (?:bien )?a jour\b|\bnouvelle version de (?:gustave|toi)\b|\bmises? a jour de gustave\b")
def repondre(_d, texte):
    p = plat(texte)
    if len(p.split()) > 12 or not (VERSION.search(p) or MAJ.search(p)): return None
    e = etat(); v = "%s %s" % (e["nom"], e["version"]) if e["version"] else e["nom"]; ou = " Tout est dans Réglages, Ce PC, Version et mise à jour."
    if re.search(r"\b(?:mets?|mettre)[- ]toi a jour\b", p) and e["dispo"]: ordonner({"faire": "installer"}); return "J'installe la %s et je reviens dans quelques secondes. Tes conversations ne bougent pas." % e["dispo"]["version"] if e["app"] else "J'ouvre les mises à jour d'OS XIII : c'est toi qui lances l'installation."
    if e["dispo"]: return "Je suis en %s, et la %s est disponible. Dis « mets-toi à jour » et je l'installe." % (v, e["dispo"]["version"]) if e["app"] else "Tu es sur %s, et une version plus récente est disponible." % v + ou
    if MAJ.search(p): ordonner({"faire": "chercher"}); return "Je suis en %s. Je regarde s'il y a plus récent, et je te préviens." % v
    return "%s.%s" % (v, ou)
