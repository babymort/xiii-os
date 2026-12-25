# OS XIII — un certificat fait par ce PC, en Python pur, là où openssl manque (application Windows). RSA 2048, signé par lui-même, valable vingt ans.
# Personne n'a à lui faire confiance d'avance : l'autre appareil en retient l'empreinte, prouvée par le code d'association (boitier.py, emprunt.py).
# Application développée par Matthieu Lamotte.
import base64, hashlib, math, secrets, time

def _premier(n, essais=40):
    for p in (3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97):
        if n % p == 0: return False
    d, s = n - 1, 0
    while d % 2 == 0: d //= 2; s += 1
    for _ in range(essais):                                          # Miller-Rabin
        x = pow(secrets.randbelow(n - 3) + 2, d, n)
        if x in (1, n - 1): continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1: break
        else: return False
    return True

def _tirer(bits, e):
    while True:
        p = secrets.randbits(bits) | 3 << (bits - 2) | 1
        if math.gcd(p - 1, e) == 1 and _premier(p): return p

def _d(t, b):
    n = len(b); return bytes([t]) + (bytes([n]) if n < 128 else bytes([128 | (n.bit_length() + 7) // 8]) + n.to_bytes((n.bit_length() + 7) // 8, "big")) + b
def _n(x): return _d(2, x.to_bytes(x.bit_length() // 8 + 1, "big"))
def _s(*L): return _d(0x30, b"".join(L))
def _pem(nom, b): t = base64.b64encode(b).decode(); return "-----BEGIN %s-----\n%s\n-----END %s-----\n" % (nom, "\n".join(t[i:i + 64] for i in range(0, len(t), 64)), nom)

def fabriquer(nom="gustave"):
    """(certificat, clé privée), en PEM."""
    e = 65537; p = _tirer(1024, e); q = p
    while abs(p - q) < 1 << 900: q = _tirer(1024, e)
    n = p * q; d = pow(e, -1, math.lcm(p - 1, q - 1)); cle = _s(_n(0), _n(n), _n(e), _n(d), _n(p), _n(q), _n(d % (p - 1)), _n(d % (q - 1)), _n(pow(q, -1, p)))
    rsa = bytes.fromhex("300d06092a864886f70d0101010500"); algo = bytes.fromhex("300d06092a864886f70d01010b0500"); qui = _s(_d(0x31, _s(bytes.fromhex("0603550403"), _d(12, nom.encode()))))
    date = lambda t: _d(0x18 if time.gmtime(t).tm_year > 2049 else 0x17, time.strftime("%Y%m%d%H%M%SZ" if time.gmtime(t).tm_year > 2049 else "%y%m%d%H%M%SZ", time.gmtime(t)).encode()); t = int(time.time())
    corps = _s(_d(0xa0, _n(2)), _n(secrets.randbits(120) | 1 << 119), algo, qui, _s(date(t - 86400), date(t + 7300 * 86400)), qui, _s(rsa, _d(3, b"\0" + _s(_n(n), _n(e)))))
    h = bytes.fromhex("3031300d060960864801650304020105000420") + hashlib.sha256(corps).digest(); m = b"\0\1" + b"\xff" * (253 - len(h)) + b"\0" + h
    return _pem("CERTIFICATE", _s(corps, algo, _d(3, b"\0" + pow(int.from_bytes(m, "big"), d, n).to_bytes(256, "big")))), _pem("RSA PRIVATE KEY", cle)
