# OS XIII — Mélangeur réseau : un mélangeur virtuel que Bitfocus Companion (et Tally XIII, les Stream Deck, les tablettes…)
# voient sur le réseau comme un vrai : Blackmagic ATEM (UDP 9910), vMix (TCP 8099 + HTTP 8088) ou OBS Studio (WebSocket 4455).
# Sert à préparer et tester une configuration Companion sans la régie, à piloter un tally de répétition, ou à piloter MELANGO XIII :
# relié à MELANGO, chaque coupe reçue ici part vers la vraie image, et le programme de MELANGO revient aux appareils connectés.
# xiii-melangeur [--type atem-mini-pro|…|vmix|obs] [--ip 192.168.1.50] [--entrees 8] [--nom "Régie"] [--id 2] [--melango [--code 1234]]
# Arrêt : xiii-melangeur --stop [--id 2]. Plusieurs mélangeurs tournent ensemble, chacun avec son numéro (--id) et son adresse.
# État : $XDG_RUNTIME_DIR/xiii-melangeur.json (et -2, -3…) · commandes locales : datagrammes sur xiii-melangeur.sock (et -2, -3…)
# Application développée par Matthieu Lamotte.
import errno, os, sys, json, socket, struct, threading, time, random, html, argparse
import http.server, socketserver, urllib.parse

RUN = os.environ.get("XDG_RUNTIME_DIR") or "/tmp"
ETAT = os.path.join(RUN, "xiii-melangeur.json")
SOCK = os.path.join(RUN, "xiii-melangeur.sock")
REGLAGES = os.path.expanduser("~/.config/xiii/melangeur.json")

# type → (nom affiché, famille, entrées, n° de modèle ATEM annoncé dans _pin)
TYPES = {"atem-mini-pro": ("ATEM Mini Pro", "atem", 4, 14), "atem-mini-extreme": ("ATEM Mini Extreme", "atem", 8, 16),
         "atem-tvs-hd": ("ATEM Television Studio HD", "atem", 8, 8), "atem-constellation-hd": ("ATEM Constellation HD 1 M/E", "atem", 10, 18),
         "vmix": ("vMix", "vmix", 8, 0), "obs": ("OBS Studio", "obs", 8, 0)}
PORTS = {"atem": 9910, "vmix": 8099, "obs": 4455}
MAXI = 8


def fichier(base, n):
    """Le premier mélangeur garde les noms d'origine ; les suivants portent leur numéro."""
    return base if n == 1 else "-%d.".join(base.rsplit(".", 1)) % n


def reglages():
    r = {"type": "atem-mini-pro", "ip": "", "entrees": 0, "nom": "Mélangeur XIII", "melango": False, "code": ""}
    try: r.update(json.load(open(REGLAGES)))
    except Exception: pass
    return r


def lire_etat(n=1):
    """État publié par le mélangeur n° n en marche (None s'il est arrêté)."""
    try: e = json.load(open(fichier(ETAT, n)))
    except Exception: return None
    if e.get("pid", 0) <= 0: return e                  # échec au démarrage : l'erreur reste lisible, rien ne tourne
    try: os.kill(e["pid"], 0); return e
    except OSError: return None


def en_marche():
    """Tous les mélangeurs qui tournent : {numéro: état}."""
    return {n: e for n in range(1, MAXI + 1) if (e := lire_etat(n)) and e.get("pid", 0) > 0}


def libre(L=None):
    """Premier numéro disponible, ou None."""
    L = en_marche() if L is None else L
    return next((n for n in range(1, MAXI + 1) if n not in L), None)


def commande(txt, n=1):
    """Envoie une commande locale au mélangeur n° n : « pgm 2 », « pvw 3 », « cut », « auto », « noir », « stop »."""
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM); s.sendto(txt.encode(), fichier(SOCK, n)); s.close(); return True
    except OSError: return False


class Melangeur:
    """État commun (programme, preview, noir, transition) et publication ; les protocoles s'y branchent."""

    def __init__(self, cle, ip, n, nom, numero=1):
        self.numero = numero; self.pont = None        # numero : plusieurs mélangeurs à la fois ; pont : liaison avec MELANGO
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
             "transition": self.transition, "clients": sorted(self.clients.values()), "journal": self.journal, "erreur": self.erreur,
             "numero": self.numero, "melango": self.pont.etat if self.pont else None}
        f_ = fichier(ETAT, self.numero); t = "%s.%d.tmp" % (f_, threading.get_ident())
        with open(t, "w") as f: json.dump(e, f)
        os.replace(t, f_)

    def vers_melango(self, action):
        if self.pont: self.pont.envoyer(action)

    def changer(self):
        for f in self.ecouteurs:
            try: f()
            except Exception: pass
        self.publier()

    # --- actions (venues du réseau ou de la carte du mode Multicam)
    def set_programme(self, s, qui="local"):
        with self.verrou: self.programme = s
        self.vers_melango("pgm:in%d" % s)
        self.noter(qui, "Programme → %s" % self.noms.get(s, s)); self.changer()

    def set_preview(self, s, qui="local"):
        with self.verrou: self.preview = s
        self.vers_melango("pvw:in%d" % s)
        self.noter(qui, "Preview → %s" % self.noms.get(s, s)); self.changer()

    def cut(self, qui="local"):
        with self.verrou: self.programme, self.preview = self.preview, self.programme
        self.vers_melango("take"); self.noter(qui, "CUT"); self.changer()

    def auto(self, qui="local", duree=1.0):
        if self.pont:                       # MELANGO fait la vraie transition, à sa durée, et renvoie le résultat
            self.vers_melango("auto"); self.noter(qui, "AUTO"); return
        def fil():
            with self.verrou: self.transition = True
            self.changer(); time.sleep(duree)
            with self.verrou: self.programme, self.preview = self.preview, self.programme; self.transition = False
            self.changer()
        self.noter(qui, "AUTO"); threading.Thread(target=fil, daemon=True).start()

    def basculer_noir(self, qui="local"):
        with self.verrou: self.noir = not self.noir
        self.vers_melango("ftb")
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


# ----------------------------------------------------------------------------------------------- OBS (WebSocket 4455)
class ServeurOBS:
    """obs-websocket v5 : une scène par caméra et une scène « Noir », mode studio toujours actif. Sans mot de passe, comme un OBS réglé ainsi.
    Texte (JSON) ou binaire (msgpack), au choix du client. Ce qu'un mélangeur n'a pas (filtres, sons, enregistrement) répond « vide » ou « non pris en charge »."""
    NOIR = "Noir"
    # réponses fixes : ce que Companion et les Stream Deck demandent en se connectant
    FIXES = {"GetStats": {"cpuUsage": 1.0, "memoryUsage": 100.0, "availableDiskSpace": 100000.0, "activeFps": 25.0, "averageFrameRenderTime": 1.0, "renderSkippedFrames": 0, "renderTotalFrames": 1,
                          "outputSkippedFrames": 0, "outputTotalFrames": 1, "webSocketSessionIncomingMessages": 1, "webSocketSessionOutgoingMessages": 1},
             "GetStudioModeEnabled": {"studioModeEnabled": True}, "SetStudioModeEnabled": {}, "SetCurrentSceneTransitionDuration": {}, "SetCurrentSceneTransition": {},
             "GetSceneTransitionList": {"currentSceneTransitionName": "Fondu", "currentSceneTransitionKind": "fade_transition", "transitions": [
                 {"transitionName": n, "transitionKind": k, "transitionFixed": k == "cut_transition", "transitionConfigurable": False} for n, k in (("Coupe", "cut_transition"), ("Fondu", "fade_transition"))]},
             "GetCurrentSceneTransition": {"transitionName": "Fondu", "transitionKind": "fade_transition", "transitionFixed": False, "transitionDuration": 500, "transitionConfigurable": False, "transitionSettings": None},
             "GetStreamStatus": {"outputActive": False, "outputReconnecting": False, "outputTimecode": "00:00:00.000", "outputDuration": 0, "outputCongestion": 0, "outputBytes": 0, "outputSkippedFrames": 0, "outputTotalFrames": 0},
             "GetRecordStatus": {"outputActive": False, "outputPaused": False, "outputTimecode": "00:00:00.000", "outputDuration": 0, "outputBytes": 0},
             "GetReplayBufferStatus": {"outputActive": False}, "GetVirtualCamStatus": {"outputActive": False}, "GetInputList": {"inputs": []}, "GetInputKindList": {"inputKinds": []},
             "GetSceneItemList": {"sceneItems": []}, "GetGroupSceneItemList": {"sceneItems": []}, "GetGroupList": {"groups": []}, "GetSpecialInputs": {}, "GetHotkeyList": {"hotkeys": []}, "GetOutputList": {"outputs": []},
             "GetSourceFilterList": {"filters": []}, "GetSourceFilterKindList": {"sourceFilterKinds": []}, "GetTransitionKindList": {"transitionKinds": ["cut_transition", "fade_transition"]}, "GetMonitorList": {"monitors": []},
             "GetProfileList": {"currentProfileName": "XIII", "profiles": ["XIII"]}, "GetSceneCollectionList": {"currentSceneCollectionName": "XIII", "sceneCollections": ["XIII"]},
             "GetVideoSettings": {"fpsNumerator": 25, "fpsDenominator": 1, "baseWidth": 1920, "baseHeight": 1080, "outputWidth": 1920, "outputHeight": 1080},
             "GetStreamServiceSettings": {"streamServiceType": "rtmp_common", "streamServiceSettings": {}}, "GetRecordDirectory": {"recordDirectory": ""}}
    ACTIONS = ("GetVersion", "GetSceneList", "GetCurrentProgramScene", "SetCurrentProgramScene", "GetCurrentPreviewScene", "SetCurrentPreviewScene", "TriggerStudioModeTransition")

    def __init__(self, m):
        self.m = m; self.abonnes = []; self.verrou = threading.Lock(); self.vu = self.scenes_air() + (False,); moi = self

        class TCP(socketserver.StreamRequestHandler):
            def handle(self):
                try: moi.client(self)
                except (OSError, ValueError, LookupError): pass

        class Srv(socketserver.ThreadingTCPServer):
            allow_reuse_address = True; daemon_threads = True
        self.tcp = Srv((m.ip, 4455), TCP); m.ecouteurs.append(self.diffuser)

    def scenes_air(self): return self.nom(self.m.programme, self.m.noir), self.nom(self.m.preview)
    def nom(self, i, noir=False): return self.NOIR if noir or i not in self.m.noms else self.m.noms[i]
    def numero(self, d):
        """Entrée visée par une requête (nom ou identifiant de scène) ; 0 = Noir ; None = inconnue."""
        for i, n in [(0, self.NOIR)] + list(self.m.noms.items()):
            if d.get("sceneName") == n or d.get("sceneUuid") == self.uuid(i): return i
    @staticmethod
    def uuid(i): return "00000000-0000-4000-8000-%012d" % i

    def client(self, h):
        import base64, hashlib
        from .tally_moteur import WS
        tete = {}; h.rfile.readline(1000)
        while (l := h.rfile.readline(4000).decode("latin-1").strip()): k, _, v = l.partition(":"); tete[k.lower()] = v.strip()
        cle = tete.get("sec-websocket-key")
        if not cle: h.wfile.write(b"HTTP/1.1 426 Upgrade Required\r\nConnection: close\r\n\r\n"); return
        proto = [x.strip() for x in tete.get("sec-websocket-protocol", "").split(",") if x.strip()]; mp = "obswebsocket.msgpack" in proto[:1]
        if mp:
            try: import msgpack
            except ImportError: mp = False
        choisi = "obswebsocket.msgpack" if mp else "obswebsocket.json" if "obswebsocket.json" in proto else ""
        h.wfile.write(("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: %s\r\n%s\r\n" % (
            base64.b64encode(hashlib.sha1((cle + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode(), "Sec-WebSocket-Protocol: %s\r\n" % choisi if choisi else "")).encode()); h.wfile.flush()
        h.connection.settimeout(None); ws = WS(h.connection); dire = lambda op, d: ws.envoyer(msgpack.packb({"op": op, "d": d}) if mp else json.dumps({"op": op, "d": d}).encode(), 2 if mp else 1)
        qui = "%s (OBS)" % h.client_address[0]; abo = {"dire": dire, "masque": 0}
        dire(0, {"obsStudioVersion": "31.0.0", "obsWebSocketVersion": "5.5.4", "rpcVersion": 1})
        try:
            while self.m.actif:
                op, brut = ws.lire()
                if op == 8: break
                if op == 9: ws.envoyer(brut, 10); continue
                if op not in (1, 2): continue
                x = msgpack.unpackb(brut) if mp else json.loads(brut); d = x.get("d") or {}
                if x.get("op") in (1, 3):                   # présentation : le client dit quels événements il veut
                    abo["masque"] = d.get("eventSubscriptions", 2047); dire(2, {"negotiatedRpcVersion": 1})
                    if abo not in self.abonnes: self.abonnes.append(abo); self.m.clients[h.client_address] = qui; self.m.noter(qui, "connecté")
                elif abo not in self.abonnes: continue
                elif x.get("op") == 6: dire(7, dict(self.requete(d, qui), requestId=d.get("requestId")))
                elif x.get("op") == 8: dire(9, {"requestId": d.get("requestId"), "results": [dict(self.requete(r, qui), **({"requestId": r["requestId"]} if "requestId" in r else {})) for r in d.get("requests") or []]})
        finally:
            if abo in self.abonnes: self.abonnes.remove(abo); self.m.clients.pop(h.client_address, None); self.m.noter(qui, "déconnecté")

    def requete(self, r, qui):
        t = r.get("requestType"); d = r.get("requestData") or {}; m = self.m; bien = lambda x=None: {"requestType": t, "requestStatus": {"result": True, "code": 100}, **({"responseData": x} if x else {})}
        non = lambda c, txt: {"requestType": t, "requestStatus": {"result": False, "code": c, "comment": txt}}
        if t in self.FIXES: return bien(self.FIXES[t])
        air, prep = self.scenes_air(); num = lambda n: next((i for i, x in m.noms.items() if x == n), 0)
        if t == "GetVersion": return bien({"obsVersion": "31.0.0", "obsWebSocketVersion": "5.5.4", "rpcVersion": 1, "availableRequests": sorted(self.FIXES) + list(self.ACTIONS), "supportedImageFormats": ["png"], "platform": "linux", "platformDescription": "OS XIII"})
        if t == "GetSceneList":
            S_ = list(m.noms.items()) + [(0, self.NOIR)]      # OBS donne ses scènes de bas en haut
            return bien({"currentProgramSceneName": air, "currentProgramSceneUuid": self.uuid(num(air)), "currentPreviewSceneName": prep, "currentPreviewSceneUuid": self.uuid(num(prep)),
                         "scenes": [{"sceneIndex": k, "sceneName": n, "sceneUuid": self.uuid(i)} for k, (i, n) in enumerate(reversed(S_))]})
        if t == "GetCurrentProgramScene": return bien({"sceneName": air, "sceneUuid": self.uuid(num(air)), "currentProgramSceneName": air, "currentProgramSceneUuid": self.uuid(num(air))})
        if t == "GetCurrentPreviewScene": return bien({"sceneName": prep, "sceneUuid": self.uuid(num(prep)), "currentPreviewSceneName": prep, "currentPreviewSceneUuid": self.uuid(num(prep))})
        if t == "TriggerStudioModeTransition": m.auto(qui, 0.5); return bien()
        if t in ("SetCurrentProgramScene", "SetCurrentPreviewScene"):
            i = self.numero(d)
            if i is None: return non(600, "Aucune scène de ce nom")
            if t == "SetCurrentPreviewScene":
                if i: m.set_preview(i, qui)
                return bien() if i else non(604, "Le noir se met directement au programme")
            if bool(i) == m.noir: m.basculer_noir(qui)       # la scène « Noir » est le fondu au noir du mélangeur
            if i and i != m.programme: m.set_programme(i, qui)
            return bien()
        return non(204, "Non pris en charge par le mélangeur virtuel")

    def diffuser(self):
        with self.verrou:
            air, prep = self.scenes_air(); a0, p0, tr0 = self.vu; self.vu = (air, prep, self.m.transition); E = []; num = lambda n: next((i for i, x in self.m.noms.items() if x == n), 0)
            if self.m.transition and not tr0: E.append(("SceneTransitionStarted", 16, {"transitionName": "Fondu", "transitionUuid": self.uuid(900)}))
            if tr0 and not self.m.transition: E.append(("SceneTransitionEnded", 16, {"transitionName": "Fondu", "transitionUuid": self.uuid(900)}))
            if air != a0: E.append(("CurrentProgramSceneChanged", 4, {"sceneName": air, "sceneUuid": self.uuid(num(air))}))
            if prep != p0: E.append(("CurrentPreviewSceneChanged", 4, {"sceneName": prep, "sceneUuid": self.uuid(num(prep))}))
            for a in list(self.abonnes):
                for n, bit, d in E:
                    if a["masque"] & bit: a["dire"](5, {"eventType": n, "eventIntent": bit, "eventData": d})

    def boucle(self): self.tcp.serve_forever(poll_interval=0.3)


# ----------------------------------------------------------------------------------------------- liaison avec MELANGO XIII
class PontMELANGO(threading.Thread):
    """MELANGO, télécommande autorisée (Sorties › Télécommande web), parle par le module NDI XIII. Les ordres partent par son API HTTP ;
    son état (noms, programme, preview) revient par le relais : ce sont les mêmes voies que la télécommande du téléphone."""

    def __init__(self, m, code="", port=8787):
        super().__init__(daemon=True); self.m = m; self.code = code; self.port = port; self.etat = "attente"; self.file = []; self.signal = threading.Condition(); m.pont = self
        threading.Thread(target=self.expedier, daemon=True).start()

    def dire(self, e):
        if e != self.etat: self.etat = e; self.m.noter("MELANGO", {"relie": "relié", "attente": "ne répond plus", "code": "code refusé"}.get(e, e))

    def envoyer(self, action):
        with self.signal: self.file.append(action); self.signal.notify()

    def expedier(self):
        """Dans l'ordre des appuis, l'un après l'autre."""
        import urllib.request
        while self.m.actif:
            with self.signal:
                while not self.file: self.signal.wait(2)
                a = self.file.pop(0)
            try:
                r = json.load(urllib.request.urlopen("http://127.0.0.1:%d/__melango?%s" % (self.port, urllib.parse.urlencode(dict({"a": a}, **({"pin": self.code} if self.code else {})))), timeout=2))
                if not r.get("ok"): self.m.noter("MELANGO", r.get("err") or "refus")
            except (OSError, ValueError): self.dire("attente")

    def run(self):
        import base64
        from .tally_moteur import WS
        while self.m.actif:
            try:
                s = socket.create_connection(("127.0.0.1", self.port), timeout=3)
                try:
                    s.sendall(("GET /?room=melango-remote&role=out HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n"
                               % (self.port, base64.b64encode(os.urandom(16)).decode())).encode()); h = b""
                    while b"\r\n\r\n" not in h:
                        if not (c := s.recv(1)): raise ConnectionError
                        h += c
                    if b" 101 " not in h.split(b"\r\n")[0]: raise ConnectionError
                    ws = WS(s, client=True); s.settimeout(9)           # MELANGO se rappelle toutes les 3 s : 9 s de silence, il est fermé
                    while self.m.actif:
                        op, d = ws.lire()
                        if op == 8: break
                        if op == 9: ws.envoyer(d, 10)
                        elif op == 1: self.recevoir(json.loads(d))
                finally: s.close()
            except (OSError, ValueError, ConnectionError): pass
            self.dire("attente"); time.sleep(2)

    def recevoir(self, x):
        if x.get("k") != "state" or not x.get("remote"): return
        if x.get("lock") and self.code == "": self.dire("code")
        else: self.dire("relie")
        m = self.m; num = lambda a: int(a[2:]) if a[:2] == "in" and a[2:].isdigit() else 0; pgm = pvw = None; noms = {}
        for g in x.get("groups") or []:
            for it in g.get("items") or [] if g.get("id") == "bus" else []:
                bus, _, src = (it.get("a") or "").partition(":")
                if bus == "pvw" and num(src): noms[num(src)] = it.get("n") or "Caméra %d" % num(src)
                if bus == "pvw" and it.get("c") == "pv": pvw = num(src)
                if bus == "pgm" and it.get("c") == "pg": pgm = num(src)
        with m.verrou:
            neuf = {i: noms.get(i, m.noms[i]) for i in m.noms}; avant = (m.programme, m.preview, m.noms)
            # une source qui n'est pas une caméra (lecteur, habillage) vaut 0 : aucune caméra n'est à l'antenne
            m.programme, m.preview, m.noms = m.programme if pgm is None else pgm, m.preview if pvw is None else pvw, neuf
            change = avant != (m.programme, m.preview, m.noms)
        if change: m.changer()


# ----------------------------------------------------------------------------------------------- lancement
def ecouter_local(m, srv):
    """Commandes de la carte du mode Multicam (datagrammes locaux)."""
    try: os.unlink(fichier(SOCK, m.numero))
    except OSError: pass
    s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM); s.bind(fichier(SOCK, m.numero))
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
            if hasattr(srv, "tcp"): threading.Thread(target=lambda: [x.shutdown() for x in (srv.tcp, getattr(srv, "http", None)) if x], daemon=True).start()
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
    a.add_argument("--id", type=int, default=0, choices=range(1, MAXI + 1)); a.add_argument("--melango", action="store_true"); a.add_argument("--code", default="")
    o = a.parse_args(argv); L = en_marche()
    if o.stop:
        faits = [n for n in ([o.id] if o.id else L) if commande("stop", n)]; print("arrêté" if faits else "aucun mélangeur virtuel en marche"); return
    n = o.id or libre(L); famille = TYPES[o.type][1]
    if not n or n in L: print("Ce mélangeur tourne déjà (xiii-melangeur --stop pour l'arrêter)." if n else "%d mélangeurs tournent déjà." % MAXI); sys.exit(1)
    m = Melangeur(o.type, o.ip, o.entrees, o.nom, n); ETAT_, SOCK_ = fichier(ETAT, n), fichier(SOCK, n)
    if any(e["famille"] == famille and (e["ip"] == (o.ip or "toutes")) for e in L.values()):      # en UDP, le système accepterait deux ATEM à la même adresse
        m.erreur = "Un %s tourne déjà à cette adresse. Donnez une autre adresse IP à celui-ci." % m.nom_type; m.publier(); print(m.erreur, file=sys.stderr)
        e_ = json.load(open(ETAT_)); e_["pid"] = -1; json.dump(e_, open(ETAT_, "w")); sys.exit(2)
    ajoutee = adresse_propre(o.ip)
    try: srv = {"atem": ServeurATEM, "vmix": ServeurVMix, "obs": ServeurOBS}[m.famille](m)
    except OSError as e:
        m.erreur = ("L'adresse %s n'a pas pu être ajoutée à la carte réseau de ce PC (câble débranché ?)." % o.ip) if e.errno == errno.EADDRNOTAVAIL else \
                   ("Le port %d est déjà pris (un autre logiciel de régie ?)." % PORTS[m.famille]) if e.errno == errno.EADDRINUSE else str(e)
        if ajoutee:
            from . import reseau as R
            R.retirer_adresse(*ajoutee)
        m.publier(); print(m.erreur, file=sys.stderr)
        e_ = json.load(open(ETAT_)); e_["pid"] = -1; json.dump(e_, open(ETAT_, "w")); sys.exit(2)
    if o.melango: PontMELANGO(m, o.code).start()
    m.publier(); m.noter("OS XIII", "%s en écoute sur %s:%d" % (m.nom_type, o.ip or "toutes les adresses", PORTS[m.famille]))
    threading.Thread(target=ecouter_local, args=(m, srv), daemon=True).start()
    try: srv.boucle()
    except KeyboardInterrupt: pass
    finally:
        m.actif = False
        if ajoutee:
            from . import reseau as R
            R.retirer_adresse(*ajoutee)
        for f in (ETAT_, SOCK_):
            try: os.unlink(f)
            except OSError: pass


if __name__ == "__main__":
    main()
