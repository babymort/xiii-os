# OS XIII — applications Windows dans leurs propres fenêtres (WinApps, winapps-org), depuis la page Windows XIII.
# Un Windows 11 tourne dans un conteneur Podman (dockur/windows) qui s'installe tout seul en français ; WinApps y ouvre une session
# à distance par application, avec son raccourci dans le menu. Rien ne démarre avec le PC : Windows occupe sa mémoire tant qu'il est allumé.
# Les ports ne répondent qu'à ce PC ; le mot de passe de ce Windows est tiré au hasard et gardé dans ~/.config/winapps/winapps.conf.
# Application développée par Matthieu Lamotte.
import os, re, secrets, socket, subprocess
from .conteneurs import root

NOM = "xiii-winapps"
SOURCE = os.path.expanduser("~/.local/bin/winapps-src")      # l'endroit où WinApps cherche lui-même ses fichiers
CONF = os.path.expanduser("~/.config/winapps/winapps.conf")
MARQUE = os.path.expanduser("~/.local/share/xiii/conteneurs/winapps")
ECRAN = "http://127.0.0.1:8006"
PAQUETS = "podman freerdp3-x11 dialog git curl iproute2 libnotify-bin netcat-openbsd"


def installe(): return os.path.exists(MARQUE)
def port(n):
    try: socket.create_connection(("127.0.0.1", n), 1).close(); return True
    except OSError: return False
def allume(): return port(8006)
def applis():
    """Raccourcis posés dans le menu par WinApps."""
    d = os.path.expanduser("~/.local/share/applications"); R = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        try: t = open(os.path.join(d, f)).read()
        except (OSError, UnicodeDecodeError): continue
        if "/bin/winapps " in t and (m := re.search(r"^Name=(.*)", t, re.M)): R.append(m.group(1))
    return R


def commande(mdp, ram, coeurs):
    c = ["podman", "run", "-d", "--name", NOM, "--device", "/dev/kvm", "--device", "/dev/net/tun", "--cap-add", "NET_ADMIN", "--cap-add", "NET_RAW", "--stop-timeout", "120"]
    for p in ("8006:8006", "3389:3389/tcp", "3389:3389/udp"): c += ["-p", "127.0.0.1:" + p]
    for k, v in (("VERSION", "11"), ("LANGUAGE", "French"), ("REGION", "fr-FR"), ("KEYBOARD", "fr-FR"), ("RAM_SIZE", "%dG" % ram), ("CPU_CORES", coeurs),
                 ("DISK_SIZE", "64G"), ("USERNAME", "xiii"), ("PASSWORD", mdp)): c += ["-e", "%s=%s" % (k, v)]
    return c + ["-v", NOM + ":/storage", "-v", SOURCE + "/oem:/oem", "ghcr.io/dockur/windows:latest"]


def installer(ram_go, progres=lambda t: None):
    q = lambda a: "'" + str(a).replace("'", "'\\''") + "'"
    if not os.path.isdir(SOURCE):
        progres("Téléchargement de WinApps…"); os.makedirs(os.path.dirname(SOURCE), exist_ok=True)
        if subprocess.run(["git", "clone", "-q", "--depth", "1", "https://github.com/winapps-org/winapps.git", SOURCE], capture_output=True).returncode: raise RuntimeError("téléchargement de WinApps impossible (connexion Internet ?)")
    mdp = secrets.token_hex(8); os.makedirs(os.path.dirname(CONF), exist_ok=True)
    progres("Installation de Podman et de Windows (mot de passe administrateur)…")
    r = root("apt-get update -qq; DEBIAN_FRONTEND=noninteractive apt-get install -y %s && { podman rm -f %s; podman volume rm %s; } >/dev/null 2>&1; " % (PAQUETS, NOM, NOM)
             + " ".join(q(a) for a in commande(mdp, max(4, min(8, int(ram_go / 2))), max(2, (os.cpu_count() or 4) // 2))), timeout=3600)
    if r.returncode: raise RuntimeError(((r.stderr or "").strip().splitlines() or ["installation annulée"])[-1][:200])
    # « manual » : WinApps ne cherche pas à piloter le conteneur (il appartient à l'administrateur), il se contente de s'y connecter
    with open(os.open(CONF, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        f.write('RDP_USER="xiii"\nRDP_PASS="%s"\nRDP_IP="127.0.0.1"\nRDP_PORT="3389"\nWAFLAVOR="manual"\nRDP_FLAGS="/cert:tofu /sound /microphone +home-drive /kbd:layout:0x0000040c"\n' % mdp)
    os.chmod(CONF, 0o600); os.makedirs(os.path.dirname(MARQUE), exist_ok=True); open(MARQUE, "w").close()


def ajouter_applis():
    """Cherche les logiciels installés dans Windows et pose leurs raccourcis. À relancer après chaque nouveau logiciel."""
    if not port(3389): raise RuntimeError("Windows est éteint")
    env = dict(os.environ, PATH=os.path.expanduser("~/.local/bin") + ":" + os.environ.get("PATH", ""))
    lance = lambda *a: subprocess.run(["bash", SOURCE + "/setup.sh", "--user", *a], capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL, timeout=600)
    if os.path.exists(os.path.expanduser("~/.local/bin/winapps")): lance("--uninstall")
    r = lance("--setupAllOfficiallySupportedApps")
    if r.returncode or "INSTALLATION COMPLETE" not in r.stdout: raise RuntimeError("Windows ne répond pas encore. Regardez son écran : l'installation doit être finie et le bureau affiché")
    return applis()


def demarrer(): return root("podman start " + NOM).returncode == 0
def arreter(): return root("podman stop " + NOM, timeout=180).returncode == 0
def supprimer():
    if root("podman rm -f %s; podman volume rm %s" % (NOM, NOM)).returncode: return False
    if os.path.isdir(SOURCE): subprocess.run(["bash", SOURCE + "/setup.sh", "--user", "--uninstall"], capture_output=True, stdin=subprocess.DEVNULL)
    for f in (MARQUE, CONF):
        if os.path.exists(f): os.remove(f)
    return True
