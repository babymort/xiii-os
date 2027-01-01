# Diffusion avec le son et téléviseurs DLNA ; contrôle parental : applis bloquées, demandes d'installation.
# Usage : xvfb-run python3 tests/partage.py [/usr/lib/xiii]      en administrateur : essai réel avec un compte « nobody »
import sys, os, re, json, time, types, socket, shutil, tempfile, threading, subprocess, http.server, urllib.request, urllib.error
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "/usr/lib/xiii")
H = tempfile.mkdtemp(prefix="xiii-partage-"); os.chmod(H, 0o755); os.environ.update(HOME=H, XDG_CONFIG_HOME=H + "/.config", XDG_CACHE_HOME=H + "/.cache")
N = [0, 0]
def dit(ok, quoi, info=""): N[0 if ok else 1] += 1; print(("OK        " if ok else "ÉCHEC     ") + quoi + ((" : %s" % (info,)) if info and not ok else ""))
from xiii import diffusion as D, dlna, parental as PA

# ------------------------------------------------------------------ diffusion : le son
os.makedirs(H + "/bin"); os.environ["PATH"] = H + "/bin:" + os.environ["PATH"]
def outil(n, corps): open(H + "/bin/" + n, "w").write("#!/bin/sh\n" + corps); os.chmod(H + "/bin/" + n, 0o755)
outil("pactl", "echo sortie-hdmi\n"); outil("parec", 'echo "$@" > %s/parec; exec cat /dev/zero\n' % H)
outil("wf-recorder", 'case "$*" in *mpegts*) echo "$@" > %s/wf; exec cat /dev/zero;; *) exit 1;; esac\n' % H); outil("grim", "printf '\\377\\330image'\n")
dit(D.source_son() == "sortie-hdmi.monitor", "son : ce qui sort du PC, pas le micro")
d = D.Diffusion(port=18791, son=True); u = d.demarrer(); u = "http://127.0.0.1:18791/%s/" % d.code
def lire(x, n=4000, methode="GET"):
    try:
        with urllib.request.urlopen(urllib.request.Request(x, method=methode), timeout=5) as r: return r.status, r.headers, r.read(n)
    except urllib.error.HTTPError as e: return e.code, e.headers, b""
p = lire(u, 99999)[2].decode(); dit("Activer le son" in p and 'display:inline' in p and "/%s/son.pcm" % d.code in p, "page : bouton du son")
s = lire(u + "son.pcm"); dit(s[0] == 200 and len(s[2]) == 4000 and "sortie-hdmi.monitor" in open(H + "/parec").read(), "son envoyé à la page")
dit(lire("http://127.0.0.1:18791/faux12/son.pcm")[0] == 404 and lire("http://127.0.0.1:18791/faux12/tv.ts")[0] == 404, "sans le code, ni son ni image")
h = lire(u + "tv.ts", methode="HEAD"); t = lire(u + "tv.ts"); w = open(H + "/wf").read()
dit(h[0] == 200 and h[1]["Content-Type"] == "video/mpeg" and t[0] == 200 and len(t[2]) == 4000 and all(x in w for x in ("libx264", "mpegts", "--audio=sortie-hdmi.monitor", "aac")), "flux du téléviseur : image et son ensemble", (h[0], t[0], w))
time.sleep(1.2); dit(not d.lecteurs and not d.televiseurs, "lecteur parti : plus aucun enregistreur ne tourne", d.lecteurs)
r = urllib.request.urlopen(u + "son.pcm"); time.sleep(.3); L = list(d.lecteurs); d.arreter(); time.sleep(1); dit(L and all(x.poll() is not None for x in L), "arrêt de la diffusion : le son s'arrête aussi")
d = D.Diffusion(port=18792); d.demarrer(); u = "http://127.0.0.1:18792/%s/" % d.code
dit("display:none" in lire(u, 99999)[2].decode() and lire(u + "son.pcm", 9)[1]["Content-Type"].startswith("text/html") and "audio" not in " ".join(d.commande_tv()), "son refusé : ni bouton ni flux"); d.arreter()
if shutil.which("node"):
    js = re.findall(r"<script>(.*?)</script>", p, re.S)[0]
    essai = """
let joue=[],ferme=0; class AC{constructor(){this.currentTime=0;this.destination={}}resume(){}close(){ferme++}createBuffer(c,n){const d=[new Float32Array(n),new Float32Array(n)];return{getChannelData:k=>d[k],n,d}}createBufferSource(){return{connect(){},start(t){joue.push([t,this.buffer.n,this.buffer.d[0][0],this.buffer.d[1][0]])}}}}
const window={AudioContext:AC},E={};const document={getElementById:i=>E[i]||(E[i]={}),documentElement:{},addEventListener(){}};
const M=[new Uint8Array([0,64,0,192,0,64]),new Uint8Array([0,192])];const fetch=async()=>({ok:true,body:{getReader:()=>({read:async()=>M.length?{value:M.shift()}:{done:true},cancel(){}})}});
"""
    r = subprocess.run(["node", "-e", essai + js + ";E.s.onclick();setTimeout(()=>console.log(JSON.stringify([joue,ferme,E.s.textContent])),200)"], capture_output=True, text=True)
    j = json.loads(r.stdout or "[]"); dit(j and [x[1:] for x in j[0]] == [[1, .5, -.5], [1, .5, -.5]] and j[0][1][0] > j[0][0][0] and j[1:] == [1, "Activer le son"], "page : son lu à gauche et à droite, même coupé au milieu d'un échantillon", r.stdout + r.stderr[-200:])

# ------------------------------------------------------------------ DLNA : un faux téléviseur
ordres = []
class TV(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        c = {"/tv.xml": "/commande", "/piege.xml": "http://192.0.2.9/commande"}.get(self.path)
        x = ('<root><device><friendlyName>Salon &amp; bar</friendlyName><serviceList><service><serviceType>urn:schemas-upnp-org:service:AVTransport:1</serviceType><controlURL>%s</controlURL></service></serviceList></device></root>' % c).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(x)
    def do_POST(self): ordres.append((self.headers["SOAPACTION"], self.rfile.read(int(self.headers["Content-Length"])).decode())); self.send_response(200); self.end_headers(); self.wfile.write(b"<ok/>")
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), TV); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = "http://127.0.0.1:%d" % srv.server_port
udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); udp.bind(("127.0.0.1", 0))
def repond():
    _d, a = udp.recvfrom(2000)
    for l in (base + "/tv.xml", base + "/piege.xml", "http://192.0.2.9/tv.xml", "file:///etc/passwd"): udp.sendto(("HTTP/1.1 200 OK\r\nLOCATION: %s\r\n\r\n" % l).encode(), a)
threading.Thread(target=repond, daemon=True).start(); L = dlna.chercher(1.5, 18793, udp.getsockname())
dit(len(L) == 1 and L[0].nom == "Salon & bar" and L[0].commande == base + "/commande", "téléviseur trouvé ; ceux qui renvoient ailleurs sont écartés", L)
if L:
    dlna.jouer(L[0], "http://10.0.0.2:8791/abc/tv.ts?a=1&b=2", "Écran <1>"); dlna.arreter(L[0]); import xml.dom.minidom as X; [X.parseString(c.encode()) for _a, c in ordres]
    dit([o.split("#")[1].strip('"') for o, _c in ordres] == ["Stop", "SetAVTransportURI", "Play", "Stop"] and "a=1&amp;b=2" in ordres[1][1], "téléviseur : adresse envoyée, lecture, arrêt", ordres)

# ------------------------------------------------------------------ contrôle parental
A, B, F = H + "/apps", H + "/usr", H + "/flatpak"; [os.makedirs(x) for x in (A, B, F + "/org.jeu.Truc", H + "/dem")]; os.chmod(H + "/dem", 0o1777)
open(B + "/jeu", "w").write("#!/bin/sh\necho joue\n"); os.chmod(B + "/jeu", 0o755); os.symlink(B + "/jeu", B + "/lien"); open(B + "/python3", "w").write("x"); os.symlink("/usr/bin/env", B + "/sournois")
def app(n, e): open(A + "/%s.desktop" % n, "w").write("[Desktop Entry]\nExec=%s\n" % e)
app("jeu", "env LANG=fr %s/lien %%U" % B); app("py", B + "/python3 x.py"); app("env", B + "/sournois x"); app("shell", "sh -c truc"); app("perso", "/home/x/jeu"); app("flat", "/usr/bin/flatpak run --branch=stable --command=truc org.jeu.Truc @@u %U @@")
c = lambda n: PA.cible(n + ".desktop", (A,), (B + "/", "/usr/bin/"), F)
dit(c("jeu") == B + "/jeu" and c("flat") == F + "/org.jeu.Truc" and [c(x) for x in ("py", "env", "shell", "perso", "absent", "../jeu")] == [None] * 6, "appli bloquée : le bon fichier, jamais un programme commun", [c(x) for x in ("jeu", "flat", "py", "env", "shell", "perso", "absent", "../jeu")])
conf = H + "/parental.json"; json.dump({"nobody": {"on": True, "bloquees": ["jeu.desktop"]}, "ancien": {"on": True}}, open(conf, "w"))
dit(PA.bloquees("nobody", conf) == {"jeu.desktop"} and not PA.soumis("ancien", conf) and PA.DEFAUT["accord"] and not PA.bloquees("root", conf), "un compte déjà réglé garde ses habitudes ; les adultes ne sont pas concernés")
if os.getuid() == 0 and shutil.which("setfacl"):
    vrai = PA.cible; PA.cible = lambda i: vrai(i, (A,), (B + "/",), F); joue = lambda: subprocess.run(["setpriv", "--reuid=nobody", "--regid=nogroup", "--clear-groups", B + "/jeu"], capture_output=True, text=True).stdout.strip() == "joue"
    a = joue(); PA.bloquer(conf, H + "/etat"); b = joue(); r = subprocess.run([B + "/jeu"], capture_output=True).returncode == 0
    os.remove(B + "/jeu"); open(B + "/jeu", "w").write("#!/bin/sh\necho joue\n"); os.chmod(B + "/jeu", 0o755); m = joue(); PA.bloquer(conf, H + "/etat"); m2 = joue()
    json.dump({"nobody": {"on": False, "bloquees": ["jeu.desktop"]}}, open(conf, "w")); PA.bloquer(conf, H + "/etat"); z = joue(); PA.cible = vrai
    if a: dit((b, r, m, m2, z) == (False, True, True, False, True), "blocage réel : l'enfant non, les autres oui ; refait après une mise à jour ; levé à la demande", (a, b, r, m, m2, z))
    else: print("SAUTÉ     blocage réel : dossier d'essai inaccessible à « nobody »")
def comme_nobody(code): return subprocess.run(["setpriv", "--reuid=nobody", "--regid=nogroup", "--clear-groups", sys.executable, "-B", "-c", "import sys; sys.path.insert(0, %r); from xiii import parental as PA; %s" % (sys.path[0], code)], capture_output=True, text=True).stdout.strip()
dem = H + "/dem"; t = PA.demander("flatpak:org.jeu.Truc", "Truc", dem); t2 = PA.demander("flatpak:org.jeu.Truc", "Truc", dem)
dit("envoyée" in t and "déjà faite" in t2 and len(PA.demandes(dem)) == 1, "demande déposée une seule fois", (t, t2))
dit("Demande à un parent" in PA.demander("flatpak:x; reboot", "X", dem) and "Demande à un parent" in PA.demander("github:a/b", "B", dem) and "Demande à un parent" in PA.demander("apt:--allow-x", "Y", dem) and len(PA.demandes(dem)) == 1, "source inconnue ou piégée : pas de demande")
for n, x in (("1-" + "a" * 12, '{"source": "apt:$(reboot)", "nom": "x"}'), ("1-" + "b" * 12, "[]"), ("1-" + "c" * 12, "x" * 5000)): open(dem + "/%s.json" % n, "w").write(x)
os.symlink("/etc/shadow", dem + "/1-%s.json" % ("d" * 12)); os.mkfifo(dem + "/1-%s.json" % ("e" * 12))
q = PA.demandes(dem); dit(len(q) == 1, "demandes piégées ignorées (lien, tuyau, trop gros, commande)", q)
faits = []; vr = PA.subprocess.run; PA.subprocess.run = lambda a, **k: (faits.append(a), types.SimpleNamespace(returncode=0, stdout=""))[1]
k0 = PA.repondre(q[0]["fichier"], "flatpak:org.autre.Chose", True, dem); n0 = len(faits); k1 = PA.repondre("../../etc/passwd", "x", True, dem); k2 = PA.repondre(q[0]["fichier"], q[0]["source"], True, dem); PA.subprocess.run = vr
dit((k0, n0, k1, k2) == (2, 0, 2, 0) and ["flatpak", "install", "--system", "-y", "--noninteractive", "flathub", "org.jeu.Truc"] in faits and not PA.demandes(dem), "accord : installé tel que lu à l'écran ; demande changée entre-temps, rien n'est installé", (k0, n0, k1, k2, faits))
print("%d OK, %d échec(s)" % tuple(N)); sys.exit(bool(N[1]))
