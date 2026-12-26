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
P = R.panneau("dossiers"); t = repr(P); dire(all(n in t for n in EM.NOMS.values()) and "Remettre à l'origine" in t, "La page montre les quatre dossiers")
shutil.rmtree(H, ignore_errors=True); print("\n%s" % ("Tout est bon" if not rates else "%d ÉCHEC(S)" % rates)); sys.exit(bool(rates))
