# OS XIII — le code changé par de vrais modèles, dans un vrai dossier : le résultat est exécuté. Rien n'échoue : tout est affiché pour être relu.
#   python3 tests/causerie_code.py [--palier mini|leger|standard]
# Application développée par Matthieu Lamotte.
import os, runpy, shutil, subprocess, sys, time
g = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "causerie.py"), run_name="causerie"); globals().update({k: v for k, v in g.items() if not k.startswith("__")})
from xiii import chantier as CH
DEVIS = '''import json

TVA = 0.20

def total(lignes):
    """Le total hors taxes : quantité fois prix, ligne par ligne."""
    somme = 0
    for l in lignes:
        somme += l["quantite"] + l["prix"]
    return somme

def ttc(montant):
    return montant * TVA

def remise(montant, pourcent):
    return montant - montant * pourcent / 100

def charger(chemin):
    with open(chemin) as f:
        return json.load(f)
'''
ESSAI = '''import unittest, devis
class T(unittest.TestCase):
    def test_total(self): self.assertEqual(devis.total([{"quantite": 2, "prix": 10}, {"quantite": 1, "prix": 5}]), 25)
    def test_ttc(self): self.assertAlmostEqual(devis.ttc(100), 120)
'''
PAGE = "<!doctype html>\n<html lang=\"fr\"><head><meta charset=\"utf-8\"><title>Compteur</title></head>\n<body>\n<h1>Compteur</h1>\n<p id=\"n\">0</p>\n<button id=\"plus\">Ajouter</button>\n<script>\nlet n = 0;\ndocument.getElementById('plus').onclick = () => { n += 1; document.getElementById('n').textContent = n; };\n</script>\n</body></html>\n"
def py(code): return lambda d: subprocess.run([sys.executable, "-B", "-c", "import devis\n" + code], cwd=d, capture_output=True, text=True).returncode == 0
lire = lambda d, f: open(os.path.join(d, f), encoding="utf-8").read()
Q = [("Corrige la fonction total dans devis.py, elle additionne au lieu de multiplier", py("assert devis.total([dict(quantite=2, prix=10), dict(quantite=1, prix=5)]) == 25 and devis.remise(100, 10) == 90")),
     ("La fonction ttc de devis.py est fausse, répare-la", py("assert abs(devis.ttc(100) - 120) < .01")),
     ("Dans devis.py, la fonction remise ne doit jamais rendre moins de zéro", py("assert devis.remise(100, 150) == 0 and devis.remise(100, 10) == 90")),
     ("Dans devis.py, la fonction charger doit rendre une liste vide si le fichier n'existe pas", py("assert devis.charger('rien.json') == []")),
     ("Dans index.html, ajoute un bouton pour remettre le compteur à zéro", lambda d: lire(d, "index.html").count("<button") == 2 and "plus" in lire(d, "index.html") and "</html>" in lire(d, "index.html")),
     ("Ajoute dans devis.py une fonction acompte qui rend 30 % d'un montant", py("assert abs(devis.acompte(200) - 60) < .01 and devis.remise(100, 10) == 90 and devis.charger"))]
if __name__ == "__main__":
    pr = moteur(); G.chauffer(); G.regler(renfort="non"); bons = 0
    if "standard" in sys.argv: Q = [Q[0], Q[5], ("Confie à deux sous-agents : l'un cherche les défauts de devis.py, l'autre ceux de index.html. Puis résume ce qu'ils ont trouvé, sans rien changer.", lambda d: lire(d, "devis.py") == DEVIS)]
    try:
        for q, juste in Q:
            monde(); d_ = os.path.join(os.path.expanduser("~"), "essai-devis"); shutil.rmtree(d_, ignore_errors=True); os.makedirs(d_)
            for f, t in (("devis.py", DEVIS), ("test_devis.py", ESSAI), ("index.html", PAGE)): open(os.path.join(d_, f), "w", encoding="utf-8").write(t)
            e = Ecran(); e.autoriser = lambda t, e=e: e.O_.append("? " + t.split("\n")[0]) or True; e.O_ = []; e.outil = lambda t, e=e: e.O_.append(t); d = C.Dialogue(e, moteur=lambda: (G.API, "gustave", "")); d.dossier = d_; t0 = time.time()
            try: d.demander(q)
            except Exception as x: print("   !! %r" % x)
            try: ok = juste(d_)
            except Exception as x: ok = False
            bons += ok; print("\nMOI      %s\nVERDICT  %s (%.0f s)\nGESTES   %s\n%s\n%s" % (q, "JUSTE" if ok else "FAUX", time.time() - t0, " | ".join(e.O_)[:900], "\n".join(e.dits), CH.git(d_, "diff", "HEAD")[1][:1500] if CH.est_ombre(d_) else "(pas de chantier)"), flush=True)
        print("\nRÉSULTAT %d sur %d" % (bons, len(Q)))
    finally: G.arreter(pr)
