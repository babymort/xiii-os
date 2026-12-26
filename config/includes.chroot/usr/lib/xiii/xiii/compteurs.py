# OS XIII — « Mes limites » (T4) : ce qui est déjà consommé de chaque abonnement, et quand ça revient. Une page pour tous les comptes.
# On le demande au programme officiel de chaque service, déjà connecté, sans rien envoyer à son IA : lire son compteur ne le fait pas avancer. Aucun jeton de connexion n'est lu ici.
#   Claude : Claude Code (« get_usage »). ChatGPT : Codex (« account/rateLimits/read »). Grok : « grok usage ». Gemini et Copilot ne donnent pas leur compteur à un programme : on dit ce qu'on sait, sans l'inventer.
# Application développée par Matthieu Lamotte.
import datetime, json, os, re, subprocess, tempfile, threading, time
from . import renfort as RF
GARDE = 300                                                          # secondes avant de redemander
SEMAINE, SESSION = 7 * 86400, 5 * 3600
SITES = {"claude": "https://claude.ai/settings/usage", "chatgpt": "https://chatgpt.com/codex/settings/usage", "gemini": "https://one.google.com/ai", "grok": "https://grok.com", "copilot": "https://github.com/settings/copilot", "opencode": "https://opencode.ai", "kiro": "https://app.kiro.dev"}
_vu, _verrou = {}, threading.Lock()                                  # {ia: {"t", "L", "dit"}}

def _parler(k, cmd, envois, fini, temps=25):
    """Envoie quelques lignes à un programme qui parle en JSON, et rend la première réponse voulue."""
    d = tempfile.mkdtemp(prefix="xiii-compteur-"); p = subprocess.Popen(cmd, cwd=d, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", start_new_session=True, env=RF._env(k)); g = threading.Timer(temps, lambda: RF._Prise(p).shutdown()); g.daemon = True; g.start()
    try:
        try: p.stdin.write("".join(json.dumps(x) + "\n" for x in envois)); p.stdin.flush()
        except OSError: return None
        for l in p.stdout:
            try: m = json.loads(l)
            except ValueError: continue
            r = fini(m) if isinstance(m, dict) else None
            if r is not None: return r
    finally:
        g.cancel()
        if p.poll() is None: RF._Prise(p).shutdown()
        try: p.wait(5)
        except subprocess.TimeoutExpired: p.kill(); p.wait()
        try: p.stdin.close()
        except OSError: pass
        p.stdout.close()
        try: os.rmdir(d)
        except OSError: pass

def _quand(x):
    """Une date en secondes, qu'elle soit écrite en secondes, en millièmes ou en toutes lettres."""
    if isinstance(x, (int, float)) and x > 0: return RF._temps(x)
    try: return datetime.datetime.fromisoformat(str(x).replace("Z", "+00:00")).timestamp()
    except ValueError: return 0
def _une(nom, part, t): return {"nom": nom, "part": round(min(1, max(0, part / 100)), 3), "reset": _quand(t)}

def _claude(p):
    r = _parler("claude", [p, "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--setting-sources", "", "--strict-mcp-config", "--no-session-persistence"],
                [{"type": "control_request", "request_id": "i", "request": {"subtype": "initialize"}}, {"type": "control_request", "request_id": "u", "request": {"subtype": "get_usage"}}],
                lambda m: (m.get("response") or {}) if m.get("type") == "control_response" and (m.get("response") or {}).get("request_id") == "u" else None)
    x = ((r or {}).get("response") or {}).get("rate_limits") or {}; L = [_une(n, x[c]["utilization"], x[c].get("resets_at")) for c, n in (("five_hour", "Cette session"), ("seven_day", "Cette semaine")) if isinstance(x.get(c), dict) and isinstance(x[c].get("utilization"), (int, float))]
    return L + [_une("%s, cette semaine" % str(y["display_name"])[:40], y["utilization"], y.get("resets_at")) for y in x.get("model_scoped") or [] if isinstance(y, dict) and y.get("display_name") and isinstance(y.get("utilization"), (int, float))]

def _nom(mn): return "Cette session" if mn and mn <= 720 else "Cette semaine" if mn and mn <= 11000 else "Ce mois" if mn else "Limite"
def _chatgpt(p):
    r = _parler("chatgpt", [p, "app-server"], [{"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "gustave", "title": "GUSTAVE", "version": "1"}}}, {"method": "initialized"}, {"id": 2, "method": "account/rateLimits/read"}], lambda m: m if m.get("id") == 2 else None)
    x = ((r or {}).get("result") or {}).get("rateLimits") or {}; return [_une(_nom(y.get("windowDurationMins")), y["usedPercent"], y.get("resetsAt")) for y in (x.get("primary"), x.get("secondary")) if isinstance(y, dict) and isinstance(y.get("usedPercent"), (int, float))]

def _grok(p):
    c, t = RF._demander([p, "usage", "--json"], "grok", 20); L = []
    try: x = json.loads(t[t.index("{"):]) if c == 0 else {}
    except ValueError: return []
    def voir(o, nom=""):                                             # la forme n'est pas décrite par xAI : on ne retient qu'un pourcentage clairement nommé
        if isinstance(o, list): [voir(y, nom) for y in o]
        if not isinstance(o, dict): return
        v = next((o[c_] for c_ in ("usedPercent", "used_percent", "usagePercent", "usage_percent") if isinstance(o.get(c_), (int, float))), None)
        if v is not None: s = str(o.get("window") or o.get("period") or o.get("name") or nom).lower(); L.append(_une("Cette semaine" if "week" in s else "Ce mois" if "month" in s else "Aujourd'hui" if "da" in s else "Limite", v, next((o[c_] for c_ in ("resetsAt", "resets_at", "resetAt", "reset_at") if o.get(c_)), 0)))
        for n_, y in o.items(): voir(y, n_)
    voir(x); return L[:4]

LIRE = {"claude": _claude, "chatgpt": _chatgpt, "grok": _grok}
SANS = {"gemini": "Google ne donne pas ce compteur aux programmes.", "copilot": "GitHub ne donne pas ce compteur aux programmes.", "opencode": "Les modèles gratuits n'ont pas de compteur.", "kiro": "Amazon ne donne pas ce compteur aux programmes."}
def relever(k, frais=False):
    """Le compteur d'un compte, gardé quelques minutes."""
    with _verrou: v = _vu.get(k)
    if v and not frais and time.time() - v["t"] < GARDE: return v
    L, dit = [], SANS.get(k, "")
    if k in LIRE:
        try: L = LIRE[k](RF.programme(k)) if RF.programme(k) else []
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError): L = []
        if not L and k == "claude": L = [{"nom": n, "part": x["part"], "reset": x["reset"]} for c, n in (("five_hour", "Cette session"), ("seven_day", "Cette semaine")) if (x := RF.limites().get(c))]          # ce qu'il a annoncé avec sa dernière réponse
        if not L: dit = "%s n'a pas donné son compteur." % RF.IA[k][3]
        if k == "claude" and L: _retenir(L)
    v = {"t": time.time(), "L": L, "dit": dit}
    with _verrou: _vu[k] = v
    return v
def _retenir(L):
    """« Auto » s'en sert pour garder une réserve (aiguillage.py)."""
    c = {"Cette session": "five_hour", "Cette semaine": "seven_day"}; RF._jauger({"unifiedWindows": {c[x["nom"]]: {"utilization": x["part"], "resetsAt": x["reset"]} for x in L if x["nom"] in c and x["reset"]}})

def _heure(t):
    n = t - time.time()
    if n <= 0: return ""
    return "dans %d min" % max(1, n // 60) if n < 5400 else RF.heure(t)
def panneau(frais=False):
    R, K = {}, RF.actives()
    def un(k): R[k] = relever(k, frais)
    F = [threading.Thread(target=un, args=(k,), daemon=True) for k in K]; [f.start() for f in F]; [f.join(30) for f in F]; n = time.time(); r = RF.reglage()
    def une(x): fini = x["reset"] and x["reset"] <= n; return {"nom": x["nom"], "part": 0 if fini else x["part"], "revient": "" if fini or not x["reset"] else _heure(x["reset"])}
    return {"L": [{"id": k, "nom": RF.IA[k][0], "site": SITES[k], "repos": RF.heure(RF.repos(k)) if RF.repos(k) else "", "dit": R.get(k, {}).get("dit", "Pas de réponse."), "L": [une(x) for x in R.get(k, {}).get("L", [])], "vu": round(R[k]["t"]) if k in R else 0} for k in K], "jour": RF.aujourdhui(), "plafond": r["plafond"]}
def ordonner(c):
    if c.get("faire") == "relire": return panneau(True)
    raise ValueError("Demande inconnue")
def resume():
    """Pour la liste des réglages : sans rien lancer."""
    X = [(x["part"], RF.IA[k][0]) for k, v in _vu.items() for x in v["L"] if not x["reset"] or x["reset"] > time.time()]
    return "%s : %d %% consommés." % (max(X)[1], round(max(X)[0] * 100)) if X else "Ce qui reste de chaque abonnement."
