# OS XIII — l'écoute fine de GUSTAVE (GS3) : le son du téléphone ou de Gustav0 devient du texte ici, sans rien envoyer ailleurs ni garder d'enregistrement.
#   transcrire(son) : 16 kHz, une voie, 16 bits → texte. Le téléphone et Gustav0 envoient déjà ce format : aucun fichier son n'est décodé ici.
#   Modèle : Parakeet TDT 0.6B v3 de NVIDIA (CC-BY-4.0), par sherpa-onnx (Apache-2.0), sur le processeur. Marche sans AVX2 (T420).
#   Mesuré le 24/12 sur 40 phrases de synthèse : dans une pièce bruyante, 13 à 20 % de mots faux, contre 42 à 65 % pour Vosk, qui reste le secours.
#   Rien à installer à la main : environ 500 Mo téléchargés à la première utilisation. Il faut 6 Go de mémoire vive ; le moteur se retire après un quart d'heure sans servir.
# Dossier : ~/.local/share/xiii/gustave/ecoute. Application développée par Matthieu Lamotte.
import json, os, re, select, shutil, struct, subprocess, sys, tarfile, threading, time
from . import gustave as G

SOURCE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8.tar.bz2"
MOTEUR = ("sherpa-onnx==2.0.4", "sherpa-onnx-core==2.0.4"); LANCEUR = "/usr/share/xiii/ecoute-moteur.py"
FICHIERS = ("encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt")
MEMOIRE, PLACE, OUBLI, MAXI = 6, 3, 900, 60                          # Go de mémoire ; Go libres pour installer ; secondes avant de se retirer ; secondes de son au plus
_verrou = threading.Lock(); _pose = threading.Lock(); _m = {"p": None, "vu": 0, "essai": 0, "erreur": ""}

class Pas(Exception):
    """L'écoute fine n'est pas disponible maintenant ; la phrase dit pourquoi."""

def dossier(): return os.path.join(G.DOSSIER, "ecoute")
def possible(): return G.materiel()["ram"] >= MEMOIRE - .7           # 6 Go annoncés, un peu moins de visibles
def pret(): return os.path.exists(os.path.join(dossier(), "pret"))

# --- installation
def installer():
    """Prépare à côté, puis bascule : une coupure ne laisse jamais un moteur à moitié posé."""
    d = dossier(); n = d + ".neuf"; a = os.path.join(G.DOSSIER, "ecoute.tar.bz2"); os.makedirs(G.DOSSIER, exist_ok=True)
    if shutil.disk_usage(G.DOSSIER).free < PLACE << 30: raise Pas("Il faut %d Go libres pour l'écoute fine" % PLACE)
    try:
        shutil.rmtree(n, ignore_errors=True); os.makedirs(n + "/modele"); G.telecharger(SOURCE, a, "ecoute", suivre=lambda f, t: None)
        with tarfile.open(a, "r:bz2") as t:
            for m in t:
                m.name = os.path.basename(m.name)
                if m.isfile() and m.name in FICHIERS: t.extract(m, n + "/modele", filter="data")
        if not all(os.path.exists(n + "/modele/" + f) for f in FICHIERS): raise OSError("modèle incomplet")
        subprocess.run(["python3", "-m", "venv", "--without-pip", "--system-site-packages", n + "/env"], check=True, capture_output=True, timeout=120)
        subprocess.run(["python3", "-m", "pip", "--python", n + "/env/bin/python", "install", "-q", "--no-input", "--disable-pip-version-check", "--no-deps", "--only-binary=:all:", *MOTEUR], check=True, capture_output=True, timeout=900)
        open(n + "/pret", "w").close(); shutil.rmtree(d, ignore_errors=True); os.rename(n, d); os.remove(a)
    except (OSError, EOFError, subprocess.SubprocessError, tarfile.TarError) as e:
        shutil.rmtree(n, ignore_errors=True)
        if isinstance(e, (EOFError, tarfile.TarError)) and os.path.exists(a): os.remove(a)        # archive abîmée : on la reprendra du début
        raise Pas("L'écoute fine n'a pas pu s'installer (%s)" % str(e)[:120])

def preparer():
    """En arrière-plan, une seule à la fois ; après un échec, pas avant dix minutes."""
    if pret() or not possible() or time.time() - _m["essai"] < 600 or not _pose.acquire(blocking=False): return
    _m["essai"] = time.time()
    def poser():
        try: G.notifier("GUSTAVE apprend à mieux entendre", "Téléchargement de l'écoute fine (environ 500 Mo), une seule fois."); installer(); _m["erreur"] = ""; G.notifier("GUSTAVE entend mieux", "L'écoute fine est prête, sur ce PC seulement.")
        except Pas as e: _m["erreur"] = str(e); print("ecoute :", e, file=sys.stderr)
        finally: _pose.release()
    threading.Thread(target=poser, daemon=True).start()

# --- transcription
def _ligne(p, delai):
    """La prochaine ligne du moteur ; vide s'il est mort ou bloqué."""
    return p.stdout.readline() if select.select([p.stdout], [], [], delai)[0] else b""

def _lancer():
    d = dossier(); e = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG")}
    p = subprocess.Popen([d + "/env/bin/python", LANCEUR, d + "/modele", str(max(1, min(4, G.materiel()["coeurs"])))], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=e)
    if b'"pret"' not in _ligne(p, 120): p.kill(); raise Pas("Le moteur d'écoute n'a pas démarré")
    return p

def _moteur():
    if not _m["p"] or _m["p"].poll() is not None: _m["p"] = _lancer()
    _m["vu"] = time.time(); return _m["p"]

def chauffer():
    """Gustav0 vient d'entendre son nom : le modèle se charge pendant que la personne parle."""
    if pret() and possible() and (not _m["p"] or _m["p"].poll() is not None) and _verrou.acquire(blocking=False):
        def f():
            try: _moteur()
            except (Pas, OSError): pass
            finally: _verrou.release()
        threading.Thread(target=f, daemon=True).start()

def ranger():
    """Appelé de temps en temps : rend la mémoire quand l'écoute ne sert plus."""
    if _m["p"] and time.time() - _m["vu"] > OUBLI and _verrou.acquire(blocking=False):
        try: _m["p"].kill(); _m["p"].wait(); _m["p"] = None
        finally: _verrou.release()

def transcrire(son):
    """Lève Pas si l'écoute fine n'est pas là : l'appelant garde alors ce qu'il avait compris."""
    if not possible(): raise Pas("Ce PC n'a pas assez de mémoire pour l'écoute fine (%d Go)" % MEMOIRE)
    if not pret(): preparer(); raise Pas(_m["erreur"] or "L'écoute fine se prépare sur ce PC, réessaie dans quelques minutes")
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
