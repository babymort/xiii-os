# OS XIII — un seul GUSTAVE pour tous tes appareils, par ton compte Google (ID6). Le même principe que le « Drive du projet » de la Suite XIII : un script à toi, dans un classeur à toi.
#   PC ↔ PC         conversations, réglages, mémoire, compétences et choix de modèles : tout suit. Un nouveau PC les retrouve en collant une ligne.
#   Téléphone → PC  la page servie par ce script envoie la demande au PC choisi ; il travaille, et la réponse revient. Aucun port ouvert, pas de Tailscale, de partout.
# Tout est chiffré avant de partir (sceau.py) : le script et Google ne transportent que des données illisibles. Ils voient seulement les heures, les tailles et des numéros.
# La clé des PC n'est jamais écrite chez Google, sauf si la personne le choisit pour retrouver son GUSTAVE depuis son compte.
# Un téléphone n'est obéi par un PC qu'après y avoir été accepté devant l'écran, et chaque demande porte son code. Tout ce qui demande un accord l'attend dans la page.
#   relier(adresse, cle)    adopter(lien)    ajouter_telephone(nom)    synchroniser()    veiller()
# Fichier : ~/.local/share/xiii/gustave/commun.json. Application développée par Matthieu Lamotte.
import base64, glob, hashlib, hmac, http.client, io, json, os, re, secrets, socket, sys, threading, time, urllib.error, urllib.request, zlib
from . import accords as A, config, distance as D, gustave as G, sceau as X
from .cerveau import HISTO

ADRESSE = re.compile(r"https://script\.google\.com/(?:a/macros/[\w.-]+|macros)/s/[\w-]{20,200}/exec")
REPOS, VIF, TIENT = 15, 2, 240                                       # secondes entre deux visites : au repos ; pendant une conversation ; et combien de temps on reste vif
AGE, LIEN, MAXI, PIECE = 24 * 3600, 3600, 6 << 20, 4 << 20           # une demande vit un jour ; le lien d'un téléphone sert une heure pour choisir son code ; 6 Mo par élément ; 4 Mo par fichier
_un = threading.RLock(); _passe = threading.Lock(); _reveil = threading.Event(); _vif = [0]; _bons = {}; _suivis = {}
class Pas(ValueError):
    """Une phrase à montrer."""

# --- ce que ce PC en retient
def _f(): return os.path.join(G.DOSSIER, "commun.json")
def lire():
    try: d = json.load(open(_f(), encoding="utf-8")); return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}
def noter(**kv):
    with _un: d = dict(lire(), **kv); os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), {k: v for k, v in d.items() if v is not None}, 0o600, ensure_ascii=False); return d
def relie(): return bool(lire().get("url"))
def _cle(d=None): return X.un64((d or lire())["cle"])
def _jeton(cle): return X.b64(X.derive(cle, "GUSTAVE porte"))
def moi(): return lire().get("id", "")

# --- parler au script
RAISONS = {"cle": "Le relais ne reconnaît pas la clé de ce PC. Le script a peut-être été remplacé.", "droit": "Le relais a refusé cette demande.", "script": "Le script de Google a eu un souci", "demande": "Le script de ton classeur est trop ancien : recopie-le depuis cette page, puis déploie une nouvelle version."}
def appel(a, _d=None, _delai=60, **k):
    d = _d or lire()
    if not d.get("url"): raise Pas("Aucun relais n'est branché.")
    q = urllib.request.Request(d["url"], json.dumps(dict(k, a=a, j=_jeton(_cle(d)))).encode(), {"Content-Type": "text/plain;charset=utf-8", "User-Agent": "GUSTAVE"})          # la réponse de Google passe par une seconde adresse, suivie d'elle-même
    try:
        with urllib.request.urlopen(q, timeout=_delai) as r: t = r.read(40 << 20).decode("utf-8", "replace")
    except urllib.error.HTTPError as e: raise OSError("Google répond %d" % e.code) from e
    except (urllib.error.URLError, http.client.HTTPException, TimeoutError) as e: raise OSError("Google ne répond pas") from e
    try: r = json.loads(t)
    except ValueError: raise Pas("Google demande une connexion : dans « Déployer », choisis « Qui a accès : Tout le monde » et « Exécuter en tant que : Moi ».") from None
    if not r.get("ok"): raise Pas(RAISONS.get(r.get("err"), "Le relais a refusé : %s" % r.get("err")) + (" : " + str(r["msg"])[:120] if r.get("msg") else ""))
    return r

def _coffre(d=None): return X.derive(_cle(d), "GUSTAVE coffre")
def fermer(x, pour, d=None): return X.sceller(_coffre(d), zlib.compress(x if isinstance(x, bytes) else json.dumps(x, ensure_ascii=False).encode(), 6), pour)
def _gonfler(b, maxi):
    z = zlib.decompressobj(); r = z.decompress(b, maxi)
    if z.unconsumed_tail: raise ValueError("Trop gros")
    return r
def ouvrir(t, pour, d=None): return _gonfler(X.ouvrir(_coffre(d), t, pour), 80 << 20)

# --- brancher
def script(cle):
    """Le script à coller, prêt pour cette clé."""
    return open(os.path.join(D.PAGES, "google", "relais.gs"), encoding="utf-8").read().replace("@PORTE@", hashlib.sha256(_jeton(cle).encode()).hexdigest())
def preparer():
    """La clé du futur relais : la même tant que l'installation n'est pas finie, pour qu'un script déjà collé reste bon."""
    d = lire(); c = d.get("attente") or X.b64(secrets.token_bytes(32)); d.get("attente") or noter(attente=c); return X.un64(c)
def _adresse(u):
    m = ADRESSE.search(str(u or "").strip())
    if not m: raise Pas("L'adresse doit commencer par https://script.google.com/macros/s/ et finir par /exec.")
    return m.group(0)
def _brancher(u, cle, chez_google):
    d = {"url": u, "cle": X.b64(cle), "id": "pc-" + secrets.token_hex(5)}; r = appel("bonjour", d)
    if not r.get("pc"): raise Pas("Cette clé n'est pas celle d'un PC.")
    appel("inscrire", d, boite=d["id"]); noter(**dict({k: None for k in lire()}, **d, n=0, rev=0, conv={}, conversations=True, depuis=time.time()))
    from . import partout
    partout.regler(actif=True); G.regler(commun=True)
    if chez_google is not None: garder_cle(chez_google)
    _reveil.set()
def relier(u, chez_google=False): _brancher(_adresse(u), preparer(), chez_google); poser_page()
def lien(): d = lire(); return d["url"] + "#p=" + d["cle"]
def adopter(l):
    """Un PC de plus : la ligne copiée sur un autre PC, ou lue dans le classeur."""
    m = re.search(r"#p=([\w-]{43})(?!\w)", str(l or ""))
    if not m: raise Pas("Ce n'est pas la bonne ligne. Elle commence par https://script.google.com et contient « #p= ».")
    _brancher(_adresse(l), X.un64(m.group(1)), None)
def garder_cle(oui): appel("cle", lien=lien() if oui else ""); noter(chez_google=bool(oui))
def couper():
    """Ce PC quitte le relais. Ce qu'il a déjà reste ici ; les autres continuent."""
    try: appel("inscrire", boite=moi(), oter=True)
    except (OSError, ValueError): pass
    noter(**{k: None for k in lire()}); G.regler(commun=False); _bons.clear()

PAGE = "telephone.html"
def _page(d):
    t = open(os.path.join(D.PAGES, "google", PAGE), encoding="utf-8").read(); ico = base64.b64encode(open(os.path.join(D.PAGES, "icone.png"), "rb").read()).decode()
    return t.replace("@ADRESSE@", d["url"]).replace("@ICONE@", "data:image/png;base64," + ico)
def poser_page():
    """La page du téléphone vit dans le script : ce PC la tient à jour, sans redéploiement."""
    d = lire(); t = _page(d); h = hashlib.sha256(t.encode()).hexdigest()
    if d.get("page") == h: return
    v = tuple(int(x) for x in re.findall(r"\d+", (re.search(r"PAGE_VERSION = \"([\d.]+)\"", t) or [0, "0"])[1])); la = appel("lire", cles=["page"])["r"].get("page"); lv = tuple(int(x) for x in re.findall(r"\d+", (re.search(r"PAGE_VERSION = \"([\d.]+)\"", la["d"]) or [0, "0"])[1])) if la else (0,)
    if not la or lv < v or lv == v and la["d"] != t: appel("ecrire", L=[{"c": "page", "d": t}])          # un PC pas encore à jour ne remet pas une vieille page
    noter(page=h)

# --- les conversations, les mêmes partout
def _lire_conv(i):
    try: d = json.load(open(os.path.join(HISTO, i + ".json"), encoding="utf-8")); return d if isinstance(d.get("messages"), list) else None
    except (OSError, ValueError, AttributeError): return None
def _marque(d): return hashlib.sha256(json.dumps([d.get("titre", ""), d["messages"], d.get("avec", ""), d.get("equipe") or ""], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:24]
_vues = {}
def _ici():
    """{id: marque} des conversations de ce PC. Une tâche programmée garde les siennes."""
    R = {}
    for f in sorted(glob.glob(HISTO + "/*.json"), key=os.path.getmtime, reverse=True)[:400]:
        i = os.path.basename(f)[:-5]
        if i.startswith("prog-") or not D.CID.fullmatch(i): continue
        m = os.stat(f).st_mtime_ns; v = _vues.get(i)
        if not v or v[0] != m:
            d = _lire_conv(i)
            if not d: continue
            v = _vues[i] = (m, _marque(d))
        R[i] = v[1]
    return R
def _occupe(i): f = D._fils.get(i); return bool(f and f.occupe)
def _poser_conv(i, d, t):
    if d.get("dossier") and not os.path.isdir(d["dossier"]): d.pop("dossier")          # un dossier de l'autre PC
    d.pop("claude", None); os.makedirs(HISTO, exist_ok=True); f = os.path.join(HISTO, i + ".json"); config.ecrire_json(f, d, 0o600, ensure_ascii=False); os.utime(f, (t, t)); _vues.pop(i, None)
def _bonne(d): return isinstance(d, dict) and isinstance(d.get("messages"), list) and all(isinstance(m, dict) and m.get("role") in ("system", "user", "assistant", "tool") for m in d["messages"])
def _dit(M): return [(m["role"], m.get("content")) for m in M if m["role"] in ("user", "assistant") and m.get("content")]
def _reunir(i, loin, nom):
    """La même conversation a changé ici et ailleurs. Si l'une prolonge l'autre, la plus longue l'emporte ; sinon les deux restent, chacune sous son nom."""
    l = _lire_conv(i); a, b = _dit(l["messages"]), _dit(loin["messages"])
    if a[:len(b)] == b: return "ici"
    if b[:len(a)] != a:
        k = i[:32] + "-" + secrets.token_hex(2); config.ecrire_json(os.path.join(HISTO, k + ".json"), dict(l, titre="%s (suite sur %s)" % (l.get("titre", "Conversation")[:50], socket.gethostname())), 0o600, ensure_ascii=False)
    return "loin"

def _conversations(I):
    """I : ce qui a changé dans le coffre, {id: (révision, quand, taille)}. Rend le nombre de conversations reçues."""
    E = dict(lire().get("conv") or {}); ici = _ici(); recues = 0; voulues = [i for i, (r, _t, _n) in I.items() if D.CID.fullmatch(i) and (E.get(i) or {}).get("r") != r and not _occupe(i)]; tard = {i for i in I if _occupe(i)}
    for k in range(0, len(voulues), 20):
        lot = voulues[k:k + 20]; R = appel("lire", cles=["h/" + i for i in lot])["r"]
        for i in lot:
            x = R.get("h/" + i)
            if not x: tard.add(i); continue
            e = E.get(i) or {}; change = i in ici and ici[i] != e.get("h"); efface = i not in ici and bool(e.get("h"))
            if not x["d"]:                                           # effacée ailleurs
                if not change and i in ici: os.remove(os.path.join(HISTO, i + ".json")); D._fils.pop(i, None); ici.pop(i)
                E[i] = {"r": x["r"], "h": "" if not change else "change"}; continue
            try: d = json.loads(ouvrir(x["d"], "h/" + i)); assert _bonne(d["d"])
            except (ValueError, AssertionError, KeyError, TypeError, zlib.error): E[i] = {"r": x["r"], "h": e.get("h", ""), "illisible": True}; continue
            if efface: E[i] = {"r": x["r"], "h": "retour"}; continue            # effacée ici : l'effacement partira juste après
            if change and _reunir(i, d["d"], d.get("pc", "")) == "ici": E[i] = {"r": x["r"], "h": "change"}; continue
            _poser_conv(i, d["d"], float(d["t"])); ici[i] = _marque(d["d"]); E[i] = {"r": x["r"], "h": ici[i]}; recues += 1
        noter(conv=E)
    ici = _ici(); lot, poids = [], 0
    def partir():
        nonlocal lot, poids
        if not lot: return
        for x, r in zip(lot, appel("ecrire", L=[{k: v for k, v in x.items() if k != "h"} for x in lot], _delai=180)["L"]):
            if r.get("r"): E[x["c"][2:]] = {"r": r["r"], "h": x["h"]}
        noter(conv=E); lot, poids = [], 0                            # en cas de conflit, rien n'est retenu : la version de l'autre arrive au passage suivant
    for i, h in ici.items():
        e = E.get(i) or {}
        if e.get("h") == h or _occupe(i) or i in tard: continue
        d = _lire_conv(i)
        if not d: continue
        t = fermer({"t": os.path.getmtime(os.path.join(HISTO, i + ".json")), "pc": socket.gethostname(), "d": {k: v for k, v in d.items() if k != "claude"}}, "h/" + i)
        if len(t) > MAXI: continue
        lot.append({"c": "h/" + i, "d": t, "si": e.get("r", 0), "h": h}); poids += len(t)
        if len(lot) >= 20 or poids > 3 << 20: partir()
    for i, e in list(E.items()):
        if e.get("h") and i not in ici and not os.path.exists(os.path.join(HISTO, i + ".json")): lot.append({"c": "h/" + i, "d": "", "si": e["r"], "h": ""})
        if len(lot) >= 40: partir()
    partir(); return recues, tard

def synchroniser():
    """Un passage : ce qui a changé ailleurs arrive, ce qui a changé ici part. Le reste (réglages, mémoire, compétences) passe par partout.py."""
    with _passe:
        d = lire(); r = appel("index", depuis=d.get("rev", 0)); H = {x[0][2:]: x[1:] for x in r["L"] if x[0].startswith("h/")}; n = 0; tard = set()
        if d.get("conversations", True): n, tard = _conversations(H)
        if any(x[0] == "telephones" for x in r["L"]) or "tels" not in d: _telephones_arrives()
        noter(rev=min([r["rev"]] + [H[i][0] - 1 for i in tard if i in H]), sync=time.time(), erreur=None); return n

# --- pour partout.py : le paquet de chaque PC, rangé dans le coffre
def paquets(vus):
    """[(id du PC, octets)] des paquets changés depuis « vus » {clé: révision}, tenu à jour."""
    L = [x for x in appel("index")["L"] if x[0].startswith("p/") and vus.get(x[0]) != x[1]]; R = []
    for x in L:
        y = appel("lire", cles=[x[0]])["r"].get(x[0])
        if y and y["d"]:
            try: R.append((x[0][2:], ouvrir(y["d"], x[0])))
            except (ValueError, zlib.error): pass
        vus[x[0]] = x[1]
    return R
def deposer_paquet(i, b):
    t = fermer(b, "p/" + i)
    if len(t) > MAXI * 2: raise Pas("Tes compétences pèsent %d Mo : trop pour le relais de Google. Passe par un dossier synchronisé pour elles." % (len(b) >> 20))
    return appel("ecrire", L=[{"c": "p/" + i, "d": t}], _delai=180)["L"][0].get("r")

# --- les téléphones
def telephones(): return lire().get("tels") or {}
def _telephones_arrives():
    x = appel("lire", cles=["telephones"])["r"].get("telephones"); T = {}
    if x and x["d"]:
        try: T = {i: t for i, t in json.loads(ouvrir(x["d"], "telephones")).items() if re.fullmatch(r"[a-z0-9]{4,20}", i) and isinstance(t, dict) and re.fullmatch(r"[\w-]{43}", str(t.get("cle")))}
        except (ValueError, zlib.error, AttributeError): return
    noter(tels=T, tels_r=x["r"] if x else 0)
def _changer_telephones(f):
    """Lit, change, écrit ; recommence si un autre PC vient de le faire."""
    for _ in range(4):
        _telephones_arrives(); d = lire(); T = dict(d["tels"]); f(T)
        r = appel("ecrire", L=[{"c": "telephones", "d": fermer(T, "telephones"), "si": d.get("tels_r", 0)}])["L"][0]
        if r.get("r"): noter(tels=T, tels_r=r["r"]); appel("telephones", L={hashlib.sha256(_jeton(X.un64(t["cle"])).encode()).hexdigest(): i for i, t in T.items()}); return T
    raise Pas("Un autre PC change les téléphones en ce moment. Réessaie.")
def ajouter_telephone(nom):
    i = secrets.token_hex(4); c = X.b64(secrets.token_bytes(32)); _changer_telephones(lambda T: T.update({i: {"nom": D.nettoyer_nom(nom or "Téléphone"), "cle": c, "depuis": time.time(), "pc": socket.gethostname()}}))
    accepter(i); return i
def lien_telephone(i): return "%s#t=%s.%s" % (lire()["url"], i, telephones()[i]["cle"])
def accepter(i, oui=True): noter(acceptes=sorted((set(lire().get("acceptes") or []) | {i}) if oui else set(lire().get("acceptes") or []) - {i}))
def accepte(i): return i in (lire().get("acceptes") or [])
def retirer_telephone(i): _changer_telephones(lambda T: T.pop(i, None)); accepter(i, False); _bons.pop(i, None)

def _cle_tel(i): return X.derive(X.un64(telephones()[i]["cle"]), "GUSTAVE courrier")
def ecrire(i, m):
    """Un message pour ce téléphone. Il porte le PC qui l'envoie."""
    b = "tel-" + i; appel("poster", vers=b, d=X.sceller(_cle_tel(i), json.dumps(dict(m, pc=moi()), ensure_ascii=False).encode(), b))
def _ouvrir_message(t):
    """(téléphone, message), ou None : rien n'est fait d'un message qui ne vient pas d'un téléphone connu, qui a plus d'un jour, ou qui a déjà été lu."""
    try:
        i, _p, c = t.partition("."); assert i in telephones(); m = json.loads(X.ouvrir(_cle_tel(i), c, moi())); assert isinstance(m, dict) and re.fullmatch(r"[\w-]{12,40}", m["n"]) and -AGE < m["q"] - time.time() < 900
    except (ValueError, KeyError, TypeError, AssertionError, AttributeError): return None
    lus = {n: q for n, q in (lire().get("lus") or {}).items() if q > time.time() - AGE - 900}
    if m["n"] in lus: return None
    lus[m["n"]] = m["q"]; noter(lus=lus); return i, m

def _code(i, m):
    """Le code d'ouverture du téléphone. Rend vrai s'il est bon ; sinon répond lui-même."""
    if not telephones()[i].get("code"): _telephones_arrives()          # choisi il y a un instant, sur un autre PC
    t = telephones()[i]; c = str(m.get("code") or ""); h = hashlib.sha256(c.encode()).digest(); R = lire().get("rates") or {}; r = R.get(i) or {"n": 0, "bloque": 0}
    if not t.get("code"):
        if m.get("t") != "code" or time.time() > t["depuis"] + LIEN: ecrire(i, {"t": "code", "etat": "choisir" if time.time() < t["depuis"] + LIEN else "expire"}); return False
        if D.code_faible(c): ecrire(i, {"t": "code", "etat": "faible"}); return False
        sel = secrets.token_hex(16); _changer_telephones(lambda T: T[i].update(code={"sel": sel, "h": D._brouille(c, sel)}) if i in T and not T[i].get("code") else None); _bons[i] = h; return True
    if time.time() < r["bloque"]: ecrire(i, {"t": "code", "etat": "attends", "s": round(r["bloque"] - time.time())}); return False
    if hmac.compare_digest(_bons.get(i, b""), h) or D.bon_code(t, c):
        _bons[i] = h
        if r["n"]: R.pop(i, None); noter(rates=R)
        return True
    r["n"] += 1; A.noter(t["nom"], "Code faux, par Google")
    if r["n"] >= 15: accepter(i, False); R.pop(i, None); noter(rates=R); ecrire(i, {"t": "refuse", "raison": "accepter"}); return False
    if r["n"] % D.RATES == 0: r["bloque"] = time.time() + 300
    R[i] = r; noter(rates=R); ecrire(i, {"t": "code", "etat": "faux"}); return False

def _couper_texte(e, n=24000): return dict(e, texte=e["texte"][:n] + "\n[…] La suite est sur le PC.") if len(e.get("texte") or "") > n else e
def _image(p):
    """Une image de la conversation, réduite pour le téléphone ; « » si elle ne se laisse pas lire."""
    try:
        if os.path.getsize(p) < 300_000 and p.lower().endswith((".png", ".jpg", ".jpeg", ".webp")): b = open(p, "rb").read(); g = {"jpg": "jpeg"}.get(p.rsplit(".", 1)[1].lower(), p.rsplit(".", 1)[1].lower())
        else:
            from PIL import Image, ImageOps
            i = ImageOps.exif_transpose(Image.open(p)).convert("RGB"); i.thumbnail((1280, 1280)); o = io.BytesIO(); i.save(o, "JPEG", quality=80); b, g = o.getvalue(), "jpeg"
        return "data:image/%s;base64,%s" % (g, base64.b64encode(b).decode())
    except Exception: return ""
def _pour_tel(e):
    f = e.pop("f", None)
    if e["t"] == "image" and f: e["src"] = _image(f)
    if e["t"] in ("video", "image") and not e.get("src"): return {"t": "outil", "i": e.get("i"), "texte": "Une %s est prête sur le PC" % ("vidéo" if e["t"] == "video" else "image")}
    return _couper_texte(e)

def suivre(i, f):
    """Renvoie au téléphone la réponse à mesure qu'elle s'écrit."""
    k, vu, quand = 0, None, 0; _suivis[f.id] = _suivis.get(f.id, 0) + 1; mien = _suivis[f.id]
    try:
        f.vus += 1
        while _suivis.get(f.id) == mien:
            with f.c:
                if k >= len(f.E) and f.brouillon in (None, vu) and f.occupe: f.c.wait(3)
                L = [dict(e, i=j) for j, e in enumerate(f.E[k:], k)]; b = f.brouillon; fini = not f.occupe
            k += len(L); _vif[0] = time.time(); m = {"t": "ev", "id": f.id, "L": [_pour_tel(e) for e in L]}
            if b is not None and b != vu and (time.time() - quand > 3): vu = b; quand = time.time(); m["flux"] = b[-6000:]
            if L or "flux" in m:
                try: ecrire(i, m)
                except (OSError, ValueError) as e: print("commun :", e, file=sys.stderr); time.sleep(3); k -= len(L)
            if fini and k >= len(f.E): break
            time.sleep(1.2 if vu else .1)                             # le premier mot part tout de suite, la suite par paquets
    finally: f.vus -= 1
    F = _fichiers(f)
    if F: ecrire(i, {"t": "fichiers", "id": f.id, "L": [{"k": n, "nom": os.path.basename(p), "taille": os.path.getsize(p)} for n, p in enumerate(F)]})
def _fichiers(f):
    """Ce que cette réponse a créé ou changé, d'après le journal : rien d'autre ne peut partir vers le téléphone."""
    from . import registre as J, travaux as T
    return T.bilan("", "", [x for x in reversed(J.lire(n=200)) if x.get("lot") == f.d.lot])["fichiers"][:20] if f.d.lot else []

def _liste():
    from . import cerveau as C
    return [{"id": i, "titre": t, "date": int(d), "occupe": _occupe(i)} for i, t, d in C.conversations()[:60]]
def _bonjour():
    from . import cerveau as C, fils
    e = G.lire_etat(); local = C.moteur()[1] == "gustave"
    return {"t": "pc", "nom": socket.gethostname(), "modele": e.get("nom", "") if local else "", "pret": not local or G.pret(), "message": G.message_etat() if local else "", "arret": A.arrete(), "claude": fils.etat()["claude"], "defaut": fils.etat()["defaut"], "auto": True, "jauge": fils.etat()["jauge"], "L": _liste(), "accords": [{k: x[k] for k in ("n", "texte", "source", "cid")} for x in A.en_attente()]}
def _conv(cid):
    f = D.fil(cid)
    if not f: raise Pas("Cette conversation n'est pas sur ce PC.")
    f.relire(); M = D._montrer(f.d.messages[1:] if not f.occupe else f.d.messages[1:f.base]); return f, {"t": "conv", "id": f.id, "titre": f.titre, "occupe": f.occupe, "avec": f.d.avec, "M": [_pour_tel(dict(e)) if e["t"] not in ("image", "video") else {"t": "outil", "texte": "Une %s, à voir sur le PC" % ("vidéo" if e["t"] == "video" else "image")} for e in M[-60:]]}
def _joints(L):
    R = []
    for x in (L if isinstance(L, list) else [])[:5]:
        b = base64.b64decode(str(x.get("d") or ""), validate=True)
        if not 0 < len(b) <= PIECE: raise Pas("Un fichier fait plus de 4 Mo. Au-delà, dépose-le dans ton Drive ou passe par la page directe.")
        R.append(D.recevoir(str(x.get("nom") or "fichier"), len(b), io.BytesIO(b).read))
    return R

def demander(i, m):
    """La demande d'un téléphone : la même chose que depuis la page directe (distance.py), avec les mêmes limites."""
    from . import cerveau as C, emprunt, fils
    t, cid = str(m.get("texte") or "").strip()[:60000], str(m.get("id") or "")
    if not t and not m.get("fichiers"): raise Pas("Écris une demande.")
    if cid and not D.CID.fullmatch(cid): raise Pas("Conversation incorrecte.")
    if A.arrete(): raise Pas("Tout est arrêté sur ce PC. Touche « Reprendre ».")
    if C.moteur()[1] == "gustave" and not emprunt.capable(): raise Pas(G.message_etat())
    J = _joints(m.get("fichiers")); q = "\n".join([t or "Voici un fichier."] + ["Fichier joint : " + x for x in J]); A.noter(telephones()[i]["nom"], "Demande par Google", t)
    with D._verrou:
        f = D.fil(cid) if cid else None
        if cid and not f: raise Pas("Cette conversation n'est pas encore arrivée sur ce PC. Réessaie dans une minute, ou commence-en une autre.")
        if f and f.occupe:
            if len(f.file) > 9: raise Pas("GUSTAVE répond déjà ici.")
            f.file.append(q); return f, True
        if sum(x.occupe and not x.attend for x in D._fils.values()) >= 2: raise Pas("GUSTAVE répond déjà à deux conversations. Attends que l'une finisse.")
        if not f:
            f = D.fil(time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2), True); fils.regler(f, {k: m[k] for k in ("avec", "plan") if k in m})
        elif "avec" in m and m["avec"] != f.d.avec: fils.regler(f, {"avec": m["avec"]})
        f.demander(q); return f, False

def traiter(i, m):
    t = m.get("t"); nom = telephones()[i]["nom"]
    if not accepte(i):
        if (lire().get("voulu") or {}).get("i") != i: noter(voulu={"i": i, "t": time.time()}); G.notifier("Un téléphone veut parler à ce PC", "« %s ». Pour l'accepter : GUSTAVE, Réglages, Mon GUSTAVE partout." % nom)
        return ecrire(i, {"t": "refuse", "raison": "accepter", "nom": socket.gethostname()})
    if not _code(i, m): return
    V = lire().get("tels_vus") or {}; V[i] = time.time(); noter(tels_vus=V)
    try:
        if t in ("coucou", "code"): return ecrire(i, _bonjour())
        if t == "ouvrir":
            f, c = _conv(str(m.get("id") or "")); ecrire(i, c)
            if f.occupe: threading.Thread(target=suivre, args=(i, f), daemon=True).start()
            return
        if t == "demander":
            f, attend = demander(i, m); ecrire(i, {"t": "recu", "m": m["n"], "id": f.id, "titre": f.titre or str(m.get("texte"))[:60], "attend": attend})
            if not attend: threading.Thread(target=suivre, args=(i, f), daemon=True).start()
            return
        f = D._fils.get(str(m.get("id") or ""))
        if t == "arreter":
            if f: f.file.clear(); f.d.arret.arreter()
        elif t == "accord":
            if not A.repondre(m.get("k"), m.get("ok") is True): raise Pas("Cette demande n'attend plus de réponse.")
            A.noter(nom, "Accord donné, par Google" if m.get("ok") is True else "Accord refusé, par Google")
        elif t == "choisir":
            if not f or not f.repondre(m.get("k"), m.get("valeur")): raise Pas("Cette question n'attend plus de réponse.")
        elif t == "toutarreter": A.arreter_tout(); D.arreter_fils(); A.noter(nom, "Tout arrêter, par Google"); ecrire(i, _bonjour())
        elif t == "reprendre": A.reprendre(); A.noter(nom, "Reprise, par Google"); ecrire(i, _bonjour())
        elif t == "prendre":
            L = _fichiers(f) if f else []; k = m.get("k")
            if not isinstance(k, int) or not 0 <= k < len(L): raise Pas("Ce fichier n'est plus proposé.")
            if os.path.getsize(L[k]) > PIECE: raise Pas("« %s » fait plus de 4 Mo : trop pour ce chemin. Il est sur le PC." % os.path.basename(L[k]))
            ecrire(i, {"t": "fichier", "nom": os.path.basename(L[k]), "d": base64.b64encode(open(L[k], "rb").read()).decode()}); A.noter(nom, "Fichier envoyé au téléphone", L[k])
    except (ValueError, OSError) as e: ecrire(i, {"t": "erreur", "m": m["n"], "dit": str(e)[:300]})

# --- le service
def visite():
    """Le courrier de ce PC, puis la synchronisation si quelque chose a bougé. Rend vrai s'il y avait du courrier."""
    d = lire(); r = appel("relever", boite=d["id"], depuis=d.get("n", 0)); L = r["L"]
    if r["n"] != d.get("n", 0): noter(n=r["n"])                      # avant de le faire : une coupure ne le fera pas deux fois
    if L and any(x[1].partition(".")[0] not in telephones() for x in L): _telephones_arrives()          # un téléphone ajouté depuis un autre PC
    for _n, t in L:
        x = _ouvrir_message(t)
        if x: _vif[0] = time.time(); traiter(*x)
    noter(vu=time.time(), erreur=None)
    if r.get("rev", 0) != d.get("rev", 0) or time.time() - d.get("sync", 0) > 60: synchroniser()
    return bool(L)

def veiller():
    def boucle():
        echecs = 0; page = 0
        while True:
            if not relie(): _reveil.wait(5); _reveil.clear(); continue
            try:
                visite(); echecs = 0
                if time.time() - page > 3600: poser_page(); page = time.time()
            except (OSError, ValueError, KeyError, TypeError) as e: echecs += 1; noter(erreur=str(e)[:200] or type(e).__name__)
            except Exception as e: echecs += 1; print("commun :", type(e).__name__, e, file=sys.stderr)
            _reveil.wait(min(900, 20 * 2 ** min(echecs, 6)) if echecs else VIF if time.time() - _vif[0] < TIENT else REPOS); _reveil.clear()
    threading.Thread(target=boucle, daemon=True).start()
