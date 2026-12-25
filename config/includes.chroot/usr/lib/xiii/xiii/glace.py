# OS XIII — thème Glace : l'habillage de verre pastel (jour, nuit, auto). Couche de style posée après celle du Studio : la disposition ne change pas.
# Idée reprise de Nava OS (surfaces de verre, pastilles, dégradé d'accent) ; dessin, couleurs, fonds et code originaux.
# labwc n'a pas de flou en direct : la matière vient du fond d'écran flouté (mica.py) pour les barres et panneaux, d'un dégradé pastel pour les applications.
# Application développée par Matthieu Lamotte.

CLAIR = dict(fond="#e8ebf8", panneau="#f2f4fc", carte="#ffffff", carte2="#eff1fa", texte="#1e2235", attenue="#525877", bord="rgba(72,82,140,0.14)",
             acc=None, r=20, plat=True, clair=True, police="Inter", studio=True, glace=True, acc_defaut="#5468d4", encre="#1e2235")
NUIT = dict(fond="#12152b", panneau="#1b1f3a", carte="#232847", carte2="#2b3154", texte="#eef0fa", attenue="#aab1d2", bord="rgba(214,220,255,0.13)",
            acc=None, r=20, plat=True, police="Inter", studio=True, glace=True, acc_defaut="#9aa8ff", encre="#eef0fa")


def css(p):
    if not p.get("glace"): return ""
    c = p["clair"]; A = p["accent"]; SA = p["sur_accent"]; T = p["texte"]
    v = lambda a: "rgba(255,255,255,%.2f)" % a if c else "rgba(170,182,255,%.2f)" % (a * .17)          # le verre : blanc le jour, bleuté la nuit
    trait = "rgba(255,255,255,.80)" if c else "rgba(214,220,255,.14)"                                  # liseré de lumière au bord du verre
    haut = "inset 0 1px 0 rgba(255,255,255,%s)" % (".95" if c else ".10")
    teinte = "60,70,130" if c else "4,6,20"
    o1 = "%s, 0 1px 2px rgba(%s,%s), 0 6px 18px rgba(%s,%s)" % (haut, teinte, ".06" if c else ".30", teinte, ".08" if c else ".28")
    o2 = "%s, 0 14px 40px rgba(%s,%s)" % (haut, teinte, ".20" if c else ".55")
    grad = "linear-gradient(160deg, %s, %s)" % (p["accent_haut"], p["accent_bas"]); lueur = "0 4px 14px alpha(%s, .32)" % A
    nappe = "linear-gradient(135deg, #e3e9fb, #ebe6f8 52%, #f6e6ea)" if c else "linear-gradient(135deg, #12162f, #191738 55%, #251a3a)"
    courbe = "cubic-bezier(.2,.8,.2,1)"
    mouv = "" if p["anim"] == "none" else f"""
button, row, .tuile-mode, .carte-kanban, .reglage {{ transition: background 200ms {courbe}, box-shadow 200ms {courbe}, border-color 200ms {courbe}, transform 200ms {courbe}; }}
button.tb > *, button.app > * {{ transition: transform 200ms {courbe}; }}
button.tb:hover > * {{ transform: translateY(-2px); }}
button.pilule:active, button.tuile:active, button.app:active > * {{ transform: scale(.97); }}
"""
    return f"""
/* ---------------------------------------------------------------- Glace */
window, window.parametres, .fond-appli, .vue-mode {{ background-image: {nappe}; }}
.nav, .volet > .nav, headerbar, .prod-nav, .rail-prod {{ background: {v(.42)}; }}
headerbar {{ border-bottom: 1px solid {p['bord']}; }}
.panneau, .toast, popover > contents {{ background-color: {p['panneau']}; background-image: linear-gradient(180deg, {v(.70)}, {v(.10)} 60%); border: 1px solid {trait}; border-radius: 24px; box-shadow: {o2}; }}
.carte, .notif, .tuile-mode, .hero-prod, .carte-kanban, .studio-bloc, .reglage, .widget, .carte-style, .volet-tete, .w-carte, .groupe-studio, .pile-notif, .hero, .prod-pied-carte {{
  background: {v(.66)}; border: 1px solid {trait}; border-radius: 18px; box-shadow: {o1}; }}
.volet {{ background: transparent; border: none; }}
.volet .reglage, .groupe-studio > .reglage, .pile-notif > .notif, .w-carte .w-ligne {{ box-shadow: none; }}
.groupe-studio > .reglage, .pile-notif > .notif {{ background: transparent; border: none; border-radius: 0; }}
.groupe-studio > .reglage + .reglage, .pile-notif > .notif + .notif {{ border-top: 1px solid {p['bord']}; }}
.groupe-studio > .reglage:first-child {{ border-top-left-radius: 17px; border-top-right-radius: 17px; }} .groupe-studio > .reglage:last-child {{ border-bottom-left-radius: 17px; border-bottom-right-radius: 17px; }}
.tuile-mode:hover, .carte-kanban:hover, button.reglage:hover, .carte-style:hover {{ background: {v(.92)}; border-color: {trait}; }}
.groupe-studio > button.reglage:hover {{ background: {v(.55)}; }}
.colonne-kanban, .ligne-curseur, .w-tuile, .w-outil, .w-jour, .w-ligne, .w-note, .w-saisie, .w-console, .w-bus {{ background: {v(.50)}; border: 1px solid {trait}; }}
.carte-style.choisi {{ border: 2px solid {A}; background: alpha({A}, .12); }}
button.fil-lien label {{ font-family: Inter, sans-serif; }}
/* action principale et éléments choisis : dégradé de l'accent */
button.pilule, menubutton.pilule > button, .prod-logo {{ background: {grad}; color: {SA}; box-shadow: inset 0 1px 0 rgba(255,255,255,.30), {lueur}; }}
button.pilule label, button.pilule image, menubutton.pilule > button label {{ color: {SA}; }}
button.pilule:hover, menubutton.pilule > button:hover {{ background: linear-gradient(160deg, {p['accent_haut']}, {p['accent_haut']}); }}
button.pilule:disabled, .prod-logo {{ box-shadow: none; }}
button.fantome, entry, spinbutton, dropdown > button, .champ, .recherche {{ background: {v(.62)}; border: 1px solid {p['bord']}; box-shadow: none; }}
button.fantome:hover, dropdown > button:hover {{ background: {v(.95)}; }}
entry, spinbutton, dropdown > button, .champ {{ border-radius: 12px; }} .recherche {{ border-radius: 999px; }}
entry:focus-within, .recherche:focus-within {{ background: {p['carte']}; border-color: {A}; outline: none; box-shadow: 0 0 0 3px alpha({A}, .20); }}
switch:checked {{ background: {grad}; }} switch {{ border-radius: 999px; }}
checkbutton check:checked, .w-carte checkbutton check:checked {{ background: {grad}; border-color: {A}; color: {SA}; }}
progressbar progress, scale highlight, progressbar.w-progres progress {{ background: {grad}; }}
.badge, .badge-nb, .compteur, .prod-compte.compteur {{ background: {grad}; color: {SA}; }} .badge-nb label, .compteur label {{ color: {SA}; }}
button.ligne.sel, button.nav-item.sel, .rail-btn.actif, .prod-item.actif, .volet .onglet.actif, .ligne-tab.choisi {{ background: {v(.85)}; box-shadow: {haut}, 0 1px 3px rgba({teinte}, .12); border-radius: 12px; }}
button.nav-item.sel image, .prod-item.actif image {{ color: {p['accent_lien']}; }}
.w-puce:checked {{ background: {grad}; border-color: transparent; }}
.w-cran.plein {{ background: {A}; }}
.w-jour.aujourdhui {{ border-color: {A}; }}
button:focus-visible, checkbutton:focus-visible, switch:focus-visible, dropdown:focus-visible, scale:focus-visible, row:focus-visible, flowboxchild:focus-visible, .w-carte button:focus-visible, .prod-nav button:focus-visible {{ outline: 2px solid {p['accent_lien']}; outline-offset: 2px; }}
/* centre de contrôle : tuiles de verre, pictogramme en pastille, dégradé quand c'est activé */
button.tuile {{ background: {v(.55)}; border: 1px solid {trait}; border-radius: 20px; }}
button.tuile:hover {{ background: {v(.80)}; border: 1px solid {trait}; }}
button.tuile.on {{ background: {v(.92)}; border: 1px solid {trait}; box-shadow: {o1}; }}
.tuile-rond {{ background: {v(.85)}; }}
button.tuile.on .tuile-rond {{ background: {grad}; box-shadow: {lueur}; }}
/* recherche : ligne choisie teintée seulement, les icônes en bleu encre doivent rester visibles */
.lanceur, .lanceur-apercu {{ border-radius: 26px; }}
.lanceur-champ, .lanceur-spotlight .lanceur-champ, .lanceur-champ:focus-within {{ background: transparent; border: none; box-shadow: none; }}
.lanceur-liste row {{ border-radius: 14px; }} .lanceur-liste row:selected {{ background: alpha({A}, .16); box-shadow: inset 0 0 0 1px alpha({A}, .45); }}
.panneau {{ box-shadow: {haut}; }}          /* pas d'ombre portée : la fenêtre du panneau a sa taille exacte, elle serait coupée aux coins */
button.app:hover {{ background: {v(.60)}; border-radius: 16px; }}
.alttab-carte.alttab-sel {{ background: alpha({A}, .16); border-color: {A}; }} .tuile-fenetre.actif, .vue-active {{ border-color: {A}; }}
/* barres : la barre du haut disparaît, il reste trois pastilles de verre posées sur le fond d'écran */
window.xiii-surface {{ background: transparent; }}
.haut {{ background: transparent; border: none; box-shadow: none; }}
.haut > box {{ background: alpha({p['panneau']}, .80); border-radius: 999px; margin-top: 3px; margin-bottom: 3px; padding: 0 6px; box-shadow: inset 0 0 0 1px {trait}; }}
.haut-secteur {{ background: transparent; border: none; margin: 0; padding: 0; }}
button.hb {{ min-height: 22px; }}
.barre {{ background-color: {p['panneau']}; border-top: 1px solid {trait}; box-shadow: none; }}
.barre-flottante .barre, .barre-dock .barre, .barre-pilule .barre {{ border-radius: 22px; border: 1px solid {trait}; box-shadow: {o2}; }}
.barre-droite {{ background: {v(.45)}; }}
button.tb.actif, button.tb.ouvert, button.hb.ouvert, button.tb:hover, button.hb:hover {{ background: {v(.75)}; }}
.tb-ind {{ min-width: 5px; min-height: 5px; border-radius: 999px; background: alpha({T}, .38); }} .tb-ind.actif {{ min-width: 14px; background: {grad}; }} .tb-ind.vide {{ background: transparent; }}
.pastille-nom {{ background: {grad}; }} .pastille-nom label {{ color: {SA}; }}
.avatar, .prod-avatar {{ background: {grad}; border: none; border-radius: 999px; color: {SA}; }} .avatar label, .prod-avatar label {{ color: {SA}; }}
.osd-boite, .ile {{ background: alpha({p['panneau']}, .94); border: 1px solid {trait}; box-shadow: {o2}; }} .osd-echelle highlight {{ background: {grad}; }}
.meteo-grand, .grand, .w-date, .w-chiffre {{ font-weight: 300; letter-spacing: -1.5px; }}
{mouv}"""
