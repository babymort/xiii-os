# OS XIII — GUSTAVE et Google Drive (GD7) : un dossier « GUSTAVE » dans ton Drive, et une boîte aux lettres quand la liaison directe est coupée.
#   « Pour GUSTAVE » : ce que tu y déposes arrive dans Téléchargements/GUSTAVE/Drive. « Résultats » : ce que GUSTAVE a fait pour une demande venue de loin.
#   Courrier : la page du téléphone, même sans liaison, prépare un petit fichier « gustave-demande-….txt » que tu enregistres n'importe où dans ton Drive.
#   Il est chiffré pour ce PC, signé par une clé qui ne sort pas du téléphone, et porte ton code d'ouverture : le reste est ignoré, et une demande ne sert qu'une fois.
# Accès : le compte Google des « Comptes en ligne », celui de la Boîte. Aucun identifiant à créer. Rien n'est jamais supprimé ici ni là-bas, sauf une demande lue, mise à la corbeille de Drive.
# Fichier : ~/.local/share/xiii/gustave/drive.json. Application développée par Matthieu Lamotte.
import datetime, hashlib, http.client, json, os, re, shutil, sys, threading, time, urllib.error, urllib.parse, urllib.request
from . import accords as A, config, gustave as G, pousser

API, ENVOI = "https://www.googleapis.com/drive/v3", "https://www.googleapis.com/upload/drive/v3"
GOA, DOSSIER, TOUS, GROS = "org.gnome.OnlineAccounts", "application/vnd.google-apps.folder", 60, 5 << 30        # une visite par minute ; 5 Go par fichier
EXPORTS = {"document": (".docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"), "spreadsheet": (".xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
           "presentation": (".pptx", "application/vnd.openxmlformats-officedocument.presentationml.presentation"), "drawing": (".png", "image/png")}
CHAMPS = "nextPageToken,files(id,name,mimeType,md5Checksum,modifiedTime,size,ownedByMe)"
AGE = 7 * 86400                                                      # une demande plus vieille ne compte plus
_verrou = threading.RLock()

def _f(): return os.path.join(G.DOSSIER, "drive.json")
def lire():
    try: return json.load(open(_f(), encoding="utf-8"))
    except (OSError, ValueError): return {}
def noter(**kv):
    with _verrou: d = lire(); d.update(kv); os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), d, 0o600, ensure_ascii=False)
def actif(): return bool(G.reglage().get("drive"))

# --- le compte
def comptes():
    """[(identifiant, adresse, à reconnecter)] des comptes Google en ligne qui ont les fichiers."""
    from gi.repository import Gio
    try: O = Gio.bus_get_sync(Gio.BusType.SESSION, None).call_sync(GOA, "/org/gnome/OnlineAccounts", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects", None, None, Gio.DBusCallFlags.NONE, 5000, None).unpack()[0]
    except Exception: return []
    R = []
    for p, I in O.items():
        a = I.get(GOA + ".Account") or {}
        if a.get("ProviderType") == "google" and GOA + ".Files" in I and not a.get("FilesDisabled"): R.append((p, a.get("PresentationIdentity", ""), bool(a.get("AttentionNeeded"))))
    return R

def jeton():
    from gi.repository import Gio
    C = comptes(); v = G.reglage().get("drive"); c = next((c for c in C if c[1] == v), None)
    if not c: raise OSError("Le compte Google %s n'est plus dans les Comptes en ligne, ou aucune session n'a été ouverte depuis l'allumage" % (v if isinstance(v, str) else ""))
    b = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    try: b.call_sync(GOA, c[0], GOA + ".Account", "EnsureCredentials", None, None, Gio.DBusCallFlags.NONE, 30000, None); return b.call_sync(GOA, c[0], GOA + ".OAuth2Based", "GetAccessToken", None, None, Gio.DBusCallFlags.NONE, 30000, None).unpack()[0]
    except Exception: raise OSError("Le compte Google demande à être reconnecté (Comptes en ligne)")

# --- Drive
def appel(methode, url, corps=None, genre="application/json", entetes=None, brut=False, **q):
    if isinstance(corps, dict): corps = json.dumps(corps).encode()
    r = urllib.request.Request(url + ("?" + urllib.parse.urlencode(q) if q else ""), corps, dict({"Authorization": "Bearer " + jeton()}, **({"Content-Type": genre} if corps is not None else {}), **(entetes or {})), method=methode)
    try: rep = urllib.request.urlopen(r, timeout=60)
    except urllib.error.HTTPError as e:
        t = e.read(3000).decode(errors="replace")
        raise OSError({401: "Google demande de reconnecter le compte", 403: "Google a refusé : " + ("trop de demandes, nouvel essai bientôt" if "ateLimit" in t else "le Drive est plein" if "storageQuota" in t else "accès aux fichiers non autorisé"), 404: "Introuvable dans Drive"}.get(e.code, "Google Drive répond %d" % e.code)) from e
    if brut: return rep
    with rep: return json.loads(rep.read() or b"{}")

def _q(t): return t.replace("\\", "\\\\").replace("'", "\\'")
def chercher(q):
    R, p = [], None
    while True:
        d = appel("GET", API + "/files", q=q + " and trashed = false", fields=CHAMPS, pageSize=200, orderBy="modifiedTime desc", **({"pageToken": p} if p else {})); R += d.get("files", []); p = d.get("nextPageToken")
        if not p or len(R) >= 1000: return R

def dossier(nom, parent="root"):
    """L'identifiant de ce dossier, créé s'il manque."""
    L = chercher("name = '%s' and mimeType = '%s' and '%s' in parents" % (_q(nom), DOSSIER, parent)); return L[0]["id"] if L else appel("POST", API + "/files", {"name": nom, "mimeType": DOSSIER, "parents": [parent]}, fields="id")["id"]

def dossiers():
    d = lire().get("dossiers")
    if not d or d.get("compte") != G.reglage().get("drive"): g = dossier("GUSTAVE"); d = {"compte": G.reglage().get("drive"), "pour": dossier("Pour GUSTAVE", g), "resultats": dossier("Résultats", g)}; noter(dossiers=d)
    return d

# --- ce que tu déposes arrive ici
def ici():
    from gi.repository import GLib
    return os.path.join(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or os.path.expanduser("~/Téléchargements"), "GUSTAVE", "Drive")

def _propre(n): return re.sub(r"[/\0\r\n]", "-", n).strip(" .")[:150] or "fichier"
def _libre(p):
    b, e = os.path.splitext(p); i = 2
    while os.path.lexists(p): p = "%s (%d)%s" % (b, i, e); i += 1
    return p

def recevoir():
    """Rend les fichiers arrivés. Un fichier changé ici n'est jamais remplacé : la nouvelle version vient à côté."""
    vus = lire().get("recus") or {}; R = []; pile = [(dossiers()["pour"], ici(), 0)]
    while pile:
        d, local, n = pile.pop()
        for f in chercher("'%s' in parents" % d):
            nom = _propre(f["name"])
            if f["mimeType"] == DOSSIER:
                if n < 5: pile.append((f["id"], os.path.join(local, nom), n + 1))
                continue
            g = f["mimeType"].removeprefix("application/vnd.google-apps."); x = EXPORTS.get(g) if g != f["mimeType"] else ("", "")
            if x is None: continue                                    # raccourci, formulaire… : rien à télécharger
            marque = f.get("md5Checksum") or f["modifiedTime"]; v = vus.get(f["id"]) or {}
            if v.get("marque") == marque: continue
            taille = int(f.get("size") or 0); os.makedirs(local, exist_ok=True)
            if taille > GROS or shutil.disk_usage(local).free < taille + (2 << 30): vus[f["id"]] = {"marque": marque}; G.notifier("Fichier trop lourd dans Drive", "« %s » n'a pas été copié sur ce PC : 5 Go au plus, et 2 Go doivent rester libres." % nom); continue
            p = os.path.join(local, nom + ("" if nom.endswith(x[0]) else x[0])); tmp = os.path.join(local, "." + hashlib.sha1(f["id"].encode()).hexdigest()[:12] + ".part")
            try:
                with appel("GET", API + "/files/" + f["id"] + ("/export" if x[0] else ""), brut=True, **({"mimeType": x[1]} if x[0] else {"alt": "media"})) as r, open(tmp, "wb") as o: shutil.copyfileobj(r, o, 1 << 20)
                if f.get("md5Checksum"):
                    with open(tmp, "rb") as o:
                        if hashlib.file_digest(o, "md5").hexdigest() != f["md5Checksum"]: raise OSError("« %s » est arrivé abîmé, nouvel essai bientôt" % nom)
                if not (v.get("chemin") == p and os.path.exists(p) and os.stat(p).st_mtime_ns == v.get("mtime")): p = _libre(p)
                os.replace(tmp, p)
            except http.client.HTTPException as e: raise OSError("Téléchargement coupé") from e
            finally:
                if os.path.exists(tmp): os.remove(tmp)
            vus[f["id"]] = {"marque": marque, "chemin": p, "mtime": os.stat(p).st_mtime_ns}; R.append(p); noter(recus=vus)
    noter(recus=vus); return R

# --- les résultats y remontent
def monter(p, parent):
    """Envoi par morceaux. Le même fichier envoyé deux fois se met à jour ; Drive garde l'ancienne version trente jours."""
    n = os.path.getsize(p); m = lire().get("montes") or {}; i = m.get(p)
    if n > GROS: raise OSError("« %s » dépasse 5 Go" % os.path.basename(p))
    def ouvrir(i): return appel("PATCH" if i else "POST", ENVOI + "/files" + ("/" + i if i else ""), {"name": os.path.basename(p)} if i else {"name": os.path.basename(p), "parents": [parent]}, brut=True, entetes={"X-Upload-Content-Length": str(n)}, uploadType="resumable", fields="id")
    try: r = ouvrir(i)
    except OSError as e:
        if not i or "Introuvable" not in str(e): raise
        r = ouvrir(None)                                             # retiré de Drive entre-temps
    u = r.headers["Location"]; r.close()
    if not u.startswith("https://www.googleapis.com/") and not u.startswith(ENVOI): raise OSError("Réponse inattendue de Google")
    with open(p, "rb") as f:
        fait = 0
        while True:
            b = f.read(8 << 20); q = urllib.request.Request(u, b, {"Content-Range": "bytes %s/%d" % ("%d-%d" % (fait, fait + len(b) - 1) if b else "*", n)}, method="PUT"); fait += len(b)
            try:
                with urllib.request.urlopen(q, timeout=300) as r: i = json.loads(r.read() or b"{}").get("id"); break
            except urllib.error.HTTPError as e:
                if e.code != 308 or fait >= n: raise OSError("Envoi interrompu (%d)" % e.code) from e
    with _verrou: m = lire().get("montes") or {}; m[p] = i; noter(montes=dict(list(m.items())[-500:]))
    return i

def deposer(x):
    """Un travail demandé de loin est fini : sa réponse et ses fichiers vont dans « Résultats »."""
    b = x["bilan"]; d = os.path.join(G.DOSSIER, "drive-reponses"); L = ["Demande : " + x["texte"], "", {"fait": "Fait", "rate": "N'a pas abouti"}.get(x["etat"], x["etat"]) + ", le %s." % time.strftime("%d/%m/%Y à %H:%M"), "", b.get("texte", "")]
    for t, k in (("Ce qui a été fait", "faits"), ("Ce qui a échoué", "rates"), ("Fichiers", "fichiers")):
        if b.get(k): L += ["", t + " :"] + ["- " + (os.path.basename(y) if k == "fichiers" else y) for y in b[k]]
    try:
        os.makedirs(d, mode=0o700, exist_ok=True); p = os.path.join(d, "Réponse %s.txt" % time.strftime("%d-%m-%Y %Hh%M%S")); r = dossiers()["resultats"]
        with open(p, "w", encoding="utf-8") as f: f.write("\n".join(L).replace("**", "") + "\n")
        for y in [p] + b.get("fichiers", []): monter(y, r)
        os.remove(p); noter(erreur="")
    except (OSError, ValueError, KeyError) as e: noter(erreur=str(e)[:200]); print("drive :", e, file=sys.stderr)

# --- le courrier
def _cle():
    from Cryptodome.PublicKey import ECC
    f = os.path.join(G.DOSSIER, "cle-courrier.pem")
    try: return ECC.import_key(open(f).read())
    except (OSError, ValueError): pass
    k = ECC.generate(curve="P-256"); os.makedirs(G.DOSSIER, exist_ok=True); t = f + ".tmp%d" % os.getpid()
    with open(os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as o: o.write(k.export_key(format="PEM"))
    os.replace(t, f); return k
def cle_publique(): return pousser.b64(pousser._point(_cle()))

def cle_appareil(der):
    """Vérifie la clé de signature donnée par la page (P-256). Lève ValueError."""
    from Cryptodome.PublicKey import ECC
    try: k = ECC.import_key(pousser.un64(der)); assert k.curve == "NIST P-256" and not k.has_private(); return der
    except (ValueError, TypeError, AssertionError, IndexError): raise ValueError("Clé de courrier refusée")

def ouvrir(t):
    """(appareil, demande) d'une enveloppe, ou None si elle n'est pas pour ce PC, pas d'un appareil associé, trop vieille ou déjà lue. L'ordre compte : rien ne se déchiffre avant la signature."""
    from Cryptodome.Cipher import AES
    from Cryptodome.Hash import SHA256
    from Cryptodome.PublicKey import ECC
    from Cryptodome.Signature import DSS
    from . import distance as D
    try:
        e = json.loads(t); a = next((a for a in D.appareils() if a["id"] == e["app"] and a.get("courrier")), None)
        if not a or e["v"] != 1 or e["pc"] != cle_publique(): return None
        signe = "|".join(("GUSTAVE courrier 1", e["app"], e["pc"], e["eph"], e["iv"], e["c"])).encode()
        DSS.new(ECC.import_key(pousser.un64(a["courrier"])), "fips-186-3").verify(SHA256.new(signe), pousser.un64(e["s"]))
        q = pousser.un64(e["eph"]); iv = pousser.un64(e["iv"]); c = pousser.un64(e["c"])
        if len(q) != 65 or q[0] != 4 or len(iv) != 12: return None
        k = _cle(); s = int((ECC.construct(curve="P-256", point_x=int.from_bytes(q[1:33], "big"), point_y=int.from_bytes(q[33:], "big")).pointQ * k.d).x).to_bytes(32, "big")
        d = json.loads(AES.new(pousser._hkdf(q, s, b"GUSTAVE courrier 1", 32), AES.MODE_GCM, nonce=iv).decrypt_and_verify(c[:-16], c[-16:]))
        if not isinstance(d["texte"], str) or not isinstance(d["code"], str) or not re.fullmatch(r"[\w-]{16,40}", d["n"]) or not -AGE < d["t"] - time.time() < 600: return None
    except (ValueError, KeyError, TypeError, IndexError, AttributeError): return None
    with _verrou:
        lus = {n: t for n, t in (lire().get("lus") or {}).items() if t > time.time() - AGE - 3600}
        if d["n"] in lus: return None
        lus[d["n"]] = d["t"]; noter(lus=lus)                         # avant de le faire : une coupure ne le fera pas deux fois
    return a, d

def courrier():
    """Lit les demandes déposées n'importe où dans ton Drive. Rend leur nombre."""
    from . import distance as D, travaux as T
    n = 0; laisses = set(lire().get("laisses") or [])
    for f in reversed(chercher("name contains 'gustave-demande-'")):
        if f["id"] in laisses or not f.get("ownedByMe") or f["mimeType"] == DOSSIER or int(f.get("size") or 0) > 200000: continue
        with appel("GET", API + "/files/" + f["id"], brut=True, alt="media") as r: x = ouvrir(r.read(200001).decode("utf-8", "replace"))
        if not x: laisses.add(f["id"]); noter(laisses=list(laisses)[-300:]); A.noter("", "Courrier ignoré", f["name"]); continue        # laissé là : il est peut-être pour un autre PC
        appel("PATCH", API + "/files/" + f["id"], {"trashed": True}); a, d = x
        if time.time() < a.get("bloque", 0) or not D.bon_code(a, d["code"]):
            A.noter(a["nom"], "Courrier refusé"); pousser.envoyer("Demande par Drive refusée", "Le code d'ouverture n'était pas le bon."); time.time() < a.get("bloque", 0) or D.rate(a); continue
        A.noter(a["nom"], "Demande par Drive", d["texte"]); T.ajouter([d["texte"]], a["nom"] + ", par Drive"); n += 1
    return n

# --- le service
def visite():
    """Une visite complète. Rend une phrase s'il y a eu un souci."""
    try:
        L = recevoir()
        if L: G.notifier("Arrivé de Google Drive", ", ".join(os.path.basename(p) for p in L[:5]) + (" et %d autres" % (len(L) - 5) if len(L) > 5 else ""))
        if not A.arrete() and pousser.possible(): courrier()
        noter(erreur="", vu=time.time()); return ""
    except (OSError, ValueError, KeyError) as e:
        if isinstance(e, OSError) and "Introuvable" in str(e): noter(dossiers=None)            # le dossier a été retiré de Drive : il sera refait
        noter(erreur=str(getattr(e, "reason", e))[:200]); return str(e)

def veiller():
    def boucle():
        echecs = 0
        while True:
            if actif():
                try: echecs = echecs + 1 if visite() else 0
                except Exception as e: echecs += 1; print("drive :", e, file=sys.stderr)
            time.sleep(min(1800, TOUS * 2 ** min(echecs, 5)) if actif() else 5)
    threading.Thread(target=boucle, daemon=True).start()
