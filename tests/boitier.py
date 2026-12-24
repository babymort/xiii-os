# OS XIII — essais de GUSTAVE pour Gustav0, le boîtier de bureau : association par code, certificat, droits d'une voix, phrases dites au fil de l'eau.
#   python3 tests/boitier.py [dossier du paquet xiii]
# Application développée par Matthieu Lamotte.
import os, sys
sys.argv = [sys.argv[0]] + [a for a in sys.argv[1:] if a != "--garder"]; _dits = sys.stdout; sys.stdout = open(os.devnull, "w")
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "distance.py"), encoding="utf-8").read().split("# --- entrée")[0])      # faux modèle
sys.stdout = _dits; rates.clear()
import hashlib, hmac, ssl, subprocess
from xiii import boitier as B
def dire(ok, t): print(("OK        " if ok else "ÉCHEC     ") + "GUSTAVE pour Gustav0 : " + t, flush=True); ok or rates.append(t)
B.subprocess = type("S", (), dict(vars(subprocess), Popen=lambda *a, **k: (_ for _ in ()).throw(OSError()))); pousses = []; PU.envoyer = lambda *a, **k: pousses.append(a)
s = B.ouvrir(0, "127.0.0.1"); PORT = s.server_address[1]
def aller(m, u, d=None, j="", flux=False):
    c = http.client.HTTPSConnection("127.0.0.1", PORT, timeout=20, context=ssl._create_unverified_context()); c.connect(); vu = hashlib.sha256(c.sock.getpeercert(binary_form=True)).hexdigest()
    c.request(m, u, None if d is None else json.dumps(d), {"Authorization": "Bearer " + j}); r = c.getresponse(); t = r.read().decode(); return (r.status, [json.loads(l) for l in t.splitlines()] if flux and r.status == 200 else json.loads(t or "{}"), vu)
def lier(code, empreinte=None, n="ab" * 16):
    vu = empreinte or B.empreinte(); k = B.cle_du_code(code); return aller("POST", "/lier", {"nom": "Gustav0", "nonce": n, "preuve": B._preuve(k, "boitier", vu, n)}), k, vu, n

# --- association
dire(aller("GET", "/etat")[2] == B.empreinte() and stat.S_IMODE(os.stat(B._certificat()[1]).st_mode) == 0o600, "liaison chiffrée, clé privée illisible par les autres")
dire([aller("GET", "/etat")[0], aller("POST", "/demander", {"texte": "a"})[0], lier("ABCD2345")[0][0], aller("POST", "/x", {})[0]] == [401, 401, 403, 401], "sans association, ou sans code affiché : rien")
code = B.nouveau_code(); a = lier(code, "00" * 32)[0][0]; b = lier("ZZZZZZZZ")[0][0]; r, k, vu, n = lier(code[:4].lower() + " " + code[4:]); J = r[1].get("jeton", "")
dire((a, b, r[0]) == (403, 403, 200) and hmac.compare_digest(r[1]["preuve"], B._preuve(k, "pc", vu, n, J)), "quelqu'un au milieu (autre certificat) ou mauvais code : refusé ; bon code : relié, et le PC prouve qui il est")
dire(lier(code)[0][0] == 403 and code not in open(D._f_appareils()).read() and B.boitiers()[0]["perso"] is False, "un code ne sert qu'une fois, et le boîtier ne lit rien de personnel au départ")
z = D.time.sleep; D.time.sleep = lambda s: None; code = B.nouveau_code(); [lier("AAAAAAAA") for _ in range(D.ESSAIS)]; x = lier(code)[0][0]; D.time.sleep = z; dire(x == 403, "dix mauvais codes : le bon ne marche plus")
r = aller("GET", "/etat", j=J)[1]; dire(r["pret"] and set(r) == {"nom", "pret", "modele", "rang", "occupe", "arret"}, "état du PC, sans rien de plus")
dire(D.appareil(J)["genre"] == "boitier", "jeton reconnu"); c = http.client.HTTPConnection("127.0.0.1", D.ouvrir(0).server_address[1]); c.request("GET", "/api/etat", headers={"Host": HOTE, "Cookie": D.BISCUIT + "=" + J}); r = c.getresponse(); r.read(); c.request("POST", "/api/code", "{\"code\": \"482913\"}", {"Host": HOTE, "Origin": "https://" + HOTE, "Content-Type": "application/json", "Cookie": D.BISCUIT + "=" + J}); r2 = c.getresponse(); dire(r.status == r2.status == 401, "ce jeton n'ouvre pas la page du téléphone")

# --- parole
dire(B.a_dire("## Titre\n**Oui**, voir [la doc](https://x.fr/a) : https://y.fr\n- un\n- deux\n```\ncode\n```\n~/Vidéos/Rushes/a.mov") == "Titre. Oui, voir la doc. un. deux. a.mov.", "écrit mis à l'oral : ni signes, ni adresses, ni code, ni chemins")
D_ = []; o = B.Oral(D_.append, "x"); [o.flux(t) for t in ("Il fait", "Il fait beau. Prends", "Il fait beau. Prends **un filtre", "Il fait beau. Prends **un filtre**. Et 3.5 stops")]; o.reponse("Il fait beau. Prends **un filtre**. Et 3.5 stops.")
dire([x["dit"] for x in D_] == ["Il fait beau.", "Prends un filtre.", "Et 3.5 stops."], "chaque phrase part dès qu'elle est finie, une seule fois")
D_.clear(); o = B.Oral(D_.append, "x"); o.reponse("Une phrase assez longue pour compter. " * 40); dire(len(D_) == 2 and D_[-1]["dit"].startswith("La suite"), "réponse trop longue : la suite est à lire")
prevu[:] = ["LENT C'est la lumière qui vient de derrière. Le visage reste sombre."]; r = aller("POST", "/demander", {"texte": "c'est quoi un contre-jour"}, J, True)[1]
dire([x.get("dit") for x in r[:-1]] == ["LENT C'est la lumière qui vient de derrière.", "Le visage reste sombre."] and r[-1] == {"fin": True}, "question posée, réponse phrase par phrase")
m = recu[-1]; dire("voix haute" in m["messages"][0]["content"] and {t["function"]["name"] for t in m.get("tools", [])} == {"chercher_web"}, "sans permission : aucun outil du PC, le modèle ne peut rien lire ni changer")
prevu[:] = ["Oui."]; aller("POST", "/demander", {"texte": "et avec un réflecteur"}, J, True); dire("contre-jour" in json.dumps(recu[-1], ensure_ascii=False), "la question suivante garde le fil"); t0 = B._suite[B.boitiers()[0]["id"]]; B._suite[B.boitiers()[0]["id"]] = (t0[0], t0[1] - 400, False); aller("POST", "/demander", {"texte": "bonjour à toi"}, J, True); dire("contre-jour" not in json.dumps(recu[-1], ensure_ascii=False), "cinq minutes plus tard : nouvelle conversation")

# --- droits d'une voix
i = B.boitiers()[0]["id"]; D.changer(i, perso=True); os.makedirs(M + "/Documents", exist_ok=True); q = M + "/Documents/voix.txt"; prevu[:] = [("ecrire_fichier", {"fichier": q, "contenu": "x"}), "C'est fait."]; t = time.time(); r = aller("POST", "/demander", {"texte": "écris x dans voix"}, J, True)[1]
dire(r[-1].get("attend") and "accord" in r[-1]["dit"] and time.time() - t < 5 and not os.path.exists(q) and pousses and pousses[-1][0] == "GUSTAVE attend ton accord", "modifier demande un accord sur un écran, jamais à la voix, et Gustav0 n'attend pas")
AC.repondre(AC.en_attente()[0]["n"], True); fin = time.time() + 5
while not os.path.exists(q) and time.time() < fin: time.sleep(.05)
dire(os.path.exists(q), "accord donné : le travail se fait sur le PC")
AC.arreter_tout(); x = aller("POST", "/demander", {"texte": "bonjour à toi"}, J)[0]; AC.reprendre(); G.pret = lambda: False; y = aller("POST", "/demander", {"texte": "bonjour à toi"}, J)[0]; G.pret = lambda: True; dire((x, y) == (409, 503), "tout arrêté, ou modèle pas prêt : Gustav0 le sait et demande ailleurs")
dire([aller("POST", "/demander", x, J)[0] for x in ({}, {"texte": 3}, {"texte": " "}, [1])] == [400] * 4, "demandes mal formées refusées"); D.retirer(i); dire(aller("GET", "/etat", j=J)[0] == 401 and not B.boitiers(), "boîtier retiré : il ne peut plus rien demander")
G.ecrire_etat(actif="mini"); d = B.dialogue({"perso": False}, None); e = B.dialogue({"perso": True}, None); dire(not any(g.convient() for g in d.guides) and e.guides[0].convient(), "petit modèle : son guide, qui lit les fichiers lui-même, reste éteint sans permission")
print("\n%s" % ("Tout est bon." if not rates else "%d échec(s)" % len(rates))); os._exit(1 if rates else 0)
