# OS XIII — mises à jour d'OS XIII depuis GitHub (babymort/xiii-os), sans perte de données.
# Canal « Stable » (branche main) ou « Beta » (branche beta). Vérification régulière, liste des nouveautés,
# instantané Timeshift avant d'appliquer, puis :
#   • fichiers d'OS XIII remplacés (applications XIII, thèmes, icônes, réglages système)
#   • nouveaux paquets installés, scripts d'installation modifiés relancés (ceux marqués « xiii-maj: relancer »)
#   • réglages des comptes complétés sans rien écraser (nouveaux raccourcis, nouvelles actions de Fichiers)
# Le dossier personnel, les projets, les jeux et les réglages de chacun ne sont jamais touchés.
# Application développée par Matthieu Lamotte.
import os, sys, json, re, shutil, subprocess, tarfile, hashlib, pwd, time, datetime, urllib.request, filecmp

DEPOT = "babymort/xiii-os"
VERSION = "/usr/share/xiii/VERSION.json"
ETAT = "/var/lib/xiii/maj.json"
JOURNAL = "/var/log/xiii-maj.log"
CACHE = "/var/cache/xiii-maj"
UA = {"User-Agent": "OS-XIII-maj", "Accept": "application/vnd.github+json"}
# fichiers de /etc qui appartiennent à l'utilisateur ou à la machine : jamais remplacés s'ils existent
GARDER = ("var/lib/xiii/maj.json", "usr/share/xiii/VERSION.json", "etc/fstab", "etc/hostname", "etc/hosts", "etc/xiii/duo.json", "etc/lightdm/lightdm.conf.d/60-autologin.conf",
          "etc/os-release", "etc/issue", "etc/xiii/edition")

def version():
    try: return json.load(open(VERSION))
    except Exception: return {"version": "inconnue", "branche": "beta", "commit": "", "date": ""}

def api(chemin):
    with urllib.request.urlopen(urllib.request.Request("https://api.github.com/repos/%s%s" % (DEPOT, chemin), headers=UA), timeout=25) as r:
        return json.load(r)

def verifier(canal=None):
    """{'dispo': bool, 'local', 'distant', 'nouveautes': [(date, message)], 'canal'}"""
    v = version(); canal = canal or v.get("branche") or "beta"
    br = "main" if canal in ("stable", "main") else "beta"
    tete = api("/commits/" + br)
    sha = tete["sha"]; L = []; plus_ancien = False
    if v.get("commit") and not sha.startswith(v["commit"]):
        try:
            cmp_ = api("/compare/%s...%s" % (v["commit"], sha))
            # canal Stable encore en retard sur la Beta installée : jamais de retour en arrière
            plus_ancien = cmp_.get("status") == "behind" or (cmp_.get("status") == "diverged" and cmp_.get("behind_by", 0) > cmp_.get("ahead_by", 0))
            for c in cmp_.get("commits", [])[-60:]:
                m = c["commit"]["message"].split("\n")[0]
                if not m.lower().startswith(("merge", "firmware")): L.append((c["commit"]["author"]["date"][:10], m))
        except Exception:
            L = [(tete["commit"]["author"]["date"][:10], tete["commit"]["message"].split("\n")[0])]
    elif not v.get("commit"):
        L = [(tete["commit"]["author"]["date"][:10], tete["commit"]["message"].split("\n")[0])]
    return {"dispo": not (v.get("commit") and sha.startswith(v["commit"])) and not plus_ancien, "plus_ancien": plus_ancien, "local": v, "distant": sha[:7], "date": tete["commit"]["author"]["date"][:10],
            "nouveautes": list(reversed(L)), "canal": br}

def tete(br):
    """Dernier commit de la branche, demandé à GitHub par l'administrateur lui-même. GitHub sert aussi, à la même adresse, les commits des copies
    du dépôt faites par n'importe qui : un numéro reçu du compte ne suffit donc pas. Sans l'API, limitée à 60 demandes par heure."""
    q = urllib.request.Request("https://github.com/%s.git/info/refs?service=git-upload-pack" % DEPOT, headers={"User-Agent": UA["User-Agent"]})
    with urllib.request.urlopen(q, timeout=25) as r: m = re.search(r"([0-9a-f]{40}) refs/heads/%s\n" % br, r.read().decode("utf-8", "replace"))
    if not m: raise OSError("branche « %s » introuvable sur GitHub" % br)
    return m.group(1)

# ------------------------------------------------------------------------------ application (root)
def log(m):
    l = "%s  %s" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), m)
    print(l, flush=True)
    try: open(JOURNAL, "a").write(l + "\n")
    except OSError: pass

def evenement(typ, msg):
    try:
        os.makedirs("/var/log/xiii", exist_ok=True)
        with open("/var/log/xiii/evenements.log", "a") as o: o.write("%s|%s|%s\n" % (datetime.datetime.now().astimezone().isoformat(timespec="seconds"), typ, msg))
    except OSError: pass

def instantane():
    # Btrfs : instantané instantané et sans copie, avec « Revenir à… » dans le menu de démarrage
    if os.path.exists("/etc/snapper/configs/root") and os.path.exists("/usr/local/sbin/xiii-instantanes"):
        r = subprocess.run(["/usr/local/sbin/xiii-instantanes", "creer", "Avant mise à jour OS XIII"], capture_output=True, text=True, timeout=600)
        log("Instantané : " + ("n°" + r.stdout.strip() if r.returncode == 0 else "impossible"))
        if r.returncode == 0: return True
    if not shutil.which("timeshift"): log("Timeshift absent : pas d'instantané"); return False
    r = subprocess.run(["timeshift", "--create", "--comments", "Avant mise à jour OS XIII", "--scripted"], capture_output=True, text=True, timeout=3600)   # --tags O refusé au premier lancement
    log("Instantané Timeshift : " + ("créé" if r.returncode == 0 else "impossible (%s)" % (r.stdout + r.stderr).strip()[-200:]))
    return r.returncode == 0

def telecharger(sha):
    os.makedirs(CACHE, exist_ok=True); f = os.path.join(CACHE, "xiii-os-%s.tar.gz" % sha[:7])
    with urllib.request.urlopen("https://codeload.github.com/%s/tar.gz/%s" % (DEPOT, sha), timeout=60) as r, open(f, "wb") as o: shutil.copyfileobj(r, o)
    d = os.path.join(CACHE, "src"); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    with tarfile.open(f) as t:
        t.extractall(d, filter="data") if hasattr(tarfile, "data_filter") else t.extractall(d)
    os.unlink(f)
    return os.path.join(d, os.listdir(d)[0])

def copier_overlay(src):
    """Remplace les fichiers d'OS XIII ; ne touche pas aux fichiers listés dans GARDER s'ils existent."""
    racine = os.path.join(src, "config", "includes.chroot"); n = 0
    for r, ds, fs in os.walk(racine):
        rel_dir = os.path.relpath(r, racine)
        if "__pycache__" in rel_dir: continue
        for f in fs:
            rel = os.path.normpath(os.path.join(rel_dir, f)); s = os.path.join(r, f); d = "/" + rel
            if rel in GARDER and os.path.exists(d): continue
            if os.path.islink(s):
                if os.path.lexists(d) and not os.path.isdir(d): os.unlink(d)
                os.makedirs(os.path.dirname(d), exist_ok=True); os.symlink(os.readlink(s), d); continue
            if os.path.exists(d) and filecmp.cmp(s, d, shallow=False): continue
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy2(s, d + ".xiii-nouveau"); os.replace(d + ".xiii-nouveau", d); n += 1
    log("Fichiers d'OS XIII mis à jour : %d" % n)
    # modules Python supprimés depuis : on retire ceux qui n'existent plus
    mod = os.path.join(racine, "usr/lib/xiii/xiii")
    if os.path.isdir(mod):
        for f in os.listdir("/usr/lib/xiii/xiii"):
            if f.endswith(".py") and not os.path.exists(os.path.join(mod, f)): os.unlink(os.path.join("/usr/lib/xiii/xiii", f)); log("Retiré : " + f)
    shutil.rmtree("/usr/lib/xiii/xiii/__pycache__", ignore_errors=True)

def paquets(src):
    L = []
    for f in sorted(os.listdir(os.path.join(src, "config", "package-lists"))):
        for l in open(os.path.join(src, "config", "package-lists", f)):
            l = l.split("#")[0].strip()
            if l and not l.startswith("!"): L += l.split()
    if not os.path.isdir("/run/live/medium"):        # PC installé : les paquets de la clé live (installateur…) ne reviennent pas
        L = [p for p in L if not (p.startswith(("live-", "calamares")) or p in ("xorriso", "squashfs-tools"))]
    arch = subprocess.run(["dpkg", "--print-architecture"], capture_output=True, text=True).stdout.strip() or "amd64"
    autres = {"amd64", "arm64", "i386", "armhf"} - {arch}            # paquets d'une autre architecture (grub-efi-arm64 sur un PC…) : ignorés
    L = [p for p in L if not any(a in p.split("-") for a in autres) and not any(p.endswith(":" + a) for a in autres)]
    manquants = [p for p in dict.fromkeys(L) if not subprocess.run(["dpkg-query", "-W", "-f=${Status}", p], capture_output=True, text=True).stdout.endswith("installed")]
    env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")
    subprocess.run(["apt-get", "update", "-qq"], env=env)
    for p in manquants:
        r = subprocess.run(["apt-get", "install", "-y", "--no-install-recommends", p], capture_output=True, env=env)
        log("Paquet %s : %s" % (p, "installé" if r.returncode == 0 else "indisponible"))
    log("Paquets d'OS XIII : %d nouveau(x)" % len(manquants))

def scripts(src):
    """Relance les scripts d'installation marqués « xiii-maj: relancer » dont le contenu a changé."""
    try: etat = json.load(open(ETAT))
    except Exception: etat = {}
    vus = etat.setdefault("scripts", {})
    d = os.path.join(src, "config", "hooks", "normal")
    for f in sorted(os.listdir(d)):
        p = os.path.join(d, f); t = open(p, "rb").read()
        if b"xiii-maj: relancer" not in t: continue
        h = hashlib.sha256(t).hexdigest()
        if vus.get(f) == h: continue
        log("Script %s…" % f)
        r = subprocess.run(["sh", p], capture_output=True, text=True, env=dict(os.environ, DEBIAN_FRONTEND="noninteractive"), timeout=3600)
        log("Script %s : %s" % (f, "terminé" if r.returncode == 0 else "erreur %d" % r.returncode))
        if r.returncode == 0: vus[f] = h
    os.makedirs(os.path.dirname(ETAT), exist_ok=True); json.dump(etat, open(ETAT, "w"))

def en_tant_que(u, f):
    """Lance f() avec les droits du compte u, jamais ceux de l'administrateur : un lien piégé dans un dossier personnel ne mène nulle part.
    f rend les lignes à écrire dans le journal."""
    r, w = os.pipe(); pid = os.fork()
    if not pid:
        try:
            os.close(r); os.initgroups(u.pw_name, u.pw_gid); os.setgid(u.pw_gid); os.setuid(u.pw_uid); os.environ["HOME"] = u.pw_dir
            with os.fdopen(w, "w") as s: s.write("\n".join(f()))
        except BaseException as e: print("Compte %s : %s" % (u.pw_name, e), flush=True); os._exit(1)
        os._exit(0)
    os.close(w)
    with os.fdopen(r) as s: L = s.read().splitlines()
    if os.waitpid(pid, 0)[1]: log("Compte %s : non complété" % u.pw_name)
    for l in L: log(l)

def completer_comptes(src):
    """Ajoute aux comptes existants ce qui est nouveau (raccourcis labwc, actions de Fichiers, fichiers absents), sans rien écraser."""
    skel = os.path.join(src, "config", "includes.chroot", "etc", "skel")
    if not os.path.isdir(skel): return
    import xml.etree.ElementTree as ET
    for u in pwd.getpwall():
        if 1000 <= u.pw_uid < 60000 and os.path.isdir(u.pw_dir): en_tant_que(u, lambda: completer(u, skel))

def completer(u, skel):
    L = []
    for r, ds, fs in os.walk(skel):
        for f in fs:
            rel = os.path.relpath(os.path.join(r, f), skel); d = os.path.join(u.pw_dir, rel)
            try:
                if not os.path.exists(d):
                    os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(os.path.join(r, f), d)
                elif rel == ".config/labwc/rc.xml":
                    n = fusion_xml(os.path.join(r, f), d, "keybind", "key") + migrer_raccourcis(d)
                    fusion_xml(os.path.join(r, f), d, "windowRule", "title")
                    fusion_xml(os.path.join(r, f), d, "context", "name")
                    ajouter_bloc(os.path.join(r, f), d, "xiii")
                    if n: L.append("%s : %d raccourci(s) ajouté(s)" % (u.pw_name, n))
                elif rel == ".config/Thunar/uca.xml":
                    fusion_xml(os.path.join(r, f), d, "action", "unique-id", texte=True)
            except Exception as e:
                L.append("Compte %s, %s : %s" % (u.pw_name, rel, e))
    return L

# raccourcis dont la commande par défaut a changé : mis à jour seulement s'ils ont encore l'ancienne commande
MIGRATIONS = {("W-S-s", "xiii-capture zone"): "xiii-outil-capture", ("Print", "xiii-capture ecran"): "xiii-capture zone",
              ("Print", "xiii-outil-capture"): "xiii-capture zone",                                         # Impr. écran : on trace directement le rectangle
              ("Print", "sh -c 'grim ~/Images/capture-$(date +%F-%H%M%S).png'"): "xiii-capture zone",      # toute premières versions : écran entier sans choix
              ("W-l", "swaylock -f"): "xiii-verrou",
              ("XF86AudioRaiseVolume", "wpctl set-volume -l 1.0 @DEFAULT_AUDIO_SINK@ 5%+"): "xiii-ctl volume-plus",      # indicateur de volume façon Android
              ("XF86AudioLowerVolume", "wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"): "xiii-ctl volume-moins",
              ("XF86AudioMute", "wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"): "xiii-ctl volume-muet"}                                                     # écran verrouillé avec widgets

def migrer_raccourcis(rc):
    import xml.etree.ElementTree as ET
    loc = lambda t: t.split("}")[-1]; a = ET.parse(rc); n = 0; retirer = []
    for e in a.getroot().iter():
        if loc(e.tag) != "keybind": continue
        for x in e:
            if loc(x.tag) == "action" and (e.get("key"), x.get("command")) in MIGRATIONS:
                x.set("command", MIGRATIONS[(e.get("key"), x.get("command"))]); n += 1
        acts = [x for x in e if loc(x.tag) == "action"]
        if e.get("key") == "C-W-t" and [x.get("name") for x in acts] == ["ToggleAlwaysOnTop"]:     # la barre signale la fenêtre épinglée
            ET.SubElement(e, "action", name="Execute", command="xiii-ctl epingle"); n += 1
        if e.get("key") == "W-S-l" and any(x.get("command") == "xiii-outil lire" for x in acts):         # lecture à voix haute retirée
            retirer.append(e); continue
        if [x.get("name") for x in acts] == ["GoToDesktop"] and acts[0].get("to"):           # la barre suit le bureau affiché
            ET.SubElement(e, "action", name="Execute", command="xiii-ctl bureau-est-" + acts[0].get("to")); n += 1
    for e in retirer:
        for p in a.getroot().iter():
            if e in list(p): p.remove(e); n += 1; break
    if n: a.write(rc, encoding="UTF-8", xml_declaration=True)
    return n

def ajouter_bloc(nouveau, actuel, balise):
    """Copie le bloc <balise> de premier niveau du nouveau fichier s'il manque chez l'utilisateur (réglages labwc-XIII)."""
    import xml.etree.ElementTree as ET, copy
    loc = lambda t: t.split("}")[-1]
    a, n = ET.parse(actuel), ET.parse(nouveau)
    b = [e for e in n.getroot() if loc(e.tag) == balise]
    if not b: return 0
    x = next((e for e in a.getroot() if loc(e.tag) == balise), None)
    if x is None:
        a.getroot().append(copy.deepcopy(b[0])); a.write(actuel, encoding="UTF-8", xml_declaration=True); return 1
    # bloc déjà là : seuls les réglages nouveaux sont ajoutés (ceux de l'utilisateur ne sont pas touchés)
    deja = {loc(e.tag) for e in x}; k = 0
    for e in b[0]:
        if loc(e.tag) not in deja: x.append(copy.deepcopy(e)); k += 1
    if k: a.write(actuel, encoding="UTF-8", xml_declaration=True)
    return k

def fusion_xml(nouveau, actuel, balise, cle, texte=False):
    """Ajoute à l'actuel les éléments <balise> du nouveau fichier qui n'y sont pas (comparés par attribut ou sous-élément « cle »)."""
    import xml.etree.ElementTree as ET
    loc = lambda t: t.split("}")[-1]
    val = (lambda e: e.findtext(cle) or "") if texte else (lambda e: e.get(cle))
    a, n = ET.parse(actuel), ET.parse(nouveau)
    deja = {val(e) for e in a.getroot().iter() if loc(e.tag) == balise}
    sig = lambda e: None
    if balise == "keybind":
        # raccourcis : ne pas remettre ce que l'utilisateur a supprimé ou déplacé sur une autre touche
        def sig(e):
            acts = []
            for x in e.findall("action"):
                at = dict(x.attrib); n = at.pop("name", ""); acts.append((n, at))
            return json.dumps(acts, sort_keys=True, ensure_ascii=False)
        try:
            for r in json.load(open(os.path.join(os.path.dirname(os.path.dirname(actuel)), "xiii", "raccourcis-retires.json"))): deja.add(r["cle"])
        except Exception: pass
        sigs = {sig(e) for e in a.getroot().iter() if loc(e.tag) == balise}
    parents_a = {}
    for p in a.getroot().iter():
        for e in p:
            if loc(e.tag) == balise: parents_a.setdefault(loc(p.tag), p)
    ajout = 0
    for p in n.getroot().iter():
        for e in list(p):
            if loc(e.tag) == balise and val(e) not in deja and not (balise == "keybind" and sig(e) in sigs):
                cible = parents_a.get(loc(p.tag))
                if cible is None:          # bloc sans cet élément chez l'utilisateur (ex. <mouse>) ou absent (ex. <windowRules>) : réutilisé ou créé
                    cible = next((x for x in a.getroot() if loc(x.tag) == loc(p.tag)), None)
                    if cible is None: cible = ET.SubElement(a.getroot(), p.tag)
                    parents_a[loc(p.tag)] = cible
                cible.append(e); deja.add(val(e)); ajout += 1
    if ajout:
        shutil.copy2(actuel, actuel + ".avant-maj"); a.write(actuel, encoding="UTF-8", xml_declaration=True)
    return ajout

def finaliser(sha, canal, src=None):
    canal = "main" if canal in ("stable", "main") else "beta"
    for c in (["update-desktop-database", "-q", "/usr/share/applications"], ["gtk-update-icon-cache", "-qf", "/usr/share/icons/hicolor"],
              ["gtk-update-icon-cache", "-qf", "/usr/share/icons/XIII"], ["update-mime-database", "/usr/share/mime"], ["fc-cache", "-f"], ["systemctl", "daemon-reload"],
              ["sysctl", "--system"], ["udevadm", "control", "--reload"], ["udevadm", "trigger", "--action=change", "--sysname-match=sr*"]):
        try: subprocess.run(c, capture_output=True, timeout=300)
        except Exception: pass
    try: base = open(os.path.join(src, "VERSION")).read().strip()
    except Exception: base = "1.0"
    num = base if canal == "main" else "%s-beta.%s.%s" % (base, datetime.date.today().strftime("%Y%m%d"), sha[:7])
    v = {"version": num, "branche": canal, "commit": sha[:7], "date": datetime.date.today().isoformat(), "mise_a_jour": True,
         "edition": version().get("edition", "complete")}
    try:      # numéro affiché par le système
        n = num
        t = open("/etc/os-release").read()
        t = re.sub(r'(?m)^VERSION_ID=.*$', 'VERSION_ID="%s"' % n, t); t = re.sub(r'(?m)^VERSION=.*$', 'VERSION="%s (%s)"' % (n, "Stable" if canal == "main" else "Beta"), t)
        open("/etc/os-release", "w").write(t)
    except OSError:
        pass
    os.makedirs(os.path.dirname(VERSION), exist_ok=True); json.dump(v, open(VERSION, "w"))
    log("OS XIII est à jour : %s" % v["version"])
    evenement("maj", "OS XIII mis à jour (%s, %s)" % (canal, sha[:7]))

def debian():
    """Mises à jour des paquets Debian (système, pilotes, logiciels), dans la même opération."""
    env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")
    log("Mises à jour Debian : recherche…")
    subprocess.run(["apt-get", "update", "-qq"], env=env, capture_output=True)
    n = len([l for l in subprocess.run(["apt", "list", "--upgradable"], capture_output=True, text=True, env=env).stdout.splitlines() if "/" in l])
    if not n: log("Mises à jour Debian : rien à installer"); return
    log("Mises à jour Debian : %d paquet(s)…" % n)
    r = subprocess.run(["apt-get", "-y", "-o", "Dpkg::Options::=--force-confdef", "-o", "Dpkg::Options::=--force-confold", "full-upgrade"], env=env, capture_output=True, text=True)
    log("Mises à jour Debian : %s" % ("installées" if r.returncode == 0 else "erreur (%s)" % r.stderr.strip()[-200:]))

def precompiler():
    """Modules Python précompilés (.pyc) : sans eux, chaque appli recompile ses modules à chaque ouverture."""
    import compileall
    try: compileall.compile_dir("/usr/lib/xiii", quiet=1, workers=0, optimize=0)
    except Exception as e: log("précompilation : %s" % e)

def appliquer(canal, sha, avec_instantane=True, avec_debian=False):
    if os.geteuid() != 0: raise SystemExit("à lancer en administrateur (pkexec)")
    if not re.fullmatch(r"[0-9a-f]{7,40}", sha): raise SystemExit("version inconnue : %s" % sha)
    vrai = tete("main" if canal in ("stable", "main") else "beta")
    if not vrai.startswith(sha): log("Demandé : %s ; la branche en est à %s, c'est elle qui est installée" % (sha[:7], vrai[:7]))
    sha = vrai
    log("=== Mise à jour vers %s (%s) ===" % (sha[:7], canal))
    if avec_instantane: instantane()
    log("Téléchargement…"); src = telecharger(sha)
    copier_overlay(src)
    precompiler()
    if not os.environ.get("XIII_MAJ_TEST"): paquets(src); scripts(src)      # test ZZ : fichiers seulement
    completer_comptes(src); finaliser(sha, canal, src)
    if avec_debian: debian()
    shutil.rmtree(os.path.join(CACHE, "src"), ignore_errors=True)

def main():
    a = sys.argv[1:]
    if a and a[0] == "appliquer":       # xiii-maj-systeme appliquer <canal> <sha> [--sans-instantane]
        if a[2] == "-": debian(); return             # Debian seulement (OS XIII déjà à jour)
        appliquer(a[1], a[2], "--sans-instantane" not in a, "--avec-debian" in a)
    elif a and a[0] == "verifier":
        print(json.dumps(verifier(a[1] if len(a) > 1 else None), ensure_ascii=False, indent=1))
    else:
        print("usage : xiii-maj-systeme verifier [stable|beta] | appliquer <canal> <commit>")

if __name__ == "__main__":
    main()
