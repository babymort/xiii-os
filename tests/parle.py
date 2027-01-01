# OS XIII — GUSTAVE à l'oral : ce qui est écrit devient ce qui se dit (parle.py), et la conversation sait attendre, reprendre ou se laisser couper (oral.js).
#   python3 tests/parle.py [CHEMINS DU CERVEAU]
# Application développée par Matthieu Lamotte.
import array, io, json, math, os, sys, tempfile, time, wave
VRAI = os.path.expanduser("~"); H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_RUNTIME_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]; os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(os.environ.get("LOCALAPPDATA", VRAI), "ms-playwright") if sys.platform == "win32" else os.path.join(VRAI, ".cache/ms-playwright"))
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P_ = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P_): config.partage = lambda n: os.path.join(P_, n)
from xiii import cerveau as C, conduite, distance as D, parle as P
rates = []
def dire(ok, quoi, plus=""): print("%-10s%s%s" % ("OK" if ok else "ÉCHEC", "GUSTAVE, oral naturel : " + quoi, "" if ok else "  → %r" % (plus,)), flush=True); ok or rates.append(quoi)
def attendre(f, n=10):
    t = time.time() + n
    while time.time() < t and not f(): time.sleep(.03)
    return f()

E = "Bien sûr ! Voici quelques idées :\n\n- **Un drone** (le DJI Mini)\n- Une lumière LED\n- Un micro cravate\n\nN'hésite pas si tu as besoin d'autre chose !"
dire(P.dire(E) == "Un drone. Une lumière LED. Un micro cravate.", "liste, gras, parenthèse, « Bien sûr » et « N'hésite pas » s'en vont", P.dire(E))
x = P.dire("Il est important de noter que cela dépend de la scène. Cependant, tu n'as pas besoin de trois caméras. Ce n'est pas grave."); dire(x == "Ça dépend de la scène. Mais t'as pas besoin de trois caméras. C'est pas grave.", "il parle comme on parle", x)
x = P.dire("Il a écrit « cela n'est pas fini ». Cela se voit."); dire("« cela n'est pas fini »" in x and x.endswith("Ça se voit."), "une citation reste telle quelle", x)
L = "La FX3 a un capteur plein format de 12,1 mégapixels. Elle filme très bien de nuit, même sans lumière ajoutée. " * 6
x = P.dire(L); dire(len(x) < 420 and x.endswith(P.SUITE) and "12,1" in x, "trop long : l'essentiel, et il propose la suite", x); dire(P.SUITE not in P.dire(L, "raconte-moi tout sur la FX3") and P.SUITE not in P.dire(L, "oui"), "on a demandé du long, ou dit oui : rien n'est coupé")
for q, t in (("écris un mail au loueur", E), ("et en python ?", "Voilà :\n```\nprint(1)\n```"), ("compare", "| a | b |\n|---|---|")): dire(P.dire(t, q) == t, "intact : " + q)
S = "Il fera 12 degrés (ressenti 9).\n\nSources :\n[1] [Météo](https://meteo.fr/x), meteo.fr"; x = P.dire(S, "météo ?"); dire(x.startswith("Il fera 12 degrés.") and x.endswith("(https://meteo.fr/x), meteo.fr"), "les sources restent à l'écran, entières", x)
x = P.dire("Il dit « c'est bon. » Ensuite on part avec sony.net et 12.5 euros !"); dire("sony.net" in x and "12.5 euros" in x and "bon. »" in x, "un point au milieu d'un mot ne coupe rien", x)
R_ = "Ces pages en parlent :\n- [a](http://a.b)\n- [b](http://a.c)"; dire(P.dire(R_) == R_, "une liste de liens reste une liste", P.dire(R_))
mauvais = []
for t in (E, L, S, L + "\n\nSources :\n[1] [a](http://a.b)", "D'accord, c'est noté. Et puis voilà :\n1. Un\n2. Deux\n\nVoilà ! Tu veux la suite ?"):
    prec, bout = "", P.dire(t)
    for i in range(1, len(t)):
        x = P.dire(t[:i], "", False)
        if not x.startswith(prec) or not bout.startswith(x): mauvais.append((i, prec, x, bout))
        prec = x
dire(not mauvais, "ce qui est déjà lu ne change plus quand la suite s'écrit", mauvais[:1])
dire(P.coupee(" « On\ncommence » ") == "On commence" and P.coupee(3) == "" and len(P.coupee("a" * 999)) == 160, "la phrase coupée est nettoyée")
dire(all(len(r) < 130 and P.dire(r) == r for _q, r in P.EXEMPLES) and len(conduite.parles()) == 2 * len(P.EXEMPLES), "les exemples respectent leurs propres règles", [r for _q, r in P.EXEMPLES if P.dire(r) != r])

from xiii import prechauffe as PC                                     # la première question n'attend pas le chargement des programmes
N = PC.noms(); PC.faire(0); dire({"competences", "parle", "moteurs"} <= set(N) and not [n for n in N if "xiii." + n not in sys.modules], "tout ce que le cerveau charge en route est prêt d'avance", [n for n in N if "xiii." + n not in sys.modules]); t0 = time.time(); PC.faire(0); dire(time.time() - t0 < 1.5, "une deuxième fois ne coûte rien", time.time() - t0)

# le vrai chemin : le fil, le brouillon, la réponse rangée
REP = ["Bien sûr ! Cela commence **mardi** (à l'aube). N'hésite pas."]; tons = []; modele = [True]
def tour(s):
    tons.append(s.messages[-1].get("ton", ""))
    if modele[0]: [s.ecran.flux(REP[0][:i]) for i in range(5, len(REP[0]), 9)]
    return {"role": "assistant", "content": REP[0]}
C.Dialogue.tour = tour; from xiii import gustave as G, oreille as O, renfort as RF
G.ecrire_etat(actif="mini", ctx=8192, nom="Rapide", etape="pret", places=1); G.pret = G.repond = lambda: True; G.guide = lambda k: False; G.materiel = lambda: {"ram": 15.8, "avx2": True, "vram": 0, "gpu": "", "coeurs": 4}; G.regler(puissance_vue=1); RF.programme = lambda k: None; O.veiller = lambda: None
def demande(t, oral=True, coupe=""): f = D.Fil("essai-%d" % len(tons)); f.oral = oral; f.coupe = coupe; f.demander(t); attendre(lambda: not f.occupe); return f, next((e["texte"] for e in reversed(f.E) if e["t"] == "reponse"), "")
f, r = demande("Quel est le premier jour du tournage ?", coupe="On en était là"); dire(r == "Ça commence mardi." and f.d.messages[-1]["content"] == r, "à l'oral : nettoyée, et rangée comme elle a été dite", r); dire("« On en était là »" in tons[-1], "le modèle sait où on l'a coupé", tons[-1])
f, r = demande("Quel est le premier jour du tournage ?", False); dire("(à l'aube)" in r, "à l'écrit, rien ne change", r)
modele[0] = False; REP[0] = "J'en vois plusieurs, lequel ?\n1. a.pdf\n2. b.pdf"; f, r = demande("Et le dernier ?"); dire("1. a.pdf" in r, "une réponse toute faite garde ses numéros", r)
n = len(tons); f, r = demande("je veux mourir"); dire("3114" in r and len(tons) == n, "les mots d'urgence restent entiers", r)

# la page : des sons fabriqués, à la place du micro
def page():
    try: from playwright.sync_api import sync_playwright
    except ImportError: return print("SAUTÉ     la page : Playwright n'est pas installé")
    from xiii import page_locale as L
    s = L.ouvrir(0)
    with sync_playwright() as w:
        b = w.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"], channel=os.environ.get("GUSTAVE_NAVIGATEUR") or None, env={**os.environ, "HOME": VRAI, "USERPROFILE": VRAI}); X = []; g = b.new_context(permissions=["microphone"]).new_page(); g.on("pageerror", lambda e: X.append(str(e))); g.goto(L.adresse(s.server_port)); g.wait_for_selector("#ouvriroral", state="attached", timeout=15000)
        o = io.BytesIO(); k = wave.open(o, "wb"); k.setnchannels(1); k.setsampwidth(2); k.setframerate(16000); k.writeframes(array.array("h", [int(5000 * math.sin(i * .15)) for i in range(48000)]).tobytes()); k.close()
        g.evaluate("""async wav => {           window.T = []; window.partis = []; window.lus = [];
          transcrireSon = async () => T.shift() ?? ''; oralMicro = async o => { o.flux = { getTracks: () => [] }; return true; }; const vrai = window.fetch; window.fetch = async (a, r) => { if (String(a).includes('/plus/oreille')) return new Response(JSON.stringify({ voix: true, reglage: {}, micros: [] })); if (!String(a).includes('/parole') || !r?.body?.includes('dire')) return vrai(a, r); lus.push(JSON.parse(r.body).texte); return new Response(new Blob([new Uint8Array(wav)], { type: 'audio/wav' })); };
          envoyer = async t => { partis.push([t, oral.coupee]); occupe = true; }; const api0 = api; api = async (u, d) => { if (u !== '/api/arreter') return api0(u, d); occupe = false; return {}; }; chargerVisi = async () => { throw Error('pas ici'); };
          await ouvrirOral(); oralVoix = true;
          window.son = (ms, fort) => { for (let i = 0; i < ms; i += 30) entendre(oral, Float32Array.from({ length: 480 }, (_, j) => (fort ? .2 : .0006) * Math.sin(j * .3))); };
          window.phrase = async t => { T.push(t); son(600, 0); son(900, 1); son(700, 0); await new Promise(r => setTimeout(r, 120)); }; }""", list(o.getvalue()))
        E = lambda x: g.evaluate(x); etat = lambda: E("oral && oral.etat"); partis = lambda: E("partis")
        E("phrase('Quel est le premier jour ?')"); dire(partis() == [["Quel est le premier jour ?", ""]] and etat() == "pense", "sept dixièmes de silence suffisent pour répondre", (partis(), etat()))
        E("phrase('mhm')"); dire(len(partis()) == 1 and etat() == "pense", "un « mhm » pendant qu'il réfléchit ne change rien", (partis(), etat()))
        E("phrase('Et le dernier aussi.')"); dire(partis()[1:] == [["Et le dernier aussi.", ""]], "une phrase ajoutée avant la réponse est prise en compte", partis())
        rep = "oralVu({ t: 'flux', texte: 'Le tournage commence mardi matin à huit heures, au studio de Lyon. Prévois la lumière douce pour tout le monde. ' })"
        E(rep); attendre(lambda: (g.wait_for_timeout(30), etat() == "parle")[1]); g.wait_for_timeout(300); n = E("oral.lect.a.currentTime")
        E("son(300, 0); son(600, 1)"); dire(E("oral.lect.a.paused") and etat() == "entend", "on parle par-dessus : il se tait tout de suite", etat())
        E("T.push('ouais'); son(700, 0)"); g.wait_for_timeout(200); dire(etat() == "parle" and not E("oral.lect.a.paused") and E("oral.lect.a.currentTime") >= n > 0 and len(partis()) == 2, "« ouais » : il reprend où il en était", (etat(), partis()))
        E("phrase('Non, attends, plutôt jeudi.')"); dire(partis()[2:] == [["Non, attends, plutôt jeudi.", "Le tournage commence mardi matin à huit heures, au studio de Lyon."]] and etat() == "pense", "une vraie phrase le coupe, et il sait où", (partis(), etat()))
        E("oralVu({ t: 'flux', texte: 'Jeudi. ' }); oralVu({ t: 'reponse', texte: 'Jeudi.' }); occupe = false; oralVu({ t: 'fin' })"); attendre(lambda: (g.wait_for_timeout(50), etat() == "ecoute")[1]); dire(etat() == "ecoute" and E("lus.at(-1)").strip() == "Jeudi.", "il finit, puis écoute", (etat(), E("lus")))
        E("phrase('Je voudrais la liste de')"); dire(len(partis()) == 3 and etat() == "ecoute", "phrase pas finie : il attend la suite", (partis(), etat())); E("phrase('Toutes les caméras.')"); dire(partis()[3:] == [["Je voudrais la liste de toutes les caméras.", ""]], "et recolle les deux morceaux", partis()[3:])
        g.wait_for_timeout(2900); dire(E("lus.at(-1)") in E("ORAL_PATIENCE"), "trop long : il dit qu'il cherche", E("lus")); attendre(lambda: (g.wait_for_timeout(50), etat() == "pense")[1]); dire(etat() == "pense", "puis il continue de réfléchir", etat())
        E("oralVu({ t: 'reponse', texte: 'Tu veux la liste complète ?' }); occupe = false; oralVu({ t: 'fin' })"); attendre(lambda: (g.wait_for_timeout(30), etat() == "parle")[1]); E("phrase('Oui.')"); dire(partis()[4:] and partis()[4][0] == "Oui.", "« oui » à sa question est une réponse", partis()[4:])
        E("oralVu({ t: 'reponse', texte: 'Voilà.' }); occupe = false; oralVu({ t: 'fin' })"); attendre(lambda: (g.wait_for_timeout(50), etat() == "ecoute")[1]); E("phrase('Je prends le train et')"); g.wait_for_timeout(2400); dire(partis()[-1][0] == "Je prends le train et", "pas de suite : il répond avec ce qu'il a", partis()[-1])
        dire(not X, "aucune erreur dans la page", X); b.close()
page()
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(1 if rates else 0)
