# OS XIII — le PC reste éveillé pendant que GUSTAVE travaille (T7), et se rendort comme d'habitude dès que c'est fini. L'écran, lui, peut s'éteindre.
#   avec veillee.pendant("Réponse en cours") : …
# Linux : systemd-inhibit. Windows : SetThreadExecutionState. Mac : caffeinate. Se coupe seul après six heures, et sur batterie faible. Application développée par Matthieu Lamotte.
import contextlib, glob, subprocess, sys, threading, time
MAXI, BATTERIE = 6 * 3600, 20
_c = threading.Condition(); _n = [0]; _fil = [None]; _debut = [0.0]

def voulue():
    from . import gustave as G
    return G.reglage().get("eveil", True) is not False
def batterie():
    """Pourcentage restant si le PC n'est pas branché, sinon None."""
    try:
        if sys.platform == "win32":
            import ctypes
            b = (ctypes.c_ubyte * 12)(); return b[2] if ctypes.windll.kernel32.GetSystemPowerStatus(b) and b[0] == 0 and b[2] <= 100 else None
        if sys.platform == "darwin": t = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True, timeout=5).stdout; import re; m = re.search(r"(\d+)%", t); return int(m.group(1)) if m and "Battery Power" in t else None
        if any(open(p).read().strip() == "1" for p in glob.glob("/sys/class/power_supply/*/online")): return None
        L = [int(open(p).read()) for p in glob.glob("/sys/class/power_supply/BAT*/capacity")]; return min(L) if L else None
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError): return None
def _poser():
    """Demande au système de ne pas dormir. Rend de quoi l'annuler."""
    if sys.platform == "win32":
        import ctypes
        f = ctypes.windll.kernel32.SetThreadExecutionState; f(0x80000001); return lambda: f(0x80000000)          # vaut pour ce fil d'exécution : il pose et retire
    cmd = ["caffeinate", "-i"] if sys.platform == "darwin" else ["systemd-inhibit", "--what=sleep:idle", "--who=GUSTAVE", "--why=GUSTAVE travaille", "--mode=block", "sleep", str(MAXI)]
    try: p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError: return lambda: None
    def oter(): p.terminate(); p.wait(5)
    return oter
def _tenir():
    oter = None; tour = 0
    while True:
        with _c:
            if not _n[0]: _c.wait(4)                                  # quelques secondes de marge : une question en suit souvent une autre
            if not _n[0]: _fil[0] = None; break
        b = batterie() if tour % 6 == 0 else None; tour += 1
        if b is not None and b <= BATTERIE or time.time() - _debut[0] > MAXI: oter and oter(); oter = None
        elif not oter: oter = _poser()
        with _c: _c.wait(10)
    if oter: oter()
@contextlib.contextmanager
def pendant(_quoi=""):
    ok = False
    try: ok = voulue()
    except Exception: pass
    if ok:
        with _c:
            if not _n[0]: _debut[0] = time.time()
            _n[0] += 1
            if not _fil[0]: _fil[0] = threading.Thread(target=_tenir, daemon=True); _fil[0].start()
            _c.notify_all()
    try: yield
    finally:
        if ok:
            with _c: _n[0] -= 1; _c.notify_all()
def tenue(): return _n[0] > 0
