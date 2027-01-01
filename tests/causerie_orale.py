# OS XIII — GUSTAVE à voix haute, avec un vrai petit modèle : on relit ce qu'il a écrit, et ce qui en a été dit (parle.py).
#   python3 tests/causerie_orale.py [--palier mini|leger] [mot…]      rien n'échoue : tout est affiché pour être relu
# Application développée par Matthieu Lamotte.
import os, re, runpy, sys, time
g = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "causerie.py"), run_name="causerie"); globals().update({k: v for k, v in g.items() if not k.startswith("__")})
from xiii import parle as PA
VOULUS = ("salut", "caméras", "cuisine", "triste", "colère", "philo", "films", "réponses courtes", "panne", "moqueur", "espace", "cadeau")
ECRITE = re.compile(r"^\s*(?:[-*•]|\d+[.)]) |\*\*|^#|\(", re.M)
vrai = PA.dire; brut = [""]
def dire(t, q="", fini=True):
    if fini: brut[0] = t
    return vrai(t, q, fini)
PA.dire = dire
if "--sans-exemples" in sys.argv: K.parles = lambda: []
if __name__ == "__main__":
    pr = moteur(); G.chauffer(); G.regler(renfort="non"); N_ = []
    try:
        for nom, P in LOT:
            if nom not in VOULUS or MOTS and not any(m in nom for m in MOTS): continue
            monde(); e = Ecran(); e.oral = e.dicte = True; d = C.Dialogue(e, moteur=lambda: (G.API, "gustave", "")); print("\n── " + nom)
            for q, _a in P:
                n = len(e.dits); brut[0] = ""; t = time.time()
                try: d.demander(q)
                except Exception as x: print("   !! %r" % x)
                r = "\n".join(e.dits[n:]); N_.append((len(r.split()), bool(ECRITE.search(r)), bool(ECRITE.search(brut[0])), r.split(" ")[0]))
                print("   MOI      %s\n   GUSTAVE  %s   (%.1f s, %d mots)%s" % (q, r, time.time() - t, len(r.split()), "\n   ÉCRIT    " + brut[0].replace("\n", " ⏎ ") if brut[0] and brut[0] != r else ""), flush=True)
    finally: G.arreter(pr)
    M_ = sorted(x[0] for x in N_); D = {}
    for x in N_: D[x[3]] = D.get(x[3], 0) + 1
    print("\n== ORAL %s : %d réponses · %d mots (médiane), %d au plus · %d avec liste, gras ou parenthèse avant, %d après · débuts : %s" % (PALIER, len(N_), M_[len(M_) // 2], M_[-1], sum(x[2] for x in N_), sum(x[1] for x in N_), sorted(D.items(), key=lambda k: -k[1])[:6]))
