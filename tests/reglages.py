# OS XIII — essais des réglages de GUSTAVE dans sa fenêtre : python3 tests/reglages.py. Joué aussi sous Windows par la Suite XIII.
# Application développée par Matthieu Lamotte.
import http.client, json, os, sys, tempfile, threading, time, urllib.parse
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR")]
ICI = sys.argv[1:] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]
sys.path[:0] = [x for x in ICI if os.path.isdir(x)] or ["/usr/lib/xiii"]; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
from xiii import config
P = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P): config.partage = lambda n: os.path.join(P, n)
from xiii import accords as A, cerveau as C, distance as D, gustave as G, ia_code as IC, page_locale as L, programmes as PR, registre as J, reglages as R, souvenirs as M, systeme as S
G.notifier = lambda *a: None; S.detacher = lambda c, *a, **k: fait.append(c); fait = []; rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
def refuse(f, *a):
    try: f(*a); return ""
    except ValueError as e: return str(e) or "?"

s = L.ouvrir(0); port = s.server_port; hote = "127.0.0.1:%d" % port; bis = [""]
def dem(m, u, d=None, p=port, **e):
    c = http.client.HTTPConnection("127.0.0.1", p, timeout=60); h = {"Host": "127.0.0.1:%d" % p, "Cookie": bis[0], "Origin": "http://127.0.0.1:%d" % p, "Content-Type": "application/json"}; h.update(e); c.request(m, u, None if d is None else json.dumps(d).encode(), h); r = c.getresponse(); t = r.read(); c.close()
    try: return r.status, json.loads(t), r.headers
    except ValueError: return r.status, t, r.headers
dire(dem("GET", "/api/regler")[0] == 401 and dem("POST", "/api/regler", {"s": "memoire", "f": "memoire", "v": False})[0] == 401, "Sans laissez-passer, aucun réglage ne se lit ni ne se change")
bis[0] = dem("GET", "/entrer?" + urllib.parse.urlsplit(L.adresse(port)).query)[2]["Set-Cookie"].split(";")[0]; r = dem("GET", "/api/regler"); ids = [x["id"] for x in r[1]["liste"]]
dire(r[0] == 200 and {"modele", "effort", "grandes", "comps", "memoire", "internet", "droits", "programmes", "voisins", "logiciels", "pc"} <= set(ids), "Tout ce qui se règle est dans la même liste", ids)
for x in r[1]["liste"]:
    if x["vers"]: continue
    if x["page"]:                                                    # dessinée par la fenêtre, à partir de son module
        m = {"visi": "apparence", "theme": "apparence", "voix": "parole", "micro": "oreille", "disques": "emplacements", "reseau": "voisinage", "version": "version", "hybride": "equipe", "projets": "projet_ia", "metiers": "projet_ia", "utilisation": "mesures", "parc": "pilotage", "outils": "magasin", "moteurici": "moteur_ici"}.get(x["page"], x["page"]); p = dem("GET", "/api/plus/" + m); dire(p[0] == 200 and isinstance(p[1], dict) and "erreur" not in p[1], "Rubrique « %s »" % x["nom"], p); continue
    p = dem("GET", "/api/regler?s=" + x["id"]); ok = p[0] == 200 and p[1]["L"] and all(l["t"] in ("titre", "texte", "ligne", "form", "code", "etat") for l in p[1]["L"]); dire(ok, "Rubrique « %s »" % x["nom"], p[1])
# Rien ne s'efface d'un clic : chaque geste qui retire quelque chose demande d'abord, et dit ce qui se perd
import inspect, re
NU = [m.group(0)[:70] for m in re.finditer(r'bouton\("(?:Retirer|Oublier|Tout oublier|Effacer|Annuler|Remettre)[^\n]{0,90}', inspect.getsource(R)) if "sur=" not in m.group(0)]; dire(not NU, "Chaque bouton qui retire ou efface pose une question", NU)
WEB = config.partage("gustave-web"); EXPRES = ("Oublié", "pas branché pendant ce temps", "Revenir à celui de GUSTAVE", 'plusApi("avis"', "Effacer l'agent"); NU = []          # la liste des nouvelles, un agent (la question est plus haut), la note d'une leçon qui vient d'arriver, une connexion qu'on n'a pas finie, un choix qui se refait d'un clic
for n in sorted(os.listdir(WEB)):
    if not n.endswith(".js") or n.startswith("xterm"): continue
    s_ = open(os.path.join(WEB, n), encoding="utf-8").read()
    for m in re.finditer(r'(?:faire|quoi): "(?:retirer|effacer|oublier|vider|zero|jeter|congedier|maison-retirer)"', s_):
        avant = s_[max(0, m.start() - 620):m.start()]; i = max(avant.rfind("onclick"), avant.rfind("async () =>"), avant.rfind("corbeille")); geste = avant[max(0, i - 260):]
        if not re.search(r"sur\(|\.sur\b", geste) and not any(x in s_[max(0, m.start() - 420):m.end() + 60] for x in EXPRES): NU.append("%s : %s" % (n, s_[max(0, m.start() - 90):m.end()]))
dire(not NU, "Dans la page aussi", NU)
dire(dem("GET", "/api/regler?s=nimporte")[0] == 400 and dem("POST", "/api/regler", {"s": "memoire", "f": "nimporte"})[0] == 400 and dem("POST", "/api/regler", {"s": "memoire", "f": "web", "v": "auto"})[0] == 400, "Une demande inconnue est refusée")
dire(dem("POST", "/api/regler", {"s": "memoire", "f": "memoire", "v": False}, Origin="https://site-piege.example")[0] == 403, "Un autre site ne peut rien régler")
d = D.Serveur(("127.0.0.1", 0), D.Porte); threading.Thread(target=d.serve_forever, daemon=True).start(); dire(dem("GET", "/api/regler", p=d.server_port)[0] in (401, 404) and dem("POST", "/api/regler", {"s": "droits", "f": "lecture", "v": False}, p=d.server_port)[0] in (401, 404), "La porte des téléphones ne connaît pas ces réglages")
f = lambda s, g, v=None, **k: dem("POST", "/api/regler", {"s": s, "f": g, "v": v, "champs": k})

G.regler(memoire=True); r = f("memoire", "memoire", False); dire(r[0] == 200 and not M.active() and r[1]["page"]["L"][0]["actions"][0]["v"] is False, "Couper la mémoire", r); f("memoire", "memoire", True)
M.retenir([(M.RUBRIQUES[0], "Prénom", "Matthieu"), (M.RUBRIQUES[0], "Ville", "Lyon")]); L0 = M.lire()
if L0:
    b = next(a["f"] for l in R.panneau("memoire")["L"] if l["t"] == "ligne" for a in l["actions"] if a.get("f", "").startswith("oublier:")); r = f("memoire", b); dire(r[0] == 200 and len(M.lire()) == len(L0) - 1, "Oublier une ligne", r); dire(f("memoire", b)[0] == 400, "Une ligne qui a changé entre-temps n'en efface pas une autre")
r = f("internet", "web", "non"); dire(r[0] == 200 and G.reglage()["web"] == "non" and f("internet", "web", "toujours")[0] == 400, "Couper Internet", r); f("internet", "web", "auto")
r = f("droits", "lecture", True); dire(J.lecture_seule(), "Lecture seule", r); f("droits", "lecture", False); p = os.path.join(H, "Privé"); os.makedirs(p); r = f("droits", "interdire", dossier=p); dire(any("Priv" in x for x in J.interdits()), "Interdire un dossier", r)
f("droits", "permettre:" + J.interdits()[-1]); dire(not J.interdits(), "Le permettre de nouveau"); dire(f("droits", "interdire", dossier="/nulle/part")[0] == 400, "Un dossier qui n'existe pas est refusé")
r = f("programmes", "programmer", texte="Chaque matin à 8 h, résume mes mails"); T = PR.lire(); dire(r[0] == 200 and len(T) == 1 and "8h" in r[1]["dit"], "Programmer une tâche", r); dire("quand" in f("programmes", "programmer", texte="résume mes mails")[1].get("erreur", ""), "Sans horaire, il le dit")
f("programmes", "pause:" + T[0]["id"], False); dire(not PR.lire()[0]["on"], "La mettre en pause"); joue = []; vrai = PR.main; PR.main = joue.append; f("programmes", "jouer:" + T[0]["id"]); time.sleep(.3); dire(joue == [T[0]["id"]] or any("tache" in c for c in fait), "La lancer tout de suite", (joue, fait))
import datetime
PR.modifier(lambda L: [y.update(on=True, vu=(datetime.datetime.now() - datetime.timedelta(days=1)).isoformat(timespec="seconds")) for y in L]); joue.clear(); vj = R.jouer; R.jouer = joue.append; vs = time.sleep; stop = []
def dort(n):
    if n == 30: stop.append(1); raise SystemExit
    vs(n)
G.time.sleep = dort
try: G._chaque_minute()
except SystemExit: pass
G.time.sleep = vs; R.jouer = vj; PR.main = vrai; ici = datetime.datetime.now(); dire(joue == [T[0]["id"]] or ici.hour >= 20 or ici.hour < 8, "Sans le bureau d'OS XIII, GUSTAVE lance lui-même ses tâches", joue)
f("programmes", "deprogrammer:" + T[0]["id"]); dire(not PR.lire(), "La retirer")
r = f("logiciels", "cle-api:claude", cle="sk-ant-" + "x" * 40, modele=""); t = json.dumps(R.panneau("logiciels"), ensure_ascii=False); dire(r[0] == 200 and IC.reglages()["cles"]["claude"].startswith("sk-ant") and "sk-ant" not in t and "Déjà enregistrée" in t, "Une clé s'enregistre et ne se relit jamais", r)
dire(f("logiciels", "cle-api:claude", cle="pas une clé !")[0] == 400, "Une clé mal copiée est refusée"); r = f("modele", "cerveau:claude"); dire(C.choix() == "claude", "Répondre avec cette clé", r); f("modele", "local"); dire(C.choix() == "local", "Revenir au modèle de ce PC"); f("logiciels", "effacer-cle:claude"); dire(not IC.reglages()["cles"].get("claude"), "Effacer la clé")
dire(f("logiciels", "cle")[1].get("copier") == G.cle(), "Copier la clé de GUSTAVE"); f("pc" if not R.OS else "distance", "arreter"); dire(A.arrete(), "Tout arrêter"); f("pc", "reprendre"); dire(not A.arrete(), "Reprendre")
t0 = G.reglage().get("relance"); f("modele", "relancer"); dire(G.reglage().get("relance") != t0, "Relancer le moteur")
G.demander = lambda *a, **k: "Bonjour !"; f("modele", "essayer"); time.sleep(.4); dire(any("Bonjour" in l.get("dit", "") for l in R.panneau("modele")["L"]), "Essayer : la réponse s'affiche")
def rate(*a, **k): raise OSError("moteur muet")
G.demander = rate; f("modele", "essayer"); time.sleep(.4); dire(any(l.get("alerte") and "muet" in l["dit"] for l in R.panneau("modele")["L"]), "Un moteur muet se voit, avec la raison")
r = f("gustav0", "etape:gustav0/ajouter"); dire(r[0] == 200 and r[1]["page"]["guette"] and r[1]["page"]["retour"] == "gustav0" and dem("POST", "/api/regler", {"s": "gustav0", "f": "guetter"})[1] == {}, "Relier Gustav0 : un code, puis la page attend", r)
R.OS = False; ids = [x["id"] for x in R.liste()]; dire("distance" not in ids and "pc" in ids and R.panneau("pc")["L"] and not any("poste" == a.get("f") for l in R.panneau("pc")["L"] if l["t"] == "ligne" for a in l["actions"]), "Sous Windows, rien de ce qui n'y marche pas", ids)
from xiii import regard as V
vus = []; V.demander = lambda cid, t, e: (vus.append(t), "20261225-120000-abcd")[1]; r = dem("GET", "/entrer?" + urllib.parse.urlsplit(L.adresse(port, "&d=" + urllib.parse.quote("Quel temps fait-il ?"))).query); dire(r[0] == 303 and r[2]["Location"] == "/#20261225-120000-abcd" and vus == ["Quel temps fait-il ?"], "Une demande de la barre ouvre sa conversation", (r[0], r[2].get("Location"), vus))
dire(dem("GET", "/entrer?p=faux&d=efface+tout")[0] == 403 and len(vus) == 1, "Sans laissez-passer, aucune demande ne part")
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s) : %s" % (len(rates), " ; ".join(rates)))); sys.stdout.flush(); os._exit(bool(rates))
