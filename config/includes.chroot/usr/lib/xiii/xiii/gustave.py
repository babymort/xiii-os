# OS XIII — GUSTAVE, l'IA locale de l'OS : moteur llama.cpp (llama-server, licence MIT) et modèle Qwen choisis selon la machine.
# Rien à installer à la main : à l'ouverture de session, `xiii-gustave serveur` télécharge ce qui manque (moteur puis modèle, reprise
# si la connexion coupe), puis sert une API compatible OpenAI sur 127.0.0.1:8013. L'Atelier de code, la Boîte et le chat s'y branchent.
#   xiii-gustave serveur            prépare puis lance le moteur (appelé par le bureau ; une seule instance)
#   xiii-gustave etat               état en JSON (matériel, palier, téléchargement, prêt)
#   xiii-gustave installer [PALIER] télécharge seulement
# Application développée par Matthieu Lamotte.
import os, re, sys, json, time, glob, shutil, fcntl, zipfile, tarfile, subprocess, urllib.request

PORT = 8013
API = "http://127.0.0.1:%d/v1" % PORT
DOSSIER = os.path.expanduser("~/.local/share/xiii/gustave")
ETAT = os.path.join(DOSSIER, "etat.json")
REGLAGE = os.path.expanduser("~/.config/xiii/gustave.json")
MOTEUR_SYSTEME = "/opt/gustave"           # moteur posé dans l'image à la construction, quand le réseau le permet
HF = "https://huggingface.co/unsloth/%s/resolve/main/%s"

# paliers du plus léger au plus puissant : (clé, nom, dépôt, fichier, taille en Go, mémoire conseillée en Go)
PALIERS = [("essai", "Essai (0,6 B)", "Qwen3-0.6B-GGUF", "Qwen3-0.6B-Q4_K_M.gguf", 0.4, 2),
           ("mini", "Rapide (Qwen3 1,7 B)", "Qwen3-1.7B-GGUF", "Qwen3-1.7B-Q4_K_M.gguf", 1.1, 4),
           ("leger", "Équilibré (Qwen3 4 B)", "Qwen3-4B-Instruct-2507-GGUF", "Qwen3-4B-Instruct-2507-Q4_K_M.gguf", 2.5, 8),
           ("standard", "Capable (Qwen3 8 B)", "Qwen3-8B-GGUF", "Qwen3-8B-Q4_K_M.gguf", 5.0, 12),
           ("puissant", "Code et agents (Qwen3 Coder 30 B)", "Qwen3-Coder-30B-A3B-Instruct-GGUF", "Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf", 18.6, 32)]
PAR_CLE = {p[0]: p for p in PALIERS}

# --- matériel ---
def materiel():
    m = {"ram": 0.0, "avx2": False, "vram": 0.0, "gpu": ""}
    try: m["ram"] = round(int(re.search(r"MemTotal:\s+(\d+)", open("/proc/meminfo").read()).group(1)) / 1048576, 1)
    except Exception: pass
    try: m["avx2"] = " avx2" in open("/proc/cpuinfo").read()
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

def vulkan():
    """Vrai si une carte graphique répond en Vulkan (pas llvmpipe) : sinon le moteur processeur est plus sûr (ex. T420, HD 3000)."""
    try: o = subprocess.run(["vulkaninfo", "--summary"], capture_output=True, text=True, timeout=10).stdout
    except Exception: return False
    return bool(re.search(r"deviceType\s*=\s*PHYSICAL_DEVICE_TYPE_(DISCRETE|INTEGRATED)_GPU", o))

def choisir(m=None):
    """Palier automatique : la mémoire décide, une carte graphique d'au moins 6 Go fait monter, un processeur sans AVX2 (T420) fait descendre."""
    m = m or materiel(); r, v = m["ram"], m["vram"]
    i = 4 if (r >= 32 or v >= 16) else 3 if (r >= 12 or v >= 6) else 2 if r >= 7 else 1
    if not m["avx2"] and v < 6: i = max(1, i - 1)
    return PALIERS[i][0]

def reglage():
    try: return json.load(open(REGLAGE))
    except Exception: return {}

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

def pret():
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/health" % PORT, timeout=2) as r: return r.status == 200
    except Exception: return False

# --- téléchargements ---
def telecharger(url, dest, etape, taille_go=0):
    """Téléchargement avec reprise (en-tête Range) et avancement dans l'état."""
    part = dest + ".part"; os.makedirs(os.path.dirname(dest), exist_ok=True)
    libre = shutil.disk_usage(os.path.dirname(dest)).free / 1073741824
    if taille_go and libre < taille_go * 1.1 + 1:
        raise OSError("Place insuffisante : %.1f Go libres, %.1f Go nécessaires" % (libre, taille_go * 1.1 + 1))
    deja = os.path.getsize(part) if os.path.exists(part) else 0
    q = urllib.request.Request(url, headers={"User-Agent": "OS-XIII-GUSTAVE", **({"Range": "bytes=%d-" % deja} if deja else {})})
    with urllib.request.urlopen(q, timeout=60) as r:
        if deja and r.status != 206: deja = 0                        # le serveur ne reprend pas : on repart de zéro
        total = deja + int(r.headers.get("Content-Length") or 0)
        with open(part, "ab" if deja else "wb") as f:
            fait, t0 = deja, 0
            while True:
                b = r.read(1 << 20)
                if not b: break
                f.write(b); fait += len(b)
                if time.time() - t0 > 1: ecrire_etat(etape=etape, fait=fait, total=total); t0 = time.time()
    os.replace(part, dest); ecrire_etat(etape=etape, fait=total, total=total)

def serveur_llama():
    for base in (os.path.join(DOSSIER, "moteur"), MOTEUR_SYSTEME):            # celui de l'utilisateur (Vulkan) passe avant celui de l'image
        for chemin in glob.glob(base + "/**/llama-server", recursive=True):
            if os.access(chemin, os.X_OK): return chemin
    return None

def installer_moteur(dest=None):
    """Dernière version de llama.cpp pour Linux x64 : Vulkan (toutes cartes graphiques) si une carte est là, sinon processeur."""
    dest = dest or os.path.join(DOSSIER, "moteur")
    # « latest » peut être une étiquette sans archives (nightly-tag.txt) : on prend la plus récente des dix qui en a
    q = urllib.request.Request("https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=10", headers={"User-Agent": "OS-XIII-GUSTAVE"})
    rel = json.load(urllib.request.urlopen(q, timeout=30))
    autres = re.compile(r"cuda|rocm|hip|sycl|openvino|kompute|musa|s390|arm|aarch")
    veut_vk = vulkan(); a = None
    for x in rel:                       # une version en cours de mise en ligne peut n'avoir que quelques archives : on passe à la suivante
        actifs = [y for y in x.get("assets", []) if re.search(r"\.(zip|tar\.gz)$", y["name"]) and "ubuntu" in y["name"]
                  and re.search(r"x64|x86_64|amd64", y["name"]) and not autres.search(y["name"])]
        vk = [y for y in actifs if "vulkan" in y["name"]]; cpu = [y for y in actifs if "vulkan" not in y["name"]]
        a = ((vk if veut_vk else []) + cpu + vk or [None])[0]
        if a: break
    if not a: raise OSError("Aucun moteur llama.cpp pour Linux x64 dans les dix dernières versions")
    z = os.path.join(DOSSIER, a["name"]); telecharger(a["browser_download_url"], z, "moteur", a.get("size", 0) / 1073741824)
    shutil.rmtree(dest, ignore_errors=True); os.makedirs(dest, exist_ok=True)
    if z.endswith(".zip"):
        with zipfile.ZipFile(z) as zf: zf.extractall(dest)
    else:
        with tarfile.open(z) as tf: tf.extractall(dest, filter="data")
    for f in glob.glob(dest + "/**/*", recursive=True):
        if os.path.isfile(f) and ("llama-" in os.path.basename(f) or f.endswith(".so")): os.chmod(f, 0o755)
    os.remove(z); ecrire_etat(moteur=a["name"])

def moteur_vulkan(exe):
    return bool(exe) and bool(glob.glob(os.path.join(os.path.dirname(exe), "libggml-vulkan*.so*")))

def modele_local(p):
    return os.path.join(DOSSIER, "modeles", p[3])

def installer(cle=None):
    p = PAR_CLE.get(cle) or palier(); ecrire_etat(palier=p[0], nom=p[1], erreur="")
    exe = serveur_llama()
    if not exe or (not moteur_vulkan(exe) and vulkan()): installer_moteur()      # carte graphique Vulkan : moteur Vulkan, bien plus rapide
    if not os.path.exists(modele_local(p)): telecharger(HF % (p[2], p[3]), modele_local(p), "modele", p[4])
    return p

# --- service ---
def notifier(titre, texte):
    try: subprocess.Popen(["notify-send", "-a", "GUSTAVE", "-i", "xiii-gustave", titre, texte])
    except OSError: pass

def servir():
    os.makedirs(DOSSIER, exist_ok=True)
    verrou = open(os.path.join(DOSSIER, ".verrou"), "w")
    try: fcntl.flock(verrou, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: return                                            # déjà lancé
    annonce = False
    while True:
        try:
            p = palier()
            exe = serveur_llama()
            if not (exe and os.path.exists(modele_local(p))) or (not moteur_vulkan(exe) and vulkan() and not lire_etat().get("vulkan_essaye")):
                ecrire_etat(vulkan_essaye=True)
                if not annonce: notifier("GUSTAVE se prépare", "Téléchargement de l'IA locale (%s, %.1f Go), une seule fois." % (p[1], p[4])); annonce = True
                p = installer()
                notifier("GUSTAVE est prêt", "L'IA locale répond maintenant dans l'Atelier de code et le chat.")
            m = materiel(); exe = serveur_llama()
            cmd = [exe, "-m", modele_local(p), "--host", "127.0.0.1", "--port", str(PORT), "--alias", "gustave", "--jinja",
                   "-c", "16384" if m["ram"] >= 12 or m["vram"] >= 6 else "8192", "--threads", str(max(1, (os.cpu_count() or 2) - 1))]
            if moteur_vulkan(exe): cmd += ["-ngl", "99"]                                     # tout sur la carte graphique quand le moteur Vulkan est là
            env = dict(os.environ, LD_LIBRARY_PATH=os.path.dirname(exe) + ":" + os.environ.get("LD_LIBRARY_PATH", ""))
            ecrire_etat(palier=p[0], nom=p[1], etape="demarrage", erreur="")
            pr = subprocess.Popen(cmd, env=env, stdout=open(os.path.join(DOSSIER, "moteur.log"), "w"), stderr=subprocess.STDOUT)
            ecrire_etat(etape="pret", pid=pr.pid); pr.wait()
            ecrire_etat(etape="arrete", erreur="Le moteur s'est arrêté (code %d), relance dans 30 s" % pr.returncode); time.sleep(30)
        except Exception as e:
            ecrire_etat(etape="attente", erreur=str(e)[:300]); time.sleep(300)        # hors ligne, place manquante : on réessaie dans 5 min

def demander(question, systeme="Tu es GUSTAVE, l'assistant de l'OS XIII. Réponds en français, simplement.", delai=300):
    corps = {"model": "gustave", "messages": [{"role": "system", "content": systeme}, {"role": "user", "content": question}],
             "chat_template_kwargs": {"enable_thinking": False}}
    q = urllib.request.Request(API + "/chat/completions", json.dumps(corps).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(q, timeout=delai) as r: d = json.load(r)
    return ((d.get("choices") or [{}])[0].get("message") or {}).get("content", "")

def main():
    a = sys.argv[1:] or ["etat"]
    if a[0] == "serveur": servir()
    elif a[0] == "fenetre": fenetre(a[a.index("--demander") + 1] if "--demander" in a[:-1] else None)
    elif a[0] == "installer": print(installer(a[1] if len(a) > 1 else None)[1])
    elif a[0] == "moteur-systeme": installer_moteur(MOTEUR_SYSTEME)                       # construction de l'image
    else: print(json.dumps(dict(lire_etat(), materiel=materiel(), auto=choisir(), pret=pret()), ensure_ascii=False, indent=1))

def fenetre(question=None):
    """Fenêtre complète : historique des conversations à gauche, conversation à droite (xiii-gustave fenetre [--demander …])."""
    import gi
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, Gio
    from . import agent, appli
    from .ui import boite, label, bouton, vider
    app = Gtk.Application(application_id="fr.xiii.Gustave", flags=Gio.ApplicationFlags.NON_UNIQUE)
    def act(_a):
        appli.preparer(agent.CSS + " .gu-conv { padding: 8px 10px; border-radius: 10px; }")
        w = Gtk.ApplicationWindow(application=app, title="GUSTAVE", default_width=1100, default_height=760)
        def attente():
            e = lire_etat(); return ("GUSTAVE se prépare : %d %%" % (100 * e["fait"] / e["total"])) if e.get("etape") in ("moteur", "modele") and e.get("total") else (e.get("erreur") or "GUSTAVE démarre…")
        ch = agent.Chat("gustave", "GUSTAVE", API, "gustave", pret, attente); ch.set_hexpand(True)
        g = boite(True, 6, margin_top=12, margin_start=10, margin_end=10); g.set_size_request(260, -1)
        g.append(bouton("Nouvelle conversation", "plus", "fantome", rappel=lambda: ch.nouvelle()))
        lst = boite(True, 2); sc = Gtk.ScrolledWindow(vexpand=True); sc.set_child(lst); g.append(label("Historique", "petit", "attenue")); g.append(sc)
        def remplir():
            vider(lst)
            for cid, t, _d in agent.conversations():
                b = Gtk.Button(child=label(t, ellipsize=True)); b.add_css_class("plat"); b.add_css_class("gu-conv")
                b.connect("clicked", lambda _b, c=cid: ch.charger(c)); lst.append(b)
        ch.change = remplir; remplir()
        p = Gtk.Paned(start_child=g, end_child=ch, position=270, shrink_start_child=False); w.set_child(p); w.present()
        if question: ch.tv.get_buffer().set_text(question); ch.envoyer()
    app.connect("activate", act); app.run(None)
