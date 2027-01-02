#!/usr/bin/env python3
# OS XIII — essais de GUSTAVE et du monde extérieur : météo, « tu as Internet ? », recherche à la place de « je n'ai pas accès », et ne jamais se répéter.
#   python3 tests/monde.py [CHEMINS DU CERVEAU]        sans réseau ni modèle
#   … --reel                                           la vraie météo et les vrais moteurs de recherche, depuis cet ordinateur
# Application développée par Matthieu Lamotte.
import datetime, os, re, sys, tempfile
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "GUSTAVE_MODELES")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P_ = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P_): config.partage = lambda n: os.path.join(P_, n)
from xiii import cerveau as C, conduite as K, gustave as G, monde as M, recherche as R
if sys.platform == "win32": gustave_windows.outiller()
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "GUSTAVE et le monde : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
class Ecran:
    def __init__(s): s.dits, s.faits = [], []
    def reponse(s, t): s.dits.append(t)
    def outil(s, t): s.faits.append(t)
    def __getattr__(s, n): return lambda *a, **k: None

if "--reel" in sys.argv:
    os.environ["GUSTAVE_BAVARD"] = "1"
    dire(M.en_ligne(), "ce PC est en ligne")
    for q in ("Quel temps fait-il à Lyon ?", "il va pleuvoir demain à marseille ?", "météo du week-end à Lille", "Quelle temps va t'il faire aujourd'hui ?"):
        try: r = M.meteo(q)
        except Exception as e: r = repr(e)
        vus = [] if q == "Quel temps fait-il à Lyon ?" else vus; vus.append("°C" in r); print("INFO      %s → %s" % (q, r), flush=True)
    dire(sum(vus) >= 2, "la vraie météo répond (%d sur 4) ; un trou chez ce service n'est pas un défaut de GUSTAVE" % sum(vus))
    total = 0
    for n, f in {**R.MOTEURS, "Google Actualités": R._actus}.items():
        try: L = f("prix Sony FX3 Europe", False, "")
        except Exception as e: L = []; print("   ", n, repr(e)[:140])
        total += bool(L); print("INFO      %-18s %d résultats %s" % (n, len(L), [(x["titre"][:50], x["url"][:60]) for x in L[:2]]))
    dire(total >= 1, "au moins un moteur répond (%d)" % total)
    bons = 0
    for q in ("Qui est le président de la République française en ce moment ?", "actualités cinéma de la semaine", "poids de la Sony FX6"):
        L = R.enquete(q, 3000); ok = len(L) >= 2 and any(len(" ".join(x["passages"])) > 80 for x in L); bons += ok; print("INFO      %s → %s" % (q, [(x["url"][:60], x["passages"][:1] and x["passages"][0][:90]) for x in L[:3]]))
    dire(bons >= 2, "au moins deux questions sur trois trouvent leurs pages (%d) : les moteurs refusent souvent les robots des serveurs de test, pas une connexion de maison" % bons)
    print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(bool(rates))

OUI = ["Quelle temps va t'il faire aujourd'hui ?", "quel temps fait-il", "météo demain", "il va pleuvoir ?", "Il fait combien dehors ?", "est-ce que je prends un parapluie", "il fera beau samedi à Nantes ?", "quel temps il fait à Lyon", "Donne-moi la température dehors", "va-t-il neiger cette semaine ?", "le temps qu'il fera ce week-end"]
NON = ["quel temps de pose pour un filé ?", "combien de temps ça prend ?", "écris un poème sur la pluie", "mon processeur est chaud, il fait 90 degrés", "il fait beau dans ton scénario, corrige", "le temps passe vite", "quel temps de cuisson pour les pâtes"]
import io, urllib.request; vrai_, coups = urllib.request.urlopen, []
def troue(*a, **k):
    coups.append(1)
    if len(coups) == 1: raise TimeoutError("trou")
    return io.BytesIO(b'{"a": 1}')
urllib.request.urlopen = troue; dire(M._lire("https://exemple.fr") == {"a": 1} and len(coups) == 2, "un trou d'une seconde chez la météo se rattrape tout seul"); urllib.request.urlopen = vrai_
dire([M.demande_meteo(t) for t in OUI] == [True] * len(OUI), "la météo est reconnue, fautes comprises", [t for t in OUI if not M.demande_meteo(t)]); dire(not [t for t in NON if M.demande_meteo(t)], "le temps de pose n'est pas la météo", [t for t in NON if M.demande_meteo(t)])
V = {"il fera beau samedi à Nantes ?": "Nantes", "météo à la Rochelle demain": "la rochelle", "quel temps à Saint-Étienne ce week-end": "Saint-Étienne", "il fait quoi à lyon demain": "lyon", "quel temps fait-il ?": "", "météo demain": "", "Quelle temps va t'il faire aujourd'hui ?": ""}
dire(all((M.ville_dite(t) or "").lower().replace("é", "e") == v.lower().replace("é", "e") for t, v in V.items()), "la ville est lue dans la phrase", {t: M.ville_dite(t) for t in V})
vus = []; auj = datetime.date.today()
def lire(u, delai=10):
    vus.append(u)
    if "geocoding" in u: return {"results": [{"name": "Nantes", "latitude": 47.2, "longitude": -1.55, "country_code": "FR", "population": 300000}]} if "nantes" in u.lower() else {"results": []}
    if "geojs" in u: return {"city": "Lyon", "latitude": "45.75", "longitude": "4.85"}
    j = [(auj + datetime.timedelta(i)).isoformat() for i in range(9)]; return {"current": {"temperature_2m": 6.4, "apparent_temperature": 2.1, "weather_code": 3, "wind_speed_10m": 20, "precipitation": 0}, "daily": {"time": j, "weather_code": [3, 61] + [0] * 7, "temperature_2m_max": [8.2] * 9, "temperature_2m_min": [1.6] * 9, "precipitation_probability_max": [10, 80] + [0] * 7, "wind_speed_10m_max": [20, 60] + [5] * 7, "sunrise": [x + "T08:20" for x in j], "sunset": [x + "T17:04" for x in j]}}
M._lire = lire; M.en_ligne = lambda: True; r = M.meteo("quel temps fait-il ?"); dire("À Lyon, il fait 6 °C en ce moment, ressenti 2, couvert." in r and "ville de ta connexion" in r and "17 h 04" in r, "sans rien savoir : la ville de la connexion, et il le dit", r)
r = M.meteo("il pleut demain à Nantes ?"); dire(r.startswith("Oui, prévois un parapluie") and "Demain : pluie faible" in r and "60 km/h" in r and "connexion" not in r, "demain à Nantes, avec le parapluie", r); dire("Je ne trouve pas" in M.meteo("météo à Trucmuche"), "ville inconnue : il le dit")
def dialogue(reponses):
    """Un dialogue dont le modèle donne ces réponses, dans l'ordre. Rend (envoi, écran, demandes reçues)."""
    e = Ecran(); d = C.Dialogue(e, moteur=lambda: (G.API, "gustave", "")); recus = []; F = list(reponses)
    def appeler(L, outils=None, *a, **o): recus.append(L); x = F.pop(0) if len(F) > 1 else F[0]; return dict(x) if isinstance(x, dict) else {"role": "assistant", "content": x}
    d.appeler = appeler; return d, e, recus
G.PAR_CLE; G.pret = G.repond = lambda: True; G.guide = lambda k: False; G.ecrire_etat(actif="standard", ctx=16384, etape="pret", nom="Capable"); G.reprendre = lambda *a: None; G.regler(effort="faible", renfort="non")
d, e, L = dialogue(["x"]); d.demander("Quelle temps va t'il faire aujourd'hui ?"); dire("À Lyon" in e.dits[-1] and not L, "la capture du 26/12 : la météo arrive, sans déranger le modèle", e.dits); d.demander("Tu n'as pas accès à internet ?"); dire(e.dits[-1].startswith("Oui, par la connexion de ce PC") and not L, "« Tu n'as pas accès à internet ? » : si", e.dits[-1])
d.demander("non, j'habite à Nantes"); dire(G.reglage()["ville"]["nom"] == "Nantes", "« j'habite à Nantes » : il s'en souvient pour la météo"); M._ici(); dire("connexion" not in M.meteo("météo"), "et ne le redemande plus")
R.enquete = lambda q, *a, **k: [{"n": 1, "url": "https://ex.fr/a", "titre": "Le concert", "passages": ["Le concert de Lyon a lieu le 14 janvier à 20 h."]}]
d, e, L = dialogue(["Je n'ai pas accès à Internet, donc je ne peux pas te dire la date.", "Le concert a lieu le 14 janvier à 20 h [1]."]); d.demander("C'est quand le concert de Vald à Lyon ?"); dire("14 janvier" in e.dits[-1] and "ex.fr" in e.dits[-1] and "pas accès" not in e.dits[-1], "« je n'ai pas accès » : il cherche à la place, et donne sa source", e.dits)
d, e, L = dialogue(["Je ne peux pas accéder à des sites web."]); d.demander("Je veux que tu puisses voir le monde"); dire(e.dits[-1].startswith("Si, j'ai Internet"), "ce n'était pas une question : il rectifie, sans chercher n'importe quoi", e.dits); G.regler(web="non"); d, e, L = dialogue(["x"]); d.demander("météo ?"); dire("coupé" in e.dits[-1], "Internet coupé dans les réglages : il le dit", e.dits); dire("accès à Internet" not in C.systeme(), "et ses consignes n'en parlent plus"); G.regler(web="auto"); dire("Tu as accès à Internet" in C.systeme() and "chercher_web" in C.systeme(), "ses consignes le disent quand c'est ouvert")

# --- ce qui est retenu sert partout (capture du 02/01 : « J'habite à Beynes dans le 78, je te l'ai déjà dit !! », puis encore la météo de Cergy)
from xiii import souvenirs as SV
G.regler(web="oui", ville=None); [SV.oublier(x) for x in ("ville",)] if hasattr(SV, "oublier") else None
def lire2(u, *a):
    if "geocoding" in u: return {"results": [{"name": n, "latitude": a_, "longitude": o, "country_code": "FR", "population": p, "postcodes": [c]} for n, a_, o, p, c in (("Beynes", 44.0, 6.2, 9000, "04270"), ("Beynes", 48.86, 1.87, 7000, "78650"), ("Lyon", 45.75, 4.85, 500000, "69001")) if n.lower() in u.lower()]}
    return {"city": "Cergy", "latitude": "49.03", "longitude": "2.06"} if "geojs" in u else lire(u, *a)
M._lire = lire2
dire([M.separer(x) for x in ("Beynes dans le 78, je te l'ai déjà dit", "Beynes (78)", "La Roche-sur-Yon", "Aix-en-Provence", "Lyon depuis deux ans")] == [("Beynes", "78"), ("Beynes", "78"), ("La Roche-sur-Yon", ""), ("Aix-en-Provence", ""), ("Lyon", "")], "la ville, et son département")
d, e, L = dialogue(["D'accord."]); d.demander("Quel temps fait il demain chez moi ?"); a = e.dits[-1]; d.demander("J'habite à Beynes dans le 78, je te l'ai déjà dit !!"); d.demander("Quel temps fait il demain chez moi ?")
dire("À Cergy" in a and "À Beynes" in e.dits[-1] and "connexion" not in e.dits[-1] and G.reglage()["ville"]["lon"] == 1.87 and SV.moi("Ville") == "Beynes (78)", "la capture : Cergy, puis Beynes dans les Yvelines, et pas celui des Alpes", (a, e.dits[-1], SV.moi("Ville")))
d, e, L = dialogue(["D'accord."]); d.demander("quel temps fait-il chez moi ?"); dire("À Beynes" in e.dits[-1], "dans une autre conversation aussi", e.dits[-1])
d, e, L = dialogue(["D'accord.", "Voilà."]); d.demander("Aide-moi à ranger mon bureau"); SV.retenir([(SV.TOI, "Ville", "Lyon"), (SV.MATOS, "Micro", "Rode NT1")]); d.demander("Tu me conseilles quoi comme musique ?"); t = str(L[-1]); dire("Rode NT1" in t and "Ville : Lyon" in t, "retenu ailleurs pendant la conversation : il le sait dès la phrase suivante", t[-900:]); dire("À Lyon" in M.meteo("météo"), "il a déménagé : la météo suit")
dire(R.requete("un bon boulanger près de chez moi") == "un bon boulanger à Lyon" and R.requete("le wifi coupe chez moi") == "le wifi coupe chez moi", "« près de chez moi » : il cherche dans sa ville", R.requete("un bon boulanger près de chez moi")); dire("Lyon" in SV.pour("une idée de sortie ce week-end ?") and "Lyon" not in SV.pour("raconte une blague"), "le petit modèle aussi le sait, quand ça sert")
M._lire = lire

# --- jamais deux fois la même chose
A = "Je comprends ta demande, mais je ne peux pas voir ça. Je tourne sur ton ordinateur et mes données sont limitées."
fil = [{"role": "system", "content": ""}, {"role": "user", "content": "a"}, {"role": "assistant", "content": A}, {"role": "user", "content": "b"}]
dire(K.redite(A, fil) == 1 and K.redite("Je comprends ta demande mais je ne peux pas voir cela.", fil) > .9 and K.redite("Avec plaisir, on fait ça demain matin.", fil) == 0 and K.redite(A, fil, "répète ?") == 0, "une redite est reconnue, sauf quand on la demande", [K.redite(A, fil), K.redite("Je comprends ta demande mais je ne peux pas voir cela.", fil)])
d, e, L = dialogue(["Il faut une lumière douce, posée assez haut.", "Il faut une lumière douce, posée assez haut.", "Alors commence par la fenêtre, c'est gratuit."]); d.demander("comment j'éclaire mon salon ?"); d.demander("ok et si j'ai pas de lampe"); dire(e.dits[-1].startswith("Alors commence par la fenêtre") and any("idée nouvelle" in str(x[-1]["content"]) for x in L), "il allait se répéter : il recommence autrement", [str(x[-1]["content"])[-200:] for x in L])
d, e, L = dialogue(["Il faut une lumière douce, posée assez haut."]); [d.demander(x) for x in ("comment j'éclaire mon salon ?", "ok merci", "bon, je vais tester", "et sinon ?")]; dire(len(set(e.dits)) == 4, "un modèle buté : quatre réponses, toutes différentes", e.dits)
d, e, L = dialogue(["Pose la lampe à gauche du visage. Garde le fond sombre.", "Pose la lampe à gauche du visage. Ajoute un réflecteur en face pour déboucher les ombres du visage."]); d.demander("comment j'éclaire ?"); d.demander("et ensuite ?"); dire("réflecteur" in e.dits[-1] and len(e.dits) == 2, "une phrase reprise dans une réponse neuve ne gêne pas", e.dits)
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.stdout.flush(); os._exit(bool(rates))
