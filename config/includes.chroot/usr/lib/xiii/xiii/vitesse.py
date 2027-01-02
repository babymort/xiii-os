# OS XIII — la vitesse de GUSTAVE sur ce PC (OP) : le moteur qui convient, ses réglages essayés un à un, et la mémoire rendue quand il ne sert pas.
#   options(p, exe, aide, m)      ce qu'on ajoute à la commande du moteur pour ce modèle, d'après l'essai fait ici, sinon d'après le matériel
#   lancer() / regler()           l'essai : le même texte lu et écrit avec chaque réglage, le plus rapide est gardé. GUSTAVE ne répond pas pendant ce temps ; une question l'interrompt
#   doit_dormir()                 raison de rendre la mémoire tout de suite, ou « » : rien demandé depuis un moment, un jeu en plein écran, un spécialiste qui a besoin de la carte
# Rien n'est supposé : une carte de 2017 va plus vite en Vulkan, une carte récente en CUDA. On mesure, ici, avec le modèle de la personne.
# Application développée par Matthieu Lamotte.
import functools, glob, json, os, re, struct, subprocess, sys, threading, time, urllib.error, urllib.request
from . import gustave as G

PORT = 8020                                                            # l'essai a sa propre porte : rien d'autre ne s'y adresse
REPOS = {"2": "2 minutes", "5": "5 minutes", "10": "10 minutes", "30": "30 minutes", "0": "Jamais"}
GPU_NVIDIA = re.compile(r"\b(?:RTX|GTX 16\d\d|Quadro RTX|RTX A\d{4}|T\d00|A\d000|L4)\b", re.I)      # avant ces cartes, CUDA est parfois plus lent que Vulkan : inutile de le télécharger

# ---------------------------------------------------------------- le matériel, plus en détail
@functools.lru_cache(1)
def vifs():
    """Les cœurs rapides. Sur un processeur à deux sortes de cœurs, les petits font attendre les grands."""
    if sys.platform == "win32":
        import gustave_windows as W
        return getattr(W, "coeurs_vifs", W.coeurs)()
    try:
        n = 0
        for x in open("/sys/devices/cpu_core/cpus").read().strip().split(","): a, _t, b = x.partition("-"); n += int(b or a) - int(a) + 1
        s = len(open("/sys/devices/system/cpu/cpu0/topology/thread_siblings_list").read().replace("-", ",").split(",")); return max(1, n // max(1, s))
    except (OSError, ValueError): return G.materiel()["coeurs"]

@functools.lru_cache(1)
def cuda():
    """La version de CUDA que sait servir le pilote de la carte NVIDIA, ou 0."""
    try: t = subprocess.run(["nvidia-smi"], capture_output=True, text=True, timeout=15).stdout
    except (OSError, subprocess.SubprocessError): return 0
    m = re.search(r"CUDA[^\d|]*(\d+\.\d+)", t); return float(m.group(1)) if m else 0
def nvidia(): return sys.platform in ("win32", "linux") and not (sys.platform == "linux" and G.ARM) and bool(GPU_NVIDIA.search(G.materiel()["gpu"])) and cuda() >= 12

PUCES = re.compile(r"\b(?:Iris.*Xe|Arc|UHD Graphics 7\d\d|Radeon.*\b(?:[678]\d0M|Graphics)|Adreno)\b", re.I)
@functools.lru_cache(1)
def puce():
    """Le nom de la puce graphique intégrée au processeur, si elle est assez récente pour valoir un essai. Elle partage la mémoire du PC : elle lit plus vite, mais n'écrit pas toujours plus vite."""
    if G.materiel()["vram"] >= 2 or sys.platform != "win32": return ""
    import gustave_windows as W
    return next((n for n, _v in W.cartes() if PUCES.search(n)), "")

def entete_gguf(f):
    """Quelques lignes de la fiche d'un modèle, lues dans son fichier : {clé: nombre ou texte}. Les listes sont sautées."""
    T = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}; R = {}
    with open(f, "rb") as s:
        lire = lambda c: struct.unpack("<" + c, s.read(struct.calcsize("<" + c)))[0]
        def texte(): n = lire("Q"); return s.read(n).decode("utf-8", "replace") if n < 1 << 26 else s.seek(n, 1) and ""
        if s.read(4) != b"GGUF": return R
        lire("I"); lire("Q"); n = lire("Q")
        def valeur(t):
            if t == 8: return texte()
            if t != 9: return lire(T[t])
            e, k = lire("I"), lire("Q")
            if e == 8 or e == 9:
                for _ in range(k): valeur(e)
            else: s.seek(k * struct.calcsize("<" + T[e]), 1)
        for _ in range(min(n, 200)):
            k = texte(); t = lire("I")
            if k.startswith("tokenizer."): break                       # la suite est longue, et n'apprend rien ici
            v = valeur(t)
            if v is not None: R[k] = v
    return R
def anticipe(p, fichier=""):
    """Ce modèle sait deviner plusieurs mots d'avance (une tête « MTP » est dans son fichier). Elle s'ajoute à un modèle déjà là : greffe.py."""
    try: return any(k.endswith("nextn_predict_layers") and v for k, v in entete_gguf(fichier or G.modele_local(p)).items())
    except (OSError, struct.error, KeyError, ValueError): return False

# ---------------------------------------------------------------- les réglages du moteur
def experts(p): return bool(re.search(r"-A\d+(?:\.\d+)?B", p[2] + " " + p[3], re.I))
def tout_en_carte(p, m): return m["vram"] >= p[4] + 1.5
def signature(): from . import puissance; return puissance.signature().rsplit("|", 1)[0]
def profil(k):
    x = (G.lire_etat().get("profils") or {}).get(k); return x if x and x.get("pc") == signature() else {}
def moteurs():
    """{nom: programme} des moteurs présents."""
    R = {}
    for n, d in (("base", None), ("cuda", os.path.join(G.DOSSIER, "moteur-cuda")), ("puce", os.path.join(G.DOSSIER, "moteur-puce"))):
        e = G.serveur_llama() if d is None else next(iter(glob.glob(d + "/**/llama-server" + (".exe" if G.WINDOWS else ""), recursive=True)), None)
        if e: R[n] = e
    return R
def _gagnant():
    """Le moteur qui a gagné avec le modèle de tous les jours vaut aussi pour les autres, tant qu'ils n'ont pas été essayés."""
    V = [x.get("moteur") for x in (G.lire_etat().get("profils") or {}).values() if x.get("pc") == signature()]; return V[-1] if V and V[-1] != "puce" else "base"
def moteur_de(k):
    """Le programme à lancer pour ce modèle : le plus rapide à l'essai, s'il est toujours là."""
    M = moteurs(); return M.get(profil(k).get("moteur") or ("cuda" if G.reglage().get("moteur") == "cuda" or "cuda" in M and not G.moteur_vulkan(M.get("base")) else _gagnant())) or M.get("base")

def sur_puce(p, x=None):
    """Faux si l'essai a montré que la puce graphique intégrée ralentit ce modèle : tout reste sur le processeur."""
    return (x if x is not None else profil(p[0])).get("puce", 1) != 0
def _juste():
    """Une question dont on connaît la réponse. Le pilote de certaines puces calcule vite, et faux."""
    q = urllib.request.Request("http://127.0.0.1:%d/v1/chat/completions" % PORT, json.dumps({"messages": [{"role": "user", "content": "Quelle est la capitale de la France ? Un seul mot."}], "max_tokens": 12, "temperature": 0, "chat_template_kwargs": {"enable_thinking": False}}).encode(), G.entetes())
    with urllib.request.urlopen(q, timeout=120) as r: return "paris" in (json.load(r)["choices"][0]["message"].get("content") or "").lower()

def defaut(p, m=None):
    """Sans essai : des réglages prudents, justes sur la plupart des PC."""
    m = m or G.materiel(); carte = m["vram"] >= 2
    return {"lot": 2048 if carte and experts(p) and not tout_en_carte(p, m) else 1024 if carte else 512, "fils": vifs(), "devine": 0, "redit": 1}

def options(p, exe, aide, m=None, x=None):
    """x : le réglage à essayer. Sinon celui qui a gagné, sinon le réglage prudent."""
    m = m or G.materiel(); d = dict(defaut(p, m), **(x if x is not None else {k: v for k, v in profil(p[0]).items() if k in ("lot", "fils", "devine", "sur", "redit", "puce")})); C = []; carte = G.moteur_vulkan(exe)
    C += ["--threads", str(max(1, d["fils"])), "--threads-batch", str(max(d["fils"], m["coeurs"] if not carte else d["fils"]))]
    if "--ubatch-size" in aide: C += ["-b", str(max(2048, d["lot"])), "-ub", str(d["lot"])]
    if carte and G.WINDOWS:                                          # sous Windows, le moteur garde sinon une seconde copie du modèle en mémoire vive, même quand la carte l'a déjà
        if "--load-mode" in aide: C += ["--load-mode", "none"]
        elif "--no-mmap" in aide: C += ["--no-mmap"]
    if not carte and re.search(r"low\s*\(-1\)", aide): C += ["--prio", "-1"]          # tout sur le processeur : le bureau, la souris et la vidéo passent avant
    T = []                                                             # écrire plusieurs mots d'un coup : le modèle les vérifie ensemble, son texte ne change pas
    if d["redit"] and "ngram-map-k" in aide: T.append("ngram-map-k"); C += ["--spec-ngram-map-k-size-n", "8", "--spec-ngram-map-k-size-m", "16"]          # il recopie un passage déjà lu : corriger un texte ou reprendre un programme va de 1,3 à 2 fois plus vite, même sans carte graphique ; ailleurs, rien ne change (mesuré le 26/12, quatre modèles)
    if d["devine"] and "draft-mtp" in aide and anticipe(p, d.get("fichier", "")): T.append("draft-mtp"); C += ["--spec-draft-n-max", str(d["devine"])] + (["--spec-draft-p-min", "0.75"] if d.get("sur") else [])
    if T: C += ["--spec-type", ",".join(T)]
    if (G.PAR_CLE.fiches.get(p[0]) or {}).get("adaptateur") and os.path.exists(G.fichier_adaptateur(p[0])): C += ["--lora", G.fichier_adaptateur(p[0])]
    return C

# ---------------------------------------------------------------- le moteur NVIDIA, à la demande
def installer_cuda(suivre=None):
    """Le moteur CUDA de llama.cpp et ses bibliothèques, depuis la page officielle des versions. Windows, et Linux depuis décembre 2026 : les deux archives vont ensemble, dans le même dossier."""
    import shutil, tarfile, zipfile
    q = urllib.request.Request("https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=10", headers={"User-Agent": "OS-XIII-GUSTAVE"}); v = cuda(); choix = None
    for r in json.load(urllib.request.urlopen(q, timeout=30)):
        A = {}
        for a in r.get("assets", []):
            m = re.search(r"(cudart-)?llama-(?:.*-)?bin-%s-cuda-(\d+\.\d+)-x64\.(?:zip|tar\.gz)$" % G.systeme()[0], a["name"])
            if m and float(m.group(2)) <= v: A.setdefault(float(m.group(2)), {})["bibli" if m.group(1) else "moteur"] = a
        P = [k for k, x in A.items() if len(x) == 2]
        if P: choix = A[max(P)]; break
    if not choix: raise OSError("Aucun moteur NVIDIA pour ce pilote")
    d = os.path.join(G.DOSSIER, "moteur-cuda"); neuf = d + ".neuf"; shutil.rmtree(neuf, ignore_errors=True); os.makedirs(neuf); L = [choix["moteur"], choix["bibli"]]; tout = sum(a["size"] for a in L); fait = 0
    for a in L:
        z = os.path.join(G.DOSSIER, a["name"]); G.telecharger(a["browser_download_url"], z, "", a["size"] / 1073741824, lambda f, _t, b=fait: suivre and suivre(b + f, tout)); G.verifier(z, a.get("digest")); fait += a["size"]
        with (zipfile.ZipFile(z) if z.endswith(".zip") else tarfile.open(z)) as x: x.extractall(neuf, **({} if z.endswith(".zip") else {"filter": "data"}))
        os.remove(z)
    exe = next(iter(glob.glob(neuf + "/**/llama-server", recursive=True)), "")
    if exe:                                                          # sous Linux, les bibliothèques de NVIDIA arrivent dans leur propre dossier : le moteur les cherche à côté de lui
        for f in glob.glob(neuf + "/**/*.so*", recursive=True):
            if os.path.dirname(f) != os.path.dirname(exe): os.replace(f, os.path.join(os.path.dirname(exe), os.path.basename(f)))
        os.chmod(exe, 0o755)
    shutil.rmtree(d, ignore_errors=True); os.replace(neuf, d)

# ---------------------------------------------------------------- l'essai
_e = {"etape": "", "dit": "", "part": 0.0}; _un = threading.Lock(); pause = threading.Event(); libre = threading.Event(); assez = threading.Event()
def en_cours(): return _e["etape"] == "encours"
def etat(): return dict(_e)
LIRE, ECRIRE = 1200, 250                                              # ce que demande une question ordinaire : les consignes et la question, puis une réponse
def attente(l, v): return LIRE / max(.1, l) + ECRIRE / max(.1, v)

def _sante():
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/health" % PORT, timeout=2) as r: return r.status == 200
    except Exception: return False
def _essayer(p, exe, x):
    """(lus, écrits) par seconde avec ce réglage, ou None s'il ne démarre pas."""
    from . import puissance as PU
    c, env, _ctx, _pl = G.commande(p, exe, port=PORT, x=x); pr = subprocess.Popen(c, env=env, stdout=open(os.path.join(G.DOSSIER, "essai.log"), "w"), stderr=subprocess.STDOUT, preexec_fn=G.avec_parent); fin = time.time() + max(120, p[4] * 15)
    try:
        while pr.poll() is None and time.time() < fin and not assez.is_set() and not _sante(): time.sleep(.2)
        if pr.poll() is not None or assez.is_set() or not _sante(): return None
        if G.moteur_vulkan(exe) and G.materiel()["vram"] < 2 and x.get("puce", 1) and not _juste(): return None
        PU._passage(300, PORT, 24)                                     # le premier passage prépare la carte : il ne compte pas
        return None if assez.is_set() else PU._passage(300, PORT)
    except (OSError, ValueError, KeyError, TypeError): return None
    finally: G.arreter(pr)

def etapes(p, m, M, avance=""):
    """[(ce qu'on dit, [réglages à comparer au meilleur connu])] : une chose à la fois."""
    carte = any(G.moteur_vulkan(e) for e in M.values()); d = defaut(p, m); E = []
    if len(M) > 1: E.append(("le moteur", [{"moteur": n} for n in M]))
    if m["vram"] < 2 and G.moteur_vulkan(M.get("base")): E.append(("le processeur seul", [{"puce": 0}]))          # OS XIII emploie la puce intégrée d'office quand elle parle Vulkan
    E.append(("la lecture", [{"lot": n} for n in ((512, 1024, 2048) if carte else (256, 512, 1024)) if n != d["lot"]]))
    if not carte or not tout_en_carte(p, m): E.append(("le processeur", [{"fils": n} for n in dict.fromkeys((max(1, vifs() - 1), m["coeurs"], max(1, (os.cpu_count() or 2) - 1))) if n != d["fils"]]))
    if carte and tout_en_carte(p, m) and (avance or anticipe(p)): E.append(("l'écriture à l'avance", [dict({"devine": n, "sur": s}, **({"fichier": avance} if avance else {})) for n, s in ((2, 0), (3, 0), (4, 0), (4, 1))]))          # sur un processeur, deviner coûte plus que ça ne rapporte : 14 mots par seconde au lieu de 18 (mesuré le 26/12 sur quatre modèles)
    return E
def longues(p, m):
    """Les conversations plus longues à essayer : seulement si la carte tient déjà tout le modèle, avec de la marge."""
    if G.guide(p[0]) or not tout_en_carte(p, m): return []
    return [c for c, g in ((32768, 3.5), (65536, 7)) if m["vram"] >= p[4] + g]
def _avancer(p, m, M):
    """Le même modèle avec sa tête en plus, à côté de l'autre, le temps de l'essai. Vide s'il n'y en a pas, ou si ce PC n'y gagnerait rien."""
    from . import greffe
    f = greffe.offre(p)
    if not f or not tout_en_carte(p, m) or not any(G.moteur_vulkan(e) for e in M.values()): return ""
    ici = G.modele_local(p); mo = sum(b - a for a, b in f["plages"]) / 1e6
    try:
        q = greffe.recevoir(p, f, lambda a, b: _e.update(dit="Téléchargement de ce qui permet à ce modèle d'écrire à l'avance, %d Mo." % mo)); _e.update(dit="GUSTAVE l'ajoute à ton modèle, sans toucher à l'original."); return greffe.greffer(ici, q, f, greffe._avec(ici))
    except (OSError, ValueError, struct.error) as x: print("vitesse :", x, file=sys.stderr); return ""          # sans elle, on règle le reste

def regler(essayer=None):
    """Essaie, garde le plus rapide. Rend le profil retenu. Lève ValueError avec une phrase à montrer."""
    if not _un.acquire(blocking=False): raise ValueError("L'essai est déjà en cours.")
    p = None; avance = ""; essayer = essayer or _essayer; t0 = time.time(); assez.clear()
    try:
        _e.update(etape="encours", dit="GUSTAVE se prépare à s'essayer.", part=0.0); e = G.lire_etat(); p = G.PAR_CLE.get(e.get("actif")) or G.palier(); m = G.materiel()
        if not os.path.exists(G.modele_local(p)): raise ValueError("Le modèle n'est pas encore installé.")
        if nvidia() and "cuda" not in moteurs() and G.reglage().get("moteur") != "base":
            try: installer_cuda(lambda a, b: _e.update(dit="Téléchargement du moteur NVIDIA, %d %%." % (100 * a / max(1, b)), part=.3 * a / max(1, b)))
            except OSError as x: print("vitesse :", x, file=sys.stderr)          # sans lui, on compare ce qui est là
        if puce() and "puce" not in moteurs():
            _e.update(dit="Téléchargement du moteur pour ta puce graphique (%s)." % puce())
            try: G.installer_moteur(os.path.join(G.DOSSIER, "moteur-puce"), True)
            except (OSError, ValueError) as x: print("vitesse :", x, file=sys.stderr)
        if assez.is_set(): raise ValueError("Essai arrêté.")
        libre.clear(); pause.set()                                     # la carte doit être libre : le modèle de tous les jours se retire
        if not libre.wait(200): raise ValueError("GUSTAVE est occupé. Réessaie quand il a fini.")
        M = moteurs(); avance = _avancer(p, m, M); E = etapes(p, m, M, avance); LONG = longues(p, m); n = 1 + sum(len(v) for _d, v in E) + len(LONG); fait = 0
        def un(x, quoi):
            nonlocal fait
            if assez.is_set(): raise ValueError("Essai arrêté : tu avais une question.")
            _e.update(dit="Essai %d sur %d : %s." % (fait + 1, n, quoi), part=.3 + .7 * fait / n); r = essayer(p, M[x.get("moteur") or "base"], {k: v for k, v in x.items() if k != "moteur"}); fait += 1; return r
        mieux = {"moteur": "base", **defaut(p, m)}; r0 = r = un(mieux, "les réglages d'origine")
        for quoi, V in E:
            for v in V:
                if v.get("moteur") == mieux["moteur"] and r: fait += 1; continue
                if time.time() - t0 > 900: break                       # un vieux PC : un quart d'heure suffit
                x = dict(mieux, **v); y = un(x, quoi)
                if y and (not r or attente(*y) < .97 * attente(*r)): mieux, r = x, y          # moins de 3 % : c'est du bruit, on garde le plus simple
        for c in LONG if r else ():                                   # une conversation plus longue, tant qu'elle ne coûte rien en vitesse
            if time.time() - t0 > 900: break
            x = dict(mieux, ctx=c); y = un(x, "la longueur des conversations")
            if not y or attente(*y) > 1.06 * attente(*r): break
            mieux = x
        if not r: raise ValueError("Aucun réglage n'a marché : %s." % (G.pourquoi("essai.log") or "le moteur ne démarre pas"))
        if mieux.pop("fichier", "") and mieux["devine"]: os.replace(avance, G.modele_local(p))          # la tête a gagné : elle reste
        x = dict(mieux, pc=signature(), l=round(r[0], 1), v=round(r[1], 1), avant=[round(a, 1) for a in r0] if r0 else None, t=time.time(), essais=fait)
        G.ecrire_etat(profils=dict(G.lire_etat().get("profils") or {}, **{p[0]: x})); _e.update(etape="fini", dit=bilan(x), part=1.0); return x
    except ValueError as x: _e.update(etape="rate", dit=str(x)); raise
    finally:
        if (profil(p[0]) if p else {}).get("moteur") != "puce" and _e["etape"] == "fini": import shutil; shutil.rmtree(os.path.join(G.DOSSIER, "moteur-puce"), ignore_errors=True)          # elle n'a pas gagné : inutile de garder son moteur
        for f in (avance, p and G.modele_local(p) + ".tete"):
            try: f and os.remove(f)
            except OSError: pass
        pause.clear(); _un.release()
def bilan(x):
    if not x: return ""
    a = x.get("avant"); n = max(1, round(attente(x["l"], x["v"]))); v = max(1, round(attente(*a))) if a else n; t = "Une réponse ordinaire arrive en %d seconde%s environ" % (n, "s" * (n > 1))
    return t + (", au lieu de %d." % v if v > n else ". Les réglages d'origine étaient déjà les bons.")
def _sans_bruit():
    from . import avis
    try: x = regler(); avis.dire("GUSTAVE est réglé pour ce PC", bilan(x), "bien", "vitesse", "vitesse")
    except ValueError as e: print("vitesse :", e, file=sys.stderr); avis.dire("L'essai n'est pas allé au bout", str(e), "alerte", "vitesse", "vitesse")
    except Exception as e: _e.update(etape="rate", dit="L'essai s'est arrêté : %s" % str(e)[:160]); print("vitesse :", e, file=sys.stderr)
def lancer(): 
    if en_cours(): raise ValueError("L'essai est déjà en cours.")
    _e.update(etape="encours", dit="GUSTAVE se prépare à s'essayer.", part=0.0); threading.Thread(target=_sans_bruit, daemon=True).start()
def interrompre():
    """Une vraie question arrive : elle passe avant l'essai."""
    if en_cours(): assez.set()

# ---------------------------------------------------------------- rendre la mémoire
def repos(): v = str(G.reglage().get("repos", "10")); return int(v) * 60 if v in REPOS else 600
@functools.lru_cache(1)
def _shell():
    import ctypes
    return ctypes.windll.shell32
def jeu():
    """Un jeu ou un logiciel 3D occupe tout l'écran (Windows le dit)."""
    if sys.platform != "win32" or G.reglage().get("mode_jeu") is False: return False
    import ctypes
    v = ctypes.c_int(0)
    try: return _shell().SHQueryUserNotificationState(ctypes.byref(v)) == 0 and v.value == 3
    except (OSError, AttributeError): return False
def doit_dormir():
    n = time.time() - G.dernier_service()
    if pause.is_set(): return "essai"
    if G.cede() and n > 1: return "place"
    if repos() and n > repos(): return "repos"
    return "jeu" if n > 20 and jeu() else ""

# ---------------------------------------------------------------- pour la fenêtre
def conseil():
    """À proposer une fois : ce PC a une carte graphique ou un modèle lourd, et n'a jamais été réglé."""
    e = G.lire_etat(); p = G.PAR_CLE.get(e.get("actif")); return bool(p and e.get("etape") in ("pret", "repos") and not profil(p[0]) and not en_cours() and G.reglage().get("vitesse_vue") != signature())
