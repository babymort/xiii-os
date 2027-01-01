# OS XIII — Paramètres : Wi-Fi, Ethernet, VPN, partage, interfaces, réseau de plateau, Duo, Tailscale.
# Application développée par Matthieu Lamotte.
from .parametres_commun import *

class PagesReseau:
    # ================================================================== RÉSEAU
    def p_reseau(self, c, cle):
        e = S.etat_reseau()
        h = boite(False, 16, "hero")
        h.append(ico("ethernet-port" if e["type"] == "ethernet" else icone_wifi(e["signal"]) if e["type"] else "wifi-off", 40, "c"))
        v = boite(True, 2, valign=Gtk.Align.CENTER, hexpand=True)
        v.append(label(e["nom"] or "Non connecté", "hero-grand")); v.append(label(("Connecté · " + e["ip"]) if e["type"] else "Aucune connexion Internet", "attenue"))
        h.append(v); c.append(h)
        for p in PAGES:
            if p[3] == "reseau": c.append(reglage(p[2], p[1], p[4], clic=lambda k=p[0]: self.aller(k)))
        c.append(reglage("plane", "Mode avion", "Coupe le Wi-Fi et le Bluetooth", droite=interrupteur(e["avion"], lambda on: S.en_fond(S.mode_avion, lambda _: self.aller("reseau", False), on))))
        c.append(reglage("settings-2", "Paramètres réseau avancés", "IP fixe, DNS, proxy, 802.1X…", clic=lambda: S.detacher("nm-connection-editor")))

    def p_wifi(self, c, cle):
        on = S.wifi_actif()
        c.append(reglage("wifi", "Wi-Fi", "", droite=interrupteur(on, lambda v: S.en_fond(S.wifi_activer, lambda _: self.aller("wifi", False), v))))
        if not on: return
        e = S.etat_reseau()
        if e["type"] == "wifi":
            c.append(groupe_titre("Réseau actuel"))
            dr = boite(False, 6)
            dr.append(bouton("QR code / mot de passe", "qr-code", "fantome", taille=14, rappel=lambda: self.qr_wifi(e["nom"])))
            dr.append(bouton("Déconnecter", None, "plat", rappel=lambda: S.en_fond(S.wifi_deconnecter, lambda _: self.aller("wifi", False))))
            c.append(reglage(icone_wifi(e["signal"]), e["nom"], "Connecté · %s · signal %d %%" % (e["ip"], e["signal"]), droite=dr))
        cartes = S.cartes_wifi()
        carte = getattr(self, "_carte_wifi", None)
        if carte not in [k["dev"] for k in cartes]: carte = None
        if len(cartes) > 1:
            # XIII Duo : chaque carte Wi-Fi peut être sur son propre réseau
            c.append(groupe_titre("Cartes Wi-Fi"))
            c.append(info("Plusieurs cartes Wi-Fi : choisissez la carte, puis le réseau. Chaque carte garde son réseau (par exemple la carte interne sur la box, la clé USB sur le partage 4G) et XIII Duo les utilise ensemble."))
            for k in cartes:
                c.append(reglage("usb" if k["usb"] and os.path.exists(theme.LUCIDE + "/usb.svg") else "wifi", "%s · %s" % (k["nom"], k["dev"]),
                                 ("Connectée à « %s »" % k["connexion"]) if k["connexion"] else k["etat"].capitalize(),
                                 droite=bouton("Choisir son réseau" if carte != k["dev"] else "Carte choisie", None if carte != k["dev"] else "check", "fantome",
                                               rappel=lambda d=k["dev"]: (setattr(self, "_carte_wifi", d), self.aller("wifi", False)))))
            if not carte: carte = cartes[0]["dev"]; self._carte_wifi = carte
        c.append(groupe_titre("Réseaux disponibles" + ((" pour " + next(k["nom"] for k in cartes if k["dev"] == carte) + " (" + carte + ")") if len(cartes) > 1 else "")))
        zone = boite(True, 3); c.append(zone); zone.append(Gtk.Spinner(spinning=True, halign=Gtk.Align.START))
        def rendu(L):
            vider(zone)
            if isinstance(L, Exception) or not L: zone.append(info("Aucun réseau trouvé.")); return
            for n in L:
                if n["actif"]: continue
                b = bouton("Se connecter", None, "fantome")
                b.connect("clicked", lambda _b, n=n: self.connecter(n, carte if len(cartes) > 1 else None))
                c2 = reglage(icone_wifi(n["signal"]), n["ssid"], ("Enregistré · " if n["connu"] else "") + (n["secu"] or "Ouvert") + " · %d %%" % n["signal"], droite=b)
                zone.append(c2)
        S.en_fond(S.reseaux_wifi, rendu, True, carte if len(cartes) > 1 else None)
        c.append(groupe_titre("Réseaux connus"))
        connus = [l.split(":")[0] for l in S.out(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show"]).splitlines() if l.endswith("802-11-wireless")] if not S.DEMO else ["Studio-XIII", "Plateau-B"]
        for n in connus:
            c.append(reglage("wifi", n, "Enregistré", droite=bouton("Oublier", None, "plat", rappel=lambda n=n: S.en_fond(S.wifi_oublier, lambda _: self.aller("wifi", False), n))))
        c.append(reglage("plus", "Ajouter un réseau masqué ou avancé", "", clic=lambda: S.detacher("nm-connection-editor")))

    def connecter(self, n, carte=None):
        fin = lambda r: (self.toast(("Connecté" + (" avec " + carte if carte else "")) if not isinstance(r, Exception) and r[0] else "Échec de la connexion"), self.aller("wifi", False))
        if n["secu"] and not n["connu"]:
            demander(self.win, "Se connecter à « %s »" % n["ssid"], "Mot de passe du réseau", "",
                     lambda mdp: S.en_fond(S.wifi_connecter, fin, n["ssid"], mdp, carte), secret=True)
        else:
            S.en_fond(S.wifi_connecter, fin, n["ssid"], None, carte)

    def qr_wifi(self, ssid):
        mdp = "motdepasse-demo" if S.DEMO else S.out(["nmcli", "-s", "-g", "802-11-wireless-security.psk", "connection", "show", ssid])
        chemin = os.path.join(GLib.get_user_cache_dir(), "xiii", "wifi-qr.png"); os.makedirs(os.path.dirname(chemin), exist_ok=True)
        esc = lambda s: re.sub(r'([\\;,:"])', r"\\\1", s)
        S.sh(["qrencode", "-o", chemin, "-s", "10", "-m", "2", "WIFI:T:%s;S:%s;P:%s;;" % ("WPA" if mdp else "nopass", esc(ssid), esc(mdp))])
        d = Gtk.Window(transient_for=self.win, modal=True, title="Partager « %s »" % ssid, default_width=420); d.add_css_class("parametres")
        v = boite(True, 12, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24)
        v.append(label("Partager le Wi-Fi", "page-titre"))
        v.append(label("Scannez ce code avec un téléphone pour rejoindre « %s »." % ssid, "attenue", wrap=True))
        if os.path.exists(chemin):
            v.append(vignette(chemin, 300, 300, couvrir=False))
        else:
            v.append(info("Générateur de QR code indisponible."))
        r = boite(False, 8); r.append(label("Mot de passe :", "attenue")); r.append(label(mdp or "(réseau ouvert)", "mono", "accent", selectable=True)); v.append(r)
        v.append(bouton("Fermer", None, "pilule", rappel=d.close)); d.set_child(v); d.present()

    def p_ethernet(self, c, cle):
        L = [i for i in S.details_interfaces() if i["type"] == "ethernet"]
        if not L: c.append(info("Aucun port Ethernet sur cet ordinateur.")); return
        for i in L:
            c.append(groupe_titre(i["dev"]))
            c.append(reglage("ethernet-port", "État", None, droite=label(i["etat"] + (" · " + i["conn"] if i["conn"] else ""), "attenue")))
            for k, n in (("ip", "Adresse IPv4"), ("passerelle", "Passerelle"), ("dns", "Serveur DNS"), ("mac", "Adresse physique (MAC)")):
                c.append(reglage(None, n, None, droite=label(i[k] or "—", "mono", selectable=True)))
        for i in L:
            c.append(reglage("settings-2", "Régler %s (IP fixe, rôle Internet…)" % i["dev"], "", clic=lambda d=i["dev"]: (setattr(self, "iface_sel", d), self.aller("iface"))))

    def p_vpn(self, c, cle):
        L = S.vpns()
        def importer(chemins):
            for p in chemins:
                S.en_fond(S.vpn_importer, lambda r, p=p: (self.toast(("VPN « %s » ajouté" % r[1]) if not isinstance(r, Exception) and r[0] else "Import impossible : " + (str(r) if isinstance(r, Exception) else r[1])), self.aller("vpn", False)), p)
        def choisir():
            d = Gtk.FileDialog(title="Fichier VPN (.conf WireGuard, .ovpn OpenVPN)")
            f = Gtk.FileFilter(); f.set_name("Configurations VPN"); [f.add_pattern(x) for x in ("*.conf", "*.ovpn", "*.CONF", "*.OVPN")]
            fl = Gio.ListStore.new(Gtk.FileFilter); fl.append(f); d.set_filters(fl)
            d.open(self.win, None, lambda dd, res: (lambda g: importer([g.get_path()]) if g else None)(self._fin_fichier(dd, res)))
        zone = boite(True, 6, "carte", margin_bottom=8); zone.set_size_request(-1, 110)
        zone.append(ico("shield", 30, "c")); zone.append(label("Déposez ici un fichier .conf (WireGuard) ou .ovpn (OpenVPN)", "gras", xalign=0.5))
        zone.append(label("fourni par votre box, votre NAS ou votre entreprise — ou", "attenue", "petit", xalign=0.5))
        bx = boite(False, 8, halign=Gtk.Align.CENTER); bx.append(bouton("Choisir un fichier…", "folder-open", "pilule", rappel=choisir)); zone.append(bx)
        dt = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        dt.connect("drop", lambda t, v, x, y: (importer([g.get_path() for g in v.get_files() if g.get_path()]), True)[1]); zone.add_controller(dt)
        c.append(zone)
        c.append(reglage("shield", "Tailscale", "Joindre le NAS du bureau ou la maison de partout, sans réglage de box", clic=lambda: self.aller("tailscale")))
        c.append(reglage("plus", "Créer une connexion VPN à la main", "Réglages avancés", droite=bouton("Créer", None, "fantome", rappel=lambda: S.detacher("nm-connection-editor"))))
        if not L: c.append(info("Aucun VPN configuré."))
        for v in L:
            c.append(reglage("shield", v["nom"], "Connecté" if v["actif"] else "Déconnecté",
                             droite=interrupteur(v["actif"], lambda on, n=v["nom"]: S.en_fond(S.vpn_basculer, lambda _: self.aller("vpn", False), n, on))))

    def _fin_fichier(self, d, res):
        try: return d.open_finish(res)
        except GLib.Error: return None

    def p_partage(self, c, cle):
        """Partage de connexion en un clic : point d'accès Wi-Fi + QR code à scanner."""
        nom0 = self.cfg.get("partage_nom") or "XIII-" + os.uname().nodename[:12]
        mdp0 = self.cfg.get("partage_mdp") or "xiii" + str(abs(hash(os.uname().nodename)) % 100000).zfill(5)
        nom = Gtk.Entry(text=nom0); mdp = Gtk.PasswordEntry(show_peek_icon=True); mdp.set_text(mdp0)
        actif = S.DEMO and getattr(self, "_partage_demo", False) or (not S.DEMO and "Hotspot" in S.out(["nmcli", "-t", "-f", "NAME", "connection", "show", "--active"]))
        cartes = S.cartes_wifi(); e = S.etat_reseau()
        h = boite(False, 16, "hero"); h.append(ico("radio-tower", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Partage de connexion", "hero-grand"))
        v.append(label(("Actif · « %s »" % nom0) if actif else "Transformez cet ordinateur en point d'accès Wi-Fi", "attenue")); h.append(v)
        def basculer(on):
            if len(mdp.get_text()) < 8: self.toast("Mot de passe : 8 caractères minimum"); return
            self.regler(partage_nom=nom.get_text().strip() or nom0, partage_mdp=mdp.get_text())
            if S.DEMO: self._partage_demo = on
            ch = getattr(self, "_partage_carte", None) or (cartes[-1]["dev"] if len(cartes) > 1 else None)
            S.en_fond(S.point_acces, lambda r: (self.toast(("Point d'accès actif — scannez le QR code" if on else "Point d'accès arrêté") if not isinstance(r, Exception) and r[0]
                                                            else "Impossible : " + (str(r) if isinstance(r, Exception) else r[1])[:120]), self.aller("partage", False)),
                      nom.get_text().strip() or nom0, mdp.get_text(), on, ch)
        h.append(bouton("Arrêter" if actif else "Partager en un clic", "wifi" if not actif else "wifi-off", "pilule", rappel=lambda: basculer(not actif)))
        c.append(h)
        if actif:
            # QR code : les téléphones se connectent en le scannant
            chemin = os.path.join(GLib.get_user_cache_dir(), "xiii", "partage-qr.png"); os.makedirs(os.path.dirname(chemin), exist_ok=True)
            esc = lambda x: re.sub(r'([\\;,:"])', r"\\\1", x)
            S.sh(["qrencode", "-o", chemin, "-s", "9", "-m", "2", "WIFI:T:WPA;S:%s;P:%s;;" % (esc(nom0), esc(mdp0))])
            q = boite(False, 18, "carte", margin_top=8)
            if os.path.exists(chemin): q.append(vignette(chemin, 220, 220, couvrir=False))
            t = boite(True, 6, valign=Gtk.Align.CENTER)
            t.append(label("Scannez pour vous connecter", "gras")); t.append(label("Réseau : " + nom0, "mono")); t.append(label("Mot de passe : " + mdp0, "mono", selectable=True))
            t.append(label("Appareil photo du téléphone → toucher la notification Wi-Fi.", "attenue", "petit", wrap=True)); q.append(t); c.append(q)
        c.append(groupe_titre("Réglages"))
        src = "câble" if e.get("ethernet") else ("Wi-Fi « %s »" % e["nom"] if e.get("type") == "wifi" else "aucune connexion")
        c.append(reglage("globe", "Connexion partagée", "Internet de cet ordinateur : " + src + (". Avec une seule carte Wi-Fi, partager le Wi-Fi coupe la connexion Wi-Fi actuelle : branchez un câble, un téléphone en USB ou une clé Wi-Fi." if len(cartes) < 2 and e.get("type") == "wifi" else "")))
        if len(cartes) > 1:
            ch = getattr(self, "_partage_carte", None) or cartes[-1]["dev"]
            c.append(reglage("wifi", "Carte qui diffuse", "L'autre carte garde sa connexion à Internet",
                             droite=deroulant([(k["dev"], "%s · %s" % (k["nom"], k["dev"])) for k in cartes], ch, lambda d: setattr(self, "_partage_carte", d), 260)))
        c.append(reglage("radio-tower", "Nom du réseau", None, droite=dim(nom, 260)))
        c.append(reglage("lock", "Mot de passe (8 caractères minimum)", None, droite=dim(mdp, 260)))

    # ------------------------------------------------------------------ Réseau XIII (phase 10)
    def p_interfaces(self, c, cle):
        from . import reseau as R
        L = R.interfaces() if not S.DEMO else R.interfaces()
        sortie = R.route_defaut() if not S.DEMO else "wlan0"
        d = R.duo_etat()
        h = boite(False, 16, "hero"); h.append(ico("network", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Interfaces réseau", "hero-grand"))
        v.append(label("Sortie Internet : " + ("XIII Duo (%s)" % " + ".join(d.get("actifs", [])) if sortie == "duo" else (sortie or "aucune")), "attenue")); h.append(v); c.append(h)
        c.append(info("Chaque connexion se règle séparément : par exemple le câble en IP fixe pour piloter la régie, et le Wi-Fi en automatique pour garder Internet, en même temps."))
        c.append(groupe_titre("Interfaces"))
        self._trafic = {}; self._lab_trafic = {}
        for i in L:
            mode = {"auto": "automatique (DHCP)", "manual": "IP fixe"}.get(i["mode"], "—")
            sous = " · ".join(x for x in (i["etat"], i["connexion"], i["ip"], mode if i["uuid"] else "", ("Internet" if i["internet"] else ("réseau local seulement" if i["jamais_defaut"] else "")), i["debit"]) if x)
            r = reglage(R.ICONES.get(i["nature"], "network"), "%s · %s" % (R.NOMS.get(i["nature"], i["nature"]), i["dev"]), sous,
                        droite=self._etiquette_trafic(i["dev"]), clic=lambda dev=i["dev"]: (setattr(self, "iface_sel", dev), self.aller("iface")))
            c.append(r)
        GLib.timeout_add(1000, self._maj_trafic)
        c.append(groupe_titre("Sortie Internet"))
        choix = [("auto", "Automatique (NetworkManager choisit)")] + [(i["dev"], "%s · %s" % (R.NOMS.get(i["nature"]), i["dev"])) for i in L if i["etat"] == "connecté"]
        cur = sortie if any(k == sortie for k, _ in choix) else "auto"
        c.append(reglage("globe", "Interface utilisée pour Internet", "Les autres restent actives pour leur réseau local",
                         droite=deroulant(choix, cur, lambda k: S.en_fond(R.sortie_internet, lambda r: (self.toast("Sortie Internet réglée"), self.aller("interfaces", False)), None if k == "auto" else k), 300)))
        c.append(reglage("git-merge" if os.path.exists(theme.LUCIDE + "/git-merge.svg") else "network", "XIII Duo", "Plusieurs liens ensemble : secours automatique ou répartition", clic=lambda: self.aller("duo")))
        c.append(reglage("bookmark", "Profils réseau", "Réglages enregistrés par lieu, appliqués en un clic", clic=lambda: self.aller("profilsreseau")))
        c.append(reglage("layers", "Réseau de plateau", "Plusieurs adresses sur une même prise, routes vers d'autres réseaux, accès à distance", clic=lambda: self.aller("plateau")))
        # test de la régie
        c.append(groupe_titre("Tester un appareil"))
        r = boite(False, 8, "reglage")
        e = Gtk.Entry(placeholder_text="Adresse de la régie (ex. 192.168.10.240)", hexpand=True, text=getattr(self, "_ping_ip", ""))
        devs = [("", "Toutes interfaces")] + [(i["dev"], i["dev"]) for i in L if i["etat"] == "connecté"]
        sel = {"dev": ""}
        r.append(e); r.append(deroulant(devs, "", lambda k: sel.update(dev=k), 180))
        res = label("", "attenue")
        def tester():
            self._ping_ip = e.get_text().strip()
            if not self._ping_ip: return
            res.set_text("Test en cours…")
            S.en_fond(lambda: R.ping(self._ping_ip, sel["dev"] or None) if not S.DEMO else (True, "0.4 ms", 0),
                      lambda x: res.set_text(("✓ Répond — %s de latence%s" % (x[1], "" if not x[2] else ", %d %% de pertes" % x[2])) if x[0] else "✗ Ne répond pas (câble, adresse ou masque ?)"))
        e.connect("activate", lambda *_: tester()); r.append(bouton("Tester", None, "pilule", rappel=tester)); c.append(r); c.append(res)
        r2 = boite(False, 8, "reglage"); r2.append(label("Trouver les appareils du réseau local", "reglage-titre", hexpand=True))
        dd = {"dev": next((i["dev"] for i in L if i["etat"] == "connecté" and not i["internet"]), next((i["dev"] for i in L if i["etat"] == "connecté"), ""))}
        r2.append(deroulant([(i["dev"], i["dev"]) for i in L if i["etat"] == "connecté"] or [("", "—")], dd["dev"], lambda k: dd.update(dev=k), 180))
        zone = boite(True, 4)
        def chercher():
            vider(zone); zone.append(label("Recherche sur %s…" % dd["dev"], "attenue"))
            def fini(L2):
                vider(zone)
                if isinstance(L2, Exception) or not L2: zone.append(label("Aucun appareil trouvé.", "attenue")); return
                for ip, mac, nom, sv in L2:
                    zone.append(reglage(None, ip + ("  ·  " + nom if nom else ""), " · ".join([mac] + sv),
                                        droite=bouton("Copier", "copy", "plat", taille=14, rappel=lambda ip=ip: (Gdk.Display.get_default().get_clipboard().set_text(ip), self.toast("Copié")))))
            def trouver():         # appareils puis services de régie reconnus (vMix, HyperDeck, NDI, Companion, PTZ…)
                L2 = R.appareils(dd["dev"]) if not S.DEMO else [("192.168.10.240", "7c:2e:0d:11:22:33", "ATEM Mini Pro"), ("192.168.10.60", "00:1b:21:aa:bb:cc", "")]
                return [(ip, mac, nom, R.services(ip)) for ip, mac, nom in L2]
            S.en_fond(trouver, fini)
        r2.append(bouton("Chercher", None, "fantome", rappel=chercher)); c.append(r2); c.append(zone)

    def p_plateau(self, c, cle):
        """Plusieurs réseaux sur un seul câble : adresses en plus, routes par passerelle, partage à distance."""
        from . import reseau as R
        L = [i for i in R.interfaces() if i["nature"] in ("ethernet", "usb", "wifi") and i["etat"] == "connecté"]
        h = boite(False, 16, "hero"); h.append(ico("layers", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Réseau de plateau", "hero-grand"))
        v.append(label("Une prise, plusieurs réseaux : la régie en 192.168.10.x, les caméras en 10.0.0.x, Internet à côté.", "attenue", wrap=True)); h.append(v); c.append(h)
        c.append(info("Chaque adresse ajoutée rend visible un réseau de plus sur le même câble, sans routeur. Une route envoie un réseau précis "
                      "vers une autre passerelle : il peut y en avoir une par réseau, Internet garde la sienne."))
        if not L: c.append(info("Aucune interface connectée.")); return
        dev = getattr(self, "plateau_dev", None)
        if dev not in [i["dev"] for i in L]: dev = next((i["dev"] for i in L if i["nature"] != "wifi"), L[0]["dev"])
        c.append(reglage("ethernet-port", "Interface", None, droite=deroulant([(i["dev"], "%s · %s" % (R.NOMS.get(i["nature"], i["nature"]), i["dev"])) for i in L], dev,
                                                                              lambda k: (setattr(self, "plateau_dev", k), self.aller("plateau", False)), 260)))
        A = R.adresses(dev)
        c.append(groupe_titre("Adresses de ce PC sur cette prise"))
        for k, a in enumerate(A):
            c.append(reglage("hash", a, "adresse principale" if k == 0 else "réseau %s" % ipaddress.ip_interface(a).network,
                             droite=None if k == 0 else bouton("Retirer", None, "fantome", rappel=lambda a=a: S.en_fond(R.retirer_adresse, lambda r: (self.toast("Adresse retirée" if r[0] else "Échec : " + r[1]), self.aller("plateau", False)), dev, a))))
        r = boite(False, 8, "reglage"); e = Gtk.Entry(placeholder_text="ex. 192.168.10.50/24", hexpand=True); e.update_property([Gtk.AccessibleProperty.LABEL], ["Adresse à ajouter"])
        modeles = [("", "Modèles…"), ("192.168.10.50/24", "ATEM réglé d'usine (192.168.10.x)"), ("192.168.0.50/24", "Matériel en 192.168.0.x"),
                   ("10.0.0.50/24", "Caméras PTZ en 10.0.0.x"), ("169.254.10.50/16", "Liaison directe sans DHCP (169.254.x.x)")]
        r.append(e); r.append(deroulant(modeles, "", lambda k: k and e.set_text(k), 250))
        def ajouter():
            try: ipaddress.ip_interface(e.get_text().strip() if "/" in e.get_text() else e.get_text().strip() + "/24")
            except ValueError: self.toast("Adresse invalide (ex. 192.168.10.50/24)"); return
            S.en_fond(R.ajouter_adresse, lambda x: (self.toast("Adresse ajoutée (gardée au redémarrage)" if x[0] else "Échec : " + x[1]), self.aller("plateau", False)), dev, e.get_text().strip())
        e.connect("activate", lambda *_: ajouter()); r.append(bouton("Ajouter", "plus", "pilule", rappel=ajouter)); c.append(r)
        c.append(groupe_titre("Routes vers d'autres réseaux"))
        for n, gw in R.routes(dev):
            c.append(reglage("route", n, "par la passerelle " + gw, droite=bouton("Retirer", None, "fantome",
                     rappel=lambda n=n, gw=gw: S.en_fond(R.retirer_route, lambda x: (self.toast("Route retirée" if x[0] else "Échec : " + x[1]), self.aller("plateau", False)), dev, n, gw))))
        r = boite(False, 8, "reglage")
        en = Gtk.Entry(placeholder_text="Réseau (ex. 10.20.0.0/16)", hexpand=True); eg = Gtk.Entry(placeholder_text="Passerelle (ex. 192.168.1.254)", hexpand=True)
        en.update_property([Gtk.AccessibleProperty.LABEL], ["Réseau à joindre"]); eg.update_property([Gtk.AccessibleProperty.LABEL], ["Passerelle"])
        def route():
            try: ipaddress.ip_network(en.get_text().strip(), strict=False); ipaddress.ip_address(eg.get_text().strip())
            except ValueError: self.toast("Réseau ou passerelle invalide"); return
            S.en_fond(R.ajouter_route, lambda x: (self.toast("Route ajoutée" if x[0] else "Échec : " + x[1]), self.aller("plateau", False)), dev, en.get_text().strip(), eg.get_text().strip())
        r.append(en); r.append(eg); r.append(bouton("Ajouter", "plus", "fantome", rappel=route)); c.append(r)
        nat = next(i["nature"] for i in L if i["dev"] == dev) if dev else ""
        if nat != "wifi":
            c.append(groupe_titre("Réseau autonome, sans box"))
            la = R.autonome(dev); ea = Gtk.Entry(text=la or "192.168.10.1/24", sensitive=not la, width_chars=18); ea.update_property([Gtk.AccessibleProperty.LABEL], ["Adresse de ce PC"])
            def autonome(on):
                adr = ea.get_text().strip()
                try: ipaddress.ip_interface(adr)
                except ValueError: self.toast("Adresse invalide (ex. 192.168.10.1/24)"); self.aller("plateau", False); return
                S.en_fond(R.demarrer_autonome if on else R.arreter_autonome, lambda r: (self.toast(("Ce PC distribue les adresses" if on else "Réseau autonome arrêté") if not isinstance(r, Exception) and r[0] else "Impossible : %s" % (r if isinstance(r, Exception) else r[1])), self.aller("plateau", False)), *((dev, adr) if on else (dev,)))
            c.append(reglage("router" if os.path.exists(theme.LUCIDE + "/router.svg") else "network", "Ce PC donne une adresse à chaque appareil",
                             "Branchez-le à un simple switch : caméras, ATEM et tablettes reçoivent leur adresse, et Internet si ce PC en a par ailleurs. À rallumer après chaque démarrage.", droite=interrupteur(bool(la), autonome)))
            c.append(reglage("hash", "Adresse de ce PC sur ce réseau", "Les appareils reçoivent la suite : .10 à .254", droite=ea))
            RES = R.reserves()
            def ecrire(L2): S.en_fond(R.reserver, lambda r: (self.toast(("Enregistré" + (" : rallumez le réseau autonome pour l'appliquer" if la else "")) if not isinstance(r, Exception) and r[0] else "Échec : %s" % (r if isinstance(r, Exception) else r[1])), self.aller("plateau", False)), L2)
            for x in RES:
                c.append(reglage("lock", "%s : toujours %s" % (x[2], x[1]), x[0].upper(), droite=bouton("Retirer", None, "fantome", rappel=lambda x=x: ecrire([y for y in RES if y != x]))))
            r = boite(False, 8, "reglage"); er = []
            for ph, lib in (("Nom (ex. atem)", "Nom de l'appareil"), ("Adresse MAC (étiquette, ou Scanner IP)", "Adresse MAC"), ("Adresse à garder", "Adresse à garder")):
                x = Gtk.Entry(placeholder_text=ph, hexpand=True); x.update_property([Gtk.AccessibleProperty.LABEL], [lib]); r.append(x); er.append(x)
            def garder():
                n_, m_, i_ = (x.get_text().strip() for x in er)
                try: ipaddress.ip_address(i_)
                except ValueError: self.toast("Adresse invalide (ex. 192.168.10.240)"); return
                ecrire([y for y in RES if y[0].lower() != m_.lower()] + [(m_.replace("-", ":"), i_, n_ or "appareil")])
            r.append(bouton("Réserver", "plus", "fantome", rappel=garder)); c.append(r)
            c.append(groupe_titre("VLAN sur cette prise"))
            for v_ in [v_ for v_ in R.vlans() if v_["parent"] == dev]:
                c.append(reglage("tag", "%s · n° %d" % (v_["nom"], v_["id"]), v_["adresse"] or ("sans adresse : le VLAN ne répond pas" if v_["actif"] else "inactif"),
                                 droite=bouton("Retirer", None, "fantome", rappel=lambda u=v_["uuid"]: S.en_fond(R.retirer_vlan, lambda x: (self.toast("VLAN retiré" if x[0] else "Échec : " + x[1]), self.aller("plateau", False)), u))))
            r = boite(False, 8, "reglage"); ev = []
            for ph, lib in (("N° (ex. 20)", "Numéro du VLAN"), ("Nom (ex. Intercom)", "Nom du VLAN"), ("Adresse, vide : automatique", "Adresse sur ce VLAN")):
                x = Gtk.Entry(placeholder_text=ph, hexpand=True); x.update_property([Gtk.AccessibleProperty.LABEL], [lib]); r.append(x); ev.append(x)
            def vlan():
                n_, m_, a_ = (x.get_text().strip() for x in ev)
                if not n_.isdigit(): self.toast("Numéro du VLAN : un nombre entre 1 et 4094, celui réglé dans le switch"); return
                S.en_fond(R.ajouter_vlan, lambda x: (self.toast("VLAN ajouté" if not isinstance(x, Exception) and x[0] else "Échec : %s" % (x if isinstance(x, Exception) else x[1])), self.aller("plateau", False)), dev, n_, m_, a_)
            r.append(bouton("Ajouter", "plus", "fantome", rappel=vlan)); c.append(r)
            c.append(label("Le port du switch doit laisser passer ce VLAN avec son étiquette (« tagged » ou « trunk »).", "petit", "attenue", wrap=True))
        c.append(groupe_titre("Depuis un autre lieu"))
        c.append(reglage("shield", "Accéder à ce réseau depuis la maison", "Par Tailscale : ce PC partage ses réseaux de tournage avec vos autres appareils",
                         clic=lambda: self.aller("tailscale")))
        c.append(reglage("search", "Trouver les appareils et leurs services", "ATEM, vMix, HyperDeck, NDI, Companion, PTZ…", clic=lambda: self.aller("interfaces")))
        c.append(reglage("network", "Plan du réseau et surveillance", "Qui est branché où ; une notification quand un appareil choisi ne répond plus", clic=lambda: S.detacher(["xiii-scanip", "--plan"])))

    def _etiquette_trafic(self, dev):
        l = label("", "petit", "attenue"); self._lab_trafic[dev] = l; return l

    def _maj_trafic(self):
        from . import reseau as R
        if self.page != "interfaces" or not self.win: return False
        t = R.trafic(); now = time.time()
        for dev, l in self._lab_trafic.items():
            if dev in t and dev in self._trafic:
                (r0, s0), t0 = self._trafic[dev]; dt = max(.1, now - t0)
                l.set_text("↓ %s/s  ↑ %s/s" % (S.humain((t[dev][0] - r0) / dt), S.humain((t[dev][1] - s0) / dt)))
            if dev in t: self._trafic[dev] = (t[dev], now)
        return True

    def p_iface(self, c, cle):
        from . import reseau as R
        dev = getattr(self, "iface_sel", None) or ("enp3s0" if S.DEMO else None)
        i = next((x for x in R.interfaces() if x["dev"] == dev), None)
        if not i: c.append(info("Interface introuvable.")); return
        h = boite(False, 16, "hero"); h.append(ico(R.ICONES.get(i["nature"], "network"), 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("%s · %s" % (R.NOMS.get(i["nature"]), dev), "hero-grand"))
        v.append(label(" · ".join(x for x in (i["etat"], i["connexion"], i["ip"], i["debit"]) if x), "attenue")); h.append(v); c.append(h)
        conf = R.connexion(i["uuid"]) if i["uuid"] and not S.DEMO else {}
        adr0 = (conf.get("ipv4.addresses", "") or (i["ip"] if i["mode"] == "manual" else "")).split(",")[0].strip()
        etat = {"mode": i["mode"] if i["mode"] in ("auto", "manual") else "auto", "internet": not i["jamais_defaut"]}
        c.append(groupe_titre("Adresse IP"))
        rb = boite(False, 8, "reglage")
        b_auto = Gtk.ToggleButton(label="Automatique (DHCP)"); b_fixe = Gtk.ToggleButton(label="Adresse IP fixe", group=b_auto)
        for b_ in (b_auto, b_fixe): b_.add_css_class("bascule-mode")
        (b_fixe if etat["mode"] == "manual" else b_auto).set_active(True)
        rb.append(b_auto); rb.append(b_fixe); c.append(rb)
        fixe = boite(True, 4); c.append(fixe)
        e_adr = Gtk.Entry(text=adr0.split("/")[0], placeholder_text="ex. 192.168.10.50", hexpand=True)
        e_masque = Gtk.Entry(text=str(ipaddress_masque(adr0)), placeholder_text="255.255.255.0", hexpand=True)
        e_gw = Gtk.Entry(text=(conf.get("ipv4.gateway", "") if conf.get("ipv4.gateway", "") not in ("--",) else "") or ("" if i["jamais_defaut"] else i["passerelle"]), placeholder_text="vide pour un réseau régie", hexpand=True)
        e_dns = Gtk.Entry(text=conf.get("ipv4.dns", "") or "", placeholder_text="ex. 1.1.1.1, 9.9.9.9", hexpand=True)
        for t_, e in (("Adresse", e_adr), ("Masque", e_masque), ("Passerelle", e_gw), ("DNS", e_dns)):
            r = boite(False, 10, "reglage"); r.append(dim(label(t_, "reglage-titre"), 120)); r.append(e); fixe.append(r)
        fixe.set_visible(etat["mode"] == "manual")
        b_fixe.connect("toggled", lambda b: (etat.update(mode="manual" if b.get_active() else "auto"), fixe.set_visible(b.get_active())))
        c.append(groupe_titre("Rôle"))
        sw = interrupteur(etat["internet"], lambda on: etat.update(internet=on))
        c.append(reglage("globe", "Utiliser cette connexion pour Internet", "Désactivé : réseau local seulement ; Internet passe par les autres connexions", droite=sw))
        c.append(groupe_titre("Préréglages"))
        pr = boite(False, 8, "reglage")
        def preset(adr, gw, internet):
            b_fixe.set_active(True); e_adr.set_text(adr); e_masque.set_text("255.255.255.0"); e_gw.set_text(gw); sw.set_active(internet)
        pr.append(bouton("Régie Blackmagic (192.168.10.x)", None, "fantome", rappel=lambda: preset("192.168.10.50", "", False)))
        pr.append(bouton("Régie 192.168.0.x", None, "fantome", rappel=lambda: preset("192.168.0.50", "", False)))
        pr.append(bouton("Liaison directe PC ↔ PC", None, "fantome", rappel=lambda: preset("10.13.13.1", "", False)))
        pr.append(bouton("Box / routeur (DHCP)", None, "fantome", rappel=lambda: (b_auto.set_active(True), sw.set_active(True))))
        c.append(pr)
        def appliquer():
            try:
                adr = e_adr.get_text().strip()
                if etat["mode"] == "manual":
                    adr = "%s/%d" % (adr, prefixe(e_masque.get_text().strip() or "255.255.255.0"))
                args = (dev, i["nature"], etat["mode"], adr, e_gw.get_text(), e_dns.get_text(), etat["internet"])
            except Exception as e:
                self.toast("Adresse invalide : %s" % e); return
            self.toast("Application…")
            def fini(r):
                if isinstance(r, Exception): self.toast("Impossible : %s" % r)
                else: self.toast("Réglage appliqué" if r[0] else "Refusé : %s" % r[1][:120])
                self.aller("iface", False)
            S.en_fond(R.appliquer_ip, fini, *args)
        ap = bouton("Appliquer", None, "pilule", rappel=appliquer); ap.set_halign(Gtk.Align.END); c.append(ap)
        c.append(groupe_titre("Détails"))
        for k, n in (("mac", "Adresse physique (MAC)"), ("passerelle", "Passerelle actuelle"), ("dns", "DNS actuel")):
            c.append(reglage(None, n, None, droite=label(i[k] or "—", "mono", selectable=True)))
        c.append(reglage("settings-2", "Réglages avancés (802.1X, VLAN, IPv6…)", "", clic=lambda: S.detacher("nm-connection-editor")))

    def p_profilsreseau(self, c, cle):
        from . import reseau as R
        L = R.profils()
        if S.DEMO and not L:
            L = [{"nom": "Régie plateau A", "wifi": "Studio-XIII", "auto": True, "interfaces": [{"dev": "enp3s0", "mode": "manual", "adresse": "192.168.10.50/24", "internet": False}, {"dev": "wlan0", "mode": "auto", "internet": True}], "sortie": "wlan0"},
                 {"nom": "Bureau", "wifi": "Box-Maison", "auto": True, "interfaces": [{"dev": "enp3s0", "mode": "auto", "internet": True}], "sortie": None}]
        c.append(info("Un profil retient le réglage de chaque connexion (IP fixe ou automatique, rôle Internet) et la sortie Internet. "
                      "S'il est associé à un Wi-Fi, il s'applique tout seul quand vous rejoignez ce Wi-Fi."))
        if not L: c.append(label("Aucun profil enregistré.", "attenue"))
        for n, p in enumerate(L):
            resume = " · ".join("%s %s" % (x["dev"], "IP fixe " + x.get("adresse", "").split("/")[0] if x.get("mode") == "manual" else "auto") + ("" if x.get("internet", True) else " (local)") for x in p.get("interfaces", []))
            r = reglage("bookmark", p["nom"], (("Wi-Fi « %s » · " % p["wifi"]) if p.get("wifi") else "") + resume,
                        droite=bouton("Appliquer", None, "fantome", rappel=lambda p=p: S.en_fond(R.appliquer_profil, lambda r: self.toast(("Profil « %s » appliqué" % p["nom"]) if not isinstance(r, Exception) and r[0] else "Partiellement appliqué : %s" % (r[1] if not isinstance(r, Exception) else r)), p)))
            c.append(r)
            ar = boite(False, 8, halign=Gtk.Align.END)
            def basc(on, n=n):
                L2 = R.profils(); L2[n]["auto"] = on; R.sauver_profils(L2)
            ar.append(label("Automatique", "petit", "attenue")); ar.append(interrupteur(p.get("auto", True), basc))
            ar.append(bouton(None, "trash-2", "plat", tip="Supprimer", rappel=lambda n=n: (R.sauver_profils([x for k, x in enumerate(R.profils()) if k != n]), self.aller("profilsreseau", False))))
            c.append(ar)
        c.append(groupe_titre("Enregistrer la configuration actuelle"))
        e = Gtk.Entry(placeholder_text="Nom du lieu (ex. Régie plateau A)", hexpand=True)
        w = Gtk.Entry(placeholder_text="Wi-Fi associé (facultatif)", hexpand=True, text=R.wifi_actuel() if not S.DEMO else "Studio-XIII")
        r = boite(False, 8, "reglage"); r.append(e); r.append(w)
        def enregistrer():
            if not e.get_text().strip(): e.grab_focus(); return
            def fond():
                p = R.capturer(e.get_text().strip(), w.get_text().strip()); L2 = [x for x in R.profils() if x["nom"] != p["nom"]] + [p]; R.sauver_profils(L2)
            S.en_fond(fond, lambda _: (self.toast("Profil enregistré"), self.aller("profilsreseau", False)))
        r.append(bouton("Enregistrer", None, "pilule", rappel=enregistrer)); c.append(r)

    def p_duo(self, c, cle):
        from . import reseau as R
        conf = R.duo() if not S.DEMO else {"mode": "repartition", "prefere": "enp3s0", "poids": {}}
        et = R.duo_etat() if not S.DEMO else {"liens": [{"dev": "wlan0", "gw": "192.168.1.1", "ok": True, "latence": 14.2, "type": "wifi"}, {"dev": "usb0", "gw": "172.20.10.1", "ok": True, "latence": 38.5, "type": "ethernet"}], "actifs": ["wlan0", "usb0"]}
        h = boite(False, 16, "hero"); h.append(ico("git-merge" if os.path.exists(theme.LUCIDE + "/git-merge.svg") else "network", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("XIII Duo", "hero-grand"))
        v.append(label({"arret": "Arrêté", "secours": "Secours automatique", "repartition": "Répartition"}[conf["mode"]] + (" · actif sur " + " + ".join(et.get("actifs", [])) if et.get("actifs") else ""), "attenue")); h.append(v); c.append(h)
        c.append(groupe_titre("Mode"))
        for k, t_, s in (("arret", "Arrêt", "Une seule connexion sert Internet, choisie par le système"),
                         ("secours", "Secours automatique", "Une connexion préférée ; si elle tombe, tout bascule sur l'autre en 3 secondes"),
                         ("repartition", "Répartition", "Les connexions sont utilisées ensemble : chaque nouvelle connexion part sur un lien, débits cumulés quand plusieurs transferts tournent")):
            c.append(reglage("circle-check" if conf["mode"] == k else "circle", t_, s, clic=lambda k=k: self._duo(dict(conf, mode=k))))
        liens = et.get("liens", [])
        if conf["mode"] == "secours":
            c.append(reglage("star", "Connexion préférée", "", droite=deroulant([("", "Câble d'abord")] + [(l["dev"], l["dev"]) for l in liens], conf.get("prefere", ""), lambda k: self._duo(dict(conf, prefere=k)), 200)))
        c.append(groupe_titre("Liens Internet"))
        if not liens: c.append(info("Un seul lien (ou aucun) avec Internet. Branchez un câble, un téléphone en partage USB ou une clé 4G en plus du Wi-Fi. Les connexions réglées « réseau local seulement » ne sont jamais utilisées."))
        for l in liens:
            r = reglage("wifi" if l.get("type") == "wifi" else "ethernet-port", l["dev"], "Passerelle %s · %s" % (l["gw"], ("%.0f ms" % l["latence"]) if l.get("ok") and l.get("latence") else "pas d'Internet"),
                        droite=label("● utilisé" if l["dev"] in et.get("actifs", []) else ("● prêt" if l.get("ok") else "● hors service"), "accent" if l.get("ok") else "attenue"))
            c.append(r)
            if conf["mode"] == "repartition":
                sp = Gtk.SpinButton.new_with_range(1, 10, 1); sp.set_value(int(conf.get("poids", {}).get(l["dev"], 1)))
                sp.connect("value-changed", lambda s, d=l["dev"]: self._duo(dict(conf, poids=dict(conf.get("poids", {}), **{d: int(s.get_value())})), recharger=False))
                c.append(reglage(None, "Part du trafic sur " + l["dev"], "Plus le chiffre est grand, plus ce lien reçoit de connexions", droite=sp))
        c.append(groupe_titre("Téléchargements accélérés"))
        plexo = shutil.which("plexo") or os.path.exists("/opt/plexo/Plexo.AppImage") or os.path.exists("/usr/share/applications/plexo.desktop")
        c.append(reglage("download", "Plexo", "Un gros téléchargement utilise toutes les connexions à la fois",
                         droite=bouton("Ouvrir", None, "pilule", rappel=lambda: S.detacher("plexo")) if plexo else bouton("Site", None, "fantome", rappel=lambda: S.detacher(["xdg-open", "https://getplexo.app/"]))))
        c.append(info("La répartition cumule les débits quand plusieurs connexions tournent (plusieurs téléchargements, envois, flux). Un seul téléchargement reste sur un lien : utilisez Plexo pour le découper. "
                      "L'extension Firefox « Download with Plexo » est installée : les téléchargements du navigateur passent par Plexo."))

    def _duo(self, conf, recharger=True):
        from . import reseau as R
        S.en_fond(R.regler_duo, lambda ok: (self.toast("XIII Duo réglé" if ok else "Réglage annulé"), self.aller("duo", False) if recharger else None), conf)

    def _installer_tailscale(self, c, page):
        """Une ancienne installation, ou une image construite sans Internet : un bouton suffit."""
        def poser():
            self.toast("Installation de Tailscale…"); S.en_fond(lambda: subprocess.run(["pkexec", "/usr/local/sbin/xiii-liaison"], capture_output=True, text=True), lambda r: (self.toast("Tailscale est installé" if not isinstance(r, Exception) and not r.returncode else "Échec : %s" % ((r.stdout.strip() or "installation annulée") if not isinstance(r, Exception) else r)), self.aller(page, False)))
        c.append(reglage("download", "Installer Tailscale", "Il manque sur ce PC. Une minute, avec votre mot de passe.", droite=bouton("Installer", None, "pilule", rappel=poser)))

    def p_mainadistance(self, c, cle):
        """Trois étapes, la suivante n'apparaît que quand la précédente est faite : Tailscale, l'interrupteur, l'autre appareil."""
        from . import main_distance as MD, assistance as AS
        c.append(info("L'écran, la souris et le clavier de ce PC, depuis un téléphone ou un autre ordinateur. Tout passe par Tailscale : rien n'est ouvert sur Internet ni sur le Wi-Fi."))
        if not shutil.which("tailscale") and not S.DEMO: self._installer_tailscale(c, "mainadistance"); return
        try: st = json.loads(S.out(["tailscale", "status", "--json"], 6) or "{}")
        except Exception: st = {}
        if S.DEMO: st = {"BackendState": "Running", "Self": {"TailscaleIPs": ["100.84.12.7"]}, "Peer": {"a": {"HostName": "pc-atelier", "OS": "linux", "Online": True, "TailscaleIPs": ["100.84.12.9"]}, "b": {"HostName": "pixel-9", "OS": "android", "Online": True, "TailscaleIPs": ["100.84.12.11"]}}}
        if st.get("BackendState") != "Running":
            c.append(reglage("shield", "1. Relier ce PC à votre compte Tailscale", "Gratuit, avec votre compte Google, Microsoft ou Apple. Une seule fois.", clic=lambda: self.aller("tailscale"))); return
        on = bool(self.cfg.get("main_distance")); ip = ((st.get("Self") or {}).get("TailscaleIPs") or [""])[0]
        c.append(reglage("screen-share", "Laisser prendre la main sur ce PC", "Allumé, aussi après un redémarrage, dès que votre session est ouverte" if on else "Éteint : personne ne peut se connecter",
                         droite=interrupteur(on, lambda v: (MD.regler(v), GLib.timeout_add(900, lambda: (self.cfg.update(main_distance=v), self.aller("mainadistance", False), False)[2])))))
        if on:
            m = MD.mot_de_passe() if not S.DEMO else "k7mp-x3ra-9fhd-w2te"; cp = lambda t, d: (Gdk.Display.get_default().get_clipboard().set_text(t), self.toast(d))
            c.append(groupe_titre("Depuis l'autre appareil"))
            c.append(reglage("log-in", "Installer Tailscale dessus, avec le même compte", "Téléphone : Play Store ou App Store. Windows et Mac : tailscale.com/download", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher(["xdg-open", "https://tailscale.com/download"]))))
            q = boite(False, 18, "carte"); f = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", "xiii-main.png")          # dossier privé : le code contient le mot de passe
            try: S.sh(["qrencode", "-o", f, "-s", "6", "-m", "2", MD.lien(ip) if not S.DEMO else "vnc://100.84.12.7:5900"]); im = Gtk.Picture.new_for_filename(f); im.set_size_request(150, 150); im.set_can_shrink(True); im.set_halign(Gtk.Align.START); q.append(im)
            except Exception: pass
            t = boite(True, 6, hexpand=True, valign=Gtk.Align.CENTER); t.append(label("Téléphone Android", "gras"))
            t.append(label("Installez l'appli libre AVNC, puis scannez ce code avec l'appareil photo : ce PC s'ajoute tout seul. Sur iPhone ou iPad, prenez RealVNC Viewer et recopiez l'adresse.", "petit", "attenue", wrap=True))
            t.append(label("Windows et Mac", "gras")); t.append(label("TigerVNC Viewer, libre et gratuit, avec l'adresse ci-dessous.", "petit", "attenue", wrap=True)); q.append(t); c.append(q)
            c.append(reglage("network", "Adresse", "%s · identifiant : xiii" % ip, droite=bouton("Copier", "copy", "fantome", rappel=lambda: cp(ip, "Adresse copiée"))))
            r = boite(False, 6); r.append(bouton("Copier", "copy", "fantome", rappel=lambda: cp(m, "Mot de passe copié"))); r.append(bouton("Changer", "refresh-cw", "fantome", rappel=lambda: (MD.relancer(), self.toast("Nouveau mot de passe : les appareils connectés sont coupés"), self.aller("mainadistance", False))))
            c.append(reglage("key-round", "Mot de passe", m, droite=r))
        P = [p_ for p_ in (st.get("Peer") or {}).values() if p_.get("OS") in ("linux", "windows", "macOS") and p_.get("Online")]
        if P:
            c.append(groupe_titre("Prendre la main sur un autre ordinateur"))
            for p_ in sorted(P, key=lambda x: x.get("HostName", "")):
                a = (p_.get("TailscaleIPs") or [""])[0]
                def voir(a=a): v = AS.visionneuse(a); S.detacher(v) if v else self.toast("Aucune visionneuse installée : faites une mise à jour d'OS XIII")
                c.append(reglage("monitor", p_.get("HostName", "?"), "%s · il doit avoir allumé le même réglage" % a, droite=bouton("Se connecter", None, "fantome", rappel=voir)))
        c.append(groupe_titre("À savoir")); c.append(info("Ce PC doit être allumé, réveillé, et votre session ouverte. Une notification apparaît ici à chaque connexion, avec un bouton Couper."))
        c.append(reglage("shield", "Tailscale", "Appareils reliés, réseau de tournage à distance, votre propre serveur", clic=lambda: self.aller("tailscale")))

    def p_tailscale(self, c, cle):
        """Tailscale à la souris : connexion, appareils, sortie Internet."""
        if not shutil.which("tailscale"):
            self._installer_tailscale(c, "tailscale"); return
        try: st = json.loads(S.out(["tailscale", "status", "--json"], 6) or "{}")
        except Exception: st = {}
        etat = st.get("BackendState", "Stopped"); moi = st.get("Self") or {}
        h = boite(False, 16, "hero"); h.append(ico("shield", 40, "c"))
        v = boite(True, 2, hexpand=True, valign=Gtk.Align.CENTER); v.append(label("Tailscale", "hero-grand"))
        v.append(label({"Running": "Connecté · " + ", ".join(moi.get("TailscaleIPs", [])[:1]), "NeedsLogin": "Connexion au compte nécessaire", "Stopped": "Arrêté"}.get(etat, etat), "attenue")); h.append(v); c.append(h)
        u = pwd.getpwuid(os.getuid()).pw_name
        def connecter():
            self.toast("Connexion à Tailscale…")
            def t():
                # le service ne tourne pas tant qu'on ne s'en sert pas (vieux PC) : il est allumé et gardé au démarrage ici
                S.admin(["sh", "-c", "systemctl enable --now tailscaled && sleep 2 && tailscale set --operator=" + shlex.quote(u)])
                srv = (self.cfg.get("tailscale_serveur") or "").strip()          # Headscale : « login » ouvre un second compte, sans toucher au premier
                p = subprocess.run(["tailscale", "login", "--login-server=" + srv, "--timeout=8s"] if srv else ["tailscale", "up", "--timeout=8s"], capture_output=True, text=True, timeout=20)
                m = re.search(re.escape(srv.rstrip("/")) + r"/\S+" if srv else r"https://login\.tailscale\.com/\S+", p.stdout + p.stderr)
                return m.group(0) if m else None
            S.en_fond(t, lambda url: (S.detacher(["xdg-open", url]) if isinstance(url, str) else None, GLib.timeout_add_seconds(8, lambda: (self.aller("tailscale", False), False)[1])))
        if etat == "Running":
            c.append(reglage("power", "Tailscale actif", "Ce PC est joignable par vos autres appareils", droite=interrupteur(True, lambda on: S.en_fond(lambda: subprocess.run(["tailscale", "down"]), lambda r: self.aller("tailscale", False)) if not on else None)))
            pairs = list((st.get("Peer") or {}).values())
            c.append(groupe_titre("Vos appareils (%d)" % len(pairs)))
            for p_ in sorted(pairs, key=lambda x: not x.get("Online")):
                c.append(reglage("monitor" if p_.get("OS") in ("linux", "windows", "macOS") else "smartphone", p_.get("HostName", "?"),
                                 "%s · %s · %s" % (", ".join(p_.get("TailscaleIPs", [])[:1]), p_.get("OS", ""), "en ligne" if p_.get("Online") else "hors ligne"),
                                 droite=bouton("Copier l'IP", None, "fantome", rappel=lambda ip=(p_.get("TailscaleIPs") or [""])[0]: Gdk.Display.get_default().get_clipboard().set_text(ip))))
            sorties = [p_ for p_ in pairs if p_.get("ExitNodeOption")]
            if sorties:
                c.append(reglage("globe", "Sortie Internet par un autre appareil", "Comme un VPN : votre trafic passe par cet appareil",
                                 droite=deroulant([("", "Aucune")] + [((p_.get("TailscaleIPs") or [""])[0], p_.get("HostName")) for p_ in sorties], "",
                                                  lambda ip: S.en_fond(lambda: subprocess.run(["tailscale", "set", "--exit-node=" + ip]), lambda r: self.toast("Sortie Internet modifiée")))))
            c.append(reglage("share-2", "Proposer ce PC comme sortie Internet", "Vos appareils peuvent passer par la connexion de ce PC",
                             droite=interrupteur(False, lambda on: S.en_fond(lambda: subprocess.run(["tailscale", "set", "--advertise-exit-node=" + ("true" if on else "false")]), None))))
            from . import reseau as R
            c.append(groupe_titre("Réseau de tournage à distance"))
            nets = R.reseaux_locaux(); annonces = (st.get("Self") or {}).get("PrimaryRoutes") or []
            prefs = json.loads(S.out(["tailscale", "debug", "prefs"], 6) or "{}") if not S.DEMO else {}
            annonces = annonces or prefs.get("AdvertiseRoutes") or []
            c.append(reglage("radio-tower", "Partager le réseau de tournage de ce PC",
                             ("Partagés : " + ", ".join(annonces)) if annonces else ("Réseaux branchés : " + ", ".join(nets) if nets else "Aucun réseau en câble branché"),
                             droite=interrupteur(bool(annonces), lambda on: S.en_fond(R.partager_a_distance, lambda r: (self.toast(("Réseaux partagés : approuvez-les une fois dans la console Tailscale" if on else "Partage arrêté") if r[0] else "Échec : " + r[1]), self.aller("tailscale", False)), nets if on else []))))
            c.append(reglage("house", "Utiliser les réseaux partagés par mes autres PC", "À activer sur le PC de la maison : les appareils du plateau deviennent joignables à leur adresse habituelle",
                             droite=interrupteur(bool(prefs.get("RouteAll")), lambda on: S.en_fond(R.utiliser_reseaux_partages, lambda r: self.toast(("Activé" if on else "Désactivé") if r[0] else "Échec : " + r[1]), on))))
            c.append(info("Une fois le partage activé, ouvrez la console Tailscale › Machines › ce PC › Edit route settings et cochez les réseaux. "
                          "Sous Windows et macOS, les réseaux partagés sont utilisés sans réglage."))
            c.append(reglage("screen-share", "Prendre la main à distance", "Voir et commander ce PC depuis un autre appareil", clic=lambda: self.aller("mainadistance")))
        else:
            c.append(reglage("log-in", "Se connecter à Tailscale", "Le navigateur s'ouvre pour vous connecter (Google, Microsoft, GitHub, Apple…)", droite=bouton("Connecter", None, "pilule", rappel=connecter)))
        c.append(groupe_titre("Votre propre serveur (Headscale)"))
        es = Gtk.Entry(text=self.cfg.get("tailscale_serveur") or "", placeholder_text="https://reseau.exemple.fr", width_chars=28); es.update_property([Gtk.AccessibleProperty.LABEL], ["Adresse de votre serveur Headscale"])
        def serveur(*_):
            v_ = es.get_text().strip()
            if v_ and not re.fullmatch(r"https?://[A-Za-z0-9.:-]+/?", v_): self.toast("Adresse invalide (ex. https://reseau.exemple.fr)"); return
            self.regler(tailscale_serveur=v_); self.toast("Enregistré : cliquez sur Connecter" if v_ else "Retour au compte Tailscale")
        es.connect("activate", serveur); b_ = boite(False, 6); b_.append(es); b_.append(bouton("Garder", None, "fantome", rappel=serveur))
        c.append(reglage("server", "Serveur de connexion", "Vide : le compte Tailscale habituel", droite=b_))
        def kit():
            def go(dom):
                try: d = __import__("xiii.reseau", fromlist=["x"]).kit_headscale(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS) or os.path.expanduser("~"), dom)
                except (ValueError, OSError) as e: self.toast(str(e).capitalize()); return
                self.toast("Dossier prêt : suivez LISEZ-MOI.txt"); S.detacher(["xiii-fichiers", d])
            demander(self.win, "Préparer un serveur Headscale", "Nom de domaine du serveur (ex. reseau.exemple.fr)", "", go)
        c.append(reglage("package", "Préparer ce serveur", "Écrit un dossier à copier sur un petit serveur joignable depuis Internet, avec son mode d'emploi", droite=bouton("Préparer", None, "fantome", rappel=kit)))
        c.append(reglage("external-link", "Console Tailscale", "Gérer les appareils et les accès", droite=bouton("Ouvrir", None, "fantome", rappel=lambda: S.detacher(["xdg-open", "https://login.tailscale.com/admin/machines"]))))
