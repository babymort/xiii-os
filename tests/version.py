# OS XIII — « Version et mise à jour » (MJ1) : ce que la page montre, ce que Visi annonce, ce qui part à la boucle de l'application. Sans réseau.
# Application développée par Matthieu Lamotte.
import json, os, sys, tempfile, time, types
H = os.environ["HOME"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P_ = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P_): config.partage = lambda n: os.path.join(P_, n)
from xiii import avis as AV, distance as D, gustave as G, version as V
rates = []
def dire(ok, quoi, detail=None): print("%-9s Version : %s%s" % ("OK" if ok else "ÉCHEC", quoi, "" if ok else " → %r" % (detail,)), flush=True); ok or rates.append(quoi)
def refuse(c):
    try: V.ordonner(c); return ""
    except ValueError as e: return str(e)
dits = []; G.notifier = lambda *a: (dits.append(a), AV.dire(*a[:4], cle=a[3] if len(a) > 3 else ""))
# --- l'application : un faux miseajour.py
E = {"canal": "beta", "numero": 47, "version": "0.47", "precedente": 46, "precedente_version": "0.46"}; os.makedirs(H + "/base/versions/46")
M = types.ModuleType("miseajour"); M.DEMANDE = []; M.SUIVI = {"etape": "", "dit": "", "part": None}; M.etat = lambda *a: json.loads(json.dumps(E)); M.dossier = lambda: H + "/base"; M.chemin_version = lambda b, n: os.path.join(b, "versions", str(n)); M.Refus = type("Refus", (Exception,), {})
M.revenir = lambda: E.update(numero=46, version="0.46", precedente=0) or "0.46"; sys.modules["miseajour"] = M
NOTES = [{"version": "0.%d" % n, "date": "2026-12-%d" % (n - 21), "lignes": ["Nouveauté %d" % n]} for n in (49, 48, 47, 46)]
G.regler(version_vue="0.47"); t = V.tableau(); dire(t["app"] and t["version"] == "0.47" and t["avant"] == "0.46" and not t["dispo"] and V.annonce() is None and V.resume() == "Version 0.47.", "à jour : son numéro, et rien à annoncer", t)
E.update(proposee={"numero": 48, "version": "0.48"}, nouveautes=NOTES, derniere_recherche={"quand": int(time.time()), "resultat": "dispo", "detail": "0.48"}); t = V.tableau()
dire(t["dispo"] == {"version": "0.48", "lignes": ["Nouveauté 48"]} and [x["version"] for x in t["passees"]] == ["0.47", "0.46"] and t["date"] == "2026-12-26" and "0.48" in V.resume(), "0.48 est là : ses nouveautés d'un côté, celles déjà reçues de l'autre", t)
a = V.annonce(); dire(a == {"genre": "dispo", "version": "0.48", "lignes": ["Nouveauté 48"], "app": True}, "Visi l'annonce", a)
V.annoncer("dispo", "0.48"); V.annoncer("dispo", "0.48"); dire(len(dits) == 1 and "0.48" in dits[0][0] and dits[0][3] == "version" and AV.liste()["neufs"] == 1, "une notification, une seule fois par version", dits)
V.ordonner({"faire": "plus-tard"}); dire(V.annonce() is None, "« Plus tard » : silence jusqu'au lendemain"); G.regler(maj_tard={"cle": "0.48", "t": time.time() - 90000}); dire(V.annonce(), "le lendemain, il le redit"); V.ordonner({"faire": "plus-tard"}); E["proposee"] = {"numero": 49, "version": "0.49"}; dire(V.annonce()["version"] == "0.49" and V.tableau()["dispo"]["lignes"] == ["Nouveauté 49", "Nouveauté 48"], "une version plus récente encore : il l'annonce, avec tout ce qui a changé depuis la tienne", V.annonce())
V.ordonner({"faire": "installer"}); dire(M.DEMANDE == ["installer"] and M.SUIVI["etape"] == "installe" and V.annonce() is None, "« Installer » part à la boucle, la carte s'en va", (M.DEMANDE, M.SUIVI)); M.SUIVI.update(etape="", dit=""); M.DEMANDE.clear()
V.ordonner({"faire": "seule", "on": True}); dire(V.seule() and V.annonce() is None, "installation automatique : plus rien à demander"); V.ordonner({"faire": "seule", "on": "oui"}); dire(not V.seule(), "seul un vrai « oui » l'allume")
V._touche[0] = time.time() - 700; dire(V.libre(), "libre après dix minutes sans rien demander"); V.touche(); dire(not V.libre(), "pas juste après une question")
f = types.SimpleNamespace(occupe=True, d=None); D._fils["x"] = f; V._touche[0] = 0; dire(not V.libre(), "jamais pendant une réponse"); t0 = time.time(); import threading; threading.Timer(.8, lambda: setattr(f, "occupe", False)).start(); V.attendre(5); dire(.6 < time.time() - t0 < 3, "il attend la fin de la réponse avant de redémarrer"); D._fils.clear()
E.update(numero=49, version="0.49", precedente=47, precedente_version="0.47", proposee=None); os.makedirs(H + "/base/versions/47"); a = V.annonce(); dire(a and a["genre"] == "faite" and a["version"] == "0.49" and a["lignes"] == ["Nouveauté 49"], "après la mise à jour : « Me voilà en 0.49 »", a); V.ordonner({"faire": "vue"}); dire(V.annonce() is None, "dit une fois")
dire("déjà la dernière" in refuse({"faire": "installer"}) and "connais pas" in refuse({"faire": "effacer"}), "rien à installer, geste inconnu : refusés")
d = type("D", (), {})(); r = V.repondre(d, "t'es en quelle version ?") or V.repondre(d, "c'est quoi ta version ?"); dire(r and "0.49" in r, "« c'est quoi ta version ? »", r); r = V.repondre(d, "mets-toi à jour"); dire("Je regarde" in r and M.DEMANDE == ["chercher"], "« mets-toi à jour » sans nouveauté : il cherche", r)
M.DEMANDE.clear(); E["proposee"] = {"numero": 50, "version": "0.50"}; r = V.repondre(d, "mets-toi à jour"); dire("0.50" in r and M.DEMANDE == ["installer"], "« mets-toi à jour » : il installe", r)
dire(not [t for t in ("mets à jour mon tableau de production", "fais une version courte de ce texte", "quelle version de Premiere je prends ?", "écris la version 2 du mail") if V.repondre(d, t)], "le reste de la conversation n'est pas détourné", [t for t in ("mets à jour mon tableau de production", "fais une version courte de ce texte", "quelle version de Premiere je prends ?") if V.repondre(d, t)])
E["proposee"] = None; M.SUIVI.update(etape=""); V.ordonner({"faire": "revenir"}); dire(M.DEMANDE == ["relancer"] and E["version"] == "0.46" and G.reglage()["version_vue"] == "0.46", "revenir à la version d'avant, puis redémarrer", M.DEMANDE); M.SUIVI.update(etape="")
E.clear(); E.update(numero=1, version="0.50"); G.regler(version_vue=None); dire(V.annonce() is None and G.reglage()["version_vue"] == "0.50", "première installation : pas d'annonce")
import xiii; vrai = sys.modules.get("xiii.maj"); garde = xiii.__dict__.pop("maj", None); sys.modules["xiii.maj"] = None
try: V.veiller(); V.tableau(); V.resume(); ok = True
except ImportError as e: ok = repr(e)
sys.modules.pop("xiii.maj"); dire(ok is True, "dans l'application, maj.py n'existe pas : rien n'en dépend", ok)
class Panne:
    __name__ = "panne"
    def veiller(self): raise RuntimeError("panne")
suite = []; vrais = {n: getattr(__import__("xiii." + n, fromlist=["x"]), "veiller", None) for n in ("travaux", "drive", "boitier", "emprunt", "moteurs", "arriere", "partout", "commun", "veille_ia", "oreille")}
for n in vrais: sys.modules["xiii." + n].veiller = (lambda n=n: suite.append(n)) if n != "drive" else Panne().veiller
class Stop(BaseException): pass
def fin(*a, **k): raise Stop
V.veiller = lambda: suite.append("version"); gardes = {k: getattr(G, k) for k in ("reglage",)}
G.reglage = lambda *a: fin() if "version" in suite else gardes["reglage"](*a); G.palier = fin; G.ecrire_etat = lambda **k: fin() if "version" in suite else None
try: G.servir()
except Stop: pass
except Exception as e: suite.append(repr(e))
dire("version" in suite and len(suite) == 10, "un guetteur en panne : les autres démarrent, et la suite aussi", suite); G.reglage = gardes["reglage"]
# --- OS XIII : le système s'en charge
if os.path.exists(os.path.join(ICI[0], "xiii", "maj.py")):
    from xiii import maj, systeme as S
    del sys.modules["miseajour"]; sys.modules["miseajour"] = None; maj.version = lambda: {"version": "1.0-beta", "branche": "beta", "commit": "aaaaaaa1", "date": ""}; maj.verifier = lambda *a: {"dispo": True, "distant": "bbbbbbb", "date": "2026-12-26", "nouveautes": [("2026-12-26", "Bureau : mieux")]}
    dire(V._app() is None and not V.annonce(), "OS XIII : rien avant d'avoir cherché"); V._chercher_os(); a = V.annonce(); dire(a and not a["app"] and a["lignes"] == ["Bureau : mieux"], "OS XIII : la nouvelle version du système est annoncée", a)
    vu = []; S.detacher = vu.append; V.ordonner({"faire": "installer"}); dire(vu == [["xiii-parametres", "--page", "maj"]], "OS XIII : l'installation passe par Paramètres", vu); V.ordonner({"faire": "plus-tard"}); dire(V.annonce() is None, "OS XIII : « plus tard » aussi")
    def panne(*a): raise OSError("réseau")
    maj.verifier = panne; r = V._chercher_os(); dire(r["resultat"] == "attente" and "connexion" in r["detail"], "sans connexion : il le dit", r)
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(bool(rates))
