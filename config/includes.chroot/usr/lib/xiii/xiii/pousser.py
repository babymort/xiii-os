# OS XIII — notifications de GUSTAVE sur les appareils associés (GD5), et empreinte ou visage à l'ouverture de la page (GD10).
#   envoyer(titre, texte, lien) : chiffré ici pour chaque appareil (RFC 8291), signé par une clé propre à ce PC (RFC 8292). Google, Apple ou Mozilla transportent
#   le message sans pouvoir le lire : c'est le seul chemin vers un téléphone en veille. Sans abonnement donné par l'appareil, rien ne part.
#   verifier(…) : la signature d'une clé d'accès (WebAuthn). L'empreinte elle-même ne quitte jamais le téléphone.
# Application développée par Matthieu Lamotte.
import base64, hashlib, hmac, json, os, secrets, struct, sys, threading, time, urllib.error, urllib.parse, urllib.request
from . import config, gustave as G

SERVICES = ("fcm.googleapis.com", "updates.push.services.mozilla.com", ".push.apple.com", ".notify.windows.com")       # aucune autre adresse : un appareil ne doit pas faire appeler n'importe quoi à ce PC

def b64(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def un64(t): return base64.urlsafe_b64decode(t + "=" * (-len(t) % 4))

def possible():
    try: import Cryptodome.PublicKey.ECC; return True
    except ImportError: return False

def _cle():
    """La clé de ce PC pour les services de notification, créée la première fois."""
    from Cryptodome.PublicKey import ECC
    f = os.path.join(G.DOSSIER, "cle-notifications.pem")
    try: return ECC.import_key(open(f).read())
    except (OSError, ValueError): pass
    k = ECC.generate(curve="P-256"); os.makedirs(G.DOSSIER, exist_ok=True); t = f + ".tmp%d" % os.getpid()
    with open(os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as o: o.write(k.export_key(format="PEM"))
    os.replace(t, f); return k

def _point(k): q = k.pointQ; return b"\4" + int(q.x).to_bytes(32, "big") + int(q.y).to_bytes(32, "big")
def cle_publique(): return b64(_point(_cle()))

def _hkdf(sel, ikm, info, n): p = hmac.new(sel, ikm, hashlib.sha256).digest(); return hmac.new(p, info + b"\1", hashlib.sha256).digest()[:n]

def chiffrer(texte, p256dh, auth, sel=None, ephemere=None):
    from Cryptodome.Cipher import AES
    from Cryptodome.PublicKey import ECC
    eux = un64(p256dh); q = ECC.construct(curve="P-256", point_x=int.from_bytes(eux[1:33], "big"), point_y=int.from_bytes(eux[33:65], "big"))
    k = ephemere or ECC.generate(curve="P-256"); nous = _point(k); sel = sel or secrets.token_bytes(16)
    commun = int((q.pointQ * k.d).x).to_bytes(32, "big"); ikm = _hkdf(un64(auth), commun, b"WebPush: info\0" + eux + nous, 32)
    c = AES.new(_hkdf(sel, ikm, b"Content-Encoding: aes128gcm\0", 16), AES.MODE_GCM, nonce=_hkdf(sel, ikm, b"Content-Encoding: nonce\0", 12)); x, tag = c.encrypt_and_digest(texte + b"\2")
    return sel + struct.pack("!IB", 4096, 65) + nous + x + tag

def _signe(adresse):
    from Cryptodome.Hash import SHA256
    from Cryptodome.Signature import DSS
    u = urllib.parse.urlsplit(adresse); k = _cle(); t = b64(b'{"typ":"JWT","alg":"ES256"}') + "." + b64(json.dumps({"aud": "https://" + u.netloc, "exp": int(time.time()) + 12 * 3600, "sub": "https://github.com/babymort/xiii-os"}).encode())
    return "vapid t=%s.%s, k=%s" % (t, b64(DSS.new(k, "fips-186-3").sign(SHA256.new(t.encode()))), b64(_point(k)))

def abonnement(d):
    """Vérifie ce qu'envoie l'appareil. Lève ValueError."""
    try:
        u = urllib.parse.urlsplit(d["endpoint"]); h = u.hostname or ""; p, a = d["keys"]["p256dh"], d["keys"]["auth"]
        if u.scheme != "https" or u.port not in (None, 443) or not any(h == s or s[0] == "." and h.endswith(s) for s in SERVICES) or len(d["endpoint"]) > 1000 or len(un64(p)) != 65 or len(un64(a)) != 16: raise ValueError
        chiffrer(b"", p, a); return {"endpoint": d["endpoint"], "p256dh": p, "auth": a}
    except (KeyError, TypeError, AttributeError, ValueError): raise ValueError("Ce navigateur a donné une adresse de notification inconnue")

def poster(adresse, corps, entetes):
    with urllib.request.urlopen(urllib.request.Request(adresse, corps, entetes), timeout=20) as r: return r.status

def envoyer(titre, texte="", lien="/", sauf="", attendre=False, relais=True):
    """À tous les appareils abonnés, en arrière-plan. Ne lève jamais d'erreur : une notification perdue n'arrête pas GUSTAVE."""
    from . import distance as D
    if not G.reglage().get("distance") or not possible(): return 0
    L = [x for x in D.appareils() if x.get("push") and x["id"] != sauf]; m = json.dumps({"titre": titre[:80], "texte": texte[:300], "lien": lien}, ensure_ascii=False).encode()
    if not L and relais:                                             # aucun téléphone ici : ceux d'un PC lié sont prévenus par lui (GD4)
        from . import ordis
        T = ordis.avertir(titre, texte, lien)
        if attendre: [t.join(12) for t in T]
        return 0
    def un(x):
        p = x["push"]
        try: poster(p["endpoint"], chiffrer(m, p["p256dh"], p["auth"]), {"Authorization": _signe(p["endpoint"]), "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream", "TTL": "43200", "Urgency": "high"})
        except urllib.error.HTTPError as e:
            if e.code in (404, 410): D.changer(x["id"], push=None)    # appli désinstallée ou notifications coupées sur l'appareil
            else: print("notification :", e.code, file=sys.stderr)
        except Exception as e: print("notification :", e, file=sys.stderr)
    T = [threading.Thread(target=un, args=(x,), daemon=True) for x in L]; [t.start() for t in T]
    if attendre: [t.join(25) for t in T]                             # pour un programme qui va se terminer
    return len(L)

# --- clés d'accès
def cle_acces(der):
    """Vérifie la clé publique donnée à l'enregistrement (ES256 ou RS256)."""
    from Cryptodome.PublicKey import ECC, RSA
    b = un64(der)
    if len(b) > 1200: raise ValueError
    try: k = ECC.import_key(b); assert k.curve == "NIST P-256"
    except (ValueError, AssertionError): k = RSA.import_key(b); assert k.size_in_bits() >= 2048
    return k

def verifier(der, client, donnees, signature, genre, defi, origine):
    """Vrai si l'appareil a bien reconnu la personne (empreinte, visage ou code de l'appareil), pour cette page et ce défi. À l'enregistrement, il n'y a pas de signature."""
    try:
        from Cryptodome.Hash import SHA256
        from Cryptodome.PublicKey import RSA
        from Cryptodome.Signature import DSS, pkcs1_15
        c, a = un64(client), un64(donnees); d = json.loads(c); k = cle_acces(der); hote = urllib.parse.urlsplit(origine).hostname
        if d["type"] != genre or not hmac.compare_digest(d["challenge"], defi) or d["origin"] != origine or not hmac.compare_digest(a[:32], hashlib.sha256(hote.encode()).digest()) or a[32] & 5 != 5: return False
        if genre == "webauthn.create": return True
        h = SHA256.new(a + hashlib.sha256(c).digest())
        (pkcs1_15.new(k) if isinstance(k, RSA.RsaKey) else DSS.new(k, "fips-186-3", encoding="der")).verify(h, un64(signature)); return True
    except (ValueError, KeyError, TypeError, IndexError, AssertionError, ImportError): return False
