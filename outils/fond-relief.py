#!/usr/bin/env python3
# Dessine les deux fonds d'écran du thème Relief (jour et nuit) : des touches arrondies taillées dans la même matière, éclairées d'en haut à gauche ;
# la nuit, quelques-unes s'allument en orange. Dessin original d'OS XIII.
#   python3 outils/fond-relief.py            demande numpy et opencv ; à relancer seulement si le dessin change
import os
import cv2, numpy as np
W, H, PAS, MARGE, R = 2560, 1440, 160, 17, 34
DEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/share/xiii/wallpapers")
h = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def touche(dx=0, dy=0, gonfle=0):
    """Masque des touches (0 à 1), décalé au besoin : la même forme sert à la touche, à son ombre et à sa lumière."""
    u = (xx - dx) % PAS - PAS / 2; v = (yy - dy) % PAS - PAS / 2; b = PAS / 2 - MARGE - R + gonfle
    q = np.maximum(np.abs(u) - b, 0), np.maximum(np.abs(v) - b, 0); return np.clip(R - np.hypot(*q) + .5, 0, 1)


def cases(f): return cv2.resize(np.array([[f(i, j) for i in range(W // PAS)] for j in range(H // PAS)], np.float32), (W, H), interpolation=cv2.INTER_NEAREST)


def rendre(nom, matiere, ombre, lumiere, nuit):
    alea = np.random.RandomState(13); im = np.ones((H, W, 3), np.float32) * h(matiere)
    # le relief s'efface vers le haut à gauche : là où vont les icônes du bureau, le fond reste calme
    force = np.clip(.18 + .95 * (.62 * xx / W + .55 * yy / H), 0, 1)[..., None]
    hors = 1 - touche()
    for dx, dy, coul, a in ((9, 9, ombre[0], ombre[1]), (-8, -8, lumiere[0], lumiere[1])):
        m = (cv2.GaussianBlur(touche(dx, dy), (0, 0), 11) * hors)[..., None] * a * force; im = im * (1 - m) + h(coul) * m
    t = touche()[..., None]; biais = ((xx % PAS) + (yy % PAS))[..., None] / (2 * PAS) - .5          # la face penche un peu : claire en haut à gauche
    im = im * (1 - t * force * .10 * np.clip(biais, 0, 1) * 2) + h(lumiere[0]) * 0; im = im + t * force * np.clip(-biais, 0, 1) * (.030 if nuit else .035)
    arete = np.clip(touche() - touche(1.6, 1.6), 0, 1)[..., None] * force * (.16 if nuit else .7); im = im * (1 - arete) + h(lumiere[0]) * arete
    if nuit:
        D = {}
        def eclat(i, j):
            d = np.hypot((i - 13.2) / 7.5, (j - 7.6) / 4.6); D[i, j] = max(0, 1 - d) ** 1.25 * (.25 + .75 * alea.rand()); return D[i, j]
        e = cases(eclat); vif = (e * touche())[..., None]; braise = h("#ff5a14") * (1 - .35 * (yy % PAS / PAS))[..., None]
        im = im * (1 - vif) + braise * vif
        halo = cv2.GaussianBlur((e * touche()), (0, 0), 60)[..., None]; im = 1 - (1 - im) * (1 - halo * h("#ff5a14") * .42)
    im += alea.normal(0, .0035, (H, W, 1)).astype(np.float32)          # grain : pas de marches dans les dégradés
    cv2.imwrite(os.path.join(DEST, nom), (np.clip(im, 0, 1)[..., ::-1] * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])


rendre("xiii-relief-clair.jpg", "#e6e5e2", ("#a79f93", .62), ("#ffffff", .95), False)
rendre("xiii-relief-nuit.jpg", "#171617", ("#000000", .78), ("#8a8480", .13), True)
