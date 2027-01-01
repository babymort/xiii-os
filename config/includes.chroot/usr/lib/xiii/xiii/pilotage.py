# OS XIII — piloter un autre PC de la maison : un ordinateur sans écran, dans un coin, qui fait tourner les gros modèles. Depuis n'importe quel autre, on y installe un modèle, on voit ce qu'il consomme, on y prend un fichier, on le réveille, on l'éteint.
#   Deux côtés. Le PC piloté décide : rien n'est permis tant que « Se laisser piloter » n'y est pas allumé, et seuls les dossiers qu'il partage se lisent. Celui qui pilote passe par la liaison déjà chiffrée entre les deux (emprunt.py à la maison, ordis.py par Tailscale).
#   servir(nom, c)            ce que le PC piloté fait pour un autre : une courte liste, et rien d'autre
#   demander(i, module, c)    la même chose, vue de l'autre côté
#   travailler(i, modele)     le réveille s'il dort, attend GUSTAVE, choisit ce modèle
# Chaque geste est écrit dans le journal du PC piloté. Ni conversation, ni mémoire, ni compte, ni réglage de sécurité ne se touchent d'ici. Application développée par Matthieu Lamotte.
import base64, json, os, re, socket, subprocess, sys, threading, time, uuid
from . import config, gustave as G

MAXI = 24 << 20; GESTES = {"parcourir": ("chercher", "fiche", "installer", "ajouter", "retirer", "choisir", "regler", "stop", "tout", "verifier", "maj"), "moniteur": ("liberer",), "mesures": ()}
class Pas(ValueError):
    """Une phrase à montrer."""
def _f(): return os.path.join(G.DOSSIER, "parc.json")
def _lire():
    try: d = json.load(open(_f(), encoding="utf-8")); return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}
_verrou = threading.RLock()
def _garder(i, **k):
  with _verrou: d = _lire(); d[i] = dict(d.get(i) or {}, **k); os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), d, 0o600, ensure_ascii=False)
def reglage():
    r = G.reglage().get("pilotage"); r = r if isinstance(r, dict) else {}; h = str(r.get("eteindre_a") or ""); return {"on": r.get("on") is True, "partages": [p for p in r.get("partages") or [] if isinstance(p, str)][:20], "eteindre_a": h if re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", h) else "", "apres": int(r.get("apres") or 0) if str(r.get("apres") or 0).isdigit() else 0}
def regler(**k): G.regler(pilotage=dict(reglage(), **k))

# ---------------------------------------------------------------- le PC piloté
def cartes():
    from . import ordis
    try: L = ordis.cartes()
    except Exception: L = []
    n = uuid.getnode(); return L or ([":".join("%02x" % (n >> s & 255) for s in range(40, -1, -8))] if not n >> 40 & 1 else [])
def eteindre(comment="eteindre", delai=20):
    """Éteint ou met en veille, après quelques secondes : la réponse a le temps de partir."""
    c = {"win32": {"eteindre": ["shutdown", "/s", "/t", str(delai)], "redemarrer": ["shutdown", "/r", "/t", str(delai)], "veille": ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"]}, "darwin": {"eteindre": ["osascript", "-e", 'tell app "System Events" to shut down'], "redemarrer": ["osascript", "-e", 'tell app "System Events" to restart'], "veille": ["pmset", "sleepnow"]}}.get(sys.platform, {"eteindre": ["systemctl", "poweroff"], "redemarrer": ["systemctl", "reboot"], "veille": ["systemctl", "suspend"]})[comment]
    def faire():
        try: subprocess.Popen(c, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError as e: print("pilotage :", e, file=sys.stderr)
    if sys.platform == "win32" and comment != "veille": faire()
    else: t = threading.Timer(4, faire); t.daemon = True; t.start()
def occupe():
    from . import distance as D, emprunt as E, moteurs as M
    return any(f.occupe for f in list(D._fils.values())) or E.en_cours() or bool(M.etat().get("telecharge") or M.etat().get("a_prendre"))
def _partage(p):
    """Le vrai chemin, s'il est dans un dossier partagé et n'est pas interdit."""
    from . import registre as J
    q = os.path.realpath(os.path.expanduser(str(p or ""))); D = [os.path.realpath(os.path.expanduser(d)) for d in reglage()["partages"]]
    if not any(q == d or q.startswith(d.rstrip(os.sep) + os.sep) for d in D) or J.interdit(q) or re.search(r"(?:^|[/\\])(?:\.env[^/\\]*|\.ssh|\.gnupg|id_\w+|.*\.(?:pem|key|kdbx))(?:$|[/\\])", q, re.I): raise Pas("Ce dossier n'est pas partagé par ce PC.")
    return q
def servir(nom, c):
    """Ce qu'un autre PC relié demande à celui-ci. Lève ValueError avec une phrase à montrer là-bas."""
    from . import accords as A
    m, d = str(c.get("module")), c.get("c") if isinstance(c.get("c"), dict) else {}; f = str(d.get("faire") or "")
    if m == "etat": r = reglage(); return {"on": r["on"], "nom": socket.gethostname(), "cartes": cartes(), "partages": r["partages"] if r["on"] else [], "occupe": occupe()}
    if not reglage()["on"]: raise Pas("%s ne se laisse pas piloter. Allume-le là-bas : Réglages, Mes ordinateurs." % socket.gethostname())
    if A.arrete(): raise Pas("Tout est arrêté sur %s." % socket.gethostname())
    if m in GESTES:
        import importlib
        X = importlib.import_module("." + m, __package__)
        if not f: return X.panneau()
        if f not in GESTES[m]: raise Pas("Ça ne se fait pas à distance.")
        if f not in ("chercher", "fiche"): A.noter(nom, "Piloté de loin", "%s : %s %s" % (m, f, str(d.get("id") or d.get("depot") or d.get("cle") or "")[:80]))
        return X.ordonner(d)
    if m == "alimentation":
        if f not in ("eteindre", "redemarrer", "veille"): raise Pas("Geste inconnu")
        if occupe() and not d.get("sur"): raise Pas("%s travaille encore : une réponse ou un téléchargement est en cours." % socket.gethostname())
        A.noter(nom, "Piloté de loin", f); eteindre(f); return {"dit": {"eteindre": "%s s'éteint.", "redemarrer": "%s redémarre.", "veille": "%s se met en veille."}[f] % socket.gethostname()}
    if m == "fichiers":
        if f == "racines": return {"L": [{"nom": os.path.basename(p.rstrip("/\\")) or p, "chemin": p, "dossier": True} for p in reglage()["partages"] if os.path.isdir(p)]}
        p = _partage(d.get("chemin"))
        if f == "lister":
            if not os.path.isdir(p): raise Pas("Ce dossier n'existe plus.")
            return {"chemin": p, "L": [{"nom": e.name, "chemin": e.path, "dossier": e.is_dir(), "octets": 0 if e.is_dir() else e.stat().st_size} for e in sorted(os.scandir(p), key=lambda e: (not e.is_dir(), e.name.lower())) if not e.name.startswith(".") and not e.is_symlink()][:500]}
        if f == "prendre":
            if not os.path.isfile(p): raise Pas("Ce fichier n'existe plus.")
            if os.path.getsize(p) > MAXI: raise Pas("Ce fichier dépasse 24 Mo : passe par une clé ou un dossier partagé du réseau.")
            A.noter(nom, "Fichier copié de loin", p); return {"nom": os.path.basename(p), "b": base64.b64encode(open(p, "rb").read()).decode()}
        if f == "poser":
            b = base64.b64decode(str(d.get("b") or "")); n = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "-", str(d.get("nom") or "fichier")).strip(" .")[:150]; q = os.path.join(p, n)
            if not os.path.isdir(p) or len(b) > MAXI: raise Pas("Impossible de le poser là.")
            i = 2
            while os.path.exists(q): a, e = os.path.splitext(n); q = os.path.join(p, "%s (%d)%s" % (a, i, e)); i += 1          # jamais par-dessus un fichier qui existe
            with open(q, "wb") as o: o.write(b)
            A.noter(nom, "Fichier déposé de loin", q); return {"chemin": q}
    raise Pas("Ça ne se fait pas à distance.")

# ---------------------------------------------------------------- celui qui pilote
def _pc(i):
    from . import emprunt as E
    o = next((o for o in E.sources() if o["id"] == i), None)
    if not o: raise Pas("Ce PC n'est plus relié.")
    return o
def demander(i, module, c=None, delai=20):
    from . import emprunt as E, ordis
    o = _pc(i); d = {"module": module, "c": c or {}}
    try: s, r = E._demande(o, "/pilote", d, delai)[:2] if o["par"] == "maison" else ordis.appeler(o, "/api/pilote", d, delai)
    except OSError as e: raise Pas("%s ne répond pas." % o["nom"]) from e
    if s in (401, 403): raise Pas("%s ne reconnaît plus ce PC." % o["nom"])
    if s == 404: raise Pas("La version de GUSTAVE sur %s est trop ancienne : mets-la à jour." % o["nom"])
    if s != 200: raise Pas(str(r.get("erreur") or "%s refuse." % o["nom"])[:300])
    return r
def relever():
    """L'état de chaque PC relié : allumé, pilotable, ce qu'il partage. Ses cartes réseau sont retenues, pour le réveiller plus tard."""
    import concurrent.futures
    from . import emprunt as E
    S = E.sources(); V = {x["id"]: x for x in (E.relever() if S else [])}
    def un(o):
        e = V.get(o["id"]) or {}; g = _lire().get(o["id"]) or {}; x = {"id": o["id"], "nom": o["nom"], "par": o["par"], "allume": bool(e.get("allume")), "modele": e.get("modele") or g.get("modele", ""), "occupe": e.get("occupe"), "on": False, "partages": [], "reveil": bool(g.get("cartes") or (o.get("etat") or {}).get("cartes"))}
        if x["allume"]:
            try: r = demander(o["id"], "etat", delai=5); x.update(on=r["on"], partages=r.get("partages") or [], occupe=r.get("occupe")); (r.get("cartes") or x["modele"]) and _garder(o["id"], cartes=r.get("cartes") or g.get("cartes") or [], modele=x["modele"]); x["reveil"] = x["reveil"] or bool(r.get("cartes"))
            except (ValueError, KeyError) as y: x["dit"] = str(y)
        return x
    with concurrent.futures.ThreadPoolExecutor(8) as p: return list(p.map(un, S)) if S else []
def reveiller(i):
    from . import ordis
    o = _pc(i); a = (_lire().get(i) or {}).get("cartes") or (o.get("etat") or {}).get("cartes") or []
    if not a: raise Pas("Je ne connais pas sa prise réseau : il faut l'avoir vu allumé une fois, relié par câble. Dans son BIOS, « Wake on LAN » doit être actif.")
    ordis.appel_reveil(a)
    for x in ordis.lire():
        if x["id"] != i: threading.Thread(target=ordis._demander_reveil, args=(x, a), daemon=True).start()
_t = {}                                                               # {id: {"etape", "dit"}} : un travail demandé à un PC qui dormait
def travailler(i, modele=""):
    """Le réveille au besoin, attend GUSTAVE, puis lui fait prendre ce modèle. Suivi par panneau()."""
    o = _pc(i)
    if (_t.get(i) or {}).get("etape") == "encours": return
    def faire():
        dire = lambda d, e="encours": _t.__setitem__(i, {"etape": e, "dit": d, "t": time.time()})
        try:
            vif = lambda: next((x["allume"] for x in relever() if x["id"] == i), False); dire("Je regarde s'il est allumé")
            if not vif():
                reveiller(i); dire("Je le réveille"); fin = time.time() + 240
                while time.time() < fin and not vif(): time.sleep(6); (int(fin - time.time()) // 30) % 2 or reveiller(i)
                if not vif(): return dire("%s ne s'est pas réveillé. Vérifie son câble réseau et « Wake on LAN » dans son BIOS." % o["nom"], "rate")
            if modele: dire("Il prend le modèle"); demander(i, "parcourir", {"faire": "choisir", "metier": "discuter", "id": modele}, 40)
            from . import emprunt as E
            dire("Il charge le modèle"); fin = time.time() + 300
            while time.time() < fin:
                e = next((x for x in E.relever() if x["id"] == i), {})
                if e.get("pret"): return dire("%s est prêt%s." % (o["nom"], ", avec " + e["modele"] if e.get("modele") else ""), "fini")
                time.sleep(5)
            dire("%s est allumé, son modèle se charge encore." % o["nom"], "fini")
        except ValueError as e: dire(str(e), "rate")
        except Exception as e: print("pilotage :", e, file=sys.stderr); dire("Ça n'a pas marché.", "rate")
    threading.Thread(target=faire, daemon=True).start()
def copier(i, chemin, dest=""):
    """Un fichier partagé là-bas, copié ici. Rend son chemin."""
    r = demander(i, "fichiers", {"faire": "prendre", "chemin": chemin}, 120); d = os.path.realpath(os.path.expanduser(dest or os.path.join("~", "Téléchargements" if os.path.isdir(os.path.expanduser("~/Téléchargements")) else "Downloads", "GUSTAVE"))); os.makedirs(d, exist_ok=True)
    n = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "-", r["nom"]).strip(" .")[:150] or "fichier"; q = os.path.join(d, n); k = 2
    while os.path.exists(q): a, e = os.path.splitext(n); q = os.path.join(d, "%s (%d)%s" % (a, k, e)); k += 1
    with open(q, "wb") as o: o.write(base64.b64decode(r["b"]))
    return q

# ---------------------------------------------------------------- les outils des modèles
def o_pc(geste, pc="", chemin=""):
    from .francais import plat
    try:
        L = [x for x in relever() if x["on"] and (not pc or plat(pc) in plat(x["nom"]))]
        if not L: return "Erreur : aucun autre PC allumé ne partage de dossier"
        x = L[0]
        if geste == "lister": r = demander(x["id"], "fichiers", {"faire": "lister", "chemin": chemin} if chemin else {"faire": "racines"}); return "Sur %s%s :\n" % (x["nom"], ", " + chemin if chemin else "") + "\n".join("%s%s  %s" % (e["nom"], "/" if e["dossier"] else "", e["chemin"]) for e in r["L"][:200])
        from . import francais as F
        return "Copié ici : " + copier(x["id"], chemin, F.travail() or "")
    except ValueError as e: return "Erreur : %s" % e
def outils():
    from . import emprunt as E
    if not any((_lire().get(o["id"]) or {}).get("partage") for o in E.sources()): return []
    T = {"type": "string"}; return [("autre_pc", "Lit les dossiers qu'un autre PC de la maison partage : lister (sans chemin : ses dossiers partagés), ou copier un fichier ici.", {"type": "object", "properties": {"geste": {"type": "string", "enum": ["lister", "copier"]}, "pc": T, "chemin": T}, "required": ["geste"]}, False, lambda **a: o_pc(**a))]

# ---------------------------------------------------------------- la page
def panneau(frais=True):
    from . import emprunt as E
    L = relever() if frais else []; [_garder(x["id"], partage=bool(x["partages"])) for x in L if x["allume"]]; r = E.prendre()
    return {"ici": {"nom": socket.gethostname(), **reglage()}, "L": [dict(x, travail=_t.get(x["id"]), sert=bool(r) and r["id"] == x["id"]) for x in L]}
def ordonner(c):
    f, i = c.get("faire"), str(c.get("id") or "")
    if f == "piloter":
        if str(c.get("module")) not in (*GESTES, "fichiers"): raise Pas("Ça ne se fait pas à distance.")
        return demander(i, str(c["module"]), c.get("c") if isinstance(c.get("c"), dict) else {}, 60)
    if f == "copier": return {"chemin": copier(i, str(c.get("chemin")))}
    if f == "reveiller": reveiller(i); return {"dit": "C'est envoyé. Il met une à deux minutes à répondre."}
    if f == "travailler": travailler(i, str(c.get("modele") or "")); return panneau()
    if f in ("eteindre", "redemarrer", "veille"): return demander(i, "alimentation", {"faire": f, "sur": c.get("sur") is True})
    if f == "regler":
        k, v = c.get("cle"), c.get("valeur")
        if k == "on": regler(on=v is True)
        elif k == "partager":
            p = os.path.realpath(os.path.expanduser(str(v or "")))
            if not os.path.isdir(p): raise Pas("Ce dossier n'existe pas.")
            if p in (os.path.realpath(os.path.expanduser("~")), os.path.abspath(os.sep)) or re.fullmatch(r"[A-Za-z]:\\?", p): raise Pas("Choisis un dossier précis, pas tout le disque.")
            regler(partages=list(dict.fromkeys(reglage()["partages"] + [p])))
        elif k == "departager": regler(partages=[p for p in reglage()["partages"] if p != v])
        elif k == "eteindre_a": regler(eteindre_a=str(v or ""))
        elif k == "apres" and v in (0, 15, 30, 60, 120): regler(apres=v)
        else: raise Pas("Réglage inconnu")
        return panneau()
    raise Pas("Demande inconnue")

# ---------------------------------------------------------------- il s'éteint quand il ne sert plus
def _tour(e):
    """Une fois par minute. e : {vu, dit}. S'éteint à l'heure dite, ou après un long moment sans rien faire, seulement si ce PC se laisse piloter et que personne n'est devant."""
    r = reglage()
    if not r["on"] or not (r["eteindre_a"] or r["apres"]): e["vu"] = time.time(); return False
    from . import registre as J
    if occupe() or not _seul(): e["vu"] = time.time(); return False
    if r["apres"] and time.time() - e["vu"] > r["apres"] * 60 or r["eteindre_a"] and time.strftime("%H:%M") == r["eteindre_a"]: J._ajouter({"id": uuid.uuid4().hex[:10], "t": round(time.time()), "outil": "alimentation", "phrase": "Ce PC ne sert plus : il s'éteint", "lot": "", "modifie": True, "etat": "fait", "res": ""}); eteindre(delai=60); return True
    return False
def _seul():
    """Personne n'a touché au clavier ni à la souris depuis dix minutes."""
    if sys.platform == "win32":
        import ctypes
        class I(ctypes.Structure): _fields_ = [("n", ctypes.c_uint), ("t", ctypes.c_uint)]
        x = I(8, 0); return bool(ctypes.windll.user32.GetLastInputInfo(ctypes.byref(x))) and (ctypes.windll.kernel32.GetTickCount() - x.t) % (1 << 32) > 600_000
    try: return not subprocess.run(["loginctl", "list-sessions", "--no-legend"], capture_output=True, text=True, timeout=5).stdout.strip() or "yes" in subprocess.run(["loginctl", "show-user", str(os.getuid()), "-p", "IdleHint"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError, AttributeError): return False
def veiller():
    def boucle():
        e = {"vu": time.time()}
        while True:
            time.sleep(60)
            try:
                if _tour(e): time.sleep(600)
            except Exception as x: print("pilotage :", x, file=sys.stderr)
    threading.Thread(target=boucle, daemon=True).start()
def resume():
    from . import emprunt as E
    n = len(E.sources()); return ("%d autre%s PC relié%s." % (n, "s" * (n > 1), "s" * (n > 1)) if n else "Aucun autre PC relié.") + (" Celui-ci se laisse piloter." if reglage()["on"] else "")
