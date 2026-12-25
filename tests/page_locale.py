# OS XIII — essais de la page de GUSTAVE sur son propre ordinateur (GS4), du dossier de travail et des compétences dans la page : python3 tests/page_locale.py
# Joué aussi sous Windows par la Suite XIII (gustave/outils), avec les mêmes modules.
# Application développée par Matthieu Lamotte.
import http.client, json, os, re, sys, tempfile, time, urllib.parse
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR")]
ICI = sys.argv[1:] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]
sys.path[:0] = [x for x in ICI if os.path.isdir(x)] or ["/usr/lib/xiii"]; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
from xiii import config
P = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P): config.partage = lambda n: os.path.join(P, n)
from xiii import cerveau as C, competences as K, distance as D, francais as F, gustave as G, majordome as MJ, page_locale as L
G.notifier = lambda *a: None; H = F.MAISON; rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
for d in ("Documents", "Vidéos/Film/Rushes", ".ssh", "Téléchargements"): os.makedirs(os.path.join(H, d))
open(os.path.join(H, "Vidéos/Film/notes du film.txt"), "w", encoding="utf-8").write("Tournage à Lyon le 12.\n"); open(os.path.join(H, "Documents/autre note.txt"), "w").write("rien")
F.connu = lambda n, _c=F.connu: os.path.join(H, n)                      # les vrais dossiers connus de Windows ne sont pas ceux de l'essai
_d = K.dossier; K.dossier = lambda creer=True, _p=os.path.join(H, "Documents", "GUSTAVE", "Compétences"): (creer and os.makedirs(_p, exist_ok=True), _p)[1]

s = L.ouvrir(0); port = s.server_port; hote = "127.0.0.1:%d" % port; bis = [""]
def dem(m, u, d=None, **e):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=60); h = {"Host": hote, "Cookie": bis[0], "Origin": "http://" + hote}; b = d if isinstance(d, bytes) else None if d is None else json.dumps(d).encode(); h.update({"Content-Type": "application/octet-stream" if isinstance(d, bytes) else "application/json"}); h.update(e)
    c.request(m, u, b, h); r = c.getresponse(); t = r.read(); c.close()
    try: j = json.loads(t)
    except ValueError: j = t
    return r.status, j, r.headers
dire(dem("GET", "/api/etat")[0] == 401 and dem("GET", "/api/competences")[0] == 401, "Sans laissez-passer, rien ne répond"); a = L.adresse(port); q = "/entrer?" + urllib.parse.urlsplit(a).query
r = dem("GET", q); dire(r[0] == 303 and "HttpOnly" in r[2]["Set-Cookie"] and "SameSite=Strict" in r[2]["Set-Cookie"], "Le laissez-passer ouvre la page"); bis[0] = r[2]["Set-Cookie"].split(";")[0]
dire(dem("GET", q)[0] == 403 and dem("GET", "/entrer?p=x")[0] == 403, "Il ne sert qu'une fois"); r = dem("GET", "/api/etat"); dire(r[0] == 200 and r[1]["appareil"] == "Ce PC", "La page connaît ce PC", r)
dire(dem("GET", "/api/etat", Host="localhost:%d" % port)[0] == 403 and dem("GET", "/api/etat", Host="site-piege.example")[0] == 403 and dem("POST", "/api/arret", {}, Origin="https://site-piege.example")[0] == 403 and dem("POST", "/api/associer", {"code": "x", "ouverture": "284619"})[0] in (400, 403, 404), "Un site piégé ne passe pas")
dire(L.port_ouvert() == port and not L.valable((lambda p: p[:-1] + "10"[p[-1] == "1"])(L.adresse(port).split("p=")[1])) and not L.valable("%d-x.%s" % (time.time() - 5, L._signe("%d-x" % (time.time() - 5)))), "Laissez-passer faux ou périmé refusé ; la page en marche se retrouve")
dire(b"ouvrircomp" in dem("GET", "/")[1] and dem("GET", "/page.js")[0] == 200, "La page est servie")

# --- dossiers
r = dem("GET", "/api/dossiers")[1]["racines"]; dire(any(x["chemin"] == H for x in r) and (sys.platform != "win32" or any(x["chemin"].upper().startswith("C:") for x in r)), "Départ : dossier personnel, dossiers connus et disques", r)
u = lambda p: "/api/dossiers?d=" + urllib.parse.quote(p); r = dem("GET", u(H + "/Vidéos/Film"))[1]; dire(r["dossiers"] == ["Rushes"] and r["fichiers"] == 1 and r["parent"].endswith("Vidéos"), "On se promène dans les dossiers", r)
dire(dem("GET", u(H))[1]["dossiers"].count(".ssh") == 0 and dem("GET", u(H + "/.ssh"))[0] == 400 and dem("GET", u(H + "/nulle part"))[0] == 400, "Les coins cachés ne se montrent ni ne s'ouvrent")

# --- une conversation dans un dossier, sans modèle
MJ.Majordome.modele = lambda s, c, m, flux=True, **k: '{"action": "discuter"}' if c is MJ.CLASSER else "Réponse."
G.lire_etat = lambda: {"actif": "mini", "ctx": 6144}; G.pret = lambda: True; C.moteur = lambda usage="chat": (G.API, "gustave", "")
def suivre(i):
    t = time.time()
    while time.time() - t < 30:
        r = dem("GET", "/api/conversation?id=" + i)[1]
        if not r["occupe"]: return r
        for x in dem("GET", "/api/etat")[1]["accords"]: dem("POST", "/api/accord", {"n": x["n"], "ok": True})
        time.sleep(.1)
D.C = C
i = dem("POST", "/api/demander", {"texte": "liste les fichiers", "dossier": H + "/Vidéos/Film"})[1]["id"]; r = suivre(i); dire("notes du film" in r["messages"][-1]["texte"] and r["dossier"] == H + "/Vidéos/Film", "« Liste les fichiers » parle du dossier choisi", r)
dem("POST", "/api/demander", {"id": i, "texte": "crée un dossier Montage"}); r = suivre(i); dire(os.path.isdir(H + "/Vidéos/Film/Montage"), "« Crée un dossier » le crée là, après accord", r)
dem("POST", "/api/demander", {"id": i, "texte": "lis autre note.txt"}); r = suivre(i); dire("rien" in r["messages"][-1]["texte"], "Un fichier rangé ailleurs se trouve quand même", r["messages"][-1])
dire(dem("POST", "/api/dossiers", {"id": i, "dossier": H + "/.ssh"})[0] == 400 and dem("POST", "/api/dossiers", {"id": i, "dossier": ""})[1]["dossier"] == "" and "dossier" not in json.load(open(os.path.join(C.HISTO, i + ".json"))), "Changer de dossier, ou revenir à tout l'ordinateur")
j = dem("POST", "/api/demander", {"texte": "bonjour"})[1]["id"]; suivre(j); dire(F.travail() is None, "Une autre conversation n'hérite pas du dossier")

# --- compétences dans la page
r = dem("GET", "/api/competences")[1]["liste"]; dire(len(r) > 170 and not any("fichier" in x for x in r), "La liste arrive à la page", len(r))
p = dem("POST", "/api/fichier?nom=voix.md", b"---\nname: ma-voix\ndescription: mon ton pour les posts\n---\nToujours tutoyer.\n")[1]["chemin"]; r = dem("POST", "/api/competence", {"faire": "ajouter", "source": p}); dire(r[1].get("ajoutees") == ["Ma voix"], "Un fichier .md envoyé devient une compétence", r)
r = dem("GET", "/api/competence?c=ma-voix")[1]; dire(r["a_moi"] and "tutoyer" in r["texte"], "On la lit"); r = dem("POST", "/api/competence", {"faire": "ecrire", "c": "ma-voix", "texte": r["texte"] + "\nJamais d'émoji.\n"}); dire(r[0] == 200 and "émoji" in dem("GET", "/api/competence?c=ma-voix")[1]["texte"], "On la modifie", r)
r = dem("POST", "/api/competence", {"faire": "ecrire", "nom": "Mes génériques", "declencheurs": "générique de fin", "texte": "Blanc sur noir."}); dire(r[0] == 200 and K.choisir("prépare le générique de fin", 1)[0]["id"] == r[1]["c"], "On en écrit une dans la page", r)
dire(dem("POST", "/api/competence", {"faire": "eteindre", "c": "ma-voix"})[0] == 200 and not K.trouver("ma-voix")["actif"] and dem("POST", "/api/competence", {"faire": "effacer", "c": "cuisine"})[0] == 400, "Éteindre ; ne pas effacer ce qui est livré")
r = dem("POST", "/api/competence", {"faire": "effacer", "c": "ma-voix"}); dire(r[0] == 200 and not any(x["id"] == "ma-voix" for x in K.toutes()), "Effacer : à la corbeille", r)
s.shutdown(); s.server_close(); print("\n%s" % ("Tout est bon" if not rates else "%d ÉCHEC(S)" % len(rates))); sys.stdout.flush(); os._exit(bool(rates))
