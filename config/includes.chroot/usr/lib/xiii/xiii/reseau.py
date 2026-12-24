# OS XIII — Réseau XIII : chaque interface réglée séparément (Wi-Fi, câble, adaptateur USB, 4G), sortie Internet au choix,
# profils par lieu, test de la régie, recherche des appareils du réseau, XIII Duo (deux liens ensemble : répartition ou secours).
# Tout passe par NetworkManager (nmcli) ; XIII Duo par le service système xiii-duo.
# Application développée par Matthieu Lamotte.
import os, re, json, subprocess, ipaddress, socket, threading, time, glob
from . import config

PROFILS = os.path.expanduser("~/.config/xiii/reseau-profils.json")
DUO = "/etc/xiii/duo.json"
DEMO = bool(os.environ.get("XIII_DEMO"))


def nm(*a, t=15):
    try:
        r = subprocess.run(["nmcli"] + list(a), capture_output=True, text=True, timeout=t)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, "", str(e)
    return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()


def champs(l):
    return [x.replace("\\:", ":") for x in re.split(r"(?<!\\):", l)]


def lire(f, d=""):
    try: return open(f).read().strip()
    except OSError: return d


# ===================================================================== interfaces
def nature(dev, typ):
    """wifi | ethernet | usb | gsm | autre — un adaptateur Ethernet USB ou un téléphone en partage USB est « usb »."""
    if typ == "wifi": return "wifi"
    if typ in ("gsm", "cdma", "modem"): return "gsm"
    if typ == "ethernet":
        chemin = os.path.realpath("/sys/class/net/%s/device" % dev)
        return "usb" if "/usb" in chemin else "ethernet"
    return "autre"


NOMS = {"wifi": "Wi-Fi", "ethernet": "Câble (RJ45)", "usb": "Adaptateur USB / partage de téléphone", "gsm": "4G / 5G", "autre": "Autre"}
ICONES = {"wifi": "wifi", "ethernet": "ethernet-port", "usb": "usb", "gsm": "signal", "autre": "network"}


def interfaces():
    if DEMO:
        return [dict(dev="wlan0", type="wifi", nature="wifi", etat="connecté", connexion="Studio-XIII", uuid="d1", mode="auto", ip="192.168.1.42/24",
                     passerelle="192.168.1.1", dns="192.168.1.1", mac="3c:a9:f4:12:8b:7e", debit="433 Mb/s", internet=True, jamais_defaut=False, metrique=600),
                dict(dev="enp3s0", type="ethernet", nature="ethernet", etat="connecté", connexion="Régie ATEM", uuid="d2", mode="manual", ip="192.168.10.50/24",
                     passerelle="", dns="", mac="54:ee:75:08:aa:10", debit="1000 Mb/s", internet=False, jamais_defaut=True, metrique=100),
                dict(dev="enx00e04c", type="ethernet", nature="usb", etat="débranché", connexion="", uuid="", mode="", ip="", passerelle="", dns="",
                     mac="00:e0:4c:68:01:22", debit="", internet=False, jamais_defaut=False, metrique=0)]
    L = []
    _, o, _ = nm("-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device")
    defaut = route_defaut()
    for l in o.splitlines():
        f = champs(l)
        if len(f) < 4 or f[1] not in ("wifi", "ethernet", "gsm", "cdma", "modem"): continue
        dev = f[0]; info = {}
        for li in nm("-t", "device", "show", dev)[1].splitlines():
            k, _, v = li.partition(":"); info.setdefault(k, v)
        uuid = info.get("GENERAL.CON-UUID", "")
        conf = connexion(uuid) if uuid else {}
        debit = ""
        if f[1] == "ethernet":
            s = lire("/sys/class/net/%s/speed" % dev)
            if s.isdigit() and int(s) > 0: debit = "%s Mb/s" % s
        elif f[1] == "wifi":
            for li in nm("-t", "-f", "ACTIVE,RATE", "dev", "wifi", "list", "ifname", dev)[1].splitlines():
                if li.startswith(("oui:", "yes:")): debit = li.split(":", 1)[1]
        L.append(dict(dev=dev, type=f[1], nature=nature(dev, f[1]),
                      etat={"connected": "connecté", "disconnected": "déconnecté", "unavailable": "débranché", "connecting": "connexion…"}.get(f[2].split(" ")[0], f[2]),
                      connexion=f[3] if f[3] != "--" else "", uuid=uuid, mode=conf.get("ipv4.method", ""), ip=info.get("IP4.ADDRESS[1]", ""),
                      passerelle=info.get("IP4.GATEWAY", "") if info.get("IP4.GATEWAY", "") != "--" else "", dns=info.get("IP4.DNS[1]", ""),
                      mac=info.get("GENERAL.HWADDR", ""), debit=debit, internet=defaut == dev,
                      jamais_defaut=conf.get("ipv4.never-default") == "yes", metrique=int(conf.get("ipv4.route-metric", "-1") or -1)))
    return L


def connexion(uuid):
    _, o, _ = nm("-t", "-f", "ipv4.method,ipv4.addresses,ipv4.gateway,ipv4.dns,ipv4.never-default,ipv4.route-metric,connection.id,connection.interface-name", "connection", "show", uuid)
    d = {}
    for l in o.splitlines():
        k, _, v = l.partition(":"); d[k] = v
    return d


def route_defaut():
    try: o = subprocess.run(["ip", "-4", "route", "show", "default"], capture_output=True, text=True).stdout
    except OSError: return None
    best = None
    for l in o.splitlines():
        m = re.search(r"dev (\S+)", l); me = re.search(r"metric (\d+)", l)
        if m:
            v = int(me.group(1)) if me else 0
            if best is None or v < best[0]: best = (v, m.group(1))
        if "nexthop" in l: return "duo"
    return best[1] if best else None


def connexion_pour(dev, nat):
    """UUID du profil de l'interface (en crée un pour un câble ou un adaptateur qui n'en a pas)."""
    for i in interfaces():
        if i["dev"] == dev and i["uuid"]: return i["uuid"]
    _, o, _ = nm("-t", "-f", "UUID,DEVICE,TYPE,NAME", "connection", "show")
    for l in o.splitlines():
        f = champs(l)
        if len(f) >= 4 and connexion(f[0]).get("connection.interface-name") == dev: return f[0]
    if nat in ("ethernet", "usb"):
        nom = "XIII %s" % dev
        c, o, e = nm("connection", "add", "type", "ethernet", "ifname", dev, "con-name", nom)
        if c == 0:
            return nm("-t", "-f", "connection.uuid", "connection", "show", nom)[1].split(":")[-1]
    raise RuntimeError("aucun profil pour %s (connectez-vous d'abord au réseau)" % dev)


def appliquer_ip(dev, nat, mode, adresse="", passerelle="", dns="", internet=True):
    """mode « auto » (DHCP) ou « manual » (IP fixe) ; internet=False : jamais de route par défaut sur cette interface (réseau régie)."""
    if DEMO: return True, "démo"
    uuid = connexion_pour(dev, nat)
    a = ["connection", "modify", uuid]
    if mode == "manual":
        adr = adresse.strip()
        if "/" not in adr: adr += "/24"
        ipaddress.ip_interface(adr)  # contrôle
        a += ["ipv4.method", "manual", "ipv4.addresses", adr, "ipv4.gateway", passerelle.strip() if (passerelle.strip() and internet) else "",
              "ipv4.dns", ",".join(x.strip() for x in re.split(r"[ ,;]+", dns) if x.strip())]
        if passerelle.strip(): ipaddress.ip_address(passerelle.strip())
    else:
        a += ["ipv4.method", "auto", "ipv4.addresses", "", "ipv4.gateway", "", "ipv4.dns", ""]
    a += ["ipv4.never-default", "no" if internet else "yes", "ipv4.ignore-auto-dns", "no" if internet else "yes"]
    c, o, e = nm(*a)
    if c != 0: return False, e or o
    c, o, e = nm("connection", "up", uuid, "ifname", dev, t=40)
    return c == 0, (e or o)


def sortie_internet(dev_choisi):
    """Donne la priorité Internet à une interface (métrique basse) ; les autres gardent leur rôle. None = automatique."""
    if DEMO: return True, ""
    for i in interfaces():
        if not i["uuid"]: continue
        m = "-1" if dev_choisi is None else ("50" if i["dev"] == dev_choisi else str(700 + {"ethernet": 0, "usb": 50, "wifi": 100, "gsm": 200}.get(i["nature"], 300)))
        nm("connection", "modify", i["uuid"], "ipv4.route-metric", m, "ipv6.route-metric", m)
        if i["etat"] == "connecté": nm("device", "reapply", i["dev"], t=20)
    return True, ""


# ===================================================================== diagnostics
def ping(cible, dev=None, n=3):
    a = ["ping", "-n", "-c", str(n), "-W", "1"] + (["-I", dev] if dev else []) + [cible]
    o = subprocess.run(a, capture_output=True, text=True, timeout=n * 2 + 4).stdout
    m = re.search(r"(\d+)% packet loss", o); r = re.search(r"= [\d.]+/([\d.]+)/", o)
    perte = int(m.group(1)) if m else 100
    return perte < 100, ("%s ms" % r.group(1) if r else "—"), perte


def appareils(dev):
    """Appareils répondant sur le sous-réseau de l'interface : [(ip, mac, nom)]."""
    i = next((x for x in interfaces() if x["dev"] == dev and x["ip"]), None)
    if not i: return []
    reseau = ipaddress.ip_interface(i["ip"]).network
    if reseau.num_addresses > 1024: reseau = ipaddress.ip_network(str(ipaddress.ip_interface(i["ip"]).ip) + "/24", strict=False)
    hotes = [str(h) for h in reseau.hosts()]
    def p(h):
        subprocess.run(["ping", "-n", "-c", "1", "-W", "1", "-I", dev, h], capture_output=True)
    th = []
    for h in hotes:
        t = threading.Thread(target=p, args=(h,), daemon=True); t.start(); th.append(t)
        if len(th) >= 64:
            for x in th: x.join()
            th = []
    for x in th: x.join()
    L = []
    for l in subprocess.run(["ip", "-4", "neigh", "show", "dev", dev], capture_output=True, text=True).stdout.splitlines():
        f = l.split()
        if len(f) >= 3 and "lladdr" in f and f[-1] in ("REACHABLE", "STALE", "DELAY", "PERMANENT"):
            ip = f[0]; mac = f[f.index("lladdr") + 1]
            try: nom = socket.gethostbyaddr(ip)[0]
            except OSError: nom = ""
            L.append((ip, mac, nom))
    mon = str(ipaddress.ip_interface(i["ip"]).ip)
    return sorted([x for x in L if x[0] != mon], key=lambda x: ipaddress.ip_address(x[0]))


def trafic():
    """{dev: (octets reçus, octets envoyés)}"""
    d = {}
    for l in open("/proc/net/dev").read().splitlines()[2:]:
        n, _, r = l.partition(":"); f = r.split()
        if len(f) >= 9: d[n.strip()] = (int(f[0]), int(f[8]))
    return d


# ===================================================================== profils par lieu
def profils():
    try: return json.load(open(PROFILS))
    except Exception: return []


def sauver_profils(L):
    os.makedirs(os.path.dirname(PROFILS), exist_ok=True); config.ecrire_json(PROFILS, L, ensure_ascii=False, indent=1)


def capturer(nom, wifi_associe=""):
    """Profil = réglages IP de chaque interface connectée + sortie Internet + Wi-Fi qui l'active automatiquement."""
    its = []
    for i in interfaces():
        if not i["uuid"]: continue
        c = connexion(i["uuid"])
        its.append({"dev": i["dev"], "nature": i["nature"], "mode": c.get("ipv4.method", "auto"), "adresse": c.get("ipv4.addresses", ""),
                    "passerelle": c.get("ipv4.gateway", "") if c.get("ipv4.gateway", "") != "--" else "", "dns": c.get("ipv4.dns", ""),
                    "internet": c.get("ipv4.never-default") != "yes", "connexion": i["connexion"]})
    sortie = route_defaut()
    return {"nom": nom, "wifi": wifi_associe, "interfaces": its, "sortie": sortie if sortie not in (None, "duo") else None, "cree": time.strftime("%Y-%m-%d %H:%M")}


def appliquer_profil(p):
    erreurs = []
    devs = {i["dev"]: i for i in interfaces()}
    for it in p.get("interfaces", []):
        dev = it["dev"] if it["dev"] in devs else next((d for d, i in devs.items() if i["nature"] == it["nature"]), None)
        if not dev: erreurs.append("%s absente" % it["dev"]); continue
        try:
            ok, m = appliquer_ip(dev, it["nature"], it["mode"] if it["mode"] in ("auto", "manual") else "auto", it.get("adresse", "").split(",")[0], it.get("passerelle", ""), it.get("dns", ""), it.get("internet", True))
            if not ok: erreurs.append("%s : %s" % (dev, m))
        except Exception as e:
            erreurs.append("%s : %s" % (dev, e))
    if p.get("sortie"): sortie_internet(p["sortie"])
    return not erreurs, "; ".join(erreurs)


def wifi_actuel():
    for l in nm("-t", "-f", "ACTIVE,SSID", "dev", "wifi")[1].splitlines():
        if l.startswith(("oui:", "yes:")): return l.split(":", 1)[1]
    return ""


# ===================================================================== XIII Duo
def duo():
    try: return json.load(open(DUO))
    except Exception: return {"mode": "arret", "prefere": "", "poids": {}}


def duo_etat():
    try: return json.load(open("/run/xiii-duo.json"))
    except Exception: return {}


def regler_duo(conf):
    if DEMO: return True
    r = subprocess.run(["pkexec", "/usr/local/bin/xiii-duo", "regler", json.dumps(conf)], capture_output=True, text=True)
    return r.returncode == 0


def surveiller():
    """Applique le profil dont le Wi-Fi associé vient d'être rejoint (lancé à l'ouverture de session)."""
    import fcntl
    try:      # une seule surveillance par session (le shell la lance ; l'ancien lancement à part s'efface)
        verrou = open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-reseau.lock"), "w")
        fcntl.flock(verrou, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return
    dernier = None
    p = subprocess.Popen(["nmcli", "monitor"], stdout=subprocess.PIPE, text=True)
    for _ in p.stdout:
        time.sleep(2)
        ssid = wifi_actuel()
        if not ssid or ssid == dernier: continue
        dernier = ssid
        for pr in profils():
            if pr.get("wifi") and pr["wifi"] == ssid and pr.get("auto", True):
                ok, m = appliquer_profil(pr)
                subprocess.run(["notify-send", "-a", "Réseau XIII", "-i", "network-wired", "Profil réseau « %s »" % pr["nom"],
                                "Appliqué automatiquement (Wi-Fi « %s »)" % ssid + ("" if ok else " — " + m)])
                break


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--surveiller": surveiller()


def test_debit(dev=None, octets=10_000_000):
    """Latence (ping) et débit descendant (téléchargement de test Cloudflare) par interface. → {latence_ms, debit_bits, erreur}"""
    import subprocess, re as _re
    r = {"latence_ms": None, "debit_bits": None, "erreur": ""}
    try:
        p = subprocess.run(["ping", "-c", "3", "-W", "2", "-q"] + (["-I", dev] if dev else []) + ["1.1.1.1"], capture_output=True, text=True, timeout=12).stdout
        m = _re.search(r"= [\d.]+/([\d.]+)/", p)
        if m: r["latence_ms"] = float(m.group(1))
    except Exception as e:
        r["erreur"] = str(e)
    try:
        o = subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", "15", "-w", "%{speed_download}"] + (["--interface", dev] if dev else []) +
                           ["https://speed.cloudflare.com/__down?bytes=%d" % octets], capture_output=True, text=True, timeout=20).stdout
        v = float(o.strip() or 0)
        if v > 0: r["debit_bits"] = v * 8
        elif not r["erreur"]: r["erreur"] = "pas de réponse"
    except Exception as e:
        r["erreur"] = r["erreur"] or str(e)
    return r


# ===================================================================== réseau de plateau : plusieurs adresses sur une prise, routes, services
def adresses(dev):
    """Toutes les adresses IPv4 de l'interface (la principale d'abord) : ["192.168.1.42/24", "192.168.10.50/24"]."""
    if DEMO: return ["192.168.1.42/24", "192.168.10.50/24"] if dev == "enp3s0" else ["192.168.1.42/24"]
    o = subprocess.run(["ip", "-4", "-o", "addr", "show", "dev", dev], capture_output=True, text=True).stdout
    return [l.split()[3] for l in o.splitlines() if len(l.split()) > 3]


def ajouter_adresse(dev, cidr, garder=True):
    """Une adresse de plus sur la même prise (même câble, autre réseau) : garder=True l'écrit dans le profil, sinon jusqu'au débranchement."""
    if "/" not in cidr: cidr += "/24"
    ipaddress.ip_interface(cidr)
    if DEMO: return True, ""
    if not garder:
        c, o, e = nm("device", "modify", dev, "+ipv4.addresses", cidr); return c == 0, e or o
    uuid = connexion_pour(dev, nature(dev, "ethernet"))
    c, o, e = nm("connection", "modify", uuid, "+ipv4.addresses", cidr)
    if c != 0: return False, e or o
    c, o, e = nm("device", "reapply", dev, t=20)
    return c == 0, e or o


def retirer_adresse(dev, cidr):
    """Retire l'adresse du profil (si elle y est) et de l'interface tout de suite."""
    if DEMO: return True, ""
    try:
        uuid = connexion_pour(dev, nature(dev, "ethernet"))
        if cidr in nm("-t", "-f", "ipv4.addresses", "connection", "show", uuid)[1]: nm("connection", "modify", uuid, "-ipv4.addresses", cidr)
    except RuntimeError: pass
    c, o, e = nm("device", "modify", dev, "-ipv4.addresses", cidr)
    return c == 0, e or o


def routes(dev):
    """Routes vers d'autres réseaux par une passerelle donnée : [("10.20.0.0/16", "192.168.1.254")]."""
    i = next((x for x in interfaces() if x["dev"] == dev), None)
    if not i or not i["uuid"]: return []
    v = nm("-t", "-f", "ipv4.routes", "connection", "show", i["uuid"])[1].partition(":")[2]
    L = []
    for r in v.split(","):
        f = r.replace("{", " ").replace("}", " ").replace("ip =", "").replace("nh =", "").replace("mt =", "").replace(";", " ").split()
        if len(f) >= 2: L.append((f[0], f[1]))
    return L


def ajouter_route(dev, reseau, passerelle):
    """Un réseau joignable par une autre passerelle que celle d'Internet (plusieurs passerelles, une par réseau)."""
    ipaddress.ip_network(reseau, strict=False); ipaddress.ip_address(passerelle)
    if DEMO: return True, ""
    uuid = connexion_pour(dev, nature(dev, "ethernet"))
    c, o, e = nm("connection", "modify", uuid, "+ipv4.routes", "%s %s" % (reseau, passerelle))
    if c == 0: c, o, e = nm("device", "reapply", dev, t=20)
    return c == 0, e or o


def retirer_route(dev, reseau, passerelle):
    if DEMO: return True, ""
    uuid = connexion_pour(dev, nature(dev, "ethernet"))
    c, o, e = nm("connection", "modify", uuid, "-ipv4.routes", "%s %s" % (reseau, passerelle))
    if c == 0: c, o, e = nm("device", "reapply", dev, t=20)
    return c == 0, e or o


def adresse_libre(dev, fin=240):
    """Propose une adresse libre du réseau de l'interface (finissant par .240 par défaut, comme un ATEM)."""
    a = adresses(dev)
    if not a: return ""
    net = ipaddress.ip_interface(a[0]).network
    for k in list(range(fin, 254)) + list(range(200, fin)):
        try: ip = str(net.network_address + k)
        except ValueError: continue
        if ipaddress.ip_address(ip) in net and subprocess.run(["ping", "-n", "-c", "1", "-W", "1", ip], capture_output=True).returncode != 0:
            return "%s/%d" % (ip, net.prefixlen)
    return ""


# ===================================================================== réseau autonome (ce PC distribue les adresses, sans box) et VLAN
RESERVES = "/etc/NetworkManager/dnsmasq-shared.d/xiii-plateau.conf"


def profil_autonome(dev): return "XIII plateau %s" % dev


def autonome(dev):
    """Adresse de ce PC s'il distribue les adresses sur cette prise, sinon ""."""
    if DEMO: return ""
    if ("%s:%s" % (profil_autonome(dev), dev)) not in nm("-t", "-f", "NAME,DEVICE", "connection", "show", "--active")[1].splitlines(): return ""
    return (adresses(dev) or [""])[0]


def demarrer_autonome(dev, cidr="192.168.10.1/24"):
    """DHCP, noms et passage vers Internet (s'il y en a) pour tout ce qui est branché sur dev. Refusé si une box le fait déjà : deux
    distributeurs d'adresses sur le même câble coupent tout le monde. Ne revient pas seul au démarrage, pour la même raison."""
    i = ipaddress.ip_interface(cidr if "/" in cidr else cidr + "/24")
    if i.network.num_addresses < 16 or i.ip in (i.network.network_address, i.network.broadcast_address): return False, "adresse de réseau trop petite ou invalide"
    if DEMO: return True, ""
    actuel = next((x for x in interfaces() if x["dev"] == dev), None)
    if actuel and actuel["mode"] == "auto" and actuel["passerelle"]: return False, "une box (%s) distribue déjà les adresses sur ce câble" % actuel["passerelle"]
    if any(ipaddress.ip_interface(a).network.overlaps(i.network) for x in interfaces() if x["dev"] != dev for a in adresses(x["dev"])): return False, "ce réseau existe déjà sur une autre prise de ce PC"
    nom = profil_autonome(dev); nm("connection", "delete", nom)
    c, o, e = nm("connection", "add", "type", "ethernet", "ifname", dev, "con-name", nom, "connection.autoconnect", "no", "ipv4.method", "shared", "ipv4.addresses", str(i), "ipv6.method", "disabled")
    if c == 0: c, o, e = nm("connection", "up", nom, t=40)
    if c != 0: nm("connection", "delete", nom)
    return c == 0, e or o


def arreter_autonome(dev):
    if DEMO: return True, ""
    c, o, e = nm("connection", "delete", profil_autonome(dev)); return c == 0, e or o


def reserves():
    """Adresses réservées : [(mac, ip, nom)]. L'appareil reçoit toujours la même."""
    return [tuple(l[10:].split(",")[:3]) for l in lire(RESERVES).splitlines() if l.startswith("dhcp-host=") and l.count(",") >= 2]


def reserver(L):
    """Écrit la liste des réservations (administrateur) ; elle est lue au prochain démarrage du réseau autonome."""
    X = []
    for mac, ip, nom in L:
        if not re.fullmatch(r"([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}", mac): return False, "adresse MAC invalide : %s" % mac
        X.append("dhcp-host=%s,%s,%s" % (mac.lower(), ipaddress.ip_address(ip), re.sub(r"[^A-Za-z0-9-]", "-", nom).strip("-")[:30] or "appareil"))
    if DEMO: return True, ""
    from . import systeme as S
    import shlex
    r = S.admin(["sh", "-c", "mkdir -p %s && printf '%%s\\n' %s > %s" % (os.path.dirname(RESERVES), " ".join(shlex.quote(x) for x in ["# OS XIII — Paramètres › Réseau de plateau"] + X), RESERVES)])
    return bool(r[0]), "" if r[0] else "annulé"


def vlans():
    """VLAN créés sur ce PC : [{uuid, nom, dev, parent, id, adresse, actif}]."""
    if DEMO: return [dict(uuid="v1", nom="Intercom", dev="enp3s0.20", parent="enp3s0", id=20, adresse="10.0.20.5/24", actif=True)]
    L = []
    for l in nm("-t", "-f", "UUID,TYPE,NAME,DEVICE", "connection", "show")[1].splitlines():
        f = champs(l)
        if len(f) < 4 or f[1] != "vlan": continue
        d = dict(x.partition(":")[::2] for x in nm("-t", "-f", "vlan.id,vlan.parent,connection.interface-name", "connection", "show", f[0])[1].splitlines()); dev = d.get("connection.interface-name", "")
        L.append(dict(uuid=f[0], nom=f[2], dev=dev, parent=d.get("vlan.parent", ""), id=int(d.get("vlan.id") or 0), adresse=(adresses(dev) or [""])[0] if f[3] else "", actif=bool(f[3])))
    return L


def ajouter_vlan(dev, num, nom="", cidr=""):
    """Un réseau étiqueté de plus sur le même câble (switch administrable). Sans adresse : demandée au DHCP du VLAN. Jamais de route Internet par là."""
    num = int(num)
    if not 1 <= num <= 4094: return False, "numéro de VLAN entre 1 et 4094"
    if cidr: cidr = str(ipaddress.ip_interface(cidr if "/" in cidr else cidr + "/24"))
    if DEMO: return True, ""
    if any(v["parent"] == dev and v["id"] == num for v in vlans()): return False, "ce VLAN est déjà sur cette prise"
    court = "%s.%d" % (dev, num); court = court if len(court) <= 15 else "vlan%d" % num          # 15 lettres au plus pour le noyau
    c, o, e = nm("connection", "add", "type", "vlan", "con-name", nom.strip() or "VLAN %d" % num, "ifname", court, "dev", dev, "id", str(num),
                 "ipv4.method", "manual" if cidr else "auto", *(["ipv4.addresses", cidr] if cidr else []), "ipv4.never-default", "yes", "ipv6.method", "disabled")
    if c: return False, e or o
    if not cidr: return True, ""              # NetworkManager demande l'adresse de son côté : pas de réponse, le VLAN reste affiché « sans adresse »
    c, o, e = nm("connection", "up", nom.strip() or "VLAN %d" % num, t=20); return c == 0, e or o


def retirer_vlan(uuid):
    if DEMO: return True, ""
    c, o, e = nm("connection", "delete", "uuid", uuid); return c == 0, e or o


# ports qui trahissent un appareil de régie (sonde TCP courte ; UDP non sondé : ATEM se reconnaît par son nom ou son adresse habituelle)
SERVICES = [(8099, "vMix"), (9993, "HyperDeck"), (5960, "NDI"), (8000, "Companion"), (8790, "Tally XIII"), (8088, "vMix (web)"),
            (52381, "PTZ VISCA"), (4455, "OBS"), (5900, "Bureau à distance (VNC)"), (22, "SSH"), (80, "Page web")]


def services(ip, delai=0.25):
    """Services de régie qui répondent sur l'appareil : ["vMix", "SSH"]."""
    if DEMO: return {"192.168.10.240": ["ATEM ?"], "192.168.1.30": ["Companion", "Page web"]}.get(ip, [])
    L = []
    for port, nom in SERVICES:
        s = socket.socket(); s.settimeout(delai)
        try:
            if s.connect_ex((ip, port)) == 0: L.append(nom)
        except OSError: pass
        finally: s.close()
    if ip.endswith(".240"): L.insert(0, "ATEM ?")          # adresse d'usine des ATEM
    return L


# ===================================================================== accès à distance au réseau de tournage (Tailscale, routeur de sous-réseaux)
def reseaux_locaux():
    """Réseaux branchés en câble (et leurs adresses ajoutées) que ce PC peut partager : ["192.168.10.0/24"]."""
    L = []
    for i in interfaces():
        if i["nature"] in ("ethernet", "usb") and i["etat"] == "connecté":
            for a in adresses(i["dev"]):
                n = str(ipaddress.ip_interface(a).network)
                if n not in L: L.append(n)
    return L


def partager_a_distance(reseaux):
    """Annonce les réseaux de tournage dans Tailscale (routeur de sous-réseaux) ; reseaux=[] arrête le partage.
    Le transfert IP est activé pour que les paquets traversent ce PC ; il reste à approuver les routes dans la console Tailscale."""
    from . import systeme as S
    if reseaux:
        S.admin(["sh", "-c", "printf 'net.ipv4.ip_forward = 1\\nnet.ipv6.conf.all.forwarding = 1\\n' > /etc/sysctl.d/90-xiii-tailscale.conf && sysctl -p /etc/sysctl.d/90-xiii-tailscale.conf"])
    r = subprocess.run(["tailscale", "set", "--advertise-routes=" + ",".join(reseaux)], capture_output=True, text=True, timeout=20)
    return r.returncode == 0, (r.stderr or r.stdout).strip()


def utiliser_reseaux_partages(on):
    """Sur le PC de la maison : accepter les réseaux annoncés par le PC de tournage."""
    r = subprocess.run(["tailscale", "set", "--accept-routes=" + ("true" if on else "false")], capture_output=True, text=True, timeout=20)
    return r.returncode == 0, (r.stderr or r.stdout).strip()


# ===================================================================== serveur d'accès à distance à soi (Headscale, le serveur libre de Tailscale)
HEADSCALE = "0.29.9"


def kit_headscale(dossier, domaine):
    """Dossier prêt à poser sur un petit serveur (VPS, NAS ouvert sur Internet) : réglages, conteneur, mode d'emploi. Renvoie le dossier."""
    domaine = re.sub(r"^https?://|/.*$", "", domaine.strip().lower())
    if not re.fullmatch(r"(?=.{4,200}$)([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}", domaine): raise ValueError("nom de domaine invalide (ex. reseau.exemple.fr)")
    d = os.path.join(dossier, "Serveur Headscale"); os.makedirs(os.path.join(d, "config"), exist_ok=True); os.makedirs(os.path.join(d, "lib"), exist_ok=True)
    with open(os.path.join(d, "config", "config.yaml"), "w") as f:
        f.write("""# Écrit par OS XIII pour Headscale %s
server_url: https://%s
listen_addr: 0.0.0.0:443
metrics_listen_addr: 127.0.0.1:9090
noise: {private_key_path: /var/lib/headscale/noise_private.key}
prefixes: {v4: 100.64.0.0/10, v6: "fd7a:115c:a1e0::/48", allocation: sequential}
derp:
  server: {enabled: false}
  urls: [https://controlplane.tailscale.com/derpmap/default]
  auto_update_enabled: true
  update_frequency: 3h
database: {type: sqlite, sqlite: {path: /var/lib/headscale/db.sqlite, write_ahead_log: true}}
# certificat HTTPS gratuit, demandé et renouvelé tout seul (ports 80 et 443 ouverts vers cette machine)
tls_letsencrypt_hostname: %s
tls_letsencrypt_cache_dir: /var/lib/headscale/cache
tls_letsencrypt_challenge_type: HTTP-01
tls_letsencrypt_listen: ":http"
log: {level: info, format: text}
dns: {magic_dns: true, base_domain: plateau.interne, override_local_dns: false, nameservers: {global: []}}
unix_socket: /var/run/headscale/headscale.sock
unix_socket_permission: "0770"
logtail: {enabled: false}
""" % (HEADSCALE, domaine, domaine))
    with open(os.path.join(d, "compose.yaml"), "w") as f:
        f.write("""services:
  headscale:
    image: docker.io/headscale/headscale:%s
    container_name: headscale
    restart: unless-stopped
    read_only: true
    tmpfs: [/var/run/headscale]
    ports: ["80:80", "443:443"]
    volumes: ["./config:/etc/headscale:ro", "./lib:/var/lib/headscale"]
    command: serve
""" % HEADSCALE)
    with open(os.path.join(d, "LISEZ-MOI.txt"), "w") as f:
        f.write("""Votre serveur d'accès à distance (Headscale %s)

Il remplace le compte Tailscale : vos appareils se présentent à votre serveur, plus à celui de Tailscale.
Les images et les fichiers passent directement d'un appareil à l'autre ; quand c'est impossible, ils passent chiffrés par les relais de Tailscale.

1. Chez votre fournisseur de nom de domaine, faites pointer %s vers l'adresse IP publique du serveur.
2. Ouvrez les ports 80 et 443 vers ce serveur.
3. Copiez ce dossier sur le serveur, puis dans ce dossier : docker compose up -d
4. Créez votre compte : docker exec headscale headscale users create plateau
5. Sur chaque PC OS XIII : Paramètres > Tailscale > Serveur de connexion, écrivez https://%s puis Connecter.
   Une page s'ouvre avec une commande à recopier sur le serveur, précédée de « docker exec headscale ». Remplacez USERNAME par plateau.
6. Pour un réseau de tournage partagé : docker exec headscale headscale nodes list-routes, puis
   docker exec headscale headscale nodes approve-routes --identifier NUMERO --routes 192.168.10.0/24
""" % (HEADSCALE, domaine, domaine))
    return d
