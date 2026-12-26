# OS XIII — les appareils de la maison (RS1) : lecture des cartes de visite, liste, ouverture, conversation.
# Le réseau est faux du début à la fin : cet essai n'envoie rien aux machines qui l'entourent.
# Application développée par Matthieu Lamotte.
import os, sys, tempfile, time, struct
H = os.environ["HOME"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P_ = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P_): config.partage = lambda n: os.path.join(P_, n)
from xiii import gustave as G, voisinage as V, reglages as RG, cerveau as C
rates = []
def dire(ok, quoi, detail=None):
    print("%-9s GUSTAVE et la maison : %s%s" % ("OK" if ok else "ÉCHEC", quoi, "" if ok else " → %r" % (detail,)))
    if not ok: rates.append(quoi)
def refuse(f, *a):
    try: f(*a); return ""
    except ValueError as e: return str(e)
nom = lambda t: b"".join(bytes([len(x.encode())]) + x.encode() for x in t.split(".")) + b"\0"
rr = lambda n, g, v: nom(n) + struct.pack("!2HIH", g, 1, 120, len(v)) + v
txt = lambda *L: b"".join(bytes([len(x.encode())]) + x.encode() for x in L)
b = struct.pack("!6H", 0, 0x8400, 0, 2, 0, 0) + rr("_googlecast._tcp.local", 12, nom("Chromecast-abc._googlecast._tcp.local")) + rr("Chromecast-abc._googlecast._tcp.local", 16, txt("id=12", "md=Chromecast Ultra", "fn=Télé du salon"))
x = V._ranger({"nom": "", "services": set(), "txt": ""}, V._dns(b)); dire(x["nom"] == "Télé du salon" and "_googlecast._tcp" in x["services"] and "Chromecast Ultra" in x["txt"], "l'annonce d'un Chromecast est lue", x)
F = b"HTTP/1.1 200 OK\r\nLOCATION: http://%s:49152/desc.xml\r\nST: upnp:rootdevice\r\n\r\n"
dire(V._lieu_de(F % b"192.168.1.20", "192.168.1.20") and not V._lieu_de(F % b"example.com", "192.168.1.20") and not V._lieu_de(F % b"127.0.0.1", "192.168.1.20"), "une fiche UPnP n'est lue que chez l'appareil qui répond")
f = V._fiche("<root><device><deviceType>urn:MediaServer</deviceType><friendlyName>NAS <b></friendlyName><friendlyName>DiskStation</friendlyName><manufacturer>Synology</manufacturer><modelName>DS923+</modelName></device></root>"); dire(f and f["nom"] == "DiskStation" and f["modele"] == "DS923+", "la fiche d'un NAS", f)
W = """Interface : 192.168.1.10 --- 0xb
  Adresse Internet      Adresse physique      Type
  192.168.1.254         f4-ca-e5-11-22-33     dynamique
  192.168.1.255         ff-ff-ff-ff-ff-ff     statique
  224.0.0.22            01-00-5e-00-00-16     statique"""
P = """IP address       HW type     Flags       HW address            Mask     Device
192.168.1.20     0x1         0x2         00:11:32:aa:bb:cc     *        eth0
192.168.1.77     0x1         0x0         00:00:00:00:00:00     *        eth0"""
dire(V._lire_table(W) == {"192.168.1.254": "f4:ca:e5:11:22:33"} and V._lire_table(P) == {"192.168.1.20": "00:11:32:aa:bb:cc"} and V._lire_table("? (192.168.1.9) at 0:11:32:a:b:c on en0") == {"192.168.1.9": "00:11:32:0a:0b:0c"}, "la table du système, sous Windows, Linux et Mac", (V._lire_table(W), V._lire_table(P)))
dire(V.privee("192.168.1.2") and not V.privee("8.8.8.8") and not V.privee("127.0.0.1") and not V.privee("169.254.1.1"), "seulement les adresses de la maison")

if sys.platform == "win32": p_ = V.passerelle(); dire(p_.count(".") == 3, "Windows donne l'adresse de la box (lue dans sa table, sans rien envoyer)", p_)

# --- une maison entière, fausse
OUVERTS = {"192.168.1.254": [80, 443], "192.168.1.20": [445, 5000], "192.168.1.30": [80, 631, 9100], "192.168.1.40": [8009], "192.168.1.60": [445, 3389]}
def pose(sans=()):
    V.moi = lambda: "192.168.1.10"; V.passerelle = lambda: "192.168.1.254"; V._saluer = lambda L: salues.append(len(L))
    V.table = lambda: {k: v for k, v in {"192.168.1.254": "f4:ca:e5:11:22:33", "192.168.1.20": "00:11:32:aa:bb:cc", "192.168.1.30": "00:1b:a9:01:02:03", "192.168.1.40": "a4:77:33:01:02:03", "192.168.1.50": "da:a1:19:01:02:03", "192.168.1.60": "00:d8:61:01:02:03"}.items() if k not in sans}
    V._annonces = lambda: {k: v for k, v in {"192.168.1.40": x, "192.168.1.30": {"nom": "Brother HL-L2350DW", "services": {"_ipp._tcp"}, "txt": ""}}.items() if k not in sans}
    V._upnp = lambda: {k: v for k, v in {"192.168.1.20": f}.items() if k not in sans}
    V._porte = lambda ip, p: p in OUVERTS.get(ip, ()); V._titre = lambda ip, P: (V._court("Freebox OS :: Connexion"), "nginx") if ip.endswith(".254") else ("", ""); V._nom_inverse = lambda ip: "TOUR-MONTAGE" if ip.endswith(".60") else ""
salues = []; pose(); V.regarder(True); T = V.tableau(); D = {y["ip"]: y for y in T["L"]}
dire(T["etat"]["etape"] == "fini" and salues == [253] and len(D) == 7, "le tour du réseau finit et trouve tout le monde", (T["etat"], list(D)))
dire([D["192.168.1.%d" % i]["genre"] for i in (254, 20, 30, 40, 50, 60, 10)] == ["box", "nas", "imprimante", "tele", "tel", "pc", "pc"], "chacun est reconnu", {k: v["genre"] for k, v in D.items()})
dire(D["192.168.1.254"]["nom"] == "Freebox OS" and D["192.168.1.60"]["nom"] == "TOUR-MONTAGE" and D["192.168.1.10"]["moi"] and T["L"][0]["genre"] == "box", "un nom lisible, la box en premier", [y["nom"] for y in T["L"]])
ouverts = []; RG._ouvrir = ouverts.append; n = D["192.168.1.20"]["id"]; V.ordonner({"faire": "ouvrir", "id": n, "quoi": "page"}); V.ordonner({"faire": "ouvrir", "id": n, "quoi": "dossiers"})
dire(ouverts == ["http://192.168.1.20:5000/", "\\\\192.168.1.20" if G.WINDOWS else "smb://192.168.1.20/"], "la page et les dossiers du NAS s'ouvrent", ouverts)
dire("retrouve plus" in refuse(V.ouvrir, "http://exemple.com") and "ni page ni dossier" in refuse(V.ouvrir, D["192.168.1.50"]["id"]) and "ni page ni dossier" in refuse(V.ouvrir, D["192.168.1.30"]["id"], "dossiers") and len(ouverts) == 2, "on n'ouvre que ce qui est dans la liste")
V.ordonner({"faire": "nommer", "id": n, "nom": "NAS du studio<script>", "genre": "nas"}); pose(sans=("192.168.1.20",)); V.regarder(True); y = next(z for z in V.liste() if z["id"] == n)
dire(y["nom"] == "NAS du studio script" and not y["la"] and y["reveil"] and not y["acces"], "le nom choisi reste, et le NAS éteint se réveille", y); from xiii import ordis; appels = []; ordis.appel_reveil = appels.append; r = V.ordonner({"faire": "reveiller", "id": n}); dire(appels == [["00:11:32:aa:bb:cc"]] and "Appel envoyé" in r["dit"], "l'appel de réveil part vers sa prise", appels)
V.nommer(n, "NAS du studio"); pose(); V.regarder(True); V.moi = lambda: "8.8.8.8"; dire("réseau de maison" in refuse(V.regarder), "sur une adresse publique, il ne regarde pas"); V.moi = lambda: ""; dire("aucun réseau" in refuse(V.regarder), "sans réseau, il le dit"); pose()

# --- dans la conversation
class Ecran:
    def etat(self, *a): pass
    def outil(self, *a): pass
d = type("D", (), {"ecran": Ecran()})()
OUI = ["quels appareils sont connectés à mon réseau ?", "Tu peux me lister les équipements du réseau", "qui est connecté à ma box ?", "qu'est-ce qui est branché sur mon wifi", "scanne le réseau", "tu vois quoi sur le réseau ?", "montre-moi les appareils de la maison"]
NON = ["comment brancher un appareil sur le réseau ?", "mon wifi est lent", "écris un post pour les réseaux sociaux", "quel appareil photo acheter ?", "ouvre le dossier Rushes", "ouvre Resolve", "ouvre-moi une bière", "quel ordinateur pour le montage ?", "montre-moi une recette de crêpes", "ouvre une box de sushis", "va te coucher", "c'est quoi un NAS ?", "ouvre youtube.com", "quelle est l'adresse du restaurant ?", "ouvre la télévision de demain soir en grand format papier"]
R = {t: V.repondre(d, t) for t in OUI}; dire(all(r and "6 appareils" in r and "NAS du studio" in r for r in R.values()), "« quels appareils… » : la liste, avec les fautes d'usage", {k: v for k, v in R.items() if not v or "6 appareils" not in v}); print("INFO     ", R[OUI[0]].replace("\n", " / "))
R = {t: V.repondre(d, t) for t in NON}; dire(not [t for t, r in R.items() if r], "le reste de la conversation n'est pas détourné", {t: r for t, r in R.items() if r})
ouverts.clear(); r = [V.repondre(d, t) for t in ("ouvre le NAS", "ouvre la page de ma box", "tu peux ouvrir l'imprimante ?", "va sur TOUR-MONTAGE", "ouvre les fichiers du nas du studio")]
s = "\\\\%s" if G.WINDOWS else "smb://%s/"; dire(ouverts == [s % "192.168.1.20", "http://192.168.1.254/", "http://192.168.1.30/", s % "192.168.1.60", s % "192.168.1.20"] and all("J'ouvre" in z for z in r), "« ouvre le NAS », « la page de ma box »…", (ouverts, r))
dire(V.repondre(d, "c'est quoi l'adresse IP de l'imprimante ?") == "Brother HL-L2350DW : 192.168.1.30" and "Télé du salon" in (V.repondre(d, "quelle est l'ip de la télé") or ""), "l'adresse de l'imprimante", V.repondre(d, "c'est quoi l'adresse IP de l'imprimante ?"))
V.ordonner({"faire": "oublier", "id": D["192.168.1.60"]["id"]}); dire("TOUR-MONTAGE" not in [z["nom"] for z in V.liste()], "oublier un appareil")
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(bool(rates))
