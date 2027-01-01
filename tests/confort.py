#!/usr/bin/env python3
# OS XIII — essais de ce qui rend GUSTAVE agréable : vitesse et repos (OP), personnalité et sujets sensibles (PE), surveillance (MO), notifications (NO), pages créées (VI), voix (PA), allure (AP). Joué aussi sous Windows.
#   python3 tests/confort.py [CHEMINS DU CERVEAU]          sans modèle ni Internet
#   … --voix                                               télécharge en plus chaque voix et la fait vraiment parler
# Application développée par Matthieu Lamotte.
import io, json, os, re, struct, sys, tempfile, threading, time, wave
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]
sys.path[:0] = [x for x in ICI if os.path.isdir(x)] or ["/usr/lib/xiii"]; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P): config.partage = lambda n: os.path.join(P, n)
from xiii import apparence as AP, avis, cerveau as C, gustave as G, images as IM, moniteur as MO, parole as PA, personnalite as PE, visuels as VI, vitesse as V
rates = []; vraie = G.materiel
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
def refuse(f, *a, **k):
    try: f(*a, **k); return ""
    except ValueError as e: return str(e)
class E:
    voix = False
    def __init__(s): s.O, s.vues = [], []
    def outil(s, t): s.O.append(t)
    def visuel(s, *a): s.vues.append(a)
    def __getattr__(s, _n): return lambda *a, **k: None
G.notifier = lambda *a, **k: None

# --- vitesse : le bon modèle, les bons réglages
def pc(**k): m = dict({"ram": 31.0, "avx2": True, "vram": 0.0, "gpu": "", "coeurs": 8}, **k); G.materiel = lambda: m; V.vifs = lambda: m["coeurs"]; return m
m = pc(vram=12.0, gpu="NVIDIA GeForce RTX 4070"); p = G.PAR_CLE[G.choisir()] if G.choisir() in G.PAR_CLE else G.palier(); p = p if isinstance(p, tuple) else p; dire(p[4] + 1 <= 12, "32 Go et une carte de 12 Go : le modèle choisi tient en entier sur la carte", p[:5])
for nom, k in (("Vieux PC, 4 Go et deux cœurs", dict(ram=3.8, coeurs=2, avx2=False)), ("Portable de bureau, 8 Go", dict(ram=7.6, coeurs=4)), ("16 Go sans carte", dict(ram=15.5, coeurs=6))): pc(**k); x = G.palier(); dire(x[4] + 1 <= G.materiel()["ram"], "%s : %s, il tient en mémoire" % (nom, x[1]), x[:5])
aide = "--threads --ubatch-size --load-mode low(-1) --spec-type draft-mtp"; vk = G.moteur_vulkan; g = G.PAR_CLE["standard"]
m = pc(vram=12.0, gpu="NVIDIA GeForce RTX 4070"); G.moteur_vulkan = lambda e: True; w = G.WINDOWS; G.WINDOWS = True; o = V.options(g, "x", aide, m); G.WINDOWS = w; dire("--load-mode none" in " ".join(o) and "-ub 1024" in " ".join(o) and "--prio" not in o, "Carte graphique sous Windows : pas de seconde copie du modèle en mémoire vive", o)
G.moteur_vulkan = lambda e: False; m = pc(coeurs=4); o = V.options(g, "x", aide, m); dire("--prio -1" in " ".join(o) and "-ub 512" in " ".join(o) and "--threads 4" in " ".join(o), "Sans carte : les cœurs physiques, et le bureau passe avant", o)
gg = H + "/m.gguf"
def ecrire_gguf(cles):
    s = lambda t: struct.pack("<Q", len(t)) + t.encode(); b = b"GGUF" + struct.pack("<IQQ", 3, 0, len(cles))
    for k, t, v in cles: b += s(k) + struct.pack("<I", t) + (s(v) if t == 8 else struct.pack("<I", v))
    open(gg, "wb").write(b)
ml = G.modele_local; G.modele_local = lambda p: gg; ecrire_gguf([("general.architecture", 8, "qwen35"), ("qwen35.nextn_predict_layers", 4, 1)]); a = V.anticipe(g); ecrire_gguf([("general.architecture", 8, "qwen35")]); dire(a and not V.anticipe(g), "Lit dans le fichier du modèle s'il sait écrire à l'avance"); open(gg, "wb").write(b"GGUF\x03"); dire(not V.anticipe(g), "Un fichier abîmé ne fait rien tomber")
G.ecrire_etat(actif="standard", nom="Équilibré", etape="pret"); V.moteurs = lambda: {"base": "/a/llama-server", "cuda": "/b/llama-server"}; V.anticipe = lambda p, f="": True; V.nvidia = lambda: False; G.moteur_vulkan = lambda e: True; pc(vram=12.0, gpu="NVIDIA GeForce RTX 4070"); vus = []
def faux(p, exe, x): vus.append((exe, dict(x))); return (90 + (40 if "/b/" in exe else 0) + x["lot"] / 20, 30 * (1.6 if x.get("devine") == 2 else 1.1 if x.get("devine") else 1) + (5 if "/b/" in exe else 0))
def tour(): threading.Thread(target=lambda: (V.pause.wait(5), V.libre.set()), daemon=True).start(); return V.regler(lambda *a: faux(*a))
x = tour(); dire(x["moteur"] == "cuda" and x["lot"] == 2048 and x["devine"] == 2 and x["v"] > x["avant"][1], "L'essai garde le moteur, la lecture et l'écriture à l'avance les plus rapides", x); dire("au lieu de" in V.bilan(x) and V.moteur_de("standard") == "/b/llama-server" and "draft-mtp" in " ".join(V.options(g, "/b/x", aide)), "Le gain est dit en secondes, et servira au prochain démarrage", V.bilan(x))
o = " ".join(V.options(g, "/b/x", aide + " ngram-map-k")); dire("--spec-type ngram-map-k,draft-mtp" in o and "ngram-map-k" not in " ".join(V.options(g, "/b/x", aide)), "Recopier un passage déjà lu : toujours permis, si le moteur sait le faire", o)
# la tête d'anticipation : téléchargée et essayée seulement si le modèle tient dans la carte, gardée seulement si elle gagne
from xiii import greffe as GR
open(gg, "wb").write(b"ordinaire"); pris = []; V.anticipe = lambda p, f="": bool(f); GR.offre = lambda p: {"plages": [[0, 168000000]]}; GR.recevoir = lambda p, f, s: pris.append(1) or gg + ".tete"
def greffer(ici, q, f, dest): open(q, "wb").write(b"t"); open(dest, "wb").write(b"avec sa tete"); return dest
GR.greffer = greffer; x = tour(); dire(x["devine"] == 2 and "fichier" not in x and open(gg, "rb").read() == b"avec sa tete" and not [f for f in os.listdir(H) if f.startswith("m.gguf.")], "Écrire à l'avance va plus vite : la tête reste dans le modèle", (x, os.listdir(H)))
open(gg, "wb").write(b"ordinaire"); f_, faux = faux, lambda p, e, x: (100, 30 - 5 * bool(x.get("devine"))); x = tour(); dire(not x["devine"] and open(gg, "rb").read() == b"ordinaire" and not [f for f in os.listdir(H) if f.startswith("m.gguf.")], "Elle ralentit : le modèle d'origine n'a pas bougé", x)
pc(vram=0.0, gpu=""); pris.clear(); V.moteurs = lambda: {"base": "/a/llama-server"}; G.moteur_vulkan = lambda e: "puce" in (e or ""); x = tour(); dire(not pris and not x["devine"], "Sans carte graphique, elle n'est même pas téléchargée")
# la puce graphique intégrée d'un portable
poses = []; V.puce = lambda: "Intel(R) Iris(R) Xe Graphics"; G.installer_moteur = lambda d, vk: poses.append((os.path.basename(d), vk)); V.moteurs = lambda: {"base": "/a/llama-server", **({"puce": "/puce/llama-server"} if poses else {})}
faux = lambda p, e, x: (400, 12) if "puce" in e else (90, 13); x = tour(); dire(x["moteur"] == "puce" and poses == [("moteur-puce", True)] and V.moteur_de("standard") == "/puce/llama-server", "Portable : la puce graphique lit quatre fois plus vite, elle est gardée", x); faux = lambda p, e, x: None if "puce" in e else (90, 13); x = tour(); dire(x["moteur"] == "base", "Une puce qui calcule faux, ou ne démarre pas, est écartée", x)
V.puce = lambda: ""; V.moteurs = lambda: {"base": "/puce/llama-server"}; faux = lambda p, e, x: (90, 13) if x.get("puce") == 0 else (60, 8); x = tour(); dire(x.get("puce") == 0 and not V.sur_puce(g), "Sous OS XIII, le processeur seul est comparé à la puce", x)
V.moteurs = lambda: {"base": "/a/llama-server", "cuda": "/b/llama-server"}; faux = f_; G.moteur_vulkan = lambda e: True; pc(vram=12.0, gpu="NVIDIA GeForce RTX 4070"); tour()
pc(vram=8.0, gpu="Autre"); dire(V.profil("standard") == {}, "Autre carte graphique : l'essai d'avant ne compte plus"); pc(vram=12.0, gpu="NVIDIA GeForce RTX 4070")
def lent(p, exe, x): V.interrompre(); return (1, 1)
threading.Thread(target=lambda: (V.pause.wait(5), V.libre.set()), daemon=True).start(); dire("question" in refuse(V.regler, lent) and not V.pause.is_set() and not V.en_cours(), "Une question pendant l'essai : il s'arrête et rend la place")
G.modele_local = ml; G.moteur_vulkan = vk; dit = lambda s: (setattr(G, "dernier_service", lambda: time.time() - s), V.doit_dormir())[1]; G.cede = lambda: False; V.jeu = lambda: False
dire(dit(30) == "" and dit(700) == "repos", "Dix minutes sans question : la mémoire est rendue", (dit(30), dit(700))); G.regler(repos="0"); dire(dit(99999) == "", "Réglé sur Jamais : il reste prêt"); V.jeu = lambda: True; dire(dit(30) == "jeu" and dit(5) == "", "Un jeu en plein écran : la carte lui est laissée"); G.regler(repos="10")
from xiii import effort as EF
dire(EF.SECONDES["moyen"] <= 10 and EF.SECONDES["fort"] <= 60, "La réflexion ne fait plus attendre vingt secondes à chaque question", EF.SECONDES); G.materiel = vraie

# --- personnalité
d = C.Dialogue(E()); dire(PE.choisie() == "equilibre" and PE.dite() == "", "Équilibré au départ : rien d'ajouté aux consignes"); PE.regler({"choix": "direct"}); dire("sérieux et direct" in PE.dite() and "jamais au prix de l'exactitude" in PE.dite(), "Direct : le ton change, pas les règles")
PE.regler({"choix": "auto"}); T = {"Corrige ce script Python": "direct", "Écris le synopsis de mon court métrage": "creatif", "Je suis stressé, j'arrive plus à dormir": "calme", "Explique-moi le LUT": "expert", "Explique-moi pourquoi la mer est salée": "pedagogue", "Aide-moi à m'y mettre, je repousse tout": "coach"}
mal = {t: PE.juger(t) for t, k in T.items() if PE.juger(t) != k}; dire(not mal, "Auto : le ton suit la demande", mal); a = PE.ton(d, "Écris le synopsis de mon court métrage"); b = PE.ton(d, "Et la fin ?"); dire(a == b and a and PE.dite() == "", "Il le garde dans la conversation, sans faire relire ses consignes au modèle", (a[:40], b[:40])); dire("calme" in PE.ton(d, "Mon père est mort hier"), "Une mauvaise nouvelle : il change tout de suite")
dire("Écris d'abord" in refuse(PE.regler, {"choix": "perso"}), "« La mienne » demande un texte"); PE.regler({"choix": "perso", "texte": "Parle comme un pirate\x00"}); dire("pirate" in PE.dite() and "\x00" not in PE.dite(), "Une personnalité écrite par la personne"); dire("inconnue" in refuse(PE.regler, {"choix": "tyran"}), "Une personnalité inconnue est refusée")
dire(PE.prevenir("Que se passe-t-il après la mort ?") == "" and "Parler de tout" not in PE.dite(), "Au départ, « Parler de tout » est éteint"); PE.regler({"sans_filtre": True}); t = PE.dite(); dire("Pas de morale" in t and PE.prevenir("Que se passe-t-il après la mort ?") and not PE.prevenir("Range mes photos"), "Allumé : il répond franchement, et prévient sur un sujet sensible"); dire(all(x in t for x in ("mineur", "arme", "se faire du mal")), "Ce qui peut blesser quelqu'un reste fermé", t[-300:])
dire(IM.refus("portrait nu de mon actrice préférée") and not IM.refus("un arbre nu en hiver"), "Et les images gardent leurs limites, réglage ou pas", IM.refus("portrait nu de mon actrice préférée")); PE.regler({"sans_filtre": False, "choix": "equilibre"})

# --- surveillance
x = MO.lecture(True); time.sleep(.3); x = MO.lecture(True); print("          ", json.dumps(x, ensure_ascii=False)[:420]); dire(x["ram"]["total"] > 1e9 and 0 < x["ram"]["utilise"] < x["ram"]["total"] and x["disques"] and 0 <= (x["cpu"]["part"] or 0) <= 100, "Processeur, mémoire et disques mesurés", x); dire(x["gourmands"] and x["gourmands"][0]["ram"] > 1e6, "Et ce qui prend le plus de mémoire", x["gourmands"])
r = MO.repondre("Pourquoi tu consommes autant de RAM ?"); dire(r and re.search(r"\d", r) and ("Go" in r or "Mo" in r), "« Pourquoi tu consommes autant de RAM ? » : une réponse mesurée, sans modèle", r); dire(MO.repondre("Combien de mémoire a mon téléphone ?") is None and MO.repondre("Écris un poème") is None, "Une autre question ne le concerne pas", MO.repondre("Combien de mémoire a mon téléphone ?")); r = MO.repondre("Combien consomme ma carte graphique ?"); dire(r is None or isinstance(r, str) and len(r) > 10, "La carte graphique, si le PC en a une", r)
dire("consommation" in [o[0] for o in C.Dialogue(E()).outils], "GUSTAVE a l'outil pour regarder lui-même")

# --- notifications et téléchargements
n = avis.dire("Le modèle ne s'est pas installé", "Il manque 6 Go.", "erreur", "modele", "a"); dire(avis.dire("Le modèle ne s'est pas installé", "Il manque 6 Go.", "erreur", "modele", "a") == n and avis.liste()["neufs"] == 1, "Le même souci n'est pas répété"); avis.dire("Encore", "Autre raison", "erreur", "modele", "a"); dire([x["titre"] for x in avis.liste()["L"]] == ["Encore"], "Un sujet se met à jour au lieu de s'empiler", avis.liste()); avis.lus(); dire(avis.liste()["neufs"] == 0 and avis.liste()["L"], "Lues, elles restent consultables"); avis.retirer("a"); dire(not avis.liste()["L"], "Le souci réglé, elle s'en va")
for i in range(80): avis.dire("n%d" % i)
dire(len(avis.liste()["L"]) == avis.MAXI, "La liste ne grossit pas sans fin"); avis.vider(); avis.avance("x", "Modèle « Expert »", 5, 20); T = avis.telechargements(); dire(T == [{"nom": "Modèle « Expert »", "part": .25, "go": 0.0}], "Un téléchargement et sa part", T); avis.fini("x"); dire(not avis.telechargements(), "Fini, le liseré s'éteint")
tele = G._telecharger; G._telecharger = lambda *a: (_ for _ in ()).throw(OSError("<urlopen error [Errno 11001] getaddrinfo failed>"))
try: G.telecharger("https://x/y.gguf", H + "/y.gguf", "modele")
except OSError: pass
G._telecharger = tele; x = avis.liste()["L"][0]; dire(x["genre"] == "erreur" and "Pas de connexion" in x["texte"] and "Errno" not in x["texte"], "Un téléchargement raté se dit en clair", x)

# --- pages créées
dire(VI.voulue("Fais-moi une page qui compare les deux") and VI.voulue("crée un tableau de bord de mes dépenses") and not VI.voulue("Ouvre la page d'accueil de YouTube") and not VI.voulue("Résume la page 12"), "Reconnaît une demande de page")
i = VI.depuis_texte("Louer ou acheter", "Quarante jours.\n| Solution | Coût |\n|---|---|\n| Location | 6 000 € |\n| Achat | 3 100 € |\n1. Compte\n2. Demande\n<script>alert(1)</script>"); b = VI.servir(i)[0].decode(); dire('class="barres"' in b and "<table>" in b and 'class="etapes"' in b and "<script>alert" not in b, "D'un texte simple : graphique, tableau, étapes, et rien d'actif"); dire("connect-src 'none'" in VI.REGLES and "sandbox allow-scripts" in VI.REGLES and "allow-same-origin" not in VI.REGLES, "Une page créée est isolée : ni réseau, ni accès à GUSTAVE")
j = VI.creer("Louer ou acheter", "<h1>2</h1>", i); dire(j == i and VI.liste()[0]["versions"] == 2 and b"<h1>2" in VI.servir(i)[0] and b"barres" in VI.servir(i, 0)[0], "Une page corrigée garde l'ancienne version"); dire(VI.servir("../../etc") is None and "n'existe plus" in VI.o_creer_page("x", "y", "zzz") and VI.CREEE.search(VI.o_creer_page("a [b]\nc", "z")), "Un identifiant inventé ne sert rien")

# --- voix
dire(len(PA.VOIX) == 17 and sum(v[2] == "f" for v in PA.VOIX) == 8 and all(v[3] in PA.PACKS for v in PA.VOIX), "Seize voix, huit femmes et huit hommes, et celle de la personne"); D = os.path.join(config.partage("gustave-web"), "voix"); mal = [v[0] for v in PA.VOIX if v[3] != "pocket" and (not os.path.exists(D + "/%s.mp3" % v[0]) or os.path.getsize(D + "/%s.mp3" % v[0]) < 15000)]; dire(not mal, "Chacune a son extrait, à écouter avant de télécharger", mal)
dire("Télécharge" in refuse(PA.regler, {"voix": "siwis"}) and "Aucune voix" in refuse(PA.dire, "Bonjour"), "Sans voix installée : c'est dit"); os.makedirs(PA._d("siwis")); open(PA._d("siwis", "pret"), "w").close(); PA.regler({"voix": "siwis", "vitesse": 9, "hauteur": -40}); dire(PA.reglage()["vitesse"] == 1.5 and PA.reglage()["hauteur"] == -6, "Vitesse et hauteur bornées", PA.reglage())
t = PA.a_lire("## Prix\n- **6 Go** à 12 € (voir [ici](https://x.fr))\n```py\nx=1\n```\n| a | b |\nRendez-vous à 9h30 😀"); dire("gigas" in t and "euros" in t and "neuf heures trente" in t and not re.search(r"[*#`|😀]|https|x=1", t), "Lit le texte, pas sa mise en forme", t)
parler0 = PA._parler; PA._parler = lambda t, v, s, l="fr": ([0.0, .5, -.5] * 100, 22050); wv = wave.open(io.BytesIO(PA.dire("Bonjour", hauteur=5))); dire(abs(wv.getframerate() / 22050 - 2 ** (5 / 12)) < .01, "La hauteur change sans toucher à la voix", wv.getframerate()); PA.retirer("siwis"); dire(PA.reglage()["voix"] == "", "Retirer une voix la décoche")

if "--voix" in sys.argv:
    PA._parler = parler0; G.materiel = vraie
    for k in PA.PACKS:
        t0 = time.time(); PA.installer(k, True); dire(PA.present(k), "Voix « %s » installée en %d s" % (PA.PACKS[k][0], time.time() - t0), PA._e)
        for v in [v for v in PA.VOIX if v[3] == k][:2]: t0 = time.time(); wv = wave.open(io.BytesIO(PA.dire(PA.ESSAI, v[0], 1, 0))); s = wv.getnframes() / wv.getframerate(); x = struct.unpack("<%dh" % wv.getnframes(), wv.readframes(wv.getnframes())); dire(3 < s < 14 and max(map(abs, x)) > 3000, "%s dit la phrase : %.1f s de son en %.1f s" % (v[1], s, time.time() - t0), (s, max(map(abs, x))))

# --- allure
AP.ordonner({"visi": {"figure": "flame", "teinte": "<script>", "expressif": 900, "place": "dessus"}, "theme": {"mode": "sombre", "accent": "bleu"}}); x = AP.panneau(); dire(x["visi"]["figure"] == "flame" and x["visi"]["teinte"] == "ambre" and x["visi"]["expressif"] == 60 and x["theme"] == {"mode": "sombre", "accent": "bleu", "taille": "normal", "style": "relief"}, "Visi et le thème se gardent, une valeur inconnue reprend l'origine", (x["visi"], x["theme"]))
print("\n%s" % ("Tout est bon" if not rates else "%d ÉCHEC(S)" % len(rates))); sys.exit(bool(rates))
