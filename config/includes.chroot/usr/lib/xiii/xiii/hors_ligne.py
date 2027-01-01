# OS XIII — « prêt sans Internet ? » (ID4) : avant un tournage, GUSTAVE contrôle que tout ce dont il a besoin est bien sur ce PC, et complète.
#   bilan()                 [{nom, ok, dit, vers}]        repondre(d, texte)        rubrique() : la page des réglages
# Application développée par Matthieu Lamotte.
import os, re
from . import gustave as G
from .francais import plat

QUESTION = re.compile(r"\b(?:pret|marche\w*|fonctionne\w*|utilisable|dispo\w*)\b.{0,30}\b(?:sans (?:internet|reseau|connexion|wifi)|hors[- ]ligne)\b|\b(?:sans (?:internet|reseau|connexion|wifi)|hors[- ]ligne)\b.{0,30}\b(?:pret|marche\w*|fonctionne\w*|sais[- ]tu|tu sais|peux[- ]tu|tu peux)\b")
def bilan():
    from . import competences as K, ecoute as E, equipe as EQ, parole as PA
    e = G.lire_etat(); p = G.PAR_CLE.get(e.get("actif") or "") or G.palier(); la = bool(p) and os.path.exists(G.modele_local(p)); v = PA.reglage()["voix"]; ear = any(E.pret(x) for x in ("fine", "legere")); R = []
    R.append({"nom": "Son modèle", "ok": la, "dit": "« %s » est sur ce PC." % p[1] if la else "Il n'est pas téléchargé : sans Internet, GUSTAVE ne répondra pas.", "vers": "modele"})
    moteur = bool(G.serveur_llama()); R.append({"nom": "Son moteur", "ok": moteur, "dit": "Installé." if moteur else "Il manque le programme qui fait tourner le modèle.", "vers": "pc"})
    R.append({"nom": "L'entendre", "ok": bool(v), "dit": "Sa voix est sur ce PC." if v else "Aucune voix : il répondra par écrit.", "vers": "voix"}); R.append({"nom": "Lui parler", "ok": ear, "dit": "L'écoute est sur ce PC." if ear else "L'écoute n'est pas installée : tu devras écrire.", "vers": "micro"})
    n = sum(x["actif"] for x in K.toutes()); R.append({"nom": "Ses savoir-faire", "ok": n > 0, "dit": "%d, tous sur ce PC." % n, "vers": "comps"}); L = [x for x in EQ.liste() if x["on"]]
    seul = bool(L) and L[0]["id"] == "gustave"; R.append({"nom": "Qui répond d'abord", "ok": seul, "dit": "GUSTAVE, sur ce PC." if seul else "%s passe avant lui et a besoin d'Internet. Il prendra la suite, après un temps d'attente à chaque question." % EQ.NOMS[L[0]["id"]] if L else "", "vers": "equipe"}); return R
PERDU = "Sans Internet, il te manquera : la météo et les recherches, Claude et les autres IA, tes mails et ton Drive, les vidéos du web."
def repondre(d, texte):
    p = plat(texte)
    if len(p) > 140 or not QUESTION.search(p): return None
    B = bilan(); K = [x for x in B if not x["ok"]]
    return ("**Oui, je suis prêt.** Tout est sur ce PC : mon modèle, mon écoute, ma voix et mes savoir-faire." if not K else "**Presque.** Il reste %d point%s à régler pendant que tu as Internet :\n%s" % (len(K), "s" * (len(K) > 1), "\n".join("- %s : %s" % (x["nom"], x["dit"]) for x in K)) + "\n\nTout se règle dans Réglages, Ce PC, Prêt sans Internet.") + "\n\n" + PERDU
