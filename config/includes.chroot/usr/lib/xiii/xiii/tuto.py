# OS XIII — le tutoriel de la première ouverture : des chapitres à déplier, et pour chaque chose à faire, si elle est déjà faite ou non. Il se passe d'un clic, et se retrouve dans Réglages.
#   au_besoin()     dans le service, au démarrage : il sera proposé une fois        panneau() / ordonner(c)
# Une étape n'est cochée que si GUSTAVE constate qu'elle est faite. Application développée par Matthieu Lamotte.
import os
from . import gustave as G

def _sur(f):
    """Un chapitre en panne n'empêche pas les autres de s'afficher."""
    try: return bool(f())
    except Exception as x: print("tuto :", repr(x)); return False
def _calibre(): from . import calibrage as C; return C.rapport()
def _modeles(): from . import moteurs as M; return sum(M.present(k) for k in G.PAR_CLE.tous() if k != "essai") > 1
def _dessine(): from . import images as I; return any(I.present(k) for k in I.MODELES)
def _moi(): from . import souvenirs as S; return S.moi("Prénom")
def _voix(): from . import parole as P; return P.reglage()["voix"]
def _nom(): from . import oreille as O; return O.reglage()["nom"]
def _ias(): from . import renfort as R; return R.actives()
def _tel(): from . import tunnel as T; return T.telephones()
def _projet(): d = os.path.join(G.DOSSIER, "projets"); return os.path.isdir(d) and any(x.endswith(".json") for x in os.listdir(d))
def _sauve(): from . import coffre_gustave as C; return C.panneau()["L"]
def _vu(k): return lambda: k in (G.reglage().get("tuto_vus") or ())

# chapitre : (id, nom, phrase, [(id, nom, ce que ça apporte, page des réglages ou geste, bouton, fait ?)])
CHAPITRES = [
    ("modele", "Ses modèles", "Ce qui le rend rapide et capable sur ce PC.", [
        ("calibrage", "Le calibrer pour ce PC", "Il mesure la machine, choisit ses réglages et vérifie. Cinq à vingt minutes, sans toi.", "calibrage", "Calibrer", _calibre),
        ("parcourir", "Ajouter des modèles", "Un pour le code, un pour écrire, un pour voir les images. « Tout télécharger » est en bas de la page.", "parcourir", "Choisir", _modeles),
        ("dessin", "Lui apprendre à dessiner", "Un modèle d'images, dans la même page. Rien ne sort de ton PC.", "parcourir", "Choisir", _dessine)]),
    ("perso", "Toi et lui", "Comment il t'appelle, et comment il parle.", [
        ("moi", "Te présenter", "Ton prénom, et ta ville pour la météo.", "", "", _moi),
        ("personnalite", "Choisir sa personnalité", "Direct, chaleureux, taquin… ou la tienne.", "personnalite", "Choisir", lambda: "personnalite" in G.reglage()),
        ("visi", "Choisir son visage et ses couleurs", "Visi, le thème clair ou sombre, la teinte.", "visi", "Ouvrir", _vu("visi"))]),
    ("voix", "Sa voix et ton micro", "Pour lui parler au lieu d'écrire.", [
        ("voix", "Lui choisir une voix", "Plusieurs voix françaises, à écouter avant. Tu peux aussi lui apprendre la tienne.", "voix", "Écouter", _voix),
        ("micro", "L'appeler par son nom", "« Gustave, … » et il répond, même fenêtre fermée. Éteint tant que tu ne l'actives pas.", "micro", "Régler", _nom)]),
    ("ias", "Claude, ChatGPT, Gemini", "Facultatif : tes abonnements, sans payer de crédits.", [
        ("grandes", "Relier un compte", "Il leur confie les demandes difficiles, avec ton accord.", "grandes", "Relier", _ias),
        ("importer", "Reprendre ce qu'ils savent de toi", "Un texte à copier, et tu choisis ce qu'il garde.", "importer", "Reprendre", _vu("importer"))]),
    ("partout", "Ton téléphone", "GUSTAVE dans ta poche.", [
        ("mobile", "Relier ton téléphone", "Deux codes à viser. Les messages sont chiffrés entre les deux.", "mobile", "Relier", _tel)]),
    ("projets", "Ton premier projet", "Un site, un film, une appli.", [
        ("projet", "En lancer un", "Il dessine une ébauche, écrit la feuille de route et avance étape par étape.", "geste:projet", "Nouveau projet", _projet)]),
    ("securite", "Ce qu'il a le droit de faire", "Il demande avant de changer quelque chose.", [
        ("droits", "Voir ses droits", "Dossiers interdits, lecture seule, et le journal de tout ce qu'il a fait.", "droits", "Voir", _vu("droits")),
        ("coffre", "Faire une sauvegarde", "Conversations, mémoire et réglages, dans un fichier fermé par ton mot de passe.", "coffre_gustave", "Sauvegarder", _sauve)])]

def au_besoin():
    if not G.reglage().get("tuto"): G.regler(tuto="a_voir")
def a_ouvrir(): return G.reglage().get("tuto") == "a_voir"
def panneau():
    C = []
    for i, n, d, E in CHAPITRES: L = [{"id": k, "nom": a, "dit": b, "vers": v, "bouton": t, "fait": _sur(f)} for k, a, b, v, t, f in E]; C.append({"id": i, "nom": n, "dit": d, "L": L, "fait": sum(x["fait"] for x in L)})
    from . import souvenirs as S
    return {"L": C, "fait": sum(c["fait"] for c in C), "total": sum(len(c["L"]) for c in C), "prenom": S.moi("Prénom"), "ville": S.moi("Ville"), "pret": G.lire_etat().get("etape") in ("pret", "repos"), "message": G.message_etat()}
def resume(): return {"a_voir": "Pas encore ouvert.", "passe": "Passé. Il est toujours là."}.get(G.reglage().get("tuto"), "Les bonnes choses à faire au début.")
def ordonner(c):
    f = c.get("faire")
    if f == "passer": G.regler(tuto="passe")
    elif f == "finir": G.regler(tuto="fini")
    elif f == "vu":
        k = str(c.get("id"))
        if k not in [x[0] for _i, _n, _d, E in CHAPITRES for x in E]: raise ValueError("Étape inconnue")
        G.regler(tuto_vus=sorted({*(G.reglage().get("tuto_vus") or ()), k}))
    elif f == "moi":
        from . import souvenirs as S
        p, v = (" ".join(str(c.get(k) or "").split())[:60] for k in ("prenom", "ville"))
        if not p and not v: raise ValueError("Écris au moins ton prénom")
        S.retenir([(S.TOI, k, x[:1].upper() + x[1:]) for k, x in (("Prénom", p), ("Ville", v)) if x])
    else: raise ValueError("Demande inconnue")
    return panneau()
