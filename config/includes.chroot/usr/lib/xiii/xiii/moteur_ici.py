# OS XIII — un autre moteur d'IA installé sur ce PC peut répondre pour GUSTAVE : Strata, Ollama, LM Studio, Jan, Magnitude…
# Pourquoi : sur une carte de 8 à 16 Go, Strata fait tourner un modèle de 35 milliards bien plus vite que llama.cpp (sur une RTX 4070 : 104 contre 46 mots-machine par seconde, mesure publiée par un tiers).
#   chercher()       les moteurs qui répondent sur ce PC, aux adresses qu'ils emploient d'habitude. Rien n'est lancé ni installé
#   prendre_(…)      essayé pour de vrai, puis gardé : GUSTAVE lui confie toutes les demandes ; le sien se repose, et rend la mémoire
#   actif()          le moteur choisi s'il répond en ce moment (relevé toutes les 40 secondes par emprunt.py), sinon None : GUSTAVE reprend avec le sien
# Seulement 127.0.0.1 : rien ne quitte ce PC. Ce que dit le moteur est lu comme une donnée.
# Application développée par Matthieu Lamotte.
import concurrent.futures, http.client, json, os, re, socket, sys, time
from . import config, gustave as G

PORTS = ((8080, "Strata"), (11434, "Ollama"), (1234, "LM Studio"), (10100, "Magnitude"), (1337, "Jan"), (8095, "XeStrata"), (8765, "YASAKANI"))
NOMS = {"strata": "Strata", "library": "Ollama", "llamacpp": "llama.cpp", "magnitude": "Magnitude", "basalt": "Basalt"}
MINI = 12000                                                          # consignes, outils et réponse : en dessous, il oublierait le début sans le dire
SITE = "https://github.com/Niko1221/Strata/releases/latest"
class Pas(ValueError):
    """Impossible, avec la raison à montrer."""

def _f(): return os.path.join(G.DOSSIER, "moteur-ici.json")
def choisi():
    try: d = json.load(open(_f(), encoding="utf-8")); return d if isinstance(d, dict) and isinstance(d.get("port"), int) else None
    except (OSError, ValueError): return None
def _garder(d):
    os.makedirs(G.DOSSIER, exist_ok=True)
    if d: config.ecrire_json(_f(), d, 0o600, ensure_ascii=False)
    else:
        try: os.remove(_f())
        except OSError: pass
def _net(t, n=80): return re.sub(r"[\x00-\x1f<>]", " ", str(t or "")).strip()[:n]
def _entetes(cle): return dict({"Content-Type": "application/json"}, **({"Authorization": "Bearer " + cle} if cle else {}))
def _lire(port, chemin, cle="", delai=1.5, corps=None):
    """(code, réponse). Lève OSError si rien ne répond."""
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=delai)
    try:
        c.request("GET" if corps is None else "POST", chemin, None if corps is None else json.dumps(corps).encode(), _entetes(cle)); r = c.getresponse(); b = r.read(2 << 20)
        try: return r.status, json.loads(b or b"null")
        except ValueError: return r.status, None
    except http.client.HTTPException as e: raise OSError(str(e))
    finally: c.close()

def _modeles(port, cle=""):
    """[{id, ctx, charge}] : ce que ce moteur sait faire répondre. None si ce n'est pas un moteur ; « cle » s'il en demande une."""
    try: s, d = _lire(port, "/v1/models", cle)
    except OSError: return None
    if s in (401, 403): return "cle"
    if s != 200 or not isinstance(d, dict) or not isinstance(d.get("data"), list): return None
    L = [{"id": str(m["id"])[:200], "ctx": next((int(x) for x in (m.get("context_length"), m.get("max_model_len"), m.get("max_context_length"), (m.get("meta") or {}).get("n_ctx") if isinstance(m.get("meta"), dict) else None) if isinstance(x, (int, float)) and x > 0), 0), "par": str(m.get("owned_by") or ""), "charge": False} for m in d["data"][:200] if isinstance(m, dict) and m.get("id")]
    L = [m for m in L if not re.search(r"embed|rerank|whisper|tts|bge-", m["id"], re.I)]
    for chemin, cles in (("/api/v0/models", ("data", "id", "loaded_context_length")), ("/api/ps", ("models", "name", "context_length"))):          # LM Studio, puis Ollama : la place vraiment réservée, pas la limite du modèle
        if port not in (1234, 11434) and not any(m["par"] == "library" for m in L): break
        try: s, d = _lire(port, chemin, cle)
        except OSError: continue
        for y in (d or {}).get(cles[0]) or [] if s == 200 and isinstance(d, dict) else []:
            m = next((m for m in L if isinstance(y, dict) and m["id"] == y.get(cles[1])), None)
            if m: m["ctx"] = int(y.get(cles[2]) or 0) or m["ctx"]; m["charge"] = bool(y.get(cles[2])) or y.get("state") == "loaded"
    return L

def chercher(ports=None):
    """Les moteurs qui répondent sur ce PC. Ceux de GUSTAVE (8013 à 8018) n'en sont pas."""
    d = choisi(); P = list(ports or PORTS) + ([(d["port"], d["nom"])] if d and d["port"] not in [p for p, _n in ports or PORTS] else [])
    with concurrent.futures.ThreadPoolExecutor(len(P)) as x: T = list(x.map(lambda p: _modeles(p[0], d["cle"] if d and d["port"] == p[0] else ""), P))
    return [{"port": p, "nom": n if m == "cle" else NOMS.get(next((x["par"] for x in m), ""), n), "cle": m == "cle", "modeles": [] if m == "cle" else [{k: x[k] for k in ("id", "ctx", "charge")} for x in m]} for (p, n), m in zip(P, T) if m]

def rang(modele):
    """Sa place parmi les modèles de GUSTAVE, d'après la taille écrite dans son nom. Un petit modèle garde les guides du majordome."""
    from . import emprunt
    m = re.search(r"(?<![\d.])(\d{1,4}(?:[.,]\d)?)\s*b(?![a-z])", modele, re.I); t = float(m.group(1).replace(",", ".")) if m else 30
    return emprunt.rang("mini" if t < 3 else "leger" if t < 7 else "standard" if t < 20 else "puissant")

NIVEAUX = {"faible": ("none", 0), "moyen": ("low", 2048), "fort": ("medium", 8192), "maximum": ("high", 24576)}
def corps(o, c, simple=False):
    """La demande, dans la forme commune à ces moteurs. simple : sans les options que l'un d'eux aurait refusées."""
    n, plus = NIVEAUX.get(c.get("niveau"), NIVEAUX["faible"]); m = c.get("max_tokens")
    d = {"model": o["modele"], "messages": c["messages"], "stream": c.get("stream") is not False, "max_tokens": (m if type(m) is int and 0 < m <= 32768 else 2048) + plus}
    for k in ("tools", "tool_choice", "temperature", "response_format"):
        if c.get(k) is not None: d[k] = c[k]
    if not simple: d.update(reasoning_effort=n, chat_template_kwargs={"enable_thinking": n != "none"})
    return d

def envoyer(o, c, arret=None):
    """(connexion, réponse) à lire ligne par ligne. Lève emprunt.Perdu : GUSTAVE continue alors avec son propre modèle."""
    from .emprunt import Occupe, Perdu
    for simple in (False, True):
        h = http.client.HTTPConnection("127.0.0.1", o["port"], timeout=900)
        try:
            h.connect()
            if arret is not None: arret.prise = h.sock
            h.request("POST", "/v1/chat/completions", json.dumps(corps(o, c, simple)).encode(), _entetes(o.get("cle_api"))); r = h.getresponse()
        except (OSError, http.client.HTTPException) as e: h.close(); raise Perdu("%s ne répond plus" % o["nom"]) from e
        if r.status == 200: return h, r
        r.read(4000); h.close()
        if r.status not in (400, 422) or simple: raise (Occupe if r.status == 429 else Perdu)("%s n'est pas libre" % o["nom"] if r.status in (409, 429, 503) else "%s a refusé" % o["nom"])

def prendre_(port, modele="", cle="", nom=""):
    """Essaie ce moteur avec une vraie question, puis le garde. Rend ce qu'il a mesuré. Lève Pas avec la raison."""
    port = int(port); L = _modeles(port, cle)
    if port in range(8010, 8020): raise Pas("C'est le moteur de GUSTAVE.")
    if L is None: raise Pas("Rien ne répond à cette adresse. Le programme est-il ouvert, avec un modèle chargé ?")
    if L == "cle": raise Pas("Il demande une clé. Elle s'affiche dans son programme.")
    if not L: raise Pas("Il répond, mais aucun modèle n'y est installé.")
    x = next((m for m in L if m["id"] == modele), None) or next((m for m in L if m["charge"]), L[0] if len(L) == 1 else None)
    if not x: raise Pas("Choisis un modèle.")
    o = {"port": port, "nom": _net(nom, 30) or NOMS.get(x["par"]) or dict(PORTS).get(port, "Moteur de ce PC"), "modele": x["id"], "cle_api": cle}; t = time.time(); premier = 0; n = 0; texte = ""
    from .emprunt import Perdu
    try:
        h, r = envoyer(o, {"messages": [{"role": "user", "content": "Écris deux phrases sur la mer, en français."}], "max_tokens": 120, "niveau": "faible"})
        try:
            for l in r:
                if l.startswith(b"data:") and b"[DONE]" in l[:20]: break
                if not l.startswith(b"data:"): continue
                for ch in json.loads(l[5:]).get("choices") or []:
                    if (ch.get("delta") or {}).get("content"): premier = premier or time.time(); n += 1; texte += ch["delta"]["content"]
        finally: h.close()
    except (Perdu, OSError, ValueError, http.client.HTTPException) as e: raise Pas("%s n'a pas répondu à l'essai (%s). Je garde mon modèle." % (o["nom"], _net(e, 80)))
    if len(texte.strip()) < 8: raise Pas("%s a répondu vide à l'essai. Je garde mon modèle." % o["nom"])
    ctx = next((m["ctx"] for m in _modeles(port, cle) or [] if isinstance(m, dict) and m["id"] == x["id"]), 0) or x["ctx"]          # Ollama ne dit sa place qu'une fois le modèle chargé
    if 0 < ctx < MINI: raise Pas("%s ne garde que %d mots-machine en tête : il m'en faut %d. Règle sa longueur de contexte à 32 768, puis recommence." % (o["nom"], ctx, MINI))
    v = (n - 1) / (time.time() - premier) if n > 8 and time.time() > premier else 0
    d = dict(o, cle=cle, ctx=min(ctx or 16384, 65536), vitesse=round(v, 1), depuis=int(time.time())); _garder(d); from . import emprunt; emprunt.relever(True); return d
def oublier(): _garder(None); from . import emprunt; emprunt.relever(True); G.reveiller()

def sources():
    d = choisi(); return [dict(d, id="moteur-ici", par="moteur")] if d else []
def etat(o):
    """Pour emprunt.relever() : répond-il, avec ce modèle ? Tant qu'il répond, le modèle de GUSTAVE se repose : deux grands modèles ne tiennent pas sur une carte."""
    L = _modeles(o["port"], o.get("cle") or ""); la = isinstance(L, list) and any(m["id"] == o["modele"] for m in L)
    if la: G._poser("cede")
    return {"id": o["id"], "nom": o["nom"], "par": "moteur", "allume": L is not None, "pret": la, "prete": la, "modele": o["modele"].split("/")[-1][:60], "rang": rang(o["modele"]), "ctx": o.get("ctx") or 16384}
def actif():
    from . import emprunt
    o = emprunt.prendre(); return o if o and o["par"] == "moteur" else None

def utile():
    """Ce PC y gagnerait-il ? Une carte NVIDIA de 8 Go ou plus, ou un Mac à puce Apple, avec 16 Go de mémoire."""
    m = G.materiel(); return m["ram"] >= 15 and (m["vram"] >= 7.5 and bool(re.search(r"RTX|GTX 1[06]|NVIDIA", m["gpu"], re.I)) or sys.platform == "darwin" and G.ARM)
def resume():
    d = choisi(); return ("%s répond pour GUSTAVE." % d["nom"] if actif() else "%s ne répond pas en ce moment." % d["nom"]) if d else "Strata, Ollama, LM Studio…"
def panneau(frais=True):
    from . import strata_ici as SI
    d = choisi(); m = G.materiel()
    return {"choisi": {k: d[k] for k in ("port", "nom", "modele", "ctx", "vitesse")} if d else None, "actif": bool(actif()), "trouves": chercher(), "utile": utile(), "carte": m["gpu"], "site": SITE, "strata": SI.panneau()}
def ordonner(c):
    f = c.get("faire")
    if f == "prendre":
        from . import accords as A
        d = prendre_(c.get("port") or 0, str(c.get("modele") or ""), str(c.get("cle") or "").strip()[:200]); A.noter("Ce PC", "Moteur", "%s, %s" % (d["nom"], d["modele"]))
    elif f == "oublier":
        from . import strata_ici as SI
        d = choisi(); oublier()
        if d and d["port"] == SI.memo().get("port"): SI.arreter()
    elif str(f).startswith("strata-"):
        from . import strata_ici as SI
        SI.ordonner(c)
    elif f != "chercher": raise Pas("Demande inconnue")
    return panneau()
