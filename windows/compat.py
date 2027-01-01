# OS XIII pour Windows — ce qui change sous les applis : elles restent celles de l'OS, au mot près, et ce fichier leur répond à la place de Linux.
#   Chemins avec des « / » partout · findmnt, ip, xdg-open, notify-send, systemd-inhibit : rejoués avec Windows · prises locales · vraie relecture du disque.
# À charger avant tout module de « xiii ». Application développée par Matthieu Lamotte.
import ctypes, errno, json, ntpath, os, re, signal, socket, subprocess, sys, types
from ctypes import wintypes as W

ICI = os.path.dirname(os.path.abspath(__file__)); K = ctypes.WinDLL("kernel32", use_last_error=True); MUET = 0x08000000
K.CreateFileW.restype = W.HANDLE; K.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, ctypes.c_void_p, W.DWORD, W.DWORD, W.HANDLE]; K.CloseHandle.argtypes = [W.HANDLE]
K.OpenProcess.restype = W.HANDLE; K.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]; K.GetExitCodeProcess.argtypes = [W.HANDLE, ctypes.POINTER(W.DWORD)]

# ---------------------------------------------------------------- les chemins : « E:/Rushes/J03 », que Windows accepte et que les rapports MHL demandent
def _barres(f):
    def g(*a, **k): r = f(*a, **k); return r.replace("\\", "/") if isinstance(r, str) else r
    g.__name__ = f.__name__; return g
for _n in ("join", "normpath", "abspath", "realpath", "relpath", "dirname", "expanduser", "expandvars"): setattr(ntpath, _n, _barres(getattr(ntpath, _n)))
win = lambda p: p.replace("/", "\\")
RUN = ntpath.join(os.environ.get("TEMP") or ntpath.expanduser("~"), "XIII"); os.makedirs(RUN, exist_ok=True); os.environ["XDG_RUNTIME_DIR"] = RUN

os.environ["PATH"] = os.path.dirname(sys.executable) + ";" + os.environ.get("PATH", "")          # qrencode est livré à côté de Python

# ---------------------------------------------------------------- le système
os.getuid = lambda: 1000
os.uname = lambda: types.SimpleNamespace(sysname="Windows", nodename=socket.gethostname(), release="", version="", machine=os.environ.get("PROCESSOR_ARCHITECTURE", "AMD64"))
_kill = os.kill
def kill(pid, s):
    """« kill(pid, 0) » demande seulement si le programme vit. Sous Windows, ce même appel l'interromprait."""
    if s: return _kill(pid, s)
    h = K.OpenProcess(0x1000, False, pid); c = W.DWORD()
    if not h: raise ProcessLookupError(errno.ESRCH, "parti")
    K.GetExitCodeProcess(h, ctypes.byref(c)); K.CloseHandle(h)
    if c.value != 259: raise ProcessLookupError(errno.ESRCH, "parti")
os.kill = kill

_open = os.open
def ouvrir(p, drapeaux, *a, **k):
    """En octets, jamais en texte ; et une lecture repart du disque : ouvrir un instant le fichier sans cache vide ce que Windows en gardait en mémoire.
    Sans cela, la vérification d'une copie relirait la mémoire du PC, et non la carte ou le disque."""
    if not drapeaux & (os.O_WRONLY | os.O_RDWR):
        h = K.CreateFileW(win(os.fspath(p)), 0x80000000, 7, None, 3, 0x20000000, None)
        if h not in (None, W.HANDLE(-1).value): K.CloseHandle(h)
    return _open(p, drapeaux | os.O_BINARY, *a, **k)
os.open = ouvrir; os.posix_fadvise = lambda *a: None; os.POSIX_FADV_DONTNEED = 4

# ---------------------------------------------------------------- les disques
def disques():
    """Les disques présents : {"point", "nom", "uuid", "amovible", "systeme"}."""
    L = []; m = K.GetLogicalDrives(); sysd = (os.environ.get("SystemDrive") or "C:").upper(); K.SetErrorMode(1)          # lecteur de cartes vide : pas de fenêtre « Insérez un disque »
    for i in range(26):
        if not m >> i & 1: continue
        d = chr(65 + i) + ":"; genre = K.GetDriveTypeW(d + "\\")
        if genre not in (2, 3, 4): continue                                            # amovible, fixe, réseau
        nom, serie = ctypes.create_unicode_buffer(261), W.DWORD()
        if not K.GetVolumeInformationW(d + "\\", nom, 261, ctypes.byref(serie), None, None, None, 0): continue
        L.append({"point": d + "/", "nom": nom.value or ("Disque " + d[0]), "uuid": "%08X" % serie.value, "amovible": genre == 2, "reseau": genre == 4, "systeme": d == sysd})
    return L

def ejecter(point): subprocess.Popen(["powershell", "-NoProfile", "-Command", "(New-Object -ComObject Shell.Application).Namespace(17).ParseName('%s').InvokeVerb('Eject')" % point[:2]])

# ---------------------------------------------------------------- les programmes que les applis appellent
def _findmnt(a):
    if "-T" in a:
        p = ntpath.abspath(a[a.index("-T") + 1]); d = next((x for x in disques() if x["point"][0].upper() == p[0].upper()), None)
        return json.dumps({"filesystems": [{"uuid": d["uuid"], "source": d["point"], "target": d["point"]}]}) if d else None
    s = a[a.index("-S") + 1]; return "\n".join(x["point"] for x in disques() if s in ("UUID=" + x["uuid"], x["point"])) or None

def _ip(a):
    V = dict.fromkeys(x[4][0] for x in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)); return "\n".join("%d: eth%d    inet %s/24 scope global" % (i + 2, i, x) for i, x in enumerate(V))

BULLE = """$t=[Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime];$x=$t::GetTemplateContent(1);$n=$x.GetElementsByTagName('text');
[void]$n.Item(0).AppendChild($x.CreateTextNode($env:XIII_T));[void]$n.Item(1).AppendChild($x.CreateTextNode($env:XIII_C));$t::CreateToastNotifier('{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe').Show((New-Object Windows.UI.Notifications.ToastNotification $x))"""
def _bulle(a):
    L, i = [], 1
    while i < len(a):
        if a[i] in ("-a", "-i", "-h", "-u", "-A", "-t"): i += 2; continue
        if not a[i].startswith("-"): L.append(a[i])
        i += 1
    if not L or os.environ.get("XIII_ESSAI"): return
    Vrai(["powershell", "-NoProfile", "-Command", BULLE], env=dict(os.environ, XIII_T=L[0], XIII_C=" ".join(L[1:])), creationflags=MUET, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)

def _montrer(x):
    try: os.startfile(win(x) if not re.match(r"[a-z]{3,}:", x) else x)
    except OSError as e: print("[xiii] ouverture :", e)

APPLIS = {"xiii-" + n: n for n in ("backup", "melangeur", "tally", "renommer", "prompteur", "calculatrice")}
REPONSES = {"findmnt": _findmnt, "ip": _ip, "notify-send": lambda a: _bulle(a) or "", "xdg-open": lambda a: _montrer(a[1]) or "", "xiii-fichiers": lambda a: _montrer(a[1]) or "", "xiii-suite": lambda a: ""}
VEILLE = "import ctypes,time;ctypes.windll.kernel32.SetThreadExecutionState(0x80000001);time.sleep(10**7)"          # le PC ne s'endort pas pendant une copie

def traduire(a):
    """La commande à lancer vraiment, ou None si on a répondu ici."""
    if not isinstance(a, (list, tuple)) or not a: return a
    n = os.fspath(a[0])
    if n in REPONSES: REPONSES[n](list(a)); return None
    if n == "nice": return traduire(list(a[a.index("ffmpeg"):])) if "ffmpeg" in a else a
    if n == "systemd-inhibit": return [sys.executable, "-c", VEILLE]
    if n in APPLIS: return [sys.executable, "-X", "utf8", ntpath.join(ICI, "lancer.py"), APPLIS[n] + ("-moteur" if n == "xiii-melangeur" else "")] + list(a[1:])
    return a

Vrai = subprocess.Popen
class Popen(Vrai):
    def __init__(self, a, *r, **k):
        k.pop("start_new_session", None); k["creationflags"] = k.get("creationflags", 0) | MUET
        super().__init__(traduire(a) or [sys.executable, "-c", "pass"], *r, **k)
subprocess.Popen = Popen
_run = subprocess.run
def run(a, *r, **k):
    f = REPONSES.get(a[0]) if isinstance(a, (list, tuple)) and a else None
    if not f: return _run(a, *r, **k)
    t = f(list(a)); t2 = t or ""; return subprocess.CompletedProcess(a, 1 if t is None else 0, t2 if k.get("text") else t2.encode(), "" if k.get("text") else b"")
subprocess.run = run

# ---------------------------------------------------------------- les prises
class Prise(socket.socket):
    """Une prise locale (« AF_UNIX ») devient une prise de ce PC, dont le numéro est écrit dans le fichier. Et une adresse déjà prise est refusée, comme sous Linux :
    sous Windows, SO_REUSEADDR laisserait deux programmes sur la même porte, et l'un des deux n'entendrait rien."""
    def __init__(self, family=-1, type=-1, proto=-1, fileno=None):
        self.locale = family == 9999; super().__init__(socket.AF_INET if self.locale else family, type, proto, fileno)
    def setsockopt(self, n, o, *v):
        if n == socket.SOL_SOCKET and o == socket.SO_REUSEADDR: o, v = socket.SO_EXCLUSIVEADDRUSE, (1,)
        return super().setsockopt(n, o, *v)
    def bind(self, a):
        if not self.locale: return super().bind(a)
        super().bind(("127.0.0.1", 0)); open(a, "w").write(str(self.getsockname()[1]))
    def sendto(self, d, *a):
        if not self.locale: return super().sendto(d, *a)
        try: n = int(open(a[-1]).read())
        except (OSError, ValueError): raise OSError("personne n'écoute")
        return super().sendto(d, ("127.0.0.1", n))
socket.AF_UNIX = 9999; socket.socket = Prise
