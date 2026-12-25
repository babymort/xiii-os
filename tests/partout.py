# OS XIII — essais du « même GUSTAVE partout » (GA11) : deux vrais programmes GUSTAVE, deux dossiers, un code recopié : python3 tests/partout.py [dossiers à charger]
# Application développée par Matthieu Lamotte.
import json, os, subprocess, sys, tempfile, time, zipfile, io, shutil
P = [a for a in sys.argv[1:] if a and not a.startswith("--")]; AUTRE = "--autre" in sys.argv; sys.stdout.reconfigure(encoding="utf-8"); sys.stdin.reconfigure(encoding="utf-8")
H = tempfile.mkdtemp(prefix="partout-"); os.environ.update(HOME=H, USERPROFILE=H); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR", "OneDrive")]
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L = os.path.join(R, "config/includes.chroot/usr/lib/xiii"); sys.path[:0] = P or [L if os.path.isdir(L) else "/usr/lib/xiii"]; sys.dont_write_bytecode = True
if os.name == "nt": import gustave_windows; gustave_windows.brancher(H)
from xiii import config
if not P and os.path.isdir(L): config.partage = lambda n: os.path.join(R, "config/includes.chroot/usr/share/xiii", n)
from xiii import partout as T, arriere as RE, boitier as B, competences as K, distance as D, emprunt as EM, gustave as G, moteurs as M, souvenirs as S
G.notifier = lambda *a, **k: None; G.pret = lambda *a: True; G.ecrire_etat(actif="mini", ctx=6144); G.materiel = lambda: {"ram": 7.5 if AUTRE else 31, "avx2": True, "vram": 0, "gpu": "", "coeurs": 8}; G.regler(palier="mini")
T.socket.gethostname = lambda: "Portable" if AUTRE else "Tour"
def fichiers(): b = K.dossier(); return sorted(os.path.relpath(os.path.join(c, f), b).replace(os.sep, "/") for c, _d, fs in os.walk(b) for f in fs)
def etat(): return {"fichiers": fichiers(), "memoire": S.lire(), "etats": {k: v for k, v in K._etat().items() if v}, "melange": M.melange(), "panneau": T.panneau(), "points": [p["dit"] for p in RE.points()]}
G_ = {"etat": etat, "code": lambda: B.nouveau_code(), "ordre": lambda c: T.ordonner(c), "passer": T.passer, "ecrire": lambda n, t, i=None: K.ecrire(n, t, i=i), "lire": lambda f: open(os.path.join(K.dossier(), f), encoding="utf-8").read(), "retenir": lambda x: S.retenir([tuple(x)]), "retirer": lambda x: S.retirer([tuple(x)]),
      "choisir": M.choisir, "eteindre": lambda i: K.basculer(i, False), "enlever": lambda n: shutil.rmtree(os.path.join(K.dossier(), n)), "regler": lambda **k: G.regler(**k), "oublier": lambda: T._etats.clear()}
if AUTRE:
    porte = B.ouvrir(0, "127.0.0.1"); print(json.dumps({"port": porte.server_port}), flush=True)
    for l in sys.stdin:
        o = json.loads(l)
        try: r = {"ok": G_[o["f"]](*o.get("a", []), **o.get("k", {}))}
        except Exception as e: r = {"erreur": "%s: %s" % (type(e).__name__, e)}
        print(json.dumps(r, ensure_ascii=False), flush=True)
    sys.exit()
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Partout : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
def leve(f, *a):
    try: f(*a); return ""
    except ValueError as e: return str(e)
b = subprocess.Popen([sys.executable, "-X", "utf8", os.path.abspath(__file__), "--autre", *P], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8"); port = json.loads(b.stdout.readline())["port"]
def B_(f, *a, **k):
    b.stdin.write(json.dumps({"f": f, "a": a, "k": k}, ensure_ascii=False) + "\n"); b.stdin.flush(); r = json.loads(b.stdout.readline())
    if "erreur" in r: raise RuntimeError(r["erreur"])
    return r["ok"]
def pareil(): x, y = etat(), B_("etat"); return x["fichiers"] == y["fichiers"] and sorted(map(tuple, x["memoire"])) == sorted(map(tuple, y["memoire"])) and x["etats"] == y["etats"], x, y

# --- par la liaison directe
S.retenir([("Toi", "Prénom", "Matthieu")]); K.ecrire("Mes devis", "Toujours en euros."); B_("retenir", ["Matériel", "Caméra", "FX6"]); B_("ecrire", "Mes génériques", "Trois secondes par nom."); EM.lier("127.0.0.1", B_("code"), port); i = EM.voisins()[0]["id"]
dire(T.passer() == 0 and T.panneau()["pcs"][0]["coche"] is False and "FX6" not in str(S.lire()), "relier deux PC ne partage rien tant que ce n'est pas demandé"); T.ordonner({"quoi": "actif", "valeur": True}); r = T.ordonner({"quoi": "pc", "id": "o" + i, "valeur": True})
dire("Coche aussi" in r["pcs"][0]["etat"].get("erreur", "") and "FX6" not in str(S.lire()), "coché d'un seul côté : rien ne passe, et il dit quoi faire", r["pcs"]); a = B_("etat")["panneau"]["pcs"][0]; B_("ordre", {"quoi": "pc", "id": a["id"], "valeur": True}); T.passer()
dire("FX6" not in str(S.lire()), "coché mais éteint là-bas : toujours rien"); B_("ordre", {"quoi": "actif", "valeur": True}); n = T.passer(); ok, x, y = pareil()
dire(ok and n > 0 and any("devis" in f for f in y["fichiers"]) and "FX6" in str(x["memoire"]) and "Prénom" in str(y["memoire"]), "coché des deux côtés : compétences et mémoire réunies, dans les deux sens", (n, x, y)); dire(T.passer() == 0 and "erreur" not in T.panneau()["pcs"][0]["etat"], "plus rien à faire ensuite")
K.ecrire("", "---\nname: mes-devis\n---\n# Mes devis\nTVA à 20.", i="mes-devis"); K.basculer("cuisine", False); K.corriger("mes-devis", "jamais de centimes"); time.sleep(.02); B_("retirer", ["Matériel", "Caméra", "FX6"]); B_("retenir", ["Matériel", "Caméra", "FX3"]); T.passer(); ok, x, y = pareil()
dire(ok and "TVA" in B_("lire", "Mes devis/SKILL.md") and "cuisine" in y["etats"]["eteintes"] and y["etats"]["retours"]["mes-devis"] and "FX3" in str(x["memoire"]) and "FX6" not in str(x["memoire"]), "modifiée ici, corrigée, éteinte ; changée là-bas : tout suit", (x, y))
K.ecrire("", "---\nname: mes-devis\n---\n# Mes devis\nVersion tour.", i="mes-devis"); T.passer.__globals__["_lire"](); T.relever(d := T._lire()); T._garder(d); time.sleep(.05); B_("ecrire", "", "---\nname: mes-devis\n---\n# Mes devis\nVersion portable.", "mes-devis"); T.passer(); ok, x, y = pareil()
dire(ok and "portable" in G_["lire"]("Mes devis/SKILL.md") and any("modifiée" in t or "Reçu" in t for p in x["points"] for t in p), "deux versions : la plus récente gagne, l'autre reste dans « Revenir en arrière »", x["points"])
p = next(p for p in RE.points()); RE.revenir(p["id"]); dire("tour" in G_["lire"]("Mes devis/SKILL.md"), "et on la retrouve"); T.passer(); dire(pareil()[0], "le retour suit aussi")
shutil.rmtree(K.dossier() + "/Mes génériques"); T.passer(); ok, x, y = pareil(); dire(ok and not any("génériques" in f for f in y["fichiers"]), "retirée ici, retirée là-bas"); B_("ecrire", "Mes génériques", "Le retour."); T.passer(); dire(pareil()[0] and any("génériques" in f for f in fichiers()), "et recréée")

# --- les modèles
M.choisir("code", "coder-14b"); M.choisir("traduire", "hunyuan-mt" if "hunyuan-mt" in G.PAR_CLE else "ministral-3b"); M.renommer("Le mien"); T.passer(); y = B_("etat"); dire(y["melange"].get("nom") == "Le mien" and not y["melange"].get("code") and any("trop lourd" in t for t in y["panneau"]["ecarts"]), "un modèle trop lourd pour le portable n'y est pas pris, et c'est dit", (y["melange"], y["panneau"]["ecarts"]))
T.passer(); B_("passer"); T.passer(); dire(M.choisi("code") == "coder-14b", "le portable ne défait pas le choix de la tour", M.melange()); B_("choisir", "code", "coder-1.5b"); T.passer(); dire(M.choisi("code") == "coder-1.5b", "un vrai choix fait sur le portable, lui, suit", M.melange())
G.regler(melange=dict(M.melange(), ecrire="adresse:abc")); T.passer(); dire("adresse" not in json.dumps(B_("etat")["melange"]) and "palier" not in json.dumps(T._lire()["items"]), "ni adresse de serveur ni modèle de base ne partent")

# --- ce qui protège
for k in range(4): K.ecrire("Lot %d" % k, "texte"); 
T.passer(); mise = K.dossier() + ".loin"; os.rename(K.dossier(), mise); T.passer(); y = B_("etat"); dire(any("Lot 2" in f for f in y["fichiers"]) and T.panneau()["disparues"] > 3, "dossier débranché : rien n'est retiré ailleurs, il demande", T.panneau()["disparues"])
r = T.ordonner({"quoi": "disparues", "valeur": "remettre"}); dire(pareil()[0] and not r["disparues"], "« les remettre ici »", (fichiers(), B_("etat")["fichiers"])); shutil.rmtree(mise)
for k in range(4): shutil.rmtree(K.dossier() + "/Lot %d" % k)
shutil.rmtree(K.dossier() + "/Mes devis"); shutil.rmtree(K.dossier() + "/Mes génériques"); T.passer(); a = T.panneau()["disparues"]; T.ordonner({"quoi": "disparues", "valeur": "retirer"}); y = B_("etat"); dire(a and not any("Lot" in f for f in y["fichiers"]) and pareil()[0], "« les retirer partout »", (a, y["fichiers"]))
def faux(items, contenus=()):
    o = io.BytesIO()
    with zipfile.ZipFile(o, "w") as z: z.writestr("etat.json", json.dumps({"version": 1, "id": "abc", "nom": "x", "items": items})); [z.writestr("c/" + h, c) for h, c in contenus]
    return o.getvalue()
import hashlib; h = hashlib.sha256(b"mal").hexdigest(); t = time.time(); avant = fichiers()
MAL = {k: {"t": t, "v": h} for k in ("c/../../x.md", "c//etc/x", "c/a\\..\\b.md", "c/C:/x", "c/CON.md", "c/x/../../y")}; MAL.update({"m/Toi/Code": {"t": t, "v": "mot de passe 1234"}, "m/Autre/x": {"t": t, "v": "y"}, "e/tout/x": {"t": t, "v": True}, "g/discuter": {"t": t, "v": {"v": "coder-14b"}}, "z/x": {"t": t, "v": 1}, "r/x": {"t": t, "v": "pas une liste"}, "c/bon.md": {"t": "demain", "v": h}})
dire(not T.ouvrir(faux(MAL, [(h, b"mal")]))[0]["items"], "chemins piégés, mots de passe et formes inconnues : écartés", T.ouvrir(faux(MAL))[0]["items"]); dire("abîmé" in leve(T.ouvrir, b"rien") and T.ouvrir(faux({}, [(h, b"autre")]))[1] == {}, "paquet abîmé ou contenu qui ne correspond pas : refusé")
e, C = T.ouvrir(faux({"m/Divers/Futur": {"t": t + 9e6, "v": "oui"}})); d = T._lire(); T.reunir(d, e, C); dire(d["items"]["m/Divers/Futur"]["t"] <= time.time(), "une horloge en avance ne gagne pas pour toujours"); T.passer()
T.ordonner({"quoi": "memoire", "valeur": False}); S.retenir([("Divers", "Secret", "ici seulement")]); T.passer(); dire("Secret" not in str(B_("etat")["memoire"]), "mémoire décochée : elle reste ici"); T.ordonner({"quoi": "memoire", "valeur": True}); dire(pareil()[0] and "Secret" in str(B_("etat")["memoire"]), "recochée : elle suit", pareil()[1:])
a = B_("etat")["panneau"]["pcs"][0]; B_("ordre", {"quoi": "pc", "id": a["id"], "valeur": False}); K.ecrire("Après", "x"); r = T.ordonner({"quoi": "maintenant"}); dire("Coche aussi" in r["pcs"][0]["etat"].get("erreur", "") and not any("Après" in f for f in B_("etat")["fichiers"]), "décoché là-bas : la porte se referme aussitôt")

# --- par un dossier synchronisé
C_ = tempfile.mkdtemp(prefix="nuage-"); T.ordonner({"quoi": "pc", "id": "o" + i, "valeur": False}); T.ordonner({"quoi": "dossier", "valeur": C_}); B_("ordre", {"quoi": "dossier", "valeur": C_}); T.ordonner({"quoi": "maintenant"}); ok, x, y = pareil(); N = os.listdir(C_ + "/GUSTAVE/Partout")
dire(ok and any("Après" in f for f in y["fichiers"]) and len(N) == 2, "par un dossier synchronisé, sans liaison : un fichier par PC", (N, x, y)); s = {f: os.stat(C_ + "/GUSTAVE/Partout/" + f).st_mtime_ns for f in N}; T.passer(); B_("passer"); T.passer(); dire(s == {f: os.stat(C_ + "/GUSTAVE/Partout/" + f).st_mtime_ns for f in N}, "sans changement, rien n'est réécrit")
B_("enlever", "Après"); B_("passer"); T.passer(); dire(pareil()[0] and not any("Après" in f for f in fichiers()), "un retrait passe aussi par le dossier"); open(C_ + "/GUSTAVE/Partout/zzz.gustave-pc", "wb").write(b"coupe"); T.passer(); dire("erreur" not in T.panneau()["etat_dossier"], "un fichier à moitié arrivé n'arrête rien")
shutil.move(C_, C_ + "x"); r = T.ordonner({"quoi": "maintenant"}); dire("pas là" in r["etat_dossier"].get("erreur", "") and "n'existe pas" in leve(T.ordonner, {"quoi": "dossier", "valeur": "/nulle/part"}) and "personnel" in leve(T.ordonner, {"quoi": "dossier", "valeur": H}), "dossier absent, inconnu, ou trop large : dit simplement", r["etat_dossier"])
T.ordonner({"quoi": "actif", "valeur": False}); K.ecrire("Seul", "x"); dire(T.passer() == 0, "éteint : plus rien ne part")
os.name != "nt" and dire(os.stat(T._f()).st_mode & 0o77 == 0, "registre lisible par ce compte seulement")
b.kill(); print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.exit(bool(rates))
