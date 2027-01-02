# OS XIII — la puissance de ce PC (ID5) : mesurée avec le modèle qui tourne déjà, puis traduite en « quel GUSTAVE lui va le mieux ».
#   mesurer()        une vingtaine de secondes : vitesse de lecture et d'écriture réelles. Aucun téléchargement, rien ne sort du PC.
#   prevoir(p)       (mots-machine lus par seconde, écrits par seconde) pour n'importe quel modèle, déduits de la mesure ; None sans mesure
#   panneau()        les modèles de base, leur vitesse prévue ici et le modèle idéal      proposition() : ce que la fenêtre propose une fois
# Pourquoi c'est possible : pour écrire un mot, la machine relit tout le modèle. Vitesse × poids reste donc à peu près constant sur un PC donné.
# Jamais de changement sans accord : GUSTAVE propose, la personne choisit. Application développée par Matthieu Lamotte.
import json, re, sys, threading, time, urllib.request
from . import gustave as G, vitesse

CONFORT, PATIENCE = (7, 40), (2.5, 12)                                # (écrits, lus) par seconde. Confort : le texte arrive plus vite qu'on ne le lit. Patience : supportable, on attend
MOTS = .7                                                              # un mot-machine vaut environ 0,7 mot français
_un = threading.Lock(); _e = {"etape": "", "dit": ""}

def poids(p):
    """Ce que la machine relit vraiment à chaque mot, en Go. Un modèle à experts (« 35B-A3B ») n'en emploie qu'une petite part à la fois."""
    m = re.search(r"-(\d+(?:\.\d+)?)B-A(\d+(?:\.\d+)?)B", p[2] + " " + p[3], re.I); return p[4] * min(1, 1.6 * float(m.group(2)) / float(m.group(1))) if m else p[4]
def signature(m=None): m = m or G.materiel(); return "%s|%.0f|%s|%.0f|%s" % (m["coeurs"], m["ram"], m["gpu"], m["vram"], G.moteur_vulkan(G.serveur_llama()))
def lue():
    """La dernière mesure, si le PC est toujours le même (une carte ou une barrette ajoutée : à refaire)."""
    x = G.lire_etat().get("puissance") or {}; return x if x.get("pc") == signature() else {}
def _sur_carte(p, m): return G.moteur_vulkan(G.serveur_llama(p[0])) and m["vram"] >= p[4] + 1.5

def prevoir(p, m=None, x=None):
    x = lue() if x is None else x; m = m or G.materiel()
    if not x: return None
    v = x.get("vus", {}).get(p[0])
    if v: return tuple(v)                                            # mesuré, pas prévu
    k = poids(p); ici, la = x["carte"], _sur_carte(p, m)
    if ici and not la:                                               # la mesure vient de la carte, ce modèle n'y tient pas : la part qui déborde passe par la mémoire du PC, bien plus lente
        part = min(1, max(0, (m["vram"] - 1.5) / p[4])) if m["vram"] else 0; lent = (24, 130) if m["avx2"] else (12, 60)
        return tuple(round(1 / (part * k / d + (1 - part) * k / c), 1) for d, c in ((x["lecture"], lent[1]), (x["ecriture"], lent[0])))
    return round(x["lecture"] / k * .9, 1), round(x["ecriture"] / k * .9, 1)

def _question():
    """Un texte jamais vu : le moteur ne peut pas repartir de ce qu'il a déjà lu."""
    import secrets
    return "Note %s. " % secrets.token_hex(6) + "Le tournage commence mardi à Lyon, avec trois caméras, un son direct et une lumière douce. L'équipe arrive à huit heures, le repas est à midi trente et la journée finit à dix-neuf heures. " * 9 + "\nRaconte cette journée en détail :"
def _passage(delai, port=0, n=72):
    q = urllib.request.Request("http://127.0.0.1:%d/completion" % (port or G.PORT), json.dumps({"prompt": _question(), "n_predict": n, "cache_prompt": False, "ignore_eos": True, "temperature": .7}).encode(), G.entetes())
    with urllib.request.urlopen(q, timeout=delai) as r: t = json.load(r)["timings"]
    return float(t["prompt_per_second"]), float(t["predicted_per_second"])

def mesurer():
    """Mesure et retient. Lève ValueError avec une phrase à montrer."""
    if not _un.acquire(blocking=False): raise ValueError("La mesure est déjà en cours.")
    try:
        _e.update(etape="encours", dit="GUSTAVE lit et écrit un texte d'essai. Une vingtaine de secondes, plus sur un vieux PC.")
        e = G.lire_etat(); p = G.PAR_CLE.get(e.get("actif")); t0 = time.time()
        while G.occupe() and time.time() - t0 < 120: time.sleep(1)    # une réponse en cours fausserait tout
        if not p or not G.eveille(): raise ValueError("Le modèle n'est pas prêt. Réessaie quand GUSTAVE répond.")
        try: l, v = _passage(600)
        except (OSError, ValueError, KeyError, TypeError) as x: raise ValueError("La mesure n'a pas abouti : %s" % x) from x
        if l <= 0 or v <= 0: raise ValueError("La mesure n'a rien donné. Réessaie.")
        m = G.materiel(); k = poids(p); avant = lue(); d = {"t": time.time(), "pc": signature(m), "modele": p[0], "carte": _sur_carte(p, m), "lecture": round(l * k, 1), "ecriture": round(v * k, 1), "vus": dict(avant.get("vus", {}) if avant.get("carte") == _sur_carte(p, m) else {}, **{p[0]: [round(l, 1), round(v, 1)]})}
        lent = G.lent(p); G.ecrire_etat(puissance=d, vitesses=dict(G.lire_etat().get("vitesses") or {}, **{p[0]: round(v, 1)}))
        if G.lent(p) != lent and not G.petit(p[0]): G.regler(relance=time.time())        # le moteur se règle autrement selon que ce modèle est lent ici ou non
        else: G.chauffer()                                             # le texte d'essai a chassé les consignes déjà lues
        _e.update(etape="fini", dit=""); return d
    except ValueError as x: _e.update(etape="rate", dit=str(x)); raise
    finally: _un.release()
def lancer(): _e.update(etape="encours", dit="GUSTAVE lit et écrit un texte d'essai. Une vingtaine de secondes, plus sur un vieux PC."); threading.Thread(target=lambda: _sans_bruit(mesurer), daemon=True).start()
def _sans_bruit(f):
    try: return f()
    except ValueError as x: print("puissance :", x, file=sys.stderr)

def bases(): return [p for p in G.PALIERS if p[0] != "essai"]
def ideal(m=None, x=None):
    """Le plus capable qui reste confortable ici. Sans mesure : le choix d'après la mémoire et la carte graphique."""
    m = m or G.materiel(); bon = [p for p in bases() if G.tient(p, m) and (v := prevoir(p, m, x)) and v[1] >= CONFORT[0] and v[0] >= CONFORT[1] and (p[4] < 5 or vitesse.attente(*v) <= 25)]          # sans ses guides, un grand modèle relit beaucoup de consignes
    if (lue() if x is None else x):
        k = (bon[-1] if bon else bases()[0])[0]; p = G.PAR_CLE["mini"]; v = k == "micro" and G.tient(p, m) and prevoir(p, m, x)
        return "mini" if v and v[1] >= PATIENCE[0] and v[0] >= PATIENCE[1] else k          # le tout petit modèle comprend nettement moins bien : seulement si l'autre fait vraiment attendre
    return G.choisir(m)

def dire(p, v):
    """Des secondes qu'on se représente, pas des mots-machine. Dix lignes : 130 mots."""
    s = 130 / MOTS / max(.1, v[1]); t = "%d secondes" % max(1, round(s)) if s < 90 else "%d minutes" % round(s / 60)
    return "Dix lignes en %s environ" % t
def panneau():
    m = G.materiel(); x = lue(); k = G.PAR_CLE.get(G.lire_etat().get("actif")); i = ideal(m); L = []
    for p in bases():
        ok = G.tient(p, m); v = prevoir(p, m) if ok else None
        avis = "Il lui faut %d Go de mémoire, ce PC en a %.0f." % (p[5], m["ram"]) if not ok else dire(p, v) + (", mesuré ici." if p[0] in x.get("vus", {}) else ", d'après la mesure.") if v else "Vitesse inconnue tant que ce PC n'est pas mesuré."
        if v and (v[1] < CONFORT[0] or v[0] < CONFORT[1]): avis += " Trop lent pour ce PC." if v[1] < PATIENCE[0] or v[0] < PATIENCE[1] else " Il faudra patienter."
        L.append({"id": p[0], "nom": p[1], "go": p[4], "dit": avis, "tient": ok, "ideal": p[0] == i, "actif": bool(k) and p[0] == k[0]})
    return {"mesure": x.get("t", 0), "encours": _e["etape"] == "encours", "dit": _e["dit"], "rate": _e["etape"] == "rate", "ideal": i, "modeles": L}

def proposition():
    """Une seule fois par mesure : un modèle plus capable, ou plus vif, va mieux à ce PC. None s'il n'y a rien à dire."""
    x = lue(); e = G.lire_etat(); a = G.PAR_CLE.get(e.get("actif"))
    if not x or not a or e.get("etape") != "pret" or a not in bases() or G.reglage().get("puissance_vue") == x["t"]: return None
    i = ideal(); p = G.PAR_CLE[i]
    if i == a[0]: return None
    mieux = p[4] > a[4]; return {"id": i, "nom": p[1], "go": p[4], "mieux": mieux, "dit": "Ce PC est assez puissant pour « %s », plus capable que « %s ». %s." % (p[1], a[1], dire(p, prevoir(p))) if mieux else "« %s » est lent sur ce PC. « %s » répondra plus vite. %s." % (a[1], p[1], dire(p, prevoir(p)))}
def repondre(oui):
    x, q = lue(), proposition(); G.regler(puissance_vue=x.get("t", 0))
    if oui and q:
        from . import moteurs
        moteurs.choisir("discuter", q["id"])

def au_besoin():
    """Au premier démarrage, et après un changement de matériel : la mesure se fait seule, quand GUSTAVE est au repos."""
    def attendre():
        time.sleep(45)
        for _ in range(60):
            if lue(): return
            if G.lire_etat().get("etape") == "pret" and G.repond() and not G.occupe(): return _sans_bruit(mesurer)
            time.sleep(30)
    if not lue(): threading.Thread(target=attendre, daemon=True).start()
