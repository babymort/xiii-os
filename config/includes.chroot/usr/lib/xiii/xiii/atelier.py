# OS XIII — atelier de code du mode Création : Kode Dot, Arduino, ESP32, PlatformIO, MicroPython (Pico…) et Raspberry Pi.
# Éditeur (GtkSourceView), carte détectée sur l'USB, vérification et envoi (arduino-cli, PlatformIO, mpremote, SSH),
# moniteur série, et assistant (Claude, ChatGPT, Gemini ou OpenJarvis, voir ia_code.py) qui écrit, corrige ou explique le code.
# Application développée par Matthieu Lamotte.
import os, json, glob, grp, pwd, shutil, subprocess, threading, tempfile, re, time
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Gio
import signal
from . import systeme as S, ia_code as IC
from .ui import *

try:
    import gi
    gi.require_version("GtkSource", "5")
    from gi.repository import GtkSource
except (ImportError, ValueError):
    GtkSource = None

REGLAGES = os.path.expanduser("~/.config/xiii/atelier.json")
DOSSIER = os.path.expanduser("~/Code XIII")
LOCAL = os.path.expanduser("~/.local/bin")
URL_ESP32 = "https://espressif.github.io/arduino-esp32/package_esp32_index.json"

# clé, nom, outil, FQBN (Arduino), langage
CIBLES = [("kodedot", "Kode Dot (ESP32-S3)", "arduino", "esp32:esp32:esp32s3:CDCOnBoot=cdc,PSRAM=opi", "cpp"),
          ("arduino", "Arduino (Uno, Nano, Mega…)", "arduino", "arduino:avr:uno", "cpp"),
          ("esp32", "ESP32 (Arduino)", "arduino", "esp32:esp32:esp32", "cpp"),
          ("platformio", "Projet PlatformIO (dossier)", "pio", "", "cpp"),
          ("micropython", "MicroPython (Raspberry Pi Pico, ESP32…)", "mpy", "", "python"),
          ("raspberrypi", "Raspberry Pi (par le réseau, SSH)", "ssh", "", "python")]
PAR_CLE = {c[0]: c for c in CIBLES}
# fabricants USB reconnus → cible proposée
VENDEURS = {"303a": ("Espressif (ESP32-S3, Kode Dot ?)", "kodedot"), "2e8a": ("Raspberry Pi Pico", "micropython"), "2341": ("Arduino", "arduino"),
            "2a03": ("Arduino", "arduino"), "1a86": ("Puce série CH340 (Arduino, ESP32…)", "arduino"), "10c4": ("Puce série CP210x (ESP32…)", "esp32"),
            "0403": ("Puce série FTDI", "arduino")}
MODELES = {"cpp": "// %s — écrit dans l'atelier de code d'OS XIII\n\nvoid setup() {\n  Serial.begin(115200);\n  delay(500);\n  Serial.println(\"Bonjour depuis OS XIII\");\n}\n\nvoid loop() {\n  Serial.println(millis());\n  delay(1000);\n}\n",
           "python": "# %s — écrit dans l'atelier de code d'OS XIII\nimport time\n\nprint(\"Bonjour depuis OS XIII\")\nwhile True:\n    print(time.time())\n    time.sleep(1)\n"}
CONSIGNE = ("Tu es l'assistant de programmation embarquée d'OS XIII. Cible : {cible}. Langage : {langage}. Réponds en français, brièvement. "
            "Quand tu écris ou corriges du code, donne le programme COMPLET dans un seul bloc ```, prêt à être envoyé à la carte, avec des commentaires courts en français. {plus}")
PLUS = {"kodedot": "Kode Dot : ESP32-S3 (8 Mo de PSRAM), écran AMOLED 2,13 pouces, centrale inertielle 9 axes, micro, haut-parleur, horloge RTC, boutons, connecteur GPIO ; "
                   "programmé en Arduino ou PlatformIO (exemples officiels : github.com/kodediy). Si une broche n'est pas connue, dis-le plutôt que de l'inventer.",
        "raspberrypi": "Python 3 sur Raspberry Pi OS ; bibliothèques gpiozero ou RPi.GPIO pour les broches."}


def reglages():
    r = {"cible": "kodedot", "fichier": "", "hote": "raspberrypi.local", "utilisateur": "pi", "baud": 115200}
    try: r.update(json.load(open(REGLAGES)))
    except Exception: pass
    return r


def outil(nom):
    return shutil.which(nom) or (os.path.join(LOCAL, nom) if os.path.exists(os.path.join(LOCAL, nom)) else None)


def ports():
    """Cartes branchées en USB : [(« /dev/ttyACM0 », description, cible proposée)]."""
    L = []
    for p in sorted(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*")):
        d = os.path.realpath("/sys/class/tty/%s/device" % os.path.basename(p)); vid = ""
        for _ in range(4):
            if os.path.exists(os.path.join(d, "idVendor")): vid = open(os.path.join(d, "idVendor")).read().strip(); break
            d = os.path.dirname(d)
        desc, cible = VENDEURS.get(vid, ("Carte USB série", ""))
        try: prod = open(os.path.join(d, "product")).read().strip()
        except OSError: prod = ""
        L.append((p, prod or desc, cible))
    if S.DEMO and not L: L = [("/dev/ttyACM0", "Espressif (ESP32-S3, Kode Dot ?)", "kodedot")]
    return L


def droits_serie():
    """Vrai si le compte peut ouvrir les ports série (groupe dialout)."""
    u = pwd.getpwuid(os.getuid()).pw_name
    try: return u in grp.getgrnam("dialout").gr_mem or os.getgid() == grp.getgrnam("dialout").gr_gid or os.getuid() == 0
    except KeyError: return True


INSTALLS = {   # outil → commande lancée dans un terminal (on voit ce qui se passe, sudo peut demander le mot de passe)
    "arduino-cli": "mkdir -p ~/.local/bin && a=$(uname -m | sed 's/x86_64/64bit/;s/aarch64/ARM64/;s/armv7l/ARMv7/') && "
                   "curl -fL https://downloads.arduino.cc/arduino-cli/arduino-cli_latest_Linux_$a.tar.gz | tar xz -C ~/.local/bin arduino-cli && "
                   "~/.local/bin/arduino-cli config init --overwrite --additional-urls " + URL_ESP32 + " && ~/.local/bin/arduino-cli core update-index && "
                   "~/.local/bin/arduino-cli core install arduino:avr esp32:esp32",
    "mpremote": "(command -v pipx >/dev/null && pipx install mpremote) || python3 -m pip install --user --break-system-packages mpremote",
    "pio": "(command -v pipx >/dev/null && pipx install platformio) || python3 -m pip install --user --break-system-packages platformio"}


class Atelier:
    def __init__(self, shell):
        self.sh = shell; self.r = reglages(); self.proc = None; self.serie = None; self.fichier = self.r["fichier"] if os.path.exists(self.r["fichier"] or "") else ""
        os.makedirs(DOSSIER, exist_ok=True)
        self.widget = boite(False, 0, vexpand=True, hexpand=True)
        gauche = boite(True, 10, hexpand=True, margin_start=28, margin_end=14, margin_top=22, margin_bottom=18); self.widget.append(gauche)
        # --- barre : fichier, cible, port, actions
        h = boite(False, 8)
        t = boite(True, 0, hexpand=True); self.l_fic = label("", "w-grand", ellipsize=True); t.append(self.l_fic); self.l_etat = label("", "petit", "attenue", ellipsize=True); t.append(self.l_etat); h.append(t)
        for ic, tip, fn in (("file-plus", "Nouveau", self.nouveau), ("folder-open", "Ouvrir…", self.ouvrir), ("save", "Enregistrer (Ctrl+S)", self.enregistrer)):
            h.append(bouton(None, ic, "fantome", tip=tip, rappel=fn))
        gauche.append(h)
        h = boite(False, 8)
        self.dd_cible = Gtk.DropDown.new_from_strings([c[1] for c in CIBLES]); self.dd_cible.update_property([Gtk.AccessibleProperty.LABEL], ["Carte visée"])
        self.dd_cible.set_selected([c[0] for c in CIBLES].index(self.r["cible"]) if self.r["cible"] in PAR_CLE else 0)
        self.dd_cible.connect("notify::selected", lambda *_: self.cible_changee()); h.append(self.dd_cible)
        self.dd_port = Gtk.DropDown.new_from_strings(["—"]); self.dd_port.update_property([Gtk.AccessibleProperty.LABEL], ["Port USB"]); h.append(self.dd_port)
        self.e_hote = Gtk.Entry(text="%s@%s" % (self.r["utilisateur"], self.r["hote"]), placeholder_text="pi@raspberrypi.local", width_chars=22)
        self.e_hote.update_property([Gtk.AccessibleProperty.LABEL], ["Raspberry Pi : utilisateur@adresse"]); h.append(self.e_hote)
        h.append(bouton(None, "refresh-cw", "plat", tip="Chercher les cartes branchées", rappel=self.maj_ports)); h.append(Gtk.Box(hexpand=True))
        self.b_verif = bouton("Vérifier", "check", "fantome", rappel=lambda: self.lancer(False)); h.append(self.b_verif)
        self.b_envoi = bouton("Envoyer à la carte", "upload", "pilule", rappel=lambda: self.lancer(True)); h.append(self.b_envoi)
        gauche.append(h)
        self.note = boite(False, 10, "w-note"); self.note.set_visible(False); gauche.append(self.note)
        # --- éditeur
        if GtkSource:
            self.buf = GtkSource.Buffer(); self.vue = GtkSource.View(buffer=self.buf, monospace=True, show_line_numbers=True, auto_indent=True,
                                                                     tab_width=4, insert_spaces_instead_of_tabs=True, highlight_current_line=True)
            sch = GtkSource.StyleSchemeManager.get_default().get_scheme("Adwaita" if theme_clair(shell) else "Adwaita-dark")
            if sch: self.buf.set_style_scheme(sch)
        else:
            self.buf = Gtk.TextBuffer(); self.vue = Gtk.TextView(buffer=self.buf, monospace=True)
        self.vue.set_vexpand(True); self.vue.add_css_class("w-code"); self.vue.update_property([Gtk.AccessibleProperty.LABEL], ["Code"])
        k = Gtk.EventControllerKey(); k.connect("key-pressed", self.touche); self.vue.add_controller(k)
        sc = Gtk.ScrolledWindow(vexpand=True); sc.set_child(self.vue); sc.add_css_class("w-carte"); gauche.append(sc)
        # --- console et moniteur série
        hc = boite(False, 8); hc.append(label("CONSOLE", "fil", hexpand=True))
        self.b_serie = Gtk.ToggleButton(label="Moniteur série"); self.b_serie.add_css_class("w-puce"); self.b_serie.connect("toggled", self.basculer_serie); hc.append(self.b_serie)
        hc.append(bouton("Effacer", None, "plat", rappel=lambda: self.console.get_buffer().set_text(""))); gauche.append(hc)
        self.console = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=8, bottom_margin=8, left_margin=10, right_margin=10)
        self.console.add_css_class("w-console"); self.console.update_property([Gtk.AccessibleProperty.LABEL], ["Console"])
        scc = Gtk.ScrolledWindow(); scc.set_size_request(-1, 150); scc.set_child(self.console); self.sc_console = scc; gauche.append(scc)
        # --- assistant
        droite = boite(True, 10, "w-carte", margin_end=28, margin_top=22, margin_bottom=18); droite.set_size_request(360, -1); self.widget.append(droite)
        hd = boite(False, 8); hd.append(label("Assistant", "w-titre", hexpand=True)); self.dd_ia = Gtk.DropDown.new_from_strings(["—"]); self.dd_ia.set_size_request(150, -1)
        self.dd_ia.update_property([Gtk.AccessibleProperty.LABEL], ["Assistant"]); hd.append(self.dd_ia); droite.append(hd)
        self.prompt = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=10, bottom_margin=10, left_margin=12, right_margin=12)
        self.prompt.add_css_class("w-saisie"); self.prompt.set_size_request(-1, 110); self.prompt.update_property([Gtk.AccessibleProperty.LABEL], ["Demande à l'assistant"])
        droite.append(self.prompt)
        droite.append(label("Ex. « Fais clignoter l'écran en bleu quand on appuie sur le bouton » ou « ajoute un menu »", "petit", "attenue", wrap=True))
        b = bouton("Écrire le code", "wand-sparkles", "pilule", rappel=lambda: self.demander("ecrire")); droite.append(b)
        r = boite(False, 6, homogeneous=True)
        r.append(bouton("Corriger", "bug", "fantome", rappel=lambda: self.demander("corriger"))); r.append(bouton("Expliquer", "book-open", "fantome", rappel=lambda: self.demander("expliquer")))
        droite.append(r)
        self.reponse = Gtk.TextView(editable=False, wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=10, bottom_margin=10, left_margin=12, right_margin=12, vexpand=True)
        self.reponse.update_property([Gtk.AccessibleProperty.LABEL], ["Réponse de l'assistant"])
        sr = Gtk.ScrolledWindow(vexpand=True); sr.set_child(self.reponse); sr.add_css_class("w-note"); droite.append(sr)
        r = boite(False, 6, homogeneous=True); self.b_remplacer = bouton("Remplacer le code", "replace", "pilule", rappel=self.remplacer); r.append(self.b_remplacer)
        self.b_copier = bouton("Copier", "copy", "fantome", rappel=lambda: self.widget.get_clipboard().set_text(self.texte(self.reponse))); r.append(self.b_copier); droite.append(r)
        self.b_remplacer.set_sensitive(False)
        self.charger(self.fichier); self.maj_ports(); self.maj_ia(); self.cible_changee(garder=False)
        GLib.timeout_add_seconds(3, self.surveiller)

    # --- petits outils
    @staticmethod
    def texte(tv):
        b = tv.get_buffer(); return b.get_text(b.get_start_iter(), b.get_end_iter(), False)

    def cible(self):
        return CIBLES[self.dd_cible.get_selected()]

    def ecrire(self, t):
        b = self.console.get_buffer(); b.insert(b.get_end_iter(), t)
        GLib.idle_add(lambda: (self.sc_console.get_vadjustment().set_value(self.sc_console.get_vadjustment().get_upper()), False)[1])

    def garder(self):
        u, _, h = self.e_hote.get_text().strip().rpartition("@")
        self.r.update(cible=self.cible()[0], fichier=self.fichier, hote=h or self.r["hote"], utilisateur=u or self.r["utilisateur"])
        os.makedirs(os.path.dirname(REGLAGES), exist_ok=True); json.dump(self.r, open(REGLAGES, "w"))

    def montrer_note(self, txt, ic="info", action=None):
        vider(self.note); self.note.append(ico(ic, 16, "d")); self.note.append(label(txt, "petit", wrap=True, hexpand=True))
        if action: self.note.append(bouton(action[0], None, "fantome", rappel=action[1]))
        self.note.set_visible(True)

    # --- fichiers
    def charger(self, f):
        lang = self.cible()[4] if hasattr(self, "dd_cible") else "cpp"
        if f:
            try: self.buf.set_text(open(f, encoding="utf-8", errors="replace").read())
            except OSError: f = ""
        if not f: self.buf.set_text(MODELES[lang] % "Nouveau programme")
        self.fichier = f; self.l_fic.set_text(os.path.basename(f) if f else "Nouveau programme")
        if GtkSource:
            m = GtkSource.LanguageManager.get_default()
            l = m.guess_language(f or ("x.ino" if lang == "cpp" else "x.py"), None) or m.get_language("cpp" if lang == "cpp" else "python3")
            self.buf.set_language(l)

    def nouveau(self):
        self.charger("")

    def ouvrir(self):
        d = Gtk.FileDialog(title="Ouvrir un programme", initial_folder=Gio.File.new_for_path(DOSSIER))
        def fini(dlg, res):
            try: f = dlg.open_finish(res).get_path()
            except Exception: return
            self.charger(f); self.garder()
            if f.endswith(".ino") and self.cible()[4] != "cpp": self.dd_cible.set_selected(0)
            elif f.endswith(".py") and self.cible()[4] != "python": self.dd_cible.set_selected(4)
        d.open(self.widget.get_root(), None, fini)

    def enregistrer(self, ensuite=None):
        if self.fichier:
            open(self.fichier, "w", encoding="utf-8").write(self.texte(self.vue)); self.l_etat.set_text("Enregistré à %s" % time.strftime("%H:%M")); self.garder()
            if ensuite: ensuite()
            return
        ext = ".ino" if self.cible()[4] == "cpp" else ".py"
        d = Gtk.FileDialog(title="Enregistrer le programme", initial_name="programme" + ext, initial_folder=Gio.File.new_for_path(DOSSIER))
        def fini(dlg, res):
            try: self.fichier = dlg.save_finish(res).get_path()
            except Exception: return
            self.l_fic.set_text(os.path.basename(self.fichier)); self.enregistrer(ensuite)
        d.save(self.widget.get_root(), None, fini)

    def touche(self, _c, kv, _code, st):
        from gi.repository import Gdk
        if st & Gdk.ModifierType.CONTROL_MASK and kv in (Gdk.KEY_s, Gdk.KEY_S): self.enregistrer(); return True
        return False

    # --- cartes et outils
    def maj_ports(self):
        self.P = ports(); noms = ["%s · %s" % (p, d) for p, d, _c in self.P] or ["Aucune carte branchée en USB"]
        self.dd_port.set_model(Gtk.StringList.new(noms)); self.dd_port.set_sensitive(bool(self.P))
        if self.P and self.P[0][2] and self.cible()[2] != "ssh" and not self.r.get("cible_choisie"):      # carte reconnue : cible proposée, pas imposée
            self._auto = True; self.dd_cible.set_selected([c[0] for c in CIBLES].index(self.P[0][2])); self._auto = False
        self.maj_etat()

    def surveiller(self):
        if self.widget.get_root() is None: return False
        if len(ports()) != len(getattr(self, "P", [])): self.maj_ports()
        return True

    def cible_changee(self, garder=True):
        c = self.cible(); self.e_hote.set_visible(c[2] == "ssh"); self.dd_port.set_visible(c[2] != "ssh")
        self.b_serie.set_visible(c[2] != "ssh")
        if garder and not getattr(self, "_auto", False): self.r["cible_choisie"] = True; self.garder()
        if not self.fichier: self.charger("")
        elif GtkSource: self.charger(self.fichier)
        self.maj_etat()

    def maj_etat(self):
        c = self.cible(); a_ = {"arduino": "arduino-cli", "pio": "pio", "mpy": "mpremote", "ssh": "ssh"}[c[2]]
        self.note.set_visible(False)
        if not outil(a_):
            if a_ == "ssh": self.montrer_note("Le client SSH n'est pas installé.", "triangle-alert"); return
            self.montrer_note("Pour envoyer à %s, l'atelier a besoin de %s (téléchargé une fois%s)." % (c[1], a_, ", avec les cartes Arduino et ESP32 : environ 1 Go" if a_ == "arduino-cli" else ""),
                              "download", ("Installer", lambda: self.installer(a_)))
        elif c[2] != "ssh" and self.P and not droits_serie():
            u = pwd.getpwuid(os.getuid()).pw_name
            self.montrer_note("Votre compte n'a pas encore le droit d'utiliser les ports série : autorisez-le, puis fermez et rouvrez la session.", "lock",
                              ("Autoriser", lambda: S.en_fond(S.admin, lambda r: self.montrer_note("Fait : fermez puis rouvrez la session." if r[0] else "Annulé."), ["usermod", "-aG", "dialout", u])))
        self.l_etat.set_text("%s · %s" % (c[1], (self.P[self.dd_port.get_selected()][1] if self.P and c[2] != "ssh" else (self.e_hote.get_text() if c[2] == "ssh" else "aucune carte branchée"))))

    def installer(self, a_):
        S.detacher(["foot", "--app-id=fr.xiii.terminal", "--title=Installation de %s" % a_, "sh", "-c",
                    'export PATH="$HOME/.local/bin:$PATH"; %s; echo; echo "Terminé : fermez ce terminal."; read x' % INSTALLS[a_]])
        GLib.timeout_add_seconds(5, lambda: (self.maj_etat(), not outil(a_) and self.widget.get_root() is not None)[1])

    # --- vérifier / envoyer
    def commande(self, envoi):
        c = self.cible(); port = self.P[self.dd_port.get_selected()][0] if self.P else ""
        src = self.fichier
        if c[2] == "arduino":
            nom = re.sub(r"\W", "_", os.path.splitext(os.path.basename(src))[0]) or "programme"
            d = os.path.join(tempfile.gettempdir(), "xiii-croquis", nom); os.makedirs(d, exist_ok=True)
            shutil.copy(src, os.path.join(d, nom + ".ino"))
            fq = c[3]
            if c[0] == "arduino":     # Arduino : la carte branchée donne son FQBN si arduino-cli la reconnaît
                try:
                    for p in json.loads(S.out([outil("arduino-cli"), "board", "list", "--format", "json"], 15) or "{}").get("detected_ports", []):
                        if p.get("port", {}).get("address") == port and p.get("matching_boards"): fq = p["matching_boards"][0]["fqbn"]
                except Exception: pass
            return [outil("arduino-cli"), "compile", "--fqbn", fq] + (["--upload", "-p", port] if envoi else []) + [d]
        if c[2] == "pio":
            d = os.path.dirname(src)
            while d != "/" and not os.path.exists(os.path.join(d, "platformio.ini")): d = os.path.dirname(d)
            if d == "/": raise RuntimeError("Pas de platformio.ini au-dessus de ce fichier : ouvrez un fichier d'un projet PlatformIO (ex. les exemples Kode Dot).")
            return [outil("pio"), "run", "-d", d] + (["-t", "upload", "--upload-port", port] if envoi and port else ["-t", "upload"] if envoi else [])
        if c[2] == "mpy":
            if not envoi: return ["python3", "-m", "py_compile", src]
            return [outil("mpremote"), "connect", port, "fs", "cp", src, ":main.py", "+", "reset"]
        u_h = self.e_hote.get_text().strip()
        if not envoi: return ["python3", "-m", "py_compile", src]
        dist = "xiii-code/" + os.path.basename(src)
        return ["sh", "-c", "ssh -o ConnectTimeout=8 %s mkdir -p xiii-code && scp -q %s %s:%s && ssh %s python3 -u %s" % (u_h, sq(src), u_h, dist, u_h, dist)]

    def lancer(self, envoi):
        if self.proc:
            try: os.killpg(self.proc.pid, signal.SIGTERM)        # tout le groupe : sh, ssh, arduino-cli et ses outils
            except OSError: pass
            return
        def go():
            if self.b_serie.get_active(): self.b_serie.set_active(False)          # le port doit être libre pour l'envoi
            try: cmd = self.commande(envoi)
            except Exception as e: self.ecrire("\n✗ %s\n" % e); return
            if not cmd[0]: self.maj_etat(); return
            self.ecrire("\n$ %s\n" % " ".join(os.path.basename(x) if i == 0 else x for i, x in enumerate(cmd)))
            env = dict(os.environ, PATH=LOCAL + ":" + os.environ.get("PATH", ""))
            try: self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, bufsize=1, start_new_session=True)
            except OSError as e: self.ecrire("✗ %s\n" % e); return
            (self.b_envoi if envoi else self.b_verif).get_child().get_last_child().set_text("Arrêter")
            def lire(p):
                for l in p.stdout: GLib.idle_add(self.ecrire, l)
                rc = p.wait(); GLib.idle_add(fin, rc)
            def fin(rc):
                self.proc = None; self.b_envoi.get_child().get_last_child().set_text("Envoyer à la carte"); self.b_verif.get_child().get_last_child().set_text("Vérifier")
                self.dernier_code = rc
                self.ecrire("✓ Terminé\n" if rc == 0 else "Arrêté\n" if rc in (-15, 143) else "✗ Échec (code %d) : « Corriger » envoie l'erreur à l'assistant\n" % rc)
            threading.Thread(target=lire, args=(self.proc,), daemon=True).start()
        self.enregistrer(go)

    # --- moniteur série
    def basculer_serie(self, b):
        if not b.get_active():
            if self.serie: self.serie["actif"] = False
            return
        if not self.P: b.set_active(False); self.ecrire("Aucune carte branchée.\n"); return
        port = self.P[self.dd_port.get_selected()][0]; etat = {"actif": True}; self.serie = etat
        def lire():
            try:
                import serial
                with serial.Serial(port, int(self.r.get("baud", 115200)), timeout=0.3) as s:
                    GLib.idle_add(self.ecrire, "— Moniteur série %s à %d bauds —\n" % (port, int(self.r.get("baud", 115200))))
                    while etat["actif"]:
                        d = s.read(512)
                        if d: GLib.idle_add(self.ecrire, d.decode("utf-8", "replace"))
            except Exception as e: GLib.idle_add(self.ecrire, "✗ Moniteur série : %s\n" % e)
            GLib.idle_add(lambda: (b.set_active(False), False)[1])
        threading.Thread(target=lire, daemon=True).start()

    # --- assistant
    def maj_ia(self):
        r = IC.reglages(); self.IA = IC.prets(r)
        if r["fournisseur"] in self.IA: self.IA.remove(r["fournisseur"]); self.IA.insert(0, r["fournisseur"])
        self.dd_ia.set_model(Gtk.StringList.new([IC.NOMS[k] for k in self.IA] or ["Aucun assistant"]))
        if not self.IA:
            self.reponse.get_buffer().set_text("Aucun assistant n'est prêt. Ajoutez une clé Claude, ChatGPT ou Gemini dans Paramètres › Claude › Assistants pour le code, "
                                               "ou installez OpenJarvis pour un assistant local sans Internet.")

    def demander(self, quoi):
        self.maj_ia()
        if not self.IA: S.detacher(["xiii-parametres", "--page", "iacode"]); return
        k = self.IA[self.dd_ia.get_selected()]; c = self.cible(); code = self.texte(self.vue); dem = self.texte(self.prompt).strip()
        lang = {"cpp": "Arduino (C++)", "python": "MicroPython" if c[2] == "mpy" else "Python 3"}[c[4]]
        sys_ = CONSIGNE.format(cible=c[1], langage=lang, plus=PLUS.get(c[0], ""))
        if quoi == "ecrire": q = (dem or "Écris un programme de démonstration.") + "\n\nCode actuel (à modifier si utile) :\n```\n%s\n```" % code
        elif quoi == "corriger": q = "Corrige ce programme.%s\n\n```\n%s\n```\n\nSortie de la console :\n```\n%s\n```" % ((" " + dem) if dem else "", code, self.texte(self.console)[-4000:])
        else: q = "Explique simplement ce programme, partie par partie.%s\n\n```\n%s\n```" % ((" " + dem) if dem else "", code)
        self.reponse.get_buffer().set_text("%s réfléchit…" % IC.NOMS[k]); self.b_remplacer.set_sensitive(False)
        def fini(x):
            if isinstance(x, Exception):
                self.reponse.get_buffer().set_text("%s : %s" % (IC.NOMS[k], x) + ("\n\nOpenJarvis doit tourner : Paramètres › Assistants pour le code › Démarrer le serveur." if k == "openjarvis" else "")); return
            self.reponse.get_buffer().set_text(x.strip()); self.b_remplacer.set_sensitive("```" in x and quoi != "expliquer")
        S.en_fond(IC.demander, fini, k, sys_, q)

    def remplacer(self):
        self.buf.begin_user_action(); self.buf.set_text(IC.extraire_code(self.texte(self.reponse))); self.buf.end_user_action()
        self.l_etat.set_text("Code de l'assistant inséré : Ctrl+Z pour revenir en arrière")


def sq(s):
    import shlex
    return shlex.quote(s)


def theme_clair(shell):
    from . import theme
    try: return theme.palette(shell.cfg)["clair"]
    except Exception: return True
