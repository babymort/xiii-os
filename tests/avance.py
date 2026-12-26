#!/usr/bin/env python3
# OS XIII — essai de l'écriture à l'avance (OP9, greffe.py) : la tête ajoutée au modèle présent, sans rien changer d'autre à son fichier.
#   python3 tests/avance.py                 sur un petit fichier fabriqué ici, sans réseau
#   python3 tests/avance.py --reel mini     avec le vrai modèle et le vrai moteur : le gain mesuré, réglage par réglage
import json, os, re, struct, sys, tempfile, time, hashlib
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.environ["HOME"] = tempfile.mkdtemp(); sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(ICI, "config/includes.chroot/usr/lib/xiii"))
from xiii import config
config.partage = lambda n: os.path.join(ICI, "config/includes.chroot/usr/share/xiii", n)
from xiii import gustave as G, greffe as X, vitesse as V, puissance as PU
rate = []
def dire(ok, t): print(("  oui  " if ok else "  NON  ") + t, flush=True); ok or rate.append(t)

def fabriquer(f, etages, tete=False, al=32):
    """Un minuscule modèle : quelques clés, quelques tenseurs dont on connaît chaque octet."""
    t = lambda s: struct.pack("<Q", len(s.encode())) + s.encode(); K = [t("general.architecture") + struct.pack("<I", 8) + t("qwen35"), t("qwen35.block_count") + struct.pack("<II", 4, etages + tete), t("general.alignment") + struct.pack("<II", 4, al), t("tokenizer.ggml.tokens") + struct.pack("<IIQ", 9, 8, 3) + t("a") + t("é") + t("c")]
    if tete: K.append(t("qwen35.nextn_predict_layers") + struct.pack("<II", 4, 1))
    N = [("token_embd.weight", (8, 3))] + [("blk.%d.attn_q.weight" % i, (5 + i,)) for i in range(etages)] + ([("blk.%d.nextn.eh_proj.weight" % etages, (7,)), ("blk.%d.attn_q.weight" % etages, (9, 2))] if tete else []); infos = b""; corps = b""
    for i, (n, d) in enumerate(N):
        k = 4; [k := k * x for x in d]; infos += t(n) + struct.pack("<I", len(d)) + struct.pack("<%dQ" % len(d), *d) + struct.pack("<IQ", 0, len(corps)); o = bytes((i * 31 + j) % 251 for j in range(k)); corps += o + b"\0" * (-k % al)
    e = b"GGUF" + struct.pack("<IQQ", 3, len(N), len(K)) + b"".join(K) + infos; open(f, "wb").write(e + b"\0" * (-len(e) % al) + corps)
def ouvrir(f):
    with open(f, "rb") as s:
        _v, K, _fk, T, ft, al, _n = X.lire(s); d = (ft + al - 1) // al * al; R = {}
        for n, (dims, _t, ou) in T.items(): k = 4; [k := k * x for x in dims]; s.seek(d + ou); R[n] = (tuple(dims), s.read(k))
        return R

def sans_reseau():
    d = tempfile.mkdtemp(); a, b, c = (os.path.join(d, x) for x in ("base.gguf", "avec.gguf", "greffe.gguf")); fabriquer(a, 3); fabriquer(b, 3, True)
    with open(b, "rb") as s: _v, _K, _fk, T, ft, al, _n = X.lire(s)
    debut = (ft + al - 1) // al * al; N = [n for n in T if n.startswith("blk.3.")]; ou = min(T[n][2] for n in N); fin = os.path.getsize(b); L = sorted(N, key=lambda n: T[n][2]); bouts = [T[n][2] for n in L] + [fin - debut]
    f = {"base": "base.gguf", "octets": os.path.getsize(a), "depot": "x/y", "fichier": "avec.gguf", "plages": [[debut + ou, fin]], "tenseurs": [[n, T[n][0], T[n][1], bouts[i] - ou, bouts[i + 1] - bouts[i]] for i, n in enumerate(L)], "cles": {"qwen35.block_count": 4, "qwen35.nextn_predict_layers": 1}}
    tete = open(b, "rb").read()[debut + ou:]; f["sha256"] = hashlib.sha256(tete).hexdigest(); q = os.path.join(d, "tete"); open(q, "wb").write(tete); X.greffer(a, q, f, c); A, B, C = ouvrir(a), ouvrir(b), ouvrir(c); e = V.entete_gguf(c)
    dire(C == B and all(C[n] == A[n] for n in A), "Le modèle greffé contient l'ancien, octet pour octet, et la tête en plus"); dire(e["qwen35.block_count"] == 4 and e["qwen35.nextn_predict_layers"] == 1 and V.entete_gguf(a)["qwen35.block_count"] == 3, "Le nouveau fichier annonce sa tête, l'ancien n'a pas bougé")
    try: X.greffer(c, q, f, a + "2"); dire(False, "Une tête déjà posée est refusée")
    except ValueError: dire(not os.path.exists(a + "2"), "Une tête déjà posée est refusée")
    p = ("mini", "Rapide", "x/y", "base.gguf", 1.3, 3, {}); G.modele_local = lambda _p: a; X.fiches = lambda: {"mini": f}; dire(X.offre(p) == f and X.offre(("autre",) + p[1:]) is None, "La tête n'est proposée qu'au modèle qu'elle connaît")
    X.fiches = lambda: {"mini": dict(f, octets=f["octets"] + 1)}; dire(X.offre(p) is None, "Un fichier d'une autre version ne reçoit rien")
    class R:
        status = 206
        def __init__(s, b): s.b = b
        def __enter__(s): return s
        def __exit__(s, *a): pass
        def read(s, n): x, s.b = s.b[:n], s.b[n:]; return x
    vu = []; vrai = X.urllib.request.urlopen
    def faux(q, timeout=0): a_, b_ = map(int, q.get_header("Range")[6:].split("-")); vu.append((a_, b_)); return R(open(b, "rb").read()[a_:b_ + 1])
    X.urllib.request.urlopen = faux
    dire(open(X.recevoir(p, f), "rb").read() == tete and vu == [(debut + ou, fin - 1)], "Seule la tête est téléchargée, et vérifiée"); X.recevoir(p, f); dire(len(vu) == 1, "Une tête déjà reçue n'est pas reprise")
    os.remove(a + ".tete")
    try: X.recevoir(p, dict(f, sha256="0" * 64)); dire(False, "Une tête abîmée est jetée")
    except OSError: dire(not os.path.exists(a + ".tete") and not os.path.exists(a + ".tete.part"), "Une tête abîmée est jetée")
    X.urllib.request.urlopen = vrai

CHAT = "<|im_start|>user\nExplique à un débutant comment éclairer une interview avec deux lampes, en huit phrases.<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
CODE = "<|im_start|>user\nÉcris en Python une fonction qui renomme tous les fichiers .MXF d'un dossier d'après leur date, avec des commentaires.<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
CORRIGE = "<|im_start|>user\nCorrige seulement les fautes de ce texte et rends-le en entier, sans rien changer d'autre :\n\nLe tournage commence mardi matin a Lyon, dans l'ancien atelier de la rue des Tanneurs. L'équipe arrive à sept heures trente et décharge le camion par la cour. La première scène demande deux caméras, une lumière douce venant de la verrière et un son direct très propre, car la rue est calme jusqu'à neuf heures. Le comédien principal est attendu a huit heures pour le maquillage. Après le déjeuner, on passe dans le bureau du premier étage : prévoir les rallonges, le pied court et les gélatines orange. Les rushes sont copié deux fois avant de quitter le lieu, sur le disque de production et sur le disque de secours. La journée finit à dix-neuf heures et le matériel reste sur place, l'atelier est fermé a clé et surveillé.<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
REPETE = {"redire, ordinaire", "ngram-mod", "ngram-mod court", "ngram-simple", "ngram-simple 8/16", "ngram-simple 6/12", "ngram-map-k 8/16"}
FACONS = [("ngram-mod", ["--spec-type", "ngram-mod"]), ("ngram-mod court", ["--spec-type", "ngram-mod", "--spec-ngram-mod-n-match", "12", "--spec-ngram-mod-n-min", "8", "--spec-ngram-mod-n-max", "24"]), ("ngram-simple", ["--spec-type", "ngram-simple"]),
          ("ngram-simple 8/16", ["--spec-type", "ngram-simple", "--spec-ngram-simple-size-n", "8", "--spec-ngram-simple-size-m", "16"]), ("ngram-simple 6/12", ["--spec-type", "ngram-simple", "--spec-ngram-simple-size-n", "6", "--spec-ngram-simple-size-m", "12"]), ("ngram-map-k 8/16", ["--spec-type", "ngram-map-k", "--spec-ngram-map-k-size-n", "8", "--spec-ngram-map-k-size-m", "16"])]
def reel(k):
    """Télécharge le vrai modèle et sa tête, puis compare. Pas de carte graphique ici : c'est le cas le moins favorable."""
    import subprocess, urllib.request
    G.notifier = lambda *a: print("  ", *a[:2]); G.vulkan = lambda: False
    if os.path.isdir("/tmp/modeles"): os.environ["GUSTAVE_MODELES"] = "/tmp/modeles"
    p = G.installer(k); f = X.offre(p); m = G.materiel(); print(k, p[3], "|", m, flush=True); dire(bool(f), "Une tête existe pour ce modèle")
    if not f: return
    t = time.time(); q = X.recevoir(p, f); t1 = time.time(); c = X.greffer(G.modele_local(p), q, f, X._avec(G.modele_local(p))); print("  tête reçue en %.0f s, ajoutée en %.0f s" % (t1 - t, time.time() - t1)); ici = G.modele_local; exe = G.serveur_llama()
    os.makedirs(G.LUS, exist_ok=True)
    def essai(nom, fichier, plus):
        G.modele_local = lambda _p: fichier; cmd, env, _c, _n = G.commande(p, exe, port=V.PORT); j = open("/tmp/essai.log", "w"); pr = subprocess.Popen(cmd + plus, env=env, stdout=j, stderr=subprocess.STDOUT); t = time.time(); L = []; rss = 0
        try:
            while pr.poll() is None and time.time() - t < 240 and not V._sante(): time.sleep(.3)
            if not V._sante(): print("  %-22s ne démarre pas : %s" % (nom, open("/tmp/essai.log", errors="replace").read()[-700:])); return None
            for quoi, texte in (("parle", CHAT), ("corrige" if nom in REPETE else "code", CORRIGE if nom in REPETE else CODE)):
                corps = {"prompt": texte, "n_predict": 260 if quoi == "corrige" else 180, "cache_prompt": False, "temperature": 0}; r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:%d/completion" % V.PORT, json.dumps(corps).encode(), G.entetes()), timeout=600)); x = r["timings"]; L.append((round(x["predicted_per_second"], 2), x.get("draft_n_accepted", 0), x.get("draft_n", 0), r["content"]))
            rss = int(re.search(r"VmHWM:\s+(\d+)", open("/proc/%d/status" % pr.pid).read()).group(1)) / 1e6
            print("  %-22s parle %6.2f mots/s (%d/%d devinés)   code %6.2f mots/s (%d/%d)   mémoire %.2f Go" % (nom, *L[0][:3], *L[1][:3], rss), flush=True); return L
        finally: G.arreter(pr); G.modele_local = ici
    A = essai("ordinaire", ici(p), [])
    if not A: dire(False, "Le moteur démarre avec le modèle ordinaire"); return
    print("  >", A[0][3][:300].replace("\n", " ")); B = {}
    for nom, plus in [("redire, ordinaire", [])] + FACONS: essai(nom, ici(p), plus)          # la seconde colonne : corriger un texte, donc le recopier presque entier
    essai("tête sans s'en servir", c, [])
    for n in (1, 2, 3): B[n] = essai("devine %d" % n, c, ["--spec-type", "draft-mtp", "--spec-draft-n-max", str(n)])
    B[34] = essai("devine 3 si sûr", c, ["--spec-type", "draft-mtp", "--spec-draft-n-max", "3", "--spec-draft-p-min", "0.75"]); B[64] = essai("devine 6 si sûr", c, ["--spec-type", "draft-mtp", "--spec-draft-n-max", "6", "--spec-draft-p-min", "0.75"])
    dire(any(B.values()), "Le moteur accepte le modèle greffé"); M = [x for x in B.values() if x]
    if M: print("  >", M[0][0][3][:300].replace("\n", " ")); dire(any(x[0][2] and x[0][1] / x[0][2] > .3 for x in M), "La tête devine juste, assez souvent pour servir"); dire(M[0][0][3][:60] == A[0][3][:60], "Le texte commence comme celui du modèle ordinaire")
if "--reel" in sys.argv: reel(sys.argv[sys.argv.index("--reel") + 1])
else: sans_reseau()
print("\nÉcriture à l'avance : %s" % ("tout est bon" if not rate else "%d raté(s)" % len(rate))); sys.exit(bool(rate))
