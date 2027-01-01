# OS XIII — le renfort de GUSTAVE (GC2 à GC6) : une question difficile confiée à Claude, Gemini ou ChatGPT, avec le compte de la personne.
# Aucun mot de passe ni clé ici : on lance le programme officiel de chaque service, tel quel, déjà connecté par sa propre page.
#   Claude : Claude Code (claude -p). Gemini : Antigravity (agy), le seul que Google ouvre aux abonnés Pro et Ultra.
#   ChatGPT : Codex (codex exec), ouvert par OpenAI à tous ses comptes. Perplexity : sa page, ouverte avec la question ; son programme, lui, se paie en crédits.
# On leur confie une question entière et on lit la réponse. Ils ne pilotent jamais les outils de GUSTAVE et ne voient ni fichier, ni message, ni agenda.
# Jamais de crédits : une clé payante ou un dépassement facturé fait arrêter l'échange, et GUSTAVE répond seul.
# Application développée par Matthieu Lamotte.
import atexit, base64, os, re, sys, json, time, shutil, signal, tempfile, threading, subprocess
from . import config, effort as EF, registre as J, mesures
from .francais import plat

IA = {"claude": ("Claude", "Anthropic", "claude", "Claude Code"), "gemini": ("Gemini", "Google", "agy", "Antigravity"), "chatgpt": ("ChatGPT", "OpenAI", "codex", "Codex"),
      "grok": ("Grok", "xAI", "grok", "Grok Build"), "copilot": ("Copilot", "GitHub", "copilot", "Copilot CLI"),
      "opencode": ("OpenCode", "OpenCode", "opencode", "OpenCode"), "kiro": ("Kiro", "Amazon", "kiro-cli", "Kiro CLI")}
ACP = {"opencode": ["acp"], "kiro": ["acp"]}                         # ceux qui parlent le protocole commun aux agents (acp.py)
APPAREIL = ("grok", "copilot", "kiro")                                       # la connexion se fait avec un petit code à confirmer sur la page officielle, sans rien recopier dans GUSTAVE
PAGES = {"perplexity": ("Perplexity", "https://www.perplexity.ai/search?q="), "chatgpt": ("ChatGPT", "https://chatgpt.com/?q=")}        # sans rien relier : la question s'ouvre sur le site, avec le compte du navigateur
OU = "GUSTAVE › Réglages › Comptes d'IA"
ETAT = os.path.expanduser("~/.local/share/xiii/gustave/renfort.json")
PLAFOND = 0                                                          # questions par jour ; 0 : autant que l'abonnement en permet. Une limite se règle en tout, ou pour une seule IA
VOIENT = ("claude", "chatgpt", "copilot", "gemini", "opencode", "kiro")          # à qui l'on peut montrer une image
SILENCE = 180                                                        # secondes sans un mot : on n'attend plus
from .livraison import CONSIGNE as LIVRER
CONSIGNES = ("Tu réponds à une question transmise par GUSTAVE, l'assistant local d'un ordinateur. Réponds en français, en tutoyant, directement et complètement, sans te présenter. "
             "Tu n'as accès ni aux fichiers ni à l'ordinateur : n'écris aucun fichier, ne lance aucune commande, donne tout dans ta réponse. Si un fait a pu changer, vérifie-le sur le web. Si tu n'es pas sûr, dis-le. "
             + LIVRER + "Mise en page : la réponse d'abord, seule sur sa ligne. Jamais un gros bloc, une idée par paragraphe. Des étapes numérotées pour une marche à suivre, un tableau pour comparer, un point par source avec son nom en gras pour une recherche. Des titres à partir de trois parties.")
VOIX = " Ta réponse sera lue à voix haute : trois phrases au plus, sans liste ni mise en forme."

class Pas(Exception):
    """Pas de réponse : pourquoi, et jusqu'à quand laisser cette IA tranquille."""
    def __init__(self, t, repos=0): super().__init__(t); self.repos = repos

# --- les programmes officiels
def programme(k):
    n = IA[k][2]; L = [os.path.expanduser("~/.local/bin/" + n)]         # où l'éditeur le pose, même si le chemin des programmes ne le sait pas encore
    if sys.platform == "win32": L = [L[0] + ".exe", os.path.join(os.environ.get("LOCALAPPDATA", ""), "agy", "bin", n + ".exe"), os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "OpenAI", "Codex", "bin", n + ".exe"),
                                       os.path.expanduser("~/.grok/bin/" + n + ".exe"), os.path.join(os.environ.get("LOCALAPPDATA", ""), "Kiro-Cli", n + ".exe"), os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Links", n + ".exe"), os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", n, n + ".exe")]
    else: L += [os.path.expanduser("~/.opencode/bin/" + n), os.path.expanduser("~/.grok/bin/" + n), "/usr/local/bin/" + n, "/opt/homebrew/bin/" + n] + [os.path.expanduser("~/.claude/local/claude")] * (k == "claude")
    return shutil.which(n) or next((p for p in L if os.path.isfile(p) and os.access(p, os.X_OK)), None)

def reglage():
    from . import gustave as G
    r = G.reglage(); q = [x for x in r.get("equipe") or [] if isinstance(x, dict) and x.get("id") in IA and x.get("on")]          # la liste de la personne (equipe.py) a remplacé ce choix : il s'en déduit
    return {"mode": r.get("renfort", "demande") if not r.get("equipe") else "auto" if any(x.get("passe") == "auto" for x in q) else "demande" if q else "non", "ia": [k for k in r.get("renfort_ia", []) if k in IA], "plafond": r.get("renfort_plafond", PLAFOND), "plafonds": {k: v for k, v in (r.get("renfort_plafonds") or {}).items() if k in IA and isinstance(v, int) and v > 0}}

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
    if k == "copilot": return dict({n: v for n, v in os.environ.items() if n not in ("COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN") and not (n.startswith("COPILOT_PROVIDER_") and not ESSAI)}, COPILOT_AUTO_UPDATE="false")
    if k == "opencode": return dict({n: v for n, v in os.environ.items() if not n.endswith(("_API_KEY", "_AUTH_TOKEN")) or ESSAI}, OPENCODE_CONFIG_CONTENT=json.dumps(dict({"permission": {"edit": "deny", "bash": "deny", "external_directory": "deny"}, "autoupdate": False, "share": "disabled"}, **({"model": _env.modele} if getattr(_env, "modele", "") else {}), **(ESSAI_CONFIG if ESSAI else {}))))
    if k == "grok": return {n: v for n, v in os.environ.items() if n != "XAI_API_KEY" or ESSAI}
    if k == "gemini": return {n: v for n, v in os.environ.items() if n not in ("GEMINI_API_KEY", "GOOGLE_API_KEY")}
    return {n: v for n, v in os.environ.items() if n not in ("OPENAI_API_KEY", "CODEX_API_KEY", "CODEX_ACCESS_TOKEN", "OPENAI_BASE_URL")}
ESSAI_CONFIG = {}
ESSAI = False                                                        # tests/grandes_ia.py : les vrais programmes face à un faux serveur

def _demander(cmd, k, temps=30):
    """(code, texte) d'une commande courte. Dans un fichier et pas un tuyau : un programme peut laisser derrière lui un aide qui garde le tuyau ouvert."""
    with tempfile.TemporaryFile() as f:
        p = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=_env(k))
        try: c = p.wait(temps)
        except subprocess.TimeoutExpired: p.kill(); p.wait(5); c = None
        f.seek(0); return c, f.read().decode("utf-8", "replace")

def compte(k):
    """(connecté avec l'abonnement, phrase à montrer). Interroge le programme : jamais depuis l'interface directement."""
    p = programme(k)
    if not p: return False, "Pas encore installé"
    if k == "copilot": return _compte_copilot()
    if k == "opencode": return (True, "Modèles gratuits, ou les tiens") if modeles(k) else (False, "OpenCode ne trouve aucun modèle")          # il marche sans compte ; ses autres comptes se relient dans son terminal
    if k == "kiro":
        try: c, t = _demander([p, "whoami"], k)
        except (OSError, subprocess.TimeoutExpired): return False, "Kiro CLI ne répond pas"
        return (True, "Compte Kiro connecté") if c == 0 and not re.search(r"(?i)not logged in", t) else (False, "Pas encore connecté")
    if k == "grok":                                                  # « models » commence par dire si un compte est relié. « whoami » n'existe pas dans toutes les versions : il ouvrirait l'écran complet
        try: c, t = _demander([p, "models"], k)
        except (OSError, subprocess.TimeoutExpired): return False, "Grok Build ne répond pas"
        if re.search(r"(?i)not (authenticated|logged in|signed in)", t): return False, "Pas encore connecté"
        if c is None: return False, "Grok Build ne répond pas"
        m = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", t); return (True, "Compte Grok connecté" + (" · " + m.group(0) if m else "")) if c == 0 else (False, "Pas encore connecté")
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

def _compte_copilot():
    """Copilot n'a pas de commande qui dit s'il est connecté : le nom du compte est dans son fichier de réglages, jamais la clé."""
    d = os.environ.get("COPILOT_HOME") or os.path.expanduser("~/.copilot")
    try: t = re.sub(r"(?m)^\s*//.*$", "", open(os.path.join(d, "config.json"), encoding="utf-8").read()); c = json.loads(t)
    except (OSError, ValueError): return False, "Pas encore connecté"
    u = c.get("lastLoggedInUser") or c.get("last_logged_in_user") or next(iter(c.get("loggedInUsers") or c.get("logged_in_users") or []), None); n = u.get("login") if isinstance(u, dict) else u if isinstance(u, str) else ""
    return (True, "Compte GitHub connecté · %s" % n) if n else (False, "Pas encore connecté")

POSES = {"claude": "https://claude.ai/install", "gemini": "https://antigravity.google/cli/install", "chatgpt": "https://chatgpt.com/codex/install", "grok": "https://x.ai/cli/install", "opencode": "https://opencode.ai/install", "kiro": "https://cli.kiro.dev/install"}
def _poser_sh(k):
    """Linux et Mac : le script officiel de l'éditeur, pour ce compte seulement, sans droits d'administrateur. (code, ce qu'il a dit).
    Aucune option ne lui est passée : elles changent d'une version à l'autre, et une option inconnue arrête tout (Gemini ne se posait plus, 26/12)."""
    import ssl, urllib.request
    d = tempfile.mkdtemp(prefix="xiii-")
    try:
        u = "https://gh.io/copilot-install" if k == "copilot" else POSES[k] + ("" if k in ACP else ".sh")
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "curl/8.5"}), timeout=60, context=ssl.create_default_context()) as r:          # curl n'est pas sur tous les Linux
            if not r.geturl().startswith("https://"): return 1, "adresse refusée"
            t = r.read(2_000_000)
        if not t.lstrip().startswith(b"#!"): return 1, "le site a rendu une page au lieu du programme (il est peut-être fermé dans ce pays)"
        with open(d + "/pose.sh", "wb") as f: f.write(t)
        r = subprocess.run(["bash", d + "/pose.sh"], env=dict(os.environ, CODEX_NON_INTERACTIVE="1", PREFIX=os.path.expanduser("~/.local")), capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL, timeout=1200); return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired: return 1, "le téléchargement est trop long"
    except OSError as e: return 1, str(getattr(e, "reason", e))
    finally: shutil.rmtree(d, ignore_errors=True)
def _poser_copilot_win():
    """L'archive de GitHub, vérifiée avec la liste d'empreintes publiée à côté, posée pour ce compte. Rend « » ou la raison."""
    import hashlib, platform, urllib.request, zipfile
    b = "https://github.com/github/copilot-cli/releases/latest/download/"; n = "copilot-win32-%s.zip" % ("arm64" if "ARM" in platform.machine().upper() else "x64"); d = tempfile.mkdtemp(prefix="xiii-"); v = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "copilot")
    try:
        with urllib.request.urlopen(b + "SHA256SUMS.txt", timeout=60) as r: E = dict(reversed(l.split()) for l in r.read(200_000).decode("utf-8", "replace").splitlines() if len(l.split()) == 2)
        h = hashlib.sha256(); f = os.path.join(d, n)
        with urllib.request.urlopen(b + n, timeout=60) as r, open(f, "wb") as s:
            while x := r.read(1 << 20): h.update(x); s.write(x)
        if h.hexdigest() != E.get(n): return "L'installation de Copilot CLI n'a pas abouti : le fichier reçu n'est pas celui que GitHub annonce. Réessaie."
        with zipfile.ZipFile(f) as z: z.extractall(os.path.join(d, "x"))
        e = next((os.path.join(c, y) for c, _d, F in os.walk(os.path.join(d, "x")) for y in F if y.lower() == "copilot.exe"), "")
        if not e: return "L'installation de Copilot CLI n'a pas abouti : l'archive de GitHub a changé."
        os.makedirs(v, exist_ok=True); shutil.copytree(os.path.dirname(e), v, dirs_exist_ok=True); return "" if programme("copilot") else "L'installation de Copilot CLI n'a pas abouti."
    except (OSError, ValueError, zipfile.BadZipFile) as e: return "L'installation de Copilot CLI n'a pas abouti (%s). Vérifie la connexion Internet, puis réessaie." % str(getattr(e, "reason", e))[:120]
    finally: shutil.rmtree(d, ignore_errors=True)
def _poser_opencode_win():
    """L'archive de GitHub, vérifiée avec l'empreinte que GitHub en donne, posée pour ce compte. Rend « » ou la raison."""
    import hashlib, platform, urllib.request, zipfile
    n = "opencode-windows-%s.zip" % ("arm64" if "ARM" in platform.machine().upper() else "x64"); d = tempfile.mkdtemp(prefix="xiii-"); v = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "opencode"); q = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "GUSTAVE"}), timeout=60)
    try:
        with q("https://api.github.com/repos/anomalyco/opencode/releases/latest") as r: a = next(x for x in json.load(r)["assets"] if x["name"] == n)
        h = hashlib.sha256(); f = os.path.join(d, n)
        with q(a["browser_download_url"]) as r, open(f, "wb") as s:
            while x := r.read(1 << 20): h.update(x); s.write(x)
        if "sha256:" + h.hexdigest() != a.get("digest"): return "L'installation d'OpenCode n'a pas abouti : le fichier reçu n'est pas celui que GitHub annonce. Réessaie."
        with zipfile.ZipFile(f) as z: e = next(x for x in z.namelist() if x.lower().endswith("opencode.exe")); os.makedirs(v, exist_ok=True); open(os.path.join(v, "opencode.exe"), "wb").write(z.read(e))
        return "" if programme("opencode") else "L'installation d'OpenCode n'a pas abouti."
    except (OSError, ValueError, KeyError, StopIteration, zipfile.BadZipFile) as e: return "L'installation d'OpenCode n'a pas abouti (%s). Vérifie la connexion Internet, puis réessaie." % str(getattr(e, "reason", e))[:120]
    finally: shutil.rmtree(d, ignore_errors=True)
def _reveiller(k):
    """Le tout premier lancement est long (Windows examine un fichier de 200 Mo) : il se fait pendant l'installation, pas pendant la première question."""
    try: subprocess.run([programme(k), "--version"], capture_output=True, stdin=subprocess.DEVNULL, timeout=240, env=_env(k))
    except (OSError, TypeError, subprocess.SubprocessError): pass
def _manque(dit):
    """Ce que l'installateur reproche, en une phrase courte."""
    L = [re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", l).strip(" ✗×⠋") for l in dit.splitlines()]; L = [l for l in L if re.search(r"(?i)error|fatal|erreur|requires?|not supported|unable|failed|refus|long|site", l)]
    return (" Il dit : « %s »." % L[-1][:160]) if L else ""

def installer(k):
    """Pose le programme officiel, depuis son éditeur. Rend « » ou la raison de l'échec."""
    dit = ""
    if sys.platform == "win32":                                      # l'installateur de l'éditeur, pour ce compte seulement : pas de droits d'administrateur
        try:
            if k == "opencode": return _poser_opencode_win()
            if k == "copilot": return _poser_copilot_win()           # winget réclame aussi PowerShell 7, et les droits d'administrateur avec
            c = ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol='Tls12'; irm %s.ps1 | iex" % POSES[k]]
            r = subprocess.run(c, capture_output=True, text=True, errors="replace", timeout=1200, env=dict({n: v for n, v in os.environ.items() if n.upper() not in ("PSMODULEPATH", "PATH")}, CODEX_NON_INTERACTIVE="1", PATH=os.pathsep.join([os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), x) for x in ("System32", r"System32\WindowsPowerShell\v1.0")] + [os.environ.get("PATH", "")]))); dit = r.stdout + r.stderr; r = r.returncode
        except (OSError, subprocess.TimeoutExpired) as e: r, dit = 1, str(e)
        if programme(k): r = 0                                       # il signale parfois un simple avertissement comme une erreur
    elif k == "claude" and os.path.exists(DEPOT_CLAUDE):             # OS XIII connaît déjà le dépôt d'Anthropic
        r = subprocess.run(["pkexec", "sh", "-c", "apt-get update && apt-get install -y --no-install-recommends claude-code"], capture_output=True, text=True).returncode
    else: r, dit = _poser_sh(k)
    if r: print("renfort :", k, dit[-1500:], file=sys.stderr)
    return "" if programme(k) else "L'installation de %s n'a pas abouti.%s Vérifie la connexion Internet, puis réessaie." % (IA[k][3], _manque(dit))

def _entrer(k): return {"claude": ["auth", "login", "--claudeai"], "grok": ["login", "--device-auth"], "copilot": ["login", "--device-code"], "kiro": ["login", "--use-device-flow"]}.get(k, ["login"])
def connecter(k):
    """Ouvre la connexion officielle : la page du service dans le navigateur, et une petite fenêtre au cas où elle donne un code à recopier."""
    cmd = '"$0" ' + " ".join(_entrer(k))
    dit = "Connexion à %s, par %s.\\nUne page s'ouvre dans votre navigateur : identifiez-vous comme d'habitude.\\nGUSTAVE ne voit ni votre mot de passe ni le code.\\n\\n" % (IA[k][0], IA[k][3])
    return subprocess.Popen(["foot", "--app-id=fr.xiii.connexion", "--title=Connexion à " + IA[k][0], "sh", "-c", 'printf "%b" "$1"; ' + cmd + ' || { printf "\\nLa connexion n\'a pas abouti. Entrée pour fermer. "; read x; }', programme(k), dit], start_new_session=True)

DEPOT_CLAUDE = "/etc/apt/sources.list.d/claude-code.list"
PAGES_OFFICIELLES = re.compile(r"https://(?:claude\.ai|claude\.com|platform\.claude\.com|console\.anthropic\.com|accounts\.google\.com|auth\.openai\.com|antigravity\.google|auth\.antigravity\.google|accounts\.x\.ai|auth\.x\.ai|app\.kiro\.dev|view\.awsapps\.com|(?:[\w-]+\.)?device\.sso\.[\w-]+\.amazonaws\.com|github\.com(?=/login/))/[^\s\x1b\x07\"'<>]+")
class Connexion:
    """La même connexion officielle, sans terminal : le programme du service ouvre sa page dans le navigateur. S'il demande un code affiché par cette page, la personne le recopie
    dans GUSTAVE, qui le lui passe tel quel sans le garder. etat : ouvre, attend, verifie, fini, rate."""
    def __init__(self, k, fini=None):
        self.k, self.fini, self.url, self.etat, self.dit, self.texte, self.veut, self.montre = k, fini, "", "ouvre", "", "", k == "claude", ""; p = programme(k)          # veut : un code à coller ici. montre : un code à confirmer sur la page
        if not p: self.etat, self.dit = "rate", "%s n'est pas installé" % IA[k][3]; return
        self.p = subprocess.Popen([p] + _entrer(k), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True, env=_env(k))
        threading.Thread(target=self._lire, daemon=True).start()

    def _lire(self):
        while True:
            try: b = os.read(self.p.stdout.fileno(), 4096)
            except OSError: break
            if not b: break
            self.texte = (self.texte + b.decode("utf-8", "replace"))[-20000:]; m = PAGES_OFFICIELLES.search(self.texte)
            if m and self.texte[m.end():m.end() + 1] and self.etat == "ouvre": 
                self.url, self.etat = m.group(0), "attend"
                if self.k in APPAREIL or "no graphical display" in self.texte: self._ouvrir()          # ici, le programme ne l'ouvre pas lui-même
            if self.etat == "attend" and re.search(r"(?i)paste the (?:authorization )?code", self.texte): self.veut = True
            c = re.search(r"(?m)(?:enter code |^\s*|^Code: )([A-Z0-9]{4}-[A-Z0-9]{4})\b", self.texte) if self.k in APPAREIL else None
            if c: self.montre = c.group(1)
        self._attendre()

    def _ouvrir(self):
        try: os.startfile(self.url) if sys.platform == "win32" else subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", self.url], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError: pass                                         # la page de GUSTAVE montre le lien

    def _attendre(self):
        try: self.p.wait(900)
        except subprocess.TimeoutExpired: self.annuler()
        if self.etat == "rate": return
        self.etat = "verifie"; ok, t = compte(self.k); x = self.texte
        if ok: relier(self.k)
        self.etat, self.dit = ("fini", t) if ok else ("rate", t if t != "Pas encore connecté" else self._pourquoi(x))
        self.texte = ""; self.fini and self.fini(ok)

    def _pourquoi(self, x):
        if re.search(r"(?i)credential store|keyring|keychain", x) and self.k == "copilot": return "Ce PC n'a pas de trousseau pour ranger la clé de Copilot. Installe gnome-keyring (ou KWallet), puis recommence."
        if re.search(r"(?i)invalid_grant|state mismatch|token exchange", x): return "Ce code n'est plus bon : il ne sert qu'une fois, et pour cette page seulement. Recommence, et colle le nouveau."
        if re.search(r"(?i)subscription|not eligible|no access|plan required", x): return "%s a refusé ce compte : l'abonnement ne comprend pas %s." % (IA[self.k][0], IA[self.k][3])
        return "La connexion n'a pas abouti. Recommence, et va jusqu'au bout de la page."

    def code(self, c):
        """Le code affiché par la page officielle, passé au programme officiel."""
        c = str(c).strip()
        if not self.veut or self.etat != "attend" or not re.fullmatch(r"[\w.~#/+=%:?&-]{4,4000}", c): return False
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
        R.append({"ia": k, "nom": nom, "programme": prog, "installe": bool(p), "installation": x == "pose", "connecte": bool(p and t and t[1]), "dit": "" if not p or not t else t[2], "relie": k in reglage()["ia"], "limite": reglage()["plafonds"].get(k, 0), "jour": (_etat().get("par") or {}).get(k, 0), "voit": k in VOIENT, "repos": heure(repos(k)) if repos(k) else "",
                  "connexion": {"etat": c.etat, "url": c.url, "dit": c.dit, "code": c.veut, "montre": c.montre} if c else None, "erreur": x[1] if isinstance(x, tuple) else ""})
    from . import aiguillage as AG, avec_claude as AC
    return dict(reglage(), jauge=AG.jauge(), reserve=AG.reserve(), modeles=AC.MODELES, modele=AC.modele(), ia=R, premier=(reglage()["ia"] or [""])[0], aujourdhui=aujourdhui())

def ordonner(faire, k="", valeur=None):
    """Une demande de la page. Lève ValueError si elle n'a pas de sens."""
    from . import gustave as G
    if faire == "regler":
        if k == "mode" and valeur in ("demande", "auto", "non"): return G.regler(renfort=valeur)
        if k == "plafond" and type(valeur) is int and 0 <= valeur <= 1000: return G.regler(renfort_plafond=valeur)
        if k in IA and type(valeur) is int and 0 <= valeur <= 1000: return G.regler(renfort_plafonds=dict(reglage()["plafonds"], **{k: valeur}))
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
        def poser(): r = installer(k); r or _reveiller(k); _cours[k] = ("rate", r) if r else None; _comptes.pop(k, None)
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
    if e.get("jour") != time.strftime("%Y-%m-%d"): e.update(jour=time.strftime("%Y-%m-%d"), n=0, par={})
    return e
def plein(k=""):
    """La limite que la personne s'est fixée est atteinte : la phrase à lui dire, sinon « ». k : cette IA a aussi la sienne."""
    r, e = reglage(), _etat(); n = (e.get("par") or {}).get(k, 0)
    if r["plafond"] and e["n"] >= r["plafond"]: return "Tu as atteint ta limite de %d questions par jour aux autres IA" % r["plafond"]
    return "Tu as atteint ta limite de %d questions par jour à %s" % (r["plafonds"][k], IA[k][0]) if r["plafonds"].get(k) and n >= r["plafonds"][k] else ""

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
        if repos is None: e["n"] += 1; e.setdefault("par", {})[k] = e.setdefault("par", {}).get(k, 0) + 1
        else: e.setdefault("repos", {})[k] = repos
        os.makedirs(os.path.dirname(ETAT), exist_ok=True); config.ecrire_json(ETAT, e, 0o600)

def repos(k):
    t = _etat().get("repos", {}).get(k, 0); return t if t > time.time() else 0

def heure(t): return time.strftime("%H h %M" if time.strftime("%j", time.localtime(t)) == time.strftime("%j") else "le %d/%m à %H h %M", time.localtime(t))

# --- l'échange
SANS = ("shell_tool", "unified_exec", "apps", "plugins", "hooks", "view_image", "computer_use", "browser_use", "browser_use_external", "in_app_browser", "image_generation", "goals")
INTERDIT = ("command_execution", "file_change", "mcp_tool_call", "collab_tool_call")
def _genre(b): return "image/jpeg" if b[:3] == b"\xff\xd8\xff" else "image/png"
def _montre(L): return [{"type": "image", "source": {"type": "base64", "media_type": _genre(b), "data": base64.b64encode(b).decode()}} for b in L or []]
def _commande(k, p, voix, image=None, niveau="", projet="", avec=None, modele="", dessin=False):
    c = CONSIGNES + (VOIX if voix else "")
    if avec:                                                         # « Claude répond » (avec_claude.py) : toute la conversation, avec les outils de GUSTAVE et rien d'autre de ce PC
        a = avec; msg = lambda q: json.dumps({"type": "user", "message": {"role": "user", "content": _montre(a.get("images")) + [{"type": "text", "text": q}] if a.get("images") else q}}, ensure_ascii=False) + "\n"; natifs = (["Read", "Grep", "Glob"] + ([] if a["lecture"] else ["Edit", "Write"]) if a["projet"] else []) + (["WebSearch"] if a["web"] else [])
        return [p, "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--model", a["modele"], "--append-system-prompt-file" if a["projet"] else "--system-prompt-file", a["consignes"], "--mcp-config", a["outils"], "--strict-mcp-config",
                "--tools", ",".join(natifs), "--allowedTools", ",".join(["mcp__gustave"] + [x for x in natifs if x not in ("Edit", "Write")]), "--disallowedTools", "Read(**/.env*),Read(**/*.pem),Read(**/*.key)", "--permission-mode", "acceptEdits" if a["projet"] else "dontAsk", "--setting-sources", "", "--disable-slash-commands",
                *(["--no-session-persistence"] if a["sans_trace"] else ["--resume", a["fil"]] if a["reprise"] else ["--session-id", a["fil"]]), *(["--effort", EF.EN_LIGNE[niveau]] if niveau else [])], msg
    if k == "claude" and projet:                                     # un chantier : il lit et change les fichiers de ce dossier, sans commande, sans Git, sans réglage venu du projet
        return [p, "-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--model", "sonnet", "--append-system-prompt", "Réponds en français, en tutoyant, sans te présenter.", "--tools", "Read,Grep,Glob,Edit,Write", "--allowedTools", "Read,Grep,Glob", "--disallowedTools", "Read(**/.env*),Read(**/*.pem),Read(**/*.key)",
                "--permission-mode", "acceptEdits", "--strict-mcp-config", "--setting-sources", "", "--disable-slash-commands", "--no-session-persistence", *(["--effort", EF.EN_LIGNE[niveau]] if niveau else [])], lambda q: q
    if k == "claude":
        return [p, "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--model", modele or "sonnet", "--system-prompt", c, "--tools", "WebSearch", "--allowedTools", "WebSearch",
                "--permission-mode", "dontAsk", "--strict-mcp-config", "--setting-sources", "", "--disable-slash-commands", "--no-session-persistence", *(["--effort", EF.EN_LIGNE[niveau]] if niveau else [])], \
            lambda q: json.dumps({"type": "user", "message": {"role": "user", "content": _montre(image) + [{"type": "text", "text": q}]}}, ensure_ascii=False) + "\n"
    if k == "chatgpt":                                               # sans commandes, ni fichiers, ni applis reliées au compte : il ne lui reste que la recherche web
        return [p, "exec", "--json", "--ephemeral", "--ignore-user-config", "--ignore-rules", "--skip-git-repo-check", "--no-read-memories", "--no-subagents", "-s", "read-only", "--web-search", "live"] \
            + (["-m", modele] if modele else []) + (["-c", 'model_reasoning_effort="%s"' % EF.CODEX[niveau]] if niveau else []) + [x for f in SANS if not (dessin and f == "image_generation") for x in ("--disable", f)] + (["--enable", "image_generation"] if dessin else []) + ["--image=" + x for x in image or []] + ["-"], lambda q: q if dessin else c + "\n\n" + q
    if k == "grok":                                                  # le même format de messages que Claude Code. « search_tool » et « use_tool » ne voient que des outils reliés : il n'y en a aucun
        return [p, "--prompt-file", projet, "--output-format", "streaming-messages-json", "--include-partial-messages", "--tools", "web_search", "--permission-mode", "dontAsk", "--no-memory", "--no-subagents", "--no-plan", "--system-prompt", c] + (["-m", modele] if modele else []), lambda q: ""
    if k == "copilot":                                               # l'entrée porte la question ; aucun outil, donc ni commande ni fichier
        return [p, "--output-format", "json", "--stream", "on", "--available-tools=web_fetch", "--allow-tool=web_fetch", "--disable-builtin-mcps", "--no-custom-instructions", "--no-ask-user"] + (["--model", modele] if modele else []) + [y for x in image or [] for y in ("--attachment", x)], lambda q: c + "\n\n" + q
    s = {"useG1Credits": False, "toolPermission": "strict", "allowNonWorkspaceAccess": False, "permissions": dict({"deny": ["command(*)", "write_file(*)", "execute_url(*)", "mcp(*)"] + ([] if image else ["read_file(*)"])}, **({"allow": ["read_file(*)"]} if image else {}))}          # une image jointe : il ne lit que son dossier, où il n'y a qu'elle
    return [p, "--input-format", "stream-json", "--output-format", "stream-json", "--disable-slash-commands", "--settings", json.dumps(s)] + (["--model", modele] if modele else []), \
        lambda q: json.dumps({"event": "user", "message": {"content": q if dessin else c + "\n\n" + ("Images jointes, dans ton dossier de travail. Ouvre-les avant de répondre : %s.\n\n" % ", ".join(map(os.path.basename, image)) if image else "") + q}}, ensure_ascii=False) + "\n"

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

# --- un programme gardé ouvert entre deux questions (T1) : il démarre pendant que la personne lit la réponse, pas pendant qu'elle attend la suivante
GARDE, OUVERTS = 600, 3                                              # secondes sans question avant de le fermer ; combien à la fois
_gardes, _vg, _va = {}, threading.Lock(), threading.Lock()
class Garde:
    """Un programme officiel qui attend. cle : les réglages avec lesquels il a été lancé ; s'ils changent, il ne sert plus."""
    def __init__(self, cle, p, err, d, extra=None, fermer=None): self.cle, self.p, self.err, self.d, self.extra, self.fermer, self.vu = cle, p, err, d, extra, fermer, time.time()
    def lacher(self):
        _Prise(self.p).shutdown()
        try: self.p.wait(5)
        except subprocess.TimeoutExpired: self.p.kill(); self.p.wait()
        for f in (self.p.stdin, self.p.stdout, self.err):
            try: f.close()
            except OSError: pass
        shutil.rmtree(self.d, ignore_errors=True); self.fermer and self.fermer()

def assez():
    """Un programme qui attend prend 200 à 400 Mo : pas sur un petit PC, où GUSTAVE en a plus besoin."""
    from . import gustave as G
    return (G.materiel().get("ram") or 0) >= 7

def garder(nom, g):
    with _vg:
        L = [_gardes.pop(nom, None)]; _gardes[nom] = g
        while len(_gardes) > OUVERTS: L.append(_gardes.pop(min(_gardes, key=lambda n: _gardes[n].vu)))
        if len(_gardes) == 1: t = threading.Timer(30, _menage); t.daemon = True; t.start()
    [x.lacher() for x in L if x]

def reprendre(nom, cle):
    """Le programme gardé sous ce nom s'il vit encore et si rien n'a changé. Sinon il est fermé."""
    with _vg: g = _gardes.pop(nom, None)
    if g and g.cle == cle and g.p.poll() is None: return g
    if g: g.lacher()

def _menage():
    with _vg:
        L = [_gardes.pop(n) for n, g in list(_gardes.items()) if time.time() - g.vu > GARDE or g.p.poll() is not None]
        if _gardes: t = threading.Timer(30, _menage); t.daemon = True; t.start()
    [x.lacher() for x in L]

def tout_lacher():
    with _vg: L = list(_gardes.values()); _gardes.clear()
    [x.lacher() for x in L]
atexit.register(tout_lacher)

def _lancer(k, cmd, ou, extra=None):
    err = tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace")
    try: return subprocess.Popen(cmd, cwd=ou, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err, text=True, encoding="utf-8", errors="replace", start_new_session=True, env=dict(_env(k), **(extra or {}))), err
    except OSError as e: err.close(); raise Pas("%s ne se lance pas (%s)" % (IA[k][3], e.strerror))

def _prevoir(k, cmd):
    """Un programme neuf, prêt pour la prochaine question à cette IA. Rien ne lui est envoyé : il n'entame pas la limite de l'abonnement."""
    d = tempfile.mkdtemp(prefix="xiii-renfort-")
    try: p, err = _lancer(k, cmd, d)
    except Pas: return shutil.rmtree(d, ignore_errors=True)
    garder("neuf:" + k, Garde(cmd, p, err, d))

def echanger(k, question, flux=None, arret=None, voix=False, image=None, niveau="", projet="", avec=None, modele="", dessin=None, suite=False):
    """La réponse de cette IA, lue au fil de l'eau. Lève Pas si elle ne vient pas. image : un PNG montré avec la question (Claude et ChatGPT).
    image peut être une liste : les pièces jointes (pieces.py). modele : l'un de ceux que propose son programme. dessin : une liste, où l'on range le numéro de l'échange pour retrouver l'image qu'il crée.
    suite : d'autres questions vont sans doute venir ; Claude et Gemini attendent alors la prochaine, déjà ouverts."""
    prog = programme(k)
    if not prog: raise Pas("%s n'est pas installé : %s" % (IA[k][3], OU))
    d = tempfile.mkdtemp(prefix="xiii-renfort-"); vues = []; image = [image] if isinstance(image, bytes) else list(image or [])
    if k in ACP:
        from . import acp
        try:
            with _va: _env.modele = modele if k == "opencode" else ""; e = _env(k); _env.modele = ""
            t0 = time.time(); r = acp.echanger([prog, *ACP[k], *(["--model", modele] if modele and k == "kiro" else [])], CONSIGNES + (VOIX if voix else "") + "\n\n" + question, e, d, flux, arret, _Prise, images=[(_genre(b), b) for b in image]); mesures.noter(k, modele, mesures.estimer(question), mesures.estimer(r), time.time() - t0, False, arret); return r
        except acp.Rate as x: raise Pas("%s ne répond plus" % IA[k][0]) if str(x) == "silence" else _raison(k, str(x))
        except OSError as x: raise Pas("%s ne se lance pas (%s)" % (IA[k][3], x.strerror))
        finally: shutil.rmtree(d, ignore_errors=True)
    if k in ("chatgpt", "copilot", "gemini"):                         # ils ne prennent une image que dans un fichier : effacé avec le dossier
        for i, b in enumerate(image, 1):
            vues.append(os.path.join(d, "image-%d.%s" % (i, _genre(b)[6:].replace("jpeg", "jpg"))))
            with open(vues[-1], "wb") as f: f.write(b)
    if k == "grok":                                                  # la question passe par un fichier de ce dossier : les arguments, eux, se lisent dans la liste des processus
        qf = os.path.join(d, "question.txt")
        with open(qf, "w", encoding="utf-8") as f: f.write(question)
    cmd, forme = _commande(k, prog, voix, vues or (image if k == "claude" else None), niveau, qf if k == "grok" else projet, avec, modele, dessin is not None)        # dossier vide : rien à lire autour, aucune consigne de projet
    neuf = suite and k in ("claude", "gemini") and not (vues or projet or avec or dessin is not None); g = avec.get("garde") if avec else reprendre("neuf:" + k, cmd) if neuf else None; tenir = bool(avec and avec.get("garder"))
    if g: shutil.rmtree(d, ignore_errors=True); p, err, d = g.p, g.err, g.d; err.seek(0); err.truncate()
    else:
        try: p, err = _lancer(k, cmd, projet or (avec["ou"] if avec else d), AVEC_ENV if avec else None)
        except Pas: shutil.rmtree(d, ignore_errors=True); raise
    prise = _Prise(p); vu = [time.time()]; fini = threading.Event(); muet = []; t0 = time.time()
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
        try:
            p.stdin.write(forme(question)); p.stdin.flush()
            if not tenir: p.stdin.close()                             # par l'entrée, pas en argument : les arguments se lisent dans la liste des processus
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
                    elif avec and (e.get("delta") or {}).get("type") == "thinking_delta": (avec["etat"]("Claude réfléchit"), avec.get("pense") and avec["pense"](str(e["delta"].get("thinking") or "")))
                elif avec and t == "assistant" and not m.get("parent_tool_use_id"): _suivre_claude(m, avec); texte = "" if any(b.get("type") == "tool_use" for b in (m.get("message") or {}).get("content") or []) else texte
                elif t == "result": fin = m
                if fin and tenir and not stop: break                 # il a répondu et attend la suite
            elif k == "grok":
                if t == "stream_event":
                    e = m.get("event") or {}; x = (e.get("delta") or {}).get("text")
                    if e.get("type") == "message_start": texte = ""
                    if x: texte += x; flux and flux(texte)
                elif t in ("result", "error"): fin = m
            elif k == "copilot":
                i = m.get("data") if isinstance(m.get("data"), dict) else {}
                if t == "assistant.message_start": texte = ""
                elif t == "assistant.message_delta" and i.get("deltaContent"): texte += i["deltaContent"]; flux and flux(texte)
                elif t == "assistant.message" and i.get("content"): texte = str(i["content"]); fin = m
                elif t in ("session.error", "error"): fin = {"type": "error", "message": i.get("message") or m.get("message")}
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
        if not tenir: p.wait(10)
    except subprocess.TimeoutExpired: prise.shutdown()
    finally:
        fini.set(); tenir = tenir and bool(fin) and not fin.get("is_error") and not muet and not (arret is not None and arret.is_set()) and p.poll() is None
        if tenir: avec["garder"](p, err, d); avec["tenu"] = True
        e = ""
        if not tenir:
            if p.poll() is None: prise.shutdown()
            try: p.wait(5)
            except subprocess.TimeoutExpired: p.kill(); p.wait()
            p.stdout.close(); err.seek(0); e = err.read()[-600:]; err.close(); shutil.rmtree(d, ignore_errors=True)
    if neuf and fin and not (muet or arret is not None and arret.is_set()) and assez(): threading.Thread(target=_prevoir, args=(k, cmd), daemon=True).start()
    if fin or texte: u = mesures.usage(fin); mesures.noter(k, (avec or {}).get("modele") or modele, *(u or (mesures.estimer(question), mesures.estimer(texte or str((fin or {}).get("result") or "")))), time.time() - t0, bool(u), arret)
    if arret is not None and arret.is_set(): return ""
    if muet: raise Pas("%s ne répond plus" % IA[k][0])
    if k == "claude":
        if fin and not fin.get("is_error") and str(fin.get("result") or "").strip(): return str(fin["result"]).strip()
        raise _raison(k, str((fin or {}).get("result") or "") or e)
    if k == "chatgpt":
        if fin and fin.get("type") == "turn.completed" and (texte.strip() or dessin): return texte.strip()
        raise _raison(k, str(((fin or {}).get("error") or {}).get("message") or (fin or {}).get("message") or "") or e)
    if k == "grok":
        r = str((fin or {}).get("result") or texte).strip()
        if fin and fin.get("type") == "result" and not fin.get("is_error") and r: return r
        raise _raison(k, str((fin or {}).get("message") or (fin or {}).get("result") or "") or e)
    if k == "copilot":
        if texte.strip() and (fin or {}).get("type") != "error": return texte.strip()
        raise _raison(k, str((fin or {}).get("message") or "") or e)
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
        elif k == "copilot":                                         # les modèles changent avec l'abonnement : « auto » laisse GitHub choisir, et il n'y a pas de liste à lire
            L.append(("auto", "Auto, choisi par GitHub"))
        elif k in ("gemini", "grok", "opencode") and programme(k):
            for l in subprocess.run([programme(k), "models"], capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL, env=_env(k)).stdout.splitlines():
                l = re.sub(r"\x1b\[[0-9;]*m", "", l).strip(" *•-\t"); i = l.split()[0] if l.split() else ""
                if k == "opencode":
                    if re.fullmatch(r"[\w.-]+/[\w.:/-]+", i): L.append((i, i.split("/", 1)[1] + (", par " + i.split("/")[0] if not i.startswith("opencode/") else "")))
                elif re.fullmatch(r"[a-z][\w.:/-]*-[\w.:/-]*", i): L.append((i, i.replace("grok-", "Grok ") if k == "grok" else i))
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
    if plein(k): raise Pas(plein(k))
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
_Q = r"(claude|gemini|(?:chat ?)?gpt|grok|copilot|perplexity|(?:la |une )?grande ia|une ia plus (?:puissante|forte))"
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
    def f(question, ia): return echanger(ia, question, d.ecran.flux, d.arret, voix, suite=True, **({"image": image} if image else {}), **({"niveau": n} if n else {}))
    return ("grande_ia", "Confie une question à une grande IA.", {"properties": {}, "required": []}, False, f)

def confier(d, question, ordre, carte, pourquoi="", image=None):
    """Pose la question à la première IA disponible. carte : montrer d'abord ce qui part. Rend (réponse ou None, raison)."""
    raison = ""; voix = getattr(d.ecran, "voix", False); fil = _fil(d)
    if plein(): return None, "%s. Elle se règle ici : %s" % (plein(), OU)
    envoi = ("Échanges précédents, pour le contexte :\n" + "\n".join("Question : %s\nRéponse : %s" % (a, b[:3000]) for a, b in fil) + "\n\nNouvelle question :\n" if fil else "") + question
    for k in ordre:
        if plein(k): raison = plein(k); continue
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
