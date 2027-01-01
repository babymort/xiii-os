# OS XIII — Branchements : ce qui est branché sur ce PC, et si chaque appareil va à sa vraie vitesse.
#   Un lecteur de cartes USB 3 sur une prise USB 2 marche, sans rien dire, dix fois trop lentement : ici on le voit, avec ce qu'il faut faire.
#   Idée reprise de Plugged (TriptoAfsin) ; code original. Tout se lit dans /sys, sans rien changer et sans mot de passe. Marche sans Vulkan, donc aussi sur un vieux PC.
#   xiii-branchements [--texte]
# Application développée par Matthieu Lamotte.
import glob, json, os, re, struct, subprocess, sys

SYS = "/sys"
USB = {1.5: "USB 1", 12: "USB 1", 480: "USB 2", 5000: "USB 3 (5 Gbit/s)", 10000: "USB 3 (10 Gbit/s)", 20000: "USB 3 (20 Gbit/s)", 40000: "USB4 (40 Gbit/s)"}
REEL = {1.5: .1, 12: 1, 480: 38, 5000: 400, 10000: 950, 20000: 1800, 40000: 3200}          # Mo/s qu'un bon disque atteint vraiment
GENRES = {"03": ("mouse", "Souris ou clavier"), "08": ("hard-drive", "Stockage"), "0e": ("webcam", "Caméra ou acquisition"), "01": ("headphones", "Audio"), "07": ("printer", "Imprimante"), "e0": ("bluetooth", "Bluetooth"), "02": ("network", "Réseau ou série"), "0a": ("network", "Réseau ou série"), "09": ("usb", "Multiprise USB")}


def lire(*p, defaut=""):
    try: return open(os.path.join(*p), errors="replace").read().strip()
    except OSError: return defaut


def nombre(t):
    m = re.match(r"\s*([\d.]+)", t or ""); return float(m.group(1)) if m else 0


def duree_128(mo):          # le temps de vider une carte de 128 Go : plus parlant que des gigabits
    s = 128000 / mo; return "%d\u00a0min" % round(s / 60) if s < 5400 else "%d h %02d" % divmod(round(s / 60), 60)


def usb_possible(d):
    """La vitesse la plus haute que l'appareil annonce (Mbit/s). Un appareil USB 3 branché en USB 2 se présente en 2.10, mais sa fiche (BOS) dit ce qu'il sait faire."""
    v = nombre(lire(d, "speed")); ver = nombre(lire(d, "version"))
    if ver >= 3: v = max(v, 5000)
    try: b = open(os.path.join(d, "bos_descriptors"), "rb").read()
    except OSError: return v
    i = 5
    while i + 3 <= len(b) and b[i] >= 3:
        if b[i + 2] == 3: v = max(v, 5000)                                   # SuperSpeed
        elif b[i + 2] == 10 and b[i] >= 16:                                  # SuperSpeedPlus : la plus rapide des vitesses listées
            n = (struct.unpack_from("<I", b, i + 4)[0] & 31) + 1
            for k in range(n):
                if i + 16 + 4 * k > len(b): break
                a = struct.unpack_from("<I", b, i + 12 + 4 * k)[0]; v = max(v, (a >> 16) * 1000 ** ((a >> 4 & 3) - 2) if a >> 4 & 3 else 0)
        i += b[i]
    return v


def usb():
    L = []
    for d in sorted(glob.glob(SYS + "/bus/usb/devices/*")):
        n = os.path.basename(d)
        if n.startswith("usb") or ":" in n or not os.path.exists(d + "/speed"): continue
        C = {lire(i, "bInterfaceClass") for i in glob.glob(glob.escape(d) + "/" + n + ":*")}; g = next((k for k in ("08", "0e", "01", "07", "e0", "02", "0a", "03", "09") if k in C), ""); ic, genre = GENRES.get(g, ("usb", "Appareil USB"))
        v, p = nombre(lire(d, "speed")), usb_possible(d); nom = " ".join(dict.fromkeys((lire(d, "manufacturer") + " " + lire(d, "product")).split())) or "%s (%s:%s)" % (genre, lire(d, "idVendor"), lire(d, "idProduct"))
        e = dict(id="usb-" + n, icone=ic, nom=nom, genre=genre, lien=USB.get(v, "%g Mbit/s" % v), souci="", note="", prise="Prise n° " + n.split("-", 1)[1].replace(".", " › "))
        if p > v and p >= 5000 and g != "09":
            # ce qui bride : la multiprise au-dessus, ou la prise
            haut = os.path.join(os.path.dirname(d), n.rsplit(".", 1)[0]) if "." in n else ""; bride = "la multiprise USB où il est branché" if haut and nombre(lire(haut, "speed")) <= 480 else "sa prise ou de son câble"
            e["souci"] = "Il sait faire %s, mais tourne en %s à cause de %s. Essayez une prise USB bleue (ou marquée SS), directement sur le PC, avec un câble court." % (USB.get(p, "%g Gbit/s" % (p / 1000)), USB.get(v, "%g Mbit/s" % v), bride)
            if g == "08": e["souci"] += " Une carte de 128 Go prend %s au lieu de %s." % (duree_128(REEL.get(v, 38)), duree_128(REEL.get(p, 400)))
        elif g == "08" and v <= 480: e["note"] = "Ce lecteur ne dépasse pas l'USB 2 : une carte de 128 Go prend environ %s. Un lecteur USB 3 fait la même chose en quelques minutes." % duree_128(REEL[480])
        L.append(e)
    return L


def noms_pci():
    try: t = subprocess.run(["lspci", "-D", "-mm"], capture_output=True, text=True, timeout=8).stdout
    except (OSError, subprocess.TimeoutExpired): return {}
    R = {}
    for l in t.splitlines():
        m = re.findall(r'"([^"]*)"', l)
        if len(m) >= 3: R[l.split()[0]] = "%s %s" % (re.sub(r",? (Inc|Corporation|Corp|Co|Ltd|Electronics)\b\.?,?|\[.*?\]", "", m[1]).strip(), (re.search(r"\[(.+?)\]", m[2]) or [0, m[2]])[1])
    return R


def pci():
    N, L = noms_pci(), []
    for d in sorted(glob.glob(SYS + "/bus/pci/devices/*")):
        k = os.path.basename(d); c = lire(d, "class")[2:4]; cible = {"03": ("monitor", "Carte graphique"), "01": ("hard-drive", "Disque"), "02": ("network", "Réseau"), "04": ("headphones", "Audio ou acquisition vidéo"), "0c": ("usb", "Contrôleur USB")}.get(c)
        v, vm, l, lm = (nombre(lire(d, x)) for x in ("current_link_speed", "max_link_speed", "current_link_width", "max_link_width"))
        if not cible or not v or not l or l > 32: continue
        e = dict(id="pci-" + k, icone=cible[0], nom=N.get(k, cible[1]), genre=cible[1], lien="PCIe %s, %d voie%s" % (generation(v), l, "s" if l > 1 else ""), souci="", note="", prise="Dans le PC")
        haut = os.path.join(os.path.dirname(os.path.realpath(d))); pv, pl = nombre(lire(haut, "max_link_speed")), nombre(lire(haut, "max_link_width")); dv, dl = min(vm, pv) if pv else vm, min(lm, pl) if pl and pl < 33 else lm
        if l < dl: e["souci"] = "%d voies sur %d : la carte est peut-être mal enfoncée, ou le connecteur partagé avec un autre. PC éteint, retirez-la et remettez-la." % (l, dl)
        elif v < dv and c in ("03", "02"): e["note"] = "Au repos, le lien ralentit pour économiser. C'est normal."
        elif v < dv: e["souci"] = "PCIe %s au lieu de %s, alors que le connecteur le permet. Un réglage du BIOS (« PCIe speed : Auto ») le corrige souvent." % (generation(v), generation(dv))
        elif vm > dv or lm > dl: e["note"] = "L'appareil sait faire mieux (PCIe %s, %d voies), ce PC s'arrête là. Rien à corriger." % (generation(vm), lm)
        L.append(e)
    return L


def generation(v): return {2.5: "1.0", 5: "2.0", 8: "3.0", 16: "4.0", 32: "5.0", 64: "6.0"}.get(v, "%g GT/s" % v)


def sata():
    L = []
    for b in sorted(glob.glob(SYS + "/block/sd*")):
        r = os.path.realpath(b); m = re.search(r"/ata(\d+)/", r)
        if not m: continue
        k = glob.glob(SYS + "/class/ata_link/link%s" % m[1]); v, port = (nombre(lire(k[0], x)) if k else 0 for x in ("sata_spd", "hw_sata_spd_limit")); ssd = lire(b, "queue/rotational") == "0"
        e = dict(id="sata-" + os.path.basename(b), icone="hard-drive", nom=lire(b, "device/model") or os.path.basename(b), genre="SSD" if ssd else "Disque dur", lien="SATA %g Gbit/s" % v if v else "SATA", souci="", note="", prise="Dans le PC")
        if ssd and v and v < 6:
            if port > v: e["souci"] = "SSD à %g Gbit/s sur un port qui fait %g Gbit/s. Changez le câble, ou débranchez-le et rebranchez-le." % (v, port)
            else: e["note"] = "Ce port s'arrête à %g Gbit/s. Le SSD reste bien plus rapide qu'un disque dur ; s'il y a un autre emplacement dans le PC, essayez-le." % v
        L.append(e)
    return L


def reseau():
    L = []
    for d in sorted(glob.glob(SYS + "/class/net/*")):
        n = os.path.basename(d)
        if not os.path.exists(d + "/device") or lire(d, "type") != "1" or os.path.exists(d + "/wireless"): continue
        v = nombre(lire(d, "speed")) if lire(d, "operstate") == "up" else 0
        e = dict(id="net-" + n, icone="ethernet-port", nom="Prise réseau " + n, genre="Ethernet", lien="%g Gbit/s" % (v / 1000) if v >= 1000 else "%g Mbit/s" % v if v else "Rien de branché", souci="", note="", prise="Dans le PC"); L.append(e)
        if not v: continue
        try: t = subprocess.run(["/usr/sbin/ethtool", n], capture_output=True, text=True, timeout=5).stdout.split("Advertised link modes")[0]
        except (OSError, subprocess.TimeoutExpired): t = ""
        p = max([int(x) for x in re.findall(r"(\d+)base", t)] or [v]); err = sum(nombre(lire(d, "statistics", x)) for x in ("rx_crc_errors", "rx_frame_errors"))
        if lire(d, "duplex") == "half": e["souci"] = "Le lien ne parle que dans un sens à la fois (half duplex). Remettez le switch en réglage automatique, puis changez le câble."
        elif v < 1000 <= p: e["souci"] = "100 Mbit/s alors que la prise fait %g Gbit/s. C'est presque toujours le câble : il lui manque un fil. Prenez un câble Cat 5e ou mieux, puis un autre port du switch." % (p / 1000)
        elif err > 50: e["souci"] = "%d trames abîmées depuis le démarrage : câble ou connecteur fatigué." % err
        elif v < p: e["note"] = "La prise sait faire %g Gbit/s ; l'autre bout s'arrête à %g." % (p / 1000, v / 1000)
    return L


def ecrans():
    try: E = json.loads(subprocess.run(["wlr-randr", "--json"], capture_output=True, text=True, timeout=5).stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired): return []
    L = []
    for s in E:
        a = next((m for m in s.get("modes") or [] if m.get("current")), None)
        if not s.get("enabled") or not a: continue
        m = max(x["refresh"] for x in s["modes"] if (x["width"], x["height"]) == (a["width"], a["height"]))
        e = dict(id="ecran-" + s["name"], icone="monitor", nom=(" ".join(x for x in (s.get("make"), s.get("model")) if x and x != "Unknown") or s["name"]), genre="Écran", lien="%d × %d à %d Hz" % (a["width"], a["height"], round(a["refresh"])), souci="", note="", prise=s["name"])
        if m > a["refresh"] + 5: e["souci"] = "Cet écran sait afficher %d images par seconde, il est réglé sur %d. À changer dans Paramètres › Affichage." % (round(m), round(a["refresh"])); e["page"] = "affichage"
        L.append(e)
    return L


def tout():
    L = []
    for f in (usb, sata, pci, reseau, ecrans):
        try: L += f()
        except Exception as x: print("[xiii] branchements,", f.__name__, ":", x, file=sys.stderr)
    return L


def main():
    if "--texte" in sys.argv:
        for e in tout(): print("%s %s · %s · %s%s" % ("!" if e["souci"] else " ", e["nom"], e["genre"], e["lien"], "\n    " + (e["souci"] or e["note"]) if e["souci"] or e["note"] else ""))
        return
    import gi; gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, GLib
    from . import systeme as S
    from .appli import preparer, page
    from .ui import boite, bouton, label, vider, etat_vide
    from .parametres_commun import reglage, groupe_titre
    app = Gtk.Application(application_id="fr.xiii.branchements"); E = {"vu": None}
    FAMILLES = (("Sur les prises USB", "usb-"), ("Disques", "sata-"), ("Dans le PC", "pci-"), ("Réseau", "net-"), ("Écrans", "ecran-"))
    def activer(a):
        if a.get_active_window(): a.get_active_window().present(); return
        preparer(); w = Gtk.ApplicationWindow(application=a, title="Branchements", default_width=860, default_height=680); w.add_css_class("parametres")
        sc, v = page("Branchements", "Ce qui est branché, et si chaque appareil va à sa vraie vitesse", "plug" if os.path.exists("/usr/share/xiii/lucide/plug.svg") else "usb"); w.set_child(sc); corps = boite(True, 8); v.append(corps)
        def montrer(L):
            if isinstance(L, Exception) or L == E["vu"]: return
            E["vu"] = L; vider(corps); mal = [e for e in L if e["souci"]]
            if not L: corps.append(etat_vide("usb", "Rien à montrer", "Ce PC ne laisse pas lire ses branchements (machine virtuelle ?).")); return
            if mal: corps.append(groupe_titre("À corriger (%d)" % len(mal)))
            for e in mal: corps.append(reglage(e["icone"], "%s · %s" % (e["nom"], e["lien"]), e["souci"], droite=bouton("Régler", None, "fantome", rappel=lambda p=e["page"]: S.detacher(["xiii-parametres", "--page", p])) if e.get("page") else None))
            if not mal: corps.append(reglage("check", "Tout va à sa vraie vitesse", "%d appareils regardés" % len(L)))
            for t, pre in FAMILLES:
                X = [e for e in L if e["id"].startswith(pre) and not e["souci"]]
                if not X: continue
                corps.append(groupe_titre(t))
                for e in X: corps.append(reglage(e["icone"], e["nom"], " · ".join(x for x in (e["genre"], e["prise"], e["note"]) if x), droite=label(e["lien"], "petit", "attenue")))
        def relire():
            if not w.get_visible() and E["vu"] is not None and not w.get_mapped(): return True
            S.en_fond(tout, montrer); return True
        relire(); GLib.timeout_add_seconds(4, relire); w.present()
    app.connect("activate", activer); sys.exit(app.run([]))


if __name__ == "__main__": main()
