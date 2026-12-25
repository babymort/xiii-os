# OS XIII — un QR code en PNG, sans rien installer : le même dessin sous OS XIII, Windows et macOS.
#   png("texte")    mode octets, correction L, versions 1 à 20 (858 octets au plus). Lève ValueError au-delà.
# D'après la norme ISO 18004. Application développée par Matthieu Lamotte.
import struct, zlib
# par version : (octets de correction par bloc, blocs du groupe 1, données par bloc du groupe 1, blocs du groupe 2)
L = [(7, 1, 19, 0), (10, 1, 34, 0), (15, 1, 55, 0), (20, 1, 80, 0), (26, 1, 108, 0), (18, 2, 68, 0), (20, 2, 78, 0), (24, 2, 97, 0), (30, 2, 116, 0), (18, 2, 68, 2), (20, 4, 81, 0), (24, 2, 92, 2), (26, 4, 107, 0), (30, 3, 115, 1), (22, 5, 87, 1), (24, 5, 98, 1), (28, 1, 107, 5), (30, 5, 120, 1), (28, 3, 113, 4), (28, 3, 107, 5)]
E = [1] * 512; LOG = [0] * 256
for i in range(1, 512): E[i] = E[i - 1] << 1 ^ (0x11d if E[i - 1] & 128 else 0)
for i in range(255): LOG[E[i]] = i
def _mul(a, b): return E[LOG[a] + LOG[b]] if a and b else 0
def _correction(D, n):
    g = [1]
    for i in range(n): g = [a ^ b for a, b in zip([_mul(x, 1) for x in g] + [0], [0] + [_mul(x, E[i]) for x in g])]
    r = list(D) + [0] * n
    for i in range(len(D)):
        c = r[i]
        if c:
            for j, x in enumerate(g): r[i + j] ^= _mul(x, c)
    return r[len(D):]
def _bch(v, n, g):
    r = v << n
    for i in range(r.bit_length() - 1, n - 1, -1):
        if r >> i & 1: r ^= g << (i - n)
    return v << n | r
MASQUES = [lambda x, y: (x + y) % 2, lambda x, y: y % 2, lambda x, y: x % 3, lambda x, y: (x + y) % 3, lambda x, y: (x // 3 + y // 2) % 2, lambda x, y: x * y % 2 + x * y % 3, lambda x, y: (x * y % 2 + x * y % 3) % 2, lambda x, y: ((x + y) % 2 + x * y % 3) % 2]

def grille(texte):
    b = texte.encode(); v = next((i + 1 for i, (_n, a, d, c) in enumerate(L) if a * d + c * (d + 1) >= len(b) + (2 if i < 9 else 3)), 0)
    if not v: raise ValueError("Trop long pour un QR code")
    n, a, d, c = L[v - 1]; total = a * d + c * (d + 1); bits = "0100" + format(len(b), "08b" if v < 10 else "016b") + "".join(format(x, "08b") for x in b); bits += "0" * min(4, total * 8 - len(bits)); bits += "0" * (-len(bits) % 8)
    D = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]; D += [(236, 17)[i % 2] for i in range(total - len(D))]
    B = []; k = 0
    for i in range(a + c): t = d + (i >= a); B.append(D[k:k + t]); k += t
    C = [_correction(x, n) for x in B]; flux = [x[i] for i in range(d + 1) for x in B if i < len(x)] + [x[i] for i in range(n) for x in C]
    t = 17 + 4 * v; M = [[None] * t for _ in range(t)]                # None : une case de données
    def carre(cx, cy, r):
        for y in range(-r, r + 1):
            for x in range(-r, r + 1):
                if 0 <= cx + x < t and 0 <= cy + y < t: M[cy + y][cx + x] = max(abs(x), abs(y)) not in (2, 4)
    for x, y in ((3, 3), (t - 4, 3), (3, t - 4)): carre(x, y, 4)
    if v > 1:
        q = v // 7 + 2; pas = (v * 4 + q * 2 + 1) // (q * 2 - 2) * 2; P = [6] + [t - 7 - i * pas for i in range(q - 1)][::-1]
        for x in P:
            for y in P:
                if (x, y) not in ((6, 6), (6, t - 7), (t - 7, 6)):
                    for j in range(-2, 3):
                        for i in range(-2, 3): M[y + j][x + i] = max(abs(i), abs(j)) != 1
    for i in range(8, t - 8): M[6][i] = M[i][6] = i % 2 == 0
    if v > 6:
        z = _bch(v, 12, 0x1f25)
        for i in range(18): o = bool(z >> i & 1); M[i // 3][t - 11 + i % 3] = M[t - 11 + i % 3][i // 3] = o
    def format_(M, m):
        z = _bch(1 << 3 | m, 10, 0x537) ^ 0x5412; f = lambda i: bool(z >> i & 1)
        for i in range(6): M[i][8] = f(i)
        M[7][8], M[8][8], M[8][7] = f(6), f(7), f(8)
        for i in range(9, 15): M[8][14 - i] = f(i)
        for i in range(8): M[8][t - 1 - i] = f(i)
        for i in range(8, 15): M[t - 15 + i][8] = f(i)
        M[t - 8][8] = True
    format_(M, 0); libres = []; haut = True
    for x in range(t - 1, 0, -2):
        x -= x <= 6
        libres += [(x - k, y) for y in (range(t - 1, -1, -1) if haut else range(t)) for k in (0, 1) if M[y][x - k] is None]; haut = not haut
    F = [x >> i & 1 for x in flux for i in range(7, -1, -1)]; F += [0] * (len(libres) - len(F)); mieux = None
    for m, f in enumerate(MASQUES):
        R = [l[:] for l in M]; format_(R, m)
        for (x, y), o in zip(libres, F): R[y][x] = bool(o ^ (f(x, y) == 0))
        s = 0
        for G in (R, list(zip(*R))):
            for l in G:
                c = "".join("1" if x else "0" for x in l); s += sum(len(p) - 2 for p in c.replace("01", "0 1").replace("10", "1 0").split() if len(p) > 4) + 40 * (c.count("10111010000") + c.count("00001011101"))
        s += 3 * sum(R[y][x] == R[y][x + 1] == R[y + 1][x] == R[y + 1][x + 1] for y in range(t - 1) for x in range(t - 1)); s += abs(sum(map(sum, R)) * 20 // (t * t) - 10) * 10
        if mieux is None or s < mieux[0]: mieux = s, R
    return mieux[1]

def png(texte, zoom=8, marge=4):
    R = grille(texte); t = (len(R) + 2 * marge) * zoom; blanc = b"\0" + b"\xff" * t; O = []
    for l in R: O += [b"\0" + b"\xff" * (marge * zoom) + b"".join((b"\0" if x else b"\xff") * zoom for x in l) + b"\xff" * (marge * zoom)] * zoom
    d = zlib.compress(b"".join([blanc] * (marge * zoom) + O + [blanc] * (marge * zoom))); bloc = lambda n, x: struct.pack(">I", len(x)) + n + x + struct.pack(">I", zlib.crc32(n + x))
    return b"\x89PNG\r\n\x1a\n" + bloc(b"IHDR", struct.pack(">IIBBBBB", t, t, 8, 0, 0, 0, 0)) + bloc(b"IDAT", d) + bloc(b"IEND", b"")
