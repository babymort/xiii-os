# OS XIII — la mise en page des réponses de GUSTAVE, avec un vrai modèle et le vrai Internet : à relire dans le journal, rien n'échoue.
#   python3 tests/forme.py [--palier leger]
# Même programme que tests/causerie.py, avec d'autres conversations.
# Application développée par Matthieu Lamotte.
import os
ICI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "causerie.py"); t = open(ICI, encoding="utf-8").read(); i = t.index("LOT = [\n") + 8; j = t.index("\n]\n", i)
LOT_ = """
("forme : sources", [O("Compare ce que disent plusieurs sites sur la Sony FX3", r"\\[1\\]"), "Quelles sont les nouvelles en cinéma cette semaine ?"]),
("forme : comparer", ["Compare la Sony FX3 et la FX30 pour un tournage de nuit", "Quels sont les avantages et les inconvénients de tourner en 4K ?"]),
("forme : étapes", ["Comment je fais une sauvegarde de mes rushes après un tournage ?", "Prépare-moi une liste de matériel pour une interview en extérieur"]),
("forme : court", ["Il est à quelle heure le coucher du soleil en général en décembre ?", "Merci beaucoup"]),
"""
exec(compile(t[:i] + LOT_ + t[j:], ICI, "exec"), {"__name__": "__main__", "__file__": ICI})
