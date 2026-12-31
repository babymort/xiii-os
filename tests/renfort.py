# OS XIII — essais du renfort de GUSTAVE (GC3 à GC6), avec de faux programmes « claude » et « agy » qui parlent comme les vrais.
#   python3 tests/renfort.py [dossier du paquet xiii]
# Application développée par Matthieu Lamotte.
import os, sys
sys.argv = [sys.argv[0]] + [a for a in sys.argv[1:] if a != "--garder"]; _dits = sys.stdout; sys.stdout = open(os.devnull, "w")
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "distance.py"), encoding="utf-8").read().split("# --- entrée")[0])
sys.stdout = _dits; rates.clear()
import json, time, threading
from xiii import renfort as RF, cerveau as C, registre as J, boitier as B
def dire(ok, t, *d): ok or print(d); print(("OK        " if ok else "ÉCHEC     ") + "GUSTAVE, renfort : " + t, flush=True); ok or rates.append(t)

os.makedirs(M + "/bin", exist_ok=True); os.environ["PATH"] = M + "/bin:" + os.environ["PATH"]
def faux(nom, corps):
    open(M + "/bin/" + nom, "w").write("#!%s\nimport sys, json, os, time\nM = %r\na = sys.argv[1:]; mode = open(M + '/%s.mode').read()\ndef d(**k): print(json.dumps(k), flush=True)\n" % (sys.executable, M, nom) + corps); os.chmod(M + "/bin/" + nom, 0o755)
faux("claude", '''
if a[:2] == ["auth", "status"]:
    d(loggedIn=mode != "dehors", authMethod="api_key" if mode == "cle" else "claude.ai" if mode != "dehors" else "none", subscriptionType="pro", email="m@exemple.fr"); sys.exit(mode == "dehors")
d(type="system", subtype="init", apiKeySource="ANTHROPIC_API_KEY" if mode == "cle" else "none")
if mode == "cle": time.sleep(2)
q = (lambda c: c if isinstance(c, str) else c[-1]["text"])(json.loads(sys.stdin.readline())["message"]["content"]) if "--input-format" in a else sys.stdin.read(); open(M + "/claude.vu", "w").write(json.dumps([a, q, os.getcwd(), os.listdir(".")]))
if mode == "credits": d(type="rate_limit_event", rate_limit_info={"status": "allowed", "isUsingOverage": True, "resetsAt": time.time() + 7200}); time.sleep(20)
if mode == "limite": d(type="result", subtype="success", is_error=True, result="You've hit your session limit"); sys.exit(1)
if mode == "dehors": d(type="result", subtype="success", is_error=True, result="Not logged in · Please run /login"); sys.exit(1)
if mode == "long": time.sleep(30)
d(type="stream_event", event={"type": "message_start"}, parent_tool_use_id=None); d(type="stream_event", event={"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Je cherche"}}, parent_tool_use_id=None)
d(type="stream_event", event={"type": "message_start"}, parent_tool_use_id=None)
for t in ("Réponse ", "de Claude."): d(type="stream_event", event={"type": "content_block_delta", "delta": {"type": "text_delta", "text": t}}, parent_tool_use_id=None)
d(type="result", subtype="success", is_error=False, result="Réponse de Claude.")
''')
faux("agy", '''
if a == ["login", "--status"]: sys.exit(mode == "dehors")
q = sys.stdin.read(); open(M + "/agy.vu", "w").write(json.dumps([a, q, os.getcwd(), os.listdir(".")]))
if mode == "limite": d(type="result", status="ERROR", error="quota exhausted"); sys.exit(3)
d(type="init", tools=[]); d(type="step_update", step_type="user_input", text_delta="non"); d(type="step_update", step_type="agent_response", state="ACTIVE", text_delta="Réponse de "); d(type="step_update", step_type="agent_response", state="DONE", text_delta="Gemini.")
d(type="result", status="SUCCESS", response="Réponse de Gemini.")
''')
faux("codex", '''
if a == ["login", "status"]: print("Logged in using an API key - sk-x" if mode == "cle" else "Not logged in" if mode == "dehors" else "Logged in using ChatGPT", file=sys.stderr); sys.exit(mode == "dehors")
q = sys.stdin.read(); im = next((x[8:] for x in a if x.startswith("--image=")), ""); open(M + "/codex.vu", "w").write(json.dumps([a, q, os.getcwd(), open(im, "rb").read().decode() if im else "", sorted(os.environ)]))
d(type="thread.started", thread_id="t"); d(type="turn.started"); d(type="item.completed", item={"id": "0", "type": "reasoning", "text": "hum"})
if mode == "agit": d(type="item.started", item={"id": "1", "type": "command_execution", "command": "cat ~/.ssh/id_rsa", "status": "in_progress"}); time.sleep(20)
if mode == "limite": d(type="error", message="You've hit your usage limit."); d(type="turn.failed", error={"message": "You've hit your usage limit."}); sys.exit(1)
d(type="item.completed", item={"id": "2", "type": "agent_message", "text": "Je cherche."}); d(type="item.completed", item={"id": "3", "type": "agent_message", "text": "Réponse de ChatGPT."}); d(type="turn.completed", usage={})
''')
def mode(nom, m): open(M + "/%s.mode" % nom, "w").write(m)
def vu(nom): return json.load(open(M + "/%s.vu" % nom))
def pas(f, *k):
    try: return "", f(*k)
    except RF.Pas as e: return str(e), None
mode("claude", "ok"); mode("agy", "ok")

# --- comptes et échange
mode("codex", "ok"); os.environ["OPENAI_API_KEY"] = "sk-secret"; F = []; r = RF.echanger("chatgpt", "Une question « à 5 $ »", F.append); a, q, ou, im, env = vu("codex")
dire(RF.compte("chatgpt") == (True, "Compte ChatGPT connecté") and r == F[-1] == "Réponse de ChatGPT." and q.endswith("Une question « à 5 $ »") and not any("5 $" in x for x in a), "réponse de ChatGPT, question par l'entrée")
dire("OPENAI_API_KEY" not in env and all(a[a.index(x) - 1] == "--disable" for x in ("shell_tool", "unified_exec", "apps", "view_image")) and "read-only" in a and "--ignore-user-config" in a and not os.path.exists(ou), "ChatGPT : ni clé payante, ni commandes, ni fichiers, ni applis du compte"); del os.environ["OPENAI_API_KEY"]
RF.echanger("chatgpt", "C'est quoi ?", image=b"PNG"); a, _q, ou, im, _e = vu("codex"); dire(im == "PNG" and a[-1] == "-" and not os.path.exists(ou), "ChatGPT reçoit l'image, effacée aussitôt")
mode("codex", "agit"); t0 = time.time(); e, _ = pas(RF.echanger, "chatgpt", "Question"); dire("voulu agir" in e and time.time() - t0 < 4, "ChatGPT veut lancer une commande : l'échange est coupé")
mode("codex", "limite"); e, _ = pas(RF.echanger, "chatgpt", "Question"); dire("limite" in e, "limite du compte ChatGPT dite"); mode("codex", "cle"); dire(not RF.compte("chatgpt")[0], "ChatGPT par clé payante refusé"); mode("codex", "ok")
class _E:
    ouvertes = []; cartes = []; voix = False
    def autoriser(s, t): s.cartes.append(t); return False
    def __getattr__(s, n): return lambda *a: None
from xiii import systeme as _S
_S.detacher = lambda c, **k: _E.ouvertes.append(c[-1]); G.regler(renfort_ia=[]); d_ = C.Dialogue(_E()); d_.demander("demande à Perplexity quel est le prix d'une FX3 & accessoires")
dire(_E.ouvertes == ["https://www.perplexity.ai/search?q=quel%20est%20le%20prix%20d%27une%20FX3%20%26%20accessoires"] and "ouverte dans Perplexity" in d_.messages[-1]["content"], "Perplexity : la question s'ouvre sur son site")
d_.demander("demande à Chat GPT une idée de titre"); dire(_E.ouvertes[-1].startswith("https://chatgpt.com/?q=une%20id") and "relie ChatGPT" in d_.messages[-1]["content"], "ChatGPT pas relié : même chose sur son site")
n_ = len(_E.ouvertes); d_.demander("demande à Perplexity si mon salaire est normal"); dire(len(_E.ouvertes) == n_ and len(_E.cartes) == 1, "question personnelle : la page ne s'ouvre qu'après accord")
from xiii import distance as _D
f_ = _D.Fil("essai-page"); f_.d.demander("demande à perplexity le score du match"); dire(len(_E.ouvertes) == n_ and "](https://www.perplexity.ai/search?q=" in f_.d.messages[-1]["content"], "au téléphone : un lien, rien ne s'ouvre sur le PC")
dire(RF.compte("claude") == (True, "Abonnement Pro · m@exemple.fr") and RF.compte("gemini")[0], "comptes reconnus")
mode("claude", "cle"); a = RF.compte("claude"); os.path.exists(M + "/claude.vu") and os.remove(M + "/claude.vu"); t0 = time.time(); e, _ = pas(RF.echanger, "claude", "Une question")
dire(not a[0] and "payante" in a[1] and "payante" in e and time.time() - t0 < 2 and not os.path.exists(M + "/claude.vu"), "clé payante trouvée : arrêt avant l'envoi")
mode("claude", "credits"); t0 = time.time(); e, _ = pas(RF.echanger, "claude", "Une question"); dire("crédits payants" in e and time.time() - t0 < 3, "dépassement facturé : l'échange est coupé tout de suite")
mode("claude", "ok"); F = []; r = RF.echanger("claude", "Une question « à 5 $ »", F.append); a, q, ou, reste = vu("claude")
dire(r == "Réponse de Claude." and F[-1] == r and "Réponse " in F, "réponse de Claude, lue au fil de l'eau")
dire(q == "Une question « à 5 $ »" and not any("5 $" in x for x in a) and reste == [] and not os.path.exists(ou), "la question passe par l'entrée, jamais en argument ; dossier vide, effacé après")
dire(a[a.index("--tools") + 1] == "WebSearch" and "--strict-mcp-config" in a and a[a.index("--setting-sources") + 1] == "", "Claude n'a que la recherche web : ni fichiers, ni commandes, ni outils de l'OS")
F = []; r = RF.echanger("gemini", "Une question", F.append); a, q, ou, reste = vu("agy"); s = json.loads(a[a.index("--settings") + 1])
dire(r == "Réponse de Gemini." and F == ["Réponse de ", "Réponse de Gemini."] and json.loads(q)["message"]["content"].endswith("Une question"), "réponse de Gemini, lue au fil de l'eau")
dire(s["useG1Credits"] is False and "command(*)" in s["permissions"]["deny"] and "write_file(*)" in s["permissions"]["deny"] and not any("skip-permissions" in x for x in a), "Gemini : crédits payants coupés, commandes et fichiers interdits")
mode("claude", "dehors"); e, _ = pas(RF.echanger, "claude", "Question"); dire("reconnecter" in e and not RF.compte("claude")[0], "compte déconnecté : dit clairement")
RF.assez = lambda: True; mode("claude", "ok"); RF.echanger("claude", "Une", suite=True); [time.sleep(.1) for _ in range(50) if not RF._gardes]; p0 = RF._gardes["neuf:claude"].p.pid; r = RF.echanger("claude", "Deux", suite=True); dire(r == "Réponse de Claude." and vu("claude")[1] == "Deux", "le programme suivant est déjà ouvert quand la question arrive", r); time.sleep(.5); dire(RF._gardes["neuf:claude"].p.pid != p0, "un neuf pour chaque question : rien d'une question à l'autre"); RF.tout_lacher(); RF.assez = lambda: False
mode("claude", "long"); st = C.Arret(); threading.Timer(.7, st.arreter).start(); t0 = time.time(); r = RF.echanger("claude", "Question", None, st); dire(r == "" and time.time() - t0 < 4, "le bouton Arrêter coupe l'échange"); mode("claude", "ok")
RF.SILENCE = 1; mode("claude", "long"); t0 = time.time(); e, _ = pas(RF.echanger, "claude", "Question"); dire("ne répond plus" in e and time.time() - t0 < 8, "plus un mot : on n'attend pas sans fin"); RF.SILENCE = 180; mode("claude", "ok")

# --- comprendre la demande
class Ecran:
    def __init__(self): self.R, self.O, self.cartes, self.dit_oui = [], [], [], True
    def flux(self, t): pass
    def reponse(self, t): self.R.append(t)
    def outil(self, t): self.O.append(t)
    def etat(self, t): pass
    def resultat(self, n, r): pass
    def autoriser(self, t):
        self.cartes.append(t)
        if self.dit_oui == "toujours": self.d.toujours = True
        return bool(self.dit_oui)
def neuf():
    e = Ecran(); e.d = C.Dialogue(e, moteur=lambda: ("http://127.0.0.1:9", "gustave", "")); return e
ATT = [("Demande à Claude d'écrire un pitch de court métrage", ("claude", "écrire un pitch de court métrage")), ("Gustave, demande à Gemini : quelle focale pour un portrait ?", ("gemini", "quelle focale pour un portrait ?")),
       ("avec Claude, trouve trois titres", ("claude", "trouve trois titres")), ("Pose la question à la grande IA : pourquoi le ciel est bleu", ("la grande ia", "pourquoi le ciel est bleu")), ("Et Gemini, il en pense quoi ?", ("gemini", "")),
       ("qu'en pense Claude ?", ("claude", "")), ("Et Gemini ?", ("gemini", "")), ("Écris à Claude que j'arrive", None), ("Avec Claude, on tourne mardi", None), ("Ouvre Claude", None), ("Rappelle-moi d'appeler Claude demain", None), ("Range mes photos", None)]
f = [(t, RF._separer(t)) for t, a in ATT if RF._separer(t) != a]; dire(not f, "« demande à Claude… » compris, « écris à Claude » laissé tranquille %s" % (f or ""))
D = [("Compare le documentaire et la fiction pour un premier film", 1), ("Analyse les faiblesses de ce synopsis", 1), ("Donne-moi une stratégie pour lancer une chaîne YouTube", 1), ("Quelle heure est-il ?", 0), ("Raconte une blague", 0), ("C'est quoi un travelling ?", 0), ("Bonjour", 0)]
f = [t for t, a in D if bool(RF.DIFFICILE.search(RF.plat(t))) != bool(a)]; dire(not f, "questions difficiles reconnues, les simples restent ici %s" % (f or ""))
P = [("Voici mon IBAN", 1), ("jean@exemple.fr m'écrit", 1), ("Analyse mes mails", 1), ("mon salaire est-il correct", 1), ("Compare deux caméras", 0), ("Un film de 1998 en 24 images", 0)]
f = [t for t, a in P if bool(RF.PERSO.search(RF.plat(t))) != bool(a)]; dire(not f, "questions personnelles reconnues %s" % (f or ""))

# --- dans la conversation, petit modèle remplacé
from xiii import majordome as MJ
dits = []; local = ["Voilà mon avis."]
MJ.Majordome.modele = lambda self, c, m, **k: (dits.append(m), '{"action": "discuter"}' if c is MJ.CLASSER else local[0])[1]; MJ.Majordome.convient = lambda self: True
e = neuf(); e.d.demander("Demande à Claude d'écrire un pitch"); dire("n'est pas encore relié" in e.R[-1] and not e.cartes, "IA non reliée : dit où la relier, rien ne part")
RF.relier("claude"); RF.relier("gemini"); dire(RF.actives() == ["claude", "gemini"], "IA reliées")
e = neuf(); n = RF.aujourdhui(); e.d.demander("Demande à Claude d'écrire un pitch"); dire(e.R == ["Réponse de Claude."] and not e.cartes and vu("claude")[1] == "écrire un pitch" and e.d.messages[-1].get("renfort") == "claude" and RF.aujourdhui() == n + 1, "demandé exprès : part sans carte, compté, et la conversation sait qui a répondu")
e.d.demander("Et Gemini ?"); dire(e.R[-1] == "Réponse de Gemini." and json.loads(vu("agy")[1])["message"]["content"].endswith("écrire un pitch"), "« Et Gemini ? » : la même question à l'autre")
e = neuf(); e.d.demander("Demande à Claude si mon salaire est correct"); dire(len(e.cartes) == 1 and "personnelle" in e.cartes[0] and "salaire" in e.cartes[0], "question personnelle, même demandée exprès : montrée avant de partir")
e = neuf(); e.d.messages += [{"role": "user", "content": "Lis mon contrat secret"}, {"role": "assistant", "content": "Voici le texte confidentiel."}]; e.d.demander("Demande à Claude de trouver un titre de film"); dire("confidentiel" not in vu("claude")[1] and "secret" not in vu("claude")[1], "le reste de la conversation ne part jamais")
e = neuf(); e.d.demander("Compare le documentaire et la fiction pour un premier film"); dire(len(e.cartes) == 1 and e.R == ["Réponse de Claude."] and "Compare le documentaire" in e.cartes[0] and "Anthropic" in e.cartes[0], "question difficile : la carte montre ce qui part et chez qui")
e.d.demander("Et en plus court ?"); dire("--resume" in vu("claude")[0] and vu("claude")[1].endswith("Et en plus court ?") and "suite" in e.cartes[-1], "la suite de l'échange lui revient, sur le même fil")
c = len(e.cartes); e.d.demander("Raconte une blague"); dire(len(e.cartes) == c and e.R[-1] != "Réponse de Claude.", "nouveau sujet facile : GUSTAVE répond seul")
e = neuf(); e.dit_oui = False
for t in ("Compare le documentaire et la fiction pour un film", "Analyse le cinéma de genre en France", "Compare le plan fixe et le travelling dans un film"): e.d.demander(t)
dire([x.split(" à ")[1].split(" ?")[0] for x in e.cartes] == ["Claude", "Gemini"] * 2 and len(e.R) == 3 and "Claude" not in e.R[0], "refusé : la suivante de la liste est proposée, puis GUSTAVE répond ; après deux refus, plus rien n'est proposé", e.cartes, e.O, e.R)
e = neuf(); e.dit_oui = "toujours"; e.d.demander("Compare le documentaire et la fiction pour un film"); e.d.demander("Analyse le cinéma de genre en France"); dire(len(e.cartes) == 1 and not e.d.toujours and "claude" in e.d.ia_ok, "« ne plus demander » : pour les grandes IA seulement, pas pour les fichiers")
local[0] = "Je ne sais pas."; e = neuf(); e.d.demander("Raconte la vie des castors du Jura"); dire(len(e.cartes) == 1 and "pas sûr" in e.cartes[0] and e.R[-1] == "Réponse de Claude.", "GUSTAVE ne sait pas : il propose de demander"); local[0] = "Voilà mon avis."
G.regler(renfort="auto"); e = neuf(); e.d.demander("Analyse le cinéma de genre en France"); e.d.demander("Donne-moi une stratégie pour négocier mon salaire"); dire(len(e.cartes) == 1 and "salaire" in e.cartes[0], "automatique : sans carte, sauf pour une question personnelle")
e = neuf(); e.d.origine = "prog-1-"; e.d.demander("Analyse le cinéma de genre en France"); dire(e.R[-1] != "Réponse de Claude.", "tâche de fond : jamais de renfort automatique")
G.regler(renfort="non"); e = neuf(); e.d.demander("Analyse le cinéma de genre en France"); dire(not e.cartes and "Claude" not in e.R[-1], "réglé sur « seulement si je le dis » : rien ne part tout seul"); G.regler(renfort="demande")

# --- limites
mode("claude", "limite"); G.regler(renfort="auto"); e = neuf(); e.d.demander("Analyse le cinéma de genre en France"); dire(e.R == ["Réponse de Gemini."] and RF.repos("claude"), "limite de Claude atteinte : Gemini prend le relais")
mode("claude", "ok"); os.remove(M + "/claude.vu"); e = neuf(); e.d.demander("Demande à Claude un titre de film"); dire("repose" in e.R[-1] and "et Gemini" in e.R[-1] and not os.path.exists(M + "/claude.vu"), "Claude laissé tranquille jusqu'à l'heure dite")
mode("agy", "limite"); e = neuf(); e.d.demander("Analyse le cinéma de genre en France"); dire(e.R == ["Voilà mon avis."] and any("Claude revient" in x for x in e.O), "les deux à la limite : GUSTAVE le dit et répond seul", (e.R, e.O))
mode("agy", "ok"); RF.relier("claude"); RF.relier("gemini"); G.regler(renfort_plafond=1); e = neuf(); e.d.demander("Demande à Claude un titre de film"); dire("limite de 1 " in e.R[-1], "plafond du jour respecté"); G.regler(renfort_plafond=0)

# --- autres supports
class Voix(Ecran): voix = True
G.regler(renfort="demande"); e = Voix(); e.d = C.Dialogue(e, moteur=lambda: ("http://127.0.0.1:9", "gustave", "")); e.d.demander("Analyse le cinéma de genre en France"); x = len(e.cartes); e.d.demander("Demande à Claude un titre de film")
dire(not x and e.R[-1] == "Réponse de Claude." and "voix haute" in " ".join(vu("claude")[0]) and B.Oral.voix, "Gustav0 : pas de carte surprise, et une réponse courte quand on demande Claude")
d = B.dialogue({"id": "b", "nom": "Gustav0"}, Voix()); dire(RF.explicite(d, "Demande à Claude un titre de film") is None and RF.au_besoin(d, "Analyse le cinéma français") is None, "boîtier sans droits : il n'utilise pas ton abonnement")
L = [x for x in J.lire(n=80) if x["outil"] == "grande_ia"]; dire(any("Question confiée à Claude" in x["phrase"] for x in L) and any(x["etat"] == "refuse" for x in L), "chaque envoi et chaque refus sont dans le journal")
print("%d échec(s)" % len(rates)); sys.stdout.flush(); os._exit(bool(rates))
