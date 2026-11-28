# OS XIII — Automatisations XIII (comme Raccourcis de macOS / Power Automate de Windows) : « quand… alors… ».
# Déclencheurs : un fichier arrive dans un dossier, une heure (certains jours), une clé USB ou un disque branché,
# l'ouverture de session, ou un raccourci (Exécuter maintenant / xiii-ctl auto-N).
# Actions enchaînées : convertir (Convertisseur XIII), redimensionner, renommer avec la date, ranger par mois, déplacer, copier,
# notification, ouvrir une appli, lancer une commande, profil de travail, sauvegarde.
# Les règles sont dans les réglages (« automatisations ») ; la barre les surveille. Paramètres › Système › Automatisations.
# Application développée par Matthieu Lamotte.
import os, re, time, json, shutil, datetime, subprocess

DECLENCHEURS = [("dossier", "Un fichier arrive dans un dossier", "folder-input"), ("heure", "À une heure précise", "alarm-clock"),
                ("usb", "Une clé USB ou un disque est branché", "usb"), ("session", "À l'ouverture de session", "log-in"),
                ("manuel", "Seulement quand je la lance", "play")]
ACTIONS = [("convertir", "Convertir en…", "repeat"), ("redimensionner", "Redimensionner les images", "image-down"), ("renommer", "Renommer (date, numéro…)", "text-cursor-input"),
           ("ranger", "Ranger dans un sous-dossier par mois", "folder-tree"), ("deplacer", "Déplacer vers…", "folder-output"), ("copier", "Copier vers…", "copy"),
           ("notifier", "Afficher une notification", "bell"), ("ouvrir", "Ouvrir une appli ou un fichier", "app-window"), ("commande", "Lancer une commande", "square-terminal"),
           ("profil", "Passer en profil de travail", "clapperboard"), ("sauvegarde", "Lancer la sauvegarde", "hard-drive-upload")]
NOMS_D = {k: n for k, n, _ in DECLENCHEURS}
NOMS_A = {k: n for k, n, _ in ACTIONS}
FICHIER_SEUL = {"convertir", "redimensionner", "renommer", "ranger", "deplacer", "copier"}

MODELES = [
    {"nom": "Captures d'écran en JPEG, rangées par mois", "quand": {"type": "dossier", "chemin": "~/Images/Captures", "motif": "*.png"},
     "faire": [{"type": "convertir", "format": "jpg", "supprimer": True}, {"type": "ranger"}]},
    {"nom": "Vidéos déposées dans « À convertir » → MP4 léger", "quand": {"type": "dossier", "chemin": "~/Vidéos/À convertir", "motif": "*"},
     "faire": [{"type": "convertir", "format": "mp4-leger"}, {"type": "notifier", "texte": "Vidéo prête : {nom}"}]},
    {"nom": "Photos téléchargées → Images, renommées avec la date", "quand": {"type": "dossier", "chemin": "~/Téléchargements", "motif": "*.jpg;*.jpeg;*.png;*.heic;*.webp"},
     "faire": [{"type": "renommer", "modele": "{date} {nom}"}, {"type": "deplacer", "vers": "~/Images"}]},
    {"nom": "Sauvegarde chaque soir à 19 h", "quand": {"type": "heure", "heure": "19:00", "jours": [0, 1, 2, 3, 4]}, "faire": [{"type": "sauvegarde"}]},
    {"nom": "Carte mémoire branchée → profil Tournage", "quand": {"type": "usb"}, "faire": [{"type": "profil", "profil": "tournage"}, {"type": "notifier", "texte": "Carte branchée : {nom}"}]},
]


def chemin(p): return os.path.expanduser(p or "")


def correspond(f, motif):
    import fnmatch
    n = os.path.basename(f)
    if n.startswith(".") or n.endswith((".part", ".crdownload", ".tmp", ".kate-swp")): return False
    return any(fnmatch.fnmatch(n.lower(), m.strip().lower()) for m in (motif or "*").split(";") if m.strip())


def remplacer(t, f=None):
    n = datetime.datetime.now()
    r = {"{date}": n.strftime("%Y-%m-%d"), "{heure}": n.strftime("%H-%M"), "{mois}": n.strftime("%Y-%m"),
         "{nom}": os.path.splitext(os.path.basename(f))[0] if f else "", "{ext}": os.path.splitext(f)[1].lstrip(".") if f else "", "{fichier}": f or ""}
    for k, v in r.items(): t = t.replace(k, v)
    return t


def libre(d):
    if not os.path.exists(d): return d
    b, e = os.path.splitext(d); k = 2
    while os.path.exists("%s (%d)%s" % (b, k, e)): k += 1
    return "%s (%d)%s" % (b, k, e)


def action(a, f, journal):
    """Exécute une action ; renvoie le fichier courant (qui peut avoir changé : conversion, déplacement…)."""
    t = a["type"]
    if t in FICHIER_SEUL and not (f and os.path.exists(f)): return f
    if t == "convertir":
        from . import convertir as CV
        if a.get("format") not in CV.formats_pour([f]): journal.append("%s : pas convertible en %s" % (os.path.basename(f), a.get("format"))); return f
        d = CV.convertir(f, a["format"])[0]
        if a.get("supprimer"):
            from gi.repository import Gio
            try: Gio.File.new_for_path(f).trash(None)
            except Exception: pass
        return d
    if t == "redimensionner":
        from . import outils
        faits, _e = outils.redimensionner([f], int(a.get("largeur", 1920)))
        return faits[0] if faits else f
    if t == "renommer":
        d = libre(os.path.join(os.path.dirname(f), remplacer(a.get("modele", "{date} {nom}"), f) + os.path.splitext(f)[1])); os.rename(f, d); return d
    if t == "ranger":
        dd = os.path.join(os.path.dirname(f), datetime.datetime.fromtimestamp(os.path.getmtime(f)).strftime("%Y-%m")); os.makedirs(dd, exist_ok=True)
        d = libre(os.path.join(dd, os.path.basename(f))); shutil.move(f, d); return d
    if t in ("deplacer", "copier"):
        dd = chemin(remplacer(a.get("vers", "~"), f)); os.makedirs(dd, exist_ok=True); d = libre(os.path.join(dd, os.path.basename(f)))
        (shutil.move if t == "deplacer" else (shutil.copytree if os.path.isdir(f) else shutil.copy2))(f, d)
        return d if t == "deplacer" else f
    if t == "notifier":
        subprocess.Popen(["notify-send", "-a", "Automatisations", "-i", "bot" if os.path.exists("/usr/share/xiii/lucide/bot.svg") else "emblem-system",
                          a.get("titre") or "Automatisation", remplacer(a.get("texte", "{nom}"), f)], stderr=subprocess.DEVNULL)
    elif t == "ouvrir":
        x = chemin(remplacer(a.get("cible", ""), f))
        subprocess.Popen(["gtk-launch", x] if "/" not in x else ["xdg-open", x], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif t == "commande":
        subprocess.Popen(["sh", "-c", a.get("cmd", ""), "xiii-auto", f or ""], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif t == "profil":
        from . import config
        config.modifier(profil=a.get("profil", "normal"), mode_tournage=a.get("profil") == "tournage")
    elif t == "sauvegarde":
        subprocess.Popen(["xiii-sauvegarde", "--auto"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return f


def executer(regle, f=None):
    """Enchaîne les actions d'une règle ; renvoie (fichier final, journal)."""
    journal = []
    for a in regle.get("faire", []):
        try: f = action(a, f, journal)
        except Exception as e: journal.append("%s : %s" % (NOMS_A.get(a.get("type"), a.get("type")), e)); break
    noter(regle, f, journal)
    return f, journal


JOURNAL = os.path.expanduser("~/.local/share/xiii/automatisations.log")


def noter(regle, f, journal):
    try:
        os.makedirs(os.path.dirname(JOURNAL), exist_ok=True)
        with open(JOURNAL, "a") as j:
            j.write("%s  %s  %s%s\n" % (datetime.datetime.now().strftime("%d/%m %H:%M"), regle.get("nom", "?"), os.path.basename(f) if f else "", ("  ⚠ " + " ; ".join(journal)) if journal else ""))
    except Exception: pass


def resume(r):
    q = r.get("quand", {}); t = q.get("type")
    s = {"dossier": "Fichier dans %s" % q.get("chemin", "?"), "heure": "À %s" % q.get("heure", "?"), "usb": "Clé ou disque branché", "session": "Ouverture de session",
         "manuel": "Lancée à la main"}.get(t, "?")
    return s + " → " + ", ".join(NOMS_A.get(a["type"], a["type"]).rstrip("…").lower() + ((" " + a["format"].upper()) if a.get("format") else "") for a in r.get("faire", []))


class Moteur:
    """Surveillance par la barre : dossiers (Gio), heures (chaque minute), clés USB (Gio.VolumeMonitor), ouverture de session."""
    def __init__(self, shell):
        from gi.repository import Gio, GLib
        self.shell = shell; self.Gio, self.GLib = Gio, GLib; self.mons = []; self.vus = {}; self.att = {}
        self.vm = Gio.VolumeMonitor.get(); self.vm.connect("mount-added", self.monte)
        self.configurer(); GLib.timeout_add_seconds(20, lambda: (self.session(), False)[1])

    def regles(self): return [r for r in (self.shell.cfg.get("automatisations") or []) if r.get("on", True)]

    def configurer(self):
        for m in self.mons: m.cancel()
        self.mons = []
        for r in self.regles():
            q = r.get("quand", {})
            if q.get("type") != "dossier": continue
            d = chemin(q.get("chemin")); os.makedirs(d, exist_ok=True)
            m = self.Gio.File.new_for_path(d).monitor_directory(self.Gio.FileMonitorFlags.WATCH_MOVES, None)
            m.connect("changed", lambda _m, f, _o, ev, r=r: self.evt(r, f, ev)); self.mons.append(m)

    def evt(self, r, f, ev):
        E = self.Gio.FileMonitorEvent
        if ev not in (E.CREATED, E.CHANGES_DONE_HINT, E.MOVED_IN, E.RENAMED): return
        p = f.get_path() if f else None
        if not p or not correspond(p, r["quand"].get("motif")) or os.path.isdir(p): return
        cle = (r.get("id"), p)
        if cle in self.att: return
        t0 = os.path.getsize(p) if os.path.exists(p) else -1
        self.att[cle] = self.GLib.timeout_add(2500, lambda: self.stable(r, p, cle, t0))

    def stable(self, r, p, cle, taille):
        """Fichier encore en cours de copie / téléchargement : on attend que sa taille ne bouge plus."""
        if not os.path.exists(p): self.att.pop(cle, None); return False
        t = os.path.getsize(p)
        if t != taille:
            self.att[cle] = self.GLib.timeout_add(2500, lambda: self.stable(r, p, cle, t)); return False
        self.att.pop(cle, None)
        if time.time() - self.vus.get(cle, 0) < 30: return False
        self.vus[cle] = time.time()
        self.lancer(r, p); return False

    def lancer(self, r, f=None):
        import threading
        threading.Thread(target=lambda: executer(r, f), daemon=True).start()

    def minute(self, n):
        for r in self.regles():
            q = r.get("quand", {})
            if q.get("type") == "heure" and q.get("heure") == n.strftime("%H:%M") and (not q.get("jours") or n.weekday() in q["jours"]): self.lancer(r)

    def monte(self, _vm, m):
        racine = m.get_root().get_path() if m.get_root() else None
        for r in self.regles():
            if r.get("quand", {}).get("type") == "usb": self.lancer(r, racine)

    def session(self):
        for r in self.regles():
            if r.get("quand", {}).get("type") == "session": self.lancer(r)
