# OS XIII — suites demandées sur les outils existants (mélangeur réseau, renommer en lot, atelier de code, réseau de plateau, ma journée). Sans réseau ni matériel.
#   python3 tests/suites.py
import os, sys, json, time, socket, base64, subprocess, tempfile, datetime
sys.path.insert(0, "/usr/lib/xiii")
T = tempfile.mkdtemp(); os.environ["HOME"] = T; os.environ["XDG_CONFIG_HOME"] = T + "/.config"; os.environ["XDG_RUNTIME_DIR"] = T; os.makedirs(T + "/.config"); os.makedirs(T + "/XIII")
KO = 0
def dit(ok, t, info=""):
    global KO; KO += not ok; print(("OK        " if ok else "ÉCHEC     ") + t + (" : %s" % (info,) if info and not ok else ""), flush=True)
def attendre(f, s=5):
    fin = time.time() + s
    while time.time() < fin:
        if (r := f()): return r
        time.sleep(.05)
    return f()

# --- mélangeur réseau
from xiii import melangeur as M
from xiii.tally_moteur import WS
lance = lambda *a: subprocess.Popen([sys.executable, "-c", "import sys; sys.path.insert(0, '/usr/lib/xiii'); from xiii.melangeur import main; main()", *a], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
# les ports d'usine peuvent être pris par la machine de test : adresses de boucle locale propres au test
P1 = lance("--type", "obs", "--ip", "127.0.0.77", "--entrees", "4"); attendre(lambda: 1 in M.en_marche()); P2 = lance("--type", "atem-mini-pro", "--ip", "127.0.0.77"); attendre(lambda: 2 in M.en_marche())
dit(set(M.en_marche()) == {1, 2} and M.lire_etat(2)["famille"] == "atem", "Mélangeur : deux mélangeurs en même temps, chacun son numéro", M.en_marche().keys())
dit(lance("--type", "atem-tvs-hd", "--ip", "127.0.0.77").wait(10) == 2 and "tourne déjà à cette adresse" in M.lire_etat(3)["erreur"] and M.libre() == 3, "Mélangeur : deux ATEM à la même adresse refusés avec une phrase claire")
s = socket.create_connection(("127.0.0.77", 4455), 3)
s.sendall(b"GET / HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Protocol: obswebsocket.json\r\nSec-WebSocket-Version: 13\r\n\r\n")
h = b""
while b"\r\n\r\n" not in h: h += s.recv(1)
ws = WS(s, client=True); s.settimeout(4); lit = lambda: json.loads(ws.lire()[1]); hello = lit(); ws.envoyer(json.dumps({"op": 1, "d": {"rpcVersion": 1}}).encode()); idt = lit()
dit(b"s3pPLMBiTxaQ9kYGzzhZRbK+xOo=" in h and hello["op"] == 0 and idt == {"op": 2, "d": {"negotiatedRpcVersion": 1}}, "Mélangeur OBS : se présente comme obs-websocket 5", (h, hello, idt))
def req(t, d=None):
    ws.envoyer(json.dumps({"op": 6, "d": {"requestType": t, "requestId": t, "requestData": d or {}}}).encode()); ev = []
    while (x := lit())["op"] != 7: ev.append(x["d"]["eventType"])
    return x["d"], ev
L = req("GetSceneList")[0]["responseData"]; r = req("SetCurrentProgramScene", {"sceneName": "Caméra 3"}); non = req("SetCurrentProgramScene", {"sceneName": "Rien"})[0]["requestStatus"]
dit([x["sceneName"] for x in L["scenes"]] == ["Noir", "Caméra 4", "Caméra 3", "Caméra 2", "Caméra 1"] and r[1] == ["CurrentProgramSceneChanged"] and M.lire_etat(1)["programme"] == 3 and non["code"] == 600, "Mélangeur OBS : scènes, coupe, événement, scène inconnue refusée", (L, r, non))
s.close(); M.commande("cut", 2); dit(attendre(lambda: M.lire_etat(2)["programme"] == 2) and M.lire_etat(1)["programme"] == 3, "Mélangeur : la commande locale va au bon mélangeur")
lance("--stop").wait(10); P1.wait(5); P2.wait(5); dit(not M.en_marche(), "Mélangeur : --stop les arrête tous")
class Faux(M.PontMELANGO):
    def __init__(self, m): self.m = m; self.etat = ""; self.code = ""; self.ordres = []; m.pont = self
    def envoyer(self, a): self.ordres.append(a)
m = M.Melangeur("atem-mini-pro", "", 4, "x", 5); f = Faux(m); bus = lambda pg, pv: {"k": "state", "remote": 1, "groups": [{"id": "bus", "items": [{"h": "PREVIEW"}] + [{"a": "pvw:in%d" % i, "n": n, "c": "pv" if i == pv else ""} for i, n in ((1, "Lola"), (2, "Max"))]
     + [{"a": "pgm:" + k, "n": k, "c": "pg" if k == pg else ""} for k in ("in1", "in2", "ddr1")]}]}
f.recevoir(bus("in2", 1)); a1 = (m.programme, m.preview, m.noms[1], m.noms[3], f.etat); f.recevoir(bus("ddr1", 1)); m.set_programme(1); m.cut(); m.auto(); m.basculer_noir()
dit(a1 == (2, 1, "Lola", "Caméra 3", "relie") and f.ordres == ["pgm:in1", "take", "auto", "ftb"], "MELANGO : noms, programme et preview suivis ; chaque ordre part vers la vraie image", (a1, f.ordres))

# --- renommer en lot
from xiii import renommage as R
d = T + "/Carte A"; os.makedirs(d + "/CLIP")
for n, tc in (("A001C001_1", "10:00:00:00"), ("A001C002_1", "10:02:03:04")):
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=64x36:d=0.2:r=25", "-timecode", tc, "-y", d + "/CLIP/%s.mov" % n], check=True); open(d + "/CLIP/%s.xml" % n, "w").write("x")
open(d + "/verif.mhl", "w").write("<hashlist><hash><file>CLIP/A001C001_1.mov</file><md5>aa</md5></hash><hash><file>CLIP/A001C002_1.mov</file></hash><hash><file>autre.mov</file></hash></hashlist>")
open(d + "/verif.txt", "w").write("Source : CLIP\n\naa\t10\tOK\tCLIP/A001C001_1.mov\n"); open(d + "/verif.xiii.json", "w").write(json.dumps({"data": {"clips": ["A001C001_1"], "fichiers": [{"nom": "CLIP/A001C002_1.mov"}]}}))
av = {f: open(d + "/" + f).read() for f in ("verif.mhl", "verif.txt", "verif.xiii.json")}
r = dict(R.DEFAUT, modele="{bobine}_{tc}", sous_dossiers=True); F = R.lister(d, r); P = R.plan(F, r)
dit([os.path.basename(x) for x in F] == ["A001C001_1.mov", "A001C001_1.xml", "A001C002_1.mov", "A001C002_1.xml"] and [os.path.basename(x[1]) for x in P] == ["A001_10000000.mov", "A001_10000000.xml", "A001_10020304.mov", "A001_10020304.xml"], "Renommer : bobine et timecode lus dans le rush, le .xml suit son .mov, les rapports gardent leur nom", (F, P))
R.appliquer(d, P); t = open(d + "/verif.mhl").read(); tx = open(d + "/verif.txt").read(); j = json.load(open(d + "/verif.xiii.json"))
dit("<file>CLIP/A001_10000000.mov</file><md5>aa</md5>" in t and "<file>autre.mov</file>" in t and "\tCLIP/A001_10000000.mov" in tx and j["data"] == {"clips": ["A001_10000000"], "fichiers": [{"nom": "CLIP/A001_10020304.mov"}]}, "Renommer : les rapports MHL, texte et BACKUPO suivent, les sommes ne changent pas", (t, tx, j))
R.annuler(d); dit(open(d + "/verif.mhl").read() == av["verif.mhl"] and open(d + "/verif.txt").read() == av["verif.txt"] and json.load(open(d + "/verif.xiii.json")) == json.loads(av["verif.xiii.json"]), "Renommer : annuler remet aussi les rapports comme avant")
P = R.plan([d + "/CLIP/A001C001_1.xml"], dict(R.DEFAUT, modele="{tc}")); dit(P[0][1] == P[0][0] and "timecode" in P[0][2], "Renommer : un fichier sans timecode est signalé, pas renommé n'importe comment", P)

# --- atelier de code
from xiii import projet_code as PC
C_ = T + "/Code XIII"; os.makedirs(C_); f = PC.creer(C_, "Écran d'été", "cpp"); dd = os.path.dirname(f); g = PC.creer(C_, "Écran d'été", "cpp", True, ('Wi"Fi', "s\\cret"))
dit(os.path.relpath(f, C_) == "Ecran_d_ete/Ecran_d_ete.ino" and "Ecran_d_ete_2" in g and PC.projet(dd + "/affichage.h", C_) == (dd, "arduino") and [os.path.basename(x) for x in PC.fichiers((dd, "arduino"))] == ["Ecran_d_ete.ino", "affichage.cpp", "affichage.h"], "Atelier : projet à plusieurs fichiers, nom accepté par Arduino, fichier principal d'abord", (f, g))
h = open(os.path.dirname(g) + "/reseau.h").read(); dit(r'#define WIFI_NOM "Wi\"Fi"' in h and r'"s\\cret"' in h and PC.garde_le_sans_fil([open(g).read()]) and not PC.garde_le_sans_fil(["// ArduinoOTA.handle();\nvoid loop() {}"]), "Atelier : projet sans fil, codes à part et bien échappés ; un programme sourd au Wi-Fi est repéré", h)
open(C_ + "/seul.ino", "w").write("x"); os.makedirs(C_ + "/pio/src"); open(C_ + "/pio/platformio.ini", "w").write("x"); open(C_ + "/pio/src/main.cpp", "w").write("x"); os.makedirs(C_ + "/pio/lib/a"); open(C_ + "/pio/lib/a/a.h", "w").write("x")
dit(PC.projet(C_ + "/seul.ino", C_) is None and PC.projet(C_ + "/pio/src/main.cpp", C_) == (C_ + "/pio", "pio") and [os.path.basename(x) for x in PC.fichiers((C_ + "/pio", "pio"))] == ["main.cpp", "platformio.ini"], "Atelier : programme seul et projet PlatformIO reconnus, bibliothèques embarquées cachées")
dit(PC.bibliotheque_manquante("x.ino:3:10: fatal error: Adafruit_SSD1306.h: No such file or directory") == "Adafruit_SSD1306.h", "Atelier : bibliothèque manquante lue dans l'erreur")
cli = T + "/cli"; open(cli, "w").write("""#!/bin/sh
echo "$@" >> %s/cli.vu
case "$1 $2" in "lib search") echo '{"libraries":[{"name":"Autre","latest":{"version":"1.0","sentence":"x"}},{"name":"FastLED","latest":{"version":"3.7.0","sentence":"Rubans","author":"D"}}]}';;
"lib list") echo '{"installed_libraries":[{"library":{"name":"FastLED","version":"3.7.0"}}]}';; "lib install") [ "$3" = Rien ] && { echo '{"error":"Library not found"}'; exit 1; }; echo '{}';;
"compile --fqbn") printf programme > "$5/$(basename "$6").ino.bin";; esac
""" % T); os.chmod(cli, 0o755)
try: PC.installer(cli, "Rien"); e_ = ""
except RuntimeError as e: e_ = str(e)
dit(PC.chercher(cli, "FastLED.h")[0] == {"nom": "FastLED", "version": "3.7.0", "phrase": "Rubans", "auteur": "D"} and "provides:FastLED.h" in open(T + "/cli.vu").read() and PC.installees(cli) == {"FastLED": "3.7.0"} and e_ == "Library not found", "Atelier : bibliothèques cherchées, installées, erreur rendue telle quelle", e_)
W = PC.lire_avahi('+;eth0;IPv4;carte;_arduino._tcp;local\n=;eth0;IPv4;ma\\032carte;_arduino._tcp;local;ma-carte.local;192.168.1.50;3232;"board=esp32s3" "auth_upload=yes"\n=;eth0;IPv6;x;_arduino._tcp;local;x;fe80::1;3232;""\n')
dit(W == [("192.168.1.50:3232", "ma carte", True)], "Atelier : cartes ESP32 trouvées par le Wi-Fi", W)
dit("--auth" in PC.envoi_sans_fil(cli, "f", dd, "1.2.3.4:3232", "", T)[2] and "-P 8021" in PC.envoi_sans_fil(cli, "f", dd, "1.2.3.4:3232", "", T)[2] and '"8021", "tcp"' in open(os.environ.get("XIII_PAREFEU", "/usr/local/sbin/xiii-parefeu")).read(), "Atelier : envoi sans fil par un port fixe, ouvert dans le pare-feu, mot de passe jamais affiché")

# --- réseau de plateau (le DHCP, le VLAN et Headscale sont essayés pour de vrai par .github/workflows/suites.yml)
from xiii import reseau as Z, veille_reseau as V, scanip as SC
L = [{"ip": "10.0.0.5", "nom": "ATEM"}]; E, m1 = V.tour(L, {}, {}, t=1000); E, m2 = V.tour(L, E, {}, t=1020); E, m3 = V.tour(L, E, {}, t=1040); E, m4 = V.tour(L, E, {"10.0.0.5": True}, t=1200)
dit(not m1 and m2[0][0] == "ATEM ne répond plus" and not m3 and m4[0][:2] == ("ATEM répond de nouveau", "10.0.0.5, après 3 min."), "Veille du réseau : prévient au deuxième silence, une seule fois, et au retour", (m1, m2, m3, m4))
E, m5 = V.tour(L, E, {}, False); E, m6 = V.tour(L, E, {}, False); dit(len(m5) == 1 and "Ce PC" in m5[0][0] and not m6, "Veille du réseau : câble du PC débranché, une seule phrase")
dit(V.basculer({"ip": "10.0.0.5", "nom": "ATEM"}) and V.liste()[0]["nom"] == "ATEM" and not V.basculer({"ip": "10.0.0.5"}) and not V.liste(), "Veille du réseau : ajouter et retirer un appareil")
P = SC.prises([{"ip": "192.168.1.2"}, {"ip": "192.168.1.42"}, {"ip": "10.0.0.7"}, {"ip": "172.16.0.9"}], [("eth0", "192.168.1.42/24"), ("eth1", "10.0.0.1/24")]); B_ = SC.arbre(P)[0]
dit([(x[0], [a["ip"] for a in x[2]]) for x in P] == [("eth0", ["192.168.1.2"]), ("eth1", ["10.0.0.7"]), ("ailleurs", ["172.16.0.9"])] and all(not (a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]) for i, a in enumerate(B_) for b in B_[i + 1:]), "Plan du réseau : chaque appareil derrière sa prise, aucune boîte sur une autre", P)
Z.interfaces = lambda: [dict(dev="eth0", mode="auto", passerelle="192.168.1.1", ip="", nature="ethernet")]; faits = []; Z.nm = lambda *a, **k: (faits.append(a), (0, "", ""))[1]
dit(not Z.demarrer_autonome("eth0")[0] and not faits and not Z.ajouter_vlan("eth0", 5000)[0], "Réseau autonome : refusé quand une box distribue déjà les adresses", faits)
import yaml; k = Z.kit_headscale(T, "https://Reseau.Exemple.fr/"); y = yaml.safe_load(open(k + "/config/config.yaml")); q = yaml.safe_load(open(k + "/compose.yaml"))
try: Z.kit_headscale(T, "a b;rm"); mal = False
except ValueError: mal = True
dit(y["server_url"] == "https://reseau.exemple.fr" and y["tls_letsencrypt_hostname"] == "reseau.exemple.fr" and "headscale" in q["services"] and mal, "Headscale : dossier du serveur écrit, domaine contrôlé", y["server_url"])

# --- ma journée
from xiii import horaires as H, agenda as A
f_ = {"nom": "Nuit", "jours": [{"date": "2026-12-25", "nom": "J1", "lieu": "Dôme", "times": {"general": "08:00", "pat": "09:00", "lunch": "13:00", "wrap": "19:00"}, "deroule": [{"time": "09:00", "seq": "12", "desc": "Rue"}]},
                               {"date": "2026-12-26", "times": {"general": "20:00", "pat": "21:00", "lunch": "01:00", "wrap": "05:00"}}]}
it = lambda d, **k: dict(kind="item", title="x", dur=d, hard="", reserve=False, status="prep", **{}) | k
c_ = [{"nom": "Conducteur 1", "projet": "Gala", "date": "2026-12-25", "start": "23:30:00", "items": [{"kind": "header"}, it(1200), it(600, reserve=True), it(600, status="cut"), it(600, hard="00:10:00")]}]
H.garder({"feuille": f_, "conducteurs": c_}); H.garder({"feuille": {"jours": []}, "conducteurs": []})
j1 = datetime.datetime(2026, 12, 25, tzinfo=A.ICI); lis = lambda j: [(e["debut"][11:16], e["fin"][11:16], e["titre"], e["source"]) for e in A.evenements(j, j + datetime.timedelta(days=1))]; X = lis(j1); Y = lis(j1 + datetime.timedelta(days=2))
dit(X == [("08:00", "09:00", "Convocation, prêt à tourner à 09:00", "CALL SHEETO"), ("09:00", "13:00", "Tournage", "CALL SHEETO"), ("13:00", "14:00", "Repas", "CALL SHEETO"), ("14:00", "19:00", "Tournage", "CALL SHEETO"), ("23:30", "00:20", "Antenne : Gala", "CONDUCO")],
    "Ma journée : horaires de CALL SHEETO et de CONDUCO, direct qui passe minuit", X)
dit([y_[:3] for y_ in Y] == [("21:00", "01:00", "Tournage"), ("01:00", "02:00", "Repas"), ("02:00", "05:00", "Tournage")], "Ma journée : un tournage de nuit déborde sur le lendemain", Y)

print("SUITES " + ("OK" if not KO else "%d ÉCHEC(S)" % KO)); sys.exit(bool(KO))
