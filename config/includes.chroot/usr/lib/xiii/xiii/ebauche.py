# OS XIII — l'ébauche d'un projet : quelque chose à regarder dès la première réponse, pour se projeter et dire « non, plutôt comme ça ».
#   genre(t)                 site, appli, film, jeu, affiche ou planche : ce que l'on va dessiner
#   dessiner(d, p, demande)  une IA décrit (titre, accroche, couleurs, parties) ; le dessin, lui, est fait ici. Le plus petit modèle y arrive donc aussi
#   page(x)                  la page HTML d'une ébauche. Aucun texte d'un modèle n'y entre sans être échappé, aucune couleur sans être relue
# Sans réponse d'aucune IA, l'ébauche se fait avec le nom et le but du projet. Application développée par Matthieu Lamotte.
import html as H, re
from .francais import plat

GENRES = (("film", r"court[- ]?metrage|\bfilm|\bclip\b|\bvideos?\b|scenario|tournage|storyboard|\bserie\b|documentaire|\bepisode|youtube|\bpub\b|bande[- ]annonce"),
          ("jeu", r"\bjeux?\b|gameplay|roguelike|plateforme\w* 2d|\bboss\b"),
          ("appli", r"\bappli\w*|\bapp\b|android|iphone|\bios\b|logiciel|\boutil\b|tableau de bord"),
          ("site", r"\bsites?\b|page web|landing|portfolio|\bblog\b|boutique en ligne|e-?commerce|vitrine"),
          ("affiche", r"affiche|flyer|\blogo\b|identite|pochette|carte de visite|prospectus|couverture"))
DITS = {"site": ("un site", "les parties de la page, dans l'ordre où on les lit"), "appli": ("une application", "les écrans, dans l'ordre où on les traverse"), "film": ("un film", "les plans, dans l'ordre : « nom » est la valeur de plan (plan large, plan moyen, gros plan, détail), « texte » ce qu'on voit"),
        "jeu": ("un jeu", "les écrans ou les lieux du jeu"), "affiche": ("une affiche", "les informations à lire, de la plus importante à la moins importante"), "planche": ("un projet", "les morceaux qui le composent")}
DEFAUT = {"site": ("Accueil", "Ce que c'est", "En images", "Nous écrire"), "appli": ("Accueil", "La liste", "Le détail", "Réglages"), "film": ("Plan large", "Plan moyen", "Gros plan", "Détail", "Plan large", "Gros plan"), "jeu": ("Écran titre", "Premier lieu", "Le combat", "La réserve"), "affiche": ("Quand", "Où"), "planche": ("Le départ", "Le cœur du projet", "Autour", "Le résultat")}
def genre(t):
    """Ce qui est nommé en premier : « un site pour mon film » est un site."""
    p = plat(t); return min(((m.start(), g) for g, r in GENRES if (m := re.search(r, p))), default=(0, "planche"))[1]

# ---------------------------------------------------------------- les couleurs
def _rvb(c): return [int(c[i:i + 2], 16) for i in (1, 3, 5)]
def _lum(c): return sum(k * (v / 3294.6 if v <= 10 else ((v / 255 + .055) / 1.055) ** 2.4) for k, v in zip((.2126, .7152, .0722), _rvb(c)))
def contraste(a, b): x, y = sorted((_lum(a), _lum(b)), reverse=True); return (x + .05) / (y + .05)
def _vers(c, but, n): return "#" + "".join("%02x" % round(x + (y - x) * n) for x, y in zip(_rvb(c), _rvb(but)))
def couleurs(fond, accent, g):
    """Trois couleurs sûres, même si l'IA en a proposé de bizarres : le texte et l'accent se lisent toujours."""
    hexa = lambda c, sinon: str(c).lower() if re.fullmatch(r"#[0-9a-fA-F]{6}", str(c or "")) else sinon
    f = hexa(fond, "#17181c" if g in ("film", "jeu") else "#f5f3ee"); t = "#15161a" if contraste(f, "#15161a") >= contraste(f, "#f6f5f2") else "#f6f5f2"
    if contraste(f, t) < 7: f = _vers(f, "#f6f5f2" if t == "#15161a" else "#15161a", .6)
    a = hexa(accent, "#b4552d")
    for _i in range(12):
        if contraste(a, f) >= 4.5: break
        a = _vers(a, t, .15)
    return {"fond": f, "texte": t, "accent": a, "sur": "#15161a" if contraste(a, "#15161a") >= contraste(a, "#ffffff") else "#ffffff", "doux": _vers(f, t, .09), "trait": _vers(f, t, .22), "second": _vers(t, f, .28), "moyen": _vers(f, a, .35)}

# ---------------------------------------------------------------- ce que l'IA décrit
def _texte(x, n): return re.sub(r"\s+", " ", re.sub(r"[*#`<>]", "", str(x or ""))).strip()[:n]
def propre(x, p, g):
    """La réponse de l'IA, relue ; ce qui manque vient du projet."""
    x = x if isinstance(x, dict) else {}; P = [{"nom": _texte(y.get("nom"), 42), "texte": _texte(y.get("texte"), 170)} for y in x.get("parties") or [] if isinstance(y, dict) and _texte(y.get("nom"), 42)][:6]
    if len(P) < 2 and g != "affiche" or not P: P = [{"nom": n, "texte": ""} for n in DEFAUT[g]]
    but = _texte(p.get("but"), 150); return {"genre": g, "titre": _texte(x.get("titre"), 48) or _texte(p.get("nom"), 48) or "Projet", "accroche": _texte(x.get("accroche"), 150) or but, "bouton": _texte(x.get("bouton"), 24), "ambiance": _texte(x.get("ambiance"), 120), "parties": P, "c": couleurs(x.get("fond"), x.get("accent"), g)}
def question(p, resume, g, demande=""):
    n, quoi = DITS[g]; avant = p.get("ebauche") or {}
    return """%s

On dessine une première ébauche, pour que la personne se projette : %s.%s
Décris-la avec ce qu'elle a dit, sans inventer de date, de prix, de nom de personne ni de chiffre. Écris les vrais mots du projet, jamais de texte de remplissage.
Forme : {"titre": "le nom, court", "accroche": "une phrase", "bouton": "deux mots, ou rien", "ambiance": "trois mots", "fond": "#rrggbb", "accent": "#rrggbb", "parties": [{"nom": "deux à cinq mots", "texte": "une phrase concrète"}]}
« parties » : de trois à six, %s. « fond » et « accent » vont avec le sujet.""" % (resume, n, "\n\nL'ébauche d'avant : %s\nCe que la personne veut changer :\n<demande>\n%s\n</demande>\nGarde tout le reste." % (en_mots(avant.get("x")), demande[:1500]) if demande and avant.get("x") else "", quoi)
def en_mots(x): return "« %s », %s Parties : %s. Couleurs : fond %s, accent %s." % (x["titre"], x["accroche"], " ; ".join(y["nom"] + (" (%s)" % y["texte"] if y["texte"] else "") for y in x["parties"]), x["c"]["fond"], x["c"]["accent"]) if x else "aucune"

# ---------------------------------------------------------------- le dessin
e = lambda t: H.escape(str(t), quote=True)
def _motif(i, l=640, h=400):
    """Une image à venir : des formes simples aux couleurs du projet, différentes d'une partie à l'autre."""
    F = ("<circle cx='%d' cy='%d' r='%d' fill='var(--accent)'/><path d='M0 %d Q%d %d %d %d V%d H0Z' fill='var(--moyen)'/>" % (l * .7, h * .36, h * .17, h * .72, l * .4, h * .42, l, h * .78, h),
         "".join("<rect x='%d' y='%d' width='%d' height='%d' rx='10' fill='var(--%s)'/>" % (l * (.1 + .21 * k), h * (.72 - .14 * (k * 3 % 4)), l * .16, h * (.16 + .14 * (k * 3 % 4)), "accent" if k == 1 else "moyen") for k in range(4)),
         "<circle cx='%d' cy='%d' r='%d' fill='var(--moyen)'/><circle cx='%d' cy='%d' r='%d' fill='var(--accent)' opacity='.85'/>" % (l * .42, h * .5, h * .3, l * .6, h * .55, h * .2),
         "<path d='M0 %d L%d %d L%d %d L%d %d L%d %d V%d H0Z' fill='var(--moyen)'/><path d='M%d %d L%d %d L%d %dZ' fill='var(--accent)'/>" % (h * .8, l * .25, h * .4, l * .42, h * .62, l * .68, h * .24, l, h * .74, h, l * .68, h * .24, l * .6, h * .4, l * .75, h * .38))
    return "<svg viewBox='0 0 %d %d' preserveAspectRatio='xMidYMid slice' aria-hidden='true'><rect width='%d' height='%d' fill='var(--doux)'/>%s</svg>" % (l, h, l, h, F[i % 4])
def _plan(nom, texte, i):
    """Une case de storyboard : le cadre dit la valeur de plan, la silhouette dit où est le personnage."""
    p = plat(nom) if re.search(r"plan|detail|insert", plat(nom)) else plat(nom + " " + texte); x = (150, 320, 210)[i % 3]; sol = "<rect width='480' height='270' fill='var(--doux)'/>"; corps = lambda cx, b, s: "<g fill='var(--texte)'><circle cx='%d' cy='%d' r='%d'/><path d='M%d %d Q%d %d %d %d L%d %dZ'/></g>" % (cx, b - 3.1 * s, s * .62, cx - s * 1.1, b, cx, b - 4.3 * s, cx + s * 1.1, b, cx - s * 1.1, b)
    if re.search(r"detail|insert|tres gros", p): d = "<circle cx='240' cy='135' r='78' fill='var(--moyen)'/><circle cx='240' cy='135' r='40' fill='var(--accent)'/><circle cx='222' cy='118' r='10' fill='var(--fond)'/>"
    elif re.search(r"gros plan|visage|portrait|regard", p): d = "<rect width='480' height='270' fill='var(--moyen)'/><g fill='var(--texte)'><ellipse cx='%d' cy='112' rx='62' ry='78'/><path d='M%d 270 Q%d 172 %d 270Z'/></g>" % (x + 60, x - 70, x + 60, x + 190)
    elif re.search(r"large|ensemble|general|decor|exterieur|drone|paysage", p): d = "<circle cx='%d' cy='78' r='26' fill='var(--accent)'/><path d='M0 190 L110 120 L190 172 L300 96 L480 184 V270 H0Z' fill='var(--moyen)'/><path d='M0 222 H480 V270 H0Z' fill='var(--trait)'/>%s" % (480 - x, corps(x, 236, 11))
    else: d = "<rect x='300' y='40' width='120' height='130' fill='var(--moyen)'/><path d='M0 226 H480 V270 H0Z' fill='var(--trait)'/>%s" % corps(x, 262, 40)
    return "<svg viewBox='0 0 480 270' role='img' aria-label='%s'>%s%s<g fill='none' stroke='var(--second)' stroke-width='1' opacity='.45'><path d='M160 0V270M320 0V270M0 90H480M0 180H480'/></g></svg>" % (e(nom), sol, d)
def _site(x):
    P = x["parties"]; nav = "".join("<span>%s</span>" % e(y["nom"]) for y in P[:4]); B = ["<section class='duo%s'><div><h3>%s</h3>%s</div><div class='im'>%s</div></section>" % (" inv" if i % 2 else "", e(y["nom"]), "<p>%s</p>" % e(y["texte"]) if y["texte"] else "", _motif((2, 3, 0)[i % 3])) for i, y in enumerate(P[1:] if plat(P[0]["nom"]).startswith("accueil") else P)]
    tete = "<div class='hero'><div><h2>%s</h2><p>%s</p>%s</div><div class='im'>%s</div></div>" % (e(x["titre"]), e(x["accroche"]), "<span class='bouton'>%s</span>" % e(x["bouton"]) if x["bouton"] else "", _motif(0))
    return "<div class='ecrans'><figure class='large'><div class='fen'><div class='barre'><i></i><i></i><i></i></div><div class='nav'><b>%s</b>%s</div>%s%s</div><figcaption>Sur ordinateur</figcaption></figure><figure class='tel'><div class='fen'><div class='nav'><b>%s</b><em></em></div>%s%s</div><figcaption>Sur téléphone</figcaption></figure></div>" % (e(x["titre"]), nav, tete, "".join(B), e(x["titre"]), tete, "".join(B[:2]))
def _appli(x):
    P = x["parties"][:5]; R = []
    for i, y in enumerate(P):
        M = [m.strip() for m in re.split(r"[,;:.]| et ", y["texte"]) if 2 < len(m.strip()) < 48][:4]; corps = ("<div class='im'>%s</div><h2>%s</h2><p>%s</p>%s" % (_motif(0), e(x["titre"]), e(x["accroche"]), "<span class='bouton'>%s</span>" % e(x["bouton"] or "Commencer"))) if not i else "<h3>%s</h3>%s%s" % (e(y["nom"]), "".join("<div class='rang'><i>%s</i><span>%s</span></div>" % ("✓" if i % 2 else k + 1, e(m[:1].upper() + m[1:])) for k, m in enumerate(M)) if len(M) > 1 else "<p>%s</p>" % e(y["texte"]), "<div class='im'>%s</div>" % _motif(i))
        R.append("<figure class='tel'><div class='fen app'><div class='corps'>%s</div><div class='onglets'>%s</div></div><figcaption>%d. %s</figcaption></figure>" % (corps, "".join("<i class='%s'></i>" % ("la" if k == i else "") for k in range(len(P))), i + 1, e(y["nom"])))
    return "<div class='ecrans'>%s</div>" % "".join(R)
def _film(x): return "<div class='hero seul'><div><h2>%s</h2><p>%s</p></div></div><ol class='cases'>%s</ol>" % (e(x["titre"]), e(x["accroche"]), "".join("<li><div class='cadre'>%s</div><b>%d. %s</b>%s</li>" % (_plan(y["nom"], y["texte"], i), i + 1, e(y["nom"]), "<p>%s</p>" % e(y["texte"]) if y["texte"] else "") for i, y in enumerate(x["parties"])))
def _jeu(x):
    def scene(i):
        b = "".join("<rect x='%d' y='%d' width='%d' height='14' rx='3' fill='var(--%s)'/>" % (40 + k * 104, 170 - (k * (i + 2) * 37) % 90, 74, "accent" if k == i % 4 else "trait") for k in range(4)); return "<svg viewBox='0 0 480 270' aria-hidden='true'><rect width='480' height='270' fill='var(--doux)'/><path d='M0 200 L90 %d L180 190 L280 %d L380 186 L480 %d V270 H0Z' fill='var(--moyen)'/>%s<path d='M0 236H480V270H0Z' fill='var(--texte)'/><rect x='%d' y='206' width='22' height='30' rx='4' fill='var(--accent)'/><g fill='var(--accent)'><rect x='18' y='18' width='90' height='10' rx='5'/></g><rect x='18' y='18' width='130' height='10' rx='5' fill='none' stroke='var(--texte)'/></svg>" % (120 - i * 12, 110 + i * 9, 130, b, 90 + i * 70)
    return "<div class='hero'><div><h2>%s</h2><p>%s</p>%s</div><div class='im'>%s</div></div><ol class='cases'>%s</ol>" % (e(x["titre"]), e(x["accroche"]), "<span class='bouton'>%s</span>" % e(x["bouton"] or "Jouer"), scene(1), "".join("<li><div class='cadre'>%s</div><b>%s</b>%s</li>" % (scene(i), e(y["nom"]), "<p>%s</p>" % e(y["texte"]) if y["texte"] else "") for i, y in enumerate(x["parties"])))
def _affiche(x): return "<div class='ecrans'><figure class='aff'><div class='fen'><div class='im'>%s</div><div class='bas'><h2>%s</h2><p>%s</p><ul>%s</ul></div></div><figcaption>Au format affiche</figcaption></figure><figure class='aff petite'><div class='fen'><div class='im'>%s</div><div class='bas'><h2>%s</h2></div></div><figcaption>En petit, pour un réseau social</figcaption></figure></div>" % (_motif(0, 600, 620), e(x["titre"]), e(x["accroche"]), "".join("<li><b>%s</b> %s</li>" % (e(y["nom"]), e(y["texte"])) for y in x["parties"][:4]), _motif(2, 600, 600), e(x["titre"]))
def _planche(x): return "<div class='hero'><div><h2>%s</h2><p>%s</p></div><div class='im'>%s</div></div><ol class='suite'>%s</ol>" % (e(x["titre"]), e(x["accroche"]), _motif(3), "".join("<li><b>%s</b>%s</li>" % (e(y["nom"]), "<p>%s</p>" % e(y["texte"]) if y["texte"] else "") for y in x["parties"]))
STYLE = """*{box-sizing:border-box;margin:0}body{background:var(--doux);color:var(--texte);font:16px/1.55 Inter,system-ui,-apple-system,"Segoe UI",sans-serif;padding:24px clamp(16px,4vw,48px) 48px;overflow-wrap:anywhere}header{display:flex;flex-wrap:wrap;gap:8px 20px;align-items:center;justify-content:space-between;margin:0 auto 24px;max-width:1240px}header b{font-weight:500}.pal{display:flex;gap:8px;list-style:none;padding:0}.pal li{width:32px;height:32px;border-radius:8px;border:1px solid var(--trait)}header small{color:var(--second);font-size:14px;display:block}main{max-width:1240px;margin:auto}svg{display:block;width:100%;height:100%}h2{font-size:clamp(28px,4.4cqw,52px);line-height:1.1;font-weight:600;letter-spacing:-.015em;text-wrap:balance}h3{font-size:clamp(18px,2.4cqw,26px);font-weight:500;line-height:1.25}p{color:var(--second);text-wrap:pretty}
main>.hero,.fen{background:var(--fond);border:1px solid var(--trait);border-radius:16px;overflow:hidden;container-type:inline-size}.hero{display:grid;grid-template-columns:1.1fr 1fr;align-items:stretch}main>.hero{margin-bottom:24px}.hero>div:first-child{padding:clamp(24px,5cqw,56px);display:grid;gap:16px;align-content:center;justify-items:start}.hero .im{min-height:220px}.hero.seul{grid-template-columns:1fr}.bouton{background:var(--accent);color:var(--sur);padding:12px 20px;border-radius:10px;font-weight:500}.im{overflow:hidden}
.ecrans{display:flex;flex-wrap:wrap;gap:24px;align-items:flex-start}figure{min-width:0}figcaption{color:var(--second);font-size:14px;padding-top:8px}.large{flex:1 1 560px}.tel{flex:0 0 264px}.tel .fen{border-radius:28px}.barre{display:flex;gap:6px;padding:12px 16px;border-bottom:1px solid var(--trait)}.barre i{width:10px;height:10px;border-radius:50%;background:var(--trait)}.nav{display:flex;flex-wrap:wrap;gap:4px 20px;padding:16px clamp(16px,4cqw,40px);font-size:14px;align-items:center}.nav b{margin-right:auto;font-size:16px;font-weight:600}.nav span{color:var(--second)}.nav em{width:20px;height:10px;border-block:2px solid var(--texte)}
.duo{display:grid;grid-template-columns:1fr 1fr;gap:clamp(16px,4cqw,40px);align-items:center;padding:clamp(16px,4cqw,40px);border-top:1px solid var(--trait)}.duo>div:first-child{display:grid;gap:8px}.duo .im{border-radius:12px;aspect-ratio:16/10}.duo.inv>div:first-child{order:2}.tel .hero,.tel .duo{grid-template-columns:1fr}.tel .hero>div:first-child{order:2}.tel .hero .im{min-height:150px;height:150px}.tel .duo.inv>div:first-child{order:0}
.app{display:flex;flex-direction:column;height:540px}.app .corps{flex:1;min-height:0;overflow:hidden;padding:28px 20px 16px;display:grid;gap:12px;align-content:start;justify-items:start}.app .im{width:100%;height:150px;border-radius:16px}.rang{display:flex;gap:12px;align-items:center;width:100%;padding:12px;border-radius:12px;background:var(--doux);font-size:15px}.rang i{flex:none;width:28px;height:28px;border-radius:8px;display:grid;place-items:center;background:var(--moyen);font-style:normal;font-size:14px}.onglets{display:flex;justify-content:space-around;padding:16px;border-top:1px solid var(--trait)}.onglets i{width:22px;height:22px;border-radius:7px;background:var(--trait)}.onglets .la{background:var(--accent)}
.cases{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(300px,100%),1fr));gap:24px;list-style:none;padding:0}.cases li{display:grid;gap:4px;align-content:start}.cases b,.suite b{font-weight:500}.cadre{aspect-ratio:16/9;border:1px solid var(--trait);border-radius:10px;overflow:hidden;margin-bottom:8px}.cases p,.suite p{font-size:15px}
.aff{flex:0 1 420px}.aff.petite{flex-basis:260px}.aff .fen{display:flex;flex-direction:column;aspect-ratio:2/3}.aff.petite .fen{aspect-ratio:1}.aff .im{flex:1;min-height:0}.bas{padding:24px;display:grid;gap:10px}.bas ul{list-style:none;padding:0;display:grid;gap:4px;font-size:15px}.bas li{color:var(--second)}.bas li b{color:var(--accent);font-weight:500}.aff h2{font-size:clamp(26px,11cqw,46px)}
.suite{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(220px,100%),1fr));gap:16px;list-style:none;padding:0;counter-reset:n}.suite li{counter-increment:n;background:var(--fond);border:1px solid var(--trait);border-radius:14px;padding:20px;display:grid;gap:6px;align-content:start}.suite li::before{content:counter(n);width:30px;height:30px;border-radius:9px;display:grid;place-items:center;background:var(--accent);color:var(--sur);font-weight:500}
@media(max-width:640px){main>.hero{grid-template-columns:1fr}main>.hero .im{height:200px;order:-1}.large .hero,.large .duo{grid-template-columns:1fr}.large .duo.inv>div:first-child{order:0}.tel{flex:1 1 264px;max-width:340px;margin:auto}}"""
def page(x):
    c = x["c"]; v = ":root{color-scheme:light;" + "".join("--%s:%s;" % (k, c[k]) for k in ("fond", "texte", "accent", "sur", "doux", "trait", "second", "moyen")) + "}"
    return "<!doctype html><html lang='fr'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>%s, ébauche</title><style>%s%s</style></head><body><header><div><b>Ébauche%s</b><small>Un premier jet pour se projeter. Les images et les textes sont provisoires.</small></div><ul class='pal' aria-label='Couleurs proposées'>%s</ul></header><main>%s</main></body></html>" % (e(x["titre"]), v, STYLE, " : " + e(x["ambiance"][:1].lower() + x["ambiance"][1:]) if x["ambiance"] else "", "".join("<li title='%s' style='background:%s'></li>" % (c[k], c[k]) for k in ("fond", "moyen", "accent", "texte")), {"site": _site, "appli": _appli, "film": _film, "jeu": _jeu, "affiche": _affiche, "planche": _planche}[x["genre"]](x))

def vignette(p):
    """Pour la tête de la feuille de route : {id, titre, v}, ou None si elle a été effacée."""
    from . import visuels as VI
    b = p.get("ebauche") or {}; y = b.get("x") and VI.trouver(b["id"]); return {"id": b["id"], "titre": y["titre"], "v": len(y["f"])} if y else None
def dessiner(d, p, demande=""):
    """Dessine l'ébauche, l'ouvre à côté de la conversation et la garde avec le projet. Rend vrai si elle est là."""
    from . import projet_ia as PI, visuels as VI
    avant = p.get("ebauche") or {}; g = avant.get("x", {}).get("genre") or genre(p.get("nom", "") + " " + p.get("but", "")); neuf = genre(demande) if demande else "planche"
    if neuf != "planche": g = neuf
    d.ecran.etat("Dessine une ébauche"); x = PI._json(d, "artefact", question(p, PI._resume(p), g, demande))
    if d.arret.is_set() or demande and not x: return False
    x = propre(x, p, g)
    try: i = VI.creer(x["titre"] + ", ébauche", page(x), avant.get("id", "") if VI.trouver(avant.get("id", "")) else "")
    except (OSError, ValueError): return False
    p["ebauche"] = {"id": i, "x": x}; PI.garder(p); d.montrer_visuel(i, x["titre"] + ", ébauche"); return True
