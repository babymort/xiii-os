# OS XIII — les pages de GUSTAVE (VI) : une réponse qui se regarde, à côté de la conversation. Tableau, comparatif, graphique, frise, maquette, petit outil.
#   creer(titre, html, id)       range la page, ou une nouvelle version de la page id. Rend son identifiant
#   depuis_texte(titre, texte)   la même chose à partir d'un texte simple : les petits modèles écrivent mal une page, mais bien une liste ou un tableau
#   servir(id)                   la page et ses règles : isolée, sans réseau, sans accès à GUSTAVE ni au PC. Une page faite par une IA n'est jamais de confiance
# Application développée par Matthieu Lamotte.
import html as H, json, os, re, secrets, time
from . import config, gustave as G
from .francais import plat

MAXI = 6_000_000; VERSIONS = 12
REGLES = "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data: blob:; font-src data:; media-src data: blob:; connect-src 'none'; form-action 'none'; base-uri 'none'; frame-ancestors 'self'; sandbox allow-scripts allow-modals"
CREEE = re.compile(r"Page créée : (.+) \[([0-9a-f]{8})\]$")
def dossier():
    from gi.repository import GLib
    return os.path.join(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS) or os.path.expanduser("~"), "GUSTAVE", "Pages")
def _f(): return os.path.join(G.DOSSIER, "pages.json")
def _lire():
    try: d = json.load(open(_f(), encoding="utf-8")); return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}
def trouver(i): return _lire().get(str(i))
def liste(): return [dict(x, id=i, versions=len(x["f"])) for i, x in sorted(_lire().items(), key=lambda y: -y[1]["t"])][:200]

BASE = """<style>:root{color-scheme:light dark;--fond:#fff;--carte:#f5f5f6;--texte:#171717;--second:#5c5c63;--bord:rgba(0,0,0,.12);--accent:#8f4f10;--doux:#f3e4d3}@media(prefers-color-scheme:dark){:root{--fond:#121214;--carte:#1c1c1f;--texte:#f2f2f4;--second:#a1a1a8;--bord:rgba(255,255,255,.13);--accent:#f0b378;--doux:#3a2a1a}}
*{box-sizing:border-box}body{margin:0;background:var(--fond);color:var(--texte);font:16px/1.6 Inter,system-ui,-apple-system,"Segoe UI",sans-serif}img,svg,canvas,video{max-width:100%;height:auto}</style>"""
def _complete(titre, h):
    """Une page entière, avec l'allure de GUSTAVE quand elle n'en a pas."""
    h = h.strip(); h = re.sub(r"^```\w*\s*|\s*```$", "", h)
    if not re.search(r"<html\b", h, re.I): return '<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%s</title>%s</head><body>%s</body></html>' % (H.escape(titre), BASE, h)
    if not re.match(r"\s*<!doctype", h, re.I): h = "<!doctype html>" + h
    return h if re.search(r"<meta[^>]+charset", h, re.I) else re.sub(r"(<head\b[^>]*>)", r'\1<meta charset="utf-8">', h, count=1, flags=re.I)

def creer(titre, html, id=""):
    titre = re.sub(r"\s+", " ", str(titre)).strip()[:80] or "Page"; html = _complete(titre, str(html))
    if len(html) > MAXI: raise ValueError("cette page est trop lourde")
    d = _lire(); i = str(id or ""); vieux = d.get(i)
    if not vieux: i = secrets.token_hex(4)
    try:
        if vieux and open(vieux["f"][-1], encoding="utf-8").read() == html: return i          # la même page : pas une version de plus
    except (OSError, IndexError): pass
    rep = dossier(); os.makedirs(rep, exist_ok=True); b = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', " ", titre).strip(" .") or "Page"; f = os.path.join(rep, "%s.html" % b); k = 2
    while os.path.exists(f): f = os.path.join(rep, "%s (%d).html" % (b, k)); k += 1
    with open(f, "w", encoding="utf-8", newline="\n") as o: o.write(html)
    d[i] = {"titre": titre, "t": time.time(), "f": ((vieux or {}).get("f") or [])[-(VERSIONS - 1):] + [f]}; config.ecrire_json(_f(), dict(sorted(d.items(), key=lambda x: -x[1]["t"])[:300]), 0o600, ensure_ascii=False); return i
def servir(i, v=-1):
    """(octets, nom du fichier) de cette page, ou None."""
    x = trouver(i)
    if not x: return None
    try: f = x["f"][int(v)]; return open(f, "rb").read(), os.path.basename(f)
    except (OSError, IndexError, ValueError): return None
def o_creer_page(titre, html, remplace=""):
    if remplace and not trouver(remplace): return "Erreur : cette page n'existe plus"
    return "Page créée : %s [%s]" % (re.sub(r"[\[\]\n]", " ", str(titre)).strip()[:80] or "Page", creer(titre, html, remplace))

# ---------------------------------------------------------------- d'un texte à une page
def _nombre(t):
    m = re.fullmatch(r"\s*[~≈]?\s*(-?\d[\d\s\u202f\u00a0]*(?:[.,]\d+)?)\s*(%|€|\$|£|k€|M€|Go|Mo|To|h|min|s|km|m|cm|mm|kg|g|W|Mbit/s|fps|i/s|ans?|jours?|mois)?\s*", t); return (float(re.sub(r"[\s\u202f\u00a0]", "", m.group(1)).replace(",", ".")), m.group(2) or "") if m else None
def _ligne(t):
    t = H.escape(t.strip()); t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t); return re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
def _barres(tete, L):
    """Un tableau dont une colonne est chiffrée devient aussi un graphique : on voit l'écart avant de lire les nombres."""
    for c in range(1, max(map(len, L), default=0)):
        V = [_nombre(l[c]) if len(l) > c else None for l in L]
        if len(L) < 2 or len(L) > 14 or not all(V) or len({u for _n, u in V}) > 1 or min(n for n, _u in V) < 0 or max(n for n, _u in V) <= 0: continue
        m = max(n for n, _u in V); return '<figure class="barres"><figcaption>%s</figcaption>%s</figure>' % (_ligne(tete[c]) if len(tete) > c else "", "".join('<div class="b"><span>%s</span><i><u style="width:%.1f%%"%s></u></i><b>%s</b></div>' % (_ligne(l[0]), 100 * n / m, ' class="m"' if n == m else "", _ligne(l[c])) for l, (n, _u) in zip(L, V)))
    return ""
STYLE = """<style>main{max-width:860px;margin:0 auto;padding:40px 24px 64px}h1{font-size:32px;line-height:1.2;font-weight:600;margin:0 0 8px;text-wrap:balance}h2{font-size:22px;font-weight:600;margin:40px 0 12px}h3{font-size:17px;font-weight:600;margin:24px 0 8px}p{margin:0 0 12px;max-width:70ch}.chapo{color:var(--second);font-size:18px}
.t{overflow-x:auto;margin:16px 0;border:1px solid var(--bord);border-radius:12px}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}th,td{text-align:left;padding:12px 16px;border-bottom:1px solid var(--bord);vertical-align:top}tr:last-child td{border-bottom:0}th{font-weight:600;background:var(--carte)}
ul,ol{padding-left:22px;margin:0 0 16px}li{margin:6px 0}ol.etapes{list-style:none;padding:0;counter-reset:e;display:grid;gap:12px}ol.etapes li{counter-increment:e;display:grid;grid-template-columns:36px 1fr;gap:12px;margin:0;padding:14px 16px;background:var(--carte);border-radius:12px}ol.etapes li::before{content:counter(e);width:28px;height:28px;border-radius:50%;background:var(--accent);color:var(--fond);display:grid;place-items:center;font-weight:600;font-size:15px}
.barres{margin:20px 0;display:grid;gap:10px}.barres figcaption{color:var(--second)}.b{display:grid;grid-template-columns:minmax(90px,180px) 1fr auto;gap:12px;align-items:center}.b i{height:14px;border-radius:4px;background:var(--carte);overflow:hidden}.b u{display:block;height:100%;background:var(--second);opacity:.55;border-radius:4px}.b u.m{background:var(--accent);opacity:1}.b b{font-variant-numeric:tabular-nums;font-weight:600}
code{font:.92em ui-monospace,Consolas,monospace;background:var(--carte);padding:2px 6px;border-radius:6px}pre{background:var(--carte);padding:16px;border-radius:12px;overflow-x:auto}pre code{background:none;padding:0}img{border-radius:12px;margin:8px 0}blockquote{margin:16px 0;padding:14px 18px;background:var(--doux);border-radius:12px}@media(max-width:560px){main{padding:24px 16px 48px}.b{grid-template-columns:1fr auto}.b i{grid-column:1/-1;order:3}}@media print{main{padding:0}}</style>"""
def corps(titre, texte, images=()):
    """Le corps d'une page à partir d'un texte simple : titres, listes, étapes, tableaux, citations, blocs de code."""
    R = ["<main><h1>%s</h1>" % _ligne(titre)]; L = str(texte).replace("\r", "").split("\n"); i = 0; premier = True
    if L and re.sub(r"\W", "", plat(re.sub(r"^#+\s*", "", L[0]))) == re.sub(r"\W", "", plat(titre)): L = L[1:]
    while i < len(L):
        l = L[i]
        if not l.strip(): i += 1; continue
        if l.startswith("```"):
            j = next((k for k in range(i + 1, len(L)) if L[k].startswith("```")), len(L)); R.append("<pre><code>%s</code></pre>" % H.escape("\n".join(L[i + 1:j]))); i = j + 1; premier = False; continue
        m = re.match(r"(#{1,6})\s+(.+)", l)
        if m: R.append("<h%d>%s</h%d>" % ((2 if len(m.group(1)) < 3 else 3,) + (_ligne(m.group(2)),) + (2 if len(m.group(1)) < 3 else 3,))); i += 1; premier = False; continue
        if re.match(r"\s*\|.*\|\s*$", l):
            T = []
            while i < len(L) and re.match(r"\s*\|.*\|\s*$", L[i]):
                if not re.fullmatch(r"[\s|:-]+", L[i]): T.append([c.strip() for c in L[i].strip().strip("|").split("|")])
                i += 1
            if T: R.append(_barres(T[0], T[1:]) + '<div class="t"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % ("".join("<th>%s</th>" % _ligne(c) for c in T[0]), "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % _ligne(c) for c in x) for x in T[1:])))
            premier = False; continue
        m = re.match(r"\s*(?:([-*•])|(\d+)[.)])\s+(.+)", l)
        if m:
            n = bool(m.group(2)); X = []
            while i < len(L) and (q := re.match(r"\s*(?:([-*•])|(\d+)[.)])\s+(.+)", L[i])) and bool(q.group(2)) == n: X.append(q.group(3)); i += 1
            R.append(("<ol class=\"etapes\">%s</ol>" if n else "<ul>%s</ul>") % "".join("<li><span>%s</span></li>" % _ligne(x) for x in X)); premier = False; continue
        if l.startswith(">"):
            X = []
            while i < len(L) and L[i].startswith(">"): X.append(L[i].lstrip("> ")); i += 1
            R.append("<blockquote>%s</blockquote>" % "<br>".join(map(_ligne, X))); continue
        X = []
        while i < len(L) and L[i].strip() and not re.match(r"\s*(?:[-*•]|\d+[.)])\s|#{1,6}\s|\s*\||>|```", L[i]): X.append(_ligne(L[i])); i += 1
        if not X: X = [_ligne(l)]; i += 1
        R.append('<p%s>%s</p>' % (' class="chapo"' if premier else "", "<br>".join(X))); premier = False
    R += ['<img alt="%s" src="%s">' % (H.escape(a), u) for a, u in images]; return STYLE + "".join(R) + "</main>"
def depuis_texte(titre, texte, images=(), id=""): return creer(titre, corps(titre, texte, images), id)
def image_en_ligne(f):
    """Une image du PC, glissée dans la page : la page reste un seul fichier, et n'a pas besoin du réseau."""
    import base64, mimetypes
    b = open(f, "rb").read()
    if len(b) > 2_500_000:
        try:
            from PIL import Image; import io
            im = Image.open(f).convert("RGB"); im.thumbnail((1600, 1600)); o = io.BytesIO(); im.save(o, "JPEG", quality=86); return "data:image/jpeg;base64," + base64.b64encode(o.getvalue()).decode()
        except Exception: pass
    return "data:%s;base64,%s" % (mimetypes.guess_type(f)[0] or "image/png", base64.b64encode(b).decode())

# ---------------------------------------------------------------- quand en faire une
VOULUE = re.compile(r"\b(?:(?:fais|cree|creer|genere|montre|prepare|donne|presente|mets|affiche|dessine)\w*[- ](?:moi )?(?:(?:ca|cela|le|la|les|tout) )?(?:sous (?:la )?forme (?:de |d')|dans |en |avec )?(?:une?|la|le|des)? ?(?:belle |jolie |petite? |vraie )?(?:page(?: web| html)?|infographie|artefacts?|artifacts?|tableau de bord|dashboard|frise(?: chronologique)?|graphique|diagramme|schema|maquette|fiche visuelle|visuel (?:clair|interactif)|comparatif visuel))\b")
def voulue(texte): p = plat(texte); return bool(VOULUE.search(p)) and not re.search(r"\b(?:site|ouvre|imprime|numero de|page \d+|premiere page|page d'accueil de)\b", p)
CONSIGNE = """Quand une réponse gagne à être vue (comparatif, chiffres, planning, étapes, schéma, maquette, petit outil), crée une page avec creer_page, puis dis en une phrase ce qu'elle montre. Une seule page HTML complète : style et script dedans, aucun lien extérieur, lisible en clair et en sombre, sur téléphone comme sur grand écran, texte d'au moins 14 px. Pas de dégradé violet, pas d'emoji, un seul accent de couleur. Une question simple reste une réponse écrite."""

def panneau(): return {"L": liste(), "dossier": dossier()}
def effacer(i):
    """La page et ses versions vont à la corbeille : elles se retrouvent."""
    from . import registre as J
    from .outils_gustave import PAR_NOM
    d = _lire(); x = d.pop(str(i), None)
    if not x: raise ValueError("Cette page n'est plus là")
    for f in x["f"]:
        if os.path.exists(f): J.executer(PAR_NOM["mettre_a_la_corbeille"], {"cible": f}, "Mettre à la corbeille la page « %s »" % x["titre"])
    config.ecrire_json(_f(), d, 0o600, ensure_ascii=False)
def ordonner(c):
    if c.get("faire") == "passage": from . import passage; return passage.page(str(c.get("id") or ""), c.get("choisi"), c.get("remarque"))
    f = c.get("faire")
    if f == "effacer": effacer(c.get("id"))
    elif f == "ouvrir":
        x = trouver(c.get("id"))
        if not x: raise ValueError("Cette page n'est plus là")
        from . import systeme as S
        S.detacher(["xdg-open", x["f"][-1]])
    elif f == "dossier": from . import systeme as S; os.makedirs(dossier(), exist_ok=True); S.detacher(["xdg-open", dossier()])
    else: raise ValueError("Demande inconnue")
    return panneau()
