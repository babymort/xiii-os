# OS XIII — banc de GUSTAVE avec un vrai modèle, dans les conditions d'un ThinkPad T420 : noyau Sandy Bridge de llama.cpp
# (sans AVX2) et deux cœurs. Mesure l'attente avant le premier mot et vérifie le comportement sur les demandes qui ont raté chez
# l'utilisateur. Les outils sont simulés : rien n'est fait sur la machine.
#   python3 tests/banc_gustave.py [DÉPÔT/FICHIER.gguf …]     (sans argument : le modèle « Rapide »)
# Application développée par Matthieu Lamotte.
import os, sys, re, glob, json, time, shutil, difflib
sys.path.insert(0, "/usr/lib/xiii")
from xiii import gustave as G, cerveau as C

exe = G.serveur_llama(); banc = "/tmp/banc-moteur"; shutil.rmtree(banc, ignore_errors=True); shutil.copytree(os.path.dirname(exe), banc, symlinks=True)
libs = glob.glob(banc + "/libggml-cpu-*.so"); garde = [x for x in libs if "sandybridge" in x]
if garde: [os.remove(x) for x in libs if x not in garde]
G.PORT = 8095; G.API = "http://127.0.0.1:8095/v1"; G.serveur_llama = lambda: banc + "/llama-server"
G.materiel = lambda: {"ram": 7.6, "avx2": False, "vram": 0, "gpu": "", "coeurs": 2}; G.vulkan = lambda: False; os.cpu_count = lambda: 3

FAUX = {"lister_dossier": "GH010012.MP4\nGH010013.MP4\nGH010014.MP4\nnotes.txt", "chercher_fichiers": "/root/Vidéos/GH010012.MP4\n/root/Vidéos/GH010013.MP4", "creer_image": "Image créée : /root/Images/GUSTAVE/x.png",
        "capture_ecran": "Capture enregistrée : /root/Images/Captures/x.png", "consulter": "- [ ] Louer les optiques (pour le 2026-12-28)", "lire_fichier": "Batteries, cartes, optiques"}
class Ecran:
    def __init__(self): self.outils, self.dits, self.t1 = [], [], None
    def flux(self, t):
        if t and not self.t1: self.t1 = time.time()
    def reponse(self, t): self.dits.append(t)
    def outil(self, t): pass
    def etat(self, t): pass
    def resultat(self, n, r): pass
    def autoriser(self, t): return True
def outils(e):
    def faux(n):
        def f(**a): e.t1 = e.t1 or time.time(); e.outils.append((n, a)); return FAUX.get(n, "Fait.")
        return f
    return [(n, d, p, c, faux(n)) for n, d, p, c, _f in C.OUTILS]

A = lambda *noms: (lambda e: any(o[0] in noms for o in e.outils))
SANS = lambda e: not e.outils and bool(e.dits) and not re.search(r"ne (peux|suis) pas|n'ai pas accès", " ".join(e.dits))
ESSAIS = [("Bonjour", ["Bonjour"], SANS), ("culture", ["Quelle est la capitale de l'Australie ?"], lambda e: "canberra" in " ".join(e.dits).lower()),
          ("image", ["Crée-moi une image d'un chat astronaute"], lambda e: A("creer_image")(e) and not A("capture_ecran")(e)),
          ("capture", ["Fais une capture d'écran"], A("capture_ecran")),
          ("renommer", ["Renomme mes vidéos", "Elles sont dans ~/Vidéos", "Tournage_{n}", "oui"], A("renommer_en_lot", "deplacer")),
          ("tâche", ["Ajoute une tâche : louer les optiques pour le 28 décembre 2026"], lambda e: any(o[0] == "ajouter_tache" and "12-28" in str(o[1].get("echeance")) for o in e.outils)),
          ("ATEM", ["Crée un ATEM Mini Pro sur 192.168.10.240"], lambda e: any(o[0] == "melangeur_reseau" and o[1].get("ip") == "192.168.10.240" for o in e.outils)),
          ("dossier", ["Qu'est-ce qu'il y a dans ~/Vidéos ?"], A("lister_dossier", "chercher_fichiers")),
          ("ouvrir", ["Ouvre la Boîte XIII"], A("ouvrir")), ("conseil", ["Donne-moi un conseil pour filmer une interview en contre-jour"], SANS)]

def banc_modele(depot, fichier):
    p = ("banc", fichier, depot, fichier, 2, 3, G.PAR_CLE["mini"][6]); G.PAR_CLE["banc"] = p
    if not os.path.exists(G.modele_local(p)): G.telecharger(G.HF % (depot, fichier), G.modele_local(p), "modele", 2)
    pr = G.demarrer(p)
    if not pr: print("ÉCHEC     GUSTAVE banc : %s ne démarre pas" % fichier); print("\n".join(open(G.DOSSIER + "/moteur.log").read().splitlines()[-6:])); return
    try:
        G.chauffer(); t1 = G.lire_etat().get("chauffe"); G.arreter(pr); pr = G.demarrer(p); G.chauffer(); t2 = G.lire_etat().get("chauffe")
        print("INFO      GUSTAVE banc %s : consignes et outils lus en %s s la toute première fois, %s s aux démarrages suivants (fichier de %d Mo)" % (
            fichier, t1, t2, sum(os.path.getsize(x) for x in glob.glob(G.LUS + "/lu-*.bin")) / 1048576))
        bons, attentes, details = 0, [], []
        for nom, phrases, juge in ESSAIS * 2:                          # deux fois : un petit modèle ne répond pas toujours pareil
            e = Ecran(); d = C.Dialogue(e, moteur=lambda: (G.API, "gustave", ""), outils=outils(e)); err = ""
            for x in phrases:
                t0 = time.time(); e.t1 = None
                try: d.demander(x)
                except Exception as ex: err = " " + repr(ex)[:80]
                attentes.append((e.t1 or time.time()) - t0)
                if juge(e) and len(phrases) > 1: break
            ok = not err and juge(e); bons += ok
            redit = any(difflib.SequenceMatcher(None, a, b).ratio() > .8 for i, a in enumerate(e.dits) for b in e.dits[i + 1:])
            details.append("   %s %-9s %5.1f s  %s%s | %s%s" % ("✓" if ok else "✗", nom, time.time() - t0, [o[0] for o in e.outils], " REDITE" if redit else "", " / ".join(e.dits)[:230].replace("\n", " "), err))
        attentes.sort(); m = C.appel(G.API, [{"role": "user", "content": "Raconte une histoire courte."}], "gustave", outils=None, max_tokens=60)
        print("INFO      GUSTAVE banc %s : %d/%d demandes réussies, premier signe en %.1f s (médiane), %.1f s au pire, écrit %.1f mots-machine/s" % (fichier, bons, len(ESSAIS) * 2, attentes[len(attentes) // 2], attentes[-1], m["timings"].get("predicted_per_second", 0)))
        print("\n".join(details)); return bons if t2 and t2 < 10 else -1
    finally: G.arreter(pr)

mini = G.PAR_CLE["mini"]
for a in sys.argv[1:] or ["%s/%s" % (mini[2], mini[3])]:
    depot, _, f = a.rpartition("/"); n = banc_modele(depot, f)
    if f == mini[3]: print(("OK        " if n and n >= 17 else "ÉCHEC     ") + ("GUSTAVE sur un processeur de T420 : %s demandes réussies sur %d" % (n, len(ESSAIS) * 2) if n != -1 else "GUSTAVE relit ses consignes à chaque démarrage"))
