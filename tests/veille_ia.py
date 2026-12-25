# OS XIII — essais de la veille (GA12), sans Internet : python3 tests/veille_ia.py [dossiers à charger]      --reel : vrai Hugging Face, vrai GitHub
# Application développée par Matthieu Lamotte.
import hashlib, io, json, os, sys, tempfile, time, zipfile
P = [a for a in sys.argv[1:] if a and not a.startswith("--")]; REEL = "--reel" in sys.argv; sys.stdout.reconfigure(encoding="utf-8")
H = tempfile.mkdtemp(prefix="veille-"); os.environ.update(HOME=H, USERPROFILE=H); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR")]
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L = os.path.join(R, "config/includes.chroot/usr/lib/xiii"); sys.path[:0] = P or [L if os.path.isdir(L) else "/usr/lib/xiii"]; sys.dont_write_bytecode = True
if os.name == "nt": import gustave_windows; gustave_windows.brancher(H)
from xiii import config
if not P and os.path.isdir(L): config.partage = lambda n: os.path.join(R, "config/includes.chroot/usr/share/xiii", n)
from xiii import veille_ia as V, moteurs as M, gustave as G, competences as K, trouver_competences as TR, arriere as RE, cerveau as C, majordome as MJ
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Veille : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
def leve(f, *a):
    try: f(*a); return ""
    except ValueError as e: return str(e)
G.notifier = lambda *a, **k: N.append(a); N = []; G.pret = lambda *a: True; G.ecrire_etat(actif="leger", ctx=8192); m = {"ram": 31, "avx2": True, "vram": 12, "gpu": "", "coeurs": 8}; G.materiel = lambda: m; G.regler(palier="leger")
if REEL:
    M.choisir("code", "coder-7b"); M.choisir("ecrire", "ministral-8b"); t = time.time(); L = V.regarder(lambda t: None); [print("   ", x["titre"], "|", x["dit"], "|", x["depot"], x.get("go")) for x in L]; X = M._hf("/api/models?filter=gguf&sort=trendingScore&direction=-1&limit=60&full=true"); C = V._connus(); print("    en vogue : %d, d'auteurs sûrs : %d, dont déjà au catalogue : %d ; les autres : %s" % (len(X), sum(d["id"].split("/")[0] in V.SURS for d in X), sum(d["id"].lower() in C for d in X), [(d["id"], V._licence(d), d.get("createdAt", "")[:10]) for d in X if d["id"].split("/")[0] in V.SURS and d["id"].lower() not in C][:14])); dire(all(x["depot"].count("/") == 1 for x in L), "vraie veille en %.0f s, %d trouvaille(s)" % (time.time() - t, len(L))); sys.exit(bool(rates))

# --- lire un nom
Q = {"unsloth/Qwen3.5-4B-GGUF": ("qwen", (3, 5), 4.0, set()), "bartowski/Qwen2.5-Coder-7B-Instruct-GGUF": ("qwen", (2, 5), 7.0, {"coder"}), "mistralai/Ministral-3-8B-Instruct-2512-GGUF": ("ministral", (3, 0), 8.0, set()), "unsloth/Qwen3-VL-4B-Instruct-GGUF": ("qwen", (3, 0), 4.0, {"vl"}), "unsloth/gemma-4-E4B-it-GGUF": ("gemma", (4, 0), 4.0, set()),
     "unsloth/phi-4-GGUF": ("phi", (4, 0), 0, set()), "unsloth/Qwen3.6-35B-A3B-GGUF": ("qwen", (3, 6), 35.0, set()), "ggml-org/gpt-oss-20b-GGUF": None}
r = {q: V.nom(q) for q in Q}; dire(all((r[q] and (*r[q][:3], set(r[q][3]))) == Q[q] for q in Q), "famille, version, taille d'après le nom", r)

# --- faux Hugging Face
j = lambda n: time.strftime("%Y-%m-%dT00:00:00", time.gmtime(time.time() - n * 86400)); d = lambda i, lic="apache-2.0", dl=90000, age=9, **k: dict({"id": i, "tags": ["gguf", "license:" + lic], "downloads": dl, "createdAt": j(age), "pipeline_tag": "text-generation"}, **k); TAILLES = {"unsloth/Qwen9-4B-GGUF": 2.9e9, "unsloth/Qwen9-VL-4B-GGUF": 2.9e9}
NEUFS = [d("unsloth/Qwen9-4B-GGUF"), d("unsloth/Qwen8-4B-GGUF"), d("unsloth/Qwen3.1-4B-GGUF"), d("unsloth/Qwen9-Coder-4B-GGUF"), d("unsloth/Qwen9-70B-GGUF"), d("unsloth/Qwen9-4B-uncensored-GGUF"), d("unsloth/Qwen10-4B-GGUF", "other")]
MODE = [d("unsloth/Geant-V4-Flash-GGUF"), d("unsloth/Annexe-3-GGUF"), d("unsloth/Etoile-2-12B-GGUF"), d("inconnu/Qwen-Super-GGUF"), d("unsloth/Vieux-1-8B-GGUF", age=300), d("unsloth/Gemma-Embed-4B-GGUF"), d("unsloth/Discret-1-8B-GGUF", dl=90), d("unsloth/Enorme-1-400B-GGUF"), d("unsloth/Codeur-1-7B-Coder-GGUF"), d("unsloth/Trois-1-7B-GGUF")]; demandes = []; panne = [False]
def hf(chemin):
    demandes.append(chemin)
    if panne[0]: raise M.Pas("Je n'arrive pas à joindre Hugging Face.")
    if "trendingScore" in chemin: return MODE
    if "?" in chemin and "/tree/" not in chemin: return NEUFS if "author=unsloth" in chemin and "search=qwen" in chemin else []
    i = chemin.removeprefix("/api/models/").split("/tree/")[0]
    if "Annexe" in i: return [{"path": "aide-%s-Q8_0.gguf" % i.split("/")[1].removesuffix("-GGUF"), "size": int(8e9), "lfs": {"oid": "ab" * 32}}] if "/tree/" in chemin else {"id": i, "sha": "f" * 40, "tags": ["license:mit"]}
    if "/tree/" in chemin: n = i.split("/")[1].removesuffix("-GGUF"); return [{"path": n + "-Q4_K_M.gguf", "size": int(TAILLES.get(i, 4.5e9)), "lfs": {"oid": "ab" * 32}}]
    return {"id": i, "sha": "f" * 40, "tags": ["gguf", "license:apache-2.0"], **({"gguf": {"total": 748e9}} if "Geant" in i else {})}
M._hf = hf; T = {}; TR._lire = lambda u, maxi=0: T[u] if u in T else (_ for _ in ()).throw(OSError("404"))
L = V.regarder(); t = {x["titre"]: x for x in L}; dire(list(t) == ["Qwen9 4B", "Etoile 2 12B", "Codeur 1 7B Coder"], "la version suivante de ce qui sert ici, puis deux nouveautés suivies ; ni licence fermée, ni inconnu, ni trop gros, ni petit fichier annexe d'un géant", list(t))
dire("plus récente" in L[0]["dit"] and L[0]["metier"] == "discuter" and "compare" in L[1]["dit"] and L[2]["metier"] == "code", "chacune dit pourquoi, sans promettre", L); dire(all(x.startswith("/api/models") for x in demandes) and "Matthieu" not in str(demandes) and len(demandes) < 25, "peu de demandes, seulement des noms de modèles", len(demandes))
dire(G.palier()[0] == "leger" and not M.etat().get("a_prendre") and not G.PAR_CLE.perso(), "rien n'est ajouté, rien n'est téléchargé")
r = V.ordonner({"quoi": "comparer", "id": L[0]["id"]}); dire(r["metier"] == "discuter" and r["id"] in G.PAR_CLE and not M.present(r["id"]), "« Comparer » ouvre le banc d'essai, le téléchargement se demande là", r); r = V.ordonner({"quoi": "taire", "id": L[1]["id"]}); dire(len(r["liste"]) == 2 and len(V.regarder()) < 3 and "Etoile" not in str(V.liste()), "« Ne plus en parler » est respecté la fois d'après", V.liste())
M.choisir("voir", "qwen-vl-4b"); NEUFS.append(d("unsloth/Qwen9-VL-4B-GGUF")); L = V.regarder(); dire(any(x["titre"].startswith("Qwen9 VL") and x["metier"] == "voir" for x in L), "un spécialiste est comparé aux spécialistes de son métier", L)

# --- les compétences venues de GitHub
AV, AP = (b"---\nname: devis-pro\ndescription: Quotes for film crews, %s\n---\n# Devis pro\n" % v + b"Always list the crew, the gear and the days. " * 6 for v in (b"v1", b"v2")); base = K.dossier() + "/Devis pro"; os.makedirs(base); open(base + "/SKILL.md", "wb").write(AV); json.dump({"depot": "a/b", "dossier": "skills/devis", "version": "1" * 40}, open(base + "/.origine.json", "w")); K.ecrire("Perso", "à moi"); K._cache.clear()
u = "https://raw.githubusercontent.com/a/b/HEAD/skills/devis/SKILL.md"; T[u] = AV; dire(not V.competences(), "inchangée : rien à dire"); T[u] = AP; L = V.competences(); dire([x["competence"] for x in L] == ["devis-pro"], "changée par son auteur : signalée, pas remplacée", L)
z = io.BytesIO()
with zipfile.ZipFile(z, "w") as f: f.writestr("b-HEAD/skills/devis/SKILL.md", AP); f.writestr("b-HEAD/skills/devis/run.py", "print(1)"); f.comment = b"2" * 40
T["https://codeload.github.com/a/b/zip/HEAD"] = z.getvalue(); TR._api = lambda c: {"tree": [{"type": "blob", "path": p, "size": 900} for p in ("skills/devis/SKILL.md", "skills/devis/run.py", "skills/autre/SKILL.md")]} if "/trees/" in c else {"full_name": "a/b", "name": "b", "pushed_at": j(1), "license": {"spdx_id": "MIT"}, "stargazers_count": 5}
V.regarder(); RE.relever(); x = next(x for x in V.liste() if x["genre"] == "competence"); i = V.ordonner({"quoi": "relire", "id": x["id"]})["id"]; f = TR.preparer(i); dire("v2" in f["texte"] and "v1" in open(base + "/SKILL.md").read(), "« Relire » montre la nouvelle, l'ancienne sert toujours")
y = TR.installer(i); dire(y["id"] == "devis-pro" and "v2" in open(base + "/SKILL.md").read() and not os.path.exists(base + "/run.py") and sum("Devis" in n for n in os.listdir(K.dossier())) == 1, "acceptée : elle prend la place de l'ancienne, sans doublon ni programme", os.listdir(K.dossier())); dire(not V.competences(), "et n'est plus signalée")
RE.relever(); RE.revenir(RE.points()[0]["id"]); dire("v1" in open(base + "/SKILL.md").read(), "l'ancienne se retrouve dans « Revenir en arrière »"); T.clear(); dire(V.competences() == [], "dépôt retiré de GitHub : ignoré")

# --- quand, et comment on le dit
class E:
    def __init__(s): s.dits = []
    def __getattr__(s, n): return lambda *a: None
    def reponse(s, t): s.dits.append(t)
MJ.Majordome.modele = lambda s, c, m, flux=True, **k: '{"action": "discuter"}' if c is MJ.CLASSER else "Réponse."
def conv(q): e = E(); C.Dialogue(e, moteur=lambda u="chat": (G.API, "gustave", "")).demander(q); return " ".join(e.dits)
from xiii.francais import plat
O = ["il existe mieux que tes modèles ?", "Y a-t-il de meilleurs modèles pour toi ?", "cherche s'il y a une version plus récente de ton modèle", "tes compétences sont à jour ?", "mets-toi à jour", "fais ta veille"]; NON = ["il existe mieux que ce micro ?", "cherche les nouveaux fichiers", "mets à jour le devis", "quels sont les meilleurs objectifs ?", "tes conseils sont meilleurs que les siens"]
dire(all(V.DEMANDE.search(plat(q)) for q in O) and not any(V.DEMANDE.search(plat(q)) for q in NON), "les demandes en français", ([q for q in O if not V.DEMANDE.search(plat(q))], [q for q in NON if V.DEMANDE.search(plat(q))])); r = conv("il existe mieux que tes modèles ?"); dire("Qwen9" in r and "Rien n'est installé" in r, "« il existe mieux que tes modèles ? »", r)
panne[0] = True; r = conv("fais ta veille"); dire("n'arrive pas" in r and V.liste(), "hors ligne : dit simplement, l'ancienne liste reste", r); panne[0] = False; V.time.sleep, dors = (lambda s, _v=time.sleep: _v(.05)), time.sleep; N.clear(); V._garder(t=time.time() - 8 * 86400, L=[]); V.veiller(); dors(1.5); a = len(N); V._garder(t=time.time() - 8 * 86400); dors(1); dire(a == 1 and "nouveauté" in N[0][0] and len(N) == 1, "chaque semaine, un seul message, et pas deux fois pour la même chose", N)
G.regler(veille=False); n = len(demandes); V._garder(t=time.time() - 9 * 86400); dors(.8); dire(len(demandes) == n and not V.panneau()["active"], "éteinte : aucune demande ne part"); V.time.sleep = dors
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(bool(rates))
