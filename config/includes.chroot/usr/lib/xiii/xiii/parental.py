# OS XIII — contrôle parental (comme Contrôle parental de macOS / Microsoft Family) pour les comptes enfants :
#   horaires autorisés (semaine / week-end), temps d'écran maximum par jour, filtrage web (sites pour adultes, recherche sûre),
#   rapport d'activité. Réglé par un administrateur dans Paramètres › Comptes › Contrôle parental.
# Fichiers : /etc/xiii/parental.json (réglages, modifiables seulement par l'administrateur),
#            /var/lib/xiii/parental/usage.json (temps passé par jour, lisible par tous pour le rapport).
# Application : xiii-parental (service système, toutes les 30 s), connexion refusée hors horaires (PAM, parental-connexion).
# Application développée par Matthieu Lamotte.
import os, sys, json, time, datetime, subprocess, pwd

CONF = "/etc/xiii/parental.json"
USAGE = "/var/lib/xiii/parental/usage.json"
DNS_FAMILLE = ["185.228.168.168", "185.228.169.168"]      # CleanBrowsing « Family » : sites adultes bloqués, recherche sûre imposée
DOH = ["1.1.1.1", "1.0.0.1", "8.8.8.8", "8.8.4.4", "9.9.9.9", "149.112.112.112", "94.140.14.14", "94.140.15.15", "208.67.222.222", "208.67.220.220"]
DNS_FAMILLE6 = "2a0d:2a00:1::"
DOH6 = ["2606:4700:4700::1111", "2606:4700:4700::1001", "2001:4860:4860::8888", "2001:4860:4860::8844", "2620:fe::fe", "2620:fe::9", "2a10:50c0::ad1:ff", "2a10:50c0::ad2:ff", "2620:119:35::35", "2620:119:53::53"]
DEFAUT = {"on": True, "horaires": {"semaine": ["07:00", "20:30"], "weekend": ["08:00", "21:30"]}, "limite": 120, "web": True}
AVERTIR = 300          # secondes de préavis avant la fermeture de session


def charger(conf=CONF):
    try: return json.load(open(conf))
    except Exception: return {}


def regles(u, conf=CONF):
    c = charger(conf).get(u)
    if not c or not c.get("on", True): return None
    d = json.loads(json.dumps(DEFAUT)); d.update(c); return d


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


def service():
    os.makedirs(os.path.dirname(USAGE), exist_ok=True)
    avertis = {}; sig = None
    while True:
        try:
            s = json.dumps(charger())
            if s != sig: sig = s; filtrage()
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
    if reglages is None: c.pop(u, None)
    else:
        r = json.loads(reglages); d = dict(DEFAUT); d.update({k: r[k] for k in ("on", "horaires", "limite", "web") if k in r}); c[u] = d
    os.makedirs(os.path.dirname(CONF), exist_ok=True)
    json.dump(c, open(CONF + ".tmp", "w"), indent=1); os.replace(CONF + ".tmp", CONF); os.chmod(CONF, 0o644)
    filtrage()


def main():
    a = sys.argv[1:]
    if a[:1] == ["--service"]: return service()
    if a[:1] == ["--regler"] and len(a) == 3: return ecrire(a[1], None if a[2] == "aucun" else a[2])
    if a[:1] == ["--verifier"]:              # PAM (account) : 0 = connexion permise ; sinon le message s'affiche à l'écran de connexion
        u = os.environ.get("PAM_USER") or (a[1] if len(a) > 1 else "")
        ok, raison = autorise(u)
        if not ok: print(raison); sys.exit(1)
        return
    print("xiii-parental --service | --regler COMPTE JSON|aucun | --verifier [COMPTE]")
