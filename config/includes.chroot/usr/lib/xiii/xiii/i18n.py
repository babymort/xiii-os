# OS XIII — traduction de l'interface (français → anglais), sans toucher au code des applications :
# quand la langue d'affichage est l'anglais (Paramètres › Heure et langue, ou LANG=en_*), les textes passés à GTK
# (étiquettes, boutons, info-bulles, titres de fenêtres, champs, listes déroulantes) sont traduits à la volée
# avec le dictionnaire i18n_en.py. Les textes avec des nombres (« 3 élément(s) ») passent par des modèles (%s, %d).
# Un texte absent du dictionnaire reste en français ; xiii-i18n --manquants liste ceux vus pendant la session.
# Application développée par Matthieu Lamotte.
import os, re, sys

_EN = None
_MODELES = []
_VUS = set()
_VALEURS = set()
_ACTIF = None


def langue():
    try:
        from . import config
        l = config.charger().get("langue")
        if l: return l
    except Exception: pass
    return (os.environ.get("LANGUAGE") or os.environ.get("LANG") or "fr")[:2]


def _charger():
    global _EN
    if _EN is None:
        from .i18n_en import EN
        _EN = EN; _VALEURS.update(EN.values())
        for fr, en in EN.items():
            if "%" not in fr: continue
            motif = re.escape(fr)
            motif = re.sub(r"%(\\\.\d+)?[sdf]|%\d*\\\.?\d*[sdf]", lambda m: r"(.+?)", motif).replace("%%", "%")
            _MODELES.append((re.compile("^" + motif + "$", re.S), re.sub(r"%(\.\d+)?[df]", "%s", en)))
    return _EN


def tr(s):
    """Texte traduit (ou le texte d'origine)."""
    if not s or not isinstance(s, str) or not _ACTIF: return s
    EN = _charger()
    t = EN.get(s)
    if t is not None: return t
    if s in _VALEURS: return s
    c = s.strip()
    if c != s and c in EN: return s.replace(c, EN[c])
    for m, en in _MODELES:
        r = m.match(s)
        if r:
            try: return en % tuple(tr(g) for g in r.groups())
            except (TypeError, ValueError): break
    if re.search(r"[a-zA-Zéèà]{3}", s): _VUS.add(s)
    return s


def installer():
    """Branche la traduction sur GTK (une fois par processus). Ne fait rien en français."""
    global _ACTIF
    if _ACTIF is not None: return _ACTIF
    _ACTIF = langue() == "en"
    if not _ACTIF: return False
    import gi
    from gi.repository import Gtk
    def envelopper(cls, meth):
        f = getattr(cls, meth, None)
        if not f: return
        def g(self, t, *a): return f(self, tr(t), *a)
        setattr(cls, meth, g)
    for cls, meths in ((Gtk.Label, ("set_text", "set_label")), (Gtk.Button, ("set_label",)), (Gtk.Widget, ("set_tooltip_text",)),
                       (Gtk.Window, ("set_title",)), (Gtk.Entry, ("set_placeholder_text",)), (Gtk.CheckButton, ("set_label",)),
                       (Gtk.Expander, ("set_label",)), (Gtk.Frame, ("set_label",))):
        for m in meths: envelopper(cls, m)
    PROPS = ("label", "tooltip_text", "title", "placeholder_text", "text")
    for cls in (Gtk.Label, Gtk.Button, Gtk.CheckButton, Gtk.Window, Gtk.Entry, Gtk.PasswordEntry, Gtk.SearchEntry, Gtk.Expander, Gtk.Frame,
                Gtk.MenuButton, Gtk.FileDialog):
        init = cls.__init__
        def nouveau(self, *a, _init=init, **kw):
            for k in PROPS:
                if k in kw and isinstance(kw[k], str): kw[k] = tr(kw[k])
            _init(self, *a, **kw)
        cls.__init__ = nouveau
    for cls, meth in ((Gtk.Label, "new"), (Gtk.Button, "new_with_label"), (Gtk.CheckButton, "new_with_label")):
        f = getattr(cls, meth)
        setattr(cls, meth, staticmethod(lambda t, _f=f: _f(tr(t))))
    f_dd = Gtk.DropDown.new_from_strings
    Gtk.DropDown.new_from_strings = staticmethod(lambda L: f_dd([tr(x) for x in L]))
    f_sl = Gtk.StringList.new
    Gtk.StringList.new = staticmethod(lambda L: f_sl([tr(x) for x in (L or [])]))
    import atexit
    def noter():
        if not _VUS: return
        try:
            p = os.path.expanduser("~/.cache/xiii/i18n-manquants.txt"); os.makedirs(os.path.dirname(p), exist_ok=True)
            deja = set(open(p).read().splitlines()) if os.path.exists(p) else set()
            open(p, "w").write("\n".join(sorted(deja | {s.replace("\n", " ") for s in _VUS})) + "\n")
        except Exception: pass
    atexit.register(noter)
    return True


def main():
    """xiii-i18n --manquants : textes encore en français vus pendant les sessions en anglais ; --couverture : part traduite."""
    a = sys.argv[1:]
    if "--manquants" in a:
        p = os.path.expanduser("~/.cache/xiii/i18n-manquants.txt")
        print(open(p).read() if os.path.exists(p) else "(rien : utilisez OS XIII en anglais pour relever les textes manquants)")
    else:
        print("%d textes traduits en anglais" % len(_charger()))
