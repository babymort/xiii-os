#!/usr/bin/env python3
# Essai des dossiers de GUSTAVE : modèles, images, voix et compétences rangés où la personne veut, sans rien perdre, même après une coupure. Sans modèle ni Internet.
#   python3 tests/emplacements.py [CHEMINS DU CERVEAU]          code de sortie 0 si tout passe
import os, sys, tempfile, shutil
for f in (sys.stdout, sys.stderr): f.reconfigure(encoding="utf-8")
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H = tempfile.mkdtemp(prefix="xiii-dossiers-")
chemins = [os.path.abspath(p) for p in sys.argv[1:]] or [os.path.join(ICI, "config/includes.chroot/usr/lib/xiii")]
sys.dont_write_bytecode = True; os.environ.update(HOME=H, USERPROFILE=H, XDG_CONFIG_HOME=H + "/.config", XDG_DOCUMENTS_DIR=H + "/Documents"); os.environ.pop("GUSTAVE_MODELES", None); sys.path[:0] = chemins; os.makedirs(H + "/Documents")
if sys.platform == "win32":
    import gustave_windows; gustave_windows.brancher(H)
H = os.path.realpath(H)
from xiii import gustave as G, emplacements as EM, images as IM, videos as V, parole as PA, avis, competences as K, reglages as R
rates = 0
def dire(ok, t, d=""):
    global rates
    rates += not ok; print(("OK        " if ok else "ÉCHEC     ") + t + ("" if ok else "   %r" % (d,)), flush=True)
def refuse(f, *a):
    try: f(*a); return ""
    except ValueError as e: return str(e)
EM.time.sleep = lambda s: None
os.makedirs(G.dossier_modeles()); a = G.dossier_modeles(); ecrire = lambda p, n: (os.makedirs(os.path.dirname(p), exist_ok=True), open(p, "wb").write(b"m" * n))
ecrire(a + "/un.gguf", 5000); ecrire(a + "/deux.gguf", 7000); ecrire(a + "/trois.gguf.part", 10)
dire(EM.dossier("modeles") == a and not EM.absent("modeles"), "Au départ : chez GUSTAVE")
d = H + "/disque/IA"; EM.deplacer("modeles", d, True)
dire(G.dossier_modeles() == d and sorted(os.listdir(d)) == ["deux.gguf", "un.gguf"] and not os.path.exists(a + "/un.gguf"), "Déplacer les modèles : copiés, vérifiés, puis l'ancien est effacé", (EM.etat(), os.listdir(d)))
dire(EM.etat()["etape"] == "fini" and any(x["titre"].endswith("déplacé") for x in avis.liste()["L"]) and not avis.telechargements(), "C'est dit, et le liseré s'éteint")
dire("déjà là" in refuse(EM.deplacer, "modeles", d) and "pas dans l'ancien" in refuse(EM.deplacer, "modeles", d + "/dedans"), "Le même dossier, ou un dossier dans l'ancien : refusés")
dire(all(refuse(EM.valide, x) for x in ("", "relatif/ici", H, "/tmp/a\nb", ("C:/Windows/GUSTAVE" if G.WINDOWS else "/usr/GUSTAVE"))), "Un dossier du système, ou le dossier personnel entier : refusés")
p = H + "/plein"; ecrire(p + "/photo.jpg", 3); r = EM.deplacer("modeles", p, True); dire(r == p + "/IA GUSTAVE" and sorted(os.listdir(p)) == ["IA GUSTAVE", "photo.jpg"], "Un dossier déjà rempli : GUSTAVE se fait le sien dedans", r)
EM.deplacer("modeles", EM.origine("modeles"), True); dire(G.dossier_modeles() == a and "modeles" not in G.reglage()["dossiers"] and os.path.exists(a + "/deux.gguf"), "Remettre à l'origine")
ecrire(H + "/coupe/un.gguf", 5000); ecrire(H + "/coupe/deux.gguf.part", 60); EM.deplacer("modeles", H + "/coupe", True); dire(G.dossier_modeles() == H + "/coupe" and os.path.getsize(H + "/coupe/deux.gguf") == 7000 and not os.path.exists(H + "/coupe/deux.gguf.part"), "Reprise après une coupure")
vrai = EM.os.replace
def casse(x, y, **k):
    if str(y).endswith("deux.gguf"): raise OSError("disque débranché")
    return vrai(x, y, **k)
EM.os.replace = casse; EM.deplacer("modeles", H + "/rate", True); EM.os.replace = vrai
dire(G.dossier_modeles() == H + "/coupe" and os.path.getsize(H + "/coupe/deux.gguf") == 7000 and EM.etat()["etape"] == "rate" and any(x["genre"] == "erreur" and x["titre"] == "Déplacement interrompu" for x in avis.liste()["L"]), "Une panne en route : l'ancien dossier sert encore, et c'est dit", EM.etat())
k = next(iter(IM.MODELES)); ecrire(IM.ici(IM.MODELES[k][1]), 900); ecrire(IM.MOTEUR, 40); v = next(iter(V.MODELES)); EM.deplacer("images", H + "/im", True)
dire(IM.ici(IM.MODELES[k][1]).startswith(H + "/im/") and os.path.exists(IM.ici(IM.MODELES[k][1])) and os.path.exists(IM.MOTEUR) and all(q.startswith(H + "/im/") for _f, q in V.chemins(v)), "Images et vidéos : les modèles suivent, leur moteur reste")
ecrire(PA._d("siwis", "pret"), 1); EM.deplacer("voix", H + "/vx", True); dire(PA.present("siwis") and os.path.exists(H + "/vx/siwis/pret"), "Les voix suivent")
G.regler(dossiers=dict(G.reglage()["dossiers"], modeles=H + "/debranche/IA")); dire(EM.absent("modeles") and not os.path.isdir(H + "/debranche"), "Un disque débranché se voit, et rien n'est recréé à sa place")
G.regler(dossiers={}); shutil.rmtree(H + "/coupe", ignore_errors=True); ecrire(a + "/un.gguf", 5000); EM.poser(H + "/D/GUSTAVE IA"); q = H + "/D/GUSTAVE IA"
dire(G.dossier_modeles() == q + "/Textes" and G.dossier_modeles("images") == q + "/Images" and G.dossier_modeles("voix") == q + "/Voix" and os.path.exists(q + "/Textes/un.gguf"), "Choix fait dans l'installateur : tout suit", G.reglage()["dossiers"])
EM.poser(q); dire(sorted(os.listdir(q)) == ["Images", "Textes", "Voix"], "Relancer l'installateur ne déplace rien deux fois", os.listdir(q))
G.regler(dossiers={}); EM.poser(q); dire(G.dossier_modeles() == q + "/Textes", "Après une réinstallation, les modèles gardés sur l'autre disque resservent", G.reglage()["dossiers"])
K.dossier(); ecrire(K.dossier() + "/ma-methode.md", 20); EM.deplacer("appris", H + "/savoir", True); dire(K.dossier() == H + "/savoir" and os.path.exists(H + "/savoir/ma-methode.md"), "Ce que GUSTAVE apprend change aussi de disque", K.dossier())
# --- disque par disque (DQ1) : trois « disques », reconnus à leur dossier
n_ = lambda p: os.path.normcase(os.path.normpath(str(p))); sur_ = lambda p, d: n_(p).startswith(n_(d) + os.sep); egal = lambda a, b: n_(a) == n_(b)
shutil.rmtree(H + "/D", ignore_errors=True); [shutil.rmtree(x, ignore_errors=True) for x in (EM.origine("modeles"), EM.origine("voix"), EM.origine("images"))]; G.regler(dossiers={}, ailleurs={}, racines={}); vm, vd = EM._marque, EM._montes
EM._montes = lambda: [(H, "Système", False), (H + "/d1", "Films", False), (H + "/d2", "Sauvegarde", True)]; EM._marque = lambda p: next((n for n in ("d1", "d2") if os.path.abspath(p).startswith(os.path.join(H, n))), "sys"); [os.makedirs(H + "/" + x) for x in ("d1", "d2")]
g, l = G.PAR_CLE["standard"], G.PAR_CLE["leger"]; ecrire(G.modele_local(g), 9000); ecrire(G.modele_local(l), 4000); ecrire(PA._d("siwis", "pret"), 1); ecrire(PA._d("siwis", "voix.onnx"), 700); ecrire(IM.ici(IM.MODELES["klein"][1]), 500); [ecrire(f, 100) for _o, _u, f in IM.fichiers("klein")]; G.ecrire_etat(actif="leger"); PA.regler({"voix": "siwis"})
T = EM.tableau(); D = {d["id"]: d for d in T["disques"]}; S_ = D["sys"]; dire([d["nom"] for d in T["disques"]] == ["Système", "Films", "Sauvegarde"] and S_["defaut"] and [x["nom"] for x in S_["L"]][:2] == [g[1], l[1]] and not D["d1"]["L"], "Chaque disque, sa place et son contenu, le plus lourd d'abord", [(d["nom"], d["L"]) for d in T["disques"]])
dire(next(x for x in S_["L"] if x["nom"] == IM.nom("klein"))["octets"] == 500 + 100 * len(IM.fichiers("klein")) and next(x for x in S_["L"] if x["nom"] == l[1])["sert"] and not next(x for x in S_["L"] if x["nom"] == g[1])["sert"], "Un modèle en plusieurs fichiers fait une ligne, celui qui sert est marqué", S_["L"])
i = lambda d, n: next(x["id"] for y in EM.tableau()["disques"] if y["id"] == d for x in y["L"] if x["nom"] == n); a0 = G.modele_local(g); EM.bouger([i("sys", g[1]), i("sys", "Voix Siwis")], "d1", True)
dire(egal(G.modele_local(g), H + "/d1/GUSTAVE/Textes/" + os.path.basename(a0)) and os.path.getsize(G.modele_local(g)) == 9000 and not os.path.exists(a0) and PA.present("siwis") and sur_(PA._d("siwis"), H + "/d1") and os.path.exists(G.modele_local(l)), "Déplacer deux éléments : eux seuls bougent, et GUSTAVE les retrouve", (G.modele_local(g), PA._d("siwis"), EM.etat()))
dire(egal(G.dossier_modeles(), EM.origine("modeles")) and not G.reglage().get("quitte"), "Le disque par défaut n'a pas changé"); EM.preferer("d2"); dire(egal(G.dossier_modeles(), H + "/d2/GUSTAVE/Textes") and os.path.exists(G.modele_local(g)) and os.path.exists(G.modele_local(l)) and EM.tableau()["disques"][2]["defaut"] and sur_(G.modele_local(G.PAR_CLE["mini"]), H + "/d2"), "Mettre un disque par défaut : le prochain modèle ira là, les autres servent toujours", (G.dossier_modeles(), G.modele_local(g)))
dire("sert en ce moment" in refuse(EM.oter, [i("sys", l[1])]) and os.path.exists(G.modele_local(l)), "Ce qui sert ne se supprime pas"); f = G.modele_local(g); EM.oter([i("d1", g[1])]); dire(not os.path.exists(f), "Supprimer un modèle rend la place"); dire("au moins un" in refuse(EM.oter, ["d1|modeles|../../etc"]) and "plus branché" in refuse(EM.bouger, [i("sys", l[1])], "zz") and "déjà sur ce disque" in refuse(EM.bouger, [i("sys", l[1])], "sys"), "Un identifiant inventé, un disque absent, le même disque : refusés")
b0 = G.modele_local(l); vr = EM.os.replace
def casse2(x, y, **k):
    if sur_(y, H + "/d1"): raise OSError("disque débranché")
    return vr(x, y, **k)
EM.os.replace = casse2; EM.bouger([i("sys", l[1])], "d1", True); EM.os.replace = vr; dire(G.modele_local(l) == b0 and os.path.getsize(b0) == 4000 and EM.etat()["etape"] == "rate", "Un disque débranché en route : l'ancienne copie sert encore", EM.etat())
EM._montes, EM._marque = vd, vm; L_ = EM.disques(); dire(L_ and all(d["total"] >= d["libre"] > 0 and d["nom"] for d in L_), "Les vrais disques de ce PC sont lus", L_); print("INFO      disques d'ici :", [(d["nom"], d["chemin"], round(d["total"] / 1e9)) for d in L_])
P = R.panneau("dossiers"); t = repr(P); dire(all(n in t for n in EM.NOMS.values()) and "Remettre à l'origine" in t, "La page montre les quatre dossiers")
shutil.rmtree(H, ignore_errors=True); print("\n%s" % ("Tout est bon" if not rates else "%d ÉCHEC(S)" % rates)); sys.exit(bool(rates))
