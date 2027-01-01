# OS XIII — prendre la main sur ce PC depuis un autre, où que l'on soit : l'écran, la souris et le clavier (wayvnc), par Tailscale seulement.
#   Rien n'écoute sur le réseau local ni sur Internet : wayvnc ne s'attache qu'à l'adresse Tailscale de ce PC, avec un mot de passe et du chiffrement.
#   Chaque connexion s'annonce sur ce PC, avec un bouton Couper.       xiii-main-distance : la boucle lancée par le bureau quand le réglage est allumé
# Application développée par Matthieu Lamotte.
import json, os, re, secrets, shutil, signal, subprocess, sys, threading, time, urllib.parse
from . import config

DOSSIER = os.path.join(config.DOSSIER, "main-distance"); PORT = 5900
LETTRES = "abcdefghjkmnpqrstuvwxyz23456789"          # sans 0/o ni 1/l : le mot de passe se recopie à la main sur un téléphone


def adresse():
    """L'adresse Tailscale de ce PC, ou « »."""
    if os.environ.get("XIII_ADRESSE_MAIN"): return os.environ["XIII_ADRESSE_MAIN"]          # essais, sans Tailscale
    try: t = subprocess.run(["tailscale", "ip", "-4"], capture_output=True, text=True, timeout=6).stdout.strip().split("\n")[0]
    except (OSError, subprocess.TimeoutExpired): return ""
    return t if re.fullmatch(r"100\.\d+\.\d+\.\d+", t) else ""


def mot_de_passe(neuf=False):
    f = os.path.join(DOSSIER, "mot-de-passe")
    if not neuf:
        try: return open(f).read().strip()
        except OSError: pass
    os.makedirs(DOSSIER, mode=0o700, exist_ok=True); os.chmod(DOSSIER, 0o700); m = "-".join("".join(secrets.choice(LETTRES) for _ in range(4)) for _ in range(4))
    with open(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as x: x.write(m)
    return m


def lien(ip): return "vnc://%s:%d/?%s" % (ip, PORT, urllib.parse.urlencode({"VncUsername": "xiii", "VncPassword": mot_de_passe(), "ConnectionName": os.uname().nodename}))


def preparer(ip):
    """Le fichier de wayvnc ; le certificat est gardé, pour que l'autre appareil reconnaisse ce PC d'une fois sur l'autre."""
    m = mot_de_passe(); cle, cert, c = (os.path.join(DOSSIER, x) for x in ("cle.pem", "cert.pem", "wayvnc"))
    if not os.path.exists(cert):
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", cle, "-out", cert, "-days", "3650", "-subj", "/CN=OS XIII"], capture_output=True, timeout=60, check=True); os.chmod(cle, 0o600)
    with open(os.open(c, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as x:
        x.write("address=%s\nport=%d\nenable_auth=true\nusername=xiii\npassword=%s\nprivate_key_file=%s\ncertificate_file=%s\n" % (ip, PORT, m, cle, cert))
    return c


def _pid():
    try: p = int(open(os.path.join(DOSSIER, "pid")).read()); return p if b"xiii.main_distance" in open("/proc/%d/cmdline" % p, "rb").read() else 0
    except (OSError, ValueError): return 0


def allume(): return bool(_pid())


def regler(on):
    """Allume ou coupe, et le retient pour la prochaine session."""
    config.modifier(main_distance=bool(on)); p = _pid()
    if on and not p: subprocess.Popen(["xiii-main-distance"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    elif not on and p:
        try: os.kill(p, signal.SIGTERM)
        except OSError: pass


def relancer():
    """Nouveau mot de passe : les appareils déjà connectés sont coupés."""
    mot_de_passe(True)
    if _pid(): os.kill(_pid(), signal.SIGHUP)


def prevenir(pr, prise):
    """Une notification à chaque appareil qui se connecte ; « Couper » arrête tout."""
    try: ev = subprocess.Popen(["wayvncctl", "-S", prise, "-w", "-j", "event-receive"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    except OSError: return
    def dire(qui):
        r = subprocess.run(["notify-send", "-a", "Prise en main à distance", "-i", "screen-share", "--wait", "-A", "couper=Couper", "Quelqu'un a pris la main sur ce PC", "Depuis %s. Ce n'est pas vous ? Coupez, puis changez le mot de passe." % qui], capture_output=True, text=True)
        if r.stdout.strip() == "couper": regler(False)
    def lire():
        for l in ev.stdout:
            try: x = json.loads(l)
            except ValueError: continue
            if x.get("method") == "client-connected": p = x.get("params") or {}; print("connexion", p.get("hostname") or p.get("address"), flush=True); threading.Thread(target=dire, args=(p.get("hostname") or p.get("address") or "un appareil inconnu",), daemon=True).start()
    threading.Thread(target=lire, daemon=True).start(); return ev


def main():
    if _pid() or not shutil.which("wayvnc"): return
    mot_de_passe(); open(os.path.join(DOSSIER, "pid"), "w").write(str(os.getpid())); etat = {"pr": None}
    def couper(s, _f):
        if etat["pr"] and etat["pr"].poll() is None: etat["pr"].terminate()
        if s == signal.SIGTERM: sys.exit(0)
    signal.signal(signal.SIGTERM, couper); signal.signal(signal.SIGHUP, couper); prise = os.path.join(DOSSIER, "prise")
    while True:
        ip = adresse()
        if not ip: time.sleep(20); continue          # Tailscale pas encore là, ou coupé
        d = time.time(); ev = None
        try:
            etat["pr"] = subprocess.Popen(["wayvnc", "-C", preparer(ip), "-S", prise, "-r"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True); ev = prevenir(etat["pr"], prise)
            fin = etat["pr"].communicate()[1].strip().split("\n")[-1:]
            if time.time() - d < 5: print("wayvnc s'est arrêté :", *fin, flush=True)
        finally:
            if ev: ev.terminate()
        time.sleep(2 if time.time() - d > 30 else 10)


if __name__ == "__main__": main()
