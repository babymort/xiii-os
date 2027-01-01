# OS XIII — les déroulés (T11) : des étapes qui s'enchaînent toutes seules, à la main ou à heure fixe, et qui s'arrêtent là où la personne veut donner son accord.
#   {id, nom, on, dossier, quand: {jours: [0 à 6], heure: "18:30"} | {une: "2027-01-08T18:00"} | {carte: true} | None, etapes: [{g: "demande" | "accord" | "attente" | "copier" | "effacer", t, ia}], cours: {fil, k, etat, t, dit} | None, fait: "2026-12-27 18:30"}
# Chaque lancement a sa conversation : on y lit tout ce qui s'est passé. Une étape refusée, en panne ou sans réponse arrête le déroulé, et GUSTAVE le dit. Application développée par Matthieu Lamotte.
import json, os, re, secrets, threading, time
from . import accords as A, avis, config, gustave as G
GENRES = {"demande": "Demander", "accord": "Attendre mon accord", "attente": "Attendre", "copier": "Copier la carte", "effacer": "Vider la carte"}; RETARD = 3600          # un PC éteint à l'heure dite : rattrapé pendant une heure
_verrou = threading.RLock(); _vifs = {}; _cartes = {}          # la carte de chaque déroulé en cours : où elle est, et sa copie
class Pas(ValueError):
    """Impossible, avec la raison."""

def _fic(): return os.path.join(G.DOSSIER, "deroules.json")
def lire():
    with _verrou:                                                    # sous Windows, un fichier en train d'être remplacé ne s'ouvre pas : il semblerait vide
        try: L = json.load(open(_fic(), encoding="utf-8")); return [x for x in L if isinstance(x, dict) and x.get("id")]
        except (OSError, ValueError): return []
def _ecrire(L): os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_fic(), L, 0o600, ensure_ascii=False)
def un(i): return next((x for x in lire() if x["id"] == i), None)
def _changer(i, **k):
    with _verrou: L = lire(); [x.update(k) for x in L if x["id"] == i]; _ecrire(L)

def enregistrer(d):
    """Contrôle et garde un déroulé venu de la page."""
    from . import distance as D, equipe as EQ
    nom = re.sub(r"\s+", " ", str(d.get("nom") or "")).strip()[:60]; E = []
    for x in (d.get("etapes") or [])[:20]:
        g = x.get("g"); t = str(x.get("t") or "").strip()[:4000]
        if g not in GENRES: raise Pas("Étape inconnue")
        if g == "attente":
            if not re.fullmatch(r"\d{1,4}", t) or not 1 <= int(t) <= 1440: raise Pas("Une attente se donne en minutes, de 1 à 1440")
        elif g == "copier": t = "\n".join(y.strip() for y in t.split("\n") if y.strip())          # un dossier par ligne ; aucun : Vidéos, « Rushes »
        elif g == "effacer":
            t = ""
            if not any(y["g"] == "copier" for y in E): raise Pas("« Vider la carte » vient après « Copier la carte »")
        elif not t: raise Pas("Une étape est vide")
        E.append({"g": g, "t": t, "ia": x.get("ia") if g == "demande" and x.get("ia") in EQ.NOMS else ""})
    if not nom: raise Pas("Donne un nom à ce déroulé")
    if not any(x["g"] in ("demande", "copier") for x in E): raise Pas("Il faut au moins une demande")
    q = d.get("quand"); quand = None
    if any(x["g"] == "copier" for x in E) and not (q or {}).get("carte"): raise Pas("« Copier la carte » demande un déroulé qui part quand une carte est branchée")
    if (q or {}).get("carte"): quand = {"carte": True}
    elif (q or {}).get("une"):
        try: quand = {"une": time.strftime("%Y-%m-%dT%H:%M", time.strptime(str(q["une"])[:16], "%Y-%m-%dT%H:%M"))}
        except ValueError as x: raise Pas("Donne un jour et une heure") from x
    elif q:
        J = sorted({j for j in q.get("jours") or [] if isinstance(j, int) and 0 <= j <= 6}); h = str(q.get("heure") or "")
        if not J: raise Pas("Choisis au moins un jour")
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", h): raise Pas("Donne une heure")
        quand = {"jours": J, "heure": h}
    ou = os.path.realpath(os.path.expanduser(str(d["dossier"]))) if d.get("dossier") else ""
    if ou and (not os.path.isdir(ou) or not D.permis(ou)): raise Pas("Ce dossier ne peut pas être choisi")
    with _verrou:
        L = lire(); v = next((x for x in L if x["id"] == d.get("id")), None)
        if v and (v.get("cours") or {}).get("etat") == "encours": raise Pas("Il est en train de se dérouler : arrête-le d'abord")
        n = {"id": v["id"] if v else secrets.token_hex(4), "nom": nom, "on": d.get("on") is not False, "dossier": ou, "quand": quand, "etapes": E, "cours": v.get("cours") if v else None, "fait": v.get("fait", "") if v and v.get("quand") == quand else time.strftime("%Y-%m-%d %H:%M")}
        if v: L[L.index(v)] = n
        else: L.append(n)
        _ecrire(L); return n["id"]
def effacer(i): arreter(i); [_ecrire([x for x in lire() if x["id"] != i])]

def lancer(i, depuis=0, carte=None):
    """Une conversation neuve, ou la même si on reprend en route."""
    from . import distance as D
    with _verrou:
        d = un(i)
        if not d: raise Pas("Ce déroulé n'existe plus")
        if i in _vifs: raise Pas("Il se déroule déjà")
        if A.arrete(): raise Pas("Tout est arrêté. Appuie d'abord sur Reprendre.")
        c = d.get("cours") or {}; fil = c["fil"] if depuis and c.get("fil") and D.fil(c["fil"]) else time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2); f = D.fil(fil, True)
        if not depuis:
            f.titre = "%s, %s" % (d["nom"], time.strftime("%d/%m %H:%M"))
            if d["dossier"] and os.path.isdir(d["dossier"]): f.d.dossier = d["dossier"]
        if (d.get("quand") or {}).get("carte") and not (depuis and _cartes.get(i)):          # lancé à la main : la carte déjà branchée
            from . import carte_sd
            carte = carte or next((x["ou"] for x in carte_sd.cartes()), None)
            if not carte: raise Pas("Branche d'abord une carte")
        _cartes[i] = {"ou": carte} if carte else _cartes.get(i) or {}; _vifs[i] = stop = threading.Event(); _changer(i, cours={"fil": fil, "k": depuis, "etat": "encours", "t": time.time(), "dit": ""})
    threading.Thread(target=_derouler, args=(d, f, depuis, stop), daemon=True).start(); return fil
def arreter(i):
    from . import distance as D
    s = _vifs.get(i)
    if s: s.set(); c = (un(i) or {}).get("cours") or {}; f = D.fil(c.get("fil", "")) if c.get("fil") else None; f and f.occupe and f.d.arret.arreter()

def _derouler(d, f, k, stop):
    i = d["id"]; etat, dit = "fini", ""
    try:
        for k in range(k, len(d["etapes"])):
            e = d["etapes"][k]; _changer(i, cours={"fil": f.id, "k": k, "etat": "encours", "t": time.time(), "dit": ""})
            if stop.is_set(): etat = "arrete"; break
            if e["g"] == "attente":
                if stop.wait(int(e["t"]) * 60): etat = "arrete"; break
            elif e["g"] in ("copier", "effacer"):
                r = _carte(d, f, e, k, stop)
                if r != "ok": etat, dit = ("arrete", "") if stop.is_set() else ("refuse", "Tu as gardé la carte telle quelle.") if r == "non" else ("rate", r); break
            elif e["g"] == "accord":
                _changer(i, cours={"fil": f.id, "k": k, "etat": "accord", "t": time.time(), "dit": e["t"]}); avis.dire("« %s » attend ton accord" % d["nom"], e["t"][:160], "info", cle="deroule-" + i)
                r = _demander_accord(f, e["t"], stop); avis.retirer("deroule-" + i)
                if not r: etat, dit = ("arrete", "") if stop.is_set() else ("refuse", "Tu n'as pas donné ton accord à l'étape %d." % (k + 1)); break
            else:
                while f.occupe and not stop.is_set(): time.sleep(.2)
                if stop.is_set(): etat = "arrete"; break
                f.d.force = e["ia"]; n = len(f.d.messages); f.demander(e["t"], True)
                while f.occupe: time.sleep(.2)
                if stop.is_set() or f.d.arret.is_set(): etat = "arrete"; break
                if f.erreur or len(f.d.messages) <= n + 1 or f.d.messages[-1]["role"] != "assistant": etat, dit = "rate", "L'étape %d n'a pas abouti." % (k + 1); break
    except Exception as x: print("déroulés :", x); etat, dit = "rate", "L'étape %d n'a pas abouti." % (k + 1)
    _vifs.pop(i, None); _changer(i, cours={"fil": f.id, "k": k, "etat": etat, "t": time.time(), "dit": dit})
    if etat != "arrete": avis.dire({"fini": "« %s » est terminé", "refuse": "« %s » s'est arrêté", "rate": "« %s » s'est arrêté"}[etat] % d["nom"], dit or "Tout est dans sa conversation.", "bien" if etat == "fini" else "erreur", cle="deroule-" + i)
def _carte(d, f, e, k, stop):
    """Copier ou vider la carte, sans modèle. Rend « ok », « non », ou la raison de l'échec. Ce qui s'est passé reste dans la conversation."""
    from . import carte_sd as CS, veillee
    c = _cartes.get(d["id"]) or {}; i = d["id"]
    def dire(q, r): f.d.messages += [{"role": "user", "content": q}, {"role": "assistant", "content": r}]; f.dire("moi", texte=q, n=len(f.d.messages) - 3); f.dire("reponse", texte=r); f.garder(); f.dire("fin", n=len(f.d.messages))
    while f.occupe and not stop.is_set(): time.sleep(.2)
    f.occupe = True
    try:
        if e["g"] == "copier":
            if not c.get("ou"): raise CS.Pas("La carte n'est plus branchée")
            f.etat("Lit la carte")
            with veillee.pendant(): x = CS.copier(c["ou"], [y for y in e["t"].split("\n") if y], f.etat, stop.is_set)
            c["copie"] = x["i"]; f.d.dossier = x["dest"][0]; dire("Copie la carte et vérifie-la", CS.dit(x)); return "ok"
        if not c.get("copie") and c.get("ou"): c["copie"] = CS.derniere(c["ou"])
        if not c.get("copie"): raise CS.Pas("Je n'ai pas copié cette carte : je ne la vide pas")
        q = CS.question(c["copie"]); _changer(i, cours={"fil": f.id, "k": k, "etat": "accord", "t": time.time(), "dit": q.split("\n")[0]}); avis.dire("« %s » attend ton accord" % d["nom"], q.split("\n")[0], "info", cle="deroule-" + i); f.occupe = False
        r = _demander_accord(f, q, stop); avis.retirer("deroule-" + i); f.occupe = True
        if not r: return "non"
        n, reste = CS.vider(c["copie"], stop.is_set); dire("Vide la carte", "%d fichier%s effacé%s de la carte.%s" % (n, *["s" * (n > 1)] * 2, " %d resté%s dessus : changé%s depuis la copie, ou protégé%s." % (reste, *["s" * (reste > 1)] * 3) if reste else " Tu peux la retirer.")); return "ok"
    except (CS.Pas, OSError) as x: dire("Copie la carte et vérifie-la" if e["g"] == "copier" else "Vide la carte", "Je me suis arrêté : %s" % x); return str(x)
    finally: f.occupe = False
_vues = {"ids": None}
def cartes_neuves():
    """Les cartes branchées depuis le dernier regard. Celles déjà là au démarrage ne lancent rien."""
    from . import carte_sd
    C = {x["id"]: x["ou"] for x in carte_sd.cartes()}; vieux, _vues["ids"] = _vues["ids"], set(C); return [o for i, o in C.items() if i not in vieux] if vieux is not None else []
def _demander_accord(f, t, stop):
    from . import cerveau as C
    f.occupe = True; f.d.arret = C.Arret(); fin = threading.Event()
    def guetter():
        while not fin.wait(.3):
            if stop.is_set(): f.d.arret.arreter(); return
    threading.Thread(target=guetter, daemon=True).start()
    try: return f.autoriser(t)
    finally: fin.set(); f.occupe = False; f.dire("fin")

def a_lancer(t=None):
    """Ceux dont l'heure est venue, une seule fois par horaire."""
    t = t or time.time(); R = []
    for d in lire():
        q = d.get("quand")
        if not d["on"] or not q or d["id"] in _vifs: continue
        if q.get("carte"): continue
        if q.get("une"):
            u = time.mktime(time.strptime(q["une"], "%Y-%m-%dT%H:%M")[:8] + (-1,))
            if u <= t < u + RETARD and d.get("fait", "") < q["une"].replace("T", " "): R.append((d["id"], q["une"].replace("T", " ")))
            continue
        x = time.localtime(t); prevu = time.mktime((x.tm_year, x.tm_mon, x.tm_mday, int(q["heure"][:2]), int(q["heure"][3:]), 0, 0, 0, -1)); cle = time.strftime("%Y-%m-%d %H:%M", time.localtime(prevu))
        if x.tm_wday in q["jours"] and prevu <= t < prevu + RETARD and d.get("fait", "") < cle: R.append((d["id"], cle))
    return R
def veiller():
    with _verrou:
        L = lire()
        for x in L:                                                  # coupé par un redémarrage : la page propose de reprendre à cette étape
            if (x.get("cours") or {}).get("etat") in ("encours", "accord"): x["cours"].update(etat="coupe", dit="Le PC s'est arrêté à l'étape %d." % (x["cours"]["k"] + 1))
        if L: _ecrire(L)
    def boucle():
        tour = 0
        while True:
            try:
                if any((x.get("quand") or {}).get("carte") and x["on"] for x in lire()):
                    for ou in cartes_neuves():
                        for x in lire():
                            if (x.get("quand") or {}).get("carte") and x["on"] and x["id"] not in _vifs and not A.arrete():
                                time.sleep(2); lancer(x["id"], carte=ou); break          # une carte, un déroulé : le premier allumé
                else: _vues["ids"] = None
                tour += 1
                if tour % 4 != 1: time.sleep(5); continue
                for i, cle in ([] if A.arrete() else a_lancer()):
                    _changer(i, fait=cle)
                    try: lancer(i)
                    except Pas as e: print("déroulés :", e)
            except Exception as e: print("déroulés :", e)
            time.sleep(5)
    threading.Thread(target=boucle, daemon=True).start()

JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
def dite(q):
    if not q: return "À la main"
    if q.get("carte"): return "Quand une carte est branchée"
    if q.get("une"): return time.strftime("Le %d/%m à %H h %M, une fois", time.strptime(q["une"], "%Y-%m-%dT%H:%M"))
    J = q["jours"]; j = "Tous les jours" if len(J) == 7 else "Du lundi au vendredi" if J == [0, 1, 2, 3, 4] else "Le week-end" if J == [5, 6] else "Chaque " + (JOURS[J[0]] if len(J) == 1 else ", ".join(JOURS[x] for x in J[:-1]) + " et " + JOURS[J[-1]]); return "%s à %s" % (j, q["heure"].replace(":", " h "))
def panneau():
    from . import copies as K
    return {"L": [dict(d, dit=dite(d.get("quand")), dossier=d["dossier"].replace(os.path.expanduser("~"), "~", 1)) for d in lire()], "ias": K.possibles()}
def resume(): n = sum(1 for d in lire() if d["on"]); return "%d prêt%s." % (n, "s" * (n > 1)) if n else "Des étapes qui s'enchaînent toutes seules."
def ordonner(c):
    q, i = c.get("faire"), str(c.get("id") or "")
    if q == "garder": enregistrer(c.get("d") or {})
    elif q == "effacer": effacer(i)
    elif q == "activer": _changer(i, on=c.get("on") is True)
    elif q == "lancer": return dict(panneau(), fil=lancer(i))
    elif q == "reprendre":
        d = un(i); x = (d or {}).get("cours") or {}
        if x.get("etat") not in ("coupe", "rate", "refuse", "arrete"): raise Pas("Rien à reprendre")
        return dict(panneau(), fil=lancer(i, x["k"]))
    elif q == "arreter": arreter(i)
    else: raise Pas("Demande inconnue")
    return panneau()
