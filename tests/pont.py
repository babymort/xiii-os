# OS XIII — essais du pont de GUSTAVE (la porte par laquelle la Suite XIII lui parle), avec un faux moteur. Sans réseau, 5 secondes.
#   python3 tests/pont.py [dossier du paquet xiii]      (« OK … » ou « ÉCHEC … » par ligne)
# Application développée par Matthieu Lamotte.
import http.client, http.server, json, os, sys, tempfile, threading, time
os.environ["HOME"] = os.environ["USERPROFILE"] = tempfile.mkdtemp(prefix="pont-"); sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "/usr/lib/xiii")
if len(sys.argv) > 2: sys.path[:0] = sys.argv[2:]
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
from xiii import gustave as G, pont as P
rates = []
def dire(ok, t): print(("OK        " if ok else "ÉCHEC     ") + "Pont : " + t, flush=True); ok or rates.append(t)

recu, sante = [], [200]
class Moteur(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self): self.send_response(sante[0]); self.end_headers()
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); recu.append((self.headers.get("Authorization"), d)); t = d["messages"][-1]["content"]
        if t == "long": b = b'{"error":{"type":"exceed_context_size_error"}}'; self.send_response(400); self.send_header("Content-Length", str(len(b))); self.end_headers(); return self.wfile.write(b)
        self.send_response(200); self.send_header("Content-Type", "text/event-stream" if d["stream"] else "application/json"); self.end_headers()
        if not d["stream"]: return self.wfile.write(json.dumps({"choices": [{"message": {"content": "Bonjour"}}]}).encode())
        for m in ("Bon", "jour"): self.wfile.write(b"data: " + json.dumps({"choices": [{"delta": {"content": m}}]}).encode() + b"\n\n"); self.wfile.flush(); time.sleep(0.6)
m = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Moteur); threading.Thread(target=m.serve_forever, daemon=True).start(); G.PORT = m.server_port
codes = []; P.montrer = lambda code, nom: codes.append(code)
s = P.ouvrir(0); PORT = s.server_port; SITE, AUTRE = "https://suite-xiii.netlify.app", "http://127.0.0.1:8713"

def aller(methode, chemin, corps=None, site=SITE, jeton=None, hote=None, **plus):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=10); h = {"Host": hote or "127.0.0.1:%d" % PORT, "Content-Type": "application/json", **plus}
    if site: h["Origin"] = site
    if jeton: h["Authorization"] = "Bearer " + jeton
    c.request(methode, chemin, None if corps is None else corps if isinstance(corps, bytes) else json.dumps(corps), h); r = c.getresponse(); b = r.read()
    try: return r.status, json.loads(b or b"{}"), r.headers
    except ValueError: return r.status, b, r.headers

r = aller("GET", "/xiii/etat"); dire(r[0] == 200 and r[1] == {"nom": "GUSTAVE", "pont": 1, "associe": False, "pret": True} and r[2]["Access-Control-Allow-Origin"] == SITE, "la Suite le trouve, sans rien apprendre de plus avant l'association")
PIEGES = ["https://exemple.com", "https://suite-xiii.netlify.app.exemple.com", "https://deploy-preview-3--suite-xiii.netlify.app", "http://suite-xiii.netlify.app", "null", None]
R = [aller("GET", "/xiii/etat", site=x) for x in PIEGES]; dire(all(r[0] == 403 and not r[2]["Access-Control-Allow-Origin"] for r in R), "tout autre site est refusé, aperçus de Netlify compris")
dire(aller("GET", "/xiii/etat", hote="piege.exemple.com:%d" % PORT)[0] == 403, "un nom de domaine détourné vers ce PC est refusé")
r = aller("OPTIONS", "/v1/chat/completions"); q = aller("OPTIONS", "/v1/chat/completions", site=PIEGES[0]); dire(r[0] == 204 and r[2]["Access-Control-Allow-Private-Network"] == "true" and q[0] == 403, "le navigateur reçoit la permission pour la Suite seulement")
MSG = {"messages": [{"role": "user", "content": "Salut"}]}
dire(aller("POST", "/v1/chat/completions", MSG)[0] == 401 and aller("POST", "/v1/chat/completions", MSG, jeton="faux")[0] == 401 and not recu, "sans association, aucune question ne passe")
dire(aller("POST", "/xiii/code", {}, **{"Content-Type": "text/plain"})[0] == 400 and not codes, "une page ne peut pas faire apparaître un code sans l'accord du navigateur")

i = aller("POST", "/xiii/code", {})[1]["demande"]; bon = codes[-1]; faux = "%06d" % ((int(bon) + 1) % 10 ** 6)
dire(len(bon) == 6 and bon not in json.dumps(aller("GET", "/xiii/etat")[1]), "le code s'affiche sur le PC et n'est jamais envoyé à la page")
dire(aller("POST", "/xiii/code", {})[0] == 429, "deux codes coup sur coup : refusé")
dire(aller("POST", "/xiii/associer", {"demande": i, "code": bon}, site=AUTRE)[0] == 403 and aller("POST", "/xiii/associer", {"demande": "x", "code": bon})[0] == 403, "le code ne sert qu'au site et à la demande qui l'ont fait afficher")
R = [aller("POST", "/xiii/associer", {"demande": i, "code": faux}) for _ in range(5)]; dire(R[0][1]["error"]["message"] == "Ce n'est pas le bon code. Encore 4 essais." and "Trop" in R[4][1]["error"]["message"] and aller("POST", "/xiii/associer", {"demande": i, "code": bon})[0] == 403, "après cinq erreurs, même le bon code ne passe plus")
P._affiches.clear(); i = aller("POST", "/xiii/code", {})[1]["demande"]; P._demande["fin"] = 0; dire(aller("POST", "/xiii/associer", {"demande": i, "code": codes[-1]})[0] == 403, "un code périmé est refusé")
P._affiches.clear(); i = aller("POST", "/xiii/code", {})[1]["demande"]; r = aller("POST", "/xiii/associer", {"demande": i, "code": codes[-1][:3] + " " + codes[-1][3:]}); J = r[1].get("jeton")
dire(r[0] == 200 and len(J) > 40 and J not in open(P.fichier()).read(), "bon code : associé, et seule l'empreinte du jeton est gardée")
if os.name != "nt": dire(os.stat(P.fichier()).st_mode & 0o77 == 0, "la liste des sites n'est lisible que par la personne")
dire(aller("POST", "/xiii/associer", {"demande": i, "code": codes[-1]})[0] == 403, "un code ne sert qu'une fois")
P._affiches[:] = [time.time() - 100] * 6; dire(aller("POST", "/xiii/code", {})[0] == 429, "au plus six codes en dix minutes")

r = aller("POST", "/v1/chat/completions", dict(MSG, tools=[{"x": 1}], id_slot=1, model="autre", max_tokens=99999, chat_template_kwargs={"enable_thinking": True}), jeton=J); a, d = recu[-1]
dire(r[1]["choices"][0]["message"]["content"] == "Bonjour" and a == "Bearer " + G.cle() and J not in json.dumps(d), "question posée, avec la clé du moteur et jamais celle de la page")
dire(not {"tools", "id_slot"} & set(d) and d["model"] == "gustave" and d["max_tokens"] == 8000 and d["chat_template_kwargs"] == {"enable_thinking": False}, "outils et réglages venus de la page sont écartés")
aller("POST", "/v1/chat/completions", dict(MSG, json=True), jeton=J); dire(recu[-1][1]["response_format"] == {"type": "json_object"}, "la Suite peut exiger une réponse structurée")
dire(aller("POST", "/v1/chat/completions", MSG, site=AUTRE, jeton=J)[0] == 401, "un jeton volé ne marche pas depuis une autre adresse")
c = http.client.HTTPConnection("127.0.0.1", PORT); t = time.time(); c.request("POST", "/v1/chat/completions", json.dumps(dict(MSG, stream=True)), {"Origin": SITE, "Content-Type": "application/json", "Authorization": "Bearer " + J})
x = c.getresponse(); un = x.read1(500); t1 = time.time() - t; x.read(); dire(b"Bon" in un and t1 < 0.5 < time.time() - t, "la réponse arrive au fil de l'eau")
dire(aller("POST", "/v1/chat/completions", {"messages": [{"role": "user", "content": "long"}]}, jeton=J)[0] == 413, "demande trop longue : dit clairement")
R = [aller("POST", "/v1/chat/completions", x, jeton=J)[0] for x in ({}, {"messages": []}, {"messages": [{"role": "tool", "content": "x"}]}, {"messages": [{"role": "user", "content": [1]}]}, {"messages": 3}, b"[1]", b"{")]; dire(R == [400] * 7, "demandes mal formées : refusées %s" % (R if R != [400] * 7 else ""))
dire(aller("POST", "/v1/chat/completions", b"{}", jeton=J, **{"Content-Length": str(P.TAILLE + 1)})[0] == 400, "demande énorme : refusée avant d'être lue")
sante[0] = 503; dire(aller("POST", "/v1/chat/completions", MSG, jeton=J)[0] == 503 and aller("GET", "/xiii/etat", jeton=J)[1]["pret"] is False, "moteur pas prêt : dit clairement"); sante[0] = 200
dire(aller("GET", "/xiii/etat", jeton=J)[1]["associe"] and aller("POST", "/xiii/dissocier", {}, jeton=J)[0] == 200 and not aller("GET", "/xiii/etat", jeton=J)[1]["associe"] and aller("POST", "/v1/chat/completions", MSG, jeton=J)[0] == 401, "site retiré : il ne peut plus rien demander")
dire(s.server_address[0] == "127.0.0.1" and P.ouvrir(PORT) is None, "invisible depuis le réseau, et une seule porte à la fois")
sys.exit(bool(rates))
