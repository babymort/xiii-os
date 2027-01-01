# OS XIII — les documents de GUSTAVE : crée, lit et modifie Word (.docx), Excel (.xlsx), PowerPoint (.pptx) et PDF, sans suite bureautique installée.
# Un document s'écrit une seule fois, en texte simple : # titre, ## partie, - liste, 1. liste numérotée, | tableau |, **gras**. L'extension décide du format.
#   ecrire(fichier, texte)      lire(fichier) → texte      remplacer / ajouter / valeur : modifient sans toucher à la mise en page
#   feuille_de_service(…), devis(…), rushes(…) → texte tout prêt, à partir du projet, de l'agenda et des fichiers. Ce qui manque est écrit « À compléter ».
# Application développée par Matthieu Lamotte.
import os, re, datetime, zipfile
from . import francais as F
from .francais import plat

EXT = {"word": ".docx", "docx": ".docx", "excel": ".xlsx", "xlsx": ".xlsx", "tableur": ".xlsx", "powerpoint": ".pptx", "power point": ".pptx", "pptx": ".pptx", "diaporama": ".pptx", "presentation": ".pptx", "diapos": ".pptx", "pdf": ".pdf"}
NOMS = {".docx": "Word", ".xlsx": "Excel", ".pptx": "PowerPoint", ".pdf": "PDF"}
VIDE = "À compléter"

# --- le texte simple, en blocs
def blocs(t):
    """[("titre", niveau, texte) | ("p", texte) | ("li", texte, numéro ou None) | ("t", lignes)]"""
    R = []
    for l in t.replace("\r", "").split("\n"):
        s = l.strip(); m = re.match(r"(#{1,6})\s+(.+)", s)
        if s.startswith("|") and s.count("|") > 1:
            c = [x.strip() for x in s.strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", x) for x in c): continue
            if R and R[-1][0] == "t" and not neuf: R[-1][1].append(c)
            else: R.append(("t", [c]))
            neuf = False; continue
        neuf = True
        if not s or re.fullmatch(r"[-*_]{3,}|```\w*", s): R.append(("", "")); continue
        n = re.match(r"(\d+)[.)]\s+(.+)", s); p = re.match(r"[-*•]\s+(.+)", s)
        if m: R.append(("titre", len(m.group(1)), re.sub(r"^[#*•–\s-]+", "", m.group(2)).strip("* ")))
        elif p: R.append(("li", p.group(1), None))
        elif n: R.append(("li", n.group(2), int(n.group(1))))
        elif R and R[-1][0] == "p": R[-1] = ("p", R[-1][1] + "\n" + s)
        else: R.append(("p", s))
    return [b for b in R if b[0]]
def gras(t): return [(x, i % 2 == 1) for i, x in enumerate(re.split(r"\*\*(.+?)\*\*", t)) if x]
def nu(t): return re.sub(r"\*\*(.+?)\*\*", r"\1", t)
def nombre(t):
    """« 1 200,50 € » → 1200.5 ; None si ce n'est pas un nombre seul."""
    m = re.fullmatch(r"(-?\d{1,3}(?:[ \u202f\xa0]\d{3})+|-?\d+)(?:[.,](\d{1,4}))?\s*(€|euros?)?", nu(str(t)).strip()); return None if not m or re.match(r"-?0\d", m.group(1)) else float(re.sub(r"\D", "", m.group(1)) + "." + (m.group(2) or "0")) * (-1 if m.group(1)[0] == "-" else 1)
def euros(x): return "{:,.2f} €".format(x).replace(",", " ").replace(".", ",")
def _large(L): n = max(map(len, L)); return [l + [""] * (n - len(l)) for l in L]
def _droite(T): return [i for i in range(len(T[0])) if any(nombre(l[i]) is not None for l in T[1:]) and all(nombre(l[i]) is not None or l[i] in ("", VIDE) for l in T[1:])]

# --- écrire
def ecrire(p, texte):
    """Écrit le document. Lève ValueError avec une raison lisible."""
    e = os.path.splitext(p)[1].lower(); f = {".docx": _word, ".xlsx": _excel, ".pptx": _diapos, ".pdf": _pdf}.get(e)
    if not f: raise ValueError("je sais écrire du Word, de l'Excel, du PowerPoint et du PDF, pas du « %s »" % e)
    B = blocs(texte)
    if not B: raise ValueError("le document est vide")
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True); t = os.path.join(os.path.dirname(p), ".~" + os.path.basename(p))
    try: f(t, B); os.replace(t, p)
    except ImportError: raise ValueError("il manque de quoi écrire du %s sur ce PC (Paramètres › Mises à jour)" % NOMS[e])
    finally:
        if os.path.exists(t): os.remove(t)

def _word(p, B, doc=None):
    import docx
    from docx.shared import Pt, Cm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    neuf = doc is None; d = doc or docx.Document()
    if neuf:
        s = d.sections[0]; s.page_width, s.page_height = Cm(21), Cm(29.7); s.left_margin = s.right_margin = Cm(2.2); s.top_margin = s.bottom_margin = Cm(2)
        for n, t in (("Normal", 11), ("Title", 24), ("Heading 1", 15), ("Heading 2", 13), ("Heading 3", 11.5)):
            st = d.styles[n]; st.font.name = "Arial"; st.font.size = Pt(t); st.font.color.rgb = RGBColor(0x11, 0x11, 0x13); rf = st.element.get_or_add_rPr().get_or_add_rFonts(); [rf.set(qn("w:" + k), "Arial") for k in ("ascii", "hAnsi", "eastAsia", "cs")]; [rf.attrib.pop(qn("w:" + k), None) for k in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme")]
        for b in d.styles["Title"].element.iter(qn("w:pBdr")): b.getparent().remove(b); break
        d.styles["Normal"].paragraph_format.space_after = Pt(6); l = OxmlElement("w:lang"); l.set(qn("w:val"), "fr-FR"); d.styles["Normal"].element.get_or_add_rPr().append(l)
        d.core_properties.title = next((b[2] for b in B if b[0] == "titre"), ""); d.core_properties.author = ""; d.core_properties.comments = ""
    def runs(q, t, g=False):
        for i, x in enumerate(t.split("\n")):
            if i: q.add_run().add_break()
            for y, b in gras(x): q.add_run(y).bold = True if b or g else None
    premier = neuf
    for b in B:
        if b[0] == "titre": d.add_heading(nu(b[2]), 0 if premier and b[1] == 1 else max(1, min(3, b[1] - 1))).runs[0].bold = True
        elif b[0] == "p": runs(d.add_paragraph(), b[1])
        elif b[0] == "li" and b[2] is None: runs(d.add_paragraph(style="List Bullet"), b[1])
        elif b[0] == "li": runs(d.add_paragraph(), "%d. %s" % (b[2], b[1]))
        else:
            T = _large(b[1]); D = _droite(T); t = d.add_table(len(T), len(T[0])); t.style = "Table Grid"; bo = OxmlElement("w:tblBorders"); t._tbl.tblPr.append(bo)
            for k in ("top", "bottom", "insideH"): o = OxmlElement("w:" + k); [o.set(qn("w:" + a), v) for a, v in (("val", "single"), ("sz", "4"), ("color", "C8C8CE"))]; bo.append(o)
            for k in ("left", "right", "insideV"): o = OxmlElement("w:" + k); o.set(qn("w:val"), "nil"); bo.append(o)
            for i, l in enumerate(T):
                for j, x in enumerate(l):
                    c = t.cell(i, j); q = c.paragraphs[0]; q.paragraph_format.space_after = Pt(2); q.paragraph_format.space_before = Pt(2); runs(q, x, i == 0 or plat(l[0]).startswith("total"))
                    if j in D: q.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                    if i == 0: o = OxmlElement("w:shd"); o.set(qn("w:val"), "clear"); o.set(qn("w:fill"), "ECECEF"); c._tc.get_or_add_tcPr().append(o)
            h = OxmlElement("w:tblHeader"); t.rows[0]._tr.get_or_add_trPr().append(h); d.add_paragraph().paragraph_format.space_after = Pt(4)
        premier = False
    d.save(p)

def _excel(p, B):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter as col
    w = openpyxl.Workbook(); s = w.active; s.title = "Feuille 1"; r = 1; larg = {}; premier = True
    T_ = [b for b in B if b[0] == "t"]; seul = len(T_) == 1
    def poser(i, j, x, **k):
        n = nombre(x); c = s.cell(i, j, n if n is not None else nu(x)); c.font = Font(name="Arial", size=k.get("t", 10), bold=k.get("g", False)); c.alignment = Alignment(vertical="top", wrap_text=k.get("plie", False))
        if n is None and str(c.value).startswith("="): c.value = nu(x); c.data_type = "s"                  # un texte qui commence par « = » reste un texte : jamais une formule venue d'ailleurs
        if n is not None: c.number_format = '#,##0.00\\ "€"' if "€" in x or "euro" in x else "#,##0.##" if n % 1 else "#,##0"
        return c
    for b in B:
        if b[0] == "titre":
            if premier: s.title = re.sub(r"[\\/*?:\[\]]", " ", b[2])[:31]
            r += 0 if premier else 1; poser(r, 1, b[2], t=15 if premier else 12, g=True); r += 1
        elif b[0] in ("p", "li"):
            for x in b[1].split("\n"): poser(r, 1, ("%d. " % b[2] if b[0] == "li" and b[2] else "• " if b[0] == "li" else "") + x); r += 1
        else:
            T = _large(b[1]); D = _droite(T); E = [plat(x) for x in T[0]]; r += 0 if r == 1 else 1; h = r; der = r
            q = next((i for i, x in enumerate(E) if re.match(r"qte|quantite|nb|nombre|jours?\b", x)), None); pu = next((i for i, x in enumerate(E) if re.match(r"pu\b|prix|tarif", x)), None); tt = next((i for i, x in enumerate(E) if x.startswith("total")), None); lig = {}
            for i, l in enumerate(T):
                tot = i > 0 and plat(nu(l[0])).startswith(("total", "tva"))
                for j, x in enumerate(l):
                    c = poser(r, j + 1, x, g=i == 0 or tot, plie=len(x) > 60); c.border = Border(bottom=Side(style="thin", color="D5D5DA")); larg[j] = max(larg.get(j, 9), min(60, len(nu(x)) + 3)); n = nombre(x); L = col(j + 1)
                    if i == 0: c.fill = PatternFill("solid", fgColor="ECECEF"); c.alignment = Alignment(horizontal="right" if j in D else "left", vertical="top"); continue
                    if n is None: continue
                    a = plat(nu(l[0]))                                # les totaux sont de vraies formules : ils suivent quand on change un chiffre, et seulement si le compte était déjà juste
                    if tot and "ttc" in a and {"ht", "tva"} <= set(lig): c.value = "=%s%d+%s%d" % (L, lig["ht"], L, lig["tva"])
                    elif tot and a.startswith("tva") and "ht" in lig and re.search(r"\d", a): c.value = "=%s%d*%s%%" % (L, lig["ht"], re.search(r"\d+(?:[.,]\d+)?", a).group().replace(",", "."))
                    elif tot and a.startswith("total") and der > h:
                        som = sum(nombre(y[j]) or 0 for y in T[1:der - h + 1])
                        if abs(som - n) < .011: c.value = "=SUM(%s%d:%s%d)" % (L, h + 1, L, der)
                    elif j == tt and None not in (q, pu) and None not in (nombre(l[q]), nombre(l[pu])) and abs(nombre(l[q]) * nombre(l[pu]) - n) < .011: c.value = "=%s%d*%s%d" % (col(q + 1), r, col(pu + 1), r)
                if tot: lig["tva" if plat(nu(l[0])).startswith("tva") else "ttc" if "ttc" in plat(l[0]) else "ht"] = r
                elif i: der = r
                r += 1
            if seul: s.freeze_panes = s.cell(h + 1, 1)
        premier = False
    for j, x in larg.items(): s.column_dimensions[col(j + 1)].width = x
    s.page_setup.orientation = "landscape" if len(larg) > 5 else "portrait"; s.page_setup.paperSize = 9; s.page_setup.fitToWidth = 1; s.page_setup.fitToHeight = 0; s.sheet_properties.pageSetUpPr = openpyxl.worksheet.properties.PageSetupProperties(fitToPage=True); w.save(p)

def _diapos(p, B):
    import pptx
    from pptx.util import Cm, Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.text import MSO_ANCHOR
    P = pptx.Presentation(); P.slide_width, P.slide_height = Cm(33.867), Cm(19.05); NOIR = RGBColor(0x11, 0x11, 0x13); G = []
    for b in B:                                                       # une partie = une diapo ; trop longue, elle continue sur la suivante
        if b[0] == "titre" and b[1] < 3: G.append([nu(b[2]), []])
        else:
            if not G: G.append(["", []])
            X = [("p", x) for x in b[1].split("\n")] if b[0] == "p" else [("p", "**%s**" % b[2])] if b[0] == "titre" else [b]
            for x in X:
                poids = lambda y: len(y[1]) if y[0] == "t" else 1 + len(y[1]) // 85
                if G[-1][1] and (sum(map(poids, G[-1][1])) + poids(x) > 11 or x[0] == "t" or G[-1][1][-1][0] == "t"): G.append([G[-1][0], []])
                if x[0] == "t" and len(x[1]) > 11:
                    for k in range(1, len(x[1]), 10): G[-1][1].append(("t", [x[1][0]] + x[1][k:k + 10])); G.append([G[-1][0], []])
                    G.pop()
                else: G[-1][1].append(x)
    def style(q, t, taille, g=False):
        for y, b in gras(t):
            r = q.add_run(); r.text = y; r.font.size = Pt(taille); r.font.bold = b or g; r.font.name = "Arial"; r.font.color.rgb = NOIR
    for i, (titre, L) in enumerate(G):
        une = i == 0 and len(G) > 1 and all(x[0] == "p" for x in L); s = P.slides.add_slide(P.slide_layouts[5]); t = s.shapes.title
        t.left, t.top, t.width, t.height = (Cm(2.2), Cm(6), Cm(29.4), Cm(4)) if une else (Cm(2.2), Cm(1.2), Cm(29.4), Cm(2.4)); t.text_frame.word_wrap = True; t.text_frame.vertical_anchor = MSO_ANCHOR.BOTTOM if une else MSO_ANCHOR.MIDDLE; q = t.text_frame.paragraphs[0]; q.alignment = 1; style(q, titre or "Présentation", 44 if une else 30, True)
        T = next((x[1] for x in L if x[0] == "t"), None)
        if T:
            T = _large(T); g = s.shapes.add_table(len(T), len(T[0]), Cm(2.2), Cm(4.4), Cm(29.4), Cm(1.1 * len(T))).table
            for a, l in enumerate(T):
                for j, x in enumerate(l): c = g.cell(a, j); c.fill.solid(); c.fill.fore_color.rgb = RGBColor(0xEC, 0xEC, 0xEF) if a == 0 else RGBColor(255, 255, 255); q = c.text_frame.paragraphs[0]; q.alignment = 3 if j in _droite(T) else 1; style(q, x, 14, a == 0)
        elif L:
            f = s.shapes.add_textbox(Cm(2.2), Cm(10.4) if une else Cm(4.4), Cm(29.4), Cm(5) if une else Cm(13)).text_frame; f.word_wrap = True
            for k, x in enumerate(L): q = f.paragraphs[0] if k == 0 else f.add_paragraph(); q.space_after = Pt(8); style(q, ("%d. " % x[2] if x[2] else "•  ") * (x[0] == "li") + x[1] if x[0] == "li" else x[1], 20)
    P.save(p)

def _pdf(p, B):
    import cairo, gi
    gi.require_version("Pango", "1.0"); gi.require_version("PangoCairo", "1.0")
    from gi.repository import Pango, PangoCairo, GLib
    W, H, M = 595.28, 841.89, 56; s = cairo.PDFSurface(p, W, H); c = cairo.Context(s); y = [M]; page = [1]
    s.set_metadata(cairo.PDF_METADATA_TITLE, nu(next((b[2] for b in B if b[0] == "titre"), "")))
    def texte(t, l, taille, g=False, droite=False):
        a = PangoCairo.create_layout(c); d = Pango.FontDescription("Inter, IBM Plex Sans, sans-serif"); d.set_absolute_size(taille * Pango.SCALE); d.set_weight(Pango.Weight.BOLD if g else Pango.Weight.NORMAL); a.set_font_description(d); a.set_width(int(l * Pango.SCALE)); a.set_wrap(Pango.WrapMode.WORD_CHAR); a.set_spacing(int(taille * .28 * Pango.SCALE))
        if droite: a.set_alignment(Pango.Alignment.RIGHT)
        a.set_markup("".join("<b>%s</b>" % GLib.markup_escape_text(x) if b else GLib.markup_escape_text(x) for x, b in gras(t)), -1); return a, a.get_pixel_size()[1]
    def pied():
        a, h = texte(str(page[0]), W - 2 * M, 8.5, droite=True); c.set_source_rgb(.45, .45, .48); c.move_to(M, H - 36); PangoCairo.show_layout(c, a)
    def place(h):
        if y[0] + h > H - M and y[0] > M: pied(); c.show_page(); page[0] += 1; y[0] = M; return True
    def montrer(a, x): c.set_source_rgb(.067, .067, .075); c.move_to(x, y[0]); PangoCairo.show_layout(c, a)
    def par(t, x, l, taille, apres, g=False, garde=0):
        for i, morceau in enumerate(t.split("\n")):
            a, h = texte(morceau, l, taille, g); place(min(h, H - 2 * M) + garde); montrer(a, x); y[0] += h + 2
        y[0] += apres
    for i, b in enumerate(B):
        if b[0] == "titre": y[0] += 0 if y[0] == M else 8; par(b[2], M, W - 2 * M, 22 if i == 0 else {1: 17, 2: 14}.get(b[1], 11.5), 6, True, 40)
        elif b[0] == "p": par(b[1], M, W - 2 * M, 10.5, 5)
        elif b[0] == "li":
            a, h = texte("%d." % b[2] if b[2] else "•", 20, 10.5); place(texte(b[1], W - 2 * M - 18, 10.5)[1]); montrer(a, M + 2); par(b[1], M + 18, W - 2 * M - 18, 10.5, 1)
        else:
            T = _large(b[1]); D = _droite(T); n = len(T[0]); L = [max(10, min(38, max(len(nu(l[j])) for l in T))) for j in range(n)]; k = (W - 2 * M) / sum(L); L = [x * k for x in L]; y[0] += 4
            def ligne(l, tete):
                C = [texte(x, L[j] - 10, 9.5, tete or plat(nu(l[0])).startswith("total"), j in D) for j, x in enumerate(l)]; h = max(z for _a, z in C) + 9
                if place(h) and not tete: ligne(T[0], True)
                if tete: c.set_source_rgb(.925, .925, .937); c.rectangle(M, y[0], W - 2 * M, h); c.fill()
                x = M; base = y[0]
                for j, (a, _z) in enumerate(C): y[0] = base + 4; montrer(a, x + 5); x += L[j]
                y[0] = base + h; c.set_source_rgb(.84, .84, .86); c.set_line_width(.5); c.move_to(M, y[0]); c.line_to(W - M, y[0]); c.stroke()
            for j, l in enumerate(T): ligne(l, j == 0)
            y[0] += 10
    pied(); s.finish()

# --- lire
def totaux(L):
    """« Total de la colonne … » : calculé ici, un petit modèle additionne mal. Une ligne de total déjà écrite n'est pas comptée deux fois."""
    R = ""
    for i, t in enumerate(L[0] if L else []):
        V = [v for l in L[1:] if len(l) > i and not plat(str(l[0])).startswith(("total", "tva")) for v in [nombre(l[i])] if v is not None]
        if len(V) > 1 and t: R += "\nTotal de la colonne « %s » : %s" % (t, "{:,.2f}".format(sum(V)).replace(",", " ").replace(".", ",").replace(",00", ""))
    return R
def _cellule(v):
    return "" if v is None else v.strftime("%d/%m/%Y %H:%M" if v.hour or v.minute else "%d/%m/%Y") if isinstance(v, datetime.datetime) else ("%.2f" % v).rstrip("0").rstrip(".").replace(".", ",") if isinstance(v, float) else str(v)
def feuilles(p):
    """[(nom de la feuille, lignes)], formules calculées quand Excel les a enregistrées ; celles de GUSTAVE le sont ici."""
    import openpyxl
    V, F_ = openpyxl.load_workbook(p, data_only=True), openpyxl.load_workbook(p); R = []
    for s in V.worksheets[:12]:
        f = F_[s.title]
        def val(l, c, fond=0):
            v, x = s.cell(l, c).value, f.cell(l, c).value
            if v is not None or not isinstance(x, str) or not x.startswith("=") or fond > 6: return v
            lit = lambda r: (lambda m: val(int(m.group(2)), openpyxl.utils.column_index_from_string(m.group(1)), fond + 1) or 0)(re.fullmatch(r"([A-Z]+)(\d+)", r))
            try:
                m = re.fullmatch(r"=SUM\(([A-Z]+)(\d+):\1(\d+)\)", x)
                if m: return sum(z for k in range(int(m.group(2)), int(m.group(3)) + 1) for z in [val(k, openpyxl.utils.column_index_from_string(m.group(1)), fond + 1)] if isinstance(z, (int, float)))
                m = re.fullmatch(r"=([A-Z]+\d+)([*+])([A-Z]+\d+|[\d.]+%)", x)
                if m: a, b = lit(m.group(1)), float(m.group(3)[:-1]) / 100 if m.group(3).endswith("%") else lit(m.group(3)); return round(a * b if m.group(2) == "*" else a + b, 4)
            except (TypeError, AttributeError): pass
            return x
        L = [[_cellule(val(i, j)) for j in range(1, min(s.max_column, 40) + 1)] for i in range(1, min(s.max_row, 2000) + 1)]; R.append((s.title, [l for l in L if any(l)]))
    return R
def lire(p):
    """Texte simple d'un .docx, .xlsx ou .pptx, tableaux compris."""
    e = os.path.splitext(p)[1].lower(); R = []
    tab = lambda T: "\n".join("| " + " | ".join(re.sub(r"\s*\n\s*", " ", x) for x in l) + " |" for l in T)
    if e == ".xlsx":
        X = feuilles(p)
        for n, L in X:
            k = next((i for i, l in enumerate(L) if sum(bool(x) for x in l) > 1), 0); R.append(("## %s\n" % n if len(X) > 1 else "") + "\n".join(" ".join(x for x in l if x) for l in L[:k]) + ("\n" if k else "") + tab(L[k:]) + totaux(L[k:]))
    elif e == ".pptx":
        import pptx
        for i, s in enumerate(pptx.Presentation(p).slides, 1):
            t = s.shapes.title; R.append("## %s" % (t.text_frame.text if t is not None and t.text_frame.text else "Diapo %d" % i))
            for f in s.shapes:
                if t is not None and f.shape_id == t.shape_id: continue
                if f.has_text_frame: R += [q.text for q in f.text_frame.paragraphs if q.text.strip()]
                elif getattr(f, "has_table", False) and f.has_table: R.append(tab([[c.text for c in l.cells] for l in f.table.rows]))
    elif e == ".docx":
        import docx
        for x in docx.Document(p).iter_inner_content():
            if hasattr(x, "rows"): R.append(tab([[c.text for c in l.cells] for l in x.rows])); continue
            n = x.style.name if x.style is not None else ""; m = re.match(r"Heading (\d)", n)
            if x.text.strip(): R.append(("# " if n == "Title" else "#" * (int(m.group(1)) + 1) + " " if m else "- " if n.startswith("List") else "") + x.text)
    else: raise ValueError("format inconnu")
    return "\n".join(R)

# --- modifier sans toucher à la mise en page
def fragile(p):
    """Ce que la bibliothèque perdrait en réenregistrant, ou « »."""
    if not p.lower().endswith(".xlsx"): return ""
    with zipfile.ZipFile(p) as z: N = z.namelist()
    return "ce classeur contient des graphiques ou des images que je perdrais en l'enregistrant" if any(n.startswith(("xl/charts", "xl/drawings", "xl/media", "xl/pivot")) for n in N) else ""
def _runs(q, a, b):
    """Remplace dans un paragraphe découpé en morceaux de styles différents : le texte neuf prend le style du début."""
    n = 0; pos = 0
    while True:
        R = list(q.runs); t = "".join(r.text for r in R); m = re.compile(re.escape(a), re.I).search(t, pos)
        if not m: return n
        i = 0; neuf = b; n += 1; pos = m.start() + len(b)
        for r in R:
            d, f = i, i + len(r.text); i = f
            if f <= m.start() or d >= m.end(): continue
            r.text = r.text[:max(0, m.start() - d)] + neuf + r.text[m.end() - d:] if m.end() < f else r.text[:max(0, m.start() - d)] + neuf; neuf = ""
def _paragraphes(d, e):
    if e == ".pptx":
        for s in d.slides:
            for f in s.shapes:
                if f.has_text_frame: yield from f.text_frame.paragraphs
                elif getattr(f, "has_table", False) and f.has_table: yield from (q for l in f.table.rows for c in l.cells for q in c.text_frame.paragraphs)
        return
    def dans(x):
        yield from x.paragraphs
        for t in x.tables:
            vus = set()
            for l in t.rows:
                for c in l.cells:
                    if c._tc not in vus: vus.add(c._tc); yield from dans(c)
    yield from dans(d)
    for s in d.sections: yield from dans(s.header); yield from dans(s.footer)
def _ouvrir(p):
    e = os.path.splitext(p)[1].lower()
    if fragile(p): raise ValueError(fragile(p))
    import importlib
    if e == ".xlsx": return e, importlib.import_module("openpyxl").load_workbook(p)
    if e in (".docx", ".pptx"): return e, getattr(importlib.import_module(e[1:]), "Document" if e == ".docx" else "Presentation")(p)
    raise ValueError("je sais modifier du Word, de l'Excel et du PowerPoint, pas du « %s »" % e)
def _sauver(d, p): t = os.path.join(os.path.dirname(p), ".~" + os.path.basename(p)); d.save(t); os.replace(t, p)

def remplacer(p, a, b):
    """Rend le nombre de remplacements ; n'écrit rien s'il n'y en a pas."""
    e, d = _ouvrir(p); n = 0
    if e == ".xlsx":
        for s in d.worksheets:
            for l in s.iter_rows():
                for c in l:
                    if isinstance(c.value, str) and not c.value.startswith("=") and re.search(re.escape(a), c.value, re.I): n += 1; v = re.sub(re.escape(a), lambda _m: b, c.value, flags=re.I); c.value = v; c.data_type = "s"
                    elif isinstance(c.value, (int, float)) and not isinstance(c.value, bool) and nombre(a) == c.value and nombre(b) is not None: n += 1; c.value = nombre(b)
    else: n = sum(_runs(q, a, b) for q in _paragraphes(d, e))
    if n: _sauver(d, p)
    return n
def _table(s):
    """(ligne d'en-tête, première ligne de total ou None, dernière ligne)"""
    plein = [i for i in range(1, s.max_row + 1) if sum(s.cell(i, j).value not in (None, "") for j in range(1, s.max_column + 1)) > 1]
    if not plein: return None
    f = plein[-1]; t = next((i for i in range(plein[0] + 1, f + 1) if plat(str(s.cell(i, 1).value or "")).startswith(("total", "tva"))), None); return plein[0], t, f
def ajouter(p, texte, apres=None):
    """Word : à la fin. Excel : une ligne (« transport ; 1 ; 180 » ou « transport 180 € »), avant les totaux. PowerPoint : une diapo."""
    from copy import copy
    if p.lower().endswith(".pptx"):
        from . import diapos
        return diapos.ajouter(p, texte, apres)
    e, d = _ouvrir(p)
    if e == ".docx": return _ajout_word(d, p, texte)
    s = d.active; T = _table(s)
    if not T: raise ValueError("je ne trouve pas de tableau dans ce classeur")
    h, t, f = T; m = re.match(r"(.+?)\s*[:,=]?\s*(\d[\d ]*(?:[.,]\d+)?\s*(?:€|euros?)?)\s*$", texte); V = [x.strip() for x in re.split(r"[;|\t]", texte.strip("| "))]; der = (t or f + 1) - 1
    form = [j for j in range(1, s.max_column + 1) if str(s.cell(der, j).value or "").startswith("=")]
    if len(V) == 1 and m:                                             # un libellé et un montant : le montant va dans la dernière colonne chiffrée qu'on remplit à la main, les quantités valent 1
        num = [j for j in range(2, s.max_column + 1) if j not in form and isinstance(s.cell(der, j).value, (int, float))]; V = [m.group(1).strip()[:1].upper() + m.group(1).strip()[1:]] + [""] * (s.max_column - 1)
        for j in num: V[j - 1] = "1"
        if num: V[num[-1] - 1] = m.group(2)
        elif s.max_column > 1: V[1] = m.group(2)
    n = t or f + 1; bas = s.max_row
    if n <= bas: s.move_range("A%d:%s%d" % (n, s.cell(1, s.max_column).column_letter, bas), rows=1, translate=True)
    for j in range(1, s.max_column + 1):
        c, a = s.cell(n, j), s.cell(der, j)
        if a.has_style: c._style = copy(a._style)
        x = V[j - 1] if j <= len(V) else ""
        if j in form and nombre(x) is None: from openpyxl.formula.translate import Translator; c.value = Translator(a.value, a.coordinate).translate_formula(c.coordinate)
        else:
            c.value = nombre(x) if nombre(x) is not None else x or None
            if isinstance(c.value, str): c.data_type = "s"
    if t:
        for i in range(t + 1, bas + 2):
            for j in range(1, s.max_column + 1):
                c = s.cell(i, j); a = s.cell(der, j)
                if i <= f + 1 and a.has_style and not c.has_style: c._style = copy(a._style)
                if re.match(r"=SUM\(([A-Z]+)\d+:\1\d+\)$", str(c.value or "")): L = c.column_letter; c.value = "=SUM(%s%d:%s%d)" % (L, h + 1, L, t)
    _sauver(d, p); return n
def _ajout_word(d, p, texte): t = os.path.join(os.path.dirname(p), ".~" + os.path.basename(p)); _word(t, blocs(texte), d); os.replace(t, p); return 1
def valeur(p, libelle, montant):
    """Change le chiffre de la ligne qui porte ce libellé. Rend (ligne, ancien, nouveau) ou None si elle est introuvable ou qu'il y en a plusieurs."""
    e, d = _ouvrir(p); M = [m for m in F.mots(libelle)]; R = []
    if e != ".xlsx": raise ValueError("ce n'est pas un tableur")
    for s in d.worksheets:
        for l in s.iter_rows():
            t = F.mots(" ".join(str(c.value) for c in l if isinstance(c.value, str) and not c.value.startswith("="))); N = [c for c in l if isinstance(c.value, (int, float)) and not isinstance(c.value, bool)]
            if M and N and all(any(F._proche(a, b) for b in t) for a in M): R.append((l[0].value, N[-1]))
    if len(R) != 1: return None
    n, c = R[0]; v = c.value; c.value = nombre(montant); _sauver(d, p); return str(n), _cellule(v), montant

# --- documents de tournage
def fiche_projet():
    try:
        from . import config, projets
        n = config.charger().get("projet_actif") or ""; return n, projets.fiche_de(n) if n else {}
    except Exception: return "", {}
JOURS = "lundi mardi mercredi jeudi vendredi samedi dimanche".split(); MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
def jour_long(iso): d = datetime.date.fromisoformat(iso); return "%s %d%s %s %d" % (JOURS[d.weekday()], d.day, "er" if d.day == 1 else "", MOIS[d.month - 1], d.year)
def _lignes(T): return "\n".join("| " + " | ".join(str(x).replace("|", "/") for x in l) + " |" for l in T)
def feuille_de_service(jour=None, notes=""):
    """À partir du projet actif, de l'agenda du jour et, si elle existe, d'une note."""
    from . import agenda_donnees as AG
    nom, f = fiche_projet(); auj = datetime.date.today().isoformat(); E = sorted((e for e in AG.locaux() if e.get("debut", "")[:10] >= auj), key=lambda e: e["debut"])
    t = next((e for e in E if re.search(r"tournage|captation|concert|plateau|prise", plat(e["titre"]))), None); debut = f.get("debut") if f.get("debut", "") >= auj else ""
    j = jour.isoformat() if jour else t["debut"][:10] if t else debut or (E[0]["debut"][:10] if E else auj); E = [e for e in E if e["debut"][:10] == j]
    lieu = (f.get("lieu") or "").strip() or next((e["lieu"] for e in E if e.get("lieu")), "") or VIDE; titre = (f.get("title") or nom or (E[0]["titre"] if E else "")).strip() or VIDE
    H = [[F.dire_heure(e["debut"][11:16]) if len(e["debut"]) > 11 else "", e["titre"], e.get("lieu", "")] for e in E] or [[VIDE, x, ""] for x in ("Arrivée de l'équipe", "Prêt à tourner", "Pause repas", "Fin de tournage")]
    return "# Feuille de service\n%s\n\n| Projet | %s |\n| Date | %s |\n| Lieu | %s |\n| Client | %s |\n| Contact sur place | %s |\n\n## Horaires\n%s\n\n## Équipe\n%s\n\n## Matériel\n- %s\n\n## À savoir\n%s\n" % (
        "**%s**, %s" % (titre, jour_long(j)), titre, jour_long(j), lieu, (f.get("client") or "").strip() or VIDE, VIDE, _lignes([["Heure", "Quoi", "Où"]] + H),
        _lignes([["Poste", "Nom", "Téléphone", "Arrivée"]] + [[x, "", "", ""] for x in ("Réalisation", "Image", "Son", "Lumière", "Régie")]), VIDE, "\n".join("- " + x.strip("-• ") for x in notes.split("\n") if x.strip()) or "- Accès, stationnement, météo : " + VIDE.lower())
def lignes_devis(t):
    """« 2 jours de tournage à 450, montage 300 € » → [(libellé, quantité, prix)]"""
    R = []
    for x in re.split(r"\s*(?:[;\n]|,(?!\d)|\bet\b|\bplus\b)\s*", t):
        m = re.match(r"(?i)\s*(?:(\d+(?:[.,]\d+)?)\s*(?:x\s+)?(jours?|journées?|heures?|h|nuits?|demi-journées?)?\s*(?:de\s+|d['’])?)?(.*?[^\W\d_].*?)\s*(?:à|a|:|=|x|pour)?\s*(\d[\d \u202f]*(?:[.,]\d+)?)\s*(?:€|euros?)?\s*(?:ht)?\s*(?:(?:par|/|l['’]|la|le)\s*\w+|chacune?|pièce)?[ .]*$", x.strip())
        if m and m.group(3): u = (m.group(2) or "").lower(); u = {"h": "heure"}.get(u, u.rstrip("s")); l = m.group(3).strip(" -–"); R.append((l[:1].upper() + l[1:] + (" (%s)" % u if u else ""), nombre((m.group(1) or "1")) or 1, nombre(m.group(4)) or 0))
    return R
def devis(L, client="", tva=None):
    """L : [(libellé, quantité, prix HT)]. L'émetteur et la franchise de TVA viennent de FACTURO XIII."""
    from . import facturo as FA
    e = FA.charger()["emetteur"]; tva = (0 if e.get("franchise") else 20) if tva is None else tva; ht = round(sum(q * p for _l, q, p in L), 2); j = datetime.date.today(); nom, f = fiche_projet(); q_ = lambda x: ("%g" % x).replace(".", ",")
    T = [["Désignation", "Qté", "PU HT", "Total HT"]] + [[l, q_(q), euros(p), euros(q * p)] for l, q, p in L] + [["Total HT", "", "", euros(ht)]] + ([["TVA %s %%" % q_(tva), "", "", euros(ht * tva / 100)], ["Total TTC", "", "", euros(ht + ht * tva / 100)]] if tva else [])
    return "# Devis\n**%s**%s%s\n\nClient : %s\nDate : %s\nValable jusqu'au : %s%s\n\n%s\n\n%sBon pour accord, date et signature :\n" % (
        e.get("nom") or "Votre nom : " + VIDE.lower(), "\n" + e["adresse"] if e.get("adresse") else "", "\nSIRET " + e["siret"] if e.get("siret") else "\nSIRET : " + VIDE.lower(), client or VIDE, j.strftime("%d/%m/%Y"), (j + datetime.timedelta(30)).strftime("%d/%m/%Y"), "\nProjet : " + (f.get("title") or nom) if nom else "", _lignes(T), "" if tva else "TVA non applicable, art. 293 B du CGI.\n\n")
VIDEO = (".mov", ".mxf", ".mp4", ".m4v", ".mts", ".m2ts", ".avi", ".mkv", ".braw", ".r3d", ".crm", ".insv", ".wav", ".bwf")
def rushes(dossier):
    """Liste des vidéos et des sons d'un dossier : nom, durée, poids, date. « » s'il n'y en a pas."""
    from .rapport_pdf import duree_s, hms, humain
    L = [(p, os.stat(p)) for r, _d, N in os.walk(dossier) for n in sorted(N) if n.lower().endswith(VIDEO) and not n.startswith(".") for p in [os.path.join(r, n)]][:2000]
    if not L: return ""
    D = [duree_s(p) for p, _s in L]; T = [["Fichier", "Dossier", "Durée", "Poids", "Date"]] + [[os.path.basename(p), os.path.relpath(os.path.dirname(p), dossier).replace(".", "") if os.path.dirname(p) != dossier else "", hms(d) if d else "?", humain(s.st_size), datetime.datetime.fromtimestamp(s.st_mtime).strftime("%d/%m/%Y %H:%M")] for (p, s), d in zip(L, D)]
    return "# Rapport de rushes\n**%s**, %s\n\n%d fichiers, %s, %s de rushes%s.\n\n%s\n" % (os.path.basename(dossier), datetime.date.today().strftime("%d/%m/%Y"), len(L), humain(sum(s.st_size for _p, s in L)), hms(sum(d or 0 for d in D)), "" if all(D) else " (durée inconnue pour %d)" % sum(not d for d in D), _lignes(T))
