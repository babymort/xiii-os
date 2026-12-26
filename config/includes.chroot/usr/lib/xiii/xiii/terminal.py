# OS XIII — un terminal dans la fenêtre de GUSTAVE (T15), dans le dossier de la conversation. C'est celui de la personne : GUSTAVE et les IA n'y écrivent rien et ne le lisent pas.
# Devant ce PC seulement : ni téléphone, ni invité, ni accès à distance. Il se ferme avec GUSTAVE, ou au bout de dix minutes sans personne devant.
# Linux et Mac : un vrai pseudo-terminal. Windows : ConPTY, celui de Windows Terminal, sans rien installer. Application développée par Matthieu Lamotte.
import base64, os, re, secrets, shutil, subprocess, sys, threading, time
MAXI, OUBLI, TAMPON = 6, 600, 400_000
_T, _verrou = {}, threading.Lock()
class Pas(ValueError):
    """Impossible, avec la raison."""

class _Unix:
    def __init__(self, ou, c, l):
        import pty
        self.pid, self.fd = pty.fork()
        if not self.pid:
            try:
                os.chdir(ou); s = os.environ.get("SHELL") or shutil.which("bash") or "/bin/sh"; os.execve(s, [s, "-l"], dict(os.environ, TERM="xterm-256color", COLORTERM="truecolor"))
            finally: os._exit(127)
        self.taille(c, l)
    def lire(self): return os.read(self.fd, 65536)
    def ecrire(self, b):
        while b: b = b[os.write(self.fd, b):]
    def taille(self, c, l):
        import fcntl, struct, termios
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", l, c, 0, 0))
    def fermer(self):
        import signal
        for s in (signal.SIGHUP, signal.SIGKILL):
            try: os.killpg(self.pid, s)
            except OSError: pass
            for _ in range(10):
                try:
                    if os.waitpid(self.pid, os.WNOHANG)[0]: break
                except OSError: break
                time.sleep(.05)
            else: continue
            break
        try: os.close(self.fd)
        except OSError: pass

class _Windows:
    def __init__(self, ou, c, l):
        import ctypes as C, msvcrt
        from ctypes import wintypes as W
        k = C.WinDLL("kernel32", use_last_error=True); self.k, self.C = k, C; self.libre = False
        class SI(C.Structure): _fields_ = [("cb", W.DWORD), ("a", W.LPWSTR), ("b", W.LPWSTR), ("c", W.LPWSTR), ("n", W.DWORD * 8), ("s1", W.WORD), ("s2", W.WORD), ("p", C.c_void_p), ("h1", W.HANDLE), ("h2", W.HANDLE), ("h3", W.HANDLE)]
        class SIX(C.Structure): _fields_ = [("si", SI), ("liste", C.c_void_p)]
        class PI(C.Structure): _fields_ = [("p", W.HANDLE), ("t", W.HANDLE), ("pid", W.DWORD), ("tid", W.DWORD)]
        class XY(C.Structure): _fields_ = [("x", C.c_short), ("y", C.c_short)]
        self.XY = XY; k.CreatePseudoConsole.argtypes = [XY, W.HANDLE, W.HANDLE, W.DWORD, C.POINTER(C.c_void_p)]; k.CreatePseudoConsole.restype = C.c_long; k.ResizePseudoConsole.argtypes = [C.c_void_p, XY]; k.ClosePseudoConsole.argtypes = [C.c_void_p]; k.ClosePseudoConsole.restype = None
        k.UpdateProcThreadAttribute.argtypes = [C.c_void_p, W.DWORD, C.c_size_t, C.c_void_p, C.c_size_t, C.c_void_p, C.c_void_p]; k.InitializeProcThreadAttributeList.argtypes = [C.c_void_p, W.DWORD, W.DWORD, C.POINTER(C.c_size_t)]; k.CreatePipe.argtypes = [C.POINTER(W.HANDLE), C.POINTER(W.HANDLE), C.c_void_p, W.DWORD]; k.CloseHandle.argtypes = [W.HANDLE]; k.TerminateProcess.argtypes = [W.HANDLE, C.c_uint]
        k.CreateProcessW.argtypes = [W.LPCWSTR, W.LPWSTR, C.c_void_p, C.c_void_p, W.BOOL, W.DWORD, C.c_void_p, W.LPCWSTR, C.c_void_p, C.POINTER(PI)]
        lin, ein, lout, eout = W.HANDLE(), W.HANDLE(), W.HANDLE(), W.HANDLE()
        if not k.CreatePipe(lin, ein, None, 0) or not k.CreatePipe(lout, eout, None, 0): raise OSError(C.get_last_error(), "CreatePipe")
        self.pc = C.c_void_p(); r = k.CreatePseudoConsole(XY(c, l), lin, eout, 0, C.byref(self.pc)); k.CloseHandle(lin); k.CloseHandle(eout)
        if r: raise OSError(r, "CreatePseudoConsole")
        n = C.c_size_t(); k.InitializeProcThreadAttributeList(None, 1, 0, C.byref(n)); self.tampon = C.create_string_buffer(n.value); x = SIX(); x.si.cb = C.sizeof(SIX); x.si.n[7] = 0x100; x.liste = C.cast(self.tampon, C.c_void_p)          # STARTF_USESTDHANDLES, sans rien : sinon le programme hérite de nos sorties
        if not k.InitializeProcThreadAttributeList(x.liste, 1, 0, C.byref(n)) or not k.UpdateProcThreadAttribute(x.liste, 0, 0x20016, self.pc, C.sizeof(C.c_void_p), None, None): raise OSError(C.get_last_error(), "UpdateProcThreadAttribute")
        s = shutil.which("pwsh") or shutil.which("powershell") or os.environ.get("COMSPEC", "cmd.exe"); cmd = C.create_unicode_buffer('"%s"%s' % (s, " -NoLogo" if "cmd" not in os.path.basename(s).lower() else "")); pi = PI()
        if not k.CreateProcessW(None, cmd, None, None, False, 0x80000 | 0x400, None, ou, C.byref(x), C.byref(pi)): raise OSError(C.get_last_error(), "CreateProcess")
        k.CloseHandle(pi.t); self.p = pi.p; self.e = os.fdopen(msvcrt.open_osfhandle(ein.value, 0), "wb", buffering=0); self.s = msvcrt.open_osfhandle(lout.value, os.O_RDONLY)
        def finir(): k.WaitForSingleObject(W.HANDLE(self.p), 0xFFFFFFFF); time.sleep(.3); self._lacher()          # « exit » : Windows ne ferme pas la sortie tout seul
        threading.Thread(target=finir, daemon=True).start()
    def _lacher(self):
        if not self.libre: self.libre = True; self.k.ClosePseudoConsole(self.pc)
    def lire(self): return os.read(self.s, 65536)
    def ecrire(self, b): self.e.write(b)
    def taille(self, c, l): self.libre or self.k.ResizePseudoConsole(self.pc, self.XY(c, l))
    def fermer(self):
        self.k.TerminateProcess(self.p, 1); self._lacher()
        for f in (self.e.close, lambda: os.close(self.s)):
            try: f()
            except OSError: pass

class Terminal:
    def __init__(self, fil, ou, c, l):
        self.fil, self.ou, self.id, self.b, self.n, self.vu, self.fini = fil, ou, secrets.token_hex(8), b"", 0, time.time(), False; self.c = threading.Condition(); self.t = (_Windows if sys.platform == "win32" else _Unix)(ou, c, l); threading.Thread(target=self._suivre, daemon=True).start()
    def _suivre(self):
        while True:
            try: x = self.t.lire()
            except OSError: x = b""
            with self.c:
                if not x: self.fini = True; self.c.notify_all(); break
                self.b = (self.b + x)[-TAMPON:]; self.n += len(x); self.c.notify_all()
        self.t.fermer()
    def lire(self, depuis, s=20):
        """Ce qui est sorti depuis cet endroit ; attend un peu s'il n'y a rien."""
        self.vu = time.time()
        with self.c:
            if self.n <= depuis and not self.fini: self.c.wait(s)
            self.vu = time.time(); d = max(0, min(self.n - depuis, len(self.b))); return {"d": base64.b64encode(self.b[len(self.b) - d:]).decode(), "n": self.n, "fini": self.fini}

def ouvrir(fil, c, l):
    """Le terminal de cette conversation : le même tant qu'il vit."""
    from . import changements as X, distance as D
    f = D.fil(fil) if re.fullmatch(r"[\w-]{1,40}", fil or "") else None; ou = (X.dossier(f)[0] or f.d.dossier if f else "") or os.path.expanduser("~")
    with _verrou:
        for k, t in list(_T.items()):
            if t.fini or time.time() - t.vu > OUBLI: _T.pop(k); t.fini or t.t.fermer()
        t = next((t for t in _T.values() if t.fil == fil and t.ou == ou), None)
        if not t:
            if len(_T) >= MAXI: raise Pas("Six terminaux sont déjà ouverts : ferme-en un")
            try: t = Terminal(fil, ou, c, l)
            except (OSError, AttributeError) as e: raise Pas("Le terminal ne s'ouvre pas (%s)" % e)
            _T[t.id] = t
    return {"id": t.id, "ou": ou.replace(os.path.expanduser("~"), "~", 1)}
def _menage():
    while True:
        time.sleep(60)
        with _verrou: L = [_T.pop(k) for k, t in list(_T.items()) if time.time() - t.vu > OUBLI]
        for t in L: t.fini or t.t.fermer()
threading.Thread(target=_menage, daemon=True).start()

def panneau(): return {}
def ordonner(c):
    q = c.get("faire"); C, L = (max(5, min(500, int(c.get(x) or d))) if isinstance(c.get(x) or d, int) else d for x, d in (("c", 80), ("l", 24)))
    if q == "ouvrir": return ouvrir(str(c.get("fil") or ""), C, L)
    t = _T.get(str(c.get("id")))
    if not t: raise Pas("Ce terminal est fermé")
    if q == "lire": return t.lire(int(c.get("depuis") or 0))
    if q == "taille": t.fini or t.t.taille(C, L); return {}
    if q == "ecrire":
        if t.fini: raise Pas("Ce terminal est fermé")
        t.t.ecrire(str(c.get("t") or "").encode()[:200_000]); return {}
    if q == "fermer":
        with _verrou: _T.pop(t.id, None)
        t.fini or t.t.fermer(); return {}
    raise Pas("Demande inconnue")
