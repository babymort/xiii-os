# OS XIII — les fichiers d'une réponse, dans la conversation : ce qu'une IA a écrit devient un vrai fichier, à voir, à télécharger ou à ouvrir. Personne n'a à le recopier.
#   ranger(f, base)        après une réponse : écrit les blocs de code qui sont des fichiers, y joint ce que les outils ont créé, et le montre dans la conversation
#   CONSIGNE               ce qu'on dit aux autres IA pour qu'elles rendent des fichiers entiers et nommés
#   ordonner({faire})      ouvrir, montrer dans son dossier, voir à côté
# Un .docx, un .xlsx, un .pptx ou un .pdf est fabriqué ici à partir du texte rendu : une IA qui n'écrit que du texte peut donc livrer un vrai document.
# Rien ne s'exécute : un programme livré est un fichier comme un autre. Une page s'ouvre isolée, comme les autres pages de GUSTAVE (visuels.py). Application développée par Matthieu Lamotte.
import json, os, re, subprocess, sys, time
from . import config, gustave as G
from .francais import plat

CONSIGNE = ("Quand ta réponse contient un fichier (page, programme, image SVG, tableau, document), donne-le en entier dans un seul bloc de code, avec son nom sur la première ligne du bloc : ```html nom=accueil.html. "
            "Pour un document Word, Excel, PowerPoint ou PDF, écris son contenu en markdown dans un bloc ```markdown nom=devis.docx : GUSTAVE fabrique le vrai fichier. N'explique pas comment l'enregistrer, c'est fait tout seul. ")
GENRES = {"html": ".html", "svg": ".svg", "css": ".css", "javascript": ".js", "js": ".js", "typescript": ".ts", "ts": ".ts", "tsx": ".tsx", "jsx": ".jsx", "python": ".py", "py": ".py", "json": ".json", "csv": ".csv", "yaml": ".yaml", "yml": ".yml", "xml": ".xml", "sql": ".sql", "c": ".c", "cpp": ".cpp", "c++": ".cpp", "arduino": ".ino",
          "java": ".java", "kotlin": ".kt", "go": ".go", "rust": ".rs", "php": ".php", "ruby": ".rb", "swift": ".swift", "lua": ".lua", "gdscript": ".gd", "bash": ".sh", "sh": ".sh", "powershell": ".ps1", "batch": ".bat", "ini": ".ini", "toml": ".toml", "srt": ".srt", "vtt": ".vtt", "ics": ".ics", "vcf": ".vcf", "latex": ".tex", "mermaid": ".mmd", "fountain": ".fountain"}
DOCUMENTS = (".docx", ".xlsx", ".pptx", ".pdf")
BLOC = re.compile(r"^(`{3,}|~{3,})[ \t]*([\w+#.-]*)[ \t]*([^\n`]*)\n(.*?)\n\1[ \t]*$", re.S | re.M)
NOM = re.compile(r"(?:^|[\s\"'`*(:/\\])((?:[\w.-]+/)*[\w][\w.-]*\.[A-Za-z][A-Za-z0-9]{0,8})\b")
SUR = re.compile(r"[^\w .()-]")

def dossier(f):
    from gi.repository import GLib
    d = os.path.join(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS) or os.path.expanduser("~/Documents"), "GUSTAVE", "Créations", SUR.sub(" ", f.titre or "Conversation").strip(" .")[:60] or "Conversation"); return d
def _nom(info, avant, corps, ext):
    """Le nom que l'IA donne à ce bloc : sur sa première ligne, juste avant, ou dans un premier commentaire."""
    m = re.search(r"(?:nom|name|title|file(?:name)?|fichier)\s*=\s*[\"']?([^\"'\s]+\.\w{1,9})", info, re.I)
    if m: return m.group(1), True
    m = NOM.fullmatch(info.strip()) or NOM.search(" " + info.strip()) if info.strip() else None
    if m: return m.group(1), True
    l = (avant.rstrip().rsplit("\n", 1) or [""])[-1].strip()
    if len(l) < 120 and (m := NOM.search(" " + l)) and (re.search(r"[*`:#]|fichier|nomm", l)): return m.group(1), True
    m = re.match(r"\s*(?:#|//|/\*|<!--|;|--)\s*(?:fichier\s*:|file\s*:)?\s*((?:[\w.-]+/)*[\w.-]+\.\w{1,9})\s*(?:\*/|-->)?\s*\n", corps)
    if m: return m.group(1), True
    return "", False
def extraire(texte):
    """[(nom, contenu)] : les fichiers que contient cette réponse. Un bout de code montré en passant n'en est pas un."""
    L, i = [], 0
    for m in BLOC.finditer(texte):
        g, info, c = m.group(2).lower(), m.group(3), m.group(4); ext = GENRES.get(g, ""); n, dit = _nom(info if "." not in m.group(2) else m.group(2) + " " + info, texte[max(0, m.start() - 200):m.start()], c, ext)
        entier = bool(re.search(r"<!doctype html|<html[\s>]|^\s*<svg[\s>]", c, re.I)); lignes = c.count("\n") + 1
        if not dit and not (ext and (entier or lignes >= 25 and g not in ("bash", "sh", "powershell", "batch"))): continue
        if dit and lignes < 3 and not entier: continue               # « ouvre `index.html` » suivi d'une commande d'une ligne
        i += 1
        if not n: t = re.search(r"<title[^>]*>([^<]{2,60})", c, re.I); n = (re.sub(r"[^a-z0-9]+", "-", plat(t.group(1))).strip("-") if t else {"html": "page", "svg": "image"}.get(g, "fichier") + ("-%d" % i if i > 1 else "")) + ext
        n = "/".join(x for x in n.replace("\\", "/").split("/") if x not in ("", ".", ".."))
        if n: L = [x for x in L if x[0] != n] + [(n, c)]              # la même IA redonne parfois le fichier corrigé plus bas : le dernier compte
    return L
def _libre(p):
    b, e = os.path.splitext(p); i = 2
    while os.path.exists(p): p = "%s (%d)%s" % (b, i, e); i += 1
    return p
def ecrire(f, L):
    """Écrit ces fichiers dans le dossier de la conversation. Une nouvelle version ne remplace jamais l'ancienne en silence : elle prend sa place, et l'ancienne reste dans « Avant »."""
    d = dossier(f); R = []
    for n, c in L[:30]:
        p = os.path.join(d, *[SUR.sub("_", x)[:80] for x in n.split("/")[-4:]]); e = os.path.splitext(p)[1].lower(); os.makedirs(os.path.dirname(p), exist_ok=True)
        try:
            if os.path.exists(p):
                if e not in DOCUMENTS and open(p, encoding="utf-8", errors="replace").read() == c + "\n": R.append(p); continue
                a = os.path.join(d, "Avant"); os.makedirs(a, exist_ok=True); os.replace(p, _libre(os.path.join(a, os.path.basename(p))))
            if e in DOCUMENTS:
                from . import documents
                documents.ecrire(p, c)
            else:
                with open(p, "w", encoding="utf-8", newline="\n") as s: s.write(c + "\n")
            R.append(p)
        except Exception as x: print("livraison :", p, x, file=sys.stderr)
    return R
def _page(p): return p.lower().endswith((".html", ".htm", ".svg"))
def fiche(k, p):
    e = os.path.splitext(p)[1].lower()
    return {"k": k, "nom": os.path.basename(p), "taille": os.path.getsize(p), "voir": "page" if _page(p) else "image" if e in (".png", ".jpg", ".jpeg", ".webp", ".gif") else "film" if e in (".mp4", ".webm") else "son" if e in (".mp3", ".wav", ".ogg", ".m4a") else "", "ici": p.replace(os.path.expanduser("~"), "~", 1)}
def montrer(L): return [fiche(k, p) for k, p in enumerate(L) if os.path.isfile(p)]
def ranger(f, base):
    """À la fin d'une réponse. f : la conversation (distance.Fil) ; base : où elle commençait."""
    from . import registre as J, travaux as T
    d = f.d; M = [m for m in d.messages[base + 1:] if m["role"] == "assistant" and m.get("content")]
    if not M: return []
    F = [p for p in d.__dict__.pop("a_rendre", []) if os.path.isfile(p)]
    if d.renfort and d.renfort != "claude" or d.renfort == "claude" and not d.dossier or not d.renfort:
        L = [x for m in M for x in extraire(m["content"])]
        if L and not getattr(d, "prive", False): F += ecrire(f, L)
    if d.lot:
        try: F += [p for p in T.bilan("", "", [x for x in reversed(J.lire(n=200)) if x.get("lot") == d.lot])["fichiers"] if p not in F]
        except Exception as e: print("livraison :", e, file=sys.stderr)
    deja = {p for m in M for p in m.get("images") or []}; F = [p for p in dict.fromkeys(F) if os.path.isfile(p) and p not in deja][:30]
    if not F: return []
    M[-1]["fichiers"] = F
    from . import visuels as VI                                      # une page ou un dessin s'ouvre tout de suite à côté
    P = next((p for p in reversed(F) if _page(p) and os.path.getsize(p) < VI.MAXI), None)
    if P and not d.vues:
        try: i = VI.creer(os.path.basename(P), open(P, encoding="utf-8", errors="replace").read(), next((v["id"] for m in d.messages[:base] for v in m.get("vues") or [] if v.get("titre") == os.path.basename(P)), "")); d.montrer_visuel(i, os.path.basename(P)); M[-1]["vues"] = list(d.vues)
        except (OSError, ValueError) as e: print("livraison :", e, file=sys.stderr)
    f.dire("fichiers", n=len(d.messages) - 2, L=montrer(F)); return F

def _trouver(c):
    from . import distance as D
    f = D.fil(str(c.get("id") or "")); m = f.d.messages[1 + int(c["n"])] if f else {}; L = m.get("fichiers") or []; k = int(c.get("k", -1))
    if not 0 <= k < len(L) or not os.path.isfile(L[k]): raise ValueError("Ce fichier n'est plus là")
    return f, m, L[k]
def panneau(): return {}
def ordonner(c):
    try: f, m, p = _trouver(c)
    except (KeyError, TypeError, IndexError): raise ValueError("Ce fichier n'est plus là")
    from . import systeme as S
    x = c.get("faire")
    if x == "voir":
        from . import visuels as VI
        t = os.path.basename(p); return {"visuel": VI.creer(t, open(p, encoding="utf-8", errors="replace").read(), next((v["id"] for v in m.get("vues") or [] if v.get("titre") == t), "")), "titre": t}
    if x == "dossier":
        if sys.platform == "win32": subprocess.Popen(["explorer", "/select,", os.path.normpath(p)])
        else: S.detacher(["xdg-open", os.path.dirname(p)])
        return {"ok": True}
    if x == "ouvrir":                                                # un programme livré par une IA ne se lance pas d'un clic
        if re.search(r"\.(?:exe|msi|bat|cmd|ps1|vbs|js|jse|wsf|scr|com|sh|py|pyw|reg|lnk|jar|desktop|appimage|hta)$", p, re.I): raise ValueError("Ce fichier est un programme : ouvre son dossier et lance-le toi-même si tu l'as relu")
        S.detacher(["xdg-open", p]); return {"ok": True}
    raise ValueError("Demande inconnue")
