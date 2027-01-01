# OS XIII — chercher par action : « vérifier une carte », « envoyer un rush », « pc lent » ouvrent directement le bon outil.
# Sert au menu Démarrer et à Alt + Espace. Les outils rangés dans un espace ou un ensemble (donc absents du menu) sont trouvés aussi,
# par leur nom actuel ou l'ancien, et s'ouvrent au bon endroit.
# Application développée par Matthieu Lamotte.
import os, re
from gi.repository import Gio
from . import apps, systeme as S
from .ui import sans_accents

E = lambda cle, onglet: ["xiii-ensemble", cle, "--onglet", onglet]
P = lambda page: ["xiii-parametres", "--page", page]
# (ce qu'on veut faire, icône, commande, autres mots)
ACTIONS = [
    ("Copier une carte ou un disque de rushes", "hard-drive-download", ["xiii-ctl", "mode-backup"], "decharger dechargement backup dit memoire sd cfexpress sauvegarder rush"),
    ("Vérifier une copie de rushes", "shield-check", ["xiii-somme"], "carte controle somme checksum mhl identique"),
    ("Renommer des rushes en lot", "pencil-line", ["xiii-renommer"], "fichiers renommage nom timecode serie"),
    ("Préparer le tournage", "clapperboard", ["xiii-pret"], "pret a tourner verifier avant check liste checklist materiel"),
    ("Envoyer un rush ou un gros fichier par lien", "send", E("envoyer", "xiii-transferts"), "wetransfer gofile partager transfert client video lourd"),
    ("Envoyer un fichier au téléphone ou au PC d'à côté", "send", E("envoyer", "xiii-envoi"), "airdrop localsend proximite iphone android wifi recevoir"),
    ("Copier du texte entre le téléphone et le PC", "clipboard-copy", E("envoyer", "xiii-presse-telephone"), "presse papiers coller qr"),
    ("Afficher mon écran sur un autre appareil", "cast", E("ecrans", "xiii-diffuser"), "diffuser partager projeter tele chromecast miracast"),
    ("Afficher ici l'écran d'un iPhone, iPad ou Mac", "monitor", E("ecrans", "xiii-recevoir"), "airplay recevoir"),
    ("Utiliser une tablette comme second écran", "tablet", E("ecrans", "xiii-tablette"), "ipad deuxieme moniteur etendre usb cable android"),
    ("Prendre la main sur ce PC depuis un autre appareil", "screen-share", ["xiii-parametres", "--page", "mainadistance"], "controler pc distance tailscale vnc telephone bureau"),
    ("Voir si un lecteur ou un disque tourne trop lentement", "plug", E("sante", "xiii-branchements"), "plugged usb vitesse lent branchement cable carte"),
    ("Voir et commander le téléphone Android", "smartphone", E("ecrans", "xiii-miroir"), "miroir scrcpy ecran"),
    ("Aider quelqu'un à distance", "headset", ["xiii-assistance"], "assistance prendre la main depannage support"),
    ("Convertir une vidéo, un son ou une image", "arrow-left-right", ["xiii-convertir"], "format mp4 mp3 prores jpeg compresser proxy"),
    ("Enregistrer l'écran", "video", ["xiii-enregistreur"], "filmer capture video webcam tuto"),
    ("Faire une capture d'écran", "camera", ["xiii-outil-capture"], "screenshot photo impression copie"),
    ("Transcrire ou résumer une interview", "text-quote", ["xiii-synthese"], "sous titres texte parole audio reunion"),
    ("Séparer la voix et la musique", "audio-lines", ["xiii-separer"], "demucs stems karaoke isoler"),
    ("Mesurer le niveau sonore d'un mixage", "gauge", ["xiii-mesure-audio"], "lufs r128 loudness decibel web youtube"),
    ("Agrandir une image sans la dégrader", "maximize", ["xiii-agrandir"], "upscale ia qualite resolution"),
    ("Faire une facture ou un devis", "receipt", ["xiii-facturo"], "facturer client deviso acompte"),
    ("Voir mes encaissements, mes retards et ce qui m'attend", "chart-column", ["xiii-studio", "--page", "activite"], "activite chiffre affaires clients relance founder tableau de bord"),
    ("Faire une feuille de service", "file-text", ["xiii-suite", "callsheeto"], "call sheet equipe convocation horaires"),
    ("Mettre un minuteur ou une alarme", "timer", ["xiii-horloge"], "reveil chrono compte a rebours"),
    ("Numériser un document", "scan-line", ["xiii-scanner"], "scanner papier pdf"),
    ("Installer un logiciel", "package", E("logiciels", "xiii-logiciels"), "telecharger appli application store catalogue"),
    ("Installer un logiciel Windows (.exe)", "app-window", E("windows", "xiii-windows"), "wine setup msi"),
    ("Désinstaller une application", "trash-2", P("apps"), "supprimer enlever retirer logiciel"),
    ("Mon PC est lent", "heart-pulse", E("sante", "xiii-sante"), "ralenti rame sante accelerer performance"),
    ("Voir ce qui ralentit ou bloque", "activity", ["xiii-taches"], "plante fige processus fermer forcer quitter memoire processeur"),
    ("Pas de son", "volume-x", ["xiii-reparer-son"], "muet audio haut parleur micro reparer marche plus"),
    ("Installer les pilotes manquants", "cpu", E("sante", "xiii-pilotes"), "driver carte graphique nvidia wifi firmware"),
    ("Tester la webcam", "webcam", E("sante", "xiii-webcam"), "camera image"),
    ("Signaler un problème (rapport de diagnostic)", "file-text", E("sante", "xiii-diagnostic"), "bug panne erreur aide journal"),
    ("Libérer de la place sur le disque", "hard-drive", P("stockage"), "espace plein nettoyer cache"),
    ("Sauvegarder mon PC", "archive", ["xiii-sauvegarde"], "sauvegarde restaurer nas cloud disque documents"),
    ("Retrouver une ancienne version d'un fichier", "history", ["xiii-versions"], "restaurer recuperer ecrase supprime perdu"),
    ("Récupérer les fichiers d'un ancien PC", "folder-input", ["xiii-recuperer"], "windows mac migration transferer"),
    ("Se connecter au Wi-Fi", "wifi", P("wifi"), "internet reseau connexion mot de passe"),
    ("Partager le Wi-Fi par QR code", "qr-code", ["xiii-qrwifi"], "invite mot de passe"),
    ("Tester la vitesse d'Internet", "gauge", ["xiii-debit"], "debit connexion lente speedtest"),
    ("Trouver un appareil sur le réseau", "network", ["xiii-scanip"], "adresse ip scanner camera imprimante"),
    ("Partager ma connexion Internet", "radio-tower", P("partage"), "point d'acces hotspot"),
    ("Changer le fond d'écran", "image", P("fond"), "arriere plan wallpaper image bureau"),
    ("Passer en sombre ou en clair", "moon", P("theme"), "theme nuit jour couleur"),
    ("Changer l'animation de démarrage", "sparkles", P("demarrage"), "boot ascii fleur"),
    ("Voir tous les raccourcis clavier", "keyboard", P("raccourcis"), "touches aide combinaison"),
    ("Mettre à jour OS XIII", "refresh-cw", P("maj"), "mise a jour version update"),
    ("Programmer une carte Arduino, ESP32 ou Kode Dot", "cpu", ["xiii-ctl", "mode-creation"], "code atelier raspberry pi microcontroleur televerser"),
]
VIDES = set("un une le la les l des de du d mon ma mes au aux a et ou en sur dans pour par avec je veux faire comment ce cette qui que".split())

def mots(t): return [m for m in re.split(r"[^a-z0-9]+", sans_accents(t).lower().replace("wi-fi", "wifi")) if m]

_INDEX = {}
def index():
    """(titre, sous-titre, icône Lucide, icône d'appli, lancer, mots du titre, autres mots) ; refait quand une appli est installée."""
    cle = len(Gio.AppInfo.get_all())
    if _INDEX.get("cle") == cle: return _INDEX["L"]
    L = [(t, "Action", ic, None, lambda c=c: S.detacher(c), mots(t), mots(m)) for t, ic, c, m in ACTIONS]
    visibles = {a.get_id() for a in apps.toutes()}
    for a in Gio.AppInfo.get_all():                              # outils rangés : ils ne sont pas dans le menu, mais ils existent
        i = a.get_id() or ""
        if not i.startswith("xiii-") or i in visibles or i not in apps.CACHES or a.get_nodisplay(): continue
        L.append((a.get_display_name(), a.get_description() or "Outil", None, a.get_icon(), lambda a=a: apps.lancer(a), mots(a.get_display_name()), mots((a.get_description() or "") + " " + " ".join(a.get_keywords() or []))))
    _INDEX.update(cle=cle, L=L); return L

def proche(q, m):
    """« envoie » trouve « envoyer », « cartes » trouve « carte » : même début, à une terminaison près."""
    return m.startswith(q) or (len(q) > 4 and len(m) > 3 and os.path.commonprefix([q, m]) and len(os.path.commonprefix([q, m])) >= max(4, len(q) - 3))

def chercher(texte, n=4):
    """Les meilleurs résultats : [(titre, sous-titre, icône Lucide, icône d'appli, lancer)]."""
    Q = [m for m in mots(texte) if m not in VIDES] or mots(texte)
    if not Q or len("".join(Q)) < 2: return []
    R = []
    for x in index():
        note = 0
        for q in Q:
            p = 3 if any(m.startswith(q) for m in x[5]) else 2 if any(proche(q, m) for m in x[5]) else 1.5 if any(m.startswith(q) for m in x[6]) else 1 if any(proche(q, m) for m in x[6]) else 0
            if not p: note = 0; break
            note += p
        if note: R.append((-note - (.5 if x[5] and x[5][0].startswith(Q[0]) else 0), len(x[5]), x))
    R.sort(key=lambda r: r[:2]); vus, S_ = set(), []
    for _a, _b, x in R:
        if x[0] not in vus: vus.add(x[0]); S_.append(x[:5])
    return S_[:n]
