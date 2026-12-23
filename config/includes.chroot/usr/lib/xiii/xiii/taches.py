# OS XIII — Gestionnaire des tâches (Ctrl + Maj + Échap) : applications ouvertes et ce qui tourne derrière (processeur, mémoire,
# fin de tâche), performances en graphes (processeur, mémoire, carte graphique, disque, réseau), températures,
# « Fermer ce qui bloque » (programmes bloqués à 100 %, ou qui dévorent la mémoire), applications au démarrage, processus en détail.
# Application développée par Matthieu Lamotte.
import os, re, sys, time, signal, glob, configparser
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Gio
from . import appli, systeme as S
from .ui import *

HZ = os.sysconf("SC_CLK_TCK"); PAGE = os.sysconf("SC_PAGE_SIZE"); NCPU = os.cpu_count() or 1
MOI = os.getuid()

_NOMS = {}                                  # (pid, démarrage) → (nom, module XIII, exécutable) : lu une fois par programme

def _nom(d, brut, debut):
    k = (d, debut)
    if k not in _NOMS:
        try: a = [x.decode(errors="replace") for x in open("/proc/%s/cmdline" % d, "rb").read().split(b"\0") if x]
        except OSError: a = []
        exe = os.path.basename(a[0].split(" ")[0]) if a else ""; module = ""; nom = exe[:40] or brut
        if exe.startswith(("python", "sh", "bash")):
            m = re.search(r"xiii\.(\w+)", " ".join(a[1:])); module = m.group(1) if m else ""
            suite = next((x for x in a[1:] if not x.startswith("-") and "/" in x), "")
            nom = ("XIII · " + module) if module else os.path.basename(suite) or brut; exe = os.path.basename(suite) or exe
        if len(_NOMS) > 4000: _NOMS.clear()
        _NOMS[k] = (nom, module, exe)
    return _NOMS[k]

def processus():
    L = []
    for d in os.listdir("/proc"):
        if not d.isdigit(): continue
        try:
            st = open("/proc/%s/stat" % d).read(); f = st[st.rfind(")") + 2:].split()
            m = open("/proc/%s/statm" % d).read().split()
            nom, module, exe = _nom(d, st[st.find("(") + 1:st.rfind(")")], f[19])
            # mémoire propre au programme : la part partagée (GTK, bibliothèques) serait comptée une fois par programme
            L.append({"pid": int(d), "ppid": int(f[1]), "nom": nom, "module": module, "exe": exe, "temps": int(f[11]) + int(f[12]), "etat": f[0],
                      "rss": (int(m[1]) - int(m[2])) * PAGE, "uid": os.stat("/proc/" + d).st_uid})
        except (OSError, ValueError, IndexError):
            pass
    return L

# --- applications : un programme et tous ses processus, sous le nom et l'icône de son lanceur
SESSION = {"labwc", "systemd", "xgreeters", "lightdm", "init", "login", "dbus-run-session", "xvfb-run", "Xvfb"}
FOND = {"shell": ("Bureau OS XIII", "layout-dashboard"), "gustave": ("GUSTAVE", "sparkles"), "labwc": ("Fenêtres (labwc)", "app-window"), "Xwayland": ("Fenêtres des anciennes applis (Xwayland)", "app-window"),
        "pipewire": ("Son (PipeWire)", "volume-2"), "pipewire-pulse": ("Son (PipeWire)", "volume-2"), "wireplumber": ("Son (PipeWire)", "volume-2"), "swaybg": ("Fond d'écran", "image"), "mpvpaper": ("Fond d'écran", "image")}
VITAL = {"shell", "labwc"}                 # les fermer couperait la session

def lanceurs():
    """{exécutable ou module XIII: (nom, icône)} d'après les raccourcis installés."""
    R = {}
    for a in Gio.AppInfo.get_all():
        cmd = (a.get_commandline() or "").split(); mots = [x for x in cmd if x not in ("env", "sh", "-c", "exec", "pkexec", "sudo") and "=" not in x and not x.startswith("-")]
        if not mots: continue
        k = os.path.basename(mots[0].strip("\"'"))
        if k == "flatpak": k = next((x for x in cmd if x.count(".") >= 2 and "/" not in x), k)
        if a.should_show() or k not in R: R.setdefault(k, (a.get_display_name(), a.get_icon()))
        if k.startswith("xiii-"):
            try: m = re.search(r"from xiii\.(\w+) import", open("/usr/local/bin/" + k).read(2000))
            except OSError: m = None
            if m: R.setdefault("xiii." + m.group(1), (a.get_display_name(), a.get_icon()))
    return R

def groupes(P, noms):
    """Regroupe les processus de l'utilisateur : [{cle, nom, icone, appli, vital, pids, cpu, rss}]."""
    par = {p["pid"]: p for p in P}; G = {}
    def connu(p):
        return noms.get("xiii." + p["module"]) if p["module"] and p["module"] not in FOND else noms.get(p["exe"]) if not p["module"] else None
    for p in P:
        if p["uid"] != MOI or 2 in (p["pid"], p["ppid"]): continue      # 2 : les fils du noyau
        x, racine, trouve = p, p, None
        for _ in range(30):                                        # on remonte vers le programme qui a tout lancé, sans dépasser le bureau
            if connu(x): racine, trouve = x, connu(x)
            elif not trouve: racine = x
            q = par.get(x["ppid"])
            if not q or q["uid"] != MOI or q["exe"] in SESSION or q["module"] in FOND: break
            x = q
        if p["module"] in FOND or p["exe"] in FOND: racine, trouve = p, None
        fond = FOND.get(racine["module"]) or FOND.get(racine["exe"]); nom, icone = trouve or fond or (racine["nom"], None)
        g = G.setdefault(nom, {"cle": nom, "nom": nom, "icone": icone, "appli": bool(trouve), "vital": racine["module"] in VITAL or racine["exe"] in SESSION, "pids": [], "cpu": 0, "rss": 0})
        g["pids"].append(p["pid"]); g["cpu"] += p.get("cpu", 0) / NCPU; g["rss"] += p["rss"]
    return list(G.values())

def cpu_total():
    v = [int(x) for x in open("/proc/stat").readline().split()[1:]]
    return sum(v), v[3] + v[4]

def memoire():
    m = {}
    for l in open("/proc/meminfo"):
        k, v = l.split(":"); m[k] = int(v.split()[0]) * 1024
    return m["MemTotal"], m["MemTotal"] - m["MemAvailable"]

def disque_io():
    lu = ec = 0
    for l in open("/proc/diskstats"):
        f = l.split()
        if f[2].startswith(("loop", "ram", "zram")) or f[2][-1].isdigit() and not f[2].startswith("nvme"): continue
        lu += int(f[5]) * 512; ec += int(f[9]) * 512
    return lu, ec

def reseau_io():
    rx = tx = 0
    for l in open("/proc/net/dev").readlines()[2:]:
        n, v = l.split(":", 1)
        if n.strip() == "lo": continue
        v = v.split(); rx += int(v[0]); tx += int(v[8])
    return rx, tx

def gpu():
    """(nom, % d'utilisation ou None, mémoire utilisée, mémoire totale) — NVIDIA (nvidia-smi), AMD et Intel récents (sysfs)."""
    if S.DEMO: return ("GeForce GTX 1660", 23.0, 1.1e9, 6e9)
    import shutil, subprocess
    if shutil.which("nvidia-smi"):
        try:
            o = subprocess.run(["nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=3).stdout.split(",")
            return (o[0].strip(), float(o[1]), float(o[2]) * 1048576, float(o[3]) * 1048576)
        except Exception: pass
    for c in sorted(glob.glob("/sys/class/drm/card[0-9]/device")):
        try:
            u = float(open(c + "/gpu_busy_percent").read())
            mu = float(open(c + "/mem_info_vram_used").read()) if os.path.exists(c + "/mem_info_vram_used") else 0
            mt = float(open(c + "/mem_info_vram_total").read()) if os.path.exists(c + "/mem_info_vram_total") else 0
            return ("Carte graphique AMD", u, mu, mt)
        except (OSError, ValueError): continue
    for c in sorted(glob.glob("/sys/class/drm/card[0-9]")):     # Intel : fréquence actuelle / maximale, faute de taux d'utilisation lisible
        try:
            act = float(open(c + "/gt_act_freq_mhz").read()); mx = float(open(c + "/gt_max_freq_mhz").read())
            return ("Graphique Intel (fréquence)", 100 * act / mx if mx else None, 0, 0)
        except (OSError, ValueError): continue
    return None

def temperatures():
    """[(nom, °C)] : processeur, carte graphique, disques NVMe, Wi-Fi… (capteurs hwmon)."""
    if S.DEMO: return [("Processeur", 52.0), ("Carte graphique", 47.0), ("Disque NVMe", 38.0)]
    NOMS = {"coretemp": "Processeur", "k10temp": "Processeur", "zenpower": "Processeur", "cpu_thermal": "Processeur", "amdgpu": "Carte graphique", "nouveau": "Carte graphique",
            "nvme": "Disque NVMe", "iwlwifi_1": "Wi-Fi", "acpitz": "Carte mère", "pch_cannonlake": "Chipset", "drivetemp": "Disque"}
    L = []
    for h in sorted(glob.glob("/sys/class/hwmon/hwmon*")):
        try: n = open(h + "/name").read().strip()
        except OSError: continue
        t = []
        for f in glob.glob(h + "/temp*_input"):
            try: t.append(int(open(f).read()) / 1000)
            except (OSError, ValueError): pass
        if t: L.append((NOMS.get(n, n), max(t)))
    return L

class Graphe(Gtk.DrawingArea):
    def __init__(self, maxi=100.0):
        super().__init__(); self.v = [0.0] * 60; self.maxi = maxi; self.auto = maxi is None
        self.set_size_request(-1, 110); self.set_draw_func(self.dessin)
    def ajouter(self, x):
        self.v = self.v[1:] + [x]; self.queue_draw()
    def dessin(self, a, cr, w, h):
        rgba = self.get_color(); acc = Gdk.RGBA(); acc.parse(ACC.get("c", "#f0b378"))
        m = (max(self.v) * 1.2 or 1) if self.auto else self.maxi
        cr.set_source_rgba(rgba.red, rgba.green, rgba.blue, .08); cr.rectangle(0, 0, w, h); cr.fill()
        cr.set_source_rgba(rgba.red, rgba.green, rgba.blue, .12)
        for i in range(1, 4): cr.move_to(0, h * i / 4); cr.line_to(w, h * i / 4)
        cr.set_line_width(1); cr.stroke()
        pas = w / (len(self.v) - 1)
        cr.move_to(0, h)
        for i, x in enumerate(self.v): cr.line_to(i * pas, h - h * min(1, x / m))
        cr.line_to(w, h); cr.close_path(); cr.set_source_rgba(acc.red, acc.green, acc.blue, .25); cr.fill_preserve()
        cr.new_path()
        for i, x in enumerate(self.v): (cr.move_to if i == 0 else cr.line_to)(i * pas, h - h * min(1, x / m))
        cr.set_source_rgba(acc.red, acc.green, acc.blue, 1); cr.set_line_width(2); cr.stroke()

class Liste:
    """Liste triable dont les lignes restent en place : seuls les chiffres changent, la sélection et le défilement ne sautent pas."""
    def __init__(self, colonnes, ouvrir_menu, choisi):
        self.w = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE); self.w.add_css_class("tm-liste"); self.L = {}; self.ordre = []; self.colonnes = colonnes
        self.w.connect("row-selected", lambda _w, r: choisi(r and r.cle)); self.menu = ouvrir_menu
        self.w.set_header_func(self.entete)

    def entete(self, r, avant):
        s = r.section if not avant or avant.section != r.section else None
        if s != getattr(r, "_s", 0): r._s = s; r.set_header(label(s, "petit", "attenue", "gras", margin_top=12, margin_bottom=4, margin_start=12) if s else None)

    def maj(self, D):
        """D : [(clé, section, nom, icône, (textes…))] déjà trié."""
        vus = {d[0] for d in D}
        for k in [k for k in self.L if k not in vus]: self.w.remove(self.L.pop(k))
        for cle, section, nom, icone, textes in D:
            r = self.L.get(cle)
            if not r:
                r = Gtk.ListBoxRow(); r.cle, r.section = cle, section; b = boite(False, 10)
                if icone is not False: b.append(ico(icone, 20, "d") if isinstance(icone, str) else gicon_image(icone, 22))
                b.append(label(nom, hexpand=True, ellipsize=True)); r.val = []
                for (_t, larg), _x in zip(self.colonnes, textes): l = label("", "chiffre", "petit", xalign=1); l.set_size_request(larg, -1); b.append(l); r.val.append(l)
                r.set_child(b); clic_droit_w(r, lambda _w, r=r: (self.w.select_row(r), self.menu(r))); self.L[cle] = r; self.w.append(r)
            r.section = section
            for l, x in zip(r.val, textes):
                if l.get_text() != x: l.set_text(x)
        ordre = [d[0] for d in D]
        if ordre != self.ordre:
            self.ordre = ordre; place = {k: i for i, k in enumerate(ordre)}
            self.w.set_sort_func(lambda a, b: place.get(a.cle, 0) - place.get(b.cle, 0)); self.w.invalidate_headers()

class Taches(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="fr.xiii.taches")
        self.avant = {}; self.t_avant = None; self.tri = {"applis": "cpu", "details": "cpu"}; self.filtre = ""; self.tous = False; self.choix = None; self.page = "applis"

    def do_activate(self):
        if getattr(self, "win", None): self.win.present(); return
        appli.preparer("""
            .tm-liste { background: transparent; } .tm-liste row { padding: 6px 12px; border-radius: 10px; min-height: 28px; }
            .tm-liste row:hover { background: alpha(currentColor, .05); } .tm-liste row:selected { background: alpha(currentColor, .1); color: inherit; }
            .tm-carte { padding: 14px 16px; }
            .tm-tete button { padding: 2px 4px; } .tm-tete .trie label { font-weight: 700; }""")
        self.win = Gtk.ApplicationWindow(application=self, title="Gestionnaire des tâches"); self.win.set_default_size(980, 700); self.histo = {}; self.noms = lanceurs()
        self.v = appli.Volet("Gestionnaire des tâches")
        for cle, ic, nom, fn in (("applis", "layout-grid", "Applications", self.page_applis), ("perf", "activity", "Performances", self.page_perf),
                                 ("bloque", "octagon-x" if os.path.exists("/usr/share/xiii/lucide/octagon-x.svg") else "x", "Ce qui bloque", self.page_bloque),
                                 ("demarrage", "rocket", "Démarrage", self.page_demarrage), ("details", "list", "Détails", self.page_details)):
            self.v.ajouter(cle, ic, nom, fn(), rappel=lambda c=cle: self.changer(c))
        self.win.set_child(self.v.racine)
        k = Gtk.EventControllerKey(); k.connect("key-pressed", lambda c, kv, *_: (self.fin(), True)[1] if kv == Gdk.KEY_Delete else False); self.win.add_controller(k)
        self.tic(); self.v.aller(sys.argv[sys.argv.index("--page") + 1] if "--page" in sys.argv[:-1] else "applis"); GLib.timeout_add(400, lambda: (self.tic(), False)[1]); GLib.timeout_add(2000, self.tic); self.win.present()

    def changer(self, cle):
        self.page = cle; self.choix = None; self.tic(False)

    # ------------------------------------------------------------- listes
    def _page_liste(self, cle, colonnes, invite, *plus):
        v = boite(True, 8, margin_start=20, margin_end=20, margin_top=16, margin_bottom=12); h = boite(False, 8)
        e = Gtk.SearchEntry(placeholder_text=invite, hexpand=True); e.connect("search-changed", lambda w: (setattr(self, "filtre", w.get_text().lower()), self.remplir())); h.append(e)
        for w in plus: h.append(w)
        b = bouton("Fin de tâche", None, "pilule", rappel=self.fin); b.set_sensitive(False); h.append(b); v.append(h)
        en = boite(False, 10, "tm-tete", margin_start=12, margin_end=12); T = {}
        def trier(c):
            self.tri[cle] = c; [(x.add_css_class if k == c else x.remove_css_class)("trie") for k, x in T.items()]; self.remplir()
        for txt, c, larg in [("Nom", "nom", None)] + colonnes:
            x = Gtk.Button(child=label(txt, "petit", "attenue", xalign=1 if larg else 0)); x.add_css_class("plat"); x.connect("clicked", lambda _b, c=c: trier(c)); T[c] = x
            if larg: x.set_size_request(larg, -1)
            else: x.set_hexpand(True)
            en.append(x)
        T["cpu"].add_css_class("trie"); v.append(en)
        def choisi(k): self.choix = k; b.set_sensitive(k is not None and not self.vital(k))
        l = Liste([(t, larg) for t, _c, larg in colonnes], self.menu, choisi)
        sc = Gtk.ScrolledWindow(vexpand=True); sc.set_child(l.w); v.append(sc); r = label("", "petit", "attenue", margin_start=12); v.append(r)
        return v, l, r

    def page_applis(self):
        w, self.l_applis, self.resume = self._page_liste("applis", [("Processeur", "cpu", 90), ("Mémoire", "rss", 90)], "Rechercher une application"); return w

    def page_details(self):
        t = Gtk.CheckButton(label="Tous les utilisateurs"); t.connect("toggled", lambda w: (setattr(self, "tous", w.get_active()), self.remplir()))
        w, self.l_details, self.resume2 = self._page_liste("details", [("PID", "pid", 70), ("Processeur", "cpu", 90), ("Mémoire", "rss", 90)], "Rechercher un processus", t); return w

    def vital(self, k):
        return k in getattr(self, "G", {}) and self.G[k]["vital"]

    def pids(self):
        return self.G[self.choix]["pids"] if self.choix in getattr(self, "G", {}) else [self.choix] if isinstance(self.choix, int) else []

    def menu(self, r):
        P = self.pids()
        if not P or self.vital(self.choix): return
        exe = os.path.realpath("/proc/%d/exe" % P[0]) if os.access("/proc/%d/exe" % P[0], os.R_OK) else ""
        popover_menu(r, [("x", "Fin de tâche", self.fin), ("skull", "Forcer l'arrêt", lambda: [self._forcer(p) for p in P])] + ([("folder-open", "Ouvrir l'emplacement", lambda: S.detacher(["xdg-open", os.path.dirname(exe)]))] if exe else []))

    def fin(self):
        """Demande de fermer, puis force au bout de 2,5 s ce qui n'a pas obéi."""
        if self.vital(self.choix): return
        for p in self.pids():
            try: os.kill(p, signal.SIGTERM); GLib.timeout_add(2500, lambda p=p: (self._forcer(p), False)[1])
            except PermissionError: S.detacher(["pkexec", "kill", str(p)])
            except ProcessLookupError: pass

    def _forcer(self, p):
        try: os.kill(p, 0); os.kill(p, signal.SIGKILL)
        except OSError: pass

    def remplir(self):
        if not hasattr(self, "procs"): return
        pc = lambda x: ("%.1f %%" % x).replace(".", ",") if x >= 0.05 else "0 %"
        if self.page == "applis":
            self.G = {g["cle"]: g for g in groupes(self.procs, self.noms)}; c = self.tri["applis"]
            L = sorted((g for g in self.G.values() if self.filtre in g["nom"].lower()), key=lambda g: (not g["appli"], g["nom"].lower() if c == "nom" else -round(g[c], 1), g["nom"].lower()))
            self.l_applis.maj([(g["cle"], "Applications" if g["appli"] else "En arrière-plan", g["nom"], g["icone"] or "settings-2", (pc(g["cpu"]), S.humain(g["rss"]))) for g in L])
            n = sum(g["appli"] for g in self.G.values()); self.resume.set_text(self.bilan("%d application%s ouverte%s" % (n, "s"[:n > 1], "s"[:n > 1])))
        elif self.page == "details":
            c = self.tri["details"]; L = [p for p in self.procs if (self.tous or (p["uid"] == MOI and p["ppid"] != 2)) and self.filtre in p["nom"].lower()]
            L.sort(key={"nom": lambda p: p["nom"].lower(), "pid": lambda p: p["pid"]}.get(c, lambda p: (-round(p.get(c, 0), 1), p["pid"])))
            self.l_details.maj([(p["pid"], "", p["nom"], False, (str(p["pid"]), pc(p.get("cpu", 0) / NCPU), S.humain(p["rss"]))) for p in L[:200]])
            self.resume2.set_text(self.bilan("%d processus" % len(self.procs)))

    def bilan(self, debut):
        return "%s · processeur %d %% · mémoire %s sur %s" % (debut, self.cpu_pc, S.humain(self.mem[1]), S.humain(self.mem[0]))

    # ------------------------------------------------------------- performances
    def page_perf(self):
        sc = Gtk.ScrolledWindow(); v = boite(True, 14, margin_start=20, margin_end=20, margin_top=16, margin_bottom=16); sc.set_child(v)
        self.g = {}
        self.gpu_info = gpu()
        cartes = [("cpu", "cpu", "Processeur", 100.0), ("mem", "memory-stick", "Mémoire", 100.0)]
        if self.gpu_info: cartes.append(("gpu", "monitor", "Carte graphique · " + self.gpu_info[0], 100.0))
        cartes += [("disque", "hard-drive", "Disque (lecture + écriture)", None), ("net", "network", "Réseau (réception + envoi)", None)]
        for cle, ic, titre, maxi in cartes:
            c = boite(True, 8, "carte", "tm-carte"); h = boite(False, 8); h.append(ico(ic, 16, "c")); h.append(label(titre, "gras", hexpand=True))
            val = label("—", "chiffre", "petit"); h.append(val); c.append(h)
            g = Graphe(maxi); c.append(g); v.append(c); self.g[cle] = (g, val)
        try: modele = next(l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name"))
        except Exception: modele = ""
        c = boite(True, 8, "carte", "tm-carte"); h = boite(False, 8); h.append(ico("thermometer", 16, "c")); h.append(label("Températures", "gras", hexpand=True)); c.append(h)
        self.l_temp = boite(False, 18); c.append(self.l_temp); v.append(c)
        v.append(label("%s · %d cœurs logiques · démarré depuis %s" % (modele, NCPU, self.duree()), "petit", "attenue", wrap=True))
        return sc

    # ------------------------------------------------------------- ce qui bloque
    def page_bloque(self):
        sc = Gtk.ScrolledWindow(); v = boite(True, 10, margin_start=20, margin_end=20, margin_top=16, margin_bottom=16); sc.set_child(v)
        h = boite(False, 10); h.append(ico("octagon-x" if os.path.exists("/usr/share/xiii/lucide/octagon-x.svg") else "x", 28, "c"))
        t = boite(True, 0, hexpand=True); t.append(label("Fermer ce qui bloque", "gras")); t.append(label("Programmes bloqués à fond sur le processeur depuis plus de 10 secondes, figés, ou qui prennent plus du tiers de la mémoire.", "petit", "attenue", wrap=True)); h.append(t)
        self.b_tout = bouton("Tout fermer", "x", "pilule", rappel=self.fermer_bloquants); self.b_tout.set_sensitive(False); h.append(self.b_tout); v.append(h)
        self.l_bloque = boite(True, 4); v.append(self.l_bloque)
        return sc

    def bloquants(self):
        L = []; tot = self.mem[0]
        for p in self.procs:
            if p["uid"] != MOI or p["pid"] == os.getpid(): continue
            H = self.histo.get(p["pid"], [])
            raison = None
            if len(H) >= 7 and min(H[-7:]) > 85: raison = "à %d %% du processeur depuis plus de 10 s" % (sum(H[-7:]) / 7)
            elif p["rss"] > tot / 3: raison = "occupe %s de mémoire (%d %%)" % (S.humain(p["rss"]), 100 * p["rss"] / tot)
            elif p["etat"] == "D" and len(H) >= 7: raison = "figé (en attente d'un disque ou d'un appareil)"
            if raison: L.append((p, raison))
        return L

    def fermer_bloquants(self):
        for p, _r in self.bloquants():
            try: os.kill(p["pid"], signal.SIGTERM); GLib.timeout_add(2500, lambda pid=p["pid"]: (self._forcer(pid), False)[1])
            except OSError: pass

    def maj_bloque(self):
        if not hasattr(self, "l_bloque"): return
        L = self.bloquants(); sig = [(p["pid"], r) for p, r in L]
        if sig == getattr(self, "_sig_bloque", None): return
        self._sig_bloque = sig; vider(self.l_bloque); self.b_tout.set_sensitive(bool(L))
        if not L: self.l_bloque.append(label("Rien ne bloque en ce moment ✓", "attenue")); return
        for p, r in L:
            ligne = boite(False, 10, "reglage"); ligne.append(ico("triangle-alert", 18, "c")); t = boite(True, 0, hexpand=True)
            t.append(label(p["nom"], "gras")); t.append(label(r, "petit", "attenue")); ligne.append(t)
            ligne.append(bouton("Fermer", None, "fantome", rappel=lambda pid=p["pid"]: (setattr(self, "choix", pid), self.fin())))
            ligne.append(bouton("Forcer", None, "plat", rappel=lambda pid=p["pid"]: self._forcer(pid))); self.l_bloque.append(ligne)

    def duree(self):
        s = int(float(open("/proc/uptime").read().split()[0])); return "%d h %02d" % (s // 3600, s % 3600 // 60)

    # ------------------------------------------------------------- démarrage
    def page_demarrage(self):
        sc = Gtk.ScrolledWindow(); v = boite(True, 8, margin_start=20, margin_end=20, margin_top=16, margin_bottom=16); sc.set_child(v)
        v.append(label("Applications lancées à l'ouverture de session", "gras"))
        perso = os.path.join(GLib.get_user_config_dir(), "autostart")
        vus = {}
        for d in ("/etc/xdg/autostart", perso):
            for f in sorted(glob.glob(os.path.join(d, "*.desktop"))): vus[os.path.basename(f)] = f
        for nom, f in sorted(vus.items()):
            cp = configparser.ConfigParser(interpolation=None, strict=False)
            try: cp.read(f, encoding="utf-8"); e = cp["Desktop Entry"]
            except Exception: continue
            if e.get("NoDisplay", "false") == "true" and not f.startswith(perso): continue
            actif = e.get("Hidden", "false") != "true" and e.get("X-GNOME-Autostart-enabled", "true") != "false"
            def basculer(on, nom=nom, f=f):
                os.makedirs(perso, exist_ok=True); dst = os.path.join(perso, nom)
                t = open(f).read() if os.path.exists(f) else "[Desktop Entry]\n"
                t = re.sub(r"(?m)^Hidden=.*\n?", "", t).replace("[Desktop Entry]\n", "[Desktop Entry]\nHidden=%s\n" % ("false" if on else "true"), 1)
                open(dst, "w").write(t)
            r = boite(False, 10, "reglage")
            r.append(ico("rocket", 16, "d")); col = boite(True, 0, hexpand=True)
            col.append(label(e.get("Name[fr]", e.get("Name", nom)), "gras")); col.append(label(e.get("Comment[fr]", e.get("Comment", "")), "petit", "attenue", ellipsize=True))
            r.append(col); sw = Gtk.Switch(active=actif, valign=Gtk.Align.CENTER); sw.connect("notify::active", lambda w, *_x, b=basculer: b(w.get_active())); r.append(sw)
            v.append(r)
        return sc

    # ------------------------------------------------------------- mesure
    def tic(self, mesurer=True):
        if not mesurer: self.remplir(); return True
        t, idle = cpu_total(); now = time.time()
        self.procs = processus(); self.mem = memoire()
        if self.t_avant:
            dt_tot = max(1, t - self.t_avant[0]); self.cpu_pc = 100 * (1 - (idle - self.t_avant[1]) / dt_tot)
            for p in self.procs:
                a = self.avant.get(p["pid"]); p["cpu"] = 100 * NCPU * (p["temps"] - a) / dt_tot if a is not None else 0
        else:
            self.cpu_pc = 0
        self.avant = {p["pid"]: p["temps"] for p in self.procs}; self.t_avant = (t, idle)
        io, net = disque_io(), reseau_io(); dt = now - getattr(self, "now", now) or 1
        if hasattr(self, "io0"):
            d = (io[0] - self.io0[0] + io[1] - self.io0[1]) / dt; n = (net[0] - self.net0[0] + net[1] - self.net0[1]) / dt
            self.g["disque"][0].ajouter(d); self.g["disque"][1].set_text(S.humain(d) + "/s")
            self.g["net"][0].ajouter(n); self.g["net"][1].set_text(S.humain(n) + "/s")
        self.io0, self.net0, self.now = io, net, now
        self.g["cpu"][0].ajouter(self.cpu_pc); self.g["cpu"][1].set_text("%d %%" % self.cpu_pc)
        pm = 100 * self.mem[1] / self.mem[0]; self.g["mem"][0].ajouter(pm); self.g["mem"][1].set_text("%s / %s" % (S.humain(self.mem[1]), S.humain(self.mem[0])))
        vivants = set()
        for p in self.procs:
            vivants.add(p["pid"]); H = self.histo.setdefault(p["pid"], []); H.append(p.get("cpu", 0)); del H[:-10]
        for k in list(self.histo):
            if k not in vivants: del self.histo[k]
        if "gpu" in self.g and self.page == "perf":                 # nvidia-smi est lent : hors du fil de l'interface, et seulement si on regarde
            def montrer(x):
                if isinstance(x, tuple) and x[1] is not None: self.g["gpu"][0].ajouter(x[1]); self.g["gpu"][1].set_text("%d %%" % x[1] + (" · %s / %s" % (S.humain(x[2]), S.humain(x[3])) if x[3] else ""))
            S.en_fond(gpu, montrer)
        if self.page == "perf" and getattr(self, "_n_temp", 0) % 3 == 0:
            vider(self.l_temp)
            T = temperatures()
            for n, t in T or [("Aucun capteur lisible", None)]:
                c = boite(True, 0); c.append(label(n, "petit", "attenue"))
                if t is not None: c.append(label("%d °C" % t, *(("chiffre", "gras", "accent") if t >= 85 else ("chiffre", "gras"))))
                self.l_temp.append(c)
        self._n_temp = getattr(self, "_n_temp", 0) + 1
        self.maj_bloque()
        self.remplir()
        return True

def main():
    sys.exit(Taches().run(None))
