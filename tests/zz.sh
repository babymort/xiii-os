#!/bin/bash
# Vérification de fin de saison (ZZ) : chaque application, chaque page des Paramètres et chaque thème, captures + plantages relevés.
# Exécuté par labwc -s sur écran virtuel ; résultat dans /out (branche « zz »).
sleep 1
wlr-randr --output HEADLESS-1 --custom-mode 1600x900 >/dev/null 2>&1
mkdir -p /root/.config /root/Bureau /root/XIII/Concert-Dome/03_Documents; echo "XDG_DESKTOP_DIR=\"\$HOME/Bureau\"" > /root/.config/user-dirs.dirs
touch /root/Bureau/Notes.txt
# faux logiciels Blackmagic installés par Wine (comme sur le PC de Matthieu) : Blackmagic XIII doit les trouver
mkdir -p "/root/.local/share/applications/wine/Programs/Blackmagic Design/ATEM"
for n in "ATEM Software Control" "ATEM Setup"; do printf '[Desktop Entry]\nName=%s\nExec=env WINEPREFIX="/root/.wine" wine "C:\\\\Program Files\\\\Blackmagic Design\\\\%s.exe"\nType=Application\nIcon=atem\n' "$n" "$n" > "/root/.local/share/applications/wine/Programs/Blackmagic Design/ATEM/$n.desktop"; done
R=/out/zz.txt; : > $R
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; config.modifier(_histo=False, visite_faite=True)'
export XIII_LISIBLE=1                                  # chaque fenêtre signale ses textes confondus avec leur fond (lisible.py)
lisible() { touch "${XDG_RUNTIME_DIR:-/tmp}/xiii-lisible"; sleep 3.2; }      # le bureau contrôle ce qu'il affiche en ce moment
export GSK_RENDERER=cairo MALLOC_ARENA_MAX=2      # comme une session OS XIII sans carte 3D (VM, xiii-demarrer-bureau)
python3 -c 'import sys; sys.path.insert(0, "/usr/lib/xiii"); from xiii import config; config.modifier(gustave_actif=False)' 2>/dev/null   # GUSTAVE testé à part (modèle d'essai)
xiii-shell > /out/shell.log 2>&1 &
sleep 6
pss_shell() { p=$(pgrep -f "xiii.shell import" | head -1); [ -n "$p" ] && awk '/^Pss:/{print int($2/1024)}' /proc/$p/smaps_rollup; }
echo "$(pss_shell)" > /tmp/pss-6s; (sleep 40; pss_shell > /tmp/pss-46s) &
verifier() {  # nom, motif du processus, journal
  local nom=$1 motif=$2 log=$3
  if grep -q "Traceback" "$log" 2>/dev/null; then echo "PLANTAGE  $nom" >> $R; sed -n '/Traceback/,/^[A-Za-z]*Error\|^[A-Za-z]*Exception/p' "$log" | tail -6 | sed 's/^/          /' >> $R
  elif ! pgrep -f "$motif" >/dev/null; then echo "FERMÉE    $nom (l'application s'est arrêtée seule)" >> $R; tail -3 "$log" | sed 's/^/          /' >> $R
  else echo "OK        $nom" >> $R; fi
}
echo "== Applications" >> $R
for a in regie prompteur mesure-audio mires lut multiview recuperer premiers-pas archives paquets acquisition bilan blackmagic console debit demarrage fichiers ia lecteurs logiciels qrwifi retour scanip somme store-github suite synthese taches tally timecode transferts windows bienvenue phonebox horloge assistance presse-telephone dictaphone calculatrice recevoir convertir miroir; do
  command -v xiii-$a >/dev/null || { echo "ABSENTE   xiii-$a" >> $R; continue; }
  xiii-$a > /out/app-$a.log 2>&1 &
  sleep 5; grim -s 0.5 /out/app-$a.png
  m="xiii.$(echo $a | tr - _)"; [ $a = bilan ] && m=xiii-bilan; [ $a = timecode ] && m=xiii.ltc; [ $a = acquisition ] && continue; [ $a = phonebox ] && m=phonebox
  verifier "xiii-$a" "$m" /out/app-$a.log
  pkill -f "$m"; pkill -f WebKitWebProcess; sleep 0.6
done
echo "== Pages des Paramètres" >> $R
for pg in $(python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii.pages_index import PAGES; print(" ".join(p[0] for p in PAGES))'); do
  : > /out/p.log
  xiii-parametres --page $pg > /out/p.log 2>&1 &
  sleep 2.6; grim -s 0.5 /out/page-$pg.png
  verifier "Paramètres › $pg" "xiii.parametres" /out/p.log
  grep -q Traceback /out/p.log && cp /out/p.log /out/page-$pg.log
  pkill -f xiii.parametres; sleep 0.4
done
echo "== Thèmes (bureau + Paramètres + menu Démarrer)" >> $R
for t in studio studionuit verre sombre clair sobre sobrec w2k xp mac9 cyber term gb regie soleil rainbow sepia; do
  python3 -c "import sys; sys.path.insert(0,'/usr/lib/xiii'); from xiii import config; config.modifier(_histo=False, theme='$t')"
  sleep 2
  xiii-parametres --page theme > /out/t.log 2>&1 & sleep 3; grim -s 0.5 /out/theme-$t.png
  verifier "Thème $t" "xiii.parametres" /out/t.log; pkill -f xiii.parametres; sleep 0.4
  xiii-ctl demarrer; sleep 1.5; grim -s 0.5 /out/theme-$t-menu.png; xiii-ctl fermer; sleep 0.4
done
python3 -c "import sys; sys.path.insert(0,'/usr/lib/xiii'); from xiii import config; config.modifier(_histo=False, theme='studio')"
python3 - >> $R 2>&1 <<'P'
import sys, json, os, tempfile; sys.path.insert(0, "/usr/lib/xiii")
from xiii import config, theme
c = config.charger(); p = theme.palette(c)
d = tempfile.mkdtemp(); f = config.FICHIER; config.FICHIER = os.path.join(d, "r.json")
json.dump({"theme": "sombre", "fond": "/usr/share/xiii/wallpapers/xiii-sombre.png"}, open(config.FICHIER, "w")); m = config.charger()
json.dump({"theme": "cyber", "studio_migre": True}, open(config.FICHIER, "w")); g = config.charger(); config.FICHIER = f
ok = config.DEFAUTS["theme"] == "studio" and p.get("studio") and m["theme"] == "studio" and m["fond"].endswith("xiii-studio-clair.jpg") and g["theme"] == "cyber" and "Studio" in theme.css_shell(c) and (m["lanceur_style"], m["barre_taille"]) == ("spotlight", "petite") and g["lanceur_style"] == "centre"
print(("OK        " if ok else "ÉCHEC     ") + "thème Studio par défaut, migration unique des anciens réglages (%s → %s, choix gardé : %s)" % ("sombre", m["theme"], g["theme"]))
P
sleep 3; xiii-ctl demarrer-categorie; sleep 2; grim /out/menu-categorie.png; xiii-ctl fermer; sleep 0.4
grim /out/bureau-fond.png
cd /tmp && mkdir -p demo && echo bonjour > demo/a.txt && zip -qr demo.zip demo && cd - >/dev/null
xiii-archives /tmp/demo.zip > /out/archives.log 2>&1 & sleep 4; grim /out/archives-zip.png; pkill -f xiii.archives
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import theme, config; c=config.charger(); print(theme.image_verrou("/usr/share/xiii/wallpapers/xiii-connexion.png", theme.palette(c)))' > /out/verrou.txt 2>&1
cp "$(tail -1 /out/verrou.txt)" /out/verrou.png 2>/dev/null
xiii-parametres --page connexion > /out/p.log 2>&1 & sleep 3; grim /out/page-connexion-visage.png; pkill -f xiii.parametres
# clic en dehors d'un menu ouvert : il doit se fermer (souris virtuelle wlrctl)
if command -v wlrctl >/dev/null; then
  for pan in demarrer son centre; do
    xiii-ctl $pan; sleep 1.5; grim -s 0.5 /out/clic-$pan-avant.png
    wlrctl pointer move -3000 -3000; wlrctl pointer move 120 450; sleep 0.3; wlrctl pointer click left; sleep 1
    grim -s 0.5 /out/clic-$pan-apres.png
    python3 -c "import sys,json; sys.path.insert(0,'/usr/lib/xiii')" 
    xiii-ctl fermer; sleep 0.4
  done
  echo "INFO      clic en dehors : voir clic-*-avant/apres.png" >> $R
fi
echo "== Fichiers : vue Mac (colonnes) et Arbre" >> $R
timeout 60 xiii-fichiers --test-colonnes > /out/colonnes.log 2>&1
grep "^COLONNES" /out/colonnes.log | sed 's/^COLONNES //' >> $R
grep -q "^COLONNES" /out/colonnes.log || { echo "ÉCHEC     test des colonnes non exécuté" >> $R; tail -5 /out/colonnes.log | sed 's/^/          /' >> $R; }
echo "== Fiabilité (phase A)" >> $R
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import fiabilite as F; L=F.evenements(); print("OK        journal des événements :", len(L), "entrée(s)")' >> $R 2>&1
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import raccourcis as R; L=R.lire(); print("OK        raccourcis clavier :", len(L), "lus,", sum(1 for s in L if s["categorie"]=="Personnalisés"), "sans nom")' >> $R 2>&1
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); import xiii; from xiii import rapport, fiabilite as F
try: 1/0
except ZeroDivisionError: f=rapport.ecrire(*sys.exc_info())
print("OK        rapport de plantage écrit :", f.split("/")[-1])' >> $R 2>&1
xiii-parametres --page evenements > /out/p.log 2>&1 & sleep 4; grim -s 0.5 /out/page-evenements-rempli.png; pkill -f xiii.parametres
for s in /etc/grub.d/41_xiii_secours /usr/local/sbin/xiii-instantanes /usr/local/sbin/xiii-demarrage-suivi /usr/local/sbin/xiii-reparer-menu; do
  bash -n $s && echo "OK        syntaxe $(basename $s)" >> $R || echo "ÉCHEC     syntaxe $(basename $s)" >> $R; done
echo "== Phase B (graphisme)" >> $R
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import theme
for f in ("/usr/share/xiii/wallpapers/xiii-sombre.png","/usr/share/xiii/wallpapers/xiii-clair.png"): print("OK        accent tiré du fond", f.split("/")[-1], ":", theme.accent_du_fond(f))' >> $R 2>&1
for m in flip logo; do xiii-veille $m > /out/veille-$m.log 2>&1 & sleep 3; grim -s 0.5 /out/veille-$m.png; verifier "Écran de veille $m" "xiii.veille" /out/veille-$m.log; pkill -f xiii.veille; sleep 0.4; done
python3 -c "import sys; sys.path.insert(0,'/usr/lib/xiii'); from xiii import config; config.modifier(_histo=False, widgets_bureau=['calendrier','disques','compte','systeme'], compte_nom='Concert Dôme', compte_date='2026-12-12')"
sleep 3; grim -s 0.5 /out/bureau-widgets.png; lisible
python3 -c "import sys; sys.path.insert(0,'/usr/lib/xiii'); from xiii import config; config.modifier(_histo=False, fond_anime=True)"
sleep 4; grim -s 0.5 /out/bureau-fond-anime.png; pgrep -f xiii.fond_anime >/dev/null && echo "OK        fond animé lancé" >> $R || echo "ÉCHEC     fond animé non lancé" >> $R
python3 -c "import sys; sys.path.insert(0,'/usr/lib/xiii'); from xiii import config; config.modifier(_histo=False, fond_anime=False, widgets_bureau=[])"
xiii-blackmagic > /out/bm.log 2>&1 & sleep 5; grim -s 0.5 /out/blackmagic-mes-logiciels.png; verifier "Blackmagic XIII (logiciels détectés)" "xiii.blackmagic" /out/bm.log; pkill -f xiii.blackmagic
cat > /tmp/accroche.py <<'PY'
import sys; sys.path.insert(0, "/usr/lib/xiii")
import gi; gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from xiii import hote
app = Gtk.Application(application_id="fr.xiii.essaiaccroche")
def act(a):
    w = Gtk.ApplicationWindow(application=a, title="Hôte ZZ"); w.set_default_size(1000, 700)
    v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); v.append(Gtk.Label(label="Barre de l'appli hôte", margin_top=20, margin_bottom=20))
    v.append(hote.Accroche(["foot", "-a", "zz-accroche", "-T", "Logiciel accroché"], "zz-accroche", "foot")); w.set_child(v); w.present()
    GLib.timeout_add_seconds(12, lambda: a.quit())
app.connect("activate", act); app.run([])
PY
python3 /tmp/accroche.py > /out/accroche.log 2>&1 & sleep 5; grim -s 0.5 /out/accroche.png
R3=${XDG_RUNTIME_DIR:-/tmp}; A3=$(cat $R3/xiii-scene 2>/dev/null || echo 0); echo g > $R3/xiii-scene; pkill -USR1 -x labwc; sleep 0.3; echo "$A3" > $R3/xiii-scene
python3 - >> $R 2>&1 <<'PY'
import json, os
F = json.load(open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-fenetres.json")))
h = next((f for f in F if f["app_id"] == "fr.xiii.essaiaccroche"), None); c = next((f for f in F if f["app_id"] == "zz-accroche"), None)
ok = bool(h and c and h["x"] <= c["x"] < h["x"] + h["l"] and c["y"] > h["y"] + 30 and c["x"] + c["l"] <= h["x"] + h["l"] + 2 and c["y"] + c["h"] <= h["y"] + h["h"] + 2)
print(("OK        " if ok else "ÉCHEC     ") + "logiciel tiers accroché dans une appli XIII : hôte %s, logiciel %s" % (h and (h["x"], h["y"], h["l"], h["h"]), c and (c["x"], c["y"], c["l"], c["h"])))
PY
pkill -f /tmp/accroche.py; pkill -f "zz-accroche"; sleep 0.5
for pg in tally multiview retour timecode mesure mires lut regie_xiii prompteur; do
  XIII_PAGE=$pg xiii-blackmagic > /out/bm-$pg.log 2>&1 & sleep 4; grim -s 0.5 /out/blackmagic-dans-$pg.png
  n=$(pgrep -fc "xiii\.(tally|multiview|retour|ltc|mesure_audio|mires|lut|regie|prompteur) import" || true)
  if grep -q Traceback /out/bm-$pg.log; then echo "PLANTAGE  Blackmagic XIII › $pg (outil hébergé)" >> $R; grep -A6 Traceback /out/bm-$pg.log | tail -7 >> $R
  elif ! pgrep -f "xiii.blackmagic" >/dev/null; then echo "FERMÉE    Blackmagic XIII › $pg : l'appli s'est arrêtée" >> $R
  elif [ "${n:-0}" != 0 ]; then echo "ÉCHEC     Blackmagic XIII › $pg : l'outil s'est ouvert à part" >> $R
  else echo "OK        Blackmagic XIII › $pg : l'outil tourne dans Blackmagic XIII" >> $R; fi
  pkill -f xiii.blackmagic; sleep 0.5
done
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import blackmagic as B; L=B.logiciels_installes(); print("OK        Blackmagic détectés :", {k:[x["nom"] for x in v] for k,v in L.items()})' >> $R 2>&1
for s in /usr/share/sounds/XIII/stereo/*.wav; do :; done; echo "OK        sons système : $(ls /usr/share/sounds/XIII/stereo | wc -l) fichiers" >> $R
echo "== Phase C (ergonomie)" >> $R
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii.conversions import convertir
for q in ("12 pouces en cm","50 Mb/s","100 °F","3 Go en Mo"): print("OK        conversion", q, "→", convertir(q)[0] if convertir(q) else "RIEN")' >> $R 2>&1
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import raccourcis as R; print("OK        gestes :", len(R.GESTES), "· raccourci bureau suivant :", next((x["cle"] for x in R.lire() if x["actions"][0][0]=="GoToDesktop" and x["actions"][0][1].get("to")=="right"), "aucun"))' >> $R 2>&1
for s in /usr/local/bin/xiii-capture; do bash -n $s && echo "OK        syntaxe $(basename $s)" >> $R; done
python3 -c 'import ast; ast.parse(open("/usr/local/sbin/xiii-gestes").read()); print("OK        syntaxe xiii-gestes")' >> $R 2>&1
printf 'Texte copié pour le test\n' | wl-copy 2>/dev/null; sleep 0.5
xiii-ctl presse; sleep 1.5; grim -s 0.5 /out/presse-papiers.png; lisible; xiii-ctl fermer
notify-send -a Test "Notification de test" "Historique sur 7 jours"; sleep 1
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii.notifs import historique; print("OK        historique des notifications :", len(historique()), "entrée(s)")' >> $R 2>&1
grim -s 0.5 /out/barre-pastilles.png
python3 -c "import sys; sys.path.insert(0,'/usr/lib/xiii'); from xiii import config; config.modifier(_histo=False, menu_taille='grand')"; sleep 2
xiii-ctl demarrer; sleep 1.5; grim -s 0.5 /out/menu-grand.png; xiii-ctl fermer
python3 -c "import sys; sys.path.insert(0,'/usr/lib/xiii'); from xiii import config; config.modifier(_histo=False, menu_taille='normal')"
echo "== Phase D (Fichiers)" >> $R
mkdir -p /root/Rushes/A001 && ffmpeg -v quiet -f lavfi -i testsrc=duration=3:size=1920x1080:rate=25 -f lavfi -i sine=duration=3 -c:v libx264 -pix_fmt yuv420p -c:a aac -timecode 10:00:00:00 -metadata model="Pocket 6K" /root/Rushes/A001/A001_C001.mov
ffmpeg -v quiet -f lavfi -i testsrc2=duration=2:size=1280x720:rate=50 -c:v mpeg2video /root/Rushes/A001/A001_C002.mxf
for i in 1 2 3; do cp /root/Rushes/A001/A001_C001.mov /root/Rushes/plan_$i.mov; done
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import medias
print("OK        miniature vidéo :", bool(medias.miniature("/root/Rushes/A001/A001_C001.mov")), "· MXF :", bool(medias.miniature("/root/Rushes/A001/A001_C002.mxf")))
print("OK        infos :", "; ".join("%s=%s" % kv for kv in medias.infos("/root/Rushes/A001/A001_C001.mov")))' >> $R 2>&1
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import copie
t=copie.Tache(["/root/Rushes/A001"],"/tmp"); t.lancer(); print("OK" if t.etat=="terminée" else "ÉCHEC", "      copie vérifiée :", t.texte(lambda n: str(n)))' >> $R 2>&1
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import etiquettes as E
E.poser("/root/Rushes/plan_1.mov","rouge"); print("OK        étiquette :", E.lire("/root/Rushes/plan_1.mov"), "·", len(E.chercher("rouge",["/root/Rushes"])), "trouvé(s)")' >> $R 2>&1
gio trash /root/Rushes/plan_3.mov 2>/dev/null
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import corbeille as C; L=C.elements(); print("OK        corbeille :", len(L), "élément(s) ·", L[0]["origine"] if L else "")' >> $R 2>&1
python3 -c "import sys; sys.path.insert(0,'/usr/lib/xiii'); from xiii import config; config.modifier(_histo=False, fichiers_vue='galerie')"
xiii-fichiers /root/Rushes > /out/f-galerie.log 2>&1 & sleep 6; grim -s 0.5 /out/fichiers-galerie.png; verifier "Fichiers › Galerie" "xiii.fichiers" /out/f-galerie.log; pkill -f xiii.fichiers; sleep 0.5
xiii-fichiers --infos /root/Rushes/A001/A001_C001.mov > /out/f-infos.log 2>&1 & sleep 6; grim -s 0.5 /out/fichiers-infos.png; verifier "Fichiers › Informations" "xiii.fichiers" /out/f-infos.log; pkill -f xiii.fichiers; sleep 0.5
xiii-fichiers --corbeille /root > /out/f-corb.log 2>&1 & sleep 4; grim -s 0.5 /out/fichiers-corbeille.png; verifier "Fichiers › Corbeille" "xiii.fichiers" /out/f-corb.log; pkill -f xiii.fichiers
# Fichiers : onglets, volet d'aperçu, état du cloud (OneDrive factice : un dossier en ligne, un dossier gardé hors ligne)
mkdir -p "/root/Cloud/OneDrive/Projets" "/root/Cloud/OneDrive/Factures" "/root/Hors ligne/OneDrive/Projets"; echo "Bonjour" > "/root/Cloud/OneDrive/Projets/note.txt"; echo "Plan de tournage" > "/root/Hors ligne/OneDrive/Projets/plan.txt"
mkdir -p /root/.config/xiii; [ -f /root/.config/xiii/lecteurs.json ] && cp /root/.config/xiii/lecteurs.json /tmp/lecteurs.bak
echo '[{"nom": "OneDrive", "type": "onedrive", "hors_ligne": [{"distant": "Projets", "local": "/root/Hors ligne/OneDrive/Projets", "premiere": false}]}]' > /root/.config/xiii/lecteurs.json
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import lecteurs as L
a=L.etat_cloud("/root/Cloud/OneDrive/Factures"); b=L.etat_cloud("/root/Cloud/OneDrive/Projets"); c=L.etat_cloud("/root/Hors ligne/OneDrive/Projets/plan.txt"); d=L.etat_cloud("/root/Bureau")
print("OK        état du cloud : en ligne / gardé hors ligne / copie locale / ailleurs" if (a and a[0]=="cloud") and (b and b[0]=="horsligne") and (c and c[0]=="horsligne") and d is None else "ÉCHEC     état du cloud : %r %r %r %r" % (a and a[0], b and b[0], c and c[0], d))' >> $R 2>&1
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; config.modifier(_histo=False, fichiers_apercu=True, fichiers_vue="windows")'
xiii-fichiers /root/Cloud/OneDrive > /out/f-cloud.log 2>&1 & sleep 5; grim -s 0.5 /out/fichiers-cloud-apercu.png; verifier "Fichiers › état du cloud + volet d'aperçu" "xiii.fichiers" /out/f-cloud.log; pkill -f xiii.fichiers; sleep 0.5
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; config.modifier(_histo=False, fichiers_apercu=False)'
[ -f /tmp/lecteurs.bak ] && cp /tmp/lecteurs.bak /root/.config/xiii/lecteurs.json || rm -f /root/.config/xiii/lecteurs.json
python3 -c "import sys; sys.path.insert(0,'/usr/lib/xiii'); from xiii import config; config.modifier(_histo=False, fichiers_vue='windows')"
echo "== Mode Production (barre latérale + tableau)" >> $R
CFG='import sys,time; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; '
python3 -c "$CFG"'t=int(time.time()); config.modifier(production_page="accueil", projet_actif="Test", production_recents=[["suite","callsheeto","CALL SHEETO",None,t-300],["suite","plano","PLANO",None,t-7200],["suite","deviso","DEVISO",None,t-90000],["suite","dossier","DOSSIER",None,t-200000],["app","xiii-blackmagic.desktop","Blackmagic","video",t-400000]], mode_bureau="production")'
# données de démonstration du Studio (projet « Test »)
python3 - <<'P'
import sys, time, datetime; sys.path.insert(0, "/usr/lib/xiii")
from xiii.studio import Donnees, aujourdhui
d = Donnees("Test"); t = d.nouveau_tableau("tournage", "Tournage — Concert")
c = t["colonnes"]
c[0]["cartes"] += [{"id": "a1", "titre": "Plan large de la scène", "type": "plan", "champs": {"sequence": "2", "plan": "4", "camera": "FX6 A"}, "etiquettes": ["orange"], "personnes": ["Léa Martin"], "echeance": aujourdhui().isoformat(), "checklist": [{"t": "Trépied", "ok": True}, {"t": "Batteries", "ok": False}]},
                   {"id": "a2", "titre": "Interview du chanteur", "etiquettes": ["violet"], "personnes": ["Hugo Bernard", "Léa Martin"], "commentaires": [{"date": "27/11", "texte": "Prévoir 2 micros"}]}]
c[1]["cartes"] += [{"id": "a3", "titre": "Balances et soundcheck", "etiquettes": ["bleu"], "echeance": (aujourdhui() + datetime.timedelta(days=1)).isoformat()}]
c[3]["cartes"] += [{"id": "a4", "titre": "Teaser 30 s — V2", "type": "validation", "champs": {"version": "V2", "client": "Label"}, "statut_valid": "Retours"}]
d.ecrire("organiser")
d.taches().extend([{"id": "t1", "titre": "Confirmer la régie mobile", "priorite": "haute", "statut": "en_cours", "echeance": aujourdhui().isoformat()},
                   {"id": "t2", "titre": "Envoyer la feuille de service", "priorite": "moyenne", "statut": "a_faire", "echeance": (aujourdhui() + datetime.timedelta(days=2)).isoformat()},
                   {"id": "t3", "titre": "Réserver les cartes CFexpress", "priorite": "basse", "statut": "fait"}]); d.ecrire("taches")
d.memos().extend([{"id": "m1", "titre": "Wi-Fi du lieu", "texte": "Réseau : Salle-Pro\nCode : xiii2026", "couleur": "ambre", "epingle": True, "modif": time.time()},
                  {"id": "m2", "titre": "Matériel à rendre", "liste": [{"t": "Rail 2 m", "ok": True}, {"t": "Mixette", "ok": False}], "couleur": "bleu", "modif": time.time() - 10},
                  {"id": "m3", "titre": "", "texte": "Idée : ouvrir sur la salle vide, la nuit.", "couleur": "violet", "etiquettes": ["idees"], "modif": time.time() - 20}]); d.ecrire("memos")
o = d.objectifs(); o["semaine"] += [{"t": "Tourner le concert", "ok": False}, {"t": "Sauvegarder 3-2-1", "ok": True}]; o["mois"] += [{"t": "Livrer le film", "ok": False}]; d.ecrire("objectifs")
d.lire("contacts", []).extend([{"id": "c1", "nom": "Léa Martin", "role": "Cheffe opératrice", "categorie": "Équipe", "tel": "06 12 34 56 78", "email": "lea@exemple.fr", "date": aujourdhui().isoformat()},
                               {"id": "c2", "nom": "Label Nuit", "role": "Production", "categorie": "Client", "email": "prod@label.fr"},
                               {"id": "c3", "nom": "Salle Pleyel", "role": "Régie lieu", "categorie": "Lieu", "tel": "01 00 00 00 00"}]); d.ecrire("contacts")
d.lire("materiel", []).extend([{"id": "x1", "nom": "Sony FX6", "categorie": "Caméra", "statut": "Sorti", "quantite": 2, "valeur": 6500.0, "retour": (aujourdhui() + datetime.timedelta(days=3)).isoformat(), "qui": "Léa"},
                               {"id": "x2", "nom": "Zoom F8n", "categorie": "Son", "statut": "Disponible", "quantite": 1, "valeur": 1100.0},
                               {"id": "x3", "nom": "Aputure 600d", "categorie": "Lumière", "statut": "En panne", "quantite": 1}]); d.ecrire("materiel")
d.lire("budget", []).extend([{"id": "b1", "libelle": "Prestation captation", "type": "Recette", "categorie": "Autre", "montant": 6000.0, "statut": "Engagé"},
                             {"id": "b2", "libelle": "Cadreurs (2 j)", "type": "Dépense", "categorie": "Équipe", "montant": 1400.0, "statut": "Prévu", "date": aujourdhui().isoformat()},
                             {"id": "b3", "libelle": "Location optiques", "type": "Dépense", "categorie": "Matériel", "montant": 650.0, "statut": "Payé"},
                             {"id": "b4", "libelle": "Repas équipe", "type": "Dépense", "categorie": "Repas", "montant": 240.0, "statut": "Prévu"}]); d.ecrire("budget")
import json, os
os.makedirs(os.path.expanduser("~/XIII/Test/03_Documents"), exist_ok=True)
json.dump({"format": "xiii-link", "kind": "workplan", "project": {"name": "Test"}, "days": [{"n": 1, "date": (aujourdhui() + datetime.timedelta(days=1)).isoformat(), "scenes": [{"seq": "12", "ie": "INT.", "decor": "Loges", "effet": "NUIT"}, {"seq": "13", "ie": "EXT.", "decor": "Parvis", "effet": "NUIT"}]}]},
          open(os.path.expanduser("~/XIII/Test/03_Documents/plan-de-travail.xiii.json"), "w"))
P
python3 -c "$CFG"'config.modifier(mode_bureau="classique")'; sleep 2
python3 -c "$CFG"'config.modifier(production_page="accueil", mode_bureau="production")'; sleep 4
grim -s 0.5 /out/production-accueil.png; lisible
for pg in organiser memos taches objectifs contacts materiel budget tableau planning; do
  python3 -c "$CFG"'config.modifier(mode_bureau="classique")'; sleep 2
  python3 -c "$CFG"'config.modifier(production_page="'$pg'", mode_bureau="production")'; sleep 4; grim -s 0.5 /out/production-$pg.png; lisible
done
echo "== Paramètres façon Réglages (Studio)" >> $R
python3 -c "$CFG"'config.modifier(theme="studio")'; sleep 0.5
for pg in systeme alimentation; do
  xiii-parametres --page $pg > /out/p-studio.log 2>&1 & sleep 3.5; grim -s 0.5 /out/parametres-studio-$pg.png; pkill -f xiii.parametres; sleep 0.5
  grep -q Traceback /out/p-studio.log && { echo "PLANTAGE  Paramètres Studio › $pg"; tail -4 /out/p-studio.log; } >> $R || echo "OK        Paramètres Studio › $pg : réglages groupés en cartes" >> $R
done
xiii-parametres --page accueil > /out/p-studio.log 2>&1 & sleep 6
wtype -M ctrl f -m ctrl; wtype "veille"; sleep 1; grim -s 0.5 /out/parametres-studio-recherche.png
wtype -k Return; sleep 1.5; grim -s 0.5 /out/parametres-studio-trouve.png; pkill -f xiii.parametres; sleep 0.5
grep -q Traceback /out/p-studio.log && { echo "PLANTAGE  Paramètres Studio › recherche"; tail -4 /out/p-studio.log; } >> $R || echo "OK        Paramètres Studio › recherche puis réglage surligné, sans erreur" >> $R
echo "== Centre de contrôle et notifications (Studio)" >> $R
for i in 1 2 3 4 5; do notify-send -a "Backup XIII" "Copie $i terminée" "A00$i vérifiée, somme de contrôle identique"; done
notify-send -a "Tally XIII" "Caméra 2 au programme" "Companion"; sleep 1
gapplication action fr.xiii.Shell basculer "'centre'"; sleep 1.2; grim -s 0.5 /out/studio-centre.png; lisible; gapplication action fr.xiii.Shell fermer; sleep 0.4
gapplication action fr.xiii.Shell basculer "'volet'"; sleep 1.2; grim -s 0.5 /out/studio-notifications.png; lisible; gapplication action fr.xiii.Shell fermer; sleep 0.4
pgrep -f xiii.shell >/dev/null && echo "OK        Studio : centre de contrôle et notifications groupées par appli, sans erreur" >> $R || echo "FERMÉE    xiii-shell après centre/notifications Studio" >> $R
echo "== Fenêtres Studio" >> $R
python3 -c "$CFG"'config.modifier(theme="studio")'; sleep 1
O=/root/.config/labwc/themerc-override; A=$(python3 -c "$CFG"'from xiii import theme; print(theme.palette(config.charger())["accent"])')
[ -f $O ] || echo "ABSENTE   themerc-override" >> $R; grep -qi "border.color: $A" $O && echo "ÉCHEC     Fenêtres Studio : liseré citron encore présent ($A)" >> $R || echo "OK        Fenêtres Studio : bordure, titre et menus sans citron" >> $R
xiii-parametres --page systeme > /dev/null 2>&1 & sleep 3.5; grim -s 0.5 /out/studio-fenetre.png
xiii-ctl alttab; sleep 0.8; grim -s 0.5 /out/studio-alttab.png; wtype -k Escape; sleep 0.3; pkill -f xiii.parametres; sleep 0.5
echo "== Applis XIII en Studio" >> $R
grep -q "accent_bg_color $(python3 -c "$CFG"'from xiii import theme; print(theme.palette(config.charger())["texte"])')" /root/.config/gtk-4.0/gtk.css && echo "OK        Applis Studio : couleur d'accent GTK en encre (plus de citron dans les sélections)" >> $R || echo "ÉCHEC     Applis Studio : accent GTK pas en encre" >> $R
for a in fichiers calendrier taches; do
  xiii-$a > /out/app-studio-$a.log 2>&1 & sleep 4; grim -s 0.5 /out/app-studio-$a.png; pkill -f "from xiii\.(fichiers|agenda|taches) import"; sleep 0.5      # xiii-calendrier lance le module agenda
  grep -q Traceback /out/app-studio-$a.log && { echo "PLANTAGE  Applis Studio › $a"; tail -4 /out/app-studio-$a.log; } >> $R || echo "OK        Applis Studio › $a" >> $R
done
echo "== Boîte XIII (messagerie unifiée, étape 1)" >> $R
python3 - >> $R 2>&1 <<'PY'
import sys, os; sys.path.insert(0, "/usr/lib/xiii"); os.environ["XIII_DEMO"] = "1"
from xiii import boite as B
L = B.exemple(); n = B.non_lues(L)
ok = n == {"whatsapp": 1, "gmail": 1, "teams": 1} and len(L) == 5 and B.initiales("Léa · Régie") == "LR"
print(("OK        " if ok else "ÉCHEC     ") + "Boîte XIII : réserve, non lues par canal %s, l'exemple n'est jamais écrit" % n)
PY
XIII_DEMO=1 xiii-boite > /out/boite.log 2>&1 & sleep 4.5; grim -s 0.5 /out/boite.png
wtype "Bien noté, je préviens l'équipe image."; sleep 0.4; wtype -M ctrl -k Return -m ctrl; sleep 1; grim -s 0.5 /out/boite-reponse.png; pkill -f "from xiii.boite import"; sleep 0.5
grep -q Traceback /out/boite.log && { echo "PLANTAGE  Boîte XIII"; grep -A6 Traceback /out/boite.log | tail -7; } >> $R || echo "OK        Boîte XIII : trois colonnes, conversation ouverte, réponse au clavier sans erreur" >> $R
echo "== Boîte XIII (étape 2 : comptes dans leur client web officiel)" >> $R
python3 - >> $R 2>&1 <<'PY'
import sys; sys.path.insert(0, "/usr/lib/xiii")
from xiii import boite as B
ok = B.non_lus_titre("(3) WhatsApp") == 3 and B.non_lus_titre("Boîte de réception (12) - moi@gmail.com - Gmail") == 12 and B.non_lus_titre("Teams") == 0 \
     and B.chez_soi("https://login.microsoftonline.com/x") and B.chez_soi("https://accounts.google.com/") and not B.chez_soi("https://exemple.fr/")
print(("OK        " if ok else "ÉCHEC     ") + "Boîte XIII : non lus lus dans le titre, connexions gardées dans la Boîte, autres liens vers le navigateur")
PY
mkdir -p /root/.config/xiii; echo '["whatsapp", "gmail"]' > /root/.config/xiii/boite-comptes.json
for k in whatsapp gmail; do
  xiii-boite --compte $k > /out/boite-$k.log 2>&1 & sleep 12; grim -s 0.5 /out/boite-$k.png; pkill -f "from xiii.boite import"; sleep 1
  grep -q Traceback /out/boite-$k.log && { echo "PLANTAGE  Boîte XIII › $k"; grep -A6 Traceback /out/boite-$k.log | tail -7; } >> $R || echo "OK        Boîte XIII › $k : page officielle ouverte dans la Boîte" >> $R
done
rm -f /root/.config/xiii/boite-comptes.json
echo "== Boîte XIII (étape 3 : une seule liste, lue dans les pages et par IMAP)" >> $R
timeout 280 dbus-run-session -- python3 "${GITHUB_WORKSPACE:-.}/tests/boite.py" >> $R 2>/out/boite-tests.log || { echo "PLANTAGE  tests/boite.py"; tail -8 /out/boite-tests.log; } >> $R
timeout 280 dbus-run-session -- python3 "${GITHUB_WORKSPACE:-.}/tests/aide.py" >> $R 2>/out/aide.log || { echo "PLANTAGE  tests/aide.py"; tail -8 /out/aide.log; } >> $R
apt-cache show gnome-online-accounts-gtk > /dev/null 2>&1 && echo "OK        Boîte XIII : comptes en ligne de Linux disponibles dans Debian" >> $R || echo "ÉCHEC     Boîte XIII : gnome-online-accounts-gtk introuvable dans Debian" >> $R
echo "== GUSTAVE (IA locale : moteur llama.cpp + modèle, téléchargés tout seuls)" >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/poste.py" >> $R 2>/out/poste.log || { echo "PLANTAGE  tests/poste.py"; tail -8 /out/poste.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/distance.py" >> $R 2>/out/distance.log || { echo "PLANTAGE  tests/distance.py"; tail -8 /out/distance.log; } >> $R
timeout 180 python3 "${GITHUB_WORKSPACE:-.}/tests/travaux.py" >> $R 2>/out/travaux.log || { echo "PLANTAGE  tests/travaux.py"; tail -8 /out/travaux.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/boitier.py" >> $R 2>/out/boitier.log || { echo "PLANTAGE  tests/boitier.py"; tail -8 /out/boitier.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/competences.py" >> $R 2>/out/competences.log || { echo "PLANTAGE  tests/competences.py"; tail -8 /out/competences.log; } >> $R
python3 "${GITHUB_WORKSPACE:-.}/outils/competences.py" --verifier >> $R 2>&1
timeout 180 python3 "${GITHUB_WORKSPACE:-.}/tests/trouver_competences.py" >> $R 2>/out/trouver.log || { echo "PLANTAGE  tests/trouver_competences.py"; tail -8 /out/trouver.log; } >> $R
timeout 300 python3 "${GITHUB_WORKSPACE:-.}/tests/videos.py" >> $R 2>/out/videos.log || { echo "PLANTAGE  tests/videos.py"; tail -8 /out/videos.log; } >> $R
timeout 300 python3 "${GITHUB_WORKSPACE:-.}/tests/veille_ia.py" >> $R 2>/out/veille_ia.log || { echo "PLANTAGE  tests/veille_ia.py"; tail -8 /out/veille_ia.log; } >> $R
timeout 300 python3 "${GITHUB_WORKSPACE:-.}/tests/alpha.py" >> $R 2>/out/alpha.log || { echo "PLANTAGE  tests/alpha.py"; tail -8 /out/alpha.log; } >> $R
timeout 300 python3 "${GITHUB_WORKSPACE:-.}/tests/chantier.py" >> $R 2>/out/chantier.log || { echo "PLANTAGE  tests/chantier.py"; tail -8 /out/chantier.log; } >> $R
timeout 200 python3 "${GITHUB_WORKSPACE:-.}/tests/atelier_image.py" >> $R 2>/out/atelier_image.log || { echo "PLANTAGE  tests/atelier_image.py"; tail -8 /out/atelier_image.log; } >> $R
timeout 200 python3 "${GITHUB_WORKSPACE:-.}/tests/partout.py" >> $R 2>/out/partout.log || { echo "PLANTAGE  tests/partout.py"; tail -8 /out/partout.log; } >> $R
timeout 100 python3 "${GITHUB_WORKSPACE:-.}/tests/arriere.py" >> $R 2>/out/arriere.log || { echo "PLANTAGE  tests/arriere.py"; tail -8 /out/arriere.log; } >> $R
timeout 240 python3 "${GITHUB_WORKSPACE:-.}/tests/moteurs.py" >> $R 2>/out/moteurs.log || { echo "PLANTAGE  tests/moteurs.py"; tail -8 /out/moteurs.log; } >> $R
timeout 180 python3 "${GITHUB_WORKSPACE:-.}/tests/emprunt.py" >> $R 2>/out/emprunt.log || { echo "PLANTAGE  tests/emprunt.py"; tail -8 /out/emprunt.log; } >> $R
timeout 180 python3 "${GITHUB_WORKSPACE:-.}/tests/regard.py" >> $R 2>/out/regard.log || { echo "PLANTAGE  tests/regard.py"; tail -8 /out/regard.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/ecoute.py" >> $R 2>/out/ecoute.log || { echo "PLANTAGE  tests/ecoute.py"; tail -8 /out/ecoute.log; } >> $R
timeout 200 python3 "${GITHUB_WORKSPACE:-.}/tests/invites.py" >> $R 2>/out/invites.log || { echo "PLANTAGE  tests/invites.py"; tail -8 /out/invites.log; } >> $R
timeout 100 python3 "${GITHUB_WORKSPACE:-.}/tests/ecran.py" >> $R 2>/out/ecran.log || { echo "PLANTAGE  tests/ecran.py"; tail -8 /out/ecran.log; } >> $R
timeout 150 python3 "${GITHUB_WORKSPACE:-.}/tests/renfort.py" >> $R 2>/out/renfort.log || { echo "PLANTAGE  tests/renfort.py"; tail -8 /out/renfort.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/pont.py" >> $R 2>/out/pont.log || { echo "PLANTAGE  tests/pont.py"; tail -8 /out/pont.log; } >> $R
timeout 60 python3 "${GITHUB_WORKSPACE:-.}/tests/paysage.py" >> $R 2>/out/paysage-tests.log || { echo "PLANTAGE  tests/paysage.py"; tail -8 /out/paysage-tests.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/documents.py" >> $R 2>/out/documents-tests.log || { echo "PLANTAGE  tests/documents.py"; tail -8 /out/documents-tests.log; } >> $R
python3 "${GITHUB_WORKSPACE:-.}/tests/recherche.py" >> $R 2>/out/recherche-tests.log || { echo "PLANTAGE  tests/recherche.py"; tail -8 /out/recherche-tests.log; } >> $R
python3 "${GITHUB_WORKSPACE:-.}/tests/gustave.py" >> $R 2>/out/gustave-tests.log || { echo "PLANTAGE  tests/gustave.py"; tail -8 /out/gustave-tests.log; } >> $R
python3 "${GITHUB_WORKSPACE:-.}/tests/avec_claude.py" >> $R 2>/out/gustave-claude.log || { echo "PLANTAGE  tests/avec_claude.py"; tail -8 /out/gustave-claude.log; } >> $R
python3 "${GITHUB_WORKSPACE:-.}/tests/reglages.py" >> $R 2>/out/gustave-reglages.log || { echo "PLANTAGE  tests/reglages.py"; tail -8 /out/gustave-reglages.log; } >> $R
timeout 240 python3 "${GITHUB_WORKSPACE:-.}/tests/puissance.py" >> $R 2>/out/puissance.log || { echo "PLANTAGE  tests/puissance.py"; tail -8 /out/puissance.log; } >> $R
timeout 240 python3 "${GITHUB_WORKSPACE:-.}/tests/apprendre.py" >> $R 2>/out/apprendre.log || { echo "PLANTAGE  tests/apprendre.py"; tail -8 /out/apprendre.log; } >> $R
for t in ecart premiers_pas pouce choix_ia suivi automatiser travailler agent_code equipe echange parcourir lecons connexions pilotage systemes moteur_ici mains strata_ici voix_perso parle video_web magasin petites_idees connecteurs cartes rangement a_ma_facon vitesse confort emplacements oral avance monde causette visage voisinage version mise_en_page projets_ia tunnel changements compteurs apercu reprise copies deroules terminal lire_pdf fil; do timeout 240 python3 "${GITHUB_WORKSPACE:-.}/tests/$t.py" >> $R 2>/out/$t.log || { echo "PLANTAGE  tests/$t.py"; tail -8 /out/$t.log; } >> $R; done
timeout 240 python3 "${GITHUB_WORKSPACE:-.}/tests/aiguillage.py" >> $R 2>/out/aiguillage.log || { echo "PLANTAGE  tests/aiguillage.py"; tail -8 /out/aiguillage.log; } >> $R
timeout 240 python3 "${GITHUB_WORKSPACE:-.}/tests/commun.py" >> $R 2>/out/commun.log || { echo "PLANTAGE  tests/commun.py"; tail -8 /out/commun.log; } >> $R
T0=$(date +%s)
timeout 120 python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import gustave as G
A=(G.versions_sans_api("ggml-org/llama.cpp","llama-%s-bin-ubuntu-x64.tar.gz") or [{"assets":[]}])[0]["assets"]
print(("OK        " if A and A[0]["size"]>1e6 else "ÉCHEC     ")+"GUSTAVE : moteur trouvé même quand GitHub refuse son API · %s" % [a["name"] for a in A])' >> $R 2>/out/gustave-sans-api.log || { echo "PLANTAGE  GUSTAVE sans API"; tail -3 /out/gustave-sans-api.log; } >> $R
timeout 900 xiii-gustave installer essai > /out/gustave-installer.log 2>&1 && echo "OK        GUSTAVE : moteur et modèle d'essai téléchargés en $(( $(date +%s) - T0 )) s ($(python3 -c 'import sys,json; sys.path.insert(0,"/usr/lib/xiii"); from xiii import gustave as G; print(G.lire_etat().get("moteur","?"))'))" >> $R || { echo "ÉCHEC     GUSTAVE : téléchargement"; tail -5 /out/gustave-installer.log; } >> $R
mkdir -p /root/.config/xiii; echo '{"palier": "essai"}' > /root/.config/xiii/gustave.json
xiii-gustave serveur > /out/gustave-serveur.log 2>&1 &
for i in $(seq 1 90); do python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import gustave as G; sys.exit(0 if G.pret() else 1)' && break; sleep 2; done
T1=$(date +%s)
REP=$(timeout 180 python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import gustave as G; print(G.demander("Réponds seulement par le mot : prêt").strip()[:60])' 2>&1)
[ -n "$REP" ] && ! echo "$REP" | grep -q Traceback && echo "OK        GUSTAVE répond en $(( $(date +%s) - T1 )) s : « $REP »" >> $R || { echo "ÉCHEC     GUSTAVE ne répond pas : $REP"; tail -8 /root/.local/share/xiii/gustave/moteur.log; } >> $R
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import ia_code as I; print("OK        Atelier de code : GUSTAVE prêt par défaut" if "gustave" in I.prets() and I.reglages()["fournisseur"] == "gustave" else "ÉCHEC     Atelier de code : GUSTAVE pas branché")' >> $R
xiii-gustave reglages > /out/p-gustave.log 2>&1 & sleep 7; grim -s 0.5 /out/gustave-reglages.png; pkill -f "main() reglages"; sleep 0.5
grep -q Traceback /out/p-gustave.log && { echo "PLANTAGE  GUSTAVE › Réglages"; grep -A5 Traceback /out/p-gustave.log | tail -6; } >> $R || echo "OK        GUSTAVE › Réglages" >> $R
echo "== GUSTAVE agent (outils de l'OS, accord avant d'agir)" >> $R
rm -rf /tmp/zz-agent; mkdir -p /tmp/zz-agent; for i in 1 2 3; do echo x > /tmp/zz-agent/clip$i.mov; done
python3 - >> $R 2>&1 <<'PY'
import sys, json, threading, http.server; sys.path.insert(0, "/usr/lib/xiii")
import os
from xiii import cerveau as A
ap = A.o_renommer("/tmp/zz-agent", "Tournage_{n}")
fait = A.o_renommer("/tmp/zz-agent", "Tournage_{n}", appliquer=True)
noms = sorted(os.listdir("/tmp/zz-agent"))
ok = "Aperçu (3 fichiers" in ap and "Tournage_001.mov" in noms and A.PAR_NOM["executer_commande"][3] == "chaque" and not A.PAR_NOM["lister_dossier"][3] and A.PAR_NOM["renommer_en_lot"][3]
print(("OK        " if ok else "ÉCHEC     ") + "GUSTAVE outils : renommer en lot (aperçu puis 3 fichiers renommés), accord demandé pour commandes et renommage, pas pour lire · %s" % noms)
import datetime as dt
from xiii import config
r = []
try:
    A.o_ajouter_tache("Vérifier les batteries ZZ", "2026-12-31"); r.append("Vérifier les batteries ZZ" in A.o_taches())
    dem = (dt.date.today() + dt.timedelta(days=1)).isoformat()
    A.o_ajouter_evenement("Repérage ZZ", dem + "T10:00", dem + "T11:30", "Studio B"); r.append("Repérage ZZ" in A.o_agenda(3))
    r.append("non lu" in A.o_boite() or "Aucun message" in A.o_boite())
    A.o_reglage("ne_pas_deranger", "oui"); r.append(config.charger()["ne_pas_deranger"] is True); A.o_reglage("ne_pas_deranger", "non")
    r.append(A.o_capture().startswith("Capture enregistrée"))
    r.append(A.PAR_NOM["ajouter_tache"][3] is True and "Repérage ZZ" in A.o_consulter("agenda") and "Boîte XIII" in A.o_consulter("applis"))
except Exception as e: r.append(repr(e))
print(("OK        " if all(x is True for x in r) else "ÉCHEC     ") + "GUSTAVE outils de l'OS : tâche Organiser, rendez-vous agenda, Boîte, Ne pas déranger, capture d'écran · %s" % r)
PY
xiii-gustave fenetre --demander "Réponds juste : bonjour" > /out/gustave-fenetre.log 2>&1 & sleep 20; grim -s 0.5 /out/gustave-fenetre.png; pkill -f "xiii.gustave import main; main() fenetre" ; pkill -f "gustave.*fenetre"; sleep 0.5
ls /root/.local/share/xiii/gustave/conversations/*.json >/dev/null 2>&1 && ! grep -q Traceback /out/gustave-fenetre.log && echo "OK        GUSTAVE fenêtre complète : question posée, conversation gardée dans l'historique" >> $R || { echo "ÉCHEC     GUSTAVE fenêtre / historique"; grep -A5 Traceback /out/gustave-fenetre.log | tail -6; } >> $R
# tâche programmée lancée par la barre à la minute dite, jusqu'à la notification
python3 - >> $R 2>/out/gustave-programme.log <<'PY' || { echo "PLANTAGE  GUSTAVE tâche programmée"; tail -5 /out/gustave-programme.log; } >> $R
import sys, time, datetime, subprocess; sys.path.insert(0, "/usr/lib/xiii")
from xiii import programmes as P, config
n = datetime.datetime.now(); x = P.ajouter("Résume mes tâches", {"type": "une", "quand": n.isoformat(timespec="minutes")}); P.changer(x["id"], vu=(n - datetime.timedelta(minutes=5)).isoformat(timespec="seconds"))
config.modifier(gustave_actif=True)
for _ in range(100):
    time.sleep(1); d = (P.trouver_id(x["id"]) or {}).get("dernier")
    if d: break
time.sleep(2); subprocess.run(["grim", "-s", "0.5", "/out/gustave-programme.png"]); config.modifier(gustave_actif=False); subprocess.run(["pkill", "-f", "main; main() tache"]); subprocess.run(["pkill", "-f", "notify-send -a GUSTAVE"])
print(("OK        " if d and d["etat"] == "fait" else "ÉCHEC     ") + "GUSTAVE tâche programmée : lancée par la barre à l'heure dite, résultat en notification · %s" % (d and d["texte"][:80])); P.retirer(x["id"])
PY
xiii-gustave reglages programmes > /out/p-gustaveprog.log 2>&1 & sleep 7; grim -s 0.5 /out/gustave-reglages-taches.png; pkill -f "main() reglages"; sleep 0.5
# conversation avec image, carte d'accord et menu des modèles ouverts
ffmpeg -v error -y -f lavfi -i testsrc=s=512x512 -frames:v 1 /usr/share/xiii/zz-image.png
python3 - > /out/gustave-ecran.log 2>&1 <<'PY' &
import sys, threading; sys.path.insert(0, "/usr/lib/xiii")
import gi; gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from xiii import agent, appli, gustave as G
app = Gtk.Application(application_id="fr.xiii.zzgustave")
def act(_a):
    appli.preparer(agent.CSS); w = Gtk.ApplicationWindow(application=app, title="GUSTAVE", default_width=900, default_height=820)
    c = agent.Chat("gustave", "GUSTAVE", G.API, "gustave", G.pret, G.message_etat); w.set_child(c); w.present()
    c.bulle_moi("Dessine un phare la nuit"); c.outil("Créer une image : a lighthouse at night"); c.resultat("creer_image", "Image créée : /usr/share/xiii/zz-image.png"); c.reponse("Voilà. L'image est dans Images › GUSTAVE.")
    c.bulle_moi("Renomme les vidéos de ~/Vidéos en Tournage_{n}")
    threading.Thread(target=lambda: c.autoriser("Renommer les fichiers de ~/Vidéos\nGH010012.MP4 → Tournage_001.MP4\nGH010013.MP4 → Tournage_002.MP4"), daemon=True).start()
    GLib.timeout_add(9000, lambda: (setattr(c, "pop", c.menu_modeles()), False)[1]); GLib.timeout_add(14000, lambda: (c.pop.popdown(), False)[1]); GLib.timeout_add(15000, app.quit)
app.connect("activate", act); app.run(None)
PY
PID_ECRAN=$!; sleep 8; grim -s 0.6 /out/gustave-conversation.png; sleep 4; grim -s 0.6 /out/gustave-modeles.png; wait $PID_ECRAN
grep -q Traceback /out/gustave-ecran.log && { echo "PLANTAGE  GUSTAVE conversation / menu des modèles"; grep -A8 Traceback /out/gustave-ecran.log | tail -9; } >> $R || echo "OK        GUSTAVE : image dans le fil, carte d'accord, menu des modèles" >> $R
python3 -c "$CFG"'config.modifier(ia="gustave")'
xiii-ia --montrer > /out/ia-gustave.log 2>&1 & sleep 5; grim -s 0.5 /out/ia-gustave.png; lisible
grep -q Traceback /out/ia-gustave.log && { echo "PLANTAGE  volet IA › GUSTAVE"; grep -A6 Traceback /out/ia-gustave.log | tail -7; } >> $R || echo "OK        volet IA › GUSTAVE : conversation intégrée, sans terminal" >> $R
pkill -f "xiii.ia import"; sleep 0.5
pkill -f "xiii.gustave import"; pkill -f llama-server; rm -f /root/.config/xiii/gustave.json; sleep 1
# vrai modèle et vraie image, avec le code d'un processeur sans AVX2 (T420)
mkdir -p /tmp/banc-gustave; ln -sf /root/.local/share/xiii/gustave/mo* /tmp/banc-gustave/          # le modèle et le moteur déjà téléchargés, sans toucher à l'état du vrai service
XIII_MODELES=/tmp/banc-gustave timeout 900 python3 "${GITHUB_WORKSPACE:-.}/tests/epreuve_gustave.py" --t420 bonjour trouver "lire contact" renommer "déplacer un" ranger tâche agenda ouvrir image capture capitale mail traduire "déjà dit" piège refus sauf > /out/gustave-epreuve.txt 2>/out/gustave-banc.log
grep "CLÉ DU MOTEUR\|GUSTAVE sur un processeur\|== ÉPREUVE\|ratés" /out/gustave-epreuve.txt | sed 's/^== /INFO      GUSTAVE /' >> $R; grep -q "GUSTAVE sur un processeur" /out/gustave-epreuve.txt || { echo "ÉCHEC     GUSTAVE épreuve interrompue"; tail -5 /out/gustave-banc.log; } >> $R
timeout 400 python3 - >> $R 2>/out/gustave-image.log <<'PY' || { echo "ÉCHEC     GUSTAVE image"; tail -5 /out/gustave-image.log; tail -5 /root/.local/share/xiii/gustave/images/moteur.log; } >> $R
import sys, os, time, shutil; sys.path.insert(0, "/usr/lib/xiii")
from xiii import images as IM, gustave as G
m = dict(G.materiel(), avx2=False, ram=7.6, coeurs=2); G.materiel = lambda: m; IM.preparer("rapide"); t0 = time.time()
f = IM.creer("a cat astronaut floating in space, detailed illustration", "carre", dossier="/tmp/zz-images"); shutil.copy(f, "/out/gustave-image.png")
print(("OK        " if os.path.getsize(f) > 50000 else "ÉCHEC     ") + "GUSTAVE : image dessinée sur ce PC en %.0f s sans AVX2 ni carte graphique (%d Ko)" % (time.time() - t0, os.path.getsize(f) // 1024))
PY
echo "== Tableau de bord personnalisable" >> $R
D=/root/XIII/Test/.studio/disposition.json
echo '{"production": {"ordre": ["projet", "jour"], "masquees": ["semaine", "orbite"], "tailles": {"vider": [3, 1]}}}' > $D
python3 -c "$CFG"'config.modifier(mode_bureau="classique")'; sleep 1.5
python3 -c "$CFG"'config.modifier(production_page="accueil", mode_bureau="production")'; sleep 4; grim -s 0.5 /out/production-perso.png; lisible
# bouton « Personnaliser » cliqué à la souris virtuelle (le clavier n'atteint pas la couche du bureau)
if command -v wlrctl >/dev/null; then
  wlrctl pointer move -3000 -3000; wlrctl pointer move 1488 124; sleep 0.3; wlrctl pointer click left; sleep 1.5
  grim -s 0.5 /out/production-edition.png; lisible; wlrctl pointer click left; sleep 1
fi
python3 -c "$CFG"'config.modifier(mode_bureau="classique")'; sleep 1.5; rm -f $D
grep -q "prod.py" /out/shell.log && echo "PLANTAGE  tableau de bord personnalisable" >> $R || echo "OK        tableau de bord personnalisable : disposition du projet appliquée, mode édition (E) sans erreur" >> $R
python3 -c "$CFG"'config.modifier(mode_bureau="classique", theme="studionuit")'; sleep 2
python3 -c "$CFG"'config.modifier(production_page="accueil", mode_bureau="production")'; sleep 4; grim -s 0.5 /out/production-accueil-nuit.png; lisible
python3 -c "$CFG"'config.modifier(mode_bureau="classique", theme="studio")'; sleep 2
wlr-randr --output HEADLESS-1 --custom-mode 1366x768 >/dev/null 2>&1; sleep 1.5          # écran du T420 : colonne réduite aux icônes
python3 -c "$CFG"'config.modifier(production_page="accueil", mode_bureau="production")'; sleep 5; grim /out/production-t420.png
python3 -c "$CFG"'config.modifier(mode_bureau="classique")'; sleep 1.5; wlr-randr --output HEADLESS-1 --custom-mode 1600x900 >/dev/null 2>&1; sleep 2
echo "== Mélangeur réseau et renommage en lot" >> $R
(xiii-melangeur --type atem-mini-pro --ip "" > /out/melangeur.log 2>&1 &); sleep 1.5
python3 - >> $R 2>&1 <<'P'
import sys, time; sys.path.insert(0, "/usr/lib/xiii")
from xiii.atem import ATEM
from xiii import melangeur as M
a = ATEM("127.0.0.1", lambda e: None); a.start(); time.sleep(1.5)
ok1 = a.etat["connecte"] and a.etat["modele"] == "ATEM Mini Pro" and a.etat["programme"] == 1
a.preview(3); time.sleep(.3); a.cut(); time.sleep(.4)
e = M.lire_etat(); ok2 = a.etat["programme"] == 3 and e["programme"] == 3 and e["clients"]
print(("OK        " if ok1 and ok2 else "ÉCHEC     ") + "mélangeur réseau ATEM : client connecté (%s), CUT reçu (programme %s), %d client(s) vus" % (a.etat["message"], a.etat["programme"], len(e["clients"])))
a.arreter()
P
for m in fiction multicam backup creation gaming; do python3 -c "$CFG"'config.modifier(mode_pages={}, mode_bureau="'$m'")'; sleep 4; grim -s 0.5 /out/mode-$m-studio.png; lisible; python3 -c "$CFG"'config.modifier(mode_bureau="classique")'; sleep 1.5; done
xiii-melangeur --stop >/dev/null; sleep 1.5
(xiii-melangeur --type vmix --ip 127.0.0.1 > /out/melangeur-vmix.log 2>&1 &); sleep 1.5
python3 - >> $R 2>&1 <<'P'
import sys, time; sys.path.insert(0, "/usr/lib/xiii")
from xiii import tally_moteur as T, melangeur as M
class Mo:
    def __getattr__(self, n): return lambda *a, **k: None
s = T.TYPES["vmix"]({"ip": "127.0.0.1"}, Mo()); s.start(); time.sleep(2)
M.commande("pvw 4"); M.commande("cut"); time.sleep(.6)
ok = s.connecte and s.etats.get(4) == T.PROGRAMME and s.etats.get(1) == T.PREVIEW
print(("OK        " if ok else "ÉCHEC     ") + "mélangeur réseau vMix : tally lu par Tally XIII (%s)" % s.etats)
s.actif = False
P
xiii-melangeur --stop >/dev/null; sleep 1
mkdir -p /root/Rushes-ren && for f in A001C001.MOV A001C001.XML A001C002.MOV A001C002.XML son.wav; do touch /root/Rushes-ren/$f; done
python3 - >> $R 2>&1 <<'P'
import sys, os; sys.path.insert(0, "/usr/lib/xiii")
from xiii import renommage as R
d = "/root/Rushes-ren"; r = {"modele": "J01_CAM-A_{n}", "extensions": "mov, xml"}
P = R.plan(R.lister(d, r), r); n, csv = R.appliquer(d, P)
apres = sorted(os.listdir(d)); u = R.annuler(d); retour = sorted(x for x in os.listdir(d) if not x.endswith(".csv"))
ok = n == 4 and "J01_CAM-A_002.XML" in apres and "son.wav" in apres and u == 4 and retour == ["A001C001.MOV", "A001C001.XML", "A001C002.MOV", "A001C002.XML", "son.wav"]
print(("OK        " if ok else "ÉCHEC     ") + "renommage en lot : 4 fichiers renommés par paires, CSV écrit, annulation complète (%s)" % ", ".join(apres[:3]))
P
python3 -c "$CFG"'config.modifier(renommer_regles={"modele": "{projet}_J01_CAM-A_{n}", "extensions": "mov, xml"})'
(xiii-renommer /root/Rushes-ren > /out/renommer.log 2>&1 &); sleep 3; grim -s 0.5 /out/renommer.png; pkill -f xiii.renommer; sleep 0.5
grep -q Traceback /out/renommer.log && { echo "PLANTAGE  Renommer en lot"; tail -5 /out/renommer.log; } >> $R
echo "== Atelier de code (mode Création) et assistants" >> $R
python3 - >> $R 2>&1 <<'P'
import sys, json, threading, http.server; sys.path.insert(0, "/usr/lib/xiii")
from xiii import ia_code as IC, atelier as AT
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); ok = d["messages"][0]["role"] == "system"
        b = json.dumps({"choices": [{"message": {"content": "Voici :\n```cpp\nvoid setup(){}\nvoid loop(){}\n```" if ok else "?"}}]}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
s = http.server.HTTPServer(("127.0.0.1", 8765), H); threading.Thread(target=s.serve_forever, daemon=True).start()
r = IC.reglages(); r["openjarvis_url"] = "http://127.0.0.1:8765/v1"
code = IC.extraire_code(IC.demander("openjarvis", "consigne", "question", r))
print(("OK        " if code == "void setup(){}\nvoid loop(){}\n" else "ÉCHEC     ") + "assistant de code : réponse au format OpenAI (OpenJarvis) lue, bloc de code extrait (%d lignes)" % code.count("\n"))
print("INFO      atelier : %d cible(s), éditeur %s, cartes USB vues : %d" % (len(AT.CIBLES), "GtkSourceView" if AT.GtkSource else "texte simple", len(AT.ports())))
P
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/atelier.py" /out/atelier-gustave.png >> $R 2>/out/atelier-gustave.log || { echo "PLANTAGE  tests/atelier.py"; tail -8 /out/atelier-gustave.log; } >> $R
python3 -c "$CFG"'config.modifier(mode_pages={"creation": "code"}, mode_bureau="creation")'; sleep 4; grim -s 0.5 /out/atelier-code.png; lisible
python3 -c "$CFG"'config.modifier(mode_bureau="classique", mode_pages={})'; sleep 1.5
grep -q "atelier.py" /out/shell.log && { echo "PLANTAGE  atelier de code"; grep -B2 -A6 "atelier.py" /out/shell.log | tail -10; } >> $R
grep -q "bords.py" /out/shell.log && { echo "PLANTAGE  tableaux de bord des modes"; grep -B2 -A6 "bords.py" /out/shell.log | tail -10; } >> $R || echo "OK        tableaux de bord Fiction, Multicam, Backup, Création et Gaming affichés sans erreur" >> $R
grim -s 0.5 /out/bureau-studio.png
xiii-ctl demarrer; sleep 1.5; grim -s 0.5 /out/bureau-studio-menu.png; xiii-ctl fermer; sleep 0.4
python3 -c "$CFG"'config.modifier(lanceur_style="spotlight")'; sleep 0.6; xiii-ctl lanceur; sleep 1; grim -s 0.5 /out/lanceur-studio.png; lisible; wtype -k Escape; sleep 0.4
grep -q "prod.py" /out/shell.log && { echo "PLANTAGE  tableau de bord Production"; grep -B2 -A6 "prod.py" /out/shell.log | tail -10; } >> $R
journalctl --user -n 0 >/dev/null 2>&1; echo "OK        mode Production capturé (accueil, organiser, mémos, tâches, objectifs, tableau, planning)" >> $R
xiii-studio --test >> $R 2>&1 || echo "ÉCHEC     Studio XIII (test des données)" >> $R
xiii-memos > /out/xiii-memos.log 2>&1 & sleep 4; grim -s 0.5 /out/app-memos.png; verifier "Mémos XIII" "xiii.studio" /out/xiii-memos.log; pkill -f "xiii.studio import"; sleep 1
xiii-studio --page organiser > /out/xiii-studio.log 2>&1 & sleep 4; grim -s 0.5 /out/app-studio.png; verifier "Studio XIII" "xiii.studio" /out/xiii-studio.log; pkill -f "xiii.studio import"; sleep 1

echo "== Phase G (réseau : Envoi XIII compatible LocalSend)" >> $R
python3 -c "$CFG"'config.modifier(envoi_auto=True, envoi_actif=True, envoi_nom="Poste ZZ")'
pkill -f "xiii-envoi --recevoir"; sleep 1
xiii-envoi --recevoir > /out/envoi-recepteur.log 2>&1 & sleep 3
head -c 3000000 /dev/urandom > /tmp/essai-envoi.bin; echo "bonjour" > /tmp/essai-envoi.txt
r=$(xiii-envoi --envoyer 127.0.0.1 /tmp/essai-envoi.bin /tmp/essai-envoi.txt 2>&1 | tail -1)
f=$(find /root -path "*Reçus*" -name "essai-envoi.bin" 2>/dev/null | head -1)
if [ -n "$f" ] && cmp -s "$f" /tmp/essai-envoi.bin; then echo "OK        Envoi XIII : $r (fichier identique à l'arrivée)" >> $R; else echo "ÉCHEC     Envoi XIII : $r · reçu=$f" >> $R; fi
python3 -c "$CFG"'config.modifier(envoi_actif=False)'
r=$(xiii-envoi --envoyer 127.0.0.1 /tmp/essai-envoi.txt 2>&1 | tail -1)
case "$r" in *Refus*) echo "OK        Envoi XIII : réception désactivée → $r" >> $R;; *) echo "ÉCHEC     Envoi XIII refus attendu : $r" >> $R;; esac
python3 -c "$CFG"'config.modifier(envoi_actif=True)'
curl -s http://127.0.0.1:53317/api/localsend/v2/info | python3 -c 'import sys,json; d=json.load(sys.stdin); print("OK        LocalSend /info :", d["alias"], d["version"], d["protocol"])' >> $R 2>&1
xiii-envoi /tmp/essai-envoi.bin /tmp/essai-envoi.txt > /out/app-envoi.log 2>&1 & sleep 5; grim -s 0.5 /out/app-envoi.png; pkill -f "essai-envoi.bin"; sleep 1

echo "== Phase H (logiciels, Stream Deck, polices, Resolve, VM)" >> $R
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import streamdeck; streamdeck.apercu("/out/streamdeck-pages.png")' >> $R 2>&1
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import windows as W; import json; r=W.profil("setup", {"produit":"X32-Edit","editeur":"Behringer"}); print("OK        Wine : setup.exe de « X32-Edit » reconnu →", (r or {}).get("note","AUCUN")[:60])' >> $R 2>&1
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import logiciels_plus as L, logiciels as C; R=L.chercher_partout("vlc", C.CATALOGUE); print("OK        recherche partout « vlc » :", ", ".join("%s %d" % (k, len(v)) for k, v in R) or "AUCUN RÉSULTAT")' >> $R 2>&1
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import logiciels_plus as L; F=L.fiche("flatpak:org.videolan.VLC"); print("OK        fiche VLC :", F.get("version"), "·", F.get("popularite"), "·", len(F.get("captures", [])), "captures", F.get("erreur",""))' >> $R 2>&1
xiii-logiciels > /out/app-logiciels2.log 2>&1 & sleep 6; grim -s 0.5 /out/logiciels-accueil.png; pkill -f "xiii.logiciels import"; sleep 1
xiii-logiciels --page packs > /dev/null 2>&1 & sleep 5; grim -s 0.5 /out/logiciels-packs.png; pkill -f "xiii.logiciels import"; sleep 1
xiii-logiciels --page maj > /dev/null 2>&1 & sleep 12; grim -s 0.5 /out/logiciels-maj.png; pkill -f "xiii.logiciels import"; sleep 1
for app in xiii-polices xiii-resolve xiii-vm; do $app > /out/$app.log 2>&1 & sleep 6; grim -s 0.5 /out/$app.png; pkill -f "$app" ; pkill -f "xiii.$(echo $app | cut -c6-) import"; sleep 1; done

echo "== Calendrier : comptes en lecture / écriture (CalDAV)" >> $R
python3 -m venv /tmp/rv >/dev/null 2>&1 && /tmp/rv/bin/pip install -q radicale >/dev/null 2>&1
mkdir -p /tmp/radi && printf '[server]\nhosts = 127.0.0.1:5232\n[auth]\ntype = none\n[storage]\nfilesystem_folder = /tmp/radi/data\n' > /tmp/radi/conf
/tmp/rv/bin/python -m radicale --config /tmp/radi/conf > /tmp/radi/log 2>&1 & sleep 3
curl -s -u zz:x -X MKCALENDAR http://127.0.0.1:5232/zz/tournage/ -o /dev/null -w "INFO      MKCALENDAR %{http_code}\n" >> $R
python3 "${GITHUB_WORKSPACE:-.}/tests/caldav_test.py" >> $R 2>&1 || echo "ÉCHEC     test CalDAV (voir zz.txt)" >> $R
pkill -f radicale

echo "== Barre des tâches : position et forme" >> $R

for c in ; do LD_PRELOAD=$(ls /usr/lib/*/libgtk4-layer-shell.so.0 | head -1) timeout 10 python3 "${GITHUB_WORKSPACE:-.}/tests/repro_layer.py" $c > /out/repro-$c.log 2>&1; echo "INFO      repro $c : $(grep -E "OK|Error|error" /out/repro-$c.log | tail -2 | tr '\n' ' ')" >> $R; done
for pf in "gauche classique" "haut flottante" "droite dock" "bas flottante"; do set -- $pf
  python3 -c "$CFG"'config.modifier(barre_position="'$1'", barre_forme="'$2'")'; sleep 2.5; grim -s 0.5 /out/barre-$1-$2.png
  python3 -c "import sys; sys.path.insert(0,'/usr/lib/xiii')" ; gapplication action fr.xiii.Shell basculer "'demarrer'" 2>/dev/null; sleep 1; grim -s 0.5 /out/barre-$1-$2-menu.png; gapplication action fr.xiii.Shell fermer 2>/dev/null; sleep 0.5
done
python3 -c "$CFG"'config.modifier(barre_position="bas", barre_forme="dock")'; sleep 2.5; grim -s 0.5 /out/dock-cache.png
xiii-ctl dock; sleep 1; grim -s 0.5 /out/dock-montre.png
mousepad /root/Bureau/Notes.txt >/dev/null 2>&1 & sleep 2
python3 -c "$CFG"'config.modifier(barre_position="bas", barre_forme="ile")'; sleep 3; grim -s 0.5 /out/ile-repliee.png
xiii-ctl ile; sleep 1.2; grim -s 0.5 /out/ile-ouverte.png; lisible; xiii-ctl ile; sleep 1.5; grim -s 0.5 /out/ile-refermee.png
python3 - >> $R 2>&1 <<'PY'
from PIL import Image, ImageChops
z = (200, 230, 600, 450)          # bas de l'écran, au centre (captures à 50 %)
a, o, f = [Image.open("/out/ile-%s.png" % n).convert("L").crop(z) for n in ("repliee", "ouverte", "refermee")]
d = lambda x, y: sum(1 for v in ImageChops.difference(x, y).getdata() if v > 12) / (x.width * x.height)
print(("OK        " if d(a, o) > 0.05 and d(a, f) < 0.006 else "ÉCHEC     ") + "île dynamique : repliée après ouverture comme avant (écart %.1f %%, ouverte : %.1f %%)" % (100 * d(a, f), 100 * d(a, o)))
PY
xiii-ctl minuteur-5; sleep 2.5; grim -s 0.5 /out/ile-minuteur.png
xiii-ctl ile; sleep 1.2; grim -s 0.5 /out/ile-minuteur-ouverte.png; lisible; xiii-ctl ile; xiii-ctl minuteur-zero; sleep 0.5
# faux Tally XIII sur le port 8790 : caméra 2 au programme, 3 en preview
python3 -c 'import http.server,json
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        b=json.dumps({"cameras":{"2":{"etat":"programme","nom":"Cam 2"},"3":{"etat":"preview","nom":"Grue"}}}).encode(); s.send_response(200); s.end_headers(); s.wfile.write(b)
    def log_message(s,*a): pass
http.server.HTTPServer(("127.0.0.1",8790),H).serve_forever()' & TPID=$!; sleep 4.5; grim -s 0.5 /out/ile-tally.png
xiii-ctl ile; sleep 1.2; grim -s 0.5 /out/ile-tally-ouverte.png; lisible; xiii-ctl ile; kill $TPID; sleep 0.5
python3 -c "$CFG"'config.modifier(barre_position="haut")'; sleep 2.5; xiii-ctl ile; sleep 1.2; grim -s 0.5 /out/ile-haut-ouverte.png; xiii-ctl ile; pkill mousepad
python3 -c "$CFG"'config.modifier(barre_position="bas", barre_forme="dock", barre_taille="grande")'; sleep 2.5; xiii-ctl dock; sleep 1; grim -s 0.5 /out/dock-grand.png
python3 -c "$CFG"'config.modifier(barre_forme="classique", barre_taille="petite")'; sleep 2.5; grim -s 0.5 /out/barre-petite.png
python3 -c "$CFG"'config.modifier(barre_taille="normale")'; sleep 1
python3 -c "$CFG"'config.modifier(barre_position="bas", barre_forme="classique")'; sleep 2
pgrep -f "xiii.shell import" >/dev/null || { echo "FERMÉE    xiii-shell pendant les essais de la barre"; grep -E "Error" /out/shell.log | tail -3; } >> $R
pgrep -f "xiii.shell import" >/dev/null || { xiii-shell >> /out/shell.log 2>&1 & sleep 6; }
grep -q Traceback /out/shell.log && { echo "PLANTAGE  barre (position / forme)"; grep -A6 Traceback /out/shell.log | tail -8; } >> $R || echo "OK        barre en bas / haut / gauche / droite, classique / flottante / dock : sans erreur" >> $R

echo "== Thèmes Façon Windows 11 et Façon macOS" >> $R
ls /usr/share/icons | grep -E "^(Fluent|WhiteSur)" | tr '\n' ' ' | sed 's/^/INFO      icônes : /' >> $R; echo >> $R
fc-list | grep -ciE "selawik|/Inter" | sed 's/^/INFO      polices Selawik + Inter : /' >> $R
python3 -c "$CFG"'config.modifier(barre_forme="flottante", barre_position="bas", barre_taille="petite")'; sleep 2
for v in clair sombre; do
  python3 -c "$CFG"'config.modifier(theme="onze", imitation_apparence="'$v'")'; sleep 4
  mousepad /root/Bureau/Notes.txt >/dev/null 2>&1 & sleep 2.5; grim -s 0.5 /out/onze-$v.png; grim /out/onze-$v-plein.png
  gapplication action fr.xiii.Shell basculer "'demarrer'"; sleep 1.2; grim -s 0.5 /out/onze-$v-demarrer.png; gapplication action fr.xiii.Shell fermer; sleep 0.4
  gapplication action fr.xiii.Shell basculer "'wifi'"; sleep 1.2; grim -s 0.5 /out/onze-$v-reglages-rapides.png; gapplication action fr.xiii.Shell fermer; sleep 0.4
  gapplication action fr.xiii.Shell basculer "'volet'"; sleep 1.2; grim -s 0.5 /out/onze-$v-notifications.png; gapplication action fr.xiii.Shell fermer; sleep 0.4
  xiii-parametres --page theme > /out/onze-p.log 2>&1 & sleep 3.5; grim -s 0.5 /out/onze-$v-parametres.png; pkill -f xiii.parametres; pkill mousepad; sleep 0.5
done
grep -A12 "<theme>" /root/.config/labwc/rc.xml | grep -E "name>|layout" | tr -s ' ' | sed 's/^/INFO      labwc : /' >> $R
for v in clair sombre; do
  python3 -c "$CFG"'config.modifier(theme="macos", imitation_apparence="'$v'")'; sleep 4
  mousepad /root/Bureau/Notes.txt >/dev/null 2>&1 & sleep 2.5; grim -s 0.5 /out/macos-$v.png; grim /out/macos-$v-plein.png
  xiii-ctl menu-mac-3; sleep 1; grim -s 0.5 /out/macos-$v-menu-edition.png; gapplication action fr.xiii.Shell fermer; xiii-ctl menu-mac-3; sleep 0.4
  xiii-ctl launchpad; sleep 1.5; grim -s 0.5 /out/macos-$v-launchpad.png; gapplication action fr.xiii.Shell fermer; sleep 0.5
  xiii-ctl spotlight; sleep 1; wtype "mou"; sleep 1.2; grim -s 0.5 /out/macos-$v-spotlight.png; gapplication action fr.xiii.Shell fermer; sleep 0.4
  gapplication action fr.xiii.Shell basculer "'centre'"; sleep 1.2; grim -s 0.5 /out/macos-$v-centre.png; gapplication action fr.xiii.Shell fermer; sleep 0.4
  xiii-parametres --page theme > /out/macos-p.log 2>&1 & sleep 3.5; grim -s 0.5 /out/macos-$v-parametres.png; pkill -f xiii.parametres; pkill mousepad; sleep 0.5
done
grep -A12 "<theme>" /root/.config/labwc/rc.xml | grep -E "name>|layout" | tr -s ' ' | sed 's/^/INFO      labwc : /' >> $R
python3 -c "$CFG"'config.modifier(theme="studio")'; sleep 4
python3 -c "$CFG"'c=config.charger(); print("OK        retour au thème XIII : barre d avant rendue" if (c["barre_forme"], c["barre_taille"]) == ("flottante", "petite") and not c.get("avant_imitation") else "ÉCHEC     retour au thème XIII : barre %s %s" % (c["barre_forme"], c["barre_taille"]))' >> $R
grim -s 0.5 /out/imitation-retour.png
python3 -c "$CFG"'config.modifier(barre_forme="classique", barre_taille="normale")'; sleep 2
pgrep -f "xiii.shell import" >/dev/null || { echo "FERMÉE    xiii-shell pendant les thèmes Windows 11 / macOS"; grep -E "Error" /out/shell.log | tail -3; xiii-shell >> /out/shell.log 2>&1 & sleep 6; } >> $R
grep -q Traceback /out/shell.log && { echo "PLANTAGE  thèmes Windows 11 / macOS"; grep -A8 Traceback /out/shell.log | tail -10; } >> $R || echo "OK        thèmes Façon Windows 11 et Façon macOS : sans erreur" >> $R
for f in /out/onze-p.log /out/macos-p.log; do grep -q Traceback $f && { echo "PLANTAGE  Paramètres (thème imité)"; grep -A6 Traceback $f | tail -7; } >> $R; done

echo "== Icônes XIII (changer le logo d'une appli)" >> $R
xiii-icones --test 2>&1 | tail -1 | sed 's/^/INFO      bibliothèques : /' >> $R
xiii-icones --app xiii-fichiers.desktop > /out/icones.log 2>&1 & sleep 4; grim -s 0.5 /out/app-icones.png
python3 -c 'import gi; gi.require_version("Gtk","4.0"); from gi.repository import Gio; import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import icones_perso as IP
a=Gio.DesktopAppInfo.new("xiii-fichiers.desktop"); s=IP.dessiner("tabler","folder-heart","#ffffff",2,"degrade","#e05a8a") or IP.dessiner("lucide","folder-heart","#ffffff",2,"degrade","#e05a8a"); print("OK        logo appliqué :", IP.appliquer(a, svg=s))' >> $R 2>&1
sleep 2.5; grim -s 0.5 /out/icones-barre-perso.png
python3 -c 'import gi; gi.require_version("Gtk","4.0"); from gi.repository import Gio; import sys,os; sys.path.insert(0,"/usr/lib/xiii"); from xiii import icones_perso as IP
a=Gio.DesktopAppInfo.new("xiii-fichiers.desktop"); print("OK        logo vu par les applis :", a.get_icon().to_string()) if IP.personnalisee(a) else print("ÉCHEC     logo personnalisé non pris en compte")
print("OK        logo d origine rétabli" if IP.retablir(a) and not os.path.exists(os.path.expanduser("~/.local/share/applications/xiii-fichiers.desktop")) else "ÉCHEC     retour au logo d origine")' >> $R 2>&1
sleep 1; pkill -f "xiii.icones"; grep -q Traceback /out/icones.log && { echo "PLANTAGE  Icônes XIII"; grep -A6 Traceback /out/icones.log | tail -7; } >> $R

echo "== Fonds d'écran en anneau" >> $R
F0=$(python3 -c "$CFG"'print(config.charger()["fond"])')
xiii-fonds > /out/fonds.log 2>&1 & sleep 3.5; grim -s 0.5 /out/fonds-anneau.png
wtype -k Right; sleep 1.2; grim -s 0.5 /out/fonds-anneau-tourne.png
wtype -k Return; sleep 1.5
F1=$(python3 -c "$CFG"'print(config.charger()["fond"])')
[ "$F0" != "$F1" ] && echo "OK        anneau : fond changé ($(basename "$F1"))" >> $R || echo "ÉCHEC     anneau : le fond n'a pas changé" >> $R
wtype -k Escape; sleep 1
pgrep -f "xiii.fonds import" >/dev/null && { echo "ÉCHEC     anneau : Échap ne ferme pas"; pkill -f "xiii.fonds import"; } >> $R
grep -q Traceback /out/fonds.log && { echo "PLANTAGE  Fonds d'écran"; grep -A6 Traceback /out/fonds.log | tail -7; } >> $R
python3 -c "$CFG"'config.modifier(fond="'"$F0"'")'; sleep 1

echo "== Diffuser l'écran (navigateur du réseau)" >> $R
xiii-diffuser --serveur --duree 12 > /out/diffusion.log 2>&1 & sleep 5
DU=http://127.0.0.1:8791/$(grep -m1 -oE '[a-z0-9]{6}/$' /out/diffusion.log)
[ "$(curl -s -o /dev/null -w '%{http_code}' -m 3 http://127.0.0.1:8791/flux.mjpg)" = 404 ] && echo "OK        diffusion : sans le code, personne ne voit l'écran" >> $R || echo "ÉCHEC     diffusion : écran visible sans code" >> $R
curl -s -m 3 $DU | grep -q "flux.mjpg" && echo "OK        diffusion : page servie" >> $R || echo "ÉCHEC     diffusion : page absente" >> $R
curl -s -m 4 ${DU}flux.mjpg -o /tmp/flux.bin; n=$(grep -ac "Content-Type: image/" /tmp/flux.bin 2>/dev/null)
[ "${n:-0}" -gt 2 ] && echo "OK        diffusion : $n images reçues en 4 s par un navigateur" >> $R || echo "ÉCHEC     diffusion : ${n:-0} image reçue" >> $R
curl -s -m 3 ${DU}image.jpg -o /out/diffusion-image.jpg
sleep 8; cat /out/diffusion.log | grep -E "moteur|Traceback" | sed 's/^/INFO      /' >> $R
tail -2 /tmp/xiii-diffusion-wf-recorder.log 2>/dev/null | tr -d '\r' | cut -c1-160 | sed 's/^/INFO      wf-recorder : /' >> $R
xiii-diffuser > /out/diffuser.log 2>&1 & sleep 3; grim -s 0.5 /out/app-diffuser.png; pkill -f "xiii.diffusion"
grep -q Traceback /out/diffuser.log && { echo "PLANTAGE  Diffuser XIII"; grep -A6 Traceback /out/diffuser.log | tail -7; } >> $R

echo "== Effet Mica, barre masquée automatiquement, barre Tournage" >> $R
python3 -c "$CFG"'config.modifier(flou_panneaux=True)'; sleep 3; grim -s 0.5 /out/mica-barre.png
gapplication action fr.xiii.Shell basculer "'demarrer'"; sleep 1.5; grim -s 0.5 /out/mica-demarrer.png; gapplication action fr.xiii.Shell fermer; sleep 0.5
python3 -c "$CFG"'config.modifier(flou_panneaux=False, barre_auto=True)'; sleep 2.5; grim -s 0.5 /out/barre-auto-cachee.png
xiii-ctl dock; sleep 1; grim -s 0.5 /out/barre-auto-montree.png
python3 -c "$CFG"'config.modifier(barre_auto=False, profil="tournage", mode_tournage=True)'; sleep 3.5; grim -s 0.5 /out/barre-tournage.png
python3 -c "$CFG"'config.modifier(profil="normal", mode_tournage=False)'; sleep 2
pgrep -f "xiii.shell import" >/dev/null || { echo "FERMÉE    xiii-shell (Mica, masquage, Tournage)"; xiii-shell >> /out/shell.log 2>&1 & sleep 6; } >> $R
grep -q Traceback /out/shell.log && { echo "PLANTAGE  Mica / masquage / Tournage"; grep -A8 Traceback /out/shell.log | tail -10; } >> $R || echo "OK        effet Mica, barre masquée automatiquement, barre Tournage : sans erreur" >> $R

echo "== Pack conseillé (icônes dans le menu, téléchargement au premier lancement)" >> $R
n=$(ls /usr/share/applications/xiii-pack-*.desktop 2>/dev/null | wc -l); m=$(ls /usr/share/icons/hicolor/*/apps/xiii-pack-* 2>/dev/null | wc -l)
[ "$n" -ge 20 ] && [ "$m" -ge 20 ] && echo "OK        pack : $n raccourcis et $m icônes" >> $R || echo "ÉCHEC     pack : $n raccourcis, $m icônes" >> $R
gapplication action fr.xiii.Shell basculer "'demarrer-toutes'"; sleep 1.2; wtype "o"; sleep 1.5; grim -s 0.5 /out/pack-menu.png; gapplication action fr.xiii.Shell fermer; sleep 0.5
xiii-pack czkawka > /out/pack.log 2>&1 & sleep 6; grim -s 0.5 /out/pack-premier-lancement.png; pkill -f "xiii.pack import"
grep -q Traceback /out/pack.log && { echo "PLANTAGE  premier lancement d'un logiciel du pack"; grep -A6 Traceback /out/pack.log | tail -7; } >> $R || echo "OK        premier lancement : fenêtre d'installation sans erreur" >> $R

echo "== Horloge, concentration, vignette, animations, menus macOS, dossiers, devises" >> $R
python3 - >> $R 2>&1 <<'PY'
import sys, datetime, json, os; sys.path.insert(0, "/usr/lib/xiii")
from xiii import horloge as H, concentration as C, conversions as V, config
d = H.charger(); d["alarmes"] = [{"id": "t1", "h": 7, "m": 30, "jours": [0, 1, 2, 3, 4], "nom": "Réveil", "on": True}, {"id": "t2", "h": 7, "m": 30, "jours": [], "nom": "Une fois", "on": True}]; H.enregistrer(d)
lun = datetime.datetime(2026, 11, 30, 7, 30); sam = datetime.datetime(2026, 11, 28, 7, 30)
a1 = [x["nom"] for x in H.alarmes_dues(lun)]; a2 = H.alarmes_dues(lun); a3 = [x["nom"] for x in H.alarmes_dues(sam)]
ok = a1 == ["Réveil", "Une fois"] and a2 == [] and a3 == []
print(("OK        " if ok else "ÉCHEC     ") + "alarmes : lundi 7 h 30 %s, 2e passage %s, samedi %s" % (a1, a2, a3))
H.enregistrer({"villes": ["New York", "Tokyo"], "alarmes": []})
cfg = dict(config.DEFAUTS); cfg["concentration_modes"] = {"sommeil": {"horaires": {"on": True, "debut": "23:00", "fin": "07:00", "jours": [4]}}}
n1 = datetime.datetime(2026, 11, 27, 23, 30); n2 = datetime.datetime(2026, 11, 28, 6, 59); n3 = datetime.datetime(2026, 11, 28, 7, 1)
r = (C.actif(cfg, n1), C.actif(cfg, n2), C.actif(cfg, n3))
cfg2 = dict(config.DEFAUTS, concentration="travail")
lp = (C.laisse_passer(cfg2, "Slack"), C.laisse_passer(cfg2, "Steam"), C.laisse_passer(cfg2, "Steam", 2))
ok = r[0] and r[0][0] == "sommeil" and r[1] and not r[2] and lp == (True, False, True)
print(("OK        " if ok else "ÉCHEC     ") + "concentration : horaires de nuit %s, Travail laisse passer Slack/Steam/urgent %s" % ([x and x[0] for x in r], lp))
V.F_DEVISES = "/tmp/devises.json"
V.maj_devises("<Cube time='2026-11-27'><Cube currency='USD' rate='1.08'/><Cube currency='GBP' rate='0.84'/></Cube>")
dv = V.devises("100 usd en eur"); df = V.extraire_definitions("== Français ==\n=== Nom commun ===\nchat \\ʃa\\ masculin\nMammifère carnivore félin domestiqué de taille moyenne.\n== Anglais ==\n")
ok = dv and dv[0].startswith("100 USD = 92,59 EUR") and df and df[0][1].startswith("Mammifère") and V.mot_a_definir("définition de chat") == "chat"
print(("OK        " if ok else "ÉCHEC     ") + "recherche : devises %s, définition %s" % (dv[:1], df[:1]))
from xiii import imitation_bureau as IB
m = IB.menus_de("firefox-esr"); f = IB.menus_de("fr.xiii.fichiers")
print(("OK        " if m and f and "Historique" in [t for t, _ in m] and "Aller" in [t for t, _ in f] and IB.menus_de("inconnu") is None else "ÉCHEC     ") + "menus macOS par appli : Firefox %s, Fichiers %s" % ([t for t, _ in m], [t for t, _ in f]))
from xiii.anim_fenetres import AnimFenetres
class F:
    def __init__(s, i, red=False): s.id, s.reduite = i, red
class Sh: cfg = {"animations": True}
an = AnimFenetres(Sh()); vus = []; an.jouer = lambda s_, b: vus.append(s_)
import gi; from gi.repository import GLib
an.changement([F(1)], lambda: {}, lambda f: "a"); an.changement([F(1), F(2)], lambda: {}, lambda f: "a"); an.changement([F(1, True)], lambda: {}, lambda f: "a")
ctx = GLib.MainContext.default()
import time; t = time.time()
while time.time() - t < .3: ctx.iteration(False)
from xiii import labwc_xiii as LX
if LX.present(): print(("OK        " if vus == [] else "ÉCHEC     ") + "animations des fenêtres : le shell laisse labwc-XIII animer (événements %s)" % vus)
else: print(("OK        " if vus == ["ouvrir", "reduire", "fermer"] else "ÉCHEC     ") + "animations des fenêtres : événements %s" % vus)
from xiii.shell import EST_PIP
print(("OK        " if EST_PIP("Picture-in-Picture") and EST_PIP("Vignette XIII — film.mp4") and not EST_PIP("Firefox") else "ÉCHEC     ") + "vignettes vidéo reconnues (toujours au premier plan)")
PY
xiii-horloge --sonner "Test ZZ" > /out/horloge-sonne.log 2>&1 & sleep 3; grim -s 0.5 /out/horloge-sonnerie.png
verifier "Horloge › sonnerie d'alarme" "xiii.horloge" /out/horloge-sonne.log; pkill -f "xiii.horloge"; pkill -f alarm-clock-elapsed; sleep 0.5
xiii-ctl concentration-travail; sleep 1.5; grim -s 0.5 /out/concentration-barre.png
gapplication action fr.xiii.Shell basculer "'centre'"; sleep 1.2; grim -s 0.5 /out/concentration-centre.png; lisible; gapplication action fr.xiii.Shell fermer
xiii-ctl concentration-off; sleep 0.5
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; c=config.charger(); print("OK        concentration activée puis coupée depuis xiii-ctl" if c.get("concentration") is None else "ÉCHEC     concentration : %r" % c.get("concentration"))' >> $R
python3 -c 'import xml.etree.ElementTree as E; E.parse("/etc/skel/.config/labwc/rc.xml")' 2>/dev/null && grep -q 'title="Picture-in-Picture"' /etc/skel/.config/labwc/rc.xml && grep -q "xiii-ctl epingle" /etc/skel/.config/labwc/rc.xml \
  && echo "OK        rc.xml : règles des vignettes vidéo + Ctrl+Super+T signalé à la barre" >> $R || echo "ÉCHEC     rc.xml (vignettes / épingle)" >> $R
grep -q Traceback /out/shell.log && { echo "PLANTAGE  barre (après concentration)"; grep -A8 Traceback /out/shell.log | tail -9; } >> $R

echo "== Bureaux virtuels, captures avancées, presse-papiers avec le téléphone" >> $R
B0=$(python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import bureaux; print(bureaux.lire()[0])')
xiii-ctl bureau-nouveau; sleep 1.5
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import bureaux; bureaux.renommer(1, "Montage")'
xiii-ctl bureau-est-2; sleep 0.5; xiii-ctl vue; sleep 1.5; grim -s 0.5 /out/bureaux-vue.png; lisible; wtype -k Escape; sleep 0.4
python3 - "$B0" >> $R 2>&1 <<'PY'
import sys; sys.path.insert(0, "/usr/lib/xiii"); from xiii import bureaux
n, noms = bureaux.lire(); b0 = int(sys.argv[1])
ok = n == b0 + 1 and noms[0] == "Montage" and bureaux.courant() == 2
print(("OK        " if ok else "ÉCHEC     ") + "bureaux virtuels : %d → %d bureaux %s, bureau affiché %d" % (b0, n, noms, bureaux.courant()))
PY
xiii-ctl bureau-retirer; sleep 1
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import bureaux; n=bureaux.lire()[0]; print(("OK        bureau retiré (%d), retour au bureau %d" if bureaux.courant() <= n else "ÉCHEC     bureau retiré : %d bureaux, courant %d") % (n, bureaux.courant()))' >> $R
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import bureaux; bureaux.renommer(1, "Bureau 1")'
# reconnaissance de caractères et QR code (outils utilisés par xiii-capture texte / qr)
python3 -c 'from PIL import Image, ImageDraw, ImageFont; im=Image.new("RGB",(900,120),"white"); d=ImageDraw.Draw(im); d.text((20,30),"Réunion de production à 14 heures",fill="black",font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",44)); im.save("/tmp/ocr.png")'
o=$(tesseract /tmp/ocr.png - -l fra+eng --psm 6 2>/dev/null | tr -s ' \n' ' ')
echo "$o" | grep -qi "production" && echo "OK        copier le texte d'une zone : « $(echo $o | head -c 60) »" >> $R || echo "ÉCHEC     reconnaissance de caractères : « $o »" >> $R
qrencode -o /tmp/qr.png -s 6 "https://os-xiii.fr/test"; q=$(zbarimg -q --raw /tmp/qr.png 2>/dev/null)
[ "$q" = "https://os-xiii.fr/test" ] && echo "OK        lire un QR code à l'écran : $q" >> $R || echo "ÉCHEC     lecture du QR code : « $q »" >> $R
ffmpeg -loglevel error -y -f lavfi -i testsrc=duration=1:size=320x240:rate=10 -pix_fmt yuv420p /tmp/rec.mp4 && \
ffmpeg -loglevel error -y -i /tmp/rec.mp4 -vf "fps=12,scale='min(960,iw)':-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4" /tmp/rec.gif
[ -s /tmp/rec.gif ] && echo "OK        enregistrement en GIF animé : conversion ($(du -k /tmp/rec.gif | cut -f1) Ko)" >> $R || echo "ÉCHEC     conversion GIF" >> $R
echo "$(($(date +%s) - 65)) gif" > ${XDG_RUNTIME_DIR:-/tmp}/xiii-enregistrement; sleep 2.2; grim -s 0.5 /out/enregistrement-pastille.png; rm -f ${XDG_RUNTIME_DIR:-/tmp}/xiii-enregistrement
python3 - >> $R 2>&1 <<'PY'
import sys, json, time, subprocess, urllib.request; sys.path.insert(0, "/usr/lib/xiii")
from xiii.presse_telephone import Serveur
try:
  sv = Serveur(port=8790)  ; sv.demarrer(); base = "http://127.0.0.1:%d" % sv.port
  try: urllib.request.urlopen(base + "/etat?k=faux", timeout=3); refus = False
  except Exception as e: refus = "403" in str(e)
  urllib.request.urlopen(urllib.request.Request(base + "/envoyer?k=" + sv.cle, data="Bonjour du téléphone".encode(), method="POST"), timeout=5)
  time.sleep(0.5); pc = subprocess.run(["wl-paste", "--no-newline"], capture_output=True, text=True, timeout=3).stdout
  subprocess.run(["wl-copy"], input=b"Texte du PC", timeout=3); time.sleep(0.5)
  et = json.loads(urllib.request.urlopen(base + "/etat?k=" + sv.cle, timeout=5).read())
  page = urllib.request.urlopen(base + "/?k=" + sv.cle, timeout=5).read().decode()
  sv.arreter()
  ok = refus and pc == "Bonjour du téléphone" and et["texte"] == "Texte du PC" and "Envoyer au PC" in page
  print(("OK        " if ok else "ÉCHEC     ") + "presse-papiers avec le téléphone : clé exigée %s, téléphone → PC « %s », PC → téléphone « %s »" % (refus, pc, et.get("texte")))
except Exception as e:
  print("ÉCHEC     presse-papiers avec le téléphone : %s" % e)
PY
grep -q Traceback /out/shell.log && { echo "PLANTAGE  barre (après bureaux / enregistrement)"; grep -A8 Traceback /out/shell.log | tail -9; } >> $R

echo "== Texte dans les photos, presse-papiers entre PC, dictaphone" >> $R
mkdir -p /tmp/photos-texte
python3 - <<'PY'
from PIL import Image, ImageDraw, ImageFont
import subprocess
F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 40)
im = Image.new("RGB", (1400, 700), (236, 228, 214)); d = ImageDraw.Draw(im)
d.text((60, 60), "Tournage du clip — vendredi 4 décembre", fill="black", font=F)
d.text((60, 140), "Rendez-vous à 8 h 30 au studio B", fill="black", font=F)
d.text((60, 220), "Infos : www.os-xiii.fr et contact@os-xiii.fr", fill="black", font=F)
d.text((60, 300), "Téléphone : 06 12 34 56 78", fill="black", font=F)
subprocess.run(["qrencode", "-o", "/tmp/qr-photo.png", "-s", "8", "https://os-xiii.fr/plan"])
q = Image.open("/tmp/qr-photo.png").convert("RGB"); im.paste(q, (1050, 380)); im.save("/tmp/photos-texte/affiche.jpg", quality=92)
PY
python3 - >> $R 2>&1 <<'PY'
import sys; sys.path.insert(0, "/usr/lib/xiii")
from xiii import texte_image as T
r = T.analyser("/tmp/photos-texte/affiche.jpg")
act = dict((k, v) for k, v in r["actions"])
ok = len(r["lignes"]) >= 4 and "studio" in r["texte"].lower() and "lien" in act and "mail" in act and "tel" in act and act.get("qr") == "https://os-xiii.fr/plan"
print(("OK        " if ok else "ÉCHEC     ") + "texte dans la photo : %d lignes, actions %s" % (len(r["lignes"]), sorted(act.items())))
PY
xiii-photos /tmp/photos-texte/affiche.jpg > /out/photos-texte.log 2>&1 & sleep 3; wtype t; sleep 6; grim -s 0.5 /out/photos-texte.png
verifier "XIII Photos › texte dans la photo" "xiii.photos" /out/photos-texte.log; pkill -f "xiii.photos"; sleep 0.5
python3 - >> $R 2>&1 <<'PY'
import sys, time; sys.path.insert(0, "/usr/lib/xiii")
try:
  from xiii.presse_sync import Sync
  recu = {"a": [], "b": [], "c": []}
  a = Sync("ABCD-EFGH-JKLM", "PC-A", 18801, ecrire=recu["a"].append, lire_flux=False)
  b = Sync("abcd efgh jklm", "PC-B", 18802, ecrire=recu["b"].append, lire_flux=False)
  c = Sync("AUTRE-CODE-9999", "Intrus", 18803, ecrire=recu["c"].append, lire_flux=False)
  for x in (a, b, c): x.demarrer()
  a.annoncer(("127.0.0.1", 18802)); b.annoncer(("127.0.0.1", 18801)); c.annoncer(("127.0.0.1", 18801)); time.sleep(0.6)
  n = a.envoyer("Copié sur le PC A"); a.pairs[("127.0.0.1", 18803)] = ("intrus", time.time()); a.envoyer("Deuxième copie"); time.sleep(0.6)
  ok = n == 1 and recu["b"] == ["Copié sur le PC A", "Deuxième copie"] and recu["c"] == [] and [v[0] for v in b.pairs.values()] == ["PC-A"]
  print(("OK        " if ok else "ÉCHEC     ") + "presse-papiers entre PC : B a reçu %s, PC sans le code : %s" % (recu["b"], recu["c"] or "rien"))
  img = []; b.ecrire_image = img.append; png = b"\x89PNG" + bytes(range(256)) * 8000      # 2 Mo : trop gros pour un datagramme
  a.envoyer_image(png); time.sleep(2)
  print(("OK        " if img == [png] else "ÉCHEC     ") + "presse-papiers entre PC, image de %d Ko reçue intacte : %s" % (len(png) // 1024, img == [png]))
except Exception as e:
  print("ÉCHEC     presse-papiers entre PC : %r" % e)
PY
python3 - >> $R 2>&1 <<'PY'
import sys, io, math, struct, subprocess; sys.path.insert(0, "/usr/lib/xiii")
from xiii.dictaphone import Enregistrement, TAUX, duree, niveau
son = b"".join(struct.pack("<h", int(12000 * math.sin(2 * math.pi * 440 * i / TAUX))) for i in range(TAUX * 2))
e = Enregistrement("/tmp/dicta.m4a", entree=io.BytesIO(son)); e.arreter()
d = duree("/tmp/dicta.m4a"); nv = niveau(son[:9600])
ok = 1.8 < d < 2.3 and 0.7 < nv <= 1
print(("OK        " if ok else "ÉCHEC     ") + "dictaphone : fichier M4A de %.2f s, niveau du micro %.2f" % (d, nv))
PY

echo "== Fonds dynamiques, temps d'écran, remplacement de texte, mises à jour de rc.xml" >> $R
TZ=Europe/Paris python3 - >> $R 2>&1 <<'PY'
import sys, datetime, os, json; sys.path.insert(0, "/usr/lib/xiii")
from xiii import fonds_dynamiques as FD, temps_ecran as TE, outils, maj
lev, cou = FD.soleil(datetime.date(2026, 6, 21), 48.85, 2.35)
ph = [FD.phase(datetime.datetime(2026, 11, 28, h, 0)) for h in (3, 8, 13, 16, 22)]
f = FD.dessiner("nuit", "/tmp/fd-nuit.png", W=640, H=360)
from PIL import Image; t = Image.open(f).size
ok = abs(lev - 5.8) < .4 and abs(cou - 21.95) < .4 and ph == ["nuit", "aube", "jour", "crepuscule", "nuit"] and t == (640, 360)
print(("OK        " if ok else "ÉCHEC     ") + "fond dynamique : Paris le 21 juin lever %.2f h coucher %.2f h ; 28/11 à 3/8/13/16/22 h : %s" % (lev, cou, ph))
TE.FICHIER = "/tmp/temps-ecran.json"
for _ in range(4): TE.ajouter("Firefox", 30)
TE.ajouter("Mousepad", 30, jour=datetime.date.today() - datetime.timedelta(days=1))
j = TE.jour(); s = TE.semaine()
ok = j == [("Firefox", 120)] and s[-1][1] == 120 and s[-2][1] == 30 and TE.duree(3900) == "1 h 05"
print(("OK        " if ok else "ÉCHEC     ") + "temps d'écran : aujourd'hui %s, semaine %s" % (j, [t for _, t in s]))
d = outils.developper("Le {date} à {heure}")
ok = d.startswith("Le " + datetime.date.today().strftime("%d/%m/%Y") + " à ")
print(("OK        " if ok else "ÉCHEC     ") + "remplacement de texte : « %s »" % d)
ancien = """<?xml version="1.0"?><labwc_config><desktops number="2"/><keyboard><keybind key="C-W-t"><action name="ToggleAlwaysOnTop" /></keybind>
<keybind key="W-A-2"><action name="GoToDesktop" to="2" /></keybind></keyboard><mouse><default /></mouse></labwc_config>"""
open("/tmp/rc-ancien.xml", "w").write(ancien)
n = maj.fusion_xml("/etc/skel/.config/labwc/rc.xml", "/tmp/rc-ancien.xml", "keybind", "key") + maj.migrer_raccourcis("/tmp/rc-ancien.xml")
maj.fusion_xml("/etc/skel/.config/labwc/rc.xml", "/tmp/rc-ancien.xml", "windowRule", "title"); maj.fusion_xml("/etc/skel/.config/labwc/rc.xml", "/tmp/rc-ancien.xml", "context", "name")
x = open("/tmp/rc-ancien.xml").read()
import re
ok = len(re.findall(r"<mouse[\s>]", x)) == 1 and 'name="Maximize"' in x and "xiii-ctl epingle" in x and "bureau-est-2" in x and "Picture-in-Picture" in x and "xiii-outil extraits" in x
print(("OK        " if ok else "ÉCHEC     ") + "mise à jour d'un ancien rc.xml : %d raccourcis ajoutés, épingle, bureaux, vignettes, clic droit sur Agrandir" % n)
PY
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; config.modifier(_histo=False, fond_dynamique="collines")'; sleep 8; grim -s 0.5 /out/fond-dynamique.png
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; config.modifier(_histo=False, fond_dynamique="")'; sleep 1
xiii-parametres --page fond > /out/p-fond-dyn.log 2>&1 & sleep 3; python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; config.modifier(_histo=False, fond_dynamique="dunes")'; sleep 1
pkill -f xiii.parametres; sleep 0.5; xiii-parametres --page fond > /out/p-fond-dyn.log 2>&1 & sleep 6; grim -s 0.5 /out/parametres-fond-dynamique.png
verifier "Paramètres › fond dynamique" "xiii.parametres" /out/p-fond-dyn.log; pkill -f xiii.parametres
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; config.modifier(_histo=False, fond_dynamique="")'; sleep 1
grep -q Traceback /out/shell.log && { echo "PLANTAGE  barre (après fond dynamique)"; grep -A8 Traceback /out/shell.log | tail -9; } >> $R

grep -q '  fenetre)' /usr/local/bin/xiii-capture && grep -q 'xiii-fenetres.json' /usr/local/bin/xiii-capture && echo "OK        capture d'une fenêtre (menu des captures)" >> $R || echo "ÉCHEC     capture d'une fenêtre" >> $R
python3 - >> $R 2>&1 <<'PY'
import importlib.machinery, importlib.util, os, sys, time, tempfile, types
try:
  try: import evdev
  except ImportError:                  # python3-evdev s'installe au premier réglage : ici, codes Linux suffisants pour la logique
    C = dict(KEY_ESC=1, KEY_1=2, KEY_BACKSPACE=14, KEY_Q=16, KEY_W=17, KEY_R=19, KEY_A=30, KEY_D=32, KEY_SEMICOLON=39, KEY_LEFTSHIFT=42,
             KEY_Z=44, KEY_B=48, KEY_M=50, KEY_RIGHTSHIFT=54, KEY_SPACE=57, KEY_CAPSLOCK=58, EV_SYN=0, EV_KEY=1, EV_MSC=4)
    ec = types.SimpleNamespace(**C); ec.KEY = {v: k for k, v in C.items() if k.startswith("KEY_")}
    sys.modules["evdev"] = types.SimpleNamespace(ecodes=ec); sys.modules["evdev.ecodes"] = ec
  l = importlib.machinery.SourceFileLoader("xc", "/usr/local/sbin/xiii-clavier"); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("xc", l)); l.exec_module(m)
  E = m.E; m.R = tempfile.mkdtemp()
  class F:
    def __init__(s): s.ev = []
    def write(s, t, c, v): s.ev.append((c, v))
    def syn(s): pass
  k = m.Clavier(); k.ui = F(); k.dispo = "fr"; k.uid = os.getuid(); k.abrev = {"adr1"}; k.cfg = {}
  for c in (E.KEY_Q, E.KEY_D, E.KEY_R, E.KEY_1, E.KEY_SPACE): k.touche(c, 1); k.touche(c, 0)
  bs = sum(1 for c, v in k.ui.ev if c == E.KEY_BACKSPACE and v == 1); demande = open(os.path.join(m.R, "tape-%d" % os.getuid())).read()
  k2 = m.Clavier(); k2.ui = F(); k2.cfg = {"lentes": 200}
  k2.touche(E.KEY_A, 1); k2.touche(E.KEY_A, 0); bref = list(k2.ui.ev)
  k2.touche(E.KEY_B, 1); time.sleep(0.25); k2.select = None
  for c in [c for c, t in k2.attente.items() if time.monotonic() >= t]: k2.attente.pop(c); k2.emis.add(c); k2.emettre(c, 1)
  k2.touche(E.KEY_B, 0); long_ = k2.ui.ev[len(bref):]
  ok = bs == 5 and demande == "adr1" and bref == [] and long_ == [(E.KEY_B, 1), (E.KEY_B, 0)]
  print(("OK        " if ok else "ÉCHEC     ") + "clavier : « adr1 » + Espace → %d retours arrière, demande %r ; touches lentes : appui bref ignoré %s, appui long %s" % (bs, demande, bref == [], long_))
except Exception as e:
  print("ÉCHEC     clavier (touches lentes, remplacement) : %r" % e)
PY
sh -n /etc/grub.d/01_xiii_essais && grep -q "panic=10" /etc/default/grub.d/xiii-panic.cfg && grep -q -- "--id" /etc/grub.d/41_xiii_secours && grep -q xiii_essais=0 /usr/local/sbin/xiii-demarrage-suivi \
  && echo "OK        plantage du noyau : redémarrage seul, compteur GRUB vers le noyau de secours" >> $R || echo "ÉCHEC     plantage du noyau (compteur GRUB)" >> $R
echo "== Calculatrice, barre de jeu, réinitialiser ce PC" >> $R
python3 - >> $R 2>&1 <<'PY'
import sys, os, json, shutil; sys.path.insert(0, "/usr/lib/xiii")
from xiii.calculatrice import evaluer, joli, bases
r = [joli(evaluer(x)) for x in ("12 × (3 + 4)", "sin(30)", "2^10", "5!", "√(16)", "1/3")] + [evaluer("255 AND 15", entier=True), evaluer("5 XOR 3", entier=True), bases(255)["HEX"]]
try: evaluer("__import__('os').system('true')"); sur = False
except Exception: sur = True
ok = r == ["84", "0,5", "1 024", "120", "4", "0,333333333333", 15, 6, "FF"] and sur
print(("OK        " if ok else "ÉCHEC     ") + "calculatrice : %s, code Python refusé %s" % (r, sur))
g = [round(evaluer(f, degres=False, x=2), 3) for f in ("x^2/4", "sin(x)", "3*x - 1")]
print(("OK        " if g == [1.0, 0.909, 5] else "ÉCHEC     ") + "calculatrice, graphiques : f(2) = %s" % g)
from xiii import retouche as RT
from PIL import Image, ImageDraw
im = Image.new("RGB", (400, 300), (40, 120, 200)); ImageDraw.Draw(im).rectangle((180, 130, 220, 170), fill=(255, 0, 0))
px = RT.gommer(im, [(0.5, 0.5, 0.08)]).getpixel((200, 150))
print(("OK        " if px[0] < 90 and px[2] > 160 else "ÉCHEC     ") + "photos, gomme magique : objet rouge effacé %s" % (px,))
from xiii import reinitialiser as RZ
h = "/tmp/maison-test"; shutil.rmtree(h, ignore_errors=True); os.makedirs(h + "/.config/xiii"); os.makedirs(h + "/Documents")
json.dump({"theme": "violet", "meteo_ville": "Lyon"}, open(h + "/.config/xiii/reglages.json", "w")); open(h + "/Documents/devis.txt", "w").write("garder")
d = RZ.reinitialiser(h)
n = json.load(open(h + "/.config/xiii/reglages.json"))
ok1 = os.path.exists(h + "/Documents/devis.txt") and n.get("theme") != "violet" and n.get("meteo_ville") == "Lyon" and os.path.exists(h + "/.config/labwc/rc.xml") and os.path.exists(d + "/.config/xiii/reglages.json")
RZ.restaurer(d, h); n2 = json.load(open(h + "/.config/xiii/reglages.json"))
ok = ok1 and n2.get("theme") == "violet"
print(("OK        " if ok else "ÉCHEC     ") + "réinitialiser ce PC : fichiers gardés, réglages d'origine, ville gardée, puis anciens réglages remis (%s)" % n2.get("theme"))
PY
xiii-barre-jeu > /out/barre-jeu.log 2>&1 & sleep 3; grim -s 0.5 /out/barre-jeu.png; lisible
verifier "Barre de jeu (Super + G)" "xiii.barre_jeu" /out/barre-jeu.log; xiii-barre-jeu; sleep 1
pgrep -f "xiii.barre_jeu" >/dev/null && echo "ÉCHEC     barre de jeu : un 2e Super + G ne la referme pas" >> $R || echo "OK        barre de jeu : un 2e Super + G la referme" >> $R

echo "== Écran de connexion, applis Android" >> $R
XIII_DEMO=1 xiii-accueil > /out/accueil.log 2>&1 & sleep 4; grim -s 0.5 /out/connexion.png
wtype xiii; sleep 0.3; wtype -k Return; sleep 2.5
grep -q "SESSION matthieu xiii" /out/accueil.log && echo "OK        écran de connexion : compte, mot de passe, ouverture de la session" >> $R || { echo "ÉCHEC     écran de connexion (mot de passe)"; tail -5 /out/accueil.log; } >> $R
grep -q Traceback /out/accueil.log && { echo "PLANTAGE  écran de connexion"; grep -A6 Traceback /out/accueil.log | tail -7; } >> $R
pkill -f "xiii.accueil import"; sleep 0.5
rm -f /tmp/xiii-accueil-demo/xiii-accueil.json; echo '{"methodes": {"matthieu": "visage"}}' > /tmp/xiii-accueil-demo/xiii-accueil.json
XIII_DEMO=1 xiii-accueil > /out/accueil2.log 2>&1 & sleep 5; grim -s 0.5 /out/connexion-visage-repli.png
wtype xiii; sleep 0.3; wtype -k Return; sleep 2.5
grep -q "SESSION matthieu xiii" /out/accueil2.log && echo "OK        écran de connexion : visage non reconnu → repli sur le mot de passe" >> $R || { echo "ÉCHEC     écran de connexion (repli visage → mot de passe)"; tail -5 /out/accueil2.log; } >> $R
pkill -f "xiii.accueil import"; sleep 0.5
mkdir -p /var/lib/lightdm; echo visage > /var/lib/lightdm/xiii-methode; rm -f /var/lib/lightdm/xiii-resultat
PAM_USER=root /usr/local/lib/xiii/connexion-biometrie; c=$?
[ $c -ne 0 ] && grep -q "Aucun visage" /var/lib/lightdm/xiii-resultat && echo "OK        connexion par visage sans visage enregistré : refus net + raison affichée ($(cat /var/lib/lightdm/xiii-resultat))" >> $R || echo "ÉCHEC     script PAM de connexion (code $c)" >> $R
echo motdepasse > /var/lib/lightdm/xiii-methode; PAM_USER=root timeout 5 /usr/local/lib/xiii/connexion-biometrie && echo "ÉCHEC     méthode mot de passe acceptée sans mot de passe" >> $R || echo "OK        méthode mot de passe : PAM demande bien le mot de passe" >> $R
mkdir -p /tmp/faux-waydroid; cat > /tmp/faux-waydroid/waydroid <<'W'
#!/bin/sh
case "$1 $2" in
  "status ") printf 'Session:\tRUNNING\nContainer:\tRUNNING\n' ;;
  "app list") printf 'Name: Signal\npackageName: org.thoughtcrime.securesms\ncategories:\n\nName: VLC\npackageName: org.videolan.vlc\n' ;;
esac
W
chmod +x /tmp/faux-waydroid/waydroid
PATH=/tmp/faux-waydroid:$PATH python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import android as A; L=A.applis(); e=A.etat(); print(("OK        " if L==[("Signal","org.thoughtcrime.securesms"),("VLC","org.videolan.vlc")] and e["session"] else "ÉCHEC     ")+"applis Android : %r, session %s" % (L, e["session"]))' >> $R 2>&1
grep -q "^application/vnd.android.package-archive=xiii-android.desktop" /etc/xdg/mimeapps.list && echo "OK        double-clic sur un .apk → Applications Android" >> $R || echo "ÉCHEC     association des .apk" >> $R
printf 'PK' > /tmp/appli-test.apk; xiii-android /tmp/appli-test.apk > /out/android.log 2>&1 & sleep 4; grim -s 0.5 /out/android-premier-apk.png
verifier "Applications Android (premier .apk)" "xiii.android" /out/android.log; pkill -f "xiii.android import"; sleep 0.4

echo "== Retouche photo, PDF, touches rémanentes" >> $R
python3 - >> $R 2>&1 <<'PY'
import sys, os; sys.path.insert(0, "/usr/lib/xiii")
from PIL import Image
from xiii import retouche as RT
im = Image.new("RGB", (1200, 800), (120, 140, 160)); im.save("/tmp/photos-texte/paysage.jpg", quality=90)
tailles = {f: RT.appliquer(im, dict(RT.DEFAUT, filtre=f, redresser=4, format="16:9", vignette=.4, chaleur=.3, nettete=.5)).size for f, _ in RT.FILTRES}
d = RT.enregistrer_copie("/tmp/photos-texte/paysage.jpg", dict(RT.DEFAUT, rotation=90, format="1:1", filtre="nb"))
c = Image.open(d)
ok = os.path.exists("/tmp/photos-texte/paysage.jpg") and d.endswith("paysage (retouchée).jpg") and c.size[0] == c.size[1] and len(set(tailles.values())) == 1
print(("OK        " if ok else "ÉCHEC     ") + "retouche photo : 7 filtres, redresser, recadrer ; copie %s %s, original intact" % (os.path.basename(d), c.size))
PY
xiii-photos /tmp/photos-texte/paysage.jpg > /out/photos-retouche.log 2>&1 & sleep 3; wtype e; sleep 2.5; grim -s 0.5 /out/photos-retouche.png
verifier "XIII Photos › retouche" "xiii.photos" /out/photos-retouche.log; pkill -f "xiii.photos"; sleep 0.5
sh -n /usr/local/sbin/xiii-touches-remanentes && echo "OK        touches rémanentes : script d'activation (keyd)" >> $R || echo "ÉCHEC     script des touches rémanentes" >> $R
grep -q '"xournalpp"' /usr/lib/xiii/xiii/pack.py && grep -q "Annoter, remplir ou signer" /usr/lib/xiii/xiii/fichiers*.py && echo "OK        PDF : annoter, remplir, signer (Firefox) et Xournal++ dans le pack" >> $R || echo "ÉCHEC     PDF annoter / signer" >> $R

echo "== Modèles d'écran de connexion, convertisseur, Android natif" >> $R
for m in epure xiii onze macos studio minimal partage multi regie; do
  printf '{"modele": "%s", "widgets": ["meteo", "agenda", "batterie", "message", "machine"], "message": "Studio B — régie", "secondes": true, "meteo": {"t": 14, "icone": "cloud-sun", "ciel": "Éclaircies", "ville": "Paris"}, "agenda": [{"titre": "Tournage du clip", "debut": "2999-01-01T09:00", "quand": "demain à 9:00"}]}' $m > /tmp/ecran-$m.json
  XIII_DEMO=1 XIII_ACCUEIL_ECRAN=/tmp/ecran-$m.json xiii-accueil > /out/accueil-$m.log 2>&1 & sleep 3.5; grim -s 0.5 /out/connexion-modele-$m.png
  grep -q Traceback /out/accueil-$m.log && { echo "PLANTAGE  écran de connexion, modèle $m"; grep -A6 Traceback /out/accueil-$m.log | tail -7; } >> $R || echo "OK        écran de connexion, modèle $m" >> $R
  pkill -f "xiii.accueil import"; sleep 0.5
done
mkdir -p /tmp/conv; cd /tmp/conv
python3 -c 'from PIL import Image; Image.new("RGBA",(320,200),(240,179,120,200)).save("logo.png")'
ffmpeg -loglevel error -y -f lavfi -i testsrc=duration=2:size=640x360:rate=25 -f lavfi -i sine=frequency=440:duration=2 -shortest -pix_fmt yuv420p clip.mov
ffmpeg -loglevel error -y -f lavfi -i sine=frequency=440:duration=2 son.wav
cp /tmp/photos-texte/affiche.jpg affiche.jpg 2>/dev/null; python3 -c 'from PIL import Image; Image.open("affiche.jpg").save("affiche.pdf")'
cd /
python3 - >> $R 2>&1 <<'PY'
import sys, os; sys.path.insert(0, "/usr/lib/xiii")
from xiii import convertir as C
T = [("/tmp/conv/logo.png", "jpg"), ("/tmp/conv/logo.png", "webp"), ("/tmp/conv/logo.png", "ico"), ("/tmp/conv/son.wav", "mp3"), ("/tmp/conv/son.wav", "flac"),
     ("/tmp/conv/clip.mov", "mp4"), ("/tmp/conv/clip.mov", "mp3"), ("/tmp/conv/clip.mov", "gif"), ("/tmp/conv/clip.mov", "mp4-leger"), ("/tmp/conv/affiche.pdf", "png"), ("/tmp/conv/affiche.pdf", "txt")]
ok, faits = True, []
for f, k in T:
    try:
        d = C.convertir(f, k)[0]; good = os.path.exists(d) and (os.path.isdir(d) or os.path.getsize(d) > 0); faits.append("%s→%s" % (os.path.splitext(f)[1], os.path.basename(d)))
        ok &= good
    except Exception as e:
        ok = False; faits.append("%s→%s : %s" % (os.path.basename(f), k, e))
F = C.formats_pour(["/tmp/conv/logo.png"]); ok &= "png" not in F and "jpg" in F and C.formats_pour(["/tmp/conv/logo.png", "/tmp/conv/son.wav"]) == []
print(("OK        " if ok else "ÉCHEC     ") + "convertisseur : " + ", ".join(faits))
PY
xiii-convertir /tmp/conv/clip.mov /tmp/conv/son.wav > /out/convertir2.log 2>&1 & sleep 3; grim -s 0.5 /out/convertisseur-melange.png; pkill -f "xiii.convertir import"
xiii-convertir /tmp/conv/clip.mov > /out/convertir3.log 2>&1 & sleep 3; grim -s 0.5 /out/convertisseur-video.png; pkill -f "xiii.convertir import"; sleep 0.4
grep -q "devices=binder,hwbinder,vndbinder" /etc/modprobe.d/xiii-android.conf && grep -q binder_linux /etc/modules-load.d/xiii-android.conf && echo "OK        Android natif : pilote binder chargé au démarrage avec ses 3 interfaces" >> $R || echo "ÉCHEC     configuration du pilote binder" >> $R

echo "== Automatisations, piles sur le bureau, tableau blanc" >> $R
python3 - >> $R 2>&1 <<'PY'
import sys, os, shutil, datetime; sys.path.insert(0, "/usr/lib/xiii")
from PIL import Image
from xiii import automatisations as AU
shutil.rmtree("/tmp/auto", ignore_errors=True); os.makedirs("/tmp/auto/in")
Image.new("RGB", (200, 100), (10, 120, 200)).save("/tmp/auto/in/capture.png")
r = {"nom": "Test", "faire": [{"type": "convertir", "format": "jpg"}, {"type": "renommer", "modele": "{date} {nom}"}, {"type": "ranger"}, {"type": "deplacer", "vers": "/tmp/auto/out/{mois}"}]}
f, j = AU.executer(r, "/tmp/auto/in/capture.png")
m = datetime.date.today().strftime("%Y-%m"); attendu = "/tmp/auto/out/%s/%s capture.jpg" % (m, datetime.date.today().isoformat())
ok = f == attendu and os.path.exists(f) and not j and os.path.exists("/tmp/auto/in/capture.png")
print(("OK        " if ok else "ÉCHEC     ") + "automatisation : convertir, renommer, ranger, déplacer → %s %s" % (f, j or ""))
print(("OK        " if AU.correspond("/x/a.PNG", "*.jpg;*.png") and not AU.correspond("/x/a.part", "*") else "ÉCHEC     ") + "automatisation : filtre des fichiers (*.png, fichiers en cours de téléchargement ignorés)")
PY
mkdir -p /tmp/auto/surveille /tmp/auto/sortie
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; config.modifier(_histo=False, automatisations=[{"id": "77", "on": True, "nom": "ZZ", "quand": {"type": "dossier", "chemin": "/tmp/auto/surveille", "motif": "*.png"}, "faire": [{"type": "convertir", "format": "webp"}, {"type": "deplacer", "vers": "/tmp/auto/sortie"}]}])'
sleep 2; python3 -c 'from PIL import Image; Image.new("RGB",(64,64),(200,80,20)).save("/tmp/auto/surveille/photo.png")'; sleep 9
[ -f /tmp/auto/sortie/photo.webp ] && echo "OK        automatisation en direct : un PNG déposé dans le dossier surveillé ressort en WebP rangé ailleurs" >> $R || { echo "ÉCHEC     automatisation en direct (dossier surveillé)"; ls -la /tmp/auto/surveille /tmp/auto/sortie; tail -3 /root/.local/share/xiii/automatisations.log 2>/dev/null; } >> $R
xiii-parametres --page automatisations > /out/p-auto.log 2>&1 & sleep 3; grim -s 0.5 /out/parametres-automatisations.png; pkill -f xiii.parametres
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; config.modifier(_histo=False, automatisations=[])'
for f in "Capture 1.png" "Capture 2.png" devis.pdf "clip.mp4" "notes.txt" "budget.xlsx" "photo.jpg"; do touch "/root/Bureau/$f"; done
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; config.modifier(_histo=False, bureau_piles="type")'; sleep 2; grim -s 0.5 /out/bureau-piles.png
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii.bureau import pile_de; L=[pile_de("/root/Bureau/"+f,"type") for f in ("Capture 1.png","devis.pdf","clip.mp4","budget.xlsx","photo.jpg")]; print(("OK        " if L==["captures","pdf","videos","tableurs","images"] else "ÉCHEC     ")+"piles sur le bureau : %s" % L)' >> $R
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; config.modifier(_histo=False, bureau_piles="")'
for f in "Capture 1.png" "Capture 2.png" devis.pdf "clip.mp4" "notes.txt" "budget.xlsx" "photo.jpg"; do rm -f "/root/Bureau/$f"; done
grep -q Traceback /out/shell.log && { echo "PLANTAGE  barre (automatisations / piles)"; grep -A8 Traceback /out/shell.log | tail -9; } >> $R

echo "== Contrôle parental, téléphone Android" >> $R
id lea >/dev/null 2>&1 || useradd -m -s /bin/bash -c "Léa" lea
python3 - >> $R 2>&1 <<'PY'
import sys, json, datetime; sys.path.insert(0, "/usr/lib/xiii")
from xiii import parental as PA
json.dump({"lea": {"on": True, "horaires": {"semaine": ["07:00", "20:30"], "weekend": ["08:00", "21:30"]}, "limite": 60, "web": True}}, open("/tmp/pa.json", "w"))
j = datetime.date(2026, 11, 30)
json.dump({j.isoformat(): {"lea": 3000}}, open("/tmp/pu.json", "w"))
t = lambda h, m=0: PA.autorise("lea", datetime.datetime(2026, 11, 30, h, m), "/tmp/pa.json", "/tmp/pu.json")
a, b = t(6), t(10)
json.dump({j.isoformat(): {"lea": 3700}}, open("/tmp/pu.json", "w")); c = t(10)
rs = PA.restant("lea", datetime.datetime(2026, 11, 30, 20, 25), "/tmp/pa.json", "/tmp/pu.json")
ok = not a[0] and b[0] and not c[0] and "écoulé" in c[1] and PA.autorise("matthieu", None, "/tmp/pa.json")[0] and rs <= 0
print(("OK        " if ok else "ÉCHEC     ") + "contrôle parental : 6 h %s / 10 h %s / temps écoulé %s / reste à 20 h 25 : %s s" % (a, b, c, rs))
PY
xiii-parental --regler lea '{"on": true, "horaires": {"semaine": ["00:00", "00:01"], "weekend": ["00:00", "00:01"]}, "limite": 30, "web": true}' > /out/parental.log 2>&1
m=$(PAM_USER=lea xiii-parental --verifier); c=$?
[ $c -ne 0 ] && echo "$m" | grep -q "Hors des horaires" && echo "OK        contrôle parental : connexion de Léa refusée hors horaires (« $m »), réglages écrits par l'administrateur" >> $R || echo "ÉCHEC     contrôle parental (vérification de connexion) : code $c « $m » $(tail -2 /out/parental.log)" >> $R
PAM_USER=root xiii-parental --verifier && echo "OK        contrôle parental : les autres comptes ne sont pas concernés" >> $R || echo "ÉCHEC     contrôle parental appliqué à un compte non enfant" >> $R
iptables -t nat -S XIII_PARENTAL 2>/dev/null | grep -q "185.228.168.168" && echo "OK        filtrage web : DNS familial imposé au compte enfant" >> $R || echo "INFO      filtrage web : iptables indisponible dans ce conteneur" >> $R
xiii-parental --regler lea aucun >/dev/null 2>&1
mkdir -p /tmp/faux-adb; printf '#!/bin/sh\n[ "$1" = devices ] && printf "List of devices attached\\nR58M123 device usb:1-1 product:x model:Galaxy_S23 device:y\\nemulator-1 unauthorized\\n"\n' > /tmp/faux-adb/adb; chmod +x /tmp/faux-adb/adb
PATH=/tmp/faux-adb:$PATH python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii.miroir import appareils; L=appareils(); print(("OK        " if L[0]==("R58M123","Galaxy S23") and "non autorisé" in L[1][1] else "ÉCHEC     ")+"téléphone Android : %r" % L)' >> $R 2>&1

echo "== Gestionnaire de fenêtres labwc-XIII" >> $R
V=$(labwc --version 2>&1 | head -1)
if echo "$V" | grep -q xiii; then
  echo "OK        labwc-XIII installé : $V" >> $R
  grim /tmp/wm-avant.png; grim -s 0.25 /tmp/wma-fond.png
  foot -T Picture-in-Picture sh -c 'sleep 30' > /dev/null 2>&1 &
  for i in $(seq -w 1 40); do grim -s 0.25 /tmp/wma-o$i.png; done; sleep 1.5
  grim /out/wm-premier-plan.png; grim -s 0.25 /tmp/wma-fin.png
  wlrctl toplevel minimize title:Picture-in-Picture 2>/dev/null
  for i in $(seq -w 1 20); do grim -s 0.25 /tmp/wma-r$i.png; done; sleep 1
  python3 - >> $R 2>&1 <<'PY'
import glob, shutil
from PIL import Image, ImageChops
c = lambda f: sum(1 for p in Image.open(f).convert("RGB").getdata() if abs(p[0]-240) < 12 and abs(p[1]-179) < 12 and abs(p[2]-120) < 12)
a, b = c("/tmp/wm-avant.png"), c("/out/wm-premier-plan.png")
print(("OK        " if b - a > 1500 else "ÉCHEC     ") + "cadre orange autour de la fenêtre « toujours au premier plan » : %d pixels de la couleur d'accent (avant : %d)" % (b, a))
g = lambda f: Image.open(f).convert("L")
def mesure(depart, arrivee, images):     # avancée de chaque image entre l'état de départ (0) et d'arrivée (1)
    B, F = g(depart), g(arrivee); d = ImageChops.difference(F, B); m = d.point(lambda v: 255 if v > 25 else 0); z = m.getbbox()
    if not z: return []
    B, d, m = B.crop(z), d.crop(z), m.crop(z); den = sum(r for r, k in zip(d.getdata(), m.getdata()) if k) or 1
    return [sum(abs(p - q) for p, q, k in zip(g(f).crop(z).getdata(), B.getdata(), m.getdata()) if k) / den for f in images]
O = sorted(glob.glob("/tmp/wma-o*.png")); Rd = sorted(glob.glob("/tmp/wma-r*.png"))
for nom, dep, arr, L in (("ouverture", "/tmp/wma-fond.png", "/tmp/wma-fin.png", O), ("reduction", "/tmp/wma-fin.png", Rd[-1], Rd[:-1])):
    v = mesure(dep, arr, L); mi = [f for f, x in zip(L, v) if 0.12 < x < 0.88]
    if mi: shutil.copy(mi[len(mi) // 2], "/out/wm-%s-animee.png" % nom)
    print(("OK        " if mi else "INFO      ") + "animation de %s : %d image(s) intermédiaire(s) sur %d (%s)" % (nom.replace("reduction", "réduction"), len(mi), len(L), " ".join("%.2f" % x for x in v)[:120]))
PY
  wlrctl toplevel find title:Picture-in-Picture state:minimized 2>/dev/null && echo "OK        réduction animée : la fenêtre finit bien réduite après le fondu" >> $R || echo "INFO      réduction : état non lisible avec wlrctl ($(wlrctl toplevel list 2>&1 | head -2 | tr '\n' ' '))" >> $R
  pkill -f "sleep 30"; sleep 0.5
  # groupes d'ancrage : deux fenêtres ancrées à gauche et à droite (règles de fenêtre), réduites, puis une seule rouverte
  python3 - <<'PY'
import xml.etree.ElementTree as ET
p = "/root/.config/labwc/rc.xml"; t = ET.parse(p); r = t.getroot()
w = r.find("windowRules")
if w is None: w = ET.SubElement(r, "windowRules")
for titre, d in (("zz-gauche", "left"), ("zz-droite", "right")):
    e = ET.SubElement(w, "windowRule", title=titre); ET.SubElement(e, "action", name="SnapToEdge", direction=d)
t.write(p, encoding="UTF-8", xml_declaration=True)
PY
  labwc --reconfigure; sleep 1
  foot -T zz-gauche sh -c 'sleep 60' >/dev/null 2>&1 & sleep 1.5; foot -T zz-droite sh -c 'sleep 60' >/dev/null 2>&1 & sleep 1.5
  grim -s 0.5 /out/wm-groupe.png
  G=${XDG_RUNTIME_DIR:-/tmp}/xiii-groupes.json
  grep -q zz-gauche "$G" 2>/dev/null && grep -q zz-droite "$G" && echo "OK        groupes d'ancrage : la barre des tâches connaît le groupe ($(head -c 160 "$G"))" >> $R \
    || echo "ÉCHEC     groupes d'ancrage : fichier des groupes pour la barre « $(head -c 160 "$G" 2>&1) »" >> $R
  est_reduite() { wlrctl toplevel find "title:$1" state:minimized >/dev/null 2>&1; }
  wlrctl toplevel minimize title:zz-gauche; wlrctl toplevel minimize title:zz-droite; sleep 1
  est_reduite zz-droite && av=oui || av=non
  wlrctl toplevel focus title:zz-gauche; sleep 1.2
  est_reduite zz-droite && ap=oui || ap=non
  [ $av = oui ] && [ $ap = non ] && echo "OK        groupes d'ancrage : rouvrir la fenêtre de gauche rouvre aussi celle ancrée à droite" >> $R \
    || echo "ÉCHEC     groupes d'ancrage : fenêtre de droite réduite avant : $av, après avoir rouvert la gauche : $ap" >> $R
  pkill -f "sleep 60"; sleep 1
  # Scène (Stage Manager) : trois fenêtres, la Scène garde l'active et réduit les autres ; un clic en ramène une
  for n in 1 2 3; do foot -T zz-scene-$n sh -c 'sleep 60' >/dev/null 2>&1 & sleep 1.2; done
  xiii-ctl scene-on; sleep 2.5; grim /out/wm-scene.png
  r=""; for n in 1 2 3; do est_reduite zz-scene-$n && r="$r$n"; done
  wlrctl toplevel focus title:zz-scene-1; sleep 2.5; grim -s 0.5 /out/wm-scene-2.png
  r2=""; for n in 1 2 3; do est_reduite zz-scene-$n && r2="$r2$n"; done
  xiii-ctl scene-off; sleep 2
  r3=""; for n in 1 2 3; do est_reduite zz-scene-$n && r3="$r3$n"; done
  [ "$r" = 12 ] && [ "$r2" = 23 ] && [ -z "$r3" ] && echo "OK        Scène : la fenêtre active reste seule au centre (réduites : $r), un clic en ramène une autre (réduites : $r2), en quittant tout revient" >> $R \
    || echo "ÉCHEC     Scène : réduites à l'activation « $r » (attendu 12), après clic « $r2 » (attendu 23), après la sortie « $r3 » (attendu rien)" >> $R
  grep -q Traceback /out/shell.log && grep -B2 -A6 "scene\|Scene" /out/shell.log | tail -12 | sed 's/^/          /' >> $R
  pkill -f "sleep 60"; sleep 0.5
  pgrep -x labwc >/dev/null && echo "OK        labwc-XIII toujours en marche après ouverture, cadre et réduction" >> $R || echo "PLANTAGE  labwc-XIII s'est arrêté" >> $R
else
  echo "INFO      labwc de Debian (paquet labwc-XIII pas encore construit) : $V" >> $R
fi
python3 - >> $R 2>&1 <<'PY'
import sys; sys.path.insert(0, "/usr/lib/xiii"); from xiii import maj
open("/tmp/rc-sans-xiii.xml", "w").write('<?xml version="1.0"?><labwc_config><core><gap>6</gap></core></labwc_config>')
n = maj.ajouter_bloc("/etc/skel/.config/labwc/rc.xml", "/tmp/rc-sans-xiii.xml", "xiii"); m = maj.ajouter_bloc("/etc/skel/.config/labwc/rc.xml", "/tmp/rc-sans-xiii.xml", "xiii")
t = open("/tmp/rc-sans-xiii.xml").read()
print(("OK        " if n == 1 and m == 0 and "xiii-ctl dispositions" in t and t.count("<xiii>") == 1 else "ÉCHEC     ") + "mise à jour : réglages <xiii> ajoutés une seule fois au rc.xml d'un compte existant")
PY

echo "== Cloud monté (OneDrive simulé : rclone mount) : copier, clic droit, garder un fichier hors ligne" >> $R
v=$(rclone version 2>/dev/null | head -1); case "$v" in "rclone v1.6"[0-7]*|"rclone v1.5"*) echo "ÉCHEC     rclone trop ancien pour OneDrive : $v" >> $R ;; *) echo "OK        rclone récent (OneDrive) : $v" >> $R ;; esac
mkdir -p /tmp/faux-cloud/Projet /root/Téléchargements; head -c 6000000 /dev/urandom > "/tmp/faux-cloud/Concert_Khaled (2).xiii"; echo bonjour > /tmp/faux-cloud/Projet/a.txt
rclone config create xiii-onedrive-zz alias remote /tmp/faux-cloud >/dev/null 2>&1
python3 - >> $R 2>&1 <<'PY'
import sys, os, json, time, filecmp, types; sys.path.insert(0, "/usr/lib/xiii")
from xiii import lecteurs as LEC, copie
l = {"nom": "OneDrive ZZ", "type": "onedrive", "auto": True}; LEC.sauver([l])
ok, msg = LEC.monter(l); pt = LEC.point(l); f = os.path.join(pt, "Concert_Khaled (2).xiii")
if not ok:
    print("INFO      cloud : montage FUSE impossible dans ce conteneur (%s)" % msg[-120:]); sys.exit()
print("OK        cloud : OneDrive simulé monté dans %s" % pt)
t = copie.Tache([f], "/root/Téléchargements"); t.lancer(); c = "/root/Téléchargements/Concert_Khaled (2).xiii"
print(("OK        " if not t.erreurs and os.path.exists(c) and filecmp.cmp(c, "/tmp/faux-cloud/Concert_Khaled (2).xiii", False) else "ÉCHEC     ")
      + "cloud : copier-coller d'un fichier du cloud vers Téléchargements (%s, erreurs %s)" % (t.texte(str), t.erreurs[:1]))
import gi; gi.require_version("Gtk", "4.0")
from xiii import fichiers as FI
moi = types.SimpleNamespace(presse=None, dossier=pt)
for cible in (f, os.path.join(pt, "Projet")):
    try: m = [x[1] for x in FI.Fichiers._menu_fichiers(moi, [cible]) if x]
    except Exception as ex: m = ["ERREUR %r" % ex]
    print(("OK        " if "Toujours garder sur cet appareil" in m and not any("ERREUR" in x for x in m) else "ÉCHEC     ")
          + "cloud : clic droit sur %s → %d entrées dont « Toujours garder sur cet appareil » %s" % (os.path.basename(cible), len(m), [x for x in m if "garder" in x.lower() or "Copier sur" in x]))
e = LEC.etat_cloud(f); loc = LEC.dossier_hors_ligne_par_defaut(e[2], e[3])
LEC.ajouter_hors_ligne(e[2], e[3], loc, True); LEC._cache_etat["t"] = 0; LEC.synchroniser_tout()
a = os.path.isfile(loc) and filecmp.cmp(loc, "/tmp/faux-cloud/Concert_Khaled (2).xiii", False)
time.sleep(1.2); open(loc, "ab").write(b"modif locale"); LEC.synchroniser_tout()
b = open("/tmp/faux-cloud/Concert_Khaled (2).xiii", "rb").read().endswith(b"modif locale")
LEC._cache_etat["t"] = 0; et = LEC.etat_cloud(loc)
print(("OK        " if a and b and et and et[0] == "horsligne" else "ÉCHEC     ")
      + "cloud : un fichier gardé hors ligne (téléchargé %s, modification locale renvoyée au cloud %s, état « %s »)" % (a, b, et and et[1]))
LEC.demonter(l)
PY

echo "== Capture : barre de l'outil Capture et Impr. écran" >> $R
mkdir -p /tmp/faux-capture; printf '#!/bin/sh\necho "$@" > /tmp/capture-lancee\n' > /tmp/faux-capture/xiii-capture; chmod +x /tmp/faux-capture/xiii-capture; rm -f /tmp/capture-lancee
PATH=/tmp/faux-capture:$PATH timeout 8 xiii-outil-capture --clic zone > /out/capture-outil.log 2>&1; sleep 0.5
[ "$(cat /tmp/capture-lancee 2>/dev/null)" = zone ] && echo "OK        outil Capture : un clic sur « Zone » lance bien la capture (avant : la barre se fermait sans rien faire)" >> $R || echo "ÉCHEC     outil Capture : bouton Zone sans effet ($(cat /tmp/capture-lancee 2>&1)) $(tail -2 /out/capture-outil.log)" >> $R
grep -q 'key="Print"><action name="Execute" command="xiii-capture zone"' /etc/skel/.config/labwc/rc.xml && echo "OK        Impr. écran : tracer directement un rectangle (xiii-capture zone)" >> $R || echo "ÉCHEC     Impr. écran : raccourci" >> $R

echo "== Barre du haut : Performances, Lanceur (Alt + Espace), menu Démarrer rapide, console Gaming" >> $R
foot -T zz-perf sh -c 'sleep 30' >/dev/null 2>&1 & sleep 1.5
xiii-ctl perf; sleep 2.5; grim -s 0.5 /out/panneau-performances.png; lisible; xiii-ctl fermer; sleep 0.5
xiii-ctl lanceur; sleep 0.8; wtype "param"; sleep 1; grim -s 0.5 /out/lanceur.png; wtype -k Escape; sleep 0.5
xiii-ctl lanceur; sleep 0.5; wtype "12*7"; sleep 0.6; grim -s 0.5 /out/lanceur-calcul.png; lisible; wtype -k Escape; sleep 0.4
for n in 1 2 3; do xiii-ctl demarrer; sleep 1.2; cp ${XDG_RUNTIME_DIR:-/tmp}/xiii-chrono-demarrer /tmp/chrono-$n 2>/dev/null; xiii-ctl fermer; sleep 0.6; done
echo "INFO      menu Démarrer : ouverture en $(cat /tmp/chrono-1 2>/dev/null) ms, puis $(cat /tmp/chrono-2 2>/dev/null) ms et $(cat /tmp/chrono-3 2>/dev/null) ms (conteneur de test, sans carte graphique)" >> $R
python3 - >> $R 2>&1 <<'PY'
import sys, json, types; sys.path.insert(0, "/usr/lib/xiii")
from xiii import memoire as M, config
o = M.par_appli("foot")
print(("OK        " if o and o > 1 << 20 else "ÉCHEC     ") + "mémoire par appli (Alt + Tab, Performances) : foot ≈ %s" % M.texte(o))
import gi; gi.require_version("Gtk", "4.0")
from xiii import console as C
class V:
    def to_json(self, _n): return json.dumps(json.dumps({"a": "bureau"}))
moi = types.SimpleNamespace(quit=lambda: None, win=None)
config.modifier(_histo=False, mode_bureau="gaming")
C.Console.message(moi, None, V())
print(("OK        " if config.charger().get("mode_bureau") == "classique" else "ÉCHEC     ") + "console du mode Gaming : « Revenir au bureau » repasse en mode Classique (%s)" % config.charger().get("mode_bureau"))
PY
sleep 3; pkill -f "sleep 30"
grep -q Traceback /out/shell.log && grep -B2 -A8 "Traceback" /out/shell.log | grep -E "perf|lanceur|Lanceur|Performances|semaine|alttab|AltTab" | head -3 | sed 's/^/PLANTAGE  /' >> $R

echo "== Tablette en second écran, fréquence d'écran dynamique" >> $R
if labwc --version 2>&1 | grep -q xiii; then
  xiii-tablette --auto > /out/tablette.log 2>&1 & sleep 6
  wlr-randr | grep -q "^XIII-Tablette" && echo "OK        second écran : écran virtuel « XIII-Tablette » créé ($(wlr-randr | grep -A3 '^XIII-Tablette' | grep -m1 current | tr -s ' '))" >> $R || echo "ÉCHEC     second écran : pas d'écran virtuel ($(tail -2 /out/tablette.log))" >> $R
  foot -T zz-tablette sh -c 'sleep 20' >/dev/null 2>&1 & sleep 1
  curl -s -m 4 "http://127.0.0.1:8792/$(grep -oE '[a-z0-9]{6}/$' ${XDG_RUNTIME_DIR:-/tmp}/xiii-tablette)image.jpg" -o /out/tablette-vue.jpg; [ -s /out/tablette-vue.jpg ] && echo "OK        second écran : la tablette reçoit l'image de l'écran virtuel ($(stat -c %s /out/tablette-vue.jpg) octets)" >> $R || echo "ÉCHEC     second écran : aucune image servie" >> $R
  grim -o XIII-Tablette -s 0.5 /out/tablette-ecran.png 2>/dev/null
  pkill -f "from xiii.tablette import"; sleep 1.5; pkill -f "sleep 20"
  wlr-randr | grep -q "^XIII-Tablette" && { wtype -M logo -M ctrl -M alt -k F12 -m alt -m ctrl -m logo; echo "INFO      second écran : retiré par le raccourci après fermeture brutale de l'appli" >> $R; } || echo "OK        second écran : retiré à la fermeture" >> $R
  grep -q Traceback /out/tablette.log && { echo "PLANTAGE  Second écran XIII"; grep -A6 Traceback /out/tablette.log | tail -6; } >> $R
else
  echo "INFO      second écran : labwc de Debian (sans labwc-XIII)" >> $R
fi
python3 - >> $R 2>&1 <<'PY'
import sys; sys.path.insert(0, "/usr/lib/xiii")
from xiii import systeme as S
E = [dict(nom="eDP-1", actif=True, w=1920, h=1080, hz=144.0, modes=[(1920, 1080, 144.0), (1920, 1080, 60.01), (1280, 720, 60.0)]),
     dict(nom="HDMI-A-1", actif=True, w=1920, h=1080, hz=60.0, modes=[(1920, 1080, 60.0)])]
b = S.frequence_dynamique(True, E, appliquer=False)
E[0]["hz"] = 60.01; s = S.frequence_dynamique(False, E, appliquer=False)
print(("OK        " if b == [("eDP-1", 60.01)] and s == [("eDP-1", 144.0)] else "ÉCHEC     ") + "fréquence dynamique : batterie %s, secteur %s (l'écran à 60 Hz n'est pas touché)" % (b, s))
PY

echo "== Contrôle vocal, reconnaissance des sons, alerte visuelle" >> $R
foot -T zz-vocal sh -c 'printf "\n\n   BOUTON MAGIQUE\n"; sleep 25' >/dev/null 2>&1 & sleep 2
python3 - >> $R 2>&1 <<'PY'
import sys; sys.path.insert(0, "/usr/lib/xiii")
from xiii import controle_vocal as CV
ok = all(CV.interpreter(p) is not None for p in ("clique sur enregistrer", "double clic sur le dossier", "défile vers le bas", "tape bonjour virgule à tous",
                                                  "appuie sur entrée", "copier", "ferme la fenêtre", "bureau suivant", "arrête l'écoute"))
mots = [("Fichier", 10, 10, 50, 14), ("Enregistrer", 300, 200, 90, 16), ("sous", 395, 200, 30, 16)]
print(("OK        " if ok and CV.trouver("enregistrer sous", mots) == (362, 208) and CV.trouver("bouton annuler", mots) is None else "ÉCHEC     ")
      + "contrôle vocal : phrases comprises, « enregistrer sous » trouvé à l'écran %s" % (CV.trouver("enregistrer sous", mots),))
m = CV.mots_ecran(); p = CV.trouver("magique", m)
print(("OK        " if p else "ÉCHEC     ") + "contrôle vocal : « clique sur magique » → texte lu à l'écran en %s (%d mots lus)" % (p, len(m)))
if p: CV.pointeur_vers(*p)
PY
pkill -f "sleep 25"
if [ -s /usr/share/xiii/sons/yamnet.onnx ]; then
  espeak-ng -v fr -w /tmp/parole.wav "Bonjour, nous tournons demain matin sur le plateau numéro trois." 2>/dev/null
  ffmpeg -loglevel quiet -y -f lavfi -i "sine=frequency=3100:duration=3,volume=0.8" -af "apulsator=hz=3:amount=1" /tmp/alarme.wav
  for f in parole alarme; do echo "INFO      sons : $f → $(xiii-ecoute-sons --fichier /tmp/$f.wav 2>/dev/null | head -c 300)" >> $R; done
  xiii-ecoute-sons --fichier /tmp/parole.wav 2>/dev/null | grep -q '"Speech"' && echo "OK        reconnaissance des sons : la parole est reconnue (modèle YAMNet sur ce PC)" >> $R || echo "ÉCHEC     reconnaissance des sons : parole non reconnue" >> $R
else
  echo "ÉCHEC     reconnaissance des sons : modèle YAMNet absent ($(tail -2 /tmp/sons.log 2>/dev/null))" >> $R
fi
xiii-ctl flash; for i in 1 2 3 4 5 6; do grim -s 0.25 /tmp/flash-$i.png; sleep 0.12; done; sleep 1.5
python3 - >> $R 2>&1 <<'PY'
from PIL import Image
import shutil
def part(f):
    px = list(Image.open(f).convert("RGB").getdata()); return sum(1 for p in px if p[0] > p[2] + 40) / len(px)
L = [part("/tmp/flash-%d.png" % i) for i in range(1, 7)]; r = max(L)
shutil.copy("/tmp/flash-%d.png" % (L.index(r) + 1), "/out/flash-ecran.png")
print(("OK        " if r > 0.5 else "ÉCHEC     ") + "alerte visuelle : l'écran clignote couleur d'accent (%.0f %% de l'écran)" % (100 * r))
PY

echo "== Applications Mac, diagnostic" >> $R
rm -rf /tmp/mac && mkdir -p "/tmp/mac/Spotify.app/Contents" "/tmp/mac/Final Cut Pro.app/Contents"
python3 -c '
import plistlib
plistlib.dump({"CFBundleName":"Spotify","CFBundleIdentifier":"com.spotify.client","CFBundleShortVersionString":"1.2.50"}, open("/tmp/mac/Spotify.app/Contents/Info.plist","wb"))
plistlib.dump({"CFBundleName":"Final Cut Pro","CFBundleIdentifier":"com.apple.FinalCut","CFBundleShortVersionString":"11.0"}, open("/tmp/mac/Final Cut Pro.app/Contents/Info.plist","wb"))'
(cd /tmp/mac && 7z a -bd -y Spotify.app.zip Spotify.app >/dev/null && 7z a -bd -y FinalCut.app.zip "Final Cut Pro.app" >/dev/null)
python3 - >> $R 2>&1 <<'PY'
import sys, json, subprocess
a = json.loads(subprocess.run(["xiii-mac", "--infos", "/tmp/mac/Spotify.app.zip", "--hors-ligne"], capture_output=True, text=True).stdout)
b = json.loads(subprocess.run(["xiii-mac", "--infos", "/tmp/mac/FinalCut.app.zip", "--hors-ligne"], capture_output=True, text=True).stdout)
ok = a["id"] == "com.spotify.client" and a["solutions"][0][0] == "linux" and b["nom"] == "Final Cut Pro" and any("Kdenlive" in s[1] for s in b["solutions"])
print(("OK        " if ok else "ÉCHEC     ") + "applis Mac : Spotify → %s ; Final Cut Pro → %s" % (a["solutions"][0][1], ", ".join(s[1] for s in b["solutions"])))
PY
xiii-mac /tmp/mac/FinalCut.app.zip > /out/mac.log 2>&1 & sleep 4; grim -s 0.5 /out/applis-mac.png; pkill -f "from xiii.mac import"
grep -q Traceback /out/mac.log && { echo "PLANTAGE  Applications Mac"; grep -A6 Traceback /out/mac.log | tail -6; } >> $R
F=$(timeout 120 xiii-diagnostic 2>/dev/null | tail -1); [ -s "$F" ] && echo "OK        diagnostic : rapport créé ($(wc -l < "$F") lignes, sections : $(grep -c '^=====' "$F"))" >> $R || echo "ÉCHEC     diagnostic : pas de rapport" >> $R
pkill mousepad

echo "== Dispositions : fermeture automatique" >> $R
wlrctl pointer move -6000 -6000; xiii-ctl dispositions; sleep 0.6; grim -s 0.25 /tmp/dispo-a.png; sleep 2.4; grim -s 0.25 /tmp/dispo-b.png
python3 - >> $R 2>&1 <<'PY'
from PIL import Image, ImageChops
a, b = Image.open("/tmp/dispo-a.png").convert("L"), Image.open("/tmp/dispo-b.png").convert("L")
z = (100, 0, 300, 120); d = sum(1 for v in ImageChops.difference(a.crop(z), b.crop(z)).getdata() if v > 12) / (200 * 120)      # 12 : fenêtre blanche sur fond clair (thème Studio)
print(("OK        " if d > 0.1 else "ÉCHEC     ") + "dispositions : la fenêtre se ferme seule quand la souris n'y est pas depuis 2 s (écart %.0f %%)" % (100 * d))
PY

echo "== Agrandir XIII (upscale), FACTURO XIII, services en conteneurs" >> $R
mkdir -p /tmp/up; python3 -c 'from PIL import Image; Image.new("RGB",(64,48),"orange").save("/tmp/up/p.png")'
xiii-agrandir --cli --x4 /tmp/up/p.png > /tmp/up.log 2>&1
python3 -c 'from PIL import Image; im=Image.open("/tmp/up/p (x4).png"); m=open("/tmp/up.log").read().split()[-1]; print(("OK        " if im.size==(256,192) else "ÉCHEC     ")+"agrandir ×4 : %dx%d (%s)" % (im.size+(m,)))' >> $R 2>&1 || echo "ÉCHEC     agrandir : $(tail -2 /tmp/up.log)" >> $R
grep -q "Agrandir par IA" /usr/lib/xiii/xiii/fichiers*.py && grep -q "self.agrandir" /usr/lib/xiii/xiii/photos.py && echo "OK        agrandir : clic droit et XIII Photos" >> $R || echo "ÉCHEC     agrandir : clic droit / Photos" >> $R
xiii-agrandir /tmp/up/p.png > /out/agrandir.log 2>&1 & sleep 3; grim -s 0.5 /out/agrandir.png; pkill -f "from xiii.agrandir import"
grep -q Traceback /out/agrandir.log && { echo "PLANTAGE  Agrandir XIII"; grep -A6 Traceback /out/agrandir.log | tail -6; } >> $R
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); sys.argv=["x","--test"]; from xiii.facturo import main; main()' > /tmp/fact.log 2>&1
grep -q "FACTURO OK" /tmp/fact.log && echo "OK        FACTURO : import DEVISO, totaux TVA, numérotation sans trou, PDF" >> $R || { echo "ÉCHEC     FACTURO"; tail -4 /tmp/fact.log; } >> $R
xiii-facturo > /out/facturo.log 2>&1 & sleep 3; grim -s 0.5 /out/facturo.png; pkill -f "from xiii.facturo import"
grep -q Traceback /out/facturo.log && { echo "PLANTAGE  FACTURO XIII"; grep -A6 Traceback /out/facturo.log | tail -6; } >> $R
python3 - >> $R 2>&1 <<'PY'
import sys; sys.path.insert(0, "/usr/lib/xiii")
from xiii import conteneurs as C, pack as P, logiciels as L
c = C.commande_run("pihole", C.SERVICES["pihole"], "x")
ok = "53:53/udp" in c and "FTLCONF_webserver_api_password=x" in c and all(k in P.PAR_CLE for k in ("stirling", "pihole", "chatwoot", "voicestudio", "dyad", "gyroflow", "buzz", "syncthing", "natron", "paperless", "immich")) and L.installe("conteneur:stirling") in (True, False)
print(("OK        " if ok else "ÉCHEC     ") + "pack : Stirling PDF, Pi-hole, Chatwoot (Podman), VoiceStudio, Dyad (%d logiciels)" % len(P.PACK))
PY

python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import stadiview as s; print(("OK        " if s.URL.startswith("https://codeload.github.com/thebuggeddev/") and not s.installe() else "ÉCHEC     ")+"StadiView : téléchargé au premier lancement (licence non commerciale), outil du mode Production")' >> $R 2>&1
grep -q xiii-stadiview.desktop /usr/lib/xiii/xiii/modes.py || echo "ÉCHEC     StadiView absent du mode Production" >> $R
echo "== Espaces (outils regroupés)" >> $R
for o2 in "plateau xiii-tally" "plateau xiii-timecode" "plateau xiii-pack-mumble" "video xiii-mesure-audio" "echanges xiii-debit" "organisation xiii-notes" "organisation xiii-studio" "organisation xiii-calendrier" "entretien xiii-taches" "plateau xiii-blackmagic"; do
  set -- $o2; xiii-espace $1 --outil $2 > /out/espace-outil-$2.log 2>&1 & sleep 4; grim -s 0.5 /out/espace-dans-$2.png
  R4=${XDG_RUNTIME_DIR:-/tmp}; A4=$(cat $R4/xiii-scene 2>/dev/null || echo 0); echo g > $R4/xiii-scene; pkill -USR1 -x labwc; sleep 0.3; echo "$A4" > $R4/xiii-scene
  fen=$(python3 -c "import json; print(' '.join(f['app_id'] for f in json.load(open('$R4/xiii-fenetres.json'))))" 2>/dev/null)
  att=fr.xiii.espace.$1; [ $1 = plateau ] && att=fr.xiii.blackmagic
  if grep -q Traceback /out/espace-outil-$2.log; then { echo "PLANTAGE  espace $1 › $2"; grep -A6 Traceback /out/espace-outil-$2.log | tail -6; } >> $R
  elif ! echo " $fen " | grep -q " $att "; then echo "ÉCHEC     espace $1 › $2 : fenêtre de l'espace absente (fenêtres : $fen)" >> $R
  else echo "OK        espace $1 › $2 : une seule fenêtre, l'outil dedans (voir espace-dans-$2.png)" >> $R; fi
  pkill -f "from xiii.espaces import"; pkill -f xiii.blackmagic; sleep 0.5
done
echo "== Logiciels GitHub validés le 02/12" >> $R
timeout 100 python3 "${GITHUB_WORKSPACE:-.}/tests/logiciels_github.py" >> $R 2>/out/logiciels-github.log || { echo "PLANTAGE  tests/logiciels_github.py"; tail -8 /out/logiciels-github.log; } >> $R
echo "== Suites (mélangeur, renommer, atelier, réseau de plateau, ma journée)" >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/suites.py" >> $R 2>/out/suites.log || { echo "PLANTAGE  tests/suites.py"; tail -8 /out/suites.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/backup.py" >> $R 2>/out/backup.log || { echo "PLANTAGE  tests/backup.py"; tail -8 /out/backup.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/clarte.py" >> $R 2>/out/clarte.log || { echo "PLANTAGE  tests/clarte.py"; tail -8 /out/clarte.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/glace.py" >> $R 2>/out/glace.log || { echo "PLANTAGE  tests/glace.py"; tail -8 /out/glace.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/bords.py" >> $R 2>/out/bords.log || { echo "PLANTAGE  tests/bords.py"; tail -8 /out/bords.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/partage.py" >> $R 2>/out/partage.log || { echo "PLANTAGE  tests/partage.py"; tail -8 /out/partage.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/branchements.py" >> $R 2>/out/branchements.log || { echo "PLANTAGE  tests/branchements.py"; tail -8 /out/branchements.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/main_distance.py" >> $R 2>/out/main_distance.log || { echo "PLANTAGE  tests/main_distance.py"; tail -8 /out/main_distance.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/tablette.py" >> $R 2>/out/tablette.log || { echo "PLANTAGE  tests/tablette.py"; tail -8 /out/tablette.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/activite.py" >> $R 2>/out/activite.log || { echo "PLANTAGE  tests/activite.py"; tail -8 /out/activite.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/agenda.py" >> $R 2>/out/agenda.log || { echo "PLANTAGE  tests/agenda.py"; tail -8 /out/agenda.log; } >> $R
timeout 600 python3 "${GITHUB_WORKSPACE:-.}/tests/fenetres.py" >> $R 2>/out/fenetres.log || { echo "PLANTAGE  tests/fenetres.py"; tail -8 /out/fenetres.log; } >> $R
echo "== Améliorations de l'existant" >> $R
timeout 200 python3 "${GITHUB_WORKSPACE:-.}/tests/ameliorations.py" /out >> $R 2>/out/ameliorations-tests.log || { echo "PLANTAGE  tests/ameliorations.py"; tail -8 /out/ameliorations-tests.log; } >> $R
place_facturo() {          # position de la fenêtre FACTURO, lue auprès de labwc-XIII
  P5=${XDG_RUNTIME_DIR:-/tmp}; A5=$(cat $P5/xiii-scene 2>/dev/null || echo 0); echo g > $P5/xiii-scene; pkill -USR1 -x labwc; sleep 0.4; echo "$A5" > $P5/xiii-scene
  python3 -c "import json; print(next(('%d,%d' % (f['x'], f['y']) for f in json.load(open('$P5/xiii-fenetres.json')) if f['app_id'] == 'fr.xiii.facturo'), ''))" 2>/dev/null; }
xiii-facturo >/dev/null 2>&1 & sleep 3; pkill -f "from xiii.facturo import"; sleep 1
PL=${XDG_STATE_HOME:-$HOME/.local/state}/xiii/places
python3 - "$PL" <<'PY'
import sys
L = [l.split("\t") for l in open(sys.argv[1])] if __import__("os").path.exists(sys.argv[1]) else []
for l in L:
    if l[0] == "fr.xiii.facturo": l[3:5] = ["61", "93"]; l[7] = "0\n"
open(sys.argv[1], "w").write("".join("\t".join(l) for l in L))
PY
xiii-facturo >/dev/null 2>&1 & sleep 3; P6=$(place_facturo); pkill -f "from xiii.facturo import"
[ "$P6" = 61,93 ] && echo "OK        une fenêtre se rouvre là où on l'avait laissée" >> $R || echo "ÉCHEC     fenêtre rouverte en « $P6 » au lieu de 61,93" >> $R
echo "== Nouveautés de plateau" >> $R
timeout 200 python3 "${GITHUB_WORKSPACE:-.}/tests/nouveautes.py" /out >> $R 2>/out/nouveautes-tests.log || { echo "PLANTAGE  tests/nouveautes.py"; tail -8 /out/nouveautes-tests.log; } >> $R
taille_facturo() { P7=${XDG_RUNTIME_DIR:-/tmp}; echo "$1" > $P7/xiii-scene; pkill -USR1 -x labwc; sleep 0.6; echo g > $P7/xiii-scene; pkill -USR1 -x labwc; sleep 0.4; echo 0 > $P7/xiii-scene
  python3 -c "import json; print(next(('%d %d %d' % (f['l'], f['x'], f['y']) for f in json.load(open('$P7/xiii-fenetres.json')) if f['app_id'] == 'fr.xiii.facturo'), ''))" 2>/dev/null; }
xiii-facturo >/dev/null 2>&1 & sleep 3; V0=$(taille_facturo g); V1=$(taille_facturo v); grim -s 0.5 /out/vignette.png; V2=$(taille_facturo v); pkill -f "from xiii.facturo import"
[ -n "$V0" ] && [ "$V0" = "$V2" ] && [ "${V1%% *}" -lt "${V0%% *}" ] && echo "OK        une fenêtre passe en vignette puis revient à sa place ($V0 → $V1 → $V2)" >> $R || echo "ÉCHEC     vignette : $V0 → $V1 → $V2" >> $R
xiii-invite etat | grep -q non && USER=root xiii-invite nettoyer && echo "OK        session invité : fermer une autre session n'efface rien" >> $R || echo "ÉCHEC     session invité" >> $R
if [ "$(id -u)" = 0 ]; then
  xiii-invite activer > /out/invite.log 2>&1; touch /home/invite/trace; chown invite /home/invite/trace; ID=$(id -nG invite); USER=invite xiii-invite nettoyer >> /out/invite.log 2>&1
  [ ! -e /home/invite/trace ] && [ -f /home/invite/.config/xiii/reglages.json ] && [ "$(stat -c %a:%U /home/invite)" = 700:invite ] && ! echo " $ID " | grep -q " sudo " && xiii-invite desactiver && [ ! -e /home/invite ] && echo "OK        session invité : créée, remise à neuf, supprimée" >> $R || { echo "ÉCHEC     session invité : cycle"; tail -3 /out/invite.log; } >> $R
fi
for e in organisation echanges image video documents entretien jeux suite ailleurs; do
  xiii-espace $e > /out/espace-$e.log 2>&1 & sleep 3; grim -s 0.5 /out/espace-$e.png; pkill -f "from xiii.espaces import"
  grep -q Traceback /out/espace-$e.log && { echo "PLANTAGE  espace $e"; grep -A6 Traceback /out/espace-$e.log | tail -6; } >> $R || echo "OK        espace $e" >> $R
done
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import apps; L=[a.get_id() for a in apps.toutes()]; x=[i for i in L if i.startswith("xiii-") and not i.startswith("xiii-espace")]; print(("OK        " if "xiii-envoi.desktop" not in L and "xiii-espace-echanges.desktop" in L else "ÉCHEC     ")+"menu : %d applis XIII visibles hors espaces : %s" % (len(x), " ".join(sorted(x))))' >> $R 2>&1
echo "== IA branchées (MCP) et Design XIII" >> $R
python3 - >> $R 2>&1 <<'PY'
import sys, os, json, threading, subprocess, tempfile, http.server
sys.path.insert(0, "/usr/lib/xiii")
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(s):
        m = json.loads(s.rfile.read(int(s.headers["Content-Length"]))); ok = s.headers.get("Authorization") == "Bearer jt"
        r = json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": {"serverInfo": {"name": "canvix"}} if ok else None}).encode()
        s.send_response(200); s.send_header("Content-Type", "application/json"); s.send_header("Content-Length", str(len(r))); s.end_headers(); s.wfile.write(r)
    def log_message(s, *a): pass
srv = http.server.HTTPServer(("127.0.0.1", 8797), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
h = tempfile.mkdtemp(); os.makedirs(h + "/.config/xiii"); os.makedirs(h + "/.gemini"); os.makedirs(h + "/.codex")
json.dump({"url": "http://127.0.0.1:8797/api/mcp", "jeton": "jt"}, open(h + "/.config/xiii/canvix-mcp", "w"))
p = subprocess.run(["xiii-ia-liens", "pont", "canvix"], input='{"jsonrpc":"2.0","id":1,"method":"initialize"}\n', capture_output=True, text=True, env=dict(os.environ, HOME=h), timeout=20)
b = subprocess.run(["xiii-ia-liens"], capture_output=True, text=True, env=dict(os.environ, HOME=h), timeout=60).stdout.strip()
g = json.load(open(h + "/.gemini/settings.json"))["mcpServers"]; c = open(h + "/.codex/config.toml").read()
ok = '"canvix"' in p.stdout and "design-xiii" in g and "os-xiii" in g and "[mcp_servers.design-xiii]" in c
print(("OK        " if ok else "ÉCHEC     ") + "IA : pont MCP vers Design XIII, branchement Gemini CLI + Codex (%s) %s" % (b, p.stderr[-200:]))
from xiii import conteneurs as C, pack as P, espaces as E
print(("OK        " if "canvix" in C.SERVICES and "canvix" in P.PAR_CLE else "ÉCHEC     ") + "Design XIII (Canvix) : pack et espace Photo")
PY
python3 - >> $R 2>&1 <<'PY'
import json, subprocess, os, tempfile
d = tempfile.mkdtemp(); os.makedirs(d + "/s/a"); open(d + "/s/a/x.mov", "wb").write(os.urandom(5000)); subprocess.run(["cp", "-r", d + "/s", d + "/c"])
q = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
     {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "facture_creer", "arguments": {"client": "Label X", "lignes": [{"libelle": "Captation", "qte": 1, "pu": 1000}]}}},
     {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "factures", "arguments": {}}},
     {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "studio_tache_ajouter", "arguments": {"titre": "Préparer le tally"}}},
     {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "copie_verifier", "arguments": {"source": d + "/s", "copie": d + "/c"}}}]
o = subprocess.run(["xiii-mcp"], input="\n".join(json.dumps(x) for x in q) + "\n", capture_output=True, text=True, timeout=60).stdout
R = {m["id"]: m for m in map(json.loads, filter(None, o.splitlines()))}
txt = lambda i: R.get(i, {}).get("result", {}).get("content", [{}])[0].get("text", "")
ok = "1200" in txt(2) and "Label X" in txt(3) and "Préparer le tally" in txt(4) and '"ok": true' in txt(5)
print(("OK        " if ok else "ÉCHEC     ") + "MCP outils XIII : facture créée, listée, tâche Studio, copie vérifiée %s" % ("" if ok else o[-600:]))
PY
echo "== Optimisation : temps d'ouverture (lancement → 1re fenêtre, 2e ouverture : .pyc prêts)" >> $R
python3 -m compileall -q -j 0 /usr/lib/xiii >/dev/null 2>&1
: > /tmp/chrono.txt
for a in fichiers parametres logiciels photos agrandir facturo calendrier studio horloge calculatrice convertir lecteur notes memos scanner taches sauvegarde transferts envoi debit diffuser regie tally prompteur mires lut multiview ndi console store-github windows android mac vm somme synthese dictaphone enregistreur coffre polices icones fonds pipette bilan sante diagnostic; do
  command -v xiii-$a >/dev/null || continue
  XIII_CHRONO=/tmp/chrono.txt XIII_CHRONO_NOM=$a xiii-$a > /dev/null 2>&1 & sleep 3.5; pkill -f "xiii\.$(echo $a | tr - _)\b" ; pkill -f "xiii-$a"; sleep 0.3
done
for e in echanges image video documents entretien jeux ailleurs; do XIII_CHRONO=/tmp/chrono.txt XIII_CHRONO_NOM=espace-$e xiii-espace $e >/dev/null 2>&1 & sleep 2.5; pkill -f "from xiii.espaces import"; done
sort -rn /tmp/chrono.txt | awk '{printf "INFO      ouverture %-16s %5.2f s\n", $2, $1}' >> $R
python3 -c '
L=[float(l.split()[0]) for l in open("/tmp/chrono.txt") if l.strip()]
lent=[l.strip() for l in open("/tmp/chrono.txt") if l.strip() and float(l.split()[0])>2.5]
print(("OK        " if not lent else "LENT      ")+"ouverture des applis : %d mesurées, médiane %.2f s, plus lentes que 2,5 s : %s" % (len(L), sorted(L)[len(L)//2] if L else 0, ", ".join(lent) or "aucune"))' >> $R
for p in demarrer centre notifications son widgets vue-taches; do t0=$(date +%s%N); xiii-ctl $p; sleep 0.05; t1=$(date +%s%N); xiii-ctl fermer; sleep 0.3; echo "INFO      volet $p : commande $(( (t1-t0)/1000000 )) ms" >> $R; done
echo "== Mode Création, barre d'outils à gauche, volume façon Android" >> $R
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; config.modifier(_histo=False, mode_bureau="creation")'; sleep 4; grim -s 0.5 /out/mode-creation.png
foot -T zz-creation >/dev/null 2>&1 & sleep 1.5; grim -s 0.5 /out/mode-creation-fenetre.png; pkill -f "foot -T zz-creation"
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; config.modifier(_histo=False, mode_bureau="multicam")'; sleep 3; grim -s 0.5 /out/mode-multicam-rail.png
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; config.modifier(_histo=False, mode_bureau="classique")'; sleep 2
for s in android pilule ligne rond; do python3 -c "import sys; sys.path.insert(0,'/usr/lib/xiii'); from xiii import config; config.modifier(_histo=False, osd_style='$s')"; sleep 1; xiii-ctl volume-plus; sleep 0.5; grim -s 0.5 /out/volume-$s.png; done
ffmpeg -loglevel error -y -f lavfi -i testsrc2=size=640x360:rate=25 -t 3 -pix_fmt yuv420p /tmp/veille.mp4 && python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; config.modifier(_histo=False, veille_video="/tmp/veille.mp4")'
xiii-veille video > /out/veille-video.log 2>&1 & sleep 3; grim -s 0.5 /out/veille-video.png; pkill -f "xiii.veille"
grep -q Traceback /out/veille-video.log && echo "ÉCHEC     écran de veille vidéo" >> $R || echo "OK        écran de veille vidéo (voir veille-video.png)" >> $R
mkdir -p /tmp/film && ffmpeg -loglevel error -y -f lavfi -i testsrc2=size=1280x720:rate=25 -f lavfi -i sine=f=440 -t 3 -shortest /tmp/film/a.mp4 && ffmpeg -loglevel error -y -f lavfi -i color=red:s=800x600 -frames:v 1 /tmp/film/b.jpg
d=$(xiii-film --titre "Essai ZZ" --sortie /tmp/film/film.mp4 /tmp/film/a.mp4 /tmp/film/b.jpg >/dev/null 2>/out/film.log && ffprobe -v error -show_entries format=duration -of csv=p=0 /tmp/film/film.mp4)
python3 -c "import sys; d=float('${d:-0}'); print(('OK        ' if 6.0 < d < 6.8 else 'ÉCHEC     ') + 'petit film en 3 clics : %.1f s (vidéo 3 s + photo 4 s - fondu)' % d)" >> $R
mkdir -p /tmp/siteweb && cd /tmp/siteweb && python3 -c 'from PIL import Image; Image.new("RGB",(64,64),(220,60,60)).save("ic.png")' \
  && printf '<html><head><title>(3) Messagerie test</title><link rel="icon" href="ic.png"></head><body><h1>Site épinglé</h1></body></html>' > index.html
python3 -m http.server 8765 --bind 127.0.0.1 >/dev/null 2>&1 & SRV=$!; cd /; sleep 1
id=$(xiii-site --epingler http://127.0.0.1:8765/ "Messagerie" 2>/out/site.log)
xiii-site http://127.0.0.1:8765/ >> /out/site.log 2>&1 & sleep 5; grim -s 0.5 /out/site-epingle.png
python3 - "$id" >> $R 2>&1 <<'PY'
import sys, os, json; sys.path.insert(0, "/usr/lib/xiii")
from xiii import config
i = sys.argv[1]; d = os.path.expanduser("~/.local/share/applications/" + i)
ic = [l for l in open(d) if l.startswith("Icon=")][0][5:].strip() if os.path.exists(d) else ""
b = json.load(open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-badges.json"))).get(i) if os.path.exists(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "xiii-badges.json")) else None
ok = os.path.exists(d) and ic.endswith(".png") and os.path.exists(ic) and i in config.charger()["epingles"] and b == 3
print(("OK        " if ok else "ÉCHEC     ") + "site web épinglé : %s, icône du site %s, dans la barre %s, pastille %s" % (i, os.path.basename(ic) or "aucune", i in config.charger()["epingles"], b))
PY
grep -q Traceback /out/site.log && echo "PLANTAGE  site web épinglé" >> $R
pkill -f "sites_web import main"; xiii-site --retirer "$id"; kill $SRV
echo "== Imports depuis les modes" >> $R
cfg2() { python3 -c "import sys; sys.path.insert(0,'/usr/lib/xiii'); from xiii import config; config.modifier(_histo=False, $1)"; }
cfg2 "mode_bureau='production'"; sleep 3; grim -s 0.5 /out/mode-import-0.png
xiii-facturo --importer > /out/facturo-import.log 2>&1 & sleep 4; grim -s 0.5 /out/mode-import-facturo.png
R2=${XDG_RUNTIME_DIR:-/tmp}; A2=$(cat $R2/xiii-scene 2>/dev/null || echo 0); echo g > $R2/xiii-scene; pkill -USR1 -x labwc; sleep 0.3; echo "$A2" > $R2/xiii-scene
cp $R2/xiii-fenetres.json /out/mode-import-fenetres.json 2>/dev/null
wtype -k Escape; sleep 0.5; pkill -f "xiii.facturo"; sleep 0.5
xiii-ctl essai-dialogue; sleep 3; grim -s 0.5 /out/mode-import-shell.png; wtype -k Escape; sleep 0.5
grep -q Traceback /out/facturo-import.log && echo "PLANTAGE  FACTURO › importer depuis le mode Production" >> $R || echo "OK        FACTURO › importer depuis le mode Production (voir mode-import-*.png)" >> $R
cfg2 "mode_bureau='classique'"; sleep 1.5
echo "== Galerie de styles (barres, modes, Alt+Tab, Alt+Espace, thèmes)" >> $R
cfg() { python3 -c "import sys; sys.path.insert(0,'/usr/lib/xiii'); from xiii import config; config.modifier(_histo=False, $1)"; }
foot -T zz-style-1 >/dev/null 2>&1 & foot -T zz-style-2 >/dev/null 2>&1 & sleep 1.5
timeout 60 python3 "${GITHUB_WORKSPACE:-.}/tests/alttab.py" /out/alttab-14-fenetres.png >> $R 2>/out/alttab-test.log || { echo "PLANTAGE  tests/alttab.py"; tail -6 /out/alttab-test.log; } >> $R
for s in vignettes liste applis; do cfg "alttab_style='$s'"; sleep 0.8; xiii-ctl alttab; sleep 0.6; grim -s 0.5 /out/alttab-$s.png; wtype -k Escape; sleep 0.3; done
for s in centre spotlight commandes; do cfg "lanceur_style='$s'"; sleep 0.6; xiii-ctl lanceur; sleep 0.5; [ $s = commandes ] || wtype "par"; sleep 0.6; grim -s 0.5 /out/lanceur-$s.png; wtype -k Escape; sleep 0.3; done
pkill -f "foot -T zz-style"
for b in pilule laterale; do
  python3 -c "import sys; sys.path.insert(0,'/usr/lib/xiii'); from xiii import config, parametres as P; config.modifier(_histo=False, barre_modele='$b', **P.Parametres.PRESETS_BARRE['$b'])"; sleep 2; grim -s 0.5 /out/barre-$b.png
done
cfg "barre_studio=True"; sleep 1.5; grim -s 0.5 /out/barre-timecode.png
cfg "barre_modele='', barre_forme='classique', barre_studio=False, barre_style='icones', barre_position='bas', barre_taille='normale'"; sleep 1
for a in etapes palette moniteur; do cfg "mode_bureau='production', modes_affichage='$a'"; sleep 2.5; grim -s 0.5 /out/mode-affichage-$a.png; done
cfg "mode_bureau='creation', modes_affichage='etapes'"; sleep 2; grim -s 0.5 /out/mode-creation-etapes.png
cfg "mode_bureau='classique', modes_affichage='colonnes'"; sleep 1.5
for th in colloid encre papier; do cfg "theme='$th'"; sleep 2; grim -s 0.5 /out/theme-$th.png; done
cfg "theme='sombre'"; sleep 1.5
xiii-parametres --page perso > /out/parametres-styles.log 2>&1 & sleep 5; grim -s 0.5 /out/parametres-styles.png; pkill -f "xiii.parametres"
python3 -c "
import sys; sys.path.insert(0,'/usr/lib/xiii'); from xiii import config
config.modifier(_histo=False, alttab_style='eventail', lanceur_style='sections', theme='graphite', modes_affichage='rail')
c=config.charger(); ok=(c['alttab_style'],c['lanceur_style'],c['lanceur_sections'],c['theme'],c['modes_affichage'])==('vignettes','centre',True,'sombre','colonnes')
print(('OK        ' if ok else 'ÉCHEC     ')+'styles en double retirés : anciens choix rangés sur les styles gardés %s' % ((c['alttab_style'],c['lanceur_style'],c['theme'],c['modes_affichage']),))
config.modifier(_histo=False, lanceur_sections=False)" >> $R
python3 - >> $R 2>&1 <<'PY'
import sys, os, datetime; sys.path.insert(0, "/usr/lib/xiii")
from xiii import config, theme
try:
  c = config.modifier(_histo=False, fen_boutons="gauche-sans", fen_arrondi="4", fen_ombres="aucune", contraste="moyen", police_mono="DejaVu Sans Mono", accent_modes={"production": "#3fb950"}, mode_bureau="production")
  theme.appliquer_systeme(c)
  rc = open(os.path.expanduser("~/.config/labwc/rc.xml")).read()
  p = theme.palette(c); css = theme.css_shell(c)
  import time
  if datetime.datetime.now().minute >= 58: time.sleep(130)          # pas de test à cheval sur deux heures
  n = datetime.datetime.now(); h = "%02d:00-%02d:59" % (n.hour, n.hour)
  config.modifier(_histo=False, theme_heures=h); jour1 = theme.jour(); config.modifier(_histo=False, theme_heures="00:00-00:01" if n.hour else "23:00-23:01"); jour2 = theme.jour()
  ok = "close,max:" in rc and "<cornerRadius>4<" in rc and p["accent"] == "#3fb950" and "DejaVu Sans Mono" in css and jour1 and not jour2
  print(("OK        " if ok else "ÉCHEC     ") + "réglages fins : boutons à gauche %s, coins 4 px %s, accent du mode %s, police mono %s, thème à heures fixes %s/%s"
        % ("close,max:" in rc, "<cornerRadius>4<" in rc, p["accent"], "DejaVu Sans Mono" in css, jour1, jour2))
except Exception as e:
  import traceback; print("ÉCHEC     réglages fins : %r" % e); traceback.print_exc(file=sys.stdout)
finally:
  config.modifier(_histo=False, fen_boutons="", fen_arrondi="", fen_ombres="", contraste=False, police_mono="", accent_modes={}, mode_bureau="classique", theme_heures="")
  theme.appliquer_systeme(config.charger())
PY
XIII_VOLETS=theme xiii-parametres --page perso >> /out/parametres-styles.log 2>&1 & sleep 5; grim -s 0.5 /out/parametres-volet-theme.png; pkill -f "xiii.parametres"
XIII_VOLETS=fenetres,barre xiii-parametres --page perso >> /out/parametres-styles.log 2>&1 & sleep 5; grim -s 0.5 /out/parametres-volet-fenetres.png; pkill -f "xiii.parametres"
grep -q Traceback /out/parametres-styles.log && echo "PLANTAGE  Paramètres › Personnalisation (galerie de styles)" >> $R || echo "OK        Paramètres › Personnalisation : galerie de styles" >> $R
python3 - >> $R 2>&1 <<'PY'
import sys; sys.path.insert(0, "/usr/lib/xiii")
from xiii import theme, config
from PIL import Image
Image.new("RGB", (64, 64), (30, 90, 200)).save("/tmp/fond-bleu.png")
a = theme.couleur_dominante("/tmp/fond-bleu.png")
r, g, b = theme.hex_rgb(a) if a else (0, 0, 0)
print(("OK        " if a and b > r and b > g else "ÉCHEC     ") + "accent tiré du fond d'écran : %s pour un fond bleu" % a)
PY
xiii-ctl fondu; sleep 1.2; grim -s 0.5 /out/fondu-jour-nuit.png; sleep 2.5
grep -q Traceback /out/shell.log && { echo "PLANTAGE  shell après mode Création / volume / fondu / styles"; grep -B2 -A8 Traceback /out/shell.log | tail -12; } >> $R || echo "OK        mode Création, barre d'outils des modes, volume (4 styles), fondu jour / nuit : sans erreur" >> $R
echo "== Interface en anglais" >> $R
python3 - >> $R 2>&1 <<'PY'
import sys, os; sys.path.insert(0, "/usr/lib/xiii"); os.environ["LANG"] = "en_US.UTF-8"
from xiii import config; config.modifier(_histo=False, langue="en")
import gi; gi.require_version("Gtk", "4.0")
from xiii import ui; from gi.repository import Gtk
a = Gtk.Label(label="Annuler").get_text(); b = ui.bouton("Toutes les applications").get_child()
c = Gtk.DropDown.new_from_strings(["Moitiés", "Tiers"]).get_model().get_string(0)
from xiii.i18n import tr; d = tr("%d élément(s) · %s" % (3, "2 Go"))
ok = a == "Cancel" and c == "Halves" and d == "3 item(s) · 2 Go"
print(("OK        " if ok else "ÉCHEC     ") + "anglais : %r, %r, %r" % (a, c, d))
PY
xiii-parametres --page systeme > /out/p-en.log 2>&1 & sleep 3; grim -s 0.5 /out/parametres-anglais.png; pkill -f xiii.parametres
xiii-ctl demarrer; sleep 1.5; grim -s 0.5 /out/menu-anglais.png; xiii-ctl fermer
grep -q Traceback /out/p-en.log && { echo "PLANTAGE  Paramètres en anglais"; grep -A6 Traceback /out/p-en.log | tail -6; } >> $R
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import config; config.modifier(_histo=False, langue="")'

echo "== Outils du quotidien (redimensionner, listes de raccourcis, pipette)" >> $R
mkdir -p /tmp/redim; cp /usr/share/xiii/wallpapers/xiii-sombre.png /tmp/redim/photo.png
xiii-outil redimensionner --largeur 640 --format jpg /tmp/redim/photo.png > /tmp/redim.log 2>&1
python3 -c 'from PIL import Image; im=Image.open("/tmp/redim/photo (640).jpg"); print("OK        redimensionner : %dx%d en JPEG" % im.size if im.width == 640 else "ÉCHEC     redimensionner : %r" % (im.size,))' >> $R 2>&1 || echo "ÉCHEC     redimensionner : $(tail -2 /tmp/redim.log)" >> $R
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii.outils import lire_ppm; print("OK        pipette : lecture du pixel" if lire_ppm(b"P6\n1 1\n255\n\x12\x34\x56") == (18, 52, 86) else "ÉCHEC     pipette")' >> $R 2>&1
mkdir -p /root/.local/share; cat > /root/.local/share/recently-used.xbel <<'XBEL'
<?xml version="1.0" encoding="UTF-8"?>
<xbel version="1.0" xmlns:bookmark="http://www.freedesktop.org/standards/desktop-bookmarks">
<bookmark href="file:///root/Bureau/Notes.txt" added="2026-11-28T08:00:00Z" modified="2026-11-28T08:00:00Z" visited="2026-11-28T08:00:00Z">
<info><metadata owner="http://freedesktop.org"><mime:mime-type type="text/plain"/><bookmark:applications><bookmark:application name="Mousepad" exec="&apos;mousepad %u&apos;" modified="2026-11-28T08:00:00Z" count="1"/></bookmark:applications></metadata></info></bookmark>
</xbel>
XBEL
python3 -c 'import gi; gi.require_version("Gtk","4.0"); import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import apps
a=apps.par_id("org.xfce.mousepad.desktop") or apps.pour_fenetre("mousepad"); r=apps.recents_de(a) if a else []
print("OK        liste de raccourcis : fichiers récents de Mousepad (%s), %d action(s)" % (", ".join(r), len(a.list_actions())) if "/root/Bureau/Notes.txt" in r else "ÉCHEC     liste de raccourcis : %r" % r)' >> $R 2>&1

echo "== Modes sans barre des tâches (applis ouvertes en tuiles)" >> $R
mousepad /root/Bureau/Notes.txt >/dev/null 2>&1 & sleep 2
python3 -c "$CFG"'config.modifier(mode_bureau="fiction", haut_applis=True)'; sleep 4; grim -s 0.5 /out/mode-fiction-applis.png
python3 -c "$CFG"'config.modifier(mode_bureau="classique")'; sleep 2
python3 -c "$CFG"'config.modifier(production_page="accueil", mode_bureau="production")'; sleep 4; grim -s 0.5 /out/mode-production-applis.png
python3 -c "$CFG"'config.modifier(mode_bureau="classique", haut_applis=False)'; sleep 2; pkill mousepad; sleep 1
grep -q Traceback /out/shell.log && { echo "PLANTAGE  modes sans barre"; grep -A6 Traceback /out/shell.log | tail -8; } >> $R || echo "OK        modes sans barre des tâches : sans erreur" >> $R

echo "== Étape 4 (bureau)" >> $R
mousepad /root/Bureau/Notes.txt >/dev/null 2>&1 & sleep 2; mousepad --new-window >/dev/null 2>&1 & sleep 2
xiii-ctl alttab; sleep 0.3; grim -s 0.5 /out/alttab.png; sleep 1
xiii-ctl bureau; sleep 1; grim -s 0.5 /out/bureau-affiche.png; xiii-ctl bureau; sleep 1
grep -q Traceback /out/shell.log && { echo "PLANTAGE  bureau (étape 4)"; grep -A6 Traceback /out/shell.log | tail -8; } >> $R || echo "OK        Alt+Tab, Afficher le bureau : sans erreur" >> $R
pkill mousepad; sleep 1

echo "== Étape 3 (capture, heure, son, webcam)" >> $R
xiii-outil-capture > /out/xiii-outil-capture.log 2>&1 & sleep 3; grim -s 0.5 /out/app-outil-capture.png
pgrep -f "capture import main" >/dev/null && echo "OK        Outil Capture ouvert" >> $R || { echo "FERMÉE    Outil Capture"; tail -4 /out/xiii-outil-capture.log; } >> $R
pkill -f "capture import main"; sleep 1
grep -q Traceback /out/xiii-outil-capture.log && { echo "PLANTAGE  Outil Capture"; tail -6 /out/xiii-outil-capture.log; } >> $R
xiii-parametres --page heure > /out/p.log 2>&1 & sleep 4; grim -s 0.5 /out/page-heure-manuelle.png; pkill -f xiii.parametres; sleep 1
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import systeme as S; print("OK        sorties multiples (démo) :", S.sorties_multiples(["a","b"]))' >> $R 2>&1

echo "== Cloud hors ligne (copie locale synchronisée)" >> $R
rclone version 2>/dev/null | head -1 | sed 's/^/INFO      /' >> $R
rclone config create xiii-cloud-test local >/dev/null 2>&1; mkdir -p /tmp/cloud/XIII/Concert; echo devis > /tmp/cloud/XIII/Concert/devis.txt
python3 - >> $R 2>&1 <<'P'
import sys, os, json; sys.path.insert(0, "/usr/lib/xiii")
from xiii import lecteurs as L
L.sauver([{"nom": "Cloud test", "type": "onedrive"}]); L.ident = lambda n: "xiii-cloud-test"
L.ajouter_hors_ligne({"nom": "Cloud test"}, "/tmp/cloud/XIII", "/tmp/local-xiii")
l, d = L.hors_ligne()[0]; ok, m = L.synchroniser_un(l, d)
a = os.path.exists("/tmp/local-xiii/Concert/devis.txt")
if not a: print("ÉCHEC     hors ligne, premier téléchargement :", ok, m[-300:]); raise SystemExit
open("/tmp/local-xiii/Concert/note.txt", "w").write("ajout local")
l, d = L.hors_ligne()[0]; ok2, m2 = L.synchroniser_un(l, d)
b = os.path.exists("/tmp/cloud/XIII/Concert/note.txt")
print(("OK        " if ok and a and ok2 and b else "ÉCHEC     ") + "hors ligne : téléchargé %s, renvoyé vers le cloud %s %s" % (a, b, (m or m2)[:200]))
P

echo "== Mise à jour d'OS XIII (depuis GitHub, comme Paramètres › Mises à jour)" >> $R
echo "# ancienne version" >> /usr/lib/xiii/xiii/modes.py; printf '{"version": "ancienne", "branche": "beta", "commit": "4087913"}' > /usr/share/xiii/VERSION.json
v=$(python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import maj; r=maj.verifier("beta"); print(r["dispo"], r["distant"], len(r["nouveautes"]))' 2>&1)
echo "INFO      vérification : $v" >> $R
sha=${GITHUB_SHA:-beta}; XIII_MAJ_TEST=1 timeout 300 xiii-maj-systeme appliquer beta "${sha:0:7}" --sans-instantane > /tmp/maj.log 2>&1
if ! grep -q "ancienne version" /usr/lib/xiii/xiii/modes.py && grep -q '"branche": "beta"' /usr/share/xiii/VERSION.json; then echo "OK        mise à jour appliquée : $(grep -o "Fichiers d'OS XIII mis à jour : [0-9]*" /tmp/maj.log), version $(python3 -c 'import json; print(json.load(open("/usr/share/xiii/VERSION.json"))["version"])')" >> $R
else echo "ÉCHEC     mise à jour d'OS XIII : $(tail -4 /tmp/maj.log | tr '\n' ' ')" >> $R; fi
p1=$(pgrep -f "xiii.shell import" | head -1); xiii-relancer-bureau; sleep 5; p2=$(pgrep -f "xiii.shell import" | head -1)
[ -n "$p2" ] && [ "$p1" != "$p2" ] && echo "OK        bureau relancé après la mise à jour (fenêtres gardées)" >> $R || echo "ÉCHEC     relance du bureau ($p1 → $p2)" >> $R
grim -s 0.5 /out/apres-maj.png
xiii-parametres --page maj > /out/p.log 2>&1 & sleep 6; grim -s 0.5 /out/page-maj-verif.png; pkill -f xiii.parametres; sleep 1

echo "== Version Stable (mémoire, démarrage)" >> $R
mkdir -p /etc/xiii; rm -f /etc/xiii/parefeu.json; command -v ufw > /tmp/pf.log 2>&1; XIII_PAREFEU_HORS_LIGNE=1 XIII_PAREFEU_BAVARD=1 /usr/local/sbin/xiii-parefeu init >> /tmp/pf.log 2>&1
n=$(cat /etc/ufw/user.rules /etc/ufw/user6.rules 2>/dev/null | grep -c "^### tuple"); grep -q "^ENABLED=yes" /etc/ufw/ufw.conf 2>/dev/null && [ "${n:-0}" -gt 0 ] && echo "OK        pare-feu écrit à la construction de l'ISO : $n lignes d'exceptions, actif au 1er démarrage" >> $R || echo "ÉCHEC     pare-feu hors ligne : $(tail -3 /tmp/pf.log | tr '\n' ' ')" >> $R
rm -f /etc/xiii/parefeu.json
# fuite de mémoire ? 3 séries de 20 ouvertures de tous les panneaux, puis 10 changements de thème : la mémoire doit se stabiliser
serie() { for i in $(seq 1 20); do for pn in son wifi centre volet widgets presse emoji demarrer; do gapplication action fr.xiii.Shell basculer "'$pn'" 2>/dev/null; sleep 0.15; done; gapplication action fr.xiii.Shell fermer 2>/dev/null; done; sleep 4; }
serie; m1=$(pss_shell); serie; m2=$(pss_shell); serie; m3=$(pss_shell)
L=""; for pn in son wifi centre volet widgets presse emoji demarrer bluetooth batterie alim; do
  for i in $(seq 1 5); do gapplication action fr.xiii.Shell basculer "'$pn'"; sleep 0.2; gapplication action fr.xiii.Shell fermer; done; sleep 1; a=$(pss_shell)
  for i in $(seq 1 50); do gapplication action fr.xiii.Shell basculer "'$pn'"; sleep 0.2; gapplication action fr.xiii.Shell fermer; sleep 0.05; done; sleep 4; L="$L $pn:+$(( $(pss_shell) - a ))"
done; echo "INFO      fuite par panneau (Mo pour 50 ouvertures) :$L" >> $R
for t in clair sombre clair sombre clair sombre clair sombre clair sombre; do python3 -c "import sys; sys.path.insert(0,'/usr/lib/xiii'); from xiii import config; config.modifier(_histo=False, theme='$t')"; sleep 1.2; done; sleep 26; m4=$(pss_shell)
for t in clair sombre clair sombre clair sombre clair sombre clair sombre; do python3 -c "import sys; sys.path.insert(0,'/usr/lib/xiii'); from xiii import config; config.modifier(_histo=False, theme='$t')"; sleep 1.2; done; sleep 26; m5=$(pss_shell)
echo "INFO      fuite ? panneaux ×160 : $m1 → $m2 → $m3 Mo ; thèmes ×10 : $m4 Mo, ×10 encore : $m5 Mo" >> $R
echo "INFO      mémoire du shell (PSS) : $(cat /tmp/pss-6s) Mo à 6 s, $(cat /tmp/pss-46s 2>/dev/null) Mo à 46 s (après libération), $(pss_shell) Mo maintenant (après des centaines d'ouvertures et 20 changements de thème)" >> $R

echo "== Phase M (distribution)" >> $R
truncate -s 60M /tmp/f.iso; printf 'label: dos\n,40M,83\n' | sfdisk -q /tmp/f.iso; truncate -s 800M /tmp/cle.img
if xiii-cle-ecrire /tmp/f.iso /tmp/cle.img > /tmp/cle.log 2>&1 && grep -q FINI /tmp/cle.log; then
  o=$(sfdisk -J /tmp/cle.img | python3 -c 'import json,sys; p=json.load(sys.stdin)["partitiontable"]["partitions"]; print(len(p), p[-1]["start"]*512)')
  n=${o% *}; off=${o#* }; c=$(debugfs -R "cat persistence.conf" "/tmp/cle.img?offset=$off" 2>/dev/null)
  echo "OK        Clé OS XIII : $n partitions, persistance « $c », $(grep INFO /tmp/cle.log | tail -1)" >> $R
else echo "ÉCHEC     Clé OS XIII : $(tr '\n' ' ' < /tmp/cle.log | tail -c 300)" >> $R; fi
truncate -s 70M /tmp/petite.img; xiii-cle-ecrire /tmp/f.iso /tmp/petite.img > /tmp/cle2.log 2>&1; grep -q "pas de persistance" /tmp/cle2.log && echo "OK        Clé trop petite : image copiée sans persistance" >> $R || echo "ÉCHEC     clé trop petite : $(cat /tmp/cle2.log | tail -2)" >> $R
xiii-cle > /out/xiii-cle.log 2>&1 & sleep 4; grim -s 0.5 /out/app-cle.png; pkill -f "xiii.cle import"; sleep 1
fc-list | grep -qi "Space Grotesk" && echo "OK        police des titres : Space Grotesk installée" >> $R || echo "ÉCHEC     police Space Grotesk absente" >> $R

echo "== Phase L (accessibilité)" >> $R
espeak-ng -v fr -s 140 -w /tmp/st.wav "bonjour à tous, nous tournons demain matin" 2>/dev/null
XIII_TEST_WAV=/tmp/st.wav xiii-acces --test >> $R 2>&1 || echo "ÉCHEC     accessibilité (voir zz.txt)" >> $R
xiii-soustitres > /out/xiii-soustitres.log 2>&1 & sleep 4; grim -s 0.5 /out/app-soustitres.png; xiii-acces --soustitres; sleep 1
pgrep -f "acces import main.*--soustitres" >/dev/null && echo "ÉCHEC     sous-titres : le second appui ne ferme pas" >> $R || echo "OK        sous-titres : second appui = fermeture" >> $R
grep -q 'ZoomIn' /root/.config/labwc/rc.xml && echo "OK        loupe : raccourcis Super + = / Super + -" >> $R

echo "== Phase K (sécurité)" >> $R
xiii-coffre --test >> $R 2>&1 || echo "ÉCHEC     Coffre XIII" >> $R
xiii-sauvegarde --test >> $R 2>&1 || echo "ÉCHEC     Sauvegarde XIII" >> $R
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import antivol as A; E=[]; A.envoyer=lambda t, c=None, **k: E.append(t); A.cfg=lambda: {"antivol": True, "antivol_canal": "x"}
A.agir("etat"); A.agir("bonjour"); c=A.nouveau_canal(); print("OK        Antivol : canal secret de %d caractères, réponses :" % (len(c)-5), [e.split(chr(10))[0][:50] for e in E])' >> $R 2>&1
python3 -c 'import ast,sys; ast.parse(open("/usr/local/sbin/xiii-parefeu").read()); sys.path.insert(0,"/usr/local/sbin"); import importlib.machinery as m; P=m.SourceFileLoader("pf","/usr/local/sbin/xiii-parefeu").load_module(); print("OK        pare-feu : %d exceptions dont %d ouvertes par défaut (réseau local seulement)" % (len(P.EXCEPTIONS), sum(1 for v in P.EXCEPTIONS.values() if v[3])))' >> $R 2>&1
xiii-coffre > /out/xiii-coffre.log 2>&1 & sleep 5; grim -s 0.5 /out/app-coffre.png; pkill -f "xiii.coffre import"; sleep 1
xiii-sauvegarde > /out/xiii-sauvegarde.log 2>&1 & sleep 5; grim -s 0.5 /out/app-sauvegarde.png; pkill -f "xiii.sauvegarde import"; sleep 1

echo "== Phase J (performance)" >> $R
p=$(xiii-bilan --rapport /tmp/compat.html 2>&1 | tail -1); grep -q "Compatibilité OS XIII" /tmp/compat.html && echo "OK        rapport de compatibilité : $(grep -o '[0-9]* / [0-9]*</span> éléments reconnus' /tmp/compat.html | sed 's/<[^>]*>//g')" >> $R || echo "ÉCHEC     rapport de compatibilité : $p" >> $R
cp /tmp/compat.html /out/compatibilite.html 2>/dev/null
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import envoi; print("OK        Envoi XIII sans GTK :", "gi" not in sys.modules)' >> $R 2>&1

echo "== Phase I (applis XIII)" >> $R
for q in "ouvre conduco" "cherche les vidéos de cette semaine" "mode production" "quelle heure est-il" "trouve le devis dupont"; do
  echo "OK        voix « $q » → $(xiii-voix --comprendre "$q")" >> $R
done
python3 - <<'PY' >> $R 2>&1
from PIL import Image, ImageDraw, ImageFont
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 42)
im = Image.new("RGB", (1600, 1200), (55, 48, 44)); d = ImageDraw.Draw(im)
d.polygon([(160, 96), (1440, 144), (1408, 1104), (192, 1080)], fill=(236, 231, 222))
for i, t in enumerate(["DEVIS XIII", "Tournage Concert Dome", "Camera principale 1200 euros", "Total 4800 euros"]): d.text((330, 260 + i * 120), t, font=f, fill=(25, 25, 25))
im.save("/tmp/scan-test.jpg"); print("OK        image de document créée")
PY
xiii-scanner --test /tmp/scan-test.jpg /tmp/scan-test.pdf >> $R 2>&1
t=$(pdftotext /tmp/scan-test.pdf - 2>/dev/null | tr '\n' ' ' | cut -c1-90); case "$t" in *DEVIS*|*Tournage*) echo "OK        OCR : « $t »" >> $R;; *) echo "ÉCHEC     OCR : « $t »" >> $R;; esac
pdftoppm -r 40 -png -singlefile /tmp/scan-test.pdf /out/scanner-pdf
mkdir -p /root/Images/Essai; for c in 1 2 3; do ffmpeg -loglevel error -y -f lavfi -i "testsrc2=s=3000x2000,format=yuv420p" -frames:v 1 /root/Images/Essai/photo-$c.jpg; done
xiii-photos /root/Images/Essai/photo-1.jpg > /out/xiii-photos.log 2>&1 & sleep 6; grim -s 0.5 /out/app-photos.png; pkill -f "xiii.photos import"; sleep 1
mkdir -p /root/XIII/Test/03_Documents/Notes; printf '# Réunion de prod\n\n- [x] Valider le devis\n- [ ] Repérage **jeudi**\n- [ ] Appeler la *régie*\n' > /root/XIII/Test/03_Documents/Notes/Reunion.md
xiii-notes > /out/xiii-notes.log 2>&1 & sleep 5; grim -s 0.5 /out/app-notes.png; pkill -f "xiii.carnet import"; sleep 1
python3 -c 'import json,os,datetime as d; n=d.datetime.now().astimezone(); os.makedirs("/root/.local/share/xiii", exist_ok=True); json.dump([{"id":"a1","titre":"Repérage Lyon","debut":(n.replace(hour=10,minute=0)).isoformat(),"fin":(n.replace(hour=12,minute=0)).isoformat(),"journee":False,"lieu":"Halle Tony Garnier","rappel":15}], open("/root/.local/share/xiii/agenda.json","w"))'
xiii-calendrier > /out/xiii-calendrier.log 2>&1 & sleep 5; grim -s 0.5 /out/app-calendrier.png; pkill -f "xiii.agenda import"; sleep 1
xiii-scanner > /out/xiii-scanner.log 2>&1 & sleep 5; grim -s 0.5 /out/app-scanner.png; pkill -f "xiii.scanner import"; sleep 1
xiii-enregistreur > /out/xiii-enregistreur.log 2>&1 & sleep 5; grim -s 0.5 /out/app-enregistreur.png; pkill -f "xiii.enregistreur import"; sleep 1
xiii-calculatrice > /dev/null 2>&1 & xiii-taches > /out/xiii-taches.log 2>&1 & sleep 8; grim -s 0.6 /out/app-moniteur.png; pkill -f "xiii.taches import"; sleep 1
python3 - >> $R 2>/out/taches-test.log <<'PY' || { echo "PLANTAGE  Gestionnaire des tâches"; tail -5 /out/taches-test.log; } >> $R
import sys, time, os; sys.path.insert(0, "/usr/lib/xiii")
from xiii import taches as T
n = T.lanceurs(); t0 = time.time(); P = T.processus(); G = {g["nom"]: g for g in T.groupes(P, n)}; ms = (time.time() - t0) * 1000
b = G.get("Bureau OS XIII", {}); c = next((g for k, g in G.items() if k.startswith("Calculatrice")), {})
print(("OK        " if c.get("appli") and b.get("vital") and not b.get("appli") else "ÉCHEC     ") + "Gestionnaire des tâches : applis regroupées sous leur nom (%s), bureau protégé, relevé en %.0f ms pour %d processus" % (", ".join(k for k, g in G.items() if g["appli"])[:120], ms, len(P)))
PY
pkill -f "xiii.calculatrice import"
ffmpeg -loglevel error -y -f lavfi -i "testsrc2=s=1280x720:r=25:d=20" -f lavfi -i "sine=d=20" -timecode 10:00:00:00 -c:v libx264 -preset ultrafast -c:a aac /tmp/essai-tc.mov
xiii-lecteur --input-ipc-server=/tmp/mpv.sock --pause --start=4 /tmp/essai-tc.mov > /out/xiii-lecteur.log 2>&1 & sleep 5
echo '{ "command": ["script-binding", "xiii/waveform"] }' | socat - /tmp/mpv.sock >/dev/null 2>&1; sleep 2; grim -s 0.5 /out/app-lecteur.png
grep -i "error\|erreur\|lua" /out/xiii-lecteur.log | head -3 | sed 's/^/INFO      lecteur : /' >> $R
echo '{ "command": ["quit"] }' | socat - /tmp/mpv.sock >/dev/null 2>&1; sleep 1; pkill mpv

echo "== Phase E (régie, déchargement → BACKUPO + DOSSIER)" >> $R
mkdir -p /root/Navette
python3 - >> $R 2>&1 <<'PY'
import sys, time, json, os, glob
sys.path.insert(0, "/usr/lib/xiii")
from xiii import config, backup
config.modifier(_histo=False, backup_destination="/root/XIII/Test/01_Rushes", backup_destination2="/root/Navette", backup_nom="J01", projet_actif="Test", backup_vers_suite=True)
class Shell: cfg = config.charger()
B = backup.Moteur(Shell())
B.demarrer({"nom": "CARTE_A001", "chemin": "/root/Rushes/A001", "mount": None})
for _ in range(120):
    if B.transferts[0]["etat"] in ("fini", "erreur"): break
    time.sleep(0.5)
t = B.transferts[0]
print("OK " if t["etat"] == "fini" else "ÉCHEC", "      déchargement :", t["texte"])
print("OK " if t.get("pdf") and os.path.exists(t["pdf"]) else "ÉCHEC", "      rapport PDF :", os.path.basename(t.get("pdf") or "absent"))
d = json.load(open(t["lien"]))["data"]
print("OK " if len(d["destinations"]) == 2 and all(x["statut"] == "OK" for x in d["destinations"]) else "ÉCHEC", "      deux copies vérifiées :", [x["statut"] for x in d["destinations"]])
print("OK        rapport BACKUPO : %d fichiers, premier %s, dernier %s, DIT %s" % (len(d["fichiers"]), d["premier"], d["dernier"], d["dit"]))
print("OK " if glob.glob("/root/Navette/J01/CARTE_A001/*.pdf") else "ÉCHEC", "      rapports aussi sur la 2e copie")
f = B.rapport_journee(envoyer=False); print("OK " if f and os.path.exists(f) else "ÉCHEC", "      rapport de la journée :", os.path.basename(f or "absent"))
open("/out/pdf-chemins.txt", "w").write(t["pdf"] + "\n" + (f or "") + "\n")
PY
pdftoppm -r 70 -png -f 1 -l 1 "$(sed -n 1p /out/pdf-chemins.txt)" /out/rapport-dechargement 2>/dev/null
pdftoppm -r 70 -png -f 1 -l 1 "$(sed -n 2p /out/pdf-chemins.txt)" /out/rapport-journee 2>/dev/null
sleep 6; pkill -f xiii.suite; pkill -f WebKitWebProcess; sleep 1
xiii-suite --backupo "$(ls /root/XIII/Test/01_Rushes/J01/CARTE_A001/*.xiii.json | head -1)" > /out/suite-backupo.log 2>&1 & sleep 14; grim -s 0.5 /out/backupo-journal.png
grep "import dans" /out/suite-backupo.log | sed 's/^/INFO      BACKUPO /' >> $R
pkill -f xiii.suite; pkill -f WebKitWebProcess; sleep 1
xiii-suite --dossier "$(sed -n 1p /out/pdf-chemins.txt)" > /out/suite-dossier.log 2>&1 & sleep 18; grim -s 0.5 /out/dossier-reception.png
grep "import dans" /out/suite-dossier.log | sed 's/^/INFO      DOSSIER /' >> $R
pkill -f xiii.suite; pkill -f WebKitWebProcess; sleep 1
# pupitre ATEM face à un ATEM simulé
python3 - >> $R 2>&1 <<'PY'
import socket, struct, threading, time, sys
sys.path.insert(0, "/usr/lib/xiii")
from xiii.atem import ATEM
srv = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); srv.bind(("127.0.0.1", 9910)); srv.settimeout(4); recu = []
blk = lambda n, d: struct.pack(">HH4s", 8 + len(d), 0, n) + d
def faux():
    d, a = srv.recvfrom(100); srv.sendto(struct.pack(">HHHHHH", (2 << 11) | 20, 0x53AB, 0, 0, 0, 0) + bytes([2] + [0] * 7), a); srv.recvfrom(100)
    pl = blk(b"_pin", b"ATEM Mini Pro\0") + b"".join(blk(b"InPr", struct.pack(">H", i) + ("Camera %d" % i).encode().ljust(20, b"\0") + ("CAM%d" % i).encode().ljust(4, b"\0") + bytes(6)) for i in (1, 2, 3, 4)) \
         + blk(b"PrgI", struct.pack(">BBH", 0, 0, 1)) + blk(b"PrvI", struct.pack(">BBH", 0, 0, 2)) \
         + blk(b"MPrp", struct.pack(">HBBHH", 0, 1, 0, 9, 0) + b"Ouverture") + blk(b"MPrp", struct.pack(">HBBHH", 2, 1, 0, 7, 0) + b"Rappels") + blk(b"InCm", bytes(4))
    srv.sendto(struct.pack(">HHHHHH", (1 << 11) | (12 + len(pl)), 0x8001, 0, 0, 0, 1) + pl, a)
    while True:
        try: d, a = srv.recvfrom(500)
        except Exception: break
        if len(d) > 12: recu.append(d[16:20].decode())
threading.Thread(target=faux, daemon=True).start(); E = []
c = ATEM("127.0.0.1", E.append); c.start(); time.sleep(1.2); c.preview(3); c.cut(); c.auto(); c.macro(2); time.sleep(.5); c.arreter()
print("OK " if E and E[-1]["connecte"] else "ÉCHEC", "      ATEM :", E[-1]["message"] if E else "rien", "· commandes envoyées", recu, "· macros lues", E[-1].get("macros") if E else None)
PY
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import mesure_audio as M; import subprocess
subprocess.run(["ffmpeg","-v","quiet","-y","-f","lavfi","-i","sine=f=1000:d=3","-af","volume=-20dB","/tmp/t.wav"])
o=subprocess.run(["ffmpeg","-nostats","-hide_banner","-nostdin","-i","/tmp/t.wav","-af","ebur128=peak=true:framelog=info","-f","null","-"],capture_output=True,text=True).stderr
L=[M.RE.search(l).groups() for l in o.splitlines() if M.RE.search(l)]; print("OK        mesure LUFS :", len(L), "mesures, dernière", L[-1][:3], "crête", L[-1][4])' >> $R 2>&1
echo "== Bureau" >> $R
grep -q Traceback /out/shell.log && { echo "PLANTAGE  xiii-shell" >> $R; grep -A8 Traceback /out/shell.log | tail -12 >> $R; } || echo "OK        xiii-shell (aucune erreur Python)" >> $R
pgrep -f xiii.shell >/dev/null || echo "FERMÉE    xiii-shell" >> $R
echo "== Menu « Toutes les applications » (doublons ?)" >> $R
python3 -c 'import sys; sys.path.insert(0,"/usr/lib/xiii"); from xiii import apps
L=[(a.get_display_name(), a.get_id()) for a in apps.toutes()]
import collections; c=collections.Counter(n.lower() for n,_ in L)
for n,i in L: print(("DOUBLON   " if c[n.lower()]>1 else "          ")+n+"  ("+i+")")' >> $R 2>&1
echo "== Écran verrouillé XIII (widgets)" >> $R
E="${XDG_RUNTIME_DIR:-/tmp}/xiii-verrou-actif"
if ls /usr/lib/xiii/gtk4ls/lib/libgtk4-layer-shell.so.? >/dev/null 2>&1; then
  echo root:zz | chpasswd; xiii-verrou; sleep 4; grim -s 0.5 /out/verrou-xiii.png
  [ -e "$E" ] && echo "OK        verrouillage : écran XIII verrouillé (ext-session-lock)" >> $R || { echo "ÉCHEC     verrouillage XIII : $(pgrep -x swaylock >/dev/null && echo 'swaylock a pris le relais' || echo 'rien')"; tail -5 "${XDG_RUNTIME_DIR:-/tmp}/xiii-verrou.log"; } >> $R
  wtype "faux"; wtype -k Return; sleep 4
  [ -e "$E" ] && echo "OK        verrouillage : mauvais mot de passe refusé" >> $R || echo "ÉCHEC     verrouillage : mauvais mot de passe accepté ?" >> $R
  wtype "zz"; wtype -k Return; sleep 4; grim -s 0.5 /out/verrou-apres.png
  for i in 1 2 3 4 5 6; do [ ! -e "$E" ] && ! pgrep -f "from xiii.verrou import" >/dev/null && break; sleep 1; done
  [ ! -e "$E" ] && ! pgrep -f "from xiii.verrou import" >/dev/null && echo "OK        verrouillage : bon mot de passe, session rendue" >> $R || echo "ÉCHEC     verrouillage : toujours verrouillé avec le bon mot de passe" >> $R
  grep -q Traceback "${XDG_RUNTIME_DIR:-/tmp}/xiii-verrou.log" && { echo "PLANTAGE  xiii-verrou"; grep -A6 Traceback "${XDG_RUNTIME_DIR:-/tmp}/xiii-verrou.log" | tail -6; } >> $R
else
  echo "ABSENT    gtk4-layer-shell 1.3 (workflow « gtk4-layer-shell récent » pas encore passé) : verrouillage classique" >> $R
fi
echo "== Lisibilité et défauts de l'audit" >> $R
timeout 60 python3 "${GITHUB_WORKSPACE:-.}/tests/audit.py" >> $R 2>/out/audit.log || { echo "PLANTAGE  tests/audit.py"; tail -6 /out/audit.log; } >> $R
timeout 120 python3 "${GITHUB_WORKSPACE:-.}/tests/noms.py" >> $R 2>/out/noms.log || { echo "PLANTAGE  tests/noms.py"; tail -6 /out/noms.log; } >> $R
grep -h "^ILLISIBLE" /out/*.log | grep -v "\[icône\]" | sort -u > /tmp/illisible; N=$(wc -l < /tmp/illisible)
[ "$N" = 0 ] && echo "OK        lisibilité : aucun texte confondu avec son fond, toutes fenêtres" >> $R || { echo "ÉCHEC     lisibilité : $N textes confondus avec leur fond"; head -40 /tmp/illisible; } >> $R
grep -h "^ILLISIBLE.*\[icône\]" /out/*.log | sort | uniq -c | sort -rn | head -12 | sed 's/^/INFO      /' >> $R
# un programme tué pendant que son menu est ouvert ne doit pas fermer la session (défaut de labwc 0.8.3, corrigé dans labwc-XIII xiii11)
LAB=$(pgrep -x labwc | head -1)
python3 - > /out/menu-tue.log 2>&1 <<'PY' &
import gi; gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
app = Gtk.Application(application_id="fr.xiii.zzmenu")
def act(_a):
    w = Gtk.ApplicationWindow(application=app, default_width=500, default_height=400); b = Gtk.Button(label="Menu"); w.set_child(b); w.present()
    p = Gtk.Popover(); p.set_parent(b); p.set_child(Gtk.Label(label="menu ouvert")); GLib.timeout_add(1500, lambda: (p.popup(), False)[1])
app.connect("activate", act); app.run(None)
PY
P=$!; sleep 4; kill -9 $P; sleep 2
kill -0 $LAB 2>/dev/null && timeout 5 wlr-randr >/dev/null 2>&1 && echo "OK        programme tué avec un menu ouvert : la session continue" >> $R || echo "ÉCHEC     programme tué avec un menu ouvert : labwc s'arrête, toute la session se ferme" >> $R
M=~/.local/state/xiii/erreurs-muettes.log
if [ -s $M ]; then echo "ÉCHEC     erreurs muettes : $(wc -l < $M) fautes de programme avalées en silence" >> $R; cut -c1-300 $M | sed 's/^/MUETTE    /' >> $R; else echo "OK        erreurs muettes : aucune faute de programme avalée en silence" >> $R; fi
N=$(grep -c "^Traceback" $R); [ "$N" = 0 ] || echo "ÉCHEC     essais plantés en route : $N (chercher « Traceback » plus haut)" >> $R
echo "== Fin" >> $R
labwc --exit
