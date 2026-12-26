# OS XIII — la voix de GUSTAVE sur ce PC (PA) : des voix françaises à télécharger au besoin, qui parlent sans Internet.
#   catalogue()                              les voix, avec un extrait à écouter avant de télécharger
#   installer(pack) / retirer(pack)          un paquet peut contenir plusieurs voix
#   dire(texte, voix, vitesse, hauteur)      le son, prêt à jouer (WAV). vitesse 0,7 à 1,5 ; hauteur en demi-tons, de -6 à +6
# Moteur : sherpa-onnx (Apache-2.0), le même pour toutes ces voix. Il se pose tout seul au premier usage, et rend sa mémoire cinq minutes après la dernière phrase.
# La hauteur se règle sans abîmer la voix : elle parle plus lentement, puis le son est joué plus vite d'autant (ou l'inverse). La durée ne change pas.
# Application développée par Matthieu Lamotte.
import glob, io, json, os, platform, re, shutil, struct, sys, tarfile, threading, time, urllib.request, wave, zipfile
from . import gustave as G

DEPOT = "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/"
PACKS = {"supertonic": ("Supertonic 3", "sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2", .1, "Supertone", "Open RAIL-M"),
         "siwis": ("Siwis", "vits-piper-fr_FR-siwis-medium.tar.bz2", .07, "Piper, corpus SIWIS", "CC BY 4.0"),
         "tom": ("Tom", "vits-piper-fr_FR-tom-medium.tar.bz2", .07, "Piper", "voir la fiche de Piper"),
         "upmc": ("Jessica et Pierre", "vits-piper-fr_FR-upmc-medium.tar.bz2", .08, "Piper, corpus UPMC", "voir la fiche de Piper")}
# « Gilles » (Piper) a été écarté le 26/12 : son fichier ignore les voyelles nasales, « planning est prêt » devient « plan n'est pas vrai ».
# (identifiant, prénom donné ici, f ou h, paquet, numéro dans le paquet, ce qu'on entend)
VOIX = [("st-f1", "Alice", "f", "supertonic", 0, "Claire et posée"), ("st-f2", "Bérénice", "f", "supertonic", 1, "Vive"), ("st-f3", "Clara", "f", "supertonic", 2, "Douce"), ("st-f4", "Diane", "f", "supertonic", 3, "Assurée"), ("st-f5", "Élise", "f", "supertonic", 4, "Légère"),
        ("st-h1", "Adrien", "h", "supertonic", 5, "Naturelle"), ("st-h2", "Basile", "h", "supertonic", 6, "Grave"), ("st-h3", "Côme", "h", "supertonic", 7, "Énergique"), ("st-h4", "Damien", "h", "supertonic", 8, "Calme"), ("st-h5", "Étienne", "h", "supertonic", 9, "Chaude"),
        ("siwis", "Siwis", "f", "siwis", 0, "Lectrice, très régulière"), ("jessica", "Jessica", "f", "upmc", 0, "Neutre"), ("tom", "Tom", "h", "tom", 0, "La voix de Gustav0"), ("pierre", "Pierre", "h", "upmc", 1, "Neutre")]
PAR_ID = {v[0]: v for v in VOIX}; ESSAI = "Bonjour, je suis GUSTAVE. Ta journée est prête, et il me reste une question sur l'interview de mardi."
# Versions fixées et essayées : depuis la 2.0, sherpa-onnx ne sait plus prononcer un texte pour les voix Piper (espeak-ng en a été retiré), elles restent muettes.
BIBLIS = (("sherpa-onnx", "1.13.8"), ("sherpa-onnx-core", "1.13.8"), ("numpy", "2.5.5")); PRET = "pret-" + BIBLIS[0][1]

def _d(*x): return os.path.join(G.lieu("voix", x[0]), *x[1:]) if x else G.dossier_modeles("voix")
def present(pack): return os.path.exists(_d(pack, "pret"))
def reglage():
    r = G.reglage().get("voix"); r = r if isinstance(r, dict) else {}; v = str(r.get("voix") or "")
    return {"voix": v, "vitesse": min(1.5, max(.7, float(r.get("vitesse") or 1))), "hauteur": min(6, max(-6, int(r.get("hauteur") or 0))), "auto": r.get("auto") is True}
def regler(c):
    r = reglage()
    if "voix" in c:
        v = str(c["voix"])
        if v and v not in PAR_ID and not v.startswith("systeme"): raise ValueError("Voix inconnue")
        if v in PAR_ID and not present(PAR_ID[v][3]): raise ValueError("Télécharge d'abord cette voix.")
        r["voix"] = v[:200]
    try:
        if "vitesse" in c: r["vitesse"] = min(1.5, max(.7, float(c["vitesse"])))
        if "hauteur" in c: r["hauteur"] = min(6, max(-6, int(c["hauteur"])))
    except (TypeError, ValueError): raise ValueError("Réglage de voix incorrect") from None
    if "auto" in c: r["auto"] = c["auto"] is True
    G.regler(voix=r)
def catalogue():
    from . import distance as D
    return {"reglage": reglage(), "essai": ESSAI, "encours": dict(_e), "voix": [{"id": i, "nom": n, "genre": g, "pack": p, "dit": d, "la": present(p), "extrait": os.path.exists(os.path.join(D.PAGES, "voix", i + ".mp3"))} for i, n, g, p, _s, d in VOIX],
            "packs": {k: {"nom": n, "mo": round(go * 1000), "auteur": a, "licence": l, "la": present(k)} for k, (n, _f, go, a, l) in PACKS.items()}}

# ---------------------------------------------------------------- installer
_e = {"pack": "", "dit": "", "erreur": ""}; _un = threading.Lock(); _pose = threading.Lock()          # _pose : la bibliothèque, partagée avec l'écoute (ecoute.py)
def _roue(paquet, version):
    """L'archive officielle (PyPI) qui va avec ce système : une roue est un zip, rien d'autre à installer. Son empreinte est vérifiée."""
    d = json.load(urllib.request.urlopen(urllib.request.Request("https://pypi.org/pypi/%s/%s/json" % (paquet, version), headers={"User-Agent": "OS-XIII-GUSTAVE"}), timeout=30)); py = "cp%d%d" % sys.version_info[:2]; arm = platform.machine().lower() in ("arm64", "aarch64")
    va = "win_arm64" if G.WINDOWS and arm else "win_amd64" if G.WINDOWS else r"macosx.*(?:arm64|universal2)" if sys.platform == "darwin" and arm else r"macosx.*(?:x86_64|universal2)" if sys.platform == "darwin" else r"manylinux.*aarch64" if arm else r"manylinux.*x86_64"
    for u in d["urls"]:
        n = u["filename"]
        if n.endswith(".whl") and re.search(va, n) and (("-%s-%s" % (py, py)) in n or "-py3-none-" in n): return u["url"], u["digests"]["sha256"], u["size"], n
    raise OSError("la voix n'existe pas pour ce système (%s)" % paquet)
def _biblis():
    if os.path.exists(_d("biblis", PRET)): return
    from . import avis
    shutil.rmtree(_d("biblis"), ignore_errors=True); os.makedirs(_d("biblis"))
    for p, version in BIBLIS:
        u, sha, t, n = _roue(p, version); f = _d(n); G.telecharger(u, f, "", 0, lambda a, b: avis.avance("voix", "Moteur de la parole", a, b or t)); G.verifier(f, "sha256:" + sha)
        with zipfile.ZipFile(f) as z: z.extractall(_d("biblis"))
        os.remove(f)
    open(_d("biblis", PRET), "w").close()
def installer(pack, attendre=False):
    if pack not in PACKS: raise ValueError("Voix inconnue")
    if present(pack): return
    if not _un.acquire(blocking=False): raise ValueError("Une voix se télécharge déjà.")
    _e.update(pack=pack, dit="Téléchargement", erreur=""); nom = PACKS[pack][0]
    def faire():
        from . import avis
        try:
            with _pose: _biblis()
            f = _d(PACKS[pack][1]); G.telecharger(DEPOT + PACKS[pack][1], f, "", PACKS[pack][2], lambda a, b: avis.avance("voix", "Voix %s" % nom, a, b)); _e["dit"] = "Installation"
            shutil.rmtree(_d(pack), ignore_errors=True)
            with tarfile.open(f) as t: t.extractall(_d(pack), filter="data")
            os.remove(f)
            if not _config(pack): raise OSError("paquet incomplet")
            open(_d(pack, "pret"), "w").close(); _parler(ESSAI[:20], next(v for v in VOIX if v[3] == pack), 1); _e.update(pack="", dit="")
            if not reglage()["voix"]: regler({"voix": next(v[0] for v in VOIX if v[3] == pack)})
            avis.dire("Voix installée", "%s. Elle parle sans Internet." % nom, "bien", "voix", "voix")
        except Exception as x:
            shutil.rmtree(_d(pack), ignore_errors=True); _e.update(pack="", dit="", erreur="La voix %s n'a pas pu s'installer : %s." % (nom, str(x)[:160])); print("parole :", x, file=sys.stderr); avis.dire("La voix ne s'est pas installée", str(x)[:200], "erreur", "voix", "voix")
        finally: avis.fini("voix"); _un.release()
    t = threading.Thread(target=faire, daemon=True); t.start(); attendre and t.join()
def retirer(pack):
    if pack not in PACKS: raise ValueError("Voix inconnue")
    with _parle: _moteur.update(pack="", tts=None)
    shutil.rmtree(_d(pack), ignore_errors=True)
    if reglage()["voix"] in [v[0] for v in VOIX if v[3] == pack]: regler({"voix": ""})

# ---------------------------------------------------------------- parler
_moteur = {"pack": "", "tts": None, "t": 0.0}; _parle = threading.Lock()
def _config(pack):
    """{réglage: fichier} trouvés dans le paquet. Vide s'il manque quelque chose."""
    un = lambda *m: next((f for x in m for f in sorted(glob.glob(_d(pack, "**", x), recursive=True))), "")
    if pack == "supertonic": c = {"duration_predictor": un("duration_predictor*.onnx"), "text_encoder": un("text_encoder*.onnx"), "vector_estimator": un("vector_estimator*.onnx"), "vocoder": un("vocoder*.onnx"), "tts_json": un("tts.json"), "unicode_indexer": un("unicode_indexer*"), "voice_style": un("voice*.bin", "voice*")}
    else: c = {"model": un("*.onnx"), "tokens": un("tokens.txt"), "data_dir": un("espeak-ng-data")}
    return c if all(c.values()) else {}
def _charger(pack):
    d = _d("biblis")
    if d not in sys.path: sys.path.insert(0, d)
    if G.WINDOWS and os.path.isdir(os.path.join(d, "sherpa_onnx", "lib")): os.add_dll_directory(os.path.join(d, "sherpa_onnx", "lib"))
    import sherpa_onnx as S
    c = _config(pack); n = max(1, min(4, G.materiel()["coeurs"])); m = {"supertonic": S.OfflineTtsSupertonicModelConfig(**c)} if pack == "supertonic" else {"vits": S.OfflineTtsVitsModelConfig(model=c["model"], lexicon="", tokens=c["tokens"], data_dir=c["data_dir"])}
    return S.OfflineTts(S.OfflineTtsConfig(model=S.OfflineTtsModelConfig(num_threads=n, **m)))
def _parler(texte, v, vitesse):
    """(échantillons, par seconde). Un seul à la fois ; le modèle reste prêt cinq minutes."""
    with _parle:
        if _moteur["pack"] != v[3]: _moteur.update(tts=None, pack=""); _moteur.update(tts=_charger(v[3]), pack=v[3])
        _moteur["t"] = time.time(); T = _moteur["tts"]
        if v[3] == "supertonic":
            import sherpa_onnx as S
            g = S.GenerationConfig(); g.sid, g.speed, g.num_steps = v[4], vitesse, 6; g.extra = {"lang": "fr"}; a = T.generate(texte, g)
        else: a = T.generate(texte, sid=v[4], speed=vitesse)
    if not len(a.samples): raise OSError("la voix est restée muette")
    t = threading.Timer(300, _oublier); t.daemon = True; t.start(); return a.samples, a.sample_rate
def oublier():
    with _parle: _moteur.update(pack="", tts=None)
def _oublier():
    with _parle:
        if time.time() - _moteur["t"] > 290: _moteur.update(tts=None, pack="")

UNITES = [(r"\bGo\b", "gigas"), (r"\bMo\b", "mégas"), (r"\bkm/h\b", "kilomètres heure"), (r"\bm²", "mètres carrés"), (r"(\d)\s?h\s?(\d\d)\b", r"\1 heures \2"), (r"(\d)\s?h\b", r"\1 heures"), (r"(\d)\s?€", r"\1 euros"), (r"(\d)\s?%", r"\1 pour cent"), (r"(\d)\s?°C?", r"\1 degrés"), (r"&", " et ")]
def a_lire(t):
    """Ce qui se dit à voix haute : ni mise en forme, ni code, ni adresse."""
    t = re.sub(r"```.*?(?:```|$)", " Le programme est à l'écran. ", str(t), flags=re.S); t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t); t = re.sub(r"https?://\S+", " le lien à l'écran ", t); t = re.sub(r"^\s*\|.*\|\s*$", "", t, flags=re.M); t = re.sub(r"^\s*(?:[-*•]|\d+[.)]|#{1,6}|>)\s+", "", t, flags=re.M); t = re.sub(r"[*_`~#]+", "", t)
    for a, b in UNITES: t = re.sub(a, b, t)
    t = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF]", "", t); t = re.sub(r"\s*\n+\s*", ". ", t.strip()); return re.sub(r"([.!?:;,])\s*\.(?=\s|$)", r"\1", re.sub(r"\s+", " ", t)).strip()
def dire(texte, voix="", vitesse=None, hauteur=None):
    r = reglage(); v = PAR_ID.get(voix or r["voix"])
    if not v or not present(v[3]): raise ValueError("Aucune voix n'est installée. Réglages, Personnaliser, Voix.")
    t = a_lire(texte)[:1500]
    if not t: raise ValueError("Rien à lire")
    h = 2 ** (min(6, max(-6, int(r["hauteur"] if hauteur is None else hauteur))) / 12); s = min(1.5, max(.7, float(r["vitesse"] if vitesse is None else vitesse)))
    E, hz = _parler(t, v, s / h); o = io.BytesIO()
    with wave.open(o, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(round(hz * h)); w.writeframes(struct.pack("<%dh" % len(E), *(max(-32767, min(32767, int(x * 32767))) for x in E)))
    return o.getvalue()

_joue = {"p": None, "stop": threading.Event()}
def jouer(wav):
    """Le PC parle lui-même, jusqu'au bout de la phrase : quand la fenêtre s'est ouverte à la voix, sans un clic, certains navigateurs refusent de faire du bruit."""
    import subprocess, tempfile
    with wave.open(io.BytesIO(wav)) as w: duree = w.getnframes() / w.getframerate()
    f = tempfile.NamedTemporaryFile(suffix=".wav", delete=False); f.write(wav); f.close(); s = _joue["stop"]; s.clear()
    try:
        if G.WINDOWS:
            import winsound
            winsound.PlaySound(f.name, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT); s.wait(duree + .15); winsound.PlaySound(None, 0)
        else:
            p = next((x for x in (["pw-play"], ["paplay"], ["aplay", "-q"]) if shutil.which(x[0])), None)
            if not p: raise OSError("aucun programme pour jouer un son")
            p = _joue["p"] = subprocess.Popen(p + [f.name], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            while p.poll() is None and not s.wait(.05): pass
            p.poll() is None and p.kill(); p.wait()
    finally:
        try: os.remove(f.name)
        except OSError: pass
def taire(): _joue["stop"].set()

def panneau(): return catalogue()
def ordonner(c):
    f = c.get("faire")
    if f == "installer": installer(str(c.get("pack")))
    elif f == "retirer": retirer(str(c.get("pack")))
    elif f == "regler": regler({k: c[k] for k in ("voix", "vitesse", "hauteur", "auto") if k in c})
    elif f == "taire": taire(); return {}
    elif f == "dire":
        try:
            if c.get("ici"): jouer(dire(str(c.get("texte") or ""))); return {}
            return dire(str(c.get("texte") or ESSAI), str(c.get("voix") or ""), c.get("vitesse"), c.get("hauteur"))
        except (OSError, ImportError, RuntimeError) as e: raise ValueError("La voix n'a pas pu parler : %s" % str(e)[:160]) from e
    else: raise ValueError("Demande inconnue")
    return panneau()
