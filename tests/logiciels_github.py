# OS XIII — les quinze logiciels libres validés le 02/12 : rangement, commandes, séparation de voix. Sans réseau.
# (Les sources elles-mêmes, les paquets et les conteneurs sont essayés pour de vrai par .github/workflows/pack.yml.)
#   python3 tests/logiciels_github.py [DOSSIER_DE_CAPTURES]
import os, sys, stat, subprocess, tempfile
sys.path.insert(0, "/usr/lib/xiii")
T = tempfile.mkdtemp(); os.environ["HOME"] = T; os.environ["XDG_CONFIG_HOME"] = T + "/.config"
os.makedirs(T + "/.config"); os.makedirs(T + "/Films"); open(T + "/.config/user-dirs.dirs", "w").write('XDG_VIDEOS_DIR="$HOME/Films"\nXDG_MUSIC_DIR="$HOME/"\nXDG_PICTURES_DIR="$HOME/Absent"\n')
KO = 0
def dit(ok, t, info=""):
    global KO; KO += not ok; print(("OK        " if ok else "ÉCHEC     ") + t + (" : %s" % (info,) if info and not ok else ""), flush=True)
from xiii import pack as P, espaces as E, conteneurs as C, winapps as W, separer as Z, logiciels as L, miroir as M

cles = [x[0] for x in P.PACK]; ranges = [o[1] for x in E.ESPACES.values() for s in x[3] for o in s[1] if o[0] == "pack"]
dit(len(cles) == len(set(cles)) and sorted(cles) == sorted(ranges), "Pack : %d logiciels, chacun rangé une seule fois dans l'appli de sa famille" % len(cles), sorted(set(cles) ^ set(ranges)))
neuf = {"fondobs", "aegisub", "droidcam", "qpwgraph", "digikam", "orcaslicer", "excalidraw", "appflowy", "calibre", "kando", "easyeffects", "openwebui", "jellyfin"}
dit(neuf <= set(cles) and any(o[1] == "xiii-separer" for s in E.ESPACES["video"][3] for o in s[1]) and any(i == "xiii-vm" for i, _o in __import__("xiii.ensemble", fromlist=["x"]).ENSEMBLES["windows"][3]), "Les 15 sont là : 13 dans le pack, Demucs dans Séparer XIII, WinApps dans Windows XIII", neuf - set(cles))
dit(all(os.path.exists("/usr/share/xiii/lucide/%s.svg" % x[8]) for x in P.PACK), "Chaque logiciel a un pictogramme")
R = {k: C.commande_run(k, C.SERVICES[k]) for k in ("excalidraw", "openwebui", "jellyfin")}
port = lambda k: R[k][R[k].index("-p") + 1]
dit(port("excalidraw").startswith("127.0.0.1:") and port("openwebui").startswith("127.0.0.1:") and C.SERVICES["jellyfin"].get("reseau"), "Conteneurs : Excalidraw et Open WebUI ne répondent qu'à ce PC, seul Jellyfin s'ouvre au réseau")
P_ = [p for s in C.SERVICES.values() for p in s.get("ports", [])]; dit(len({p.rsplit(":", 1)[0] + p[-4:] for p in P_}) == len(P_), "Conteneurs : aucun port en double", P_)
vol = [a for a in R["jellyfin"] if a.endswith(":ro")]
dit(vol == [T + "/Films:/media/Films:ro"], "Jellyfin : vos dossiers en lecture seule, jamais le compte entier quand un dossier n'est pas défini", vol)
dit(C.commande_run("openwebui", C.SERVICES["openwebui"]) != R["openwebui"] and any(a.startswith("WEBUI_SECRET_KEY=") for a in R["openwebui"]), "Open WebUI : clé secrète tirée au hasard")
c = W.commande("abc", 4, 2); dit(all(c[i + 1].startswith("127.0.0.1:") for i, a in enumerate(c) if a == "-p") and "--restart=always" not in c, "WinApps : Windows ne répond qu'à ce PC et ne démarre pas avec lui")
W.root = lambda *a, **k: subprocess.CompletedProcess(a, 0, "", ""); W.SOURCE = T; W.installer(16)
dit(stat.S_IMODE(os.stat(W.CONF).st_mode) == 0o600 and 'WAFLAVOR="manual"' in open(W.CONF).read() and W.installe(), "WinApps : mot de passe au hasard, fichier lisible par vous seul")
os.makedirs(T + "/.local/share/applications"); open(T + "/.local/share/applications/word.desktop", "w").write("[Desktop Entry]\nName=Word\nExec=%s/.local/bin/winapps word %%F\n" % T)
open(T + "/.local/share/applications/autre.desktop", "w").write("[Desktop Entry]\nName=Autre\nExec=autre\n"); dit(W.applis() == ["Word"], "WinApps : ses raccourcis sont reconnus", W.applis())
S_ = []; L.S.detacher = lambda a: S_.append(a); P.lancer("flatpak:menu.kando.Kando", None); L.lancer("flatpak:menu.kando.Kando", None)
os.makedirs(T + "/k"); open(T + "/k/flatpak", "w").write('#!/bin/sh\necho "$@" >> %s/k/vu\n[ $1 = ps ] && echo menu.kando.Kando; exit 0\n' % T); os.chmod(T + "/k/flatpak", 0o755); os.makedirs(T + "/.var/app/menu.kando.Kando/config/kando")
open(T + "/.var/app/menu.kando.Kando/config/kando/menus.json", "w").write('{"menus": [{"root": {"name": "Menu d\'exemple"}}]}'); av_ = os.environ["PATH"]; os.environ["PATH"] = T + "/k:" + av_
from xiii import outils; outils.kando(); os.environ["PATH"] = av_
dit(S_ == [["xiii-outil", "kando"]] * 2 and "run menu.kando.Kando --menu Menu d'exemple" in open(T + "/k/vu").read() and "xiii-outil kando" in open(os.environ.get("XIII_SKEL", "/etc/skel") + "/.config/labwc/rc.xml").read(), "Kando : Super + Alt + Espace ouvre son menu, sans passer par un lancement invisible", S_)
dit(M.PREPARER_WEBCAM.count(M.LABEL) == 3 and "video_nr=42" in M.PREPARER_WEBCAM and "/dev/video42" in P.PAR_CLE["droidcam"][4], "DroidCam et miroir Android : la même caméra virtuelle")

# séparation : faux moteur au format de Demucs (dossier modèle/piste, barre de progression sur la sortie d'erreur)
faux = T + "/faux"; open(faux, "w").write('''#!/bin/sh
for a; do [ "$p" = -o ] && o=$a; p=$a; f=$a; done
mkdir -p "$o/htdemucs/son"; printf ' 50%%|####     | 5.85/11.7 [00:01<00:01, 4.0seconds/s]\\r100%%|####| 11.7/11.7 [00:02<00:00, 4.0seconds/s]\\n' >&2
for n in vocals no_vocals; do cp "$f" "$o/htdemucs/son/$n.wav"; done
'''); os.chmod(faux, 0o755); Z.PY = faux
v = T + "/L'interview, prise 1.mov"; subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=d=1", "-c:a", "pcm_s16le", "-y", v], check=True); av = open(v, "rb").read(); X = []
F = Z.separer(v, avance=X.append); F2 = Z.separer(v)
dit(sorted(map(os.path.basename, F)) == ["L'interview, prise 1 (sans voix).wav", "L'interview, prise 1 (voix).wav"] and X == [.5, 1.0] and open(v, "rb").read() == av, "Séparer : voix et reste posés à côté, progression lue, original intact", (F, X))
dit(all(f.endswith(" 2.wav") for f in F2) and not [d for d in os.listdir(T) if d.startswith("xiii-separer-")], "Séparer : une seconde fois n'écrase rien, aucun fichier de travail oublié", F2)
open(T + "/muet.txt", "w").write("x")
try: Z.separer(T + "/muet.txt"); dit(False, "Séparer : fichier sans son refusé")
except RuntimeError as e: dit("pas de piste son" in str(e), "Séparer : fichier sans son refusé avec une phrase claire", e)
# paquet Ubuntu : « libqt6gui6t64 » n'existe pas chez Debian, « libqt6gui6 » oui (faux apt-cache)
os.makedirs(T + "/d/DEBIAN"); open(T + "/d/DEBIAN/control", "w").write("Package: x\nVersion: 1\nArchitecture: all\nMaintainer: x\nDepends: libqt6gui6t64 (>= 6.1), libgtk-3-0t64, libc6\nDescription: x\n")
os.makedirs(T + "/b"); open(T + "/b/apt-cache", "w").write('#!/bin/sh\ncase $2 in libqt6gui6|libgtk-3-0t64) echo "  Candidate: 1";; esac\n'); os.chmod(T + "/b/apt-cache", 0o755)
os.environ["PATH"] = T + "/b:" + os.environ["PATH"]; subprocess.run(["dpkg-deb", "-b", T + "/d", T + "/x.deb"], check=True, capture_output=True); C2 = __import__("xiii.config", fromlist=["x"]); C2.adapter_deb(T + "/x.deb")
v = subprocess.run(["dpkg-deb", "-f", T + "/x.deb", "Depends"], capture_output=True, text=True).stdout.strip(); dit(v == "libqt6gui6 (>= 6.1), libgtk-3-0t64, libc6", "Paquets Ubuntu : noms de bibliothèques adaptés à Debian (NDI pour OBS)", v)
print("LOGICIELS GITHUB " + ("OK" if not KO else "%d ÉCHEC(S)" % KO)); sys.exit(bool(KO))
