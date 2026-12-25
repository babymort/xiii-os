# OS XIII — voir l'écran de ce PC et prendre la main depuis la page (GD9).
#   image()  : l'écran en JPEG, par grim, dès qu'il a changé.        agir() : souris et clavier.
# Coupé tant que la personne ne l'a pas permis dans Paramètres (« voir » ou « main »). Le PC prévient à chaque fois qu'un appareil regarde, avec un bouton Couper.
# La souris parle directement à labwc (protocole wlr-virtual-pointer, écrit ici : aucune dépendance) ; le clavier passe par wtype, le texte par son entrée,
# jamais en argument : un mot de passe ne se lit pas dans la liste des processus.
# Application développée par Matthieu Lamotte.
import glob, hashlib, os, re, shutil, socket, struct, subprocess, threading, time
from . import gustave as G

MODES = {"non": "Jamais", "voir": "Voir l'écran", "main": "Voir et prendre la main"}
TOUCHES = {"Return", "BackSpace", "Tab", "Escape", "Delete", "Insert", "Left", "Right", "Up", "Down", "Home", "End", "Prior", "Next", "space", "Menu", "Print"} | {"F%d" % i for i in range(1, 13)}
AVEC = ("ctrl", "alt", "shift", "logo")
BOUTONS = (0x110, 0x111, 0x112)                                      # gauche, droit, milieu
_verrou = threading.Lock(); _souris = threading.RLock(); _s = {"p": None, "cle": None, "tenus": set(), "garde": None}; _vus = {}

class Pas(Exception): "Pourquoi l'écran n'est pas disponible, à montrer tel quel."

def mode():
    m = G.reglage().get("ecran_distance"); return m if m in MODES else "non"

def prise():
    """La prise du bureau ouvert, ou None (session fermée)."""
    d = os.environ.get("XDG_RUNTIME_DIR") or "/run/user/%d" % os.getuid(); L = [os.environ.get("WAYLAND_DISPLAY") or ""] + sorted(os.path.basename(x) for x in glob.glob(d + "/wayland-*") if not x.endswith(".lock"))
    for n in filter(None, L):
        try:
            with socket.socket(socket.AF_UNIX) as s: s.settimeout(1); s.connect(os.path.join(d, n)); return os.path.join(d, n)
        except OSError: pass

def _env():
    p = prise()
    if not p: raise Pas("Aucune session n'est ouverte sur ce PC : il n'y a pas d'écran à montrer")
    return dict(os.environ, WAYLAND_DISPLAY=os.path.basename(p), XDG_RUNTIME_DIR=os.path.dirname(p))

def permis(quoi="voir"):
    m = mode()
    if m == "non" or quoi == "main" and m != "main": raise Pas("Ce PC ne le permet pas. Ça se règle devant lui : GUSTAVE › Réglages › Téléphone et accès à distance")

def sorties():
    """Les noms des écrans allumés."""
    import json
    try: return [e["name"] for e in json.loads(subprocess.run(["wlr-randr", "--json"], env=_env(), capture_output=True, text=True, timeout=5).stdout) if e.get("enabled", True)]
    except (OSError, ValueError, KeyError, subprocess.SubprocessError): return []

# --- voir
def prevenir(qui, quoi):
    """Une fois par visite : le journal, et une notification sur ce PC, avec de quoi couper."""
    from . import accords as A
    k = (qui, quoi); neuf = time.time() - _vus.get(k, 0) > 90; _vus[k] = time.time()
    if not neuf: return
    A.noter(qui, "Écran regardé" if quoi == "voir" else "Prise en main")
    def dire():
        try: r = subprocess.run(["notify-send", "-a", "GUSTAVE", "-i", "xiii-gustave", "--wait", "-A", "couper=Couper", "%s %s" % (qui, "voit cet écran" if quoi == "voir" else "a pris la main"), "Ce n'est pas vous ? Coupez : l'écran ne se montrera plus jusqu'à ce que vous le permettiez de nouveau."], capture_output=True, text=True, timeout=600).stdout.strip()
        except (OSError, subprocess.SubprocessError): return
        if r == "couper": G.regler(ecran_distance="non"); lacher()
    threading.Thread(target=dire, daemon=True).start()

def photo(sortie="", echelle=0, png=False):
    """PNG à garder, ou pixels bruts réduits."""
    c = ["grim", "-c", "-t", "png" if png else "ppm"]                # le grim de Debian est construit sans JPEG
    if re.fullmatch(r"[\w.-]{1,40}", sortie or ""): c += ["-o", sortie]
    if echelle and not png: c += ["-s", "%.3f" % echelle]
    try: r = subprocess.run(c + ["-"], env=_env(), capture_output=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired): raise Pas("La capture de l'écran ne répond pas")
    if r.returncode or not r.stdout: raise Pas("Cet écran ne se laisse pas photographier" + (" : " + r.stderr.decode(errors="replace").strip()[:120] if r.stderr else ""))
    return r.stdout

def jpeg(ppm, qualite=62):
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    l = GdkPixbuf.PixbufLoader.new_with_type("pnm"); l.write(ppm); l.close(); return bytes(l.get_pixbuf().save_to_bufferv("jpeg", ["quality"], [str(qualite)])[1])

def image(sortie="", echelle=.6, vu="", attente=2.0):
    """(JPEG, empreinte) dès que l'écran diffère de « vu », ou None s'il n'a pas bougé. Une photo à la fois : c'est le processeur qui travaille."""
    fin = time.time() + attente; echelle = max(.2, min(1.0, echelle))
    while True:
        with _verrou: t = time.time(); b = photo(sortie, echelle)
        h = hashlib.blake2b(b, digest_size=8).hexdigest()
        if h != vu: return jpeg(b), h
        if time.time() > fin: return None
        time.sleep(max(.12, time.time() - t))                        # jamais plus de la moitié du temps à photographier

# --- la souris : le strict nécessaire du protocole Wayland
def _mot(*a):
    b = b""
    for x in a:
        if isinstance(x, str): t = x.encode() + b"\0"; b += struct.pack("=I", len(t)) + t + b"\0" * (-len(t) % 4)
        else: b += struct.pack("=i" if x < 0 else "=I", x)
    return b

class Souris:
    """Une souris virtuelle posée sur un écran. Les positions vont de 0 à 65535, quelle que soit sa taille."""
    def __init__(self, chemin, sortie=""):
        self.s = socket.socket(socket.AF_UNIX); self.s.settimeout(5); self.s.connect(chemin); self.b = b""; self.t0 = time.monotonic(); G_ = {}; self.n = 2
        self.dire(1, 1, 2); sync = self.neuf(); self.dire(1, 0, sync); noms = {}
        def tour(fin):
            while True:
                o, code, d = self.lire()
                if o == 1 and code == 0: raise OSError("le bureau a refusé la souris")
                if o == 2 and code == 0: n, l = struct.unpack_from("=II", d); i = d[8:8 + l - 1].decode(); v, = struct.unpack_from("=I", d, 8 + (l + 3) // 4 * 4); G_.setdefault(i, []).append((n, v))
                if o in ecrans and code == 4: noms[d[4:4 + struct.unpack_from("=I", d)[0] - 1].decode()] = o
                if o == fin: return
        ecrans = set(); tour(sync)
        if "zwlr_virtual_pointer_manager_v1" not in G_ or "wl_seat" not in G_: raise Pas("Ce bureau n'accepte pas de souris à distance")
        def lier(i, v): n, w = G_[i][0] if isinstance(i, str) else i[1]; i = i if isinstance(i, str) else i[0]; k = self.neuf(); self.dire(2, 0, n, i, min(v, w), k); return k, min(v, w)
        for x in G_.get("wl_output", []): ecrans.add(lier(("wl_output", x), 4)[0])
        siege = lier("wl_seat", 1)[0]; gere, v = lier("zwlr_virtual_pointer_manager_v1", 2); sync = self.neuf(); self.dire(1, 0, sync); tour(sync); self.p = self.neuf(); o = noms.get(sortie) or (min(ecrans) if ecrans else 0)
        if v > 1 and o: self.dire(gere, 2, siege, o, self.p)
        else: self.dire(gere, 0, siege, self.p)
        sync = self.neuf(); self.dire(1, 0, sync); tour(sync)
    def neuf(self): self.n += 1; return self.n
    def dire(self, o, code, *a): c = _mot(*a); self.s.sendall(struct.pack("=II", o, (len(c) + 8) << 16 | code) + c)
    def lire(self):
        while len(self.b) < 8 or len(self.b) < struct.unpack_from("=I", self.b, 4)[0] >> 16:
            x = self.s.recv(65536)
            if not x: raise OSError("le bureau a fermé la liaison")
            self.b += x
        o, m = struct.unpack_from("=II", self.b); n = m >> 16; d, self.b = self.b[8:n], self.b[n:]; return o, m & 0xffff, d
    def vider(self):
        """Ce que le bureau nous dit et dont on n'a pas besoin."""
        self.s.setblocking(False)
        try:
            while self.s.recv(65536): pass
        except BlockingIOError: pass
        finally: self.s.settimeout(5)
        self.b = b""
    def t(self): return int((time.monotonic() - self.t0) * 1000) & 0xffffffff
    def aller(self, x, y): self.dire(self.p, 1, self.t(), x, y, 65535, 65535); self.dire(self.p, 4)
    def bouton(self, b, on): self.dire(self.p, 2, self.t(), b, int(on)); self.dire(self.p, 4)
    def molette(self, crans, axe=0): self.dire(self.p, 5, 0); self.dire(self.p, 7, self.t(), axe, crans * 15 * 256, crans); self.dire(self.p, 4)
    def fermer(self):
        """Attend que le bureau ait tout lu : une liaison coupée trop tôt lui fait oublier les derniers gestes."""
        try:
            self.s.settimeout(1); k = self.neuf(); self.dire(1, 0, k)
            while self.lire()[0] != k: pass
        except OSError: pass
        self.s.close()

def _pointeur(sortie):
    c = prise()
    if not c: raise Pas("Aucune session n'est ouverte sur ce PC")
    if _s["p"] and _s["cle"] == (c, sortie):
        try: _s["p"].vider(); return _s["p"]
        except OSError: pass
    lacher(); _s.update(p=Souris(c, sortie), cle=(c, sortie)); time.sleep(.2); return _s["p"]        # PC sans souris branchée : les fenêtres découvrent celle-ci, le premier clic se perdrait

def lacher():
    """Relâche les boutons et retire la souris : la page a disparu, ou on a coupé."""
    with _souris:
        p = _s["p"]
        if p:
            try: [p.bouton(b, 0) for b in _s["tenus"]]
            except OSError: pass
            p.fermer()
        _s.update(p=None, cle=None, tenus=set())

def taper(texte="", touche="", avec=()):
    if texte: c, i = ["wtype", "-"], texte[:4000]
    else:
        avec = [a for a in AVEC if a in avec]
        if touche not in TOUCHES and not (avec and re.fullmatch(r"[a-z0-9]", touche)): return
        c = ["wtype"] + [x for a in avec for x in ("-M", a)] + ["-k", touche] + [x for a in reversed(avec) for x in ("-m", a)]; i = ""
    try: r = subprocess.run(c, env=_env(), input=i, text=True, capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired): raise Pas("Le clavier à distance ne répond pas")
    if r.returncode: raise Pas("Cette fenêtre refuse le clavier à distance")

def agir(gestes, sortie=""):
    """Suite de gestes, dans l'ordre : ["m", x, y], ["b", bouton 0 à 2, 0 ou 1], ["r", crans, axe], ["t", texte], ["k", touche, [avec]]."""
    permis("main"); n = lambda v, a, b: max(a, min(b, int(v)))
    with _souris:
        try:
            for g in gestes[:200]:
                if g[0] == "m": _pointeur(sortie).aller(n(g[1], 0, 65535), n(g[2], 0, 65535))
                elif g[0] == "b": b = BOUTONS[n(g[1], 0, 2)]; _pointeur(sortie).bouton(b, bool(g[2])); (_s["tenus"].add if g[2] else _s["tenus"].discard)(b)
                elif g[0] == "r": _pointeur(sortie).molette(n(g[1], -10, 10), n(g[2], 0, 1))
                elif g[0] == "t": taper(texte=str(g[1]))
                elif g[0] == "k": taper(touche=str(g[1]), avec=g[2] if len(g) > 2 and isinstance(g[2], list) else ())
        except (IndexError, TypeError, ValueError, KeyError): raise Pas("Geste illisible")
        except OSError: lacher(); raise Pas("Le bureau a refusé la souris")
        if _s["garde"]: _s["garde"].cancel()
        _s["garde"] = threading.Timer(20, lacher); _s["garde"].daemon = True; _s["garde"].start()        # page disparue bouton enfoncé : il ne le reste pas
