# OS XIII — tous les réglages de GUSTAVE, dans sa propre fenêtre : la même page sous OS XIII et sous Windows. Les Paramètres du système n'en gardent aucun.
#   liste()               les rubriques, dans l'ordre
#   panneau("memoire")    une rubrique, décrite en lignes que la page sait dessiner. « rubrique/etape » : une étape d'un parcours (associer un appareil, inviter)
#   ordonner(c)           ce que la page demande : {s: rubrique, f: "verbe:quoi", v: valeur, champs: {…}}. Rend une phrase, une adresse à ouvrir, et la rubrique à jour
# Servi par page_locale.py seulement : jamais depuis un téléphone. Aucun texte n'est du HTML. Lève ValueError avec une phrase à montrer.
# Application développée par Matthieu Lamotte.
import datetime, os, re, socket, subprocess, sys, threading, time
from . import gustave as G
from .francais import liste as enumerer

OS = sys.platform == "linux"
class Pas(ValueError):
    """Une phrase à montrer."""

# --- de quoi écrire une rubrique
def titre(t): return {"t": "titre", "dit": t}
def texte(t, alerte=False): return {"t": "texte", "dit": t, "alerte": alerte}
def ligne(nom, dit="", *actions): return {"t": "ligne", "nom": nom, "dit": dit, "actions": [a for a in actions if a]}
def bascule(v, f): return {"g": "bascule", "v": bool(v), "f": f}
def choix(v, options, f): return {"g": "choix", "v": str(v), "options": [[str(k), n] for k, n in options], "f": f}
def bouton(nom, f, fort=False, sur=""): return {"g": "bouton", "nom": nom, "f": f, "fort": fort, "sur": sur}
def aller(nom, vers): return {"g": "aller", "nom": nom, "vers": vers}
def champ(i, nom, genre="texte", v="", ex="", options=()): return {"id": i, "nom": nom, "genre": genre, "v": v, "ex": ex, "options": [[str(k), n] for k, n in options]}
def form(f, nom, *champs, fort=True): return {"t": "form", "f": f, "nom": nom, "champs": list(champs), "fort": fort}
def code(c, dit, qr=""): _qr[0] = qr; return {"t": "code", "code": c[:4] + " " + c[4:], "qr": bool(qr), "dit": dit}
_qr = [b""]
def qr(): return _qr[0] or b""
def quand(t): return time.strftime("%d/%m à %H:%M", time.localtime(t))
def court(d): return d.replace(os.path.expanduser("~"), "~", 1)

# --- ce qui dure (un mot de passe à taper, une page à finir) se fait à part ; la page suit
_en_cours = {}
def lancer(cle, f, dit):
    if (_en_cours.get(cle) or {}).get("etat") == "encours": raise Pas("C'est déjà en cours.")
    e = _en_cours[cle] = {"etat": "encours", "dit": dit, "url": "", "t": time.time()}
    def faire():
        try: r = f(e)
        except Exception as x: e.update(etat="rate", dit=str(x)[:300] or "Ça n'a pas marché.")
        else: e.update(etat="fini", dit=r or "")
    threading.Thread(target=faire, daemon=True).start()
def suivi(cle):
    e = _en_cours.get(cle) or {}
    if e.get("etat") in ("rate", "fini") and time.time() - e["t"] > 600: _en_cours.pop(cle, None); return {}
    return e

# ---------------------------------------------------------------- les rubriques
def liste():
    """[{id, nom, dit, vers}] : « vers » ouvre une page déjà faite de la fenêtre."""
    e = G.lire_etat(); from . import effort, renfort as RF, travaux
    R = [("modele", "Modèle", G.message_etat() if e.get("etape") != "pret" else "%s répond en ce moment." % e.get("nom", ""), ""), ("effort", "Réflexion, ALPHA et consigne générale", "Réflexion %s." % effort.nom(effort.choisi()).lower(), "effort"),
         ("grandes", "Claude, Gemini et ChatGPT", ("Reliés : %s." if len(RF.actives()) > 1 else "Relié : %s.") % enumerer([RF.IA[k][0] for k in RF.actives()]) if RF.actives() else "Avec ton compte, sans clé ni crédits.", "grandes"),
         ("comps", "Compétences", "Ce que GUSTAVE sait faire, et les tiennes à ajouter.", "comps"), ("memoire", "Mémoire", "Ce qu'il retient de toi.", ""), ("internet", "Internet", "Quand il a le droit de chercher.", ""),
         ("droits", "Droits et journal", "Lecture seule, dossiers interdits, et tout ce qu'il a fait.", ""), ("programmes", "Tâches programmées", "« Chaque matin à 8 h, résume mes mails. »", ""),
         ("commun", "Mon GUSTAVE partout", "Les mêmes conversations et réglages sur tes PC, et ton téléphone, par ton compte Google." if not G.reglage().get("commun") else "Relié par ton compte Google.", ""),
         ("voisins", "PC de la maison", "Emprunter la puissance d'un autre PC, ou prêter celui-ci.", "voisins")]
    if OS: R += [("distance", "Téléphone et accès à distance", "Lui parler de partout, par une liaison privée.", "")]
    R += [("fenetre", "Fenêtre rapide et longue absence", "Le raccourci clavier, et ce qu'il peut faire sans toi.", "reglages"), ("gustav0", "Gustav0", "Le boîtier de bureau.", ""), ("logiciels", "Clés et autres logiciels", "Clés d'API, la Suite XIII, l'adresse de GUSTAVE.", ""), ("pc", "Ce PC", "Laisser travailler, relancer, vérifier.", "")]
    return [dict(zip(("id", "nom", "dit", "vers"), x)) for x in R]

def panneau(s):
    r, _b, etape = str(s).partition("/"); f = RUBRIQUES.get(r)
    if not f: raise Pas("Rubrique inconnue")
    nom = next((x["nom"] for x in liste() if x["id"] == r), r); d = f(etape) if etape else f(); return dict({"id": s, "titre": nom, "retour": r if etape else ""}, **(d if isinstance(d, dict) else {"L": d}))

def _puissance():
    from . import puissance as PU
    d = PU.panneau(); q = PU.proposition(); L = [ligne("Mesurer ce PC", d["dit"] or ("Mesuré le %s. À refaire après un changement de matériel." % quand(d["mesure"]) if d["mesure"] else "GUSTAVE lit et écrit un texte d'essai, puis en déduit la vitesse de chaque modèle. Une vingtaine de secondes, rien ne sort du PC."), None if d["encours"] else bouton("Refaire" if d["mesure"] else "Mesurer", "mesurer", not d["mesure"]))]
    if d["mesure"] and next(x for x in d["modeles"] if x["ideal"])["actif"]: L.append(texte("Tu as déjà le modèle idéal pour ce PC."))
    L.append(titre("Les modèles de GUSTAVE, du plus vif au plus capable"))
    for x in d["modeles"]: L.append(ligne(x["nom"] + (", idéal pour ce PC" if x["ideal"] else ""), x["dit"] + (" Il répond en ce moment." if x["actif"] else " %s à télécharger si besoin." % G.go(x["go"]) if x["tient"] else ""), bouton("Choisir", "palier:" + x["id"], x["ideal"]) if x["tient"] and not x["actif"] else None))
    return {"titre": "Puissance de ce PC", "L": L, "suivre": 2 if d["encours"] else 0}

def _modele(e_=""):
    from . import cerveau as C, ia_code as IC, moteurs as MO, puissance as PU
    if e_ == "puissance": return _puissance()
    e = G.lire_etat(); m = G.materiel(); p = G.PAR_CLE.get(e.get("actif")); v = G.reglage().get("palier", "auto"); enc = e.get("etape") in ("moteur", "modele") and e.get("total")
    L = [{"t": "etat", "nom": p[1] if p else "GUSTAVE se prépare", "dit": G.message_etat(), "part": min(1, e["fait"] / e["total"]) if enc else None}]
    if C.choix() != "local": L.append(ligne("Les réponses viennent de %s" % C.EN_LIGNE.get(C.choix(), ("OpenJarvis",))[0], "Avec ta clé. Le modèle de ce PC se repose.", bouton("Revenir au modèle de ce PC", "local", True)))
    L += [ligne("Modèle de base", "%s Le changement se fait sans redémarrer : l'actuel répond pendant le téléchargement, et il revient si le nouveau ne marche pas." % ("Automatique : le mieux adapté à ce PC." if v == "auto" else "Choisi par toi : %s." % MO.nommer(v)), aller("Changer", "metier:discuter")),
          ligne("Puissance de ce PC", "Mesuré. Le modèle idéal ici : « %s »." % G.PAR_CLE[PU.ideal()][1] if PU.lue() else "Mesure la vitesse réelle de ce PC et propose le modèle qui lui va le mieux.", bouton("Voir" if PU.lue() else "Mesurer", "etape:modele/puissance")),
          ligne("Un modèle par métier", "Code, réflexion, écriture, traduction, images, vidéos.", aller("Choisir", "melange")),
          ligne("Il ne répond plus ?", "Relance le moteur et oublie les échecs passés.", bouton("Relancer", "relancer")), ligne("Essayer", "Une question courte pour vérifier qu'il répond.", bouton("Essayer", "essayer"))]
    x = suivi("essai")
    if x: L.append(texte(x["dit"], x["etat"] == "rate"))
    k = [k for k in C.en_ligne() if k != C.choix()]
    if k or IC.openjarvis_installe() and C.choix() != "openjarvis": L += [titre("Répondre avec une clé payante"), texte("Tous tes messages partent chez l'éditeur, facturés à l'usage. Pour ton abonnement, va dans « Claude, Gemini et ChatGPT ».")] + [ligne(C.EN_LIGNE[i][0], "", bouton("Utiliser", "cerveau:" + i)) for i in k] + ([ligne("OpenJarvis", "Sur ce PC, sans Internet.", bouton("Utiliser", "cerveau:openjarvis"))] if IC.openjarvis_installe() and C.choix() != "openjarvis" else [])
    return {"L": L + [texte("Ce PC : %.0f Go de mémoire%s." % (m["ram"], ", carte graphique %s de %.0f Go" % (m["gpu"], m["vram"]) if m["vram"] else ", sans carte graphique dédiée"))], "suivre": 2 if enc or e.get("etape") == "demarrage" or x.get("etat") == "encours" else 6}

def _memoire(_e=""):
    from . import apprendre as AP, souvenirs as M
    n = G.reglage().get("appris") or 0
    R = M.lire(); L = [ligne("Retenir ce que je dis de moi", "Prénom, équipe, matériel, projets, préférences. Gardé sur ce PC. Avec un modèle en ligne, la mémoire part avec ta question.", bascule(M.active(), "memoire")), ligne("Proposer d'apprendre de Claude", "Quand Claude, Gemini ou ChatGPT réussit ce que GUSTAVE ne savait pas faire, il propose d'en garder la méthode. Tu la relis avant. %s" % ("%d méthode%s gardée%s jusqu'ici." % (n, "s" * (n > 1), "s" * (n > 1)) if n else "Aucune pour l'instant."), bascule(AP.actif(), "apprendre"), aller("Voir", "comps") if n else None)]
    if not R: L.append(texte("Rien pour l'instant. Dis par exemple « je m'appelle… », « ma caméra c'est… » ou « retiens que… »."))
    for rub in M.RUBRIQUES:
        ici = [(i, x) for i, x in enumerate(R) if x[0] == rub]
        if ici: L += [titre(rub)] + [ligne(x[1] or x[2][:1].upper() + x[2][1:], x[2] if x[1] else "", bouton("Oublier", "oublier:%d:%s" % (i, _marque(x)))) for i, x in ici]
    return L + ([ligne("Tout effacer", "GUSTAVE ne saura plus rien de toi.", bouton("Ouvrir le fichier", "fichier-memoire"), bouton("Tout oublier", "oublier-tout", sur="Effacer tout ce que GUSTAVE a retenu ?"))] if R else [])
def _marque(x): import hashlib; return hashlib.sha256("|".join(map(str, x)).encode()).hexdigest()[:10]

def _internet(_e=""):
    from . import recherche as R
    return [ligne("Chercher sur Internet", "Seule la question part vers les moteurs de recherche, sans compte. La réponse cite ses sources.", choix(R.mode(), (("auto", "Quand il en a besoin"), ("demande", "Si je le demande"), ("non", "Jamais")), "web"))]

def _droits(_e=""):
    from . import registre as J
    L = [ligne("Lecture seule", "GUSTAVE cherche, lit et ouvre, mais ne change plus rien.", bascule(J.lecture_seule(), "lecture")), titre("Dossiers interdits"), texte("Il ne les ouvre pas, ne les cite pas et n'y change rien.")]
    L += [ligne(os.path.basename(d) or d, court(d), bouton("Autoriser de nouveau", "permettre:" + d)) for d in J.interdits()] + [form("interdire", "Interdire", champ("dossier", "Dossier", "dossier", ex="~/Documents/Privé"), fort=False), titre("Ce qu'il a fait")]
    H = J.lire(n=100)
    if not H: return L + [texte("Rien pour l'instant. Chaque fichier déplacé, chaque tâche ajoutée ou réglage changé par GUSTAVE apparaîtra ici.")]
    E = {"refuse": "tu as refusé", "bloque": "bloqué", "rate": "n'a pas marché"}
    for x in H: L.append(ligne(x["phrase"].split("\n")[0], ", ".join(y for y in (quand(x["t"]), x.get("auteur"), "annulé" if x["annule"] else E.get(x["etat"], "")) if y), bouton("Annuler", "defaire:" + str(x["id"])) if J.annulable(x) else None))
    return L + [ligne("Effacer le journal", "", bouton("Effacer", "vider-journal", sur="Effacer le journal ? Tu ne pourras plus rien annuler."))]

def _programmes(_e=""):
    from . import cerveau as C, francais as F, programmes as P
    n = datetime.datetime.now(); L = [texte("Écris quand, puis quoi. Une demande faite ici est acceptée d'avance, dans les limites affichées."), form("programmer", "Programmer", champ("texte", "Demande", ex="Chaque matin à 8 h, résume mes mails et mon agenda"))]
    E = {"fait": "fait", "accord": "attend ton accord", "question": "a une question", "rate": "n'a pas marché", "manque": "pas lancée, le PC était éteint"}
    moment = lambda t: "%s à %s" % (F.dire_date(t.date().isoformat()), F.dire_heure(t.strftime("%H:%M")))
    for x in sorted(P.lire(), key=lambda x: (not x["on"], str(P.passage(x["regle"], n, 1)))):
        q = P.passage(x["regle"], n, 1) if x["on"] else None; z = x.get("dernier"); D = [v for k, _m, v in P.DROITS if k in x.get("droits", [])]
        L.append(ligne(x["texte"], ". ".join(y for y in (P.dire(x["regle"]).capitalize() + (", prochaine fois %s" % moment(q) if q and x["regle"]["type"] != "une" else "" if q or x["regle"]["type"] == "une" else ", en pause"), "Dernière fois : %s, %s" % (moment(datetime.datetime.fromtimestamp(z["t"])), E.get(z["etat"], "")) if z else "", "Il peut, sans redemander : %s" % enumerer(D) if D else "") if y) + ".",
                       {"g": "aller", "nom": "Voir", "vers": "conversation:prog-" + x["id"]} if z and os.path.exists(os.path.join(C.HISTO, "prog-%s.json" % x["id"])) else None, bouton("Lancer", "jouer:" + x["id"]), bouton("Retirer", "deprogrammer:" + x["id"]), bascule(x["on"], "pause:" + x["id"]) if x["regle"]["type"] != "une" or q else None))
    return L + [texte("Elles se lancent tant que GUSTAVE est ouvert%s. Si le PC était éteint à l'heure prévue, il rattrape au retour, jusqu'à 12 heures après." % (", ou tout le temps avec « Laisser ce PC travailler »" if OS else ""))]

def _distance(e=""):
    from . import accords as A, distance as D, drive as DR, ecran as EC, invites as IN, liaison as LI, ordis as OR
    if e == "ajouter":
        c = D.nouveau_code(); url = LI.etape()[1]; _attend.update(genre="appareil", avant={x["id"] for x in D.appareils()})
        return {"L": [code(c, "1. Sur le téléphone, installe Tailscale et connecte-toi avec le même compte.\n2. Vise ce code avec l'appareil photo.\n3. Dans le menu du navigateur, choisis « Ajouter à l'écran d'accueil ». Sur iPhone, l'appli ajoutée redemande un code.\n\nAutre ordinateur : ouvre %s et recopie le code. Il sert une fois, pendant dix minutes." % url, LI.qr(url + "/#code=" + c))], "guette": True}
    if e == "lier":
        H = OR.candidats(); return [texte("Sur l'autre ordinateur, ouvre GUSTAVE, Réglages, « Téléphone et accès à distance », puis « Afficher le code ». Choisis-le ici et recopie son code. Les deux seront liés, dans les deux sens.")] + ([form("lier", "Lier", champ("hote", "Ordinateur", "choix", options=[(h, h.split(".")[0]) for h in H]), champ("code", "Son code", ex="ABCD 2345"))] if H else [texte("Aucun autre ordinateur trouvé. Il doit être allumé, sous OS XIII, et connecté au même compte Tailscale.", True)])
    if e == "inviter":
        from . import config, projets
        pa = config.charger().get("projet_actif") or ""; b = os.path.join(projets.BASE, pa) if pa else ""
        return [texte("Elle parle à GUSTAVE des fichiers d'un projet, et de rien d'autre. Un changement attend toujours ton accord. Elle ne peut rien supprimer."), form("inviter", "Créer l'invitation", champ("nom", "Personne", ex="Julie"), champ("projet", "Projet", v=pa), champ("dossier", "Dossier partagé", "dossier", court(b) if b and os.path.isdir(b) else ""), champ("role", "Elle peut", "choix", "lire", options=IN.ROLES.items()), champ("jours", "Pendant", "choix", "30", options=(("7", "Une semaine"), ("30", "Un mois"), ("90", "Trois mois"), ("0", "Sans date de fin"))))]
    st = LI.etape(); x = suivi("liaison"); L = [ligne("Tout est arrêté" if A.arrete() else "Tout arrêter", "GUSTAVE ne change rien sur ce PC, et les tâches programmées attendent." if A.arrete() else "Coupe ce que GUSTAVE fait, ici et à distance, jusqu'à la reprise.", bouton("Reprendre", "reprendre", True) if A.arrete() else bouton("Tout arrêter", "arreter"))]
    if st[0] != "pret":
        dit = {"absent": "Tes appareils se rejoignent par Tailscale, une liaison chiffrée entre eux : aucun port ouvert, rien de visible sur Internet. Le compte est gratuit. Environ 75 Mo à installer.", "compte": "Il faut te connecter à ton compte Tailscale.", "https": "Tailscale est prêt, il reste à montrer GUSTAVE à tes appareils."}.get(st[0], "Coupé.")
        L.append(ligne("Accès à distance", dit, bouton("Activer", "activer", True) if x.get("etat") != "encours" else None))
        if x: L.append(texte(x["dit"], x["etat"] == "rate"))
        if x.get("url"): L.append(ligne("Une page à finir", "Elle s'est ouverte dans ton navigateur. La suite se fait seule.", {"g": "lien", "nom": "La rouvrir", "url": x["url"]}))
        return {"L": L, "suivre": 3 if x.get("etat") == "encours" else 0}
    L += [ligne("Accès à distance", st[1], bascule(True, "couper")), ligne("Ajouter un appareil", "Un code à viser avec le téléphone, ou à recopier.", bouton("Afficher le code", "etape:distance/ajouter", True))]
    a = A.absence()
    if a: L.append(ligne("Autorisation d'absence", "Dans %s, sans redemander : %s. Jusqu'au %s." % (court(a["dossier"]), ", ".join(A.GESTES[k][0].lower() for k in a["gestes"]), quand(a["fin"])), bouton("Retirer", "fin-absence")))
    Q = [y for y in D.appareils() if not y.get("genre")]
    if Q: L += [titre("Appareils associés")] + [ligne(y["nom"], "Associé le %s. Vu le %s." % (time.strftime("%d/%m/%Y", time.localtime(y["depuis"])), quand(y["vu"])), bouton("Retirer", "oter-appareil:" + y["id"], sur="Retirer %s ?" % y["nom"])) for y in Q]
    L.append(titre("Mes ordinateurs"))
    for o in OR.liste()[1:]: L.append(ligne(o["nom"], "Allumé, modèle %s, %d Go libres." % (o.get("modele") or "en préparation", o.get("libre", 0)) if o["en_ligne"] else "À lier de nouveau : il ne reconnaît plus ce PC." if o.get("delie") else "Éteint ou hors ligne. Vu le %s." % quand(o.get("vu") or 0), bouton("Réveiller", "reveiller:" + o["id"]) if o.get("reveil") else None, bouton("Retirer", "delier:" + o["id"], sur="Ne plus lier %s ?" % o["nom"])))
    L += [ligne("Lier un ordinateur", "Depuis le téléphone, choisir lequel de tes PC travaille. Un PC allumé peut réveiller les autres.", bouton("Lier", "etape:distance/lier")), titre("Google Drive")]
    v, d = G.reglage().get("drive"), DR.lire(); CO = DR.comptes() if not v else []
    if v: L.append(ligne("Dossier GUSTAVE dans Drive", d.get("erreur") or ("%s. Dépose tes fichiers dans GUSTAVE, puis « Pour GUSTAVE ». Dernière visite : %s." % (v, quand(d["vu"])) if d.get("vu") else "%s. Première visite en cours." % v), bascule(True, "drive-non")))
    elif CO: L.append(ligne("Dossier GUSTAVE dans Drive", "Tes fichiers y arrivent et les résultats y reviennent. Si la liaison directe est coupée, tes demandes passent par là.", *[bouton(c[1] or "Compte Google", "drive:" + c[1]) for c in CO[:4]]))
    else: L.append(ligne("Dossier GUSTAVE dans Drive", "Il faut d'abord ajouter ton compte Google à cet ordinateur, avec « Fichiers » activé.", bouton("Ajouter mon compte", "compte-google")))
    L += [titre("Écran de ce PC"), ligne("Voir et prendre la main", "Depuis la page, quand quelque chose bloque. Ce PC prévient à chaque fois. Tes invités n'y ont jamais accès.", choix(EC.mode(), EC.MODES.items(), "ecran")), titre("Invités sur un projet")]
    for y in IN.liste():
        i = y["invite"]; L.append(ligne("%s, projet %s" % (i["qui"], i["projet"]), "%s. Dossier %s%s." % (IN.ROLES[i["role"]], enumerer([court(z) for z in i["dossiers"]]), ", jusqu'au %s" % time.strftime("%d/%m/%Y", time.localtime(i["fin"])) if i["fin"] else "") if IN.valable(y) else "Invitation finie.", bouton("Retirer", "oter-invite:" + y["id"])))
    L.append(ligne("Inviter une personne", "Elle ne voit que les fichiers du projet.", bouton("Inviter", "etape:distance/inviter"))); R = A.demandes(30)
    if R: L += [titre("Demandes reçues")] + [ligne(y["texte"] or y["genre"], ", ".join(z for z in (quand(y["t"]), y["appareil"] or "appareil inconnu", y["genre"].lower() if y["texte"] else "") if z)) for y in R]
    return L
_attend = {}

def _commun(e=""):
    from . import commun as CO, partout as PA
    d = CO.lire(); r = CO.relie()
    if e == "creer" and not r:
        return {"titre": "Brancher mon compte Google", "L": [texte("C'est le même principe que le « Drive du projet » de la Suite XIII : un script à toi, dans un classeur à toi. Il ne voit que ce classeur, ni tes mails ni ton Drive."),
            titre("1. Un classeur"), ligne("Crée un classeur et nomme-le GUSTAVE", "Avec le compte Google que tu veux utiliser.", {"g": "lien", "nom": "Ouvrir Google Sheets", "url": "https://sheets.new"}),
            titre("2. Le script"), ligne("Copie le script", "Dans le classeur : menu Extensions, puis Apps Script. Efface ce qui s'y trouve, colle, puis enregistre avec la disquette.", bouton("Copier le script", "script", True)),
            titre("3. L'autorisation"), texte("En haut, à côté d'« Exécuter », choisis « installer », puis clique sur « Exécuter ». Google demande ton accord et prévient que l'application n'est pas validée : c'est normal, elle est à toi. Clique sur « Paramètres avancés », puis « Accéder à… », puis « Autoriser »."),
            titre("4. La mise en ligne"), texte("Clique sur « Déployer », « Nouveau déploiement ». Avec la roue dentée, choisis « Application Web ». Exécuter en tant que : Moi. Qui a accès : Tout le monde. Clique sur « Déployer », puis copie l'adresse qui finit par /exec."),
            texte("« Tout le monde » veut dire : sans avoir à se connecter à Google. Sans la clé de tes appareils, le script refuse tout."),
            titre("5. C'est fini"), form("relier", "Brancher", champ("adresse", "Adresse de l'application Web", ex="https://script.google.com/macros/s/…/exec"), champ("google", "Sur un nouveau PC, retrouver mon GUSTAVE", "choix", "oui", options=(("oui", "Depuis mon compte Google, le plus simple"), ("non", "Avec une ligne que je copie moi-même"))) ),
            texte("Depuis ton compte Google : la clé est écrite dans le classeur. Quelqu'un qui entrerait dans ton compte Google pourrait alors lire tes conversations. Avec une ligne copiée, il n'y trouverait que des données chiffrées.")]}
    if not r:
        return [texte("Tes conversations, tes réglages, ta mémoire et tes compétences te suivent sur tous tes PC. Et tu parles à GUSTAVE depuis ton téléphone, de partout : la demande part au PC que tu choisis, il travaille, la réponse revient."),
                texte("Tout passe par un classeur dans ton compte Google, chiffré avant de partir."), ligne("Brancher mon compte Google", "Cinq minutes, une seule fois.", bouton("Commencer", "etape:commun/creer", True)),
                titre("Un autre PC est déjà branché ?"), form("adopter", "Retrouver mon GUSTAVE", champ("lien", "Ligne du relais", "secret", ex="https://script.google.com/…#p=…"), fort=False), texte("Elle est dans ton classeur Google « GUSTAVE », onglet « Nouveau PC ». Sinon, sur l'autre PC : cette même page, « Relier un autre PC ».")]
    if e == "telephone": return {"titre": "Relier un téléphone", "L": [form("telephone", "Afficher le code", champ("nom", "Nom du téléphone", ex="Pixel de Matt"))]}
    if e.startswith("telephone/"):
        i = e.partition("/")[2]; T = CO.telephones().get(i)
        if not T: raise Pas("Ce téléphone n'est plus relié.")
        from . import qr as Q
        _qr[0] = Q.png(CO.lien_telephone(i)); return {"titre": "Relier « %s »" % T["nom"], "retour": "commun", "L": [{"t": "code", "code": T["nom"], "qr": True, "dit": "1. Vise ce code avec l'appareil photo du téléphone.\n2. Choisis un code d'ouverture, dans l'heure qui vient.\n3. Dans le menu du navigateur, choisis « Ajouter à l'écran d'accueil ».\n\nGoogle affiche un bandeau au-dessus de la page : elle vient de ton script."}, ligne("Pas d'appareil photo ?", "Ce lien ouvre GUSTAVE : envoie-le seulement à toi-même.", bouton("Copier le lien", "lien-telephone:" + i))]}
    t = d.get("erreur"); L = [ligne("Relais branché", (t + ". Nouvel essai tout seul.") if t else "Dernière visite : %s. %d conversations en commun." % (quand(d["vu"]) if d.get("vu") else "en cours", sum(bool(x.get("h")) for x in (d.get("conv") or {}).values())), bouton("Mettre à jour maintenant", "maintenant")), titre("Ce qui te suit")]
    L += [ligne("Conversations", "Sauf celles « sans trace » et les tâches programmées. Une image ou un document créé reste sur le PC où il a été fait.", bascule(d.get("conversations", True), "conversations")), ligne("Réglages, mémoire, compétences et choix de modèles", "Tes droits, tes dossiers interdits, tes clés et tes comptes restent propres à chaque PC.", bascule(PA.actif(), "partout"))]
    L += [titre("Mes téléphones"), ligne("Relier un téléphone", "Pour parler à GUSTAVE hors de la maison, sans rien installer.", bouton("Relier", "etape:commun/telephone", True))]
    for i, x in CO.telephones().items():
        vu = (d.get("tels_vus") or {}).get(i); ok = CO.accepte(i); L.append(ligne(x["nom"], "Il n'a pas encore le droit de parler à ce PC. Relié depuis %s." % x.get("pc", "un autre PC") if not ok else ("Vu ici le %s." % quand(vu) if vu else "Pas encore venu sur ce PC.") + ("" if x.get("code") else " Il n'a pas encore choisi son code."),
            bouton("L'accepter ici", "accepter:" + i, True) if not ok else bouton("Son code", "etape:commun/telephone/" + i) if not x.get("code") else None, bouton("Retirer", "oter-telephone:" + i, sur="Retirer %s de tous tes PC ?" % x["nom"])))
    L += [titre("Mes PC"), ligne("Relier un autre PC", "Copie cette ligne, puis colle-la sur l'autre PC, à cette même page. Elle ouvre tout ton GUSTAVE : ne la donne à personne.", bouton("Copier la ligne", "lien")), ligne("Retrouver mon GUSTAVE depuis mon compte Google", "La même ligne, écrite dans ton classeur. Pratique, mais qui entre dans ton compte Google entre alors aussi ici.", bascule(d.get("chez_google"), "chez-google"))]
    return {"L": L + [ligne("Quitter le relais", "Ce PC garde ce qu'il a. Les autres continuent.", bouton("Quitter", "couper", sur="Ne plus partager GUSTAVE depuis ce PC ?"))], "suivre": 5}

def _gustav0(e=""):
    from . import boitier as B, distance as D
    if e == "ajouter":
        c = B.nouveau_code(); _attend.update(genre="boitier", avant={a["id"] for a in B.boitiers()}); return {"L": [code(c, "Ouvre la page de Gustav0 (gustavo.local), menu Gustave, choisis « %s », puis recopie ce code. Il sert une fois, pendant dix minutes." % socket.gethostname())], "guette": True}
    L = [texte("Le boîtier écoute et parle, ce PC réfléchit. Sur le réseau de la maison seulement.")]
    for a in B.boitiers(): L += [ligne(a["nom"], "Relié le %s. Ce qui modifie quelque chose demande ton accord sur un écran." % time.strftime("%d/%m/%Y", time.localtime(a["depuis"])), bouton("Retirer", "oter-appareil:" + a["id"], sur="Retirer %s ?" % a["nom"])), ligne("Messages, agenda et fichiers", "Activé : %s peut les lire à voix haute, à toute personne dans la pièce qui le demande." % a["nom"], bascule(a.get("perso"), "perso:" + a["id"]))]
    return L + [ligne("Relier Gustav0", "", bouton("Afficher le code", "etape:gustav0/ajouter", not B.boitiers()))]

CLES = {"claude": "https://console.anthropic.com/settings/keys", "chatgpt": "https://platform.openai.com/api-keys", "gemini": "https://aistudio.google.com/apikey"}
def _logiciels(_e=""):
    from . import ia_code as IC, pont as PT
    r = IC.reglages(); L = [titre("Autres logiciels reliés")] + [ligne(PT.SITES.get(x["site"], x["site"]), "Peut poser des questions à GUSTAVE, sans toucher à ce PC. Associée le %s." % time.strftime("%d/%m/%Y", time.localtime(x["depuis"])), bouton("Retirer", "oter-site:" + x["id"])) for x in PT.sites()]
    if not PT.sites(): L.append(ligne("Suite XIII", "Dans la Suite, ouvre Connexion IA puis choisis GUSTAVE : un code s'affichera ici."))
    L += [ligne("Adresse et clé de GUSTAVE", "Pour un logiciel compatible OpenAI : %s, modèle « gustave ». La clé le protège des pages web et des autres comptes de ce PC." % G.API, {"g": "copier", "nom": "Copier la clé", "f": "cle"}), titre("Clés d'API"),
          texte("Une clé se paie à l'usage, à part de ton abonnement. Elle reste sur ce PC, lisible par toi seul. Pour ton abonnement, va plutôt dans « Claude, Gemini et ChatGPT ».")]
    for k, n, m in IC.FOURNISSEURS[1:4]:
        L += [form("cle-api:" + k, "Enregistrer", champ("cle", "Clé %s" % n, "secret", ex="Déjà enregistrée" if r["cles"].get(k) else ""), champ("modele", "Modèle", v=r["modeles"].get(k, ""), ex=m), fort=False), ligne(n, "Gratuite avec des limites ; à éviter pour des données sensibles." if k == "gemini" else "Facturée à l'usage.", {"g": "lien", "nom": "Obtenir une clé", "url": CLES[k]}, *([bouton("Tester", "tester-cle:" + k), bouton("Effacer la clé", "effacer-cle:" + k)] if r["cles"].get(k) else []))]
        x = suivi("cle-" + k)
        if x: L.append(texte(x["dit"], x["etat"] == "rate"))
    if IC.openjarvis_installe(): L += [titre("OpenJarvis"), form("openjarvis", "Enregistrer", champ("url", "Adresse du serveur", v=r["openjarvis_url"]), fort=False)]
    if OS: L += [titre("Atelier de code"), ligne("Assistant par défaut", "Dans le mode Création.", choix(r["fournisseur"], [(k, n) for k, n, _m in IC.FOURNISSEURS], "atelier"))]
    return {"L": L, "suivre": 2 if any(suivi("cle-" + k).get("etat") == "encours" for k in CLES) else 0}

def _pc(_e=""):
    from . import accords as A, poste as PO
    L = [] if OS else [ligne("Tout est arrêté" if A.arrete() else "Tout arrêter", "Coupe ce que GUSTAVE fait, jusqu'à la reprise.", bouton("Reprendre", "reprendre", True) if A.arrete() else bouton("Tout arrêter", "arreter"))]; x = {}
    if OS:
        x = suivi("poste"); on = PO.actif(); L.append(ligne("Laisser ce PC travailler", "GUSTAVE et ses tâches continuent capot fermé ou session fermée, et reprennent après une coupure de courant.", bascule(on, "poste") if x.get("etat") != "encours" else None))
        if x and x["dit"]: L.append(texte(x["dit"], x["etat"] == "rate"))
        if on:
            r = PO.rallume(); L.append(ligne("Après une coupure de courant", ("Ce PC se rallume tout seul." if r else "Au démarrage du PC, ouvre les réglages de la carte mère (BIOS) et active « Power on after power loss » ou « Restore on AC ».") + (" Le disque est chiffré : il attendra ta phrase secrète avant de reprendre." if PO.chiffre() else "")))
            for y in PO.lire().get("alertes", [])[-1:]: L.append(ligne(y["titre"], "%s : %s" % (quand(y["t"]), y["texte"])))
    p = os.path.join(G.DOSSIER, "modeles"); n = sum(os.path.getsize(os.path.join(p, f)) for f in os.listdir(p)) / 1e9 if os.path.isdir(p) else 0
    return {"L": L + [ligne("Place prise par les modèles", G.go(n), aller("Voir", "melange")), ligne("Moteur", G.lire_etat().get("moteur") or "Livré avec le système", bouton("Mettre à jour", "moteur"))] + ([texte(suivi("moteur")["dit"], suivi("moteur")["etat"] == "rate")] if suivi("moteur") else []), "suivre": 3 if "encours" in (x.get("etat"), suivi("moteur").get("etat")) else 0}

RUBRIQUES = {"modele": _modele, "memoire": _memoire, "internet": _internet, "droits": _droits, "programmes": _programmes, "distance": _distance, "commun": _commun, "gustav0": _gustav0, "logiciels": _logiciels, "pc": _pc}

# ---------------------------------------------------------------- ce que la page demande
def guetter():
    """Un appareil vient-il de s'associer avec le code affiché ?"""
    from . import boitier as B, distance as D
    g = _attend.get("genre"); L = B.boitiers() if g == "boitier" else D.appareils() if g else []; n = next((x for x in L if x["id"] not in _attend.get("avant", ())), None)
    if n: _attend.clear()
    return {"arrive": n["nom"]} if n else {}

def ordonner(c):
    s, f, v = str(c.get("s") or ""), str(c.get("f") or ""), c.get("v"); K = {k: str(x)[:4000] for k, x in (c.get("champs") or {}).items()} if isinstance(c.get("champs") or {}, dict) else {}; verbe, _p, quoi = f.partition(":"); r = s.partition("/")[0]
    if r not in RUBRIQUES: raise Pas("Rubrique inconnue")
    if verbe == "etape" and quoi.partition("/")[0] in RUBRIQUES: return {"page": panneau(quoi)}
    if verbe == "guetter": return guetter()
    g = GESTES.get((r, verbe)) or GESTES.get(("", verbe))
    if not g: raise Pas("Demande inconnue")
    d = g(quoi, v, K); d = {"dit": d} if isinstance(d, str) else d or {}
    if "page" not in d: d["page"] = panneau(d.pop("vers", r))
    return d

def _noter(genre, t=""):
    from . import accords as A
    A.noter("Ce PC", genre, t)
def _relancer(*_a): G.regler(relance=time.time()); return "GUSTAVE redémarre."
def _essayer(*_a): lancer("essai", lambda _e: "Il répond : %s" % G.demander("Dis bonjour en une phrase courte.", delai=300).strip()[:200], "Question posée, il réfléchit."); return ""
def _cerveau(k, *_a):
    from . import cerveau as C
    if k and k not in C.en_ligne() and k != "openjarvis": raise Pas("Il faut d'abord une clé.")
    C.choisir(k or "local"); return "%s répond maintenant." % C.EN_LIGNE[k][0] if k in C.EN_LIGNE else "Le modèle de ce PC répond de nouveau." if not k else "OpenJarvis répond maintenant."
def _oublier(q, *_a):
    from . import souvenirs as M
    i, _b, h = q.partition(":"); L = M.lire(); x = L[int(i)] if i.isdigit() and int(i) < len(L) else None
    if not x or _marque(x) != h: raise Pas("La mémoire a changé entre-temps.")
    M.retirer([x]); return "Oublié."
def _ouvrir(p): from . import systeme as S; S.detacher(["xdg-open", p])
def _mod(m, f):
    """Un geste d'une ligne sur un module : chargé seulement quand on s'en sert."""
    def geste(q, v, K):
        import importlib
        return f(importlib.import_module("." + m, __package__), q, v, K)
    return geste
def _interdire(J, _q, _v, K):
    d = K.get("dossier", "").strip()
    if not d or not os.path.isdir(os.path.expanduser(d)): raise Pas("Ce dossier n'existe pas.")
    J.interdire(os.path.expanduser(d)); return "GUSTAVE n'y touchera plus."
def _defaire(J, q, _v, _k): return str(J.annuler([next((x["id"] for x in J.lire(n=200) if str(x["id"]) == q), q)])).replace("**", "").replace("Erreur : ", "")[:200]
def _programmer(P, _q, _v, K):
    from . import registre as J
    t = K.get("texte", "").strip(); m = P.moment(t)
    if not m: raise Pas("Je ne comprends pas quand. Exemples : chaque lundi à 9 h, le 1er de chaque mois, demain à 20 h.")
    if not m[1]: raise Pas("%s : il manque ce qu'il faut faire." % P.dire(m[0]).capitalize())
    if J.lecture_seule(): raise Pas("GUSTAVE est en lecture seule : il ne programme rien.")
    P.ajouter(m[1], m[0]); D = P.droits(m[1])[1]; return "Programmé : %s. %s" % (P.dire(m[0]), "Il pourra, sans redemander : %s." % enumerer(D) if D else "Il ne modifiera rien sans ton accord.")
def jouer(i):
    """Lance une tâche programmée à part : par le service sous OS XIII, dans ce programme ailleurs."""
    from . import programmes as P, systeme as S
    if OS: S.detacher(["xiii-gustave", "tache", i])
    else: threading.Thread(target=P.main, args=(i,), daemon=True).start()
def _jouer(P, q, _v, _k):
    if not P.trouver_id(q): raise Pas("Cette tâche n'existe plus.")
    jouer(q); return "Lancée. Le résultat arrive en notification."
def _activer(LI, _q, _v, _k):
    from . import systeme as S
    def faire(e):
        fin = time.time() + 900; vu = ""
        while time.time() < fin:
            r = LI.activer(S.admin)
            if r[0] == "pret": return "C'est prêt. Ajoute ton téléphone."
            if r[1] and r[1] != vu: vu = r[1]; e["url"] = vu; _ouvrir(vu)
            e["dit"] = "Connecte-toi dans la page qui s'est ouverte." if r[0] == "compte" else "Sur la page qui s'est ouverte, accepte « HTTPS » et « Serve »."
            time.sleep(4)
        raise Pas("La connexion n'a pas abouti. Appuie encore sur Activer.")
    lancer("liaison", faire, "Activation en cours. Ton mot de passe peut être demandé."); return ""
def _lier(OR, _q, _v, K): return "%s est lié." % OR.lier(K.get("hote", ""), K.get("code", ""))
def _inviter(IN, _q, _v, K):
    from . import distance as D, liaison as LI
    i = IN.preparer(K.get("nom", ""), K.get("projet", "") or os.path.basename(K.get("dossier", "").rstrip("/")), [os.path.expanduser(K.get("dossier", "").strip())], K.get("role", "lire"), int(K.get("jours") or 30)); c = D.nouveau_code(invite=i); _attend.update(genre="appareil", avant={x["id"] for x in D.appareils()})
    return {"page": {"id": "distance/code", "retour": "distance", "titre": "Inviter %s" % i["qui"], "guette": True, "L": [code(c, "1. Sur le site de Tailscale, menu « Machines », ouvre « … » à côté de ce PC, choisis « Share » et envoie le lien à %s.\n2. %s crée son compte Tailscale gratuit, accepte le lien et installe Tailscale.\n3. Dis-lui d'ouvrir %s et de taper ce code. Il sert une fois, pendant dix minutes.\n\nCe partage ouvre ce PC, pas tes autres appareils." % (i["qui"], i["qui"], LI.etape()[1])),
                                                                                                                                       ligne("Le site de Tailscale", "", {"g": "lien", "nom": "Ouvrir", "url": "https://login.tailscale.com/admin/machines"})]}}
def _poste(PO, _q, v, _k): lancer("poste", lambda _e: (_ for _ in ()).throw(Pas(r)) if (r := PO.regler(bool(v))) else "GUSTAVE reste en marche, capot fermé et session fermée." if v else "Ce PC se met de nouveau en veille.", "Ton mot de passe est demandé."); return ""
def _cle_api(IC, k, _v, K):
    if k not in CLES: raise Pas("Fournisseur inconnu")
    r = IC.reglages(); c = K.get("cle", "").strip()
    if c and not re.fullmatch(r"[\w.-]{16,400}", c): raise Pas("Cette clé n'a pas la bonne forme.")
    if c: r["cles"][k] = c
    r["modeles"][k] = K.get("modele", "").strip()[:80]; IC.sauver(r); return "Enregistré."
def _tester_cle(IC, k, _v, _k):
    if k not in CLES: raise Pas("Fournisseur inconnu")
    lancer("cle-" + k, lambda _e: "%s répond : %s" % (IC.NOMS[k], IC.demander(k, "Réponds en un mot.", "Dis « prêt ».").strip()[:60]), "Question posée à %s." % IC.NOMS[k]); return ""
def _effacer_cle(IC, k, _v, _k): r = IC.reglages(); r["cles"].pop(k, None); IC.sauver(r); return "Clé effacée."
def _openjarvis(IC, _q, _v, K):
    u = K.get("url", "").strip()
    if not re.fullmatch(r"https?://[\w.:/\[\]-]{3,200}", u): raise Pas("Cette adresse n'est pas bonne.")
    IC.sauver(dict(IC.reglages(), openjarvis_url=u)); return "Enregistré."
def _atelier(IC, _q, v, _k):
    if v not in IC.NOMS: raise Pas("Assistant inconnu")
    IC.sauver(dict(IC.reglages(), fournisseur=v)); return ""
def _parmi(v, L):
    if v not in L: raise Pas("Réglage inconnu")
    return v
def _arreter(A, *_a):
    from . import distance as D
    A.arreter_tout(); D.arreter_fils(); _noter("Tout arrêter"); return "Tout est arrêté."

def _relier(CO, _q, _v, K): CO.relier(K.get("adresse", ""), K.get("google") == "oui"); return "C'est branché. Tes conversations partent, chiffrées."
def _adopter(CO, _q, _v, K): CO.adopter(K.get("lien", "")); return "C'est branché. Tes conversations et tes réglages arrivent dans la minute."
def _telephone(CO, _q, _v, K): return {"vers": "commun/telephone/" + CO.ajouter_telephone(K.get("nom", ""))}
def _maintenant(CO, *_a):
    from . import partout
    n = CO.synchroniser(); partout.passer(); return "À jour. %s" % ("%d conversation%s reçue%s." % (n, "s" * (n > 1), "s" * (n > 1)) if n else "Rien de neuf ailleurs.")
def _conversations(CO, _q, v, _k): CO.noter(conversations=bool(v), rev=0); return ""
def _palier(MO, q, *_a):
    MO.choisir("discuter", q); return "« %s » arrive. L'actuel répond en attendant." % MO.nommer(q)
GESTES = {("modele", "mesurer"): _mod("puissance", lambda P, *_a: P.lancer() or {"vers": "modele/puissance"}), ("modele", "palier"): _mod("moteurs", _palier), ("modele", "proposition"): _mod("puissance", lambda P, _q, v, _k: P.repondre(bool(v)) or ""), ("modele", "relancer"): _relancer, ("modele", "essayer"): _essayer, ("modele", "local"): lambda *_a: _cerveau(""), ("modele", "cerveau"): _cerveau, ("pc", "moteur"): lambda *_a: lancer("moteur", lambda _e: (G.installer_moteur(), G.regler(relance=time.time()), "Moteur à jour, GUSTAVE redémarre.")[2], "Téléchargement du moteur.") or "",
          ("memoire", "apprendre"): lambda _q, v, _k: G.regler(apprendre=bool(v), refus_apprendre=0) or "", ("memoire", "memoire"): lambda _q, v, _k: G.regler(memoire=bool(v)) or "", ("memoire", "oublier"): _oublier, ("memoire", "oublier-tout"): _mod("souvenirs", lambda M, *_a: M.vider() or "GUSTAVE a tout oublié."), ("memoire", "fichier-memoire"): _mod("souvenirs", lambda M, *_a: _ouvrir(M.fichier()) or ""),
          ("internet", "web"): lambda _q, v, _k: G.regler(web=_parmi(v, ("auto", "demande", "non"))) or "",
          ("droits", "lecture"): lambda _q, v, _k: G.regler(lecture_seule=bool(v)) or "", ("droits", "interdire"): _mod("registre", _interdire), ("droits", "permettre"): _mod("registre", lambda J, q, *_a: J.permettre(q) or ""), ("droits", "defaire"): _mod("registre", _defaire), ("droits", "vider-journal"): _mod("registre", lambda J, *_a: J.vider() or "Journal effacé."),
          ("programmes", "programmer"): _mod("programmes", _programmer), ("programmes", "jouer"): _mod("programmes", _jouer), ("programmes", "deprogrammer"): _mod("programmes", lambda P, q, *_a: P.retirer(q) or "Retirée."), ("programmes", "pause"): _mod("programmes", lambda P, q, v, _k: P.activer(q, bool(v)) or ""),
          ("", "arreter"): _mod("accords", _arreter), ("", "reprendre"): _mod("accords", lambda A, *_a: (A.reprendre(), _noter("Reprise"))[0] or "C'est reparti."),
          ("distance", "activer"): _mod("liaison", _activer), ("distance", "couper"): _mod("liaison", lambda LI, *_a: LI.couper() or "Accès à distance coupé."), ("distance", "fin-absence"): _mod("accords", lambda A, *_a: A.finir_absence() or ""), ("", "oter-appareil"): _mod("distance", lambda D, q, *_a: D.retirer(q) or "Retiré."),
          ("distance", "lier"): _mod("ordis", _lier), ("distance", "delier"): _mod("ordis", lambda OR, q, *_a: OR.retirer(q) or "Retiré."), ("distance", "reveiller"): _mod("ordis", lambda OR, q, *_a: OR.reveiller(q) or "Réveil envoyé. Il lui faut une à deux minutes, s'il est branché par câble."),
          ("distance", "drive"): lambda q, _v, _k: G.regler(drive=q) or "Le dossier GUSTAVE arrive dans ton Drive.", ("distance", "drive-non"): lambda *_a: G.regler(drive="") or "", ("distance", "compte-google"): _mod("systeme", lambda S, *_a: S.detacher(["gnome-online-accounts-gtk"]) and "" or ""),
          ("distance", "ecran"): _mod("ecran", lambda E, _q, v, _k: G.regler(ecran_distance=_parmi(v, E.MODES)) or ""), ("distance", "inviter"): _mod("invites", _inviter), ("distance", "oter-invite"): _mod("invites", lambda IN, q, *_a: IN.retirer(q) or "Retirée."),
          ("commun", "script"): _mod("commun", lambda CO, *_a: {"copier": CO.script(CO.preparer()), "dit": "Script copié. Colle-le dans Apps Script.", "vers": "commun/creer"}), ("commun", "relier"): _mod("commun", _relier), ("commun", "adopter"): _mod("commun", _adopter), ("commun", "telephone"): _mod("commun", _telephone),
          ("commun", "lien-telephone"): _mod("commun", lambda CO, q, *_a: {"copier": CO.lien_telephone(q), "dit": "Lien copié.", "vers": "commun/telephone/" + q}), ("commun", "accepter"): _mod("commun", lambda CO, q, *_a: CO.accepter(q) or "Il peut maintenant parler à ce PC."), ("commun", "oter-telephone"): _mod("commun", lambda CO, q, *_a: CO.retirer_telephone(q) or "Retiré."),
          ("commun", "maintenant"): _mod("commun", _maintenant), ("commun", "conversations"): _mod("commun", _conversations), ("commun", "partout"): _mod("partout", lambda P, _q, v, _k: P.regler(actif=bool(v)) or ""), ("commun", "lien"): _mod("commun", lambda CO, *_a: {"copier": CO.lien(), "dit": "Ligne copiée. Colle-la sur l'autre PC, puis efface-la de ton presse-papiers."}),
          ("commun", "chez-google"): _mod("commun", lambda CO, _q, v, _k: CO.garder_cle(bool(v)) or ""), ("commun", "couper"): _mod("commun", lambda CO, *_a: CO.couper() or "Ce PC a quitté le relais."),
          ("gustav0", "perso"): _mod("distance", lambda D, q, v, _k: D.changer(q, perso=bool(v)) or ""), ("logiciels", "oter-site"): _mod("pont", lambda PT, q, *_a: PT.retirer(q) or "Retiré."), ("logiciels", "cle"): lambda *_a: {"copier": G.cle(), "dit": "Clé copiée."},
          ("logiciels", "cle-api"): _mod("ia_code", _cle_api), ("logiciels", "tester-cle"): _mod("ia_code", _tester_cle), ("logiciels", "effacer-cle"): _mod("ia_code", _effacer_cle), ("logiciels", "openjarvis"): _mod("ia_code", _openjarvis), ("logiciels", "atelier"): _mod("ia_code", _atelier), ("pc", "poste"): _mod("poste", _poste)}
