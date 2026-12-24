# OS XIII — rapport de plantage en un clic.
# Toute erreur Python non rattrapée dans une application XIII écrit un rapport lisible dans ~/Rapports XIII/
# (erreur, version d'OS XIII, mémoire, dernières lignes des journaux) et affiche une notification
# « Voir le rapport / Ouvrir le dossier ». Une notification par application et par minute au plus.
import os, sys, re, time, datetime, linecache, traceback, subprocess, threading

DOSSIER = os.path.join(os.path.expanduser("~"), "Rapports XIII")
_dernier = [0.0]

def _app():
    a = os.path.basename(sys.argv[0] or "xiii") if sys.argv else "xiii"
    return a if a not in ("-c", "python3", "") else "xiii"

def _lire(chemin, n=40):
    try:
        with open(chemin, errors="replace") as f: return "".join(f.readlines()[-n:])
    except OSError: return "(absent)\n"

def _cmd(c, t=4):
    try: return subprocess.run(c, capture_output=True, text=True, timeout=t).stdout
    except Exception: return "(indisponible)\n"

def ecrire(typ, val, tb, contexte=""):
    os.makedirs(DOSSIER, exist_ok=True)
    app = _app(); h = datetime.datetime.now()
    f = os.path.join(DOSSIER, "%s_%s.txt" % (h.strftime("%Y-%m-%d_%H%M%S"), app))
    erreur = "".join(traceback.format_exception(typ, val, tb))
    vers = _lire("/etc/xiii/version.json", 20) if os.path.exists("/etc/xiii/version.json") else _lire("/etc/os-release", 10)
    with open(f, "w") as o:
        o.write("RAPPORT DE PLANTAGE — OS XIII\n%s\n\n" % ("=" * 40))
        o.write("Application : %s\nDate : %s\nCommande : %s\n%s\n" % (app, h.strftime("%d/%m/%Y %H:%M:%S"), " ".join(sys.argv), contexte))
        o.write("\n— Ce qui s'est passé —\n%s: %s\n" % (typ.__name__, val))
        o.write("\n— Détail technique —\n%s\n" % erreur)
        o.write("— Version —\n%s\nÉdition : %s\n" % (vers.strip(), _lire("/etc/xiii/edition", 1).strip()))
        o.write("\n— Mémoire —\n%s" % _cmd(["free", "-h"]))
        o.write("\n— Carte graphique —\nGSK_RENDERER=%s WLR_RENDERER=%s\n" % (os.environ.get("GSK_RENDERER", ""), os.environ.get("WLR_RENDERER", "")))
        o.write("\n— Erreurs rattrapées en silence —\n%s" % _lire(MUETTES, 30))
        o.write("\n— Journal du bureau (fin) —\n%s" % _lire(os.path.expanduser("~/.cache/xiii/bureau.log"), 30))
        o.write("\n— Journal de session (fin) —\n%s" % _cmd(["journalctl", "--user", "-n", "30", "--no-pager", "-o", "short"]))
    return f

def _notifier(f):
    if time.time() - _dernier[0] < 60: return
    _dernier[0] = time.time()
    app = _app().replace("xiii-", "").capitalize()
    try: subprocess.Popen(["/usr/local/lib/xiii/rapport-notif", f, app], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception: pass

def _crochet(typ, val, tb):
    sys.__excepthook__(typ, val, tb)       # toujours affiché dans le terminal / les journaux
    if issubclass(typ, KeyboardInterrupt): return
    try: _notifier(ecrire(typ, val, tb))
    except Exception: pass

# --- erreurs muettes : « except Exception: pass » cache aussi les vraies fautes de programme. Python prévient à chaque erreur rattrapée
# (sys.monitoring) : celles qu'un filet large avale dans une application XIII sont notées une fois, sans rien changer au programme.
MUETTES = os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), "xiii", "erreurs-muettes.log")
FAUTES = (NameError, AttributeError, TypeError, ImportError, AssertionError, NotImplementedError)         # jamais normales ; le reste (fichier absent, réseau coupé…) est attendu
_vues = set()

def _muette(code, position, err):
    if not isinstance(err, FAUTES) or "/xiii/" not in code.co_filename or getattr(_occupe, "oui", False): return
    if isinstance(err, ModuleNotFoundError) and not (err.name or "").startswith("xiii"): return          # module facultatif absent : prévu
    _occupe.oui = True
    try:
        ligne = next((l for _a, b, l in code.co_lines() if b > position and l), 0)
        if not re.match(r"\s*except(\s+(Base)?Exception\b.*)?\s*:", linecache.getline(code.co_filename, ligne)): return       # filet précis : voulu
        tb = err.__traceback__
        while tb and tb.tb_next: tb = tb.tb_next
        ou = "%s:%d" % (os.path.basename(tb.tb_frame.f_code.co_filename), tb.tb_lineno) if tb else "?"
        t = "%s:%d (%s) a caché %s, venu de %s : %s" % (os.path.basename(code.co_filename), ligne, code.co_name, type(err).__name__, ou, str(err).replace("\n", " ")[:160])
        if t in _vues: return
        _vues.add(t); avant = _lire(MUETTES, 400) if os.path.exists(MUETTES) else ""
        if t in avant: return
        os.makedirs(os.path.dirname(MUETTES), exist_ok=True)
        with open(MUETTES, "a" if avant.count("\n") < 300 else "w") as f: f.write("%s  %s  %s\n" % (datetime.datetime.now().strftime("%d/%m %H:%M"), _app(), t))
    except Exception: pass                                           # surtout ne jamais gêner le programme observé
    finally: _occupe.oui = False
_occupe = threading.local()

def ecouter_muettes():
    m = getattr(sys, "monitoring", None)
    if not m or m.get_tool(4): return
    m.use_tool_id(4, "xiii"); m.register_callback(4, m.events.EXCEPTION_HANDLED, _muette); m.set_events(4, m.events.EXCEPTION_HANDLED)

def installer():
    if getattr(sys, "_xiii_rapport", False) or os.environ.get("XIII_SANS_RAPPORT"): return
    sys._xiii_rapport = True; ecouter_muettes()
    sys.excepthook = _crochet
    threading.excepthook = lambda a: _crochet(a.exc_type, a.exc_value, a.exc_traceback)

def liste(n=50):
    try: L = sorted((x for x in os.listdir(DOSSIER) if x.endswith(".txt")), reverse=True)[:n]
    except OSError: return []
    out = []
    for x in L:
        try: d = datetime.datetime.strptime(x[:17], "%Y-%m-%d_%H%M%S")
        except ValueError: continue
        out.append((d, x[18:-4], os.path.join(DOSSIER, x)))
    return out
