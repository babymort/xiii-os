# OS XIII — prendre la main à distance : wayvnc ne s'attache qu'à l'adresse Tailscale, demande le mot de passe, chiffre, et s'arrête quand on coupe.
#   python3 tests/main_distance.py        (il faut labwc et wayvnc : sinon seuls les fichiers sont vérifiés)
# Application développée par Matthieu Lamotte.
import os, shutil, socket, ssl, stat, struct, subprocess, sys, tempfile, time
H = tempfile.mkdtemp(prefix="xiii-dist-"); os.chmod(H, 0o700); R = H + "/run"; os.mkdir(R, 0o700)
os.environ.update(HOME=H, XDG_CONFIG_HOME=H + "/.config", XDG_RUNTIME_DIR=R, XIII_ADRESSE_MAIN="127.0.0.1"); sys.path.insert(0, "/usr/lib/xiii")
from xiii import main_distance as M, config
N = [0, 0]
def dit(ok, quoi, info=""): N[0 if ok else 1] += 1; print(("OK        " if ok else "ÉCHEC     ") + quoi + ((" : %s" % (info,)) if info != "" and not ok else ""), flush=True)
m = M.mot_de_passe(); dit(len(m) == 19 and m == M.mot_de_passe() and stat.S_IMODE(os.stat(M.DOSSIER + "/mot-de-passe").st_mode) == 0o600 and stat.S_IMODE(os.stat(M.DOSSIER).st_mode) == 0o700, "un mot de passe de seize signes, gardé, lisible par son compte seulement", m)
c = open(M.preparer("100.84.1.2")).read(); dit("address=100.84.1.2\n" in c and "enable_auth=true" in c and "password=" + m in c and "0.0.0.0" not in c, "attaché à l'adresse Tailscale, jamais à tout le réseau")
dit(config.DEFAUTS["main_distance"] is False, "éteint tant qu'on ne l'allume pas")
os.environ["XIII_ADRESSE_MAIN"] = ""; os.environ["PATH"] = H + ":" + os.environ["PATH"]; open(H + "/tailscale", "w").write("#!/bin/sh\necho 192.168.1.20\n"); os.chmod(H + "/tailscale", 0o755)
dit(M.adresse() == "", "une adresse qui n'est pas de Tailscale est refusée", M.adresse()); os.environ["XIII_ADRESSE_MAIN"] = "127.0.0.1"

def entrer(mdp):
    """Le début d'une vraie visionneuse : VeNCrypt, TLS avec certificat, identifiant et mot de passe. Rend (résultat, nom du bureau, taille)."""
    s = socket.create_connection(("127.0.0.1", M.PORT), 5); f = lambda n: b"".join(iter(lambda: None, None)) if n == 0 else lire(s, n)
    def lire(s, n):
        b = b""
        while len(b) < n:
            x = s.recv(n - len(b))
            if not x: raise OSError("fermé")
            b += x
        return b
    lire(s, 12); s.sendall(b"RFB 003.008\n"); T = lire(s, lire(s, 1)[0]); assert 19 in T and 1 not in T, T
    s.sendall(b"\x13"); lire(s, 2); s.sendall(b"\0\2"); lire(s, 1); k = struct.unpack(">%dI" % (n := lire(s, 1)[0]), lire(s, 4 * n)); assert 262 in k, k
    s.sendall(struct.pack(">I", 262)); lire(s, 1); x = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); x.check_hostname = False; x.verify_mode = ssl.CERT_NONE; s = x.wrap_socket(s)
    s.sendall(struct.pack(">II", 4, len(mdp)) + b"xiii" + mdp.encode()); r = struct.unpack(">I", lire(s, 4))[0]
    if r: return r, "", None
    s.sendall(b"\1"); l, h = struct.unpack(">HH", lire(s, 4)); lire(s, 16); nom = lire(s, struct.unpack(">I", lire(s, 4))[0]).decode(); time.sleep(.6); s.close(); return r, nom, (l, h)

if shutil.which("labwc") and shutil.which("wayvnc"):
    env = dict(os.environ, WLR_BACKENDS="headless", WLR_RENDERER="pixman", WLR_LIBINPUT_NO_DEVICES="1"); env.pop("DISPLAY", None); env.pop("WAYLAND_DISPLAY", None)
    L = open(H + "/journal", "w"); b = subprocess.Popen(["labwc", "-s", sys.executable + " -P -u -c 'import sys; sys.path.insert(0, \"/usr/lib/xiii\"); from xiii.main_distance import main; main()  # xiii.main_distance'"], env=env, stdout=L, stderr=L)
    try:
        for _ in range(60):
            time.sleep(.25)
            try: socket.create_connection(("127.0.0.1", M.PORT), 1).close(); break
            except OSError: pass
        try: r = entrer(m)
        except Exception as e: r = repr(e)
        dit(r[0] == 0 and r[2], "une visionneuse entre avec le bon mot de passe, chiffré, et reçoit l'écran", r)
        try: f = entrer("aaaa-bbbb-cccc-dddd")
        except Exception as e: f = (1, repr(e))
        dit(f[0] != 0, "mauvais mot de passe : refusé", f)
        time.sleep(.5); dit("connexion " in open(H + "/journal").read(), "la connexion est annoncée sur ce PC", open(H + "/journal").read()[-400:])
        v = M.allume(); M.regler(False); time.sleep(1.5)
        try: socket.create_connection(("127.0.0.1", M.PORT), 1).close(); ouvert = True
        except OSError: ouvert = False
        dit(v and not ouvert and not M.allume() and config.charger()["main_distance"] is False, "Couper ferme la porte et le retient", (v, ouvert))
    finally: b.terminate(); b.wait(5)
else: print("SAUTÉ     vraie connexion : labwc ou wayvnc absent ici")
print("%d OK, %d échec(s)" % tuple(N)); sys.exit(bool(N[1]))
