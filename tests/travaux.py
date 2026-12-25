# OS XIII — essais de GUSTAVE à distance, suite : choix de l'ordinateur et réveil (GD4, un second PC pour de vrai dans un autre processus),
# file de travaux (GD6, faux modèle), Google Drive et courrier signé (GD7, faux Drive).
#   python3 tests/travaux.py [dossier du paquet xiii]
# Application développée par Matthieu Lamotte.
import os, sys
sys.argv = [sys.argv[0]] + [a for a in sys.argv[1:] if a != "--garder"]; PC2 = "--pc2" in sys.argv; sys.argv = [a for a in sys.argv if a != "--pc2"]
_dits = sys.stdout; sys.stdout = open(os.devnull, "w")
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "distance.py"), encoding="utf-8").read().split("# --- entrée")[0])      # faux Tailscale, faux modèle, porte ouverte
sys.stdout = _dits; rates.clear()
import base64, hashlib, re, socket, subprocess, urllib.parse
from xiii import ordis as OR, travaux as T, drive as DR, programmes as PR
MOI, LUI = ("montage", "t420") if PC2 else ("t420", "montage"); IP = {"t420": "100.64.0.1", "montage": "100.64.0.2"}; NOM = lambda n: n + ".tail1234.ts.net"; PORTS = {MOI: PORT}
OR.reseau = lambda: {"" if n == MOI else NOM(n): {"hote": NOM(n), "ip": [IP[n]], "en_ligne": True, "os": "linux"} for n in IP}
D.socket.gethostname = lambda: MOI; LI.etape = lambda: ("pret", "https://" + NOM(MOI)); G.regler(distance=True)
def connexion(o, delai):                                             # le trajet Tailscale : l'autre porte, et l'adresse d'où l'on vient ajoutée par lui
    n = o["hote"].split(".")[0]
    if n not in PORTS or o.get("port", 443) != 443: raise OSError("éteint")
    c = http.client.HTTPConnection("127.0.0.1", PORTS[n], timeout=delai); q = c.request; c.request = lambda m, u, b=None, h={}: q(m, u, b, dict(h, **{"X-Forwarded-For": IP[MOI]})); return c
OR._connexion = connexion
if PC2:
    G.ecrire_etat(actif="puissant"); PORTS["t420"] = int(os.environ["PORT1"]); OR.cartes = lambda: ["aa:bb:cc:dd:ee:ff"]; T.veiller(); print(PORT, D.nouveau_code(), flush=True); sys.stdin.read(); os._exit(0)
def dire(ok, t): print(("OK        " if ok else "ÉCHEC     ") + "GUSTAVE, travaux et PC : " + t, flush=True); ok or rates.append(t)
def attendre(f, s=15):
    fin = time.time() + s
    while time.time() < fin:
        if f(): return True
        time.sleep(.05)
    return False

k = D.nouveau_code(); J = aller("POST", "/api/associer", {"code": k, "nom": "iPhone", "ouverture": OUV})[2]["Set-Cookie"].split("=", 1)[1].split(";")[0]; TEL = D.appareils()[0]["id"]

# --- choix de l'ordinateur (GD4)
r = aller("GET", "/api/pcs", b=J)[1]; dire(len(r["liste"]) == 1 and r["liste"][0]["en_ligne"] and r["liste"][0]["total"] > 0 and r["conseil"] == "", "un seul PC : la liste le montre, avec sa place libre")
p2 = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--pc2"] + A, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=dict(os.environ, PORT1=str(PORT))); x = p2.stdout.readline().split(); PORTS["montage"] = int(x[0]); CODE2 = x[1]
def erreur(f, *a):
    try: f(*a); return ""
    except ValueError as e: return str(e)
dire(OR.candidats() == [NOM("montage")] and "bon" in erreur(OR.lier, NOM("montage"), "AAAABBBB") and "adresse de ce PC" in erreur(OR.lier, NOM("t420"), CODE2) and "compte Tailscale" in erreur(OR.lier, "pirate.ts.net", CODE2) and not OR.lire(), "faux code, ce PC lui-même ou PC d'un autre compte : rien n'est lié")
n = OR.lier("https://" + NOM("montage") + "/", CODE2); o = OR.lire()[0]; dire(n == "montage" and D.appareils()[-1]["genre"] == "pc" and stat.S_IMODE(os.stat(OR._f()).st_mode) == 0o600, "code recopié : les deux PC sont liés")
L = OR.liste(True); dire([e["nom"] for e in L] == ["t420", "montage"] and L[1]["en_ligne"] and "cartes" not in L[1] and OR.conseil(L) == o["id"], "état des deux PC, et le plus capable est conseillé")
dire(OR.conseil([dict(L[0], id=""), dict(L[1], occupe=1)]) == "" and OR.conseil([dict(L[0], id="", pret=False), dict(L[1], occupe=1)]) == o["id"], "PC conseillé occupé : l'autre, sauf s'il n'est pas prêt")
V = "/pc/" + o["id"]; r = aller("POST", V + "/api/demander", {"texte": "Explique le contre-jour"}, b=J); E = [json.loads(l[6:]) for l in aller("GET", V + "/api/suivre?id=%s&depuis=0" % r[1].get("id"), b=J)[1].decode().split("\n") if l.startswith("data: ")]
dire(r[0] == 200 and E[-1]["t"] == "fin" and not os.path.exists(C.HISTO + "/%s.json" % r[1]["id"]) and aller("GET", V + "/api/conversations", b=J)[1]["liste"][0]["id"] == r[1]["id"], "demande faite à l'autre PC, suivie au fil de l'eau, gardée chez lui")
r = aller("POST", V + "/api/fichier?nom=rush.txt", b=J, brut=b"x" * 300000); dire(r[0] == 200 and r[1]["chemin"].endswith("rush.txt") and not os.path.exists(M + "/Téléchargements/GUSTAVE/rush.txt"), "fichier joint envoyé à l'autre PC")
x = [aller("GET", V + u, b=J)[0] for u in ("/api/reglages", "/api/pcs")] + [aller("POST", V + u, {"code": OUV}, b=J)[0] for u in ("/api/absence", "/api/push", "/api/code", "/api/lier", "/api/associer")] + [aller("GET", "/pc/00000000/api/etat", b=J)[0], aller("GET", V + "/api/etat")[0]]
dire(x == [404] * 8 + [401], "à travers un autre PC : ni réglages, ni nouvel appareil, ni page non associée")
def pc1(m, u, d=None, ip=IP["montage"]):                             # ce que ferait l'autre PC, jeton en main
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=10); c.request(m, u, None if d is None else json.dumps(d), {"Host": NOM("t420"), "Origin": "https://" + NOM("t420"), "Content-Type": "application/json", "Cookie": D.BISCUIT + "=" + JT, "X-Forwarded-For": ip, "X-Appareil": "iPad <b>"}); r = c.getresponse(); t = r.read(); return r.status
JT = "essai-" + "x" * 40; D.inscrire("montage", JT, genre="pc", hote=NOM("montage")); dire([pc1("GET", "/api/etat"), pc1("GET", "/api/etat", ip="100.64.0.9"), pc1("GET", "/api/etat", ip=""), pc1("GET", "/api/reglages"), pc1("POST", "/api/absence", {}), pc1("POST", "/api/code", {"code": "555666"}), pc1("GET", V + "/api/etat")] == [200, 403, 403, 403, 403, 403, 403], "jeton d'un PC volé : inutile depuis une autre adresse, et jamais de quoi régler")
D._ouverts.clear(); dire(aller("GET", V + "/api/etat", b=J)[0] == 423, "page fermée : l'autre PC non plus ne répond pas"); aller("POST", "/api/ouvrir", {"code": OUV}, b=J)
pousses = []; PU.poster = lambda a, c, h: pousses.append(a); from Cryptodome.PublicKey import ECC
D.changer(TEL, push={"endpoint": "https://fcm.googleapis.com/x", "p256dh": PU.b64(PU._point(ECC.generate(curve="P-256"))), "auth": PU.b64(b"a" * 16)}); lus = []; vrai = PU.chiffrer; PU.chiffrer = lambda t, *a, **kw: (lus.append(json.loads(t)) if t else 0, vrai(t, *a, **kw))[1]
pc1("POST", "/api/avis", {"titre": "GUSTAVE attend ton accord", "texte": "Déplacer", "lien": "/#2026-ab"}); dire(attendre(lambda: pousses) and lus[-1]["titre"].startswith("montage : ") and lus[-1]["lien"] == "/#pc.%s.2026-ab" % o["id"], "un PC sans téléphone prévient celui de l'autre, et l'appui ouvre la bonne conversation")
recus = []; so = OR.socket
class Faux:
    def __init__(s, *a): pass
    def __enter__(s): return s
    def __exit__(s, *a): pass
    def setsockopt(s, *a): pass
    def sendto(s, b, a): recus.append((b, a))
p2.stdin.close(); p2.wait(5); L = OR.liste(True); dire(not L[1]["en_ligne"] and L[1]["reveil"] and L[1]["vu"] > 0, "PC éteint : on le voit, avec la dernière fois et de quoi le réveiller")
OR.socket = type("S", (), dict(vars(so), socket=Faux)); r = aller("POST", "/api/reveil", {"pc": o["id"]}, b=J)[0]; OR.socket = so; dire(r == 200 and recus[0][0] == b"\xff" * 6 + bytes.fromhex("aabbccddeeff") * 16 and recus[0][1][1] == 9 and aller("GET", V + "/api/etat", b=J)[0] == 504, "réveil : le bon paquet part sur le réseau")
OR.retirer(o["id"]); dire(not OR.lire() and not any(a.get("genre") == "pc" for a in D.appareils()), "retirer un PC le retire dans les deux sens")

# --- file de travaux (GD6)
def trav(i): return next(x for x in T.lire()["L"] if x["id"] == i)
S = T.Service(); vie = [True]
def tourner():
    while vie[0]: S.tour(); time.sleep(.05)
os.makedirs(M + "/Documents", exist_ok=True); lus.clear()
prevu[:] = [("ecrire_fichier", {"fichier": M + "/Documents/a.txt", "contenu": "a"}), "Fichier a écrit.", "Voici la deuxième.", "Erreur de rien"]
I = aller("POST", "/api/travaux", {"ajouter": ["Écris a dans a.txt", "", "Explique le son", "Explique le cadre"]}, b=J)[1]["ids"]; T.ordonner("monter", I[2]); dire([x["id"] for x in T.lire()["L"]] == [I[2], I[0], I[1]], "trois demandes, une par ligne vide ignorée, et l'une passe devant")
T.ordonner("retirer", I[2]); prevu.pop(); threading.Thread(target=tourner, daemon=True).start()
ok = attendre(lambda: any(AC.en_attente()) and trav(I[1])["etat"] == "fait"); dire(ok and trav(I[0])["etat"] == "encours" and trav(I[0])["avance"]["accord"], "la première attend un accord : la suivante se fait quand même")
aller("POST", "/api/accord", {"n": AC.en_attente()[0]["n"], "ok": True}, b=J); attendre(lambda: trav(I[0])["etat"] == "fait"); x = trav(I[0]); dire(x["etat"] == "fait" and x["bilan"]["fichiers"] == [M + "/Documents/a.txt"] and len(x["bilan"]["faits"]) == 1 and not x["bilan"]["rates"] and x["source"] == "iPhone", "bilan tiré du journal : ce qui a été fait, et le fichier créé")
dire(attendre(lambda: any("fini" in m["titre"] for m in lus)) and sum("fini" in m["titre"] for m in lus) == 1, "une seule notification, quand la file est vide")
prevu[:] = [("ecrire_fichier", {"fichier": M + "/Documents/b.txt", "contenu": "b"}), "Je n'ai pas pu."]; i = T.ajouter(["Écris b"])[0]; attendre(lambda: AC.en_attente()); AC.repondre(AC.en_attente()[0]["n"], False); attendre(lambda: trav(i)["etat"] == "rate"); x = trav(i); dire(x["etat"] == "rate" and "refusé" in x["bilan"]["rates"][0], "accord refusé : le travail le dit")
prevu[:] = ["LENT " + "mot " * 80, "Fini cette fois."]; i = T.ajouter(["Explique la lumière"])[0]; attendre(lambda: trav(i)["etat"] == "encours"); time.sleep(.3); T.ordonner("pause", i); dire(attendre(lambda: trav(i)["etat"] == "pause", 5), "pause en pleine réponse"); T.ordonner("reprendre", i); dire(attendre(lambda: trav(i)["etat"] == "fait"), "reprise")
prevu[:] = ["LENT " + "mot " * 80]; i = T.ajouter(["Explique le montage"])[0]; attendre(lambda: trav(i)["etat"] == "encours"); time.sleep(.3); T.ordonner("annuler", i); dire(attendre(lambda: trav(i)["etat"] == "annule", 5), "annulation")
T.ordonner("pause"); i = T.ajouter(["Explique la focale"])[0]; time.sleep(.4); a = trav(i)["etat"]; T.ordonner("reprendre"); dire(a == "attente" and attendre(lambda: trav(i)["etat"] == "fait"), "file en pause : rien ne commence")
i = None; AC.arreter_tout(); i = T.ajouter(["Explique le zoom"])[0]; time.sleep(.4); a = trav(i)["etat"]; AC.reprendre(); dire(a == "attente" and attendre(lambda: trav(i)["etat"] == "fait"), "« Tout arrêter » : la file attend la reprise")
vie[0] = False; time.sleep(.2)
i, j = T.ajouter(["Explique l'iris", "Écris c dans c.txt"]); T.changer(i, etat="encours", debut=time.time(), cid="c1"); T.changer(j, etat="encours", debut=time.time(), cid="c2"); RG._ajouter({"id": "z1", "t": 1, "outil": "ecrire_fichier", "phrase": "Écrire c.txt", "lot": "trav-%s-a" % j, "modifie": True, "etat": "fait", "res": "", "trace": []})
G.ecrire_etat(actif="mini"); T.Service().debut(); a = (trav(i)["etat"], trav(j)["etat"]); T.changer(j, etat="encours"); G.lent = lambda *a: False; G.ecrire_etat(actif="standard"); T.Service().debut()
dire(a == ("attente", "coupe") and trav(j)["etat"] == "attente" and "à ne pas refaire :\n- Écrire c.txt" in T.demande(trav(j), False), "PC redémarré : rien de fait, on reprend ; déjà commencé, le petit modèle demande, le grand continue sans refaire")
T.changer(i, etat="encours"); T.Service().debut(); dire(trav(i)["etat"] == "coupe", "coupé deux fois : il ne recommence pas sans fin")
dire([aller("POST", "/api/travaux", x, b=J)[0] for x in ({"ajouter": []}, {"ajouter": "x"}, {"ajouter": [3]}, {"ordre": "x"}, {"ordre": "annuler", "travail": "inconnu"}, {"ajouter": ["a"] * 101})] == [400, 400, 400, 409, 409, 400], "ordres mal formés refusés"); T.modifier(lambda d: d["L"].clear())

# --- Google Drive (GD7)
F, corbeille, montee = {}, [], {}; num = [0]
def poser(nom, contenu=b"", parent="root", mime="text/plain", **k): num[0] += 1; i = "f%d" % num[0]; F[i] = dict({"id": i, "name": nom, "mimeType": mime, "parents": [parent], "contenu": contenu, "modifiedTime": str(num[0]), "ownedByMe": True}, **k); return i
class GD(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def rendre(self, c, d=b"", **h):
        d = d if isinstance(d, bytes) else json.dumps(d).encode(); self.send_response(c); [self.send_header(k, v) for k, v in dict(h, **{"Content-Length": str(len(d))}).items()]; self.end_headers(); self.wfile.write(d)
    def vue(self, f): return dict({k: f[k] for k in ("id", "name", "mimeType", "modifiedTime", "ownedByMe")}, **({} if "google-apps" in f["mimeType"] else {"md5Checksum": hashlib.md5(f["contenu"]).hexdigest(), "size": str(len(f["contenu"]))}))
    def tout(self):
        u = urllib.parse.urlsplit(self.path); q = dict(urllib.parse.parse_qsl(u.query)); n = int(self.headers.get("Content-Length") or 0); b = self.rfile.read(n); i = u.path.rsplit("/", 1)[-1]
        if self.command == "PUT":
            m = re.match(r"bytes (\d+)-(\d+)/(\d+)", self.headers["Content-Range"]); montee[i]["c"] += b
            if m and int(m[2]) + 1 < int(m[3]): return self.rendre(308)
            x = montee.pop(i); j = x["id"] or poser(x["nom"], parent=x["parent"]); F[j]["contenu"] = x["c"]; return self.rendre(200, {"id": j})
        if self.headers.get("Authorization") != "Bearer jeton": return self.rendre(401)
        if u.path.startswith("/envoi"):
            d = json.loads(b); num[0] += 1; k = "u%d" % num[0]; vieux = i if self.command == "PATCH" else None
            if vieux and vieux not in F: return self.rendre(404)
            montee[k] = {"c": b"", "nom": d["name"], "parent": d.get("parents", ["root"])[0], "id": vieux}; return self.rendre(200, Location=DR.ENVOI + "/morceau/" + k)
        if self.command == "GET" and u.path.endswith("/files"):
            t = q["q"]; L = [f for f in F.values() if (not (m := re.search(r"name = '([^']*)'", t)) or f["name"] == m[1]) and (not (m := re.search(r"mimeType = '([^']*)'", t)) or f["mimeType"] == m[1]) and (not (m := re.search(r"'(\w+)' in parents", t)) or m[1] in f["parents"]) and (not (m := re.search(r"name contains '([^']*)'", t)) or f["name"].startswith(m[1]))]; return self.rendre(200, {"files": [self.vue(f) for f in L]})
        if self.command == "GET": i = u.path.split("/")[-2] if u.path.endswith("/export") else i; return self.rendre(200, F[i]["contenu"])
        if self.command == "PATCH": corbeille.append(F.pop(i)["name"]); return self.rendre(200, {})
        d = json.loads(b); return self.rendre(200, {"id": poser(d["name"], parent=d["parents"][0], mime=d["mimeType"])})
    do_GET = do_POST = do_PATCH = do_PUT = tout
gd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), GD); threading.Thread(target=gd.serve_forever, daemon=True).start(); B = "http://127.0.0.1:%d" % gd.server_port; DR.API, DR.ENVOI, DR.jeton = B + "/api", B + "/envoi", lambda: "jeton"; G.regler(drive="moi@gmail.com")
dire(DR.visite() == "" and [f["name"] for f in F.values()] == ["GUSTAVE", "Pour GUSTAVE", "Résultats"] and DR.visite() == "" and len(F) == 3, "les dossiers sont créés dans Drive, une seule fois")
pour, res = DR.dossiers()["pour"], DR.dossiers()["resultats"]; a = poser("devis.txt", b"v1", pour); s = poser("Tournage", parent=pour, mime=DR.DOSSIER); poser("plan.txt", b"plan", s); poser("Notes", b"PK", pour, "application/vnd.google-apps.document"); poser("Sondage", b"", pour, "application/vnd.google-apps.form"); poser("../../.bashrc", b"mal", pour); DR.visite(); Q = DR.ici()
dire(open(Q + "/devis.txt").read() == "v1" and open(Q + "/Tournage/plan.txt").read() == "plan" and os.path.exists(Q + "/Notes.docx") and not os.path.exists(M + "/.bashrc") and all(os.path.realpath(os.path.join(d, x)).startswith(os.path.realpath(Q)) for d, _s, X in os.walk(Q) for x in X), "un dépôt arrive ici, sous-dossiers et documents Google compris, jamais ailleurs")
F[a].update(contenu=b"v2", modifiedTime="z"); DR.visite(); x = open(Q + "/devis.txt").read(); open(Q + "/devis.txt", "w").write("retouché ici"); os.utime(Q + "/devis.txt", (1, 1)); F[a].update(contenu=b"v3"); DR.visite()
dire(x == "v2" and open(Q + "/devis.txt").read() == "retouché ici" and open(Q + "/devis (2).txt").read() == "v3", "nouvelle version prise, mais un fichier retouché ici n'est jamais remplacé"); del F[a]; DR.visite(); dire(os.path.exists(Q + "/devis.txt"), "retiré de Drive : gardé ici")
gros = M + "/Documents/montage.bin"; open(gros, "wb").write(os.urandom((8 << 20) + 12345)); x = {"texte": "Fais le montage", "etat": "fait", "source": "iPhone", "bilan": {"texte": "C'est **prêt**.", "faits": ["Écrire montage.bin"], "rates": [], "fichiers": [gros]}}; DR.deposer(x); R = [f for f in F.values() if res in f["parents"]]
dire(len(R) == 2 and any(f["contenu"] == open(gros, "rb").read() for f in R) and any(f["name"].startswith("Réponse") and "C'est prêt." in f["contenu"].decode() and "montage.bin" in f["contenu"].decode() for f in R), "les résultats remontent, un gros fichier par morceaux, avec la réponse"); DR.deposer(x); dire(sum(f["name"] == "montage.bin" for f in F.values()) == 1, "le même fichier renvoyé se met à jour, sans doublon")

# --- courrier : ce que prépare la page, refait ici avec les mêmes primitives
from Cryptodome.Cipher import AES
from Cryptodome.Hash import SHA256
from Cryptodome.Signature import DSS
KT = ECC.generate(curve="P-256"); cle = PU.b64(KT.public_key().export_key(format="DER"))
dire(aller("GET", "/api/etat", b=J)[1]["courrier"]["connu"] is False and [aller("POST", "/api/courrier", {"cle": c}, b=J)[0] for c in ("x", PU.b64(KT.export_key(format="DER")), cle)] == [400, 400, 200] and aller("GET", "/api/etat", b=J)[1]["courrier"]["connu"], "la page donne sa clé publique, et rien d'autre n'est accepté")
def lettre(texte="Range mes rushes", code=OUV, t=None, n=None, sig=KT, app=TEL, pc=None, **k):
    e = ECC.generate(curve="P-256"); eph = PU._point(e); q = PU.un64(DR.cle_publique()); z = int((ECC.construct(curve="P-256", point_x=int.from_bytes(q[1:33], "big"), point_y=int.from_bytes(q[33:], "big")).pointQ * e.d).x).to_bytes(32, "big"); iv = os.urandom(12)
    c, g = AES.new(PU._hkdf(eph, z, b"GUSTAVE courrier 1", 32), AES.MODE_GCM, nonce=iv).encrypt_and_digest(json.dumps({"texte": texte, "code": code, "t": t or time.time(), "n": n or PU.b64(os.urandom(16))}).encode())
    m = {"v": 1, "app": app, "pc": pc or DR.cle_publique(), "eph": PU.b64(eph), "iv": PU.b64(iv), "c": PU.b64(c + g)}; m["s"] = PU.b64(DSS.new(sig, "fips-186-3").sign(SHA256.new("|".join(("GUSTAVE courrier 1", m["app"], m["pc"], m["eph"], m["iv"], m["c"])).encode()))); m.update(k); return json.dumps(m).encode()
def deposer(b, **k): return poser("gustave-demande-%d.txt" % num[0], b, **k)
def textes(): return [x["texte"] for x in T.lire()["L"]]
bonne = lettre(); i = deposer(bonne); DR.visite(); dire(textes() == ["Range mes rushes"] and T.lire()["L"][0]["source"] == "iPhone, par Drive" and i not in F and b"rushes" not in bonne and OUV.encode() not in bonne, "une demande signée est mise dans la file, puis retirée de Drive ; ni elle ni le code ne s'y lisent")
deposer(bonne); deposer(lettre(sig=ECC.generate(curve="P-256"))); deposer(lettre(app="inconnu")); deposer(lettre(t=time.time() - 8 * 86400)); deposer(lettre(t=time.time() + 3600)); deposer(lettre(pc="autre")); deposer(lettre(c=json.loads(lettre())["c"])); deposer(b"n'importe quoi"); deposer(b"[]"); deposer(b"{}"); deposer(lettre("Partagé"), ownedByMe=False); DR.visite()
dire(textes() == ["Range mes rushes"], "copie, autre signature, appareil inconnu, trop vieille, d'avance, pour un autre PC, modifiée, illisible ou partagée par un autre : rien ne se fait")
lus.clear(); deposer(lettre(code="000111")); DR.visite(); dire(textes() == ["Range mes rushes"] and next(a for a in D.appareils() if a["id"] == TEL)["rates"] == 1 and attendre(lambda: any("refusée" in m["titre"] for m in lus)), "mauvais code d'ouverture : refusée, comptée, et le téléphone le sait")
AC.arreter_tout(); deposer(lettre("Plus tard")); DR.visite(); a = textes(); AC.reprendre(); DR.visite(); dire("Plus tard" not in a and "Plus tard" in textes(), "« Tout arrêter » : le courrier attend"); D.retirer(TEL); deposer(lettre("Volé")); DR.visite(); dire("Volé" not in textes(), "appareil retiré : son courrier ne compte plus")
DR.jeton = lambda: (_ for _ in ()).throw(OSError("Le compte Google demande à être reconnecté (Comptes en ligne)")); dire("reconnecté" in DR.visite() and "reconnecté" in DR.lire()["erreur"], "compte déconnecté : dit clairement")
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); os._exit(1 if rates else 0)
