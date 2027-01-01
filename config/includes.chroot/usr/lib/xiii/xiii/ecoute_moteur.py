# OS XIII — les moteurs d'écoute de GUSTAVE, chacun dans son propre programme : arrêté, il rend toute sa mémoire.
#   … fine BIBLIS MODELE FILS       transcrit (Parakeet). Entrée : taille sur 4 octets puis le son, 16 kHz, une voie, 16 bits. Sortie : une ligne JSON par son. Lancé par ecoute.py
#   … legere BIBLIS MODELE FILS     pareil, avec le petit modèle français (Kroko), pour les PC de moins de 6 Go et en attendant l'autre
#   … guet BIBLIS MODELE MICRO SENS          écoute le micro et guette « Gustave » au début d'une phrase. Sortie : une ligne JSON par événement. Lancé par oreille.py
# Le guet ne garde rien et n'envoie rien : le son passe en mémoire, et n'en sort que si le nom a été dit. Dans le silence, il ne fait que mesurer le volume.
# Lancé avec « python3 -I » : ce fichier n'importe rien d'autre de GUSTAVE. Application développée par Matthieu Lamotte.
import array, base64, collections, json, math, os, re, struct, subprocess, sys, threading, time, unicodedata

HZ = 16000; PAS = HZ // 10                                             # le micro est lu par dixièmes de seconde
def dire(**k): sys.stdout.write(json.dumps(k) + "\n"); sys.stdout.flush()
def biblis(d):
    if d:
        sys.path.insert(0, d); l = os.path.join(d, "sherpa_onnx", "lib")
        if sys.platform == "win32" and os.path.isdir(l): os.add_dll_directory(l)
    import sherpa_onnx
    return sherpa_onnx
def petit(S, d, sens=2.5, fils=1):
    """Le petit modèle français. « Gustave » est un nom rare : sans ce coup de pouce, il l'écrit « du stade » ou « Gusta » une fois sur cinq (mesuré le 26/12 sur 84 phrases)."""
    noms = os.path.join(d, "noms.txt")
    return S.OnlineRecognizer.from_transducer(tokens=os.path.join(d, "tokens.txt"), encoder=os.path.join(d, "encoder.onnx"), decoder=os.path.join(d, "decoder.onnx"), joiner=os.path.join(d, "joiner.onnx"), num_threads=fils, provider="cpu",
                                              decoding_method="modified_beam_search", max_active_paths=4, hotwords_file=noms, hotwords_score=sens, modeling_unit="cjkchar")

# ---------------------------------------------------------------- transcrire
def transcrire(genre, bib, d, fils):
    S = biblis(bib); j = lambda n: os.path.join(d, n)
    if genre == "fine": R = S.OfflineRecognizer.from_transducer(encoder=j("encoder.int8.onnx"), decoder=j("decoder.int8.onnx"), joiner=j("joiner.int8.onnx"), tokens=j("tokens.txt"), num_threads=fils, model_type="nemo_transducer")
    else: R = petit(S, d, 1.5, fils)
    try: import numpy as np; lire = lambda b: np.frombuffer(b, "<i2").astype("float32") / 32768
    except ImportError: lire = lambda b: [x / 32768 for x in array.array("h", b)]
    dire(pret=True); e = sys.stdin.buffer
    while len(t := e.read(4)) == 4:
        a = lire(e.read(struct.unpack("!I", t)[0]))
        try:
            s = R.create_stream(); s.accept_waveform(HZ, a)
            if genre == "fine": R.decode_stream(s); x = s.result.text
            else:
                s.accept_waveform(HZ, [0.0] * int(HZ * 1.6)); s.input_finished()          # sans ce silence, il avale la fin du dernier mot
                while R.is_ready(s): R.decode_stream(s)
                x = R.get_result(s)
            dire(texte=x)
        except Exception as y: dire(erreur=str(y)[:200])

# ---------------------------------------------------------------- le micro
def micro_windows(nom):
    """Le micro choisi dans Windows, ou celui dont le nom est donné. Rend des morceaux d'un dixième de seconde ; s'arrête si le micro disparaît."""
    import ctypes
    W, K = ctypes.windll.winmm, ctypes.windll.kernel32; P = ctypes.c_void_p; K.CreateEventW.restype = P; K.WaitForSingleObject.argtypes = [P, ctypes.c_uint32]
    class F(ctypes.Structure): _pack_ = 1; _fields_ = [("tag", ctypes.c_uint16), ("voies", ctypes.c_uint16), ("hz", ctypes.c_uint32), ("oct", ctypes.c_uint32), ("bloc", ctypes.c_uint16), ("bits", ctypes.c_uint16), ("cb", ctypes.c_uint16)]
    class H(ctypes.Structure): _fields_ = [("p", P), ("n", ctypes.c_uint32), ("lu", ctypes.c_uint32), ("u", ctypes.c_size_t), ("etat", ctypes.c_uint32), ("b", ctypes.c_uint32), ("s", P), ("r", ctypes.c_size_t)]
    for f in ("waveInPrepareHeader", "waveInUnprepareHeader", "waveInAddBuffer"): getattr(W, f).argtypes = [P, P, ctypes.c_uint32]
    for f in ("waveInStart", "waveInReset", "waveInClose"): getattr(W, f).argtypes = [P]
    n = next((i for i, x in micros_windows() if x == nom), -1) if nom else -1; h = P(); ev = K.CreateEventW(None, 0, 0, None); f = F(1, 1, HZ, HZ * 2, 2, 16, 0)
    r = W.waveInOpen(ctypes.byref(h), ctypes.c_uint32(n & 0xffffffff), ctypes.byref(f), P(ev), P(0), 0x50000)
    if r: raise OSError("aucun micro" if r in (2, 6) else "le micro est refusé ou déjà pris (%d)" % r)
    B = []
    try:
        for _ in range(8): m = ctypes.create_string_buffer(PAS * 2); x = H(ctypes.cast(m, P), PAS * 2, 0, 0, 0, 0, None, 0); x.m = m; W.waveInPrepareHeader(h, ctypes.byref(x), ctypes.sizeof(x)); W.waveInAddBuffer(h, ctypes.byref(x), ctypes.sizeof(x)); B.append(x)
        W.waveInStart(h); i = 0; vu = time.time()
        while True:
            x = B[i % 8]
            if not x.etat & 1:
                if time.time() - vu > 3: raise OSError("le micro ne donne plus rien")
                K.WaitForSingleObject(ev, 200); continue
            vu = time.time(); d = x.m.raw[:x.lu]; r = W.waveInAddBuffer(h, ctypes.byref(x), ctypes.sizeof(x)); i += 1
            if r: raise OSError("le micro a été débranché")
            yield d
    finally: W.waveInReset(h); [W.waveInUnprepareHeader(h, ctypes.byref(x), ctypes.sizeof(x)) for x in B]; W.waveInClose(h)
def micros_windows():
    import ctypes
    class C(ctypes.Structure): _fields_ = [("a", ctypes.c_uint16), ("b", ctypes.c_uint16), ("c", ctypes.c_uint32), ("nom", ctypes.c_wchar * 32), ("f", ctypes.c_uint32), ("v", ctypes.c_uint16), ("r", ctypes.c_uint16)]
    W = ctypes.windll.winmm; R = []
    for i in range(W.waveInGetNumDevs()):
        c = C()
        if not W.waveInGetDevCapsW(ctypes.c_size_t(i), ctypes.byref(c), ctypes.sizeof(c)): R.append((i, c.nom))
    return R
def micro_linux(nom):
    import shutil
    c = ["parec", "--raw", "--format=s16le", "--rate=%d" % HZ, "--channels=1", "--latency-msec=100"] + (["--device=" + nom] if nom else []) if shutil.which("parec") else ["pw-record", "--rate", str(HZ), "--channels", "1", "--format", "s16"] + (["--target", nom] if nom else []) + ["-"] if shutil.which("pw-record") \
        else ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "pulse", "-i", nom or "default", "-ar", str(HZ), "-ac", "1", "-f", "s16le", "-"]
    try: p = subprocess.Popen(c, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError: raise OSError("aucun programme pour lire le micro") from None
    try:
        while len(d := p.stdout.read(PAS * 2)) == PAS * 2: yield d
        raise OSError("aucun micro")
    finally: p.kill(); p.wait()
def micro_fichier(f):
    """Pour les essais : un enregistrement joué comme un micro, puis du silence."""
    with open(f, "rb") as s:
        while d := s.read(PAS * 2): yield d.ljust(PAS * 2, b"\0"); time.sleep(float(os.environ.get("GUSTAVE_PAS", "0.1")))
    for _ in range(30): yield b"\0" * (PAS * 2); time.sleep(float(os.environ.get("GUSTAVE_PAS", "0.1")))
def micro(nom): return micro_fichier(nom[8:]) if nom.startswith("fichier:") else micro_windows(nom) if sys.platform == "win32" else micro_linux(nom)

# ---------------------------------------------------------------- « Gustave ! »
def plat(t): return "".join(c for c in unicodedata.normalize("NFD", t.lower().replace("’", "'")) if not unicodedata.combining(c))
AVANT = {"he", "hey", "eh", "et", "ok", "okay", "ho", "oh", "ah", "dis", "dit", "di", "bon", "bah", "alors", "salut", "bonjour", "bonsoir", "coucou", "allo", "donc", "sinon", "attends", "ecoute", "s'il", "te", "plait", "stp"}
def mots(T, Q):
    """[(mot, quand il commence, quand il finit)] à partir des morceaux que rend le moteur, où une espace ouvre un mot."""
    R = []
    for x, q in zip(T, Q):
        for i, y in enumerate(re.split(r"( )", x.replace("▁", " "))):
            if y == " " or not R: R.append(["", None, q])
            if y.strip(): m = R[-1]; m[0] += y; m[1] = q if m[1] is None else m[1]; m[2] = q
    return [(m, a, b) for m, a, b in R if m]
def appel(M):
    """La place de « Gustave » dans ces mots s'il sert à appeler : au début, après un petit mot (« dis Gustave »), ou après un silence. « J'ai vu Gustave hier » n'appelle personne."""
    for i, (m, a, _b) in enumerate(M):
        if "gustav" not in plat(m): continue
        if all(plat(x[0]).strip(".,!? ") in AVANT for x in M[:i]) and i < 5 or i and a - M[i - 1][2] >= .5: return i
    return -1

class Guet:
    """Reçoit le micro par dixièmes de seconde, rend les événements : {nom} dès que le nom est entendu, puis {phrase, texte} quand la personne se tait."""
    def __init__(self, R, sens="normale"):
        import numpy as np
        self.np, self.R, self.sens = np, R, sens; self.bruit = .004; self.avant = collections.deque(maxlen=6); self.s = None; self.volume = 0.0; self.suite = 0; self.est_suite = False; self.voix = 0          # suite : dixièmes de seconde pendant lesquels une phrase n'a pas besoin de son nom
    def ouvrir(self): self.s = self.R.create_stream(); self.son = []; self.calme = 0; self.nom = None; self.n = 0
    def nourrir(self, x):
        self.s.accept_waveform(HZ, x); self.n += len(x)
        while self.R.is_ready(self.s): self.R.decode_stream(self.s)
    def lire(self): return mots(self.R.tokens(self.s), self.R.timestamps(self.s))
    def entendre(self, d):
        np = self.np; x = np.frombuffer(d, "<i2").astype("float32") / 32768; e = self.volume = float(np.sqrt((x * x).mean())); self.bruit = max(.0006, e) if e < self.bruit else min(.03, self.bruit * 1.012); fort = e > max(.0025, self.bruit * 2.2)
        if self.s is None:
            self.avant.append(x)
            if not fort:
                if self.suite: self.suite -= 1; return [] if self.suite else [{"rien": True}]
                return []
            self.ouvrir(); self.son = list(self.avant); self.avant.clear(); [self.nourrir(y) for y in self.son]; self.est_suite = self.suite > 0; self.voix = 0
            if self.est_suite: self.nom = 0
        else: self.son.append(x); self.nourrir(x)
        self.calme = 0 if fort else self.calme + 1; self.voix += fort; R = []
        if self.est_suite and self.voix == 3 and fort: R.append({"parle": True})
        if self.nom is None:
            if self.calme == 6: self.nourrir(np.zeros(PAS * 8, "float32"))          # la personne s'est tue : le moteur finit ce qu'il avait commencé
            M = self.lire(); i = appel(M)
            if i >= 0: self.nom = max(0, int(M[i][1] * 10) - 4); R.append({"nom": True})
            elif self.calme >= 6: self.s = None; self.avant.extend(self.son[-3:])
            elif len(self.son) > 80 and self.calme >= 2: self.avant.extend(self.son[-4:]); self.s = None          # on parle depuis longtemps, sans l'appeler : on repart à une respiration
            elif len(self.son) > 300: self.s = None                    # une musique, une machine : rien à en tirer
        elif self.calme >= 9 or len(self.son) - self.nom > 200:
            self.nourrir(np.zeros(PAS * 10, "float32")); M = self.lire(); i = appel(M) if self.est_suite else max(0, appel(M)); s = np.concatenate(self.son[self.nom:]); self.s = None
            if self.est_suite and self.voix < 3: self.suite = max(1, self.suite - len(self.son)); return R          # une porte, un clavier : il attend toujours
            R.append({"phrase": base64.b64encode((np.clip(s, -1, 1) * 32767).astype("<i2").tobytes()).decode(), "texte": " ".join(m for m, _a, _b in M[i + 1:]).strip(), **({"suite": True} if self.est_suite else {})}); self.suite = 0 if self.est_suite or R[-1]["texte"] else 90; self.est_suite = False          # « Gustave » tout seul : la phrase d'après est pour lui, sans attendre que la fenêtre soit ouverte
        return R

def guetter(bib, d, nom, sens):
    ordres = {"pause": False, "mesure": False, "fin": False}
    def lire():
        for l in sys.stdin.buffer:
            try: ordres.update(json.loads(l))
            except ValueError: pass
        os._exit(0)                                                    # GUSTAVE s'est arrêté : ne pas continuer d'écouter seul
    try:
        if sys.platform == "win32": import ctypes; ctypes.windll.kernel32.SetStdHandle(ctypes.c_uint32(-10 & 0xffffffff), None); ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
        else: os.nice(5)
    except (OSError, AttributeError): pass
    G = Guet(petit(biblis(bib), d, {"basse": 1.5, "haute": 3.5}.get(sens, 2.5)), sens)
    threading.Thread(target=lire, daemon=True).start()                 # après le modèle : sous Windows, charger une bibliothèque pendant qu'un fil lit l'entrée bloque les deux
    dire(pret=True); muet = 0; haut = 0.0; n = 0
    try:
        for x in micro(nom):
            if "suite" in ordres: G.suite = int(ordres.pop("suite") or 0); G.s = None if G.suite else G.s
            if ordres["pause"]: G.s = None; G.avant.clear(); continue
            for r in G.entendre(x): dire(**r)
            muet = muet + 1 if not any(x) else 0; haut = max(haut, G.volume); n += 1
            if muet == 50 and not nom.startswith("fichier:"): dire(muet=True)
            if ordres["mesure"] and n % 2 == 0: dire(niveau=round(min(1, max(0, 1 + math.log10(max(1e-4, haut)) / 3.2)), 2), bruit=round(G.bruit, 4)); haut = 0.0
    except OSError as e: dire(erreur=str(e))

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "guet": guetter(*a[1:5]); os._exit(0)                   # un fil attend encore des ordres
    else: transcrire(a[0], a[1], a[2], int(a[3]))
