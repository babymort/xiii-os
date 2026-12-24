# OS XIII — presse-papiers synchronisé entre les PC OS XIII du même réseau (comme le presse-papiers universel d'Apple) :
# copier un texte sur un PC, le coller sur l'autre. Les PC d'un même « groupe » partagent un code (Paramètres ›
# Presse-papiers partagé) : il sert de clé de chiffrement (AES-GCM), rien ne passe en clair, un PC sans le code ne voit rien.
#   xiii-presse-sync            service (lancé par la barre quand le partage est activé)
# Découverte : annonce UDP en diffusion toutes les 5 s (port 8743) ; copie : datagramme chiffré envoyé à chaque PC du groupe.
# Texte (jusqu'à 32 Ko) et images (PNG, jusqu'à 20 Mo) : l'annonce d'une image passe en UDP, l'image elle-même
# est récupérée en TCP (même port), chiffrée de bout en bout avec la même clé.
# Application développée par Matthieu Lamotte.
import os, sys, json, time, socket, hashlib, secrets, threading, subprocess

PORT = 8743
MAGIQUE = b"XIIIPP1"
MAX = 32000
MAX_IMAGE = 20 * 1024 * 1024
# mots de passe copiés par le Coffre XIII, KeePassXC, Bitwarden… (marqués « x-kde-passwordManagerHint ») : jamais envoyés
SECRET = "wl-paste --list-types 2>/dev/null | grep -q x-kde-passwordManagerHint && { cat >/dev/null; printf '\\000'; exit 0; }; "


def cle_de(code):
    return hashlib.sha256(("xiii-presse:" + "".join(c for c in code.upper() if c.isalnum())).encode()).digest()    # tirets, espaces, casse : sans effet


def groupe_de(code):
    return hashlib.sha256(b"groupe" + cle_de(code)).digest()[:8]


def nouveau_code():
    a = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "-".join("".join(secrets.choice(a) for _ in range(4)) for _ in range(3))


def chiffrer(cle, obj):
    from Cryptodome.Cipher import AES
    n = secrets.token_bytes(12); c = AES.new(cle, AES.MODE_GCM, nonce=n)
    d, tag = c.encrypt_and_digest(json.dumps(obj, ensure_ascii=False).encode())
    return n + tag + d


def dechiffrer(cle, b):
    from Cryptodome.Cipher import AES
    c = AES.new(cle, AES.MODE_GCM, nonce=b[:12])
    return json.loads(c.decrypt_and_verify(b[28:], b[12:28]).decode())


class Sync:
    def __init__(self, code, nom=None, port=PORT, ecrire=None, lire_flux=True):
        self.cle, self.groupe = cle_de(code), groupe_de(code)
        self.nom = nom or socket.gethostname(); self.id = secrets.token_hex(6); self.port = port
        self.pairs = {}                 # (ip, port) → (nom, vu)
        self.dernier = None             # empreinte du dernier texte reçu ou envoyé (évite l'écho)
        self.ecrire = ecrire or (lambda t: subprocess.run(["wl-copy"], input=t.encode(), timeout=5))
        self.recus = 0; self.envoyes = 0; self.vus = {}
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); self.s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.s.bind(("0.0.0.0", port))
        self.lire_flux = lire_flux
        self.image = None               # (empreinte, octets PNG) : dernière image copiée ici, servie aux PC du groupe
        self.ecrire_image = lambda png: subprocess.run(["wl-copy", "--type", "image/png"], input=png, timeout=10)
        self.t = socket.socket(socket.AF_INET, socket.SOCK_STREAM); self.t.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.t.bind(("0.0.0.0", port)); self.t.listen(4)

    # ---- réseau
    def annoncer(self, dest=("255.255.255.255", None)):
        p = MAGIQUE + b"A" + self.groupe + chiffrer(self.cle, {"id": self.id, "nom": self.nom})
        try: self.s.sendto(p, (dest[0], dest[1] or self.port))
        except OSError: pass

    def envoyer(self, texte):
        h = hashlib.sha256(texte.encode()).hexdigest()
        if h == self.dernier or not texte or len(texte.encode()) > MAX: return 0
        self.dernier = h; n = 0
        p = MAGIQUE + b"T" + self.groupe + chiffrer(self.cle, {"id": self.id, "nom": self.nom, "t": texte})
        for adr, (_nom, vu) in list(self.pairs.items()):
            if time.time() - vu < 30:
                try: self.s.sendto(p, adr); n += 1
                except OSError: pass
        self.envoyes += n
        return n

    def envoyer_image(self, png):
        h = hashlib.sha256(png).hexdigest()
        if h == self.dernier or not png or len(png) > MAX_IMAGE: return 0
        self.dernier = h; self.image = (h, png); n = 0
        p = MAGIQUE + b"I" + self.groupe + chiffrer(self.cle, {"id": self.id, "nom": self.nom, "h": h, "taille": len(png)})
        for adr, (_nom, vu) in list(self.pairs.items()):
            if time.time() - vu < 30:
                try: self.s.sendto(p, adr); n += 1
                except OSError: pass
        self.envoyes += n
        return n

    def servir(self):
        """TCP : un PC du groupe demande l'image (groupe + empreinte) ; réponse = image chiffrée, précédée de sa taille."""
        while True:
            try: c, _a = self.t.accept()
            except OSError: return
            try:
                c.settimeout(10); d = c.recv(8 + 64)
                if self.image and d[:8] == self.groupe and d[8:].decode() == self.image[0]:
                    from Cryptodome.Cipher import AES
                    n = secrets.token_bytes(12); ch = AES.new(self.cle, AES.MODE_GCM, nonce=n); x, tag = ch.encrypt_and_digest(self.image[1])
                    c.sendall(len(x).to_bytes(4, "big") + n + tag + x)
            except Exception: pass
            finally: c.close()

    def recuperer_image(self, adr, h, taille):
        from Cryptodome.Cipher import AES
        if taille > MAX_IMAGE: return None
        with socket.create_connection((adr[0], adr[1]), timeout=10) as c:
            c.sendall(self.groupe + h.encode()); b = b""
            while len(b) < 32 + taille + 4:
                x = c.recv(1 << 20)
                if not x: break
                b += x
        n = int.from_bytes(b[:4], "big"); ch = AES.new(self.cle, AES.MODE_GCM, nonce=b[4:16])
        png = ch.decrypt_and_verify(b[32:32 + n], b[16:32])
        if hashlib.sha256(png).hexdigest() != h: return None
        self.dernier = h; self.recus += 1; self.ecrire_image(png)
        return png

    def recevoir(self, b, adr):
        if not b.startswith(MAGIQUE) or b[8:16] != self.groupe: return None
        try: m = dechiffrer(self.cle, b[16:])
        except Exception: return None              # mauvais code de groupe ou paquet abîmé : ignoré
        if m.get("id") == self.id: return None
        if b[7:8] != b"A":                          # le même paquet deux fois = copie captée puis renvoyée par quelqu'un d'autre
            if b[16:28] in self.vus: return None
            self.vus[b[16:28]] = 1
            if len(self.vus) > 5000: del self.vus[next(iter(self.vus))]
        self.pairs[adr] = (m.get("nom", adr[0]), time.time())
        if b[7:8] == b"A": return "annonce"
        if b[7:8] == b"T" and isinstance(m.get("t"), str):
            t = m["t"]; self.dernier = hashlib.sha256(t.encode()).hexdigest(); self.recus += 1
            self.ecrire(t); return t
        if b[7:8] == b"I" and isinstance(m.get("h"), str):
            threading.Thread(target=lambda: self.recuperer_image(adr, m["h"], int(m.get("taille", 0))), daemon=True).start()
            return "image"
        return None

    def boucle_reception(self):
        while True:
            try: b, adr = self.s.recvfrom(70000)
            except OSError: return
            try: self.recevoir(b, adr)
            except Exception as e: print("presse-sync :", e, file=sys.stderr)

    def boucle_annonce(self):
        while True:
            self.annoncer()
            for adr in list(self.pairs): self.annoncer(adr)          # réseaux où la diffusion est filtrée : on répond directement
            time.sleep(5)

    def boucle_presse(self):
        """Chaque copie locale de texte : envoyée aux PC du groupe (wl-paste --watch)."""
        while True:
            try:
                p = subprocess.Popen(["wl-paste", "--type", "text", "--watch", "sh", "-c", SECRET + "cat; printf '\\000'"], stdout=subprocess.PIPE)
                buf = b""
                while True:
                    c = p.stdout.read1(65536) if hasattr(p.stdout, "read1") else p.stdout.read(1)
                    if not c: break
                    buf += c
                    while b"\0" in buf:
                        t, buf = buf.split(b"\0", 1)
                        try: self.envoyer(t.decode("utf-8"))
                        except UnicodeDecodeError: pass
            except Exception as e:
                print("presse-sync :", e, file=sys.stderr)
            time.sleep(3)

    def boucle_images(self):
        """Chaque image copiée ici (capture, copier depuis une appli) : annoncée aux PC du groupe."""
        f = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-presse-image.png")
        while True:
            try:
                p = subprocess.Popen(["wl-paste", "--watch", "sh", "-c", SECRET.replace("printf '\\000'", "true") +
                                      "cat >/dev/null; wl-paste --list-types | grep -q '^image/png' && wl-paste --type image/png > '%s' && echo ok" % f],
                                     stdout=subprocess.PIPE, text=True)
                for _l in p.stdout:
                    try: self.envoyer_image(open(f, "rb").read())
                    except OSError: pass
            except Exception as e:
                print("presse-sync :", e, file=sys.stderr)
            time.sleep(3)

    def demarrer(self):
        for f in (self.boucle_reception, self.boucle_annonce, self.servir) + ((self.boucle_presse, self.boucle_images) if self.lire_flux else ()):
            threading.Thread(target=f, daemon=True).start()


def etat_fichier():
    return os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-presse-sync.json")


def main():
    sys.path.insert(0, "/usr/lib/xiii")
    from xiii import config
    c = config.charger()
    if not c.get("presse_sync") or not c.get("presse_sync_code"): print("partage désactivé"); return
    try: import Cryptodome  # noqa
    except ImportError: print("chiffrement indisponible (python3-pycryptodome)"); sys.exit(1)
    s = Sync(c["presse_sync_code"], c.get("presse_sync_nom") or None); s.demarrer()
    while True:      # état lu par Paramètres : PC du groupe vus récemment
        try:
            json.dump({"pairs": [n for n, v in s.pairs.values() if time.time() - v < 30], "recus": s.recus, "envoyes": s.envoyes},
                      open(etat_fichier(), "w"), ensure_ascii=False)
        except Exception: pass
        time.sleep(5)
