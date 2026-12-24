# OS XIII — essais de l'accès à distance de GUSTAVE : liaison privée (GD2, faux Tailscale) et GUSTAVE Web (GD3, faux modèle).
#   python3 tests/distance.py [dossier du paquet xiii] [--garder]      --garder : laisse la page ouverte pour la regarder
# Application développée par Matthieu Lamotte.
import os, sys, json, time, stat, tempfile, threading, http.client, http.server
A = [a for a in sys.argv[1:] if a != "--garder"]
M = tempfile.mkdtemp(prefix="distance-"); os.environ["HOME"] = M; os.makedirs(M + "/bin"); os.environ["PATH"] = M + "/bin:" + os.environ["PATH"]
P = A[0] if A else "/usr/lib/xiii"; sys.path.insert(0, P)
from xiii import gustave as G, cerveau as C, liaison as LI, distance as D
rates = []
def dire(ok, t): print(("OK        " if ok else "ÉCHEC     ") + "GUSTAVE à distance : " + t, flush=True); ok or rates.append(t)

# --- faux Tailscale : un état dans un fichier, les mêmes réponses que le vrai
ETAT = M + "/ts.json"
def ts(**k): d = json.load(open(ETAT)) if os.path.exists(ETAT) else {}; d.update(k); json.dump(d, open(ETAT, "w")); return d
def script(n, t): open(M + "/bin/" + n, "w").write(t); os.chmod(M + "/bin/" + n, 0o755)
ts(etat="NeedsLogin", permis=False, https=False, serve={}, appels=[])
dire(LI.etape() == ("absent", ""), "sans Tailscale : la page propose de l'installer")
FAUX = '''#!%s
import json, sys, time
F = %r; d = json.load(open(F)); a = sys.argv[1:]; d["appels"].append(a); json.dump(d, open(F, "w"))
def ecrire(): json.dump(d, open(F, "w"))
if a[0] == "status": print(json.dumps({"BackendState": d["etat"], "AuthURL": "", "Self": {"DNSName": "t420.tail1234.ts.net."}}))
elif a[0] in ("up", "serve") and a[1:2] != ["status"] and not d["permis"]: print("Access denied: prefs write access denied", file=sys.stderr); sys.exit(1)
elif a[0] == "up":
    if d["etat"] == "NeedsLogin": print("To authenticate, visit:\\n\\n\\thttps://login.tailscale.com/a/abc123\\n", file=sys.stderr); sys.exit(1)
    d["etat"] = "Running"; ecrire()
elif a[:2] == ["serve", "status"]: print(json.dumps(d["serve"]))
elif a[0] == "serve" and a[-1] == "off": d["serve"] = {"TCP": {k: v for k, v in d["serve"].get("TCP", {}).items() if "--https=" + k not in a}, "Web": {k: v for k, v in d["serve"].get("Web", {}).items() if "--https=" + k.split(":")[1] not in a}}; ecrire()
elif a[0] == "serve":
    if not d["https"]: print("Serve is not enabled on your tailnet.\\nTo enable, visit:\\n\\n\\thttps://login.tailscale.com/f/serve?node=n1\\n", flush=True); time.sleep(60)
    p = next(x for x in a if x.startswith("--https=")).split("=")[1]; d["serve"].setdefault("TCP", {})[p] = {"HTTPS": True}; d["serve"].setdefault("Web", {})["t420.tail1234.ts.net:" + p] = {"Handlers": {"/": {"Proxy": a[-1]}}}; ecrire()
''' % (sys.executable, ETAT)
script("tailscale", FAUX); demandes = []; _ts = LI._ts; LI._ts = lambda *a, delai=15: _ts(*a, delai=min(delai, 3))
def admin(c): demandes.append(c); ts(permis=True); return True, ""
r = LI.activer(admin); dire(r == ("compte", "https://login.tailscale.com/a/abc123") and demandes == [["/usr/local/sbin/xiii-liaison"]], "première activation : un seul mot de passe, puis la page de connexion")
ts(etat="Running"); r = LI.activer(admin); dire(r == ("https", "https://login.tailscale.com/f/serve?node=n1") and not G.reglage().get("distance"), "HTTPS pas encore accepté : le lien est rendu, rien n'est annoncé comme prêt")
ts(https=True); r = LI.activer(admin); dire(r == ("pret", "https://t420.tail1234.ts.net") == LI.etape() and G.reglage()["distance"] and len(demandes) == 1, "ensuite tout est prêt, sans redemander le mot de passe")
LI.couper(); dire(LI.etape()[0] == "https" and not ts()["serve"]["Web"] and ts()["etat"] == "Running", "couper : la page n'est plus joignable, Tailscale reste allumé")
ts(serve={"TCP": {"443": {"HTTPS": True}}, "Web": {"t420.tail1234.ts.net:443": {"Handlers": {"/": {"Proxy": "http://127.0.0.1:3000"}}}}}); r = LI.activer(admin)
dire(r[1] == "https://t420.tail1234.ts.net:8443" and "t420.tail1234.ts.net:443" in ts()["serve"]["Web"], "port déjà pris par une autre page : on n'y touche pas"); LI.couper()
dire("t420.tail1234.ts.net:443" in ts()["serve"]["Web"] and not any("funnel" in a for a in ts()["appels"]), "couper ne retire que notre page, et rien n'est jamais montré à tout Internet")
try: ts(permis=False); LI.activer(lambda c: (False, "")); x = ""
except RuntimeError as e: x = str(e)
dire("annulée" in x, "mot de passe refusé : dit clairement"); ts(permis=True)

# --- faux modèle
prevu, recu = [], []
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        recu.append(json.loads(self.rfile.read(int(self.headers["Content-Length"])))); m = prevu.pop(0) if prevu else "Voici **la réponse**, avec un lien : https://exemple.fr\n\n- un\n- deux"
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        def ev(d): self.wfile.write(b"data: " + json.dumps({"choices": [{"delta": d}]}).encode() + b"\n\n"); self.wfile.flush()
        try:
            for mot in (m if isinstance(m, str) else "").split(" "): ev({"content": mot + " "}); time.sleep(.25 if "LENT" in m else 0)
            if isinstance(m, tuple): ev({"tool_calls": [{"index": 0, "id": "a1", "function": {"name": m[0], "arguments": json.dumps(m[1])}}]})
            self.wfile.write(b"data: [DONE]\n\n")
        except OSError: recu.append("coupé")
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
G.ecrire_etat(actif="standard", etape="pret"); C.moteur = lambda usage="chat": ("http://127.0.0.1:%d/v1" % srv.server_port, "gustave", ""); G.pret = lambda: True; dits = []; G.notifier = lambda *a: dits.append(a)
C.Dialogue.__init__.__defaults__ = (C.moteur,) + C.Dialogue.__init__.__defaults__[1:]
D.PAGES = os.path.join(P, "../../share/xiii/gustave-web"); s = D.ouvrir(0); PORT = s.server_address[1]; HOTE = "t420.tail1234.ts.net"
def aller(m, u, d=None, b=None, hote=HOTE, origine="https://" + HOTE, brut=None):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=20); h = {"Host": hote}
    if origine: h["Origin"] = origine
    if b: h["Cookie"] = "autre=1; %s=%s" % (D.BISCUIT, b)
    if d is not None: h["Content-Type"] = "application/json"
    c.request(m, u, brut if brut is not None else json.dumps(d) if d is not None else None, h); r = c.getresponse(); t = r.read()
    try: j = json.loads(t)
    except ValueError: j = t
    return r.status, j, r.headers

# --- entrée
x = [aller("GET", u)[0] for u in ("/api/etat", "/api/conversations", "/api/conversation?id=a", "/api/suivre?id=a", "/api/image?id=a&n=0")] + [aller("POST", u, {})[0] for u in ("/api/demander", "/api/accord", "/api/arreter", "/api/quitter")] + [aller("POST", "/api/fichier?nom=x", brut=b"abc")[0]]
dire(set(x) == {401}, "appareil inconnu : tout est fermé sauf la page"); r = aller("GET", "/"); dire(r[0] == 200 and b"GUSTAVE" in r[1] and "default-src 'self'" in r[2]["Content-Security-Policy"], "la page s'ouvre, sans rien charger d'ailleurs")
dire([aller("GET", "/", hote="piege.example")[0], aller("POST", "/api/associer", {}, origine="https://piege.example")[0], aller("POST", "/api/associer", {}, origine=None)[0], aller("GET", "/../../etc/passwd")[0]] == [403, 403, 403, 401], "nom piégé, page d'un autre site et chemin détourné refusés")
dire(aller("POST", "/api/associer", {"code": "", "nom": "x"})[0] == 403, "aucun code affiché : personne n'entre")
k = D.nouveau_code(); r = aller("POST", "/api/associer", {"code": k[:4].lower() + " " + k[4:], "nom": "Téléphone <b>de</b> Matthieu"}); bi = r[2]["Set-Cookie"]; J = bi.split("=", 1)[1].split(";")[0]
dire(r[0] == 200 and all(x in bi for x in ("HttpOnly", "Secure", "SameSite=Strict")) and "<" not in D.appareils()[0]["nom"] and dits, "code recopié : appareil associé, et le PC le signale")
dire(aller("POST", "/api/associer", {"code": k, "nom": "x"})[0] == 403 and J not in open(D._f_appareils()).read() and stat.S_IMODE(os.stat(D._f_appareils()).st_mode) == 0o600, "un code ne sert qu'une fois, le jeton n'est pas gardé en clair")
k = D.nouveau_code(); time_, D.time.sleep = D.time.sleep, lambda s: None; [aller("POST", "/api/associer", {"code": "AAAAAAAA"}) for _ in range(D.ESSAIS)]; D.time.sleep = time_; dire(aller("POST", "/api/associer", {"code": k})[0] == 403, "dix mauvais codes : le bon ne marche plus non plus")
k = D.nouveau_code(); d = json.load(open(D._f_code())); d["fin"] = 0; json.dump(d, open(D._f_code(), "w")); dire(aller("POST", "/api/associer", {"code": k})[0] == 403, "code périmé refusé")

# --- conversation
def suivre(i, depuis=0): return [json.loads(l[6:]) for l in aller("GET", "/api/suivre?id=%s&depuis=%d" % (i, depuis), b=J)[1].decode().split("\n") if l.startswith("data: ")]
r = aller("GET", "/api/etat", b=J)[1]; dire(r["pret"] and r["pc"] and r["modele"], "le PC, son état et son modèle s'affichent")
prevu.append("LENT Voici **la réponse**"); i = aller("POST", "/api/demander", {"texte": "Explique le contre-jour"}, b=J)[1]["id"]; E = suivre(i); T = [e["t"] for e in E]
dire(T[0] == "moi" and T[-1] == "fin" and "flux" in T and E[-2]["texte"].startswith("LENT Voici **la réponse**"), "question posée, réponse suivie au fil de l'eau")
f = json.load(open(C.HISTO + "/%s.json" % i)); dire(f["titre"] == "Explique le contre-jour" and [x["id"] for x in aller("GET", "/api/conversations", b=J)[1]["liste"]] == [i], "même historique que la fenêtre du PC")
f["messages"] += [{"role": "user", "content": "suite dite au PC"}, {"role": "assistant", "content": "bien reçu"}]; time.sleep(.01); json.dump(f, open(C.HISTO + "/%s.json" % i, "w")); r = aller("GET", "/api/conversation?id=" + i, b=J)[1]
dire(r["messages"][-1] == {"t": "reponse", "texte": "bien reçu"} and not any("Tu es GUSTAVE" in str(m) for m in r["messages"]), "ce qui a continué sur le PC se retrouve sur le téléphone")
prevu.append("LENT " + "mot " * 12); aller("POST", "/api/demander", {"id": i, "texte": "Explique la balance des blancs"}, b=J); time.sleep(.6); c = aller("GET", "/api/conversation?id=" + i, b=J)[1]; E = suivre(i)
dire(c["occupe"] and c["messages"][-1]["texte"] == "bien reçu" and [e["t"] for e in E if e["t"] != "flux"] == ["moi", "reponse", "fin"], "page rouverte en pleine réponse : ni trou, ni doublon")
dire([e["t"] for e in suivre(i, 1)] == ["reponse", "fin"] and suivre(i, 99) == [], "liaison coupée : on reprend au numéro suivant")
prevu.append("LENT " + "mot " * 60); aller("POST", "/api/demander", {"id": i, "texte": "Explique le son direct"}, b=J); time.sleep(.5); z = aller("POST", "/api/demander", {"id": i, "texte": "encore"}, b=J)[0]; aller("POST", "/api/arreter", {"id": i}, b=J); t = time.time(); E = suivre(i)
dire(z == 409 and E[-1]["t"] == "fin" and time.time() - t < 3, "bouton Arrêter ; une seule réponse à la fois dans une conversation")

# --- accords
os.makedirs(M + "/Documents"); q = M + "/Documents/note.txt"
def accord(ok):
    prevu[:] = [("ecrire_fichier", {"fichier": q, "contenu": "bonjour"}), "C'est fait."]; n = aller("POST", "/api/demander", {"texte": "Écris bonjour dans Documents/note.txt"}, b=J)[1]["id"]; F = D._fils[n]; t = time.time()
    while not F.accords and time.time() < t + 5: time.sleep(.05)
    a = next((e for e in F.E if e["t"] == "accord"), None); vu = os.path.exists(q); r = aller("POST", "/api/accord", {"id": n, "n": a["n"], "ok": ok}, b=J)[0]; return a, vu, r, suivre(n), aller("POST", "/api/accord", {"id": n, "n": a["n"], "ok": True}, b=J)[0]
a, vu, r, E, z = accord("oui"); dire(a and not vu and not os.path.exists(q) and any(e["t"] == "choix" and not e["ok"] for e in E), "accord : rien ne se fait avant la réponse, et seul un vrai « oui » compte")
a, vu, r, E, z = accord(True); dire(os.path.exists(q) and r == 200 and z == 404, "accord donné sur le téléphone : l'action se fait, une fois")

# --- fichiers et images
r = [aller("POST", "/api/fichier?nom=" + n, b=J, brut=b"contenu")[1] for n in ("devis.txt", "devis.txt", "..%2F..%2F.bashrc")]
dire([os.path.basename(x["chemin"]) for x in r] == ["devis.txt", "devis (2).txt", "bashrc"] and all(os.path.dirname(x["chemin"]).endswith("/GUSTAVE") for x in r) and open(os.path.expanduser(r[0]["chemin"])).read() == "contenu", "fichier joint : rangé dans Téléchargements/GUSTAVE, jamais ailleurs, jamais par-dessus un autre")
dire(aller("POST", "/api/fichier?nom=x", b=J, brut=b"")[0] == 413, "fichier vide refusé"); n = aller("POST", "/api/demander", {"texte": "Résume ce document", "fichiers": [r[0]["chemin"]]}, b=J)[1]["id"]; suivre(n)
dire("Fichier joint : " + r[0]["chemin"] in json.dumps(recu[-1], ensure_ascii=False), "GUSTAVE sait où est le fichier joint")
from xiii import majordome as MJ
G.ecrire_etat(actif="mini"); os.makedirs(M + "/Documents", exist_ok=True); MJ.Majordome.modele = lambda self, *a, **k: "Résumé du document."; rep = []
class Ec:
    def __getattr__(self, n): return lambda *a: rep.append((n,) + a) or True
def petit(q, nom="plan de feu.txt"):
    p = M + "/Téléchargements/GUSTAVE/" + nom; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write("Devis caméra : 1200 euros."); rep.clear(); C.Dialogue(Ec()).demander(q + "\nFichier joint : ~/Téléchargements/GUSTAVE/" + nom); return p, str(rep)
x = [petit(q)[1] for q in ("Résume ce document", "Que dit ce fichier ?")]; p, y = petit("Déplace-le dans Documents")
dire(all("lire_fichier" in t for t in x) and os.path.exists(M + "/Documents/plan de feu.txt") and not os.path.exists(p) and "Bien reçu" in petit("Voici un fichier.")[1], "petit modèle : « ce document » et « le » désignent le fichier joint"); G.ecrire_etat(actif="standard")
im = M + "/dessin.png"; open(im, "wb").write(b"\x89PNG faux"); json.dump({"titre": "x", "messages": [{"role": "user", "content": "dessine"}, {"role": "tool", "tool_call_id": "", "content": "Image créée : " + im}, {"role": "tool", "tool_call_id": "", "content": "Lu : /etc/passwd"}]}, open(C.HISTO + "/images.json", "w"))
dire([aller("GET", "/api/image?id=images&n=%s" % n, b=J)[0] for n in ("1", "0", "2", "9", "-1", "x")] == [200, 404, 404, 404, 404, 404] and aller("GET", "/api/image?id=../../x&n=1", b=J)[0] == 404, "seules les images de GUSTAVE sont montrées")
R = [aller("POST", "/api/demander", x, b=J)[0] for x in ({}, {"texte": 3}, {"texte": " "}, {"texte": "a", "fichiers": "x"}, {"texte": "a", "id": "../x"}, {"texte": "a", "id": "inconnue"}, [1])] + [aller("POST", "/api/demander", {"texte": "a" * (D.TEXTE + 1)}, b=J)[0]]
dire(R == [400, 400, 400, 400, 400, 404, 400, 400], "demandes mal formées refusées")
G.pret = lambda: False; dire(aller("POST", "/api/demander", {"texte": "a"}, b=J)[0] == 503, "modèle pas prêt : dit clairement"); G.pret = lambda: True

# --- retrait, interrupteur
k = D.nouveau_code(); J2 = aller("POST", "/api/associer", {"code": k, "nom": "PC"})[2]["Set-Cookie"].split("=", 1)[1].split(";")[0]; D.retirer(D.appareils()[0]["id"])
dire(aller("GET", "/api/etat", b=J)[0] == 401 and aller("GET", "/api/etat", b=J2)[0] == 200 and aller("POST", "/api/quitter", {}, b=J2)[0] == 200 and aller("GET", "/api/etat", b=J2)[0] == 401, "appareil retiré du PC, ou par lui-même : plus rien ne passe")
import socket
with socket.socket() as z: z.bind(("127.0.0.1", 0)); LI.PORT = z.getsockname()[1]
def ouverte():
    try: socket.create_connection(("127.0.0.1", LI.PORT), 1).close(); return True
    except OSError: return False
D.time = type("T", (), {**{k: staticmethod(getattr(time, k)) for k in ("time",)}, "sleep": staticmethod(lambda s: time.sleep(min(s, .1)))}); G.regler(distance=False); D.veiller(); time.sleep(.4); a = ouverte(); G.regler(distance=True); time.sleep(.5); b = ouverte(); G.regler(distance=False); time.sleep(.9)
dire((a, b, ouverte()) == (False, True, False), "la porte n'existe que si l'accès à distance est activé"); dire(s.server_address[0] == "127.0.0.1", "invisible depuis le réseau")
if "--garder" in sys.argv: print("PAGE", PORT, D.nouveau_code(), flush=True); D.time = time; time.sleep(600)
sys.exit(bool(rates))
