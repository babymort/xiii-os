# OS XIII — envoyer plus tard (PT5) : une demande qui part toute seule à l'heure dite, ou quand la limite de Claude repart, dans sa conversation et avec l'IA choisie.
#   garder(c)   {fil, texte, fichiers, ia, quand: "2027-01-02T09:00" ou "limite", espace}        retirer(i)        veiller()   dans le service de GUSTAVE
# Un PC éteint à l'heure dite : elle part dès qu'il se rallume, dans les douze heures. Après, GUSTAVE prévient et la garde, sans l'envoyer. Application développée par Matthieu Lamotte.
import datetime, json, os, re, secrets, threading, time
from . import accords as A, avis, config, gustave as G
RETARD, MAXI = 12 * 3600, 30; _verrou = threading.RLock()
class Pas(ValueError):
    """Impossible, avec la raison."""
def _f(): return os.path.join(G.DOSSIER, "plus-tard.json")
def lire():
    with _verrou:
        try: L = json.load(open(_f(), encoding="utf-8")); return [x for x in L if isinstance(x, dict) and x.get("id")]
        except (OSError, ValueError): return []
def _ecrire(L): os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), L, 0o600, ensure_ascii=False)
def _repart(k):
    """Quand la limite de cette IA repart, ou 0 si elle n'est pas proche."""
    from . import compteurs, renfort as RF
    r = RF.repos(k)
    if r: return r
    try: L = compteurs.relever(k) or []
    except Exception as e: print("plus tard :", e); L = []
    L = L.get("L") if isinstance(L, dict) else L; L = [x for x in L or [] if isinstance(x, dict) and x.get("reset", 0) > time.time() and x.get("part", 0) >= .5]; return min((x["reset"] for x in L), default=0)
def garder(c):
    from . import distance as D, equipe as EQ
    t = str(c.get("texte") or "").strip()[:20000]; ia = c.get("ia") if c.get("ia") in EQ.NOMS else ""; fil = str(c.get("fil") or ""); J = [str(x)[:300] for x in c.get("fichiers") or []][:10]; q = str(c.get("quand") or "")
    if not t: raise Pas("Écris d'abord ta demande")
    if fil and (not D.CID.fullmatch(fil) or not D.fil(fil)): raise Pas("Cette conversation n'existe plus")
    if q == "limite":
        ia = ia or "claude"; r = _repart(ia)
        if not r: raise Pas("La limite de %s n'est pas entamée : ta demande peut partir maintenant" % EQ.NOMS[ia])
        t_ = r + 90
    else:
        try: t_ = datetime.datetime.fromisoformat(q).timestamp()
        except ValueError as e: raise Pas("Donne un jour et une heure") from e
        if t_ < time.time() - 60: raise Pas("Cette heure est déjà passée")
        if t_ > time.time() + 366 * 86400: raise Pas("Un an au plus")
    with _verrou:
        L = lire()
        if len(L) >= MAXI: raise Pas("Trente demandes en attente au plus")
        L.append({"id": secrets.token_hex(4), "fil": fil, "texte": "\n".join([t] + ["Fichier joint : " + x for x in J]), "ia": ia, "t": t_, "limite": q == "limite", "espace": str(c.get("espace") or "") if not fil else "", "dossier": str(c.get("dossier") or "") if not fil else "", "rate": False}); _ecrire(L)
    return panneau()
def retirer(i):
    with _verrou: _ecrire([x for x in lire() if x["id"] != i])
def _partir(x):
    from . import distance as D, espaces_travail as ET, renfort as RF
    if x["ia"] and RF.repos(x["ia"]): x["t"] = RF.repos(x["ia"]) + 90; return False          # la limite n'est pas encore repartie
    f = D.fil(x["fil"]) if x["fil"] else None
    if x["fil"] and not f: avis.dire("Une demande n'est pas partie", "Sa conversation a été effacée : « %s »" % x["texte"][:120], "erreur"); return True
    if f and f.occupe or sum(y.occupe and not y.attend for y in D._fils.values()) >= 2: return False
    if not f:
        f = D.fil(time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2), True)
        try: x["espace"] and ET.mettre(f.id, x["espace"]); x["dossier"] and f.travailler(x["dossier"])
        except ValueError as e: print("plus tard :", e)
    f.d.force = x["ia"]; f.demander(x["texte"]); avis.dire("Ta demande est partie", x["texte"].split("\n")[0][:160], "info", cle="plus-tard-" + x["id"]); return True
def tour(n=None):
    n = n or time.time()
    if A.arrete(): return
    with _verrou:
        L = lire(); R = []; change = False
        for x in L:
            if x["rate"] or x["t"] > n: R.append(x); continue
            change = True
            if n - x["t"] > RETARD: x["rate"] = True; avis.dire("Une demande n'est pas partie", "Le PC était éteint à l'heure dite : « %s »" % x["texte"][:120], "erreur"); R.append(x); continue
            try: parti = _partir(x)
            except Exception as e: print("plus tard :", e); parti = False
            if not parti: R.append(x)
        if change: _ecrire(R)
def veiller():
    def boucle():
        while True:
            time.sleep(5)
            try: tour()
            except Exception as e: print("plus tard :", e)
    threading.Thread(target=boucle, daemon=True).start()
def panneau(): return {"L": [{k: x[k] for k in ("id", "fil", "ia", "t", "limite", "rate")} | {"texte": x["texte"].split("\nFichier joint")[0][:300]} for x in sorted(lire(), key=lambda x: x["t"])]}
def ordonner(c):
    q = c.get("faire")
    if q == "garder": return garder(c)
    if q == "retirer": retirer(str(c.get("id") or "")); return panneau()
    if q == "maintenant":
        with _verrou:
            L = lire()
            for x in L:
                if x["id"] == c.get("id"): x.update(t=time.time() - 1, rate=False)
            _ecrire(L)
        tour(); return panneau()
    raise Pas("Demande inconnue")
