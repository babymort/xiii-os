#!/usr/bin/env python3
# OS XIII — fabrique config/includes.chroot/usr/share/xiii/competences/depot.zip : les skills de .claude/skills donnés à GUSTAVE.
# Seuls les textes (.md) et les licences y vont, jamais les scripts. Même entrée, même fichier à l'octet près.
#   python3 outils/competences.py            écrit l'archive
#   python3 outils/competences.py --verifier  code de sortie 1 si elle n'est plus à jour, ou si un skill n'a pas de ligne dans outils/competences.txt
# Application développée par Matthieu Lamotte.
import io, os, re, sys, zipfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = os.path.join(R, ".claude", "skills"); Z = os.path.join(R, "config/includes.chroot/usr/share/xiii/competences/depot.zip")

def fabriquer():
    index = open(os.path.join(R, "outils/competences.txt"), encoding="utf-8").read(); noms = [l.split("|")[0] for l in index.splitlines()]; la = sorted(x for x in os.listdir(S) if os.path.isfile(os.path.join(S, x, "SKILL.md")))
    if sorted(noms) != la: sys.exit("outils/competences.txt et .claude/skills diffèrent : %s" % ", ".join(sorted(set(noms) ^ set(la))))
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        def poser(n, d): i = zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0)); i.external_attr = 0o644 << 16; i.create_system = 3; z.writestr(i, d, zipfile.ZIP_DEFLATED, 9)
        poser("index.txt", index); poser("SOURCES.md", open(os.path.join(S, "SOURCES.md"), "rb").read())
        for n in la:
            L = sorted(os.path.relpath(os.path.join(c, f), os.path.join(S, n)).replace(os.sep, "/") for c, _d, fs in os.walk(os.path.join(S, n)) for f in fs)
            if not any(re.match(r"licen[sc]e|copying", x, re.I) for x in L): sys.exit("%s : pas de licence" % n)
            for x in L:
                if x.lower().endswith(".md") and x.split("/")[0] not in ("CONTRIBUTING.md", "CHANGELOG.md", "tests", "evals") or re.match(r"(?:licen[sc]e|copying|notice)", os.path.basename(x), re.I): poser(n + "/" + x, open(os.path.join(S, n, x), "rb").read())
    return b.getvalue()

d = fabriquer()
if "--verifier" in sys.argv:
    ancien, neuf = (zipfile.ZipFile(x) for x in (Z, io.BytesIO(d))); ok = {i.filename: i.CRC for i in ancien.infolist()} == {i.filename: i.CRC for i in neuf.infolist()}       # l'octet près dépend de la version de zlib
    print("OK        compétences du dépôt à jour" if ok else "ÉCHEC     relancer outils/competences.py"); sys.exit(not ok)
os.makedirs(os.path.dirname(Z), exist_ok=True); open(Z, "wb").write(d); print("%s : %d Ko" % (os.path.relpath(Z, R), len(d) // 1024))
