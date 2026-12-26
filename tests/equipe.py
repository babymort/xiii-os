#!/usr/bin/env python3
# OS XIII — essais de l'équipe d'IA (EQ, HY, AT) : liste de priorités, accords, refus, réserve, réponse hybride, agents. Joué aussi sous Windows par la Suite XIII. Aucune IA n'est appelée.
#   python3 tests/equipe.py [CHEMINS DU CERVEAU]
# Application développée par Matthieu Lamotte.
import json, os, re, sys, tempfile, threading, time
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR")]
ICI = sys.argv[1:] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]
sys.path[:0] = [x for x in ICI if os.path.isdir(x)] or ["/usr/lib/xiii"]; sys.dont_write_bytecode = True
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
from xiii import config
P = os.path.join(ICI[0], "../../share/xiii")
if os.path.isdir(P): config.partage = lambda n: os.path.join(P, n)
from xiii import agents as AT, aiguillage as AG, alpha, avis, avec_claude as AC, cerveau as C, equipe as EQ, gustave as G, hybride as HY, renfort as RF, visuels as VI
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
def refuse(f, *a):
    try: f(*a); return ""
    except ValueError as e: return str(e)
G.notifier = lambda *a, **k: None; G.pret = lambda: True; G.materiel = lambda: {"ram": 31.0, "avx2": True, "vram": 0, "gpu": "", "coeurs": 8}; G.regler(renfort_ia=["claude", "chatgpt", "gemini"], effort="auto", web="non", renfort_plafond=0); G.ecrire_etat(actif="mini", etape="pret", nom="Léger")
LA = {"claude", "chatgpt", "gemini"}; RF.programme = lambda k: "/x" if k in LA else None
PANNE, DIT, PLAFOND = {}, [], [None]
def echanger(k, q, *a, **o):
    DIT.append((k, q, o.get("modele")))
    if k in PANNE: raise RF.Pas(*PANNE[k])
    if "Rends seulement du JSON" in q: return '{"parts": [{"ia": "gemini", "faire": "Trouve les prix"}, {"ia": "chatgpt", "faire": "Donne des idées"}]}'
    if "Crée une page web" in q: return "Voici :\n<!doctype html><html><head><title>Météo de Lyon</title></head><body><h1>Lyon</h1><img src=\"IMAGE_1\" alt=\"ciel\"></body></html>"
    return "Synthèse par %s" % k if "<reponse de=" in q else "Réponse de %s" % k
RF.echanger = echanger; AC.tenter = lambda d, t: (DIT.append(("claude", t, None)), d.__setattr__("renfort", "claude"), PANNE.get("claude") and None or "Réponse de claude")[2] if "claude" not in PANNE else None
alpha.dire = lambda d, o, s, q, *a, **k: (DIT.append(("gustave", q, "")), "Synthèse par gustave" if "<reponse de=" in q else "Réponse de gustave")[1]
class E:
    voix = False
    def __init__(s, *ok): s.ok, s.A, s.O, s.plans, s.vues = list(ok), [], [], [], []
    def autoriser(s, t): s.A.append(t); return s.ok.pop(0) if s.ok else True
    def outil(s, t): s.O.append(t)
    def plan(s, p): s.plans.append(json.loads(json.dumps(p)))
    def visuel(s, *a): s.vues.append(a)
    def image(s, *a): s.vues.append(a)
    def __getattr__(s, _n): return lambda *a, **k: None
DUR = "Compare la location et l'achat d'une caméra à 6 000 euros pour 40 jours de tournage par an"
def pose(q, *ok, d=None):
    """(réponse d'une autre IA ou None, cartes, ce qui est dit, à qui on a parlé, la conversation)"""
    d = d or C.Dialogue(E()); d.ecran.ok, d.ecran.A, d.ecran.O = list(ok), [], []; d.messages.append({"role": "user", "content": q}); del DIT[:]; r = EQ.mener(d, q); return r, d.ecran.A, d.ecran.O, [k for k, *_x in DIT], d
L = lambda *x: [{"id": i.strip("+-"), "on": not i.startswith("-"), "passe": "auto" if i.endswith("+") else "demander"} for i in x]

# --- la liste
dire([x["id"] for x in EQ.liste()] == ["gustave", "claude", "chatgpt", "gemini"], "Au départ : GUSTAVE, puis les IA reliées", EQ.liste())
LA.discard("chatgpt"); G.regler(renfort_ia=["claude", "gemini"]); dire([x["id"] for x in EQ.liste()] == ["gustave", "claude", "gemini"], "Une IA qui n'est pas reliée n'y figure pas"); LA.add("chatgpt"); G.regler(renfort_ia=["claude", "chatgpt", "gemini"])
EQ.regler(L("gemini+", "gustave+", "claude", "-chatgpt")); dire([(x["id"], x["on"], x["passe"]) for x in EQ.liste()] == [("gemini", True, "auto"), ("gustave", True, "auto"), ("claude", True, "demander"), ("chatgpt", False, "demander")], "L'ordre, la coche et Auto ou Demander se gardent", EQ.liste())
dire("au moins une" in refuse(EQ.regler, L("-gustave", "-claude")) and EQ.regler([{"id": "pirate"}, {"id": "gustave"}, {"id": "gustave"}], C.Dialogue(E())) is None, "Une liste vide est refusée, un inconnu et un doublon sont ignorés")
r = pose(DUR); dire(r[0] == "Réponse de gemini" and not r[1] and r[3] == ["gemini"], "La première capable répond, sans carte si elle est en Auto", r[:4])
r = pose("Range mon dossier Rushes par date"); dire(r[0] is None and not r[3], "Un geste sur le PC passe à GUSTAVE : Gemini n'a pas ses outils", r[:4])
EQ.regler(L("gustave+", "gemini", "claude", "chatgpt")); r = pose(DUR); dire(len(r[1]) == 1 and "Gemini" in r[1][0] and "Google" in r[1][0] and DUR in r[1][0] and r[0] == "Réponse de gemini", "« Demander » : la carte dit qui, chez qui et quoi", r[:4])
r = pose(DUR, False); dire(len(r[1]) == 2 and "Claude" in r[1][1] and r[0] == "Réponse de claude", "Refus : l'IA suivante de la liste est proposée", r[:4])
r = pose(DUR, False, False, False); dire(len(r[1]) == 3 and r[0] is None and not r[3], "Tout refusé : GUSTAVE répond lui-même", r[:4])
d = r[4]; pose(DUR, False, False, False, d=d); r = pose(DUR, d=d); dire(not r[1] and r[0] is None, "Deux refus dans la conversation : elle n'insiste plus", r[:3])
EQ.regler(L("gustave+", "-gemini", "-claude", "-chatgpt")); r = pose(DUR); dire(r[0] is None and not r[1] and not r[3] and EQ.resume() == "GUSTAVE seul", "Décochées mais reliées : jamais appelées", r[:4])
EQ.regler(L("-gustave", "gemini+", "-claude", "-chatgpt")); r = pose("Mets le PC en veille dans une heure"); dire("décoché" in r[0], "GUSTAVE décoché : une demande sur le PC le dit", r[0])
# --- cette conversation seulement
EQ.regler(L("gustave+", "claude+", "chatgpt", "gemini")); d = C.Dialogue(E()); EQ.regler(L("chatgpt+", "gustave+"), d); dire(pose(DUR, d=d)[0] == "Réponse de chatgpt" and pose(DUR)[0] == "Réponse de claude" and EQ.montrer(d)["propre"] and not EQ.montrer()["propre"], "Changer l'ordre dans une conversation ne touche pas les autres")
EQ.regler([], d); dire(not d.equipe and EQ.liste(d) == EQ.liste(), "Reprendre l'ordre habituel")
# --- la réserve de Claude
vrai = AG.jauge; AG.jauge = lambda: [{"nom": "Cette session", "part": .86, "a": time.time() + 7200, "gene": True}]; t = AG.tension; AG.tension = lambda: 3
r = pose(DUR); dire(len(r[1]) == 1 and "86 %" in r[1][0], "Au-delà de 80 % de la limite Claude : la carte, même en Auto", r[1]); r = pose(DUR, False); dire("Claude" in r[1][0] and "ChatGPT" in r[1][1], "Refusé : la suivante", r[1]); AG.jauge, AG.tension = vrai, t
# --- ce qui est personnel
r = pose("Analyse mon salaire de 2 400 euros et mes dettes, et propose un plan de remboursement sur trois ans détaillé"); dire(len(r[1]) >= 1 and "personnelle" in r[1][0], "Une question personnelle : la carte, même en Auto", r[1])
G.regler(equipe_perso="ici"); r = pose("Analyse mon salaire de 2 400 euros et mes dettes, et propose un plan de remboursement sur trois ans détaillé"); dire(not r[1] and r[0] is None, "Réglée sur « Garder sur ce PC » : elle ne part pas", r[:3]); G.regler(equipe_perso="demander")
# --- pannes
PANNE["claude"] = ("Claude demande de te reconnecter",); EQ.regler(L("claude+", "gemini+", "gustave+")); r = pose(DUR); dire(r[0] == "Réponse de gemini", "Une IA en panne : la suivante prend sa place", r[:4]); PANNE.clear()
PANNE["gemini"] = ("Limite atteinte", time.time() + 5000); EQ.regler(L("gemini+", "chatgpt+", "gustave+")); r = pose(DUR); dire(r[0] == "Réponse de chatgpt" and any(x["cle"] == "ia-gemini" for x in avis.liste()["L"]), "Limite atteinte : la suivante répond, et une notification le dit", (r[0], avis.liste()["L"][:1])); PANNE.clear(); r = pose(DUR); dire(r[3] == ["chatgpt"], "Tant qu'elle se repose, elle n'est pas rappelée", r[3])
G.regler(renfort_pauses={}); [RF._noter(k, 0) for k in ()]
RF.repos = lambda k: 0; LA.discard("gemini"); EQ.regler(L("gemini+", "gustave+")); r = pose(DUR); dire(any("plus connecté" in x["titre"] for x in avis.liste()["L"]), "Une IA de la liste désinstallée : la notification", avis.liste()["L"][:2]); LA.add("gemini")

# --- l'hybride
dire("deux IA" in refuse(EQ.regler_hybride, {"on": True, "avec": ["claude"]}) and "hybride" not in EQ.possibles(), "L'hybride demande au moins deux IA"); EQ.regler(L("gustave+", "claude", "chatgpt", "gemini")); EQ.regler_hybride({"on": True, "mode": "addition", "avec": ["gustave", "claude", "chatgpt", "gemini"]})
dire(EQ.liste()[-1] == {"id": "hybride", "on": True, "passe": "demander"}, "Allumé, il apparaît dans la liste, à la fin et avec accord", EQ.liste()); EQ.regler(L("hybride+", "gustave+", "claude", "chatgpt", "gemini"))
r = pose(DUR); dire(r[0].startswith("Synthèse par") and sorted(r[3][:4]) == ["chatgpt", "claude", "gemini", "gustave"] and len(r[4].voix) == 4, "Addition : toutes répondent, une seule réponse en sort, et chacune reste lisible", r[:4])
dire("Hybride, addition" in r[2][0], "Et c'est dit", r[2][:2])
EQ.regler_hybride({"synthese": "gemini"}); dire(pose(DUR)[0] == "Synthèse par gemini", "Qui réunit les réponses se choisit"); EQ.regler_hybride({"synthese": "auto"})
EQ.regler_hybride({"avec": ["claude", "gemini"]}); dire(sorted(pose(DUR)[3][:2]) == ["claude", "gemini"], "Une IA décochée ici n'est pas consommée")
EQ.regler_hybride({"avec": ["gustave", "claude", "chatgpt", "gemini"]}); PANNE["chatgpt"] = ("Délai dépassé",); r = pose(DUR); dire(r[0].startswith("Synthèse") and len(r[4].voix) == 3 and any("ChatGPT" in x for x in r[2]), "Une IA qui lâche n'arrête pas les autres", (r[0], r[2])); PANNE.clear()
EQ.regler_hybride({"mode": "sequence"}); r = pose(DUR); q = {k: x for k, x, _m in DIT if "Rends seulement" not in x and "<reponse de=" not in x}; dire(set(q) == {"gemini", "chatgpt"} and "Trouve les prix" in q["gemini"] and "Donne des idées" in q["chatgpt"] and r[0].startswith("Synthèse"), "Séquençage : chaque IA reçoit sa part, puis tout est assemblé", (list(q), r[0]))
dire(pose("Mets le PC en veille dans une heure")[3] == [] and pose("Bonjour")[3] == [], "Un geste ou un bonjour ne réveille pas l'hybride"); EQ.regler_hybride({"on": False}); dire("hybride" not in [x["id"] for x in EQ.liste()], "Éteint, il quitte la liste")

# --- les agents
M = AT.exemple("Météo"); f = lambda t: (AT.trouver(t) or {}).get("nom"); dire(f("quelle est la météo à Lyon demain ?") == "Météo" and f("Quel temps fait-il ?") == "Météo", "Un agent se réveille à ses mots clés"); dire(not f("Combien de temps dure le montage ?") and not f("Ouvre Firefox"), "Et pas à côté", (f("Combien de temps dure le montage ?"),)); dire(f("Lance l'agent météo") == "Météo", "Ou par son nom")
dire("Claude ne crée pas d'image" in refuse(AT.garder, {"nom": "X", "taches": [{"ia": "claude", "genre": "image"}]}) and "au plus" in refuse(AT.garder, {"nom": "X", "taches": [{"nom": str(i), "sous": [{"nom": "s"}] * 3} for i in range(8)]}), "Claude ne dessine pas ; seize tâches au plus")
a = AT.garder({"id": "../etc", "nom": "<b>Essai</b>\x00", "mots": "x" * 999, "taches": [{"id": "zz", "ia": "pirate", "modele": "a; rm -rf /", "genre": "exe", "sous": [{"sous": [{"sous": [{"nom": "trop profond"}]}]}]}]}); t = a["taches"][0]
dire(re.fullmatch("[0-9a-f]{8}", a["id"]) and t["ia"] == "gustave" and not t["modele"] and t["genre"] == "texte" and len(a["mots"]) == 300 and not t["sous"][0]["sous"][0]["sous"], "Ce que la page envoie est nettoyé", a); AT.effacer(a["id"])
img = H + "/ciel.png"; open(img, "wb").write(bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000002000154a24f9f0000000049454e44ae426082")); vus = []
RF.imager = lambda k, q, *a: vus.append((k, q)) or img; VI.creer, vc = lambda t, h, *a: vus.append((t, h)) or "page1", VI.creer
def agent(t, *ok): d = C.Dialogue(E(*ok)); d.montrer_visuel = lambda *a: d.ecran.vues.append(a); d.messages.append({"role": "user", "content": t}); del DIT[:]; del vus[:]; return AT.mener(d, t), d
r, d = agent("La météo à Lyon"); dire("Météo" in r and [k for k, *_x in DIT] == ["gemini", "claude"] and vus[0][0] == "chatgpt" and "Réponse de gemini" in vus[0][1], "Météo : Gemini écrit, ChatGPT illustre ce texte, Claude met en page", (r, [k for k, *_x in DIT], [v[0] for v in vus]))
dire("data:image/png;base64," in vus[1][1] and "IMAGE_1" not in vus[1][1] and d.ecran.vues, "L'image est dans la page, qui s'ouvre à côté"); dire([x["etat"] for x in d.ecran.plans[-1]] == ["fait"] * 3 and "Bulletin, par Gemini" in d.ecran.plans[0][0]["texte"], "L'avancement de chaque tâche est montré", d.ecran.plans[-1])
def casse(k, *a): raise RF.Pas("indisponible")
RF.imager = casse; from xiii import images as IM; IM.creer = lambda *a, **k: (_ for _ in ()).throw(OSError("pas de place")); r, d = agent("La météo à Lyon"); dire("Il manque Illustration" in r, "Une tâche qui échoue n'arrête pas le reste, et c'est dit", r)
AT.garder(dict(M, passe="demander")); r, d = agent("La météo à Lyon", False); dire(r is None and "Lancer l'agent" in d.ecran.A[0] and not DIT, "Réglé sur Demander : une carte ; refusé, GUSTAVE répond normalement", d.ecran.A); AT.garder(dict(M, on=False)); dire(AT.trouver("La météo à Lyon") is None, "Éteint, il dort")
AT.garder({"nom": "Double", "mots": "double essai", "taches": [{"nom": "A", "ia": "claude", "modele": "haiku", "consigne": "un"}, {"nom": "B", "ia": "chatgpt", "modele": "gpt-x", "consigne": "deux"}], "fin": {"ia": "gustave"}}); r, d = agent("fais le double essai"); dire({(k, m) for k, _q, m in DIT if k != "gustave"} == {("claude", "haiku"), ("chatgpt", "gpt-x")} and len(d.voix) == 2, "Chaque tâche part avec l'IA et le modèle choisis", [(k, m) for k, _q, m in DIT])
print("\n%s" % ("Tout est bon" if not rates else "%d ÉCHEC(S)" % len(rates))); sys.exit(bool(rates))
