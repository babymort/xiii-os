# OS XIII — Calculatrice XIII (comme la Calculatrice de Windows 11 / macOS) : standard, scientifique (degrés ou radians),
# programmeur (hexadécimal, décimal, octal, binaire, opérations sur les bits), conversions d'unités et devises du jour,
# historique. Le clavier marche partout (Entrée = résultat, Échap = effacer, Ctrl + C copie le résultat).
# Application développée par Matthieu Lamotte.
import ast, math, operator, sys
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib


# ------------------------------------------------------------------ évaluation sûre (pas d'eval Python)
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow,
       ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv, ast.BitAnd: operator.and_, ast.BitOr: operator.or_, ast.BitXor: operator.xor,
       ast.LShift: operator.lshift, ast.RShift: operator.rshift}
UN = {ast.USub: operator.neg, ast.UAdd: operator.pos, ast.Invert: operator.invert}


def evaluer(expr, degres=True, entier=False):
    t = expr.strip().replace("×", "*").replace("÷", "/").replace("−", "-").replace(",", ".").replace("^", "**").replace("π", "pi").replace("√", "sqrt")
    t = t.replace(" mod ", "%").replace("XOR", "^").replace("AND", "&").replace("OR", "|") if entier else t.replace(" mod ", "%")
    while "!" in t:                                      # factorielle : 5! → fact(5)
        i = t.index("!"); j = i - 1
        if j >= 0 and t[j] == ")":
            p = 1; j -= 1
            while j >= 0 and p:
                p += {")": 1, "(": -1}.get(t[j], 0); j -= 1
            j += 1
        else:
            while j >= 0 and (t[j].isalnum() or t[j] == "."): j -= 1
            j += 1
        t = t[:j] + "fact(" + t[j:i] + ")" + t[i + 1:]
    tr = (lambda x: math.radians(x)) if degres else (lambda x: x)
    inv = (lambda x: math.degrees(x)) if degres else (lambda x: x)
    F = {"sin": lambda x: math.sin(tr(x)), "cos": lambda x: math.cos(tr(x)), "tan": lambda x: math.tan(tr(x)),
         "asin": lambda x: inv(math.asin(x)), "acos": lambda x: inv(math.acos(x)), "atan": lambda x: inv(math.atan(x)),
         "sqrt": math.sqrt, "ln": math.log, "log": math.log10, "log2": math.log2, "exp": math.exp, "abs": abs, "fact": lambda x: math.factorial(int(x)),
         "arrondi": round, "cbrt": lambda x: math.copysign(abs(x) ** (1 / 3), x)}
    C = {"pi": math.pi, "e": math.e, "tau": math.tau}

    def ev(n):
        if isinstance(n, ast.Expression): return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Pow) and abs(b) > 10000: raise ValueError("trop grand")
            if entier: a, b = int(a), int(b)
            r = OPS[type(n.op)](a, b)
            return int(r) if entier else r
        if isinstance(n, ast.UnaryOp) and type(n.op) in UN: return UN[type(n.op)](int(ev(n.operand)) if isinstance(n.op, ast.Invert) else ev(n.operand))
        if isinstance(n, ast.Name) and n.id in C: return C[n.id]
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in F and len(n.args) == 1: return F[n.func.id](ev(n.args[0]))
        raise ValueError("expression non reconnue")
    r = ev(ast.parse(t, mode="eval"))
    return int(r) if entier else r


def joli(x):
    if isinstance(x, int): return "{:,}".format(x).replace(",", " ")
    if x != x or abs(x) == float("inf"): return "Erreur"
    if x == int(x) and abs(x) < 1e15: return "{:,}".format(int(x)).replace(",", " ")
    s = ("%.12g" % x)
    return s.replace(".", ",")


def bases(n):
    n = int(n)
    return {"HEX": format(n & 0xFFFFFFFFFFFFFFFF if n < 0 else n, "X"), "DEC": joli(n), "OCT": format(n if n >= 0 else n & 0xFFFFFFFFFFFFFFFF, "o"),
            "BIN": " ".join(format(n if n >= 0 else n & 0xFFFFFFFFFFFFFFFF, "b")[::-1][k:k + 4] for k in range(0, len(format(abs(n), "b")) + 3, 4))[::-1].strip()}


# ------------------------------------------------------------------ fenêtre
CLAVIERS = {
    "standard": [["C", "(", ")", "÷"], ["7", "8", "9", "×"], ["4", "5", "6", "−"], ["1", "2", "3", "+"], ["±", "0", ",", "="]],
    "scientifique": [["sin", "cos", "tan", "π", "C"], ["asin", "acos", "atan", "e", "÷"], ["x²", "^", "√", "7", "8"], ["ln", "log", "!", "9", "×"],
                     ["(", ")", "%", "4", "5"], ["6", "−", "1", "2", "3"], ["+", "±", "0", ",", "="]],
    "programmeur": [["A", "B", "AND", "OR", "C"], ["C̲", "D", "XOR", "~", "÷"], ["E", "F", "<<", ">>", "×"], ["7", "8", "9", "(", ")"],
                    ["4", "5", "6", "−", "mod"], ["1", "2", "3", "+", "="], ["0", "", "", "", ""]],
}


class Calculatrice(Gtk.Application):
    def __init__(self): super().__init__(application_id="fr.xiii.calculatrice")

    def do_activate(self):
        if getattr(self, "win", None): self.win.present(); return
        from .ui import boite, label, bouton, vider
        from .appli import preparer
        self.U = dict(boite=boite, label=label, bouton=bouton, vider=vider)
        preparer(""".calc-ecran { font-family: "IBM Plex Mono", monospace; font-size: 40px; font-weight: 300; }
            .calc-expr { font-family: "IBM Plex Mono", monospace; font-size: 15px; } .calc-t { min-height: 46px; font-size: 17px; border-radius: 10px; }
            .calc-t.op { background: alpha(@accent_bg_color, .16); } .calc-t.egal { background: @accent_bg_color; color: @accent_fg_color; font-weight: 700; }
            .calc-base { font-family: "IBM Plex Mono", monospace; padding: 2px 8px; border-radius: 6px; } .calc-base.actif { background: alpha(@accent_bg_color, .22); }""")
        self.mode = "standard"; self.degres = True; self.base = 10; self.histo = []
        w = Gtk.ApplicationWindow(application=self, title="Calculatrice XIII"); w.set_default_size(720, 560); self.win = w
        r = boite(False, 0)
        g = boite(True, 8, hexpand=True, margin_start=16, margin_end=16, margin_top=12, margin_bottom=16)
        h = boite(False, 6)
        self.modes = Gtk.DropDown.new_from_strings(["Standard", "Scientifique", "Programmeur", "Conversions"]); self.modes.connect("notify::selected", self.changer_mode)
        h.append(self.modes)
        self.b_deg = Gtk.ToggleButton(label="DEG"); self.b_deg.set_active(True); self.b_deg.set_tooltip_text("Degrés / radians")
        self.b_deg.connect("toggled", lambda b: (setattr(self, "degres", b.get_active()), b.set_label("DEG" if b.get_active() else "RAD"), self.calculer(apercu=True)))
        h.append(self.b_deg); g.append(h)
        self.e = Gtk.Entry(); self.e.add_css_class("calc-expr"); self.e.set_placeholder_text("Tapez un calcul : 12 × (3 + 4), sin(30), 2^10, 5!…")
        self.e.connect("changed", lambda *_: self.calculer(apercu=True)); self.e.connect("activate", lambda *_: self.calculer())
        g.append(self.e)
        self.l = label("0", "calc-ecran", xalign=1); g.append(self.l)
        self.zone_bases = boite(True, 2); g.append(self.zone_bases)
        self.grille = Gtk.Grid(row_spacing=6, column_spacing=6, row_homogeneous=True, column_homogeneous=True, vexpand=True); g.append(self.grille)
        self.conv = boite(True, 8); self.conv.set_visible(False); g.append(self.conv)
        r.append(g); r.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
        d = boite(True, 6, margin_start=12, margin_end=12, margin_top=12, margin_bottom=12); d.set_size_request(220, -1)
        t = boite(False, 6); t.append(label("Historique", "gras", hexpand=True)); t.append(bouton(None, "trash-2", "plat", tip="Effacer l'historique", rappel=self.vider_histo)); d.append(t)
        self.l_histo = boite(True, 4); sc = Gtk.ScrolledWindow(vexpand=True); sc.set_child(self.l_histo); d.append(sc)
        r.append(d); w.set_child(r)
        k = Gtk.EventControllerKey(); k.set_propagation_phase(Gtk.PropagationPhase.CAPTURE); k.connect("key-pressed", self.touche); w.add_controller(k)
        self.construire_clavier(); w.present(); self.e.grab_focus()

    def changer_mode(self, d, _p):
        self.mode = ["standard", "scientifique", "programmeur", "conversions"][d.get_selected()]
        self.b_deg.set_visible(self.mode == "scientifique")
        conv = self.mode == "conversions"; self.grille.set_visible(not conv); self.conv.set_visible(conv)
        if conv: self.construire_conversions()
        else: self.construire_clavier()
        self.calculer(apercu=True)

    def construire_clavier(self):
        U = self.U
        while self.grille.get_first_child(): self.grille.remove(self.grille.get_first_child())
        for y, ligne in enumerate(CLAVIERS[self.mode]):
            for x, t in enumerate(ligne):
                if not t: continue
                b = Gtk.Button(label=t); b.add_css_class("calc-t")
                if t in ("÷", "×", "−", "+", "^", "%", "mod", "AND", "OR", "XOR", "<<", ">>", "~"): b.add_css_class("op")
                if t == "=": b.add_css_class("egal")
                if self.mode == "programmeur" and t in "ABCDEF" and len(t) == 1 and self.base != 16: b.set_sensitive(False)
                if self.mode == "programmeur" and t.isdigit() and ((self.base == 2 and t not in "01") or (self.base == 8 and t in "89")): b.set_sensitive(False)
                b.connect("clicked", lambda _b, t=t: self.appui(t)); self.grille.attach(b, x, y, 1, 1)
        U["vider"](self.zone_bases)
        if self.mode == "programmeur":
            for nom, base in (("HEX", 16), ("DEC", 10), ("OCT", 8), ("BIN", 2)):
                b = Gtk.Button(); b.add_css_class("plat"); b.add_css_class("calc-base")
                if base == self.base: b.add_css_class("actif")
                bx = U["boite"](False, 10); bx.append(U["label"](nom, "gras")); v = U["label"]("0", hexpand=True, xalign=1, ellipsize=True); bx.append(v); b.set_child(bx)
                b._v = v; b._nom = nom; b.connect("clicked", lambda _b, base=base: self.changer_base(base)); self.zone_bases.append(b)

    def changer_base(self, base):
        try: n = self.valeur_prog()
        except Exception: n = 0
        self.base = base; self.construire_clavier(); self.e.set_text(self.ecrire_base(n) if n else ""); self.e.set_position(-1)

    def ecrire_base(self, n):
        return {16: format(n, "X"), 10: str(n), 8: format(n, "o"), 2: format(n, "b")}[self.base] if n >= 0 else "-" + self.ecrire_base(-n)

    def valeur_prog(self):
        import re
        t = self.e.get_text()
        if self.base != 10:                                   # nombres tapés dans la base choisie → décimal avant le calcul
            t = re.sub(r"\b[0-9A-Fa-f]+\b", lambda m: str(int(m.group(0), self.base)) if all(c in "0123456789ABCDEFabcdef"[:self.base + (6 if self.base == 16 else 0)] for c in m.group(0)) else m.group(0), t)
        return evaluer(t, entier=True) if t.strip() else 0

    def appui(self, t):
        e = self.e; txt = e.get_text()
        if t == "C": e.set_text(""); self.l.set_text("0"); return
        if t == "C̲": t = "C"
        if t == "=": return self.calculer()
        if t == "±": e.set_text("-(" + txt + ")" if txt else "-"); e.set_position(-1); return
        ins = {"x²": "^2", "sin": "sin(", "cos": "cos(", "tan": "tan(", "asin": "asin(", "acos": "acos(", "atan": "atan(", "ln": "ln(", "log": "log(",
               "√": "√(", "mod": " mod ", "AND": " AND ", "OR": " OR ", "XOR": " XOR ", "<<": "<<", ">>": ">>"}.get(t, t)
        pos = e.get_position(); e.insert_text(ins, pos); e.set_position(pos + len(ins)); e.grab_focus_without_selecting()

    def calculer(self, apercu=False):
        t = self.e.get_text().strip()
        if self.mode == "conversions": return
        if not t: self.l.set_text("0"); self.maj_bases(0); return
        try:
            if self.mode == "programmeur": r = self.valeur_prog(); aff = self.ecrire_base(r) if self.base != 10 else joli(r); self.maj_bases(r)
            else: r = evaluer(t, self.degres); aff = joli(r)
        except ZeroDivisionError:
            if not apercu: self.l.set_text("Division par zéro")
            return
        except Exception:
            if not apercu: self.l.set_text("Erreur")
            return
        self.l.set_text(aff)
        if not apercu:
            self.histo.insert(0, (t, aff)); self.maj_histo()
            self.e.set_text(aff.replace(" ", "") if self.mode != "programmeur" else (self.ecrire_base(r))); self.e.set_position(-1)

    def maj_bases(self, n):
        for b in list(self._enfants(self.zone_bases)):
            try: b._v.set_text(bases(n)[b._nom])
            except Exception: pass

    @staticmethod
    def _enfants(w):
        c = w.get_first_child()
        while c: yield c; c = c.get_next_sibling()

    def maj_histo(self):
        U = self.U; U["vider"](self.l_histo)
        for t, r in self.histo[:60]:
            b = Gtk.Button(); b.add_css_class("plat"); v = U["boite"](True, 0); v.append(U["label"](t + " =", "attenue", "petit", xalign=1, ellipsize=True))
            v.append(U["label"](r, "gras", xalign=1)); b.set_child(v); b.connect("clicked", lambda _b, r=r: (self.e.set_text(r.replace(" ", "")), self.e.set_position(-1)))
            self.l_histo.append(b)

    def vider_histo(self): self.histo = []; self.maj_histo()

    def touche(self, c, kv, code, st):
        if kv == Gdk.KEY_Escape: self.e.set_text(""); self.l.set_text("0"); return True
        if kv in (Gdk.KEY_c, Gdk.KEY_C) and st & Gdk.ModifierType.CONTROL_MASK and not self.e.get_selection_bounds():
            Gdk.Display.get_default().get_clipboard().set_text(self.l.get_text().replace(" ", "")); return True
        if not self.e.has_focus() and Gdk.keyval_to_unicode(kv): self.e.grab_focus_without_selecting()
        return False

    # ---------------------------------------------------------------- conversions
    def construire_conversions(self):
        from . import conversions as CV
        U = self.U; U["vider"](self.conv)
        self.conv.append(U["label"]("Tapez une valeur et son unité : « 12 pouces en cm », « 100 °F », « 50 Mb/s », « 3 Go en Mio », « 100 usd en eur », « 20 € »…", "attenue", wrap=True))
        e = Gtk.Entry(placeholder_text="12 pouces en cm"); self.conv.append(e)
        res = U["boite"](True, 4); self.conv.append(res)
        def maj(*_):
            U["vider"](res)
            L = CV.convertir(e.get_text()) + CV.devises(e.get_text())
            for x in L[:8]:
                b = Gtk.Button(); b.add_css_class("plat"); b.set_child(U["label"](x, "calc-expr", xalign=0))
                b.connect("clicked", lambda _b, x=x: Gdk.Display.get_default().get_clipboard().set_text(x.split(" = ")[-1].split(" (")[0])); res.append(b)
            if e.get_text().strip() and not L: res.append(U["label"]("Unité non reconnue", "attenue"))
        e.connect("changed", maj); GLib.idle_add(lambda: (e.grab_focus(), False)[1])


def main():
    sys.exit(Calculatrice().run(sys.argv[:1]))
