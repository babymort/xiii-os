# Fenêtres homogènes : chaque application s'ouvre, a un titre, et n'a jamais plus d'un bouton principal (plein) à la fois, onglet par onglet.
# Usage : python3 tests/fenetres.py [/usr/lib/xiii]            (chaque appli dans son propre écran virtuel, 3 à la fois)
#         python3 tests/fenetres.py /usr/lib/xiii horloge      une seule, dans l'écran en cours
import sys, os, re, json, glob, time, shutil, tempfile, subprocess, concurrent.futures as F
X = sys.argv[1] if len(sys.argv) > 1 else "/usr/lib/xiii"
SANS_TITRE = {"antenne", "calculatrice", "capture", "ensemble", "ltc", "mires", "multiview", "photos", "presse_telephone", "regie", "retour"}        # plein écran de régie, ou titre de fenêtre suffisant
A_PART = {"parametres", "suite", "console", "hote", "accueil", "antivol", "acces", "annoter", "apercu", "film", "gustave", "pack", "sites_web", "versions", "vitre"}      # demandent un fichier, une session ou WebKit

if len(sys.argv) > 2:
    mod = sys.argv[2]; H = tempfile.mkdtemp(prefix="xiii-fen-")
    os.environ.update(HOME=H, XDG_CONFIG_HOME=H + "/.config", XDG_CACHE_HOME=H + "/.cache", XDG_DATA_HOME=H + "/.local/share", XDG_STATE_HOME=H + "/etat", XIII_DEMO="1")
    sys.dont_write_bytecode = True; sys.path.insert(0, X); import gi; vrai = gi.require_version
    from unittest.mock import MagicMock
    gi.require_version = lambda n, v: None if n in ("Gtk4LayerShell", "Gtk4SessionLock") else vrai(n, v)
    import gi.repository
    for n in ("Gtk4LayerShell", "Gtk4SessionLock"): m = MagicMock(name=n); setattr(gi.repository, n, m); sys.modules["gi.repository." + n] = m
    gi.require_version("Gtk", "4.0"); from gi.repository import Gtk, GLib, Gdk
    Gtk.init()
    from xiii import hote
    def tourner(s):
        f=time.time()+s; c=GLib.MainContext.default()
        while time.time()<f: c.iteration(False); time.sleep(.004)
    w,a=hote.embarquer(mod)
    if mod == "lecteurs" and w is not None: D = Gtk.Window(transient_for=w, title="x"); D.set_transient_for(w); D.destroy()          # un dialogue ouvert par un outil embarqué
    if w is None: print(json.dumps({"m":mod,"err":"pas de fenetre"})); os._exit(0)
    F=Gtk.Window(default_width=1100,default_height=760); F.set_child(w); F.present(); tourner(2.5)
    def txt(x):
        if isinstance(x,Gtk.Label): return x.get_text()
        r=""; c=x.get_first_child()
        while c and not r: r=txt(c); c=c.get_next_sibling()
        return r
    P=[];T=[];I=[]
    def tr(x):
        if not x.get_mapped(): return
        if isinstance(x,(Gtk.Button,Gtk.MenuButton)) :
            if x.has_css_class("pilule"): P.append(txt(x) or x.get_tooltip_text() or "?")
            elif not isinstance(x.get_parent(),Gtk.MenuButton) and not txt(x) and not x.get_tooltip_text(): I.append(x.get_css_classes())
        for c in("page-titre","titre-astoria","nav-titre","hero-titre","grand-titre"):
            if x.has_css_class(c): T.append((c,txt(x)))
        if isinstance(x,Gtk.HeaderBar): T.append(("headerbar",txt(x)))
        c=x.get_first_child()
        while c: tr(c); c=c.get_next_sibling()
    tr(w); R=[["",list(P),list(T)]]
    def ong(x,L):
        if isinstance(x,Gtk.Button) and (x.has_css_class("onglet") or x.has_css_class("onglet-haut") or x.has_css_class("nav-item") or isinstance(x.get_parent(),Gtk.StackSwitcher)): L.append(x)
        if isinstance(x,Gtk.ToggleButton) and x not in L and x.get_group() if hasattr(x,"get_group") else False: L.append(x)
        c=x.get_first_child()
        while c: ong(c,L); c=c.get_next_sibling()
        return L
    for i,b in enumerate(ong(w,[])[:26]):
        try:
            if b.get_root() is None: continue
            n=txt(b)
            (b.set_active(True) if isinstance(b,Gtk.ToggleButton) else b.emit("clicked")); tourner(.9); P.clear(); T.clear(); tr(w); R.append([n,list(P),list(T)])
        except Exception as e: R.append([str(e),[],[]])
    print("\n"+json.dumps({"m":mod,"R":R},ensure_ascii=False)); sys.stdout.flush(); os._exit(0)

def voir(m):
    try: r = subprocess.run(["xvfb-run", "-a", "-s", "-screen 0 1100x760x24", "dbus-run-session", "--", sys.executable, "-B", os.path.abspath(__file__), X, m], capture_output=True, text=True, timeout=90)
    except subprocess.TimeoutExpired: return m, None, "trop long"
    for l in r.stdout.splitlines()[::-1]:
        if l.startswith('{"m"'): return m, json.loads(l), r.stderr[-300:]
    return m, None, r.stderr[-300:]

M = sorted(os.path.basename(f)[:-3] for f in glob.glob(X + "/xiii/*.py") if "ApplicationWindow(" in open(f, encoding="utf-8").read()); M = [m for m in M if m not in A_PART]
with F.ThreadPoolExecutor(3) as ex: R = list(ex.map(voir, M))
e = 0
def dit(ok, quoi, info=""):
    global e; e += not ok; print(("OK        " if ok else "ÉCHEC     ") + quoi + ((" : %s" % (info,)) if info and not ok else ""))
nul = {m: x for m, d, x in R if not d or "err" in d}; dit(not nul, "%d applications ouvertes, onglet par onglet" % len(R), nul)
bons = [(m, d["R"]) for m, d, _x in R if d and "R" in d]
deux = ["%s › %s : %s" % (m, n or "ouverture", ", ".join(P)) for m, L in bons for n, P, _T in L if len(P) > 1]; dit(not deux, "un seul bouton principal à la fois", deux)
nus = [m for m, L in bons if m not in SANS_TITRE and not any(T for _n, _p, T in L)]; dit(not nus, "un titre en haut de chaque fenêtre", nus)
sys.exit(bool(e))
