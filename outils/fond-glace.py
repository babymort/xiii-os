#!/usr/bin/env python3
# Dessine les deux fonds d'écran du thème Glace (jour et nuit) : grandes ondes de verre pastel, crêtes lumineuses. Dessin original d'OS XIII.
#   python3 outils/fond-glace.py            demande numpy et opencv ; à relancer seulement si le dessin change
import os
import cv2, numpy as np
W, H = 2560, 1440
DEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/share/xiii/wallpapers")
h = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255

def ciel(c):
    """Dégradé doux à partir de quatre coins."""
    a = np.array([[h(c[0]), h(c[1])], [h(c[2]), h(c[3])]], np.float32); return cv2.resize(cv2.resize(a, (64, 36), interpolation=cv2.INTER_CUBIC), (W, H), interpolation=cv2.INTER_CUBIC)

def onde(im, base, amp, f, ph, pente, haut, bas, opa, lueur, crete):
    x = np.linspace(0, 1, W, dtype=np.float32); y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    L = base + pente * (x - .5) + amp * np.sin(6.2832 * f * x + ph) + amp * .38 * np.sin(6.2832 * f * 1.9 * x + ph * 1.7)
    d = y - L[None, :]                                                        # distance sous la crête, en hauteur d'écran
    dedans = np.clip(d * H + .5, 0, 1)
    k = np.clip(d / .62, 0, 1)[..., None]; coul = h(haut) * (1 - k) + h(bas) * k
    biais = (.5 + .5 * np.sin(6.2832 * (f * x + .12) + ph))[None, :, None]; coul = coul * (1 - .22 * biais) + h(crete) * .22 * biais
    a = (dedans * (opa * (1 - .35 * np.clip(d / .8, 0, 1))))[..., None]; im = im * (1 - a) + coul * a
    ombre = np.where(d < 0, np.exp(d / .035), 0)[..., None] * .10; im = im * (1 - ombre)                                        # la lame porte une ombre légère derrière elle
    for larg, force in ((.0013, .95), (.009, .34), (.045, .20)):
        g = (np.where(d >= 0, np.exp(-d / larg), np.exp(d / (larg * .35))) * force * lueur * (.55 + .45 * np.sin(6.2832 * (x * .8) + ph))[None, :])[..., None]
        im = im * (1 - g) + h(crete) * g
    return im

def rendre(nom, c, soleil, O):
    im = ciel(c); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    s = np.exp(-(((xx / W - .70) * 1.78) ** 2 + (yy / H - .26) ** 2) / .075)[..., None] * soleil[1]; im = im * (1 - s) + h(soleil[0]) * s
    for o in O: im = onde(im, *o)
    im = im + (np.random.default_rng(3).random((H, W, 1), np.float32) - .5) * (1.6 / 255)                                         # grain invisible : pas de bandes dans les dégradés
    cv2.imwrite(os.path.join(DEST, nom), (np.clip(im, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])

rendre("xiii-glace-clair.jpg", ("#bcd3f7", "#f4d3dc", "#cfcdf5", "#fbdcc4"), ("#fff6ec", .75), [
    (.40, .070, .85, .4, -.10, "#dbe4fc", "#c2cbf3", .62, .8, "#ffffff"), (.53, .085, .75, 2.5, .12, "#cfdcfb", "#d9c7ee", .60, .9, "#ffffff"),
    (.66, .075, .95, 4.4, -.14, "#e9d2ea", "#c3cbf4", .62, 1, "#ffffff"), (.80, .070, .80, 1.2, .16, "#f7d9d3", "#cdc3ee", .66, 1, "#ffffff"), (.95, .055, 1.1, 3.4, -.08, "#dfe0fb", "#b9c4f2", .72, 1, "#ffffff")])
rendre("xiii-glace-nuit.jpg", ("#0d1330", "#241a3f", "#141a3c", "#2e1f42"), ("#6d6fd8", .34), [
    (.40, .070, .85, .4, -.10, "#1e2856", "#151b3e", .70, .42, "#a9b6ff"), (.53, .085, .75, 2.5, .12, "#26306b", "#1d1a45", .66, .50, "#a9b6ff"),
    (.66, .075, .95, 4.4, -.14, "#3a2a62", "#171d46", .68, .55, "#d2b3ff"), (.80, .070, .80, 1.2, .16, "#4b2f5d", "#1b1a44", .70, .58, "#f3b9d6"), (.95, .055, 1.1, 3.4, -.08, "#28306a", "#0f1433", .78, .55, "#a9b6ff")])
