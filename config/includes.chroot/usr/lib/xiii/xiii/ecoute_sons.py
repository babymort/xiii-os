# OS XIII — Reconnaissance des sons (façon macOS / iPhone) : le micro écoute en continu et OS XIII prévient, par une
# notification urgente et un flash de l'écran, quand il entend une sonnette, un bébé qui pleure, une alarme incendie, un
# chien, de l'eau qui coule, quelqu'un qui frappe à la porte… Tout reste sur l'ordinateur : modèle YAMNet de Google
# (AudioSet, 521 sons) exécuté avec ONNX Runtime, aucun son n'est enregistré ni envoyé.
#   xiii-ecoute-sons            service (lancé par le bureau quand Paramètres › Accessibilité › Reconnaissance des sons est actif)
#   xiii-ecoute-sons --fichier F.wav   classe un fichier (vérifications) ; --liste : les catégories
# Application développée par Matthieu Lamotte.
import os, sys, csv, time, json, subprocess
try: import numpy as np
except ImportError: np = None

DOSSIER = "/usr/share/xiii/sons"
MODELE, CLASSES = os.path.join(DOSSIER, "yamnet.onnx"), os.path.join(DOSSIER, "yamnet_class_map.csv")
# catégorie OS XIII : (nom affiché, icône, mots des classes AudioSet)
CATEGORIES = {
    "sonnette": ("Sonnette", "bell-ring", ["Doorbell", "Ding-dong"]),
    "porte": ("On frappe à la porte", "door-open", ["Knock", "Door", "Slam"]),
    "bebe": ("Bébé qui pleure", "baby", ["Baby cry, infant cry"]),
    "incendie": ("Alarme incendie / fumée", "flame", ["Smoke detector, smoke alarm", "Fire alarm"]),
    "alarme": ("Alarme, sirène", "siren", ["Alarm", "Alarm clock", "Siren", "Civil defense siren", "Buzzer"]),
    "telephone": ("Téléphone qui sonne", "phone-call", ["Telephone bell ringing", "Ringtone", "Telephone"]),
    "chien": ("Chien qui aboie", "dog", ["Dog", "Bark", "Howl"]),
    "chat": ("Chat", "cat", ["Cat", "Meow"]),
    "eau": ("Eau qui coule", "droplets", ["Water tap, faucet", "Sink (filling or washing)", "Bathtub (filling or washing)"]),
    "verre": ("Bris de verre", "glass-water", ["Shatter", "Glass"]),
    "bouilloire": ("Bouilloire, sifflement", "coffee", ["Kettle whistle", "Whistle"]),
    "voix": ("Quelqu'un parle", "message-circle", ["Speech", "Shout", "Yell"]),
}
DEFAUT = ["sonnette", "porte", "bebe", "incendie", "alarme", "telephone"]
SEUIL, REPETITION = 0.30, 2         # score minimal, nombre de fenêtres consécutives (≈ 1 s) avant d'alerter


class Classeur:
    def __init__(self):
        import onnxruntime as ort
        o = ort.SessionOptions(); o.intra_op_num_threads = 1; o.inter_op_num_threads = 1      # un seul cœur : discret sur un vieux PC
        self.s = ort.InferenceSession(MODELE, o, providers=["CPUExecutionProvider"])
        self.entree = self.s.get_inputs()[0].name
        with open(CLASSES, newline="") as f: self.noms = [r["display_name"] for r in csv.DictReader(f)]
        self.idx = {k: [i for i, n in enumerate(self.noms) if n in v[2]] for k, v in CATEGORIES.items()}

    def scores(self, onde):
        """onde : float32 mono 16 kHz dans [-1, 1] → moyenne des scores des 521 classes."""
        r = self.s.run(None, {self.entree: onde.astype(np.float32)})[0]
        return r.mean(axis=0) if r.ndim == 2 else r

    def categories(self, sc):
        return {k: float(max(sc[i] for i in ii)) if ii else 0.0 for k, ii in self.idx.items()}

    def top(self, sc, n=5):
        return [(self.noms[i], float(sc[i])) for i in np.argsort(-sc)[:n]]


def lire_wav(f):
    out = subprocess.run(["ffmpeg", "-loglevel", "quiet", "-i", f, "-ar", "16000", "-ac", "1", "-f", "s16le", "-"], capture_output=True).stdout
    return np.frombuffer(out, dtype=np.int16).astype(np.float32) / 32768


def alerter(k):
    nom, ic, _ = CATEGORIES[k]
    subprocess.Popen(["notify-send", "-a", "Reconnaissance des sons", "-u", "critical", "-i", ic, "-h", "string:sound-name:bell", "Son reconnu : " + nom,
                      time.strftime("à %H:%M:%S")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.Popen(["xiii-ctl", "flash"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)       # l'écran clignote (malentendants)


def service():
    sys.path.insert(0, "/usr/lib/xiii")
    from xiii import config
    c = Classeur(); actives = set(config.charger().get("sons_categories") or DEFAUT); t_cfg = time.time()
    p = subprocess.Popen(["ffmpeg", "-loglevel", "quiet", "-f", "pulse", "-i", "default", "-ar", "16000", "-ac", "1", "-f", "s16le", "-"], stdout=subprocess.PIPE)
    tampon = np.zeros(15600, dtype=np.float32); suite = {}; dernier = {}
    while True:
        b = p.stdout.read(16000)           # 0,5 s
        if not b: break
        x = np.frombuffer(b, dtype=np.int16).astype(np.float32) / 32768
        tampon = np.concatenate([tampon[len(x):], x])
        if np.abs(tampon).max() < 0.01: suite.clear(); continue        # silence : pas de calcul
        cat = c.categories(c.scores(tampon))
        if time.time() - t_cfg > 10: actives = set(config.charger().get("sons_categories") or DEFAUT); t_cfg = time.time()
        for k in actives:
            if cat.get(k, 0) >= SEUIL:
                suite[k] = suite.get(k, 0) + 1
                if suite[k] >= REPETITION and time.time() - dernier.get(k, 0) > 30: dernier[k] = time.time(); alerter(k)
            else: suite[k] = 0


def main():
    if "--liste" in sys.argv:
        print(json.dumps({k: v[0] for k, v in CATEGORIES.items()}, ensure_ascii=False)); return
    if "--fichier" in sys.argv:
        c = Classeur(); onde = lire_wav(sys.argv[sys.argv.index("--fichier") + 1]); sc = c.scores(onde)
        cat = c.categories(sc); print(json.dumps({"top": c.top(sc), "categories": {k: round(v, 3) for k, v in sorted(cat.items(), key=lambda x: -x[1])[:4]}}, ensure_ascii=False)); return
    if not os.path.exists(MODELE):
        subprocess.run(["notify-send", "-a", "Reconnaissance des sons", "Modèle absent", "Faites une mise à jour d'OS XIII (modèle YAMNet)."]); return
    service()
