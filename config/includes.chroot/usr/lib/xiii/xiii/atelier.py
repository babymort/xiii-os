# OS XIII — atelier de code du mode Création : Kode Dot, Arduino, ESP32, PlatformIO, MicroPython (Pico…) et Raspberry Pi.
# Projets à plusieurs fichiers, bibliothèques Arduino, exemples officiels du Kode Dot, envoi par le Wi-Fi : voir projet_code.py.
# Éditeur (GtkSourceView), carte détectée sur l'USB, vérification et envoi (arduino-cli, PlatformIO, mpremote, SSH),
# moniteur série, et GUSTAVE en agent (local, Claude, ChatGPT, Gemini ou OpenJarvis) : il modifie le programme, le vérifie et corrige ses erreurs.
# Application développée par Matthieu Lamotte.
import os, json, glob, grp, pwd, shutil, difflib, subprocess, threading, re, time
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Gio
import signal
from . import config, systeme as S, agent, cerveau as C, gustave as G, projet_code as PC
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
VENDEURS = {"303a": ("ESP32-S3 (Kode Dot ?)", "kodedot"), "2e8a": ("Raspberry Pi Pico", "micropython"), "2341": ("Arduino", "arduino"),
            "2a03": ("Arduino", "arduino"), "1a86": ("CH340 (Arduino, ESP32…)", "arduino"), "10c4": ("CP210x (ESP32…)", "esp32"),
            "0403": ("FTDI", "arduino")}
MODELES = {"cpp": "// %s — écrit dans l'atelier de code d'OS XIII\n\nvoid setup() {\n  Serial.begin(115200);\n  delay(500);\n  Serial.println(\"Bonjour depuis OS XIII\");\n}\n\nvoid loop() {\n  Serial.println(millis());\n  delay(1000);\n}\n",
           "python": "# %s — écrit dans l'atelier de code d'OS XIII\nimport time\n\nprint(\"Bonjour depuis OS XIII\")\nwhile True:\n    print(time.time())\n    time.sleep(1)\n"}
CONSIGNE = ("Tu es GUSTAVE, dans l'atelier de code d'OS XIII. Carte : {cible}. Langage : {langage}. Réponds en français, en une ou deux phrases.\n"
            "- Le programme ouvert arrive avec la question. Change-le avec modifier_code (un passage) ou ecrire_programme (programme entier). N'écris pas le code dans ta réponse.\n"
            "- L'utilisateur voit chaque changement et l'accepte lui-même : ne demande pas la permission.\n"
            "- Après un changement, appelle verifier. S'il y a une erreur, corrige-la et vérifie encore, trois fois au plus.\n"
            "- N'envoie à la carte que si l'utilisateur le demande. Commentaires du code courts, en français.\n{plus}")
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
    if S.DEMO and not L: L = [("/dev/ttyACM0", "ESP32-S3 (Kode Dot ?)", "kodedot")]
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
        self.sh = shell; self.r = reglages(); self.proc = None; self.serie = None; self.wifi = []; self.mdp = {}; self.fichier = self.r["fichier"] if os.path.exists(self.r["fichier"] or "") else ""
        os.makedirs(DOSSIER, exist_ok=True)
        css = Gtk.CssProvider(); css.load_from_string(agent.CSS); Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.widget = boite(False, 0, vexpand=True, hexpand=True)
        gauche = boite(True, 10, hexpand=True, margin_start=28, margin_end=14, margin_top=22, margin_bottom=18); self.widget.append(gauche)
        # --- barre : fichier, cible, port, actions
        h = boite(False, 8)
        t = boite(True, 0, hexpand=True); self.l_fic = label("", "w-grand", ellipsize=True); t.append(self.l_fic); self.l_etat = label("", "petit", "attenue", ellipsize=True); t.append(self.l_etat); h.append(t)
        b = bouton(None, "file-plus", "fantome", tip="Nouveau"); b.connect("clicked", lambda b: popover_menu(b, [
            ("file-plus", "Programme seul", self.nouveau), ("folder-plus", "Projet à plusieurs fichiers…", lambda: self.nouveau_projet(False)), ("wifi", "Projet ESP32 avec envoi sans fil…", lambda: self.nouveau_projet(True))])); h.append(b)
        for ic, tip, fn in (("folder-open", "Ouvrir…", self.ouvrir), ("save", "Enregistrer (Ctrl+S)", self.enregistrer), ("book-open", "Exemples du Kode Dot", self.exemples)):
            h.append(bouton(None, ic, "fantome", tip=tip, rappel=fn))
        self.b_bib = bouton(None, "library", "fantome", tip="Bibliothèques Arduino", rappel=lambda: self.bibliotheques("")); h.append(self.b_bib)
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
        self.b_envoi = bouton("Envoyer", "upload", "pilule", rappel=lambda: self.lancer(True)); self.b_envoi.set_tooltip_text("Envoyer le programme à la carte"); h.append(self.b_envoi)
        gauche.append(h)
        self.note = boite(False, 10, "w-note"); self.note.set_visible(False); gauche.append(self.note)
        self.onglets = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=12, column_spacing=4, row_spacing=4, visible=False); gauche.append(self.onglets)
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
        # --- GUSTAVE : lit le programme, propose des changements visibles, vérifie, corrige, envoie
        self.apres = None; droite = boite(True, 6, "w-carte", margin_end=28, margin_top=22, margin_bottom=18); droite.set_size_request(380, -1); self.widget.append(droite)
        self.chat = ChatAtelier(self); droite.append(self.chat)
        self.charger(self.fichier); self.maj_ports(); self.cible_changee(garder=False)
        GLib.timeout_add_seconds(3, self.surveiller); self.chercher_wifi(); GLib.timeout_add_seconds(20, self.chercher_wifi)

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
        os.makedirs(os.path.dirname(REGLAGES), exist_ok=True); config.ecrire_json(REGLAGES, self.r)

    def montrer_note(self, txt, ic="info", action=None):
        self.note_dite = txt; vider(self.note); self.note.append(ico(ic, 16, "d")); self.note.append(label(txt, "petit", wrap=True, hexpand=True))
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
        self.maj_onglets()

    # --- projets à plusieurs fichiers
    def projet(self): return PC.projet(self.fichier, DOSSIER)

    def maj_onglets(self):
        if not hasattr(self, "onglets"): return
        p = self.projet(); vider(self.onglets); self.onglets.set_visible(bool(p))
        if not p: return
        for f in PC.fichiers(p)[:40]:
            b = Gtk.ToggleButton(label=os.path.basename(f), tooltip_text=os.path.relpath(f, p[0]), active=f == self.fichier); b.add_css_class("w-puce")
            b.connect("clicked", lambda b, f=f: b.set_active(True) if f == self.fichier else self.basculer(f)); self.onglets.append(b)
        self.onglets.append(bouton(None, "plus", "plat", taille=14, tip="Ajouter un fichier au projet", rappel=self.ajouter_fichier))

    def basculer(self, f):
        """Change d'onglet ; le fichier quitté est enregistré."""
        if f == self.fichier: return
        self.enregistrer(lambda: (self.charger(f), self.garder()))

    def question(self, titre, champs, valider, action="Créer"):
        """Petite fenêtre : [(étiquette, texte de départ, secret)] → valider([valeurs])."""
        d = Gtk.Window(transient_for=self.widget.get_root(), modal=True, title=titre, default_width=420); v = boite(True, 10, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24); d.set_child(v)
        v.append(label(titre, "page-titre")); E = []
        for nom, txt, secret in champs:
            e = Gtk.PasswordEntry(show_peek_icon=True) if secret else Gtk.Entry(); e.set_text(txt); e.update_property([Gtk.AccessibleProperty.LABEL], [nom]); v.append(label(nom, "petit", "attenue")); v.append(e); E.append(e)
        def ok(*_):
            if E[0].get_text().strip(): d.close(); valider([e.get_text().strip() for e in E])
        E[-1].connect("activate", ok); r = boite(False, 8, halign=Gtk.Align.END); r.append(bouton("Annuler", None, "fantome", rappel=d.close)); r.append(bouton(action, None, "pilule", rappel=ok)); v.append(r)
        k = Gtk.EventControllerKey(); k.connect("key-pressed", lambda _c, kv, *_: (d.close(), True)[1] if kv == Gdk.KEY_Escape else False); d.add_controller(k); d.present()

    def nouveau_projet(self, sans_fil):
        def go(V):
            if sans_fil and self.cible()[0] not in ("kodedot", "esp32"): self.dd_cible.set_selected([c[0] for c in CIBLES].index("esp32"))
            f = PC.creer(DOSSIER, V[0], self.cible()[4], sans_fil, V[1:3] if sans_fil else ("", ""))
            self.charger(f); self.garder(); self.l_etat.set_text("Projet créé dans Code XIII › %s" % os.path.basename(os.path.dirname(f)))
            if sans_fil: self.montrer_note("Envoyez-le une première fois par le câble USB. Ensuite la carte apparaît dans la liste, marquée Wi-Fi. Ses mots de passe sont dans reseau.h.", "wifi")
        self.question("Projet avec envoi sans fil" if sans_fil else "Nouveau projet", [("Nom du projet", "", False)] + ([("Nom du Wi-Fi", "", False), ("Mot de passe du Wi-Fi", "", True)] if sans_fil else []), go)

    def ajouter_fichier(self):
        p = self.projet(); py = p[1] == "python"
        def go(V):
            n = os.path.basename(V[0]); n += "" if "." in n else ".py" if py else ".h"; d = os.path.join(p[0], "src") if p[1] == "pio" else p[0]; f = os.path.join(d, n)
            if not os.path.exists(f): open(f, "w").write("" if py else "#pragma once\n" if n.endswith((".h", ".hpp")) else "")
            self.basculer(f)
        self.question("Ajouter un fichier", [("Nom (ex. %s)" % ("outils.py" if py else "ecran.h, ecran.cpp"), "", False)], go, "Ajouter")

    # --- exemples du Kode Dot, bibliothèques
    def fenetre_liste(self, titre, phrase, recherche=""):
        d = Gtk.Window(transient_for=self.widget.get_root(), modal=True, title=titre, default_width=620, default_height=560); v = boite(True, 10, margin_top=20, margin_bottom=16, margin_start=24, margin_end=24); d.set_child(v)
        v.append(label(titre, "page-titre")); v.append(label(phrase, "attenue", wrap=True)); d.champ = None
        if recherche: d.champ = Gtk.SearchEntry(placeholder_text=recherche); v.append(d.champ)
        d.etat = label("", "petit", "attenue", wrap=True); v.append(d.etat); d.liste = boite(True, 6); sc = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER); sc.set_child(d.liste); v.append(sc)
        k = Gtk.EventControllerKey(); k.connect("key-pressed", lambda _c, kv, *_: (d.close(), True)[1] if kv == Gdk.KEY_Escape else False); d.add_controller(k); d.present(); return d

    def exemples(self):
        d = self.fenetre_liste("Exemples du Kode Dot", "Les projets officiels de Kode. Celui que vous ouvrez est copié dans Code XIII : modifiez-le sans crainte."); d.etat.set_text("Lecture de la liste…")
        cache = os.path.expanduser("~/.cache/xiii/kodedot"); demo = ["AirMouse", "Camera", "PomoroTimer", "PongPlus"]
        def ouvre(n):
            d.liste.set_sensitive(False); d.etat.set_text("Téléchargement de %s…" % n)
            def fini(f):
                if isinstance(f, Exception): d.liste.set_sensitive(True); d.etat.set_text("Échec : %s." % f); return
                d.close(); self.dd_cible.set_selected([c[0] for c in CIBLES].index("platformio")); self.charger(f); self.garder()
            S.en_fond(PC.exemple, fini, cache, n, DOSSIER)
        def fini(L):
            if isinstance(L, Exception): d.etat.set_text("Liste indisponible : %s." % L); return
            d.etat.set_text("%d exemples" % len(L))
            for n in L:
                r = boite(False, 10, "reglage"); r.append(ico("folder-code", 18, "d")); r.append(label(n, "gras", hexpand=True, xalign=0)); r.append(bouton("Ouvrir", None, "fantome", rappel=lambda n=n: ouvre(n))); d.liste.append(r)
        S.en_fond(lambda: demo if S.DEMO else PC.exemples(cache), fini)

    def bibliotheques(self, q):
        cli = outil("arduino-cli")
        if not cli and not S.DEMO: self.montrer_note("Les bibliothèques passent par arduino-cli (téléchargé une fois, avec les cartes : environ 1 Go).", "download", ("Installer", lambda: self.installer("arduino-cli"))); return
        d = self.fenetre_liste("Bibliothèques Arduino", "Cherchez un capteur, un écran, un protocole, ou le fichier .h demandé par un programme. Sans recherche : celles déjà installées.", "ex. DHT, SSD1306, ArduinoJson, FastLED.h"); tour = [0]
        def rendu(L, posees):
            vider(d.liste); d.etat.set_text("%d bibliothèque%s" % (len(L), "s" if len(L) > 1 else "") if L else "Rien trouvé.")
            for x in L:
                r = boite(False, 10, "reglage"); c = boite(True, 0, hexpand=True); c.append(label(x["nom"], "gras", xalign=0)); r.append(c); la = x["nom"] in posees
                c.append(label(" · ".join(y for y in (x.get("version"), x.get("phrase")) if y), "petit", "attenue", wrap=True, xalign=0))
                def agir(n=x["nom"], la=la):
                    d.liste.set_sensitive(False); d.etat.set_text(("Suppression de %s…" if la else "Installation de %s…") % n)
                    S.en_fond(PC.retirer if la else PC.installer, lambda e, n=n: (d.liste.set_sensitive(True), d.etat.set_text("Échec : %s." % e) if isinstance(e, Exception) else go()), cli, n)
                r.append(bouton("Retirer" if la else "Installer", None if la else "download", "plat" if la else "fantome", rappel=agir)); d.liste.append(r)
        def go(*_):
            tour[0] += 1; t_ = tour[0]; q_ = d.champ.get_text().strip(); d.etat.set_text("Recherche…")
            def fond():
                if S.DEMO: return [{"nom": "DHT sensor library", "version": "1.4.6", "phrase": "Capteurs de température et d'humidité DHT11, DHT22"}, {"nom": "FastLED", "version": "3.7.0", "phrase": "Rubans de LED WS2812, APA102…"}], {"FastLED": ""}
                P = PC.installees(cli); return (PC.chercher(cli, q_) if q_ else [{"nom": n, "version": v} for n, v in sorted(P.items()) if n]), P
            S.en_fond(fond, lambda R: None if t_ != tour[0] else d.etat.set_text("Échec : %s." % R) if isinstance(R, Exception) else rendu(*R))
        d.champ.set_text(q); d.champ.connect("search-changed", go); go()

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
        if st & Gdk.ModifierType.CONTROL_MASK and kv in (Gdk.KEY_s, Gdk.KEY_S): self.enregistrer(); return True
        return False

    # --- cartes et outils
    def maj_ports(self):
        self.P = ports() + (self.wifi if self.cible()[0] in ("kodedot", "esp32") else []); noms = ["%s · %s" % (os.path.basename(p), d) for p, d, _c in self.P] or ["Aucune carte en USB"]
        self.dd_port.set_model(Gtk.StringList.new(noms)); self.dd_port.set_sensitive(bool(self.P))
        if self.P and self.P[0][2] and self.cible()[2] != "ssh" and not self.r.get("cible_choisie"):      # carte reconnue : cible proposée, pas imposée
            self._auto = True; self.dd_cible.set_selected([c[0] for c in CIBLES].index(self.P[0][2])); self._auto = False
        self.maj_etat()

    def surveiller(self):
        if self.widget.get_root() is None: return False
        if len(ports()) + (len(self.wifi) if self.cible()[0] in ("kodedot", "esp32") else 0) != len(getattr(self, "P", [])): self.maj_ports()
        return True

    def chercher_wifi(self):
        """Cartes ESP32 déjà programmées avec l'envoi sans fil : elles s'annoncent sur le réseau."""
        if self.widget.get_root() is None and getattr(self, "_vu_wifi", False): return False
        self._vu_wifi = True
        def fini(L):
            if not isinstance(L, list): return
            self.protegees = {a for a, _n, p in L if p}; W = [(a, "%s (Wi-Fi)" % n, "") for a, n, _p in L]
            if W != self.wifi: self.wifi = W; self.maj_ports()
        S.en_fond(PC.cartes_wifi, fini); return True

    def par_wifi(self):
        """Adresse de la carte Wi-Fi choisie, ou "" pour une carte en USB."""
        p = self.P[self.dd_port.get_selected()][0] if self.P else ""; return "" if p.startswith("/") else p

    def cible_changee(self, garder=True):
        c = self.cible(); self.e_hote.set_visible(c[2] == "ssh"); self.dd_port.set_visible(c[2] != "ssh")
        self.b_serie.set_visible(c[2] != "ssh"); self.b_bib.set_visible(c[2] == "arduino")
        if garder and not getattr(self, "_auto", False): self.r["cible_choisie"] = True; self.garder()
        if not self.fichier: self.charger("")
        elif GtkSource and not getattr(self, "_auto", False): self.charger(self.fichier)
        self.maj_ports() if hasattr(self, "P") and not getattr(self, "_auto", False) else self.maj_etat()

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
        src = self.fichier; pj = self.projet()
        if c[2] == "arduino":
            if pj and pj[1] == "arduino": d = pj[0]                  # le dossier entier : .ino, .h et .cpp se compilent ensemble
            else:
                nom = re.sub(r"\W", "_", os.path.splitext(os.path.basename(src))[0]) or "programme"
                d = os.path.expanduser("~/.cache/xiii/croquis/" + nom); os.makedirs(d, exist_ok=True)
                shutil.copy(src, os.path.join(d, nom + ".ino"))
            fq = c[3]
            if c[0] == "arduino":     # Arduino : la carte branchée donne son FQBN si arduino-cli la reconnaît
                try:
                    for p in json.loads(S.out([outil("arduino-cli"), "board", "list", "--format", "json"], 15) or "{}").get("detected_ports", []):
                        if p.get("port", {}).get("address") == port and p.get("matching_boards"): fq = p["matching_boards"][0]["fqbn"]
                except Exception: pass
            if envoi and self.par_wifi():
                sortie = os.path.expanduser("~/.cache/xiii/compilation/" + os.path.basename(d)); os.makedirs(sortie, exist_ok=True)
                return PC.envoi_sans_fil(outil("arduino-cli"), fq, d, port, "", sortie)
            return [outil("arduino-cli"), "compile", "--fqbn", fq] + (["--upload", "-p", port] if envoi else []) + [d]
        if c[2] == "pio":
            d = os.path.dirname(src)
            while d != "/" and not os.path.exists(os.path.join(d, "platformio.ini")): d = os.path.dirname(d)
            if d == "/": raise RuntimeError("Pas de platformio.ini au-dessus de ce fichier : ouvrez un fichier d'un projet PlatformIO (ex. les exemples Kode Dot).")
            return [outil("pio"), "run", "-d", d] + (["-t", "upload", "--upload-port", port] if envoi and port else ["-t", "upload"] if envoi else [])
        if c[2] == "mpy":
            tous = [f for f in PC.fichiers(pj) if f.endswith(".py")] if pj and pj[1] == "python" else []
            if not envoi: return ["python3", "-P", "-m", "py_compile"] + (tous or [src])
            if tous: return [outil("mpremote"), "connect", port, "fs", "cp"] + tous + [":", "+", "reset"]
            return [outil("mpremote"), "connect", port, "fs", "cp", src, ":main.py", "+", "reset"]
        u_h = sq(self.e_hote.get_text().strip().lstrip("-"))              # jamais lu comme une option ou une commande par le shell
        tous = [f for f in PC.fichiers(pj) if f.endswith(".py")] if pj and pj[1] == "python" else []
        if not envoi: return ["python3", "-P", "-m", "py_compile"] + (tous or [src])
        if tous:
            rep = "xiii-code/" + PC.propre(os.path.basename(pj[0]))
            return ["sh", "-c", "ssh -o ConnectTimeout=8 %s mkdir -p %s && scp -q %s %s:%s/ && ssh %s %s" % (u_h, rep, " ".join(map(sq, tous)), u_h, rep, u_h, sq("cd %s && python3 -u main.py" % rep))]
        dist = "xiii-code/" + os.path.basename(src)
        return ["sh", "-c", "ssh -o ConnectTimeout=8 %s mkdir -p xiii-code && scp -q %s %s:%s && ssh %s %s" % (u_h, sq(src), u_h, sq(dist), u_h, sq("python3 -u " + sq(dist)))]

    def lancer(self, envoi):
        if self.proc:
            try: os.killpg(self.proc.pid, signal.SIGTERM)        # tout le groupe : sh, ssh, arduino-cli et ses outils
            except OSError: pass
            return
        def go():
            env = dict(os.environ, PATH=LOCAL + ":" + os.environ.get("PATH", "")); w = self.par_wifi() if envoi and self.cible()[2] == "arduino" else ""
            if w:
                if w in getattr(self, "protegees", ()) and w not in self.mdp:
                    def garde(V): self.mdp[w] = V[0]; self.lancer(True)
                    self.question("Mot de passe de la carte", [("Celui de CARTE_MOT_DE_PASSE, dans reseau.h", "", True)], garde, "Envoyer"); return
                pj = self.projet(); T = [open(f, errors="replace").read() for f in (PC.fichiers(pj) if pj else [self.fichier])]
                if not PC.garde_le_sans_fil(T) and getattr(self, "_sans_ota", "") != self.fichier:
                    self._sans_ota = self.fichier; self.montrer_note("Ce programme n'écoute pas les envois sans fil (ArduinoOTA) : après cet envoi, il faudra reprendre le câble.", "triangle-alert", ("Envoyer quand même", lambda: self.lancer(True))); return
                self._sans_ota = ""
                if self.mdp.get(w): env["XIII_OTA"] = self.mdp[w]
            if self.b_serie.get_active(): self.b_serie.set_active(False)          # le port doit être libre pour l'envoi
            try: cmd = self.commande(envoi)
            except Exception as e: self.ecrire("\n✗ %s\n" % e); return
            if not cmd[0]: self.maj_etat(); return
            self.ecrire("\n$ %s\n" % " ".join(os.path.basename(x) if i == 0 else x for i, x in enumerate(cmd)))
            debut = self.console.get_buffer().get_char_count()
            try: self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, bufsize=1, start_new_session=True)
            except OSError as e: self.ecrire("✗ %s\n" % e); return
            (self.b_envoi if envoi else self.b_verif).get_child().get_last_child().set_text("Arrêter")
            def lire(p):
                for l in p.stdout: GLib.idle_add(self.ecrire, l)
                rc = p.wait(); GLib.idle_add(fin, rc)
            def fin(rc):
                self.proc = None; self.b_envoi.get_child().get_last_child().set_text("Envoyer"); self.b_verif.get_child().get_last_child().set_text("Vérifier")
                self.dernier_code = rc; suite, self.apres = self.apres, None
                self.ecrire("✓ Terminé\n" if rc == 0 else "Arrêté\n" if rc in (-15, 143) else "✗ Échec (code %d) : demandez à GUSTAVE de corriger\n" % rc)
                dit = self.texte(self.console)[debut:]
                if rc and w and "Authentication Failed" in dit: self.mdp.pop(w, None)          # redemandé au prochain envoi
                h_ = PC.bibliotheque_manquante(dit) if rc else ""
                if h_ and self.cible()[2] == "arduino": self.montrer_note("Il manque une bibliothèque : %s" % h_, "library", ("Chercher", lambda: self.bibliotheques(h_)))
                if suite: suite(rc)
            threading.Thread(target=lire, args=(self.proc,), daemon=True).start()
        self.enregistrer(go)

    # --- moniteur série
    def basculer_serie(self, b):
        if not b.get_active():
            if self.serie: self.serie["actif"] = False
            return
        if not self.P: b.set_active(False); self.ecrire("Aucune carte branchée.\n"); return
        if self.par_wifi(): b.set_active(False); self.ecrire("Le moniteur série passe par le câble USB.\n"); return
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

    # --- outils de GUSTAVE (appelés depuis son fil : tout ce qui touche l'écran passe par sur_ecran)
    def programme(self):
        c = self.cible(); return "Programme ouvert (%s, pour %s) :\n```\n%s\n```" % (os.path.basename(self.fichier) or "pas encore enregistré", c[1], self.texte(self.vue))

    def proposer(self, neuf):
        """Montre les différences, applique si l'utilisateur accepte (Ctrl+Z revient en arrière)."""
        ancien = sur_ecran(lambda: self.texte(self.vue)); neuf = neuf.rstrip() + "\n"
        if neuf == ancien: return "Le programme est déjà comme ça."
        if not self.chat.d.toujours and not self.chat.autoriser("Modifier le programme\n" + apercu(ancien, neuf), "Accepter"): return "L'utilisateur a refusé ce changement. Demande-lui ce qu'il préfère."
        def poser(): self.buf.begin_user_action(); self.buf.delete(self.buf.get_start_iter(), self.buf.get_end_iter()); self.buf.insert(self.buf.get_start_iter(), neuf); self.buf.end_user_action(); self.l_etat.set_text("Modifié par GUSTAVE : Ctrl+Z pour revenir en arrière")
        sur_ecran(poser); return "Programme modifié. Appelle maintenant verifier."

    def o_modifier(self, cherche, remplace):
        code = sur_ecran(lambda: self.texte(self.vue)); n = code.count(cherche)
        if n == 1: return self.proposer(code.replace(cherche, remplace))
        if n > 1: return "Erreur : ce passage existe %d fois. Donne-en un plus long, unique." % n
        m = list(re.finditer(r"\s+".join(re.escape(x) for x in cherche.split()), code)) if cherche.split() else []      # même passage, espaces différents
        if len(m) == 1: return self.proposer(code[:m[0].start()] + remplace.strip() + code[m[0].end():])
        return "Erreur : passage introuvable. Recopie-le exactement depuis le programme, ou utilise ecrire_programme."

    def o_lancer(self, envoi=False):
        ev = threading.Event(); R = {}
        def go():
            if self.proc: R["t"] = "Une commande tourne déjà."; ev.set(); return
            if not self.fichier:
                n = 1; ext = ".ino" if self.cible()[4] == "cpp" else ".py"
                while os.path.exists(os.path.join(DOSSIER, "programme-%d%s" % (n, ext))): n += 1
                self.fichier = os.path.join(DOSSIER, "programme-%d%s" % (n, ext)); self.l_fic.set_text(os.path.basename(self.fichier))
            debut = self.console.get_buffer().get_char_count()
            self.apres = lambda rc: (R.update(rc=rc, t=self.texte(self.console)[debut:]), ev.set())
            self.lancer(envoi)
            if not self.proc:                                        # rien n'a démarré : outil absent, aucune carte…
                self.apres = None; a_ = {"arduino": "arduino-cli", "pio": "PlatformIO", "mpy": "mpremote", "ssh": "ssh"}[self.cible()[2]]
                R["t"] = self.texte(self.console)[debut:].strip() or (self.note.get_visible() and self.note_dite) or "Impossible : %s n'est pas installé. L'utilisateur doit cliquer sur Installer, au-dessus du code." % a_; ev.set()
        GLib.idle_add(go)
        while not ev.wait(0.3):
            if self.chat.d.arret.is_set() and self.proc: GLib.idle_add(lambda: (self.lancer(envoi), False)[1]); ev.wait(5); break
        if "rc" not in R: return R.get("t", "Arrêté.")
        return ("Envoyé à la carte." if envoi else "Aucune erreur.") if R["rc"] == 0 else "Échec :\n" + R["t"][-3000:]

    def outils(self):
        P_ = C.P_
        return [("modifier_code", "Remplace un passage du programme ouvert. « cherche » : le passage exact, sur quelques lignes.", P_("cherche remplace", cherche="string", remplace="string"), False, self.o_modifier),
                ("ecrire_programme", "Écrit un programme entier à la place du programme ouvert.", P_("code", code="string"), False, self.proposer),
                ("verifier", "Compile ou vérifie le programme, sans l'envoyer.", P_(), False, self.o_lancer),
                ("envoyer_a_la_carte", "Envoie le programme à la carte branchée.", P_(), "chaque", lambda: self.o_lancer(True)),
                ("lire_console", "Dernières lignes de la console et du moniteur série.", P_(), False, lambda: sur_ecran(lambda: self.texte(self.console))[-3000:] or "(console vide)")]

    def fiche(self):
        """La carte et le langage, en deux phrases, pour un petit modèle."""
        c = self.cible(); return "Carte : %s. Langage : %s. %s" % (c[1], {"cpp": "Arduino (C++), avec setup() et loop()", "python": "MicroPython" if c[2] == "mpy" else "Python 3"}[c[4]], PLUS.get(c[0], ""))

    def consignes(self):
        c = self.cible(); return CONSIGNE.format(cible=c[1], langage={"cpp": "Arduino (C++)", "python": "MicroPython" if c[2] == "mpy" else "Python 3"}[c[4]], plus=PLUS.get(c[0], ""))


class ChatAtelier(agent.Chat):
    """La conversation de GUSTAVE, avec les outils de l'atelier à la place de ceux de l'ordinateur."""
    USAGE = "code"
    ACCUEIL = "Dites ce que le programme doit faire. Chaque changement s'affiche avant d'être appliqué."
    IDEES = ("Vérifie ce programme et corrige les erreurs", "Explique ce programme simplement", "Ajoute une LED qui clignote chaque seconde")

    def __init__(self, atelier):
        self.atelier = atelier
        super().__init__("gustave", "GUSTAVE", G.API, "gustave", G.pret, G.message_etat, outils=atelier.outils(), consignes=atelier.consignes, resume=lambda n, a: RESUMES.get(n, n))
        self.d.fiche_code = atelier.fiche
        if C.choix("code") == "local" and G.pret() and not self.d.guides[1].convient(): threading.Thread(target=G.chauffer, args=(atelier.consignes(), self.d.outils), daemon=True).start()

    def contexte(self): return self.atelier.programme()


RESUMES = {"modifier_code": "Modifier le programme", "ecrire_programme": "Écrire le programme", "verifier": "Vérifier le programme", "envoyer_a_la_carte": "Envoyer le programme à la carte", "lire_console": "Lire la console"}


def sur_ecran(fn):
    """Exécute fn dans la boucle de l'interface et rend son résultat (à appeler depuis un autre fil)."""
    ev = threading.Event(); R = []
    def run():
        try: R.append(fn())
        except Exception as e: R.append(e)
        ev.set(); return False
    GLib.idle_add(run); ev.wait()
    if isinstance(R[0], Exception): raise R[0]
    return R[0]


def apercu(ancien, neuf, maxi=60):
    """Différences lisibles : « - » retiré, « + » ajouté, deux lignes de contexte."""
    L = [l[0] + " " + l[1:] if l[0] in "+-" else "…" if l.startswith("@@") else "  " + l[1:] for l in list(difflib.unified_diff(ancien.splitlines(), neuf.splitlines(), lineterm="", n=2))[2:]]
    if L and L[0] == "…": L = L[1:]
    return "\n".join(L[:maxi] + (["… et %d lignes de plus" % (len(L) - maxi)] if len(L) > maxi else []))


def sq(s):
    import shlex
    return shlex.quote(s)


def theme_clair(shell):
    from . import theme
    try: return theme.palette(shell.cfg)["clair"]
    except Exception: return True
