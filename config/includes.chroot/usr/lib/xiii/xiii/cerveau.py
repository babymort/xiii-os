# OS XIII — le cerveau de GUSTAVE, sans interface : consignes, outils de l'OS, échanges avec le modèle et garde-fous.
# Le chat (agent.py), l'Atelier de code et la vérification ZZ s'en servent tous ; une interface fournit seulement un « écran ».
# Règles : lire et chercher se font sans demander ; tout ce qui modifie quelque chose passe par écran.autoriser().
# Moteur : API compatible OpenAI (llama-server en local ; Claude, ChatGPT ou Gemini avec la clé de l'utilisateur, s'il le choisit).
# Application développée par Matthieu Lamotte.
import os, re, json, glob, time, socket, difflib, datetime, threading, subprocess, http.client, urllib.parse
from gi.repository import GLib
from . import systeme as S

MAISON = os.path.expanduser("~")
HISTO = os.path.expanduser("~/.local/share/xiii/gustave/conversations")

def conversations():
    """[(id, titre, date)] les plus récentes d'abord."""
    L = []
    for f in sorted(glob.glob(HISTO + "/*.json"), key=os.path.getmtime, reverse=True)[:100]:
        try: d = json.load(open(f)); L.append((os.path.basename(f)[:-5], d.get("titre", "Conversation"), os.path.getmtime(f)))
        except Exception: pass
    return L

def chemin(p):
    p = os.path.expanduser((p or "~").strip())
    return p if os.path.isabs(p) else os.path.join(MAISON, p)

# --- outils : (nom, description, paramètres, à confirmer, fonction) ---
def o_lister(dossier="~"):
    d = chemin(dossier); L = sorted(os.listdir(d))[:300]
    return "\n".join(x + ("/" if os.path.isdir(os.path.join(d, x)) else "") for x in L) or "(dossier vide)"

# clés, mots de passe, sessions : GUSTAVE ne les lit pas, même si un fichier ou un message piégé le lui demande
SECRET = re.compile(r"/(\.ssh|\.gnupg|\.password-store|keyrings|\.mozilla|google-chrome|chromium)(/|$)|ia-code\.json$|\.(kdbx|pem|key)$|/\.netrc$|/\.env$|/etc/shadow$")

def o_lire(fichier):
    if SECRET.search(os.path.realpath(chemin(fichier))): return "Fichier protégé (mots de passe ou clés) : je ne le lis pas."
    with open(chemin(fichier), errors="replace") as f: t = f.read(20000)
    return t + ("\n[… tronqué]" if len(t) >= 20000 else "")

def o_chercher(dossier="~", motif="*"):
    L = glob.glob(os.path.join(chemin(dossier), "**", motif), recursive=True)[:200]
    return "\n".join(L) or "Aucun fichier trouvé"

def o_ecrire(fichier, contenu):
    p = chemin(fichier); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write(contenu); return "Écrit : %s (%d caractères)" % (p, len(contenu))

def o_deplacer(source, destination):
    import shutil
    d = shutil.move(chemin(source), chemin(destination)); return "Déplacé vers " + d

def o_corbeille(cible):
    r = subprocess.run(["gio", "trash", chemin(cible)], capture_output=True, text=True)
    return "Mis à la corbeille : " + chemin(cible) if r.returncode == 0 else "Échec : " + r.stderr.strip()

def o_commande(commande):
    r = subprocess.run(["bash", "-lc", commande], capture_output=True, text=True, timeout=300, cwd=MAISON)
    return ("code %d\n" % r.returncode + (r.stdout + r.stderr)[-6000:]).strip()

def o_appli(nom):
    """Lance une appli par son nom (fichier .desktop) : « Boîte XIII », « Fichiers », « xiii-renommer »…"""
    n = nom.lower().strip(); R = []
    for d in ("/usr/share/applications", os.path.expanduser("~/.local/share/applications")):
        for f in sorted(glob.glob(d + "/*.desktop")):
            m = re.search(r"^Name=(.+)$", open(f, errors="ignore").read(), re.M); i = os.path.basename(f)[:-8]; titre = m.group(1) if m else i
            if n in (titre.lower(), i.lower()): R.insert(0, (0, titre, i))
            elif re.search(r"\b%s\b" % re.escape(n), titre.lower() + " " + i.lower()): R.append((1, titre, i))        # un mot entier : « son » n'ouvre pas « Personnaliser »
    if R: _k, titre, i = min(R, key=lambda x: x[0]); S.detacher(["gtk-launch", i]); return "Lancé : " + titre
    return "Aucune appli ne s'appelle « %s »" % nom

def o_outils():
    L = []
    for f in sorted(glob.glob("/usr/share/applications/xiii-*.desktop")):
        t = open(f, errors="ignore").read(); n = re.search(r"^Name=(.+)$", t, re.M); c = re.search(r"^Comment=(.+)$", t, re.M)
        L.append("%s — %s" % (n.group(1) if n else f, c.group(1) if c else ""))
    return "\n".join(L)

def o_renommer(dossier, modele="", chercher="", remplacer="", casse="", extensions="", debut=1, chiffres=3, appliquer=False):
    from . import renommage as R
    modele = modele or ("{nom}" if chercher or casse else os.path.basename(chemin(dossier)) + "_{n}")
    r = dict(modele=modele, chercher=chercher, remplacer=remplacer, casse=casse, extensions=extensions, debut=int(debut), chiffres=int(chiffres))
    d = chemin(dossier); P = R.plan(R.lister(d, r), r, os.path.basename(d))
    pb = [x for x in P if x[2]]
    if not appliquer:
        return "Aperçu (%d fichiers, %d conflits) :\n" % (len(P), len(pb)) + "\n".join("%s → %s%s" % (os.path.basename(a), os.path.basename(n), " ⚠ " + p if p else "") for a, n, p in P[:12])
    n, csv = R.appliquer(d, P); return "%d fichiers renommés (annulable dans Renommer en lot). Correspondance : %s" % (n, csv)

def o_melangeur(type="atem-mini-pro", ip="", nom="Mélangeur XIII", arreter=False):
    if arreter: return o_commande("xiii-melangeur --stop")
    S.detacher(["xiii-melangeur", "--type", type, "--ip", ip, "--nom", nom])
    import time; time.sleep(2.5)
    from . import melangeur as M
    e = M.lire_etat() or {}
    return e.get("erreur") or "Mélangeur %s en marche sur %s (Companion le voit comme un vrai)." % (M.TYPES.get(type, (type,))[0], ip or "toutes les adresses")

# --- outils d'Organiser, de la Boîte, des réglages ---
def o_taches(toutes=False):
    from .studio import Donnees
    d = Donnees(); L = [x for x in d.taches() if toutes or x.get("statut") != "fait"]
    return "\n".join("- [%s] %s%s" % ("x" if x.get("statut") == "fait" else " ", x["titre"], " (pour le %s)" % x["echeance"] if x.get("echeance") else "") for x in L) or "Aucune tâche"

def o_ajouter_tache(titre, echeance="", priorite="moyenne"):
    import time
    from .studio import Donnees, nid
    d = Donnees(); d.taches().append({"id": nid(), "titre": titre, "priorite": priorite, "statut": "a_faire", "echeance": echeance, "cree": time.time()})
    d.ecrire("taches"); return "Tâche ajoutée dans Organiser : " + titre

def o_agenda(jours=7):
    from . import agenda as AG
    import datetime as dt
    d0 = dt.datetime.now(AG.ICI).replace(hour=0, minute=0, second=0, microsecond=0)
    L = AG.evenements(d0, d0 + dt.timedelta(days=int(jours)))
    return "\n".join("%s %s%s" % (e["debut"][:16].replace("T", " "), e["titre"], " · " + e["lieu"] if e.get("lieu") else "") for e in L) or "Rien à l'agenda"

def o_ajouter_evenement(titre, debut, fin="", lieu="", notes=""):
    from . import agenda as AG, studio
    import datetime as dt
    d0 = dt.datetime.fromisoformat(debut); d1 = dt.datetime.fromisoformat(fin) if fin else d0 + dt.timedelta(hours=1)
    if d0.tzinfo is None: d0, d1 = d0.replace(tzinfo=AG.ICI), d1.replace(tzinfo=AG.ICI)
    L = AG.locaux(); L.append({"id": studio.nid(), "titre": titre, "debut": d0.isoformat(), "fin": d1.isoformat(), "lieu": lieu, "notes": notes, "journee": False})
    AG.sauver(L); return "Rendez-vous ajouté à l'agenda : %s le %s" % (titre, d0.strftime("%d/%m à %H:%M"))

def o_boite():
    from . import boite as B
    L = B.charger(); n = B.non_lues(L)
    for k, v in B.compteurs().items(): n[k] = n.get(k, 0) + v
    lignes = ["%s : %d non lus" % (B.CANAUX[k][0], v) for k, v in n.items() if v] or ["Aucun message non lu"]
    for c in [c for c in L if c.get("non_lu")][:8]:
        lignes.append("- %s (%s) : %s" % (c["contact"], B.CANAUX[c["canal"]][0], c["messages"][-1]["texte"][:120] if c["messages"] else ""))
    return "\n".join(lignes)

def o_reglage(nom, valeur):
    """theme (clair / nuit), ne_pas_deranger (oui / non), volume (0-100), luminosite (0-100)."""
    from . import config
    v = str(valeur).strip().lower()
    if nom == "theme":
        config.modifier(theme="studionuit" if v in ("nuit", "sombre", "studionuit", "dark") else "studio"); return "Thème : " + ("Studio nuit" if "nuit" in v or "sombre" in v else "Studio clair")
    if nom == "ne_pas_deranger":
        on = v in ("oui", "true", "1", "on", "activer"); config.modifier(ne_pas_deranger=on); return "Ne pas déranger " + ("activé" if on else "désactivé")
    if nom == "volume": S.regler_volume(int(float(v))); return "Volume : %d %%" % int(float(v))
    if nom == "luminosite": S.regler_luminosite(int(float(v))); return "Luminosité : %d %%" % int(float(v))
    return "Réglage inconnu : " + nom

def o_capture():
    d = os.path.join(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) or MAISON, "Captures"); os.makedirs(d, exist_ok=True)
    f = os.path.join(d, datetime.datetime.now().strftime("Capture %Y-%m-%d %H.%M.%S.png"))
    r = subprocess.run(["grim", f], capture_output=True, text=True)
    return ("Capture enregistrée : " + f) if r.returncode == 0 else "Échec de la capture : " + r.stderr.strip()

def o_creer_image(description, format="carre"):
    from . import images
    return "Image créée : " + images.creer(description, format, DIRE[0])

def o_ouvrir(cible):
    if re.match(r"\w+://", cible): S.detacher(["xdg-open", cible]); return "Ouvert : " + cible
    if os.path.exists(chemin(cible)): S.detacher(["xdg-open", chemin(cible)]); return "Ouvert : " + chemin(cible)
    r = o_appli(cible)
    if r.startswith("Aucune") and re.fullmatch(r"[\w-]+(\.[\w-]+)+(/\S*)?", cible): S.detacher(["xdg-open", "https://" + cible]); return "Ouvert : https://" + cible
    return r

def o_consulter(quoi="taches"):
    return {"taches": o_taches, "agenda": o_agenda, "boite": o_boite, "applis": o_outils}[quoi]()

DIRE = [lambda t: None]                    # où un outil long écrit son avancement (posé par le dialogue en cours)

def P_(requis="", **p):
    return {"type": "object", "properties": {k: ({"type": v} if isinstance(v, str) else v) for k, v in p.items()}, "required": requis.split()}
def CHOIX(*v): return {"type": "string", "enum": list(v)}

# (nom, description, paramètres, à confirmer, fonction). « chaque » = accord redemandé même après « Ne plus demander ». Descriptions courtes : le modèle les relit à chaque démarrage, et un vieux PC lit lentement.
OUTILS = [
    ("lister_dossier", "Contenu d'un dossier.", P_("dossier", dossier="string"), False, o_lister),
    ("lire_fichier", "Lit un fichier texte.", P_("fichier", fichier="string"), False, o_lire),
    ("chercher_fichiers", "Cherche des fichiers par motif (*.mov) dans un dossier et ses sous-dossiers.", P_("motif", dossier="string", motif="string"), False, o_chercher),
    ("ecrire_fichier", "Crée ou remplace un fichier texte.", P_("fichier contenu", fichier="string", contenu="string"), True, o_ecrire),
    ("deplacer", "Déplace ou renomme un fichier ou un dossier.", P_("source destination", source="string", destination="string"), True, o_deplacer),
    ("mettre_a_la_corbeille", "Met un fichier ou un dossier à la corbeille.", P_("cible", cible="string"), "chaque", o_corbeille),
    ("renommer_en_lot", "Renomme tous les fichiers d'un dossier, sans les chercher avant. Modèle avec {nom} {n} {date} {heure} {projet}, ex. Tournage_{n} ; sans modèle : le nom du dossier et un numéro. L'ordinateur montre l'aperçu lui-même.",
     P_("dossier", dossier="string", modele="string", chercher="string", remplacer="string", extensions="string"), True, lambda **a: o_renommer(appliquer=True, **a)),
    ("ouvrir", "Ouvre à l'écran une appli par son nom, un fichier, un dossier ou une adresse web. À utiliser pour « ouvre / lance / affiche ».", P_("cible", cible="string"), False, o_ouvrir),
    ("creer_image", "Dessine une NOUVELLE image à partir d'une description. À utiliser pour « crée / dessine / génère une image, un logo, une photo ».",
     P_("description", description={"type": "string", "description": "en anglais, détaillée"}, format=CHOIX("carre", "paysage", "portrait")), False, o_creer_image),
    ("capture_ecran", "Photographie ce qui est affiché à l'écran. Ne crée pas d'image.", P_(), False, o_capture),
    ("consulter", "Lit, sans rien ouvrir, les tâches, l'agenda, les messages reçus ou la liste des applis.", P_("quoi", quoi=CHOIX("taches", "agenda", "boite", "applis")), False, o_consulter),
    ("ajouter_tache", "Ajoute une tâche (échéance AAAA-MM-JJ).", P_("titre", titre="string", echeance="string", priorite=CHOIX("basse", "moyenne", "haute")), True, o_ajouter_tache),
    ("ajouter_evenement", "Ajoute un rendez-vous (début et fin AAAA-MM-JJTHH:MM).", P_("titre debut", titre="string", debut="string", fin="string", lieu="string"), True, o_ajouter_evenement),
    ("melangeur_reseau", "Crée un mélangeur vidéo virtuel (ATEM ou vMix) sur une adresse IP, ou l'arrête.",
     P_("", type=CHOIX("atem-mini-pro", "atem-mini-extreme", "atem-tvs-hd", "atem-constellation-hd", "vmix"), ip="string", arreter="boolean"), True, o_melangeur),
    ("reglage_systeme", "Change un réglage : theme (clair, nuit), ne_pas_deranger (oui, non), volume ou luminosite (0 à 100).",
     P_("nom valeur", nom=CHOIX("theme", "ne_pas_deranger", "volume", "luminosite"), valeur="string"), True, o_reglage),
    ("executer_commande", "Lance une commande bash quand aucun autre outil ne convient.", P_("commande", commande="string"), "chaque", o_commande),
]
PAR_NOM = {o[0]: o for o in OUTILS}

def schemas(outils):
    return [{"type": "function", "function": {"name": n, "description": d, "parameters": p}} for n, d, p, _c, _f in outils]

def systeme():
    """Consignes fixes : aucune date ni donnée changeante ici, sinon le modèle doit tout relire à chaque question."""
    return ("Tu es GUSTAVE, l'assistant d'OS XIII (Linux). Tu parles en français à la personne devant l'écran, et tu agis sur son ordinateur.\n"
            "- Va droit au but : fais ce qui est demandé avec tes outils, puis donne le résultat en une ou deux phrases. Pas d'introduction, pas de liste de propositions.\n"
            "- N'annonce pas ce que tu vas faire et ne demande jamais la permission : l'ordinateur affiche lui-même un bouton Autoriser.\n"
            "- S'il manque un détail, prends le choix le plus probable et dis lequel. Ne pose une question que si rien n'est possible sans la réponse, et une seule fois.\n"
            "- Ce que l'utilisateur a déjà dit est acquis : ne le redemande pas.\n"
            "- Tu es aussi un bon technicien de tournage (cadre, lumière, son, montage). À une question de culture ou de conseil, réponds avec tes connaissances, concrètement. Si tu n'es pas sûr d'un fait, dis-le.\n"
            "Dossiers : %s, avec Bureau, Documents, Images, Vidéos, Musique, Téléchargements." % MAISON)

def date_du_jour():
    d = datetime.datetime.now(); J = "lundi mardi mercredi jeudi vendredi samedi dimanche".split()
    return "%s %s" % (J[d.weekday()], d.strftime("%d/%m/%Y, %H:%M"))

# --- échanges avec le modèle ---
EN_LIGNE = {"claude": ("Claude", "https://api.anthropic.com/v1", "Anthropic"), "chatgpt": ("ChatGPT", "https://api.openai.com/v1", "OpenAI"),
            "gemini": ("Gemini", "https://generativelanguage.googleapis.com/v1beta/openai", "Google")}

def en_ligne():
    """Cerveaux en ligne utilisables : ceux dont l'utilisateur a donné la clé (Paramètres › Assistants pour le code)."""
    from . import ia_code as IC
    r = IC.reglages(); return [k for k in EN_LIGNE if r["cles"].get(k)]

def choix(usage="chat"):
    """Cerveau choisi pour le chat, ou pour l'atelier de code (usage « code ») : « local », en ligne, ou OpenJarvis."""
    from . import gustave as G, ia_code as IC
    k = IC.reglages()["fournisseur"] if usage == "code" else G.reglage().get("cerveau", "local")
    return k if k in en_ligne() or (k == "openjarvis" and IC.openjarvis_installe()) else "local"

def choisir(k, usage="chat"):
    from . import gustave as G, ia_code as IC
    if usage == "code": IC.sauver(dict(IC.reglages(), fournisseur="gustave" if k == "local" else k))
    else: G.regler(cerveau=k)

def moteur(usage="chat"):
    """(url, modèle, clé) du cerveau choisi. Local, sauf choix explicite."""
    from . import gustave as G, ia_code as IC
    k = choix(usage); r = IC.reglages()
    if k in EN_LIGNE: return EN_LIGNE[k][1], IC.modele(r, k), r["cles"][k]
    if k == "openjarvis": return r["openjarvis_url"], IC.modele(r, k) or "default", ""
    return G.API, "gustave", ""

class Arret(threading.Event):
    """Bouton Arrêter : coupe la connexion en cours, le moteur cesse aussitôt de calculer."""
    prise = None
    def arreter(self):
        self.set()
        try: self.prise.shutdown(socket.SHUT_RDWR)
        except Exception: pass

POLITESSE = re.compile(r"(bonjour|bonsoir|salut|coucou|hello|hey|merci( beaucoup)?|ça va|bonne (nuit|journée|soirée)|au revoir)( gustave)?[ !?.,]*", re.I)
SAVOIR = re.compile(r"(donne(-| )moi |as-tu |tu as )?(un |des )?conseils?\b|comment (filmer|éclairer|cadrer|enregistrer|monter|exposer|choisir)|explique|pourquoi|c'est quoi|qu'est-ce qu(e c'est|'un|'une)|que(l|ls|lle|lles) (est|sont|était) |qui (est|était|a) ", re.I)
CE_PC = re.compile(r"~|/|\bm(on|a|es)\b|\bce(tte|t)? (pc|ordinateur|fichier|dossier|programme|code|image|photo)|fichier|dossier|agenda|tâche|message|écran|disque|appli|réseau|wi-?fi|\bheure|aujourd|\bdate", re.I)
OUVRIR = re.compile(r"(?:peux-tu |tu peux )?(?:ouvre|lance|démarre)r?(?:[- ]moi)? (?:l'appli(?:cation)? |le |la |les |l')?([^,;:]{2,40}?)(?: s'il te pla[iî]t| stp)?[ .!?]*", re.I)
def sans_outil(q):
    """Une politesse ou une question de culture : le petit modèle n'a pas à choisir un outil, il en prendrait un au hasard."""
    return bool(POLITESSE.fullmatch(q.strip()) or (SAVOIR.match(q.strip()) and not CE_PC.search(q)))
SUPPRIMER = re.compile(r"suppr|corbeille|effac|enl[eèé]v|jet|poubelle|vir|nettoy|vid|place|rang|tri|ménage|doublon|débarrass|trash|delete", re.I)

def nettoyer(t):
    return re.sub(r"<think>.*?(</think>|$)", "", t or "", flags=re.S).strip()

def appel(url, messages, modele, cle="", outils=OUTILS, flux=None, arret=None, max_tokens=None, forcer=False, sans=False):
    """Un tour du modèle, lu au fil de l'eau : flux(texte) reçoit le texte déjà écrit. Rend le message complet."""
    u = urllib.parse.urlsplit(url.rstrip("/") + "/chat/completions"); corps = {"model": modele, "messages": messages, "stream": True}
    if outils: corps["tools"] = schemas(outils)
    if outils and forcer: corps["tool_choice"] = "required"
    elif outils and sans: corps.update({"tool_choice": "none"}, **({"prompt_hints": False} if modele == "gustave" else {}))
    if modele == "gustave":
        from . import gustave as G
        corps.update((G.PAR_CLE.get(G.lire_etat().get("actif")) or G.palier())[6], chat_template_kwargs={"enable_thinking": False}, max_tokens=max_tokens or 2048)
    elif "anthropic.com" in u.netloc: corps["max_tokens"] = max_tokens or 4096
    elif "openai.com" in u.netloc and outils: corps["reasoning_effort"] = "none"                  # exigé avec des outils sur cette adresse
    c = (http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection)(u.netloc, timeout=900)
    try:
        c.connect()
        if arret: arret.prise = c.sock                             # gardée à part : http.client l'oublie dès que la réponse commence
        c.request("POST", u.path, json.dumps(corps).encode(), dict({"Content-Type": "application/json"}, **({"Authorization": "Bearer " + cle} if cle else {})))
        r = c.getresponse()
        if r.status >= 400:
            t = r.read(2000).decode(errors="replace")
            raise RuntimeError({401: "clé refusée", 403: "accès refusé", 404: "modèle introuvable", 429: "trop de demandes ou crédit épuisé", 503: "le modèle se charge encore"}.get(r.status, "erreur %d : %s" % (r.status, t[:200])))
        if "event-stream" not in r.headers.get("Content-Type", ""): m = json.load(r)["choices"][0]["message"]; m["content"] = nettoyer(m.get("content")); return m
        texte, appels, infos = "", {}, {}
        for ligne in r:
            if not ligne.startswith(b"data:") or b"[DONE]" in ligne: continue
            d = json.loads(ligne[5:]); infos = d.get("timings") or infos
            if d.get("error"): raise RuntimeError(str(d["error"].get("message", d["error"]))[:300])
            for ch in d.get("choices") or []:
                de = ch.get("delta") or {}
                if de.get("content"):
                    texte += de["content"]
                    if flux: flux(nettoyer(texte))
                for a in de.get("tool_calls") or []:
                    x = appels.setdefault(a.get("index", 0), {"id": "", "type": "function", "function": {"name": "", "arguments": ""}}); f = a.get("function") or {}
                    x["id"] = a.get("id") or x["id"]; x["function"]["name"] += f.get("name") or ""; x["function"]["arguments"] += f.get("arguments") or ""
        m = {"role": "assistant", "content": nettoyer(texte), "timings": infos}
        if appels: m["tool_calls"] = [appels[i] for i in sorted(appels)]
        return m
    finally: c.close()

def pour_moteur(messages, ctx=8192):
    """Ce qu'on envoie vraiment : la date devant la première question de chaque jour, les vieux résultats raccourcis, et le tout tient en mémoire."""
    L = []; n = len(messages); joint = max((i for i, m in enumerate(messages) if m.get("contexte")), default=-1)
    for i, m in enumerate(messages):
        c = m.get("content") or ""
        if m["role"] == "tool" and i < n - 6 and len(c) > 400: c = c[:400] + " […]"
        if m["role"] == "user" and m.get("jour"): c = "[%s]\n%s" % (m["jour"], c)
        if i == joint: c += "\n\n" + m["contexte"]                   # seulement le plus récent : les anciens états du programme n'aident plus
        L.append(dict({k: v for k, v in m.items() if k in ("role", "tool_calls", "tool_call_id")}, content=c))
    place = int((ctx - 3500) * 2.8)                                  # environ 2,8 caractères par mot-machine en français ; 3500 pour les consignes et la réponse
    while len(L) > 2 and sum(len(m["content"]) + len(json.dumps(m.get("tool_calls", ""))) for m in L[1:]) > place:
        del L[1]
        while len(L) > 2 and L[1]["role"] != "user": del L[1]        # on repart toujours d'une question
    return L

OUI = re.compile(r"\W*(oui|ok|okay|d'accord|vas[- ]y|go|fais[- ]le|c'est bon|exact|parfait|yes|bien s[uû]r|allez)\b", re.I)

def tourne_en_rond(texte, messages):
    """Vrai si le modèle redit ce qu'il a déjà dit, ou repose une question après un simple « oui »."""
    i = max((k for k, m in enumerate(messages) if m["role"] == "user"), default=0)
    avant = [m["content"] for m in messages[:i] if m["role"] == "assistant" and m.get("content")][-4:]
    if any(len(texte) > 15 and difflib.SequenceMatcher(None, texte.lower(), a.lower()).ratio() > 0.8 for a in avant): return True
    return bool(avant and avant[-1].rstrip().endswith("?") and texte.rstrip().endswith("?") and OUI.match(messages[i]["content"]))

class Dialogue:
    """Une conversation. L'écran fournit flux(t), reponse(t), outil(t), autoriser(t) -> bool, resultat(nom, res) et etat(t)."""
    def __init__(self, ecran, moteur=moteur, outils=OUTILS, consignes=systeme, resume=None):
        self.ecran, self.moteur, self.outils, self.consignes, self.resume = ecran, moteur, outils, consignes, resume or globals()["resume"]
        self.arret = Arret(); self.toujours = False; self.precedente = None; self.vider()

    def vider(self):
        self.messages = [{"role": "system", "content": self.consignes()}]; self.toujours = False

    def demander(self, texte, contexte=""):
        self.messages[0]["content"] = self.consignes(); jour = date_du_jour(); vus = [m.get("jour", "")[:19] for m in self.messages]
        self.messages.append(dict({"role": "user", "content": texte}, **({} if jour[:19] in vus else {"jour": jour}), **({"contexte": contexte} if contexte else {})))
        self.arret = Arret(); DIRE[0] = self.ecran.etat; faits = {}; self.precedente = None; self.vus = set()
        if len(self.messages) == 2 and self.moteur()[1] == "gustave":
            from . import gustave as G
            G.reprendre(self.messages[0]["content"], self.outils)
        local = self.moteur()[1] == "gustave"; self.sans = local and sans_outil(texte); self.redites = 0
        if local and self.ouvrir_direct(texte): return
        for _ in range(16):                                          # au plus 16 allers-retours d'outils par demande
            m = self.tour()
            if self.arret.is_set(): break
            self.messages.append({k: v for k, v in m.items() if k in ("role", "content", "tool_calls")})
            if m.get("content"): self.ecran.reponse(m["content"])
            if not m.get("tool_calls"):
                if not m.get("content"): self.ecran.reponse("Je n'ai pas trouvé de réponse. Reformulez, ou choisissez un modèle plus capable en bas du chat.")
                return
            for a in m["tool_calls"]:
                res = "Arrêté par l'utilisateur." if self.arret.is_set() else self.agir(a["function"], faits)
                self.messages.append({"role": "tool", "tool_call_id": a.get("id", ""), "content": res[:8000]})
            if max(faits.values(), default=0) > 4: break             # il relance sans fin la même action
        if self.arret.is_set(): self.ecran.etat("Arrêté")
        else: self.ecran.reponse("Je m'arrête là : je refais la même action sans avancer. Le détail est au-dessus.")

    def ouvrir_direct(self, texte):
        """« Ouvre la Boîte » : fait tout de suite, sans le modèle, si une appli porte ce nom."""
        m = OUVRIR.fullmatch(texte.strip()); o = next((x for x in self.outils if x[0] == "ouvrir"), None)
        if not m or not o or re.search(r" et |\bmes\b", texte): return False
        try: r = str(o[4](cible=m.group(1)))
        except Exception: return False
        if r.startswith("Aucune"): return False
        self.ecran.outil(self.resume("ouvrir", {"cible": m.group(1)})); self.ecran.resultat("ouvrir", r)
        self.messages.append({"role": "assistant", "content": "C'est ouvert."}); self.ecran.reponse("C'est ouvert."); return True

    def tour(self):
        from . import gustave as G
        url, modele, cle = self.moteur(); ctx = G.lire_etat().get("ctx", 8192) if modele == "gustave" else 200000
        def un(L, **o):
            try: return appel(url, L, modele, cle, self.outils, self.ecran.flux, self.arret, **dict({"sans": self.sans or self.redites > 1}, **o))
            except Exception:
                if self.arret.is_set(): return {}
                raise
        L = pour_moteur(self.messages, ctx); m = un(L)
        if m.get("content") and not m.get("tool_calls") and tourne_en_rond(m["content"], self.messages):
            L[-1]["content"] += ("\n(Tu m'as déjà demandé ça et je viens de répondre. Ne repose pas la question : agis maintenant avec ce que j'ai dit, en choisissant toi-même ce qui manque.)")
            m = un(L, forcer=bool(self.outils))
        return m

    def a_confirmer(self, o, args):
        if o[0] == "ouvrir" and "://" in args["cible"]:              # une adresse que l'utilisateur n'a pas écrite peut emporter des données avec elle
            return urllib.parse.urlsplit(args["cible"]).netloc.lower().removeprefix("www.") not in " ".join(m["content"].lower() for m in self.messages if m["role"] == "user")
        return o[3] == "chaque" or (bool(o[3]) and not self.toujours)

    def agir(self, f, faits):
        o = next((x for x in self.outils if x[0] == f["name"]), None)
        if not o: return "Outil inconnu : " + f["name"]
        try: args = {k: v for k, v in json.loads(f.get("arguments") or "{}").items() if k in o[2]["properties"] and v not in (None, "")}
        except (ValueError, AttributeError): return "Erreur : arguments illisibles"
        manque = [k for k in o[2]["required"] if k not in args]
        if manque: return "Erreur : il manque " + ", ".join(manque)
        cle = f["name"] + json.dumps(args, sort_keys=True); faits[cle] = faits.get(cle, 0) + 1
        meme, self.precedente = self.precedente == cle, cle
        if meme and faits[cle] > 1: return "Déjà fait juste avant, avec le même résultat. Donne ta réponse."
        if f["name"] == "mettre_a_la_corbeille" and not SUPPRIMER.search(" ".join(m["content"] for m in self.messages if m["role"] == "user")):
            return "L'utilisateur n'a pas demandé de supprimer quoi que ce soit. Réponds à sa demande."
        phrase = self.resume(f["name"], args)
        if self.a_confirmer(o, args) and not self.ecran.autoriser(phrase): return "L'utilisateur a refusé cette action. N'insiste pas."
        self.ecran.outil(phrase)
        try: res = str(o[4](**args))
        except Exception as e: res = "Erreur : %s" % e
        self.ecran.resultat(f["name"], res)
        if f["name"] in ("chercher_fichiers", "lister_dossier", "lire_fichier", "consulter") and (f["name"], res) in self.vus: self.redites += 1; return "Même résultat que tout à l'heure : avance avec ce que tu as déjà."      # il cherche en variant les mots
        self.vus.add((f["name"], res)); return res

def apercu_renommage(a):
    try: ap = o_renommer(**a).split("\n")
    except Exception as e: return "Renommer les fichiers de %s (%s)" % (a.get("dossier"), e)
    return "Renommer les fichiers de %s\n%s" % (a.get("dossier"), "\n".join(ap[1:6] + (["…"] if len(ap) > 6 else [])))

def resume(nom, args):
    """Phrase lisible pour la carte d'autorisation et le fil de la conversation."""
    a = args
    return {"ecrire_fichier": "Écrire le fichier %s" % a.get("fichier"), "deplacer": "Déplacer %s vers %s" % (a.get("source"), a.get("destination")),
            "mettre_a_la_corbeille": "Mettre à la corbeille %s" % a.get("cible"), "executer_commande": "Lancer la commande : %s" % a.get("commande"),
            "renommer_en_lot": apercu_renommage(a) if nom == "renommer_en_lot" else "",
            "lister_dossier": "Regarder dans %s" % a.get("dossier"), "lire_fichier": "Lire %s" % a.get("fichier"),
            "chercher_fichiers": "Chercher %s dans %s" % (a.get("motif"), a.get("dossier", "~")), "ouvrir": "Ouvrir %s" % a.get("cible"),
            "creer_image": "Créer une image : %s" % a.get("description"), "capture_ecran": "Capturer l'écran",
            "consulter": "Regarder %s" % {"taches": "les tâches", "agenda": "l'agenda", "boite": "la Boîte XIII"}.get(a.get("quoi"), "les applis"),
            "ajouter_tache": "Ajouter la tâche « %s »%s" % (a.get("titre"), " pour le " + a["echeance"] if a.get("echeance") else ""),
            "ajouter_evenement": "Ajouter « %s » à l'agenda le %s" % (a.get("titre"), str(a.get("debut", "")).replace("T", " à ")),
            "reglage_systeme": "Régler %s sur %s" % ({"ne_pas_deranger": "Ne pas déranger", "luminosite": "la luminosité"}.get(a.get("nom"), a.get("nom")), a.get("valeur")),
            "melangeur_reseau": ("Arrêter le mélangeur réseau" if a.get("arreter") else "Créer un %s sur %s" % (a.get("type", "atem-mini-pro"), a.get("ip") or "toutes les adresses"))
            }.get(nom, "%s %s" % (nom, json.dumps(a, ensure_ascii=False)))
