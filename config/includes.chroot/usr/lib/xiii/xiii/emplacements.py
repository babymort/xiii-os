# OS XIII — où GUSTAVE range ce qui pèse et ce qu'il apprend (EM) : les modèles, et la mémoire de ce qu'il a appris de Claude. La personne choisit le disque.
#   modeles() / appris()       le dossier en cours
#   disques() / contenu()      chaque disque branché, et ce que GUSTAVE y a posé, modèle par modèle
#   bouger(ids, disque)        déplace seulement ces éléments ; les autres restent où ils sont (gustave.lieu retrouve chacun)
#   preferer(disque)           les prochains téléchargements iront là
#   deplacer(quoi, dossier)    copie, vérifie, bascule, puis efface l'ancien. Une coupure en route ne perd rien : l'ancien dossier sert tant que le nouveau n'est pas complet
# Application développée par Matthieu Lamotte.
import os, shutil, sys, threading, time
from . import gustave as G

NOMS = {"modeles": "Modèles d'IA", "images": "Modèles d'images et de vidéos", "voix": "Voix et écoute", "appris": "Compétences et méthodes apprises"}
SOUS = {"modeles": "IA GUSTAVE", "images": "Images GUSTAVE", "voix": "Voix GUSTAVE", "appris": "Savoir GUSTAVE"}          # le sous-dossier fait quand l'endroit choisi contient déjà autre chose. Sans accent : certains moteurs les lisent mal sous Windows
def _choisis(): r = G.reglage().get("dossiers"); return r if isinstance(r, dict) else {}
def origine(quoi):
    if quoi == "modeles": return os.environ.get("GUSTAVE_MODELES") or os.path.join(G.DOSSIER, "modeles")
    if quoi != "appris": return os.path.join(G.DOSSIER, quoi)
    from . import competences as K
    return K.habituel()
def dossier(quoi):
    d = _choisis().get(quoi); return d if d else origine(quoi)
def modeles():
    """Un disque débranché ne fait pas tout retélécharger ailleurs : on le dit, et le modèle attend."""
    return dossier("modeles")
def appris(): return dossier("appris")
def absent(quoi): d = _choisis().get(quoi); return bool(d) and not os.path.isdir(d)
def _taille(d): return sum(os.path.getsize(os.path.join(c, f)) for c, _d, fs in os.walk(d) for f in fs if os.path.exists(os.path.join(c, f))) if os.path.isdir(d) else 0
def _fichiers(quoi): d = dossier(quoi); return [f for f in (os.listdir(d) if os.path.isdir(d) else []) if (f.endswith((".gguf", ".safetensors")) if quoi == "images" else not f.endswith((".part", ".tmp", ".gustave-essai")))]          # images : le moteur et ses notes restent chez GUSTAVE

def _a_nous(quoi, p):
    """Ce dossier est vide, ou ne contient que ce que GUSTAVE y a déjà mis (un disque gardé après une réinstallation) : on s'en sert tel quel."""
    from . import parole as PA
    bon = {"modeles": lambda f: f.endswith((".gguf", ".part")), "images": lambda f: f.endswith((".gguf", ".safetensors", ".part")), "voix": lambda f: f in PA.PACKS or f == "biblis" or f.startswith("ecoute-"), "appris": lambda f: False}[quoi]
    return all(bon(f) for f in os.listdir(p))

_e = {"etape": "", "dit": "", "part": 0.0}; _un = threading.Lock()
def etat(): return dict(_e)
def valide(p):
    """Le dossier demandé, prêt à servir, ou ValueError avec une phrase à montrer."""
    if any(ord(c) < 32 for c in str(p or "")): raise ValueError("Ce nom de dossier n'est pas valable.")
    p = os.path.expanduser(str(p or "").strip().strip('"')); entier = os.path.isabs(p); p = os.path.realpath(p) if entier else ""
    if len(p) < 4 or p == os.path.realpath(os.path.expanduser("~")): raise ValueError("Choisis un dossier précis, par exemple D:\\GUSTAVE." if G.WINDOWS else "Choisis un dossier précis.")
    interdits = [os.environ.get("SystemRoot", "C:/Windows"), os.environ.get("ProgramFiles", "C:/Program Files")] if G.WINDOWS else ["/usr", "/etc", "/boot", "/bin", "/lib", "/proc", "/sys", "/dev"]
    if any((p + "/").lower().startswith(i.replace("\\", "/").rstrip("/").lower() + "/") for i in interdits): raise ValueError("Ce dossier appartient au système. Choisis-en un autre.")
    try:
        os.makedirs(p, exist_ok=True); t = os.path.join(p, ".gustave-essai")
        with open(t, "w") as f: f.write("ok")
        os.remove(t)
    except OSError as e: raise ValueError("Je ne peux pas écrire dans ce dossier (%s)." % (e.strerror or e)) from e
    return p
def deplacer(quoi, vers, attendre=False):
    if quoi not in NOMS: raise ValueError("Dossier inconnu")
    p = valide(vers); de = dossier(quoi)
    if os.path.realpath(p) == os.path.realpath(de): raise ValueError("C'est déjà là.")
    n = SOUS[quoi]
    if os.path.realpath(p) != os.path.realpath(origine(quoi)) and os.path.basename(p) != n and not _a_nous(quoi, p): p = os.path.join(p, n); os.makedirs(p, exist_ok=True)          # jamais mélangés avec ce qui s'y trouvait déjà
    if os.path.realpath(p) == os.path.realpath(de): raise ValueError("C'est déjà là.")
    if (p + "/").startswith(os.path.realpath(de) + "/"): raise ValueError("Choisis un dossier qui n'est pas dans l'ancien.")
    F = _fichiers(quoi); poids = sum(_taille(os.path.join(de, f)) if os.path.isdir(os.path.join(de, f)) else os.path.getsize(os.path.join(de, f)) for f in F); libre = shutil.disk_usage(p).free
    if libre < poids * 1.02 + 5e8: raise ValueError("Il manque de la place : %s à déplacer, %s libres là-bas." % (G.go(poids / 1e9), G.go(libre / 1e9)))
    if not _un.acquire(blocking=False): raise ValueError("Un déplacement est déjà en cours.")
    _e.update(etape="encours", dit="Copie en cours", part=0.0)
    def faire():
        from . import avis
        fait = 0; cle = "deplacer-" + quoi
        try:
            for f in F:
                a, b = os.path.join(de, f), os.path.join(p, f)
                L = [(os.path.join(c, x), os.path.join(b, os.path.relpath(os.path.join(c, x), a))) for c, _d, fs in os.walk(a) for x in fs] if os.path.isdir(a) else [(a, b)]
                for x, y in L:
                    os.makedirs(os.path.dirname(y), exist_ok=True); t = os.path.getsize(x)
                    if os.path.exists(y) and os.path.getsize(y) == t: fait += t; continue          # déjà copié avant une coupure
                    with open(x, "rb") as i, open(y + ".part", "wb") as o:
                        while (m := i.read(1 << 22)): o.write(m); fait += len(m); _e.update(part=fait / max(1, poids)); avis.avance(cle, "Déplacement : " + NOMS[quoi], fait, poids)
                    if os.path.getsize(y + ".part") != t: raise OSError("copie incomplète de %s" % os.path.basename(x))
                    os.replace(y + ".part", y)
            r = {k: v for k, v in _choisis().items() if k != quoi}; G.regler(dossiers=r if os.path.realpath(p) == os.path.realpath(origine(quoi)) else dict(r, **{quoi: p}))
            if quoi == "modeles": G.regler(relance=time.time()); time.sleep(6)          # le moteur redémarre depuis le nouveau dossier, et lâche l'ancien
            elif quoi == "voix":
                from . import ecoute, oreille, parole as PA
                PA.oublier(); ecoute.arreter(); oreille.arreter()
            elif quoi == "appris":
                from . import competences as K
                K._cache.clear()
            for f in F:
                a = os.path.join(de, f)
                for _ in range(20):
                    try: shutil.rmtree(a) if os.path.isdir(a) else os.remove(a); break
                    except OSError: time.sleep(1)                      # Windows : encore ouvert quelques secondes
            _e.update(etape="fini", dit="C'est rangé dans %s." % p, part=1.0); avis.dire("%s : déplacé" % NOMS[quoi], p, "bien", "dossiers", cle)
        except Exception as e: _e.update(etape="rate", dit="Le déplacement s'est arrêté : %s. Rien n'est perdu, l'ancien dossier sert encore." % e); avis.dire("Déplacement interrompu", str(e), "erreur", "dossiers", cle); print("emplacements :", e, file=sys.stderr)
        finally: avis.fini(cle); _un.release()
    t = threading.Thread(target=faire, daemon=True); t.start(); attendre and t.join(); return p
# ---------------------------------------------------------------- disque par disque (DQ1)
LOURDS = ("modeles", "images", "voix"); RANGS = {"modeles": "Textes", "images": "Images", "voix": "Voix"}; GENRES = {"modeles": "Modèle", "images": "Image et vidéo", "voix": "Voix"}
def _marque(p):
    """Ce qui distingue le disque d'un chemin : sa lettre sous Windows, son numéro ailleurs. Le dossier peut ne pas exister encore."""
    if G.WINDOWS: return (os.path.splitdrive(os.path.abspath(p))[0] or p).upper()
    p = os.path.abspath(p)
    while not os.path.exists(p) and os.path.dirname(p) != p: p = os.path.dirname(p)
    try: return os.stat(p).st_dev
    except OSError: return p
def _montes():
    """[(chemin, nom, amovible)] des disques branchés. Un lecteur vide ou un partage muet ne bloque rien : on ne garde que ce qui répond."""
    if G.WINDOWS:
        import ctypes
        k = ctypes.windll.kernel32; R = []; k.SetErrorMode(1); b = k.GetLogicalDrives()
        for i in range(26):
            if not b >> i & 1: continue
            p = chr(65 + i) + ":\\"; g = k.GetDriveTypeW(ctypes.c_wchar_p(p)); n = ctypes.create_unicode_buffer(262)
            if g not in (2, 3, 4) or not k.GetVolumeInformationW(ctypes.c_wchar_p(p), n, 261, None, None, None, None, 0): continue          # amovible, interne, réseau
            R.append((p, "%s (%s)" % (n.value or {2: "Disque amovible", 3: "Disque local", 4: "Disque réseau"}[g], p[:2]), g != 3))
        return R
    R = [("/", "Système", False)]
    if sys.platform == "darwin": return R + [("/Volumes/" + x, x, True) for x in sorted(os.listdir("/Volumes")) if os.path.ismount("/Volumes/" + x)]
    try: M = [l.split()[:3] for l in open("/proc/mounts", encoding="utf-8")]
    except OSError: M = []
    for d, p, s in M:
        p = p.replace("\\040", " ")
        if (d.startswith("/dev/") and not d.startswith("/dev/loop") or s in ("nfs", "nfs4", "cifs", "fuse.sshfs")) and p.startswith(("/home", "/media", "/mnt", "/run/media", "/srv", "/data")): R.append((p, "Dossier personnel" if p == "/home" else os.path.basename(p), not p.startswith("/home")))
    return R
def _racines(): r = G.reglage().get("racines"); return r if isinstance(r, dict) else {}
def disques():
    """Un disque par ligne, celui des modèles d'abord connu : le même n'apparaît qu'une fois."""
    R, vus = [], set()
    for p, n, a in _montes() + [(p, os.path.basename(p) or p, True) for p in _racines().values()]:
        m = _marque(p)
        try: u = shutil.disk_usage(p)
        except OSError: continue
        if m in vus or u.total < 1e9: continue
        vus.add(m); R.append({"id": str(m), "nom": n, "chemin": p, "amovible": a, "total": u.total, "libre": u.free})
    return R
def _dossiers_de(quoi):
    """Tous les dossiers où GUSTAVE a pu poser ça : celui par défaut, celui d'origine, et les autres disques."""
    a = G.reglage().get("ailleurs"); a = a.get(quoi) or [] if isinstance(a, dict) else []; L = []
    for d in [dossier(quoi), origine(quoi)] + list(a):
        if d not in L: L.append(d)
    return L
def _la(quoi, d):
    """Le dossier de ce genre sur ce disque : celui qui sert déjà, sinon « GUSTAVE » à la racine."""
    x = next((x for x in _dossiers_de(quoi) if str(_marque(x)) == d["id"]), None)
    return x or os.path.join(_racines().get(d["id"]) or os.path.join(d["chemin"], "GUSTAVE"), RANGS[quoi])
def _noms():
    """{(genre, fichier): (clé, nom affiché)} : les fichiers d'un même modèle ne font qu'une ligne."""
    from . import ecoute, images as IM, parole as PA, videos as V
    N = {}
    for k, p in G.PAR_CLE.tous().items():
        for _u, f, _o, _s in G.parties(p): N["modeles", os.path.basename(f)] = (k, p[1])
        N["modeles", k + ".vision.gguf"] = (k, p[1])
    for k, m in IM.MODELES.items():
        for f in [IM.ici(m[1])] + [f for _o, _u, f in IM.fichiers(k)]: N["images", os.path.basename(f)] = (k, m[0])
    for k, m in V.MODELES.items():
        for f in m["fichiers"]: N.setdefault(("images", os.path.basename(f[2])), (k, m["nom"]))
    for k, m in PA.PACKS.items(): N["voix", k] = (k, "Voix " + m[0])
    for k, m in ecoute.MODELES.items(): N["voix", "ecoute-" + k] = ("ecoute-" + k, m[0])
    N["voix", "biblis"] = ("biblis", "Moteur de la parole et de l'écoute"); return N
def _servent():
    """Ce que GUSTAVE emploie en ce moment : {(genre, clé)}."""
    from . import parole as PA
    v = PA.PAR_ID.get(PA.reglage()["voix"]); return {("modeles", G.lire_etat().get("actif")), ("voix", v[3] if v else ""), ("voix", "biblis")}
def contenu(D=None):
    """{disque: [{id, nom, genre, go, sert, fichiers}]}, le plus lourd d'abord."""
    D = D or disques(); N = _noms(); S = _servent(); R = {d["id"]: {} for d in D}
    for q in LOURDS:
        for d in _dossiers_de(q):
            m = str(_marque(d))
            if m not in R or not os.path.isdir(d): continue
            for f in sorted(os.listdir(d)):
                p = os.path.join(d, f)
                if f.endswith((".part", ".verif", ".tmp", ".neuf", ".gustave-essai")) or q == "images" and not f.endswith((".gguf", ".safetensors")) or q == "modeles" and ".gguf" not in f or q == "voix" and not os.path.isdir(p): continue
                k, n = N.get((q, f), (f, os.path.splitext(f)[0])); x = R[m].setdefault((q, k), {"id": "%s|%s|%s" % (m, q, k), "nom": n, "genre": GENRES[q], "quoi": q, "octets": 0, "sert": (q, k) in S, "fichiers": []}); x["octets"] += _taille(p) if os.path.isdir(p) else os.path.getsize(p); x["fichiers"].append(p)
    return {m: sorted(L.values(), key=lambda x: -x["octets"]) for m, L in R.items()}
def _disque(i, D):
    d = next((d for d in D if d["id"] == str(i)), None)
    if not d: raise ValueError("Ce disque n'est plus branché.")
    return d
def _choisir(ids, C):
    T = {x["id"]: x for L in C.values() for x in L}; X = [T[i] for i in (ids if isinstance(ids, list) else [])[:200] if i in T]
    if not X: raise ValueError("Choisis au moins un élément.")
    return X
def _aussi(q, *dossiers_):
    """Retient ces dossiers comme des endroits où chercher."""
    a = G.reglage().get("ailleurs"); a = dict(a) if isinstance(a, dict) else {}; a[q] = list(dict.fromkeys(list(a.get(q) or []) + [d for d in dossiers_ if d])); G.regler(ailleurs=a)
def preferer(i):
    """Les prochains téléchargements iront sur ce disque. Ce qui est déjà posé ne bouge pas et continue de servir."""
    d = _disque(i, disques()); n = {q: _la(q, d) for q in LOURDS}
    for q in LOURDS: valide(n[q]); _aussi(q, dossier(q), n[q])
    r = dict(_choisis()); [r.pop(q, None) if os.path.realpath(p) == os.path.realpath(origine(q)) else r.__setitem__(q, p) for q, p in n.items()]; G.regler(dossiers=r)
def ajouter(p):
    """Un dossier précis à utiliser sur son disque, ou un disque réseau que la liste ne montre pas."""
    p = valide(p); m = str(_marque(p)); G.regler(racines=dict(_racines(), **{m: p}))
    if any(str(_marque(x)) == m for q in LOURDS for x in _dossiers_de(q)): raise ValueError("GUSTAVE a déjà un dossier sur ce disque : %s." % next(x for q in LOURDS for x in _dossiers_de(q) if str(_marque(x)) == m))
def _lacher(X):
    """Ce qui est en service rend ses fichiers avant qu'on les efface : Windows refuse d'effacer un fichier ouvert."""
    if any(x["quoi"] == "modeles" for x in X): G.regler(relance=time.time()); time.sleep(6)
    if any(x["quoi"] == "voix" for x in X):
        from . import ecoute, oreille, parole as PA
        PA.oublier(); ecoute.arreter(); oreille.arreter()
def _effacer(p):
    for _ in range(20):
        try: shutil.rmtree(p) if os.path.isdir(p) else os.path.exists(p) and os.remove(p); return True
        except OSError: time.sleep(1)
    return False
def bouger(ids, i, attendre=False):
    D = disques(); d = _disque(i, D); X = [x for x in _choisir(ids, contenu(D)) if x["id"].split("|")[0] != d["id"]]
    if not X: raise ValueError("C'est déjà sur ce disque.")
    poids = sum(x["octets"] for x in X)
    if d["libre"] < poids * 1.02 + 5e8: raise ValueError("Il manque de la place : %s à déplacer, %s libres sur « %s »." % (G.go(poids / 1e9), G.go(d["libre"] / 1e9), d["nom"]))
    vers = {q: valide(_la(q, d)) for q in {x["quoi"] for x in X}}
    if not _un.acquire(blocking=False): raise ValueError("Un déplacement est déjà en cours.")
    nom = X[0]["nom"] if len(X) == 1 else "%d éléments" % len(X); _e.update(etape="encours", dit="%s vers %s" % (nom, d["nom"]), part=0.0)
    def faire():
        from . import avis
        fait = 0; cle = "bouger"; vieux = []
        try:
            for x in X:
                for a in x["fichiers"]:
                    b = os.path.join(vers[x["quoi"]], os.path.basename(a))
                    for s, y in [(os.path.join(c, f), os.path.join(b, os.path.relpath(os.path.join(c, f), a))) for c, _d, fs in os.walk(a) for f in fs] if os.path.isdir(a) else [(a, b)]:
                        os.makedirs(os.path.dirname(y), exist_ok=True); t = os.path.getsize(s)
                        if os.path.exists(y) and os.path.getsize(y) == t: fait += t; continue
                        with open(s, "rb") as e, open(y + ".part", "wb") as o:
                            while (m := e.read(1 << 22)): o.write(m); fait += len(m); _e.update(part=fait / max(1, poids)); avis.avance(cle, "Déplacement : " + nom, fait, poids)
                        if os.path.getsize(y + ".part") != t: raise OSError("copie incomplète de %s" % os.path.basename(s))
                        os.replace(y + ".part", y)
                    vieux.append(a)
            for q, p in vers.items(): _aussi(q, p)
            G.regler(quitte=vieux); _lacher(X); reste = [a for a in vieux if not _effacer(a)]; G.regler(quitte=[])          # tant que l'ancienne copie existe, elle ne doit plus servir
            _e.update(etape="fini", dit="%s : sur %s%s." % (nom, d["nom"], ". L'ancienne copie n'a pas pu être effacée, elle est encore ouverte" if reste else ""), part=1.0); avis.dire("%s : déplacé" % nom, d["nom"], "bien", "dossiers", cle)
        except Exception as e: _e.update(etape="rate", dit="Le déplacement s'est arrêté : %s. Rien n'est perdu, l'ancienne copie sert encore." % e); G.regler(quitte=[]); avis.dire("Déplacement interrompu", str(e), "erreur", "dossiers", cle); print("emplacements :", e, file=sys.stderr)
        finally: avis.fini(cle); _un.release()
    t = threading.Thread(target=faire, daemon=True); t.start(); attendre and t.join()
def oter(ids):
    X = _choisir(ids, contenu())
    if _un.locked(): raise ValueError("Attends la fin du déplacement.")
    x = next((x for x in X if x["sert"]), None)
    if x: raise ValueError("« %s » sert en ce moment. Choisis-en un autre dans les réglages avant de le supprimer." % x["nom"])
    if any(x["quoi"] == "voix" for x in X): _lacher([x for x in X if x["quoi"] == "voix"])
    rates = [x["nom"] for x in X for f in x["fichiers"] if not _effacer(f)]
    if rates: raise ValueError("Encore ouvert, réessaie dans un instant : %s." % ", ".join(dict.fromkeys(rates)))
def tableau():
    """Ce que montre la page Emplacements."""
    D = disques(); C = contenu(D); R = []
    for d in D:
        L = C[d["id"]]; n = sum(x["octets"] for x in L); R.append(dict(d, gustave=n, defaut=all(str(_marque(dossier(q))) == d["id"] for q in LOURDS), partie=[GENRES[q] for q in LOURDS if str(_marque(dossier(q))) == d["id"]], dossier=os.path.dirname(_la("modeles", d)) if os.path.basename(_la("modeles", d)) in (*RANGS.values(), "modeles") else _la("modeles", d), L=[{k: v for k, v in x.items() if k not in ("fichiers", "quoi")} for x in L]))
    return {"disques": R, "absents": [{"nom": NOMS[q], "dossier": dossier(q)} for q in NOMS if absent(q)], "appris": {"dossier": appris(), "octets": _taille(appris())}, "etat": etat(), "windows": G.WINDOWS}
def ordonner(c):
    f = c.get("faire"); D = c.get("disque")
    if f == "defaut": preferer(D)
    elif f == "bouger": bouger(c.get("ids"), D)
    elif f == "oter": oter(c.get("ids"))
    elif f == "ajouter": ajouter(c.get("dossier"))
    elif f == "appris": deplacer("appris", c.get("dossier"))
    elif f == "ouvrir":
        from . import reglages as RG
        d = _la("modeles", _disque(D, disques())); d = d if os.path.isdir(d) else next((x for x in (os.path.dirname(d), _disque(D, disques())["chemin"]) if os.path.isdir(x)), d); RG._ouvrir(d)
    else: raise ValueError("Je ne connais pas cette action.")
    return tableau()

def poser(p):
    """Choix fait dans l'installateur : tous les modèles vont dans p. Ceux qui sont déjà là y sont déplacés."""
    for q, s in (("modeles", "Textes"), ("images", "Images"), ("voix", "Voix")):
        try: deplacer(q, os.path.join(p, s), True)
        except ValueError as e:
            if "déjà là" not in str(e): raise
    if _e["etape"] == "rate": raise OSError(_e["dit"])
def panneau(): return tableau()
def familles():
    """Les quatre genres et leur dossier par défaut (pages d'OS XIII et du téléphone)."""
    L = []
    for q in NOMS:
        d = dossier(q); L.append({"id": q, "nom": NOMS[q], "dossier": d, "go": round(_taille(d) / 1e9, 2), "absent": absent(q), "libre": round(shutil.disk_usage(d).free / 1e9, 1) if os.path.isdir(d) else None, "choisi": q in _choisis()})
    return {"L": L, "etat": etat()}
