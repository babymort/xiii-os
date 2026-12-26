# OS XIII — l'écoute de GUSTAVE (GS3, GU13) : le son du micro, du téléphone ou de Gustav0 devient du texte ici, sans rien envoyer ailleurs ni garder d'enregistrement.
#   transcrire(son) : 16 kHz, une voie, 16 bits → texte. La page, le téléphone et Gustav0 envoient déjà ce format : aucun fichier son n'est décodé ici.
#   Deux modèles, par sherpa-onnx (Apache-2.0), sur le processeur, sans AVX2 (T420) et sous Windows comme sous OS XIII :
#     légère  Kroko, français (Banafo, CC-BY-SA), 57 Mo : prête en une minute, sur tous les PC. C'est elle aussi qui guette « Gustave » (oreille.py)
#     fine    Parakeet TDT 0.6B v3 (NVIDIA, CC-BY-4.0), 490 Mo : dès 6 Go de mémoire vive. Elle prend le relais de l'autre quand elle est là
#   Mesuré le 24/12 sur 40 phrases de synthèse : dans une pièce bruyante, 13 à 20 % de mots faux pour la fine, contre 42 à 65 % pour Vosk, qui reste le secours de Gustav0.
#   Rien à installer à la main : tout se télécharge à la première utilisation. Le moteur se retire après un quart d'heure sans servir.
# Dossier : celui des voix (emplacements.py), avec leur bibliothèque commune. Application développée par Matthieu Lamotte.
import json, os, queue, re, shutil, struct, subprocess, sys, tarfile, threading, time
from . import ecoute_moteur, gustave as G, parole

DEPOT = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
# genre : nom montré, archive, Go à télécharger, Go libres demandés, fichiers indispensables
MODELES = {"legere": ("Écoute légère", "sherpa-onnx-streaming-zipformer-fr-kroko-2025-08-06.tar.bz2", .057, 1, ("encoder.onnx", "decoder.onnx", "joiner.onnx", "tokens.txt")),
           "fine": ("Écoute fine", "sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8.tar.bz2", .49, 3, ("encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt"))}
MEMOIRE, OUBLI, MAXI = 6, 900, 60                                      # Go de mémoire pour la fine ; secondes avant de se retirer ; secondes de son au plus
_verrou = threading.Lock(); _pose = threading.Lock(); _m = {"p": None, "genre": "", "vu": 0, "essai": 0, "erreur": "", "encours": ""}

class Pas(Exception):
    """L'écoute n'est pas disponible maintenant ; la phrase dit pourquoi."""

def _ancien(): return os.path.join(G.DOSSIER, "ecoute")                 # celle installée avant le 26/12, avec son propre environnement : elle continue de servir
def dossier(genre="fine"): return _ancien() if genre == "fine" and os.path.exists(_ancien() + "/pret") else parole._d("ecoute-" + genre)
def possible(genre=""): return genre != "fine" or G.materiel()["ram"] >= MEMOIRE - .7           # 6 Go annoncés, un peu moins de visibles
def pret(genre=""): return os.path.exists(os.path.join(dossier(genre), "pret")) if genre else pret("legere") or pret("fine")
def meilleur(): return "fine" if pret("fine") and possible("fine") else "legere" if pret("legere") else ""

# --- installation
def installer(genre="fine"):
    """Prépare à côté, puis bascule : une coupure ne laisse jamais un moteur à moitié posé."""
    from . import avis
    nom, archive, go, place, fichiers = MODELES[genre]; d = parole._d("ecoute-" + genre); n = d + ".neuf"; a = parole._d(archive); os.makedirs(os.path.dirname(d), exist_ok=True)
    if shutil.disk_usage(os.path.dirname(d)).free < place << 30: raise Pas("Il faut %d Go libres pour l'écoute" % place)
    try:
        with parole._pose: parole._biblis()
        shutil.rmtree(n, ignore_errors=True); os.makedirs(n + "/modele"); G.telecharger(DEPOT + archive, a, "", go, lambda f, t: avis.avance("ecoute", nom, f, t))
        with tarfile.open(a, "r:bz2") as t:
            for m in t:                                                # certains modèles rangent leurs poids à part (.weights) : tout ce que le moteur peut ouvrir est gardé
                m.name = os.path.basename(m.name)
                if m.isfile() and m.name.endswith((".onnx", ".weights", ".data", "tokens.txt")): t.extract(m, n + "/modele", filter="data")
        if not all(os.path.exists(n + "/modele/" + f) for f in fichiers): raise OSError("modèle incomplet")
        if genre == "legere":
            with open(n + "/modele/noms.txt", "w", encoding="utf-8", newline="\n") as o: o.write("G us t a v e\ng us t a v e\n")          # son nom, en morceaux que ce modèle connaît
        open(n + "/pret", "w").close(); shutil.rmtree(d, ignore_errors=True); os.rename(n, d); os.remove(a)
    except (OSError, EOFError, subprocess.SubprocessError, tarfile.TarError) as e:
        shutil.rmtree(n, ignore_errors=True)
        if isinstance(e, (EOFError, tarfile.TarError)) and os.path.exists(a): os.remove(a)        # archive abîmée : on la reprendra du début
        raise Pas("L'écoute n'a pas pu s'installer (%s)" % str(e)[:120])
    finally: avis.fini("ecoute")

def manque(): return [g for g in ("legere", "fine") if possible(g) and not pret(g)]
def preparer(vite=False):
    """En arrière-plan, une seule à la fois ; après un échec, pas avant dix minutes, sauf si la personne le demande (vite). La légère d'abord : on peut parler dans la minute."""
    if not manque() or not vite and time.time() - _m["essai"] < 600 or not _pose.acquire(blocking=False): return
    _m["essai"] = time.time(); _m["erreur"] = ""
    def poser():
        try:
            for g in manque(): _m["encours"] = g; installer(g); G.notifier("GUSTAVE t'entend" if g == "legere" else "GUSTAVE entend mieux", "Parle au lieu d'écrire : le bouton est à côté de la zone de texte." if g == "legere" else "L'écoute fine est prête, sur ce PC seulement.")
        except Pas as e: _m["erreur"] = str(e); print("ecoute :", e, file=sys.stderr)
        finally: _m["encours"] = ""; _pose.release()
    threading.Thread(target=poser, daemon=True).start()

# --- transcription
def _lecteur(p):
    """Les lignes du moteur, lues par un fil à part : sous Windows, on ne peut pas attendre un tuyau avec une limite de temps."""
    p.lignes = queue.Queue()
    def lire():
        for l in p.stdout: p.lignes.put(l)
        p.lignes.put(b"")
    threading.Thread(target=lire, daemon=True).start()
def _ligne(p, delai):
    """La prochaine ligne du moteur ; vide s'il est mort ou bloqué."""
    try: return p.lignes.get(timeout=delai)
    except queue.Empty: return b""
def commande(genre, *suite):
    """La ligne qui lance un moteur (ecoute_moteur.py), avec la bibliothèque commune ou, pour une installation ancienne, la sienne."""
    d = dossier("fine" if genre == "fine" else "legere"); env = d + "/env/bin/python"; vieux = os.path.exists(env)
    return [env if vieux else sys.executable, "-I", "-X", "utf8", ecoute_moteur.__file__, genre, "" if vieux else parole._d("biblis"), d + "/modele", *map(str, suite)]
def _lancer(genre):
    e = None if G.WINDOWS else {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG")}
    p = subprocess.Popen(commande(genre, max(1, min(4, G.materiel()["coeurs"]))), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=e); _lecteur(p)
    if b'"pret"' not in _ligne(p, 120): p.kill(); raise Pas("Le moteur d'écoute n'a pas démarré")
    return p

def _moteur():
    g = meilleur()
    if _m["p"] and (_m["genre"] != g or _m["p"].poll() is not None): _m["p"].kill(); _m["p"].wait(); _m["p"] = None
    if not _m["p"]: _m["p"] = _lancer(g); _m["genre"] = g
    _m["vu"] = time.time(); return _m["p"]

def chauffer():
    """Le nom vient d'être dit, ou le micro vient de s'ouvrir : le modèle se charge pendant que la personne parle."""
    if pret() and (not _m["p"] or _m["p"].poll() is not None) and _verrou.acquire(blocking=False):
        def f():
            try: _moteur()
            except (Pas, OSError): pass
            finally: _verrou.release()
        threading.Thread(target=f, daemon=True).start()

def ranger():
    """Appelé de temps en temps : rend la mémoire quand l'écoute ne sert plus."""
    if _m["p"] and time.time() - _m["vu"] > OUBLI: arreter(False)
def arreter(attendre=True):
    if not _verrou.acquire(blocking=attendre): return
    try:
        if _m["p"]: _m["p"].kill(); _m["p"].wait(); _m["p"] = None
    finally: _verrou.release()

def transcrire(son):
    """Lève Pas si l'écoute n'est pas là : l'appelant garde alors ce qu'il avait compris."""
    preparer()
    if not pret(): raise Pas(_m["erreur"] or "L'écoute se prépare sur ce PC, réessaie dans une minute")
    son = son[:MAXI * 32000]; son = son[:len(son) // 2 * 2]
    if len(son) < 6400: return ""                                    # moins de 0,2 s
    with _verrou:
        for _ in range(2):                                           # un moteur mort entre-temps est relancé une fois
            try:
                p = _moteur(); p.stdin.write(struct.pack("!I", len(son)) + son); p.stdin.flush(); l = _ligne(p, 120)
                if l: r = json.loads(l); _m["vu"] = time.time(); break
            except (OSError, ValueError): pass
            if _m["p"]: _m["p"].kill(); _m["p"] = None
        else: raise Pas("Le moteur d'écoute s'est arrêté")
    if r.get("erreur"): raise Pas("Je n'ai pas pu lire ce son")
    return corriger(r["texte"])

# Mots de plateau que le modèle entend comme des mots courants. Le tour de phrase décide : « une ruche » reste une ruche.
METIER = [(r"\b(les|mes|tes|des|ces|nos|vos) ruches?\b(?!.*\b(?:abeilles?|miel|apicult\w*)\b)", r"\1 rushes"), (r"\bdé ?ruch(\w*)", r"dérush\1"), (r"\bISOS\b", "ISO"), (r"\bsony (?:fixe?|f ?x) ?trois\b", "Sony FX3"), (r"\bsony fixe? ?(3|6|9|30)\b", r"Sony FX\1"), (r"\bf ?x ?(3|6|9|30)\b", r"FX\1"),
          (r"\bs ?d ?i\b", "SDI"), (r"\bn ?d ?i\b", "NDI"), (r"\ba ?t ?e ?m\b", "ATEM")]
def corriger(t):
    for a, b in METIER: t = re.sub(a, b, t, flags=re.I)
    return t.strip()
