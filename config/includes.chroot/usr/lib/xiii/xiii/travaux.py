# OS XIII — la file de travaux de GUSTAVE (GD6) : plusieurs demandes à la suite, faites l'une après l'autre, même page fermée.
#   ajouter() / ordonner() : écrits par la page du téléphone, ses réglages et le courrier de Drive. veiller() les fait, dans le service de GUSTAVE.
#   Chaque travail est une conversation comme une autre : elle se suit, et ce qui demande un accord l'attend. Pendant ce temps, le suivant commence.
#   Coupé par un redémarrage : repris seul si rien n'avait encore été changé ; sinon le modèle continue avec la liste de ce qui est fait, ou on te demande.
#   Le bilan vient du journal (registre.py), pas de ce que le modèle raconte.
# Fichier : ~/.local/share/xiii/gustave/travaux.json (écrire seulement par modifier(), sous verrou).
# Application développée par Matthieu Lamotte.
import datetime, fcntl, json, os, secrets, sys, threading, time
from . import accords as A, config, gustave as G

MAXI, GARDES, ENSEMBLE = 100, 40, 3                                  # travaux dans la file ; travaux finis gardés ; commencés en même temps (un seul calcule, les autres attendent un accord)
FINIS = ("fait", "rate", "annule")

def _f(): return os.path.join(G.DOSSIER, "travaux.json")
def lire():
    try: d = json.load(open(_f(), encoding="utf-8")); return {"pause": bool(d["pause"]), "L": d["L"]}
    except (OSError, ValueError, KeyError): return {"pause": False, "L": []}

def modifier(f):
    os.makedirs(G.DOSSIER, exist_ok=True)
    with open(_f() + ".verrou", "w") as v:
        fcntl.flock(v, fcntl.LOCK_EX); d = lire(); r = f(d); finis = [x for x in d["L"] if x["etat"] in FINIS]
        vieux = {x["id"] for x in finis[:-GARDES]}; d["L"] = [x for x in d["L"] if x["id"] not in vieux]; config.ecrire_json(_f(), d, 0o600, ensure_ascii=False); return r

def changer(i, **kv): modifier(lambda d: [x.update(kv) for x in d["L"] if x["id"] == i])

def ajouter(textes, source="", joints=()):
    """Une demande par texte. Les fichiers joints vont avec chacune. Rend les identifiants."""
    T = [t.strip()[:8000] for t in textes if isinstance(t, str) and t.strip()]
    if not T: raise ValueError("Écrivez une demande")
    def f(d):
        if sum(x["etat"] not in FINIS for x in d["L"]) + len(T) > MAXI: raise ValueError("La file est pleine : cent travaux au plus")
        N = [{"id": secrets.token_hex(5), "texte": "\n".join([t] + ["Fichier joint : " + j[:300] for j in joints]), "etat": "attente", "source": source[:60], "t": time.time(), "cid": ""} for t in T]; d["L"] += N; return [x["id"] for x in N]
    return modifier(f)

def ordonner(ordre, i=""):
    """pause / reprendre (toute la file, ou un travail), annuler, retirer, monter, refaire, vider (les finis)."""
    def f(d):
        if not i and ordre in ("pause", "reprendre"): d["pause"] = ordre == "pause"; return True
        if ordre == "vider": d["L"] = [x for x in d["L"] if x["etat"] not in FINIS]; return True
        x = next((x for x in d["L"] if x["id"] == i), None)
        if not x: return False
        e = x["etat"]
        if ordre == "pause" and e in ("attente", "encours"): x.update({"etat": "pause"} if e == "attente" else {"ordre": "pause"})
        elif ordre == "reprendre" and e in ("pause", "coupe"): x.update(etat="attente", suite=e == "coupe" or bool(x.get("debut")))
        elif ordre == "annuler" and e not in FINIS: x.update({"ordre": "annuler"} if e == "encours" else {"etat": "annule", "fin": time.time()})
        elif ordre == "refaire" and e in ("rate", "annule"): d["L"].remove(x); d["L"].append(dict({k: x[k] for k in ("texte", "source")}, id=secrets.token_hex(5), etat="attente", t=time.time(), cid=""))
        elif ordre == "retirer" and e != "encours": d["L"].remove(x)
        elif ordre == "monter" and e == "attente": d["L"].remove(x); d["L"].insert(next((k for k, y in enumerate(d["L"]) if y["etat"] == "attente"), len(d["L"])), x)
        else: return False
        return True
    return modifier(f)

# --- bilan, d'après le journal
def actions(i):
    from . import registre as J
    return [x for x in reversed(J.lire(n=400)) if str(x.get("lot", "")).startswith("trav-%s-" % i)]

def bilan(i, texte="", L=None):
    """L : des lignes du journal choisies autrement (commun.py)."""
    faits, rates, F = [], [], []
    for x in actions(i) if L is None else L:
        (faits if x["etat"] == "fait" else rates).append(x["phrase"].split("\n")[0][:160] + ("" if x["etat"] in ("fait", "refuse") or not x.get("res") else " : " + x["res"].split("\n")[0].removeprefix("Erreur : ")[:160]) + (" (refusé)" if x["etat"] == "refuse" else ""))
        for v in x.get("trace") or [] if x["etat"] == "fait" else []:
            F += v[1] if v[0] == "cree" else [v[1]] if v[0] == "ecrit" else [b for _a, b in v[1]] if v[0] == "deplace" else []
        if x["etat"] == "fait" and x["outil"] in ("creer_image", "retoucher_image", "agrandir_image", "creer_video", "animer_image", "capture_ecran") and " : " in x.get("res", ""): F.append(x["res"].split(" : ", 1)[1].strip())
    return {"texte": texte[:2000], "faits": faits[:40], "rates": rates[:20], "fichiers": [p for p in dict.fromkeys(F) if os.path.isfile(p)][:60]}

def demande(x, petit):
    """Ce qu'on dit à GUSTAVE pour ce travail. Rend None s'il vaut mieux demander à la personne."""
    if not x.get("suite"): return x["texte"]
    D = [a["phrase"].split("\n")[0][:200] for a in actions(x["id"]) if a["etat"] == "fait"]
    if not D or petit: return x["texte"]
    return "%s\n\n(Ce travail a été coupé. Déjà fait, à ne pas refaire :\n- %s\nContinue ce qui manque.)" % (x["texte"], "\n- ".join(D[-30:]))

# --- le service
class Service:
    def __init__(self): self.F = {}                                  # travail → sa conversation en cours

    def debut(self):
        """Au démarrage : ce qui était en cours a été coupé."""
        def f(d):
            for x in d["L"]:
                if x["etat"] != "encours": continue
                vide = not any(a["etat"] == "fait" for a in actions(x["id"])); x.pop("ordre", None)
                if x.get("reprises", 0) < 1 and (vide or not self.petit()): x.update(etat="attente", suite=True, reprises=x.get("reprises", 0) + 1)
                else: x.update(etat="coupe", bilan=bilan(x["id"], "Coupé par l'arrêt du PC."))
        if any(x["etat"] == "encours" for x in lire()["L"]): modifier(f)

    @staticmethod
    def petit():
        from . import cerveau as C, emprunt
        o = emprunt.prendre()
        return C.moteur()[1] == "gustave" and G.petit(emprunt.cle_du_rang(o["rang"]) if o else G.lire_etat().get("actif") or G.palier()[0])

    def lancer(self, x):
        from . import distance as D
        cid = x["cid"] or datetime.datetime.now().strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2); f = D.fil(cid, True); f.d.origine = "trav-%s-" % x["id"]
        changer(x["id"], etat="encours", cid=cid, debut=x.get("debut") or time.time()); self.F[x["id"]] = f; f.demander(demande(x, self.petit()), travail=True)

    def finir(self, x, f):
        """La réponse est venue, ou on l'a arrêtée."""
        from . import distance as D, programmes as P
        f.d.origine = ""; del self.F[x["id"]]; o = x.get("ordre"); t = next((m["content"] for m in reversed(f.d.messages) if m["role"] == "assistant" and m.get("content")), "") if not f.d.arret.is_set() else ""
        if o == "pause" or not o and f.d.arret.is_set(): return modifier(lambda d: [(y.update(etat="pause"), y.pop("ordre", None)) for y in d["L"] if y["id"] == x["id"]])
        b = bilan(x["id"], t); question = any(getattr(g, "attente", None) for g in f.d.guides)
        e = "annule" if o == "annuler" else "rate" if f.erreur or P.RATE.match(t) or b["rates"] and not b["faits"] else "fait"
        if question: b["question"] = True
        modifier(lambda d: [(y.update(etat=e, fin=time.time(), bilan=b), y.pop("ordre", None)) for y in d["L"] if y["id"] == x["id"]])
        if e != "annule": self.prevenir(dict(x, etat=e, bilan=b)); self.rendre(dict(x, etat=e, bilan=b))

    def prevenir(self, x):
        """Un échec ou une question tout de suite ; sinon une seule notification, quand la file est vide."""
        from . import pousser
        L = lire()["L"]; reste = [y for y in L if y["etat"] in ("attente", "encours")]; lien = "/#" + x["cid"]; t = x["texte"].split("\n")[0]
        if x["etat"] == "rate": pousser.envoyer("Un travail n'a pas abouti", t + "\n" + x["bilan"]["texte"][:160], lien); G.notifier("Un travail de GUSTAVE n'a pas abouti", t[:120])
        elif x["bilan"].get("question"): pousser.envoyer("GUSTAVE a une question", x["bilan"]["texte"][:200], lien)
        elif not reste:
            n = sum(y["etat"] == "fait" and y.get("fin", 0) > x["t"] - 1 for y in L); pousser.envoyer("GUSTAVE a fini" if n < 2 else "GUSTAVE a fini tes %d travaux" % n, t, lien if n < 2 else "/#travaux")

    def rendre(self, x):
        """Les résultats remontent dans le dossier GUSTAVE de Drive, s'il est branché."""
        from . import drive
        if drive.actif() and x["source"]: threading.Thread(target=drive.deposer, args=(x,), daemon=True).start()

    def tour(self):
        d = lire(); vus = {x["id"] for x in d["L"]}
        for i in [i for i in self.F if i not in vus]: self.F.pop(i).d.arret.arreter()
        for x in d["L"]:
            f = self.F.get(x["id"])
            if not f: continue
            if not f.occupe: self.finir(x, f); continue
            if x.get("ordre") and not f.d.arret.is_set(): f.d.arret.arreter()
            a = {"n": sum(e["t"] == "outil" for e in list(f.E)), "dit": next((e["texte"][:120] for e in reversed(list(f.E)) if e["t"] in ("outil", "etat")), ""), "accord": bool(f.attend)}
            if a != x.get("avance"): changer(x["id"], avance=a)
        if d["pause"] or A.arrete() or len(self.F) >= ENSEMBLE or any(not f.attend for f in self.F.values()): return
        x = next((x for x in lire()["L"] if x["etat"] == "attente"), None)
        if not x: return
        from . import cerveau as C, emprunt
        if C.moteur()[1] == "gustave" and not emprunt.capable(): return        # le modèle se charge encore
        self.lancer(x)

def veiller():
    def boucle():
        s = Service()
        try: s.debut()
        except Exception as e: print("travaux :", e, file=sys.stderr)
        while True:
            try: s.tour()
            except Exception as e: print("travaux :", e, file=sys.stderr)
            time.sleep(1)
    threading.Thread(target=boucle, daemon=True).start()
