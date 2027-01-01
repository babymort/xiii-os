#!/usr/bin/env python3
# Refait les icônes .ico des applis pour Windows avec les pictogrammes de l'OS, sur fond plein : lisibles sur une barre des tâches claire ou sombre (rsvg-convert et Pillow).   python3 windows/icones.py
# Application développée par Matthieu Lamotte.
import io, os, subprocess, sys
from PIL import Image
ICI = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(ICI, "..", "config", "includes.chroot"); sys.path.insert(0, os.path.join(R, "usr", "lib", "xiii")); sys.dont_write_bytecode = True
from xiii import icones_perso as IP
for n, g in (("backup", "hard-drive-download"), ("tally", "siren"), ("melangeur", "sliders-vertical"), ("renommer", "pencil-line"), ("prompteur", "scroll-text"), ("calculatrice", "calculator"), ("mobile", "smartphone"), ("xiii", "layout-grid")):
    b = subprocess.run(["rsvg-convert", "-w", "256", "-h", "256"], input=IP.dessiner("lucide", g, "#ffffff", 2, "degrade", "#c2570c").encode(), capture_output=True, check=True).stdout
    Image.open(io.BytesIO(b)).convert("RGBA").save(os.path.join(ICI, "icones", n + ".ico"), sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
