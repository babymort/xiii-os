# OS XIII — essais du GUSTAVE commun par Google (ID6) : python3 tests/commun.py. Deux PC, un téléphone, et un faux Google où tourne le vrai script. Joué aussi sous Windows par la Suite XIII.
# Il faut Node. Sans lui, l'essai le dit et s'arrête sans échec. Application développée par Matthieu Lamotte.
import base64, hashlib, json, os, secrets, shutil, subprocess, sys, tempfile, threading, time, urllib.request
SECOND = os.environ.get("SECOND_PC")
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR")]
ICI = [os.path.abspath(x) for x in sys.argv[1:]] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]
sys.path[:0] = [x for x in ICI if os.path.isdir(x)] or ["/usr/lib/xiii"]; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
from xiii import config
P = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P): config.partage = lambda n: os.path.join(P, n)
import re
from xiii import accords as A, cerveau as C, commun as CO, competences as K, distance as D, gustave as G, partout as PA, qr, reglages as R, sceau as X, souvenirs as S
if os.path.isdir(P): D.PAGES = os.path.join(P, "gustave-web")
CO.ADRESSE = re.compile(r"http://127\.0\.0\.1:\d+/exec"); G.notifier = lambda *a: annonces.append(a); annonces = []; G.pret = lambda: True; CO.VIF, CO.REPOS = .15, .3
from xiii import emprunt; emprunt.capable = lambda: True
def conv(i, *q, t=None):
    os.makedirs(C.HISTO, exist_ok=True); f = os.path.join(C.HISTO, i + ".json"); M = [{"role": "system", "content": "s"}]
    for a in q: M += [{"role": "user", "content": a}, {"role": "assistant", "content": "Réponse à " + a}]
    config.ecrire_json(f, {"titre": q[0], "messages": M}, 0o600, ensure_ascii=False); t and os.utime(f, (t, t))
def lues(i): d = CO._lire_conv(i); return [m["content"] for m in d["messages"] if m["role"] == "user"] if d else None
def convs(): return sorted(f[:-5] for f in os.listdir(C.HISTO)) if os.path.isdir(C.HISTO) else []
def penser(self, texte):                                                # à la place du modèle
    d = self.d; d.messages.append({"role": "user", "content": texte}); d.lot = "lot-" + secrets.token_hex(3)
    if "supprime" in texte: ok = self.autoriser("Mettre à la corbeille ?\nvieux.txt"); r = "Supprimé." if ok else "Je n'y touche pas."
    elif "choix" in texte: r = "Tu as choisi " + self.choisir("Lequel ?", ["A", "B"])
    elif "document" in texte:
        from xiii import registre as J
        p = os.path.join(H, "Compte rendu.txt"); open(p, "w").write("Fait."); J._ajouter({"id": secrets.token_hex(5), "t": round(time.time()), "outil": "creer", "phrase": "Créer", "lot": d.lot, "modifie": True, "etat": "fait", "trace": [["cree", [p]]]}); r = "Voilà."
    else:
        for k in range(3): self.flux("Je réfléchis" + "." * k); time.sleep(.1)
        r = "Bonjour de %s : %s" % (NOM, texte)
    d.messages.append({"role": "assistant", "content": r}); self.reponse(r)
D.Fil.penser = penser; NOM = "B" if SECOND else "A"; CO.socket.gethostname = PA.socket.gethostname = lambda: "Tour" if SECOND else "Portable"
if SECOND:                                                             # l'autre PC : il exécute ce qu'on lui dicte
    for l in sys.stdin:
        try: r = eval(json.loads(l), globals())
        except Exception as e: r = "!" + str(e)
        print("@" + json.dumps(r, ensure_ascii=False, default=str), flush=True)
    sys.exit()

rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
def refuse(f, *a, **k):
    try: f(*a, **k); return ""
    except ValueError as e: return str(e) or "?"
def attendre(f, s=12):
    t = time.time()
    while time.time() - t < s:
        r = f()
        if r: return r
        time.sleep(.1)
node = shutil.which("node")
if not node: print("IGNORÉ    Node n'est pas là : le script de Google ne peut pas être joué"); sys.exit()
cle = CO.preparer(); gs = os.path.join(H, "relais.gs"); open(gs, "w", encoding="utf-8").write(CO.script(cle)); src = open(gs, encoding="utf-8").read()
dire(X.b64(cle) not in src and CO._jeton(cle) not in src and "@PORTE@" not in src and CO.preparer() == cle, "Le script à coller contient l'empreinte de la clé, jamais la clé")
faux = subprocess.Popen([node, os.path.join(os.path.dirname(os.path.abspath(__file__)), "faux_google.js"), gs], stdout=subprocess.PIPE, text=True); port = int(faux.stdout.readline().split()[1]); U = "http://127.0.0.1:%d/exec" % port
def essai(**k):
    with urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:%d/essai" % port, json.dumps(k).encode())) as r: return json.load(r)
autre = subprocess.Popen([sys.executable, "-X", "utf8", os.path.abspath(__file__), *ICI], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", env=dict(os.environ, SECOND_PC="1"))
def B(x):
    autre.stdin.write(json.dumps(x) + "\n"); autre.stdin.flush()
    while True:
        l = autre.stdout.readline()
        if not l: raise SystemExit("le second PC est tombé")
        if l[0] == "@": return json.loads(l[1:])
try:
    # --- brancher
    dire("commencer" in refuse(CO.relier, "https://exemple.fr/exec"), "Une autre adresse que celle de Google est refusée")
    conv("20261220-100000-aaaa", "Plan de feux", t=time.time() - 9e4); conv("20261221-100000-bbbb", "Devis Lyon", "Et avec deux caméras ?"); conv("prog-abc", "Résumé du matin")
    S.retenir([(S.MATOS, "Caméra", "FX6")]); K.ecrire("Ma compétence", "Toujours vérifier la date.", "Vérifier", "date"); G.regler(effort="fort", consigne="Tutoie-moi.", web="demande", lecture_seule=True, distance=True)
    G.regler(palier="auto"); CO.relier(U, True); dire(CO.relie() and CO.moi().startswith("pc-") and PA.actif(), "Le relais est branché, et la mise en commun s'allume")
    CO.synchroniser(); PA.passer(); d = CO.lire(); e = essai(); T = json.dumps({k: v for k, v in e["feuilles"].items() if k != "_coffre" or v}, ensure_ascii=False)
    coffre = [r for r in e["feuilles"]["_coffre"][1:]]; dire(any(r[0] == "xh/20261221-100000-bbbb" for r in coffre) and not any("prog-" in r[0] for r in coffre), "Les conversations partent, sauf celles des tâches programmées", [r[0] for r in coffre])
    chiffre = "".join(str(x) for r in coffre if r[0] != "xpage" for x in r[4:]); dire(not any(x in chiffre for x in ("Devis Lyon", "caméras", "Tutoie-moi", "vérifier")) and len(chiffre) > 500, "Chez Google, tout est illisible")
    dire(any("#p=" in str(x) for r in e["feuilles"].get("Nouveau PC", []) for x in r), "Choisi : la ligne pour un nouveau PC est dans le classeur"); CO.garder_cle(False); dire("Nouveau PC" not in essai()["feuilles"] and X.b64(cle) not in json.dumps(essai()), "Retirée d'un geste : la clé n'est plus chez Google"); CO.garder_cle(True)
    dire(R.panneau("commun")["L"] and "Relais branché" in json.dumps(R.panneau("commun"), ensure_ascii=False), "La page des réglages le montre", R.panneau("commun"))

    # --- un nouveau PC
    ligne = next(str(x) for r in essai()["feuilles"]["Nouveau PC"] for x in r if "#p=" in str(x)); dire("ligne" in refuse(CO.adopter, U), "Une ligne incomplète est refusée")
    B("conv('20261222-080000-cccc', 'Note du second PC')"); r = B("CO.adopter(%r) or CO.synchroniser()" % ligne); dire(r == 2 and B("lues('20261221-100000-bbbb')") == ["Devis Lyon", "Et avec deux caméras ?"], "Nouveau PC : une ligne collée, et les conversations arrivent", r)
    B("PA.passer()"); g = B("[G.reglage().get(k) for k in ('effort', 'consigne', 'web', 'lecture_seule', 'distance')]"); dire(g == ["fort", "Tutoie-moi.", "demande", None, None], "Ses réglages aussi ; les droits et l'accès à distance restent propres à chaque PC", g)
    dire("FX6" in B("S.tout()") and B("bool(K.trouver('ma-competence'))"), "La mémoire et les compétences aussi")
    dire(abs(B("os.path.getmtime(os.path.join(C.HISTO, '20261220-100000-aaaa.json'))") - (time.time() - 9e4)) < 60, "Elles gardent leur date"); CO.synchroniser(); dire(lues("20261222-080000-cccc") == ["Note du second PC"], "Et ce que le second PC avait revient sur le premier")
    dire(CO.synchroniser() == 0 and B("CO.synchroniser()") == 0, "Rien de neuf : rien ne bouge"); n = essai()["props"]["rev"]; CO.synchroniser(); PA.passer(); PA.passer(); m = essai()["props"]["rev"]; CO.synchroniser(); PA.passer(); dire(essai()["props"]["rev"] == m, "Et rien n'est réécrit chez Google", (n, m))

    # --- les mêmes conversations, des deux côtés
    conv("20261221-100000-bbbb", "Devis Lyon", "Et avec deux caméras ?", "Et le son ?"); CO.synchroniser(); B("CO.synchroniser()"); dire(len(B("lues('20261221-100000-bbbb')")) == 3, "Continuée ici : la suite arrive là-bas")
    B("conv('20261221-100000-bbbb', 'Devis Lyon', 'Et avec deux caméras ?', 'Et le son ?', 'Et la lumière ?')"); conv("20261221-100000-bbbb", "Devis Lyon", "Et avec deux caméras ?", "Et le son ?", "Et le transport ?"); B("CO.synchroniser()"); CO.synchroniser(); CO.synchroniser(); B("CO.synchroniser()"); B("CO.synchroniser()")
    a, b = lues("20261221-100000-bbbb"), [i for i in convs() if i.startswith("20261221-100000-bbbb-")]; dire(a[-1] == "Et la lumière ?" and len(b) == 1 and lues(b[0])[-1] == "Et le transport ?" and b[0] in B("convs()"), "Changée des deux côtés à la fois : les deux suites sont gardées", (a, b, B("convs()")))
    conv("20261220-100000-aaaa", "Plan de feux", "Suite A"); B("conv('20261220-100000-aaaa', 'Plan de feux', 'Suite A', 'Suite B')"); CO.synchroniser(); B("CO.synchroniser()"); CO.synchroniser(); dire(lues("20261220-100000-aaaa") == ["Plan de feux", "Suite A", "Suite B"] and not [i for i in convs() if i.startswith("20261220-100000-aaaa-")], "Si l'une prolonge l'autre, la plus longue l'emporte, sans doublon", convs())
    os.remove(os.path.join(C.HISTO, "20261222-080000-cccc.json")); CO.synchroniser(); B("CO.synchroniser()"); dire("20261222-080000-cccc" not in B("convs()"), "Effacée ici, elle l'est partout"); CO.synchroniser(); dire("20261222-080000-cccc" not in convs(), "Et elle ne revient pas")
    B("G.regler(effort='moyen')"); time.sleep(.05); B("PA.passer()"); PA.passer(); dire(G.reglage()["effort"] == "moyen", "Un réglage changé là-bas change ici")
    D._fils["20261220-100000-aaaa"] = f = D.Fil("20261220-100000-aaaa"); f.occupe = True; B("conv('20261220-100000-aaaa', 'Plan de feux', 'Suite A', 'Suite B', 'Suite C')"); B("CO.synchroniser()"); CO.synchroniser(); x = len(lues("20261220-100000-aaaa")); f.occupe = False; CO.synchroniser(); dire(x == 3 and len(lues("20261220-100000-aaaa")) == 4, "Une conversation en cours n'est pas touchée ; elle se met à jour après", x)
    try: essai(panne=1); CO.synchroniser(); dire(False, "Google en panne")
    except OSError as e: dire("503" in str(e), "Google en panne : l'erreur est claire, rien n'est perdu", e)
    conv("20261223-090000-dddd", "x" * 700_000); CO.synchroniser(); B("CO.synchroniser()"); dire(B("len(lues('20261223-090000-dddd')[0])") == 700_000, "Une très longue conversation passe entière")
    big = secrets.token_hex(400_000); conv("20261223-090001-eeee", big); CO.synchroniser(); B("CO.synchroniser()"); dire(B("hashlib.sha256(lues('20261223-090001-eeee')[0].encode()).hexdigest()") == hashlib.sha256(big.encode()).hexdigest(), "Et une qui ne se compresse pas aussi, sur plusieurs cases")

    # --- un téléphone
    i = CO.ajouter_telephone("Pixel de Matt"); l = CO.lien_telephone(i); dire(re.fullmatch(re.escape(U) + r"#t=[0-9a-f]{8}\.[\w-]{43}", l) and qr.png(l)[:4] == b"\x89PNG", "Relier un téléphone : un lien et son QR code")
    kt = X.un64(l.split(".")[-1]); jt = CO._jeton(kt); ktc = X.derive(kt, "GUSTAVE courrier"); boite = "tel-" + i; vu = [0]; recus = []
    def tel(a, jeton=jt, **k):
        with urllib.request.urlopen(urllib.request.Request(U, json.dumps(dict(k, a=a, j=jeton)).encode())) as r: return json.load(r)
    def envoyer(m, pc=None, code="482913", cle=ktc, q=None, n=None):
        pc = pc or CO.moi(); m = dict(m, n=n or X.b64(secrets.token_bytes(12)), q=q or time.time(), code=code); t = i + "." + X.sceller(cle, json.dumps(m).encode(), pc); tel("poster", vers=pc, d=t); return m["n"], t
    def relever():
        r = tel("relever", boite=boite, depuis=vu[0]); vu[0] = r["n"]; N = [json.loads(X.ouvrir(ktc, t, boite)) for _n, t in r["L"]]; recus.extend(N); return N
    def echange(m, **k): envoyer(m, **k); CO.visite(); return relever()
    dire(tel("index")["err"] == tel("lire", cles=["telephones"])["err"] == tel("ecrire", L=[])["err"] == "droit" and tel("relever", boite=CO.moi(), depuis=0)["err"] == "droit" and tel("bonjour", jeton="faux")["err"] == "cle", "Un téléphone ne peut ni lire le coffre, ni relever le courrier d'un autre ; un inconnu ne peut rien")
    r = echange({"t": "coucou"}, code=""); dire(r[0]["t"] == "code" and r[0]["etat"] == "choisir", "Première fois : choisir un code", r); dire(echange({"t": "code"}, code="111111")[0]["etat"] == "faible", "Un code trop simple est refusé")
    r = echange({"t": "code"}); dire(r[0]["t"] == "pc" and r[0]["nom"] == "Portable" and any(x["titre"] == "Devis Lyon" for x in r[0]["L"]), "Code choisi : le PC se présente et montre ses conversations", r)
    dire(echange({"t": "coucou"}, code="000001")[0]["etat"] == "faux", "Un code faux ne donne rien"); r = tel("relever", boite=boite, depuis=vu[0]); dire(r["pcs"][CO.moi()] is not None and r["pcs"][CO.moi()] < 30, "Le téléphone voit quels PC sont allumés", r["pcs"])
    v = threading.Thread(target=lambda: [CO._reveil.clear() or (CO.visite(), time.sleep(.2)) for _ in range(400) if not fini], daemon=True); fini = []; v.start()
    def suite(quoi, s=12): return attendre(lambda: (relever(), next((m for m in recus if quoi(m)), None))[1], s)
    def ev(m, t): return m["t"] == "ev" and any(e["t"] == t for e in m["L"])
    recus.clear(); n, brut = envoyer({"t": "demander", "texte": "Quelle heure est-il ?"}); r = suite(lambda m: m["t"] == "recu"); dire(r and r["m"] == n, "La demande est reçue par le PC", recus)
    suite(lambda m: ev(m, "fin")); E = [e for m in recus if m["t"] == "ev" for e in m["L"]]; dire([e["t"] for e in E] == ["moi", "reponse", "fin"] and "Bonjour de A : Quelle heure" in E[1]["texte"], "Et la réponse revient sur le téléphone", E); dire(any("flux" in m for m in recus), "On la voit s'écrire")
    dire(r["id"] in convs(), "La conversation est aussi sur le PC"); recus.clear(); tel("poster", vers=CO.moi(), d=brut); time.sleep(1); dire(not relever(), "Le même message renvoyé n'est pas refait", recus)
    envoyer({"t": "demander", "texte": "vieux"}, q=time.time() - 90000); envoyer({"t": "demander", "texte": "faux"}, cle=b"0" * 32); time.sleep(1); dire(not relever() and not recus, "Trop vieux, ou chiffré par quelqu'un d'autre : ignoré")
    recus.clear(); envoyer({"t": "demander", "id": r["id"], "texte": "supprime le vieux fichier"}); a = suite(lambda m: ev(m, "accord")); k = next(e["n"] for e in a["L"] if e["t"] == "accord"); envoyer({"t": "accord", "k": k, "ok": False}); suite(lambda m: ev(m, "fin")); E = [e for m in recus if m["t"] == "ev" for e in m["L"]]; dire(any(e["t"] == "choix" and not e["ok"] for e in E) and "n'y touche pas" in E[-2]["texte"], "Un accord se demande et se refuse depuis le téléphone", E)
    recus.clear(); envoyer({"t": "demander", "id": r["id"], "texte": "un choix"}); a = suite(lambda m: ev(m, "options")); envoyer({"t": "choisir", "id": r["id"], "k": next(e["n"] for e in a["L"] if e["t"] == "options"), "valeur": "B"}); suite(lambda m: ev(m, "fin")); dire(any("choisi B" in e.get("texte", "") for m in recus if m["t"] == "ev" for e in m["L"]), "Une question à boutons aussi", recus)
    recus.clear(); envoyer({"t": "demander", "texte": "Regarde", "fichiers": [{"nom": "../../photo.jpg", "d": base64.b64encode(b"image").decode()}]}); suite(lambda m: ev(m, "fin")); E = [e for m in recus if m["t"] == "ev" for e in m["L"]]; p = re.search(r"Fichier joint : (.+)", E[0]["texte"]); dire(p and os.path.basename(p.group(1)) == "photo.jpg" and open(os.path.expanduser(p.group(1)), "rb").read() == b"image", "Une photo jointe arrive dans Téléchargements, et nulle part ailleurs", E)
    recus.clear(); envoyer({"t": "demander", "texte": "Écris un document"}); a = suite(lambda m: m["t"] == "fichiers"); dire(a and a["L"][0]["nom"] == "Compte rendu.txt", "Le document créé est proposé au téléphone", recus)
    if a: envoyer({"t": "prendre", "id": a["id"], "k": 0}); b = suite(lambda m: m["t"] == "fichier"); dire(b and base64.b64decode(b["d"]) == b"Fait.", "Et il se télécharge"); envoyer({"t": "prendre", "id": a["id"], "k": 5}); dire(suite(lambda m: m["t"] == "erreur"), "Rien d'autre ne peut sortir du PC")
    recus.clear(); envoyer({"t": "ouvrir", "id": r["id"]}); a = suite(lambda m: m["t"] == "conv"); dire(a and [e["t"] for e in a["M"]][:2] == ["moi", "reponse"], "Rouvrir une conversation", recus); recus.clear(); envoyer({"t": "ouvrir", "id": "inconnue"}); dire("pas sur ce PC" in (suite(lambda m: m["t"] == "erreur") or {}).get("dit", ""), "Une conversation absente : c'est dit")
    fini.append(1); v.join(3)

    # --- le même téléphone et l'autre PC
    pcb = B("CO.moi()"); B("CO.synchroniser()"); recus.clear(); envoyer({"t": "coucou"}, pc=pcb); B("CO.visite()"); x = relever(); dire(x and x[0]["t"] == "refuse" and B("len(annonces)"), "L'autre PC n'obéit pas à un téléphone qu'il n'a pas accepté, et le signale", x)
    B("CO.accepter(%r)" % i); envoyer({"t": "coucou"}, pc=pcb); B("CO.visite()"); x = relever(); dire(x and x[0]["t"] == "pc" and x[0]["nom"] == "Tour" and x[0]["pc"] == pcb, "Accepté devant lui, avec le même code : il répond", x)
    recus.clear(); envoyer({"t": "demander", "texte": "Bonjour la tour"}, pc=pcb); B("CO.visite()"); suite(lambda m: ev(m, "fin")); dire(any("Bonjour de B" in e.get("texte", "") for m in recus if m["t"] == "ev" for e in m["L"]), "C'est bien le PC choisi qui travaille", recus)
    B("CO.synchroniser()"); CO.synchroniser(); dire(any(lues(j) == ["Bonjour la tour"] for j in convs()), "Et la conversation se retrouve ensuite sur les deux PC")
    for _ in range(5): envoyer({"t": "coucou"}, code="999000")
    CO.visite(); relever(); dire(echange({"t": "coucou"})[0]["etat"] == "attends", "Cinq codes faux : cinq minutes d'attente, même avec le bon"); CO.noter(rates={})
    CO.retirer_telephone(i); dire(tel("relever", boite=boite, depuis=0).get("err") == "cle", "Retiré : le téléphone n'ouvre plus rien"); B("CO.synchroniser()"); dire(B("CO.telephones()") == {}, "Sur l'autre PC aussi")

    # --- le script
    e = essai(); dire(all(len(str(x)) <= 45001 for f in e["feuilles"].values() for r in f for x in r), "Aucune case trop longue"); dire(e["props"].get("n"), "Le courrier est numéroté"); essai(cache=True); CO.visite(); dire(CO.lire().get("erreur") is None, "Mémoire de Google vidée : tout repart")
    d = CO.lire(); CO.noter(cle=X.b64(b"1" * 32)); dire("clé" in refuse(CO.synchroniser), "Une mauvaise clé : la raison est claire"); CO.noter(cle=d["cle"])
    CO.couper(); dire(not CO.relie() and lues("20261220-100000-aaaa") and essai()["props"]["pcs"] == json.dumps([pcb]), "Quitter le relais : les conversations restent sur ce PC")
finally:
    faux.kill(); autre.stdin.close(); autre.wait(5)
print("Tout est bon" if not rates else "%d échec(s)" % len(rates)); sys.stdout.flush(); os._exit(bool(rates))
