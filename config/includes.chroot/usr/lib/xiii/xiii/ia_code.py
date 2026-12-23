# OS XIII — assistants pour le code (atelier du mode Création) : Claude, ChatGPT, Gemini par leur API (clé de l'utilisateur),
# ou OpenJarvis en local (API compatible OpenAI, « jarvis serve » sur http://localhost:8000). Sans interface : testé seul.
# Les clés restent dans ~/.config/xiii/ia-code.json, lisible par l'utilisateur seul.
# Application développée par Matthieu Lamotte.
import os, json, re, shutil, urllib.request, urllib.error

FICHIER = os.path.expanduser("~/.config/xiii/ia-code.json")
FOURNISSEURS = [("gustave", "GUSTAVE (local, sur ce PC)", "gustave"), ("claude", "Claude", "claude-sonnet-5-6"), ("chatgpt", "ChatGPT", "gpt-6.2-sol"), ("gemini", "Gemini", "gemini-flash-latest"),
                ("openjarvis", "OpenJarvis (local)", "")]
NOMS = {k: n for k, n, _m in FOURNISSEURS}


def reglages():
    r = {"fournisseur": "gustave", "cles": {}, "modeles": {}, "openjarvis_url": "http://localhost:8000/v1"}
    try: r.update(json.load(open(FICHIER)))
    except Exception: pass
    return r


def sauver(r):
    os.makedirs(os.path.dirname(FICHIER), exist_ok=True)
    t = FICHIER + ".tmp"
    with open(os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f: json.dump(r, f, indent=1)
    os.replace(t, FICHIER)


def openjarvis_installe():
    return bool(shutil.which("jarvis") or os.path.exists(os.path.expanduser("~/.local/bin/jarvis")))


def prets(r=None):
    """Fournisseurs utilisables : GUSTAVE quand son moteur répond, ceux qui ont une clé, OpenJarvis s'il est installé."""
    from . import gustave
    r = r or reglages()
    return [k for k, _n, _m in FOURNISSEURS if (k == "gustave" and gustave.pret()) or (k == "openjarvis" and openjarvis_installe()) or r["cles"].get(k)]


def modele(r, k):
    return r["modeles"].get(k) or dict((x[0], x[2]) for x in FOURNISSEURS)[k]


def _post(url, corps, entetes, delai=120):
    q = urllib.request.Request(url, json.dumps(corps).encode(), dict({"Content-Type": "application/json"}, **entetes))
    try:
        with urllib.request.urlopen(q, timeout=delai) as rep: return json.load(rep)
    except urllib.error.HTTPError as e:
        try: msg = json.load(e).get("error", {})
        except Exception: msg = {}
        msg = msg.get("message") if isinstance(msg, dict) else str(msg)
        raise RuntimeError({401: "clé refusée", 403: "accès refusé", 404: "modèle introuvable", 429: "trop de demandes ou crédit épuisé"}.get(e.code, "erreur %d" % e.code)
                           + (" : " + msg if msg else ""))
    except urllib.error.URLError as e:
        raise RuntimeError("pas de réponse (%s)" % e.reason)


def demander(k, systeme, question, r=None):
    """Texte de la réponse de l'assistant k (gustave, claude, chatgpt, gemini, openjarvis)."""
    r = r or reglages(); cle = r["cles"].get(k, ""); m = modele(r, k)
    if k == "gustave":
        from . import gustave
        return gustave.demander(question, systeme)
    if k == "claude":
        d = _post("https://api.anthropic.com/v1/messages", {"model": m, "max_tokens": 8000, "system": systeme, "messages": [{"role": "user", "content": question}]},
                  {"x-api-key": cle, "anthropic-version": "2023-06-01"})
        return "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")
    if k == "gemini":
        d = _post("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % m,
                  {"systemInstruction": {"parts": [{"text": systeme}]}, "contents": [{"role": "user", "parts": [{"text": question}]}]}, {"x-goog-api-key": cle})
        return "".join(p.get("text", "") for c in d.get("candidates", [])[:1] for p in (c.get("content") or {}).get("parts", []))
    url = "https://api.openai.com/v1/chat/completions" if k == "chatgpt" else r["openjarvis_url"].rstrip("/") + "/chat/completions"
    corps = {"messages": [{"role": "system", "content": systeme}, {"role": "user", "content": question}]}
    if m: corps["model"] = m
    d = _post(url, corps, {"Authorization": "Bearer " + cle} if k == "chatgpt" else {}, 300 if k == "openjarvis" else 120)
    return ((d.get("choices") or [{}])[0].get("message") or {}).get("content", "")


def extraire_code(texte):
    """Premier bloc ``` de la réponse (le plus long s'il y en a plusieurs du même langage) ; sinon le texte entier."""
    B = re.findall(r"```[\w+#.-]*\n(.*?)```", texte, re.S)
    return max(B, key=len).rstrip() + "\n" if B else texte.strip() + "\n"
