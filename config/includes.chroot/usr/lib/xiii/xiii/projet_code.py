# OS XIII — ce que l'atelier de code sait faire sans fenêtre : projets à plusieurs fichiers, bibliothèques Arduino,
# exemples officiels du Kode Dot, cartes ESP32 joignables par le Wi-Fi (ArduinoOTA) et envoi sans fil. Testé par tests/suites.py.
# Application développée par Matthieu Lamotte.
import os, re, sys, glob, json, shutil, subprocess

KODE_DOT = "https://github.com/kodediy/kodedot_examples"
SOURCES = (".ino", ".cpp", ".c", ".h", ".hpp", ".py", ".txt", ".json", ".md", ".ini", ".csv")
PORT_OTA = 8021           # la carte vient y chercher le programme : seul port à ouvrir (xiii-parefeu « ota »)
SKETCH = "#include <Arduino.h>\n#include \"affichage.h\"\n\nvoid setup() {\n  Serial.begin(115200);\n  bonjour(\"%s\");\n}\n\nvoid loop() {\n  delay(1000);\n}\n"
OTA = '''// %s : une première fois par le câble, puis « Envoyer » marche par le Wi-Fi.
#include <Arduino.h>
#include <WiFi.h>
#include <ArduinoOTA.h>
#include "reseau.h"

void setup() {
  Serial.begin(115200);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_NOM, WIFI_MOT_DE_PASSE);
  while (WiFi.waitForConnectResult() != WL_CONNECTED) { Serial.println("Wi-Fi introuvable, nouvel essai"); delay(5000); ESP.restart(); }
  ArduinoOTA.setHostname("%s");
  ArduinoOTA.setPassword(CARTE_MOT_DE_PASSE);
  ArduinoOTA.begin();
  Serial.println(WiFi.localIP());
}

void loop() {
  ArduinoOTA.handle();  // à garder : sans cette ligne, la carte n'écoute plus les envois sans fil
  delay(10);
}
'''


def projet(f, racine=""):
    """Le projet auquel appartient un fichier, ou None s'il vit seul : (dossier, sorte) avec sorte = "pio", "arduino" ou "python"."""
    if not f: return None
    d = os.path.dirname(os.path.abspath(f)); h = d
    while h not in ("/", os.path.expanduser("~"), racine):
        if os.path.exists(os.path.join(h, "platformio.ini")): return h, "pio"
        h = os.path.dirname(h)
    if d in (os.path.expanduser("~"), racine): return None
    if os.path.exists(os.path.join(d, os.path.basename(d) + ".ino")): return d, "arduino"
    if os.path.exists(os.path.join(d, "main.py")): return d, "python"
    return None


def fichiers(p):
    """Fichiers à montrer, le principal d'abord. Les bibliothèques embarquées (lib/) restent dans l'ombre."""
    d, sorte = p
    dossiers = [d] if sorte != "pio" else [os.path.join(d, x) for x in ("src", "include")] + [d]
    L = [f for x in dossiers for f in sorted(glob.glob(os.path.join(glob.escape(x), "*"))) if os.path.isfile(f) and f.endswith(SOURCES) and not (x == d and sorte == "pio" and not f.endswith(".ini"))]
    tete = {"arduino": os.path.basename(d) + ".ino", "python": "main.py", "pio": "main.cpp"}[sorte]
    return sorted(L, key=lambda f: (os.path.basename(f) != tete, f.endswith(".ini"), os.path.basename(f).lower()))


def propre(nom):
    """Nom de dossier accepté par Arduino : lettres sans accent, chiffres, tirets."""
    import unicodedata
    return re.sub(r"[^A-Za-z0-9_-]+", "_", unicodedata.normalize("NFD", nom).encode("ascii", "ignore").decode()).strip("_-")[:60] or "projet"


def creer(racine, nom, langage, sans_fil=False, wifi=("", "")):
    """Nouveau projet prêt à vérifier ; renvoie le fichier principal."""
    import secrets
    base = nom = propre(nom); n = 2
    while os.path.exists(os.path.join(racine, nom)): nom = "%s_%d" % (base, n); n += 1
    d = os.path.join(racine, nom); os.makedirs(d); ec = lambda f, t: open(os.path.join(d, f), "w", encoding="utf-8").write(t)
    if langage == "python":
        ec("outils.py", "def bonjour(nom):\n    print(\"Bonjour depuis\", nom)\n"); ec("main.py", "from outils import bonjour\n\nbonjour(\"%s\")\n" % nom); return os.path.join(d, "main.py")
    c = lambda s: json.dumps(s, ensure_ascii=False)
    if sans_fil:
        ec("reseau.h", "// Vos codes. Ce fichier reste à part : ne le partagez pas avec le programme.\n#pragma once\n#define WIFI_NOM %s\n#define WIFI_MOT_DE_PASSE %s\n#define CARTE_MOT_DE_PASSE %s\n" % (c(wifi[0]), c(wifi[1]), c(secrets.token_hex(5))))
        ec(nom + ".ino", OTA % (nom, nom.replace("_", "-").lower()[:30]))
    else:
        ec("affichage.h", "#pragma once\nvoid bonjour(const char *nom);\n"); ec("affichage.cpp", "#include <Arduino.h>\n#include \"affichage.h\"\n\nvoid bonjour(const char *nom) {\n  Serial.print(\"Bonjour depuis \");\n  Serial.println(nom);\n}\n")
        ec(nom + ".ino", SKETCH % nom)
    return os.path.join(d, nom + ".ino")


# ------------------------------------------------------------------ bibliothèques Arduino (arduino-cli)
def _cli(cli, *a, delai=120):
    r = subprocess.run([cli, *a, "--format", "json"], capture_output=True, text=True, timeout=delai)
    try: d = json.loads(r.stdout or "{}")
    except ValueError: d = {}
    if r.returncode: raise RuntimeError(d.get("error") or (r.stderr.strip().splitlines() or ["arduino-cli a échoué"])[-1])
    return d


def installees(cli):
    return {(x.get("library") or {}).get("name"): (x.get("library") or {}).get("version", "") for x in _cli(cli, "lib", "list").get("installed_libraries") or []}


def chercher(cli, q, maxi=40):
    """[{nom, version, phrase, auteur}] ; « DHT.h » cherche la bibliothèque qui fournit ce fichier."""
    d = _cli(cli, "lib", "search", *(["provides:" + q] if q.endswith(".h") else q.split()), "--omit-releases-details")
    L = [{"nom": x["name"], **{k: (x.get("latest") or {}).get(v, "") for k, v in (("version", "version"), ("phrase", "sentence"), ("auteur", "author"))}} for x in d.get("libraries") or []]
    m = re.sub(r"\.h$", "", q).lower()
    return sorted(L, key=lambda x: (x["nom"].lower() != m, not x["nom"].lower().startswith(m)))[:maxi]


def installer(cli, nom): _cli(cli, "lib", "install", nom, delai=600)
def retirer(cli, nom): _cli(cli, "lib", "uninstall", nom)


def bibliotheque_manquante(console):
    m = re.search(r"fatal error: ([\w./+-]+\.h): No such file", console); return os.path.basename(m.group(1)) if m else ""


# ------------------------------------------------------------------ exemples officiels du Kode Dot
def _git(*a, delai=600):
    r = subprocess.run(["git", *a], capture_output=True, text=True, timeout=delai, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
    if r.returncode: raise RuntimeError((r.stderr.strip().splitlines() or ["git a échoué"])[-1])
    return r.stdout


def exemples(cache):
    """Noms des exemples du dépôt officiel qui se compilent ici (projets PlatformIO). Seule la liste est téléchargée."""
    if not os.path.isdir(os.path.join(cache, ".git")):
        shutil.rmtree(cache, ignore_errors=True); _git("clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse", "--no-checkout", KODE_DOT, cache)
    else: _git("-C", cache, "fetch", "-q", "--depth", "1", "origin", "HEAD"); _git("-C", cache, "reset", "-q", "--soft", "FETCH_HEAD")
    return sorted({l.split("/")[0] for l in _git("-C", cache, "ls-tree", "-r", "--name-only", "HEAD").splitlines() if l.count("/") == 1 and l.endswith("/platformio.ini")})


def exemple(cache, nom, racine):
    """Télécharge un seul exemple et en pose une copie à modifier dans racine ; renvoie son fichier principal."""
    _git("-C", cache, "sparse-checkout", "set", nom); _git("-C", cache, "checkout", "-q", "-f", "HEAD")
    d = os.path.join(racine, nom); n = 2
    while os.path.exists(d): d = os.path.join(racine, "%s_%d" % (nom, n)); n += 1
    shutil.copytree(os.path.join(cache, nom), d); return fichiers((d, "pio"))[0]


# ------------------------------------------------------------------ cartes ESP32 par le Wi-Fi
def cartes_wifi():
    """Cartes qui annoncent ArduinoOTA : [(« 192.168.1.50:3232 », nom, protégée par mot de passe)]."""
    try: o = subprocess.run(["avahi-browse", "-prt", "_arduino._tcp"], capture_output=True, text=True, timeout=8).stdout
    except (OSError, subprocess.TimeoutExpired): return []
    return lire_avahi(o)


def lire_avahi(o):
    L = {}
    for l in o.splitlines():
        f = l.split(";", 9)
        if len(f) == 10 and f[0] == "=" and f[2] == "IPv4" and re.fullmatch(r"[\d.]+", f[7]) and f[8].isdigit():
            L["%s:%s" % (f[7], f[8])] = (re.sub(r"\\(\d{3})", lambda m: chr(int(m.group(1))), f[3]), '"auth_upload=yes"' in f[9])
    return [(a, *v) for a, v in sorted(L.items())]


def espota():
    L = glob.glob(os.path.expanduser("~/.arduino15/packages/esp32/hardware/esp32/*/tools/espota.py")); return max(L, key=os.path.getmtime) if L else None


def envoi_sans_fil(cli, fqbn, dossier, adresse, mdp, sortie):
    """Commande qui compile puis envoie par le Wi-Fi. Le mot de passe passe par l'environnement, il n'est écrit nulle part à l'écran."""
    import shlex
    q = shlex.quote; ip, _, port = adresse.partition(":"); nom = os.path.basename(dossier.rstrip("/"))
    return ["sh", "-c", "%s compile --fqbn %s --build-path %s %s && python3 %s -r -i %s -p %s -P %d ${XIII_OTA:+--auth=\"$XIII_OTA\"} -f %s" % (
        q(cli), q(fqbn), q(sortie), q(dossier), q(espota() or "espota.py"), q(ip), q(port or "3232"), PORT_OTA, q(os.path.join(sortie, nom + ".ino.bin")))]


def garde_le_sans_fil(textes):
    """Vrai si le programme écoute encore les envois sans fil : sinon, après cet envoi, il faudra reprendre le câble."""
    return any("ArduinoOTA.handle" in re.sub(r"//[^\n]*|/\*.*?\*/", "", x, flags=re.S) for x in textes)
