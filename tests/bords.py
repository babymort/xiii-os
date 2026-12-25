# Tableaux de bord des modes : scripte, caméras, rendus, dernières parties, cartes mémoire, cartes au choix, agenda.
# Usage : xvfb-run python3 tests/bords.py [/usr/lib/xiii]
import sys, os, json, time, types, tempfile, subprocess, datetime
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "/usr/lib/xiii")
H = tempfile.mkdtemp(prefix="xiii-bords-"); os.environ.update(HOME=H, XDG_CONFIG_HOME=H + "/.config", XDG_DATA_HOME=H + "/.local/share", XDG_CACHE_HOME=H + "/.cache"); os.environ.pop("XIII_DEMO", None)
import gi; gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
Gtk.init()
N = [0, 0]
def dit(ok, quoi, info=""): N[0 if ok else 1] += 1; print(("OK        " if ok else "ÉCHEC     ") + quoi + ((" : %s" % (info,)) if info and not ok else ""))
def tourner(s):
    f = time.time() + s; c = GLib.MainContext.default()
    while time.time() < f: c.iteration(False); time.sleep(.004)
def textes(w):
    R = [w.get_text()] if isinstance(w, Gtk.Label) else []; c = w.get_first_child()
    while c: R += textes(c); c = c.get_next_sibling()
    return R
from xiii import config, theme, jeux, rendus, horaires, agenda, bords, prod, studio as ST, studio_donnees as SD, tally_moteur as TM
jour = datetime.date.today().isoformat()

# --- rendus en cours : un vrai programme qui écrit un vrai fichier
sortie = H + "/clip.mp4"
p = subprocess.Popen(["melt", "-c", "import time; f = open(%r, 'wb'); f.write(b'x' * 50000); f.flush(); g = open('/etc/hostname'); time.sleep(20)" % sortie], executable=sys.executable)
time.sleep(.8); R = [r for r in rendus.lister() if r["pid"] == p.pid]; p.kill(); p.wait()
dit(len(R) == 1 and R[0]["appli"] == "Kdenlive" and R[0]["fichier"] == sortie and R[0]["octets"] == 50000 and 0 <= R[0]["depuis"] < 10, "rendu repéré : logiciel, fichier, taille, durée", R)
dit(not [r for r in rendus.lister() if r["pid"] == p.pid] and rendus.duree(3900) == "1 h 05", "rendu terminé : il disparaît")

# --- dernières parties : console et Steam
rom = H + "/Jeux/snes/Course (Europe).sfc"; os.makedirs(H + "/Jeux/snes/media"); open(rom, "w").write("x"); open(H + "/Jeux/snes/media/Course (Europe).png", "wb").write(b"x")
jeux.noter_partie("snes", rom, "Course"); jeux.noter_partie("snes", rom, "Course", 600); jeux.noter_partie("snes", H + "/Jeux/snes/efface.sfc", "Effacé"); jeux.noter_partie("steam", "steam:bigpicture", "Steam")
os.makedirs(jeux.STEAM + "/steamapps"); os.makedirs(jeux.STEAM + "/appcache/librarycache/42"); open(jeux.STEAM + "/appcache/librarycache/42/library_600x900.jpg", "w").write("x")
open(jeux.STEAM + "/steamapps/appmanifest_42.acf", "w").write('"AppState"\n{\n "appid"  "42"\n "name"  "Portail"\n "LastPlayed"  "%d"\n}' % (time.time() + 50))
L = jeux.dernieres()
dit([g["nom"] for g in L] == ["Portail", "Course"] and L[1]["secondes"] == 600, "dernières parties : Steam et console, jeu effacé retiré, durée cumulée", L)
dit(jeux.jaquette("steam", "steam:42") and jeux.jaquette("snes", rom) and not jeux.jaquette("pc", "app:x.desktop"), "jaquettes trouvées sur le disque")

# --- relance d'un jeu, et pont SCRIPTO → tableau de bord
try:
    from xiii import console as CO
    c = CO.commande("snes", rom); dit(c and c[-1] == rom and CO.commande("steam", "steam:42")[-1].endswith("/42") and CO.commande("inconnue", "x") is None, "jeu relancé sans passer par la console", c)
except (ImportError, ValueError): print("SAUTÉ     relance d'un jeu : WebKit absent ici")
import re, shutil
js = open(os.path.join(sys.path[0], "xiii", "suite.py"), encoding="utf-8").read(); js = js[js.index("  let scr = null;"):js.index("setInterval(scripte, 3000)")]
if shutil.which("node"):
    P = {"name": "Film", "cur": {"shot": "b"}, "days": [{"id": "j", "date": jour}], "shots": [{"id": "b", "day": "j", "seq": "4", "plan": "2", "name": "Max", "status": "wip", "photos": [{"id": "gros"}], "takes": [{"n": 1, "st": "ok", "note": "x"}]}]}
    r = subprocess.run(["node", "-e", "const localStorage={getItem:()=>%s};const window={webkit:{messageHandlers:{xiii:{postMessage:m=>console.log(m)}}}};%s scripte();scripte();" % (json.dumps(json.dumps(P)), js)], capture_output=True, text=True)
    L = r.stdout.strip().split("\n"); m = json.loads(L[0] or "{}").get("scripte", {}); x = (m.get("plans") or [{}])[0]
    dit(len(L) == 1 and x.get("date") == jour and x["prises"] == [{"n": "1", "st": "ok", "note": "x"}] and "photos" not in x, "SCRIPTO envoie plans et prises une fois par changement, sans les photos", r.stdout + r.stderr[-200:])

# --- agenda : tâches et cartes d'Organiser
D = SD.Donnees(); D.taches().extend([{"id": "1", "titre": "Louer le van", "statut": "a_faire", "echeance": jour}, {"id": "2", "titre": "Fini", "statut": "fait", "echeance": jour}, {"id": "3", "titre": "Sans date", "statut": "a_faire", "echeance": ""}]); D.ecrire("taches")
t = D.tableaux()["tableaux"][0]; t["colonnes"][0]["cartes"].append({"id": "k", "titre": "Repérage", "echeance": jour}); t["colonnes"][-1]["cartes"].append({"id": "l", "titre": "Carte finie", "echeance": jour}); D.ecrire("organiser")
a = datetime.datetime.combine(datetime.date.today(), datetime.time(), agenda.ICI); E = [e["titre"] for e in agenda.evenements(a, a + datetime.timedelta(days=1)) if e["source"] == "Organiser"]
dit(sorted(E) == ["Louer le van", "Repérage"], "Calendrier : tâches et cartes datées, pas celles qui sont faites", E)

# --- cartes : fabriquées hors du bureau, sans données puis avec
cfg = config.charger(); sh = types.SimpleNamespace(cfg=cfg, p=theme.palette(cfg), progres={"xiii-film.desktop": .4}, _meteo=None)
def carte(C, nom, **kw):
    o = C.__new__(C); o.sh, o.p, o.d, o.studio, o.pj, o.mode = sh, sh.p, SD.Donnees(), types.SimpleNamespace(plan_de_travail=lambda: None), "", "x"
    for k, v in kw.items(): setattr(o, k, v)
    o.remplir_accueil = lambda: None
    w = Gtk.Window(default_width=900, default_height=500); c = getattr(o, nom)(); w.set_child(c); w.present(); tourner(1.4); t = " | ".join(textes(c)); w.destroy(); return t, o
t, _ = carte(bords.Fiction, "c_scripte"); dit("Ouvrez votre script" in t, "scripte : rien d'ouvert, la marche à suivre", t)
horaires.garder({"scripte": {"nom": "Film", "courant": "b", "plans": [{"id": "a", "date": jour, "seq": "3", "plan": "1", "nom": "", "etat": "done", "raccord": "", "prises": []}, {"id": "b", "date": jour, "seq": "4", "plan": "2", "nom": "Max sort", "etat": "wip", "raccord": "Manteau ouvert", "prises": [{"n": "1", "st": "ng", "note": "Avion"}, {"n": "2", "st": "ok", "note": ""}]}]}})
horaires.garder({"feuille": {"jours": [{"date": jour}]}}); dit(horaires.lire().get("scripte", {}).get("nom") == "Film", "scripte : gardé quand les horaires changent")
t, o = carte(bords.Fiction, "c_scripte"); dit(all(x in t for x in ("Séq. 4 · plan 2", "Avion", "Bonne", "Manteau ouvert", "1 plan tourné sur 2")), "scripte : plan en cours, prises, raccord", t)
dit(o.faites({"date": jour}) == {"3"}, "journée : une séquence dont tous les plans sont tournés est comptée", o.faites({"date": jour}))
t, _ = carte(bords.Multicam, "c_sources"); dit("Ouvrez Tally" in t, "caméras : Tally fermé, la marche à suivre", t)
m = TM.Moteur(); m.r.update(port=18790, cameras=3, noms={"2": "Grue"}, sources=[]); TM.sauver(m.r); m.demarrer(); m.forcer(1, "programme"); m.forcer(2, "preview")
t, _ = carte(bords.Multicam, "c_sources"); dit(all(x in t for x in ("Caméra 1 | En direct", "Grue | Prête", "Caméra 3 | Au repos")), "caméras : en direct, prête, au repos", t)
m.sources = [types.SimpleNamespace(TYPE="atem", cfg={"nom": "Régie"}, connecte=False, message="câble débranché", etats={}, noms={}, arreter=lambda: None)]
t, _ = carte(bords.Multicam, "c_sources"); dit("Régie coupé" in t and "Coupée" in t and "En direct" not in t, "caméras : régie injoignable, aucune n'est dite en direct", t); m.arreter()
t, _ = carte(bords.Creation, "c_rendus"); dit("40 %" in t, "rendus : l'avancement donné par une application est repris", t)
t, _ = carte(bords.Gaming, "c_dernieres"); dit("Course" in t and "10 min de jeu" in t, "jeux : carte des dernières parties", t)
D = SD.Donnees(); D.lire("budget", []).extend([{"type": "Dépense", "categorie": "Repas", "montant": 200, "statut": "Payé"}, {"type": "Dépense", "categorie": "Lieu", "montant": "800"}, {"type": "Recette", "montant": 1500}]); D.ecrire("budget")
D.lire("contacts", []).extend([{"nom": "Léa", "categorie": "Équipe", "presence": "Confirmé"}, {"nom": "Max", "categorie": "Équipe"}, {"nom": "Mairie", "categorie": "Lieu"}]); D.ecrire("contacts")
t, _ = carte(prod.Production, "c_budget"); n = "".join(t.split()); dit(all(x in n for x in ("1000€", "500€", "200€", "Lieu", "Repas")), "budget : dépenses, solde, payé, par catégorie", t)
t, _ = carte(prod.Production, "c_equipe"); dit("1 confirmé sur 2" in t and "Mairie" not in t, "équipe : confirmés, sans les autres contacts", t)
t, _ = carte(prod.Production, "c_meteo_tournage"); dit("Pas de tournage" in t, "météo du tournage : sans date, la marche à suivre", t)
o = prod.Production.__new__(prod.Production); d = {"masquees": ["jour"]}; o.montrer(d, "budget"); o.montrer(d, "jour"); dit(d == {"masquees": [], "ajoutees": ["budget"]}, "cartes au choix : ajoutées ou remises", d)

# --- météo du jour de tournage : lieu trouvé par morceaux, date lointaine
import urllib.request, io; vrai = urllib.request.urlopen; vus = []
def faux_net(u, timeout=0):
    vus.append(u)
    if "geocoding" in u: return io.StringIO(json.dumps({"results": [{"latitude": 45.7, "longitude": 4.8, "name": "Lyon"}]} if "name=Lyon&" in u else {}))
    return io.StringIO(json.dumps({"daily": {"weather_code": [3], "temperature_2m_max": [12.4], "temperature_2m_min": [3], "precipitation_probability_max": [None], "wind_speed_10m_max": [20], "sunrise": [jour + "T08:01"], "sunset": [jour + "T17:03"]}}))
urllib.request.urlopen = faux_net
x = prod.meteo_du_jour(jour, "Studio 4, Lyon", 1, 2, "Paris"); y = prod.meteo_du_jour((datetime.date.today() + datetime.timedelta(days=60)).isoformat(), "", 1, 2, "Paris"); urllib.request.urlopen = vrai
dit(x["ville"] == "Lyon" and not x["approche"] and x["max"] == 12 and x["coucher"] == "17:03" and "max" not in y and y["approche"], "météo du tournage : lieu, prévision, date trop lointaine", (x, y))
print("%d OK, %d échec(s)" % tuple(N)); sys.exit(bool(N[1]))
