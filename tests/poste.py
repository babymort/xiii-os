# OS XIII — essais de « Laisser ce PC travailler » (GD1) : faux capteurs, faux dossiers système, fausses commandes. Rien n'est touché sur ce PC.
#   python3 tests/poste.py [dossier du paquet xiii]
# Application développée par Matthieu Lamotte.
import os, sys, json, time, socket, tempfile, subprocess, threading
M = tempfile.mkdtemp(prefix="poste-"); os.environ.update(HOME=M, XDG_RUNTIME_DIR=M + "/run"); os.makedirs(M + "/run")
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "/usr/lib/xiii")
from xiii import poste as PO, gustave as G, programmes as P
rates = []
def dire(ok, t): print(("OK        " if ok else "ÉCHEC     ") + "Poste GUSTAVE : " + t, flush=True); ok or rates.append(t)
def ecrire(f, v): os.makedirs(os.path.dirname(f), exist_ok=True); open(f, "w").write(v + "\n")
def lire(f): return open(f).read().strip()

# --- capteurs
PO.SYS = M + "/sys/class"; dits = []; G.notifier = lambda a, b: dits.append(a); os.makedirs(G.DOSSIER, exist_ok=True)
dire(PO.courant() == (True, None) and PO.chaleur() is None and PO.rallume() is None, "PC fixe sans capteur : rien d'inventé")
B, S, H = (PO.SYS + x for x in ("/power_supply/BAT0/", "/power_supply/AC/", "/hwmon/hwmon3/"))
for f, v in ((B + "type", "Battery"), (B + "capacity", "81"), (S + "type", "Mains"), (S + "online", "1"), (H + "name", "coretemp"), (H + "temp1_input", "55000"),
             (PO.SYS + "/power_supply/souris/type", "Battery"), (PO.SYS + "/power_supply/souris/scope", "Device"), (PO.SYS + "/power_supply/souris/capacity", "3")): ecrire(f, v)
dire(PO.courant() == (True, 81) and PO.chaleur() == 55, "secteur, batterie et chaleur lus ; la souris sans fil n'est pas la batterie du PC")
v = PO.Veilleur(); v.tour(); ecrire(H + "temp1_input", "95000"); [v.tour() for _ in range(2)]; a = list(dits); [v.tour() for _ in range(5)]
dire(a == [] and dits == ["Ce PC chauffe"], "chaleur : une seule alerte, après trois minutes"); ecrire(H + "temp1_input", "85000"); v.tour(); ecrire(H + "temp1_input", "95000"); [v.tour() for _ in range(4)]
b = len(dits); ecrire(H + "temp1_input", "60000"); v.tour(); ecrire(H + "temp1_input", "95000"); [v.tour() for _ in range(3)]
dire(b == 1 and len(dits) == 2, "chaleur : l'alerte ne revient qu'une fois le PC refroidi"); ecrire(H + "temp1_input", "50000"); dits.clear()
ecrire(S + "online", "0"); v.tour(); v.tour(); ecrire(B + "capacity", "18"); v.tour(); v.tour(); ecrire(S + "online", "1"); v.tour()
dire(dits == ["Ce PC est passé sur batterie", "Batterie presque vide", "Le courant est revenu"], "courant : chaque événement est dit une fois")
dire(len(PO.lire()["alertes"]) == 5 and oct(os.stat(PO.fichier()).st_mode)[-3:] == "600", "les alertes restent lisibles dans Paramètres, même si personne n'était là")

# --- session ouverte ou non, tâches
lances = []; P.ajouter("Fais un résumé", {"type": "toutes", "minutes": 1}); P.modifier(lambda L: [x.update(vu="2026-01-01T00:00:00") for x in L]); i = P.lire()[0]["id"]
s = socket.socket(socket.AF_UNIX); s.bind(M + "/run/wayland-0"); s.listen(5); PO.minute(v, lances.append)
dire(PO.session() and not lances, "bureau ouvert : la barre garde la main sur les tâches"); s.close()
PO.minute(v, lances.append); PO.minute(v, lances.append)
dire(not PO.session() and lances == [["xiii-gustave", "tache", i]], "session fermée (prise restée sur le disque comprise) : la tâche part, une seule fois")

# --- coupure de courant pendant une tâche
P.changer(i, on=False, encours={"t": time.time(), "pc": P._demarrage(), "reprise": False}); a = P.a_lancer()
P.changer(i, encours={"t": time.time(), "pc": "autre-demarrage", "reprise": False}); b = P.a_lancer(); c = P.a_lancer()
dire((a, b, c) == ([], [i], []), "tâche coupée par une panne : reprise au redémarrage, une seule fois")
P.changer(i, droits=["alimentation"], encours={"t": time.time(), "pc": "autre", "reprise": False}); a = P.a_lancer(); P.changer(i, droits=[], encours={"t": time.time() - 90000, "pc": "autre", "reprise": False})
dire(a == [] and P.a_lancer() == [], "jamais reprise si elle éteint le PC (sinon il s'éteindrait en boucle), ni un jour après")
class D:
    guides, voulues = [], []
    def demander(self, t): self.vu = P.trouver_id(i)["encours"]
d = D(); P.dialogue = lambda *a, **k: d; P.executer(i); dire(d.vu["pc"] == P._demarrage() and P.trouver_id(i)["encours"] is None, "le travail en cours est noté, puis effacé à la fin")

# --- service : moteur relancé
os.makedirs(M + "/bin"); ecrire(M + "/bin/xiii-gustave", '#!/bin/sh\necho "$@" >> %s/appels' % M); os.chmod(M + "/bin/xiii-gustave", 0o755); os.environ["PATH"] = M + "/bin:" + os.environ["PATH"]
PO.time = type("T", (), {"sleep": staticmethod(lambda s: time.sleep(0.3)), "time": time.time}); PO.servir(3); time.sleep(0.3); dire(lire(M + "/appels").split("\n") == ["serveur"] * 3, "le moteur arrêté est relancé")

# --- partie administrateur, dans un faux système
R = M + "/racine"; K = R + "/sys/class/firmware-attributes/thinklmi/attributes/OnByAcAttach/"; ecrire(K + "current_value", "Disable"); ecrire(K + "possible_values", "Disable;Enable"); os.makedirs(R + "/var/lib/systemd/linger")
for n in ("loginctl", "systemctl", "usermod"): ecrire(M + "/bin/" + n, '#!/bin/sh\necho %s "$@" >> %s/admin' % (n, M)); os.chmod(M + "/bin/" + n, 0o755)
ecrire(M + "/bin/id", "#!/bin/sh\n[ \"$2\" = 0 ] && echo root || echo compte$2"); os.chmod(M + "/bin/id", 0o755)
SCRIPT = os.path.join(os.path.dirname(PO.__file__), "../../../local/sbin/xiii-poste")
def admin(a, u="1000"): return subprocess.run(["bash", SCRIPT, a], env=dict(os.environ, XIII_RACINE=R, PKEXEC_UID=u), capture_output=True, text=True).returncode
C = R + "/etc/systemd/logind.conf.d/zz-xiii-poste.conf"; r = admin("on"); admin("on")
dire(r == 0 and "HandleLidSwitch=ignore" in lire(C) and lire(K + "current_value") == "Enable" and lire(R + "/etc/xiii/poste") == "compte1000", "capot ignoré, GUSTAVE sans session, rallumage au retour du courant")
admin("on", "1001"); admin("off"); x = os.path.exists(C); admin("off", "1001")
dire(x and not os.path.exists(C) and lire(K + "current_value") == "Disable" and "disable-linger compte1000" in lire(M + "/admin"), "tout revient comme avant, quand le dernier compte arrête")
dire(admin("on", "0") == 2 and admin("; reboot") == 2 and not os.path.exists(C), "refusé pour root ou un ordre inconnu")
PO.SYS = R + "/sys/class"; a = PO.rallume(); ecrire(K + "current_value", "Enable"); dire(a is False and PO.rallume() is True, "Paramètres dit si le PC se rallume seul")
sys.exit(bool(rates))
