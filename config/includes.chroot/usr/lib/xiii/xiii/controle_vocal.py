# OS XIII — Contrôle vocal (façon Accès vocal de Windows / Contrôle vocal de macOS) : le micro reste à l'écoute et on
# pilote tout le PC à la voix, hors ligne (Vosk, modèle français déjà dans OS XIII) :
#   « clique sur Enregistrer » (le texte est trouvé à l'écran par reconnaissance de caractères), « double-clic sur… »,
#   « clic droit sur… », « clique », « défile vers le bas / le haut », « tape bonjour à tous », « appuie sur entrée »,
#   « copier », « coller », « annuler », « tout sélectionner », « ferme / réduis / agrandis la fenêtre »,
#   « fenêtre suivante », « bureau suivant », « menu démarrer », « ouvre Fichiers », « mode production »…,
#   « arrête l'écoute ». Une pastille en haut de l'écran montre ce qui a été compris.
#   xiii-controle-vocal                  activer / couper (Super + Alt + V)
#   xiii-controle-vocal --phrase "…"     exécute une phrase (vérifications)
# Application développée par Matthieu Lamotte.
import os, sys, re, json, time, subprocess, threading, difflib
from . import systeme as S
from .voix import plat

TOUCHES = {"entree": "Return", "echap": "Escape", "echappe": "Escape", "tabulation": "Tab", "tab": "Tab", "espace": "space", "retour": "BackSpace",
           "effacer": "BackSpace", "supprimer": "Delete", "suppr": "Delete", "haut": "Up", "bas": "Down", "gauche": "Left", "droite": "Right",
           "debut": "Home", "fin": "End", "page suivante": "Page_Down", "page precedente": "Page_Up"}
RACCOURCIS = {"copier": ("ctrl", "c"), "copie": ("ctrl", "c"), "coller": ("ctrl", "v"), "colle": ("ctrl", "v"), "couper": ("ctrl", "x"),
              "annuler": ("ctrl", "z"), "annule": ("ctrl", "z"), "retablir": ("ctrl", "y"), "tout selectionner": ("ctrl", "a"),
              "enregistrer": ("ctrl", "s"), "enregistre": ("ctrl", "s"), "nouvel onglet": ("ctrl", "t"), "ferme l'onglet": ("ctrl", "w"),
              "ferme l onglet": ("ctrl", "w"), "rechercher dans la page": ("ctrl", "f"), "imprimer": ("ctrl", "p")}


# ------------------------------------------------------------------ actions élémentaires
def touche(k, *mods):
    cmd = ["wtype"]
    for m in mods: cmd += ["-M", m]
    cmd += ["-k", k]
    for m in reversed(mods): cmd += ["-m", m]
    subprocess.run(cmd, capture_output=True, timeout=5)


def pointeur_vers(x, y):
    """Position absolue avec des déplacements relatifs (pointeur virtuel) : coin en haut à gauche, puis la cible."""
    subprocess.run(["wlrctl", "pointer", "move", "-20000", "-20000"], capture_output=True, timeout=5)
    subprocess.run(["wlrctl", "pointer", "move", str(int(x)), str(int(y))], capture_output=True, timeout=5)


def cliquer(bouton="left", double=False):
    subprocess.run(["wlrctl", "pointer", "click", bouton], capture_output=True, timeout=5)
    if double: time.sleep(.08); subprocess.run(["wlrctl", "pointer", "click", bouton], capture_output=True, timeout=5)


def mots_ecran():
    """[(texte, x, y, l, h)] des mots lus à l'écran (tesseract, positions en pixels de la disposition des écrans)."""
    f = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-vocal.png")          # l'écran : lisible par ce compte seulement
    subprocess.run(["grim", "-l", "0", f], capture_output=True, timeout=10)
    L = "fra+eng" if "fra" in (S.out(["tesseract", "--list-langs"]) or "") else "eng"
    tsv = subprocess.run(["tesseract", f, "-", "-l", L, "--psm", "11", "tsv"], capture_output=True, text=True, timeout=30).stdout
    R = []
    for ligne in tsv.splitlines()[1:]:
        c = ligne.split("\t")
        if len(c) >= 12 and c[11].strip() and c[10] not in ("-1",) and float(c[10] or 0) > 40:
            R.append((c[11].strip(), int(c[6]), int(c[7]), int(c[8]), int(c[9])))
    try: os.remove(f)
    except OSError: pass
    return R


def trouver(cible, mots):
    """Meilleure correspondance d'un ou plusieurs mots (« bouton enregistrer » → « Enregistrer ») ; → (x, y) du centre ou None."""
    c = plat(cible).strip(" .")
    if not c or not mots: return None
    n = len(c.split()); meilleur, pos = 0, None
    pm = [(plat(t).strip(".:,;!?()[]«»\"'"), x, y, l, h) for t, x, y, l, h in mots]
    for i in range(len(pm)):
        for k in range(1, min(n + 1, 4) + 1):
            grp = pm[i:i + k]
            if len(grp) < k: break
            if k > 1 and any(abs(g[2] - grp[0][2]) > grp[0][4] for g in grp): break      # même ligne seulement
            txt = " ".join(g[0] for g in grp)
            r = difflib.SequenceMatcher(None, c, txt).ratio()
            if r > meilleur:
                x0 = grp[0][1]; x1 = grp[-1][1] + grp[-1][3]; y0 = min(g[2] for g in grp); y1 = max(g[2] + g[4] for g in grp)
                meilleur, pos = r, ((x0 + x1) // 2, (y0 + y1) // 2)
    return pos if meilleur >= 0.72 else None


# ------------------------------------------------------------------ compréhension
def interpreter(phrase, mots_ecran_fn=mots_ecran):
    """phrase → (description, fonction à exécuter) ; None si ce n'est pas une commande de contrôle (→ commandes vocales)."""
    t = plat(phrase).strip()
    if not t: return None
    if re.fullmatch(r"(arrete|stop|coupe|termine)( l.?ecoute| le controle vocal)?|arrete d.?ecouter", t):
        return ("Contrôle vocal coupé", "stop")
    m = re.match(r"^(double[ -]?clic|double[ -]?clique|clic droit|clique droit|clique|clic|appuie|touche|selectionne)\s+(?:sur|dans)\s+(?:le |la |les |l'|l )?(?:bouton |menu |lien |onglet )?(.+)$", t)
    if m:
        genre, cible = m.group(1), m.group(2)
        double = genre.startswith("double"); droit = "droit" in genre
        def f(cible=cible, double=double, droit=droit):
            pos = trouver(cible, mots_ecran_fn())
            if not pos: return "« %s » introuvable à l'écran" % cible
            pointeur_vers(*pos); time.sleep(.05); cliquer("right" if droit else "left", double)
            return None
        return ("%s sur « %s »" % ("Double-clic" if double else ("Clic droit" if droit else "Clic"), cible), f)
    if t in ("clique", "clic", "clique ici"): return ("Clic", lambda: cliquer())
    if t in ("double clic", "double clique", "double-clic"): return ("Double-clic", lambda: cliquer(double=True))
    if t in ("clic droit", "clique droit"): return ("Clic droit", lambda: cliquer("right"))
    m = re.match(r"^(?:defile|descends|monte|fais defiler)(?: vers)?(?: le| la)? ?(bas|haut)?(?: (\d+) fois)?$", t)
    if m and (m.group(1) or t.startswith(("descends", "monte"))):
        bas = (m.group(1) or ("bas" if t.startswith("descends") else "haut")) == "bas"; n = int(m.group(2) or 1)
        return ("Défilement vers le %s" % ("bas" if bas else "haut"), lambda: [touche("Page_Down" if bas else "Page_Up") for _ in range(n)])
    m = re.match(r"^(?:tape|ecris|ecrit|saisis)\s+(.+)$", phrase.strip(), re.I)
    if m:
        txt = m.group(1)
        try:
            from .acces import ponctuer; txt = ponctuer(txt)
        except Exception: pass
        return ("Saisie : « %s »" % txt, lambda: subprocess.run(["wtype", "--", txt], capture_output=True, timeout=20))
    m = re.match(r"^(?:appuie sur|touche|presse)\s+(?:la touche |la |le |l )?(.+)$", t)
    if m and m.group(1) in TOUCHES: k = TOUCHES[m.group(1)]; return ("Touche %s" % m.group(1), lambda: touche(k))
    if t in TOUCHES and t not in ("haut", "bas", "gauche", "droite", "fin", "debut"): return ("Touche %s" % t, lambda: touche(TOUCHES[t]))
    if t in RACCOURCIS: mod, k = RACCOURCIS[t]; return (t.capitalize(), lambda: touche(k, mod))
    if re.fullmatch(r"ferme (la |cette )?fenetre", t): return ("Fermer la fenêtre", lambda: touche("F4", "alt"))
    if re.fullmatch(r"(reduis|reduire|cache) (la |cette )?fenetre", t): return ("Réduire la fenêtre", lambda: subprocess.run(["wlrctl", "toplevel", "minimize", "state:active"], capture_output=True))
    if re.fullmatch(r"(agrandis|agrandir|maximise) (la |cette )?fenetre", t): return ("Agrandir la fenêtre", lambda: subprocess.run(["wlrctl", "toplevel", "maximize", "state:active"], capture_output=True))
    if re.fullmatch(r"(plein ecran)", t): return ("Plein écran", lambda: subprocess.run(["wlrctl", "toplevel", "fullscreen", "state:active"], capture_output=True))
    if re.fullmatch(r"fenetre suivante|change de fenetre|autre fenetre", t): return ("Fenêtre suivante", lambda: touche("Tab", "alt"))
    if re.fullmatch(r"bureau suivant", t): return ("Bureau suivant", lambda: touche("Right", "ctrl", "logo"))
    if re.fullmatch(r"bureau precedent", t): return ("Bureau précédent", lambda: touche("Left", "ctrl", "logo"))
    if re.fullmatch(r"(montre|affiche) le bureau", t): return ("Afficher le bureau", lambda: S.detacher(["xiii-ctl", "bureau"]))
    if re.fullmatch(r"(ouvre )?(le )?menu demarrer|demarrer", t): return ("Menu Démarrer", lambda: S.detacher(["xiii-ctl", "demarrer"]))
    if re.fullmatch(r"(ouvre )?(le )?centre de controle", t): return ("Centre de contrôle", lambda: S.detacher(["xiii-ctl", "centre"]))
    if re.fullmatch(r"capture( d.?ecran)?", t): return ("Capture d'écran", lambda: S.detacher(["xiii-capture", "ecran"]))
    m = re.match(r"^(?:monte|augmente) le son$|^(?:baisse|diminue) le son$|^coupe le son$", t)
    if m:
        if t.startswith(("monte", "augmente")): return ("Son plus fort", lambda: S.detacher(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "10%+"]))
        if t.startswith(("baisse", "diminue")): return ("Son moins fort", lambda: S.detacher(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "10%-"]))
        return ("Son coupé", lambda: S.detacher(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"]))
    return None


# ------------------------------------------------------------------ écoute continue + pastille
FICHIER_PID = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-controle-vocal.pid")


def executer_phrase(phrase, pastille=lambda t: None):
    r = interpreter(phrase)
    if r:
        desc, f = r
        if f == "stop": return "stop"
        pastille("✓ " + desc)
        try:
            msg = f()
            if isinstance(msg, str): pastille("✗ " + msg)
        except Exception as e: pastille("✗ %s" % e)
        return desc
    from . import voix                    # le reste : commandes vocales d'OS XIII (« ouvre CONDUCO », « mode production »…)
    a, arg, rep = voix.comprendre(phrase)
    if a:
        pastille("✓ " + phrase)
        try: voix.executer(a, arg, rep)
        except Exception as e: pastille("✗ %s" % e)
        return phrase
    pastille("? « %s »" % phrase)
    return None


def main():
    if "--phrase" in sys.argv:
        print(executer_phrase(sys.argv[sys.argv.index("--phrase") + 1], print)); return
    try:                                   # second appel : on coupe
        pid = int(open(FICHIER_PID).read())
        os.kill(pid, 15); os.remove(FICHIER_PID)
        S.detacher(["notify-send", "-a", "Contrôle vocal", "-t", "2000", "Contrôle vocal coupé"]); return
    except (OSError, ValueError): pass
    open(FICHIER_PID, "w").write(str(os.getpid()))
    import gi
    gi.require_version("Gtk", "4.0"); gi.require_version("Gtk4LayerShell", "1.0")
    from gi.repository import Gtk, GLib, Gtk4LayerShell as LS
    from .ui import label, boite
    from .appli import preparer
    app = Gtk.Application(application_id="fr.xiii.controlevocal")
    def activer(app):
        preparer(".pastille-vocale { background: alpha(@window_bg_color,.94); border-radius: 999px; padding: 6px 16px; border: 1px solid alpha(#f0b378,.6); }"
                 " .pastille-vocale label { font-weight: 600; }")
        w = Gtk.Window(application=app); LS.init_for_window(w); LS.set_namespace(w, "xiii-vocal"); LS.set_layer(w, LS.Layer.OVERLAY)
        LS.set_anchor(w, LS.Edge.TOP, True); LS.set_margin(w, LS.Edge.TOP, 40); LS.set_keyboard_mode(w, LS.KeyboardMode.NONE)
        b = boite(False, 8, "pastille-vocale"); l = label("🎙 À l'écoute — dites « arrête l'écoute » pour couper"); b.append(l); w.set_child(b); w.present()
        def montrer(t): GLib.idle_add(lambda: (l.set_text("🎙 " + t), False)[1])
        def fil():
            from .synthese import modele, telecharger_modele
            from vosk import Model, KaldiRecognizer, SetLogLevel
            SetLogLevel(-1)
            m = modele() or telecharger_modele()
            if not m: montrer("modèle vocal introuvable"); return
            rec = KaldiRecognizer(Model(m), 16000)
            p = subprocess.Popen(["ffmpeg", "-loglevel", "quiet", "-f", "pulse", "-i", "default", "-ar", "16000", "-ac", "1", "-f", "s16le", "-"], stdout=subprocess.PIPE)
            while True:
                d = p.stdout.read(4000)
                if not d: break
                if rec.AcceptWaveform(d):
                    t = json.loads(rec.Result()).get("text", "").strip()
                    if t and executer_phrase(t, montrer) == "stop": break
                else:
                    part = json.loads(rec.PartialResult()).get("partial", "")
                    if part: montrer("… " + part)
            p.terminate()
            try: os.remove(FICHIER_PID)
            except OSError: pass
            GLib.idle_add(app.quit)
        threading.Thread(target=fil, daemon=True).start()
    app.connect("activate", activer)
    app.run([])
