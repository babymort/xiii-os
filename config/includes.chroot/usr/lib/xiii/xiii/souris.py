# OS XIII — quand un programme ne se laisse pas lire (mains.py), GUSTAVE le regarde sur une photo et prend la souris, avec accord. Windows seulement.
#   accorder(f)     une fois par programme et par conversation        elements(f)   les textes qu'il voit, avec leur place        agir(f, r, geste, texte)
# La souris est à la personne : il attend qu'elle ne bouge plus, fait son geste en une fraction de seconde, la remet où elle était. Si elle bouge pendant ce temps, il s'arrête.
# Il ne clique que dans la fenêtre acceptée : si une autre passe devant, rien ne part. Les règles de mains.py valent ici aussi (argent, mots de passe, programmes fermés, accords). Application développée par Matthieu Lamotte.
import ctypes, sys, time
from . import navigateur as N

WINDOWS = sys.platform == "win32"; _essai = {}                        # _essai : les essais seulement
def _pas(t):
    from .mains import Pas
    return Pas(t)
def possible(): return WINDOWS or bool(_essai)
def _oui():
    from .mains import _d
    d = _d()
    if d is None: return set()
    if not isinstance(getattr(d, "souris_ok", None), set): d.souris_ok = set()
    return d.souris_ok
def accorder(f):
    k = str(f["p"]).lower()
    if k in _oui(): return True
    if not N._accord("Prêter ta souris à GUSTAVE dans %s ?\nFenêtre : « %s ». Elle ne se laisse pas lire autrement : il la passe devant, la prend en photo, clique, puis te rend la souris. Lâche la souris pendant ce temps. Si tu la bouges, il s'arrête." % (f["p"], f["t"][:90])): return False
    _oui().add(k); return True

if WINDOWS:
    from ctypes import wintypes as T
    U = ctypes.WinDLL("user32", use_last_error=True); P = ctypes.c_void_p; U.WindowFromPoint.argtypes = [T.POINT]; U.WindowFromPoint.restype = P; U.GetAncestor.argtypes = [P, T.UINT]; U.GetAncestor.restype = P; U.GetForegroundWindow.restype = P; U.SetForegroundWindow.argtypes = [P]; U.IsIconic.argtypes = [P]; U.ShowWindow.argtypes = [P, ctypes.c_int]
    class _Touche(ctypes.Structure): _fields_ = [("v", T.WORD), ("s", T.WORD), ("f", T.DWORD), ("t", T.DWORD), ("x", ctypes.c_size_t)]
    class _Rat(ctypes.Structure): _fields_ = [("x", T.LONG), ("y", T.LONG), ("d", T.DWORD), ("f", T.DWORD), ("t", T.DWORD), ("e", ctypes.c_size_t)]
    class _Un(ctypes.Union): _fields_ = [("m", _Rat), ("k", _Touche)]
    class _Entree(ctypes.Structure): _fields_ = [("g", T.DWORD), ("u", _Un)]
    class _Dernier(ctypes.Structure): _fields_ = [("n", T.UINT), ("t", T.DWORD)]
def _envoyer(L):
    a = (_Entree * len(L))(*L)
    if U.SendInput(len(L), a, ctypes.sizeof(_Entree)) != len(L): raise _pas("Windows m'empêche de me servir de la souris ici : ce programme a sans doute des droits d'administrateur.")
def _bouton(f, d=0): return _Entree(0, _Un(m=_Rat(0, 0, d & 0xffffffff, f, 0, 0)))
def _lettre(c, haut=0): return _Entree(1, _Un(k=_Touche(0, c, 4 | haut, 0, 0)))
def _ou(): p = T.POINT(); U.GetCursorPos(ctypes.byref(p)); return p.x, p.y
def _net(): U.SetThreadDpiAwarenessContext(P(-4 & 0xffffffffffffffff))          # de vrais points d'écran, même quand Windows agrandit l'affichage
def _calme():
    """Attend que la personne ne touche plus à rien depuis une demi-seconde."""
    fin = time.time() + 20; d = _Dernier(8, 0)
    while time.time() < fin:
        U.GetLastInputInfo(ctypes.byref(d))
        if (ctypes.windll.kernel32.GetTickCount() - d.t) & 0xffffffff > 500: return
        time.sleep(.1)
    raise _pas("Tu te sers de la souris ou du clavier : je n'ai pas voulu te gêner. Redemande-moi quand tu as fini.")
def _devant(h):
    h = int(h)
    if U.IsIconic(P(h)): U.ShowWindow(P(h), 9); time.sleep(.4)
    if U.GetForegroundWindow() != h:
        _envoyer([_Entree(1, _Un(k=_Touche(0x12, 0, 0, 0, 0))), _Entree(1, _Un(k=_Touche(0x12, 0, 2, 0, 0)))]); U.SetForegroundWindow(P(h)); time.sleep(.35)          # Windows n'accorde le premier plan qu'à qui vient de toucher au clavier
    if U.GetForegroundWindow() != h: raise _pas("Windows refuse de passer cette fenêtre devant. Clique dessus, puis redemande-moi.")

def elements(f):
    """Les textes lus sur la photo de la fenêtre, numérotés comme des boutons."""
    if _essai: L, x0, y0 = _essai["lignes"], 0, 0
    else:
        import ecran_windows as EW
        _net(); _calme(); _devant(f["h"]); time.sleep(.2); r = T.RECT()
        if ctypes.windll.dwmapi.DwmGetWindowAttribute(P(f["h"]), 9, ctypes.byref(r), ctypes.sizeof(r)): U.GetWindowRect(P(f["h"]), ctypes.byref(r))
        i = EW.photo(r); L = (EW.lire_tout(None, i).get("lignes") or []) if i else []; x0, y0 = r.left, r.top
    return [{"n": n, "g": "Vu", "m": l["t"][:100], "v": "", "s": "", "mdp": False, "on": True, "id": "", "r": [l["r"][0] + x0, l["r"][1] + y0, l["r"][2] + x0, l["r"][3] + y0]} for n, l in enumerate(L[:160], 1)]
def agir(f, r, geste, texte="", autour=""):
    """Un geste au milieu de ce rectangle. La souris revient d'où elle venait."""
    x, y = (r[0] + r[2]) // 2, (r[1] + r[3]) // 2; h = int(f["h"])
    if geste not in ("cliquer", "ecrire", "defiler"): raise _pas("Avec la souris, je sais seulement cliquer, écrire et descendre.")
    if geste == "ecrire" and N.SECRET_.search(autour.lower()): raise _pas("Cette fenêtre demande un mot de passe, un code ou une carte : c'est à la personne d'écrire.")
    if _essai: _essai["faits"].append((geste, x, y, texte)); return
    _net(); _calme(); _devant(h); avant = _ou(); U.SetCursorPos(x, y); time.sleep(.08); ici = _ou()
    try:
        if U.GetAncestor(U.WindowFromPoint(T.POINT(x, y)), 2) != U.GetAncestor(P(h), 2): raise _pas("Une autre fenêtre est passée devant : je n'ai pas cliqué.")
        if max(abs(ici[0] - x), abs(ici[1] - y)) > 2: raise _pas("La souris a bougé : je m'arrête.")
        if geste == "defiler": _envoyer([_bouton(0x800, -360)])
        else: _envoyer([_bouton(2), _bouton(4)])
        time.sleep(.12)
        if geste == "ecrire":
            t = " ".join(str(texte).split()).encode("utf-16-le"); C = [int.from_bytes(t[i:i + 2], "little") for i in range(0, min(len(t), 8000), 2)]
            for i in range(0, len(C), 20):
                if U.GetForegroundWindow() != h or max(abs(_ou()[0] - x), abs(_ou()[1] - y)) > 2: raise _pas("La souris ou la fenêtre a bougé pendant que j'écrivais : je me suis arrêté en route. Relis ce qui est écrit.")
                _envoyer([e for c in C[i:i + 20] for e in (_lettre(c), _lettre(c, 2))]); time.sleep(.02)
    finally:
        if max(abs(_ou()[0] - x), abs(_ou()[1] - y)) <= 2: U.SetCursorPos(*avant)          # si la personne l'a reprise, elle la garde
