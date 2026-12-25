# OS XIII — animations de démarrage en ASCII, en couleurs vives : une fleur qui éclot, un cerisier, un lever de soleil, une planète,
# un papillon, un feu d'artifice. Chaque scène joue son entrée une fois, puis tourne en boucle jusqu'à la fin du démarrage.
# Images calculées à la construction de l'ISO, comme ascii_boot.py :   python3 ascii_vivant.py <dossier_themes> [scène…]
# Application développée par Matthieu Lamotte.
import os, sys, math, random, colorsys
from PIL import Image, ImageDraw, ImageFont

COLS, ROWS, CW, CH = 80, 32, 9, 16
W, H = COLS * CW, ROWS * CH
FOND = (17, 17, 17)
TRAME = " .:-=+*o#%@"                                   # du plus léger au plus dense

SCENES = [      # nom, titre, description, images, première image de la boucle
    ("fleur", "Éclosion", "Une tige pousse, le bouton s'ouvre pétale après pétale", 96, 64),
    ("cerisier", "Cerisier", "Un arbre pousse, fleurit, et ses pétales s'envolent", 96, 64),
    ("soleil", "Lever de soleil", "Le soleil sort de la mer et fait briller les vagues", 88, 56),
    ("planete", "Planète", "Une planète à anneau grandit et tourne sous les étoiles", 80, 40),
    ("papillon", "Papillon", "Un papillon déplie ses ailes et bat doucement", 72, 40),
    ("artifice", "Feu d'artifice", "Des fusées montent et éclatent en couleurs", 96, 24),
]

def teinte(h, s=.85, v=1.0): return tuple(int(255 * x) for x in colorsys.hsv_to_rgb(h % 1, s, v))
def mel(a, b, t): t = max(0, min(1, t)); return tuple(int(x + (y - x) * t) for x, y in zip(a, b))
def doux(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def ressort(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3 * math.cos(t * 5)
def car(i): return TRAME[max(0, min(len(TRAME) - 1, int(i * (len(TRAME) - 1) + .5)))]

class Grille(dict):
    """Cases (ligne, colonne) → (caractère, couleur). Repère : x en colonnes, y en colonnes aussi (une case est plus haute que large)."""
    R = CH / CW
    def mettre(self, x, y, c, coul):
        r, k = int(round(y / self.R + ROWS / 2)), int(round(x + COLS / 2))
        if 0 <= r < ROWS and 0 <= k < COLS and c != " ": self[(r, k)] = (c, coul)
    def cases(self):
        for r in range(ROWS):
            for k in range(COLS): yield k - COLS / 2, (r - ROWS / 2) * self.R
    def trait(self, x0, y0, x1, y1, coul, c=None):
        n = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 1.4)); dx, dy = x1 - x0, y1 - y0
        if c is None: a = abs(math.degrees(math.atan2(dy, dx))) % 180; c = "|" if 62 < a < 118 else "-" if a < 20 or a > 160 else ("\\" if dx * dy > 0 else "/")
        for i in range(n + 1): self.mettre(x0 + dx * i / n, y0 + dy * i / n, c, coul)

VERTS = ((40, 200, 90), (120, 255, 110))

def petales(g, cx, cy, couches):
    """Fleur vue de face : couches de pétales, de la plus grande (derrière) à la plus petite."""
    for x, y in g.cases():
        dx, dy = x - cx, y - cy; r = math.hypot(dx, dy); a = math.atan2(dy, dx)
        for n, rayon, tour, dehors, dedans in reversed(couches):                # la petite couche est devant
            if rayon < 1: continue
            k = abs(math.cos(n / 2 * (a - tour))); bord = rayon * (.34 + .66 * k ** .62)
            if r <= bord:
                f = r / bord; pli = .12 + .88 * k ** .7                          # sombre entre deux pétales
                g.mettre(x, y, car(.22 + .70 * f * pli + (.10 if f > .85 else 0)), mel(dedans, dehors, f * pli * 1.15)); break

def fleur(f, n, b):
    g = Grille(); t = f / b; boucle = (f - b) / (n - b) * 2 * math.pi if f >= b else 0
    vent = math.sin(boucle) * 1.1 if f >= b else 0
    pousse = doux(t / .36); bas, haut = 27, -5
    y = bas; sommet = bas + (haut - bas) * pousse
    def tige(y): u = (bas - y) / (bas - haut); return math.sin(u * 2.4) * 2.2 * (1 - u) + vent * u * u
    while y > sommet: g.mettre(tige(y), y, "|", mel(VERTS[0], VERTS[1], (bas - y) / 32)); y -= .8
    for cote, base, quand in ((-1, 20, .16), (1, 15, .24)):                      # deux feuilles
        o = ressort((t - quand) / .3) if t > quand else 0
        for i in range(int(26 * o)):
            u = i / 26; larg = math.sin(u * math.pi) * 3.4
            for e in range(int(larg * 2) + 1):
                g.mettre(tige(base) + cote * (1 + u * 15), base - u * 7 + (e / 2 - larg / 2) * 1.4, car(.45 + .4 * u), mel(VERTS[0], VERTS[1], u))
    cx, cy = tige(sommet), sommet; e = (t - .34) / .62
    if e > 0:
        r = lambda d, taille: taille * ressort((e - d) / .55) if e > d else 0
        tour = -.6 * (1 - doux(e)) + .05 * math.sin(boucle)
        resp = 1 + .025 * math.sin(boucle)
        petales(g, cx, cy, [(8, r(.30, 21) * resp, tour, (255, 80, 170), (120, 10, 110)), (8, r(.16, 15) * resp, tour + math.pi / 8, (255, 130, 95), (190, 15, 95)),
                            (6, r(.05, 9.5) * resp, -tour, (255, 215, 80), (235, 60, 40)), (5, r(0, 4.6), tour * 2, (255, 250, 150), (255, 210, 40))])
    elif t > .28: petales(g, cx, cy, [(3, 2.6 * doux((t - .28) / .06), 0, (120, 255, 110), (60, 190, 90))])
    return g

def branches():
    rnd = random.Random(8); L, bouts = [], []
    def aller(x, y, a, l, p, t):
        x2, y2 = x + math.cos(a) * l, y + math.sin(a) * l; L.append((x, y, x2, y2, p, t))
        if p >= 5: bouts.append((x2, y2, t + 1)); return
        if p >= 3: bouts.append((x2, y2, t + 1))
        for s in ((-1, 1) if p else (-1, 0, 1)): aller(x2, y2, a + s * rnd.uniform(.32, .62) - math.sin(a + math.pi / 2) * .05, l * rnd.uniform(.70, .84), p + 1, t + 1)
    aller(0, 27, -math.pi / 2, 15, 0, 0); return L, bouts
ARBRE = branches()

def cerisier(f, n, b):
    g = Grille(); t = f / b; L, bouts = ARBRE; e = min(1, t / .5) * 7
    for x, y, x2, y2, p, d in L:
        u = doux(e - d)
        if u > 0:
            for k in range(-2, 3) if p == 0 else (0, 1) if p == 1 else (0,): g.trait(x + k * (1.2 if p == 0 else 1), y, x + (x2 - x) * u + k * .6, y + (y2 - y) * u, mel((150, 82, 48), (205, 130, 90), p / 5 + .12 * k), "#" if p == 0 and abs(k) < 2 else None)
    rnd = random.Random(3); boucle = (f - b) / (n - b) if f >= b else 0
    for i, (x, y, d) in enumerate(bouts):
        o = ressort((t - .42 - .3 * rnd.random()) / .22); ph = rnd.random(); coul = mel((255, 90, 165), (255, 205, 225), rnd.random())
        if o <= 0: continue
        for dx in range(-3, 4):
            for dy in range(-2, 3):
                q = math.hypot(dx, dy * 1.5) / 3.1; h = rnd.random()
                if q < o and h > q * .55: g.mettre(x + dx, y + dy * 1.6, "@" if q < .3 else "*" if h > .5 else "o", mel(coul, (255, 235, 245), .35 * (1 + math.sin(2 * math.pi * (boucle + ph)))))
    if t > .8:                                                                   # pétales : chacun fait un nombre entier de tours dans la boucle
        for i in range(34):
            ph, x0, v = rnd.random(), rnd.uniform(-34, 34), rnd.uniform(.6, 1); u = (ph + (f - b) / (n - b)) % 1
            if f < b and u * 1.0 > (t - .8) * 5: continue
            g.mettre(x0 + 9 * u + 2.2 * math.sin(6.28 * (2 * u + ph)), -14 + 43 * u, rnd.choice("*'`,"), mel((255, 120, 180), (255, 215, 230), v))
    for x in range(-22, 23):
        if abs(x) < 24 * doux(t * 3): g.mettre(x, 26.6, "\"" if x % 3 else "'", mel((60, 210, 100), (30, 90, 60), abs(x) / 24))
    return g

def soleil(f, n, b):
    g = Grille(); t = doux(f / (b - 6)); bo = (f - b) / (n - b) * 2 * math.pi; mer = 9; sy = 15 - 21 * t; R = 13
    ciel = [(60, 30, 130), (190, 40, 150), (255, 95, 95), (255, 175, 70)]
    rnd = random.Random(5); nu = [(rnd.uniform(-38, 38), rnd.uniform(-26, -10), rnd.uniform(5, 11)) for _ in range(6)]
    for x, y in g.cases():
        d = math.hypot(x, y - sy)
        if y < mer:
            if d <= R:
                bande = (y - sy) > 1 and int((y - sy) / 1.78) % 2 == 1            # soleil à bandes
                if not bande or d > R - 1: g.mettre(x, y, car(.98 - .25 * d / R), mel((255, 245, 130), (255, 95, 60), (y - sy + R) / (2 * R)))
                continue
            u = max(0, min(.999, (y + 28) / (mer + 28))) * 3; c = mel(ciel[int(u)], ciel[int(u) + 1], u % 1)
            ray = (math.cos(12 * math.atan2(y - sy, x) + bo) + 1) / 2
            i = t * (.42 * math.exp(-(d - R) / 9) * (.45 + .55 * ray) + .10 * (u / 3))
            for nx, ny, l in nu:
                if abs(y - ny) < 1.2 and abs(x - nx - 1.5 * math.sin(bo)) < l * (1 - abs(y - ny) / 2): i = max(i, .34 * t)
            if i > .05: g.mettre(x, y, car(i), mel(c, (255, 220, 150), i))
        else:
            p = (y - mer) / 19; o = math.sin(x * .42 / (.4 + p) + bo + y * 1.7) * math.sin(x * .13 - bo + y)
            refl = math.exp(-(x / (4 + 15 * p)) ** 2) * t
            i = .16 + .2 * max(0, o) + refl * (.35 + .5 * max(0, math.sin(y * 2.1 + bo * 2 + x * .3)))
            g.mettre(x, y, "~" if i < .34 else "=" if i < .55 else car(i), mel(mel((30, 90, 200), (20, 40, 120), p), (255, 190, 80), refl * 1.1))
    return g

def planete(f, n, b):
    g = Grille(); t = f / b; bo = (f - b) / (n - b); R = 13 * ressort(t / .6); inc = .42; pen = -.32
    rnd = random.Random(21)
    for i in range(70):
        x, y, ph = rnd.uniform(-40, 40), rnd.uniform(-28, 28), rnd.random(); k = .5 + .5 * math.sin(6.28 * (bo * rnd.choice((1, 2)) + ph))
        if t * 1.6 > ph: g.mettre(x, y, ".+*"[int(k * 2.99)], mel((60, 60, 110), rnd.choice([(255, 255, 255), (140, 220, 255), (255, 200, 240)]), k))
    if R < 1: return g
    ouvre = doux((t - .45) / .5); ca, sa = math.cos(pen), math.sin(pen)
    bandes = [(255, 95, 60), (255, 170, 60), (255, 225, 120), (255, 120, 100), (240, 70, 130), (255, 190, 80)]
    def anneau(x, y):
        u, v = x * ca + y * sa, (-x * sa + y * ca) / inc / .72; r = math.hypot(u, v)
        if 17 < r < 17 + 13 * ouvre and not 23.4 < r < 24.6:
            a = math.atan2(v, u); e = .5 + .5 * math.sin(3 * a - 6.28 * bo); return v, car(.42 + .4 * e), mel(teinte(.52 + .24 * (r - 17) / 13, .75), (255, 255, 255), .35 * e)
    for x, y in g.cases():
        A = anneau(x, y); d = math.hypot(x, y)
        if d <= R and not (A and A[0] > 0):
            z = math.sqrt(max(0, 1 - (d / R) ** 2)); u, v = x * ca + y * sa, -x * sa + y * ca
            lat = v / R; lon = math.atan2(u / R, z) / 6.28 + bo; w = lat * 4.6 + .35 * math.sin(6.28 * lon * 3 + lat * 9)
            j = int(math.floor(w)) % 6; lum = max(.12, min(1, .25 + .95 * (z * .7 - x / R * .45 - y / R * .4)))
            g.mettre(x, y, car(.35 + .6 * lum), mel((60, 10, 60), bandes[j], .25 + .85 * lum))
        elif A: g.mettre(x, y, A[1], A[2])
    return g

def papillon(f, n, b):
    g = Grille(); t = f / b; bo = (f - b) / (n - b) * 2 * math.pi
    bat = ressort(t / .8) * .97 if f < b else .72 + .25 * math.cos(bo * 2); bat = max(.06, bat); dy = 1.5 * math.sin(bo)
    for x, y in g.cases():
        X, Y = abs(x) / bat, y - dy; best = None
        for cx, cy, a, L, l, h0, h1 in ((17, -10, -.62, 18.5, 10, .86, .10), (12, 10.5, .78, 13.5, 8.5, .52, .74)):         # aile haute, aile basse
            u = (X - cx) * math.cos(a) + (Y - cy) * math.sin(a); v = -(X - cx) * math.sin(a) + (Y - cy) * math.cos(a)
            forme = l * (.62 + .38 * (u / L + 1) / 2 * 1.25); d = (u / L) ** 2 + (v / forme) ** 2
            if d < 1:
                k = math.sqrt(d); r = math.hypot(X, Y) / 32; nerv = abs(math.sin(5.5 * math.atan2(Y + (4 if cy < 0 else -4), X + 3)))
                if k > .88: best = ("#", (90, 60, 190))
                elif math.hypot(u - L * .42, v) < 3.1: best = ("@", (255, 250, 170)) if math.hypot(u - L * .42, v) < 1.7 else ("o", (40, 30, 110))
                else: best = (car(.38 + .5 * nerv * (.5 + r)), teinte(h0 + (((h1 - h0 + .5) % 1) - .5) * min(1, r * 1.15), .82))
                break
        if best and X > .8: g.mettre(x, y, *best)
    for i in range(-11, 15): g.mettre(0, i + dy, "@" if i < -7 else "#" if i < 3 else "=", mel((255, 190, 90), (190, 90, 60), (i + 11) / 26))
    for s in (-1, 1):
        for i in range(12): u = i / 11; g.mettre(s * (1 + 7 * u ** 1.4 * (.5 + .5 * bat)), -12 - 10 * u + 2.5 * u * u + dy, "o" if i == 11 else ("\\" if s < 0 else "/"), (255, 200, 110))
    return g

def artifice(f, n, b):
    g = Grille(); D = n - b; rnd = random.Random(44); durée = 40
    for i in range(9):
        x, y = rnd.uniform(-27, 27), rnd.uniform(-17, 0); h = i / 9 * 2.6; depart = int(i * D / 9); taille = rnd.uniform(12, 18); forme = i % 3
        for tour in (0, 1):                                                       # la boucle reprend sans saut : chaque fusée revient à la même heure
            a = f - depart - (tour - 1) * D if f >= b or tour else -1
            if not 0 <= a < durée or (f < b and tour == 0): continue
            if a < 12:
                u = doux(a / 12)
                for q in range(4): g.mettre(x + math.sin(q + a) * .4, 28 + (y - 28) * u + q * 1.8, "|:'."[q], mel((255, 235, 170), (120, 70, 40), q / 4))
                continue
            u = (a - 12) / (durée - 12); R = taille * (1 - (1 - u) ** 3); eteint = 1 - doux((u - .45) / .55)
            for q in range(26 if forme != 1 else 34):
                an = q / (26 if forme != 1 else 34) * 6.283; rr = R * (1 if forme == 0 else (.72 + .28 * math.cos(5 * an)) if forme == 1 else (1 if q % 2 else .55))
                for s in range(5):
                    p = rr * (1 - s * .13); px, py = x + math.cos(an) * p, y + math.sin(an) * p + 7 * u * u * (1 - s * .1); lum = eteint * (1 - s / 5.5)
                    if lum > .08: g.mettre(px, py, "@*+:."[s] if lum > .3 else ".", mel(FOND, mel(teinte(h + .06 * s, .8), (255, 255, 255), .55 * (1 - u) * (s == 0)), .15 + lum))
            if u < .12: [g.mettre(x + dx, y, "@", (255, 255, 255)) for dx in (-1, 0, 1)]
    for x in range(-40, 40):                                                      # toits de la ville
        hh = [3, 5, 4, 7, 5, 3, 6, 4, 8, 5][(x + 40) // 8]
        for k in range(hh): g.mettre(x, 28 - k * 1.78, "[" if (x + 40) % 8 == 0 else ":" if (x * 7 + k * 5) % 11 == 0 else "#", (255, 205, 90) if (x * 7 + k * 5) % 11 == 0 else (46, 44, 84))
    return g

DESSINS = {"fleur": fleur, "cerisier": cerisier, "soleil": soleil, "planete": planete, "papillon": papillon, "artifice": artifice}

def police():
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"):
        if os.path.exists(f): return ImageFont.truetype(f, 14)
    return ImageFont.load_default()

class Rendu:
    def __init__(self): self.f = police(); self.m = {}
    def masque(self, c):
        if c not in self.m: im = Image.new("L", (CW, CH), 0); ImageDraw.Draw(im).text((0, -1), c, font=self.f, fill=255); self.m[c] = im
        return self.m[c]
    def image(self, g):
        im = Image.new("RGB", (W, H + 2 * CH), FOND)
        for (r, k), (c, coul) in g.items(): im.paste(coul, (k * CW, r * CH), self.masque(c))
        return im
    def signer(self, im, t):
        for i, c in enumerate("O S   X I I I"):
            if c != " ": im.paste(mel(FOND, (175, 170, 165), t), ((COLS // 2 - 6 + i) * CW, (ROWS + 1) * CH), self.masque(c))

SCRIPT = """Window.SetBackgroundTopColor(0.067,0.067,0.067); Window.SetBackgroundBottomColor(0.067,0.067,0.067);
n = %d; b = %d; for (i = 0; i < n; i++) { s = "" + i; while (s.Length() < 3) s = "0" + s; img[i] = Image("f-" + s + ".png"); }
sp = Sprite(img[0]); t = 0;
fun r () { t++; k = Math.Int(t / 3); if (k >= n) { k = k - n; k = b + k %% (n - b); }
  ech = Window.GetWidth() / 760; if (Window.GetHeight() / 580 < ech) ech = Window.GetHeight() / 580;
  im = img[k]; if (ech < 1) im = img[k].Scale(im.GetWidth() * ech, im.GetHeight() * ech);
  sp.SetImage(im); sp.SetX(Window.GetWidth()/2 - im.GetWidth()/2); sp.SetY(Window.GetHeight()/2 - im.GetHeight()/2); }
Plymouth.SetRefreshFunction(r);
fun msg (texte) { m = Image.Text(texte, 0.9, 0.7, 0.5); ms = Sprite(m); ms.SetX(Window.GetWidth()/2 - m.GetWidth()/2); ms.SetY(Window.GetHeight() - 60); }
Plymouth.SetMessageFunction(msg);
"""

def generer(racine, seules=None):
    R = Rendu()
    for nom, titre, desc, n, b in SCENES:
        if seules and nom not in seules: continue
        d = os.path.join(racine, "xiii-vivant-" + nom); os.makedirs(d, exist_ok=True)
        for f in range(n):
            im = R.image(DESSINS[nom](f, n, b)); R.signer(im, doux((f / b - .6) / .4)); im.save(os.path.join(d, "f-%03d.png" % f))
        open(os.path.join(d, "anim.script"), "w").write(SCRIPT % (n, b))
        open(os.path.join(d, "xiii-vivant-%s.plymouth" % nom), "w").write(
            "[Plymouth Theme]\nName=XIII ASCII couleurs — %s\nDescription=%s\nModuleName=script\n[script]\nImageDir=%s\nScriptFile=%s/anim.script\n" % (titre, desc, d, d))
        print(nom, n, "images")

if __name__ == "__main__":
    generer(sys.argv[1] if len(sys.argv) > 1 else "/usr/share/plymouth/themes", sys.argv[2:] or None)
