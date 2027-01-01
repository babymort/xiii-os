#!/usr/bin/env python3
# OS XIII — ta propre voix (parole.py) : apprise au micro en lisant une phrase affichée, gardée sur ce PC, effacée d'un geste.
#   python3 tests/voix_perso.py [--reel] [--vues=dossier]          --reel : vraie voix téléchargée, apprise d'une voix de synthèse, et relue par la vraie écoute
# Application développée par Matthieu Lamotte.
import array, base64, math, os, re, struct, sys, tempfile, time, wave
vues = next((a for a in sys.argv[1:] if a.startswith("--vues=")), "")[7:]; VRAI = os.path.expanduser("~")
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
from xiii import config
P_ = next((d for d in (os.path.join(ICI[0], "partage"), os.path.join(ICI[0], "../../share/xiii")) if os.path.isdir(d)), "")
if P_: config.partage = lambda n: os.path.join(P_, n)
from xiii import ecoute as E, gustave as G, parole as P
from xiii.francais import plat
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Ta voix : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
def leve(*a):
    try: P.apprendre(*a); return ""
    except ValueError as e: return str(e)
def son(duree, force=9000, hz=24000): return base64.b64encode(array.array("h", [int(force * math.sin(i * .05) * (.6 + .4 * math.sin(i * .0009))) for i in range(int(hz * duree))]).tobytes()).decode()
F = P.PHRASES[0]; faux = "--reel" not in sys.argv

if not faux:
    for p in ("siwis", "pocket"):
        t = time.time(); P.installer(p, True); dire(P.present(p), "la vraie voix %s s'installe (%d s)" % (p, time.time() - t), P._e["erreur"])
    a, hz = P._parler(F, P.PAR_ID["siwis"], 1); k = hz / 24000; S_ = base64.b64encode(struct.pack("<%dh" % int(len(a) / k), *(int(max(-1, min(1, a[min(len(a) - 1, int(i * k))])) * 30000) for i in range(int(len(a) / k))))).decode()
    fin = time.time() + 400; r = "L'écoute se prépare"
    while time.time() < fin and ("prépare" in r or "minute" in r): r = leve(S_, F); time.sleep(3)
    dire(r == "" and P.reglage()["voix"] == "perso", "la vraie écoute reconnaît la phrase, la voix est apprise", r); dire("reconnu" in leve(S_, P.PHRASES[1]), "une autre phrase que celle affichée est refusée")
    for v in ("perso", "estelle", "fabien"):
        t = time.time(); w = P.dire("Le premier plan se tourne devant la mairie, et il fera froid sur le quai.", v); d = time.time() - t
        with wave.open(__import__("io").BytesIO(w)) as x: n, hz = x.getnframes(), x.getframerate(); b = array.array("h", x.readframes(n))
        k = hz / 16000; dit = E.transcrire(array.array("h", [b[min(n - 1, int(i * k))] for i in range(int(n / k))]).tobytes()); dire("mairie" in plat(dit) and "quai" in plat(dit), "%s se comprend, %.1f s de son en %.1f s : %s" % (v, n / hz, d, dit), dit)
        dire(len(P.dire("D'accord.", v)) > 12000, "%s dit aussi un mot court" % v)
    E.ranger(); print("\n%d raté(s)" % len(rates)); sys.stdout.flush(); os._exit(min(len(rates), 9))

# --- les règles, sans rien télécharger
dire("Télécharge" in leve(son(9), F), "sans la voix Pocket, il dit quoi faire"); os.makedirs(P._d("pocket", "voices")); open(P._d("pocket", "pret"), "w").close(); entendu = [F]; E.transcrire = lambda s: (long.append(len(s)), entendu[0])[1]; long = []
dire("affichée" in leve(son(9), "Une phrase à moi"), "seulement une phrase choisie ici"); dire("entre 5 et 30" in leve(son(2), F) and "entre 5 et 30" in leve(son(40), F), "trop court ou trop long : refusé"); dire("à peine" in leve(son(9, 300), F), "trop faible : il le dit"); dire("sature" in leve(base64.b64encode(array.array("h", [32767 if i % 50 < 25 else -32768 for i in range(24000 * 9)]).tobytes()).decode(), F), "saturé : il le dit"); dire("illisible" in leve("pas du son", F), "un envoi abîmé ne casse rien")
entendu[0] = "Un discours célèbre qui parle de tout autre chose et dure longtemps"; dire("reconnu" in leve(son(9), F) and not os.path.exists(P._perso()), "l'enregistrement d'autre chose ne passe pas, et rien n'est gardé")
entendu[0] = "Ce matin j'ai ouvert les volets sur un grand ciel gris et le café était déjà près j'ai relu mes notes rangé trois câbles puis je suis parti vers la gare"; silence = base64.b64encode(b"\0\0" * 48000 + base64.b64decode(son(9)) + b"\0\0" * 72000).decode(); dire(leve(silence, F) == "", "une lecture un peu approximative passe")
with wave.open(P._perso()) as w: d = w.getnframes() / w.getframerate()
dire(9 <= d <= 9.6 and P.reglage()["voix"] == "perso" and P.catalogue()["perso"]["la"] and abs(long[-1] / 32000 - d) < .2, "les silences sont coupés, et GUSTAVE prend cette voix", (d, long[-1] / 32000)); dire(sys.platform == "win32" or os.stat(P._perso()).st_mode & 0o77 == 0, "le fichier n'est lisible que par la personne")
x = P._son(b"RIFF\0\0\0\0WAVEfmt \x10\0\0\0" + struct.pack("<HHIIHH", 3, 1, 24000, 96000, 4, 32) + b"fact\4\0\0\0\0\0\0\0data\x08\0\0\0" + struct.pack("<2f", .5, -.25)); dire(x == ([.5, -.25], 24000) and len(P._son(open(P._perso(), "rb").read())[0]) > 200000, "les deux sortes de son se lisent", x)
dire(not any(v["id"] == "perso" for v in P.catalogue()["voix"]), "elle n'est pas mêlée aux voix à télécharger"); vu = []; P._parler = lambda t, v, s, l="fr": (vu.append((t, v[0], s)), ([.1] * 2400, 24000))[1]; P.regler({"vitesse": 1.4, "hauteur": 4}); P.dire("Bonjour."); dire(vu == [("Bonjour.", "perso", 1)], "elle garde le rythme et la hauteur de la personne", vu)

def page():
    try: from playwright.sync_api import sync_playwright
    except ImportError: return print("SAUTÉ     la page : Playwright n'est pas installé")
    from xiii import page_locale as L
    mic = os.path.join(H, "micro.wav")
    with wave.open(mic, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(array.array("h", [int(9000 * math.sin(i * .025) * (.6 + .4 * math.sin(i * .00045))) for i in range(48000 * 20)]).tobytes())
    G.pret = G.repond = lambda: True; G.eveille = lambda *a, **k: True; G.ecrire_etat(actif="standard", ctx=8192, nom="Moyen", etape="pret", places=1); s = L.ouvrir(0); X = []; os.environ["HOME"] = os.environ["USERPROFILE"] = VRAI; P.effacer(); P.random.sample = lambda L_, n: [F]
    with sync_playwright() as w:
        b = w.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--use-file-for-fake-audio-capture=" + mic], channel=os.environ.get("GUSTAVE_NAVIGATEUR") or None); c = b.new_context(viewport={"width": 1280, "height": 900}, permissions=["microphone"]); p = c.new_page(); p.on("pageerror", lambda e: X.append(str(e))); photo = lambda n: vues and p.screenshot(path=os.path.join(vues, n + ".png"))
        p.goto(L.adresse(s.server_port)); p.wait_for_selector("#texte:visible", timeout=15000); p.evaluate("ouvrirHub('voix')"); p.wait_for_selector("#hupage :text('Lui apprendre ta voix')"); photo("v1"); p.click("#hupage button:text-is('Commencer')"); p.wait_for_selector(".mavoix"); dire(F[:40] in p.inner_text(".mavoix") and "Seulement la tienne" in p.inner_text(".mavoix") and not p.query_selector(".mavoix input[type=file]"), "la page montre la phrase à lire, et n'accepte aucun fichier"); photo("v2")
        entendu[0] = "rien à voir"; p.click(".mavoix .fort"); p.wait_for_timeout(1000); photo("v3"); p.wait_for_timeout(6500); p.click(".mavoix .fort"); p.wait_for_selector(".mavoix .erreur", timeout=15000); dire("reconnu" in p.inner_text(".mavoix .erreur"), "une mauvaise lecture se recommence sur place"); entendu[0] = F
        p.click(".mavoix .fort"); p.wait_for_timeout(7500); p.click(".mavoix .fort"); p.wait_for_selector("#hupage :text('GUSTAVE parle avec ta voix')", timeout=15000); dire(P.reglage()["voix"] == "perso" and not p.query_selector(".mavoix"), "du micro à la voix de GUSTAVE, en deux touches"); photo("v4")
        p.set_viewport_size({"width": 390, "height": 860}); p.wait_for_timeout(300); dire(not p.evaluate("document.querySelector('#hupage').scrollWidth > document.querySelector('#hupage').clientWidth + 1"), "étroit, rien ne déborde"); p.click("#hupage button:text-is('Refaire')"); p.wait_for_selector(".mavoix"); photo("v5"); p.keyboard.press("Escape"); p.wait_for_timeout(200)
        p.click("#hupage button:text-is('Effacer') >> nth=0"); p.wait_for_selector("dialog.sur"); p.click("dialog.sur button:text-is('Effacer')"); p.wait_for_selector("#hupage button:text-is('Commencer')"); dire(not os.path.exists(P._perso()) and P.reglage()["voix"] == "estelle", "effacée après une question : il reprend une autre voix"); dire(not X, "aucune erreur dans la page", X); b.close()
vues and os.makedirs(vues, exist_ok=True); page(); print("\n%d raté(s)" % len(rates)); sys.stdout.flush(); os._exit(min(len(rates), 9))
