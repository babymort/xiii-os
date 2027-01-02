# OS XIII — GUSTAVE Web (GD3) : la conversation de l'OS dans une page, pour le téléphone et les autres ordinateurs.
# La porte n'écoute que sur ce PC (127.0.0.1:8015) ; seul Tailscale y amène les autres appareils (liaison.py). Elle n'est ouverte que si l'accès à distance l'est.
# Il faut en plus être un appareil associé : le code affiché par ce PC sert une fois, dix minutes ; seule l'empreinte du jeton est gardée ici.
# Puis ouvrir la page avec son code, ou l'empreinte (GD10) : un téléphone volé ne suffit pas.
# Depuis la page, on choisit le PC (ordis.py, GD4), on enchaîne des travaux (travaux.py, GD6), et on passe par Drive si la liaison est coupée (drive.py, GD7).
# Un invité (invites.py, GD8) n'a que les conversations de son projet ; l'écran et la main (ecran.py, GD9) sont coupés tant qu'on ne les permet pas devant le PC.
# Mêmes garde-fous que devant l'écran : tout ce qui demande un accord l'attend dans la page, à chaque fois.
# Application développée par Matthieu Lamotte.
import datetime, hashlib, hmac, http.server, json, mimetypes, os, re, secrets, socket, sys, threading, time, urllib.parse
from . import accords as A, config, ecoute, ecran, emprunt, gustave as G, invites, liaison, ordis, parole, pousser, registre

PAGES = config.partage("gustave-web")
VOIX = re.compile(r"/voix/([a-z0-9-]{2,20}\.mp3)")
FICHIERS = {"/": "index.html", "/rapide": "index.html", "/page.js": "page.js", "/page.css": "page.css", "/icone.png": "icone.png", "/gustave.webmanifest": "gustave.webmanifest", "/veilleur.js": "veilleur.js", "/plus.js": "plus.js", "/projet.js": "projet.js", "/cartes.js": "cartes.js", "/progres.js": "progres.js", "/espaces.js": "espaces.js", "/reunion.js": "reunion.js", "/plustard.js": "plustard.js", "/pouce.js": "pouce.js", "/tuto.js": "tuto.js", "/ecart.js": "ecart.js", "/echange.js": "echange.js", "/catalogue.js": "catalogue.js", "/relief.css": "relief.css", "/oral.js": "oral.js", "/oreille.js": "oreille.js", "/plus.css": "plus.css", "/visi.js": "visi.js", "/visage.js": "visage.js", "/arbre.js": "arbre.js", "/changements.js": "changements.js", "/palette.js": "palette.js", "/copies.js": "copies.js", "/deroules.js": "deroules.js", "/pointer.js": "pointer.js", **{"/ia/%s.svg" % k: "ia/%s.svg" % k for k in ("claude", "chatgpt", "gemini", "grok", "copilot", "opencode", "kiro")}}
mimetypes.add_type("image/svg+xml", ".svg"); mimetypes.add_type("text/javascript", ".js")          # la base de Windows ne les connaît pas toujours
VALIDE, ESSAIS, TEXTE, FICHIER = 600, 10, 1 << 18, 200 << 20         # code : dix minutes, dix essais ; fichier joint : 200 Mo au plus
ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"                         # sans les signes qui se confondent
BISCUIT = "__Host-gustave"
VERROU, RATES = 600, 5                                               # page refermée après dix minutes sans rien demander ; cinq codes faux : cinq minutes d'attente, quinze : appareil retiré
_verrou = threading.RLock(); _fils = {}; _ouverts = {}; _defis = {}

# --- appareils
def _f_appareils(): return os.path.join(G.DOSSIER, "appareils.json")
def _f_code(): return os.path.join(G.DOSSIER, "code-appareil.json")
def _lire(f, sinon):
    try: return json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError): return sinon
def _empreinte(t): return hashlib.sha256(t.encode()).hexdigest()

def appareils(): return _lire(_f_appareils(), [])
def _ecrire(L): os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f_appareils(), L, 0o600, ensure_ascii=False)
def retirer(i): _ecrire([x for x in appareils() if x["id"] != i])

def changer(i, **kv):
    with _verrou: L = appareils(); [x.update(kv) for x in L if x["id"] == i]; _ecrire(L)

def nouveau_code(**plus):
    """Le code à scanner ou à recopier. Demandé par Paramètres, vérifié par le service : il passe par un fichier privé. « invite » : ce code n'ouvre qu'un projet."""
    c = "".join(secrets.choice(ALPHABET) for _ in range(8)); os.makedirs(G.DOSSIER, exist_ok=True)
    config.ecrire_json(_f_code(), {"code": _empreinte(c), "fin": time.time() + VALIDE, "essais": ESSAIS, **plus}, 0o600, ensure_ascii=False); return c

def code_faible(c): return not re.fullmatch(r"\d{6,12}", c or "") or len(set(c)) < 3 or c in "01234567890123456789" or c in "98765432109876543210"
def _brouille(c, sel): return hashlib.pbkdf2_hmac("sha256", c.encode(), bytes.fromhex(sel), 200000).hex()
def poser_code(i, c): sel = secrets.token_hex(16); changer(i, code={"sel": sel, "h": _brouille(c, sel)}, rates=0, bloque=0); _ouverts[i] = time.time()

def ouvert(a):
    if time.time() - _ouverts.get(a["id"], 0) > VERROU: _ouverts.pop(a["id"], None); return False
    _ouverts[a["id"]] = time.time(); return True

def rate(a):
    """Un code faux. Rend la phrase à montrer."""
    n = a.get("rates", 0) + 1; A.noter(a["nom"], "Code d'ouverture faux")
    if n >= RATES * 3: retirer(a["id"]); G.notifier("Appareil retiré : " + a["nom"], "Trop de codes faux. Pour qu'il revienne, associez-le de nouveau."); return "Trop de codes faux. Cet appareil est retiré."
    changer(a["id"], rates=n, bloque=time.time() + 300 if n % RATES == 0 else 0)
    if n % RATES == 0: G.notifier("Codes faux depuis " + a["nom"], "GUSTAVE à distance reste fermé cinq minutes sur cet appareil."); return "Trop de codes faux. Réessayez dans cinq minutes."
    return "Ce n'est pas le bon code"

def bon_code(a, c): return bool(a.get("code")) and hmac.compare_digest(a["code"]["h"], _brouille(c[:64], a["code"]["sel"]))

def defi(a): d = pousser.b64(secrets.token_bytes(32)); _defis[a["id"]] = (d, time.time() + 180); return d
def relever(a): d, fin = _defis.pop(a["id"], ("", 0)); return d if time.time() < fin else ""

def dossiers():
    """Pour l'autorisation d'absence : dossiers personnels et disques branchés, sur deux niveaux."""
    m = os.path.expanduser("~"); R = []
    def voir(d, n):
        try: S = sorted((e for e in os.scandir(d) if not e.name.startswith(".") and e.is_dir(follow_symlinks=False)), key=lambda e: e.name.lower())
        except OSError: return
        for e in S[:60]: R.append(e.path); n > 1 and voir(e.path, n - 1)
    voir(m, 2)
    for d in ("/media/" + os.path.basename(m), "/run/media/" + os.path.basename(m)): voir(d, 2)
    return [x.replace(m, "~", 1) if x.startswith(m + "/") else x for x in R[:400]]

def racines():
    """Par où commencer : dossier personnel, dossiers connus, disques et clés."""
    from .francais import CONNUS, connu
    m = os.path.expanduser("~"); R = [("Dossier personnel", m)] + [(n, connu(n)) for n, _c, _r in CONNUS]
    if sys.platform == "win32": R += [("Disque %s:" % x, x + ":/") for x in "CDEFGHIJKLMNOPQRSTUVWXYZ" if os.path.isdir(x + ":/")]
    else: R += [(e.name, e.path) for d in ("/media/" + os.path.basename(m), "/run/media/" + os.path.basename(m), "/mnt", "/Volumes") if os.path.isdir(d) for e in sorted(os.scandir(d), key=lambda e: e.name) if e.is_dir() and (d != "/mnt" or os.path.ismount(e.path))]
    from . import chantier
    R += [(v[0], d) for k, v in chantier.tous().items() for d in [chantier._dossier_de(k)[1]] if os.path.isdir(d)]        # les projets déjà récupérés
    vus = set(); return [{"nom": n, "chemin": p} for n, p in R if p and os.path.isdir(p) and not (p in vus or vus.add(p))]

def permis(p):
    """Un dossier qu'on peut montrer et choisir : pas les coins cachés, ni ceux des mots de passe, ni ceux interdits à GUSTAVE."""
    from . import registre as J
    from .outils_gustave import SECRET
    return os.path.isdir(p) and not SECRET.search(p.replace("\\", "/") + "/") and "/." not in p.replace("\\", "/") and not J.interdit(p) and p not in ("/", "/proc", "/sys", "/dev")

def regarder(d):
    """Les sous-dossiers d'un dossier, pour en choisir un."""
    p = os.path.realpath(os.path.expanduser(d))
    if not permis(p): raise ValueError("Ce dossier ne peut pas être ouvert ici")
    try: E = [e for e in os.scandir(p) if not e.name.startswith((".", "$"))]
    except OSError: raise ValueError("Windows refuse l'accès à ce dossier" if sys.platform == "win32" else "Ce dossier est protégé")
    def est(e):
        try: return e.is_dir()
        except OSError: return False
    S = sorted((e.name for e in E if est(e)), key=str.lower); h = os.path.dirname(p)
    return {"chemin": p, "nom": os.path.basename(p) or p, "parent": h if h != p and permis(h) else "", "dossiers": S[:300], "fichiers": sum(not est(e) for e in E)}

def nettoyer_nom(n): return re.sub(r"[^\w .'()-]", "", str(n)).strip()[:40] or "Appareil"

def utiliser_code(code):
    """Ce que vaut le code affiché par ce PC (il ne sert qu'une fois), ou None."""
    with _verrou:
        d = _lire(_f_code(), None); c = re.sub(r"[^A-Z0-9]", "", str(code).upper())
        if not d or time.time() > d["fin"] or d["essais"] < 1: return None
        if not hmac.compare_digest(d["code"], _empreinte(c)): d["essais"] -= 1; config.ecrire_json(_f_code(), d, 0o600, ensure_ascii=False); return None
        os.remove(_f_code()); return d

def inscrire(nom, jeton, **plus):
    with _verrou: _ecrire((appareils() + [dict({"id": secrets.token_hex(4), "nom": nettoyer_nom(nom), "depuis": int(time.time()), "vu": int(time.time()), "jeton": _empreinte(jeton)}, **plus)])[-30:])

def associer(code, nom):
    """Le jeton de ce nouvel appareil, ou None."""
    d = utiliser_code(code)
    if not d: return None
    j = secrets.token_urlsafe(32); v = d.get("invite")
    if v:
        inscrire("%s (%s)" % (v["qui"], nettoyer_nom(nom)), j, genre="invite", invite=v)
        G.notifier("%s a rejoint le projet %s" % (v["qui"], v["projet"]), "%s. Pour l'arrêter : GUSTAVE › Réglages › Téléphone et accès à distance." % invites.ROLES[v["role"]]); return j
    inscrire(nom, j)
    G.notifier("Nouvel appareil : " + nettoyer_nom(nom), "Il peut parler à GUSTAVE à distance. Ce n'est pas vous ? Retirez-le dans GUSTAVE › Réglages › Téléphone et accès à distance."); return j

def appareil(jeton):
    e = _empreinte(jeton or "")
    with _verrou:
        L = appareils(); x = next((x for x in L if hmac.compare_digest(x["jeton"], e)), None)
        if x and time.time() - x["vu"] > 300: x["vu"] = int(time.time()); _ecrire(L)
        return x

# --- conversations
GENRES = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp", "mp4": "video/mp4", "avi": "video/x-msvideo"}
def genre_de(p): return "video" if p.lower().endswith((".mp4", ".avi")) else "image"
def _avant(p):
    from . import images
    return {"avant": True} if images.avant_de(p) else {}
CID = re.compile(r"[\w-]{1,40}")

def _montrer(messages):
    """Ce qui se montre d'une conversation enregistrée : les outils restent dans le PC, sauf leurs images."""
    R = []
    for i, m in enumerate(messages):
        c = m.get("content")
        if m["role"] == "user": R.append({"t": "moi", "texte": c, "n": i, **({"versions": len(m["autres"]) + 1, "rang": m.get("rang", len(m["autres"]))} if m.get("autres") else {})}); R += [{"t": "reponse", "texte": x, "par": "claude", "enroute": True} for x in m.get("entame") or []]
        elif m["role"] == "assistant" and c:
            R += [{"t": genre_de(p), "n": i, "k": k, **_avant(p)} for k, p in enumerate(m.get("images") or [])] + ([{"t": "plan", "etapes": m["plan"]}] if m.get("plan") else []) + [{"t": "choisi", "question": q, "valeur": v} for q, v in m.get("choix") or []]
            R.append({"t": "reponse", "texte": c, "n": i, **{k: v for k, v in (("par", m.get("renfort")), ("enroute", m.get("enroute")), ("voix", m.get("voix")), ("pensees", m.get("pensees")), ("retouches", len(m.get("retouches") or []))) if v}})
            R += [{"t": "visuel", **x} for x in m.get("vues") or []]
            if m.get("fichiers"): from . import livraison; R.append({"t": "fichiers", "n": i, "L": livraison.montrer(m["fichiers"])})
            if isinstance(m.get("changements"), dict): R.append({"t": "changements", **m["changements"]})
            if isinstance(m.get("mesure"), dict): R.append({"t": "mesure", **m["mesure"]})
            if m.get("duel"): R.append({"t": "duel", "id": m["duel"]})
            if isinstance(m.get("coupe"), dict) and i == len(messages) - 1: R.append({"t": "coupe", "fait": m["coupe"].get("fait") or []})
        elif m["role"] == "tool" and (v := registre.MONTRE.match(c or "")): R.append({"t": genre_de(v.group(1)), "n": i, **_avant(v.group(1))})
    return R

class Fil:
    """Une conversation suivie depuis la page. Sert d'« écran » au dialogue : ce qu'il dit part en événements numérotés, qu'on peut reprendre après une coupure."""
    dicte = False                                                      # à l'oral : cette réponse est écrite par un modèle
    coupe = ""                                                         # à l'oral : la phrase que la personne a interrompue
    oral = False                                                      # la question a été dite, et la réponse sera lue : courte, sans liste
    def __init__(self, cid):
        from . import cerveau as C
        self.id = cid; self.d = C.Dialogue(self); self.c = threading.Condition(); self.E = []; self.brouillon = None; self.occupe = False; self.attend = self.erreur = False; self.vus = 0; self.lu = 0; self.titre = ""; self.versions = None; self.file = []; self.reponses = {}
        self.fichier = self.ou(cid); self.relire()

    def ou(self, cid):
        from . import cerveau as C
        return os.path.join(C.HISTO, cid + ".json")

    def penser(self, texte):
        c, self.contexte = getattr(self, "contexte", ""), ""; self.d.demander(texte, *([c] if c else []))          # un travail repris : ce qui était déjà fait (reprise.py)

    def travailler(self, d):
        """Le dossier où cette conversation travaille. Vide : tout l'ordinateur."""
        p = os.path.realpath(os.path.expanduser(d)) if d else ""
        if p and not permis(p): raise ValueError("Ce dossier ne peut pas être choisi")
        self.d.dossier = p; self.garder()

    def relire(self):
        """La même conversation a pu continuer dans la fenêtre du PC."""
        try: t = os.stat(self.fichier).st_mtime_ns
        except OSError: return
        if t != self.lu and not self.occupe: self.lu = t; x = _lire(self.fichier, {}); self.d.dossier = x.get("dossier", ""); self.titre = x.get("titre", ""); self.d.equipe = x.get("equipe") or None; not x.get("equipe") and x.get("avec") and setattr(self.d, "avec", x["avec"]); self.d.humeur, self.d.humeur_dossier = x.get("humeur", ""), x.get("dossier", ""); self.d.ias_hors = x.get("sans") or []; self.d.claude = x.get("claude"); self.d.plan_dabord = bool(x.get("plan")); self.d.messages = self.d.messages[:1] + [m for m in x.get("messages", []) if m["role"] != "system"]

    def garder(self):
        u = next((m["content"] for m in self.d.messages if m["role"] == "user"), None)
        if not u or self.d.prive: return                             # « sans trace » : elle n'existe que tant que GUSTAVE tourne
        d = self.d; os.makedirs(os.path.dirname(self.fichier), exist_ok=True); config.ecrire_json(self.fichier, dict({"titre": self.titre or getattr(self, "nom_auto", "") or u[:60].split("\n")[0], "messages": d.messages}, **{k: v for k, v in (("dossier", d.dossier), ("equipe", d.equipe), ("sans", getattr(d, "ias_hors", None)), ("humeur", d.humeur), ("claude", d.claude), ("plan", d.plan_dabord)) if v}), 0o600, ensure_ascii=False); self.lu = os.stat(self.fichier).st_mtime_ns

    def dire(self, t, **k):
        with self.c: self.brouillon = None; self.E.append(dict(k, t=t)); self.c.notify_all()

    # l'écran du dialogue
    def flux(self, t):
        if self.oral:
            from . import parle
            self.dicte = True
            t = parle.dire(t, next((m.get("content") or "" for m in reversed(self.d.messages) if m["role"] == "user"), ""), False) if not self.d.danger else t
        with self.c: self.brouillon = t; self.c.notify_all()
    def moi(self, t): V = self.versions or []; self.dire("moi", texte=t, n=len(self.d.messages) - 1, **({"versions": len(V) + 1, "rang": len(V)} if V else {}))
    def reponse(self, t): self.dire("reponse", texte=t, **({"par": self.d.renfort} if self.d.renfort else {}), **({"voix": self.d.voix} if self.d.voix else {}), **({"pensees": self.d.pensees} if self.d.pensees else {}))
    def visuel(self, i, titre): self.dire("visuel", id=i, titre=titre)
    def enroute(self, t): self.dire("reponse", texte=t, enroute=True, **({"par": self.d.renfort} if self.d.renfort else {}))        # dit en plein travail, avant la réponse
    def outil(self, t):
        from . import reprise
        self.dire("outil", texte=t.split("\n")[0]); reprise.trace(self, t.split("\n")[0]); self.avancer()
    def etat(self, t): self.dire("etat", texte=t)
    def plan(self, L): self.dire("plan", etapes=[dict(x) for x in L]); self.avancer()
    def avancer(self, debut=False):
        """La barre de progression : où il en est, seulement quand ça change."""
        from . import progres
        try: x = progres.suivre(self)
        except Exception as e: print("progres :", e, file=sys.stderr); return
        if x and (debut or x != getattr(self, "_avance", None)) and (x.get("L") or debut): self._avance = x; self.dire("avance", **x)
    def rapides(self, L): self.dire("rapides", options=L)
    def ia(self, k, on=True):
        """L'IA d'ailleurs qui travaille en ce moment : la page la montre sous Visi."""
        L = self.__dict__.setdefault("_ias", []); (L.append if on else lambda k: k in L and L.remove(k))(k); self.dire("ia", L=list(dict.fromkeys(L)))
    def choisir(self, question, options):
        """Des boutons dans la page. Rend ce que la personne touche ou écrit, « » si elle arrête ou ne répond pas."""
        n = secrets.token_hex(6); self.reponses[n] = None; self.dire("options", n=n, question=question, options=options); self.attend = True; t0 = time.time(); dit = False
        try:
            with self.c:
                while self.reponses[n] is None and not self.d.arret.is_set() and time.time() - t0 < A.DUREE:
                    self.c.wait(1)
                    if not dit and not self.vus and time.time() - t0 > 5: dit = True; threading.Thread(target=pousser.envoyer, args=("GUSTAVE a une question", question, "/#" + self.id), daemon=True).start()
        finally: self.attend = False
        r = self.reponses.pop(n) or ""; self.dire("choisi", n=n, question=question, valeur=r); return r
    def repondre(self, n, v):
        with self.c:
            if self.reponses.get(n, 0) is not None or not isinstance(v, str) or not v.strip(): return False
            self.reponses[n] = v.strip()[:4000]; self.c.notify_all(); return True
    def resultat(self, _n, r):
        v = registre.MONTRE.match(r)
        if v: self.dire(genre_de(v.group(1)), n=-1, f=v.group(1), **_avant(v.group(1)))
    def autoriser(self, texte):
        n = A.deposer(texte, "À distance", self.id); self.dire("accord", n=n, texte=texte)
        def prevenir():                                              # page fermée ou téléphone en veille
            if not self.vus: pousser.envoyer("GUSTAVE attend ton accord", texte.split("\n")[0], "/#" + self.id)
        self.attend = True
        try: ok = A.attendre(n, self.d.arret.is_set, prevenir, 5) and not self.d.arret.is_set()
        finally: self.attend = False
        self.dire("choix", n=n, ok=ok); return ok

    presse = False                                                    # « maintenant » : la réponse en cours s'arrête, la nouvelle demande passe devant
    def montrer_file(self): self.dire("file", L=[re.sub(r"\n?^Fichier joint : .+$", "", x, flags=re.M)[:300] for x in self.file])
    def passer(self, faire, n):
        """La file d'attente : lancer celle-ci tout de suite, la retirer, ou la reprendre pour la changer."""
        with self.c:
            if not isinstance(n, int) or not 0 <= n < len(self.file): raise ValueError("Cette demande est déjà partie")
            q = self.file.pop(n)
            if faire == "maintenant": self.file.insert(0, q); self.presse = True
            elif faire != "retirer": self.file.insert(n, q); raise ValueError("Demande inconnue")
        if faire == "maintenant": self.couper()
        self.montrer_file(); return q
    def couper(self):
        """Arrête la réponse en cours pour laisser passer une autre demande. Ce qui était déjà écrit reste dans la conversation."""
        t = (self.brouillon or "").strip()
        self.d.arret.arreter()
        if len(t) > 80: self.d.messages.append({"role": "assistant", "content": t + "\n\n*Réponse interrompue par ta nouvelle demande.*", **({"renfort": self.d.renfort} if self.d.renfort else {})}); self.dire("reponse", texte=self.d.messages[-1]["content"], n=len(self.d.messages) - 2, **({"par": self.d.renfort} if self.d.renfort else {}))
    def mesurer(self, t0):
        """Sous la réponse, en petit : les IA, les compétences, les jetons, la vitesse et le temps."""
        from . import mesures, progres
        m = next((m for m in reversed(self.d.messages) if m["role"] in ("user", "assistant") and m.get("content")), None)
        if not m or m["role"] != "assistant": return
        x = mesures.bilan(self.d, t0); progres.durer(self, x["s"])
        if x["par"] or x["s"] > 1.5: m["mesure"] = x; self.dire("mesure", **x)

    def demander(self, texte, travail=False):
        """« travail » : la file (travaux.py) préviendra elle-même."""
        t0 = time.time(); self.erreur = False; self.relire(); self.base = len(self.d.messages); self.occupe = True; self.file.clear(); self.E.clear(); self.dicte = False; self.moi(texte)
        from . import fils
        if self.id in fils.archivees(): fils.archiver(self.id, False)          # on lui reparle : elle revient dans la liste
        def travail():
            from . import changements, fils, livraison, reprise, veillee
            q = texte
            while True:
                t1 = time.time(); self.presse = False; self.d.plan = []; self.avancer(True); b = len(self.d.messages); fichiers = changements.avant(self); reprise.noter(self, q, fichiers)
                try:
                    with veillee.pendant(): self.penser(q)
                except Exception as e: print("distance :", e, file=sys.stderr); self.erreur = True; self.reponse("Je n'arrive pas à joindre le modèle : %s" % e)
                try: livraison.ranger(self, b)
                except Exception as e: print("livraison :", e, file=sys.stderr)
                changements.apres(self, fichiers, b); fils.raccrocher(self, b); self.mesurer(t1)
                try: self.garder(); reprise.fini(self)
                except OSError as e: print("distance :", e, file=sys.stderr)
                with self.c:                                         # ce qu'elle a écrit pendant la réponse passe à la suite, dans la même conversation
                    q = self.file.pop(0) if self.file and (self.presse or not self.d.arret.is_set()) else None
                    if q is None:
                        from . import apprendre, lecons, nommer
                        a = apprendre.apres(self); a and self.dire("apprend", **a); self.occupe = False; self.dire("fin", n=len(self.d.messages)); nommer.apres(self); lecons.apres(self); break          # Claude a montré comment faire : GUSTAVE propose de le retenir (ID2)
                    self.montrer_file(); self.moi(q)
            if not travail and not self.vus and time.time() - t0 > 20 and not self.d.arret.is_set(): pousser.envoyer("GUSTAVE a répondu", texte.split("\n")[0], "/#" + self.id)
        threading.Thread(target=travail, daemon=True).start()

def fil(cid, creer=False):
    with _verrou:
        if cid not in _fils:
            from . import cerveau as C
            if not creer and not os.path.exists(os.path.join(C.HISTO, cid + ".json")): return None
            for k in [k for k, f in _fils.items() if not f.occupe and not f.d.prive][:max(0, len(_fils) - 7)]: del _fils[k]
            _fils[cid] = Fil(cid)
        return _fils[cid]

def _propre(nom): return re.sub(r"[^\w .()-]", "_", nom).strip(" .")[-100:]
def recevoir(nom, n, lire, d=None, dossier="", lot=""):
    """Range un fichier envoyé par l'appareil dans Téléchargements/GUSTAVE (ou « d »), sans jamais en remplacer un. Rend son chemin, écrit avec ~."""
    from gi.repository import GLib
    d = d or os.path.join(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or os.path.expanduser("~/Téléchargements"), "GUSTAVE")
    if dossier:                                                       # un dossier déposé entier : ses fichiers gardent leur place, dans un dossier neuf
        D_ = [x for x in map(_propre, dossier.replace("\\", "/").split("/")) if x][:12]; lot = re.sub(r"\W", "", lot)[:12]; d = os.path.join(d, *(["%s %s" % (D_[0], lot) if lot else D_[0]] + D_[1:])) if D_ else d
    os.makedirs(d, exist_ok=True); nom = _propre(os.path.basename(nom.replace("\\", "/"))) or "fichier"; b, e = os.path.splitext(nom); i = 1
    while True:
        p = os.path.join(d, nom if i == 1 else "%s (%d)%s" % (b, i, e))
        try: o = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600); break
        except FileExistsError: i += 1
    try:
        with open(o, "wb") as f:
            while n:
                x = lire(min(n, 1 << 20))
                if not x: raise OSError("coupé")
                f.write(x); n -= len(x)
    except OSError: os.remove(p); raise
    return p.replace(os.path.expanduser("~"), "~", 1)

# --- la porte
class Porte(http.server.BaseHTTPRequestHandler):
    server_version, sys_version, timeout = "GUSTAVE", "", 60
    regles = "default-src 'self'; img-src 'self' blob:; media-src 'self' blob:; frame-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    def log_message(self, *_a): pass

    def rendre(self, code, d=None, genre="application/json; charset=utf-8", **plus):
        b = d if isinstance(d, bytes) else json.dumps(d or {}, ensure_ascii=False).encode()
        self.send_response(code); self.entetes(genre); self.send_header("Content-Length", str(len(b)))
        for k, v in plus.items(): self.send_header(k.replace("_", "-"), v)
        self.end_headers(); self.wfile.write(b)

    def entetes(self, genre):
        self.send_header("Content-Type", genre); self.send_header("Cache-Control", "no-store"); self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", self.regles)

    def entree(self, ecrit=False):
        """Adresse de la liaison privée (ou ce PC) : un site piégé qui ferait pointer son nom ici est refusé. Une page d'ailleurs ne peut rien envoyer."""
        self.close_connection = True; h = self.headers.get("Host", ""); nu = h.rsplit(":", 1)[0]
        ok = nu.endswith(".ts.net") or h == "127.0.0.1:%d" % self.server.server_port
        if ok and ecrit: ok = self.headers.get("Origin") == ("http://" if nu == "127.0.0.1" else "https://") + h
        if not ok: self.rendre(403, {"erreur": "Refusé"})
        return ok

    def lie(self, ferme=False):
        """L'appareil associé, page ouverte par son code. « ferme » : accepte aussi une page encore fermée."""
        m = re.search(r"(?:^|;\s*)%s=([\w-]+)" % BISCUIT, self.headers.get("Cookie", "")); a = appareil(m.group(1)) if m else None
        if not a or a.get("genre", "pc") not in ("pc", "invite"): self.rendre(401, {"erreur": "Cet appareil n'est pas associé"}); return None       # Gustav0 a sa propre porte (boitier.py)
        self.nom_appareil = a["nom"]
        if a.get("genre") == "pc":                                    # un PC lié (GD4) : son jeton ne vaut que depuis son adresse, et pour peu de choses. Le code d'ouverture a été demandé là-bas.
            if urllib.parse.urlsplit(self.path).path not in ordis.PERMIS or not ordis.vient_de(a["hote"], self.headers.get("X-Forwarded-For", "")): self.rendre(403, {"erreur": "Refusé"}); return None
            pour = self.headers.get("X-Appareil", ""); self.nom_appareil = nettoyer_nom(pour + " par " + a["nom"] if pour else a["nom"]); return a
        if a.get("genre") == "invite":
            if not invites.valable(a): self.rendre(401, {"erreur": "Cette invitation est finie"}); return None
            if urllib.parse.urlsplit(self.path).path not in invites.PERMIS: self.rendre(403, {"erreur": "Refusé"}); return None
        if ferme or ouvert(a): return a
        self.rendre(423, {"erreur": "", "code": bool(a.get("code")), "empreinte": [x["id"] for x in a.get("cles", [])] if pousser.possible() else [], "attente": max(0, round(a.get("bloque", 0) - time.time()))}); return None

    def do_GET(self):
        if not self.entree(): return
        u = urllib.parse.urlsplit(self.path); q = dict(urllib.parse.parse_qsl(u.query))
        if u.path in FICHIERS or VOIX.fullmatch(u.path):
            f = os.path.join(PAGES, FICHIERS[u.path]) if u.path in FICHIERS else os.path.join(PAGES, "voix", VOIX.fullmatch(u.path).group(1))
            try: return self.rendre(200, open(f, "rb").read(), "application/manifest+json" if f.endswith("manifest") else mimetypes.guess_type(f)[0] + ("; charset=utf-8" if not f.endswith(("png", "mp3")) else ""))
            except OSError: return self.rendre(404)
        a = self.lie()
        if not a: return
        if u.path.startswith("/pc/"): return self.vers_pc(a, u)
        if u.path == "/api/pc": return self.rendre(200, ordis.ici())
        if u.path == "/api/partout":
            from . import partout
            return self.rendre(*partout.recevoir(a))
        if u.path == "/api/pcs":
            L = ordis.liste("frais" in q); return self.rendre(200, {"liste": L, "conseil": ordis.conseil(L)})
        if u.path == "/api/travaux":
            from . import travaux
            d = travaux.lire(); return self.rendre(200, {"pause": d["pause"], "liste": [{k: v for k, v in x.items() if k not in ("ordre", "suite", "reprises")} for x in d["L"]]})
        if a.get("genre") == "invite" and u.path in ("/api/etat", "/api/conversations"):
            from . import cerveau as C
            if u.path == "/api/conversations": return self.rendre(200, {"liste": invites.conversations(a)})
            I = a["invite"]; return self.rendre(200, {"pc": I["projet"], "appareil": a["nom"], "invite": {"qui": I["qui"], "projet": I["projet"], "role": I["role"], "fin": I["fin"]}, "pret": C.moteur()[1] != "gustave" or G.pret(), "message": "GUSTAVE se prépare", "arret": False, "accords": [], "modele": "", "voix": ecoute.possible()})
        if u.path == "/api/dossiers":
            try: return self.rendre(200, regarder(q["d"]) if q.get("d") else {"racines": racines()})
            except ValueError as e: return self.rendre(400, {"erreur": str(e)})
        if u.path == "/api/effort":
            from . import effort
            return self.rendre(200, effort.panneau())
        if u.path in ("/api/competences", "/api/competence"): return self.competences(u.path, q)
        if u.path == "/api/visuel":                                   # une page créée par GUSTAVE : isolée, sans réseau (visuels.py)
            from . import visuels
            x = visuels.servir(q.get("id"), q.get("v", -1)) if a.get("genre") != "invite" else None
            if not x: return self.rendre(404, "<!doctype html><meta charset=utf-8><p>Cette page n'est plus là.".encode(), "text/html; charset=utf-8")
            if "surligne" in q and "garder" not in q: from . import passage; x = (x[0] + passage.SURLIGNE, x[1])
            self.regles = visuels.REGLES; return self.rendre(200, x[0], "text/html; charset=utf-8", **({"Content_Disposition": "attachment; filename*=UTF-8''" + urllib.parse.quote(x[1])} if "garder" in q else {}))
        if u.path == "/api/ecran": return self.ecran(q)
        if u.path == "/api/ecrans":
            try: ecran.permis(); return self.rendre(200, {"mode": ecran.mode(), "sorties": ecran.sorties()})
            except ecran.Pas as e: return self.rendre(503, {"erreur": str(e)})
        if u.path == "/api/etat":
            from . import cerveau as C, drive, fils
            e = G.lire_etat(); p = G.PAR_CLE.get(e.get("actif")); local = C.moteur()[1] == "gustave"; o = local and emprunt.prendre()
            if a.get("genre") == "ici": from . import puissance, tuto, version, vitesse
            return self.rendre(200, {**({"puissance": puissance.proposition(), "vitesse": vitesse.conseil(), "tuto": tuto.a_ouvrir(), "version": version.etat()["version"], "maj": version.annonce()} if a.get("genre") == "ici" else {}), "pc": socket.gethostname(), "calcule": o["nom"] if o else "", "appareil": a["nom"], "travaux": self.compte(), "voix": ecoute.possible(), "oral": bool(parole.reglage()["voix"]), "mode": fils.etat(), "ecran": ecran.mode(), "courrier": {"cle": drive.cle_publique(), "app": a["id"], "connu": bool(a.get("courrier"))} if drive.actif() and pousser.possible() and a.get("genre") != "pc" else None, "pret": not local or bool(o) or G.pret(), "message": G.message_etat() if local and not o else "", "arret": A.arrete(), "accords": [{k: d[k] for k in ("n", "t", "texte", "source", "cid")} for d in A.en_attente()], "modele": "%s, sur %s" % (o["modele"] or "Modèle", o["nom"]) if o else (p[1] if p else "") if local else C.EN_LIGNE.get(C.choix(), ("OpenJarvis",))[0]})
        if u.path == "/api/reglages":
            x = A.absence()
            return self.rendre(200, {"possible": pousser.possible(), "cle": pousser.cle_publique() if pousser.possible() else "", "push": bool(a.get("push")), "empreinte": bool(a.get("cles")), "nom": a["nom"], "id": pousser.b64(a["id"].encode()),
                                     "gestes": {k: v[0] for k, v in A.GESTES.items()}, "dossiers": dossiers(), "absence": x and dict(x, dossier=x["dossier"].replace(os.path.expanduser("~") + "/", "~/", 1))})
        if u.path == "/api/conversations":
            from . import cerveau as C, espaces_travail as ET, fils
            e = q.get("espace"); E = {x["id"] for x in ET.liste()}; e = e if e is None or e in E else ""; dans = ET.tous(); la = lambda L: [x for x in L if e is None or dans.get(x["id"], "") == e]
            if q.get("q", "").strip(): return self.rendre(200, {"liste": [dict(x, occupe=x["id"] in _fils and _fils[x["id"]].occupe) for x in la(fils.chercher(q["q"][:200]))]})
            return self.rendre(200, {"espaces": ET.liste(), "espace": e or "", "liste": la(fils.ranger([{"id": i, "titre": t, "date": int(d), "occupe": i in _fils and _fils[i].occupe} for i, t, d in C.conversations()], [i for i, x in dans.items() if e and x == e]))})
        f = (invites.fil(a, q["id"]) if a.get("genre") == "invite" else fil(q["id"])) if CID.fullmatch(q.get("id", "")) else None
        if not f: return self.rendre(404, {"erreur": "Conversation introuvable"})
        if u.path == "/api/conversation":
            from . import fils
            f.relire(); return self.rendre(200, {**({"mode": fils.etat(f), "titre": f.titre, "copie": fils.dans_copie(f.id), "deroule": fils.dans_deroule(f.id)} if a.get("genre") != "invite" else {}), "id": f.id, "occupe": f.occupe, "dossier": f.d.dossier if a.get("genre") != "invite" else "", "messages": _montrer(f.d.messages[1:] if not f.occupe else self.avant(f))})
        if u.path == "/api/image": return self.image(f, q)
        if u.path == "/api/piece": return self.piece(f, q)
        if u.path == "/api/bouge": return self.rendre(200, {"occupe": f.occupe, "n": len(f.d.messages), "file": len(f.file), "titre": f.titre or getattr(f, "nom_auto", ""), "notes": getattr(f, "notes", [])} if not f.relire() else {})
        if u.path == "/api/suivre": self.lie_suivi = a; return self.suivre(f, q)
        self.rendre(404)

    def ecran(self, q):
        """L'écran, dès qu'il a changé. « v » : l'empreinte de l'image déjà affichée ; « plein » : une capture à garder."""
        try:
            ecran.permis(); ecran.prevenir(self.nom_appareil, "voir")
            if "plein" in q: return self.rendre(200, ecran.photo(q.get("s", ""), png=True), "image/png", Content_Disposition=time.strftime('attachment; filename="Ecran %Y-%m-%d %H.%M.%S.png"'))
            r = ecran.image(q.get("s", ""), float(q.get("e", .6)), q.get("v", "")[:32])
        except ecran.Pas as e: return self.rendre(503, {"erreur": str(e)})
        except ValueError: return self.rendre(400)
        self.rendre(200, r[0], "image/jpeg", X_Vue=r[1]) if r else self.rendre(204, b"")

    def competences(self, u, q):
        """Ce que GUSTAVE sait faire : la liste, ou le texte d'une compétence."""
        from . import competences as K
        if u == "/api/competences": return self.rendre(200, {"dossier": K.dossier(), "liste": [dict({k: x[k] for k in ("id", "titre", "description", "origine", "actif", "toujours", "alerte", "version", "auteur", "licence", "declencheurs")}, a_moi=x["origine"] in ("deposee", "apprise")) for x in K.toutes()]})
        x = next((x for x in K.toutes() if x["id"] == q.get("c")), None)
        if not x: return self.rendre(404, {"erreur": "Compétence introuvable"})
        moi = x["origine"] in ("deposee", "apprise"); return self.rendre(200, {"titre": x["titre"], "texte": open(x["fichier"], encoding="utf-8", errors="replace").read() if moi else K.contenu(x), "annexes": K.annexes(x), "retours": K.retours(x["id"]), "provenance": K.provenance(x), "a_moi": moi, "alerte": x["alerte"]})

    def competence(self, c):
        from . import cerveau as C, competences as K, registre as J
        from .outils_gustave import PAR_NOM
        i, f = str(c.get("c") or ""), c.get("faire")
        try:
            if f in ("allumer", "eteindre"): K.basculer(i, f == "allumer")
            elif f in ("toujours", "parfois"): K.toujours(i, f == "toujours")
            elif f == "relue": K.relue(i); K.basculer(i, True)
            elif f == "ecrire": i = K.ecrire(str(c.get("nom") or "Compétence")[:80], str(c.get("texte") or ""), str(c.get("description") or "")[:400], str(c.get("declencheurs") or "")[:300], i=i or None)
            elif f in ("chercher", "examiner", "essayer", "installer"):
                from . import trouver_competences as TR
                if f == "chercher": return self.rendre(200, {"liste": TR.chercher(str(c.get("besoin") or "")[:120])})
                if f == "examiner": return self.rendre(200, TR.preparer(i))
                if A.arrete(): raise ValueError("Tout est arrêté")
                if f == "essayer":
                    if C.moteur()[1] == "gustave" and not emprunt.capable(): raise ValueError(G.message_etat())
                    return self.rendre(200, TR.essayer(i, str(c.get("question") or "")))
                x = TR.installer(i); p = K.provenance(x); A.noter(self.nom_appareil, "Compétence installée", "%s, %s, version %s" % (x["titre"], p.get("depot"), p.get("version", "")[:7])); return self.rendre(200, {"titre": x["titre"], "alerte": x["alerte"]})
            elif f == "oublier": K.oublier_retour(i, int(c.get("n", -1)))
            elif f == "ajouter": R = K.ajouter(str(c.get("source") or "")); A.noter(self.nom_appareil, "Compétence ajoutée", ", ".join(x["titre"] for x in R[:5])); return self.rendre(200, {"ajoutees": [x["titre"] for x in R], "alertes": sum(bool(x["alerte"]) for x in R)})
            elif f == "effacer":
                x = next((x for x in K.toutes() if x["id"] == i), None); p = x and K.racine(x)
                if not p: raise ValueError("Une compétence livrée avec GUSTAVE s'éteint, elle ne s'efface pas")
                r = J.executer(PAR_NOM["mettre_a_la_corbeille"], {"cible": p}, "Mettre à la corbeille la compétence « %s »" % x["titre"])[0] or ""
                if r.startswith(("Erreur", "Échec")): raise ValueError(r.split(" : ", 1)[-1])
            elif f == "ouvrir": S_ = __import__("xiii.systeme", fromlist=["detacher"]); S_.detacher(["xdg-open", K.dossier()])
            else: raise ValueError("Demande inconnue")
        except (ValueError, OSError) as e: return self.rendre(400, {"erreur": str(e)})
        self.rendre(200, {"c": i})

    @staticmethod
    def compte():
        from . import travaux
        return sum(x["etat"] not in travaux.FINIS for x in travaux.lire()["L"])

    def vers_pc(self, a, u, n=None):
        """/pc/ID/api/… : la même demande, faite à un PC lié. Seulement depuis une page, jamais d'un PC à un autre par un troisième."""
        m = re.fullmatch(r"/pc/([0-9a-f]{8})(/api/[a-z]+)", u.path); o = ordis.trouver(m.group(1)) if m else None
        if not o or a.get("genre") == "pc" or m.group(2) not in ordis.PERMIS or m.group(2) in ("/api/partout", "/api/pilote"): return self.rendre(404, {"erreur": "Ce PC n'est plus lié"})
        if m.group(2) == "/api/suivre": _ouverts[a["id"]] = time.time() + 3600     # la page reste ouverte tant qu'elle suit une réponse
        ordis.relayer(self, o, m.group(2) + ("?" + u.query if u.query else ""), n); m.group(2) == "/api/suivre" and _ouverts.update({a["id"]: time.time()})

    def avant(self, f):
        """Réponse en cours : la suite vient par /api/suivre, elle ne doit pas paraître deux fois."""
        return f.d.messages[1:f.base]

    def piece(self, f, q):
        """Un fichier livré dans cette conversation (livraison.py), à garder. Jamais un chemin venu de la page : un numéro."""
        try: p = f.d.messages[1 + int(q["n"])]["fichiers"][int(q["k"])]; t = os.path.getsize(p); o = open(p, "rb")
        except (ValueError, KeyError, IndexError, TypeError, OSError): return self.rendre(404, {"erreur": "Ce fichier n'est plus là"})
        with o:
            self.send_response(200); self.entetes("application/octet-stream" if "vue" not in q else GENRES.get(p.rsplit(".", 1)[-1].lower(), "application/octet-stream")); self.send_header("Content-Length", str(t))
            if "vue" not in q: self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + urllib.parse.quote(os.path.basename(p)))
            self.end_headers()
            while (b := o.read(1 << 16)): self.wfile.write(b)

    def image(self, f, q):
        """Seulement une image que GUSTAVE a annoncée dans cette conversation, ou celle dont elle vient ; jamais un chemin venu de la page."""
        from . import images
        try: n = int(q.get("n", "")); e = f.E[int(q["e"])] if n < 0 else None; p = e["f"] if e else f.d.messages[1 + n]["images"][int(q["k"])] if "k" in q else registre.MONTRE.match(f.d.messages[1 + n]["content"]).group(1); p = images.avant_de(p) if "avant" in q else p; t = os.path.getsize(p); g = GENRES[p.rsplit(".", 1)[1].lower()]; o = open(p, "rb")
        except (ValueError, KeyError, IndexError, AttributeError, TypeError, OSError): return self.rendre(404)
        with o:                                                       # un téléphone lit une vidéo par morceaux (Range)
            m = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", "")); a = int(m.group(1)) if m else 0; z = min(int(m.group(2)) if m and m.group(2) else t - 1, t - 1)
            if m and a > z: return self.rendre(416)
            self.send_response(206 if m else 200); self.entetes(g); self.send_header("Accept-Ranges", "bytes"); self.send_header("Content-Length", str(z - a + 1))
            if m: self.send_header("Content-Range", "bytes %d-%d/%d" % (a, z, t))
            self.end_headers(); o.seek(a); n = z - a + 1
            while n > 0 and (b := o.read(min(n, 1 << 16))): self.wfile.write(b); n -= len(b)

    def suivre(self, f, q):
        """Événements au fil de l'eau. « depuis » : le numéro du prochain attendu, pour reprendre après une coupure du réseau."""
        try: i = max(0, int(q.get("depuis", 0)))
        except ValueError: i = 0
        self.send_response(200); self.entetes("text/event-stream; charset=utf-8"); self.send_header("X-Accel-Buffering", "no"); self.end_headers(); vu = None; a = self.lie_suivi
        try:
            f.vus += 1
            while True:
                if a.get("genre") != "pc": _ouverts[a["id"]] = time.time()
                with f.c:
                    if i >= len(f.E) and f.brouillon in (None, vu) and f.occupe: f.c.wait(15)
                    L = [dict(e, i=k) for k, e in enumerate(f.E[i:], i)]; b = f.brouillon; fini = not f.occupe
                for e in L: e.pop("f", None); self.wfile.write(b"data: " + json.dumps(e, ensure_ascii=False).encode() + b"\n\n")
                i += len(L); vu = None if L else vu
                if b is not None and b != vu: vu = b; self.wfile.write(b"data: " + json.dumps({"t": "flux", "texte": b}, ensure_ascii=False).encode() + b"\n\n")
                elif not L: self.wfile.write(b": \n\n")               # garde la liaison ouverte
                self.wfile.flush()
                if any(e["t"] == "fin" for e in L) or (fini and not L): return
                time.sleep(.08)
        except OSError: pass                                         # téléphone en veille : la réponse continue ici
        finally: f.vus -= 1

    def do_POST(self):
        if not self.entree(True): return
        try: n = int(self.headers.get("Content-Length", "")); assert n >= 0
        except (ValueError, AssertionError): return self.rendre(400, {"erreur": "Demande illisible"})
        u = urllib.parse.urlsplit(self.path)
        if u.path.startswith("/pc/"):
            a = self.lie()
            if a and n > (FICHIER if u.path.endswith("/api/fichier") else TEXTE): return self.rendre(413, {"erreur": "Fichier de plus de 200 Mo"})
            return self.vers_pc(a, u, n) if a else None
        if u.path == "/api/fichier":
            a = self.lie(); v = a and a.get("genre") == "invite" and a["invite"]
            if not a: return
            if not 0 < n <= FICHIER: return self.rendre(413, {"erreur": "Fichier vide ou de plus de 200 Mo"})
            if v and (v["role"] != "demander" or not self.demandeur(v)): return self.rendre(403, {"erreur": "Tu peux lire ce projet, pas y déposer de fichier"})
            try:
                q_ = dict(urllib.parse.parse_qsl(u.query)); p = recevoir(q_.get("nom", ""), n, self.rfile.read, os.path.join(v["dossiers"][0], "Reçu de " + v["qui"]) if v else None, q_.get("dossier", ""), q_.get("lot", ""))
                if v: A.noter(a["nom"], "Fichier déposé", p); w, r = next(iter(invites.vues(v["dossiers"]).items())); p = w + os.path.expanduser(p)[len(r):]
                return self.rendre(200, {"chemin": p})
            except OSError: return self.rendre(507, {"erreur": "Le fichier n'est pas arrivé en entier, ou le disque du PC est plein"})
        if u.path == "/api/partout":                                 # un PC lié partage son GUSTAVE avec le nôtre (GA11), s'il est coché ici
            from . import partout
            a = self.lie()
            if not a: return
            if not partout.permis(a): return self.rendre(403, {"erreur": "À cocher aussi sur ce PC"})
            if not 0 < n <= partout.MAXI: return self.rendre(413, {"erreur": "Trop gros"})
            s, d = partout.recevoir(a, self.rfile.read(n)); return self.rendre(s, d, "application/zip" if isinstance(d, bytes) else "application/json; charset=utf-8")
        if u.path == "/api/voix":                                     # une phrase dite dans le téléphone (GS3) : transcrite ici, jamais gardée
            if not self.lie(): return
            if not 0 < n <= ecoute.MAXI * 32000: return self.rendre(413, {"erreur": "Une minute au plus"})
            try: return self.rendre(200, {"texte": ecoute.transcrire(self.rfile.read(n))})
            except ecoute.Pas as e: return self.rendre(503, {"erreur": str(e)})
        try:
            assert n <= TEXTE and self.headers.get("Content-Type", "").startswith("application/json"); c = json.loads(self.rfile.read(n) or b"{}"); assert isinstance(c, dict)
        except (ValueError, AssertionError): return self.rendre(400, {"erreur": "Demande illisible ou trop longue"})
        if u.path == "/api/dire":                                     # la réponse, lue par la voix de ce PC, pour un appareil de la personne (GU13)
            a = self.lie()
            if not a: return
            try: return self.rendre(200, parole.dire(str(c.get("texte") or "")), "audio/wav")
            except (ValueError, OSError, ImportError, RuntimeError) as e: return self.rendre(503, {"erreur": str(e)[:200]})
        if u.path == "/api/associer":
            if code_faible(c.get("ouverture")): return self.rendre(400, {"erreur": "Choisissez un code d'ouverture de six chiffres au moins, ni répétés ni qui se suivent"})
            j = associer(c.get("code", ""), c.get("nom", "")); a = appareil(j)
            if j: poser_code(a["id"], c["ouverture"]); A.noter(a["nom"], "Appareil associé")
            if not j: A.noter(self.headers.get("X-Forwarded-For", "")[:45], "Code d'association faux"); time.sleep(.5); return self.rendre(403, {"erreur": "Ce code n'est pas bon, ou il n'est plus valable. Affichez-en un autre sur le PC."})
            return self.rendre(200, {}, Set_Cookie="%s=%s; Path=/; Max-Age=31536000; Secure; HttpOnly; SameSite=Strict" % (BISCUIT, j))
        if u.path == "/api/lier":                                     # un autre PC du même compte, avec le code affiché ici (GD4)
            ip = self.headers.get("X-Forwarded-For", "")
            d = ordis.qui(ip) and utiliser_code(c.get("code", ""))        # le code d'un invité n'ouvre qu'un projet, jamais une liaison
            if not d or d.get("invite"): A.noter(ordis.qui(ip) or ip[:45], "Code d'association faux"); time.sleep(.5); return self.rendre(403, {"erreur": "Ce code n'est pas bon, ou il n'est plus valable. Affichez-en un autre sur le PC à lier."})
            try: d = ordis.accepter(c, ip)
            except ValueError as e: return self.rendre(400, {"erreur": str(e)})
            G.notifier("PC lié : " + nettoyer_nom(c.get("nom")), "Il peut parler au GUSTAVE de ce PC, et l'inverse. Ce n'est pas vous ? Retirez-le dans GUSTAVE › Réglages › Téléphone et accès à distance."); A.noter(nettoyer_nom(c.get("nom")), "PC lié"); return self.rendre(200, d)
        if u.path in ("/api/defi", "/api/ouvrir", "/api/code", "/api/quitter"): return self.porte(u.path, c)
        a = self.lie()
        if not a: return
        if u.path == "/api/video":                                    # un PC lié sans carte graphique demande une vidéo au nôtre (videos.py)
            from . import videos
            return videos.preter(self, a["nom"], c) if a.get("genre") == "pc" else self.rendre(403, {"erreur": "Refusé"})
        if u.path == "/api/pilote":                                   # un PC lié pilote celui-ci, s'il l'a permis (pilotage.py)
            from . import pilotage
            if a.get("genre") != "pc": return self.rendre(403, {"erreur": "Refusé"})
            try: return self.rendre(200, pilotage.servir(a["nom"], c))
            except ValueError as e: return self.rendre(400, {"erreur": str(e)})
        if u.path == "/api/modele":                                   # un PC lié emprunte notre modèle (emprunt.py)
            return emprunt.preter(self, a["nom"], c) if a.get("genre") == "pc" else self.rendre(403, {"erreur": "Refusé"})
        if u.path == "/api/verrouiller": _ouverts.pop(a["id"], None); return self.rendre(200)
        if u.path in ("/api/push", "/api/cle", "/api/absence", "/api/arret", "/api/courrier"): return self.regler(u.path, a, c)
        if u.path == "/api/accord":
            if not A.repondre(c.get("n"), c.get("ok") is True): return self.rendre(404, {"erreur": "Cette demande n'attend plus de réponse"})
            A.noter(self.nom_appareil, "Accord donné" if c.get("ok") is True else "Accord refusé", (A._lire(A._f("accords", c["n"] + ".json")) or {}).get("texte", "").split("\n")[0]); return self.rendre(200)
        if u.path in ("/api/travaux", "/api/reveil", "/api/avis"): return self.confier(u.path, a, c)
        cid = str(c.get("id") or "")
        if u.path == "/api/competence": return self.competence(c)
        if u.path == "/api/effort" and a.get("genre") != "invite":
            from . import effort
            try: r = effort.ordonner(c)
            except ValueError as e: return self.rendre(400, {"erreur": str(e)})
            A.noter(self.nom_appareil, "Réglage", "réflexion %s%s" % (effort.nom(r["niveau"]).lower(), ", ALPHA allumé" if r["alpha"] else "")); return self.rendre(200, r)
        if u.path == "/api/dossiers":
            f = fil(cid) if CID.fullmatch(cid) else None
            if not f or f.occupe: return self.rendre(409, {"erreur": "GUSTAVE répond, réessaie juste après"})
            try: f.travailler(str(c.get("dossier") or "")); return self.rendre(200, {"dossier": f.d.dossier})
            except ValueError as e: return self.rendre(400, {"erreur": str(e)})
        if u.path == "/api/main":
            try: ecran.permis("main"); ecran.prevenir(self.nom_appareil, "main"); ecran.agir(c.get("g") if isinstance(c.get("g"), list) else [], str(c.get("s") or "")); return self.rendre(200)
            except ecran.Pas as e: return self.rendre(503, {"erreur": str(e)})
        if a.get("genre") == "invite":
            if u.path == "/api/demander": A.noter(a["nom"], "Demande", str(c.get("texte") or "")); return self.demander(cid, c, a)
            f = invites.fil(a, cid) if CID.fullmatch(cid) else None
            if f and u.path == "/api/arreter": f.d.arret.arreter(); return self.rendre(200)
            return self.rendre(404, {"erreur": "Conversation introuvable"})
        if u.path == "/api/demander":
            f = _fils.get(cid); A.noter(self.nom_appareil, "Demande", "" if c.get("prive") or f and f.d.prive else str(c.get("texte") or "")); return self.demander(cid, c)
        if u.path == "/api/conversation" and c.get("faire") == "defaut": return self.rendre(200)         # d'une ancienne page : la liste générale se règle désormais dans les réglages, sur le PC
        f = fil(cid) or _fils.get(cid) if CID.fullmatch(cid) else None
        if not f: return self.rendre(404, {"erreur": "Conversation introuvable"})
        if u.path == "/api/arreter": f.file.clear(); f.montrer_file(); f.d.arret.arreter(); return self.rendre(200)
        if u.path == "/api/file":
            try: return self.rendre(200, {"texte": f.passer(str(c.get("faire")), c.get("n"))})
            except ValueError as e: return self.rendre(409, {"erreur": str(e)})
        if u.path == "/api/choisir": return self.rendre(200) if f.repondre(c.get("n"), c.get("valeur")) else self.rendre(404, {"erreur": "Cette question n'attend plus de réponse"})
        if u.path == "/api/conversation": return self.conversation(f, c)
        if u.path == "/api/apprendre":
            from . import apprendre
            try: return self.rendre(200, apprendre.ordonner(f, c))
            except (ValueError, TypeError) as e: return self.rendre(400, {"erreur": str(e)})
        self.rendre(404)

    def conversation(self, f, c):
        """Ce qu'on fait d'une conversation : qui y répond, reprendre une question, changer de version, renommer, effacer."""
        from . import fils, renfort as RF
        q = c.get("faire"); n = c.get("n") if isinstance(c.get("n"), int) else -1
        if q == "archiver": fils.archiver(f.id, c.get("on") is True); return self.rendre(200)
        if q == "classer": return self.rendre(200, {"dossier": fils.classer(f.id, c.get("nom"))})
        if q == "espace":
            from . import espaces_travail as ET
            try: ET.mettre(f.id, str(c.get("espace") or "")); return self.rendre(200)
            except ValueError as e: return self.rendre(400, {"erreur": str(e)})
        if q == "dossier": fils.renommer_dossier(str(c.get("nom")), c.get("neuf")); return self.rendre(200)
        if q == "epingler": fils.epingler(f.id, c.get("on") is True); return self.rendre(200)
        if f.occupe and q != "renommer": return self.rendre(409, {"erreur": "GUSTAVE répond, réessaie juste après"})
        try:
            f.relire()
            if q == "fusionner": return self.rendre(200, {"id": fils.fusionner(f, c.get("avec"))})
            if q in ("passage", "passage_annuler"):
                from . import passage
                if q == "passage" and A.arrete(): return self.rendre(409, {"erreur": "Tout est arrêté. Appuyez sur Reprendre pour continuer."})
                return self.rendre(200, passage.changer(f, n, c.get("choisi"), c.get("remarque")) if q == "passage" else passage.annuler(f, n))
            if q == "regler": fils.regler(f, c)
            elif q == "version": fils.version(f, n, c.get("rang"))
            elif q == "renommer": fils.renommer(f, c.get("titre"))
            elif q == "effacer": fils.effacer(f); return self.rendre(200)
            elif q == "reprendre":
                if A.arrete(): return self.rendre(409, {"erreur": "Tout est arrêté. Appuyez sur Reprendre pour continuer."})
                t = fils.reprendre(f, n, str(c.get("texte") or "")); f.d.force = c["par"] if c.get("par") in (*RF.IA, "hybride", "gustave") else ""; f.demander(t)          # « Avec Claude » : pour cette question seulement
            else: raise ValueError("Demande inconnue")
        except (ValueError, OSError) as e: return self.rendre(400, {"erreur": str(e)})
        self.rendre(200, {"id": f.id, "mode": fils.etat(f), "titre": f.titre})

    def porte(self, u, c):
        """Ce qu'une page encore fermée peut faire : s'ouvrir, choisir son premier code, ou se retirer."""
        a = self.lie(True)
        if not a: return
        if u == "/api/quitter": retirer(a["id"]); _ouverts.pop(a["id"], None); A.noter(a["nom"], "Appareil retiré"); return self.rendre(200, {}, Set_Cookie=BISCUIT + "=; Path=/; Max-Age=0; Secure; HttpOnly; SameSite=Strict")
        if u == "/api/defi": return self.rendre(200, {"defi": defi(a)})
        if u == "/api/code":
            if a.get("code") and not ouvert(a): return self.rendre(423, {"erreur": "", "code": True, "empreinte": [], "attente": 0})
            if code_faible(c.get("code")): return self.rendre(400, {"erreur": "Six chiffres au moins, ni répétés ni qui se suivent"})
            poser_code(a["id"], c["code"]); return self.rendre(200)
        if time.time() < a.get("bloque", 0): return self.rendre(429, {"erreur": "Trop de codes faux. Réessayez dans %d min." % max(1, round((a["bloque"] - time.time()) / 60))})
        if "signature" in c:
            k = next((x for x in a.get("cles", []) if x["id"] == c.get("cle")), None); d = relever(a)
            if not k or not d or not pousser.verifier(k["der"], c.get("client"), c.get("donnees"), c["signature"], "webauthn.get", d, self.headers["Origin"]): return self.rendre(403, {"erreur": "Empreinte non reconnue. Tapez le code."})
        elif not isinstance(c.get("code"), str) or not bon_code(a, c["code"]): return self.rendre(403, {"erreur": rate(a)})
        _ouverts[a["id"]] = time.time()
        if a.get("rates"): changer(a["id"], rates=0, bloque=0)
        self.rendre(200)

    def regler(self, u, a, c):
        try:
            if u == "/api/courrier":
                from . import drive
                changer(a["id"], courrier=drive.cle_appareil(c.get("cle")))
            elif u == "/api/push": changer(a["id"], push=pousser.abonnement(c["abonnement"]) if c.get("abonnement") else None)
            elif u == "/api/cle":
                if c.get("retirer"): changer(a["id"], cles=[]); return self.rendre(200)
                d = relever(a)
                if not d or not CID.fullmatch(str(c.get("id")).replace("=", "")[:40] or "?") or len(str(c.get("id"))) > 400 or not pousser.verifier(c.get("der"), c.get("client"), c.get("donnees"), None, "webauthn.create", d, self.headers["Origin"]): raise ValueError("Cet appareil n'a pas pu enregistrer l'empreinte")
                changer(a["id"], cles=[{"id": c["id"], "der": c["der"]}])
            elif u == "/api/absence":
                if c.get("fin"): A.finir_absence(); A.noter(a["nom"], "Autorisation d'absence retirée")
                else:
                    A.autoriser_absence(c.get("dossier", ""), c.get("gestes") or [], float(c.get("heures", 0))); x = A.absence(); A.noter(a["nom"], "Autorisation d'absence", x["dossier"])
                    G.notifier("Autorisation d'absence", "%s peut changer des fichiers dans %s sans redemander, jusqu'au %s." % ("GUSTAVE", os.path.basename(x["dossier"]), time.strftime("%d/%m à %H:%M", time.localtime(x["fin"]))))
            elif c.get("reprendre"): A.reprendre(); A.noter(self.nom_appareil, "Reprise")
            else: A.arreter_tout(); arreter_fils(); A.noter(self.nom_appareil, "Tout arrêter"); G.notifier("GUSTAVE est arrêté", "Demandé depuis %s." % self.nom_appareil)
        except (ValueError, TypeError, KeyError) as e: return self.rendre(400, {"erreur": str(e) if type(e) is ValueError and " " in str(e) and "float" not in str(e) else "Réglage refusé"})
        self.rendre(200)

    def confier(self, u, a, c):
        """La file de travaux (GD6), le réveil d'un PC (GD4), et les avis d'un PC lié pour les téléphones de celui-ci."""
        from . import travaux as T
        try:
            if u == "/api/reveil":
                if a.get("genre") == "pc": ordis.appel_reveil(c.get("cartes") or [])
                else: ordis.reveiller(str(c.get("pc"))); A.noter(a["nom"], "Réveil", ordis.trouver(str(c.get("pc")))["nom"])
            elif u == "/api/avis":
                o = next((o for o in ordis.lire() if o["hote"] == a.get("hote")), None)
                if not o: return self.rendre(404)
                m = re.fullmatch(r"/#([\w-]{1,40})", str(c.get("lien"))); pousser.envoyer("%s : %s" % (o["nom"], str(c.get("titre"))[:60]), str(c.get("texte"))[:300], "/#pc." + o["id"] + ("." + m.group(1) if m else ""), relais=False)
            elif "ajouter" in c:
                J = c.get("fichiers") or []
                if not isinstance(c["ajouter"], list) or not isinstance(J, list) or len(J) > 10 or not all(isinstance(x, str) for x in J): raise ValueError("Écrivez une demande")
                I = T.ajouter(c["ajouter"], self.nom_appareil, J); A.noter(self.nom_appareil, "Travail ajouté", " ; ".join(str(x) for x in c["ajouter"])); return self.rendre(200, {"ids": I})
            elif not T.ordonner(str(c.get("ordre")), str(c.get("travail") or "")): return self.rendre(409, {"erreur": "Ce travail a changé entre-temps"})
        except (ValueError, TypeError) as e: return self.rendre(400, {"erreur": str(e) if " " in str(e) else "Demande refusée"})
        self.rendre(200)

    @staticmethod
    def demandeur(v):
        """Le propriétaire n'a ni tout arrêté, ni mis GUSTAVE en lecture seule, et le dossier est toujours là."""
        from . import registre
        return not A.arrete() and not registre.lecture_seule() and os.path.isdir(v["dossiers"][0])

    def demander(self, cid, c, invite=None):
        t = c.get("texte"); J = c.get("fichiers") or []
        if not isinstance(t, str) or not isinstance(J, list) or len(J) > 10 or not all(isinstance(x, str) for x in J) or not (t.strip() or J): return self.rendre(400, {"erreur": "Écrivez une demande"})
        if cid and not CID.fullmatch(cid): return self.rendre(400, {"erreur": "Conversation incorrecte"})
        if A.arrete(): return self.rendre(409, {"erreur": "Tout est arrêté. Appuyez sur Reprendre pour continuer." if not invite else "Le propriétaire a mis GUSTAVE à l'arrêt"})
        if invite and invites.occupe(): return self.rendre(429, {"erreur": "GUSTAVE répond déjà à un invité. Réessaie dans un instant."})
        from . import cerveau as C
        if C.moteur()[1] == "gustave" and not emprunt.capable(): return self.rendre(503, {"erreur": G.message_etat()})
        with _verrou:
            if cid.startswith("prog-"): cid = ""                     # le compte rendu d'une tâche programmée reste tel quel
            neuf = cid or datetime.datetime.now().strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2); f = invites.fil(invite, neuf, not cid) if invite else fil(neuf, not cid)
            if not f: return self.rendre(404, {"erreur": "Conversation introuvable"})
            if f.occupe:
                if invite or len(f.file) > 9: return self.rendre(409, {"erreur": "GUSTAVE répond déjà ici"})
                f.file.append("\n".join([t.strip() or "Voici un fichier."] + ["Fichier joint : " + x[:300] for x in J])); f.montrer_file()
                if c.get("quand") == "maintenant": f.passer("maintenant", len(f.file) - 1)
                return self.rendre(200, {"id": f.id, "attend": len(f.file)})
            if sum(x.occupe and not x.attend for x in _fils.values()) >= 2: return self.rendre(429, {"erreur": "GUSTAVE répond déjà à deux conversations"})
            if not invite and not cid and c.get("espace"):
                from . import espaces_travail as ET
                try: ET.mettre(f.id, str(c["espace"]))
                except ValueError as e: return self.rendre(400, {"erreur": str(e)})
                c.get("dossier") is None and c.update(dossier=ET.dossier(str(c["espace"])))
            if not invite and not cid and c.get("dossier"):
                try: f.travailler(str(c["dossier"]))
                except ValueError as e: return self.rendre(400, {"erreur": str(e)})
            if not invite and not cid:
                from . import fils
                try:
                    fils.regler(f, {k: c[k] for k in ("avec", "equipe", "sans", "plan", "prive") if k in c})
                    if isinstance(c.get("projet"), dict): from . import projet_ia; x = projet_ia.creer(f.id, c["projet"].get("nom"), c["projet"].get("dossier")); f.titre = x["nom"]; f.d.dossier = x["dossier"]
                except ValueError as e: return self.rendre(400, {"erreur": str(e)})
            from . import parle
            f.oral = c.get("oral") is True; f.coupe = parle.coupee(c.get("coupe")) if f.oral else ""; f.demander("\n".join([t.strip() or "Voici un fichier."] + ["Fichier joint : " + x[:300] for x in J]))
        self.rendre(200, {"id": f.id})

def arreter_fils():
    for f in list(_fils.values()):
        if f.occupe: f.d.arret.arreter()

class Serveur(http.server.ThreadingHTTPServer):
    daemon_threads = True; allow_reuse_address = True
    def handle_error(self, *_a): pass

def ouvrir(port=None):
    try: s = Serveur(("127.0.0.1", liaison.PORT if port is None else port), Porte)
    except OSError: return None
    threading.Thread(target=s.serve_forever, daemon=True).start(); return s

def veiller():
    """La porte suit l'interrupteur des réglages, sans redémarrer GUSTAVE."""
    def boucle():
        s = None
        while True:
            on = bool(G.reglage().get("distance"))
            if A.arrete(): arreter_fils()                             # demandé depuis Paramètres
            if on and not s: s = ouvrir()
            elif not on and s: s.shutdown(); s.server_close(); s = None
            time.sleep(3)
    threading.Thread(target=boucle, daemon=True).start()
