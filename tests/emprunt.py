# OS XIII — essais de l'emprunt de modèle : deux vrais programmes GUSTAVE, deux dossiers, un code recopié, une liaison chiffrée. Les modèles sont faux.
#   python3 tests/emprunt.py [dossiers à charger]
# Application développée par Matthieu Lamotte.
import http.client, http.server, json, os, re, socket, struct, subprocess, sys, tempfile, threading, time
P = [a for a in sys.argv[1:] if a and not a.startswith("--")] or ["/usr/lib/xiii"]; PRETEUR = "--preteur" in sys.argv
M = tempfile.mkdtemp(prefix="emprunt-"); os.environ.update(HOME=M, USERPROFILE=M, XDG_CONFIG_HOME=M + "/.config", XDG_DATA_HOME=M + "/.local/share")
sys.path[:0] = P; sys.stdout.reconfigure(encoding="utf-8")
from xiii import gustave as G, cerveau as C, emprunt as EM, boitier as B, distance as D, accords as A, certificat, page_locale as PL
recu = []; plan = []

class Moteur(http.server.BaseHTTPRequestHandler):
    """Faux llama-server : dit qui il est ; « plan » règle la suite des réponses."""
    def log_message(self, *a): pass
    def do_GET(self): b = b'{"status":"ok"}'; self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        c = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); recu.append(dict(c, cle=self.headers.get("Authorization"))); r = plan.pop(0) if plan else "Réponse de %s." % ("la tour" if PRETEUR else "ce PC")
        self.close_connection = True; self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        def dire_(d): self.wfile.write(b"data: " + json.dumps({"choices": [{"delta": d}]}).encode() + b"\n\n"); self.wfile.flush()
        try:
            if isinstance(r, dict): dire_({"tool_calls": [{"index": 0, "id": "a1", "function": {"name": r["outil"], "arguments": json.dumps(r["args"])}}]})
            elif r == "LENT":
                for i in range(200): dire_({"content": "mot%d " % i}); time.sleep(.05)
            elif r == "COUPE": dire_({"content": "Le début seulement"}); return
            else: [dire_({"content": x}) for x in re.findall(r"\S+\s*", r)]
            self.wfile.write(b"data: [DONE]\n\n")
        except OSError: recu.append({"parti": True})

s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Moteur); s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start()
G.PORT = s.server_port; G.API = "http://127.0.0.1:%d/v1" % G.PORT; G.pret = lambda *a: pret[0]; pret = [True]
os.makedirs(G.DOSSIER, exist_ok=True); G.reprendre = lambda *a, **k: False; G.notifier = lambda *a, **k: None

if PRETEUR:                                                          # la tour : une ligne JSON reçue, une ligne rendue
    G.ecrire_etat(actif="standard", ctx=32768); porte = B.ouvrir(0, "127.0.0.1"); print(json.dumps({"port": porte.server_port, "empreinte": B.empreinte()}), flush=True)
    for l in sys.stdin:
        o = json.loads(l); r = None
        if o["f"] == "code": r = B.nouveau_code()
        elif o["f"] == "recu": r = list(recu); recu.clear()
        elif o["f"] == "plan": plan[:] = o["v"]
        elif o["f"] == "regler": G.regler(**o["v"])
        elif o["f"] == "etat": G.ecrire_etat(**o["v"])
        elif o["f"] == "arret": A.arreter_tout() if o["v"] else A.reprendre()
        elif o["f"] == "voisins": r = [dict(x, jeton="") for x in B.voisins()]
        elif o["f"] == "retirer": [D.retirer(x["id"]) for x in B.voisins()]
        elif o["f"] == "fermer": porte.shutdown(); porte.server_close()
        elif o["f"] == "journal": r = open(A.JOURNAL, encoding="utf-8").read() if hasattr(A, "JOURNAL") and os.path.exists(A.JOURNAL) else "".join(open(os.path.join(d, f), encoding="utf-8", errors="replace").read() for d, _s, F in os.walk(G.DOSSIER) for f in F if f.endswith((".json", ".jsonl", ".txt", ".log")))
        print(json.dumps(r), flush=True)
    sys.exit()

rates = []
def dire(ok, t): print(("OK        " if ok else "ÉCHEC     ") + "GUSTAVE emprunte : " + t, flush=True); ok or rates.append(t)
tour = subprocess.Popen([sys.executable, "-X", "utf8", os.path.abspath(__file__), *P, "--preteur"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8"); T = json.loads(tour.stdout.readline())
def la(f, v=None): tour.stdin.write(json.dumps({"f": f, "v": v}) + "\n"); tour.stdin.flush(); return json.loads(tour.stdout.readline())
class Ecran:
    def __init__(self): self.dit = []; self.fait = []
    def flux(self, t): pass
    def reponse(self, t): self.dit.append(t)
    def outil(self, t): self.fait.append(t)
    def etat(self, t): self.dit.append("[%s]" % t)
    def autoriser(self, t): self.fait.append("ACCORD " + t); return True
    def resultat(self, *a): pass
G.ecrire_etat(actif="mini", ctx=8192); EM.chercher = (lambda vrai: lambda *a: [])(EM.chercher)
def refus(*a):
    try: EM.lier(*a); return ""
    except ValueError as e: return str(e)

dire([EM.rang(k) for k in ("essai", "micro", "mini", "leger", "standard", "puissant")] == [0, 0, 1, 2, 3, 4] and EM.cle_du_rang(3) == "standard" and EM.cle_du_rang(99) == "puissant", "les rangs ne bougent pas quand un tout petit modèle s'ajoute")
# --- certificat fait sans openssl
c, k = certificat.fabriquer(); open(M + "/c", "w").write(c); open(M + "/k", "w").write(k); import ssl; ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(M + "/c", M + "/k"); dire(True, "certificat fabriqué sans openssl, accepté pour servir")

# --- relier
dire("huit" in refus("127.0.0.1", "ABC", T["port"]) and "adresse" in refus("a b;c", "ABCD2345", T["port"]) and "ne répond pas" in refus("127.0.0.1", "ABCD2345", 1), "code court, adresse fausse, PC éteint : une phrase claire")
dire("pas bon" in refus("127.0.0.1", "ABCD2345", T["port"]), "sans code affiché : refusé")
code = la("code"); dire("pas bon" in refus("127.0.0.1", "ZZZZZZZZ", T["port"]) and EM.voisins() == [], "mauvais code : rien n'est gardé")
nom = EM.lier("127.0.0.1", code[:4].lower() + " " + code[4:], T["port"]); V = la("voisins")
dire(nom == socket.gethostname() and len(V) == 1 and V[0]["genre"] == "voisin" and EM.voisins()[0]["empreinte"] == T["empreinte"], "bon code : relié, l'empreinte du PC est retenue")
if os.name != "nt": dire(os.stat(EM._f()).st_mode & 0o77 == 0, "le jeton n'est lisible que par ce compte")

# --- emprunter
o = EM.prendre(); dire(o and o["rang"] == 3 and o["ctx"] == 32768, "le PC le plus capable est choisi, avec sa mémoire de conversation")
E = Ecran(); d = C.Dialogue(E); la("recu"); recu.clear(); d.demander("explique-moi la différence entre un contre-jour et une lumière latérale"); r = la("recu")
dire(E.dit == ["Réponse de la tour."] and not recu, "la question est traitée là-bas, pas ici")
dire(any("Réfléchit avec" in x for x in E.fait) and r[-1]["cle"] and r[-1]["model"] == "gustave" and r[-1]["chat_template_kwargs"] == {"enable_thinking": False} and len(r[-1]["tools"]) > 10, "le nom du PC s'affiche ; outils décrits, réglages du modèle choisis là-bas")
E.fait.clear(); f = os.path.join(M, "Documents", "note.txt"); os.makedirs(os.path.dirname(f)); open(f, "w", encoding="utf-8").write("Le tournage est à Lyon."); la("plan", [{"outil": "lire_fichier", "args": {"fichier": f}}, "C'est à Lyon."])
d.demander("lis %s et dis-moi où est le tournage" % f); r = la("recu"); dire(E.dit[-1] == "C'est à Lyon." and "Lyon" in r[-1]["messages"][-1]["content"] and r[-1]["messages"][-1]["role"] == "tool" and not any("Réfléchit" in x for x in E.fait), "l'outil s'exécute ici, sur nos fichiers ; seul son résultat part")
dire("tournage" not in la("journal") and "contre-jour" not in la("journal"), "rien de la conversation n'est gardé là-bas")
la("etat", {"actif": "leger"}); EM.relever(); d = C.Dialogue(E); recu.clear(); d.demander("raconte-moi une histoire courte de marin"); r = la("recu"); print(end="" if r and not recu else "  %s\n" % ((E.fait[-3:], E.dit[-1:], d.petit(), len(r), len(recu), d.prete, EM.liste(), EM._ecartes, time.time(), G.lire_etat()),)); dire(d.petit() and r and not recu, "modèle prêté petit : les guides restent en place et réfléchissent là-bas"); la("etat", {"actif": "standard"}); EM.relever()

# --- ce qui n'est pas permis
x = EM.voisins()[0]
def post(chemin, c, jeton=x["jeton"]):
    h, _v = EM._maison(x, 5); h.request("POST", chemin, json.dumps(c).encode(), {"Authorization": "Bearer " + jeton, "Content-Type": "application/json"}); r = h.getresponse(); s = r.status; r.read(); h.close(); return s
Q = {"messages": [{"role": "user", "content": "a"}]}
dire([post("/modele", Q, "faux"), post("/demander", {"texte": "lis mes messages"}), post("/ecouter", {})] == [401, 401, 401], "sans jeton, rien ; avec, le modèle seulement, jamais GUSTAVE ni ses fichiers")
dire([post("/modele", {}), post("/modele", {"messages": [{"role": "x", "content": "a"}]}), post("/modele", {"messages": [{"role": "user", "content": [{"type": "image_url"}]}]}), post("/modele", {"messages": [{"role": "user", "content": "a" * EM.TAILLE}]})] == [400] * 4, "demande mal formée, image ou trop longue : refusée")
la("recu"); post("/modele", dict(Q, id_slot=0, grammar="x", model="/etc/passwd", temperature=9)); r = la("recu")[-1]; dire(not {"id_slot", "grammar"} & set(r) and r["model"] == "gustave" and r["temperature"] != 9, "les options du moteur ne se règlent pas de l'extérieur")
mauvais = dict(x, empreinte="0" * 64)
try: EM._maison(mauvais, 3); dire(False, "un autre certificat est refusé")
except OSError: dire(True, "un autre certificat est refusé avant d'envoyer quoi que ce soit")

# --- quand ça se passe mal
def essai(t, q="explique-moi ce qu'est un gel de couleur en éclairage"):
    EM._ecartes.clear(); EM.relever(); E = Ecran(); d = C.Dialogue(E); recu.clear(); d.demander(q); return E, d
la("plan", ["COUPE"]); E, d = essai("x"); dire(E.dit == ["Réponse de ce PC."] and any("je continue sur ce PC" in x for x in E.fait) and EM.prendre() is None, "coupé en pleine réponse : refaite ici, et l'autre PC est laissé de côté un moment")
pret[0] = False; la("plan", ["COUPE"])
try: essai("x"); dire(False, "aucun modèle : dit")
except RuntimeError as e: dire("n'est pas prêt" in str(e), "les deux modèles indisponibles : une phrase claire")
EM._ecartes.clear(); dire(EM.capable(), "notre modèle se charge encore : on peut déjà demander, grâce à l'autre"); pret[0] = True
la("plan", ["LENT"]); EM._ecartes.clear(); E = Ecran(); d = C.Dialogue(E); la("recu"); f = threading.Thread(target=d.demander, args=("explique-moi longuement le son au cinéma",)); f.start(); time.sleep(1); t = time.time(); d.arret.arreter(); f.join(5); time.sleep(.6)
dire(not f.is_alive() and time.time() - t < 3 and E.dit == ["[Arrêté]"] and any(x.get("parti") for x in la("recu")), "Arrêter coupe aussi le calcul de l'autre PC")
la("plan", ["LENT"]); f = threading.Thread(target=post, args=("/modele", Q)); f.start(); time.sleep(.5); s = post("/modele", Q); dire(s == 429, "une seule demande prêtée à la fois"); la("retirer"); dire(post("/modele", Q) == 401, "retiré là-bas : le jeton ne vaut plus rien"); f.join(15)
EM.relever(); dire(EM.liste()[0].get("refuse") and EM.prendre() is None, "ce PC s'en aperçoit et n'insiste pas")
EM.lier("127.0.0.1", la("code"), T["port"]); dire(len(EM.voisins()) == 1 and EM.prendre(), "relié de nouveau : pas de doublon")
def sans(f, v, w): la(f, v); EM._ecartes.clear(); EM.relever(); r = EM.prendre(); la(f, w); return r is None
dire(sans("arret", True, False), "« Tout arrêter » là-bas : plus de prêt"); dire(sans("regler", {"preter": False}, {"preter": True}), "le prêt se coupe là-bas"); dire(sans("etat", {"actif": "mini"}, {"actif": "standard"}), "un modèle qui n'est pas plus capable n'est pas emprunté")
EM.relever(); G.regler(emprunter=False); dire(EM.prendre() is None, "l'emprunt se coupe ici"); G.regler(emprunter=True); G.ecrire_etat(actif="puissant"); dire(EM.prendre() is None, "le plus puissant réfléchit seul"); G.ecrire_etat(actif="mini")
z = EM.time.time; EM.time = type("T", (), dict(vars(time), time=lambda: z() + 200)); dire(EM.prendre() is None, "un état trop vieux n'est pas cru"); EM.time = time

# --- la page de ce PC
p = PL.ouvrir(0); h = http.client.HTTPConnection("127.0.0.1", p.server_port, timeout=10); o_ = "http://127.0.0.1:%d" % p.server_port; bis = {"Cookie": PL.BISCUIT + "=" + PL._secret()}
def page(m, u, c=None, e=bis): h.request(m, u, None if c is None else json.dumps(c), dict(e, **({"Origin": o_, "Content-Type": "application/json"} if c is not None else {}))); r = h.getresponse(); return r.status, json.loads(r.read())
s, r = page("GET", "/api/voisins?frais"); dire(s == 200 and r["choisi"] == EM.voisins()[0]["id"] and "jeton" not in json.dumps(r) and page("GET", "/api/voisins", e={})[0] == 401, "réglages : le PC utilisé est montré, jamais son jeton ; sans la session, rien")
r = page("GET", "/api/etat")[1]; dire(r["pret"] and "sur " + socket.gethostname() in r["modele"], "en haut de la page : quel modèle, sur quel PC")
s, r = page("POST", "/api/voisins", {"faire": "code"}); dire(s == 200 and re.fullmatch(r"\w{4} \w{4}", r["code"]) and page("POST", "/api/voisins", {"faire": "regler", "quoi": "palier", "valeur": 1})[0] == 400, "code affiché ; aucun autre réglage ne passe par là")
import inspect; dire("/api/voisins" not in inspect.getsource(D), "rien de tout cela depuis un téléphone")

# --- se trouver sur le réseau
t = EM.SERVICE.split("."); e = lambda *L: b"".join(bytes([len(x.encode())]) + x.encode() for x in L) + b"\0"; rr = lambda n, g, d: n + struct.pack("!2HIH", g, 1, 120, len(d)) + d
b = struct.pack("!6H", 0, 0x8400, 0, 3, 0, 0) + rr(e(*t), 12, e("GUSTAVE de TOUR", *t)) + rr(e("GUSTAVE de TOUR", *t), 33, struct.pack("!3H", 0, 0, 8017) + e("tour", "local")) + rr(e("GUSTAVE de TOUR", *t), 16, b"\x13id=0123456789abcdef")
dire(EM._lire_mdns(b)[2] == [{"nom": "TOUR", "port": 8017, "id": "0123456789abcdef"}] and EM._lire_mdns(EM._question())[:2] == (0, [EM.SERVICE]), "annonce et question du réseau lues")
la("fermer"); EM._ecartes.clear(); E = Ecran(); d = C.Dialogue(E); recu.clear(); d.demander("explique-moi ce qu'est un gobo"); dire(E.dit == ["Réponse de ce PC."], "PC éteint entre-temps : réponse d'ici, sans erreur")
EM.relever(); t = time.time(); EM.prendre(); dire(time.time() - t < .1 and not EM.liste()[0]["allume"], "ensuite, une question n'attend pas un PC éteint")
tour.stdin.close(); print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); os._exit(bool(rates))
