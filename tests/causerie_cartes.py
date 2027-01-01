# OS XIII — les cartes (quiz, fiches, graphique) écrites par un vrai petit modèle : le bloc est-il dessinable ? Rien n'échoue : tout est affiché pour être relu.
#   python3 tests/causerie_cartes.py [--palier mini|leger]
# Application développée par Matthieu Lamotte.
import os, re, runpy, sys, time
g = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "causerie.py"), run_name="causerie"); globals().update({k: v for k, v in g.items() if not k.startswith("__")})
Q = ("Prépare-moi un quiz de cinq questions sur les objectifs photo", "Écris un QCM de quatre questions pour réviser les bases de la prise de son", "Fais-moi des fiches de révision sur l'exposition en photo", "Prépare six fiches de révision sur le vocabulaire du montage",
     "Montre-moi en graphique : décor 400 €, son 250 €, repas 180 €, location 1200 €", "Fais une courbe de mes vues : lundi 120, mardi 340, mercredi 280, jeudi 510")
def bon(r):
    m = re.search(r"^```(quiz|fiches|graphique)\s*\n(.*?)^```", r, re.M | re.S)
    if not m: return "aucun bloc"
    k, L = m.group(1), [l for l in m.group(2).split("\n") if l.strip()]
    if k == "quiz":
        T = []
        for l in L:
            x = re.match(r"\s*([?+>-])\s*(.+)", l)
            if x and x.group(1) == "?": T.append([0, 0])
            elif x and T and x.group(1) in "+-": T[-1][x.group(1) == "+"] += 1
        return "quiz de %d, bien formé" % len(T) if T and all(a >= 1 and b == 1 for a, b in T) else "quiz mal formé %r" % T
    if k == "fiches": n = sum(l.count("::") == 1 for l in L); return "%d fiches sur %d lignes" % (n, len(L))
    return "graphique, %d valeurs" % sum(bool(re.match(r".+:\s*[-+]?\d", l)) for l in L)
if __name__ == "__main__":
    pr = moteur(); G.chauffer(); G.regler(renfort="non")
    try:
        for q in Q:
            monde(); e = Ecran(); d = C.Dialogue(e, moteur=lambda: (G.API, "gustave", "")); t = time.time()
            try: d.demander(q)
            except Exception as x: print("   !! %r" % x)
            r = "\n".join(e.dits); print("\nMOI      %s\nVERDICT  %s (%.0f s)\n%s" % (q, bon(r), time.time() - t, r), flush=True)
    finally: G.arreter(pr)
