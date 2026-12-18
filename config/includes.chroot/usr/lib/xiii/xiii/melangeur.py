# OS XIII — Mélangeur réseau : un mélangeur virtuel que Bitfocus Companion (et Tally XIII, les Stream Deck, les tablettes…)
# voient sur le réseau comme un vrai : Blackmagic ATEM (UDP 9910) ou vMix (TCP 8099 + HTTP 8088).
# Sert à préparer et tester une configuration Companion sans la régie, ou à piloter un tally de répétition.
# xiii-melangeur [--type atem-mini-pro|…|vmix] [--ip 192.168.1.50] [--entrees 8] [--nom "Régie"] ; arrêt : xiii-melangeur --stop
# État : $XDG_RUNTIME_DIR/xiii-melangeur.json · commandes locales : datagrammes sur $XDG_RUNTIME_DIR/xiii-melangeur.sock
# Application développée par Matthieu Lamotte.
import os, sys, json, socket, struct, threading, time, random, html, argparse
import http.server, socketserver, urllib.parse

RUN = os.environ.get("XDG_RUNTIME_DIR") or "/tmp"
ETAT = os.path.join(RUN, "xiii-melangeur.json")
SOCK = os.path.join(RUN, "xiii-melangeur.sock")
REGLAGES = os.path.expanduser("~/.config/xiii/melangeur.json")

# type → (nom affiché, famille, entrées, n° de modèle ATEM annoncé dans _pin)
TYPES = {"atem-mini-pro": ("ATEM Mini Pro", "atem", 4, 14), "atem-mini-extreme": ("ATEM Mini Extreme", "atem", 8, 16),
         "atem-tvs-hd": ("ATEM Television Studio HD", "atem", 8, 8), "atem-constellation-hd": ("ATEM Constellation HD 1 M/E", "atem", 10, 18),
         "vmix": ("vMix", "vmix", 8, 0)}
PORTS = {"atem": 9910, "vmix": 8099}


def reglages():
    r = {"type": "atem-mini-pro", "ip": "", "entrees": 0, "nom": "Mélangeur XIII"}
    try: r.update(json.load(open(REGLAGES)))
    except Exception: pass
    return r


def lire_etat():
    """État publié par le mélangeur en marche (None s'il est arrêté)."""
    try: e = json.load(open(ETAT))
    except Exception: return None
    if e.get("pid", 0) <= 0: return e                  # échec au démarrage : l'erreur reste lisible, rien ne tourne
    try: os.kill(e["pid"], 0); return e
    except OSError: return None


def commande(txt):
    """Envoie une commande locale au mélangeur en marche : « pgm 2 », « pvw 3 », « cut », « auto », « noir », « stop »."""
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM); s.sendto(txt.encode(), SOCK); s.close(); return True
    except OSError: return False


class Melangeur:
    """État commun (programme, preview, noir, transition) et publication ; les protocoles s'y branchent."""

    def __init__(self, cle, ip, n, nom):
        self.cle = cle; self.nom_type, self.famille, n0, self.modele = TYPES[cle]
        self.ip = ip; self.n = n or n0; self.nom = nom
        self.programme, self.preview, self.noir, self.transition = 1, 2, False, False
        self.noms = {i: "Caméra %d" % i for i in range(1, self.n + 1)}
        self.clients = {}; self.journal = []; self.verrou = threading.RLock(); self.ecouteurs = []; self.actif = True; self.erreur = ""

    def noter(self, qui, quoi):
        self.journal = ([{"t": time.strftime("%H:%M:%S"), "qui": qui, "quoi": quoi}] + self.journal)[:30]; self.publier()

    def publier(self):
        e = {"pid": os.getpid(), "type": self.cle, "nom_type": self.nom_type, "famille": self.famille, "ip": self.ip or "toutes", "port": PORTS[self.famille],
             "nom": self.nom, "entrees": self.n, "noms": self.noms, "programme": self.programme, "preview": self.preview, "noir": self.noir,
             "transition": self.transition, "clients": sorted(self.clients.values()), "journal": self.journal, "erreur": self.erreur}
        t = ETAT + ".tmp"
        with open(t, "w") as f: json.dump(e, f)
        os.replace(t, ETAT)

    def changer(self):
        for f in self.ecouteurs:
            try: f()
            except Exception: pass
        self.publier()

    # --- actions (venues du réseau ou de la carte du mode Multicam)
    def set_programme(self, s, qui="local"):
        with self.verrou: self.programme = s
        self.noter(qui, "Programme → %s" % self.noms.get(s, s)); self.changer()

    def set_preview(self, s, qui="local"):
        with self.verrou: self.preview = s
        self.noter(qui, "Preview → %s" % self.noms.get(s, s)); self.changer()

    def cut(self, qui="local"):
        with self.verrou: self.programme, self.preview = self.preview, self.programme
        self.noter(qui, "CUT"); self.changer()

    def auto(self, qui="local", duree=1.0):
        def fil():
            with self.verrou: self.transition = True
            self.changer(); time.sleep(duree)
            with self.verrou: self.programme, self.preview = self.preview, self.programme; self.transition = False
            self.changer()
        self.noter(qui, "AUTO"); threading.Thread(target=fil, daemon=True).start()

    def basculer_noir(self, qui="local"):
        with self.verrou: self.noir = not self.noir
        self.noter(qui, "Fondu au noir " + ("activé" if self.noir else "retiré")); self.changer()

    def tally(self, s):
        """1 = à l'antenne, 2 = en preview, 0 = repos (vMix : un chiffre par entrée ; ATEM TlIn : bit 0 programme, bit 1 preview)."""
        return 1 if s == self.programme else 2 if s == self.preview else 0


# ----------------------------------------------------------------------------------------------- ATEM (UDP 9910)
SYN, FIABLE, ACK = 0x02, 0x01, 0x10


class ServeurATEM:
    """Côté mélangeur du protocole ATEM : bonjour, accusés de réception, état complet puis mises à jour, maintien de la liaison."""

    def __init__(self, m):
        self.m = m; self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); self.s.bind((m.ip, 9910)); self.s.settimeout(0.2)
        self.c = {}            # adresse → {session, local, vu, pret}
        m.ecouteurs.append(self.diffuser)

    @staticmethod
    def cmd(nom, d):
        d = d + b"\0" * (-len(d) % 4)
        return struct.pack(">HH4s", 8 + len(d), 0, nom.encode()) + d

    def entete(self, c, drap, lng, ack=0, local=0):
        return struct.pack(">HHHHHH", (drap << 11) | lng, c["session"], ack, 0, 0, local)

    def envoyer(self, adr, cmds):
        """Commandes groupées en paquets fiables de 1400 octets au plus."""
        c = self.c.get(adr)
        if not c: return
        paquets, cur = [], b""
        for x in cmds:
            if len(cur) + len(x) > 1400: paquets.append(cur); cur = b""
            cur += x
        paquets.append(cur)
        for p in paquets:
            c["local"] = (c["local"] + 1) & 0x7FFF
            try: self.s.sendto(self.entete(c, FIABLE, 12 + len(p), 0, c["local"]) + p, adr)
            except OSError: pass

    def etat_complet(self):
        m = self.m; nom = m.nom_type.encode()[:39]
        sources = [(0, "Noir", "BLK", 1)] + [(i, m.noms[i], "CAM%d" % i if i < 10 else "C%d" % i, 0) for i in range(1, m.n + 1)] + \
                  [(1000, "Barres de couleur", "BARS", 2), (2001, "Couleur 1", "COL1", 3), (2002, "Couleur 2", "COL2", 3), (3010, "Lecteur 1", "MP1", 4)]
        L = [self.cmd("_ver", struct.pack(">HH", 2, 30)), self.cmd("_pin", nom + b"\0" * (40 - len(nom)) + bytes([m.modele, 0, 0, 0])),
             self.cmd("_top", bytes([1, len(sources), 1, 1, 0, 1, 1, 0, 0, 1, 0, 0] + [0] * 16)), self.cmd("_MeC", bytes([0, 1, 0, 0]))]
        for src, long_, court, interne in sources:
            l = long_.encode()[:19]; k = court.encode()[:4]
            L.append(self.cmd("InPr", struct.pack(">H", src) + l + b"\0" * (20 - len(l)) + k + b"\0" * (4 - len(k)) +
                              struct.pack(">BBHHBBBB", 0, 0, 1 if interne == 0 else 0, 1 if interne == 0 else 0, interne, 0, 0x1F, 0x03)))
        return L + self.mises_a_jour() + [self.cmd("InCm", bytes([1, 0, 0, 0]))]

    def mises_a_jour(self):
        m = self.m
        return [self.cmd("PrgI", struct.pack(">BBH", 0, 0, m.programme)), self.cmd("PrvI", struct.pack(">BBHB", 0, 0, m.preview, 0)),
                self.cmd("TrPs", struct.pack(">BBBBH", 0, 1 if m.transition else 0, 25 if m.transition else 0, 0, 5000 if m.transition else 0)),
                self.cmd("FtbS", bytes([0, 1 if m.noir else 0, 0, 0])),
                self.cmd("TlIn", struct.pack(">H", m.n) + bytes(m.tally(i) for i in range(1, m.n + 1)))]

    def diffuser(self):
        for adr, c in list(self.c.items()):
            if c["pret"]: self.envoyer(adr, self.mises_a_jour())

    def nom_client(self, adr):
        return "%s (ATEM)" % adr[0]

    def boucle(self):
        dernier_maintien = 0
        while self.m.actif:
            t = time.time()
            if t - dernier_maintien > 0.5:                     # maintien de la liaison : paquet fiable vide, toutes les 0,5 s
                dernier_maintien = t
                for adr, c in list(self.c.items()):
                    if t - c["vu"] > 5:
                        self.c.pop(adr, None); self.m.clients.pop(adr, None); self.m.noter(self.nom_client(adr), "déconnecté"); continue
                    if c["pret"]:
                        c["local"] = (c["local"] + 1) & 0x7FFF
                        try: self.s.sendto(self.entete(c, FIABLE, 12, 0, c["local"]), adr)
                        except OSError: pass
            try: data, adr = self.s.recvfrom(4096)
            except socket.timeout: continue
            except OSError: break
            if len(data) < 12: continue
            mot, sess, _ack, _, _, distant = struct.unpack(">HHHHHH", data[:12])
            drap, lng = mot >> 11, mot & 0x07FF
            if drap & SYN:                                        # bonjour d'un client : nouvelle session, réponse « accepté » (0x02)
                c = self.c[adr] = {"session": 0x8000 | random.randint(1, 0x7FFF), "local": 0, "vu": time.time(), "pret": False}
                self.s.sendto(self.entete(c, SYN, 20) + bytes([0x02, 0, 0, 0, 0, 0, 0, 0]), adr); continue
            c = self.c.get(adr)
            if not c: continue
            c["vu"] = time.time()
            if drap & ACK and not c["pret"]:                      # accusé du bonjour : on envoie tout l'état
                c["pret"] = True; self.m.clients[adr] = self.nom_client(adr); self.m.noter(self.nom_client(adr), "connecté")
                self.envoyer(adr, self.etat_complet()); continue
            if drap & FIABLE:
                self.s.sendto(self.entete(c, ACK, 12, distant), adr)
                charge = data[12:lng]; i = 0
                while i + 8 <= len(charge):
                    l = struct.unpack(">H", charge[i:i + 2])[0]
                    if l < 8: break
                    nom, d = charge[i + 4:i + 8], charge[i + 8:i + l]; i += l
                    qui = self.nom_client(adr)
                    if nom == b"CPgI" and len(d) >= 4: self.m.set_programme(struct.unpack(">H", d[2:4])[0], qui)
                    elif nom == b"CPvI" and len(d) >= 4: self.m.set_preview(struct.unpack(">H", d[2:4])[0], qui)
                    elif nom == b"DCut": self.m.cut(qui)
                    elif nom == b"DAut": self.m.auto(qui)
                    elif nom == b"FtbA": self.m.basculer_noir(qui)


# ----------------------------------------------------------------------------------------------- vMix (TCP 8099 + HTTP 8088)
class ServeurVMix:
    """API TCP de vMix : VERSION, XML, SUBSCRIBE TALLY / ACTS, FUNCTION … ; et l'API HTTP /api (XML, ?Function=…)."""

    def __init__(self, m):
        self.m = m; self.abonnes = []; self.verrou = threading.Lock()
        moi = self

        class TCP(socketserver.StreamRequestHandler):
            def handle(self):
                qui = "%s (vMix)" % self.client_address[0]; moi.m.clients[self.client_address] = qui; moi.m.noter(qui, "connecté")
                abo = {"w": self.wfile, "tally": False, "acts": False}
                with moi.verrou: moi.abonnes.append(abo)
                try:
                    self.wfile.write(b"VERSION OK 27.0.0.49\r\n")
                    for brut in self.rfile:
                        ligne = brut.decode("utf-8", "replace").strip()
                        if not ligne: continue
                        mot, _, reste = ligne.partition(" ")
                        mot = mot.upper()
                        if mot == "VERSION": self.wfile.write(b"VERSION OK 27.0.0.49\r\n")
                        elif mot == "XML":
                            x = moi.xml().encode(); self.wfile.write(b"XML %d\r\n" % len(x) + x)
                        elif mot == "TALLY": self.wfile.write(("TALLY OK %s\r\n" % moi.tally()).encode())
                        elif mot == "SUBSCRIBE":
                            k = reste.strip().upper(); abo["tally" if k == "TALLY" else "acts"] = True
                            self.wfile.write(("SUBSCRIBE OK %s\r\n" % k).encode())
                            if k == "TALLY": self.wfile.write(("TALLY OK %s\r\n" % moi.tally()).encode())
                        elif mot == "UNSUBSCRIBE": self.wfile.write(("UNSUBSCRIBE OK %s\r\n" % reste.strip().upper()).encode())
                        elif mot == "FUNCTION":
                            ok = moi.fonction(reste, qui); self.wfile.write(b"FUNCTION OK Completed\r\n" if ok else "FUNCTION ER Fonction non prise en charge par le mélangeur virtuel\r\n".encode())
                        elif mot == "QUIT": break
                        else: self.wfile.write(("%s ER Commande inconnue\r\n" % mot).encode())
                        self.wfile.flush()
                except OSError: pass
                finally:
                    with moi.verrou:
                        if abo in moi.abonnes: moi.abonnes.remove(abo)
                    moi.m.clients.pop(self.client_address, None); moi.m.noter(qui, "déconnecté")

        class HTTP(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass

            def do_GET(self):
                u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query))
                if not u.path.rstrip("/").lower().endswith("/api"): self.send_error(404); return
                if "Function" in q or "function" in q:
                    f = q.pop("Function", None) or q.pop("function")
                    moi.fonction(f + "".join(" %s=%s" % kv for kv in q.items()), "%s (vMix HTTP)" % self.client_address[0]); x = b""
                else: x = moi.xml().encode()
                self.send_response(200); self.send_header("Content-Type", "text/xml"); self.send_header("Content-Length", str(len(x))); self.end_headers(); self.wfile.write(x)

        class Srv(socketserver.ThreadingTCPServer):
            allow_reuse_address = True; daemon_threads = True
        self.tcp = Srv((m.ip, 8099), TCP); self.http = Srv((m.ip, 8088), HTTP)
        m.ecouteurs.append(self.diffuser)

    def tally(self):
        return "".join(str(self.m.tally(i)) for i in range(1, self.m.n + 1))

    def xml(self):
        m = self.m; e = html.escape
        ins = "".join('<input key="xiii-%d" number="%d" type="Capture" title="%s" shortTitle="%s" state="Running" position="0" duration="0" loop="False">%s</input>'
                      % (i, i, e(m.noms[i]), e(m.noms[i]), e(m.noms[i])) for i in range(1, m.n + 1))
        return ('<vmix><version>27.0.0.49</version><edition>4K</edition><preset></preset><inputs>%s</inputs><overlays>'
                '<overlay number="1"/><overlay number="2"/><overlay number="3"/><overlay number="4"/></overlays>'
                '<preview>%d</preview><active>%d</active><fadeToBlack>%s</fadeToBlack><transitions>'
                '<transition number="1" effect="Fade" duration="500"/><transition number="2" effect="Merge" duration="1000"/>'
                '<transition number="3" effect="Wipe" duration="1000"/><transition number="4" effect="CubeZoom" duration="1000"/></transitions>'
                '<recording>False</recording><external>False</external><streaming>False</streaming><playList>False</playList>'
                '<multiCorder>False</multiCorder><fullscreen>False</fullscreen><audio><master volume="100" muted="False" meterF1="0" meterF2="0" headphonesVolume="100"/></audio>'
                '<dynamic><input1></input1><input2></input2><input3></input3><input4></input4><value1></value1><value2></value2><value3></value3><value4></value4></dynamic></vmix>'
                % (ins, m.preview, m.programme, "True" if m.noir else "False"))

    def fonction(self, texte, qui):
        nom, _, args = texte.strip().partition(" ")
        a = dict(x.split("=", 1) for x in args.replace("&", " ").split() if "=" in x)
        try: inp = int(a.get("Input") or a.get("input") or 0)
        except ValueError: inp = 0
        n = nom.lower(); m = self.m
        if n == "cut": m.cut(qui)
        elif n in ("fade", "merge", "wipe", "zoom", "stinger1", "stinger2", "transition1", "transition2", "transition3", "transition4"): m.auto(qui, 0.5)
        elif n == "previewinput" and inp: m.set_preview(inp, qui)
        elif n in ("activeinput", "cutdirect") and inp: m.set_programme(inp, qui)
        elif n == "fadetoblack": m.basculer_noir(qui)
        else: return False
        return True

    def diffuser(self):
        t = ("TALLY OK %s\r\n" % self.tally()).encode()
        acts = ("ACTS OK Input %d 1\r\nACTS OK InputPreview %d 1\r\n" % (self.m.programme, self.m.preview)).encode()
        with self.verrou:
            for a in list(self.abonnes):
                try:
                    if a["tally"]: a["w"].write(t)
                    if a["acts"]: a["w"].write(acts)
                    a["w"].flush()
                except OSError: pass

    def boucle(self):
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.tcp.serve_forever(poll_interval=0.3)


# ----------------------------------------------------------------------------------------------- lancement
def ecouter_local(m, srv):
    """Commandes de la carte du mode Multicam (datagrammes locaux)."""
    try: os.unlink(SOCK)
    except OSError: pass
    s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM); s.bind(SOCK)
    while m.actif:
        try: t = s.recv(256).decode().split()
        except OSError: break
        if not t: continue
        if t[0] == "pgm" and len(t) > 1: m.set_programme(int(t[1]))
        elif t[0] == "pvw" and len(t) > 1: m.set_preview(int(t[1]))
        elif t[0] == "cut": m.cut()
        elif t[0] == "auto": m.auto()
        elif t[0] == "noir": m.basculer_noir()
        elif t[0] == "stop":
            m.actif = False
            if isinstance(srv, ServeurVMix): threading.Thread(target=lambda: (srv.tcp.shutdown(), srv.http.shutdown()), daemon=True).start()
            break


def adresse_propre(ip):
    """Si l'adresse demandée n'est pas encore sur ce PC, elle est ajoutée à la prise réseau le temps que le mélangeur tourne
    (le mélangeur a alors sa propre adresse, sur le même câble). Renvoie (interface, adresse) à retirer à l'arrêt, ou None."""
    if not ip: return None
    import subprocess, ipaddress
    for l in subprocess.run(["ip", "-4", "-o", "addr"], capture_output=True, text=True).stdout.splitlines():
        if l.split()[3].split("/")[0] == ip: return None
    from . import reseau as R
    dev = R.route_defaut()
    cible = ipaddress.ip_address(ip)
    for l in subprocess.run(["ip", "-4", "-o", "addr"], capture_output=True, text=True).stdout.splitlines():      # l'interface dont le réseau contient l'adresse
        f = l.split()
        if f[1] != "lo" and cible in ipaddress.ip_interface(f[3]).network: dev = f[1]; pref = ipaddress.ip_interface(f[3]).network.prefixlen; break
    else: pref = 24
    if not dev or dev == "duo": return None
    ok, _ = R.ajouter_adresse(dev, "%s/%d" % (ip, pref), garder=False)
    time.sleep(1.5 if ok else 0)
    return (dev, "%s/%d" % (ip, pref)) if ok else None


def main(argv=None):
    a = argparse.ArgumentParser(prog="xiii-melangeur")
    r = reglages()
    a.add_argument("--type", default=r["type"], choices=sorted(TYPES)); a.add_argument("--ip", default=r["ip"])
    a.add_argument("--entrees", type=int, default=r["entrees"]); a.add_argument("--nom", default=r["nom"]); a.add_argument("--stop", action="store_true")
    o = a.parse_args(argv)
    if o.stop:
        print("arrêté" if commande("stop") else "aucun mélangeur virtuel en marche"); return
    if (lire_etat() or {}).get("pid", 0) > 0: print("Un mélangeur virtuel tourne déjà (xiii-melangeur --stop pour l'arrêter)."); sys.exit(1)
    m = Melangeur(o.type, o.ip, o.entrees, o.nom)
    ajoutee = adresse_propre(o.ip)
    try: srv = ServeurATEM(m) if m.famille == "atem" else ServeurVMix(m)
    except OSError as e:
        m.erreur = ("L'adresse %s n'a pas pu être ajoutée à la carte réseau de ce PC (câble débranché ?)." % o.ip) if e.errno == 99 else \
                   ("Le port %d est déjà pris (un autre logiciel de régie ?)." % PORTS[m.famille]) if e.errno == 98 else str(e)
        if ajoutee:
            from . import reseau as R
            R.retirer_adresse(*ajoutee)
        m.publier(); print(m.erreur, file=sys.stderr)
        e_ = json.load(open(ETAT)); e_["pid"] = -1; json.dump(e_, open(ETAT, "w")); sys.exit(2)
    m.publier(); m.noter("OS XIII", "%s en écoute sur %s:%d" % (m.nom_type, o.ip or "toutes les adresses", PORTS[m.famille]))
    threading.Thread(target=ecouter_local, args=(m, srv), daemon=True).start()
    try: srv.boucle()
    except KeyboardInterrupt: pass
    finally:
        m.actif = False
        if ajoutee:
            from . import reseau as R
            R.retirer_adresse(*ajoutee)
        for f in (ETAT, SOCK):
            try: os.unlink(f)
            except OSError: pass


if __name__ == "__main__":
    main()
