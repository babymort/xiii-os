# OS XIII — mode Backup : déchargement des cartes et disques.
# Quand un support est branché, dans n'importe quel mode : une fenêtre propose la copie, ou elle démarre seule, ou rien (Paramètres ›
# Clés, cartes et disques). Copie vers le disque choisi, reconnu par son identifiant : <destination>/<nom du transfert>/<support>,
# empreinte calculée pendant la copie, relecture et vérification de chaque fichier copié, rapport texte + MHL,
# fichier BACKUPO (.xiii.json) pour la Suite XIII, progression lumineuse dans la barre des tâches.
# Application développée par Matthieu Lamotte.
import os, json, time, subprocess, hashlib, threading, datetime, socket, getpass, shutil
from gi.repository import Gtk, Gio, GLib
from . import config, systeme as S
try:
    import xxhash
except ImportError:
    xxhash = None

BLOC = 8 * 1024 * 1024
TAG = {"xxh64": "xxhash64be", "md5": "md5", "sha256": "sha256"}
BASES = ("/media/", "/run/media/", "/mnt/")
MEDIA = (".mov", ".mxf", ".mp4", ".m4v", ".ari", ".arx", ".r3d", ".braw", ".crm", ".dng", ".mts", ".m2ts", ".avi", ".mkv", ".wav", ".bwf", ".mp3", ".aif", ".aiff", ".insv", ".lrv",
         ".jpg", ".jpeg", ".heic", ".cr2", ".cr3", ".nef", ".arw", ".raf")
EN_COURS = ("attente", "copie", "verification")
INDEX = os.path.join(GLib.get_user_data_dir(), "xiii", "rushes-copies.json")      # {support: {fichier: [taille, date, [[disque, chemin sur ce disque]]]}}

def hacheur(algo):
    if algo == "xxh64" and xxhash: return xxhash.xxh64()
    return hashlib.new("md5" if algo == "xxh64" else algo)

# ---------------------------------------------------------------------- disques
def disque_de(chemin):
    """Le disque qui contient ce dossier : identifiant (UUID), source et point de montage."""
    p = chemin
    while p != os.path.dirname(p) and not os.path.exists(p): p = os.path.dirname(p)
    try: d = json.loads(subprocess.run(["findmnt", "-J", "-o", "UUID,SOURCE,TARGET", "-T", p], capture_output=True, text=True, timeout=5).stdout)["filesystems"][0]
    except Exception: return None
    return {"uuid": d.get("uuid") or "", "source": d.get("source") or "", "point": d.get("target") or "/"}

def point_de(d):
    """Où ce disque est monté en ce moment (None s'il n'est pas branché) : il est reconnu même s'il change de nom de dossier."""
    try: L = subprocess.run(["findmnt", "-rn", "-o", "TARGET", "-S", ("UUID=" + d["uuid"]) if d.get("uuid") else d["source"]], capture_output=True, text=True, timeout=5).stdout.split("\n")
    except Exception: return None
    L = [x.replace("\\x20", " ") for x in L if x]
    return d["point"] if d["point"] in L else L[0] if L and d.get("uuid") else None

def contient_medias(p, limite=2.0):
    """Vrai dès qu'un fichier de caméra, de son ou une photo est trouvé (réponse en 2 secondes au plus)."""
    fin = time.time() + limite
    for _d, ds, fs in os.walk(p):
        ds[:] = [x for x in ds if not x.startswith(".")]
        if any(f.lower().endswith(MEDIA) and not f.startswith(".") for f in fs): return True
        if time.time() > fin: return False
    return False

def lire_index():
    try: return json.load(open(INDEX))
    except Exception: return {}

class Annule(Exception): pass

class Moteur:
    """Un seul moteur pour tout le bureau : il fonctionne quel que soit le mode affiché."""
    def __init__(self, shell, ecouter=True):
        self.shell = shell; self.transferts = []; self.fenetre = None; self.notifieurs = {}
        self._tour = threading.Lock()                       # une copie à la fois : plus rapide qu'à plusieurs sur le même disque
        c = shell.cfg
        self.nom = c.get("backup_nom", ""); self.algo = c.get("backup_algo", "xxh64")
        self.mon = Gio.VolumeMonitor.get()
        if ecouter: self.mon.connect("mount-added", self.branche)       # le bureau seulement, pas Paramètres
        self._vu = {}

    @property
    def auto(self): return self.branchement() == "auto"
    def branchement(self):
        """Quand une carte ou un disque est branché : « demander » (fenêtre), « auto » (copie sans question) ou « rien »."""
        v = self.shell.cfg.get("backup_branchement")
        return v if v in ("demander", "auto", "rien") else ("auto" if self.shell.cfg.get("backup_auto") else "demander")

    # ------------------------------------------------------------------ destinations
    def cible(self, n=1):
        """La destination n (1 ou 2) : {"chemin", "nom", "present", "libre"} ; None pour une deuxième copie non choisie."""
        c = self.shell.cfg; k = "backup_destination" + ("2" if n == 2 else "")
        d, q = c.get(k) or "", c.get(k + "_disque") or None
        if not d:
            if n == 2: return None
            pj = c.get("projet_actif"); m = os.path.expanduser("~")
            d = os.path.join(m, "XIII", pj, "01_Rushes") if pj else os.path.join(m, "Rushes"); r = {"chemin": d, "nom": "Ce PC", "present": True}
        elif q:
            pt = point_de(q); r = {"chemin": os.path.normpath(os.path.join(pt, q["rel"])) if pt else d, "nom": q.get("nom") or os.path.basename(d), "present": bool(pt)}
        else:                                               # réglage d'avant : un dossier sous /media sans disque monté n'est pas une destination
            hors = d.startswith(BASES); x = disque_de(d) if hors else None
            r = {"chemin": d, "nom": os.path.basename(d.rstrip("/")) or d, "present": not hors or bool(x and x["point"].startswith(BASES))}
        x = r["chemin"]
        while x != os.path.dirname(x) and not os.path.exists(x): x = os.path.dirname(x)
        try: r["libre"] = shutil.disk_usage(x).free if r["present"] else 0
        except OSError: r["libre"] = 0
        return r

    def destination(self):
        r = self.cible(1)
        if not r["present"]: return None
        try: os.makedirs(r["chemin"], exist_ok=True)
        except OSError: return None
        return r["chemin"]

    def destination2(self):
        """Deuxième copie (disque navette, NAS…) : facultative."""
        r = self.cible(2)
        return r["chemin"] if r and r["present"] else None

    def poser_destination(self, chemin, n=1, nom=None):
        """Retient le disque lui-même (UUID), pas seulement le dossier : jamais de copie ailleurs si ce disque n'est pas branché."""
        k = "backup_destination" + ("2" if n == 2 else ""); q = None
        if chemin:
            q = disque_de(chemin)
            if q: q.update(rel=os.path.relpath(chemin, q["point"]), nom=nom or (os.path.basename(q["point"]) if q["point"].startswith(BASES) else os.path.basename(chemin.rstrip("/"))))
        config.modifier(_histo=False, **{k: chemin or "", k + "_disque": q}); self.shell.cfg.update({k: chemin or "", k + "_disque": q})

    def dossier_sur(self, point):
        """Dossier des rushes proposé sur un disque choisi dans la liste."""
        pj = self.shell.cfg.get("projet_actif")
        return os.path.join(point, "Rushes", pj.replace("/", "-")) if pj else os.path.join(point, "Rushes")

    def _choisir(self, n, titre, apres):
        dlg = Gtk.FileDialog(title=titre)
        def fini(d, res):
            try: f = d.select_folder_finish(res).get_path()
            except Exception: f = None
            if f: self.poser_destination(f, n)
            if apres: GLib.timeout_add(300, lambda: (apres(), False)[1])
        dlg.select_folder(None, None, fini)
    def choisir_destination(self, apres=None): self._choisir(1, "Dossier de destination des rushes", apres)
    def choisir_destination2(self, apres=None): self._choisir(2, "Deuxième copie des rushes (disque navette, NAS…)", apres)

    def set_nom(self, n): self.nom = n; config.modifier(_histo=False, backup_nom=n)
    def set_branchement(self, v): self.shell.cfg["backup_branchement"] = v; config.modifier(_histo=False, backup_branchement=v)
    def set_algo(self, a): self.algo = a; config.modifier(_histo=False, backup_algo=a)
    def regle(self, s, v):
        """Réponse retenue pour ce disque : « copier », « ignorer », ou None pour redemander."""
        R = dict(self.shell.cfg.get("backup_regles") or {}); R.pop(s["id"], None)
        if v: R[s["id"]] = {"nom": s["nom"], "regle": v}
        self.shell.cfg["backup_regles"] = R; config.modifier(_histo=False, backup_regles=R)

    # ------------------------------------------------------------------ supports
    def support(self, m):
        r = m.get_root(); p = r.get_path() if r else None
        if not p or not p.startswith(BASES): return None
        try: st = os.statvfs(p); util = (st.f_blocks - st.f_bfree) * st.f_frsize; libre = st.f_bavail * st.f_frsize
        except OSError: util = libre = 0
        return {"nom": m.get_name(), "chemin": p, "utilise": util, "libre": libre, "amovible": bool(m.can_eject() or m.can_unmount()), "mount": m, "id": self.identifiant(p, m.get_name())}

    def identifiant(self, p, nom):
        if p not in self._vu: self._vu[p] = (disque_de(p) or {}).get("uuid") or "nom:" + nom
        return self._vu[p]

    def supports(self):
        L = [x for x in (self.support(m) for m in self.mon.get_mounts()) if x]
        ici = {x["chemin"] for x in L}; self._vu = {k: v for k, v in self._vu.items() if k in ici}      # un autre disque peut reprendre le même dossier
        if S.DEMO and not L:
            L = [{"nom": "CARTE_A001", "chemin": "/media/demo/CARTE_A001", "utilise": 238e9, "libre": 18e9, "amovible": True, "mount": None, "id": "demo"}]
        return L

    def est_destination(self, s):
        """Le disque qui reçoit les rushes (ou les sauvegardes d'OS XIII) n'est jamais copié lui-même."""
        for n in (1, 2):
            q = self.shell.cfg.get("backup_destination%s_disque" % ("2" if n == 2 else "")); r = self.cible(n)
            if q and q.get("uuid") and q["uuid"] == s["id"]: return True
            if r and (r["chemin"] + "/").startswith(s["chemin"].rstrip("/") + "/"): return True
        try: return any(str(d.get("depot", "")).startswith(s["chemin"].rstrip("/") + "/") for d in json.load(open(os.path.expanduser("~/.config/xiii/sauvegarde.json"))).get("destinations", []))
        except Exception: return False

    def branche(self, mon, m):
        s = self.support(m)
        if s: self._vu.pop(s["chemin"], None); GLib.timeout_add(900, lambda: (self.examiner(self.support(m) or s), False)[1])

    def annoncer(self, chemin, notifier):
        """Le bureau vient de monter ce support : sa notification attend la décision (examiner), 3 secondes au plus."""
        self.notifieurs[chemin] = notifier
        def secours():
            fn = self.notifieurs.pop(chemin, None)
            if fn: fn()
            return False
        GLib.timeout_add(4000, secours)

    def examiner(self, s):
        """Décide quoi faire du support branché. Sinon, la notification habituelle « Support branché » s'affiche."""
        def ordinaire():
            fn = self.notifieurs.pop(s["chemin"], None)
            if fn: fn()
        mode = self.branchement(); r = ((self.shell.cfg.get("backup_regles") or {}).get(s["id"]) or {}).get("regle")
        if mode == "rien" or r == "ignorer" or self.est_destination(s): return ordinaire()
        def suite(medias):
            medias = medias is True
            if not (medias or r == "copier" or self.shell.cfg.get("mode_bureau") == "backup"): return ordinaire()
            self.notifieurs.pop(s["chemin"], None)
            if r == "copier" or (mode == "auto" and medias):
                ok, pourquoi = self.demarrer(s)
                if ok: return
                self.avis("Copie impossible : " + s["nom"], pourquoi)
            self.demander(s)
        S.en_fond(contient_medias, suite, s["chemin"])

    def demander(self, s):
        from .dechargement import Fenetre
        if not self.fenetre: self.fenetre = Fenetre(self)
        self.fenetre.ajouter(s)

    def avis(self, titre, corps=""):
        S.detacher(["notify-send", "-a", "Backup", "-i", "media-flash", titre, corps])

    # ------------------------------------------------------------------ transfert
    def lister(self, src):
        """Tous les fichiers du support : (chemin, taille, date) ; et ceux qui n'ont pas pu être lus."""
        L, ko = [], []
        def erreur(e): ko.append(os.path.relpath(getattr(e, "filename", None) or src, src))
        for d, ds, fs in os.walk(src, onerror=erreur):
            ds[:] = sorted(x for x in ds if not x.startswith(".") and x not in ("System Volume Information", "$RECYCLE.BIN", "lost+found"))
            for f in sorted(fs):
                if f.startswith("."): continue
                p = os.path.join(d, f)
                try: st = os.stat(p); L.append((p, st.st_size, int(st.st_mtime)))
                except OSError: ko.append(os.path.relpath(p, src))
        return L, ko

    def nouveaux(self, s, fichiers, racines, index=None):
        """Fichiers qui n'ont pas encore une copie vérifiée dans chaque destination."""
        I = (index if index is not None else lire_index()).get(s["id"], {}); N = []; disques = [(r, disque_de(r) or {"uuid": "", "source": "", "point": "/"}) for r in racines]
        for p, n, t in fichiers:
            e = I.get(os.path.relpath(p, s["chemin"]))
            if not e or e[0] != n or abs(e[1] - t) > 2: N.append((p, n, t)); continue
            def la(r, q):
                for u, rel in e[2]:
                    x = os.path.normpath(os.path.join(q["point"], rel))
                    if u == (q["uuid"] or q["source"]) and x.startswith(r.rstrip("/") + "/") and os.path.exists(x) and os.path.getsize(x) == n: return True
                return False
            if not all(la(r, q) for r, q in disques): N.append((p, n, t))
        return N

    def analyser(self, s):
        """Pour la fenêtre : ce que contient le support et ce qu'il reste à copier."""
        F, ko = self.lister(s["chemin"]); R = [r["chemin"] for r in (self.cible(1), self.cible(2)) if r and r["present"]]
        N = self.nouveaux(s, F, R) if R else F
        return {"fichiers": len(F), "octets": sum(x[1] for x in F), "nouveaux": len(N), "a_copier": sum(x[1] for x in N), "illisibles": len(ko)}

    def demarrer(self, s):
        """Lance la copie. Renvoie (lancée ?, raison du refus)."""
        s = dict(s); s.setdefault("id", "nom:" + s["nom"])
        if any(t["source"] == s["chemin"] and t["etat"] in EN_COURS for t in self.transferts): return False, "ce support est déjà en cours de copie"
        for n in (1, 2):
            r = self.cible(n)
            if r and not r["present"]: return False, "branchez « %s », le disque choisi pour %s" % (r["nom"], "les rushes" if n == 1 else "la deuxième copie")
        if self.est_destination(s): return False, "« %s » est le disque qui reçoit les rushes" % s["nom"]
        d1 = self.destination()
        if not d1: return False, "la destination « %s » refuse l'écriture" % self.cible(1)["nom"]
        nom_tr = (self.nom or datetime.datetime.now().strftime("%Y-%m-%d")).strip().replace("/", "-")
        t = {"source": s["chemin"], "nom_support": s["nom"], "id": s["id"], "racines": [x for x in (d1, self.destination2()) if x], "etat": "attente", "fraction": 0.0, "texte": "En attente…",
             "algo": self.algo, "nom_transfert": nom_tr, "debut": time.time(), "mount": s.get("mount"), "annule": False}
        t["dossier"] = os.path.join(t["racines"][0], nom_tr, s["nom"].replace("/", "-")); t["dossier2"] = None
        self.transferts.append(t)
        threading.Thread(target=self._copier, args=(t,), daemon=True).start()
        return True, ""

    def annuler(self, t): t["annule"] = True

    def _dossier(self, base, src, fichiers):
        """Dossier du support ; un autre (« _2 ») seulement si une copie différente y porte déjà les mêmes noms (carte reformatée)."""
        i, d = 2, base
        while any(os.path.exists(q) and os.path.getsize(q) != n for q, n in ((os.path.join(d, os.path.relpath(p, src)), n) for p, n, _t in fichiers)) or \
              any(os.path.exists(q) and abs(int(os.path.getmtime(q)) - m) > 2 for q, m in ((os.path.join(d, os.path.relpath(p, src)), m) for p, _n, m in fichiers)):
            d = "%s_%d" % (base, i); i += 1
        return d

    def _copier(self, t):
        with self._tour:
            veille = None
            try: veille = subprocess.Popen(["systemd-inhibit", "--what=sleep:idle:shutdown", "--who=OS XIII", "--why=Copie des rushes en cours", "sleep", "infinity"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError: pass
            try: self._copier_vraiment(t)
            finally:
                if veille: veille.terminate(); veille.wait()

    def _copier_vraiment(self, t):
        src, algo = t["source"], t["algo"]; lignes = []; fini = {}
        if t["annule"]: t["etat"] = "annule"; t["texte"] = "Copie annulée."; return
        t["etat"] = "copie"; t["texte"] = "Lecture du support…"; t["debut"] = time.time()
        try:
            tous, illisibles = self.lister(src)
            fichiers = self.nouveaux({"id": t["id"], "chemin": src}, tous, t["racines"]); t["deja"] = len(tous) - len(fichiers)
            if not fichiers and not illisibles:
                t["etat"] = "fini"; t["fraction"] = 1; t["rien"] = True
                t["texte"] = ("Rien de nouveau : les %d fichiers ont déjà une copie vérifiée." % len(tous)) if tous else "Ce support est vide."
                return self._fin_sans_copie(t)
            besoin = sum(n for _p, n, _t in fichiers); libres = {}
            for r in t["racines"]:
                os.makedirs(r, exist_ok=True); u = shutil.disk_usage(r).free; k = os.stat(r).st_dev; a, _b = libres.get(k, (0, 0)); libres[k] = (a + besoin, u)
            for a, u in libres.values():
                if a + 200 * 1024 ** 2 > u: raise OSError("place insuffisante : il faut %s, il reste %s" % (S.humain(a), S.humain(u)))
            cibles = [self._dossier(os.path.join(r, t["nom_transfert"], t["nom_support"].replace("/", "-")), src, fichiers) for r in t["racines"]]
            t["dossier"] = cibles[0]; t["dossier2"] = cibles[1] if len(cibles) > 1 else None; deux = len(cibles) > 1
            total = besoin * (2 * len(cibles)) or 1; fait = [0]; t0 = time.time()
            def avance(n, etape):
                if t["annule"]: raise Annule()
                fait[0] += n; dt = max(.1, time.time() - t0); v = fait[0] / dt; reste = max(0, total - fait[0]) / max(1, v)
                t["fraction"] = min(1, fait[0] / total); t["etape"], t["vitesse"], t["reste"] = etape, v, reste
                t["texte"] = "%s %d %% · %s/s · reste %s" % (etape, 100 * t["fraction"], S.humain(v), "%d min %02d" % (reste // 60, reste % 60))
                if int(t["fraction"] * 100) != getattr(self, "_pc", -1):
                    self._pc = int(t["fraction"] * 100); S.progres("xiii-modes.desktop", t["fraction"])
            for c in cibles: os.makedirs(c, exist_ok=True)
            for p, taille, date in fichiers:                    # 1. copie (une ou deux destinations, source lue une seule fois) + empreinte
                rel = os.path.relpath(p, src); qs = [os.path.join(c, rel) for c in cibles]
                for q in qs: os.makedirs(os.path.dirname(q), exist_ok=True)
                h = hacheur(algo); sorties = [open(q + ".xiii-partiel", "wb") for q in qs]; lu = 0; rate = None
                try:
                    try: a = open(p, "rb")
                    except OSError as e: a = None; rate = e
                    while a:
                        try: x = a.read(BLOC)
                        except OSError as e: rate = e; break
                        if not x: break
                        h.update(x); lu += len(x)
                        for b in sorties: b.write(x)
                        avance(len(x) * len(sorties), "Copie" + (" ×2" if deux else ""))
                    if a: a.close()
                    for b in sorties: b.flush(); os.fsync(b.fileno())
                finally:
                    for b in sorties: b.close()
                    if rate or t["annule"] or lu != taille:
                        for q in qs: os.path.exists(q + ".xiii-partiel") and os.remove(q + ".xiii-partiel")
                if rate or lu != taille:                        # fichier illisible : les autres continuent, sauf si le support a été retiré
                    if not os.path.isdir(src) or not os.path.exists(p): raise OSError("le support a été retiré pendant la copie")
                    illisibles.append(rel); continue
                for q in qs:
                    os.replace(q + ".xiii-partiel", q)
                    try: shutil.copystat(p, q, follow_symlinks=False)
                    except OSError: os.utime(q, (date, date))   # certains disques et NAS refusent les droits d'accès : la date suffit
                lignes.append([rel, taille, h.hexdigest(), "", "?" if deux else ""]); fini[rel] = (taille, date, qs)
            t["etat"] = "verification"
            for ligne in lignes:                                # 2. relecture de chaque copie, sur le disque et non dans la mémoire
                for k, c in enumerate(cibles):
                    h = hacheur(algo); fd = os.open(os.path.join(c, ligne[0]), os.O_RDONLY)
                    try: os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
                    except OSError: pass
                    with os.fdopen(fd, "rb") as b:
                        while True:
                            x = b.read(BLOC)
                            if not x: break
                            h.update(x); avance(len(x), "Vérification" + (" copie %d" % (k + 1) if deux else ""))
                    ligne[3 + k] = "OK" if h.hexdigest() == ligne[2] else "DIFFÉRENT"
            erreurs = sum(1 for l in lignes if any(x not in ("OK", "") for x in l[3:]))
            for rel in illisibles: lignes.append([rel, 0, "", "ILLISIBLE", "ILLISIBLE" if deux else ""])
            t["fin"] = time.time(); self._retenir(t, lignes, fini); self._rapports(t, lignes)
            t["fraction"] = 1; t["etat"] = "erreur" if erreurs or illisibles else "fini"
            if t["etat"] == "fini":
                t["texte"] = "%d fichier(s) · %s · %s ✓%s" % (len(lignes), S.humain(sum(l[1] for l in lignes)), "2 copies vérifiées" if deux else "copie vérifiée", (" · %d déjà copié(s)" % t["deja"]) if t["deja"] else "")
            else:
                t["texte"] = " · ".join(x for x in (("%d copie(s) différente(s) de l'original" % erreurs) if erreurs else "", ("%d fichier(s) illisible(s) sur le support" % len(illisibles)) if illisibles else "") if x) + ". N'effacez pas la carte."
        except Annule:
            t["etat"] = "annule"; t["texte"] = "Copie annulée. Les fichiers déjà copiés restent ; rebranchez la carte pour reprendre."
        except Exception as e:
            t["etat"] = "erreur"; t["texte"] = "Copie arrêtée : %s. N'effacez pas la carte." % (e.strerror if isinstance(e, OSError) and e.strerror else e)
        S.progres("xiii-modes.desktop", None)
        if t["etat"] != "annule": self._apres(t)

    def _retenir(self, t, lignes, fini):
        """Retient les copies vérifiées : une carte rebranchée ne copie que ce qui est nouveau."""
        I = lire_index(); E = I.setdefault(t["id"], {}); disques = [disque_de(r) or {"uuid": "", "source": "", "point": "/"} for r in t["racines"]]
        for l in lignes:
            if l[3] == "OK" and l[4] in ("OK", ""):
                n, d, qs = fini[l[0]]; e = E.get(l[0]); avant = e[2] if e and e[0] == n and abs(e[1] - d) <= 2 else []
                E[l[0]] = [n, d, [list(x) for x in {tuple(x) for x in avant} | {(q["uuid"] or q["source"], os.path.relpath(p, q["point"])) for p, q in zip(qs, disques)}]]
        os.makedirs(os.path.dirname(INDEX), exist_ok=True); config.ecrire_json(INDEX, I, ensure_ascii=False)

    def _fin_sans_copie(self, t):
        S.progres("xiii-modes.desktop", None); self.avis(t["nom_support"] + " : " + t["texte"])

    def ejecter(self, m):
        GLib.idle_add(lambda: (m.eject_with_operation(Gio.MountUnmountFlags.NONE, None, None, None, None) if m.can_eject() else
                               m.unmount_with_operation(Gio.MountUnmountFlags.NONE, None, None, None, None), False)[1])

    def _apres(self, t):
        """Fin du déchargement : tout le rapport part dans BACKUPO (entrée du journal) et dans DOSSIER (PDF + MHL),
        puis éjection de la carte et proxies si demandés."""
        c = self.shell.cfg
        titre = ("Déchargement vérifié : " if t["etat"] == "fini" else "Problème de déchargement : ") + t["nom_support"]
        envoye = []
        if t.get("lien") and c.get("backup_vers_suite", True):
            S.detacher(["xiii-suite", "--backupo", t["lien"]]); envoye.append("envoyé à BACKUPO")
            docs = [x for x in (t.get("pdf"), t.get("mhl")) if x and os.path.exists(x)]
            if docs: S.detacher(["xiii-suite", "--dossier"] + docs); envoye.append("à DOSSIER")
        if t["etat"] == "fini" and c.get("projet_actif"):        # carte dans l'Organiser du Studio XIII (colonne « Sauvegardé » si elle existe)
            try:
                from .studio import ajouter_carte
                ajouter_carte("Carte %s — %s" % (t["nom_support"], t["nom_transfert"]), "plan", {"carte_memoire": t["nom_support"], "fichier": t.get("rapport", "")},
                              colonne="Sauvegardé", etiquettes=["vert"]); envoye.append("carte dans le Studio")
            except Exception as e:
                print("[xiii] carte Studio impossible :", e)
        if t["etat"] == "fini" and c.get("backup_ejecter", False) and t.get("mount"):
            self.ejecter(t["mount"])
            envoye.append("carte éjectée")
        if t["etat"] == "fini" and c.get("backup_proxies", "non") != "non":
            threading.Thread(target=self._proxies, args=(t, c.get("backup_proxies")), daemon=True).start(); envoye.append("proxies en cours")
        corps = t["texte"] + ((" · " + ", ".join(envoye)) if envoye else "")
        def attendre():
            return subprocess.run(["notify-send", "-a", "Backup", "-i", "drive-harddisk", "-h", "string:sound-name:" + ("complete" if t["etat"] == "fini" else "dialog-error"),
                                   "--action=pdf=Voir le rapport", "--action=dossier=Ouvrir les rushes", titre, corps], capture_output=True, text=True, timeout=3600).stdout.strip()
        S.en_fond(attendre, lambda r: S.detacher(["xdg-open", t["pdf"]]) if r == "pdf" and t.get("pdf") else (S.detacher(["xiii-fichiers", t["dossier"]]) if r == "dossier" else None))

    def rapport_journee(self, jour=None, envoyer=True):
        """Rapport de la journée de tournage : tous les déchargements du jour (supports, fichiers, taille, copies vérifiées),
        en PDF rangé dans 03_Documents du projet et envoyé dans DOSSIER XIII."""
        jour = jour or datetime.date.today().isoformat()
        try: L = [e for e in json.load(open(os.path.join(GLib.get_user_data_dir(), "xiii", "dechargements.json"))) if e["date"].startswith(jour)]
        except Exception: L = []
        if not L: return None
        pj = self.shell.cfg.get("projet_actif", "")
        dest = os.path.join(os.path.expanduser("~/XIII"), pj, "03_Documents") if pj else (self.destination() or os.path.expanduser("~/Documents"))
        os.makedirs(dest, exist_ok=True)
        from . import rapport_pdf
        f = rapport_pdf.creer_journee(os.path.join(dest, "Rapport de tournage %s.pdf" % jour), jour, L, {"projet": pj, "dit": getpass.getuser(), "machine": socket.gethostname()})
        if envoyer and self.shell.cfg.get("backup_vers_suite", True): S.detacher(["xiii-suite", "--dossier", f])
        return f

    def _proxies(self, t, kind):
        """Proxies de montage à côté des rushes (dossier Proxies), en tâche de fond peu prioritaire."""
        VID = (".mov", ".mxf", ".mp4", ".m4v", ".mts", ".m2ts", ".avi", ".mkv")
        L = [os.path.join(r, f) for r, _, fs in os.walk(t["dossier"]) for f in fs if f.lower().endswith(VID) and "/Proxies" not in r]
        dossier = os.path.join(t["dossier"], "Proxies"); fait = 0
        for p in sorted(L):
            rel = os.path.relpath(p, t["dossier"]); base = os.path.splitext(os.path.join(dossier, rel))[0]
            os.makedirs(os.path.dirname(base), exist_ok=True)
            if kind == "prores":
                opts = ["-vf", "scale=-2:720", "-c:v", "prores_ks", "-profile:v", "0", "-c:a", "pcm_s16le"]; out = base + "_proxy.mov"
            else:
                opts = ["-vf", "scale=-2:540", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k"]; out = base + "_proxy.mp4"
            if os.path.exists(out): fait += 1; continue
            S.progres("xiii-modes.desktop", fait / max(1, len(L)))
            # même timecode que l'original (le montage retrouve les plans), toutes les pistes son
            subprocess.run(["nice", "-n", "15", "ionice", "-c3", "ffmpeg", "-v", "error", "-y", "-i", p, "-map", "0:v:0", "-map", "0:a?", "-map_metadata", "0"] + opts + [out], capture_output=True)
            fait += 1
        S.progres("xiii-modes.desktop", None)
        S.detacher(["notify-send", "-a", "Backup", "-i", "video-x-generic", "-h", "string:sound-name:complete", "Proxies prêts : " + t["nom_support"], "%d proxy(s) dans %s" % (fait, dossier)])

    def _rapports(self, t, lignes):
        now = datetime.datetime.now().isoformat(timespec="seconds"); d = t["dossier"]; nom = "backup-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        with open(os.path.join(d, nom + ".mhl"), "w") as m:
            m.write('<?xml version="1.0" encoding="UTF-8"?>\n<hashlist version="1.1">\n  <creatorinfo><name>%s</name><hostname>%s</hostname><tool>OS XIII Backup</tool><startdate>%s</startdate></creatorinfo>\n'
                    % (getpass.getuser(), socket.gethostname(), now))
            for rel, taille, h, st, *_ in lignes:
                if not h: continue
                m.write('  <hash><file>%s</file><size>%d</size><%s>%s</%s><hashdate>%s</hashdate></hash>\n' % (rel.replace("&", "&amp;").replace("<", "&lt;"), taille, TAG[t["algo"]], h, TAG[t["algo"]], now))
            m.write("</hashlist>\n")
        with open(os.path.join(d, nom + ".txt"), "w") as r:
            r.write("OS XIII — déchargement\nTransfert : %s\nSupport : %s\nSource : %s\nCopie : %s\nAlgorithme : %s\nDate : %s\n\n" % (t["nom_transfert"], t["nom_support"], t["source"], d, t["algo"], now))
            for rel, taille, h, st, *st2 in lignes: r.write("%s\t%d\t%s%s\t%s\n" % (h, taille, st, ("/" + st2[0]) if st2 and st2[0] else "", rel))
        # fichier pour BACKUPO XIII (Suite) : tout le rapport → une entrée complète du journal de déchargement
        medias = sorted(os.path.splitext(os.path.basename(l[0]))[0] for l in lignes if os.path.splitext(l[0])[1].lower() in MEDIA)
        dests = [{"chemin": d, "statut": "OK" if all(l[3] == "OK" for l in lignes) else "%d erreur(s)" % sum(1 for l in lignes if l[3] != "OK")}]
        if t.get("dossier2"):
            dests.append({"chemin": t["dossier2"], "statut": "OK" if all(l[4] == "OK" for l in lignes) else "%d erreur(s)" % sum(1 for l in lignes if l[4] != "OK")})
        lien = {"format": "xiii-link", "kind": "backupo", "source": "OS XIII", "version": 2,
                "data": {"titre": "%s — %s" % (t["nom_transfert"], t["nom_support"]), "transfert": t["nom_transfert"], "support": t["nom_support"], "source": t["source"],
                         "destination": d, "destinations": dests, "algo": t["algo"], "date": now, "debut": datetime.datetime.fromtimestamp(t["debut"]).isoformat(timespec="seconds"),
                         "duree_s": round(t.get("fin", time.time()) - t["debut"]), "projet": self.shell.cfg.get("projet_actif", ""), "dit": getpass.getuser(), "machine": socket.gethostname(),
                         "octets": sum(l[1] for l in lignes), "premier": medias[0] if medias else "", "dernier": medias[-1] if medias else "",
                         "ok": sum(1 for l in lignes if all(x in ("OK", "") for x in l[3:])),
                         "fichiers": [{"nom": l[0], "taille": l[1], "empreinte": l[2], "statut": l[3], "statut2": l[4] if len(l) > 4 else ""} for l in lignes]}}
        config.ecrire_json(os.path.join(d, nom + ".xiii.json"), lien, ensure_ascii=False, indent=1)
        t["lien"], t["rapport"], t["mhl"] = os.path.join(d, nom + ".xiii.json"), os.path.join(d, nom + ".txt"), os.path.join(d, nom + ".mhl")
        try:
            from . import rapport_pdf
            t["pdf"] = rapport_pdf.creer(os.path.join(d, "Rapport de déchargement %s %s.pdf" % (t["nom_transfert"], t["nom_support"])), t, lignes,
                                         {"projet": self.shell.cfg.get("projet_actif", ""), "dit": getpass.getuser(), "machine": socket.gethostname(), "destinations": dests})
        except Exception as e:
            print("[xiii] rapport PDF impossible :", e)
        try:                                       # journal des déchargements (rapport de la journée de tournage)
            J = os.path.join(GLib.get_user_data_dir(), "xiii", "dechargements.json")
            try: L = json.load(open(J))
            except Exception: L = []
            L.append({"date": now, "debut": t["debut"], "fin": t.get("fin"), "support": t["nom_support"], "transfert": t["nom_transfert"], "projet": self.shell.cfg.get("projet_actif", ""),
                      "fichiers": len(lignes), "octets": sum(l[1] for l in lignes), "ok": lien["data"]["ok"], "premier": lien["data"]["premier"], "dernier": lien["data"]["dernier"],
                      "destinations": dests, "pdf": t.get("pdf"), "dossier": d})
            os.makedirs(os.path.dirname(J), exist_ok=True); config.ecrire_json(J, L[-500:], ensure_ascii=False, indent=1)
        except Exception: pass
        if t.get("dossier2"):                     # la deuxième copie garde aussi ses rapports
            for x in (t.get("pdf"), t["mhl"], t["rapport"], t["lien"]):
                if x and os.path.exists(x): shutil.copy(x, t["dossier2"])
        pj = self.shell.cfg.get("projet_actif")
        if pj:
            doc = os.path.join(os.path.expanduser("~/XIII"), pj, "03_Documents"); os.makedirs(doc, exist_ok=True)
            shutil.copy(os.path.join(d, nom + ".xiii.json"), os.path.join(doc, "BACKUPO-%s-%s.xiii.json" % (t["nom_transfert"], t["nom_support"])))
            if t.get("pdf"): shutil.copy(t["pdf"], doc)
        try:
            from .somme import historiser
            ko = sum(1 for l in lignes if any(x not in ("OK", "") for x in l[3:]))
            historiser({"date": now, "source": t["source"], "copie": d, "algo": t["algo"], "fichiers": len(lignes), "octets": sum(l[1] for l in lignes),
                        "ok": len(lignes) - ko, "differents": ko, "manquants": 0, "rapport": os.path.join(d, nom + ".mhl")})
        except Exception:
            pass
