#!/usr/bin/env python3
# OS XIII — la page du téléphone : les fichiers de la fenêtre de GUSTAVE, plus le tunnel (loin.js), prêts pour l'application Android et pour une adresse web (TE1).
#   python3 telephone/page.py dossier          écrit la page complète dans ce dossier
# Application développée par Matthieu Lamotte.
import os, shutil, sys
WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/share/xiii/gustave-web")
REGLES = "default-src 'self'; connect-src 'self' https://*.supabase.co wss://*.supabase.co; img-src 'self' blob: data:; media-src 'self' blob:; frame-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
CADRE = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; media-src data: blob:; frame-ancestors 'self'"          # une page créée par GUSTAVE : aucun réseau
ENTETES = "/*\n  Content-Security-Policy: %s\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: no-referrer\n  Permissions-Policy: camera=(self), microphone=(self), geolocation=()\n  Cache-Control: no-cache\n/cadre.html\n  ! Content-Security-Policy\n  Content-Security-Policy: %s\n" % (REGLES, CADRE)
def ecrire(ou, web=WEB):
    shutil.rmtree(ou, ignore_errors=True); shutil.copytree(web, ou, ignore=shutil.ignore_patterns("google", "gustave.webmanifest", "gustave.ico", "veilleur.js", "xterm*", "terminal.*", "pointer.js"))
    f = os.path.join(ou, "index.html"); t = open(f, encoding="utf-8").read(); a, m = '<script src="/visage.js">', '<link rel="manifest" href="/gustave.webmanifest">'; assert t.count(a) == 1 and m in t
    with open(f, "w", encoding="utf-8", newline="\n") as o: o.write(t.replace(a, '<script src="/loin.js"></script>' + a).replace(m, ""))          # sans fiche d'application : sur iPhone, l'icône posée doit garder l'adresse du code
    with open(os.path.join(ou, "_headers"), "w", encoding="utf-8", newline="\n") as o: o.write(ENTETES)
if __name__ == "__main__": ecrire(sys.argv[1])
