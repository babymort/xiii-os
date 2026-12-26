# OS XIII — essais de l'écoute fine de GUSTAVE (GS3), avec un faux moteur : mise en route, panne, mémoire rendue, dictée du téléphone, son de Gustav0.
#   python3 tests/ecoute.py [dossier du paquet xiii]
# Application développée par Matthieu Lamotte.
import os, sys
sys.argv = [sys.argv[0]] + [a for a in sys.argv[1:] if a != "--garder"]; _dits = sys.stdout; sys.stdout = open(os.devnull, "w")
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "distance.py"), encoding="utf-8").read().split("# --- entrée")[0])
sys.stdout = _dits; rates.clear()
import ssl
from xiii import boitier as B, ecoute as E, ordis as OR
def dire(ok, t): print(("OK        " if ok else "ÉCHEC     ") + "GUSTAVE, écoute fine : " + t, flush=True); ok or rates.append(t)
def pas(f, *a):
    try: f(*a); return ""
    except E.Pas as e: return str(e)
SON = b"\1\0" * 16000; poses = []; vrai = E.installer; E.installer = lambda g: poses.append(g)
G.materiel = lambda: {"ram": 3.8, "coeurs": 2, "vram": 0, "avx2": True, "gpu": ""}; dire(E.manque() == ["legere"] and E.possible(), "PC de 4 Go : l'écoute légère, jamais la grosse")
G.materiel = lambda: {"ram": 7.7, "coeurs": 2, "vram": 0, "avx2": True, "gpu": ""}; a = pas(E.transcrire, SON); time.sleep(.3); pas(E.transcrire, SON); time.sleep(.2); dire("se prépare" in a and poses == ["legere", "fine"], "première fois : la préparation part seule, une seule fois, la légère d'abord")
E._m["essai"] = 0; poses.clear()
def rate(g): poses.append(2); raise E.Pas("L'écoute n'a pas pu s'installer (hors ligne)")
E.installer = rate; pas(E.transcrire, SON); time.sleep(.3); a = pas(E.transcrire, SON); dire("hors ligne" in a and poses == [2], "installation ratée : la raison est dite, pas de nouvel essai avant dix minutes")
# une archive comme celle d'aujourd'hui : les poids du modèle sont dans un fichier à part
import io, tarfile
def archive(noms):
    def telecharger(u, d, *a):
        with tarfile.open(d, "w:bz2") as t:
            for n in noms: i = tarfile.TarInfo("sherpa/" + n); i.size = 3; t.addfile(i, io.BytesIO(b"abc"))
    return telecharger
tele, bib = G.telecharger, E.parole._biblis; E.parole._biblis = lambda: None; G.telecharger = archive(["encoder.int8.onnx", "encoder.int8.weights", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt", "README.md", "../../../sortie.onnx"]); vrai("fine")
dire(sorted(os.listdir(E.dossier("fine") + "/modele")) == ["decoder.int8.onnx", "encoder.int8.onnx", "encoder.int8.weights", "joiner.int8.onnx", "sortie.onnx", "tokens.txt"] and E.pret("fine") and E.meilleur() == "fine", "les poids rangés à part sont gardés, le reste non")
G.telecharger = archive(["encoder.onnx", "decoder.onnx", "joiner.onnx", "tokens.txt"]); vrai("legere"); G.materiel = lambda: {"ram": 3.8, "coeurs": 2, "vram": 0, "avx2": True, "gpu": ""}; dire("t a v e" in open(E.dossier("legere") + "/modele/noms.txt").read() and E.meilleur() == "legere", "sur un petit PC, la légère répond même si l'autre est là"); G.materiel = lambda: {"ram": 7.7, "coeurs": 2, "vram": 0, "avx2": True, "gpu": ""}
E.shutil.rmtree(E.dossier("legere")); E.shutil.rmtree(E.dossier("fine")); G.telecharger = archive(["tokens.txt"]); dire("incomplet" in pas(vrai, "fine") and not E.pret(), "une archive incomplète n'est jamais prise pour prête"); G.telecharger, E.parole._biblis = tele, bib
place = E.shutil.disk_usage; E.shutil.disk_usage = lambda p: type("P", (), {"free": 1 << 30})(); dire("Go libres" in pas(vrai, "fine") and not os.path.exists(E.dossier("fine")), "disque plein : rien n'est commencé"); E.shutil.disk_usage = place

# faux moteur, à la place d'une installation d'avant le 26/12 : répond par la taille reçue, meurt au mot « 13 »
E.dossier = lambda g="fine": E._ancien(); E.preparer = lambda *_a: None
os.makedirs(E.dossier() + "/env/bin"); os.makedirs(E.dossier() + "/modele"); open(E.dossier() + "/pret", "w").close(); lances = M + "/lances"
script("moteur", ""); open(E.dossier() + "/env/bin/python", "w").write('''#!%s
import sys, struct, json, os
open(%r, "a").write("x"); print(json.dumps({"pret": True}), flush=True)
while len(t := sys.stdin.buffer.read(4)) == 4:
    b = sys.stdin.buffer.read(struct.unpack("!I", t)[0])
    if b[:2] == b"\\x0d\\0" and os.path.getsize(%r) < 2: sys.exit(1)
    print(json.dumps({"texte": "Range les ruches de mardi, %%d octets." %% len(b)}), flush=True)
''' % (sys.executable, lances, lances)); os.chmod(E.dossier() + "/env/bin/python", 0o755); n = lambda: os.path.getsize(lances)
dire(E.transcrire(b"\r\0" * 16000) == "Range les rushes de mardi, 32000 octets." and n() == 2, "moteur mort en route : relancé, et la phrase n'est pas perdue"); E.transcrire(SON); dire(n() == 2 and E.transcrire(b"\0" * 100) == "", "le moteur reste chargé d'une phrase à l'autre ; un claquement ne donne rien")
dire(str(E.MAXI * 32000) in E.transcrire(SON * (E.MAXI + 9)), "une minute au plus"); E.ranger(); a = E._m["p"].poll(); E._m["vu"] = 0; E.ranger(); dire(a is None and E._m["p"] is None, "un quart d'heure sans servir : la mémoire est rendue")
E.chauffer(); fin = time.time() + 5
while not E._m["p"] and time.time() < fin: time.sleep(.05)
dire(n() == 3, "au nom de Gustav0, le moteur se charge d'avance")
dire([E.corriger(t) for t in ("Copie les ruches", "Une ruche au jardin", "Récolte mes ruches et le miel", "à 800 isos", "un Sony fixe trois", "l'atem et le n d i")] == ["Copie les rushes", "Une ruche au jardin", "Récolte mes ruches et le miel", "à 800 ISO", "un Sony FX3", "l'ATEM et le NDI"], "mots de plateau remis, sans toucher aux vraies ruches")

# --- téléphone
OUV = "482913"
def aller(m, u, d=None, b=None, brut=None, **plus):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=20); c.request(m, u, brut if brut is not None else json.dumps(d) if d is not None else None, {"Host": HOTE, "Origin": "https://" + HOTE, "Content-Type": "application/json" if d is not None else "application/octet-stream", "Cookie": "%s=%s" % (D.BISCUIT, b or ""), **plus}); r = c.getresponse(); return r.status, json.loads(r.read() or b"{}"), r.headers
J = aller("POST", "/api/associer", {"code": D.nouveau_code(), "nom": "iPhone", "ouverture": OUV})[2]["Set-Cookie"].split("=", 1)[1].split(";")[0]
x = aller("POST", "/api/voix", b=J, brut=SON); dire(x[:2] == (200, {"texte": "Range les rushes de mardi, 32000 octets."}) and aller("GET", "/api/etat", b=J)[1]["voix"], "dictée du téléphone : le texte revient, sans être envoyé")
dire([aller("POST", "/api/voix", brut=SON)[0], aller("POST", "/api/voix", b=J, brut=b"")[0], aller("POST", "/api/voix", b=J, brut=b"", **{"Content-Length": str(E.MAXI * 32000 + 2)})[0]] == [401, 413, 413] and "/api/voix" in OR.PERMIS, "appareil inconnu, son vide ou trop long refusés")
D._ouverts.clear(); dire(aller("POST", "/api/voix", b=J, brut=SON)[0] == 423, "page fermée : rien n'est écouté")

# --- Gustav0
s = B.ouvrir(0, "127.0.0.1"); D.inscrire("Gustav0", "G" * 40, genre="boitier", perso=False)
def boite(m, u, b=None, j="G" * 40): c = http.client.HTTPSConnection("127.0.0.1", s.server_address[1], timeout=20, context=ssl._create_unverified_context()); c.request(m, u, b, {"Authorization": "Bearer " + j}); r = c.getresponse(); return r.status, json.loads(r.read() or b"{}")
dire(boite("POST", "/ecouter", SON) == (200, {"texte": "Range les rushes de mardi, 32000 octets."}) and boite("POST", "/ecouter", SON, "x")[0] == 401 and boite("POST", "/ecouter", b"")[0] == 413 and boite("GET", "/etat?parle")[0] == 200, "le son de Gustav0 est transcrit, celui d'un inconnu refusé")
os.remove(E.dossier() + "/pret"); dire(boite("POST", "/ecouter", SON)[0] == 503 and aller("POST", "/api/ouvrir", {"code": OUV}, J)[0] == 200 and aller("POST", "/api/voix", b=J, brut=SON)[0] == 503, "écoute fine absente : dit clairement, Gustav0 garde ce qu'il avait compris")
dire(not [f for d, _s, F in os.walk(M) for f in F if f.endswith((".wav", ".pcm", ".raw", ".webm"))], "aucun son gardé sur le disque"); E._m["p"] and E._m["p"].kill()
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); os._exit(1 if rates else 0)
