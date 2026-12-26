# OS XIII — la tête d'anticipation (OP9) : le modèle déjà installé apprend à deviner les mots suivants, sans être retéléchargé.
#   Certains modèles existent en deux fichiers : l'ordinaire, et le même avec une petite tête en plus qui propose les mots suivants. Le modèle les vérifie d'un coup, au lieu d'écrire mot à mot :
#   le texte reste le sien, il arrive plus vite. Ici, seule cette tête est téléchargée (14 à 530 Mo), puis ajoutée au fichier présent.
#   offre(p)                    la fiche de la tête, si ce modèle en a une et que son fichier ne l'a pas encore
#   greffer(source, tete, fiche, dest)   écrit un nouveau fichier : l'ancien n'est jamais touché avant que le nouveau ait gagné à l'essai (vitesse.py)
# Fiches : /usr/share/xiii/modeles/avances.json, relevées par outils/anticiper.py. Application développée par Matthieu Lamotte.
import functools, hashlib, json, os, shutil, struct, urllib.request
from . import config, gustave as G

T = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}
@functools.lru_cache(1)
def fiches():
    try: return json.load(open(os.path.join(config.partage("modeles"), "avances.json"), encoding="utf-8"))
    except (OSError, ValueError): return {}
def _avec(f): return f + ".avance"                                     # le fichier greffé, le temps de l'essai
def offre(p):
    from . import vitesse
    f = fiches().get(p[0]); ici = G.modele_local(p)
    try: return f if f and f["base"] == p[3] and os.path.getsize(ici) == f["octets"] and not vitesse.anticipe(p) else None          # une autre version du fichier : la tête ne lui irait pas
    except OSError: return None

def recevoir(p, f, suivre=None):
    """La tête, vérifiée. Les morceaux du fichier d'origine sont mis bout à bout."""
    d = G.modele_local(p) + ".tete"; h = hashlib.sha256(); tout = sum(b - a for a, b in f["plages"]); fait = 0
    if os.path.exists(d) and os.path.getsize(d) == tout:
        with open(d, "rb") as s:
            if hashlib.file_digest(s, "sha256").hexdigest() == f["sha256"]: return d
    if shutil.disk_usage(os.path.dirname(d)).free < f["octets"] + 2 * tout + 1e9: raise OSError("Place insuffisante pour essayer l'écriture à l'avance : il faut %s libres" % G.go((f["octets"] + 2 * tout) / 1e9 + 1))
    with open(d + ".part", "wb") as o:
        for a, b in f["plages"]:
            q = urllib.request.Request(G.HF % (f["depot"], f["fichier"]), headers={"User-Agent": "OS-XIII-GUSTAVE", "Range": "bytes=%d-%d" % (a, b - 1)})
            with urllib.request.urlopen(q, timeout=60) as r:
                if r.status != 206: raise OSError("Le site ne donne pas ce morceau")
                while m := r.read(min(1 << 20, b - a)):
                    o.write(m); h.update(m); fait += len(m)
                    if suivre: suivre(fait, tout)
    if fait != tout or h.hexdigest() != f["sha256"]: os.remove(d + ".part"); raise OSError("Téléchargement abîmé : il sera refait")
    os.replace(d + ".part", d); return d

def lire(s):
    """Le début d'un fichier de modèle ouvert : version, {clé: (place de sa valeur, sorte)}, fin des clés, {tenseur: (dimensions, sorte, place)}, fin des tenseurs, alignement, nombre de clés."""
    n = lambda c: struct.unpack("<" + c, s.read(struct.calcsize("<" + c)))[0]
    def texte(): return s.read(n("Q")).decode("utf-8", "replace")
    def sauter(t):
        if t == 8: s.seek(n("Q"), 1)
        elif t != 9: s.seek(struct.calcsize("<" + T[t]), 1)
        else:
            e, k = n("I"), n("Q")
            if e in (8, 9): [sauter(e) for _ in range(k)]
            else: s.seek(k * struct.calcsize("<" + T[e]), 1)
    if s.read(4) != b"GGUF": raise ValueError("Ce fichier n'est pas un modèle")
    v, nt, nk = n("I"), n("Q"), n("Q"); K, X, al = {}, {}, 32
    for _ in range(nk):
        k = texte(); t = n("I"); K[k] = (s.tell(), t)
        if k == "general.alignment": al = n("I")
        else: sauter(t)
    fk = s.tell()
    for _ in range(nt): m = texte(); d = [n("Q") for _ in range(n("I"))]; X[m] = (d, n("I"), n("Q"))
    return v, K, fk, X, s.tell(), al, nk
def _txt(t): b = t.encode(); return struct.pack("<Q", len(b)) + b

def greffer(source, tete, f, dest, suivre=None):
    """Le modèle et sa tête dans un seul fichier. Rien d'autre ne change : chaque morceau de l'ancien fichier est recopié tel quel."""
    with open(source, "rb") as s, open(tete, "rb") as q, open(dest + ".part", "wb") as o:
        v, K, fk, X, ft, al, nk = lire(s); rond = lambda x: (x + al - 1) // al * al; debut = rond(ft); taille = os.path.getsize(source) - debut
        if any(t[0] in X for t in f["tenseurs"]): raise ValueError("Ce modèle a déjà sa tête")
        s.seek(0); cles = bytearray(s.read(fk)); plus = b""; ajout = 0; la = 0
        for k, x in f["cles"].items():                                 # des nombres entiers : le nombre d'étages, et celui de la tête
            if k in K:
                if K[k][1] not in (4, 5): raise ValueError("Fiche inattendue : %s" % k)
                struct.pack_into("<I", cles, K[k][0], x); la = K[k][0] + 4
            else: plus += _txt(k) + struct.pack("<II", 4, x); ajout += 1
        struct.pack_into("<QQ", cles, 8, len(X) + len(f["tenseurs"]), nk + ajout); infos = s.read(ft - fk); ou = rond(taille); neufs = b""; places = []
        for nom, dims, sorte, de, octets in f["tenseurs"]:
            neufs += _txt(nom) + struct.pack("<I", len(dims)) + struct.pack("<%dQ" % len(dims), *dims) + struct.pack("<IQ", sorte, ou); places.append((ou, de, octets)); ou = rond(ou + octets)
        o.write(bytes(cles[:la or fk]) + plus + bytes(cles[la or fk:]) + infos + neufs); d = rond(o.tell()); o.write(b"\0" * (d - o.tell())); s.seek(debut); fait = 0
        while m := s.read(8 << 20):
            o.write(m); fait += len(m)
            if suivre: suivre(fait, taille)
        for ici, de, octets in places: o.write(b"\0" * (d + ici - o.tell())); q.seek(de); o.write(q.read(octets))
        o.write(b"\0" * (d + ou - o.tell()))
    os.replace(dest + ".part", dest); return dest
