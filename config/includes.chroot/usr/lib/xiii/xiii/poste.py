# OS XIII — « Laisser ce PC travailler » (GD1) : GUSTAVE reste en marche capot fermé, session fermée, et après une coupure de courant.
#   regler(True) : xiii-poste (administrateur) puis le service xiii-poste.service du compte, qui lance « xiii-gustave poste ».
#   servir()     : garde le moteur en vie, joue les tâches programmées quand aucune session n'est ouverte, surveille chaleur et courant.
# Fichier : ~/.local/share/xiii/gustave/poste.json (dernières alertes). Aucun GTK ici : le service tourne sans écran.
# Application développée par Matthieu Lamotte.
import os, sys, glob, json, time, socket, subprocess
from . import config, gustave as G

SYS = "/sys/class"
CHAUD, FROID, BATTERIE = 90, 80, 20                                  # °C pour alerter, °C pour réarmer, % de batterie

def fichier(): return os.path.join(G.DOSSIER, "poste.json")
def lire():
    try: return json.load(open(fichier(), encoding="utf-8"))
    except (OSError, ValueError): return {}

def actif():
    try: return subprocess.run(["systemctl", "--user", "is-enabled", "xiii-poste.service"], capture_output=True, text=True).stdout.strip() == "enabled"
    except OSError: return False

def regler(on):
    """Rend "" si c'est fait, sinon la raison à montrer."""
    if on and subprocess.run(["pkexec", "/usr/local/sbin/xiii-poste", "on"]).returncode: return "Réglage annulé, rien n'a changé"
    r = subprocess.run(["systemctl", "--user", "enable" if on else "disable", "--now", "xiii-poste.service"], capture_output=True, text=True)
    if not on and subprocess.run(["pkexec", "/usr/local/sbin/xiii-poste", "off"]).returncode:
        subprocess.run(["systemctl", "--user", "enable", "--now", "xiii-poste.service"], capture_output=True); return "Réglage annulé, rien n'a changé"
    if not on: subprocess.Popen(["xiii-gustave", "serveur"], start_new_session=True)       # le moteur était au service : le bureau en a encore besoin
    return "" if not r.returncode else (r.stderr.strip().split("\n")[-1] or "Le service n'a pas démarré")[:200]

# --- ce que voit le PC
def _lu(f):
    try: return open(f).read().strip()
    except OSError: return ""

def chaleur():
    """Température du processeur, en °C, ou None."""
    T = []
    for h in glob.glob(SYS + "/hwmon/hwmon*"):
        if _lu(h + "/name") in ("coretemp", "k10temp", "zenpower", "cpu_thermal"): T += [int(v) / 1000 for v in map(_lu, glob.glob(h + "/temp*_input")) if v.isdigit()]
    return max(T) if T else None

def courant():
    """(sur secteur, % de batterie) ; None quand le PC n'a pas de batterie."""
    S = {d: _lu(d + "/type") for d in glob.glob(SYS + "/power_supply/*")}
    B = [int(v) for d, t in S.items() if t == "Battery" and _lu(d + "/scope") != "Device" and (v := _lu(d + "/capacity")).isdigit()]      # Device : souris ou casque
    if not B: return True, None
    M = [_lu(d + "/online") for d, t in S.items() if t in ("Mains", "USB")]
    return "1" in M or not M, min(B)

def rallume():
    """Le PC se rallume-t-il quand le courant revient ? True, False, ou None si seule sa carte mère le sait."""
    for n in ("OnByAcAttach", "AfterPowerLoss", "AcPwrRcvry", "After Power Loss"):
        for d in glob.glob(SYS + "/firmware-attributes/*/attributes/" + n):
            v = _lu(d + "/current_value").lower()
            if v: return v in ("enable", "enabled", "on", "power on")
    return None

def chiffre():
    """Disque chiffré : après une coupure, le PC attend sa phrase secrète."""
    try: return "crypt" in subprocess.run(["lsblk", "-rno", "TYPE"], capture_output=True, text=True).stdout.split()
    except OSError: return False

def session():
    """Un bureau est-il ouvert ? Alors c'est la barre qui joue les tâches : elles peuvent y ouvrir des fenêtres."""
    for f in glob.glob(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/user/%d" % os.getuid()), "wayland-*")):
        if f.endswith(".lock"): continue
        try:
            with socket.socket(socket.AF_UNIX) as s: s.settimeout(2); s.connect(f); return True
        except OSError: pass
    return False

# --- alertes
def alerter(titre, texte):
    e = lire(); e["alertes"] = (e.get("alertes", []) + [{"t": time.time(), "titre": titre, "texte": texte}])[-20:]
    config.ecrire_json(fichier(), e, 0o600, ensure_ascii=False); G.notifier(titre, texte)
    from . import pousser
    pousser.envoyer(titre, texte)

class Veilleur:
    """Une alerte par événement : elle ne revient qu'après un retour à la normale."""
    def __init__(self): self.chaud = 0; self.sec = True; self.faible = False
    def tour(self):
        t = chaleur(); sec, b = courant()
        if t is not None and t >= CHAUD:
            self.chaud += 1
            if self.chaud == 3: alerter("Ce PC chauffe", "Le processeur est à %d °C depuis trois minutes. Dégagez ses aérations, ou ouvrez le capot." % t)
        elif t is None or t < FROID or self.chaud < 3: self.chaud = 0
        if not sec and self.sec: alerter("Ce PC est passé sur batterie", "Il reste %d %%. Vérifiez la prise." % b)
        if sec and not self.sec: alerter("Le courant est revenu", "Batterie à %d %%." % b if b is not None else "")
        self.sec = sec
        if not sec and b <= BATTERIE and not self.faible: self.faible = True; alerter("Batterie presque vide", "Il reste %d %%. GUSTAVE s'arrêtera avec le PC." % b)
        if sec: self.faible = False

def minute(v, lancer):
    """Ce qui se fait chaque minute."""
    v.tour()
    if not session():
        from . import programmes
        for i in programmes.a_lancer(): lancer(["xiii-gustave", "tache", i])
        from . import agenda_donnees
        agenda_donnees.rappeler()

def servir(tours=None):
    """xiii-gustave poste. Le moteur peut appartenir au bureau : « serveur » rend alors la main, on retente, et il reprend quand la session se ferme."""
    v = Veilleur(); moteur = None; enfants = []; n = 0
    while tours is None or n < tours:
        if moteur is None or moteur.poll() is not None: moteur = subprocess.Popen(["xiii-gustave", "serveur"])
        if n % 6 == 0:
            try: minute(v, lambda c: enfants.append(subprocess.Popen(c)))
            except Exception as e: print("poste :", e, file=sys.stderr)
        enfants[:] = [p for p in enfants if p.poll() is None]
        n += 1; time.sleep(10)
