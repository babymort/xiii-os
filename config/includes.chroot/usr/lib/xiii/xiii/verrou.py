# OS XIII — écran de verrouillage XIII avec widgets (comme l'écran verrouillé de Windows 11 / macOS / iPhone) :
# grande horloge, date, météo, prochain rendez-vous de l'agenda, batterie, morceau en cours (avec lecture / pause),
# sur le fond de connexion. Mot de passe vérifié par PAM (service « swaylock » : visage et empreinte inclus, Entrée seule).
# Protocole ext-session-lock (labwc) via gtk4-layer-shell 1.3 construit à part (/usr/lib/xiii/gtk4ls) : si l'appli
# s'arrête, l'écran RESTE verrouillé et xiii-verrou passe la main à swaylock. Réglages › Écran verrouillé : widgets affichés,
# ou swaylock classique (verrou_xiii = false).
#   xiii-verrou            verrouiller (rend la main une fois l'écran verrouillé, comme swaylock -f)
# Application développée par Matthieu Lamotte.
import os, sys, time, datetime, ctypes, ctypes.util, threading, subprocess, pwd

ETAT = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-verrou-actif")
WIDGETS = [("meteo", "Météo"), ("agenda", "Prochain rendez-vous"), ("batterie", "Batterie"), ("media", "Musique en cours")]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


# ---------------------------------------------------------------- PAM (ctypes, sans dépendance)
class _Msg(ctypes.Structure): _fields_ = [("msg_style", ctypes.c_int), ("msg", ctypes.c_char_p)]
class _Rep(ctypes.Structure): _fields_ = [("resp", ctypes.c_char_p), ("resp_retcode", ctypes.c_int)]
_CONV = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.POINTER(_Msg)), ctypes.POINTER(ctypes.POINTER(_Rep)), ctypes.c_void_p)
class _Conv(ctypes.Structure): _fields_ = [("conv", _CONV), ("appdata_ptr", ctypes.c_void_p)]


def verifier(mdp, service="swaylock", user=None):
    """True si PAM accepte le mot de passe (ou le visage / l'empreinte prévus par la pile PAM)."""
    user = user or pwd.getpwuid(os.getuid()).pw_name
    pam = ctypes.CDLL(ctypes.util.find_library("pam") or "libpam.so.0"); libc = ctypes.CDLL(ctypes.util.find_library("c"))
    libc.calloc.restype = ctypes.c_void_p; libc.strdup.restype = ctypes.c_void_p; libc.strdup.argtypes = [ctypes.c_char_p]
    def conv(n, msgs, rep, _d):
        p = libc.calloc(n, ctypes.sizeof(_Rep)); rep[0] = ctypes.cast(p, ctypes.POINTER(_Rep))
        for i in range(n):
            if msgs[i].contents.msg_style in (1, 2): rep[0][i].resp = ctypes.cast(libc.strdup(mdp.encode()), ctypes.c_char_p)   # ECHO_OFF / ECHO_ON
        return 0
    cb = _CONV(conv); h = ctypes.c_void_p(); c = _Conv(cb, None)
    pam.pam_start.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.POINTER(_Conv), ctypes.POINTER(ctypes.c_void_p)]
    if pam.pam_start(service.encode(), user.encode(), ctypes.byref(c), ctypes.byref(h)) != 0: return False
    r = pam.pam_authenticate(h, 0)
    if r == 0: r = pam.pam_acct_mgmt(h, 0)
    pam.pam_end(h, r); return r == 0


# ---------------------------------------------------------------- données des widgets
def texte_date(n): return "%s %d %s" % (JOURS[n.weekday()].capitalize(), n.day, MOIS[n.month - 1])


def prochain_rdv():
    try:
        from . import agenda
        n = datetime.datetime.now(); L = sorted(agenda.evenements(n, n + datetime.timedelta(days=2)), key=lambda e: e["debut"])
        e = next((e for e in L if datetime.datetime.fromisoformat(e["fin"]) > n), None)
        if not e: return None
        d = datetime.datetime.fromisoformat(e["debut"]); j = "Aujourd'hui" if d.date() == n.date() else "Demain" if (d.date() - n.date()).days == 1 else JOURS[d.weekday()].capitalize()
        return "%s %s · %s" % (j, d.strftime("%H:%M"), e.get("titre") or e.get("nom") or "Rendez-vous")
    except Exception: return None


def media():
    try:
        r = subprocess.run(["playerctl", "metadata", "--format", "{{status}}|{{artist}}|{{title}}"], capture_output=True, text=True, timeout=1.5)
        st, a, t = (r.stdout.strip().split("|") + ["", "", ""])[:3]
        return (st == "Playing", (a + " — " + t) if a else t) if t else None
    except Exception: return None


# ---------------------------------------------------------------- interface
def main():
    """Écran verrouillé = l'écran de connexion d'OS XIII (mêmes modèle, fond, photo, widgets), en verrou de session."""
    from . import config
    if not config.charger().get("verrou_xiii", True): sys.exit(3)
    try:
        import gi; gi.require_version("Gtk4SessionLock", "1.0")
    except (ValueError, ImportError): sys.exit(3)
    os.environ["XIII_VERROU"] = "1"
    from . import accueil
    accueil.main()
