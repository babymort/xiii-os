# Essai des applis pour Windows, sur un vrai Windows, une fois installées :   pythonw/python -X utf8 essai.py DOSSIER_INSTALLÉ DOSSIER_DES_CAPTURES
#   Backup : vraie copie d'un vrai disque virtuel, relue, avec rapports · Mélangeur : un client ATEM et un client vMix · Tally : la page du téléphone · fenêtres ouvertes et photographiées
# Application développée par Matthieu Lamotte.
import ctypes, glob, hashlib, json, os, random, socket, struct, subprocess, sys, time, types, urllib.request
A, C = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); os.makedirs(C, exist_ok=True); os.environ["XIII_ESSAI"] = "1"; PYW = os.path.join(A, "moteur", "bin", "pythonw.exe"); BRUT = subprocess.Popen
N = [0, 0]
def dit(ok, quoi, info=""): N[0 if ok else 1] += 1; print(("OK        " if ok else "ÉCHEC     ") + quoi + ((" : %s" % (info,))[:900] if info != "" and not ok else ""), flush=True)
def appli(*a): return BRUT([PYW, "-X", "utf8", os.path.join(A, "lancer.py"), *a])
def journal(n):
    try: return open(os.path.join(os.environ["LOCALAPPDATA"], "XIII", "journal-%s.txt" % n), encoding="utf-8", errors="replace").read()
    except OSError: return ""
def photo(nom): subprocess.run(["powershell", "-NoProfile", "-Command", "Add-Type -AssemblyName System.Windows.Forms,System.Drawing;$b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds;$i=New-Object System.Drawing.Bitmap $b.Width,$b.Height;$g=[System.Drawing.Graphics]::FromImage($i);$g.CopyFromScreen(0,0,0,0,$i.Size);$i.Save('%s')" % os.path.join(C, nom + ".png")], capture_output=True)
def fenetre(pid):
    """Le titre de la fenêtre visible de ce programme."""
    U = ctypes.windll.user32; V = []; F = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def f(h, _):
        p = ctypes.c_ulong(); U.GetWindowThreadProcessId(ctypes.c_void_p(h), ctypes.byref(p)); b = ctypes.create_unicode_buffer(200); U.GetWindowTextW(ctypes.c_void_p(h), b, 200)
        if p.value == pid and U.IsWindowVisible(ctypes.c_void_p(h)) and b.value: V.append(b.value)
        return True
    U.EnumWindows(F(f), 0); return V

# --- chaque appli s'ouvre, a sa fenêtre, et n'écrit aucune erreur
for n in ("mobile", "calculatrice", "prompteur", "renommer", "tally", "melangeur", "backup"):
    p = appli(n); t = []
    for _ in range(50):
        time.sleep(.5); t = fenetre(p.pid)
        if t or p.poll() is not None: break
    time.sleep(3); photo(n); j = journal(n); dit(t and p.poll() is None and "Traceback" not in j, "%s s'ouvre%s" % (n, " (« %s »)" % t[0] if t else ""), "%s\n%s" % (p.poll(), j[-1500:]))
    if n == "tally":
        try: h = urllib.request.urlopen("http://127.0.0.1:8790/", timeout=5).read().decode(); dit("<html" in h.lower(), "la page du téléphone répond sur le port 8790")
        except Exception as e: dit(False, "la page du téléphone répond sur le port 8790", e)
    p.terminate(); p.wait()

j = journal("backup"); dit("'Inter'" in j or "'Inter Variable'" in j, "la police livrée est prise", j[:400])

# --- en sombre, comme Windows
import winreg
with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k: winreg.SetValueEx(k, "AppsUseLightTheme", 0, winreg.REG_DWORD, 0)
p = appli("backup"); time.sleep(8); photo("backup-sombre"); r = json.load(open(os.path.join(os.environ["LOCALAPPDATA"], "xiii", "reglages.json"), encoding="utf-8")); dit(r.get("theme") == "studionuit", "les applis suivent le mode sombre de Windows", r.get("theme")); p.terminate(); p.wait()

# --- le même code, appelé d'ici
sys.path.insert(0, A); import compat  # noqa
B = os.path.join(os.environ["TEMP"], "xiii-essai"); os.makedirs(B, exist_ok=True)

def mixeur(*a):
    from xiii import melangeur as M
    p = appli("melangeur-moteur", *a)
    for _ in range(40):
        time.sleep(.25)
        if M.en_marche(): break
    return p, M
p, M = mixeur("--type", "atem-mini-pro", "--nom", "Régie d'essai", "--id", "1")
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(3); s.sendto(bytes.fromhex("10143ab100000000003a0000") + bytes.fromhex("0100000000000000"), ("127.0.0.1", 9910))
try: r = s.recv(2048)
except OSError as e: r = b""
dit(len(r) >= 12 and r[0] & 0x10, "un client ATEM reçoit sa réponse", r.hex() + journal("melangeur-moteur")[-500:]); M.commande("pgm 3"); time.sleep(.6); e = M.lire_etat() or {}; dit(e.get("programme") == 3, "une commande locale passe la caméra 3 à l'antenne", e)
q = appli("melangeur-moteur", "--type", "atem-mini-extreme", "--id", "2"); q.wait(15); dit((M.lire_etat(2) or {}).get("erreur", "").startswith("Un "), "un deuxième ATEM à la même adresse est refusé, avec la raison", M.lire_etat(2))
M.commande("stop"); p.wait(10); dit(not M.en_marche(), "Arrêter l'arrête")
p, M = mixeur("--type", "vmix", "--id", "1"); s = socket.create_connection(("127.0.0.1", 8099), 5); s.settimeout(5); s.recv(200); s.sendall(b"TALLY\r\n"); t = s.recv(200); dit(t.startswith(b"TALLY OK"), "un client vMix lit le tally", t); M.commande("stop"); p.wait(10)

# --- Backup : une carte (disque virtuel), deux destinations, tout relu
disque = [d for d in compat.disques() if d["nom"] == "CARTE_A001"]; dit(disque and not disque[0]["systeme"], "la carte est vue, avec son nom", compat.disques())
if disque:
    k = disque[0]["point"]; h = {}; random.seed(13)
    for n, t in (("DCIM/A001C001.mov", 9_000_003), ("DCIM/A001C002.mov", 17_000_000), ("SON/é bruit de plateau.wav", 1_200_000), ("vide.txt", 0)):
        f = k + n; os.makedirs(os.path.dirname(f), exist_ok=True); b = random.randbytes(t // 2) + b"\r\n\x1a" * (t // 6) if t else b""; open(f, "wb").write(b); h[n] = hashlib.md5(b).hexdigest()
    import gi; gi.require_version("Gtk", "4.0"); from gi.repository import GLib
    import fen_backup as F; from xiii import config
    cfg = config.charger(); m = F.Moteur(types.SimpleNamespace(cfg=cfg), ecouter=False); m.poser_destination(compat.ntpath.join(B, "Rushes"), 1); m.poser_destination(compat.ntpath.join(B, "Navette"), 2); m.set_nom("J03"); m.fenetre = types.SimpleNamespace(ajouter=lambda s: None)
    s1 = next(x for x in m.supports() if x["nom"] == "CARTE_A001"); ok, pourquoi = m.demarrer(s1); f = time.time() + 120; ctx = GLib.MainContext.default()
    while ok and m.transferts[-1]["etat"] in F.B.EN_COURS and time.time() < f: ctx.iteration(False); time.sleep(.02)
    t = m.transferts[-1] if ok else {}; dit(ok and t["etat"] == "fini", "la copie va au bout, deux destinations : %s" % t.get("texte"), (pourquoi, t))
    if ok and t["etat"] == "fini":
        L = {n: [hashlib.md5(open(os.path.join(d, n), "rb").read()).hexdigest() for d in (t["dossier"], t["dossier2"])] for n in h}; dit(all(v == [h[n]] * 2 for n, v in L.items()), "chaque fichier est identique à l'original, dans les deux copies", L)
        x = open(t["mhl"], encoding="utf-8").read(); dit("<file>DCIM/A001C001.mov</file>" in x and x.count("<hash>") == 4, "le MHL écrit des chemins lisibles par tous", x[:600]); dit(t.get("pdf") and os.path.getsize(t["pdf"]) > 1500, "le rapport PDF est fait", journal("backup")[-300:])
        ok, _ = m.demarrer(s1); f = time.time() + 30
        while m.transferts[-1]["etat"] in F.B.EN_COURS and time.time() < f: time.sleep(.05)
        dit("Rien de nouveau" in m.transferts[-1]["texte"], "la même carte rebranchée ne recopie rien", m.transferts[-1]["texte"])
    dit(m.est_destination({"id": "x", "chemin": B[:3].replace("\\", "/")}), "le disque qui reçoit les rushes n'est pas proposé à la copie")
    try: os.kill(os.getpid(), 0); vivant = True
    except OSError: vivant = False
    dit(vivant, "demander si un programme vit ne l'arrête pas")
print("%d OK, %d échec(s)" % tuple(N)); sys.stdout.flush(); os._exit(bool(N[1]))
