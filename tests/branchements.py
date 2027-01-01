# OS XIII — Branchements : un faux ordinateur, avec les pannes de vitesse qu'on rencontre vraiment.   python3 tests/branchements.py
# Application développée par Matthieu Lamotte.
import os, struct, subprocess, sys, tempfile
sys.path.insert(0, "/usr/lib/xiii")
from xiii import branchements as B
N = [0, 0]
def dit(ok, quoi, info=""): N[0 if ok else 1] += 1; print(("OK        " if ok else "ÉCHEC     ") + quoi + ((" : %s" % (info,)) if info != "" and not ok else ""), flush=True)
R = tempfile.mkdtemp(prefix="xiii-sys-"); B.SYS = R; U = R + "/bus/usb/devices"
def poser(d, **k):
    os.makedirs(d, exist_ok=True)
    for n, v in k.items():
        f = os.path.join(d, n); os.makedirs(os.path.dirname(f), exist_ok=True); open(f, "wb" if isinstance(v, bytes) else "w").write(v)
def cle(n, classe, **k): poser(U + "/" + n, **k); poser("%s/%s/%s:1.0" % (U, n, n), bInterfaceClass=classe)
bos = lambda *C: b"\x05\x0f" + struct.pack("<HB", 5 + sum(map(len, C)), len(C)) + b"".join(C)
SS = b"\x0a\x10\x03\0\x0e\0\x01\x0a\xff\x07"; SSP = b"\x14\x10\x0a\0\x01\0\0\0\0\x11\0\0" + struct.pack("<II", 10 << 16 | 3 << 4, 10 << 16 | 3 << 4 | 1 << 7); LPM = b"\x07\x10\x02\x02\0\0\0"
cle("1-1", "08", speed="480", version=" 2.10", manufacturer="SanDisk", product="Extreme PRO CFexpress", bos_descriptors=bos(LPM, SS, SSP))
cle("2-1", "08", speed="5000", version=" 3.20", manufacturer="Samsung", product="T7", bos_descriptors=bos(LPM, SS))
cle("1-2", "03", speed="12", version=" 2.00", manufacturer="Logitech", product="Souris")
cle("1-3", "08", speed="480", version=" 2.00", product="Vieux lecteur SD")
cle("1-4", "09", speed="480", version=" 2.00", product="Hub"); cle("1-4.2", "08", speed="480", version=" 2.10", product="Lecteur SD UHS-II", bos_descriptors=bos(SS))
L = {e["nom"]: e for e in B.usb()}
x = L["SanDisk Extreme PRO CFexpress"]; dit("10 Gbit/s" in x["souci"] and "USB 2" in x["souci"] and "56\u00a0min au lieu de 2\u00a0min" in x["souci"], "lecteur rapide sur une prise lente : dit, avec le temps perdu par carte", x)
dit(not L["Samsung T7"]["souci"] and not L["Logitech Souris"]["souci"], "ce qui va bien n'est pas dérangé")
dit(not L["Vieux lecteur SD"]["souci"] and "56\u00a0min" in L["Vieux lecteur SD"]["note"], "un lecteur USB 2 n'est pas en panne, seulement lent", L["Vieux lecteur SD"])
dit("multiprise" in L["Lecteur SD UHS-II"]["souci"], "la multiprise en cause est nommée", L["Lecteur SD UHS-II"])
P = R + "/devices/pci0/0000:00:01.0"
def carte(k, classe, pont, **v): poser(R + "/devices/p%s" % k, max_link_speed=pont[0] + " GT/s PCIe", max_link_width=str(pont[1])); poser(R + "/devices/p%s/%s" % (k, k), **{"class": "0x%s0000" % classe}, **v); os.makedirs(R + "/bus/pci/devices", exist_ok=True); os.symlink(R + "/devices/p%s/%s" % (k, k), R + "/bus/pci/devices/" + k)
V = lambda a, b, c, d: dict(current_link_speed=a + " GT/s PCIe", max_link_speed=b + " GT/s PCIe", current_link_width=str(c), max_link_width=str(d))
carte("0000:01:00.0", "03", ("16.0", 16), **V("2.5", "16.0", 16, 16)); carte("0000:02:00.0", "04", ("8.0", 8), **V("8.0", "8.0", 1, 8)); carte("0000:03:00.0", "01", ("8.0", 4), **V("8.0", "16.0", 4, 4))
B.noms_pci = lambda: {"0000:01:00.0": "GeForce", "0000:02:00.0": "DeckLink", "0000:03:00.0": "SSD NVMe"}; L = {e["nom"]: e for e in B.pci()}
dit(not L["GeForce"]["souci"] and "repos" in L["GeForce"]["note"] and "1 voies sur 8" in L["DeckLink"]["souci"] and not L["SSD NVMe"]["souci"] and "s'arrête là" in L["SSD NVMe"]["note"], "PCIe : la carte graphique au repos n'est pas une panne, la carte mal enfoncée si", L)
poser(R + "/devices/ata2/host1/sda", **{"queue/rotational": "0", "device/model": "SSD 870"}); os.makedirs(R + "/block"); os.symlink(R + "/devices/ata2/host1/sda", R + "/block/sda"); poser(R + "/class/ata_link/link2", sata_spd="3.0 Gbps", hw_sata_spd_limit="6.0 Gbps")
dit("3 Gbit/s sur un port qui fait 6" in B.sata()[0]["souci"], "SSD bridé par son câble", B.sata())
BIN = tempfile.mkdtemp(); os.environ["PATH"] = BIN + ":" + os.environ["PATH"]; vrai = subprocess.run
poser(R + "/class/net/enp0s25", type="1", operstate="up", speed="100", duplex="full", **{"statistics/rx_crc_errors": "0", "device/x": ""}); poser(R + "/class/net/wlan0", type="1", operstate="up", **{"device/x": "", "wireless/x": ""})
B.subprocess = type("S", (), {"run": staticmethod(lambda a, **k: type("r", (), {"stdout": "Supported link modes: 10baseT/Half 100baseT/Full 1000baseT/Full\nAdvertised link modes: x" if "ethtool" in a[0] else '[{"name":"DP-1","make":"LG","model":"27GP","enabled":true,"modes":[{"width":2560,"height":1440,"refresh":59.95,"current":true},{"width":2560,"height":1440,"refresh":144.0},{"width":1920,"height":1080,"refresh":240.0}]}]'})()), "TimeoutExpired": subprocess.TimeoutExpired})
n = B.reseau(); dit(len(n) == 1 and "câble" in n[0]["souci"], "câble réseau abîmé : 100 au lieu de 1000, Wi-Fi laissé de côté", n)
e = B.ecrans(); dit("144 images par seconde, il est réglé sur 60" in e[0]["souci"] and e[0]["page"] == "affichage", "écran 144 Hz laissé à 60, à la même définition", e)
dit(len(B.tout()) == 12, "tout réuni", len(B.tout())); print("%d OK, %d échec(s)" % tuple(N)); sys.exit(bool(N[1]))
