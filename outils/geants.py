#!/usr/bin/env python3
# OS XIII — relève sur Hugging Face les très grands modèles qu'ALPHA GUSTAVE peut prendre pour chef : fichiers (souvent en plusieurs parties), tailles, licences.
#   python3 outils/geants.py     affiche seulement ; le choix se fait ensuite dans outils/modeles.py
# Application développée par Matthieu Lamotte.
import io, json, os, re, sys, tarfile, urllib.parse, urllib.request
def lire(u): return json.load(urllib.request.urlopen(urllib.request.Request("https://huggingface.co" + u, headers={"User-Agent": "OS-XIII-GUSTAVE"}), timeout=60))
def moteur():
    """Les familles de modèles que la dernière version du moteur sait lire : inutile de proposer les autres."""
    for r in json.load(urllib.request.urlopen(urllib.request.Request("https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=6", headers={"User-Agent": "OS-XIII-GUSTAVE", **({"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]} if os.environ.get("GITHUB_TOKEN") else {})}), timeout=60)):
        a = next((a for a in r["assets"] if re.search(r"bin-ubuntu-x64\.(?:zip|tar\.gz)$", a["name"])), None)
        if a: break
    b = urllib.request.urlopen(a["browser_download_url"], timeout=300).read()
    if a["name"].endswith("gz"): T = tarfile.open(fileobj=io.BytesIO(b)); lib = b"".join(T.extractfile(m).read() for m in T.getmembers() if m.isfile() and "libllama" in m.name)
    else:
        import zipfile
        Z = zipfile.ZipFile(io.BytesIO(b)); lib = b"".join(Z.read(n) for n in Z.namelist() if "libllama" in n)
    print("Moteur %s :" % r["tag_name"], {x: x.encode() + b"\0" in lib for x in ("qwen4exp", "muse-glimmer", "gpt-oss", "qwen35moe", "glm5-next", "glm-dsa", "deepseek41", "kimi-k3", "inkling2", "ergo")}, flush=True)
try: moteur()
except Exception as e: print("?? moteur", e)
MOTS = sys.argv[1:] or ["Qwen4-35B", "Qwen4", "Muse-Glimmer-1.5", "GLM-5.3-Flash", "GLM-5.3", "DeepSeek-V4.1-Flash", "Kimi-K3", "Kimi-K2.7", "gpt-oss-120b", "Ergo", "Mistral-5", "Mistral-Small-5", "Inkling-2-Small", "Qwen3.5-122B", "MiMo-V2.6", "MiniMax-M", "Hy4", "Devstral-2", "Nemotron-Super"]
vus = set()
for q in MOTS:
    try: L = lire("/api/models?filter=gguf&sort=downloads&direction=-1&limit=12&search=" + urllib.parse.quote(q))
    except Exception as e: print("??", q, e); continue
    for d in [x for x in L if x["id"].split("/")[0] in ("unsloth", "ggml-org", "bartowski", "mistralai", "Qwen", "lmstudio-community")][:3]:
        if d["id"] in vus: continue
        vus.add(d["id"])
        try: f = lire("/api/models/" + d["id"]); A = [a for a in lire("/api/models/%s/tree/main?recursive=true" % d["id"]) if a.get("path", "").endswith(".gguf")]
        except Exception as e: print("??", d["id"], e); continue
        lic = next((t[8:] for t in f.get("tags", []) if t.startswith("license:")), ""); g = f.get("gguf") or {}; S = {}
        for a in A:
            n = re.sub(r"-\d{5}-of-\d{5}", "", a["path"]); s = S.setdefault(n, [0, 0]); s[0] += a.get("size", 0); s[1] += 1
        print("%s | %s | %s | arch %s | ctx %s | %d Md de paramètres" % (d["id"], lic, f.get("createdAt", "")[:10], g.get("architecture"), g.get("context_length"), (g.get("total") or 0) / 1e9), flush=True)
        for n, (o, k) in sorted(S.items(), key=lambda x: x[1][0]): print("      %7.1f Go %3d fichier(s)  %s" % (o / 1e9, k, n))
