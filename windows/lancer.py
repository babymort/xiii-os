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
    """Les polices livrées avec l'appli, pour elle seule : rien n'est ajouté à Windows."""
    import gi; gi.require_version("PangoCairo", "1.0")
    from gi.repository import PangoCairo
    d = os.path.join(ICI, "partage", "polices"); f = PangoCairo.FontMap.get_default()
    for x in os.listdir(d) if os.path.isdir(d) and hasattr(f, "add_font_file") else []:
        try: f.add_font_file(os.path.join(d, x))
        except Exception as e: print("police", x, ":", e)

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
