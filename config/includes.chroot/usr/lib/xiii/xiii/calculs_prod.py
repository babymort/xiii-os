# OS XIII — calculs de production : stockage et cartes, durée de copie, timecode, ralenti, batteries, durée d'un texte lu.
# Utilisé par la Calculatrice XIII (mode « Production »). Aucune fenêtre ici.
# Application développée par Matthieu Lamotte.
import re, math

# débits donnés par les constructeurs ou les normes, en Mbit/s, à 25 i/s ; l'interface laisse toujours saisir le sien
CODECS = [("XAVC S-I 4K 25p (Sony, 4:2:2 10 bits)", 250), ("XAVC S-I 4K 50p (Sony)", 500), ("XAVC S 4K 25p (Sony)", 100), ("XAVC HS 4K 50p (Sony)", 200), ("ProRes 422 HD 25p", 122), ("ProRes 422 HQ HD 25p", 184),
          ("ProRes 422 UHD 25p", 492), ("ProRes 422 HQ UHD 25p", 737), ("DNxHR HQX UHD 25p", 727), ("XDCAM HD422", 50), ("H.264 HD de diffusion", 8), ("Son : une piste WAV 48 kHz 24 bits", 1.152)]

def go(minutes, mbits, cameras=1): return minutes * 60 * mbits * cameras / 8000
def cartes(taille, carte): return math.ceil(round(taille / (carte * .93), 6)) if carte > 0 else 0       # 7 % de marge : système de fichiers et fin de carte
def minutes(carte, mbits): return carte * .93 * 8000 / mbits / 60 if mbits > 0 else 0
def copie(taille, mo_s, verif=True): return taille * 1000 / mo_s / 60 * (2 if verif else 1) if mo_s > 0 else 0
def hm(m): m = round(m); return "%d h %02d" % divmod(m, 60) if m >= 60 else "%d min" % m
def taille(g): return ("%.2f To" % (g / 1000) if g >= 1000 else "%.0f Go" % g if g >= 10 else "%.1f Go" % g).replace(".", ",")

BASES = {"23,976": 24, "24": 24, "25": 25, "29,97": 30, "29,97 DF": 30, "30": 30, "50": 50, "59,94": 60, "60": 60}
def tc_images(t, base="25"):
    """« 01:00:10:05 » → images ; accepte aussi « 10:05 » (secondes:images) et un nombre d'images."""
    b = BASES[base]; P = [int(x) for x in re.split(r"[:;.]", t.strip().replace(" ", ""))] if re.fullmatch(r"\s*\d+([:;.]\d+){0,3}\s*", t) else None
    if P is None: raise ValueError("timecode illisible : 01:00:10:05")
    if len(P) == 1: return P[0]
    h, m, s, i = [0] * (4 - len(P)) + P
    if i >= b or s > 59 or m > 59: raise ValueError("ce timecode n'existe pas en %s i/s" % base)
    n = ((h * 60 + m) * 60 + s) * b + i
    if base.endswith("DF"):
        if s == 0 and i < 2 and m % 10: raise ValueError("ce timecode n'existe pas en drop frame")
        n -= 2 * (h * 60 + m - (h * 60 + m) // 10)
    return n
def tc_texte(n, base="25"):
    b = BASES[base]; signe = "-" if n < 0 else ""; n = abs(int(n))
    if base.endswith("DF"): d, r = divmod(n, 17982); n += 18 * d + (2 * ((r - 2) // 1798) if r > 1 else 0)
    s, i = divmod(n, b); return "%s%02d:%02d:%02d%s%02d" % (signe, s // 3600, s // 60 % 60, s % 60, ";" if base.endswith("DF") else ":", i)

def ralenti(prise, lecture, secondes=1):
    """Tourné à « prise » i/s, monté à « lecture » : (facteur, vitesse %, durée à l'écran)."""
    return prise / lecture, 100 * lecture / prise, secondes * prise / lecture
def batteries(wh, conso, heures): return math.ceil(round(heures * conso / (wh * .85), 6)) if wh > 0 else 0       # 15 % de marge : froid, âge, coupure avant zéro
def lecture(texte, mots_min=150): n = len(re.findall(r"\w+(?:['’]\w+)*", texte)); return n, n * 60 / mots_min
