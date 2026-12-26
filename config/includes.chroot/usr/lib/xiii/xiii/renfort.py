# OS XIII — le renfort de GUSTAVE (GC2 à GC6) : une question difficile confiée à Claude, Gemini ou ChatGPT, avec le compte de la personne.
# Aucun mot de passe ni clé ici : on lance le programme officiel de chaque service, tel quel, déjà connecté par sa propre page.
#   Claude : Claude Code (claude -p). Gemini : Antigravity (agy), le seul que Google ouvre aux abonnés Pro et Ultra.
#   ChatGPT : Codex (codex exec), ouvert par OpenAI à tous ses comptes. Perplexity : sa page, ouverte avec la question ; son programme, lui, se paie en crédits.
# On leur confie une question entière et on lit la réponse. Ils ne pilotent jamais les outils de GUSTAVE et ne voient ni fichier, ni message, ni agenda.
# Jamais de crédits : une clé payante ou un dépassement facturé fait arrêter l'échange, et GUSTAVE répond seul.
# Application développée par Matthieu Lamotte.
import base64, os, re, sys, json, time, shutil, signal, tempfile, threading, subprocess
from . import config, effort as EF, registre as J
from .francais import plat

IA = {"claude": ("Claude", "Anthropic", "claude", "Claude Code"), "gemini": ("Gemini", "Google", "agy", "Antigravity"), "chatgpt": ("ChatGPT", "OpenAI", "codex", "Codex")}
PAGES = {"perplexity": ("Perplexity", "https://www.perplexity.ai/search?q="), "chatgpt": ("ChatGPT", "https://chatgpt.com/?q=")}        # sans rien relier : la question s'ouvre sur le site, avec le compte du navigateur
OU = "GUSTAVE › Réglages › Claude, Gemini et ChatGPT"
ETAT = os.path.expanduser("~/.local/share/xiii/gustave/renfort.json")
PLAFOND = 40                                                         # questions par jour, réglable
VOIENT = ("claude", "chatgpt")                                       # à qui l'on peut montrer une image
SILENCE = 180                                                        # secondes sans un mot : on n'attend plus
CONSIGNES = ("Tu réponds à une question transmise par GUSTAVE, l'assistant local d'un ordinateur. Réponds en français, en tutoyant, directement et complètement, sans te présenter. "
             "Tu n'as accès ni aux fichiers ni à l'ordinateur : n'écris aucun fichier, ne lance aucune commande, donne tout dans ta réponse. Si un fait a pu changer, vérifie-le sur le web. Si tu n'es pas sûr, dis-le.")
VOIX = " Ta réponse sera lue à voix haute : trois phrases au plus, sans liste ni mise en forme."

class Pas(Exception):
    """Pas de réponse : pourquoi, et jusqu'à quand laisser cette IA tranquille."""
    def __init__(self, t, repos=0): super().__init__(t); self.repos = repos

# --- les programmes officiels
def programme(k):
    n = IA[k][2]; L = [os.path.expanduser("~/.local/bin/" + n)]         # où l'éditeur le pose, même si le chemin des programmes ne le sait pas encore
    if sys.platform == "win32": L = [L[0] + ".exe", os.path.join(os.environ.get("LOCALAPPDATA", ""), "agy", "bin", n + ".exe"), os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "OpenAI", "Codex", "bin", n + ".exe")]
    return shutil.which(n) or next((p for p in L if os.path.isfile(p) and os.access(p, os.X_OK)), None)

def reglage():
    from . import gustave as G
    r = G.reglage(); q = [x for x in r.get("equipe") or [] if isinstance(x, dict) and x.get("id") in IA and x.get("on")]          # la liste de la personne (equipe.py) a remplacé ce choix : il s'en déduit
    return {"mode": r.get("renfort", "demande") if not r.get("equipe") else "auto" if any(x.get("passe") == "auto" for x in q) else "demande" if q else "non", "ia": [k for k in r.get("renfort_ia", []) if k in IA], "plafond": r.get("renfort_plafond", PLAFOND)}

def actives():
    """Les IA reliées, dans l'ordre voulu par la personne."""
    return [k for k in reglage()["ia"] if programme(k)]

def relier(k, oui=True):
    """Relie ou retire une IA. La connexion du programme officiel, elle, n'est pas touchée."""
    from . import gustave as G
    L = [x for x in reglage()["ia"] if x != k]; G.regler(renfort_ia=L + [k] if oui else L)
    if oui: _noter(k, 0)

def _env(k):
    """Une clé payante posée sur ce PC pour autre chose ne doit pas passer devant le compte."""
    if k == "claude": return {n: v for n, v in os.environ.items() if n not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
    return {n: v for n, v in os.environ.items() if k != "chatgpt" or n not in ("OPENAI_API_KEY", "CODEX_API_KEY", "CODEX_ACCESS_TOKEN", "OPENAI_BASE_URL")}

def compte(k):
    """(connecté avec l'abonnement, phrase à montrer). Interroge le programme : jamais depuis l'interface directement."""
    p = programme(k)
    if not p: return False, "Pas encore installé"
    try: r = subprocess.run({"claude": [p, "auth", "status"], "gemini": [p, "login", "--status"], "chatgpt": [p, "login", "status"]}[k], capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL, env=_env(k))
    except (OSError, subprocess.TimeoutExpired): return False, "%s ne répond pas" % IA[k][3]
    if k == "chatgpt":
        t = r.stdout + r.stderr
        if "API key" in t: return False, "Codex utilise une clé payante, pas votre compte ChatGPT"
        return (True, "Compte ChatGPT connecté") if r.returncode == 0 and "ChatGPT" in t else (False, "Pas encore connecté")
    if k == "gemini": return r.returncode == 0, "Compte Google connecté" if r.returncode == 0 else "Pas encore connecté"
    try: d = json.loads(r.stdout)
    except ValueError: d = {}
    if d.get("authMethod") in ("api_key", "api_key_helper", "third_party"): return False, "Claude Code utilise une clé payante, pas votre abonnement"
    if not d.get("loggedIn"): return False, "Pas encore connecté"
    return True, " · ".join(x for x in ("Abonnement %s" % str(d.get("subscriptionType")).capitalize() if d.get("subscriptionType") else "Abonnement connecté", d.get("email")) if x)

def installer(k):
    """Pose le programme officiel, depuis son éditeur. Rend « » ou la raison de l'échec."""
    if sys.platform == "win32":                                      # l'installateur de l'éditeur, pour ce compte seulement : pas de droits d'administrateur
        try: r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol='Tls12'; irm %s | iex"
                                % {"claude": "https://claude.ai/install.ps1", "gemini": "https://antigravity.google/cli/install.ps1", "chatgpt": "https://chatgpt.com/codex/install.ps1"}[k]], capture_output=True, text=True, timeout=1200, env=dict({n: v for n, v in os.environ.items() if n.upper() != "PSMODULEPATH"}, CODEX_NON_INTERACTIVE="1")); print("renfort :", (r.stdout + r.stderr)[-1500:], file=sys.stderr); r = r.returncode
        except (OSError, subprocess.TimeoutExpired): r = 1
        if programme(k): r = 0                                       # il signale parfois un simple avertissement comme une erreur
    elif k == "claude":                                              # dépôt d'Anthropic, déjà connu de l'OS
        r = subprocess.run(["pkexec", "sh", "-c", "apt-get update && apt-get install -y --no-install-recommends claude-code"], capture_output=True, text=True).returncode
    else:
        d = tempfile.mkdtemp(prefix="xiii-")
        try:
            r = subprocess.run(["curl", "-fsSL", "--proto", "=https", "--proto-redir", "=https", "-o", d + "/pose.sh", "https://antigravity.google/cli/install.sh" if k == "gemini" else "https://chatgpt.com/codex/install.sh"], timeout=60).returncode or \
                subprocess.run(["bash", d + "/pose.sh"] + (["--skip-aliases", "--skip-path"] if k == "gemini" else []), env=dict(os.environ, CODEX_NON_INTERACTIVE="1"), capture_output=True, stdin=subprocess.DEVNULL, timeout=900).returncode
        except (OSError, subprocess.TimeoutExpired): r = 1
        finally: shutil.rmtree(d, ignore_errors=True)
    return "" if not r and programme(k) else "Installation impossible. Vérifiez la connexion Internet, puis réessayez."

def connecter(k):
    """Ouvre la connexion officielle : la page du service dans le navigateur, et une petite fenêtre au cas où elle donne un code à recopier."""
    cmd = '"$0" auth login --claudeai' if k == "claude" else '"$0" login'
    dit = "Connexion à %s, par %s.\\nUne page s'ouvre dans votre navigateur : identifiez-vous comme d'habitude.\\nGUSTAVE ne voit ni votre mot de passe ni le code.\\n\\n" % (IA[k][0], IA[k][3])
    return subprocess.Popen(["foot", "--app-id=fr.xiii.connexion", "--title=Connexion à " + IA[k][0], "sh", "-c", 'printf "%b" "$1"; ' + cmd + ' || { printf "\\nLa connexion n\'a pas abouti. Entrée pour fermer. "; read x; }', programme(k), dit], start_new_session=True)

PAGES_OFFICIELLES = re.compile(r"https://(?:claude\.ai|claude\.com|platform\.claude\.com|console\.anthropic\.com|accounts\.google\.com|auth\.openai\.com|antigravity\.google|auth\.antigravity\.google)/[^\s\x1b\x07\"'<>]+")
class Connexion:
    """La même connexion officielle, sans terminal : le programme du service ouvre sa page dans le navigateur. S'il demande un code affiché par cette page, la personne le recopie
    dans GUSTAVE, qui le lui passe tel quel sans le garder. etat : ouvre, attend, verifie, fini, rate."""
    def __init__(self, k, fini=None):
        self.k, self.fini, self.url, self.etat, self.dit, self.texte = k, fini, "", "ouvre", "", ""; p = programme(k)
        if not p: self.etat, self.dit = "rate", "%s n'est pas installé" % IA[k][3]; return
        self.p = subprocess.Popen([p, "auth", "login", "--claudeai"] if k == "claude" else [p, "login"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True, env=_env(k))
        threading.Thread(target=self._lire, daemon=True).start()

    def _lire(self):
        while True:
            try: b = os.read(self.p.stdout.fileno(), 4096)
            except OSError: break
            if not b: break
            self.texte = (self.texte + b.decode("utf-8", "replace"))[-20000:]; m = PAGES_OFFICIELLES.search(self.texte)
            if m and self.texte[m.end():m.end() + 1] and self.etat == "ouvre": self.url, self.etat = m.group(0), "attend"
        self._attendre()

    def _attendre(self):
        try: self.p.wait(900)
        except subprocess.TimeoutExpired: self.annuler()
        if self.etat == "rate": return
        self.etat = "verifie"; ok, t = compte(self.k)
        if ok: relier(self.k)
        self.etat, self.dit = ("fini", t) if ok else ("rate", t if t != "Pas encore connecté" else "La connexion n'a pas abouti. Recommence, et va jusqu'au bout de la page.")
        self.texte = ""; self.fini and self.fini(ok)

    def code(self, c):
        """Le code affiché par la page officielle, passé au programme officiel."""
        c = str(c).strip()
        if self.k != "claude" or self.etat != "attend" or not re.fullmatch(r"[\w.~#/+=-]{4,2000}", c): return False
        try: self.p.stdin.write(c.encode() + b"\n"); self.p.stdin.flush()
        except OSError: return False
        self.etat = "verifie"; return True

    def annuler(self):
        self.etat, self.dit = "rate", "Connexion annulée"
        try: os.killpg(self.p.pid, signal.SIGTERM)
        except (OSError, AttributeError): pass

# --- pour la page de GUSTAVE (l'application Windows, et tout PC sans les Paramètres d'OS XIII)
_cours = {}; _comptes = {}                                           # ia : ce qui est en cours ; dernier état connu du compte
def panneau(frais=False):
    """Où en est chaque IA, pour la page. L'état du compte se redemande au plus une fois par minute."""
    R = []
    for k, (nom, _e, _c, prog) in IA.items():
        p = programme(k); x = _cours.get(k); c = x if isinstance(x, Connexion) else None; t = _comptes.get(k)
        if p and not x and (frais or not t or time.time() - t[0] > 60): t = _comptes[k] = (time.time(), *compte(k))
        R.append({"ia": k, "nom": nom, "programme": prog, "installe": bool(p), "installation": x == "pose", "connecte": bool(p and t and t[1]), "dit": "" if not p or not t else t[2], "relie": k in reglage()["ia"], "repos": heure(repos(k)) if repos(k) else "",
                  "connexion": {"etat": c.etat, "url": c.url, "dit": c.dit, "code": k == "claude"} if c else None, "erreur": x[1] if isinstance(x, tuple) else ""})
    from . import aiguillage as AG, avec_claude as AC
    return dict(reglage(), jauge=AG.jauge(), reserve=AG.reserve(), modeles=AC.MODELES, modele=AC.modele(), ia=R, premier=(reglage()["ia"] or [""])[0], aujourdhui=aujourdhui())

def ordonner(faire, k="", valeur=None):
    """Une demande de la page. Lève ValueError si elle n'a pas de sens."""
    from . import gustave as G
    if faire == "regler":
        if k == "mode" and valeur in ("demande", "auto", "non"): return G.regler(renfort=valeur)
        if k == "plafond" and valeur in (0, 10, 20, 40, 100): return G.regler(renfort_plafond=valeur)
        if k == "reserve":
            from . import aiguillage as AG
            if valeur in AG.RESERVES: return G.regler(auto_reserve=valeur)
        if k == "modele" and valeur in ("opus", "sonnet", "haiku"): return G.regler(claude_modele=valeur)
        raise ValueError("Réglage inconnu")
    if k not in IA: raise ValueError("IA inconnue")
    x = _cours.get(k)
    if faire == "installer":
        if x == "pose": return
        _cours[k] = "pose"
        def poser(): r = installer(k); _cours[k] = ("rate", r) if r else None; _comptes.pop(k, None)
        threading.Thread(target=poser, daemon=True).start()
    elif faire == "connecter":
        if isinstance(x, Connexion) and x.etat in ("ouvre", "attend", "verifie"): x.annuler()
        _comptes.pop(k, None); _cours[k] = Connexion(k, lambda ok: ok and _cours.pop(k, None))
    elif faire == "code":
        if not isinstance(x, Connexion) or not x.code(valeur or ""): raise ValueError("Ce code n'a pas la bonne forme, ou la connexion est déjà finie")
    elif faire == "annuler": isinstance(x, Connexion) and x.annuler(); _cours.pop(k, None)
    elif faire in ("relier", "retirer"): relier(k, faire == "relier")
    elif faire == "premier": relier(k, False); G.regler(renfort_ia=[k] + reglage()["ia"])
    else: raise ValueError("Demande inconnue")

# --- mesure et repos
_verrou = threading.Lock()
def _etat():
    try: e = json.load(open(ETAT))
    except (OSError, ValueError): e = {}
    if e.get("jour") != time.strftime("%Y-%m-%d"): e.update(jour=time.strftime("%Y-%m-%d"), n=0)
    return e

def limites(): x = _etat().get("limites"); return x if isinstance(x, dict) else {}
def _temps(t): return t / 1000 if t > 1e11 else t                     # selon les versions, en secondes ou en millièmes
def _jauger(i):
    """Ce que Claude Code annonce de la limite de l'abonnement, à chaque réponse : la part déjà consommée de la session de cinq heures et de la semaine."""
    W = i.get("unifiedWindows"); W = W if isinstance(W, dict) else {i.get("rateLimitType"): i}
    N = {k: {"part": round(min(1, max(0, x["utilization"])), 3), "reset": _temps(x["resetsAt"])} for k, x in W.items() if k in ("five_hour", "seven_day") and isinstance(x, dict) and all(isinstance(x.get(c), (int, float)) for c in ("utilization", "resetsAt"))}
    if not N: return
    with _verrou:
        e = _etat(); e["limites"] = dict(e.get("limites") or {}, **N); os.makedirs(os.path.dirname(ETAT), exist_ok=True); config.ecrire_json(ETAT, e, 0o600)

def aujourdhui(): return _etat()["n"]

def _noter(k, repos=None):
    """Une question de plus, ou l'heure à laquelle cette IA redevient disponible."""
    with _verrou:
        e = _etat()
        if repos is None: e["n"] += 1
        else: e.setdefault("repos", {})[k] = repos
        os.makedirs(os.path.dirname(ETAT), exist_ok=True); config.ecrire_json(ETAT, e, 0o600)

def repos(k):
    t = _etat().get("repos", {}).get(k, 0); return t if t > time.time() else 0

def heure(t): return time.strftime("%H h %M" if time.strftime("%j", time.localtime(t)) == time.strftime("%j") else "le %d/%m à %H h %M", time.localtime(t))

# --- l'échange
SANS = ("shell_tool", "unified_exec", "apps", "plugins", "hooks", "view_image", "computer_use", "browser_use", "browser_use_external", "in_app_browser", "image_generation", "goals")
INTERDIT = ("command_execution", "file_change", "mcp_tool_call", "collab_tool_call")
def _commande(k, p, voix, image=None, niveau="", projet="", avec=None, modele="", dessin=False):
    c = CONSIGNES + (VOIX if voix else "")
    if avec:                                                         # « Claude répond » (avec_claude.py) : toute la conversation, avec les outils de GUSTAVE et rien d'autre de ce PC
        a = avec; natifs = (["Read", "Grep", "Glob"] + ([] if a["lecture"] else ["Edit", "Write"]) if a["projet"] else []) + (["WebSearch"] if a["web"] else [])
        return [p, "-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--model", a["modele"], "--append-system-prompt-file" if a["projet"] else "--system-prompt-file", a["consignes"], "--mcp-config", a["outils"], "--strict-mcp-config",
                "--tools", ",".join(natifs), "--allowedTools", ",".join(["mcp__gustave"] + [x for x in natifs if x not in ("Edit", "Write")]), "--disallowedTools", "Read(**/.env*),Read(**/*.pem),Read(**/*.key)", "--permission-mode", "acceptEdits" if a["projet"] else "dontAsk", "--setting-sources", "", "--disable-slash-commands",
                *(["--no-session-persistence"] if a["sans_trace"] else ["--resume", a["fil"]] if a["reprise"] else ["--session-id", a["fil"]]), *(["--effort", EF.EN_LIGNE[niveau]] if niveau else [])], lambda q: q
    if k == "claude" and projet:                                     # un chantier : il lit et change les fichiers de ce dossier, sans commande, sans Git, sans réglage venu du projet
        return [p, "-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--model", "sonnet", "--append-system-prompt", "Réponds en français, en tutoyant, sans te présenter.", "--tools", "Read,Grep,Glob,Edit,Write", "--allowedTools", "Read,Grep,Glob", "--disallowedTools", "Read(**/.env*),Read(**/*.pem),Read(**/*.key)",
                "--permission-mode", "acceptEdits", "--strict-mcp-config", "--setting-sources", "", "--disable-slash-commands", "--no-session-persistence", *(["--effort", EF.EN_LIGNE[niveau]] if niveau else [])], lambda q: q
    if k == "claude":
        return [p, "-p", *(["--input-format", "stream-json"] if image else []), "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--model", modele or "sonnet", "--system-prompt", c, "--tools", "WebSearch", "--allowedTools", "WebSearch",
                "--permission-mode", "dontAsk", "--strict-mcp-config", "--setting-sources", "", "--disable-slash-commands", "--no-session-persistence", *(["--effort", EF.EN_LIGNE[niveau]] if niveau else [])], \
            lambda q: q if not image else json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": base64.b64encode(image).decode()}}, {"type": "text", "text": q}]}}, ensure_ascii=False) + "\n"
    if k == "chatgpt":                                               # sans commandes, ni fichiers, ni applis reliées au compte : il ne lui reste que la recherche web
        return [p, "exec", "--json", "--ephemeral", "--ignore-user-config", "--ignore-rules", "--skip-git-repo-check", "--no-read-memories", "--no-subagents", "-s", "read-only", "--web-search", "live"] \
            + (["-m", modele] if modele else []) + (["-c", 'model_reasoning_effort="%s"' % EF.CODEX[niveau]] if niveau else []) + [x for f in SANS if not (dessin and f == "image_generation") for x in ("--disable", f)] + (["--enable", "image_generation"] if dessin else []) + (["--image", image] if image else []) + ["-"], lambda q: q if dessin else c + "\n\n" + q
    s = {"useG1Credits": False, "toolPermission": "strict", "allowNonWorkspaceAccess": False, "permissions": {"deny": ["command(*)", "read_file(*)", "write_file(*)", "execute_url(*)", "mcp(*)"]}}
    return [p, "--input-format", "stream-json", "--output-format", "stream-json", "--disable-slash-commands", "--settings", json.dumps(s)] + (["--model", modele] if modele else []), \
        lambda q: json.dumps({"event": "user", "message": {"content": q if dessin else c + "\n\n" + q}}, ensure_ascii=False) + "\n"

LIMITE = re.compile(r"limit|quota|exhaust|resource_exhausted|credit", re.I)
COMPTE = re.compile(r"log ?in|logged|authenticat|sign ?in|oauth|expired|credential", re.I)
def _raison(k, t):
    n = IA[k][0]
    if LIMITE.search(t): return Pas("La limite de ton abonnement %s est atteinte pour le moment" % n, time.time() + 3600)
    if COMPTE.search(t): return Pas("%s demande de se reconnecter : %s" % (n, OU), time.time() + 900)
    return Pas("%s n'a pas répondu (%s)" % (n, re.sub(r"\s+", " ", t).strip()[:120] or "sans raison donnée"))

AVEC_ENV = {"ENABLE_TOOL_SEARCH": "false", "MCP_TIMEOUT": "30000", "MCP_TOOL_TIMEOUT": "43200000", "CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT": "43200000"}        # une carte « Autoriser » peut attendre longtemps
def _suivre_claude(m, avec):
    """Ce que Claude dit et fait en cours de route : la personne le voit, et GUSTAVE saura le reprendre."""
    for b in (m.get("message") or {}).get("content") or []:           # le texte arrive avant l'outil qu'il annonce : on ne sait qu'après si c'était la réponse ou une étape
        if avec["attente"] and (b.get("type") == "tool_use" or b.get("type") == "text"): avec["dit"](avec["attente"].pop())
        if b.get("type") == "text" and str(b.get("text") or "").strip(): avec["dits"].append(b["text"].strip()); avec["attente"].append(b["text"].strip())
        if b.get("type") != "tool_use" or str(b.get("name")).startswith("mcp__"): continue
        a = b.get("input") or {}; f = os.path.relpath(str(a.get("file_path") or avec["ou"]), avec["ou"]).replace("\\", "/"); n = b["name"]
        t = {"Read": "Claude lit %s" % f, "Edit": "Claude modifie %s" % f, "Write": "Claude écrit %s" % f, "Grep": "Claude cherche « %s »" % str(a.get("pattern", ""))[:80], "Glob": "Claude cherche les fichiers %s" % str(a.get("pattern", ""))[:80], "WebSearch": "Claude cherche sur Internet : %s" % str(a.get("query", ""))[:120]}.get(n)
        if t: avec["outil"](t); n in ("Edit", "Write") and avec["journal"].append(t.replace("Claude modifie", "Fichier modifié :").replace("Claude écrit", "Fichier écrit :"))

class _Prise:
    """Ce que le bouton Arrêter coupe : ici un programme, pas une connexion."""
    def __init__(self, p): self.p = p
    def shutdown(self, _h=0):
        try: os.killpg(self.p.pid, signal.SIGTERM)
        except OSError: pass

def echanger(k, question, flux=None, arret=None, voix=False, image=None, niveau="", projet="", avec=None, modele="", dessin=None):
    """La réponse de cette IA, lue au fil de l'eau. Lève Pas si elle ne vient pas. image : un PNG montré avec la question (Claude et ChatGPT).
    modele : l'un de ceux que propose son programme. dessin : une liste, où l'on range le numéro de l'échange pour retrouver l'image qu'il crée."""
    prog = programme(k)
    if not prog: raise Pas("%s n'est pas installé : %s" % (IA[k][3], OU))
    d = tempfile.mkdtemp(prefix="xiii-renfort-"); vue = None
    if image and k == "chatgpt":                                     # il ne prend une image que dans un fichier : effacé avec le dossier
        vue = os.path.join(d, "vue.png")
        with open(vue, "wb") as f: f.write(image)
    cmd, forme = _commande(k, prog, voix, vue or (image if k == "claude" else None), niveau, projet, avec, modele, dessin is not None)        # dossier vide : rien à lire autour, aucune consigne de projet
    err = tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace")
    try: p = subprocess.Popen(cmd, cwd=projet or (avec["ou"] if avec else d), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err, text=True, encoding="utf-8", errors="replace", start_new_session=True, env=dict(_env(k), **(AVEC_ENV if avec else {})))
    except OSError as e: err.close(); shutil.rmtree(d, ignore_errors=True); raise Pas("%s ne se lance pas (%s)" % (IA[k][3], e.strerror))
    prise = _Prise(p); vu = [time.time()]; fini = threading.Event(); muet = []
    def veiller():
        while not fini.wait(2):
            if avec and avec["occupe"](): vu[0] = time.time()           # une carte attend la personne, ou un outil travaille
            if time.time() - vu[0] > (SILENCE if not projet and not avec else 900): muet.append(1); prise.shutdown(); return
    threading.Thread(target=veiller, daemon=True).start()
    if arret is not None:
        arret.prise = prise
        if arret.is_set(): prise.shutdown()
    texte, fin, stop = "", None, None
    try:
        try: p.stdin.write(forme(question)); p.stdin.close()         # par l'entrée, pas en argument : les arguments se lisent dans la liste des processus
        except OSError: pass
        for l in p.stdout:
            vu[0] = time.time()
            try: m = json.loads(l)
            except ValueError: continue
            if not isinstance(m, dict): continue
            t = m.get("type") or m.get("event")
            if dessin is not None:
                x = next((str(m[c]) for c in ("thread_id", "conversation_id", "conversationId", "session_id") if m.get(c)), "") or next((str(m["init"][c]) for c in ("conversation_id", "conversationId") if isinstance(m.get("init"), dict) and m["init"].get(c)), "")
                if re.fullmatch(r"[\w-]{8,80}", x) and x not in dessin: dessin.append(x)
            if k == "claude":
                i = m.get("rate_limit_info") or {}
                if i: _jauger(i)
                if t == "system" and m.get("subtype") == "init" and m.get("apiKeySource") not in (None, "none", "oauth"):
                    stop = Pas("Claude Code utiliserait une clé payante au lieu de ton abonnement : je n'ai rien envoyé", time.time() + 900)
                elif i.get("isUsingOverage") or i.get("status") == "rejected":
                    a = i.get("resetsAt"); a = _temps(a) if isinstance(a, (int, float)) else a; stop = Pas("La limite de ton abonnement Claude est atteinte. J'arrête là pour ne pas utiliser de crédits payants", a if isinstance(a, (int, float)) and a > time.time() else time.time() + 3600)
                elif t == "stream_event" and not m.get("parent_tool_use_id"):
                    e = m.get("event") or {}; x = (e.get("delta") or {}).get("text")
                    if e.get("type") == "message_start": texte = ""
                    if x: texte += x; flux and flux(texte)
                    elif avec and (e.get("delta") or {}).get("type") == "thinking_delta": avec["etat"]("Claude réfléchit")
                elif avec and t == "assistant" and not m.get("parent_tool_use_id"): _suivre_claude(m, avec); texte = "" if any(b.get("type") == "tool_use" for b in (m.get("message") or {}).get("content") or []) else texte
                elif t == "result": fin = m
            elif k == "chatgpt":
                i = m.get("item") or {}
                if i.get("type") in INTERDIT: stop = Pas("ChatGPT a voulu agir sur l'ordinateur au lieu de répondre. J'ai arrêté l'échange", time.time() + 900)
                elif i.get("type") == "agent_message" and i.get("text"): texte = i["text"]; flux and flux(texte)
                elif t in ("turn.completed", "turn.failed", "error"): fin = m if t != "error" or not fin else fin
            else:
                x = m.get("step_update") if isinstance(m.get("step_update"), dict) else m
                if t == "step_update" and x.get("step_type") == "agent_response" and x.get("text_delta"): texte += x["text_delta"]; flux and flux(texte)
                elif t == "result": fin = m.get("result") if isinstance(m.get("result"), dict) else m
            if stop: prise.shutdown(); raise stop
        p.wait(10)
    except subprocess.TimeoutExpired: prise.shutdown()
    finally:
        fini.set()
        if p.poll() is None: prise.shutdown()
        try: p.wait(5)
        except subprocess.TimeoutExpired: p.kill(); p.wait()
        p.stdout.close(); err.seek(0); e = err.read()[-600:]; err.close(); shutil.rmtree(d, ignore_errors=True)
    if arret is not None and arret.is_set(): return ""
    if muet: raise Pas("%s ne répond plus" % IA[k][0])
    if k == "claude":
        if fin and not fin.get("is_error") and str(fin.get("result") or "").strip(): return str(fin["result"]).strip()
        raise _raison(k, str((fin or {}).get("result") or "") or e)
    if k == "chatgpt":
        if fin and fin.get("type") == "turn.completed" and (texte.strip() or dessin): return texte.strip()
        raise _raison(k, str(((fin or {}).get("error") or {}).get("message") or (fin or {}).get("message") or "") or e)
    if fin and fin.get("status") in (None, "SUCCESS") and not fin.get("error") and str(fin.get("response") or texte).strip(): return str(fin.get("response") or texte).strip()
    raise _raison(k, "quota" if p.returncode == 3 else json.dumps(fin.get("error"), ensure_ascii=False) if fin and fin.get("error") else e)

# --- leurs modèles, et leurs images
_modeles = {}
def modeles(k):
    """[(identifiant, nom)] : ce que le programme officiel propose à ce compte, lu sur ce PC. Les noms changent souvent : rien n'est écrit d'avance ici."""
    t, L = _modeles.get(k, (0, []))
    if time.time() - t < 900: return L
    L = []
    try:
        if k == "chatgpt":
            d = json.load(open(os.path.join(os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex"), "models_cache.json"), encoding="utf-8"))
            for x in d.get("models") or []:
                i = str(x.get("slug") or x.get("id") or "")
                if re.fullmatch(r"[\w.:/-]{2,80}", i) and x.get("visibility") not in ("hide", "hidden", "none"): L.append((i, str(x.get("display_name") or i)[:60]))
        elif k == "gemini" and programme(k):
            for l in subprocess.run([programme(k), "models"], capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL, env=_env(k)).stdout.splitlines():
                l = re.sub(r"\x1b\[[0-9;]*m", "", l).strip(" *•-\t"); i = l.split()[0] if l.split() else ""
                if re.fullmatch(r"[a-z][\w.:/-]*-[\w.:/-]*", i): L.append((i, i))
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError): pass
    _modeles[k] = (time.time(), L[:30]); return L[:30]

DESSINER = """Crée une seule image avec ton outil de création d'image. Une seule fois, sans rien d'autre : ni commande, ni fichier, ni recherche. Laisse l'image là où l'outil la range, et réponds seulement « fait ».
N'y mets pas de texte, sauf si la demande en donne un entre guillemets.

L'image :
"""
def _rangees(k):
    """Où le programme officiel pose les images qu'il crée."""
    return os.path.join(os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex"), "generated_images") if k == "chatgpt" else os.path.expanduser("~/.gemini/antigravity-cli/brain")
def imager(k, demande, arret=None, dire=lambda t: None, modele=""):
    """Une image créée par ChatGPT ou Gemini, avec l'abonnement. Rend son chemin, rangée dans Images/GUSTAVE. Lève Pas."""
    from . import images as IM
    if k not in ("chatgpt", "gemini"): raise Pas("%s ne crée pas d'image" % IA[k][0])
    if reglage()["plafond"] and aujourdhui() >= reglage()["plafond"]: raise Pas("Tu as atteint ton plafond de %d questions par jour aux autres IA" % reglage()["plafond"])
    r = IM.refus(demande)
    if r: raise Pas(r)
    t0 = time.time() - 2; F = []; dire("%s dessine" % IA[k][0]); _noter(k)
    try: echanger(k, DESSINER + demande, None, arret, modele=modele, dessin=F)
    except Pas as e:
        if e.repos: _noter(k, e.repos)
        raise
    if arret is not None and arret.is_set(): raise Pas("Arrêté")
    d = _rangees(k); D = [os.path.join(d, x) for x in F if os.path.isdir(os.path.join(d, x))] or ([d] if os.path.isdir(d) else [])
    L = sorted((os.path.getmtime(p), p) for x in D for c, _d, fs in os.walk(x) for f in fs if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")) and not f.startswith("preview-") for p in [os.path.join(c, f)] if os.path.getmtime(p) >= t0)
    if not L: raise Pas("%s n'a pas rendu d'image" % IA[k][0])
    return IM.ranger(L[-1][1], demande)

# --- quand demander
_Q = r"(claude|gemini|(?:chat ?)?gpt|perplexity|(?:la |une )?grande ia|une ia plus (?:puissante|forte))"
EXPLICITE = re.compile(r"\W*(?:gustave\W+)?(?:(?:est-ce que )?tu peux |peux[- ]tu |j'aimerais que tu |je veux que tu )?(?:demande[rs]?|pose[rs]?(?: (?:la|cette|ma) question)?|interroge[rs]?|consulte[rs]?)(?:[- ](?:le|la|lui))?(?: donc| aussi| plutot)?(?: a| aupres de)? " + _Q + r"\b(.*)", re.S)
AVEC = re.compile(r"\W*(?:gustave\W+)?(?:avec|via|par) " + _Q + r" ?[,:](?! ?(?:on|nous|je|j'|il|elle|c'est) )(.*)", re.S)
ET_LUI = re.compile(r"\W*(?:et |alors |mais )?(?:(?:qu'en|que|qu'est-ce qu'en) (?:pense|dit|dirait) " + _Q + r"|" + _Q + r",? (?:il |elle |lui )?(?:en )?(?:pense|dit|dirait)[ -]?(?:t-il |il )?(?:quoi)?|(?:et|et avec) " + _Q + r")\W*")
DIFFICILE = re.compile(r"\b(?:analyse\w*|argument\w*|critique[rsz]?|strateg\w+|synopsis|scenario|note d'intention|contrat|business ?plan|dossier de (?:production|presentation|subvention|financement)|demontre\w*|prouve\w*|raisonne\w*"
                       r"|etape par etape|en detail|approfondi\w*|algorithme\w*|optimise\w*|script (?:python|bash|shell)|programme (?:python|qui)|plan (?:d'action|de financement|de communication|detaille)|pour et (?:le )?contre|avantages et (?:les )?inconvenients"
                       r"|compar(?:e|er|aison)\b.{0,80}\b(?:et|ou|avec|entre)|quelle (?:est )?la meilleure (?:facon|strategie|solution|approche)|pitch|brainstorm\w*|trouve(?:-| )moi (?:\w+ )?(?:idees|concepts|titres))\b")
IGNORE = re.compile(r"\bje (?:ne |n')(?:sais|connais|trouve) (?:pas|rien)|\bje ne suis pas (?:sur|certain|capable)|\bje n'ai (?:pas|aucune) (?:trouve|information|assez|connaissance|reponse)|\bje ne (?:peux|dispose) pas (?:repondre|d'information)")
SUITE = re.compile(r"\W*(?:et|mais|donc|alors|plus|en plus|resume|raccourci\w*|developpe|continue|pourquoi|explique|reecri\w*|refais|tradui\w*|change|ajoute|enleve|remplace|precise|garde|donne|fais)\b|.*\b(?:ca|cela|ta reponse|ton (?:texte|idee|plan|avis)|la (?:premiere|deuxieme|derniere)|le (?:premier|deuxieme|dernier))\b", re.S)
PERSO = re.compile(r"[\w.+-]+@[\w-]+\.\w+|\b(?:\d[ .-]?){9,}\d\b|\b[a-z]{2}\d{2}(?: ?\w{4}){3,}"
                   r"|\b(?:mots? de passe|mdp|codes? (?:pin|secret|d'acces)|iban|rib|carte bancaire|salaires?|impots?|dettes?|banque|securite sociale|passeport|medecin|maladie|sante|ordonnance|traitement|diagnostic|psy\w*"
                   r"|(?:mon|ma|mes|son|sa|ses|leur|leurs) (?:adresse|telephone|numero|mails?|messages?|courriers?|agenda|contacts?|rendez-vous|rdv|fichiers?|documents?))\b")

def _complet(d): return any(o[0] == "retenir" for o in d.outils)     # le GUSTAVE de la personne ; pas un boîtier sans droits, ni l'atelier

def _fil(d):
    """Les échanges déjà faits avec une grande IA juste avant, et eux seuls : le reste de la conversation ne part pas."""
    L = []; M = [m for m in d.messages[1:-1] if m["role"] in ("user", "assistant") and m.get("content")]
    while len(M) > 1 and M[-1].get("renfort") and M[-2]["role"] == "user" and len(L) < 3: L.insert(0, (_nue(M[-2]["content"]) or M[-2]["content"], M[-1]["content"])); M = M[:-2]
    return L

def _separer(texte):
    """« Demande à Claude d'écrire un pitch » : ("claude", "écrire un pitch"). « Et Gemini ? » : ("gemini", ""). None si aucune grande IA n'est demandée."""
    p = plat(texte); m = EXPLICITE.match(p) or AVEC.match(p)
    if not m:
        m = ET_LUI.fullmatch(p); g = next((g for g in m.groups() if g), "") if m else ""; return ({"chat gpt": "chatgpt", "gpt": "chatgpt"}.get(g, g), "") if m else None
    q = re.sub(r"^[\s,:;.!?-]*(?:(?:de |d['’]|pour )(?=\w+(?:er|ir|re)\b))?", "", texte[m.start(2):]).strip()
    return {"chat gpt": "chatgpt", "gpt": "chatgpt"}.get(m.group(1), m.group(1)), q if len(re.findall(r"\w+", q)) > 1 else ""

def voulu(d, texte):
    """(ia ou « », question) si la personne demande elle-même une grande IA, sinon None."""
    v = _separer(texte)
    if not v: return None
    q = v[1] or next((x for x in map(_nue, (m["content"] for m in reversed(d.messages[1:-1]) if m["role"] == "user" and m.get("content"))) if x), "")        # sinon, la dernière vraie question
    return (v[0] if v[0] in IA or v[0] in PAGES else "", q) if q else None

def _nue(texte):
    v = _separer(texte); return v[1] if v else texte

def _outil(d, voix, image=None):
    n = d.niveau if getattr(d, "niveau_de", "") in ("dit", "choisi") else ""        # en Auto, chaque IA garde son propre réglage
    def f(question, ia): return echanger(ia, question, d.ecran.flux, d.arret, voix, **({"image": image} if image else {}), **({"niveau": n} if n else {}))
    return ("grande_ia", "Confie une question à une grande IA.", {"properties": {}, "required": []}, False, f)

def confier(d, question, ordre, carte, pourquoi="", image=None):
    """Pose la question à la première IA disponible. carte : montrer d'abord ce qui part. Rend (réponse ou None, raison)."""
    raison = ""; voix = getattr(d.ecran, "voix", False); fil = _fil(d)
    if aujourdhui() >= reglage()["plafond"] > 0: return None, "Tu as atteint ton plafond de %d questions par jour aux grandes IA. Il se règle ici : %s" % (reglage()["plafond"], OU)
    envoi = ("Échanges précédents, pour le contexte :\n" + "\n".join("Question : %s\nRéponse : %s" % (a, b[:3000]) for a, b in fil) + "\n\nNouvelle question :\n" if fil else "") + question
    for k in ordre:
        if repos(k): raison = "%s se repose jusqu'à %s" % (IA[k][0], heure(repos(k))); continue
        def montrer(phrase):
            avant = d.toujours
            ok = d.ecran.autoriser("Demander à %s ?\n%sPart chez %s, avec ton abonnement%s :\n%s" % (IA[k][0], pourquoi, IA[k][1], (", à la suite de vos échanges" if fil else "") + (", avec l'image de ce que tu as à l'écran" if image and k in VOIENT else ""), question if len(question) < 1500 else question[:1500] + " […] (%d caractères en tout)" % len(question)))
            if d.toujours and not avant: d.toujours = avant; d.renfort_ok = True        # « ne plus demander » vaut ici pour les grandes IA, pas pour les fichiers
            return ok
        issue = {}; o = _outil(d, voix, image if k in VOIENT else None)
        def f(question, ia, g=o[4]):
            _noter(ia)
            try: issue["r"] = g(question, ia)
            except Pas as e:
                issue["e"] = str(e)
                if e.repos: _noter(ia, e.repos)
                raise
            return issue["r"]
        r = J.executer(o[:4] + (f,), {"question": envoi, "ia": k}, "Question confiée à %s : %s" % (IA[k][0], re.sub(r"\s+", " ", question)[:160]), montrer if carte and not (getattr(d, "renfort_ok", False) and not PERSO.search(plat(question))) else None, d.ecran.outil, d.lot)[0]
        if r is None: return None, "refus"
        if d.arret.is_set(): return "", ""
        if issue.get("r"): d.renfort = k; return issue["r"], ""
        raison = issue.get("e") or r.removeprefix("Erreur : ")
    return None, raison

def ouvrir_page(d, k, question):
    """Sans programme gratuit à lui parler, on ouvre sa page avec la question : elle part avec le compte du navigateur. Personne ne lit cette page à la place de la personne."""
    import urllib.parse
    from . import distance, regard, systeme as S
    nom, u = PAGES[k]; u += urllib.parse.quote(question[:3000])
    if getattr(d.ecran, "voix", False): return "%s se pose depuis un ordinateur. Demande-le à Claude ou à Gemini, ou ouvre GUSTAVE sur ton PC." % nom
    ici = not isinstance(d.ecran, distance.Fil) or isinstance(d.ecran, regard.FilRapide) or sys.platform == "win32"          # au téléphone, la page s'ouvrirait sur le PC resté à la maison
    if PERSO.search(plat(question)) and not d.ecran.autoriser("Ouvrir cette question dans %s ?\nCette question semble personnelle.\n%s" % (nom, question[:1500])): return "D'accord, je n'ai rien envoyé."
    suite = " Une fois la réponse affichée, fais Ctrl + Alt + G et dis « résume cette page » : je la lirai avec toi."
    if not ici: return "[Pose ta question dans %s](%s), avec ton compte." % (nom, u)
    o = ("ouvrir_page", "Ouvre une page.", {"properties": {}, "required": []}, False, lambda page: (S.detacher(["xdg-open", page]), "ouvert")[1])
    r = J.executer(o, {"page": u}, "Question ouverte dans %s : %s" % (nom, re.sub(r"\s+", " ", question)[:160]), None, d.ecran.outil, d.lot)[0]
    if r != "ouvert": return "Je n'ai pas pu ouvrir la page. [La voici](%s)." % u
    return "Ta question est ouverte dans %s, avec ton compte.%s" % (nom, suite) + ("" if k != "chatgpt" else " Pour que je lui parle directement, relie ChatGPT : %s." % OU)

def explicite(d, texte):
    """« Demande à Claude… » : la réponse, ou la raison pour laquelle elle ne vient pas. None si ce n'est pas ça."""
    if not _complet(d): return None
    v = voulu(d, texte)
    if not v: return None
    ia, q = v; A = actives()
    if ia in PAGES and ia not in A: return ouvrir_page(d, ia, q)
    if ia and ia not in A or not A:
        if ia and not A and not re.search(r"\b(?:gemini|ia)\b", plat(texte)) and not programme("claude"): return None        # « demande à Claude s'il vient » : ici, Claude est peut-être quelqu'un
        return "%s n'est pas encore relié. Ça se fait en deux clics, avec ton abonnement : %s." % (IA[ia][0] if ia else "Aucune grande IA", OU)
    r, raison = confier(d, q, [ia] if ia else A, bool(PERSO.search(plat(q))), "Cette question semble personnelle.\n")
    if r is not None: return r
    if raison == "refus": return "D'accord, je n'ai rien envoyé."
    autre = next((k for k in A if k != ia and not repos(k)), None)
    return raison + "." + (" Dis « et %s ? » pour lui poser la même question." % IA[autre][0] if ia and autre else "")

def au_besoin(d, texte, faible=""):
    """La réponse d'ici est trop faible : les IA placées après GUSTAVE dans la liste de la personne essaient (equipe.py). None : il répond seul."""
    if not faible: return None                                       # le choix se fait avant de répondre, dans equipe.mener
    from . import equipe
    return equipe.secours(d, texte, faible)
