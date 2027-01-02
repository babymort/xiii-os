# OS XIII — GUSTAVE, l'IA locale de l'OS : moteur llama.cpp (llama-server, licence MIT) et modèle choisis selon la machine.
# Rien à installer à la main : à l'ouverture de session, `xiii-gustave serveur` télécharge ce qui manque (moteur puis modèle, reprise
# si la connexion coupe), puis sert une API compatible OpenAI sur 127.0.0.1:8013. L'Atelier de code, la Boîte et le chat s'y branchent.
#   xiii-gustave serveur            prépare puis lance le moteur (appelé par le bureau ; une seule instance)
#   xiii-gustave tache ID          joue une tâche programmée (appelé par la barre, voir programmes.py)
#   xiii-gustave poste            garde GUSTAVE en marche sans session ouverte (service xiii-poste, voir poste.py)
#   xiii-gustave etat               état en JSON (matériel, palier, téléchargement, prêt)
#   xiii-gustave installer [PALIER] télécharge seulement
# Application développée par Matthieu Lamotte.
import os, re, sys, json, time, glob, shutil, secrets, fcntl, ctypes, functools, hashlib, platform, signal, zipfile, tarfile, subprocess, urllib.request, urllib.error
from . import config, modeles

PORT = 8013
WINDOWS = sys.platform == "win32"                                     # l'application GUSTAVE pour Windows emploie ce même fichier
API = "http://127.0.0.1:%d/v1" % PORT
DOSSIER = os.path.expanduser("~/.local/share/xiii/gustave")
ETAT = os.path.join(DOSSIER, "etat.json")
LUS = os.path.join(DOSSIER, "lus")            # consignes déjà lues par le modèle, enregistrées pour ne plus jamais attendre leur lecture
REGLAGE = os.path.expanduser("~/.config/xiii/gustave.json")
MOTEUR_SYSTEME = "/opt/gustave"           # moteur posé dans l'image à la construction, quand le réseau le permet
HF = "https://huggingface.co/%s/resolve/main/%s"

# modèles du plus léger au plus puissant : (clé, nom, dépôt Hugging Face, fichier, taille en Go, mémoire du PC conseillée en Go, réglages de réponse)
QWEN = {"temperature": 0.2, "top_k": 20, "top_p": 0.9, "presence_penalty": 0.2}          # peu de hasard : plus haut, un petit modèle choisit parfois un outil sans rapport
PALIERS = [("essai", "Essai (0,6 B)", "unsloth/Qwen3-0.6B-GGUF", "Qwen3-0.6B-Q4_K_M.gguf", 0.4, 2, QWEN),
           ("micro", "Tout petit", "unsloth/Qwen3.5-0.8B-GGUF", "Qwen3.5-0.8B-Q4_K_M.gguf", 0.5, 2, QWEN),
           ("mini", "Rapide", "unsloth/Qwen3.5-2B-GGUF", "Qwen3.5-2B-Q4_K_M.gguf", 1.3, 3, QWEN),
           ("leger", "Équilibré", "unsloth/Qwen3.5-4B-GGUF", "Qwen3.5-4B-Q4_K_M.gguf", 2.7, 6, QWEN),
           ("standard", "Capable (code)", "unsloth/Qwen3.5-9B-GGUF", "Qwen3.5-9B-Q4_K_M.gguf", 5.7, 12, QWEN),
           ("puissant", "Expert (code et agents)", "unsloth/Qwen3.6-35B-A3B-GGUF", "Qwen3.6-35B-A3B-UD-Q4_K_M.gguf", 22.1, 32, QWEN)]
PAR_CLE = modeles.Modeles(PALIERS, os.path.join(config.partage("modeles"), "catalogue.json"))        # les paliers, le catalogue et les modèles ajoutés par la personne
def petit(cle):
    """Il lui faut les guides du majordome : seul, il choisit mal ses outils."""
    p = PAR_CLE.get(cle); return bool(p) and p[4] < 5

# --- matériel ---
@functools.lru_cache(1)
def materiel():
    if WINDOWS:
        import gustave_windows as W                                   # fourni par l'application Windows (Suite XIII, gustave/poste/compat/windows)
        return W.materiel()
    m = {"ram": 0.0, "avx2": False, "vram": 0.0, "gpu": "", "coeurs": os.cpu_count() or 2}
    if sys.platform == "darwin":                                      # la mémoire d'un Mac à puce Apple sert aussi à sa carte graphique : le moteur s'en sert tout seul (Metal)
        v = lambda c: subprocess.run(["/usr/sbin/sysctl", "-n", c], capture_output=True, text=True, timeout=5).stdout.strip()
        try: m.update(ram=round(int(v("hw.memsize")) / 1073741824, 1), coeurs=int(v("hw.physicalcpu")), avx2=ARM or v("hw.optional.avx2_0") == "1", gpu="Apple" if ARM else "")
        except Exception: pass
        return m
    try: m["ram"] = round(int(re.search(r"MemTotal:\s+(\d+)", open("/proc/meminfo").read()).group(1)) / 1048576, 1)
    except Exception: pass
    try:
        c = open("/proc/cpuinfo").read(); m["avx2"] = " avx2" in c
        m["coeurs"] = len(set(re.findall(r"physical id\s*: (\d+).*?core id\s*: (\d+)", c, re.S))) or m["coeurs"]
    except Exception: pass
    if shutil.which("nvidia-smi"):
        try:
            o = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5).stdout
            nom, mo = o.splitlines()[0].rsplit(",", 1); m.update(gpu=nom.strip(), vram=round(int(mo) / 1024, 1))
        except Exception: pass
    for f in glob.glob("/sys/class/drm/card*/device/mem_info_vram_total"):          # cartes AMD
        try:
            v = int(open(f).read()) / 1073741824
            if v > m["vram"]: m.update(vram=round(v, 1), gpu=m["gpu"] or "AMD")
        except Exception: pass
    return m

@functools.lru_cache(1)
def vulkan():
    """Vrai si une carte graphique répond en Vulkan (pas llvmpipe) : sinon le moteur processeur est plus sûr (ex. T420, HD 3000)."""
    if WINDOWS: return materiel()["vram"] >= 2                          # carte graphique à part : son pilote apporte Vulkan. Une puce intégrée n'irait pas plus vite que le processeur
    try: o = subprocess.run(["vulkaninfo", "--summary"], capture_output=True, text=True, timeout=10).stdout
    except Exception: return False
    return bool(re.search(r"deviceType\s*=\s*PHYSICAL_DEVICE_TYPE_(DISCRETE|INTEGRATED)_GPU", o))

def tient(p, m=None):
    """Vrai si le modèle tient dans la mémoire du PC (ou de sa carte graphique) sans l'étouffer."""
    m = m or materiel(); return m["ram"] >= p[5] - 0.9 or m["vram"] >= p[4] + 1.5          # 8 Go vendus = 7,6 Go vus par Linux

def choisir(m=None):
    """Palier automatique : le meilleur modèle qui répond encore vite ici."""
    m = m or materiel(); r, v = m["ram"], m["vram"]
    if v >= 20 or (r >= 46 and v >= 8) or (r >= 31 and v >= 8 and os.path.exists(modele_local(PAR_CLE["puissant"]))): return "puissant"          # avec 32 Go, il prend la moitié de la mémoire du PC : seulement si la personne l'a déjà
    if v >= 7: return "standard"
    return "leger" if (r >= 11 and m["avx2"]) or v >= 4 else "mini"

def go(n):
    return ("%.1f Go" % n).replace(".", ",")

def lent(p, m=None):
    """Vrai si le modèle tient mais répondra au compte-gouttes : sans carte graphique, tout passe par le processeur."""
    if m is None:                                                    # ce PC a été mesuré : on sait, on n'estime plus
        from . import puissance
        v = puissance.prevoir(p)
        if v: return p[4] < 20 and (v[1] < 5 or v[0] < 40)
    m = m or materiel(); return m["vram"] < p[4] and p[4] < 20 and p[4] > (3 if m["avx2"] else 1.5)

def guide(cle):
    """Il répond mieux avec les guides : trop petit pour choisir ses outils, ou trop lent ici pour relire toutes les consignes (plusieurs minutes sans un mot, on le croirait en panne)."""
    p = PAR_CLE.get(cle); return bool(p) and (petit(cle) or lent(p))

def reglage():
    try: return json.load(open(REGLAGE))
    except Exception: return {}

def regler(**kv):
    r = reglage(); r.update(kv); os.makedirs(os.path.dirname(REGLAGE), exist_ok=True)
    json.dump(r, open(REGLAGE + ".tmp", "w")); os.replace(REGLAGE + ".tmp", REGLAGE)

def palier():
    k = reglage().get("palier", "auto")
    return PAR_CLE.get(k) or PAR_CLE[choisir()]

# --- état partagé avec Paramètres et le chat ---
def ecrire_etat(**kv):
    e = lire_etat(); e.update(kv, maj=time.time()); os.makedirs(DOSSIER, exist_ok=True)
    json.dump(e, open(ETAT + ".tmp", "w"), ensure_ascii=False); os.replace(ETAT + ".tmp", ETAT)

def lire_etat():
    try: return json.load(open(ETAT))
    except Exception: return {}

def cle():
    """Clé du moteur local, propre à ce compte : sans elle, une page web ouverte dans le navigateur ou un autre compte du PC pourrait interroger GUSTAVE."""
    f = os.path.join(DOSSIER, "cle-api")
    try: return open(f).read().strip()
    except OSError: os.makedirs(DOSSIER, exist_ok=True)
    k = secrets.token_urlsafe(24)
    with open(os.open(f + ".tmp%d" % os.getpid(), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as o: o.write(k)
    os.replace(f + ".tmp%d" % os.getpid(), f); return k

_servi = [time.time(), 0.0]                                            # quand le modèle a servi pour la dernière fois : c'est ce qui décide s'il peut rendre sa mémoire
def _t(f):
    try: return os.path.getmtime(os.path.join(DOSSIER, f))
    except OSError: return 0.0
def _poser(f):
    try:
        os.makedirs(DOSSIER, exist_ok=True)
        with open(os.path.join(DOSSIER, f), "w") as o: o.write("%.1f" % time.time())
    except OSError: pass
def servi():
    _servi[0] = time.time()
    if _servi[0] - _servi[1] > 5: _servi[1] = _servi[0]; _poser("servi")          # un autre programme de ce compte (la barre, l'atelier) peut s'en servir aussi
def dernier_service(): return max(_servi[0], _t("servi"))
def entetes(compte=True):
    """compte=False : regarder où en est le moteur n'est pas s'en servir."""
    if compte: servi()
    return {"Content-Type": "application/json", "Authorization": "Bearer " + cle()}

def occupe():
    """Le moteur écrit une réponse en ce moment."""
    try:
        with urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:%d/slots" % PORT, headers=entetes(False)), timeout=2) as r: return any(isinstance(x, dict) and x.get("is_processing") for x in json.load(r))
    except Exception: return False

def bientot():
    """Pas prêt, mais il arrive : une question peut l'attendre."""
    e = lire_etat(); return e.get("etape") in ("demarrage", "repos") and time.time() - e.get("maj", 0) < 900
def en_repos():
    """Le modèle a rendu sa mémoire. Il est là quand même : la première question le réveille."""
    e = lire_etat(); return e.get("etape") == "repos" and time.time() - e.get("maj", 0) < 900
def reveiller(): servi(); _poser("reveil")
def cede(): return time.time() - _t("cede") < 600 and _t("cede") > _t("reveil")
def ceder():
    """Un autre modèle a besoin de la carte graphique : celui-ci se retire, et revient à la prochaine question. Vrai quand la place est libre."""
    _poser("cede"); fin = time.time() + 15
    while time.time() < fin and repond(): time.sleep(.2)
    return not repond()
def eveille(delai=180):
    """À appeler avant de parler directement au moteur : il répond, ou il arrive."""
    if pret() and not en_repos(): servi(); return True
    return bientot() and attendre_pret(delai=delai)

def attendre_pret(arret=lambda: False, dire=lambda t: None, delai=600):
    """Attend la fin d'un démarrage, et réveille le modèle s'il se reposait. Faux s'il n'y a rien à attendre."""
    fin = time.time() + delai; vu = ""
    if en_repos() or lire_etat().get("etape") == "demarrage": reveiller()
    while time.time() < fin and not arret():
        if not bientot(): return repond()                              # pendant un changement, l'ancien moteur dit encore « présent » alors qu'il s'arrête
        t = message_etat()
        if t != vu: vu = t; dire(t)
        time.sleep(.4)
    return False

def pret():
    """Une question peut être posée : il répond déjà, ou il se repose et revient en quelques secondes."""
    return repond() or en_repos()
def repond():
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/health" % PORT, timeout=2) as r: return r.status == 200
    except Exception: return False

# --- téléchargements ---
def telecharger(url, dest, etape, taille_go=0, suivre=None):
    """Téléchargement avec reprise (en-tête Range) ; l'avancement va dans l'état, ou à suivre(fait, total)."""
    from . import avis
    base = suivre or (lambda f, t: ecrire_etat(etape=etape, fait=f, total=t)); nom = avis.nom_de(dest)
    def suivre(f, t): avis.avance(dest, nom, f, t); base(f, t)       # le liseré en bas de la page
    part = dest + ".part"; os.makedirs(os.path.dirname(dest), exist_ok=True)
    try: r = _telecharger(url, dest, part, taille_go, suivre); avis.retirer("tele-" + nom); return r
    except (OSError, ValueError) as e: avis.dire("%s : téléchargement arrêté" % nom, _simple(e), "erreur", "modele", "tele-" + nom); raise
    finally: avis.fini(dest)
def _simple(e):
    """La raison d'un échec, sans vocabulaire de programmeur."""
    t = str(getattr(e, "reason", "") or e)
    if re.search(r"getaddrinfo|Name or service|Temporary failure|unreachable|timed out|refused|Errno -?[23]\b|11001|ssl", t, re.I): return "Pas de connexion à Internet, ou le site ne répond pas. Il reprendra où il en était."
    m = re.search(r"HTTP Error (\d+)", t); return "Le site a refusé (erreur %s). Réessaie plus tard." % m.group(1) if m else t[:200]

def _telecharger(url, dest, part, taille_go, suivre):
    libre = shutil.disk_usage(os.path.dirname(dest)).free / 1073741824
    if taille_go and libre < taille_go * 1.1 + 1:
        raise OSError("Place insuffisante : %.1f Go libres, %.1f Go nécessaires" % (libre, taille_go * 1.1 + 1))
    deja = os.path.getsize(part) if os.path.exists(part) else 0
    q = urllib.request.Request(url, headers={"User-Agent": "OS-XIII-GUSTAVE", **({"Range": "bytes=%d-" % deja} if deja else {})})
    try: r = urllib.request.urlopen(q, timeout=60)
    except urllib.error.HTTPError as e:
        if e.code != 416: raise
        os.remove(part); return _telecharger(url, dest, part, taille_go, suivre)          # reprise refusée : on recommence proprement
    with r:
        if deja and r.status != 206: deja = 0                        # le serveur ne reprend pas : on repart de zéro
        total = deja + int(r.headers.get("Content-Length") or 0)
        with open(part, "ab" if deja else "wb") as f:
            fait, t0 = deja, 0
            while True:
                b = r.read(1 << 20)
                if not b: break
                f.write(b); fait += len(b)
                if time.time() - t0 > 1: suivre(fait, total); t0 = time.time()
    if total and fait < total: raise OSError("Téléchargement interrompu à %d %%, il reprendra" % (100 * fait / total))
    os.replace(part, dest); suivre(total, total)

def verifier(f, empreinte):
    """Un programme téléchargé dont l'empreinte (« sha256:… » donnée par GitHub) ne correspond pas n'est jamais lancé."""
    if not (empreinte or "").startswith("sha256:"): return
    with open(f, "rb") as s: vu = hashlib.file_digest(s, "sha256").hexdigest()
    if vu != empreinte[7:]: os.remove(f); raise OSError("Téléchargement abîmé (%s) : il sera refait" % os.path.basename(f))

def serveur_llama(cle=None):
    """Le programme du moteur. cle : celui qui va le plus vite avec ce modèle, si ce PC a été essayé (vitesse.py)."""
    if cle:
        from . import vitesse
        return vitesse.moteur_de(cle)
    for base in (os.path.join(DOSSIER, "moteur"), MOTEUR_SYSTEME):            # celui de l'utilisateur (Vulkan) passe avant celui de l'image
        for chemin in glob.glob(base + "/**/llama-server" + (".exe" if WINDOWS else ""), recursive=True):
            if os.access(chemin, os.X_OK): return chemin
    return None

ARM = platform.machine().lower() in ("arm64", "aarch64")
def systeme():
    """(mot, architecture, archive pour processeur) du moteur qui va à cette machine, dans les noms de llama.cpp. Windows sur ARM fait tourner les programmes x64."""
    if WINDOWS: return "win", r"x64|x86_64|amd64", "llama-%s-bin-win-cpu-x64.zip"
    s = "macos" if sys.platform == "darwin" else "ubuntu"
    return s, r"arm64|aarch64" if ARM else r"x64|x86_64|amd64", "llama-%s-bin-" + s + ("-arm64" if ARM else "-x64") + ".tar.gz"

def versions_sans_api(depot, modele):
    """GitHub limite son API à 60 demandes par heure et par connexion (box partagée, école, hôtel…) : la page publique des versions, elle, répond toujours."""
    q = urllib.request.Request("https://github.com/%s/releases.atom" % depot, headers={"User-Agent": "OS-XIII-GUSTAVE"}); R = []
    for v in dict.fromkeys(re.findall(re.escape(depot) + r"/releases/tag/([\w.+-]+)", urllib.request.urlopen(q, timeout=30).read().decode())):     # les notes de version citent d'autres dépôts, liens compris
        A = []
        for nom in dict.fromkeys((modele % v, modele.replace("ubuntu", "ubuntu-vulkan").replace("win-cpu", "win-vulkan") % v)):
            u = "https://github.com/%s/releases/download/%s/%s" % (depot, v, nom)
            try: A.append({"name": nom, "browser_download_url": u, "size": int(urllib.request.urlopen(urllib.request.Request(u, method="HEAD", headers=q.headers), timeout=30).headers.get("Content-Length") or 0)})
            except OSError: pass                                  # version encore en cours de mise en ligne
        if A: R.append({"assets": A}); break
    return R

def installer_moteur(dest=None, vk=None):
    """Dernière version de llama.cpp pour ce système : Vulkan (toutes cartes graphiques) si une carte est là, sinon processeur."""
    seul = dest is not None and vk; dest = dest or os.path.join(DOSSIER, "moteur")          # vk : le moteur Vulkan à côté de l'autre, pour essayer une puce graphique intégrée (vitesse.py)
    # « latest » peut être une étiquette sans archives (nightly-tag.txt) : on prend la plus récente des dix qui en a
    q = urllib.request.Request("https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=10", headers={"User-Agent": "OS-XIII-GUSTAVE"})
    sorte, archi, modele = systeme()
    try: rel = json.load(urllib.request.urlopen(q, timeout=30))
    except urllib.error.HTTPError: rel = versions_sans_api("ggml-org/llama.cpp", modele)
    autres = re.compile(r"cuda|rocm|hip|sycl|openvino|kompute|musa|s390|kleidi|opencl|adreno" + ("" if ARM and not WINDOWS else "|arm|aarch"))
    veut_vk = vulkan() if vk is None else vk; a = None
    for x in rel:                       # une version en cours de mise en ligne peut n'avoir que quelques archives : on passe à la suivante
        actifs = [y for y in x.get("assets", []) if re.search(r"\.(zip|tar\.gz)$", y["name"]) and re.search(r"\b%s\b" % sorte, y["name"])
                  and re.search(archi, y["name"]) and not autres.search(y["name"])]
        vk = [y for y in actifs if "vulkan" in y["name"]]; cpu = [y for y in actifs if "vulkan" not in y["name"]]
        a = ((vk if veut_vk else []) + cpu + vk or [None])[0]
        if a: break
    if not a: raise OSError("Aucun moteur llama.cpp pour ce système dans les dix dernières versions")
    z = os.path.join(DOSSIER, a["name"]); telecharger(a["browser_download_url"], z, "moteur", a.get("size", 0) / 1073741824); verifier(z, a.get("digest"))
    shutil.rmtree(dest, ignore_errors=True); os.makedirs(dest, exist_ok=True)
    if z.endswith(".zip"):
        with zipfile.ZipFile(z) as zf: zf.extractall(dest)
    else:
        with tarfile.open(z) as tf: tf.extractall(dest, filter="data")
    for f in glob.glob(dest + "/**/*", recursive=True):
        if os.path.isfile(f) and ("llama-" in os.path.basename(f) or f.endswith(".so")): os.chmod(f, 0o755)
    os.remove(z)
    if not seul: ecrire_etat(moteur=a["name"])

def moteur_vulkan(exe):
    """Ce moteur sait employer la carte graphique (Vulkan, ou CUDA pour NVIDIA)."""
    return bool(exe) and any(glob.glob(os.path.join(os.path.dirname(exe), x + (".dll" if WINDOWS else ".so*"))) for x in (("ggml-vulkan*", "ggml-cuda*") if WINDOWS else ("libggml-vulkan*", "libggml-cuda*")))

def dossier_modeles(quoi="modeles"):
    """Où vivent les modèles (« modeles », « images », « voix ») : le dossier de GUSTAVE, ou celui que la personne a choisi (emplacements.py)."""
    d = reglage().get("dossiers"); return isinstance(d, dict) and d.get(quoi) or (os.environ.get("GUSTAVE_MODELES") if quoi == "modeles" else "") or os.path.join(DOSSIER, quoi)
def lieu(quoi, nom):
    """Le chemin d'un fichier de GUSTAVE : sur le disque où il est déjà, sinon dans le dossier par défaut. « quitte » : une copie qu'on est en train de remplacer."""
    r = reglage(); d = os.path.join(dossier_modeles(quoi), nom); q = r.get("quitte") or (); a = r.get("ailleurs"); a = a.get(quoi) or () if isinstance(a, dict) else ()
    return next((x for x in [d] + [os.path.join(x, nom) for x in a] if x not in q and os.path.exists(x)), d)
def modele_local(p):
    s = modeles.PARTIE.search(p[3]); return lieu("modeles", os.path.basename(p[3]) if p[0] not in PAR_CLE.perso() else p[0] + (s.group(0) if s else ".gguf"))
def fichier_adaptateur(k): return lieu("modeles", "%s.adaptateur.gguf" % k)
def parties(p):
    """[(fichier du dépôt, fichier ici, octets, empreinte)] à télécharger. Le premier vient en dernier : tant qu'il manque, le modèle n'est pas là."""
    f = PAR_CLE.fiches.get(p[0], {}); ici = modele_local(p); S = [(y["fichier"], modeles.PARTIE.sub(modeles.PARTIE.search(y["fichier"]).group(0), ici), y["octets"], y["sha256"]) for y in f.get("suite", ())]
    if f.get("adaptateur"): y = f["adaptateur"]; S.append((y["fichier"], fichier_adaptateur(p[0]), y["octets"], y["sha256"]))
    return S + [(p[3], ici, f.get("octets", int(p[4] * 1e9)), f.get("sha256", ""))]
def place_pour(p):
    """Lève OSError s'il manque de la place pour tous les fichiers de ce modèle."""
    d = os.path.dirname(modele_local(p)); os.makedirs(d, exist_ok=True); reste = sum(o for _u, f, o, _s in parties(p) if not os.path.exists(f)) - sum(os.path.getsize(f + s) for _u, f, _o, _s in parties(p) for s in (".part", ".verif", ".verif.part") if os.path.exists(f + s)); libre = shutil.disk_usage(d).free
    if libre < reste * 1.02 + 1e9: raise OSError("Place insuffisante : %s libres, %s nécessaires" % (go(libre / 1e9), go(reste * 1.02 / 1e9 + 1)))

def vitesse_nvidia():
    from . import vitesse
    return vitesse.nvidia() and "cuda" not in vitesse.moteurs()
def installer(cle=None):
    p = PAR_CLE.get(cle) or palier(); ecrire_etat(palier=p[0], nom=p[1], erreur="")
    exe = serveur_llama()
    if not exe or (not moteur_vulkan(exe) and vulkan() and not lire_etat().get("vulkan_essaye")):      # carte graphique : moteur Vulkan, bien plus rapide
        ecrire_etat(vulkan_essaye=True); installer_moteur()
    if not WINDOWS and not lire_etat().get("cuda_essaye") and vitesse_nvidia() and not vulkan():      # un serveur sans écran : la carte NVIDIA est là, mais pas Vulkan
        from . import vitesse
        ecrire_etat(cuda_essaye=True)
        try: vitesse.installer_cuda(lambda f, t: ecrire_etat(etape="moteur", fait=f, total=t))
        except (OSError, ValueError) as e: print("GUSTAVE : moteur NVIDIA :", e, file=sys.stderr)
    if not os.path.exists(modele_local(p)):
        place_pour(p); P = parties(p); tout = sum(o for _u, _f, o, _s in P); fait = 0
        for u, f, o, sha in P:
            la = f + (".verif" if sha else "")
            if not os.path.exists(f):
                if not os.path.exists(la): telecharger(HF % (p[2], u), la, "modele", 0 if len(P) > 1 else p[4], (lambda a, _t, d=fait: ecrire_etat(etape="modele", fait=d + a, total=tout)) if len(P) > 1 else None)
                if sha: verifier(la, "sha256:" + sha); os.replace(la, f)
            fait += o
    return p

def menage():
    """Efface les modèles des versions précédentes (ils ne servent plus et pèsent plusieurs Go)."""
    garde = {n for k, p in PAR_CLE.tous().items() for n in [os.path.basename(x[1]) for x in parties(p)] + [k + ".vision.gguf"]}
    for f in glob.glob(os.path.join(glob.escape(dossier_modeles()), "*.gguf*")):
        if re.sub(r"\.(?:part|verif)", "", os.path.basename(f)) not in garde: os.remove(f)

# --- service ---
def notifier(titre, texte, genre="info", vers=""):
    from . import avis
    avis.dire(titre, texte, genre, vers)                             # aussi dans la fenêtre, où l'on retrouve les dernières
    try: subprocess.Popen(["notify-send", "-a", "GUSTAVE", "-i", "xiii-gustave", titre, texte])
    except OSError: pass

def avec_parent():
    """Le moteur s'arrête avec nous : sinon il garde le port et la mémoire, et le suivant ne démarre plus."""
    ctypes.CDLL(None).prctl(1, signal.SIGTERM)

def commande(p, exe, prudent=False, port=None, x=None):
    """prudent : tout sur le processeur, pour un modèle que la carte graphique n'a pas supporté. x : un réglage à essayer (vitesse.py)."""
    from . import vitesse
    m = materiel(); aide = ""
    env = dict(os.environ, LD_LIBRARY_PATH=os.path.dirname(exe) + ":" + os.environ.get("LD_LIBRARY_PATH", ""))
    try: aide = subprocess.run([exe, "--help"], capture_output=True, text=True, timeout=30, env=env).stdout
    except Exception: pass
    places = 2 if guide(p[0]) and "--parallel" in aide else 1        # avec les guides : une place pour discuter, une pour classer les demandes, chacune garde ses consignes en tête
    ctx = 6144 if places == 2 else 16384 if m["ram"] >= 12 or m["vram"] >= 6 else 12288        # les consignes et les outils d'un grand modèle en prennent près de 6000
    if places == 1: ctx = (vitesse.profil(p[0]) if x is None else x).get("ctx") or ctx          # mesuré par l'essai : plus long quand la carte a de la place
    cmd = [exe, "-m", (x or {}).get("fichier") or modele_local(p), "--host", "127.0.0.1", "--port", str(port or PORT), "--alias", "gustave", "--jinja", "-c", str(ctx * places)] + vitesse.options(p, exe, aide, m, x)
    # de quoi garder en mémoire les consignes déjà lues (la première réponse en dépend)
    for o, v in (("--parallel", str(places)), ("--cache-ram", "1024" if m["ram"] >= 12 else "384"), ("--ctx-checkpoints", "16"), ("--checkpoint-min-step", "256"), ("--reasoning", "off"), ("--slot-save-path", LUS)):
        if o in aide: cmd += [o, v]
    if "--api-key-file" in aide: cle(); cmd += ["--api-key-file", os.path.join(DOSSIER, "cle-api")]
    if moteur_vulkan(exe):                                           # tout sur la carte graphique si elle le tient ; sinon le moteur partage lui-même. Forcer « tout » sur une carte trop petite le faisait tomber
        if prudent or not vitesse.sur_puce(p, x): cmd += ["-ngl", "0"]
        elif "--fit" in aide and m["vram"]: pass                    # le moteur regarde la place vraiment libre sur la carte : un jeu ou un montage ouvert à côté ne le fait plus déborder, ce qui le rendait très lent
        elif m["vram"] >= p[4] + 1.5 or not m["vram"]: cmd += ["-ngl", "99"]
        else: cmd += ["-ngl", str(max(0, int(28 * (m["vram"] - 1.2) / p[4])))]
    return cmd, env, ctx, places

def dit_un_mot(delai=180):
    """Le moteur répond « présent » avant même de savoir s'il peut écrire : on lui fait dire un mot."""
    q = urllib.request.Request(API + "/chat/completions", json.dumps({"model": "gustave", "messages": [{"role": "user", "content": "Dis oui."}], "max_tokens": 2, "chat_template_kwargs": {"enable_thinking": False}}).encode(), entetes())
    try:
        with urllib.request.urlopen(q, timeout=delai) as r: return bool(json.load(r).get("choices"))
    except Exception: return False

def pourquoi(journal="moteur.log"):
    """La raison donnée par le moteur, en une phrase, d'après son journal."""
    try: t = open(os.path.join(DOSSIER, journal), encoding="utf-8", errors="replace").read()[-20000:].lower()
    except OSError: return ""
    for m, dit in ((r"unknown model architecture|unsupported model|unknown pre-tokenizer", "ce modèle est trop récent pour le moteur installé"), (r"out of device memory|erroroutofdevicememory|failed to allocate|unable to allocate|bad_alloc|cannot allocate|out of memory", "il manque de mémoire"),
                   (r"invalid magic|tensor .* (?:not within|out of) (?:the )?file|corrupt|failed to read|unexpectedly reached end|incomplete", "son fichier est abîmé")):
        if re.search(m, t): return dit
    return ""

def demarrer(p):
    """Lance le modèle p et vérifie qu'il écrit : le processus, ou None. La carte graphique refuse ? Il est essayé sur le processeur."""
    return _demarrer(p) or (_demarrer(p, True) if moteur_vulkan(serveur_llama(p[0])) and pourquoi() != "son fichier est abîmé" else None)
def _demarrer(p, prudent=False):
    exe = serveur_llama(p[0]); cmd, env, ctx, places = commande(p, exe, prudent)
    ecrire_etat(palier=p[0], nom=p[1], etape="demarrage"); os.makedirs(LUS, exist_ok=True)
    pr = subprocess.Popen(cmd, env=env, stdout=open(os.path.join(DOSSIER, "moteur.log"), "w"), stderr=subprocess.STDOUT, preexec_fn=avec_parent)
    fin = time.time() + max(300, p[4] * 25)                          # un gros fichier sur un disque lent : une minute par tranche de 2,5 Go
    while pr.poll() is None and time.time() < fin:
        if repond():
            if not dit_un_mot(): break
            ecrire_etat(etape="pret", actif=p[0], ctx=ctx, places=places, pid=pr.pid); return pr
        time.sleep(0.5)
    arreter(pr); return None

def arreter(pr):
    if pr and pr.poll() is None:
        pr.terminate()
        try: pr.wait(15)
        except subprocess.TimeoutExpired: pr.kill(); pr.wait()

def repli(ecartes, *mieux):
    """Le modèle qui répondra à la place : d'abord un qui a déjà marché, puis le plus capable de ceux qui sont là ; un téléchargement seulement s'il n'y a rien."""
    la = [k for k, p in PAR_CLE.tous().items() if k != "essai" and tient(p) and os.path.exists(modele_local(p))]
    ordre = [*mieux, choisir() if choisir() in la else "", *sorted((k for k in la if not lent(PAR_CLE[k])), key=lambda k: -PAR_CLE[k][4]), *sorted(la, key=lambda k: PAR_CLE[k][4]), choisir(), "mini", "essai"]
    return next(PAR_CLE[k] for k in ordre if k and k in PAR_CLE and k not in ecartes)

def version_moteur():
    return int(os.path.getmtime(serveur_llama() or __file__))

def fichier_lu(consignes, outils):
    """Un fichier par modèle, moteur et texte : si l'un change, il faut relire."""
    from . import cerveau as C
    e = lire_etat(); return "lu-%s.bin" % hashlib.sha256(json.dumps([consignes, C.schemas(outils), e.get("actif"), e.get("ctx"), version_moteur()]).encode()).hexdigest()[:16]

def memoire(action, fichier, place=0, compte=True):
    """action : save (enregistre ce que le modèle vient de lire) ou restore (le lui remet en tête, en moins d'une seconde)."""
    q = urllib.request.Request("http://127.0.0.1:%d/slots/%d?action=%s" % (PORT, place, action), json.dumps({"filename": fichier}).encode(), entetes(compte))
    with urllib.request.urlopen(q, timeout=120): pass

def reprendre(consignes, outils, place=0):
    """Nouvelle conversation : repart des consignes déjà lues. Une longue conversation les chasse de la mémoire du moteur (45 s de relecture sur un T420)."""
    f = fichier_lu(consignes, outils)
    if lire_etat().get("reprise") != version_moteur() or not os.path.exists(os.path.join(LUS, f)): return False
    try: memoire("restore", f, place); return True
    except OSError: return False

def chauffer(consignes=None, outils=None):
    """Fait lire d'avance les consignes et les outils : la première question n'attend plus que sa propre lecture. Une seule vraie lecture par
    PC et par modèle : la suivante repart du fichier. Un moteur trop ancien ne sait pas le faire (« reprise » reste vide) : il relit à chaque session."""
    from . import cerveau as C, majordome as M
    e = lire_etat(); t0 = time.time(); v = version_moteur()
    if consignes is None: L = [([{"role": "system", "content": M.DISCUTER}] + M.EXEMPLES, [], 0), ([{"role": "system", "content": M.CLASSER}], [], 1)] if e.get("places") == 2 else [([{"role": "system", "content": C.systeme()}], C.OUTILS, 0)]
    else: L = [([{"role": "system", "content": consignes}], outils, 0)]
    try:
        for c, o, place in L:
            f = fichier_lu(c, o); lire = lambda: C.appel(API, c + [{"role": "user", "content": "Bonjour"}], "gustave", outils=o, max_tokens=1, plus={"id_slot": place}).get("timings", {}).get("prompt_n", 9999)
            reprendre(c, o, place); n = lire()
            if n > 300 and lire_etat().get("sans_reprise") != v:
                try: memoire("save", f, place); memoire("restore", f, place); ok = lire() < 300
                except OSError: ok = False
                ecrire_etat(**({"reprise": v} if ok else {"sans_reprise": v}))
                vieux = sorted(glob.glob(LUS + "/lu-*.bin"), key=os.path.getmtime)[:-6]
                for x in vieux + ([] if ok else [os.path.join(LUS, f)]): os.path.exists(x) and os.remove(x)
        duree = round(time.time() - t0, 1)
    except Exception: return
    ecrire_etat(chauffe=duree)

def _chaque_minute():
    """Les tâches programmées, là où le bureau d'OS XIII n'est pas là pour les lancer."""
    from . import agenda_donnees, programmes, reglages
    while True:
        try:
            for i in programmes.a_lancer(): reglages.jouer(i)
            agenda_donnees.rappeler()
        except Exception as e: print("[GUSTAVE] tâches programmées : %s" % e, file=sys.stderr, flush=True)
        time.sleep(30)

def coucher(raison):
    """Sur un PC qui lit lentement, la conversation en cours est rangée avant le repos : au réveil, rien n'est à relire. Rend ce qu'il faudra remettre."""
    from . import puissance
    e = lire_etat(); p = PAR_CLE.get(e.get("actif")); v = p and puissance.prevoir(p)
    if raison == "essai" or not v or v[0] > 200 or e.get("reprise") != version_moteur() or time.time() - dernier_service() > 6 * 3600: return None
    try:
        for i in range(e.get("places") or 1): memoire("save", "repos-%d.bin" % i, i, False)
        return p[0], version_moteur(), e.get("places") or 1
    except OSError: return None
def relever(garde):
    e = lire_etat()
    if garde != (e.get("actif"), version_moteur(), e.get("places") or 1): return False
    try:
        for i in range(garde[2]): memoire("restore", "repos-%d.bin" % i, i)
        return True
    except OSError: return False
    finally:
        for f in glob.glob(LUS + "/repos-*.bin"): os.remove(f)

def sommeil(raison):
    """Le moteur est arrêté, sa mémoire est rendue. Attend une question, ou la fin de ce qui le retenait."""
    from . import vitesse
    t0 = time.time(); vu = 0.0; p0 = reglage().get("palier"), reglage().get("relance"); vitesse.libre.set()
    while True:
        if time.time() - vu > 300: vu = time.time(); ecrire_etat(etape="repos", raison=raison)          # encore là : la fenêtre le dit
        if raison == "essai":
            if not vitesse.pause.is_set(): return
            if _t("reveil") > t0: vitesse.interrompre()
        elif _t("reveil") > t0 or (reglage().get("palier"), reglage().get("relance")) != p0 or vitesse.pause.is_set() and not vitesse.libre.is_set(): return
        time.sleep(.15)

def servir():
    os.makedirs(DOSSIER, exist_ok=True)
    verrou = open(os.path.join(DOSSIER, ".verrou"), "w")
    try: fcntl.flock(verrou, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: return                                            # déjà lancé
    subprocess.run(["pkill", "-u", str(os.getuid()), "-f", "llama-server.*--port %d" % PORT])                # reste d'une session précédente
    import threading
    from . import boitier, commun, distance, drive, emprunt, moteurs, oreille, pont, recherche, reprise, deroules, plus_tard, fusion, arriere, partout, travaux, trouver_competences, tunnel, veille_ia, version, parcourir, navigateur, pilotage, mains, strata_ici, moniteur
    threading.Timer(90, recherche.preparer).start()                  # le moteur de recherche web s'installe et se met à jour seul, une fois le bureau tranquille
    trouver_competences.nettoyer(); pont.ouvrir()                                                    # la Suite XIII, dans le navigateur de ce PC, après association par code
    distance.veiller()                                               # la page du téléphone, si l'accès à distance est ouvert
    # la file de travaux ; le dossier GUSTAVE de Google Drive, s'il est branché ; Gustav0, s'il est associé
    for m in (travaux, drive, boitier, emprunt, moteurs, arriere, partout, commun, tunnel, veille_ia, oreille, version, reprise, deroules, plus_tard, fusion, parcourir, navigateur, pilotage, mains, strata_ici, moniteur):
        try: m.veiller()
        except Exception as x: print("GUSTAVE : %s ne démarre pas : %r" % (m.__name__, x), file=sys.stderr, flush=True)       # un guetteur en panne n'empêche jamais le modèle de se lancer
    from . import page_locale, puissance, vitesse
    from . import tuto
    tuto.au_besoin()                                                 # la toute première ouverture : de quoi prendre GUSTAVE en main
    puissance.au_besoin()                                            # mesure ce PC une fois, au repos, pour proposer le modèle qui lui va
    if not page_locale.servie(): page_locale.ouvrir()                # la fenêtre de GUSTAVE et tous ses réglages (sous Windows, l'application l'a déjà ouverte)
    if sys.platform != "linux": threading.Thread(target=_chaque_minute, daemon=True).start()             # sous OS XIII, la barre (ou xiii-poste) lance les tâches programmées
    pr = actif = bon = garde = None; rates = {}; pannes = []; annonce = False; refus = ""; voulu, relance = reglage().get("palier"), reglage().get("relance")
    while True:
        try:
            r = reglage()
            if r.get("palier") != voulu or r.get("relance") != relance:                # la personne choisit, ou demande de réessayer : on oublie les échecs passés
                if r.get("relance") != relance: rates.clear(); arreter(pr)
                voulu, relance = r.get("palier"), r.get("relance"); rates.pop(palier()[0], None); ecrire_etat(erreur="")
            p = palier()
            if not tient(p) or p[0] in rates:                         # trop gros, ou n'a pas démarré ici : on le dit, et on garde un modèle qui marche
                raison = "%s n'a pas démarré sur ce PC%s" % (p[1], rates[p[0]] and " : " + rates[p[0]]) if p[0] in rates else "%s demande %d Go de mémoire" % (p[1], p[5])
                p = repli(rates, actif, bon)
                if raison != refus: refus = raison; notifier("Ce modèle ne marche pas ici", "%s. %s répond à la place." % (raison, p[1]), "erreur", "modele")
            else: refus = ""
            if lire_etat().get("refus", "") != refus: ecrire_etat(refus=refus)
            if pr and pr.poll() is None and actif == p[0]:
                dort = vitesse.doit_dormir()
                if dort and not (dort != "essai" and occupe()):       # il rend la mémoire et la carte ; la suite le redémarre
                    garde = coucher(dort); arreter(pr); pr = None; sommeil(dort)
                else: time.sleep(1); continue
            if pr and pr.poll() is not None and actif == p[0]:        # arrêté tout seul en cours de route
                ecrire_etat(etape="arrete", erreur="Le moteur s'est arrêté (code %d), relance" % pr.returncode)
                pannes = [x for x in pannes if x > time.time() - 600] + [time.time()]
                if len(pannes) > 2: rates[actif] = "il s'arrête sans cesse"; bon = None if bon == actif else bon; actif = None; pannes = []; continue                      # il retombe sans cesse : modèle plus léger
                time.sleep(5)
            if not (serveur_llama() and os.path.exists(modele_local(p))) or (vulkan() and not moteur_vulkan(serveur_llama()) and not lire_etat().get("vulkan_essaye")):
                if not annonce: notifier("GUSTAVE se prépare", "Téléchargement de l'IA locale (%s, %s), une seule fois." % (p[1], go(p[4]))); annonce = True
                installer(p[0])                                       # l'ancien modèle continue de répondre pendant ce temps
                if palier()[0] != p[0] and palier()[0] not in rates and tient(palier()): continue           # le choix a encore changé entre-temps
            if pr and pr.poll() is None:                              # il finit d'abord la réponse en cours, sans faire attendre sans fin
                fin = time.time() + 180
                while occupe() and time.time() < fin: ecrire_etat(suivant=p[1]); time.sleep(1)
                ecrire_etat(suivant="")
            if vitesse.pause.is_set() and not pr: sommeil("essai")
            ecrire_etat(etape="demarrage", nom=p[1], palier=p[0]); arreter(pr); moteurs.liberer(p); pr = demarrer(p)
            if not pr and time.time() - os.path.getmtime(serveur_llama()) > 7 * 86400: installer_moteur(); pr = demarrer(p)       # moteur trop vieux pour ce modèle
            if not pr: rates[p[0]] = pourquoi(); bon = None if bon == p[0] else bon or (actif if actif != p[0] else None); actif = None; continue
            changement = actif not in (None, p[0]); actif = bon = p[0]; menage(); garde = bool(garde and relever(garde)) or chauffer()
            if annonce or changement: notifier("GUSTAVE est prêt", "%s répond maintenant." % p[1], "bien"); annonce = False
        except StopIteration: ecrire_etat(etape="attente", erreur="Aucun modèle ne démarre sur ce PC (journal : ~/.local/share/xiii/gustave/moteur.log)"); time.sleep(300); rates.clear()
        except Exception as e:                                        # hors ligne, place manquante : on réessaie, plus tôt si le choix change
            la = pr and pr.poll() is None; k = reglage().get("palier")
            ecrire_etat(etape="pret" if la else "attente", erreur=str(e)[:300], **({"palier": actif, "nom": PAR_CLE[actif][1]} if la else {}))
            if la: notifier("GUSTAVE", "Changement de modèle impossible : %s" % e)
            for _ in range(60):
                time.sleep(5)
                if reglage().get("palier") != k: break

def demander(question, systeme="Tu es GUSTAVE, l'assistant de l'OS XIII. Réponds en français, simplement.", delai=600):
    corps = dict(palier()[6], model="gustave", messages=[{"role": "system", "content": systeme}, {"role": "user", "content": question}], chat_template_kwargs={"enable_thinking": False})
    eveille(); q = urllib.request.Request(API + "/chat/completions", json.dumps(corps).encode(), entetes())
    with urllib.request.urlopen(q, timeout=delai) as r: d = json.load(r)
    return ((d.get("choices") or [{}])[0].get("message") or {}).get("content", "")

def message_etat():
    """Où en est GUSTAVE, en une phrase (chat et Paramètres)."""
    e = lire_etat(); et = e.get("etape", ""); pc = " : %d %%" % (100 * e["fait"] / e["total"]) if e.get("total") and et in ("moteur", "modele") else ""
    t = {"moteur": "Téléchargement du moteur" + pc, "modele": "Téléchargement de %s" % e.get("nom", "") + pc, "demarrage": "Démarrage de %s…" % e.get("nom", ""),
         "pret": "Prêt : %s" % e.get("nom", ""), "repos": "GUSTAVE s'essaie, quelques minutes" if e.get("raison") == "essai" else "Prêt : %s, au repos" % e.get("nom", ""), "attente": "En attente : %s" % e.get("erreur", ""), "arrete": e.get("erreur", "")}.get(et, "GUSTAVE démarre avec le bureau…")
    if et == "pret" and e.get("suivant"): t = "%s arrive dès cette réponse finie" % e["suivant"]
    if et in ("moteur", "modele") and e.get("actif") and pret(): t += " (%s répond en attendant)" % PAR_CLE.get(e["actif"], ("", "l'ancien"))[1]
    return t + (" · " + e["refus"] if e.get("refus") else "")

def main():
    a = sys.argv[1:] or ["etat"]
    if a[0] == "serveur": servir()
    elif a[0] in ("fenetre", "reglages"):                             # la fenêtre complète, ou la même sur ses réglages
        from . import vitre
        vitre.main(a)
    elif a[0] == "poste":
        from . import poste
        poste.servir()
    elif a[0] == "tache" and len(a) > 1:
        from . import programmes
        programmes.main(a[1])
    elif a[0] == "installer": print(installer(a[1] if len(a) > 1 else None)[1])
    elif a[0] == "moteur-systeme": installer_moteur(MOTEUR_SYSTEME)                       # construction de l'image
    else: print(json.dumps(dict(lire_etat(), materiel=materiel(), auto=choisir(), pret=pret()), ensure_ascii=False, indent=1))
