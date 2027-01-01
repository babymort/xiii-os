#!/usr/bin/env python3
# OS XIII — la liste de la boutique de compétences : le nom, la description, la licence et l'adresse de compétences publiées sur GitHub sous licence libre. Aucun contenu n'est repris ici, seulement de quoi les retrouver.
#   python3 outils/boutique.py DOSSIER        DOSSIER contient les dépôts clonés, nommés auteur__depot ; écrit share/xiii/competences/boutique.json.gz
# Application développée par Matthieu Lamotte.
import gzip, json, os, re, sys
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = os.path.join(ICI, "config/includes.chroot/usr/share/xiii/competences/boutique.json.gz")
ORDRE = ["anthropics/skills", "openai/skills", "obra/superpowers", "vercel-labs/agent-skills", "huggingface/skills", "mattpocock/skills", "coreyhaines31/marketingskills", "K-Dense-AI/claude-scientific-skills", "wshobson/agents", "trailofbits/skills", "daymade/claude-code-skills", "alirezarezvani/claude-skills", "sickn33/antigravity-awesome-skills"]
MAUVAIS = re.compile(r"pentest|penetration|exploit|red.?team|malware|phish|jailbreak|payload|reverse.?shell|privilege.?escal|offensive|hack(?:ing|er)|crack|bypass|keylog|ransom|\bc2\b|weapon|nsfw|porn|casino|gambl|metasploit|burp|sql.?inject|xss|brute|steal|doxx|osint|spyware|idor|attack|wireshark|shodan|ffuf|sqlmap|active.?directory|wordpress-pen|html-injection|bug.?bount|bugcrowd|crypto.?(?:trad|swap|curr)|\btrading\b|forex|metatrader|memecoin|\bbet(?:ting)?\b|astrolog", re.I)
GENRES = [("Design", r"design|ui\b|ux\b|figma|css|tailwind|brand|logo|typograph|color|landing|frontend|theme|shadcn|animation|canvas|poster"), ("Vidéo et son", r"video|audio|ffmpeg|remotion|music|podcast|speech|voice|youtube|subtitle|caption|film|transcri|tiktok|sound"), ("Écriture", r"writ|blog|copy|edit(?:or|ing)|email|newsletter|article|proofread|translat|story|novel|content|resume\b|cover letter"), ("Marketing", r"marketing|seo|ads?\b|campaign|social|growth|launch|sales|crm|pricing|conversion|linkedin|instagram"),
          ("Données", r"data|sql|analytic|pandas|chart|dashboard|excel|spreadsheet|csv|statistic|visuali|etl|warehouse|notebook"), ("Science", r"scien|bio|chem|physic|genom|protein|clinical|medical|research|paper|literature|lab\b|math|drug"), ("Jeux et 3D", r"game|unity|unreal|godot|three\.?js|3d|blender|shader|pixel"), ("Électronique et maison", r"arduino|raspberry|esp32|embedded|iot|firmware|home.?assistant|hardware|pcb|robot"),
          ("Documents", r"pdf|docx|word|pptx|powerpoint|document|markdown|notion|obsidian|report|wiki"), ("Entreprise", r"business|finance|legal|contract|account|invoice|strategy|product|project|hr\b|recruit|startup|okr|compliance|agenda|meeting"), ("IA et agents", r"agent|llm|prompt|rag|mcp|embedding|model|fine.?tun|openai|claude|gpt|langchain"), ("Code", r"code|test|debug|refactor|api|python|javascript|typescript|react|rust|golang|java|docker|kubernetes|git|deploy|cloud|aws|azure|backend|database|ci/?cd|security|architecture|mobile|android|ios|swift|flutter")]
def entete(t):
    m = re.match(r"---\s*\n(.*?)\n---", t, re.S); C = {}
    if not m: return C
    L = m.group(1).split("\n"); i = 0
    while i < len(L):
        k = re.match(r"([A-Za-z_-]+):\s*(.*)", L[i])
        if k:
            v = k.group(2).strip(); j = i + 1
            if v in ("|", ">", "|-", ">-", ""):
                S = []
                while j < len(L) and (L[j].startswith((" ", "\t")) or not L[j].strip()): S.append(L[j].strip()); j += 1
                v = " ".join(S)
            C[k.group(1).lower()] = v.strip("\"' "); i = j; continue
        i += 1
    return C
def licence(racine, d, C):
    for p in (os.path.join(racine, d), racine):
        for n in sorted(os.listdir(p)) if os.path.isdir(p) else []:
            if re.match(r"licen[sc]e|copying", n, re.I) and os.path.isfile(os.path.join(p, n)):
                t = open(os.path.join(p, n), encoding="utf-8", errors="replace").read(3000)
                for m, x in ((r"Apache License", "Apache-2.0"), (r"MIT License|Permission is hereby granted, free of charge", "MIT"), (r"BSD 3|Redistribution and use", "BSD-3-Clause"), (r"Attribution-ShareAlike 4", "CC-BY-SA-4.0"), (r"Attribution 4\.0", "CC-BY-4.0"), (r"All rights reserved|proprietary", "")):
                    if re.search(m, t, re.I): return x
    x = C.get("license", ""); return next((y for y in ("Apache-2.0", "MIT") if y.lower().split("-")[0] in x.lower()), "")
R = []; vus = set()
for r in ORDRE:
    a = os.path.join(sys.argv[1], r.replace("/", "__")); n = 0
    if not os.path.isdir(a): print("absent :", r); continue
    for c, ds, fs in os.walk(a):
        ds[:] = sorted(y for y in ds if not y.startswith(".") and y not in ("node_modules", "tests", "examples", "docs", "plugins" if r.startswith("sickn33") else "-"))
        f = next((y for y in fs if y.lower() == "skill.md"), "")
        if not f: continue
        d = os.path.relpath(c, a).replace(os.sep, "/"); t = open(os.path.join(c, f), encoding="utf-8", errors="replace").read(); C = entete(t); nom = re.sub(r"[^a-z0-9.+ -]", "", (C.get("name") or os.path.basename(d)).lower()).strip().replace(" ", "-")[:60]; dit = re.sub(r"\s+", " ", C.get("description") or "").strip()
        if not nom or nom in vus or len(dit) < 25 or len(t) < 600 or MAUVAIS.search(nom + " " + dit) or len(re.findall(r"[^\x00-ɏ -⯿\s]", dit)) > 8: continue
        l = licence(a, d, C)
        if not l: continue
        prog = sum(y.lower().endswith((".py", ".sh", ".js", ".mjs", ".ts", ".ps1", ".rb", ".go")) for _c, _d, ff in os.walk(c) for y in ff); q = nom.replace("-", " ") + " " + dit.lower(); g = max(GENRES, key=lambda g: (3 * len(re.findall(g[1], nom)) + len(re.findall(g[1], dit.lower()))))[0]; g = g if re.search(dict(GENRES)[g], q) else "Autre"
        vus.add(nom); n += 1; R.append({"n": nom, "d": dit[:190] + ("…" if len(dit) > 190 else ""), "r": r, "p": "" if d == "." else d, "l": l, "g": g, "k": round(len(t) / 1000), "s": min(prog, 99)})
    print("%-42s %d" % (r, n))
b = json.dumps({"date": __import__("datetime").date.today().isoformat(), "L": R}, ensure_ascii=False, separators=(",", ":")).encode(); open(F, "wb").write(gzip.compress(b, 9, mtime=0)); print(len(R), "compétences,", len(b) // 1000, "Ko,", os.path.getsize(F) // 1000, "Ko compressés")
