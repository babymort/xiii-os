# OS XIII — essais de la Méthode, des niveaux de réflexion et d'ALPHA GUSTAVE, modèles imités : python3 tests/alpha.py [dossier à charger]
#   --reel mini|leger|standard : avec le vrai modèle. Mesure ce que changent la réflexion et la méthode.
# Application développée par Matthieu Lamotte.
import http.server, json, os, re, sys, tempfile, threading, time
REEL = "--reel" in sys.argv; H = tempfile.mkdtemp(prefix="alpha-") if not REEL else os.environ.get("MODELES") or tempfile.mkdtemp(prefix="alpha-"); os.environ.update(HOME=H, USERPROFILE=H); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_DOCUMENTS_DIR")]
P = [] if REEL else [a for a in sys.argv[1:] if a and not a.startswith("--")]; R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L = os.path.join(R, "config/includes.chroot/usr/lib/xiii"); sys.path[:0] = P or [L if os.path.isdir(L) else "/usr/lib/xiii"]; sys.dont_write_bytecode = True
if os.name == "nt": import gustave_windows; gustave_windows.brancher(H)
from xiii import config
if not P and os.path.isdir(L): config.partage = lambda n: os.path.join(R, "config/includes.chroot/usr/share/xiii", n)
from xiii import alpha as AL, cerveau as C, conduite, effort as EF, emprunt as EM, gustave as G, methode as ME, modeles as MO, moteurs as MT, renfort as RF, majordome as MJ
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "ALPHA : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
def leve(f, *a, **k):
    try: f(*a, **k); return ""
    except (ValueError, OSError) as e: return str(e)
class Ecran:
    def __init__(self): self.R, self.O, self.A, self.E, self.oui = [], [], [], [], True
    def flux(self, t): pass
    def reponse(self, t): self.R.append(t)
    def outil(self, t): self.O.append(t)
    def autoriser(self, t): self.A.append(t); return self.oui
    def resultat(self, n, r): pass
    def etat(self, t): self.E.append(t)

if REEL:
    G.notifier = lambda *a: None; k = sys.argv[sys.argv.index("--reel") + 1]; G.regler(palier=k, web="non"); G.installer(k); pr = G.demarrer(G.PAR_CLE[k]); dire(bool(pr), "le moteur démarre avec %s" % k); RF.actives = lambda: []
    Q = [("Une camionnette loue 45 € par jour plus 0,20 € par kilomètre. Pour 3 jours et 260 km, quel est le total en euros ? Donne le nombre à la fin.", r"\b187\b"),
         ("J'ai 4 cartes de 128 Go. Ma caméra remplit 96 Go par heure. Combien d'heures puis-je filmer, en heures et minutes ?", r"5 ?h(?:eures?)?\s*(?:et )?20\b"),
         ("Julie a deux fois l'âge de Tom. Dans 6 ans, ils auront 42 ans à eux deux. Quel âge a Tom aujourd'hui ?", r"\b10 ans\b|\bTom a (?:donc )?10\b"),
         ("Un tournage commence à 21 h 40 et dure 4 h 35. À quelle heure finit-il ?", r"\b0?2 ?h ?15\b|\b2:15\b"),
         ("Dans une course, tu dépasses le deuxième. À quelle place es-tu ?", r"\A(?![^.]*\b(?:premi|troisi))[^.]*\b(?:deuxi[eè]me|2e|seconde?)\b"),
         ("Combien y a-t-il de dimanches entre le 1er et le 31 janvier 2027, sachant que le 1er est un vendredi ?", r"\b5\b|\bcinq\b"),
         ("Je facture 380 € la journée. Le client veut 5 jours avec une remise de 10 %, plus 120 € de déplacement sans remise. Combien vais-je lui facturer ?", r"1[ \u202f\u00a0]?830\b"),
         ("Une équipe de 6 personnes déjeune pendant 4 jours. Le traiteur compte 14 € par repas et offre un repas sur 8. Quel est le montant de la facture ?", r"\b294\b"),
         ("Un disque de 2 To contient déjà 640 Go. Chaque jour de tournage ajoute 180 Go. Combien de jours entiers peut-on encore tourner avant qu'il soit plein ?", r"\b7\b|\bsept\b")]
    # Jamais servies à régler le code : la vraie note est celle-ci. Si l'une d'elles sert un jour à corriger, la remplacer par une autre.
    NEUVES = [("Une salle de montage coûte 60 € la demi-journée. On la prend 3 jours pleins, et l'assistant est payé 140 € par jour. Quel est le total ?", r"\b780\b"),
              ("Un train part à 7 h 52 et arrive à 11 h 18. Combien de temps dure le trajet ?", r"\b3 ?h(?:eures?)?\s*(?:et )?26\b"),
              ("Un réservoir de 50 litres est au quart plein. Combien de litres faut-il ajouter pour le remplir ?", r"\b37[,.]5\b"),
              ("On doit relier 4 caméras placées à 35 mètres de la régie, avec 10 % de marge sur la longueur. Le câble se vend par bobines de 50 mètres. Combien de bobines faut-il acheter ?", r"(?i)\b(?:4|quatre)\*{0,2} bobines|au-dessus : 4\b"),
              ("Une vidéo de 12 minutes pèse 1,8 Go. Combien de Go pèsera une vidéo de 45 minutes au même débit ?", r"\b6[,.]75\b"),
              ("Un frère a 3 ans de plus que sa sœur. Ensemble, ils ont 41 ans. Quel âge a la sœur ?", r"\b19 ans\b"),
              ("Combien de samedis y a-t-il en mai 2027 ?", r"\b5\b|\bcinq\b"),
              ("Un magasin baisse un prix de 20 %, puis encore de 10 % sur le prix baissé. L'objet coûtait 250 €. Quel est son prix final ?", r"\b180\b")]
    for n, Q in (("faible", Q), ("fort", Q), ("fort", NEUVES)):
        bon = 0; t0 = time.time(); fautes = 0
        for q, a in Q:
            e = Ecran(); d = C.Dialogue(e); d.effort = n; d.demander(q); r = e.R[-1] if e.R else ""; ok = bool(re.search(a, r)); bon += ok; fautes += len(ME.fautes(r, q)); print("   %s %s | %s | %s" % ("bon " if ok else "FAUX", n, q[:46], re.sub(r"\s+", " ", r)[-150:]), [x for x in e.O if "réfléchi" in x], flush=True)
        print(("NEUVES" if Q is NEUVES else "NIVEAU") + " %s : %d sur %d, %.0f s par question, %d manquement(s) à la méthode, vitesses %s" % (n, bon, len(Q), (time.time() - t0) / len(Q), fautes, G.lire_etat().get("vitesses")), flush=True)
    if not G.petit(k):
        G.regler(alpha=True); e = Ecran(); d = C.Dialogue(e); d.effort = "fort"; q = "Prépare le plan d'une captation multicam d'un concert dans une salle de 300 places, avec 3 caméras et 2 personnes, puis le budget de location pour 2 jours si chaque caméra coûte 90 € par jour et la régie 150 € par jour, et termine par trois risques à prévoir."; t0 = time.time(); d.demander(q)
        r = e.R[-1]; print("\n".join(e.O)); print(r[:3500]); dire(re.search(r"\b840\b", r) and len(r) > 600 and not ME.comptes_faux(r), "travail d'équipe en %.0f s : le total est juste (840 €)" % (time.time() - t0), r[-400:])
    G.arreter(pr); sys.exit(bool(rates))

# ---------------------------------------------------------------- la Méthode
C_ = ME.chapitres(); tout = [r for c in C_ for r in c["regles"]]
dire(len(C_) >= 23 and ME.compter() > 420 and len(set(tout)) == len(tout) and all(len(r) < 260 and r[-1] in ".?»" for r in tout), "%d règles en %d chapitres, aucune en double, toutes courtes" % (ME.compter(), len(C_)), [r for r in tout if len(r) >= 260 or r[-1] not in ".?»"][:3])
dire(len(ME.noyau()) < 2200 and ME.noyau() in C.systeme() and ME.noyau().count("\n- ") >= 15, "le noyau est court et tous les modèles qui lisent des consignes le reçoivent", len(ME.noyau()))
def premier(t, **k): L = ME.choisir(t, **k); return L[0]["cle"] if L else ""
attendu = {"Mon script Python plante avec une erreur": "KD", "Écris un mail à un client": "E", "Explique-moi ce qu'est l'ISO": "TV", "Combien fait 15 % de 340 ?": "N", "Fais-moi un devis en PDF": "O", "Je suis triste, mon ami est malade": "G", "Fais avancer la feuille de route de CAVO": "JQ", "Quelle dose de ce médicament ?": "S", "Conçois l'interface d'une page web": "IK"}
dire(all(premier(t) in v for t, v in attendu.items()), "chaque question réveille le bon chapitre", {t: premier(t) for t, v in attendu.items() if premier(t) not in v})
dire("Projets XIII" not in ME.pour("Corrige ce code python", 20000) and "branche d'essai s'appelle" in ME.pour("Corrige ce code python", 20000, "code", True) and len(ME.pour("Écris un script python pour calculer un budget", 3000)) <= 3000, "les règles XIII restent aux projets XIII, et la place est respectée")
f = ME.comptes_faux("On a 3 × 45 = 145 €, puis 1 200 + 300 = 1 500, 10 / 3 = 3,33, 2,5 x 4 = 10, 100 / 3 = 33 et 12 - 5 - 2 = 5. Le 12/03/2026, version 1.2.3 = ok."); dire([x[2] for x in f] == ["135"], "les calculs sont refaits, les arrondis acceptés", f)
dire(ME.polir("Excellente question ! Le Soleil est une étoile. N'hésite pas si tu as d'autres questions !", "c'est quoi le Soleil ?") == "Le Soleil est une étoile." and ME.polir("Oui 🎉 c'est fait ✨.", "ok ?") == "Oui c'est fait." and ME.polir("Bien sûr.", "tu peux ?") == "Bien sûr.", "les formules creuses et les émojis s'en vont", [ME.polir("Oui 🎉 c'est fait ✨.", "ok ?")])
m = "Bonjour,\n\nVoici le devis. N'hésitez pas à m'appeler."; dire(ME.polir(m, "écris un mail pour envoyer le devis") == m, "un mail écrit pour quelqu'un garde ses politesses")
dire(ME.fautes("Voici :\n```python\ndef f(:\n  pass\n```", "écris une fonction python") and ME.fautes("1. a\n2. b", "donne-moi trois idées de titre pour mon film") and not ME.fautes("Ankara.", "la capitale de la Turquie ?"), "les manquements visibles se relèvent sans modèle")
an = "Total distance: 260 km. Days cost: 45 € × 3 = 135 €. The number is 187."; dire(ME.en_anglais(an, "Combien coûte la location pour 3 jours ?") and not ME.en_anglais(an, "Traduis en anglais : le total est de 187") and not ME.en_anglais(an, "What is the total for this rental?") and not ME.en_anglais("Le total est de 187 €, soit 135 + 52.", "Combien pour 3 jours et la distance ?") and not ME.en_anglais("Le mot « the number of the day » est anglais.", "C'est quoi cette phrase ?"), "une réponse partie en anglais se voit, une traduction demandée passe")
ME.regler_consigne("Réponds toujours en deux phrases. Je suis monteur."); dire("Je suis monteur" in C.systeme() and "jamais avant les accords" in ME.dite() and leve(ME.regler_consigne, "x" * 4000), "la consigne générale entre dans toutes les conversations, sans passer devant la sécurité"); ME.regler_consigne("")

# ---------------------------------------------------------------- les problèmes à énoncé
from xiii import probleme as PB
T_ = ["Une camionnette loue 45 € par jour plus 0,20 € par kilomètre. Pour 3 jours et 260 km, quel est le total en euros ?", "Un tournage commence à 21 h 40 et dure 4 h 35. À quelle heure finit-il ?", "Julie a deux fois l'âge de Tom. Dans 6 ans, ils auront 42 ans à eux deux. Quel âge a Tom aujourd'hui ?"]
N_ = ["J'ai 3 jours à 450 euros plus 240 de repas, ça fait combien ?", "mon budget max c'est 3000, avec budget.csv il me reste combien ?", "Ajoute un rendez-vous demain à 15 h avec Paul et un autre à 17 h avec Léa, combien ça en fait ?", "Explique-moi pourquoi le ciel est bleu", "Il reste combien de jours avant le 14 janvier 2027 si on part le 25 décembre 2026 ?", "Combien de rendez-vous j'ai dans mon agenda entre le 3 et le 12 janvier de cette année ?"]
dire(all(PB.est(t) for t in T_) and not any(PB.est(t) for t in N_), "un énoncé se reconnaît, un calcul simple ou l'agenda ne s'y trompent pas", [t for t in T_ if not PB.est(t)] + [t for t in N_ if PB.est(t)])
j = lambda E, r: json.dumps({"etapes": [{"quoi": a, "calcul": b} for a, b in E], "reponse": r}, ensure_ascii=False); x = PB.lire(j([("les jours", "45*3"), ("les km", "0,20 * 260"), ("le total", "R1 + R2")], "Cela coûte {R} €."))
dire(x[1].startswith("Cela coûte 187 €.") and "135 + 52 = 187" in x[1] and PB.lire(j([("fin", "21h40+4h35")], "Il finit à {R}."))[1] == "Il finit à 2 h 15 (le lendemain)." and "5 h 20" in PB.lire(j([("x", "4*128/96")], "Tu filmes {R} heures."))[1] and PB.lire(j([("x", "5*64")], "Tu filmes {R} minutes."))[1] == "Tu filmes 5 h 20.", "le programme fait les calculs, les heures comprises", x)
dire(not any(PB.lire(j([("x", c)], "{R}")) for c in ("__import__('os')", "9**9**9", "1/0", "R4+1", "(1" * 90)), "un calcul douteux est refusé")
S__ = iter([j([("x", "1+1")], "{R}"), "pas du json", j([("x", "45*3+0.2*260")], "Total {R} €."), j([("x", "45*3"), ("y", "R1+52")], "Total {R} €.")]); dire("187" in PB.resoudre(lambda M, t, s, i: next(S__), "?", 5) and PB.resoudre(lambda M, t, s, i: j([("x", str(i))], "{R}"), "?", 4) is None, "il faut deux essais d'accord, sinon il ne répond pas au hasard")
q = "Une camionnette loue 45 € par jour plus 0,20 € par kilomètre. Pour 3 jours et 260 km, quel est le total ?"; V_m = []
def pose(M, t, s, i): V_m.append(M[-1]["content"]); return j([("jour", "45"), ("km", "0,2"), ("total", "R1+R2")] if "3 ni 260" not in M[-1]["content"] else [("jours", "45*3"), ("km", "0,2*260"), ("total", "R1+R2")], "Total {R} €.")
dire(PB.resoudre(lambda M, t, s, i: j([("jour", "45"), ("km", "0,2"), ("total", "R1+R2")], "Total {R} €."), q, 5) is None, "un compte qui ignore deux données n'est jamais retenu, même répété")
x = PB.resoudre(pose, q, 3); dire("Total 187 €" in x and len(V_m) == 3 and V_m[0] == q, "une donnée oubliée est rappelée au modèle, qui recommence", (x, V_m))
q = "Un disque de 2 To contient déjà 640 Go. Chaque jour ajoute 180 Go. Combien de jours entiers peut-on tourner ?"; x = PB.lire(j([("libre", "2000-640"), ("jours", "R1/180")], "Tu tournes {R} jours."), q)
dire(PB.est(q) and x[1].startswith("Tu tournes 7 jours.") and PB.arrondir(7.2, "Combien de cartes faut-il pour 900 Go ?") == 8 and PB.arrondir(7.2, "Combien d'heures faut-il ?") == 7.2 and PB.lire(j([("x", "45")], "{R}"), q) is None, "des jours entiers s'arrondissent en dessous, des cartes à acheter au-dessus", x)
f_ = "Je facture 380 € la journée. Le client veut 5 jours avec une remise de 10 %, plus 120 € de déplacement. Combien vais-je lui facturer ?"
dire(PB.oublies(j([("remise", "380*0,9"), ("total", "380+120")], "{R}"), f_) == [5.0, 342.0] and not PB.oublies(j([("jours", "380*5"), ("remise", "R1*0,9"), ("total", "R2+120")], "{R}"), f_) and not PB.oublies(j([("jours", "380*5"), ("remise", "1900*10/100"), ("reste", "1900-190"), ("total", "1710+120")], "{R}"), f_), "une étape calculée puis ignorée se voit", PB.oublies(j([("remise", "380*0,9"), ("total", "380+120")], "{R}"), f_))
dire(PB.lire(j([("a", "380*5"), ("b", "120")], "{R} €"), f_) is None and PB.lire(j([("a", "2-640"), ("b", "R1/180")], "{R} jours"), q) is None and "2000 Go" in PB.poser(q) and PB.poser("Un disque de 2 To.") == "Un disque de 2 To.", "un résultat négatif ou recopié est refusé, les To deviennent des Go")
import datetime as DT; A_ = DT.date(2026, 12, 25); x = [PB.calendrier(t, A_) or "" for t in ("Combien y a-t-il de dimanches entre le 1er et le 31 janvier 2027, sachant que le 1er est un vendredi ?", "combien de jours ouvrés en janvier 2027", "Combien de jours entre le 20 décembre et le 5 janvier ?", "combien de jours pour tourner en janvier ?", "combien de dimanches libres en janvier ?", "Combien de tâches entre le 3 et le 12 janvier ?")]
dire("5 dimanches** du 1er au 31 janvier 2027 : les 3, 10, 17, 24 et 31" in x[0] and "21 jours ouvrés" in x[1] and "16 jours** du 20 décembre 2026 au 5 janvier 2027" in x[2] and not any(x[3:]), "les jours se comptent sur le calendrier", x)

# ---------------------------------------------------------------- les niveaux
G.lent = lambda *a: False; G.ecrire_etat(actif="standard", ctx=16384); G.materiel = lambda: {"ram": 16, "vram": 0, "avx2": True, "coeurs": 8, "gpu": ""}
dire(EF.demande_reglage("Mets la réflexion au maximum") == "maximum" and EF.demande_reglage("passe en réflexion faible") == "faible" and EF.demande_reglage("niveau de réflexion : auto") == "auto" and not EF.demande_reglage("mets le volume au maximum") and not EF.demande_reglage("quel est le niveau de réflexion d'un enfant ?"), "se règle en une phrase, sans confondre avec le volume", [EF.demande_reglage(x) for x in ("Mets la réflexion au maximum", "passe en réflexion faible", "niveau de réflexion : auto")])
J_ = {"Salut !": "faible", "La capitale de la Turquie ?": "faible", "Explique-moi pourquoi le ciel est bleu": "moyen", "Analyse ce contrat et dis-moi les risques": "fort", "Si 3 machines font 3 pièces en 3 minutes, combien de machines faut-il pour 100 pièces ?": "fort"}
dire(all(EF.juger(t) == n for t, n in J_.items()), "Auto juge la difficulté", {t: EF.juger(t) for t in J_})
class D: effort = ""
dire(EF.pour(D, "Réfléchis bien : quel plan choisir ?") == ("fort", "dit") and EF.pour(D, "La capitale de la France, en un mot ?")[0] == "faible" and "maximum" not in {EF.juger(t * 30) for t in J_}, "la phrase l'emporte, et Auto ne prend jamais Maximum seul")
class V_: effort = "maximum"; ecran = type("E", (), {"voix": True})
dire(EF.pour(V_, "Pourquoi le ciel est bleu ?")[0] == "faible" and EF.pour(V_, "Réfléchis bien, pourquoi le ciel est bleu ?")[0] == "fort", "à la voix, il répond tout de suite, sauf si on lui demande de réfléchir")
s = G.PAR_CLE["standard"]; lent = {"ram": 8, "vram": 0, "avx2": False}; vite = {"ram": 32, "vram": 24, "avx2": True}
dire(EF.budget("faible", s, 16384, vite) == 0 and EF.budget("moyen", G.PAR_CLE["mini"], 6144, lent) == 0 and EF.budget("fort", s, 16384, vite) > 1000 and EF.budget("maximum", G.PAR_CLE["mini"], 16384, vite) == 0 < EF.budget("fort", G.PAR_CLE["leger"], 6144, lent) < 900 and EF.budget("maximum", s, 16384, vite) <= 8192, "le temps de réflexion suit la vitesse du PC", [EF.budget("moyen", G.PAR_CLE["mini"], 6144, lent), EF.budget("fort", G.PAR_CLE["mini"], 6144, lent)])
EF.mesurer("standard", {"predicted_per_second": 8.0, "predicted_n": 200}); EF.mesurer("standard", {"predicted_per_second": 80.0, "predicted_n": 3}); dire(EF.vitesse(s) == 8.0, "la vitesse se mesure sur de vraies réponses")

# le corps envoyé au moteur
recu = []
class S(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        recu.append(json.loads(self.rfile.read(int(self.headers["Content-Length"])))); self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        for x in ({"reasoning_content": "je compte un deux trois"}, {"content": "Sept."}): self.wfile.write(b"data: " + json.dumps({"choices": [{"delta": x}], "timings": {"predicted_per_second": 9.0, "predicted_n": 60}}).encode() + b"\n\n")
        self.wfile.write(b"data: [DONE]\n\n")
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), S); threading.Thread(target=srv.serve_forever, daemon=True).start(); url = "http://127.0.0.1:%d/v1" % srv.server_port; vu = []
r = C.appel(url, [{"role": "user", "content": "?"}], "gustave", outils=None, niveau="fort", max_tokens=500, penser=vu.append); a = recu[-1]
dire(r["content"] == "Sept." and vu and a["chat_template_kwargs"]["enable_thinking"] is True and a["max_tokens"] == 500 + a["reasoning_budget_tokens"] and "reflexion" not in a, "le moteur reçoit le temps permis, la réflexion ne se mélange pas à la réponse", a)
C.appel(url, [{"role": "user", "content": "?"}], "gustave", outils=None, plus={"max_tokens": 90}); dire(recu[-1]["max_tokens"] == 90 and recu[-1]["chat_template_kwargs"]["enable_thinking"] is False and "reasoning_budget_tokens" not in recu[-1], "au niveau Faible, comme avant")
c = EM.corps_permis({"messages": [{"role": "user", "content": "x"}], "niveau": "fort", "max_tokens": 100, "samplers": "x"}); dire(c["chat_template_kwargs"]["enable_thinking"] and "samplers" not in c and EM.corps_permis({"messages": [{"role": "user", "content": "x"}], "niveau": "../x"})["chat_template_kwargs"]["enable_thinking"] is False, "un PC prêté réfléchit au niveau demandé, et rien d'autre ne passe")
a = RF._commande("claude", "claude", False, niveau="maximum")[0]; b = RF._commande("chatgpt", "codex", False, niveau="fort")[0]; c = RF._commande("claude", "claude", False)[0]; e = RF._commande("claude", "claude", False, projet="/x")[0]
dire(a[a.index("--effort") + 1] == "max" and 'model_reasoning_effort="high"' in b and "--effort" not in c and "Bash" not in " ".join(e) and "acceptEdits" in e, "les grandes IA reçoivent le même niveau")

# ---------------------------------------------------------------- les très grands modèles
F_ = G.PAR_CLE.fiches; x = F_["deepseek-4g"]; dire(len(x["suite"]) == 8 and MO.total(x) > 5e11 and MO.valide(x)["suite"] == x["suite"] and leve(MO.valide, dict(x, suite=x["suite"][1:])) and leve(MO.valide, dict(x, suite=x["suite"][::-1])), "un modèle de 507 Go en neuf fichiers, la suite complète et dans l'ordre")
p = G.PAR_CLE["deepseek-4g"]; Q_ = G.parties(p); dire(len(Q_) == 9 and Q_[-1][1] == G.modele_local(p) and "-00001-of-00009" in Q_[-1][1] and len({q[1] for q in Q_}) == 9, "le premier fichier se pose en dernier : un modèle incomplet n'est jamais lancé")
dire("Place insuffisante" in leve(G.place_pour, dict(enumerate(p)) and p), "la place est comptée pour l'ensemble avant de commencer")
dire("disque" in MT.avis_chef(G.PAR_CLE["qwen4-35b"]) and "Trop lourd" in MT.avis_chef(p) and not MT.avis_chef(s) or "Lent" in MT.avis_chef(s), "un géant se lit depuis le disque, avec un avertissement honnête", (MT.avis_chef(G.PAR_CLE["qwen4-35b"]), MT.avis_chef(p), MT.avis_chef(s)))
L_ = MT.liste("chef"); dire({"qwen4-35b", "deepseek-4g", "glm-flash-5"} <= {x["id"] for x in L_} and "mini" not in {x["id"] for x in L_} and any(x.get("conseille") for x in L_), "le choix du chef : les grands modèles, un conseillé", [x["id"] for x in L_][:6])

# ---------------------------------------------------------------- l'équipe au travail
G.pret = lambda *a: True; EM.prendre = lambda: None; RF.actives = lambda: []; MT.present = lambda k, m="": k in ("qwen-27b", "gemma-26b"); MT.cohabite = lambda p, m=None: True; MT.etat = lambda: {}
G.regler(alpha=True); E = AL.equipe(); dire(AL.nom_de(E["chef"]) == "Qwen 3.8 27B" and E["code"] == E["chef"] and AL.capable(E), "sans rien choisir, le plus fort modèle présent devient chef", E["chef"])
MT.choisir("ecrire", "gemma-26b"); E = AL.equipe(); dire(AL.nom_de(E["ecrire"]) == "Gemma 4 26B A4B" and AL.relecteur(E, E["chef"])["cle"] == "gemma-26b" and AL.relecteur(E, E["ecrire"])["cle"] == "qwen-27b", "celui qui relit n'est pas celui qui a écrit")
def jouer(q, regles, niveau="fort", **k):
    """regles : [(ce qu'on reconnaît dans la demande faite au modèle, sa réponse)]"""
    e = Ecran(); d = C.Dialogue(e); d.effort = niveau; d.appels = []
    def appeler(L, outils=None, *a, **o):
        t = L[-1]["content"]; d.appels.append((d.prete and d.prete.get("cle"), t, o))
        for m, r in regles:
            if m in t: return {"role": "assistant", "content": r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)}
        return {"role": "assistant", "content": "réponse sans règle"}
    d.appeler = appeler; [setattr(d, a, b) for a, b in k.items()]; d.demander(q); return e, d
q = "Prépare un plan de tournage détaillé pour trois jours, puis le budget complet de l'équipe, en plus d'une stratégie pour la pluie."
plan = {"but": "tourner", "criteres": ["trois jours", "un budget"], "etapes": [{"metier": "reflechir", "faire": "Le plan", "rendre": "un plan"}, {"metier": "ecrire", "faire": "Le budget", "rendre": "un budget"}]}
e, d = jouer(q, [("Prépare le travail, en JSON", plan), ("Tu relis le travail", {"problemes": [{"gravite": "bloquant", "ou": "jour 3", "quoi": "le troisième jour manque"}, {"gravite": "detail", "ou": "x", "quoi": "virgule"}]}), ("Un relecteur a trouvé", "Jour 1, jour 2, jour 3, et le budget. " * 4), ("Ce que l'équipe a préparé", "Jour 1, jour 2, et le budget. " * 4), ("Ta part, et seulement elle : Le plan", "PLAN-A"), ("Ta part, et seulement elle : Le budget", "BUDGET-B")])
T = [t for _k, t, _o in d.appels]; dire("jour 3" in e.R[0] and any("BUDGET-B" in t and "PLAN-A" in t for t in T) and any("PLAN-A" in t and "Le budget" in t for t in T) and "virgule" not in "".join(t for t in T if "Un relecteur" in t), "il planifie, partage, assemble, fait relire, corrige", (e.R, T[-1][:300]))
dire({k for k, _t, _o in d.appels} == {"qwen-27b", "gemma-26b"} and any("corrigé" in o for o in e.O) and d.prete is None and AL.panneau()["journal"][0]["corriges"] == 1, "chaque part va au bon modèle, et le journal le garde", (e.O, [k for k, _t, _o in d.appels]))
e, d = jouer("Analyse ce problème : pourquoi mon image scintille ?", [("Tu relis le travail", {"problemes": []}), ("Analyse ce", "L'obturateur n'est pas au 1/50, et 3 × 45 = 145.")]); dire(any("Un relecteur a trouvé" in t and "135" in t for _k, t, _o in d.appels), "même sans remarque du relecteur, un calcul faux est repris", [t[:80] for _k, t, _o in d.appels])
e, d = jouer("Réfléchis à fond : quelle caméra choisir pour un documentaire animalier ?", [("Laquelle répond le mieux", {"meilleure": 2, "raison": "juste", "a_reprendre": ["parler du son"]}), ("Prépare le travail", {"but": "x", "criteres": [], "etapes": [plan["etapes"][0]]}), ("Tu relis", {"problemes": []}), ("Un relecteur a trouvé", "Réponse finale, avec le son et la caméra, bien complète."), ("Réfléchis à fond", "Une version de la réponse, assez longue.")], "auto")
dire(e.R[0].startswith("Réponse finale") and sum("<version numero=" in t for _k, t, _o in d.appels) == 1 and any("parler du son" in t for _k, t, _o in d.appels), "au Maximum : trois versions, une comparaison, puis le meilleur de chacune", (e.R, [t[:60] for _k, t, _o in d.appels]))
e, d = jouer("Salut !", [("Salut", "Salut, ça va ?")], "auto"); dire(not any("ALPHA" in o for o in e.O), "une politesse ne dérange pas l'équipe", e.O)
e, d = jouer(q, [("Prépare le travail", "pas du json"), ("Tu relis", "rien de lisible"), ("Prépare un plan", "Une réponse directe et complète, malgré tout.")]); dire("malgré tout" in e.R[0], "un plan illisible n'empêche pas de répondre", e.R)
MT.present = lambda k, m="": False; G.ecrire_etat(actif="mini", ctx=6144); MT.choisir("ecrire", ""); dire(not AL.capable() and "petit modèle" in AL.panneau()["dit"], "avec le seul petit modèle, ALPHA dit qu'il ne peut pas mener")
dire(MT.ordonner({"faire": "effort", "niveau": "fort"})["niveau"] == "fort" and leve(MT.ordonner, {"faire": "effort", "niveau": "x"}) and EF.ordonner({"alpha": False})["alpha"] is False and EF.ordonner({"consigne": "Court."})["consigne"] == "Court.", "la page règle le niveau, ALPHA et la consigne")
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); sys.exit(bool(rates))
