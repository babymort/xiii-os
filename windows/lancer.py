# OS XIII pour Windows — ouvre une appli :   pythonw lancer.py backup|melangeur|tally|renommer|prompteur|calculatrice|mobile [arguments]
# Application développée par Matthieu Lamotte.
import os, sys, traceback
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI); nom = (sys.argv[1:] or ["mobile"])[0]; sys.argv = ["xiii-" + nom] + sys.argv[2:]
JOURNAL = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "XIII", "journal-%s.txt" % nom)
if sys.stdout is None or os.environ.get("XIII_ESSAI"):          # pythonw n'a pas de console : ce qui s'écrirait dedans se garde dans un fichier
    os.makedirs(os.path.dirname(JOURNAL), exist_ok=True); sys.stdout = sys.stderr = open(JOURNAL, "w", encoding="utf-8", errors="replace", buffering=1)
if os.name == "nt":
    import compat  # noqa : avant tout le reste
    import ctypes; ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("fr.xiii." + nom)          # une icône par appli dans la barre des tâches

def polices():
    """Les polices livrées avec l'appli, pour elle seule : rien n'est ajouté à Windows. Si Inter manque quand même, celle de Windows."""
    d = os.path.join(ICI, "partage", "polices"); L = [os.path.join(d, x) for x in os.listdir(d) if x.endswith((".ttf", ".otf"))] if os.path.isdir(d) else []
    if os.name == "nt": [ctypes.windll.gdi32.AddFontResourceExW(f.replace("/", "\\"), 0x10, None) for f in L]          # avant Pango, qui fait sa liste une seule fois
    import gi; gi.require_version("PangoCairo", "1.0")
    from gi.repository import PangoCairo
    m = PangoCairo.FontMap.get_default(); noms = {x.get_name() for x in m.list_families()}
    if "Inter" not in noms and hasattr(m, "add_font_file"):
        for f in L:
            try: m.add_font_file(f)
            except Exception as e: print("police", os.path.basename(f), ":", e)
        noms = {x.get_name() for x in m.list_families()}
    print("police :", sorted(n for n in noms if n.startswith(("Inter", "Space G"))) or "Segoe UI", type(m).__name__)
    if os.name == "nt" and "Inter" not in noms:
        from xiii import palettes
        for s in palettes.SKINS.values():
            if s.get("police") == "Inter": s["police"] = "Segoe UI"

def apparence():
    """Clair ou sombre, comme Windows."""
    import winreg
    from xiii import config
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k: clair = bool(winreg.QueryValueEx(k, "AppsUseLightTheme")[0])
    except OSError: clair = True
    t = "studio" if clair else "studionuit"
    if config.charger().get("theme") != t: config.modifier(_histo=False, theme=t)

try:
    if nom == "melangeur-moteur": from xiii.melangeur import main
    else:
        import gi; gi.require_version("Gtk", "4.0"); polices()
        if os.name == "nt": apparence()
        from importlib import import_module
        main = import_module({"backup": "fen_backup", "melangeur": "fen_melangeur", "mobile": "fen_mobile"}.get(nom, "xiii." + nom)).main
    main()
except SystemExit: raise
except BaseException:
    traceback.print_exc()
    if os.name == "nt" and not os.environ.get("XIII_ESSAI"): ctypes.windll.user32.MessageBoxW(0, "L'appli n'a pas pu s'ouvrir. Le détail est dans :\n" + JOURNAL.replace("/", "\\"), "XIII", 0x10)
    sys.exit(1)
