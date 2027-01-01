# OS XIII — ajouter une diapo à une présentation qui existe (GU7b), au milieu ou à la fin, avec le style de celle d'à côté.
#   ajouter(p, texte, apres)   texte : « ## Titre », puis une ligne par point. apres : le numéro de la diapo qu'elle suit ; 0 au début ; None à la fin. Rend son numéro
#   mener(m, texte, J)         « ajoute une diapo sur le budget après la 3 dans pitch.pptx » ; None si ce n'est pas la demande
# Application développée par Matthieu Lamotte.
import copy, os, re
from .francais import plat

def _ecrire(cadre, L):
    """Remplit un cadre de texte en gardant la police, la taille, la couleur et la puce du premier paragraphe."""
    from pptx.oxml.ns import qn
    P = cadre.paragraphs; q = next((x for x in P if x.runs), P[0]); modele = copy.deepcopy(q._p); puce = bool(q.runs) and bool(re.match(r"\s*[•–-]\s", "".join(r.text for r in q.runs)))
    for x in list(P): x._p.getparent().remove(x._p)
    for l in L:
        n = copy.deepcopy(modele); R = n.findall(qn("a:r")); [n.remove(x) for x in list(n) if x.tag in (qn("a:br"), qn("a:fld")) or x in R[1:]]; cadre._txBody.append(n)
        t = ("•  " if puce else "") + l
        if R: R[0].find(qn("a:t")).text = t
        else:
            from pptx.text.text import _Paragraph
            _Paragraph(n, cadre).add_run().text = t
def _corps(s):
    """Le cadre qui porte le texte principal, hors titre."""
    t = s.shapes.title; C = [x for x in s.shapes if x.has_text_frame and (t is None or x.shape_id != t.shape_id) and not (x.is_placeholder and x.placeholder_format.type in (13, 15, 16))]; return max(C, key=lambda x: (len(x.text_frame.text) > 0, (x.width or 0) * (x.height or 0)), default=None)
def ajouter(p, texte, apres=None):
    import pptx
    from pptx.util import Pt
    L = [l.strip() for l in texte.strip().split("\n") if l.strip()]; titre = re.sub(r"^#+\s*|\*\*", "", L[0]); L = [re.sub(r"^(?:[-*•]|\d+[.)])\s+|\*\*", "", l).replace("**", "") for l in L[1:]]
    if len(L) > 9: raise ValueError("neuf points au plus sur une diapo, sinon le texte déborde")
    P = pptx.Presentation(p); S = list(P.slides); n = len(S); apres = n if apres is None else apres
    if not 0 <= apres <= n: raise ValueError("cette présentation a %d diapo%s" % (n, "s" * (n > 1)))
    bon = lambda s: s.shapes.title is not None and (c := _corps(s)) is not None and c.text_frame.text.strip()          # une voisine avec un titre et du texte : la première diapo et les images seules ne montrent pas le style
    ordre = sorted(range(n), key=lambda i: (abs(i - max(0, apres - 1)), i)); m = next((S[i] for i in ordre if bon(S[i]) and (i or n < 3)), None) or next((s for s in S if s.shapes.title is not None), None)
    s = P.slides.add_slide(m.slide_layout if m is not None else P.slide_layouts[min(1, len(P.slide_layouts) - 1)]); corps = _corps(m) if m is not None else None
    for x in [x for x in s.placeholders if x.placeholder_format.type not in (1, 3)]:
        if corps is None or not corps.is_placeholder or x.placeholder_format.idx != corps.placeholder_format.idx: x._element.getparent().remove(x._element)
    def reprendre(x, y):                                              # même place, même police que la voisine
        y._element.getparent().replace(y._element, e := copy.deepcopy(x._element)); return next(z for z in s.shapes if z._element is e)
    if m is not None:
        if m.background.fill.type is not None and m._element.cSld.bg is not None and not m._element.cSld.bg.xpath(".//a:blip"): s._element.cSld.insert(0, copy.deepcopy(m._element.cSld.bg))
        if s.shapes.title is not None and m.shapes.title is not None and m.shapes.title.text_frame.text.strip(): _ecrire(reprendre(m.shapes.title, s.shapes.title).text_frame, [titre])
        elif s.shapes.title is not None: s.shapes.title.text_frame.text = titre
        if corps is not None and L:
            y = next((x for x in s.placeholders if corps.is_placeholder and x.placeholder_format.idx == corps.placeholder_format.idx), None)
            if y is None: s.shapes._spTree.append(e := copy.deepcopy(corps._element)); y = next(z for z in s.shapes if z._element is e)
            else: y = reprendre(corps, y)
            _ecrire(y.text_frame, L)
    elif s.shapes.title is not None: s.shapes.title.text_frame.text = titre
    if L and not any(x.has_text_frame and L[0] in x.text_frame.text for x in s.shapes):
        t = s.shapes.title; h = (t.top + t.height if t is not None and t.top is not None else P.slide_height // 5); f = s.shapes.add_textbox(P.slide_width // 15, h + Pt(12), P.slide_width * 13 // 15, P.slide_height - h - Pt(40)).text_frame; f.word_wrap = True
        for k, l in enumerate(L): q = f.paragraphs[0] if not k else f.add_paragraph(); r = q.add_run(); r.text = "•  " + l; r.font.size = Pt(20); q.space_after = Pt(8)
    for k, x in enumerate(s.shapes._spTree.xpath(".//p:cNvPr"), 1): x.set("id", str(k + 1))          # deux formes copiées ne portent pas le même numéro
    I = P.slides._sldIdLst; e = list(I)[-1]; I.remove(e); I.insert(apres, e)
    from .documents import _sauver
    _sauver(P, p); return apres + 1

AJOUT = re.compile(r"^\W*(?:(?:peux|veux)[- ]tu |tu peux )?(?:ajoute|rajoute|insere|mets|met|cree|ajouter|rajouter|inserer|mettre)\w*(?:[- ]moi)?\s+(?:une |1 )?(?:nouvelle |autre )?(?:diapo(?:sitive)?|slide|page)\b")
def _rang(p):
    N = {"premiere": 1, "deuxieme": 2, "seconde": 2, "troisieme": 3, "quatrieme": 4, "cinquieme": 5, "sixieme": 6, "septieme": 7, "huitieme": 8}
    if re.search(r"\b(?:au|tout au) debut\b|\ben premier\b|\ben tete\b", p): return 0
    m = re.search(r"\b(apres|avant)\s+(?:la |le )?(?:diapo(?:sitive)?s?|slide|page|numero|n°)?\s*(?:numero |n° ?)?(\d{1,3}|%s)\b" % "|".join(N), p)
    if m: k = int(m.group(2)) if m.group(2).isdigit() else N[m.group(2)]; return k if m.group(1) == "apres" else max(0, k - 1)
    return None
def mener(m, texte, J=()):
    q, s, suite = texte.partition(":"); p = plat(q)
    if not AJOUT.match(p): return None
    f = next((x for x in J if x.lower().endswith(".pptx")), None) or next((x for x in m.dernier.get("fichiers") or [] if x.lower().endswith(".pptx") and os.path.exists(x)), None); n = re.search(r"([^\s«»\"]+\.pptx)|(?:dans|a|sur) (?:la |ma |le |mon )?(?:presentation|diaporama|powerpoint)\s+«?\s*([\w' -]{2,50}?)\s*»?(?:\s+(?:apres|avant|au debut|a la fin|sur)\b|\W*$)", q if ".pptx" in q else p)
    if n: L = [x for x in m.cibles(n.group(1) or n.group(2))[0] if x.lower().endswith(".pptx")]; f = L[0] if L else f
    if not f: return None if not re.search(r"diapo|slide|pptx|presentation", p) else m.dire("Dans quelle présentation ? Joins le fichier, ou donne son nom.")
    u = re.search(r"\b(?:sur|a propos de|qui parle de|intitulee?|avec le titre|pour)\s+(?!la diapo|la page)(.+?)(?=\s+(?:apres|avant|au debut|a la fin|en premier|dans (?:la |ma |mon |le )?(?:presentation|diaporama|powerpoint|\S+\.pptx))\b|\W*$)", p); sujet = q[u.start(1):u.end(1)].strip(" «»\"") if u and len(plat(q)) == len(q) else (u.group(1) if u else "")
    sujet = re.sub(r"(?i)^(?:le |la |les |l['’]|notre |nos )", "", sujet); suite = suite.strip()
    if suite:
        L = [x.strip(" -•\t") for x in re.split(r"\n|;", suite) if x.strip(" -•\t")]
        if len(L) == 1 and not sujet: sujet, L = L[0], []
        elif len(L) == 1: L = [x.strip() for x in re.split(r",(?!\d)", L[0]) if x.strip()]
        elif not sujet: sujet, L = L[0], L[1:]
    elif not sujet: return m.demande("Quel titre, et quels points, pour cette diapo ?", "completer_fichier", "texte", fichier=[f])
    else:
        from . import documents
        t = m.modele("Tu prépares une diapo pour une présentation qui existe déjà. Réponds seulement par trois à cinq lignes courtes, une idée par ligne, sans titre ni introduction. N'invente ni nom, ni chiffre, ni date : écris « À compléter ».", [{"role": "user", "content": "La présentation dit ceci :\n<<<\n%s\n>>>\n\nLa diapo à écrire : %s" % (documents.lire(f)[:3500], sujet)}], flux=False, temperature=.3, max_tokens=220)
        L = [re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+|\*\*|^#+\s*", "", x).replace("**", "").strip() for x in t.split("\n")]; L = [x[:160] for x in L if x and plat(x).strip(" .:") != plat(sujet)][:5]
    k = _rang(p); a = {"apres": k} if k is not None else {}; r = m.faire("modifier_document", fichier=f, ajouter="## %s\n%s" % (sujet[:1].upper() + sujet[1:], "\n".join(L)), **a); m.note("completer", fichiers=[f]); v = re.search(r"diapo (\d+)", r or "")
    return m.dire(m.suite(r, "C'est ajouté dans **%s**, en diapo %s : **%s**%s" % (os.path.basename(f), v.group(1) if v else "?", sujet[:1].upper() + sujet[1:], "\n" + "\n".join("- " + x for x in L) if L else ".")))
