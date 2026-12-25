# OS XIII — inviter une personne sur un projet (GD8) : elle parle à GUSTAVE depuis sa page, et ne touche qu'aux dossiers partagés.
#   preparer(nom, projet, dossiers, role, jours) : l'invitation, que le code affiché par ce PC transforme en appareil de genre « invite ».
#   Chaque demande tourne dans un bac à sable du système (bubblewrap) : hors des dossiers du projet, les fichiers de la personne n'y existent pas.
#   Rôle « lire » : le projet y est monté en lecture seule. Rôle « demander » : chaque modification attend l'accord du propriétaire.
#   Le journal du bac à sable rejoint celui du PC, avec le nom de l'auteur ; le propriétaire peut annuler.
# Ce module sert des deux côtés : FilInvite dans le service, enfant() dans le bac à sable.
# Application développée par Matthieu Lamotte.
import glob, json, os, re, shutil, subprocess, sys, threading, time
from . import gustave as G

ROLES = {"lire": "Lire et poser des questions", "demander": "Demander aussi des changements"}
PERMIS = {"/api/etat", "/api/conversations", "/api/conversation", "/api/suivre", "/api/demander", "/api/arreter", "/api/fichier", "/api/voix", "/api/verrouiller", "/api/ouvrir", "/api/defi", "/api/code", "/api/quitter"}
LIRE = {"lister_dossier", "lire_fichier", "chercher_fichiers", "chercher_web", "lire_page"}
CHANGER = {"ecrire_fichier", "creer_document", "modifier_document", "creer_dossier", "deplacer", "copier", "ranger_dossier", "renommer_en_lot"}        # pas la corbeille : celle du bac à sable disparaîtrait avec lui
GESTES = {"g_web", "g_page", "g_lister", "g_chercher", "g_compter", "g_extreme", "g_poids", "g_creer_dossier", "g_ecrire", "g_document", "g_document_sur", "g_doc_convertir", "g_doc_modifier", "g_devis", "g_completer_fichier", "g_remplacer", "g_renommer",
          "g_deplacer", "g_deplacer_cle", "g_ranger", "g_lire", "g_calcul", "g_supprimer"}
HORS = "un invité n'a accès qu'aux fichiers du projet « %s »"
VUE, MOI = "/projet", "/moi"                                         # les noms que voit l'invité : ni ton nom de compte, ni l'emplacement réel

# --- l'invitation
def verifier(dossiers):
    """Les dossiers à partager, liens suivis. Lève ValueError avec une phrase à montrer."""
    from .outils_gustave import SECRET
    m = os.path.realpath(os.path.expanduser("~")); L = []
    for d in dossiers:
        p = os.path.realpath(os.path.expanduser(str(d)))
        if not os.path.isdir(p): raise ValueError("Le dossier « %s » n'existe pas" % os.path.basename(p))
        if (m + "/").startswith(p.rstrip("/") + "/"): raise ValueError("Choisissez un dossier de projet, pas tout votre dossier personnel")
        if not p.startswith((m + "/", "/media/", "/run/media/", "/mnt/")) or "/." in p.removeprefix(m) or SECRET.search(p + "/"): raise ValueError("Ce dossier ne se partage pas")
        L.append(p)
    L = sorted(set(L)); L = [p for p in L if not any(p != q and p.startswith(q + "/") for q in L)]
    if not L: raise ValueError("Choisissez au moins un dossier")
    return L[:8]

def preparer(nom, projet, dossiers, role, jours=30):
    from .distance import nettoyer_nom
    if not nom.strip(): raise ValueError("Donnez le nom de la personne")
    if role not in ROLES: raise ValueError("Choisissez ce que la personne peut faire")
    d = verifier(dossiers); return {"qui": nettoyer_nom(nom), "projet": nettoyer_nom(projet or os.path.basename(d[0])), "dossiers": d, "role": role, "fin": time.time() + jours * 86400 if jours else 0}

def liste():
    from . import distance as D
    return [a for a in D.appareils() if a.get("genre") == "invite"]

def valable(a): return not a["invite"]["fin"] or time.time() < a["invite"]["fin"]
def dossier(a): return os.path.join(G.DOSSIER, "invites", a["id"])

def retirer(i):
    from . import distance as D
    D.retirer(i)
    if re.fullmatch(r"[0-9a-f]{8}", i): shutil.rmtree(os.path.join(G.DOSSIER, "invites", i), ignore_errors=True)

# --- le bac à sable
def vues(L):
    """{chemin vu par l'invité: chemin réel}. Un seul dossier : il est la racine ; plusieurs : un sous-dossier chacun."""
    if len(L) == 1: return {VUE: L[0]}
    R = {}
    for p in L:
        b = n = os.path.basename(p) or "Dossier"; k = 2
        while VUE + "/" + n in R: n = "%s (%d)" % (b, k); k += 1
        R[VUE + "/" + n] = p
    return R

def commande(a, etat):
    """bubblewrap : le système en lecture seule, un dossier personnel vide, et le projet."""
    I = a["invite"]; b = shutil.which("bwrap")
    if not b: raise RuntimeError("la protection qui isole les invités (bubblewrap) manque sur ce PC")
    from . import registre as J
    code = os.path.dirname(os.path.dirname(os.path.realpath(__file__))); g = MOI + "/.local/share/xiii/gustave"; V = vues(I["dossiers"]); ecrit = I["role"] == "demander" and not J.lecture_seule()
    c = [b, "--unshare-all", "--share-net", "--die-with-parent", "--new-session", "--clearenv", "--ro-bind", "/usr", "/usr", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--tmpfs", "/run"]
    for x in ("bin", "sbin", "lib", "lib64"):
        if os.path.islink("/" + x): c += ["--symlink", os.readlink("/" + x), "/" + x]
        elif os.path.isdir("/" + x): c += ["--ro-bind", "/" + x, "/" + x]
    for x in ("ssl", "ca-certificates", "resolv.conf", "nsswitch.conf", "hosts", "gai.conf", "ld.so.cache", "ld.so.conf", "ld.so.conf.d", "localtime", "fonts", "alternatives", "mime.types", "java-21-openjdk", "libreoffice"): c += ["--ro-bind-try", "/etc/" + x, "/etc/" + x]        # ni comptes, ni réglages du PC
    for x in ("/run/systemd/resolve", "/run/NetworkManager/resolv.conf", "/run/resolvconf"): c += ["--ro-bind-try", x, x]        # les noms de sites, pour la recherche sur Internet
    if not code.startswith("/usr/"): c += ["--ro-bind", code, code]
    c += ["--tmpfs", MOI, "--bind", etat, g, "--ro-bind-try", G.DOSSIER + "/cle-api", g + "/cle-api", "--ro-bind-try", G.ETAT, g + "/etat.json", "--ro-bind", etat + "/reglage.json", MOI + "/.config/xiii/gustave.json", "--tmpfs", VUE]
    for v, p in V.items(): c += ["--bind" if ecrit else "--ro-bind", p, v]
    for d in J.interdits():                                          # un dossier interdit à GUSTAVE le reste pour ses invités
        for v, p in V.items():
            if d == p: c += ["--tmpfs", v]
            elif d.startswith(p + "/") and os.path.isdir(d): c += ["--tmpfs", v + d[len(p):]]
    if len(V) > 1: c += ["--remount-ro", VUE]                        # rien ne s'écrit à côté des dossiers partagés : ce serait perdu
    for k, x in (("HOME", MOI), ("LANG", os.environ.get("LANG", "fr_FR.UTF-8")), ("PATH", "/usr/bin:/bin"), ("XDG_CACHE_HOME", "/tmp/cache"), ("PYTHONDONTWRITEBYTECODE", "1")): c += ["--setenv", k, x]
    return c + ["--chdir", VUE, os.path.realpath(sys.executable), "-c", "import sys; sys.path.insert(0, %r); from xiii import invites; invites.enfant()" % code]

def reel(x, V, g):
    """Les chemins vus dans le bac à sable, traduits en vrais chemins."""
    if isinstance(x, str):
        for v, p in [(MOI + "/.local/share/xiii/gustave", g)] + sorted(V.items(), key=lambda k: -len(k[0])):
            if x == v or x.startswith(v + "/"): return p + x[len(v):]
        return x
    if isinstance(x, list): return [reel(y, V, g) for y in x]
    return {k: reel(y, V, g) for k, y in x.items()} if isinstance(x, dict) else x

def rapporter(a, etat):
    """Le journal du bac à sable rejoint celui du PC, au nom de l'invité ; les copies d'avant suivent, pour pouvoir annuler."""
    from . import registre as J
    f = os.path.join(etat, "journal.jsonl")
    try: L = open(f, encoding="utf-8").read().splitlines(); os.remove(f)
    except OSError: return
    av = os.path.join(J.dossier(), "avant"); os.makedirs(av, mode=0o700, exist_ok=True)
    for x in glob.glob(os.path.join(etat, "avant", "*")): shutil.move(x, os.path.join(av, os.path.basename(x)))
    for l in L:
        try: x = json.loads(l)
        except ValueError: continue
        if isinstance(x, dict) and "id" in x: J._ajouter(dict(x, trace=reel(x.get("trace") or [], vues(a["invite"]["dossiers"]), J.dossier()), lot="inv-%s-%s" % (a["id"], x.get("lot", "")), auteur="%s (%s)" % (a["invite"]["qui"], a["invite"]["projet"])))

# --- côté service
def fil(a, cid, creer=False):
    """Une conversation de cet invité. Rangée à part : son identifiant ne peut pas désigner une des tiennes."""
    from . import distance as D
    k = "inv:%s:%s" % (a["id"], cid)
    with D._verrou:
        if k not in D._fils:
            if not creer and not os.path.exists(os.path.join(dossier(a), "conversations", cid + ".json")): return None
            for x in [x for x, f in D._fils.items() if not f.occupe][:max(0, len(D._fils) - 7)]: del D._fils[x]
            D._fils[k] = classe()(a, cid)
        D._fils[k].a = a; return D._fils[k]

def conversations(a):
    R = []
    for f in sorted(glob.glob(os.path.join(dossier(a), "conversations", "*.json")), key=os.path.getmtime, reverse=True)[:50]:
        try: i = os.path.basename(f)[:-5]; g = fil(a, i); R.append({"id": i, "titre": json.load(open(f, encoding="utf-8")).get("titre", "Conversation"), "date": int(os.path.getmtime(f)), "occupe": bool(g and g.occupe)})
        except (OSError, ValueError): pass
    return R

def occupe():
    from . import distance as D
    return any(k.startswith("inv:") and f.occupe and not f.attend for k, f in list(D._fils.items()))

_classe = []
def classe():
    """FilInvite : défini à la demande, distance.py important déjà ce module."""
    if _classe: return _classe[0]
    from . import accords as A, distance as D, pousser
    from .renfort import _Prise
    class FilInvite(D.Fil):
        def __init__(self, a, cid):
            self.a = a; super().__init__(cid)

        def ou(self, cid): return os.path.join(dossier(self.a), "conversations", cid + ".json")

        def resultat(self, _n, _r): pass                             # jamais d'image : le chemin viendrait d'un texte que l'invité peut écrire

        def autoriser(self, texte):
            """C'est le propriétaire qui répond, sur le PC ou son téléphone."""
            I = self.a["invite"]; self.dire("etat", texte="Attend l'accord du propriétaire"); n = A.deposer(texte, "%s, projet %s" % (I["qui"], I["projet"])); self.attend = True
            try: return A.attendre(n, self.d.arret.is_set, lambda: pousser.envoyer("%s demande un accord" % I["qui"], texte.split("\n")[0], "/#accords"), 3) and not self.d.arret.is_set()
            finally: self.attend = False

        def penser(self, texte):
            """La demande part dans le bac à sable ; ses événements reviennent ligne par ligne."""
            from . import cerveau as C, config
            d = self.d; I = self.a["invite"]; etat = os.path.join(dossier(self.a), "etat"); os.makedirs(etat, mode=0o700, exist_ok=True); r = G.reglage(); d.arret = C.Arret()
            config.ecrire_json(etat + "/reglage.json", {k: r[k] for k in ("palier", "web", "lecture_seule") if k in r}, 0o600)
            p = subprocess.Popen(commande(self.a, etat), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", start_new_session=True); d.arret.prise = _Prise(p); E = []
            threading.Thread(target=lambda: E.append(p.stderr.read()[-1500:]), daemon=True).start(); recu = None
            try:
                p.stdin.write(json.dumps({"texte": texte, "messages": d.messages[1:], "qui": I["qui"], "projet": I["projet"], "role": I["role"]}, ensure_ascii=False) + "\n"); p.stdin.flush()
                for l in p.stdout:
                    try: m = json.loads(l)
                    except ValueError: continue
                    t = m.get("t")
                    if t == "flux": self.flux(str(m["x"]))
                    elif t in ("reponse", "outil", "etat"): getattr(self, t)(str(m["x"]))
                    elif t == "accord": p.stdin.write("oui\n" if self.autoriser(str(m["x"])) else "non\n"); p.stdin.flush()
                    elif t == "messages": recu = m["x"]
            except (BrokenPipeError, OSError): pass
            finally:
                if p.poll() is None and d.arret.is_set(): d.arret.prise.shutdown()
                try: p.wait(10)
                except subprocess.TimeoutExpired: p.kill(); p.wait()
                rapporter(self.a, etat)
            if isinstance(recu, list): d.messages = d.messages[:1] + [m for m in recu if isinstance(m, dict) and m.get("role") in ("user", "assistant", "tool")]
            elif d.arret.is_set(): d.messages.append({"role": "user", "content": texte}); self.etat("Arrêté")
            else: raise RuntimeError((E or [""])[0].strip().split("\n")[-1][:200] or "le bac à sable s'est arrêté")
    _classe.append(FilInvite); return FilInvite

# --- côté bac à sable
def enfant():
    """Une demande, puis on s'arrête. Le dossier personnel devient le projet : « crée un dossier » le crée là."""
    sortie = os.fdopen(os.dup(1), "w", encoding="utf-8"); os.dup2(2, 1); G.DOSSIER; os.environ["HOME"] = VUE; q = json.loads(sys.stdin.readline())        # G a déjà ses chemins, dans MOI
    from . import cerveau as C, competences, outils_gustave as O
    competences.INVITE = True
    def propre(t): return t.replace("ton dossier personnel", "le dossier du projet").replace("sur l'ordinateur", "dans le projet")
    refuses = []
    def franc(t): return t if not refuses or refuses[0] in t else "Je ne peux pas : %s." % refuses[0]        # « rien de prévu » serait faux : l'invité n'a pas accès à l'agenda
    class Ecran:
        def sortir(self, t, x): sortie.write(json.dumps({"t": t, "x": propre(x) if isinstance(x, str) else x}, ensure_ascii=False) + "\n"); sortie.flush()
        def flux(self, t): self.sortir("flux", t)
        def reponse(self, t): self.sortir("reponse", franc(t))
        def outil(self, t): self.sortir("outil", t)
        def etat(self, t): self.sortir("etat", t)
        def resultat(self, n, r): pass
        def autoriser(self, t): self.sortir("accord", t); return sys.stdin.readline().strip() == "oui"
    ecrit = q["role"] == "demander"
    def ferme(o):
        dit = "tu peux seulement lire ce projet" if o[0] in CHANGER else "supprimer revient au propriétaire du projet" if o[0] in ("mettre_a_la_corbeille", "vider_corbeille") else HORS % q["projet"]
        def f(**k): refuses.append(dit); return "Erreur : " + dit
        return o[:3] + (False, f)
    outils = [o if o[0] in LIRE or ecrit and o[0] in CHANGER else ferme(o) for o in C.OUTILS if o[0] not in ("montrer_plan", "proposer_choix")]
    dit = "\nLa personne est un invité, %s, sur le projet « %s ». Tu ne vois que les fichiers de ce projet, dans %s. %s Pour tout le reste de l'ordinateur, réponds que seul le propriétaire y a accès." % (q["qui"], q["projet"], VUE, "Chaque changement attend l'accord du propriétaire." if ecrit else "Tu peux lire, jamais modifier.")
    from . import majordome as MJ
    for n in [n for n in dir(MJ.Majordome) if n.startswith("g_") and n not in GESTES]:        # le guide des petits modèles lit parfois lui-même (agenda, messages…) : ces gestes-là n'existent pas ici
        setattr(MJ.Majordome, n, (lambda self, *a, **k: None) if n in ("g_atelier", "g_filmer", "g_veille", "g_programmes", "g_droits", "g_point", "g_memoire") else lambda self, *a, **k: self.dire("Je ne peux pas : %s." % (refuses.append(HORS % q["projet"]) or refuses[0])))
    e = Ecran(); d = C.Dialogue(e, outils=outils, consignes=lambda: C.systeme() + dit); d.messages += q["messages"]
    d.demander(q["texte"]); e.sortir("messages", [dict(m, content=propre(franc(m["content"]) if i == len(d.messages) - 1 else m["content"])) if m["role"] == "assistant" and isinstance(m.get("content"), str) else m for i, m in enumerate(d.messages) if i])
