# OS XIII — installer Strata (Niko1221, licence MIT) depuis GUSTAVE, avec le modèle qui va avec la carte. C'est le programme d'un autre auteur : rien ne part sans un oui, donné deux fois, une pour le programme, une pour le modèle et sa taille.
#   poser()       son installateur officiel, pris dans sa dernière version. Il vérifie lui-même l'empreinte et la signature de ce qu'il pose ; pas de droits d'administrateur
#   plan()        ce que Strata compte télécharger ici, dit par lui, sans rien changer
#   servir()      le moteur de la carte, le modèle, la mise en service ; puis moteur_ici.py lui pose une vraie question avant de s'en servir
#   veiller()     s'il a été mis en service d'ici et ne répond plus (PC redémarré), il est relancé
#   retirer()     tout ce que GUSTAVE a fait poser ; un Strata installé par la personne reste où il est
# Il n'écoute que sur ce PC (--access local). Application développée par Matthieu Lamotte.
import json, os, re, shutil, signal, socket, subprocess, sys, threading, time, urllib.request
from . import config, gustave as G, moteur_ici as M

BASE = "https://github.com/Niko1221/Strata/releases/latest/download/"; WIN = sys.platform == "win32"; FAMILLE = "qwen4-35b-a3b"
Pas = M.Pas; _un = threading.Lock(); _T = {"etape": "", "dit": "", "part": 0}; _arret = threading.Event(); _P = {"p": None}

def racine(): return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~\\AppData\\Local"), "Strata") if WIN else os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "strata")
def programme():
    p = os.path.join(racine(), "terminal", "current", "bin", "strata.cmd" if WIN else "strata"); return p if os.path.isfile(p) else ""
def _f(): return os.path.join(G.DOSSIER, "strata.json")
def memo():
    try: d = json.load(open(_f(), encoding="utf-8")); return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}
def _garder(**k): os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), {**memo(), **k}, 0o600, ensure_ascii=False)
def _env(): return {**{k: v for k, v in os.environ.items() if not k.startswith("PYTHON") and k.upper() != "PSMODULEPATH"}, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "STRATA_NO_PATH": "1"}
def _ouvrir(c, **k): return subprocess.Popen(c, env=_env(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **({"creationflags": 0x08000000} if WIN else {"start_new_session": True}), **k)
def _couper(p):
    """Lui et ce qu'il a lancé : sous Windows, arrêter le .cmd laisserait le téléchargement continuer tout seul."""
    try: subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000, timeout=20) if WIN else os.killpg(p.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError): p.kill()
def _court(c, delai=90):
    """(code, texte) d'une commande brève de Strata."""
    p = _ouvrir(c)
    try: t = p.communicate(timeout=delai)[0]
    except subprocess.TimeoutExpired: _couper(p); raise Pas("Strata ne répond pas.")
    return p.returncode, t.decode("utf-8", "replace")
def _propre(l): return re.sub(r"\s+", " ", re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", l)).strip()

def possible():
    """Pourquoi Strata n'irait pas ici, ou « »."""
    m = G.materiel()
    if sys.platform.startswith("linux") and G.ARM or WIN and G.ARM: return "Strata n'a pas de version pour ce processeur."
    if sys.platform == "darwin" and not G.ARM: return "Strata demande un Mac à puce Apple."
    if sys.platform != "darwin" and not m["gpu"]: return "Strata demande une carte graphique NVIDIA ou AMD."
    return "" if M.utile() else "Cette carte ou cette mémoire est trop juste : le moteur de GUSTAVE convient mieux ici."
def choix(): return "Balanced" if G.materiel()["vram"] >= 23 else "Compact"
def dossier(): return os.path.join(G.dossier_modeles(), "Strata")

def poser():
    """L'installateur officiel, tel que son auteur le donne."""
    f = os.path.join(G.DOSSIER, "strata-installateur." + ("ps1" if WIN else "sh")); os.makedirs(G.DOSSIER, exist_ok=True); _T.update(etape="pose", dit="Je télécharge Strata, environ 90 Mo.", part=0)
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE + ("install.ps1" if WIN else "install.sh"), headers={"User-Agent": "GUSTAVE"}), timeout=40) as r: b = r.read(1 << 20)
    except OSError as e: raise Pas("Je n'arrive pas à joindre la page de Strata (%s)." % M._net(e, 60))
    if b"Strata Terminal" not in b[:400]: raise Pas("Ce que GitHub a rendu n'est pas l'installateur de Strata.")
    with open(f, "wb") as s: s.write(b)
    avait = bool(programme())
    try: code, t = _court(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", f] if WIN else ["sh", f], 1200)
    finally: os.remove(f)
    if code or not programme(): raise Pas("L'installateur de Strata s'est arrêté : %s" % (_propre(t)[-220:] or code))
    _garder(pose=True, version=(re.search(r"Terminal (\d[\w.]*)", t) or [0, ""])[1], avait=avait or bool(memo().get("avait")))

def _commande(port):
    m = memo(); return [programme(), "launch", "--family", FAMILLE, "--model", m.get("modele") or choix(), "--context", "32k", "--access", "local", "--port", str(port)] + (["--data-dir", m["dossier"]] if m.get("dossier") else [])
def _port():
    for p in (8080, 8081, 8082, 8090):
        with socket.socket() as s:
            s.settimeout(.4)
            if s.connect_ex(("127.0.0.1", p)): return p
    raise Pas("Les adresses dont Strata se sert sont toutes prises.")
def plan():
    """{go, libre, alerte} : ce que Strata compte télécharger ici. Il ne change rien."""
    if not memo().get("avait"): os.makedirs(dossier(), exist_ok=True); _garder(dossier=dossier())
    _c, t = _court(_commande(8080) + ["--plan", "--output", "json"], 120)
    try: d = json.loads(t[t.index("{"):])
    except ValueError: raise Pas("Strata n'a pas su dire ce qu'il compte faire : %s" % _propre(t)[-160:])
    if not d.get("ok"): raise Pas("Strata refuse : %s" % M._net((d.get("error") or {}).get("message"), 200))
    x = d["plan"].get("download") or {}; go = float(x.get("gb") or 0); libre = shutil.disk_usage(memo().get("dossier") or os.path.expanduser("~")).free / 1e9
    return {"go": round(go, 1), "libre": round(libre), "modele": "Qwen4-35B-A3B " + (memo().get("modele") or choix()), "manque": go > 0 and libre < go + 12}

def _poids(d): return sum(os.path.getsize(os.path.join(a, f)) for a, _s, F in os.walk(d) for f in F if os.path.exists(os.path.join(a, f))) / 1e9 if d else 0
def servir(go=0, relance=False):
    """Télécharge ce qui manque et met en service. Une coupure reprend où elle en était."""
    port = _port(); m = memo(); d = m.get("dossier") or ""; avant = _poids(d); G._poser("cede")                     # la carte doit être libre quand Strata la mesure
    _T.update(etape="service", dit="Strata se relance." if relance else "Strata prépare le moteur de ta carte.", part=0); p = _ouvrir(_commande(port) + ["--yes", "--no-tui"]); _P["p"] = p; lignes = []
    def lire():
        for l in p.stdout: l = _propre(l.decode("utf-8", "replace")); l and lignes.append(l); del lignes[:-40]
    fil = threading.Thread(target=lire, daemon=True); fil.start(); tour = 0
    while p.poll() is None:
        if _arret.wait(1): _couper(p); raise Pas("Arrêté. Ce qui est téléchargé reste, et sert à la reprise.")
        tour += 1
        if tour % 5 == 0 and go and d:
            fait = min(max(_poids(d) - avant, 0), go); _T.update(part=round(fait / go, 3), dit="Je télécharge le modèle : %s Go sur %s." % (("%.1f" % fait).replace(".", ","), ("%.1f" % go).replace(".", ",")) if fait < go * .995 else "Le modèle est là. Strata le prépare pour ta carte : quelques minutes.")
        if tour % 300 == 0: G._poser("cede")
    fil.join(5); fin = time.time() + (600 if not p.returncode else 0)
    if p.returncode: raise Pas("Strata s'est arrêté : %s" % next((l for l in reversed(lignes) if re.match(r"strata:|\[!\]", l)), lignes[-1] if lignes else p.returncode)[:400])
    _T.update(dit="Il charge le modèle, puis je lui pose une question.", part=1)
    while time.time() < fin:
        x = M._modeles(port)
        if isinstance(x, list) and x:
            r = M.prendre_(port, "", "", "Strata"); _garder(port=port, servi=True); return r
        if _arret.wait(3): raise Pas("Arrêté.")
    raise Pas("Strata a fini son installation, mais aucun modèle ne répond : il n'a sans doute pas de moteur pour cette carte.")

def _faire(f, *a):
    """Un seul travail à la fois, hors de la page. Raté : GUSTAVE reprend son modèle."""
    def tour():
        if not _un.acquire(blocking=False): return
        try: _arret.clear(); f(*a); _T.update(etape="", dit="", part=0)
        except (Pas, OSError, ValueError, subprocess.SubprocessError) as e: _T.update(etape="rate", dit=str(e)[:500], part=0); G.reveiller()
        finally: _P["p"] = None; _un.release()
    if _un.locked(): raise Pas("Strata travaille déjà.")
    threading.Thread(target=tour, daemon=True).start(); time.sleep(.2)
def arreter():
    """Arrête le serveur de Strata mis en service d'ici."""
    if programme() and memo().get("servi"):
        try: _court([programme(), "launch", "--stop"], 90)
        except (Pas, OSError): pass
    _garder(servi=False)
def retirer():
    m = memo(); arreter(); M.choisi() and M.oublier()
    if m.get("dossier") and os.path.basename(m["dossier"]) == "Strata" and not m.get("avait"): shutil.rmtree(m["dossier"], ignore_errors=True)
    if m.get("pose") and not m.get("avait"): shutil.rmtree(racine(), ignore_errors=True)
    try: os.remove(_f())
    except OSError: pass
def panneau():
    m = memo(); return {"la": bool(programme()), "pose": bool(m.get("pose")), "servi": bool(m.get("servi")), "travail": dict(_T), "non": possible(), "plan": m.get("plan") if programme() else None}
def ordonner(c):
    from . import accords as A
    f = c.get("faire")
    if f == "strata-poser":
        n = possible()
        if n: raise Pas(n)
        A.noter("Ce PC", "Installer Strata", "son installateur officiel")
        def g(): programme() or poser(); _T.update(dit="Strata est là. Je lui demande ce qu'il compte télécharger."); _garder(modele=choix()); _garder(plan=plan())
        _faire(g)
    elif f == "strata-servir":
        if not programme(): raise Pas("Strata n'est pas installé.")
        p = plan(); _garder(plan=p)
        if p["manque"]: raise Pas("Il manque de la place : %s Go à télécharger, plus 12 pour travailler, et %s Go libres. Change le dossier des modèles, ou fais de la place." % (str(p["go"]).replace(".", ","), p["libre"]))
        A.noter("Ce PC", "Mettre Strata en service", "%s, %s Go" % (p["modele"], p["go"])); _faire(servir, p["go"])
    elif f == "strata-arreter":
        _arret.set()
    elif f == "strata-retirer":
        if _un.locked(): raise Pas("Arrête d'abord ce qui est en cours.")
        A.noter("Ce PC", "Retirer Strata", ""); _faire(retirer)
    else: raise Pas("Demande inconnue")
def veiller():
    """Strata tourne à part et s'éteint avec le PC. Mis en service d'ici, il revient avec GUSTAVE."""
    def boucle():
        time.sleep(25); m = memo(); c = M.choisi()
        if m.get("servi") and programme() and c and c["port"] == m.get("port") and M._modeles(c["port"]) is None:
            try: _faire(servir, 0, True)
            except Pas: pass
    if memo().get("servi"): threading.Thread(target=boucle, daemon=True).start()
