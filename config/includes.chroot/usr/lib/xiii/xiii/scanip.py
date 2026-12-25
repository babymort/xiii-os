# OS XIII — Scanner IP XIII : la version maison d'Advanced IP Scanner.
# Plage d'adresses → appareils (nom, IP, fabricant, MAC, type, services) ; actions en un clic : page web, partages,
# SSH, bureau à distance, VNC, réveil à distance (Wake-on-LAN), copier ; export CSV ; favoris.
# Onglet Plan : ce PC, ses prises et ce qui est branché derrière, dessiné (export PDF) ; appareils surveillés (veille_reseau.py).
# Application développée par Matthieu Lamotte.
import os, sys, json, csv, socket, threading, shutil, subprocess
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Gio
from . import config, systeme as S, netscan as N, veille_reseau as V
from .ui import *
from .appli import preparer, Volet, page

FAVORIS = os.path.expanduser("~/.config/xiii/scanip-favoris.json")
ICONES = {"NAS": "hard-drive", "Ordinateur": "monitor", "Ordinateur / serveur": "server", "Imprimante": "printer", "Mélangeur / Blackmagic": "video",
          "Téléphone / tablette": "smartphone", "Appareil web": "globe", "Appareil": "cpu"}

def wol(mac):
    m = bytes.fromhex(mac.replace(":", "").replace("-", ""))
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    s.sendto(b"\xff" * 6 + m * 16, ("255.255.255.255", 9)); s.close()

def favoris():
    try: return json.load(open(FAVORIS))
    except Exception: return []

def prises(apps, ifaces):
    """Range les appareils derrière la prise dont ils partagent le réseau : [(prise, adresse, [appareils])]. Ce PC n'y figure pas, il est au centre du plan."""
    import ipaddress
    moi = {c.split("/")[0] for _d, c in ifaces}; R = []
    for d, c in ifaces:
        n = ipaddress.ip_interface(c).network
        R.append((d, c, sorted((a for a in apps if ipaddress.ip_address(a["ip"]) in n and a["ip"] not in moi), key=lambda a: ipaddress.ip_address(a["ip"]))))
    reste = [a for a in apps if a["ip"] not in moi and not any(a in x[2] for x in R)]
    return R + ([("ailleurs", "par une passerelle", reste)] if reste else [])


def arbre(P):
    """Positions des boîtes : (x, y, largeur, hauteur, sorte, contenu) et traits (x1, y1, x2, y2). PC à gauche, prises au milieu, appareils à droite."""
    H, E, G = 44, 10, 26; B, L = [], []; y = 20
    centres = []
    for d, c, A in P:
        n = max(1, len(A)); h = n * (H + E) - E; cy = y + h / 2; centres.append(cy)
        B.append((250, cy - 24, 170, 48, "prise", (d, c)))
        for k, a in enumerate(A): B.append((490, y + k * (H + E), 330, H, "appareil", a)); L.append((420, cy, 490, y + k * (H + E) + H / 2))
        y += h + G
    cy = sum(centres) / len(centres) if centres else 50
    B.append((20, cy - 28, 170, 56, "pc", socket.gethostname())); L += [(190, cy, 250, c) for c in centres]
    return B, L, 840, max(120, y)


class Scanner(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="fr.xiii.scanip", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE); self.apps = []; self.choix = None; self.stop = False

    def do_command_line(self, cl):
        self.activate()
        if "--plan" in cl.get_arguments(): self.volet.aller("plan")
        return 0

    def do_activate(self):
        if getattr(self, "win", None): self.win.present(); return
        preparer()
        self.win = Gtk.ApplicationWindow(application=self, title="Appareils du réseau"); self.win.set_default_size(1180, 720)
        self.volet = Volet("Scanner IP", "Les appareils de votre réseau, comme Advanced IP Scanner")
        self.volet.ajouter("analyse", "radar", "Analyse", self.p_analyse())
        self.volet.ajouter("plan", "network", "Plan", self.p_plan(), rappel=self.remplir_plan)
        self.volet.ajouter("favoris", "star", "Favoris", self.p_favoris(), rappel=self.remplir_favoris)
        self.win.set_child(self.volet.racine); self.volet.aller("analyse"); self.win.present()
        GLib.timeout_add(400, lambda: (self.analyser(), False)[1])      # première analyse dès l'ouverture

    # -------------------------------------------------------------- analyse
    def p_analyse(self):
        v = boite(True, 10, margin_start=16, margin_end=16, margin_top=16, margin_bottom=16)
        h = boite(False, 8)
        self.plage = Gtk.Entry(text=N.plage_par_defaut(), hexpand=True, placeholder_text="ex. 192.168.1.1-254, 10.0.0.0/24")
        self.plage.connect("activate", lambda *_: self.analyser()); h.append(self.plage)
        self.b_go = bouton("Analyser", "radar", "pilule", rappel=self.analyser); h.append(self.b_go)
        h.append(bouton(None, "download", "plat", tip="Exporter en CSV", rappel=self.exporter))
        v.append(h)
        self.barre = Gtk.ProgressBar(); v.append(self.barre)
        self.filtre = Gtk.SearchEntry(placeholder_text="Filtrer (nom, IP, fabricant, service…)"); self.filtre.connect("search-changed", lambda *_: self.remplir()); v.append(self.filtre)
        en = boite(False, 8, margin_start=12, margin_end=12)
        for t, l in (("", 26), ("Nom", 0), ("IP", 120), ("Fabricant", 200), ("MAC", 140), ("Services", 220)):
            x = label(t, "petit", "attenue")
            if l: x.set_size_request(l, -1)
            else: x.set_hexpand(True)
            en.append(x)
        v.append(en)
        sc = Gtk.ScrolledWindow(vexpand=True); self.liste = boite(True, 0); sc.set_child(self.liste); v.append(sc)
        self.detail = boite(False, 8, "carte"); self.detail.set_visible(False); v.append(self.detail)
        self.resume = label("Appuyez sur « Analyser ». Les appareils qui ne répondent pas au ping mais sont connus du réseau apparaissent aussi.", "petit", "attenue", wrap=True); v.append(self.resume)
        return v

    def analyser(self):
        if self.b_go.get_sensitive() is False: return
        self.b_go.set_sensitive(False); self.stop = False; self.barre.set_fraction(0); self.resume.set_text("Analyse en cours…")
        plage = self.plage.get_text()
        def prog(f, t): GLib.idle_add(lambda: (self.barre.set_fraction(min(1, f / max(1, t))), False)[1])
        def fini(r):
            self.b_go.set_sensitive(True); self.barre.set_fraction(1)
            if isinstance(r, Exception): self.resume.set_text("Analyse impossible : %s" % r); return
            self.apps = r; self.remplir(); self.remplir_plan()
        if S.DEMO:
            demo = [{"ip": "192.168.1.%d" % k, "mac": m, "nom": n, "fabricant": f, "ports": p, "services": [], "marque": mq, "type": t, "nas": t == "NAS", "web": ""}
                    for k, m, n, f, p, mq, t in ((1, "34:27:92:aa:01:02", "freebox", "Freebox SAS", [80, 443], "Freebox", "Appareil web"),
                                                 (12, "00:11:32:bb:02:03", "DS920", "Synology Incorporated", [445, 5000, 5001, 22], "Synology", "NAS"),
                                                 (20, "7c:2e:0d:cc:04:05", "ATEM-Mini-Pro", "Blackmagic Design", [9910], "Blackmagic", "Mélangeur / Blackmagic"),
                                                 (31, "24:4b:fe:dd:05:06", "regie-pc", "ASUSTek COMPUTER INC.", [22, 445, 3389], "", "Ordinateur"),
                                                 (40, "00:08:9b:ee:06:07", "TS-453D", "ICP Electronics Inc.", [445, 8080, 2049], "QNAP", "NAS"),
                                                 (55, "3c:2a:f4:ff:07:08", "imprimante-bureau", "Brother Industries, LTD.", [80, 631], "", "Imprimante"))]
            GLib.timeout_add(600, lambda: (fini(demo), False)[1]); return
        S.en_fond(lambda: N.analyser(plage, prog, arreter=lambda: self.stop), fini)

    def remplir(self):
        vider(self.liste); q = self.filtre.get_text().lower()
        L = [a for a in self.apps if not q or q in json.dumps(a, default=list).lower()]
        for a in L:
            r = boite(False, 8, "ligne-tab")
            if self.choix is a: r.add_css_class("choisi")
            r.append(ico(ICONES.get(a["type"], "cpu"), 18, "c" if a.get("nas") else "t"))
            col = boite(True, 0, hexpand=True); col.append(label(a["nom"] or a["ip"], "gras", ellipsize=True))
            col.append(label(a["type"] + (" · " + a["marque"] if a.get("marque") else ""), "petit", "attenue", ellipsize=True)); r.append(col)
            for t, l in ((a["ip"], 120), (a.get("fabricant", ""), 200), (a.get("mac", "").upper(), 140),
                         (", ".join(N.PORTS.get(p, str(p)).split(" (")[0] for p in a.get("ports", [])[:4]), 220)):
                x = label(t, "petit", "chiffre" if t == a["ip"] or ":" in t else "", ellipsize=True); x.set_size_request(l, -1); r.append(x)
            g = Gtk.GestureClick(); g.connect("released", lambda *_x, a=a: self.choisir(a)); r.add_controller(g)
            g2 = Gtk.GestureClick(button=3); g2.connect("released", lambda *_x, a=a, r=r: (self.choisir(a), popover_menu(r, self.actions(a)))); r.add_controller(g2)
            self.liste.append(r)
        nas = sum(1 for a in self.apps if a.get("nas"))
        self.resume.set_text("%d appareil(s) trouvé(s)%s." % (len(self.apps), (" dont %d NAS" % nas) if nas else ""))

    def actions(self, a):
        ip, p = a["ip"], set(a.get("ports", []))
        L = []
        for pt, sch in ((443, "https"), (5001, "https"), (80, "http"), (5000, "http"), (8080, "http"), (8443, "https")):
            if pt in p: L.append(("globe", "Ouvrir la page web (%d)" % pt, lambda sch=sch, pt=pt: S.detacher(["xdg-open", "%s://%s:%d/" % (sch, ip, pt)])))
        if 445 in p or 139 in p: L.append(("folder-open", "Ouvrir les partages", lambda: S.detacher(["thunar", "smb://%s/" % ip])))
        if a.get("nas"): L.append(("hard-drive", "Connecter comme lecteur réseau", lambda: S.detacher(["xiii-lecteurs", "--ajouter", ip])))
        if 22 in p: L.append(("terminal", "SSH (terminal)", lambda: S.detacher(["foot", "--app-id=fr.xiii.terminal", "ssh", ip])))
        if 3389 in p: L.append(("monitor", "Bureau à distance (RDP)", lambda: S.detacher(["remmina", "-c", "rdp://" + ip] if shutil.which("remmina") else ["xdg-open", "rdp://" + ip])))
        if 5900 in p: L.append(("monitor", "VNC", lambda: S.detacher(["remmina", "-c", "vnc://" + ip] if shutil.which("remmina") else ["xdg-open", "vnc://" + ip])))
        if 21 in p: L.append(("folder", "FTP", lambda: S.detacher(["thunar", "ftp://" + ip])))
        if L: L.append(None)
        if a.get("mac") and not N.fabricant(a["mac"]).startswith("Adresse"): L.append(("power", "Réveiller (Wake-on-LAN)", lambda: (wol(a["mac"]), S.detacher(["notify-send", "-a", "Scanner IP", "Réveil envoyé à " + (a["nom"] or ip)]))))
        L.append(("copy", "Copier l'adresse IP", lambda: Gdk.Display.get_default().get_clipboard().set_text(ip)))
        if a.get("mac"): L.append(("copy", "Copier l'adresse MAC", lambda: Gdk.Display.get_default().get_clipboard().set_text(a["mac"].upper())))
        L.append(("star", "Ajouter aux favoris", lambda: self.favori(a)))
        la = any(x["ip"] == ip for x in V.liste())
        L.append(("bell-off" if la else "bell", "Ne plus surveiller" if la else "Surveiller (prévenir s'il ne répond plus)", lambda: self.surveiller(a)))
        return L

    def choisir(self, a):
        self.choix = a; self.remplir(); vider(self.detail); self.detail.set_visible(True)
        self.detail.append(ico(ICONES.get(a["type"], "cpu"), 32, "c"))
        col = boite(True, 2, hexpand=True); col.append(label(a["nom"] or a["ip"], "gras"))
        col.append(label("%s · %s · %s" % (a["ip"], a.get("mac", "").upper() or "MAC inconnue", a.get("fabricant") or "fabricant inconnu"), "petit", "attenue", wrap=True))
        if a.get("web"): col.append(label("Page web : " + a["web"][:80], "petit", "attenue", ellipsize=True))
        col.append(label("Services : " + (", ".join(N.PORTS.get(p, str(p)) for p in a.get("ports", [])) or "aucun service ouvert détecté"), "petit", wrap=True))
        self.detail.append(col)
        bx = boite(False, 6, valign=Gtk.Align.CENTER)
        for ic, t, fn in [x for x in self.actions(a) if x][:4]: bx.append(bouton(t, ic, "fantome", taille=14, rappel=fn))
        self.detail.append(bx)

    # -------------------------------------------------------------- plan
    def p_plan(self):
        v = boite(True, 10, margin_start=16, margin_end=16, margin_top=16, margin_bottom=16)
        h = boite(False, 8); self.l_plan = label("", "attenue", hexpand=True, wrap=True, xalign=0); h.append(self.l_plan)
        h.append(bouton("Actualiser", "refresh-cw", "fantome", rappel=self.analyser)); h.append(bouton("Exporter en PDF", "download", "fantome", rappel=self.exporter_plan)); v.append(h)
        self.toile = Gtk.DrawingArea(halign=Gtk.Align.CENTER, valign=Gtk.Align.START); self.toile.set_draw_func(lambda _a, cr, w, h_: self.dessiner(cr)); self.toile.update_property([Gtk.AccessibleProperty.LABEL], ["Plan du réseau"])
        g = Gtk.GestureClick(button=0)
        def clic(g_, _n, x, y):
            a = next((c for bx, by, w, h_, s_, c in arbre(self.plan())[0] if s_ == "appareil" and bx <= x <= bx + w and by <= y <= by + h_), None)
            if a:
                pop = popover_menu(self.toile, self.actions(a)); r = Gdk.Rectangle(); r.x, r.y, r.width, r.height = int(x), int(y), 1, 1
                if pop: pop.set_pointing_to(r)
        g.connect("released", clic); self.toile.add_controller(g)
        sc = Gtk.ScrolledWindow(vexpand=True); sc.set_child(self.toile); v.append(sc)
        v.append(label("Cliquez sur un appareil pour l'ouvrir, le réveiller ou le surveiller. Les appareils surveillés portent un point : vert, il répond ; rouge, il ne répond plus.", "petit", "attenue", wrap=True))
        GLib.timeout_add_seconds(5, lambda: (self.toile.queue_draw(), True)[1]); return v

    def plan(self):
        """Appareils vus à la dernière analyse, et ceux qu'on surveille même s'ils sont éteints."""
        vus = {a["ip"] for a in self.apps}; A = self.apps + [dict(x, ports=[], type=x.get("type") or "Appareil", fabricant="") for x in V.liste() if x["ip"] not in vus]
        return prises(A, [("enp3s0", "192.168.1.42/24")] if S.DEMO else N.interfaces_reseau())

    def remplir_plan(self):
        P = self.plan(); n = sum(len(x[2]) for x in P); _b, _l, w, h = arbre(P); self.toile.set_content_width(w); self.toile.set_content_height(int(h)); self.toile.queue_draw()
        self.l_plan.set_text("%d appareil%s derrière %d prise%s" % (n, "s" if n > 1 else "", len(P), "s" if len(P) > 1 else "") if P else "Ce PC n'est relié à aucun réseau.")

    def dessiner(self, cr, papier=False):
        from . import theme
        p = theme.palette(config.charger()); hexa = lambda c: tuple(int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
        clair = papier or p.get("clair"); encre, gris, fond, trait = ((.1, .1, .1), (.4, .4, .4), (1, 1, 1), (.75, .75, .75)) if clair else ((.95, .94, .91), (.65, .62, .59), (.16, .16, .16), (.35, .35, .35))
        try: accent = hexa(p["accent"])
        except (KeyError, ValueError): accent = (.94, .7, .47)
        B, L, _w, _h = arbre(self.plan()); E = V.etats(); suivis = {x["ip"] for x in V.liste()}
        cr.set_line_width(1.5); cr.set_source_rgb(*trait)
        for x1, y1, x2, y2 in L: cr.move_to(x1, y1); cr.curve_to((x1 + x2) / 2, y1, (x1 + x2) / 2, y2, x2, y2); cr.stroke()
        def texte(x, y, t, taille, coul, gras=False, maxi=300):
            cr.select_font_face("Inter", 0, 1 if gras else 0); cr.set_font_size(taille); cr.set_source_rgb(*coul)
            while t and cr.text_extents(t).width > maxi: t = t[:-2].rstrip("…") + "…"
            cr.move_to(x, y); cr.show_text(t)
        for x, y, w, h, s_, c in B:
            cr.new_sub_path(); r = 12
            for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)): cr.arc(cx, cy, r, a0 * 3.14159 / 180, (a0 + 90) * 3.14159 / 180)
            cr.close_path(); cr.set_source_rgb(*fond); cr.fill_preserve(); cr.set_source_rgb(*(accent if s_ == "pc" else trait)); cr.set_line_width(2 if s_ == "pc" else 1); cr.stroke()
            if s_ == "pc": texte(x + 14, y + 24, c, 13, encre, True, w - 28); texte(x + 14, y + 42, "ce PC", 11, gris)
            elif s_ == "prise": texte(x + 14, y + 20, c[0], 13, encre, True, w - 28); texte(x + 14, y + 37, c[1], 11, gris, maxi=w - 28)
            else:
                texte(x + 14, y + 18, c.get("nom") or c["ip"], 13, encre, True, w - 50); texte(x + 14, y + 34, " · ".join(t for t in (c["ip"], c.get("marque") or c.get("type")) if t), 11, gris, maxi=w - 50)
                if c["ip"] in suivis:
                    e = E.get(c["ip"]) or {}; cr.set_source_rgb(*((.86, .2, .2) if e.get("perdu") else (.2, .66, .33) if e else gris)); cr.arc(x + w - 18, y + h / 2, 5, 0, 6.2832); cr.fill()

    def surveiller(self, a):
        oui = V.basculer(a); self.remplir_plan()
        self.resume.set_text("%s est surveillé : une notification vous prévient s'il ne répond plus." % (a.get("nom") or a["ip"]) if oui else "%s n'est plus surveillé." % (a.get("nom") or a["ip"]))

    def exporter_plan(self):
        d = Gtk.FileDialog(title="Exporter le plan", initial_name="plan-reseau.pdf")
        def fini(dlg, res):
            try: f = dlg.save_finish(res).get_path()
            except GLib.Error: return
            self.ecrire_pdf(f)
        d.save(self.win, None, fini)

    def ecrire_pdf(self, f):
        import cairo, time
        _b, _l, w, h = arbre(self.plan()); s = cairo.PDFSurface(f, w, h + 40); cr = cairo.Context(s); cr.set_source_rgb(1, 1, 1); cr.paint(); self.dessiner(cr, True)
        cr.set_source_rgb(.4, .4, .4); cr.set_font_size(10); cr.move_to(20, h + 24); cr.show_text("Plan du réseau, %s — OS XIII" % time.strftime("%d/%m/%Y %H:%M")); s.finish()

    def exporter(self):
        d = Gtk.FileDialog(title="Exporter l'analyse", initial_name="analyse-reseau.csv")
        def fini(dlg, res):
            try: f = dlg.save_finish(res).get_path()
            except Exception: return
            with open(f, "w", newline="") as h:
                w = csv.writer(h, delimiter=";"); w.writerow(["Nom", "IP", "MAC", "Fabricant", "Type", "Marque", "Services"])
                for a in self.apps: w.writerow([a["nom"], a["ip"], a.get("mac", ""), a.get("fabricant", ""), a["type"], a.get("marque", ""), " ".join(map(str, a.get("ports", [])))])
        d.save(self.win, None, fini)

    # -------------------------------------------------------------- favoris
    def p_favoris(self):
        sc, self.v_fav = page("Favoris", "Vos appareils importants, réveillables et joignables en un clic", "star"); return sc

    def favori(self, a):
        L = [f for f in favoris() if f["ip"] != a["ip"]] + [a]
        os.makedirs(os.path.dirname(FAVORIS), exist_ok=True); config.ecrire_json(FAVORIS, L, default=list, ensure_ascii=False)

    def remplir_favoris(self):
        c = self.v_fav.get_first_child().get_next_sibling()
        while c: n = c.get_next_sibling(); self.v_fav.remove(c); c = n
        L = favoris()
        if not L: self.v_fav.append(label("Clic droit sur un appareil › « Ajouter aux favoris ».", "attenue"))
        for a in L:
            r = boite(False, 10, "reglage"); r.append(ico(ICONES.get(a.get("type"), "cpu"), 20, "c"))
            col = boite(True, 0, hexpand=True); col.append(label(a.get("nom") or a["ip"], "gras")); col.append(label("%s · %s" % (a["ip"], a.get("mac", "").upper()), "petit", "attenue")); r.append(col)
            etat = label("…", "petit", "attenue"); r.append(etat)
            S.en_fond(lambda ip=a["ip"]: N.ping(ip), lambda ok, e=etat: e.set_text("● en ligne" if ok is True else "○ hors ligne"))
            m = bouton(None, "ellipsis", "plat", rappel=None, tip="Actions"); m.connect("clicked", lambda b, a=a: popover_menu(b, self.actions(a) + [("trash-2", "Retirer des favoris", lambda a=a: self.retirer(a))])); r.append(m)
            self.v_fav.append(r)

    def retirer(self, a):
        config.ecrire_json(FAVORIS, [f for f in favoris() if f["ip"] != a["ip"]], default=list); self.remplir_favoris()

def main():
    sys.exit(Scanner().run(sys.argv))
