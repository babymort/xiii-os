# OS XIII — Diffuser l'écran : l'écran (ou une zone) est diffusé sur le réseau local et s'ouvre dans n'importe quel
# navigateur (TV connectée, téléphone, tablette, autre PC) par une adresse ou un QR code ; vers une TV Chromecast ou Miracast,
# l'appli « Écrans réseau » (gnome-network-displays) prend le relais.
# Le son du PC part à part, en PCM lu par la page (bouton « Activer le son ») ; pour un téléviseur DLNA (dlna.py), image et son dans un même flux « tv.ts ».
# Moteur : wf-recorder (capture Wayland) en MJPEG, sinon grim image par image ; serveur HTTP en flux « multipart » (aucune
# appli à installer côté spectateur, quelques dixièmes de seconde de retard).
# Application développée par Matthieu Lamotte.
import json, os, sys, time, socket, secrets, html, shutil, subprocess, threading, http.server, socketserver, select, tempfile

PORT = 8791

PAGE = """<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>OS XIII — écran diffusé</title><style>
html,body{margin:0;height:100%;background:#0b0a09;color:#eee9e3;font-family:system-ui,sans-serif}
#e{width:100vw;height:100vh;object-fit:contain;display:block}
#b{position:fixed;top:12px;right:12px;display:flex;gap:8px;opacity:.85}
button{background:#f0b378;color:#1a1a1a;border:0;border-radius: 999px;padding:8px 16px;font-weight:700;cursor:pointer}
#t{position:fixed;top:14px;left:16px;font-weight:700;letter-spacing:1px;color:#f0b378;opacity:.8}
</style></head><body><div id="t">XIII · {NOM}</div>
<img id="e" src="/{CODE}/flux.mjpg" alt="Écran diffusé">
<div id="b"><button id="s" style="display:{SON}">Activer le son</button><button onclick="document.documentElement.requestFullscreen()">Plein écran</button></div>
<script>var e=document.getElementById('e');e.onerror=function(){setTimeout(function(){e.src='/{CODE}/flux.mjpg?'+Date.now()},1500)};
var s=document.getElementById('s'),ctx=null,lect=null;
function taire(){if(lect)lect.cancel();if(ctx)ctx.close();ctx=lect=null;s.textContent='Activer le son'}
s.onclick=function(){
  if(ctx){taire();return}
  ctx=new (window.AudioContext||window.webkitAudioContext)({sampleRate:48000});ctx.resume();s.textContent='Couper le son';var c=ctx,quand=0,reste=new Uint8Array(0);
  fetch('/{CODE}/son.pcm').then(function(r){if(!r.ok)throw 0;lect=r.body.getReader();return (function lire(){return lect.read().then(function(x){
    if(x.done||c!==ctx)return;
    var t=new Uint8Array(reste.length+x.value.length);t.set(reste);t.set(x.value,reste.length);var n=t.length>>2;reste=t.slice(n*4);
    if(n){var v=new DataView(t.buffer),b=c.createBuffer(2,n,48000);for(var k=0;k<2;k++){var d=b.getChannelData(k);for(var i=0;i<n;i++)d[i]=v.getInt16(i*4+k*2,true)/32768}
      if(quand<c.currentTime+.02)quand=c.currentTime+.12;           // en retard : on reprend avec un peu d'avance
      if(quand<c.currentTime+.6){var q=c.createBufferSource();q.buffer=b;q.connect(c.destination);q.start(quand);quand+=n/48000}}   // trop d'avance : on saute, le son reste avec l'image
    return lire()})})()}).then(function(){if(c===ctx)taire()}).catch(function(){if(c===ctx){taire();s.textContent='Son indisponible'}})};
if({TOUCHER}){                    // tablette en second écran : le doigt fait la souris, deux doigts font défiler, un appui long fait le clic droit
  e.style.touchAction='none';e.draggable=false;var F=new Map(),file=[],part=false,long=0,att=0,bas=false,y2=0,x0=0,y0=0;
  var ou=function(v){var r=e.getBoundingClientRect(),L=e.naturalWidth||16,H=e.naturalHeight||10,k=Math.min(r.width/L,r.height/H),w=L*k,h=H*k;
    return [Math.round(Math.max(0,Math.min(1,(v.clientX-r.left-(r.width-w)/2)/w))*65535),Math.round(Math.max(0,Math.min(1,(v.clientY-r.top-(r.height-h)/2)/h))*65535)]};
  var vider=function(){if(part||!file.length)return;part=true;var l=file;file=[];fetch('/{CODE}/doigt',{method:'POST',body:JSON.stringify(l)}).catch(function(){}).then(function(){part=false;vider()})};
  var dire=function(g){if(g[0]=='m'&&file.length&&file[file.length-1][0]=='m')file.pop();file.push(g);vider()};
  var presser=function(){clearTimeout(att);if(att&&!bas){att=0;dire(['b',0,1]);bas=true}};          // un instant d'attente : deux doigts qui arrivent ne doivent pas cliquer
  var lever=function(){clearTimeout(long);clearTimeout(att);att=0;if(bas){dire(['b',0,0]);bas=false}};
  e.oncontextmenu=function(v){v.preventDefault()};
  e.onpointerdown=function(v){v.preventDefault();e.setPointerCapture(v.pointerId);F.set(v.pointerId,v);x0=v.clientX;y0=v.clientY;
    if(!document.fullscreenElement&&v.pointerType=='touch')document.documentElement.requestFullscreen({navigationUI:'hide'}).catch(function(){});
    if(F.size==1){var p=ou(v);dire(['m',p[0],p[1]]);if(v.button==2){dire(['b',1,1]);dire(['b',1,0]);return}att=setTimeout(presser,v.pointerType=='touch'?110:0);
      long=setTimeout(function(){lever();dire(['b',1,1]);dire(['b',1,0])},650)}
    else{lever();y2=v.clientY}};
  e.onpointermove=function(v){if(!F.has(v.pointerId)&&v.pointerType=='touch')return;
    if(Math.abs(v.clientX-x0)+Math.abs(v.clientY-y0)>12){clearTimeout(long);if(F.size==1)presser()}
    if(F.size>1){if(F.keys().next().value!=v.pointerId)return;var d=v.clientY-(F.y||y2);if(Math.abs(d)>24){dire(['r',d>0?-1:1]);F.y=v.clientY}return}
    var p=ou(v);dire(['m',p[0],p[1]])};
  e.onpointerup=e.onpointercancel=function(v){F.delete(v.pointerId);F.y=0;if(!F.size)presser();lever()};
  e.onwheel=function(v){v.preventDefault();dire(['r',v.deltaY>0?1:-1])}}
var veille=function(){if(navigator.wakeLock&&document.visibilityState=='visible')navigator.wakeLock.request('screen').catch(function(){})};document.addEventListener('visibilitychange',veille);veille();          // l'écran de la tablette reste allumé
</script>
</body></html>"""


ENTREE = """<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>OS XIII : écran diffusé</title><style>
body{margin:0;height:100vh;display:grid;place-items:center;background:#0b0a09;color:#eee9e3;font:20px system-ui,sans-serif;text-align:center}
input{font:600 40px monospace;width:7em;text-align:center;padding:12px;border-radius:12px;border:1px solid #57504a;background:#1c1a18;color:inherit}
button{display:block;margin:18px auto 0;font:600 20px system-ui;padding:12px 28px;border:0;border-radius:999px;background:#f0b378;color:#1a1a1a}</style></head>
<body><form onsubmit="location.href='/'+c.value.trim().toLowerCase()+'/';return false"><p>Code affiché sur l'ordinateur</p>
<input id="c" autofocus autocapitalize="off" autocomplete="off" maxlength="6" aria-label="Code"><button>Voir l'écran</button></form></body></html>"""


def nouveau_code():
    return "".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(6))


def source_son():
    """Le son qui sort du PC (« moniteur » de la sortie par défaut), ou None."""
    try: n = subprocess.run(["pactl", "get-default-sink"], capture_output=True, text=True, timeout=3).stdout.strip()
    except (OSError, subprocess.TimeoutExpired): return None
    return n + ".monitor" if n and not n.startswith("@") else None


def ip_locale():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1)); return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


class Diffusion:
    """Capture + serveur. .image = dernière image JPEG, .spectateurs = nombre de navigateurs connectés."""
    def __init__(self, port=PORT, sortie=None, largeur=1280, ips=15, geometrie=None, nom="Écran", son=False):
        self.port, self.sortie, self.largeur, self.ips, self.geometrie, self.nom = port, sortie, largeur, ips, geometrie, nom
        self.code = nouveau_code()          # sans lui, personne d'autre sur le réseau ne voit l'écran
        self.geste = None          # geste([…]) : reçoit les gestes de la page ; sans lui, elle ne fait que montrer
        self.son = son; self.lecteurs = set(); self.televiseurs = 0
        self.image = None; self.n = 0; self.spectateurs = 0; self.actif = False; self.moteur = ""
        self.cond = threading.Condition(); self.proc = None; self.httpd = None

    # ------------------------------------------------------------ serveur
    def demarrer(self):
        d = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass

            def do_GET(self):
                p = self.path.split("?")[0].split("/")
                if p[1] != d.code:                                    # adresse sans code : on le demande ; mauvais code : rien
                    b = ENTREE.encode(); self.send_response(200 if p[1] == "" else 404); self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
                if p[2:] == ["flux.mjpg"]: return self.flux()
                if p[2:] == ["image.jpg"]:
                    img = d.image or b""
                    self.send_response(200 if img else 503); self.send_header("Content-Type", "image/png" if img.startswith(b"\x89PNG") else "image/jpeg"); self.send_header("Content-Length", str(len(img)))
                    self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(img); return
                if p[2:] == ["son.pcm"] and d.son: return self.verser("audio/L16; rate=48000; channels=2", ["parec", "-d", source_son() or "@DEFAULT_MONITOR@", "--format=s16le", "--rate=48000", "--channels=2", "--latency-msec=40"])
                if p[2:] == ["tv.ts"]:
                    with d.cond: d.televiseurs += 1
                    try: return self.verser("video/mpeg", d.commande_tv(), (("transferMode.dlna.org", "Streaming"), ("contentFeatures.dlna.org", "DLNA.ORG_OP=00;DLNA.ORG_CI=1;DLNA.ORG_FLAGS=8D100000000000000000000000000000")))
                    finally:
                        with d.cond: d.televiseurs -= 1
                b = PAGE.replace("{SON}", "inline" if d.son else "none").replace("{TOUCHER}", "true" if d.geste else "false").replace("{NOM}", html.escape(d.nom)).replace("{CODE}", d.code).encode()
                self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(b)))
                self.end_headers(); self.wfile.write(b)

            def do_POST(self):                          # les gestes, seulement si cet écran les accepte, avec le code, et depuis notre page
                n = int(self.headers.get("Content-Length") or 0); o = self.headers.get("Origin") or ""
                ok = d.geste and self.path == "/%s/doigt" % d.code and 0 < n < 20000 and o.split("://")[-1] == (self.headers.get("Host") or "")
                if ok:
                    try: d.geste(json.loads(self.rfile.read(n)))
                    except Exception as x: print("[xiii] geste refusé :", x); ok = False
                self.send_response(204 if ok else 404); self.end_headers()

            def do_HEAD(self):                          # un téléviseur demande d'abord ce qu'il va recevoir
                ok = self.path.split("/")[1:] == [d.code, "tv.ts"]; self.send_response(200 if ok else 404)
                if ok: self.send_header("Content-Type", "video/mpeg"); self.send_header("transferMode.dlna.org", "Streaming")
                self.end_headers()

            def verser(self, mime, cmd, entetes=()):
                """Envoie la sortie d'un programme jusqu'au départ du lecteur."""
                if len(d.lecteurs) >= 8: self.send_error(503); return
                try: pr = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
                except OSError: self.send_error(503); return
                d.lecteurs.add(pr)
                try:
                    self.send_response(200); self.send_header("Content-Type", mime); self.send_header("Cache-Control", "no-store"); self.send_header("Connection", "close")
                    for k, v in entetes: self.send_header(k, v)
                    self.end_headers(); self.connection.settimeout(15); fd = pr.stdout.fileno()
                    while d.actif and (x := os.read(fd, 65536)): self.wfile.write(x)
                except OSError: pass
                finally:
                    d.lecteurs.discard(pr); pr.terminate()
                    try: pr.wait(3)
                    except subprocess.TimeoutExpired: pr.kill(); pr.wait()
                    pr.stdout.close()

            def flux(self):
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=xiii"); self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close"); self.end_headers()
                with d.cond: d.spectateurs += 1
                vu = -1
                try:
                    while d.actif:
                        # nouvelle image dès qu'elle arrive ; écran immobile : la même image chaque seconde
                        # (certains navigateurs n'affichent une image qu'à l'arrivée de la suivante)
                        with d.cond:
                            if d.n == vu: d.cond.wait(1)
                            img, vu = d.image, d.n
                        if not img: continue
                        mime = b"image/png" if img.startswith(b"\x89PNG") else b"image/jpeg"
                        self.wfile.write(b"--xiii\r\nContent-Type: " + mime + b"\r\nContent-Length: %d\r\n\r\n" % len(img) + img + b"\r\n")
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass
                finally:
                    with d.cond: d.spectateurs -= 1

        class Serveur(socketserver.ThreadingMixIn, http.server.HTTPServer):
            daemon_threads = True; allow_reuse_address = True

        self.httpd = Serveur(("0.0.0.0", self.port), H)
        self.actif = True
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        threading.Thread(target=self.capturer, daemon=True).start()
        return "http://%s:%d/%s/" % (ip_locale(), self.port, self.code)

    def commande_tv(self):
        """H.264 et AAC en MPEG-TS : ce que lisent les téléviseurs DLNA."""
        c = ["wf-recorder", "-y", "-D", "-c", "libx264", "-x", "yuv420p", "-r", "25", "-p", "preset=ultrafast", "-p", "tune=zerolatency", "-p", "g=25", "-p", "crf=23", "-F", "scale=%d:-2" % self.largeur, "-m", "mpegts", "-f", "/dev/stdout"]
        if self.son and source_son(): c += ["--audio=" + source_son(), "-C", "aac"]
        if self.sortie: c += ["-o", self.sortie]
        if self.geometrie: c += ["-g", self.geometrie]
        return c

    def arreter(self):
        self.actif = False
        for pr in list(self.lecteurs): pr.terminate()
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try: self.proc.wait(3)
            except Exception: self.proc.kill()
        if self.httpd:
            threading.Thread(target=self.httpd.shutdown, daemon=True).start()
            try: self.httpd.server_close()
            except Exception: pass
        with self.cond: self.cond.notify_all()

    def publier(self, img):
        with self.cond:
            self.image = img; self.n += 1; self.cond.notify_all()

    # ------------------------------------------------------------ capture
    def capturer(self):
        # une première image tout de suite (wf-recorder n'envoie une image que quand l'écran change)
        self.une_image()
        if shutil.which("wf-recorder") and self.wf_recorder(): return
        self.grim()

    def une_image(self):
        # grim de Debian est compilé sans JPEG : PNG (les navigateurs l'affichent aussi dans le flux)
        cmd = ["grim", "-t", "png", "-l", "1"] if getattr(self, "grim_png", False) else ["grim", "-t", "jpeg", "-q", "70"]
        if self.sortie: cmd += ["-o", self.sortie]
        if self.geometrie: cmd += ["-g", self.geometrie]
        try:
            r = subprocess.run(cmd + ["-"], capture_output=True, timeout=5)
            if r.stdout.startswith(b"\xff\xd8") or r.stdout.startswith(b"\x89PNG"): self.publier(r.stdout); return True
            self.erreur_grim = (r.stderr or b"").decode(errors="replace").strip()[:200]
            if "jpeg" in self.erreur_grim.lower() and not getattr(self, "grim_png", False):
                self.grim_png = True; return self.une_image()
        except Exception as e:
            self.erreur_grim = str(e)
        return False

    def wf_recorder(self):
        """Flux MJPEG de wf-recorder (images découpées sur les marqueurs JPEG). Faux s'il s'arrête sans avoir rien donné."""
        cmd = ["wf-recorder", "-y", "-c", "mjpeg", "-m", "mpjpeg", "-r", str(self.ips), "-x", "yuvj420p",
               "-F", "scale=%d:-2" % self.largeur, "-f", "/dev/stdout"]
        if self.sortie: cmd += ["-o", self.sortie]
        if self.geometrie: cmd += ["-g", self.geometrie]
        try:
            self.journal = os.path.join(tempfile.gettempdir(), "xiii-diffusion-wf-recorder.log")
            self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=open(self.journal, "w"), stdin=subprocess.DEVNULL)
        except OSError:
            return False
        self.moteur = "wf-recorder"; t0 = time.time(); buf = b""; recu = False
        fd = self.proc.stdout.fileno()
        while self.actif:
            if not select.select([fd], [], [], 1)[0]:
                if self.proc.poll() is not None: break
                continue
            ch = os.read(fd, 65536)
            if not ch:
                break
            buf += ch
            while True:
                s = buf.find(b"\xff\xd8")
                e = buf.find(b"\xff\xd9", s + 2) if s >= 0 else -1
                if s < 0 or e < 0:
                    buf = buf[s:] if s >= 0 else buf[-1:]
                    break
                self.publier(buf[s:e + 2]); buf = buf[e + 2:]; recu = True
            if len(buf) > 8 << 20: buf = b""
        if self.proc.poll() is None and not self.actif: self.proc.terminate()
        if not recu:
            try: self.proc.kill()
            except Exception: pass
        return recu

    def grim(self):
        """Repli : une capture grim toutes les 1/ips s (plus lent, mais marche partout où grim marche)."""
        self.moteur = "grim"
        pause = 1 / max(2, min(self.ips, 10))
        while self.actif:
            t = time.time()
            if not self.une_image(): time.sleep(1)
            time.sleep(max(0, pause - (time.time() - t)))


def main():
    """xiii-diffuser [--serveur [--duree N] [--sortie NOM] [--son]] : sans option, l'appli ; --serveur : diffusion seule (vérifications)."""
    if "--serveur" in sys.argv:
        duree = float(sys.argv[sys.argv.index("--duree") + 1]) if "--duree" in sys.argv else 0
        sortie = sys.argv[sys.argv.index("--sortie") + 1] if "--sortie" in sys.argv else None
        d = Diffusion(sortie=sortie, son="--son" in sys.argv); print(d.demarrer(), flush=True)
        t0 = time.time()
        try:
            while not duree or time.time() - t0 < duree:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        print("moteur", d.moteur, "images", d.n, getattr(d, "erreur_grim", ""), flush=True); d.arreter(); return
    from .diffuser import main as appli
    appli()
