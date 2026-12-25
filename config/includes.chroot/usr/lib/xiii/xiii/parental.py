# OS XIII — contrôle parental (comme Contrôle parental de macOS / Microsoft Family) pour les comptes enfants :
#   horaires autorisés (semaine / week-end), temps d'écran maximum par jour, filtrage web (sites pour adultes, recherche sûre),
#   applications bloquées, installations soumises à l'accord d'un parent, rapport d'activité. Réglé par un administrateur dans Paramètres › Comptes › Contrôle parental.
# Fichiers : /etc/xiii/parental.json (réglages, modifiables seulement par l'administrateur),
#            /var/lib/xiii/parental/usage.json (temps passé par jour, lisible par tous pour le rapport).
# Application : xiii-parental (service système, toutes les 30 s), connexion refusée hors horaires (PAM, parental-connexion).
# Application développée par Matthieu Lamotte.
import os, re, sys, json, stat, time, datetime, subprocess, pwd

CONF = "/etc/xiii/parental.json"
USAGE = "/var/lib/xiii/parental/usage.json"
DNS_FAMILLE = ["185.228.168.168", "185.228.169.168"]      # CleanBrowsing « Family » : sites adultes bloqués, recherche sûre imposée
DOH = ["1.1.1.1", "1.0.0.1", "8.8.8.8", "8.8.4.4", "9.9.9.9", "149.112.112.112", "94.140.14.14", "94.140.15.15", "208.67.222.222", "208.67.220.220"]
DNS_FAMILLE6 = "2a0d:2a00:1::"
DOH6 = ["2606:4700:4700::1111", "2606:4700:4700::1001", "2001:4860:4860::8888", "2001:4860:4860::8844", "2620:fe::fe", "2620:fe::9", "2a10:50c0::ad1:ff", "2a10:50c0::ad2:ff", "2620:119:35::35", "2620:119:53::53"]
DEFAUT = {"on": True, "horaires": {"semaine": ["07:00", "20:30"], "weekend": ["08:00", "21:30"]}, "limite": 120, "web": True, "bloquees": [], "accord": True}
AVERTIR = 300          # secondes de préavis avant la fermeture de session


def charger(conf=CONF):
    try: return json.load(open(conf))
    except Exception: return {}


def regles(u, conf=CONF):
    c = charger(conf).get(u)
    if not c or not c.get("on", True): return None
    d = json.loads(json.dumps(DEFAUT)); d["accord"] = False; d.update(c); return d          # compte réglé avant cette nouveauté : rien ne change pour lui


def usage(jour=None, fichier=USAGE):
    try: return json.load(open(fichier)).get((jour or datetime.date.today()).isoformat(), {})
    except Exception: return {}


def minutes(hhmm):
    h, m = hhmm.split(":"); return int(h) * 60 + int(m)


def plage(r, n):
    return r["horaires"]["weekend" if n.weekday() >= 5 else "semaine"]


def autorise(u, n=None, conf=CONF, fichier=USAGE):
    """(True, "") ou (False, raison) : le compte enfant u peut-il être utilisé maintenant ?"""
    r = regles(u, conf)
    if not r: return True, ""
    n = n or datetime.datetime.now()
    d, f = plage(r, n); x = n.hour * 60 + n.minute
    if not (minutes(d) <= x < minutes(f)): return False, "Hors des horaires autorisés (%s – %s)" % (d, f)
    if r.get("limite") and usage(n.date(), fichier).get(u, 0) >= r["limite"] * 60:
        return False, "Temps d'écran du jour écoulé (%s)" % duree(r["limite"] * 60)
    return True, ""


def restant(u, n=None, conf=CONF, fichier=USAGE):
    """Secondes avant la fin autorisée (horaires ou limite), ou None sans contrôle."""
    r = regles(u, conf)
    if not r: return None
    n = n or datetime.datetime.now(); _d, f = plage(r, n)
    s = (minutes(f) - (n.hour * 60 + n.minute)) * 60 - n.second
    if r.get("limite"): s = min(s, r["limite"] * 60 - usage(n.date(), fichier).get(u, 0))
    return s


def duree(s):
    s = int(max(0, s)); h, m = s // 3600, s // 60 % 60
    return "%d h %02d" % (h, m) if h else "%d min" % m


# ------------------------------------------------------------------ service (root)
def actifs():
    """Comptes avec une session graphique active."""
    L = set()
    try:
        for l in subprocess.run(["loginctl", "list-sessions", "--no-legend"], capture_output=True, text=True, timeout=10).stdout.splitlines():
            p = l.split()
            if len(p) >= 3:
                st = subprocess.run(["loginctl", "show-session", p[0], "-p", "Active", "-p", "Type", "--value"], capture_output=True, text=True, timeout=5).stdout.split()
                if st[:1] == ["yes"]: L.add(p[2])
    except Exception: pass
    return L


def notifier(u, titre, texte, urgent=False):
    try:
        uid = pwd.getpwnam(u).pw_uid
        subprocess.run(["runuser", "-u", u, "--", "env", "DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/%d/bus" % uid, "notify-send", "-a", "Contrôle parental",
                        "-i", "shield", "-u", "critical" if urgent else "normal", titre, texte], timeout=10, capture_output=True)
    except Exception: pass


def filtrage(conf=CONF):
    """Règles réseau : le DNS des comptes enfants passe par un résolveur familial ; DNS chiffré (DoH / DoT) bloqué pour eux."""
    sh = lambda *a: subprocess.run(list(a), capture_output=True)
    enfants = []
    for u, c in charger(conf).items():
        if not c.get("on", True) or not c.get("web", True): continue
        try: enfants.append(str(pwd.getpwnam(u).pw_uid))
        except KeyError: continue
    # les box françaises donnent aussi un DNS en IPv6 : sans les mêmes règles de ce côté, le filtre se contournait tout seul
    for ipt, dns, doh in (("iptables", DNS_FAMILLE[0] + ":53", DOH), ("ip6tables", "[%s]:53" % DNS_FAMILLE6, DOH6)):
        for t in ("nat", "filter"):
            sh(ipt, "-t", t, "-N", "XIII_PARENTAL"); sh(ipt, "-t", t, "-F", "XIII_PARENTAL")
            if sh(ipt, "-t", t, "-C", "OUTPUT", "-j", "XIII_PARENTAL").returncode: sh(ipt, "-t", t, "-I", "OUTPUT", "-j", "XIII_PARENTAL")
        for uid in enfants:
            for p in ("udp", "tcp"):
                sh(ipt, "-t", "nat", "-A", "XIII_PARENTAL", "-m", "owner", "--uid-owner", uid, "-p", p, "--dport", "53", "-j", "DNAT", "--to-destination", dns)
            sh(ipt, "-A", "XIII_PARENTAL", "-m", "owner", "--uid-owner", uid, "-p", "tcp", "--dport", "853", "-j", "REJECT")
            for ip in doh:
                for p in ("tcp", "udp"): sh(ipt, "-A", "XIII_PARENTAL", "-m", "owner", "--uid-owner", uid, "-d", ip, "-p", p, "--dport", "443", "-j", "REJECT")        # udp : le même service en HTTP/3


# ------------------------------------------------------------------ applications bloquées (root)
DOSSIERS_APPS = ("/usr/local/share/applications", "/usr/share/applications", "/var/lib/flatpak/exports/share/applications")
PERMIS = ("/usr/bin/", "/usr/sbin/", "/usr/lib/", "/usr/libexec/", "/usr/games/", "/usr/local/bin/", "/usr/local/games/", "/usr/share/", "/opt/")
# jamais bloqués : l'ordinateur entier, ou des dizaines d'autres applis, en dépendent
COMMUNS = re.compile(r"^(?:env|sh|bash|dash|zsh|python[\d.]*|perl|ruby|node|java|gjs(?:-console)?|flatpak|xdg-open|gio|gtk-launch|pkexec|sudo|systemctl|wine[\w.-]*|busybox|labwc|foot|xiii-(?:ctl|shell|session|verrou|parametres|parental))$")
APPLIQUE = "/var/lib/xiii/parental/bloques.json"


def cible(ident, dossiers=DOSSIERS_APPS, permis=PERMIS, flatpaks="/var/lib/flatpak/app"):
    """Fichier (ou dossier Flatpak) à fermer pour empêcher cette appli de s'ouvrir ; None si on ne peut pas la bloquer sans en casser d'autres."""
    if not re.fullmatch(r"[\w.-]+\.desktop", ident): return None
    f = next((os.path.join(d, ident) for d in dossiers if os.path.exists(os.path.join(d, ident))), None)
    if not f: return None
    import shlex, shutil
    try: L = shlex.split(re.search(r"(?m)^Exec=(.*)$", open(f, encoding="utf-8", errors="replace").read()).group(1))
    except (AttributeError, OSError, ValueError): return None
    while L and (os.path.basename(L[0]) == "env" or re.match(r"[A-Za-z_]\w*=", L[0])): L = L[1:]
    if not L: return None
    if os.path.basename(L[0]) == "flatpak":
        i = next((x for x in L[2:] if re.fullmatch(r"[A-Za-z_][\w-]*(?:\.[\w-]+){2,}", x)), None); d = os.path.join(flatpaks, i or "")
        return d if i and os.path.isdir(d) else None
    p = L[0] if L[0].startswith("/") else shutil.which(L[0], path="/usr/local/bin:/usr/bin:/usr/games:/usr/local/games")
    r = os.path.realpath(p) if p else ""
    return r if os.path.isfile(r) and r.startswith(permis) and not COMMUNS.match(os.path.basename(r)) and not COMMUNS.match(os.path.basename(p)) else None


def bloquer(conf=CONF, etat=APPLIQUE):
    """Ferme les applis choisies à chaque compte enfant (droits par personne, ACL) et rouvre celles qui ne le sont plus. À refaire après une mise à jour : le fichier est remplacé."""
    sh = lambda *a: subprocess.run(["setfacl", *a], capture_output=True)
    veut = set()
    for u, c in charger(conf).items():
        if not c.get("on", True): continue
        try: uid = str(pwd.getpwnam(u).pw_uid)
        except KeyError: continue
        veut |= {(uid, x) for x in map(cible, c.get("bloquees") or []) if x}
    try: avant = {tuple(x) for x in json.load(open(etat))}
    except Exception: avant = set()
    for uid, f in avant - veut: sh("-x", "u:" + uid, "--", f)
    for uid, f in veut: sh("-m", "u:%s:---" % uid, "--", f)
    if veut != avant:
        os.makedirs(os.path.dirname(etat), exist_ok=True); json.dump(sorted(veut), open(etat + ".tmp", "w")); os.replace(etat + ".tmp", etat)
    return veut


def installations(conf=CONF):
    """Flatpak installe d'ordinaire sans mot de passe dans le dossier de chacun : malcontent le lui interdit pour les comptes soumis à accord."""
    import shutil
    if not shutil.which("malcontent-client"): return False
    for u in charger(conf):
        r = regles(u, conf); non = bool(r and r.get("accord"))
        subprocess.run(["malcontent-client", "set-app-filter", "--no-interactive", "--%s-user-installation" % ("disallow" if non else "allow"), "--%s-system-installation" % ("disallow" if non else "allow"), u], capture_output=True, timeout=20)
    return True


# ------------------------------------------------------------------ demandes d'installation
DEMANDES = "/var/lib/xiii/parental/demandes"          # chacun peut y déposer, personne ne peut toucher au fichier d'un autre (droits 1777)
SOURCES = {"flatpak": r"[A-Za-z_][\w-]*(?:\.[\w-]+){2,}", "apt": r"[a-z0-9][a-z0-9+.-]+(?: [a-z0-9][a-z0-9+.-]+)*"}


def moi(): return pwd.getpwuid(os.getuid()).pw_name


def bloquees(u=None, conf=CONF):
    r = regles(u or moi(), conf); return set(r.get("bloquees") or []) if r else set()


def soumis(u=None, conf=CONF):
    r = regles(u or moi(), conf); return bool(r and r.get("accord"))


def demander(source, nom, dossier=DEMANDES):
    """Compte enfant : dépose une demande. Renvoie le texte à lui montrer."""
    t, _, v = source.partition(":")
    if t not in SOURCES or not re.fullmatch(SOURCES[t], v): return "Demande à un parent d'installer « %s » avec son compte." % nom
    if any(d["source"] == source and d["compte"] == moi() for d in demandes(dossier)): return "« %s » : la demande est déjà faite. Un parent doit répondre." % nom
    import secrets
    f = os.path.join(dossier, "%d-%s.json" % (os.getuid(), secrets.token_hex(6)))
    try:
        with os.fdopen(os.open(f, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o644), "w") as o: json.dump({"source": source, "nom": nom[:80]}, o, ensure_ascii=False)
    except OSError: return "La demande n'a pas pu partir. Parles-en à un parent."
    return "Demande envoyée. « %s » s'installera quand un parent aura accepté." % nom


def _demande(f):
    """Lit une demande sans faire confiance à son contenu : le compte est celui à qui appartient le fichier."""
    with os.fdopen(os.open(f, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)) as o:
        s = os.fstat(o.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_size > 2000 or s.st_nlink != 1: raise ValueError("fichier inattendu")
        d = json.load(o)
    t, _, v = str(d["source"]).partition(":")
    if t not in SOURCES or not re.fullmatch(SOURCES[t], v): raise ValueError("source inconnue")
    return {"fichier": os.path.basename(f), "source": d["source"], "nom": re.sub(r"[\x00-\x1f<>]", " ", str(d.get("nom") or v))[:80], "compte": pwd.getpwuid(s.st_uid).pw_name, "t": s.st_mtime}


def demandes(dossier=DEMANDES):
    L = []
    try: N = sorted(os.listdir(dossier))
    except OSError: return L
    for n in N[:200]:
        try: L.append(_demande(os.path.join(dossier, n)))
        except (OSError, ValueError, KeyError, TypeError): pass
    return L


def repondre(nom, source, oui, dossier=DEMANDES):
    """« source » est ce que le parent a lu à l'écran : si l'enfant a changé sa demande entre-temps, rien n'est installé.
    Administrateur : installe pour tout l'ordinateur, ou refuse, puis prévient l'enfant. 0 si c'est fait."""
    if not re.fullmatch(r"\d+-[0-9a-f]{12}\.json", nom): return 2
    f = os.path.join(dossier, nom)
    try: d = _demande(f)
    except (OSError, ValueError, KeyError, TypeError): return 2
    if d["source"] != source: return 2
    if oui:
        t, _, v = d["source"].partition(":"); env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")
        if t == "flatpak":
            subprocess.run(["flatpak", "remote-add", "--system", "--if-not-exists", "flathub", "https://dl.flathub.org/repo/flathub.flatpakrepo"], capture_output=True)
            r = subprocess.run(["flatpak", "install", "--system", "-y", "--noninteractive", "flathub", v])
        else: subprocess.run(["apt-get", "update", "-qq"], env=env); r = subprocess.run(["apt-get", "install", "-y", "--"] + v.split(), env=env)
        if r.returncode: return 1
    os.remove(f); notifier(d["compte"], "« %s » est installé" % d["nom"] if oui else "« %s » : demande refusée" % d["nom"], "Tu le trouveras dans le menu Démarrer." if oui else "Parles-en avec un parent.")
    return 0


def prevenir(vues, dossier=DEMANDES):
    """Service : signale les nouvelles demandes aux administrateurs connectés."""
    import grp
    try: admins = set(grp.getgrnam("sudo").gr_mem) & actifs()
    except KeyError: return
    for d in demandes(dossier) if admins else ():
        if d["fichier"] in vues or not soumis(d["compte"]): continue
        vues.add(d["fichier"])
        for a in admins: notifier(a, "%s voudrait installer « %s »" % (d["compte"], d["nom"]), "Répondez dans Paramètres › Comptes › Contrôle parental.")


def service():
    os.makedirs(DEMANDES, exist_ok=True); os.chmod(DEMANDES, 0o1777); vues = set(); tour = 0
    os.makedirs(os.path.dirname(USAGE), exist_ok=True)
    avertis = {}; sig = None
    while True:
        try:
            s = json.dumps(charger())
            if s != sig: sig = s; filtrage(); installations(); tour = 0
            if tour % 20 == 0: bloquer()          # toutes les dix minutes : une mise à jour a pu remplacer un programme
            tour += 1; prevenir(vues)
            n = datetime.datetime.now(); j = n.date().isoformat()
            try: U = json.load(open(USAGE))
            except Exception: U = {}
            U = {k: v for k, v in U.items() if k >= (n.date() - datetime.timedelta(days=30)).isoformat()}
            for u in actifs():
                if not regles(u): continue
                U.setdefault(j, {}); U[j][u] = U[j].get(u, 0) + 30
                json.dump(U, open(USAGE + ".tmp", "w")); os.replace(USAGE + ".tmp", USAGE); os.chmod(USAGE, 0o644)
                rs = restant(u, n)
                if rs is None: continue
                if rs <= 0 and avertis.get(u, 0) and time.time() - avertis[u] >= AVERTIR - 30:
                    notifier(u, "Session terminée", "C'est l'heure d'arrêter. À demain !", True); time.sleep(5)
                    subprocess.run(["loginctl", "terminate-user", u], capture_output=True); avertis.pop(u, None)
                elif rs <= AVERTIR and not avertis.get(u):
                    avertis[u] = time.time(); notifier(u, "Plus que %s" % duree(max(rs, 60)), "Pense à enregistrer ton travail : la session va se fermer.", True)
                elif rs > AVERTIR: avertis.pop(u, None)
        except Exception as e:
            print("contrôle parental :", e, file=sys.stderr)
        time.sleep(30)


def ecrire(u, reglages):
    """Appelé en administrateur (pkexec xiii-parental --regler COMPTE JSON|aucun)."""
    pwd.getpwnam(u)
    c = charger()
    if reglages is None:
        if u in c: c[u] = dict(c[u], on=False)          # d'abord tout rouvrir, puis oublier le compte
        ecrire_conf(c); installations(); c.pop(u, None)
    else:
        r = json.loads(reglages); d = dict(DEFAUT); d.update({k: r[k] for k in ("on", "horaires", "limite", "web", "bloquees", "accord") if k in r}); c[u] = d
    ecrire_conf(c); filtrage(); installations(); bloquer()


def ecrire_conf(c):
    os.makedirs(os.path.dirname(CONF), exist_ok=True)
    json.dump(c, open(CONF + ".tmp", "w"), indent=1); os.replace(CONF + ".tmp", CONF); os.chmod(CONF, 0o644)


def main():
    a = sys.argv[1:]
    if a[:1] == ["--service"]: return service()
    if a[:1] == ["--regler"] and len(a) == 3: return ecrire(a[1], None if a[2] == "aucun" else a[2])
    if a[:1] in (["--accorder"], ["--refuser"]) and len(a) == 3: sys.exit(repondre(a[1], a[2], a[0] == "--accorder"))
    if a[:1] == ["--verifier"]:              # PAM (account) : 0 = connexion permise ; sinon le message s'affiche à l'écran de connexion
        u = os.environ.get("PAM_USER") or (a[1] if len(a) > 1 else "")
        ok, raison = autorise(u)
        if not ok: print(raison); sys.exit(1)
        return
    print("xiii-parental --service | --regler COMPTE JSON|aucun | --accorder DEMANDE SOURCE | --refuser DEMANDE SOURCE | --verifier [COMPTE]")
