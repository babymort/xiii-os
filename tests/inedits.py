# OS XIII — demandes jamais vues par GUSTAVE au moment où elles sont écrites : la mesure honnête de ce qu'il comprend du premier coup.
# Même ordinateur d'essai que tests/epreuve_gustave.py. Une fois un lot joué et corrigé, il rejoint l'épreuve et on en écrit un autre.
# Lots déjà joués, du premier coup avec le modèle de base : 24/40, 19/40, 28/40, 27/40, 16/30 (18/30 avec « Équilibré » : c'est le code qui compte).
#   python3 tests/inedits.py [--palier leger] [--sans-modele]
# Application développée par Matthieu Lamotte.
import os, runpy
g = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "epreuve_gustave.py"), run_name="epreuve")
globals().update({k: v for k, v in g.items() if not k.startswith("__")})

LOT = [
("exemple", ["il est où le budget de décembre"], et(tout("budget.csv"), calme)),
]
if __name__ == "__main__":
    R = {}
    if SEUL: pr = None; MJ.Majordome.modele = g["sans_modele"]; json.dump({"actif": "mini"}, open(G.ETAT, "w"))
    else: pr = moteur(); G.chauffer()
    try:
        for nom, ph, ju in LOT: R[nom], _a = jouer("x·" + nom, ph, ju)
    finally: G.arreter(pr)
    print("\n== INÉDITS : %d / %d\n   ratés : %s" % (sum(R.values()), len(R), ", ".join(k for k, v in R.items() if not v) or "aucun"))
