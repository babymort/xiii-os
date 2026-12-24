# OS XIII — essais de la Boîte XIII : les quatre pages lues et utilisées pour de vrai dans WebKit (pages d'essai de tests/boite/, même structure que
# les vraies), le courrier contre un petit serveur IMAP et SMTP chiffré, et la liste commune. python3 tests/boite.py [dossier de xiii] [captures]
# Application développée par Matthieu Lamotte.
import os, sys, re, json, ssl, time, base64, tempfile, threading, subprocess, socketserver, http.server, functools, datetime
ICI = os.path.dirname(os.path.abspath(__file__)); MAISON = tempfile.mkdtemp(prefix="boite-"); os.environ["HOME"] = MAISON
for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME", "XIII_DEMO"): os.environ.pop(k, None)
A = [a for a in sys.argv[1:] if not a.startswith("-")]; sys.path.insert(0, A[0] if A else "/usr/lib/xiii"); CAPT = A[1] if len(A) > 1 else ""
sys.argv = sys.argv[:1]
from xiii import boite as B, courrier as K
from gi.repository import Gtk, GLib
def dire(ok, texte): print(("OK        " if ok else "ÉCHEC     ") + "Boîte XIII : " + texte, flush=True)

# --- un serveur de courrier d'essai
subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost", "-keyout", MAISON + "/c.key", "-out", MAISON + "/c.pem"], capture_output=True, check=True)
SC = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); SC.load_cert_chain(MAISON + "/c.pem", MAISON + "/c.key"); K.CONTEXTE = lambda: ssl.create_default_context(cafile=MAISON + "/c.pem")
H = datetime.datetime.now(datetime.timezone.utc)
def mail(de, sujet, corps, mid, refs="", quand=0, type_="text/plain; charset=utf-8", vers="moi@exemple.fr"):
    d = (H - datetime.timedelta(minutes=quand)).strftime("%a, %d %b %Y %H:%M:%S +0000")
    return ("From: %s\r\nTo: %s\r\nSubject: %s\r\nDate: %s\r\nMessage-ID: <%s>\r\n%sMIME-Version: 1.0\r\nContent-Type: %s\r\nContent-Transfer-Encoding: 8bit\r\n\r\n%s" % (de, vers, sujet, d, mid, "In-Reply-To: <%s>\r\nReferences: <%s>\r\n" % (refs, refs) if refs else "", type_, corps.replace("\n", "\r\n"))).encode()
DOSSIERS = {"INBOX": {1: [mail("Production Lumen <prod@lumen.fr>", "Feuille de service", "Bonjour,\nÀ quelle heure arrivez-vous ?", "a1@lumen", quand=300), {"\\Seen"}],
    2: [mail("Production Lumen <prod@lumen.fr>", "Re: Feuille de service", "Parfait, merci.\n\nLe jeu. 24 déc. 2026 à 09:12, Moi <moi@exemple.fr> a écrit :\n> 7h30\n", "a2@lumen", "r1@exemple.fr", 60), set()],
    3: [mail("=?utf-8?q?R=C3=A9gie?= <regie@dome.fr>", "=?utf-8?q?Acc=C3=A8s?=", "<html><head><style>p{color:red}</style></head><body><p>Quai&nbsp;B</p><div style='display:none'>pisteur</div><p>Badge à 7h<br>Merci</p><blockquote>ancien</blockquote></body></html>", "b1@dome", quand=30, type_="text/html; charset=utf-8"), set()],
    4: [b"n'importe quoi \xff\xfe", set()]},
    "Messages envoy&AOk-s": {1: [mail("Moi <moi@exemple.fr>", "Re: Feuille de service", "7h30", "r1@exemple.fr", "a1@lumen", 200, vers="prod@lumen.fr"), {"\\Seen"}]}}
PARTIS, VUS = [], []
class Imap(socketserver.StreamRequestHandler):
    def handle(self):
        s = lambda t: (self.wfile.write(t.encode() + b"\r\n" if isinstance(t, str) else t), self.wfile.flush()); s("* OK essai"); d = None
        while True:
            l = self.rfile.readline().decode(errors="replace").strip()
            if not l: return
            tag, _x, r = l.partition(" "); R = r.upper(); VUS.append(re.sub(r"LOGIN.*", "LOGIN", r))
            if R.startswith("CAPABILITY"): s("* CAPABILITY IMAP4rev1 AUTH=XOAUTH2")
            elif R.startswith("LOGIN"):
                if "secret" not in r: s(tag + " NO refusé"); continue
            elif R.startswith("AUTHENTICATE XOAUTH2"):
                s("+ "); j = base64.b64decode(self.rfile.readline().strip()).decode()
                if j != "user=moi@exemple.fr\1auth=Bearer jeton-du-moment\1\1": s(tag + " NO refusé"); continue
            elif R.startswith("LIST"): s('* LIST (\\HasNoChildren) "/" "INBOX"'); s('* LIST (\\HasNoChildren \\Sent) "/" "Messages envoy&AOk-s"')
            elif R.startswith(("SELECT", "EXAMINE")): d = DOSSIERS[re.search(r'"?([^"]+)"?$', r.split(" ", 1)[1]).group(1)]; s("* %d EXISTS" % len(d)); s("* OK [UIDVALIDITY 7] ok")
            elif R.startswith("UID SEARCH"): s("* SEARCH " + " ".join(str(u) for u, m in d.items() if "UNSEEN" not in R or "\\Seen" not in m[1]))
            elif R.startswith("UID FETCH"):
                for u in r.split()[2].split(","): m = d[int(u)]; s("* %s FETCH (UID %s FLAGS (%s) BODY[]<0> {%d}" % (u, u, " ".join(m[1]), len(m[0]))); s(m[0] + b")\r\n")
            elif R.startswith("UID STORE"):
                for u in r.split()[2].split(","): (d[int(u)][1].add if "+FLAGS" in R else d[int(u)][1].discard)("\\Seen")
            elif R.startswith("APPEND"): n = int(re.search(r"\{(\d+)\}$", r).group(1)); s("+ ok"); b = self.rfile.read(n); self.rfile.readline(); x = DOSSIERS["Messages envoy&AOk-s"]; x[max(x) + 1] = [b, {"\\Seen"}]
            elif R.startswith("LOGOUT"): s("* BYE"); s(tag + " OK"); return
            s(tag + " OK fait")
class Smtp(socketserver.StreamRequestHandler):
    def handle(self):
        s = lambda t: (self.wfile.write(t.encode() + b"\r\n"), self.wfile.flush()); s("220 essai")
        while True:
            l = self.rfile.readline().decode(errors="replace").strip(); R = l.upper()
            if not l or R == "QUIT": s("221 bye"); return
            if R.startswith("EHLO"): s("250-localhost"); s("250 AUTH PLAIN XOAUTH2")
            elif R.startswith("AUTH"): s("235 ok" if b"secret" in base64.b64decode(l.split()[-1]) or b"jeton-du-moment" in base64.b64decode(l.split()[-1]) else "535 non")
            elif R == "DATA":
                s("354 va"); b = b""
                while not b.endswith(b"\r\n.\r\n"): b += self.rfile.readline()
                PARTIS.append(b[:-5]); s("250 ok")
            else: s("250 ok")
class Tls(socketserver.ThreadingTCPServer):
    allow_reuse_address = daemon_threads = True
    def get_request(self): c, a = super().get_request(); return SC.wrap_socket(c, server_side=True), a
    def handle_error(self, *a): pass
def servir(g): x = Tls(("127.0.0.1", 0), g); threading.Thread(target=x.serve_forever, daemon=True).start(); return "localhost:%d" % x.server_address[1]
I, S = servir(Imap), servir(Smtp)

try: K.ajouter("moi@exemple.fr", "faux", I, S); r = False
except ValueError as e: r = "mot de passe d'application" in str(e) and not K.comptes()
c = K.ajouter("moi@exemple.fr", "secret", I, S, "Moi"); L = []; n = K.relever(c, L); P = {x["contact"]: x for x in L}; F = P["Production Lumen"]
dire(r and oct(os.stat(K.MANUELS).st_mode)[-3:] == "600", "un compte refusé n'est pas gardé, le mot de passe n'est lisible que par son propriétaire")
dire([(m["de"], m["texte"]) for m in F["messages"]] == [("eux", "Bonjour,\nÀ quelle heure arrivez-vous ?"), ("moi", "7h30"), ("eux", "Parfait, merci.")] and F["non_lu"] and F["sujet"] == "Feuille de service" and len(L) in (2, 3), "courrier : trois mails, reçus et envoyés, font une seule conversation, sans les citations")
dire(P["Régie"]["messages"][0]["texte"] == "Quai B\n\nBadge à 7h\nMerci" and P["Régie"]["sujet"] == "Accès", "courrier : mail en HTML lu en texte, sans style, partie cachée ni citation")
k = len(VUS); m = K.relever(c, L); dire(m == 0 and not any("FETCH" in x for x in VUS[k:]) and not any("STORE" in x for x in VUS), "courrier : rien n'est relu ni marqué lu à la relève suivante")
K.lu(c, F); K.relever(c, L); x = K.repondre(c, F, "Très bien.\nÀ demain."); F["messages"].append(x); K.relever(c, L); p = PARTIS[-1].decode()
dire("\\Seen" in DOSSIERS["INBOX"][2][1] and not F["non_lu"] and "In-Reply-To: <a2@lumen>" in p and "To: Production Lumen <prod@lumen.fr>" in p and "Subject: Re: Feuille de service" in p and len(F["messages"]) == 4 and len(DOSSIERS["Messages envoy&AOk-s"]) == 2, "courrier : ouvrir marque lu, la réponse part au bon destinataire, rattachée au fil, sans doublon")
K.retirer(c["id"])

# --- comptes en ligne de Linux, imités sur un bus à part
def goa_essai():
    try: import dbusmock  # noqa: F401
    except ImportError: print("INFO      Boîte XIII : python3-dbusmock absent, essai des comptes en ligne passé"); return
    b = subprocess.Popen(["dbus-daemon", "--session", "--print-address=1", "--nofork"], stdout=subprocess.PIPE, text=True); os.environ["DBUS_SESSION_BUS_ADDRESS"] = b.stdout.readline().strip()
    m = subprocess.Popen([sys.executable, "-m", "dbusmock", "--session", K.GOA, "/org/gnome/OnlineAccounts", "org.freedesktop.DBus.Mock.X", "-m"], stdout=subprocess.DEVNULL); time.sleep(1.5)
    code = '''
import dbus
b = dbus.SessionBus(); o = dbus.Interface(b.get_object("%(g)s", "/org/gnome/OnlineAccounts"), "org.freedesktop.DBus.Mock")
o.AddObject("/org/gnome/OnlineAccounts/Accounts/a1", "%(g)s.Account", {"Id": "a1", "ProviderType": "google", "PresentationIdentity": "moi@exemple.fr", "AttentionNeeded": False, "MailDisabled": False}, [("EnsureCredentials", "", "i", "ret = 3600")])
a = dbus.Interface(b.get_object("%(g)s", "/org/gnome/OnlineAccounts/Accounts/a1"), "org.freedesktop.DBus.Mock")
a.AddProperties("%(g)s.Mail", {"EmailAddress": "moi@exemple.fr", "Name": "Moi", "ImapSupported": True, "ImapHost": "%(i)s", "ImapUserName": "moi@exemple.fr", "SmtpHost": "%(s)s", "SmtpUserName": "moi@exemple.fr"})
a.AddProperties("%(g)s.OAuth2Based", {"ClientId": "x"}); a.AddMethod("%(g)s.OAuth2Based", "GetAccessToken", "", "si", "ret = ('jeton-du-moment', 3600)")
''' % {"g": K.GOA, "i": I, "s": S}
    subprocess.run([sys.executable, "-c", code], check=True)
    # dans un programme à part : GLib garde la première connexion au bus, celle d'avant le changement d'adresse
    lit = '''
import sys, ssl, json; sys.path.insert(0, sys.argv[1]); from xiii import courrier as K
K.CONTEXTE = lambda: ssl.create_default_context(cafile=sys.argv[2]); C = K.comptes(); L = []; n = K.relever(C[0], L); K.repondre(C[0], next(f for f in L if f["contact"] == "Régie"), "ok"); print(json.dumps([len(C), C[0]["canal"], C[0]["xoauth2"], n]))
'''
    r = subprocess.run([sys.executable, "-c", lit, sys.path[0], MAISON + "/c.pem"], capture_output=True, text=True); ok = r.stdout.strip().endswith("]") and json.loads(r.stdout.strip().split("\n")[-1])
    dire(ok and ok[:3] == [1, "gmail", True] and ok[3] >= 3 and b"To: =?utf-8?" in PARTIS[-1], "compte Google relié par les comptes en ligne de Linux : lu et répondu avec le jeton du moment, sans mot de passe"); ok or print(r.stderr[-600:], file=sys.stderr)
    m.kill(); b.kill()
env = dict(os.environ)
try: goa_essai()
except Exception as e: dire(False, "comptes en ligne : %r" % e)
os.environ.clear(); os.environ.update(env)

# --- la liste commune, sans page
L = []; f = {"cle": "x", "contact": "Léa", "texte": "Salut", "quand": "2026-12-24T10:00:00", "non_lu": True}
B.poser_liste(L, "whatsapp", [f]); B.poser_liste(L, "whatsapp", [f]); L[0]["statut"] = "resolue"; B.poser_liste(L, "whatsapp", [dict(f, texte="Tu es là ?", quand="2026-12-24T11:00:00")]); B.poser_liste(L, "whatsapp", [dict(f, texte="Vous : oui", quand="2026-12-24T11:05:00", non_lu=False)])
dire(len(L) == 1 and [(m["de"], m["texte"]) for m in L[0]["messages"]] == [("eux", "Salut"), ("eux", "Tu es là ?"), ("moi", "oui")] and L[0]["statut"] == "ouverte" and not L[0]["non_lu"], "une liste relue n'ajoute que le nouveau, un nouveau message rouvre une conversation résolue")
B.ecrire_json(B.COMPTES, ["whatsapp"]); B.ecrire_json(B.COMPTEURS, {"whatsapp": 2}); dire(B.non_lus([dict(L[0], non_lu=True)]) == {"whatsapp": 2}, "un message non lu n'est pas compté deux fois (page et liste)")

# --- plusieurs comptes, équipe, rappels
B.ecrire_json(B.COMPTES, ["gmail"]); k2 = B.cle_neuve("gmail"); B.ecrire_json(B.COMPTES, ["gmail", k2]); B.nommer(k2, "Pro"); L2 = []
g = {"cle": "t1", "contact": "Marc", "texte": "Bonjour", "non_lu": True}; B.poser_liste(L2, "gmail", [g]); B.poser_liste(L2, k2, [g]); B.ecrire_json(B.COMPTEURS, {"gmail": 1, k2: 3})
dire(k2 == "gmail-2" and B.nom_compte(k2) == "Gmail · Pro" and len(L2) == 2 and {c["canal"] for c in L2} == {"gmail"} and B.non_lus(L2) == {"gmail": 4} and B.non_lus_comptes(L2) == {"gmail": 1, "gmail-2": 3}, "deux comptes du même service : conversations séparées, non lus comptés par compte et ensemble")
n0 = datetime.datetime(2026, 12, 24, 15, 0); M_ = dict(B.moments(n0)); L2[0].update(rappel=M_["Ce soir à 18 h"].isoformat(), statut="attente", non_lu=False)
dire(M_["Lundi à 9 h"] == datetime.datetime(2026, 12, 28, 9) and not B.rappels_dus(L2, n0) and B.rappels_dus(L2, datetime.datetime(2026, 12, 24, 18, 0, 5)) == [L2[0]] and L2[0]["statut"] == "ouverte" and L2[0]["non_lu"] and "rappel" not in L2[0], "un rappel rouvre la conversation à l'heure dite")
AV = []; B.notifier = lambda *x: AV.append(x); L2[0]["rappel"] = "2026-01-01T09:00:00"; B.enregistrer(L2); B.veiller(); B.veiller()
dire(len(AV) == 1 and "Marc" in AV[0][0] and B.charger()[0]["statut"] == "ouverte", "Boîte fermée : le rappel arrive quand même, une seule fois")
dire(B.resume_nouveaux([("Léa", "a"), ("Hugo", "b"), ("Léa", "c")]) == ("3 nouveaux messages", "Léa, Hugo"), "plusieurs messages d'un coup : une seule notification")
os.makedirs(MAISON + "/XIII/Concert Dôme/03_Documents"); open(MAISON + "/XIII/Concert Dôme/03_Documents/Devis.pdf", "w").write("x"); from xiii.studio import Donnees
D_ = Donnees("Concert Dôme"); D_.lire("contacts", []).extend([{"nom": "Sarah", "categorie": "Équipe"}, {"nom": "Dôme de Paris", "categorie": "Lieu"}]); D_.ecrire("contacts")
dire(B.equipe([{"pour": "Hugo"}], "Concert Dôme") == ["Sarah", "Hugo"] and [os.path.basename(x) for x in B.documents_projet("Concert Dôme")] == ["Devis.pdf"], "l'équipe et les documents viennent du projet relié"); B.nommer(k2, "")

# --- les quatre pages, dans la vraie fenêtre
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), type("Q", (functools.partial(http.server.SimpleHTTPRequestHandler).func,), {"log_message": lambda *a: None, "__init__": lambda s, *a, **k: http.server.SimpleHTTPRequestHandler.__init__(s, *a, directory=ICI + "/boite", **k)}))
threading.Thread(target=srv.serve_forever, daemon=True).start()
B.WEB = {k: "http://127.0.0.1:%d/%s.html" % (srv.server_port, k) for k in B.WEB}; B.chez_soi = lambda u: True
B.LECTEUR = next(p for p in (os.path.join(sys.path[0], "../../share/xiii/boite-pages.js"), B.LECTEUR) if os.path.exists(p))
os.remove(B.RESERVE) if os.path.exists(B.RESERVE) else None; B.ecrire_json(B.COMPTES, list(B.WEB)); app = B.Boite()
def attendre(f, s=25):
    fin = time.time() + s
    while time.time() < fin:
        yield 100
        try:
            if f(): return True
        except Exception: pass
    return False
def js(k, code):
    """Lit une variable de la page d'essai."""
    R = []; app.vues[k].evaluate_javascript("JSON.stringify(%s)" % code, -1, None, None, None, lambda w, r: R.append(json.loads(w.evaluate_javascript_finish(r).to_string())))
    while not R: yield 50
    return R[0]
def conv(nom, canal=None): return next(c for c in app.L if c["contact"] == nom and canal in (None, c["canal"]))
def choisir(c):
    app.volet.aller("toutes"); r = app.liste.get_row_at_index(0); i = 0
    while r.conv is not c: i += 1; r = app.liste.get_row_at_index(i)
    app.liste.select_row(r)
def dicter(t): app.tv.get_buffer().set_text(t); app.envoyer(app.choisie)
def capture(n):
    if CAPT: subprocess.run(["import", "-window", "root", "%s-%s.png" % (CAPT, n)])
def scenario():
    ok = yield from attendre(lambda: {c["canal"] for c in app.L} == set(B.WEB)); D = [(c["canal"], c["contact"], c["non_lu"]) for c in app.L]
    dire(ok and len(app.L) == 10 and sum(n for *_x, n in D) == 5 and conv("Location Caméras Paris")["sujet"] == "Devis FX6 + optiques" and conv("Location Caméras Paris")["messages"][0]["quand"] == "2026-12-24T11:20:00" and conv("Hugo Martin", "gmail")["adresse"] == "hugo@studio-b.fr" and conv("Plateau 2, Sarah")["messages"][0]["de"] == "moi",
         "Gmail, Outlook, WhatsApp et Teams dans une même liste : contact, sujet, heure et non lus (%d conversations)" % len(app.L))
    R = []; HJ = datetime.date.today(); T = ["jeu. 24 déc. 2026, 09:12", "Thu, Dec 24, 2026, 2:04 PM", "24/12/2026 11:20", "mer. 1er avr. 2026 à 8h05", "hier", "14:32", "mar. 23 mars 2027, 10:00", "pas une date"]
    app.demander("gmail", "essai_dates", [T], R.append); yield from attendre(lambda: R)
    dire(R[0].get("dates") == ["2026-12-24T09:12:00", "2026-12-24T14:04:00", "2026-12-24T11:20:00", "2026-04-01T08:05:00", (HJ - datetime.timedelta(1)).isoformat() + "T12:00:00", HJ.isoformat() + "T14:32:00", "2027-03-23T10:00:00", ""], "dates des quatre services comprises, en français et en anglais")
    for nom, canal, attendu in (("Production Lumen", "gmail", [("eux", "Bonjour, pouvez-vous confirmer l'heure d'arrivée ?"), ("moi", "Bonjour, 7h30."), ("eux", "Parfait, merci.\nPrévoyez aussi deux cartes CFexpress de plus.")]),
                                ("Régie Dôme", "outlook", [("eux", "Quai B, badge à 7h")]), ("Léa · Régie", "whatsapp", [("eux", "Salut ! Tu es où ?"), ("moi", "Sur la route"), ("eux", "On décale le PAT à 14h 🎬")]), ("Hugo Martin", "teams", [("eux", "Tu peux m'envoyer le conducteur ?")])):
        c = conv(nom, canal); choisir(c); ok = yield from attendre(lambda: [(m["de"], m["texte"]) for m in c["messages"]] == attendu and canal not in app.occupe)
        dire(ok and not c["non_lu"], "%s : la conversation s'ouvre en entier dans la Boîte, sans citation" % canal)
        if not ok: print("          ", c["messages"], app.l_etat.get_text())
        if canal == "gmail": yield 400; capture("fil")
        rep = "C'est noté.\nÀ demain !" if canal in ("gmail", "whatsapp") else "C'est noté, à demain !"; dicter(rep); ok = yield from attendre(lambda: c["id"] not in app.envois and canal not in app.occupe); P = yield from js(canal, "partis")
        dire(ok and len(P) == 1 and P[0][1].replace("\n\n", "\n").startswith(rep) and P[0][0] == {"gmail": "19a1", "outlook": "AAQ2", "whatsapp": "Léa · Régie", "teams": "19:abc@unq.gbl.spaces"}[canal] and c["messages"][-1]["texte"] == rep and not c["messages"][-1].get("attente") and not app.l_etat.get_text(), "%s : la réponse part une fois, au bon endroit, depuis la liste" % canal)
        if not ok or not P: print("          ", P, app.l_etat.get_text())
    # se tromper de personne est la seule faute grave : tout doute retient l'envoi et rend le texte
    c = conv("Paul"); choisir(c); yield from attendre(lambda: not app.occupe); dicter("salut"); yield 500; P = yield from js("whatsapp", "partis"); dire(len(P) == 1 and "Deux conversations" in app.l_etat.get_text(), "WhatsApp : deux contacts du même nom, rien ne part et la Boîte le dit")
    app.tv.get_buffer().set_text(""); c = conv("Équipe image"); choisir(c); yield from attendre(lambda: not app.occupe); n = len(c["messages"]); yield from js("whatsapp", "(window.derange = true, 1)"); dicter("les cartes 3 et 4 aussi"); yield from attendre(lambda: c["id"] not in app.envois); P = yield from js("whatsapp", "partis")
    b = app.tv.get_buffer(); dire(len(P) == 1 and len(c["messages"]) == n and b.get_text(b.get_start_iter(), b.get_end_iter(), False) == "les cartes 3 et 4 aussi" and "rien n'est parti" in app.l_etat.get_text(), "WhatsApp : la conversation change pendant l'écriture, rien ne part et le texte revient dans la zone de saisie")
    dire({m.get("nom") for m in c["messages"]} >= {"Hugo", "Inès"}, "groupe WhatsApp : chaque message porte le nom de son auteur")
    yield from js("teams", "(document.querySelector('[data-tid=simple-collab-dnd-rail]').innerHTML = '<p>Nouvelle version</p>', 1)"); app.essais["teams"] = 12; app.relever("teams"); ok = yield from attendre(lambda: app.etats.get("teams") == "illisible", 12)
    dire(ok and app.alertes.get_first_child() is not None and conv("Hugo Martin", "teams"), "page changée par le service : la Boîte le dit, propose de quoi réparer et garde les conversations"); app.volet.aller("toutes"); yield 600; capture("alerte")
    app.volet.aller("whatsapp"); yield 600; dire(app.vues["whatsapp"].get_opacity() == 1 and app.vues["gmail"].get_opacity() == 0 and not app.vues["gmail"].get_can_target(), "la page d'un compte passe devant, les autres ne reçoivent ni clic ni clavier")
    capture("page"); app.volet.aller("mail"); yield 500; capture("adresse")
    # un deuxième Gmail, à côté du premier
    app.volet.aller("comptes"); yield 300; app.accueillir("gmail"); yield 200; app.ATTENTE = 1; AV.clear(); app.connecter("gmail", "Pro"); yield 3000; app.volet.aller("toutes"); ok = yield from attendre(lambda: any(c.get("web") == "gmail-2" for c in app.L)); yield 1500
    dire(ok and "gmail-2" in app.volet.boutons and B.nom_compte("gmail-2") == "Gmail · Pro" and len([c for c in app.L if c["canal"] == "gmail"]) == 2 * len([c for c in app.L if B.source(c) == "gmail"]) and not AV, "un deuxième Gmail s'ajoute avec sa session, sans notifier tout son passé")
    c = next(c for c in app.L if c.get("web") == "gmail-2" and c["contact"] == "Production Lumen"); choisir(c); yield from attendre(lambda: len(c["messages"]) == 3 and not app.occupe); dicter("Depuis le compte pro."); yield from attendre(lambda: c["id"] not in app.envois); P = yield from js("gmail-2", "partis"); Q = yield from js("gmail", "partis")
    dire(len(P) == 1 and "compte pro" in P[0][1] and not any("compte pro" in q[1] for q in Q), "la réponse part du compte qui a reçu le message")
    c.update(etiquettes=["Devis"], pour="Sarah", projet="Concert Dôme"); app.suivi(c); app.remplir(); yield 300; capture("suivi")
    app.volet.aller("p:Sarah"); a = app.visibles(); app.volet.aller("e:Devis"); b = app.visibles(); dire(a == b == [c] and "e:Devis" in app.badges, "étiquettes et personnes : une ligne chacune dans le volet, qui filtre la liste")
    app.par_cle["gmail"].pop(next(i for i in app.par_cle["gmail"])); x = next(x for x in app.L if B.source(x) == "gmail" and x["id"] not in app.par_cle["gmail"]); x.update(non_lu=True); x["messages"][-1]["de"] = "eux"; app.nouveaux("gmail"); ok = yield from attendre(lambda: AV, 5); dire(ok and AV[0][0] == x["contact"], "un nouveau message prévient, la fenêtre ailleurs")
    app.volet.aller("comptes"); yield 500; capture("comptes"); app.retirer("gmail-2", True); yield 2600
    dire(not any(c.get("web") == "gmail-2" for c in app.L) and "gmail-2" not in B.comptes() and not os.path.exists(B.DOSSIER + "/web/gmail-2") and os.path.exists(B.DOSSIER + "/web/gmail"), "retirer un compte efface sa session et ses conversations, pas celles de l'autre"); app.quit()
def derouler(g, _v=None):
    try: d = next(g)
    except StopIteration: return
    except Exception as e: dire(False, "essai interrompu : %r" % e); app.quit(); return
    GLib.timeout_add(d, lambda: (derouler(g), False)[1])
app.connect_after("activate", lambda _a: derouler(scenario())); GLib.timeout_add_seconds(240, lambda: (dire(False, "essai trop long"), app.quit(), False)[-1]); app.run(None)
dire(oct(os.stat(B.RESERVE).st_mode)[-3:] == "600", "les conversations gardées ne sont lisibles que par leur propriétaire")
