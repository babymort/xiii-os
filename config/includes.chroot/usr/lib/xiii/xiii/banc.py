# OS XIII — le banc d'essai (GA9) : la même question à deux modèles, ou au même modèle avec et sans une compétence. Les deux réponses, le temps, la mémoire : la personne choisit.
#   lancer(metier, question, A, B)     A et B : {"modele": « base », clé, « cle:… » ou « adresse:… », "competence": id ou « »}
#   etat()                             où en est l'essai, et les réponses déjà arrivées      arreter()
# Les deux passent l'un après l'autre, sans outil ni fichier, dans les mêmes conditions. Un modèle absent se télécharge si la personne le demande.
# Application développée par Matthieu Lamotte.
import os, re, subprocess, threading, time
from . import accords as A, gustave as G, moteurs as M

QUESTIONS = {"discuter": ["J'ai deux jours de libres et 100 euros. Propose-moi un week-end près de Lyon.", "Explique-moi simplement pourquoi le ciel est bleu."],
             "code": ["Écris une fonction Python qui renomme des vidéos en ajoutant la date de tournage, avec un essai à blanc.", "Ce code plante, trouve pourquoi : L = [1, 2, 3]\nfor i in range(4): print(L[i])"],
             "reflechir": ["Compare la location et l'achat d'une caméra à 6 000 euros, pour 40 jours de tournage par an.", "Un train part à 14 h 10 et roule 2 h 55 avec 12 minutes de retard. À quelle heure arrive-t-il ?"],
             "ecrire": ["Écris un mail à un client pour annoncer trois jours de retard, sans m'excuser trois fois.", "Écris une scène de dix lignes : deux techniciens attendent un comédien qui ne viendra pas."],
             "traduire": ["Traduis en anglais : On tourne la séquence à l'épaule, au plus près du comédien, sans répétition.", "Traduis en français : The gaffer killed the key light, so we pushed the shot to magic hour."],
             "dessiner": ["une caméra de cinéma rouge sur une table en bois, lumière de fenêtre", "une rue de Lyon sous la pluie, la nuit, néons"]}
_e = {"etape": "", "essais": []}; _arret = [None]; _un = threading.Lock()
class Pas(ValueError):
    """Une phrase à montrer."""

def candidats(metier):
    """Ce qu'on peut comparer pour ce métier ; « la » : déjà utilisable."""
    if metier not in QUESTIONS: raise Pas("Ce métier ne se compare pas ici")
    b = G.PAR_CLE.get(G.lire_etat().get("actif")) or G.palier(); R = [] if metier == "dessiner" else [{"id": "base", "nom": "%s, le modèle de base" % b[1], "la": True, "avis": "", "go": 0}]
    return R + [{"id": x["id"], "nom": x["nom"], "la": x.get("la", True), "avis": x.get("avis", ""), "go": x.get("go", 0), "prend": x["id"] in M.etat().get("a_prendre", [])} for x in M.liste(metier) if x["genre"] != "compte" and not x.get("avis", "").startswith("Trop") and x["id"] != b[0]]

def _memoire():
    """Mémoire vive tenue par le second moteur, en Go ; 0 si on ne sait pas."""
    p = M.etat().get("pid") or 0
    try:
        if G.WINDOWS: t = subprocess.run(["tasklist", "/FI", "PID eq %d" % p, "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=10).stdout; return round(int(re.sub(r"\D", "", t.strip().split('","')[-1])) / 1e6, 1)
        return round(int(re.search(r"VmRSS:\s+(\d+)", open("/proc/%d/status" % p).read()).group(1)) / 1e6, 1)
    except (OSError, ValueError, AttributeError, IndexError, subprocess.SubprocessError): return 0

def _moteur(metier, k):
    if k == "base": return None
    if k.startswith(("cle:", "adresse:")): return M.source(k)
    p = G.PAR_CLE.get(k)
    if not p or not M.present(k): raise Pas("Ce modèle n'est pas encore sur ce PC")
    return {"par": "ici", "id": k, "cle": k, "nom": "ce PC", "modele": p[1], "ctx": M.contexte(p), "metier": metier}

def _repondre(metier, question, x, arret):
    from . import cerveau as C, competences as K, emprunt as EM, trouver_competences as TR
    o = _moteur(metier, x["modele"]); r = x["r"]; savoir = ""
    if x.get("competence"):
        c = next((y for y in K.toutes() if y["id"] == x["competence"]), None); t = K.contenu(c) if c else K.entete(TR.preparer(x["competence"])["texte"])[1]
        savoir = "[Savoir-faire : appuie-toi dessus pour répondre, sans le citer.\n%s]\n\n" % K.extrait(t, question, 5200)
    L = [{"role": "system", "content": M.CONSIGNES.get(metier, M.BASE)}, {"role": "user", "content": savoir + question}]
    if o and o["par"] == "ici":                                      # le chargement du modèle ne compte pas dans son temps de réponse
        r["dit"] = "Chargement"; c, y = EM.envoyer(o, {"messages": [{"role": "user", "content": "Bonjour"}], "max_tokens": 1}, arret); [None for _ in EM.lignes(o, y)]; c.close()
    r["dit"] = "Répond"; t0 = time.time(); un = [0]
    def flux(t): un[0] = un[0] or time.time(); r["reponse"] = t
    url, nom, cle = (G.API, "gustave", "") if not o else (o["url"], o["nom_modele"], o["cle_api"]) if o["par"] == "ligne" else (o, C.PRETE, "")
    m = C.appel(url, L, nom, cle, None, flux, arret, max_tokens=1500); fin = time.time(); t = (m.get("content") or "").strip(); v = (m.get("timings") or {}).get("predicted_per_second")
    r.update(reponse=C.boucle(t) or t or "Pas de réponse.", secondes=round(fin - t0, 1), premier=round((un[0] or fin) - t0, 1), vitesse=round(v, 1) if v else 0, memoire=_memoire() if o and o["par"] == "ici" else 0)

def _dessiner(question, x, arret):
    from . import images as IM
    r = x["r"]; t0 = time.time(); r["dit"] = "Dessine"; f = IM.creer(question, dire=lambda t: r.update(dit=t), modele=x["modele"]); r.update(image=f, secondes=round(time.time() - t0, 1), memoire=0)

def lancer(metier, question, a, b):
    if metier not in QUESTIONS: raise Pas("Ce métier ne se compare pas ici")
    question = str(question or "").strip()[:4000]; X = [{"modele": str((x or {}).get("modele") or "base"), "competence": str((x or {}).get("competence") or "")} for x in (a, b)]
    if len(question) < 3: raise Pas("Écris une question")
    if X[0] == X[1]: raise Pas("Choisis deux choses différentes à comparer")
    if A.arrete(): raise Pas("Tout est arrêté")
    from . import images as IM
    for x in X:
        if metier == "dessiner" and x["modele"] not in IM.MODELES: raise Pas("Modèle inconnu")
        if metier != "dessiner": _moteur(metier, x["modele"])
        x["nom"] = (IM.MODELES[x["modele"]][0] if metier == "dessiner" else (G.PAR_CLE.get(G.lire_etat().get("actif")) or G.palier())[1] if x["modele"] == "base" else M.nommer(x["modele"])) + (", avec la compétence" if x["competence"] else ", sans la compétence" if any(y["competence"] for y in X) else ""); x["r"] = {"dit": "Attend son tour", "reponse": ""}
    if not _un.acquire(blocking=False): raise Pas("Un essai est déjà en cours")
    from .cerveau import Arret
    arret = _arret[0] = Arret(); _e.clear(); _e.update(etape="encours", metier=metier, question=question, essais=X)
    def faire():
        try:
            for x in X:
                if arret.is_set() or A.arrete(): x["r"]["dit"] = "Arrêté"; continue
                try: _dessiner(question, x, arret) if metier == "dessiner" else _repondre(metier, question, x, arret); x["r"]["dit"] = "Arrêté" if arret.is_set() else ""
                except Exception as e: x["r"].update(dit="", erreur="Arrêté" if arret.is_set() else str(e)[:200] or "Cet essai n'a pas marché")
        finally: _e["etape"] = "fini"; _un.release()
    threading.Thread(target=faire, daemon=True).start(); return etat()
def arreter(): _arret[0] and _arret[0].arreter(); return etat()
def etat(): return {"etape": _e.get("etape", ""), "metier": _e.get("metier", ""), "question": _e.get("question", ""), "essais": [{"modele": x["modele"], "competence": x["competence"], "nom": x["nom"], **{k: v for k, v in x["r"].items() if k != "image"}, "image": bool(x["r"].get("image"))} for x in _e.get("essais", [])]}
def image(n):
    """Le chemin du dessin numéro n de cet essai, ou None."""
    try: return _e["essais"][int(n)]["r"].get("image")
    except (KeyError, IndexError, ValueError): return None
