# OS XIII — ce que ce PC et GUSTAVE consomment (MO) : processeur, mémoire, carte graphique, disques, et la part de GUSTAVE.
#   lecture()            une photo de l'instant, pour la page et pour GUSTAVE lui-même. Rien ne tourne en fond : on mesure quand on regarde
#   repondre(texte)      « pourquoi tu prends autant de mémoire ? » : une réponse faite de mesures, sans demander à un modèle. None si la question est autre
# Application développée par Matthieu Lamotte.
import functools, glob, json, os, re, shutil, subprocess, sys, threading, time
from . import config, gustave as G
from .francais import plat
WIN = sys.platform == "win32"

# ---------------------------------------------------------------- mesurer
if WIN:
    import ctypes
    from ctypes import wintypes as W
    class _Pdh:
        """Les compteurs de Windows, par leur nom anglais : les mêmes sur un Windows français. Ils voient toutes les cartes graphiques, et la part de chaque programme."""
        def __init__(self):
            self.d = ctypes.windll.pdh; self.q = ctypes.c_void_p(); self.C = {}; self.d.PdhOpenQueryW(None, None, ctypes.byref(self.q))
            for n, c in (("cpu", r"\Processor Information(_Total)\% Processor Utility"), ("gpu", r"\GPU Engine(*)\Utilization Percentage"), ("vram", r"\GPU Adapter Memory(*)\Dedicated Usage"), ("prog", r"\GPU Process Memory(*)\Dedicated Usage")):
                h = ctypes.c_void_p()
                if self.d.PdhAddEnglishCounterW(self.q, c, None, ctypes.byref(h)) == 0: self.C[n] = h
            self.d.PdhCollectQueryData(self.q)
        class _V(ctypes.Structure): _fields_ = [("etat", ctypes.c_ulong), ("v", ctypes.c_double)]
        def lire(self): self.d.PdhCollectQueryData(self.q)
        def un(self, n):
            v = self._V(); return v.v if n in self.C and self.d.PdhGetFormattedCounterValue(self.C[n], 0x200, None, ctypes.byref(v)) == 0 else None
        def tous(self, n):
            if n not in self.C: return []
            class I(ctypes.Structure): _fields_ = [("nom", ctypes.c_wchar_p), ("x", self._V)]
            t, k = ctypes.c_ulong(0), ctypes.c_ulong(0); self.d.PdhGetFormattedCounterArrayW(self.C[n], 0x200, ctypes.byref(t), ctypes.byref(k), None)
            if not t.value: return []
            b = ctypes.create_string_buffer(t.value)
            if self.d.PdhGetFormattedCounterArrayW(self.C[n], 0x200, ctypes.byref(t), ctypes.byref(k), b): return []
            return [(x.nom, x.x.v) for x in ctypes.cast(b, ctypes.POINTER(I * k.value)).contents]
    @functools.lru_cache(1)
    def _pdh(): return _Pdh()
    class _MP(ctypes.Structure): _fields_ = [("cb", W.DWORD), ("f", W.DWORD)] + [(x, ctypes.c_size_t) for x in ("pic", "ws", "a", "b", "c", "d", "e", "g", "prive")]
    def _memoire_de(pid):
        k = ctypes.windll.kernel32; k.OpenProcess.restype = ctypes.c_void_p; h = k.OpenProcess(0x1000, False, int(pid))
        if not h: return 0
        m = _MP(); m.cb = ctypes.sizeof(m); f = k.K32GetProcessMemoryInfo; f.argtypes = [ctypes.c_void_p, ctypes.c_void_p, W.DWORD]; ok = f(h, ctypes.byref(m), m.cb); k.CloseHandle(ctypes.c_void_p(h)); return m.ws if ok else 0
else:
    def _memoire_de(pid):
        try: return next(int(l.split()[1]) * 1024 for l in open("/proc/%d/status" % int(pid)) if l.startswith("VmRSS"))
        except (OSError, StopIteration, ValueError): return 0

_avant = {}; _un = threading.Lock(); _H = []
def _cpu():
    if WIN: v = _pdh().un("cpu"); return round(min(100, v)) if v is not None else None
    a = list(map(int, open("/proc/stat").readline().split()[1:9])); b, _avant["cpu"] = _avant.get("cpu"), a
    if not b: return None
    t = sum(a) - sum(b); return round(100 * (1 - (a[3] + a[4] - b[3] - b[4]) / t)) if t > 0 else None
def _ram():
    if WIN: import gustave_windows as GW; return GW.memoire()
    m = {k: int(v.split()[0]) * 1024 for k, v in (l.split(":") for l in open("/proc/meminfo") if ":" in l)}; return m["MemTotal"], m["MemTotal"] - m.get("MemAvailable", m["MemFree"])
@functools.lru_cache(1)
def _smi(): return shutil.which("nvidia-smi")
def _carte():
    """{nom, part, utilise, total, degres, watts} de la carte graphique, ou None."""
    m = G.materiel(); R = None
    if _smi():
        try:
            o = subprocess.run([_smi(), "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5).stdout.splitlines()[0].split(","); f = lambda x: float(x) if re.fullmatch(r"\s*[\d.]+\s*", x) else None
            R = {"nom": o[0].strip(), "part": f(o[1]), "utilise": (f(o[2]) or 0) * 1048576, "total": (f(o[3]) or 0) * 1048576, "degres": f(o[4]), "watts": f(o[5])}
        except (OSError, subprocess.SubprocessError, IndexError, ValueError): pass
    if not R and WIN and m["vram"]:
        E = {}
        for n, v in _pdh().tous("gpu"): t = n.rsplit("engtype_", 1)[-1]; E[t] = E.get(t, 0) + v
        R = {"nom": m["gpu"], "part": round(min(100, max(E.values(), default=0))), "utilise": max((v for _n, v in _pdh().tous("vram")), default=0), "total": m["vram"] * 1073741824, "degres": None, "watts": None}
    if not R and not WIN:
        for f in glob.glob("/sys/class/drm/card*/device/mem_info_vram_used"):
            d = os.path.dirname(f); lire = lambda n: int(open(os.path.join(d, n)).read())
            try: R = {"nom": m["gpu"] or "Carte graphique", "part": lire("gpu_busy_percent"), "utilise": lire("mem_info_vram_used"), "total": lire("mem_info_vram_total"), "degres": None, "watts": None}
            except (OSError, ValueError): pass
    return R
def _en_carte(pids):
    """Octets de mémoire graphique pris par ces programmes, ou None si le système ne le dit pas."""
    if WIN: return sum(v for n, v in _pdh().tous("prog") if (m := re.match(r"pid_(\d+)_", n)) and int(m.group(1)) in pids)
    if not _smi(): return None
    try: L = subprocess.run([_smi(), "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5).stdout.splitlines(); return sum(int(l.split(",")[1]) * 1048576 for l in L if int(l.split(",")[0]) in pids)
    except (OSError, subprocess.SubprocessError, ValueError, IndexError): return None
def _degres():
    if WIN: return None                                                # Windows ne donne pas la température du processeur sans droits d'administrateur
    for d in glob.glob("/sys/class/hwmon/hwmon*"):
        try:
            if open(d + "/name").read().strip() in ("coretemp", "k10temp", "zenpower", "cpu_thermal"): return max(int(open(f).read()) for f in glob.glob(d + "/temp*_input")) / 1000
        except (OSError, ValueError): pass
def _disques():
    if WIN: L = [(x + ":", x + ":/") for x in "CDEFGHIJKLMNOPQRSTUVWXYZ" if os.path.isdir(x + ":/")]
    else: L = [("Système", "/")] + [(os.path.basename(p), p) for p in glob.glob("/media/*/*") + glob.glob("/run/media/*/*") + glob.glob("/mnt/*") if os.path.ismount(p)]
    R = []
    for n, p in L[:8]:
        try: d = shutil.disk_usage(p); R.append({"nom": n, "utilise": d.used, "total": d.total})
        except OSError: pass
    return R
def _gourmands():
    """[(programme, octets)] : la mémoire vive, les plus gros d'abord."""
    if WIN:
        import gustave_windows as GW, contextlib, io
        s = io.StringIO()
        with contextlib.redirect_stdout(s): GW.programmes()
        return [(a, int(b)) for a, _t, b in (l.rpartition("\t") for l in s.getvalue().splitlines()) if b.isdigit()][:6]
    T = {}
    for d in glob.glob("/proc/[0-9]*"):
        try: n = open(d + "/comm").read().strip(); T[n] = T.get(n, 0) + _memoire_de(os.path.basename(d))
        except OSError: pass
    return sorted(T.items(), key=lambda x: -x[1])[:6]

def moi():
    """La part de GUSTAVE : son modèle, le spécialiste s'il y en a un, et le reste."""
    from . import moteurs as MT
    e = G.lire_etat(); p = G.PAR_CLE.get(e.get("actif")); ici = e.get("etape") == "pret" and G.repond(); s = MT.etat(); sp = G.PAR_CLE.get(s.get("actif")) if s.get("actif") else None; pid = e.get("pid") if ici else 0; pid2 = s.get("pid") if sp else 0; P = [x for x in (pid, pid2) if x]
    return {"modele": p[1] if p else "", "go": p[4] if p else 0, "etape": "charge" if ici else "repos" if e.get("etape") == "repos" else e.get("etape", ""), "moteur": sum(map(_memoire_de, P)), "service": _memoire_de(os.getpid()), "carte": _en_carte(P) if P else 0, "specialiste": sp[1] if sp else "", "sert": round(time.time() - G.dernier_service())}
def lecture(gourmands=False):
    with _un:
        if WIN: _pdh().lire()
        c = _cpu()
        if c is None: time.sleep(.25); WIN and _pdh().lire(); c = _cpu()
        t, u = _ram(); g = _carte(); m = moi(); R = {"t": time.time(), "cpu": {"part": c, "coeurs": G.materiel()["coeurs"], "degres": _degres()}, "ram": {"utilise": u, "total": t}, "carte": g, "disques": _disques(), "gustave": m}
        if gourmands: R["gourmands"] = [{"nom": n, "ram": r} for n, r in _gourmands()]
        _H.append([R["t"], c, round(100 * u / t), g["part"] if g else None, round(100 * g["utilise"] / g["total"]) if g and g["total"] else None]); del _H[:-90]
        return dict(R, courbe=[x[1:] for x in _H if x[0] > time.time() - 300])

# ---------------------------------------------------------------- en parler
def go(n): return ("%.1f Go" % (n / 1073741824)).replace(".", ",") if n >= 1e9 else "%d Mo" % round(n / 1048576)
_CONSO = r"(?:consomm\w*|utilis\w*|prends?|bouff\w*|occup\w*|pomp\w*|mang\w*|charg\w*|pes\w*)"; _QUOI = r"(?:ram|memoire|vram|processeur|cpu|carte graphique|gpu|ressources?|batterie|energie|puissance)"
QUESTION = re.compile(r"\b(?:tu|t'|gustave|ton modele|vous)\b.{0,40}\b" + _CONSO + r"\b.{0,50}\b" + _QUOI + r"\b|\b(?:combien|quelle?|pourquoi)\b.{0,40}\b" + _QUOI + r"\b.{0,40}\b(?:tu|gustave|tes|ton|ta)\b|\b(?:pourquoi|combien)\b.{0,20}\b(?:tu|gustave)\b.{0,20}\b(?:consomm\w*|rame\w*|lent\w*)\b")
PC = re.compile(r"\b(?:monitoring|surveille\w* (?:le|mon|ce) (?:pc|ordinateur)|etat (?:des|du|de la) (?:composants?|processeur|carte graphique|materiel)|(?:temperature|charge|utilisation|occupation|consommation) (?:du|de la|des|de mon|de ma) (?:processeur|cpu|carte graphique|gpu|ram|memoire|pc|composants?)|qu'est[- ]ce qui (?:consomme|prend|utilise|bouffe|occupe).{0,30}(?:ram|memoire|processeur|carte|gpu|cpu|ressources))\b")
def dire_moi(r, p=""):
    m = r["gustave"]; from . import vitesse as V
    rep = V.REPOS.get(str(G.reglage().get("repos", "10")), "10 minutes"); apres = "Il rend cette place après %s sans question (Réglages, Vitesse et mémoire)." % rep if V.repos() else "Tu as choisi de le garder toujours chargé. Dans Réglages, Vitesse et mémoire, il peut rendre cette place quand il ne sert pas."
    if m["etape"] == "repos": return "En ce moment, presque rien : %s. Mon modèle « %s » a rendu sa mémoire, il revient en quelques secondes à ta prochaine question." % (go(m["service"]), m["modele"])
    if m["etape"] != "charge": return "Mon modèle n'est pas chargé. Le reste de GUSTAVE occupe %s." % go(m["service"])
    ou = []
    if m["carte"]: ou.append("%s sur la carte graphique" % go(m["carte"]))
    if m["moteur"]: ou.append("%s de mémoire vive" % go(m["moteur"]))
    t = "C'est mon modèle. « %s » pèse %s, et il doit être chargé en entier pour répondre vite : il occupe %s." % (m["modele"], G.go(m["go"]), " et ".join(ou) or "la mémoire de ce PC")
    if m["specialiste"]: t += " Un second modèle, « %s », est aussi chargé pour un travail récent." % m["specialiste"]
    if m["go"] > 10: t += " Un modèle plus léger en prendrait trois à quatre fois moins."
    return t + " Le reste de GUSTAVE prend %s. %s" % (go(m["service"]), apres)
def dire_pc(r):
    g = r["carte"]; L = ["**Processeur** : %s %% occupé%s" % (r["cpu"]["part"], ", %d °C" % r["cpu"]["degres"] if r["cpu"]["degres"] else ""), "**Mémoire vive** : %s sur %s (%d %%)" % (go(r["ram"]["utilise"]), go(r["ram"]["total"]), 100 * r["ram"]["utilise"] / r["ram"]["total"])]
    if g: L.append("**%s** : %s %% occupée, %s sur %s de mémoire%s" % (g["nom"] or "Carte graphique", round(g["part"] or 0), go(g["utilise"]), go(g["total"]), "".join([", %d °C" % g["degres"] if g["degres"] else "", ", %d W" % g["watts"] if g["watts"] else ""])))
    for d in r["disques"]: L.append("**Disque %s** : %s libres sur %s" % (d["nom"], go(d["total"] - d["utilise"]), go(d["total"])))
    m = r["gustave"]; L.append("**GUSTAVE** : %s" % ("au repos, %s" % go(m["service"]) if m["etape"] == "repos" else "%s de mémoire vive%s" % (go(m["moteur"] + m["service"]), ", %s sur la carte graphique" % go(m["carte"]) if m["carte"] else "")))
    if r.get("gourmands"): L.append("**Les plus gourmands en mémoire** : " + ", ".join("%s (%s)" % (x["nom"], go(x["ram"])) for x in r["gourmands"][:4]))
    return "- " + "\n- ".join(L)
def repondre(texte):
    p = plat(texte)
    if len(p) > 220: return None
    if QUESTION.search(p): return dire_moi(lecture())
    return dire_pc(lecture(True)) if PC.search(p) else None
def o_consommation(): r = lecture(True); return dire_pc(r) + "\n" + dire_moi(r)
# ---------------------------------------------------------------- prévenir, et se souvenir de la journée
def _journee(): return os.path.join(G.DOSSIER, "moniteur-24h.json")
def historique():
    """[[heure, processeur, mémoire, carte]] des dernières vingt-quatre heures, un point toutes les cinq minutes."""
    try: return [x for x in json.load(open(_journee(), encoding="utf-8")) if x[0] > time.time() - 86400]
    except (OSError, ValueError, TypeError, IndexError): return []
_dits = {}
def juger(r, avant=None):
    """[(clé, titre, texte)] : ce qui mérite d'être dit. Un pic ne compte pas : il faut que la lecture d'avant le montre aussi."""
    L = []; deux = lambda f: f(r) and avant is not None and f(avant); g = r["carte"] or {}
    for d in r["disques"]:
        reste = d["total"] - d["utilise"]
        if d["total"] > 30e9 and reste < max(5e9, min(20e9, d["total"] * .04)): L.append(("disque-" + d["nom"], "Le disque %s est presque plein" % d["nom"], "Il reste %s sur %s. Demande-moi « qu'est-ce qui prend de la place ? »." % (go(reste), go(d["total"]))))
    if deux(lambda x: (x["ram"]["utilise"] / max(1, x["ram"]["total"])) > .95): L.append(("ram", "La mémoire de ce PC est pleine", "%s en prend le plus (%s). Ferme-le si tu n'en as pas besoin." % (r["gourmands"][0]["nom"], go(r["gourmands"][0]["ram"])) if r.get("gourmands") else "Ferme un programme dont tu n'as pas besoin."))
    if deux(lambda x: ((x["carte"] or {}).get("degres") or 0) >= 88): L.append(("carte", "La carte graphique chauffe", "%d °C. Vérifie que l'air passe, et que rien ne bouche les grilles." % g["degres"]))
    if deux(lambda x: (x["cpu"]["degres"] or 0) >= 95): L.append(("cpu", "Le processeur chauffe", "%d °C. Il va ralentir pour se protéger. Un coup d'air dans le ventilateur aide souvent." % r["cpu"]["degres"]))
    return L
def veiller():
    def boucle():
        avant = None; time.sleep(60)
        while True:
            try:
                r = lecture(True); H = historique() + [[round(r["t"]), r["cpu"]["part"], round(100 * r["ram"]["utilise"] / max(1, r["ram"]["total"])), round(r["carte"]["part"] or 0) if r["carte"] else None]]; config.ecrire_json(_journee(), H[-300:], 0o600)
                if G.reglage().get("alertes_pc", True) is not False:
                    from . import avis
                    for k, t, x in juger(r, avant):
                        if time.time() - _dits.get(k, 0) > 6 * 3600: _dits[k] = time.time(); avis.dire(t, x, "alerte", "moniteur", "pc-" + k)
                avant = r
            except Exception as e: print("moniteur :", e, file=sys.stderr)
            time.sleep(300)
    threading.Thread(target=boucle, daemon=True).start()
def panneau(): return dict(lecture(True), journee=historique(), alertes=G.reglage().get("alertes_pc", True) is not False)
def ordonner(c):
    """« Rendre la mémoire » : le modèle se retire tout de suite, et revient à la prochaine question."""
    if c.get("faire") == "alertes": G.regler(alertes_pc=c.get("valeur") is True); return panneau()
    if c.get("faire") != "liberer": raise ValueError("Demande inconnue")
    if not G.ceder(): raise ValueError("GUSTAVE répond en ce moment. Réessaie juste après.")
    return panneau()
