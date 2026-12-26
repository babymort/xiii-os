# OS XIII, GUSTAVE — les appareils de la maison (RS1) : box, NAS, imprimante, télé, enceintes, PC, téléphones. Qui est là, et comment y entrer.
# Rien ne part vers Internet et rien ne tourne en fond : GUSTAVE regarde quand on le lui demande. Il lit la carte de visite que chaque appareil donne à tous
# (nom, modèle, services). Il n'essaie jamais de mot de passe. Ouvrir une page ou un dossier passe par le navigateur ou l'explorateur de la personne.
#   regarder()             fait le tour du réseau (une dizaine de secondes) ; etat() dit où il en est
#   tableau()              ce que montre la page Réseau de la maison
#   ouvrir(id, quoi)       la page web ou les dossiers partagés d'un appareil de la liste
#   repondre(d, texte)     « quels appareils sont sur mon réseau ? », « ouvre le NAS », « l'adresse de l'imprimante »
# Application développée par Matthieu Lamotte.
import concurrent.futures as cf, html, ipaddress, json, os, re, socket, ssl, struct, subprocess, sys, threading, time, urllib.parse, urllib.request
from . import gustave as G
from .majordome import plat

PORTS = (80, 443, 445, 548, 631, 9100, 5000, 5001, 8080, 8443, 8181, 22, 3389, 9910, 8009, 32400, 8123, 1400, 62078)
SERVICES = ("_googlecast._tcp", "_airplay._tcp", "_raop._tcp", "_ipp._tcp", "_printer._tcp", "_pdl-datastream._tcp", "_hue._tcp", "_smb._tcp", "_afpovertcp._tcp", "_http._tcp", "_ssh._tcp", "_spotify-connect._tcp", "_sonos._tcp", "_hap._tcp", "_androidtvremote2._tcp", "_companion-link._tcp", "_workstation._tcp", "_gustave._tcp", "_blackmagic._tcp", "_ndi._tcp")
GENRES = {"box": "Box Internet", "nas": "NAS", "pc": "Ordinateur", "imprimante": "Imprimante", "tele": "Télé", "enceinte": "Enceinte", "lumiere": "Lumières", "camera": "Caméra", "regie": "Matériel vidéo", "console": "Console de jeux", "tel": "Téléphone ou tablette", "maison": "Maison connectée", "autre": "Appareil"}
RANG = list(GENRES)
# ce que disent le nom, le modèle, les services : la première ligne qui convient l'emporte
INDICES = (("imprimante", r"_ipp|_printer|_pdl-data|imprimante|printer|laserjet|officejet|deskjet|envy \d|epson|brother (?:mfc|dcp|hl)|canon (?:mg|ts|mf|pixma)|pixma"), ("lumiere", r"_hue\b|philips hue|hue bridge|\bnanoleaf|\blifx"),
           ("nas", r"synology|diskstation|\bqnap|asustor|terramaster|truenas|freenas|openmediavault|\bunraid|my ?cloud|readynas|\bnas\b"), ("regie", r"blackmagic|\batem\b|_ndi\b|hyperdeck|videohub|teradek|\bnewtek|birddog|elgato"),
           ("console", r"playstation|\bps[45]\b|\bxbox|nintendo|steam ?deck"), ("tele", r"_androidtv|\bbravia|\btv\b|t[ée]l[ée]viseur|television|chromecast|apple ?tv|roku|fire ?tv|webos|tizen|\bshield\b"),
           ("enceinte", r"sonos|_spotify|google home|nest (?:mini|audio|hub)|homepod|\becho\b|soundbar|\bbose\b|marshall|denon|yamaha|enceinte"), ("camera", r"\bcamera|ip ?cam|hikvision|dahua|reolink|\btapo c|\barlo\b"),
           ("tel", r"iphone|ipad|android|galaxy|pixel \d|oneplus|xiaomi|redmi|huawei"), ("box", r"freebox|livebox|\bbbox|sfr ?box|box sfr|internetgateway|fritz!?box|routeur|\brouter|orbi|\bdeco\b|unifi"),
           ("maison", r"_hap\b|home ?assistant|shelly|tasmota|esphome|tuya|homekit|domoticz|jeedom"), ("pc", r"_workstation|_smb\b|_ssh\b|_gustave|raspberry|desktop|laptop|macbook|\bimac|windows|_companion-link"))
_e = {"etape": "", "dit": "", "part": 0.0}; _un = threading.Lock()
def etat(): return dict(_e)
def _f(): return os.path.join(G.DOSSIER, "voisinage.json")
def _lire():
    try: d = json.load(open(_f(), encoding="utf-8")); return d if isinstance(d.get("L"), dict) else {"vu": 0, "L": {}}
    except (OSError, ValueError, AttributeError): return {"vu": 0, "L": {}}
def _ecrire(d):
    os.makedirs(G.DOSSIER, exist_ok=True)
    with open(_f() + ".tmp", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
    os.replace(_f() + ".tmp", _f())
def _propre(t, n=40): return re.sub(r"\s+", " ", re.sub(r"[^\w\s.,'’()&+/:!°-]", " ", str(t or ""))).strip()[:n]          # un nom vient de l'appareil : du texte court, rien d'autre
def privee(ip):
    try: a = ipaddress.ip_address(ip); return a.version == 4 and a.is_private and not a.is_loopback and not a.is_link_local
    except ValueError: return False

# ---------------------------------------------------------------- qui répond
def moi():
    """L'adresse de ce PC sur le réseau qui mène à Internet. Aucun paquet ne part : ouvrir une prise UDP suffit à la connaître."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try: s.connect(("192.0.2.1", 9)); return s.getsockname()[0]
        except OSError: return ""
def passerelle():
    try:
        if sys.platform == "win32":
            import ctypes
            r = (ctypes.c_uint32 * 14)(); return socket.inet_ntoa(struct.pack("<I", r[3])) if ctypes.windll.iphlpapi.GetBestRoute(struct.unpack("<I", socket.inet_aton("192.0.2.1"))[0], 0, ctypes.byref(r)) == 0 else ""
        if sys.platform == "darwin": m = re.search(r"gateway: ([\d.]+)", subprocess.run(["route", "-n", "get", "default"], capture_output=True, text=True, timeout=5).stdout); return m.group(1) if m else ""
        return next((socket.inet_ntoa(struct.pack("<I", int(l.split()[2], 16))) for l in open("/proc/net/route").readlines()[1:] if l.split()[1] == "00000000"), "")
    except (OSError, ValueError, IndexError, subprocess.SubprocessError): return ""
def _lire_table(t):
    R = {}
    for l in t.splitlines():
        i = re.search(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b", l); m = re.search(r"\b([0-9a-fA-F]{1,2}(?:[:-][0-9a-fA-F]{1,2}){5})\b", l)
        if not i or not m or re.search(r"\s0x0\s+00:", l): continue
        a = ":".join(x.zfill(2) for x in re.split("[:-]", m.group(1).lower()))
        if privee(i.group(1)) and a not in ("ff:ff:ff:ff:ff:ff", "00:00:00:00:00:00") and not int(a[:2], 16) & 1: R[i.group(1)] = a
    return R
def table():
    """{adresse: MAC} de ceux que ce PC a vus : la table du système, sans droit spécial."""
    try: return _lire_table(open("/proc/net/arp").read() if sys.platform.startswith("linux") else subprocess.run(["arp", "-a"] + (["-n"] if sys.platform == "darwin" else []), capture_output=True, text=True, errors="replace", timeout=10).stdout)
    except (OSError, subprocess.SubprocessError): return {}
def _saluer(L):
    """Un petit paquet à chaque adresse : pour l'envoyer, le système demande « qui est là ? », et la table se remplit."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        for _tour in range(2):
            for n, ip in enumerate(L):
                try: s.sendto(b"", (ip, 9))
                except OSError: pass
                if n % 32 == 31: time.sleep(.05)
            time.sleep(.8)

# ---------------------------------------------------------------- les cartes de visite
def _dns(b):
    """[(nom, genre, valeur)] d'une réponse mDNS : PTR, TXT, SRV, A."""
    def nom(i):
        L, fin, sauts = [], None, 0
        while b[i]:
            if b[i] >= 192: fin, i, sauts = fin or i + 2, (b[i] & 63) << 8 | b[i + 1], sauts + 1
            else: L.append(b[i + 1:i + 1 + b[i]].decode("utf-8", "replace")); i += 1 + b[i]
            if sauts > 20: raise IndexError
        return ".".join(L), fin or i + 1
    q, *n = struct.unpack("!4H", b[4:12]); i, R = 12, []
    for _ in range(q): i = nom(i)[1] + 4
    for _ in range(sum(n)):
        k, i = nom(i); g, _c, _t, t = struct.unpack("!2HIH", b[i:i + 10]); i += 10; v = b[i:i + t]
        if g == 12: R.append((k, "PTR", nom(i)[0]))
        elif g == 1 and t == 4: R.append((k, "A", socket.inet_ntoa(v)))
        elif g == 33: R.append((k, "SRV", nom(i + 6)[0]))
        elif g == 16:
            j, T = 0, []
            while j < len(v): T.append(v[j + 1:j + 1 + v[j]].decode("utf-8", "replace")); j += 1 + v[j]
            R.append((k, "TXT", T))
        i += t
    return R
def _ranger(x, D):
    """Ajoute à la fiche x ce que dit une réponse mDNS."""
    for k, g, v in D:
        if g == "PTR" and k.startswith("_"): x["services"].add(k.replace(".local", "")); x["nom"] = x["nom"] or (v.split("._")[0].split("@")[-1] if not re.match(r"_(?:hap|companion|ssh)", k) else "")
        if g == "TXT": x["nom"] = next((t[3:] for t in v if t.startswith("fn=")), "") or x["nom"]; x["txt"] += " " + " ".join(t for t in v if re.match(r"(?:md|model|ty|am|fn|manufacturer)=", t))
    return x
def _annonces(duree=2.5):
    """{adresse: {nom, services, txt}} : ce que chacun annonce (Bonjour, Chromecast, AirPlay, imprimantes)."""
    R = {}
    if sys.platform.startswith("linux"):                             # avahi écoute déjà, et le pare-feu d'OS XIII ne laisse passer que lui
        from . import netscan
        return {ip: {"nom": x["nom"], "services": set(x["services"]), "txt": x["txt"]} for ip, x in netscan.mdns().items()}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        q = lambda n: struct.pack("!6H", 0, 0, 1, 0, 0, 0) + b"".join(bytes([len(x)]) + x.encode() for x in (n + ".local").split(".")) + b"\0" + struct.pack("!2H", 12, 0x8001)
        for n in SERVICES:
            try: s.sendto(q(n), ("224.0.0.251", 5353))
            except OSError: return R
        fin = time.monotonic() + duree
        while (reste := fin - time.monotonic()) > 0:
            s.settimeout(reste)
            try: b, (ip, _p) = s.recvfrom(9000); _ranger(R.setdefault(ip, {"nom": "", "services": set(), "txt": ""}), _dns(b))
            except (OSError, struct.error, IndexError): continue
    return R
def _upnp(duree=2.5):
    """{adresse: {nom, marque, modele, genre}} : télés, box, NAS et enceintes qui se présentent en UPnP."""
    U = {}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
        for st in ("upnp:rootdevice", "ssdp:all"):
            try: s.sendto(('M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: "ssdp:discover"\r\nMX: 2\r\nST: %s\r\n\r\n' % st).encode(), ("239.255.255.250", 1900))
            except OSError: return {}
        fin = time.monotonic() + duree
        while (reste := fin - time.monotonic()) > 0:
            s.settimeout(reste)
            try: b, (ip, _p) = s.recvfrom(9000)
            except OSError: break
            u = _lieu_de(b, ip)
            if u: U.setdefault(ip, set()).add(u)
    def fiche(a):
        ip, L = a
        for u in sorted(L)[:3]:
            try: x = _fiche(_web(u, 200000)[0])
            except (OSError, ValueError): continue
            if x: return ip, x
        return ip, None
    with cf.ThreadPoolExecutor(12) as e: return {ip: x for ip, x in e.map(fiche, U.items()) if x}
def _lieu_de(b, ip):
    """L'adresse de la fiche UPnP, seulement si elle vient de l'appareil qui répond."""
    m = re.search(rb"(?im)^location:\s*(http://[^\s]+)", b); u = m.group(1).decode("latin-1") if m else ""
    return u if u and privee(ip) and urllib.parse.urlsplit(u).hostname == ip else ""
def _fiche(t):
    c = lambda n: _propre((re.search(r"<%s>([^<]{1,120})</%s>" % (n, n), t, re.I) or [0, ""])[1], 60)
    return {"nom": c("friendlyName"), "marque": c("manufacturer"), "modele": c("modelName"), "genre": c("deviceType")} if c("friendlyName") else None
class _Reste(urllib.request.HTTPRedirectHandler):
    """Ne suit une redirection que vers le même appareil."""
    def redirect_request(self, r, f, c, m, h, u): return super().redirect_request(r, f, c, m, h, u) if urllib.parse.urlsplit(u).hostname == urllib.parse.urlsplit(r.full_url).hostname else None
def _web(u, maxi=30000):
    x = ssl.create_default_context(); x.check_hostname = False; x.verify_mode = ssl.CERT_NONE          # une box ou un NAS signe lui-même son certificat ; on ne lui envoie rien
    with urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=x), _Reste).open(urllib.request.Request(u, headers={"User-Agent": "GUSTAVE"}), timeout=2) as r: return r.read(maxi).decode(r.headers.get_content_charset() or "utf-8", "replace"), r.headers.get("Server", "")
def _court(t): return _propre(re.split(r"\s+(?:::|[|–—-])\s+", html.unescape(t).strip())[0], 40)          # « Freebox OS :: Connexion » : son nom suffit
def _titre(ip, P):
    for p in (80, 443, 5000, 8080, 8443, 5001, 8181):
        if p not in P: continue
        try: t, s = _web(_adresse(ip, p)); m = re.search(r"<title[^>]*>([^<]{1,80})</title>", t, re.I); return _court(m.group(1) if m else ""), _propre(s)
        except (OSError, ValueError): continue
    return "", ""
def _adresse(ip, p): return "%s://%s%s/" % ("https" if p in (443, 5001, 8443) else "http", ip, "" if p in (80, 443) else ":%d" % p)
def _porte(ip, p):
    try:
        with socket.create_connection((ip, p), timeout=.6): return True
    except OSError: return False
def _nom_inverse(ip):
    try: h = socket.gethostbyaddr(ip)[0].split(".")[0]; return "" if h == ip.split(".")[0] else h
    except OSError: return ""
def _genre(x, box):
    if x["ip"] == box: return "box"
    P = set(x["ports"]); t = " ".join([x["nom"], x["marque"], x["modele"], x["titre"], x["serveur"], " ".join(x["services"]), x["brut"]]).lower()
    for g, r in INDICES:
        if re.search(r, t): return g
    if 9910 in P: return "regie"
    if P & {631, 9100}: return "imprimante"
    if P & {445, 548} and P & {5000, 5001, 8080, 8181}: return "nas"
    if 8009 in P: return "tele"
    if 1400 in P: return "enceinte"
    if 8123 in P: return "maison"
    if 62078 in P: return "tel"
    if P & {445, 3389, 22}: return "pc"
    return "tel" if not P and x["mac"] and int(x["mac"][:2], 16) & 2 else "autre"                      # une adresse tirée au sort et aucune porte : la manière des téléphones

def regarder(attendre=False):
    if not _un.acquire(blocking=False): return
    a = moi()
    if not privee(a): _un.release(); raise ValueError("Ce PC n'est pas relié à un réseau de maison." if a else "Ce PC n'est relié à aucun réseau.")
    _e.update(etape="encours", dit="Je demande qui est là", part=.05)
    def faire():
        try:
            box = passerelle(); reseau = ipaddress.ip_network(a + "/24", strict=False); L = [str(h) for h in reseau.hosts() if str(h) != a]
            with cf.ThreadPoolExecutor(3) as e: an, up, s_ = e.submit(_annonces), e.submit(_upnp), e.submit(_saluer, L); an, up, s_ = an.result(), up.result(), s_.result()
            T = table(); vivants = sorted({ip for ip in (*T, *an, *up, box) if privee(ip) and ipaddress.ip_address(ip) in reseau} - {a}, key=ipaddress.ip_address); _e.update(dit="Je lis leur carte de visite", part=.4); n = [0]
            with cf.ThreadPoolExecutor(120) as portes, cf.ThreadPoolExecutor(24) as e:
                def un(ip):
                    P = [p for p, ok in zip(PORTS, portes.map(lambda p: _porte(ip, p), PORTS)) if ok]; b, u = an.get(ip) or {}, up.get(ip) or {}; ti, se = _titre(ip, P)
                    x = {"ip": ip, "mac": T.get(ip, ""), "ports": P, "services": sorted(b.get("services") or ()), "marque": u.get("marque", ""), "modele": u.get("modele", ""), "titre": ti, "serveur": se, "brut": _propre(b.get("txt"), 200) + " " + u.get("genre", ""), "nom": _propre(u.get("nom") or b.get("nom") or _nom_inverse(ip))}
                    if sys.platform.startswith("linux") and not x["marque"]:
                        from . import netscan
                        f = netscan.fabricant(x["mac"]); x["marque"] = "" if f.startswith("Adresse") else _propre(f)
                    x["genre"] = _genre(x, box); n[0] += 1; _e.update(part=.4 + .6 * n[0] / max(1, len(vivants))); return x
                R = list(e.map(un, vivants))
            R.append({"ip": a, "mac": "", "ports": [], "services": [], "marque": "", "modele": "", "titre": "", "serveur": "", "brut": "", "nom": _propre(socket.gethostname()), "genre": "pc", "moi": True}); _garder(R); _e.update(etape="fini", dit="", part=1.0)
        except Exception as x: _e.update(etape="rate", dit="Je n'ai pas pu regarder le réseau : %s." % x); print("voisinage :", repr(x), file=sys.stderr)
        finally: _un.release()
    t = threading.Thread(target=faire, daemon=True); t.start()
    if attendre: t.join()
def _garder(R):
    """Mêle à ce qu'on savait : les noms donnés par la personne restent, un appareil éteint reste un mois."""
    d = _lire(); t = time.time(); N = {}
    for x in R: k = "moi" if x.get("moi") else x["mac"] or x["ip"]; v = d["L"].get(k) or {}; N[k] = dict(x, vu=t, surnom=v.get("surnom", ""), genre_dit=v.get("genre_dit", ""))
    for k, x in d["L"].items():
        if k not in N and (x.get("surnom") or t - x.get("vu", 0) < 30 * 86400): N[k] = x
    _ecrire({"vu": t, "L": N})

# ---------------------------------------------------------------- ce qu'on montre, ce qu'on ouvre
def _acces(x):
    """[(quoi, nom, adresse)] : l'adresse est fabriquée ici, jamais reçue de la page ni de l'appareil."""
    P = x["ports"]; w = next((p for p in ((5000, 5001, 8181, 8080, 80, 443, 8443) if x["genre"] == "nas" else (80, 443, 8080, 8443, 5000, 8123, 32400)) if p in P), None); R = []
    if x.get("moi"): return R
    if w: R.append(("page", "Sa page", _adresse(x["ip"], w)))
    if 445 in P: R.append(("dossiers", "Ses dossiers", ("\\\\%s" if G.WINDOWS else "smb://%s/") % x["ip"]))
    elif 548 in P and sys.platform == "darwin": R.append(("dossiers", "Ses dossiers", "afp://%s/" % x["ip"]))
    return R
def liste():
    d = _lire(); R = []
    for k, x in d["L"].items():
        g = x.get("genre_dit") or x["genre"]; la = x.get("vu", 0) == d["vu"]; ty = " ".join(dict.fromkeys(y for y in (x["marque"], x["modele"]) if y))
        nom = x.get("surnom") or x["nom"] or x["titre"] or ty or GENRES[g]
        R.append({"id": k, "nom": nom, "genre": g, "quoi": GENRES[g], "detail": ty[:60] if ty.lower() != nom.lower() else "", "ip": x["ip"], "mac": x["mac"], "moi": bool(x.get("moi")), "la": la, "vu": int(x.get("vu", 0)), "acces": [{"quoi": q, "nom": n} for q, n, _a in _acces(x)] if la else [], "reveil": not la and bool(x["mac"]) and g in ("pc", "nas", "tele", "console")})
    return sorted(R, key=lambda x: (not x["la"], RANG.index(x["genre"]), x["nom"].lower()))
def tableau(): return {"vu": int(_lire()["vu"]), "L": liste(), "genres": list(GENRES.items()), "etat": etat()}
def panneau(): return tableau()
def _un_appareil(k):
    x = _lire()["L"].get(str(k))
    if not x: raise ValueError("Je ne retrouve plus cet appareil. Regarde de nouveau le réseau.")
    return x
def ouvrir(k, quoi=""):
    x = _un_appareil(k); A = _acces(x); a = next((a for a in A if a[0] == quoi), None) or (A[0] if A and not quoi else None)
    if not a or not privee(x["ip"]): raise ValueError("Cet appareil n'a ni page ni dossier à ouvrir.")
    from . import reglages as RG
    RG._ouvrir(a[2]); return a
def nommer(k, nom="", genre=""):
    _un_appareil(k); d = _lire(); x = d["L"][str(k)]; x["surnom"] = _propre(nom); x["genre_dit"] = genre if genre in GENRES and genre != x["genre"] else ""; _ecrire(d)
def ordonner(c):
    f, k = c.get("faire"), c.get("id")
    if f == "regarder": regarder()
    elif f == "ouvrir": ouvrir(k, c.get("quoi") or "")
    elif f == "nommer": nommer(k, c.get("nom") or "", c.get("genre") or "")
    elif f == "oublier": _un_appareil(k); d = _lire(); d["L"].pop(str(k)); _ecrire(d)
    elif f == "reveiller":
        from . import ordis
        m = _un_appareil(k)["mac"]
        if not m: raise ValueError("Je ne connais pas sa prise réseau.")
        ordis.appel_reveil([m]); return dict(tableau(), dit="Appel envoyé. S'il accepte d'être réveillé par le réseau, il sera là dans une minute.")
    else: raise ValueError("Je ne connais pas cette action.")
    return tableau()

# ---------------------------------------------------------------- dans la conversation
LISTE = re.compile(r"\b(?:quel(?:le)?s?|liste\w*|montre\w*|affiche\w*|combien|voi[srt]|voir|trouve\w*|cherche\w*|scanne\w*|donne\w*|quoi)\b.{0,40}\b(?:appareils?|equipements?|machines?|peripheriques?|objets?|ordinateurs?|pc)\b.{0,40}\b(?:reseau|wi-?fi|box|maison)\b"
                   r"|\b(?:qui|quoi|qu'est[- ]ce qu'il y a|tu vois quoi)\b.{0,30}\b(?:branche|connecte|relie|sur)\w*\b.{0,14}\b(?:reseau|wi-?fi|box)\b|\b(?:scanne|analyse|explore|inspecte)r? (?:le|mon|notre) (?:reseau|wi-?fi)\b")
PAS = re.compile(r"\breseaux? socia|\bcomment\b|\bpourquoi\b|\blent\w*|\bmarche pas|\bfonctionne pas|\bcompte\b|\becri[st]|\bprobleme|\bacheter?\b|\bmot de passe\b|\bconseil")
MOTS = {"box": r"box|livebox|freebox|bbox|routeur|modem", "nas": r"nas|serveur de fichiers", "imprimante": r"imprimante", "tele": r"tele|tv|television|televiseur|chromecast", "enceinte": r"enceintes?|sonos", "lumiere": r"(?:pont )?hue|pont des lumieres", "regie": r"atem|melangeur", "camera": r"camera de surveillance|camera ip"}
TOUS = "|".join(MOTS.values()); ARTICLE = r"(?:l'|la |le |les |ma |mon |notre )?"
OUVRE = re.compile(r"^\W*(?:(?:tu )?(?:peux|pourrais)[- ](?:tu )?(?:m')?|gustave,? )?(?:ouvr\w+|acced\w+|connecte[- ]toi|va|entre|montre\w*|affiche\w*)(?:[- ]moi)?\s+(?:a |au |aux |sur |dans )?(.{2,60}?)[ .!?]*$")
VISE = re.compile(r"(?:la page |l'interface |les? reglages? |l'administration |les? dossiers? |les? fichiers? |le contenu )*(?:de |du |d')?%s(?:%s)\b(?: \w+){0,2}" % (ARTICLE, TOUS))
IP = re.compile(r"\b(?:adresse|ip)\b.{0,16}?\b(?:de |du |d')%s(.{2,40}?)[ .!?]*$" % ARTICLE)
def _viser(p, L):
    """L'appareil dont on parle : le nom que la personne lui a donné ou qu'il annonce, sinon ceux de son genre."""
    for x in sorted((x for x in L if len(x["nom"]) > 2 and not x["moi"]), key=lambda x: -len(x["nom"])):
        if re.search(r"(?<!\w)%s(?!\w)" % re.escape(plat(x["nom"])), p): return [x]
    g = next((g for g, r in MOTS.items() if re.search(r"\b(?:%s)\b" % r, p)), None); return [x for x in L if g and x["genre"] == g and x["la"]]
def _a_jour(d, age=600):
    if time.time() - _lire()["vu"] > age:
        d.ecran.etat("Regarde le réseau"); regarder(True)
        if _e["etape"] == "rate": raise ValueError(_e["dit"])
    return liste()
def repondre(d, texte):
    p = plat(texte)
    if len(p.split()) > 22 or PAS.search(p): return None
    try:
        if LISTE.search(p):
            A = [x for x in _a_jour(d) if x["la"] and not x["moi"]]
            if not A: return "Je ne vois que ce PC. Soit rien d'autre n'est allumé, soit ta box cache les appareils entre eux, comme sur un Wi-Fi invité."
            d.ecran.outil("Réseau de la maison"); o = next((x for x in A if x["acces"]), None)
            return "Je vois %d appareil%s, en plus de ce PC :\n%s%s" % (len(A), "s" * (len(A) > 1), "\n".join("- **%s**%s, %s" % (x["nom"], " (%s)" % (x["quoi"] if x["genre"] == "nas" else x["quoi"][0].lower() + x["quoi"][1:]) if plat(x["quoi"]) != plat(x["nom"]) else "", x["ip"]) for x in A[:30]), "\n\nPour en ouvrir un, dis par exemple « ouvre %s »." % o["nom"] if o else "")
        m = IP.search(p)
        if m and (re.match(r"(?:%s)\b" % TOUS, m.group(1)) or _viser(m.group(1), liste())): return "\n".join("%s : %s" % (x["nom"], x["ip"]) for x in _viser(m.group(1), _a_jour(d))) or "Je ne le trouve pas sur le réseau. Il est peut-être éteint."
        m = OUVRE.match(p)
        if not m or re.search(r"https?:|\bwww\b|\w\.\w{2,4}\b", texte): return None
        v = m.group(1); C = _viser(v, liste()); connu = len(C) == 1 and re.search(r"(?<!\w)%s(?!\w)" % re.escape(plat(C[0]["nom"])), v)
        if not connu and not VISE.fullmatch(v): return None
        V = _viser(v, _a_jour(d, 86400 if connu else 600))
        if not V: return "Je ne le trouve pas sur le réseau. Il est peut-être éteint, ou il ne se présente pas."
        if len(V) > 1: return "J'en vois %d : %s. Lequel ?" % (len(V), ", ".join(x["nom"] for x in V))
        x = V[0]; q = "dossiers" if re.search(r"\b(?:dossiers?|fichiers?|contenu)\b", v) else "page" if re.search(r"\b(?:page|interface|reglages?|administration)\b", v) else "dossiers" if x["genre"] == "nas" and any(a["quoi"] == "dossiers" for a in x["acces"]) else ""
        if not x["acces"]: return "%s est bien là (%s), mais il n'a ni page ni dossier à ouvrir." % (x["nom"], x["ip"])
        a = ouvrir(x["id"], q); return "J'ouvre %s de %s. S'il demande un mot de passe, c'est à toi de le taper." % ("la page" if a[0] == "page" else "les dossiers", x["nom"])
    except ValueError as e: return str(e)
