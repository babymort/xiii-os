# OS XIII — réglages utilisateur (~/.config/xiii/reglages.json)
# Application développée par Matthieu Lamotte.
import json, os, copy
from gi.repository import Gio, GLib

DOSSIER = os.path.join(GLib.get_user_config_dir(), "xiii")
FICHIER = os.path.join(DOSSIER, "reglages.json")
FONDS = "/usr/share/xiii/wallpapers"

def partage(nom):
    """Les données livrées avec le code : /usr/share/xiii sur OS XIII, « partage » à côté du cerveau dans l'application Windows."""
    d = os.path.join("/usr/share/xiii", nom); a = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "partage", nom)
    return a if os.path.isdir(a) else d

DEFAUTS = {
    "theme": "studio", "studio_migre": False, "studio_lot2": False, "studio_lot5": False, "studio_lot6": False, "gustave_actif": True, "mode_pages": {}, "renommer_regles": {},      # thèmes : studio (défaut, 17/12) | studionuit | studioauto | sombre | clair | auto | sobre | sobrec | w2k | xp | mac9 | onze | macos | cyber | term | gb | regie | soleil | rainbow | sepia | perso
    "theme_perso": {"name": "Minuit bleu", "bg": "#0d1320", "panel": "#16203a", "text": "#e6ecf7", "accent": "#4fc3f7", "radius": "m", "shadow": "m", "glass": 0},
    "contraste": False,
    "tailscale_serveur": "", "main_distance": False, "sorties_multiples": [], "coin_bureau": True, "barre_masquee": False, "barre_position": "bas", "barre_forme": "classique", "dock_masquage": True, "dock_grossissement": True, "dock_rebond": True, "barre_taille": "normale", "notif_petites": True, "imitation_apparence": "clair", "flou_panneaux": False, "barre_auto": False, "barre_tournage": True, "ecran_principal": None, "barre_tous_ecrans": True, "barre_applis_ecrans": "toutes", "modes_ecrans": {}, "avant_glace": None, "diffusion_son": True, "avant_imitation": None, "ile_survol": True, "ile_minuteur": True, "ile_tally": True, "ile_media": True, "ile_meteo": True, "barre_modes_masquee": True, "haut_applis": False,
    "lecteur_ecran": False, "clavier_visuel": False, "soustitres_source": "pc", "soustitres_taille": 28,
    "densite": "normal",
    "accent": "#f0b378",
    "transparence": True,
    "animations": True, "animations_fenetres": True, "fen_memoire": True, "fen_projet": True, "bureaux_projets": False, "sauvegarde_branchement": True, "bilan_semaine": True, "bilan_vu": "", "plateau_coupe": None, "couleurs_projets": {}, "notifs_par_projet": False, "scene": False,
    "vieux_pc": False, "allegement_fait": False,     # mode léger : effets coupés, icônes moins souvent relues
    "fond": FONDS + "/xiii-studio-clair.jpg",
    "fond_mode": "fill",
    "verrou_fond": FONDS + "/xiii-connexion.png",
    "verrou_xiii": True, "verrou_widgets": ["meteo", "agenda", "batterie", "media"],      # écran verrouillé XIII (verrou.py)
    "langue": "", "osd_style": "android",              # indicateur de volume : android, pilule, ligne, rond, aucun                                     # interface : "" = langue du système, "fr", "en" (i18n.py)
    "barre_alignement": "centre",   # centre | gauche
    "barre_style": "icones", "lanceur_sections": False, "barre_studio": False, "barre_modele": "", "alttab_style": "vignettes", "lanceur_style": "centre", "modes_affichage": "colonnes", "accent_fond": False, "icones_style": "xiii", "curseur_style": "xiii", "animations_douces": False, "sons_feutres": False, "centre_masquees": [], "barre_icones_px": 0, "horloge_fuseau2": "", "bureau_tri": "nom", "bureau_taille": "normale", "fen_arrondi": "", "fen_ombres": "", "fen_bordure": "", "fen_bordure_accent": True, "fen_boutons": "", "fen_transparence_inactives": 100, "accent_modes": {}, "theme_heures": "", "police_mono": "", "nocturne_heures": "", "menu_colonnes": 0, "menu_lignes": 0, "menu_recents_nb": 6, "centre_ordre": [], "notif_position": "bas-droite", "notif_duree": 6, "barre_droite_masquee": [], "barre_secondaires": "complete", "connexion_diaporama": "", "profils_perso": {},        # icones | onglets
    "indic_style": "icone",
    "fichiers_vue": "windows",
    "ia": "claude", "ia_largeur": 480, "maj_auto": True, "maj_vue": "",      # windows | mac | arbre
    "mode_bureau": "classique",     # classique | production | fiction | multicam | backup | gaming
    "mode_epingles": {}, "suite_theme_commun": True, "fichiers_depart_projet": True, "production_recents": [], "production_page": "accueil", "partage_nom": "", "partage_mdp": "", "envoi_nom": "", "envoi_auto": False, "envoi_actif": True, "streamdeck_xiii": True, "maj_nuit": False, "google_client_id": "", "google_client_secret": "", "microsoft_client_id": "", "agenda_defaut": "", "precharge": True, "antivol": False, "suite_media": True, "antivol_canal": "", "antivol_serveur": "", "energie_auto": True, "animations_coupees_tournage": False, "backup_destination": "", "backup_nom": "", "backup_auto": False, "backup_algo": "xxh64",         # icone | rond | barre | pourcentage | minimal
    "timecode_entree": "",          # entrée audio du timecode LTC
    "timecode_canal": 0,
    "decklink_entree": 0, "decklink_mode": "auto", "decklink_pont": False,
    "barre_recherche": True,
    "barre_meteo": True,
    "barre_badge": True,
    "epingles": ["xiii-fichiers.desktop", "firefox-esr.desktop", "xiii-boite.desktop", "xiii-calendrier.desktop", "xiii-gustave.desktop", "xiii-suite-accueil.desktop", "xiii-parametres.desktop"],
    "menu_epingles": ["xiii-boite.desktop", "xiii-calendrier.desktop", "xiii-fichiers.desktop", "firefox-esr.desktop",
                      "xiii-gustave.desktop", "xiii-ensemble-notes.desktop", "xiii-suite-accueil.desktop", "xiii-parametres.desktop"],
    "rangement": False, "vue": "complete", "metier": "",                 # A2 : « simple » ne montre que les outils du métier choisi (metiers.py)
    "menu_recommandes": True,
    "menu_vue": "epingles",          # epingles | categories
    "haut_titre": True,
    "haut_secondes": False,
    "haut_pourcentage": True,
    "horloge_24h": True,
    "ne_pas_deranger": False, "concentration": None, "concentration_fin": 0, "concentration_modes": {}, "concentration_saute": [], "launchpad_dossiers": [], "tray_ordre": [], "tray_visibles": [], "fonds_bureaux": {}, "presse_sync": False, "fond_dynamique": "", "android_fenetres": False, "connexion_modele": "xiii", "connexion_widgets": ["meteo", "batterie"], "connexion_message": "", "connexion_secondes": False, "connexion_fond": "compte", "bureau_piles": "", "automatisations": [], "temps_ecran": True, "temps_limites": {}, "extraits": [], "extraits_auto": False, "suite_arriere_plan": True, "presse_sync_code": "", "presse_sync_nom": "", "concentration_session_mode": "travail", "conc_nuit": False,
    # saison 3 — phase B (graphisme)
    "accent_auto": False, "icones_tierces": True, "fond_anime": False,
    "sons_systeme": True, "sons_volume": 70,
    "connexion_avatar": "", "connexion_image": "", "connexion_flou": False, "connexion_position": "centre", "connexion_horloge": "%H:%M  ·  %a %d %b",
    "widgets_bureau": [], "compte_nom": "", "compte_date": "",
    # saison 3 — phase C (ergonomie)
    "premiers_pas_fait": False, "dnd_auto": True,
    "backup_destination2": "", "backup_destination_disque": None, "backup_destination2_disque": None, "backup_branchement": "", "backup_regles": {}, "backup_vers_suite": True, "backup_ejecter": False, "backup_proxies": "non",
    "prompteur_vitesse": 60, "prompteur_taille": 64, "prompteur_marge": 12, "prompteur_miroir": False, "lufs_cible": "ebu", "regie_antenne": "", "lut_reference": "",
    "timecode_source": "horloge", "multiview_cases": 4, "multiview_tally": {}, "multiview_sources": [],
    "fichiers_verifier": True, "corbeille_jours": 30, "fichiers_col_mac": 240, "dnd_visio": True, "barre_badges_apps": True, "presse_epingles": [], "menu_taille": "normal", "gestes": True,
    "notif_apercu": True,
    "notif_bloquees": [],
    "meteo_ville": "Paris",
    "meteo_lat": 48.8566,
    "meteo_lon": 2.3522,
    "meteo_unite": "celsius",
    "lumiere_nocturne": False,
    "nocturne_temp": 4000,
    "veille_ecran": 600, "veille_video": "",
    "verrou_actif": True,
    "mode_tournage": False,
    "profil": "normal",
    "timecode": False,
    "timecode_fps": 25,
    "projet_actif": "",
    "coins": {"hg": "rien", "hd": "rien", "bg": "rien", "bd": "bureau"},
    "icones_bureau": True,
    "reprise_session": False,
    "veille_mode": "horloge",
    "veille_delai": 300,
    "apercu_survol": True,
    "jeu_console": False,
    "mangohud": False,
    "jeu_30ips": False,
    "taille_texte": 1.0,
    "curseur_taille": 24,
    "police": "IBM Plex Sans",
    "montage_auto": True,
    "ecrans": {},
    "widgets": ["meteo", "systeme", "duo", "projet", "plan", "conducteur", "offload", "ndi", "media", "notes", "raccourcis"],
    "visite_faite": False,
}

EPINGLES_AVANT = {x + ".desktop" for x in ("xiii-parametres", "com.anthropic.Claude", "xiii-claude-code", "xiii-suite-accueil", "xiii-tally", "firefox-esr", "xiii-fichiers", "org.xfce.mousepad", "mpv", "steam",
                                           "xiii-bilan", "xiii-pilotes", "xiii-demarrage", "org.gnome.DiskUtility", "pavucontrol", "xiii-webcam")}

def charger():
    c = copy.deepcopy(DEFAUTS)
    try:
        with open(FICHIER) as f:
            d = json.load(f)
        if isinstance(d, dict):
            c.update({k: v for k, v in d.items() if k in DEFAUTS or k.startswith("x_")})
    except Exception:
        pass
    for k in ("epingles", "menu_epingles"):      # Thunar remplacé par Fichiers XIII (doublon retiré en saison 2)
        if isinstance(c.get(k), list) and "thunar.desktop" in c[k]:
            c[k] = list(dict.fromkeys("xiii-fichiers.desktop" if x == "thunar.desktop" else x for x in c[k]))
    if not c.get("rangement"):           # rangement (25/12) : épingles d'origine remplacées par celles du quotidien ; les vôtres restent, outils réunis compris
        c["rangement"] = True
        for k in ("epingles", "menu_epingles"):
            if set(c.get(k) or []) <= EPINGLES_AVANT: c[k] = list(DEFAUTS[k])
            else:
                from .ensemble import remplacer
                c[k] = remplacer(c[k])
    # styles en double retirés de la galerie (02/12) : chaque ancien choix est rangé sur le style gardé le plus proche
    for k, m in (("alttab_style", {"grille": "vignettes", "eventail": "vignettes"}), ("lanceur_style", {"haut": "centre", "sections": "centre"}),
                 ("modes_affichage", {"tuiles": "colonnes", "rail": "colonnes"}), ("theme", {"graphite": "sombre", "fluent": "onze"}),
                 ("connexion_modele", {"carte": "minimal", "glisse": "onze"}), ("barre_modele", {"fine": "", "studio": "", "onglets": ""})):
        if c.get(k) in m:
            if c[k] == "sections": c["lanceur_sections"] = True
            c[k] = m[c[k]]
    if c.get("connexion_fond", "").startswith("/"): c["connexion_image"] = c["connexion_fond"]          # l'image choisie et le mode (compte, flou, xiii) partageaient la même case
    if c.get("connexion_fond") not in ("compte", "flou", "xiii"): c["connexion_fond"] = "compte"
    if not c.get("studio_migre"):        # thème Studio appliqué une fois à tous (17/12) ; on peut revenir à l'ancien dans Paramètres
        c["studio_migre"] = True
        if c.get("theme") in ("sombre", "clair", "auto"): c["theme"] = "studio"
        if c.get("accent", "#f0b378").lower() == "#f0b378" and c.get("fond", "").startswith(FONDS + "/xiii-"): c["fond"] = FONDS + "/xiii-studio-clair.jpg"
    if not c.get("studio_lot2"):         # lot 2 de la refonte (18/12) : Alt + Espace façon Spotlight, une fois
        c["studio_lot2"] = True
        if c.get("theme", "studio").startswith("studio"):
            if c.get("lanceur_style", "centre") == "centre": c["lanceur_style"] = "spotlight"
            if c.get("barre_taille", "normale") == "normale": c["barre_taille"] = "petite"        # barre fine
    if not c.get("studio_lot6"):         # lot 6 (24/12) : paysage vivant par défaut, sauf si un fond a été choisi
        c["studio_lot6"] = True
        if not c.get("fond_dynamique") and not c.get("fond_anime") and c.get("fond", "").startswith(FONDS + "/xiii-studio"): c["fond_dynamique"] = "vivant"
    if not c.get("studio_lot5"):         # lot 5 (19/12) : écran de connexion et verrou « Épuré », une fois
        c["studio_lot5"] = True
        if c.get("theme", "studio").startswith("studio") and c.get("connexion_modele", "xiii") == "xiii": c["connexion_modele"] = "epure"
    return c

# réglages d'apparence : ceux que gardent les profils de personnalisation et l'export (Paramètres › Personnalisation)
CLES_PERSO = ("theme", "accent", "accent_fond", "accent_modes", "fond", "flou_panneaux", "icones_style", "curseur_style", "police", "police_mono", "taille_texte",
              "contraste", "densite", "animations", "animations_douces", "sons_feutres", "theme_heures", "lumiere_nocturne", "nocturne_heures", "nocturne_temp",
              "barre_modele", "barre_forme", "barre_position", "barre_taille", "barre_style", "barre_studio", "barre_icones_px", "barre_droite_masquee",
              "barre_secondaires", "barre_auto", "horloge_24h", "haut_secondes", "horloge_fuseau2", "alttab_style", "lanceur_style", "lanceur_sections",
              "modes_affichage", "connexion_modele", "connexion_message", "connexion_diaporama", "icones_bureau", "widgets_bureau", "bureau_tri", "bureau_taille",
              "fen_arrondi", "fen_ombres", "fen_bordure", "fen_bordure_accent", "fen_boutons", "fen_transparence_inactives", "menu_taille", "menu_colonnes",
              "menu_lignes", "menu_recents_nb", "menu_recommandes", "centre_masquees", "centre_ordre", "notif_position", "notif_duree")


def ecrire_json(f, d, droits=0o644, **k):
    """Écrit d'un bloc : une coupure ou un disque plein laisse l'ancien fichier entier au lieu d'un fichier vide."""
    os.makedirs(os.path.dirname(f) or ".", exist_ok=True); t = "%s.tmp%d" % (f, os.getpid())
    try:
        with open(os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, droits), "w", encoding="utf-8") as o: json.dump(d, o, **k)
        os.replace(t, f)
    finally:
        if os.path.exists(t): os.remove(t)


def adapter_deb(f):
    """Paquet fait pour Ubuntu : certaines bibliothèques y portent un nom en « t64 » que Debian n'a pas pris. Même bibliothèque, on corrige le nom demandé."""
    import re, shutil, subprocess, tempfile
    def connu(p):
        o = subprocess.run(["apt-cache", "policy", p], capture_output=True, text=True, env=dict(os.environ, LC_ALL="C")).stdout
        return "Candidate:" in o and "Candidate: (none)" not in o
    dep = subprocess.run(["dpkg-deb", "-f", f, "Depends"], capture_output=True, text=True).stdout
    N = [n for n in set(re.findall(r"[a-z0-9.+-]+t64\b", dep)) if not connu(n) and connu(n[:-3])]
    if not N: return f
    d = tempfile.mkdtemp()
    try:
        subprocess.run(["dpkg-deb", "-R", f, d + "/p"], check=True); c = d + "/p/DEBIAN/control"; t = open(c).read()
        for n in N: t = re.sub(r"(?<![a-z0-9.+-])%s(?![a-z0-9.+-])" % re.escape(n), n[:-3], t)
        open(c, "w").write(t); subprocess.run(["dpkg-deb", "--root-owner-group", "-b", d + "/p", f], check=True, capture_output=True)
    finally: shutil.rmtree(d, ignore_errors=True)
    return f

def telecharger(url, dest, avance=None, delai=60):
    """Télécharge url dans dest. Une connexion qui ne répond plus s'arrête au bout de « delai » secondes, un fichier incomplet n'est jamais gardé."""
    import urllib.request
    q = urllib.request.Request(url, headers={"User-Agent": "OS-XIII"}); t = dest + ".partiel"; lu = 0
    try:
        with urllib.request.urlopen(q, timeout=delai) as r, open(t, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0)
            while b := r.read(1 << 18):
                f.write(b); lu += len(b)
                if avance and total: avance(lu / total)
        if lu < total: raise OSError("téléchargement interrompu (%d octets sur %d)" % (lu, total))
        os.replace(t, dest); return dest
    finally:
        if os.path.exists(t): os.remove(t)


def enregistrer(c):
    os.makedirs(DOSSIER, exist_ok=True)
    tmp = FICHIER + ".tmp"
    with open(tmp, "w") as f:
        json.dump(c, f, ensure_ascii=False, indent=2)
    os.replace(tmp, FICHIER)

HISTO = os.path.join(DOSSIER, "historique.json")
SANS_HISTO = {"epingles", "menu_epingles", "ecrans", "visite_faite", "meteo_lat", "meteo_lon"}

def historique():
    try:
        return json.load(open(HISTO))
    except Exception:
        return []

def modifier(_histo=True, **kw):
    """Enregistre des réglages ; garde l'ancienne valeur pour pouvoir annuler (Paramètres › Historique)."""
    c = charger()
    # accent assorti au fond d'écran : recalculé à chaque changement de fond (ou de thème clair / sombre)
    if (kw.get("accent_auto") or (c.get("accent_auto") and kw.get("accent_auto") is not False)) and ("fond" in kw or "theme" in kw or kw.get("accent_auto")) and "accent" not in kw:
        try:
            from . import theme
            f = kw.get("fond", c.get("fond"))
            t = theme.theme_effectif(dict(c, **kw))
            a = theme.accent_du_fond(f, clair=t in ("clair", "sobrec", "soleil", "sepia", "glace", "relief")) if f and not theme.fond_par_defaut(f) else None
            if a: kw["accent"] = a
        except Exception:
            pass
    # Façon Windows 11 / macOS : le thème impose sa disposition (barre centrée, Dock…) ; l'ancienne revient avec un thème XIII
    if "theme" in kw and kw["theme"] != c.get("theme"):
        try:
            from . import imitation as IM
            av, ap = IM.de(c.get("theme")), IM.de(kw["theme"])
            if ap:
                if not av: kw.setdefault("avant_imitation", {k: c.get(k) for k in IM.CLES_DISPOSITION if k in c})
                for k, v in IM.DISPOSITIONS[ap].items(): kw.setdefault(k, v)
            elif av and c.get("avant_imitation"):
                for k, v in c["avant_imitation"].items(): kw.setdefault(k, v)
                kw["avant_imitation"] = None
        except Exception:
            pass
        # Glace et Relief viennent avec leurs fonds : le paysage vivant s'efface, et revient avec un autre thème s'il n'a pas été remplacé entre-temps
        av, ap = (str(t or "").startswith(("glace", "relief")) for t in (c.get("theme"), kw["theme"]))
        if ap and not av and c.get("fond_dynamique") == "vivant" and "fond_dynamique" not in kw: kw.update(fond_dynamique="", avant_glace="vivant")
        elif av and not ap and c.get("avant_glace"):
            if not c.get("fond_dynamique") and any(x in c.get("fond", "") for x in ("/xiii-glace", "/xiii-relief")): kw.setdefault("fond_dynamique", c["avant_glace"])
            kw["avant_glace"] = None
    avant = {k: c.get(k) for k in kw if c.get(k) != kw[k]}
    c.update(kw); enregistrer(c)
    if _histo and avant and not (set(avant) <= SANS_HISTO):
        import time
        h = historique()
        h.insert(0, {"t": time.time(), "avant": avant, "apres": {k: kw[k] for k in avant}})
        try:
            ecrire_json(HISTO, h[:60], ensure_ascii=False)
        except Exception:
            pass
    return c

def surveiller(rappel):
    """Appelle rappel(config) quand le fichier change. Garder la référence retournée."""
    os.makedirs(DOSSIER, exist_ok=True)
    mon = Gio.File.new_for_path(FICHIER).monitor_file(Gio.FileMonitorFlags.NONE, None)
    etat = {"id": 0}
    def changed(*_):
        if etat["id"]:
            GLib.source_remove(etat["id"])
        def fire():
            etat["id"] = 0; rappel(charger()); return False
        etat["id"] = GLib.timeout_add(150, fire)
    mon.connect("changed", changed)
    return mon
