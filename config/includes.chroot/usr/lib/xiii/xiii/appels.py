# OS XIII — les commandes courtes (GL17) : ce que propose la zone de saisie quand on tape « / ». « /relire mon texte » appelle une compétence par son nom (competences.appelee).
# Application développée par Matthieu Lamotte.
def panneau():
    """Les compétences qu'on peut appeler, celles de la personne d'abord."""
    from . import competences as K
    rang = {"apprise": 0, "deposee": 0, "innee": 1}; L = [x for x in K.toutes() if not x["alerte"]]
    return {"L": [{"id": x["id"], "titre": x["titre"], "dit": " ".join(str(x.get("description") or x.get("dit") or "").split())[:110]} for x in sorted(L, key=lambda x: (rang.get(x["origine"], 2), x["titre"].lower()))]}
def ordonner(c): return panneau()
