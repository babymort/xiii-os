#!/usr/bin/env python3
# OS XIII — relève sur Hugging Face les fichiers des modèles de vidéo de GUSTAVE (GA8) : nom, taille, empreinte, licence. À recopier dans videos.py.
#   python3 outils/videos.py [dépôt motif …]          à lancer là où Hugging Face est joignable (« Épreuve de GUSTAVE », partie « releve videos »)
# Application développée par Matthieu Lamotte.
import json, re, sys, urllib.parse, urllib.request
def lire(u): return json.load(urllib.request.urlopen(urllib.request.Request("https://huggingface.co" + u, headers={"User-Agent": "OS-XIII-GUSTAVE"}), timeout=60))
L = [a.split("|") for a in sys.argv[1:]] or [x.split("|") for x in """calcuis/wan-1.3b-gguf|1.3b
samuelchristlie/Wan2.1-T2V-1.3B-GGUF|.
hum-ma/Wan2.2-TI2V-5B-Turbo-GGUF|gguf
city96/umt5-xxl-encoder-gguf|gguf
Comfy-Org/Wan_2.1_ComfyUI_repackaged|vae|text_enc
Comfy-Org/Wan_2.2_ComfyUI_Repackaged|vae
QuantStack/Wan2.2-TI2V-5B-GGUF|VAE
unsloth/LTX-2.3-GGUF|distilled|vae|text
unsloth/LTX-2.5-GGUF|distilled|vae|text|connect
unsloth/gemma-3-12b-it-GGUF|Q4|qat
Lightricks/LTX-2.5|vae|connect|text
Kijai/WanVideo_comfy|1_3B|1.3B
gdhe17/Self-Forcing|.""".split("\n")]
for depot, *M in L:
    try:
        d = lire("/api/models/" + depot); print("== %s  licence %s  %s" % (depot, next((t[8:] for t in d.get("tags", []) if t.startswith("license:")), "?"), d.get("sha", "")[:12]))
        for a in lire("/api/models/%s/tree/main?recursive=true" % depot):
            if a.get("type") == "file" and a.get("size", 0) > 1e6 and any(re.search(m, a["path"]) for m in M or ["."]): print("   %-90s %12d %s" % (a["path"], a["size"], (a.get("lfs") or {}).get("oid", "")))
    except Exception as e: print("== %s  %r" % (depot, e))
for q in ("wan 1.3b self forcing gguf", "wan2.1 1.3b gguf", "Wan2.1-T2V-1.3B distill", "ltx-2.3 gguf", "ltx 2.5 gguf"):
    print("?? " + q); [print("   %s  %s  %s" % (d["id"], d.get("downloads"), next((t for t in d.get("tags", []) if t.startswith("license:")), ""))) for d in lire("/api/models?sort=downloads&limit=8&search=" + urllib.parse.quote(q))]
