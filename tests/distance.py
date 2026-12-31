# OS XIII — essais de l'accès à distance de GUSTAVE : liaison privée (GD2, faux Tailscale), GUSTAVE Web (GD3, faux modèle), accords, notifications et
# autorisation d'absence (GD5, faux service de notification), code d'ouverture, empreinte et « Tout arrêter » (GD10).
#   python3 tests/distance.py [dossier du paquet xiii] [--garder]      --garder : laisse la page ouverte pour la regarder
# Application développée par Matthieu Lamotte.
import os, sys, json, time, stat, tempfile, threading, http.client, http.server
A = [a for a in sys.argv[1:] if a != "--garder"]
M = tempfile.mkdtemp(prefix="distance-"); os.environ["HOME"] = M; os.makedirs(M + "/bin"); os.environ["PATH"] = M + "/bin:" + os.environ["PATH"]
P = A[0] if A else "/usr/lib/xiii"; sys.path.insert(0, P)
from xiii import gustave as G, cerveau as C, liaison as LI, distance as D, accords as AC, pousser as PU, registre as RG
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
G.lent = lambda *a: False; G.ecrire_etat(actif="standard", etape="pret"); C.moteur = lambda usage="chat": ("http://127.0.0.1:%d/v1" % srv.server_port, "gustave", ""); G.pret = lambda: True; dits = []; G.notifier = lambda *a: dits.append(a)
C.Dialogue.__init__.__defaults__ = (C.moteur,) + C.Dialogue.__init__.__defaults__[1:]
D.PAGES = os.path.join(P, "../../share/xiii/gustave-web"); s = D.ouvrir(0); PORT = s.server_address[1]; HOTE = "t420.tail1234.ts.net"
OUV = "482913"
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
x = [aller("GET", u)[0] for u in ("/api/etat", "/api/conversations", "/api/conversation?id=a", "/api/suivre?id=a", "/api/image?id=a&n=0")] + [aller("POST", u, {})[0] for u in ("/api/demander", "/api/accord", "/api/arreter", "/api/quitter", "/api/arret", "/api/absence", "/api/push", "/api/cle", "/api/ouvrir", "/api/defi", "/api/code")] + [aller("POST", "/api/fichier?nom=x", brut=b"abc")[0]]
dire(set(x) == {401}, "appareil inconnu : tout est fermé sauf la page"); r = aller("GET", "/"); dire(r[0] == 200 and b"GUSTAVE" in r[1] and "default-src 'self'" in r[2]["Content-Security-Policy"], "la page s'ouvre, sans rien charger d'ailleurs")
dire([aller("GET", "/", hote="piege.example")[0], aller("POST", "/api/associer", {}, origine="https://piege.example")[0], aller("POST", "/api/associer", {}, origine=None)[0], aller("GET", "/../../etc/passwd")[0]] == [403, 403, 403, 401], "nom piégé, page d'un autre site et chemin détourné refusés")
dire(aller("POST", "/api/associer", {"code": "", "nom": "x", "ouverture": OUV})[0] == 403, "aucun code affiché : personne n'entre")
k = D.nouveau_code(); r = aller("POST", "/api/associer", {"code": k[:4].lower() + " " + k[4:], "nom": "Téléphone <b>de</b> Matthieu", "ouverture": OUV}); bi = r[2]["Set-Cookie"]; J = bi.split("=", 1)[1].split(";")[0]
dire(r[0] == 200 and all(x in bi for x in ("HttpOnly", "Secure", "SameSite=Strict")) and "<" not in D.appareils()[0]["nom"] and dits, "code recopié : appareil associé, et le PC le signale")
dire(aller("POST", "/api/associer", {"code": k, "nom": "x", "ouverture": OUV})[0] == 403 and J not in open(D._f_appareils()).read() and stat.S_IMODE(os.stat(D._f_appareils()).st_mode) == 0o600, "un code ne sert qu'une fois, le jeton n'est pas gardé en clair")
k = D.nouveau_code(); time_, D.time.sleep = D.time.sleep, lambda s: None; [aller("POST", "/api/associer", {"code": "AAAAAAAA", "ouverture": OUV}) for _ in range(D.ESSAIS)]; D.time.sleep = time_; dire(aller("POST", "/api/associer", {"code": k, "ouverture": OUV})[0] == 403, "dix mauvais codes : le bon ne marche plus non plus")
k = D.nouveau_code(); d = json.load(open(D._f_code())); d["fin"] = 0; json.dump(d, open(D._f_code(), "w")); dire(aller("POST", "/api/associer", {"code": k, "ouverture": OUV})[0] == 403, "code périmé refusé")

# --- conversation
def suivre(i, depuis=0): return [json.loads(l[6:]) for l in aller("GET", "/api/suivre?id=%s&depuis=%d" % (i, depuis), b=J)[1].decode().split("\n") if l.startswith("data: ")]
r = aller("GET", "/api/etat", b=J)[1]; dire(r["pret"] and r["pc"] and r["modele"], "le PC, son état et son modèle s'affichent")
prevu.append("LENT Voici **la réponse**"); i = aller("POST", "/api/demander", {"texte": "Explique le contre-jour"}, b=J)[1]["id"]; E = suivre(i); T = [e["t"] for e in E]
dire(T[0] == "moi" and T[-1] == "fin" and "flux" in T and next(e for e in reversed(E) if e["t"] == "reponse")["texte"].startswith("LENT Voici **la réponse**"), "question posée, réponse suivie au fil de l'eau")
f = json.load(open(C.HISTO + "/%s.json" % i)); dire(f["titre"] == "Explique le contre-jour" and [x["id"] for x in aller("GET", "/api/conversations", b=J)[1]["liste"]] == [i], "même historique que la fenêtre du PC")
f["messages"] += [{"role": "user", "content": "suite dite au PC"}, {"role": "assistant", "content": "bien reçu"}]; time.sleep(.01); json.dump(f, open(C.HISTO + "/%s.json" % i, "w")); r = aller("GET", "/api/conversation?id=" + i, b=J)[1]
dire((r["messages"][-1]["t"], r["messages"][-1]["texte"]) == ("reponse", "bien reçu") and not any("Tu es GUSTAVE" in str(m) for m in r["messages"]), "ce qui a continué sur le PC se retrouve sur le téléphone")
prevu.append("LENT " + "mot " * 12); aller("POST", "/api/demander", {"id": i, "texte": "Explique la balance des blancs"}, b=J); time.sleep(.6); c = aller("GET", "/api/conversation?id=" + i, b=J)[1]; E = suivre(i)
dire(c["occupe"] and c["messages"][-1]["texte"] == "bien reçu" and [e["t"] for e in E if e["t"] not in ("flux", "mesure")] == ["moi", "reponse", "fin"], "page rouverte en pleine réponse : ni trou, ni doublon")
dire([e["t"] for e in suivre(i, 1) if e["t"] != "mesure"] == ["reponse", "fin"] and suivre(i, 99) == [], "liaison coupée : on reprend au numéro suivant")
prevu.append("LENT " + "mot " * 60); aller("POST", "/api/demander", {"id": i, "texte": "Explique le son direct"}, b=J); time.sleep(.5); z = aller("POST", "/api/demander", {"id": i, "texte": "encore"}, b=J)[0]; aller("POST", "/api/arreter", {"id": i}, b=J); t = time.time(); E = suivre(i)
dire(z == 200 and E[-1]["t"] == "fin" and not any(e.get("texte") == "encore" for e in E) and time.time() - t < 3, "bouton Arrêter : la réponse et la suite écrite pendant ce temps s'arrêtent")

# --- accords
os.makedirs(M + "/Documents"); q = M + "/Documents/note.txt"
def accord(ok):
    prevu[:] = [("ecrire_fichier", {"fichier": q, "contenu": "bonjour"}), "C'est fait."]; n = aller("POST", "/api/demander", {"texte": "Écris bonjour dans Documents/note.txt"}, b=J)[1]["id"]; F = D._fils[n]; t = time.time()
    while not AC.en_attente() and time.time() < t + 5: time.sleep(.05)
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

# --- code d'ouverture et empreinte (GD10)
A1 = D.appareils()[0]["id"]; x = [aller("POST", "/api/associer", {"code": D.nouveau_code(), "nom": "x", "ouverture": o})[0] for o in ("", "12", "111111", "123456", "987654", "abcdef")]
dire(set(x) == {400} and OUV not in open(D._f_appareils()).read(), "code d'ouverture trop simple refusé, le bon n'est pas gardé en clair")
def ouvrir(**c): return aller("POST", "/api/ouvrir", c, b=J)
D._ouverts.clear(); r = aller("GET", "/api/etat", b=J); x = [aller("GET", u, b=J)[0] for u in ("/api/conversations", "/api/conversation?id=" + i, "/api/suivre?id=" + i, "/api/reglages")] + [aller("POST", u, {"texte": "a", "code": "555666"}, b=J)[0] for u in ("/api/demander", "/api/accord", "/api/absence", "/api/arret", "/api/code")] + [aller("POST", "/api/fichier?nom=x", b=J, brut=b"a")[0]]
dire(r[0] == 423 and r[1]["code"] and set(x) == {423} and "pc" not in r[1], "page fermée : rien ne se lit et rien ne se fait sans le code")
a = ouvrir(code="000111")[0]; b = ouvrir(code=OUV)[0]; dire((a, b, aller("GET", "/api/etat", b=J)[0]) == (403, 200, 200), "le bon code ouvre, un faux non")
D._ouverts[A1] = time.time() - D.VERROU - 1; dire(aller("GET", "/api/etat", b=J)[0] == 423, "dix minutes sans s'en servir : la page se referme")
dits.clear(); x = [ouvrir(code="000%03d" % n)[0] for n in range(5)] + [ouvrir(code=OUV)[0]]; dire(x == [403] * 5 + [429] and any("Codes faux" in y[0] for y in dits), "cinq codes faux : fermé cinq minutes, même pour le bon, et le PC le dit")
D.changer(A1, bloque=0); ouvrir(code=OUV)
from Cryptodome.PublicKey import ECC
from Cryptodome.Hash import SHA256
from Cryptodome.Signature import DSS
import hashlib
cle = ECC.generate(curve="P-256"); O = "https://" + HOTE
def passe(genre, defi, origine=O, drapeau=5, k=cle, hote=HOTE):
    c = json.dumps({"type": genre, "challenge": defi, "origin": origine}).encode(); a = hashlib.sha256(hote.encode()).digest() + bytes([drapeau]) + b"\0\0\0\1"
    return {"client": PU.b64(c), "donnees": PU.b64(a), "signature": PU.b64(DSS.new(k, "fips-186-3", encoding="der").sign(SHA256.new(a + hashlib.sha256(c).digest())))}
def defi(): return aller("POST", "/api/defi", {}, b=J)[1]["defi"]
der = PU.b64(cle.public_key().export_key(format="DER")); d = passe("webauthn.create", defi()); r = aller("POST", "/api/cle", dict(d, id="cle_1", der=der), b=J)[0]; z = aller("POST", "/api/cle", dict(d, id="cle_2", der=der), b=J)[0]
D._ouverts.clear(); q0 = defi(); bon = passe("webauthn.get", q0); a = ouvrir(cle="cle_1", **bon)[0]; b = ouvrir(cle="cle_1", **bon)[0]
dire((r, z, a, b) == (200, 400, 200, 403), "empreinte : enregistrée, puis elle ouvre ; une réponse déjà servie ne resert pas")
x = []
for k in (dict(origine="https://piege.example"), dict(drapeau=1), dict(k=ECC.generate(curve="P-256")), dict(hote="piege.example"), dict(genre="webauthn.create")): D._ouverts.clear(); x.append(ouvrir(cle="cle_1", **passe(k.pop("genre", "webauthn.get"), defi(), **k))[0])
dire(x == [403] * 5, "empreinte : autre site, personne non vérifiée, autre clé refusés"); ouvrir(code=OUV)

# --- notifications (GD5)
G.regler(distance=True); partis = []; tel = ECC.generate(curve="P-256"); secret = os.urandom(16); PU.poster = lambda *a: partis.append(a)
AB = lambda u: {"abonnement": {"endpoint": u, "keys": {"p256dh": PU.b64(PU._point(tel)), "auth": PU.b64(secret)}}}
x = [aller("POST", "/api/push", AB(u), b=J)[0] for u in ("http://fcm.googleapis.com/x", "https://192.168.1.1/x", "https://fcm.googleapis.com.piege.example/x", "https://fcm.googleapis.com:8443/x", "https://fcm.googleapis.com/fcm/send/abc")]
dire(x == [400] * 4 + [200], "notifications : seulement vers Google, Apple, Mozilla ou Microsoft")
def lu(c):
    from Cryptodome.Cipher import AES
    sel, nous, corps = c[:16], c[21:86], c[86:]; q = ECC.construct(curve="P-256", point_x=int.from_bytes(nous[1:33], "big"), point_y=int.from_bytes(nous[33:], "big"))
    ikm = PU._hkdf(secret, int((q.pointQ * tel.d).x).to_bytes(32, "big"), b"WebPush: info\0" + PU._point(tel) + nous, 32)
    return json.loads(AES.new(PU._hkdf(sel, ikm, b"Content-Encoding: aes128gcm\0", 16), AES.MODE_GCM, nonce=PU._hkdf(sel, ikm, b"Content-Encoding: nonce\0", 12)).decrypt_and_verify(corps[:-16], corps[-16:])[:-1])
PU.envoyer("GUSTAVE attend ton accord", "Déplacer 3 fichiers", "/#x", attendre=True); p = partis.pop(); dire(lu(p[1]) == {"titre": "GUSTAVE attend ton accord", "texte": "Déplacer 3 fichiers", "lien": "/#x"} and b"placer" not in p[1] and p[2]["Authorization"].startswith("vapid t="), "notification lisible par le téléphone seul")
k = ECC.construct(curve="P-256", d=int.from_bytes(PU.un64("yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw"), "big"))
dire(PU.b64(PU.chiffrer(b"When I grow up, I want to be a watermelon", "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4", "BTBZMqHH6r4Tts7J_aSIgg", PU.un64("DGv6ra1nlYgDCS1FRnbzlw"), k)).endswith("oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN"), "chiffrement conforme à l'exemple de la norme (RFC 8291)")
import urllib.error
def parti(*a): raise urllib.error.HTTPError(a[0], 410, "", {}, None)
PU.poster = parti; PU.envoyer("a", attendre=True); dire(D.appareils()[0]["push"] is None, "téléphone qui n'en veut plus : l'abonnement est effacé"); PU.poster = lambda *a: partis.append(a); aller("POST", "/api/push", AB("https://fcm.googleapis.com/fcm/send/abc"), b=J)
def attendre(f, s=9):
    t = time.time()
    while time.time() - t < s:
        if f(): return True
        time.sleep(.05)
    return False
os.remove(q); prevu[:] = [("ecrire_fichier", {"fichier": q, "contenu": "bonjour"}), "C'est fait."]; n = aller("POST", "/api/demander", {"texte": "Écris bonjour dans Documents/note.txt"}, b=J)[1]["id"]
dire(attendre(lambda: partis) and lu(partis[0][1])["lien"] == "/#" + n and not os.path.exists(q), "page fermée : l'accord attendu arrive en notification"); a = aller("GET", "/api/etat", b=J)[1]["accords"][0]
aller("POST", "/api/accord", {"n": a["n"], "ok": True}, b=J); dire(attendre(lambda: os.path.exists(q)) and not AC.en_attente(), "accord donné en ouvrant la notification")

# --- tâche programmée qui attend un accord
from xiii import programmes as PG
script("notify-send", "#!/bin/sh\nexit 1"); G.regler(cerveau="local"); y = PG.ajouter("Range mes fichiers", {"type": "jours", "jours": list(range(7)), "heure": "08:00"}); os.makedirs(M + "/vrac", exist_ok=True); open(M + "/vrac/a.pdf", "w").close(); PG.modifier(lambda L: [z.update(droits=[]) for z in L])
prevu[:] = [("ranger_dossier", {"dossier": "~/vrac"}), "Rangé."] * 2; partis.clear(); th = threading.Thread(target=PG.main, args=(y["id"],)); th.start(); ok = attendre(lambda: AC.en_attente()); a = (AC.en_attente() or [{"n": "", "texte": ""}])[0]; b = os.path.exists(M + "/vrac/a.pdf")
aller("POST", "/api/accord", {"n": a["n"], "ok": True}, b=J); th.join(8); dire(ok and b and "vrac" in a["texte"] and partis and os.path.exists(M + "/vrac/Documents/a.pdf") and not th.is_alive(), "tâche programmée sans bureau ouvert : l'accord se donne sur le téléphone, puis elle finit")

# --- autorisation d'absence
R_ = M + "/Vidéos/Rushes"; os.makedirs(R_ + "/jour1"); os.symlink(M + "/Documents", R_ + "/lien")
def absent(**k): return aller("POST", "/api/absence", dict({"dossier": "~/Vidéos/Rushes", "gestes": ["creer", "deplacer"], "heures": 24}, **k), b=J)[0]
dire([absent(dossier=x) for x in ("~", "/", "/etc", "~/.config", "~/absent", "~/Vidéos/../.ssh")] == [400] * 6 and [absent(gestes=[]), absent(heures=0), absent(heures=9999), absent(heures="nan"), absent(gestes=["tout"])] == [400] * 5 and not AC.absence(), "absence : jamais tout le dossier personnel, ni sans limite")
absent(); P = C.PAR_NOM; O_ = lambda n, **a: AC.couvre(P[n], a)
dire(O_("ecrire_fichier", fichier=R_ + "/a.txt") and O_("deplacer", source=R_ + "/a", destination="~/Vidéos/Rushes/jour1"), "absence : dans le dossier choisi, il avance seul")
dire(not any([O_("ecrire_fichier", fichier="~/Documents/a"), O_("ecrire_fichier", fichier=R_ + "/../b"), O_("ecrire_fichier", fichier=R_ + "/lien/c"), O_("ecrire_fichier", fichier=R_ + "/.cache/c"), O_("deplacer", source=R_ + "/a", destination="~/Documents"), O_("copier", source="~/Documents/a", destination=R_), O_("renommer_en_lot", dossier=R_), O_("ajouter_tache", titre="x")]), "absence : ni ailleurs, ni par un lien, ni pour un geste non choisi")
dire({o[0] for o in C.OUTILS if o[3] == "chaque"} >= {"vider_corbeille", "mettre_a_la_corbeille", "imprimer", "alimentation", "executer_commande"} and not any(AC.couvre(o, {"cible": R_ + "/a", "fichier": R_ + "/a", "commande": "ls"}) for o in C.OUTILS if o[3] == "chaque"), "suppression, impression, commande, extinction : l'accord est demandé à chaque fois, absence ou non")
prevu[:] = [("ecrire_fichier", {"fichier": R_ + "/fait.txt", "contenu": "x"}), "Fait."]; E = suivre(aller("POST", "/api/demander", {"texte": "Écris x dans fait.txt"}, b=J)[1]["id"]); dire(os.path.exists(R_ + "/fait.txt") and not any(e["t"] == "accord" for e in E) and any("fait.txt" in x["phrase"] for x in RG.lire()), "absence : l'action se fait sans attendre et va au journal")
x = json.load(open(AC._f("absence.json"))); x["fin"] = time.time() - 1; json.dump(x, open(AC._f("absence.json"), "w")); dire(AC.absence() is None and not O_("ecrire_fichier", fichier=R_ + "/a.txt"), "absence : finie à l'heure dite")

# --- tout arrêter
absent(); t0 = time.time(); fin = []; th = threading.Thread(target=lambda: fin.append(RG.executer(P["executer_commande"], {"commande": "sleep 30; touch ~/trop-tard"}, "commande"))); th.start(); prevu[:] = ["LENT " + "mot " * 80]; n = aller("POST", "/api/demander", {"texte": "Explique le son direct"}, b=J)[1]["id"]; w = AC.deposer("Encore une", "essai"); time.sleep(.6)
aller("POST", "/api/arret", {}, b=J); th.join(4); E = suivre(n); dire(time.time() - t0 < 6 and fin and "Tout arrêter" in fin[0][0] and E[-1]["t"] == "fin" and AC.reponse(w) is False and not AC.absence(), "tout arrêter : commande, réponse, accords et absence coupés"); AC.retirer(w)
r = RG.executer(P["ecrire_fichier"], {"fichier": q + "2", "contenu": "x"}, "écrire")[0]; PG.modifier(lambda L: [z.update(vu="2026-01-01T00:00:00") for z in L]); dire("tout est arrêté" in r and not os.path.exists(q + "2") and PG.a_lancer() == [] and aller("POST", "/api/demander", {"texte": "a"}, b=J)[0] == 409 and aller("GET", "/api/etat", b=J)[1]["arret"], "tout arrêter : plus rien ne change ni ne part ensuite")
aller("POST", "/api/arret", {"reprendre": True}, b=J); dire(not AC.arrete() and not RG.executer(P["ecrire_fichier"], {"fichier": q + "2", "contenu": "x"}, "écrire")[0].startswith("Erreur"), "reprendre : tout remarche")
x = AC.demandes(100); dire({"Appareil associé", "Code d'association faux", "Code d'ouverture faux", "Demande", "Accord donné", "Accord refusé", "Autorisation d'absence", "Tout arrêter", "Reprise"} <= {y["genre"] for y in x} and stat.S_IMODE(os.stat(AC._f("demandes.jsonl")).st_mode) == 0o600, "chaque demande reçue est au journal, avec l'appareil")
G.regler(distance=False)

# --- retrait, interrupteur
[D.poser_code(A1, OUV)]; D.changer(A1, rates=14); dits.clear(); r = ouvrir(code="000222"); dire("retiré" in r[1]["erreur"] and not any(z["id"] == A1 for z in D.appareils()), "quinze codes faux : l'appareil est retiré")
k = D.nouveau_code(); J = aller("POST", "/api/associer", {"code": k, "nom": "Téléphone", "ouverture": OUV})[2]["Set-Cookie"].split("=", 1)[1].split(";")[0]
k = D.nouveau_code(); J2 = aller("POST", "/api/associer", {"code": k, "nom": "PC", "ouverture": OUV})[2]["Set-Cookie"].split("=", 1)[1].split(";")[0]; D.retirer(D.appareils()[0]["id"])
dire(aller("GET", "/api/etat", b=J)[0] == 401 and aller("GET", "/api/etat", b=J2)[0] == 200 and aller("POST", "/api/quitter", {}, b=J2)[0] == 200 and aller("GET", "/api/etat", b=J2)[0] == 401, "appareil retiré du PC, ou par lui-même : plus rien ne passe")
import socket
with socket.socket() as z: z.bind(("127.0.0.1", 0)); LI.PORT = z.getsockname()[1]
# --- un PC lié emprunte le modèle de celui-ci (emprunt.py)
from xiii import ordis as OR, emprunt as EM
OR.vient_de = lambda h, ip: h == "tour.tail1234.ts.net"; D.inscrire("TOUR", "p" * 43, genre="pc", hote="tour.tail1234.ts.net"); G.ecrire_etat(actif="standard", ctx=32768); q = {"messages": [{"role": "user", "content": "a"}]}
G.PORT = int(C.moteur()[0].split(":")[2].split("/")[0]); x = [aller("GET", "/api/pc", b="p" * 43)[1].get("prete"), aller("POST", "/api/modele", q, b="p" * 43)[0]]; G.regler(preter=False); x += [aller("GET", "/api/pc", b="p" * 43)[1].get("prete"), aller("POST", "/api/modele", q, b="p" * 43)[0], aller("GET", "/api/reglages", b="p" * 43)[0]]
dire(x == [True, 200, False, 503, 403], "un PC lié peut emprunter le modèle, sauf si on l'interdit ; les réglages lui restent fermés"); [D.retirer(a["id"]) for a in D.appareils()]
def ouverte():
    try: socket.create_connection(("127.0.0.1", LI.PORT), 1).close(); return True
    except OSError: return False
D.time = type("T", (), {**{k: staticmethod(getattr(time, k)) for k in ("time",)}, "sleep": staticmethod(lambda s: time.sleep(min(s, .1)))}); G.regler(distance=False); D.veiller(); time.sleep(.4); a = ouverte(); G.regler(distance=True); time.sleep(.5); b = ouverte(); G.regler(distance=False); time.sleep(.9)
dire((a, b, ouverte()) == (False, True, False), "la porte n'existe que si l'accès à distance est activé"); dire(s.server_address[0] == "127.0.0.1", "invisible depuis le réseau")
if "--garder" in sys.argv: print("PAGE", PORT, D.nouveau_code(), flush=True); D.time = time; time.sleep(600)
sys.exit(bool(rates))
