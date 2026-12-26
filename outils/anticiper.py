#!/usr/bin/env python3
# OS XIII — relevé des modèles qui écrivent plusieurs mots d'avance (OP9) : pour chaque palier de GUSTAVE, la version du même modèle qui contient cette tête, et ce qui change entre les deux fichiers.
#   La dernière ligne du journal, « AVANCES … », est le contenu de config/includes.chroot/usr/share/xiii/modeles/avances.json : ce qu'il faut pour ajouter la tête au fichier ordinaire (greffe.py).
# Lecture seule : seuls les en-têtes et quelques morceaux sont lus. Joué par « Relevé des modèles », les machines de GitHub voient Hugging Face.
# Application développée par Matthieu Lamotte.
import base64, gzip, hashlib, json, struct, sys, urllib.error, urllib.request
HF = "https://huggingface.co/"
PAIRES = [("unsloth/Qwen3.5-0.8B-GGUF", "Qwen3.5-0.8B-Q4_K_M.gguf", "unsloth/Qwen3.5-0.8B-MTP-GGUF"), ("unsloth/Qwen3.5-2B-GGUF", "Qwen3.5-2B-Q4_K_M.gguf", "unsloth/Qwen3.5-2B-MTP-GGUF"),
          ("unsloth/Qwen3.5-4B-GGUF", "Qwen3.5-4B-Q4_K_M.gguf", "unsloth/Qwen3.5-4B-MTP-GGUF"), ("unsloth/Qwen3.5-9B-GGUF", "Qwen3.5-9B-Q4_K_M.gguf", "unsloth/Qwen3.5-9B-MTP-GGUF"),
          ("unsloth/Qwen3.6-35B-A3B-GGUF", "Qwen3.6-35B-A3B-UD-Q4_K_M.gguf", "unsloth/Qwen3.6-35B-A3B-MTP-GGUF"), ("unsloth/Qwen3.8-27B-GGUF", "Qwen3.8-27B-Q4_K_M.gguf", "unsloth/Qwen3.8-27B-MTP-GGUF")]
CLES = {"unsloth/Qwen3.5-0.8B-GGUF": "qwen-0.8b", "unsloth/Qwen3.5-2B-GGUF": "mini", "unsloth/Qwen3.5-4B-GGUF": "leger", "unsloth/Qwen3.5-9B-GGUF": "standard", "unsloth/Qwen3.6-35B-A3B-GGUF": "puissant"}; R = {}
def lire(u, a=None, b=None):
    q = urllib.request.Request(u, headers={"User-Agent": "OS-XIII", **({"Range": "bytes=%d-%d" % (a, b - 1)} if a is not None else {})})
    with urllib.request.urlopen(q, timeout=90) as r: return r.read()
def arbre(d): return {x["path"]: ((x.get("lfs") or {}).get("size") or x.get("size"), (x.get("lfs") or {}).get("oid")) for x in json.loads(lire(HF + "api/models/%s/tree/main?recursive=1" % d)) if x["type"] == "file"}
T = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}
def entete(u):
    b = lire(u, 0, 40 << 20); p = [4]
    def n(c): v = struct.unpack_from("<" + c, b, p[0])[0]; p[0] += struct.calcsize("<" + c); return v
    def txt(): k = n("Q"); v = b[p[0]:p[0] + k]; p[0] += k; return v.decode("utf-8", "replace")
    def val(t):
        if t == 8: return txt()
        if t != 9: return n(T[t])
        e, k = n("I"), n("Q")
        if e in (8, 9): return ["%s…" % len([val(e) for _ in range(k)])]
        p[0] += k * struct.calcsize("<" + T[e]); return ["%d x" % k]
    n("I"); nt, nk = n("Q"), n("Q"); K = {}
    for _ in range(nk): k = txt(); K[k] = val(n("I"))
    t = {}
    for _ in range(nt): m = txt(); d = [n("Q") for _ in range(n("I"))]; t[m] = (d, n("I"), n("Q"))
    al = K.get("general.alignment", 32); return K, t, (p[0] + al - 1) // al * al
for d, f, m in PAIRES:
    print("\n##", d, "|", m)
    try: A, M = arbre(d), arbre(m)
    except urllib.error.HTTPError as e: print("   absent :", e); continue
    print("   base", f, A.get(f)); [print("  ", k, v) for k, v in sorted(M.items()) if "Q4_K" in k or "mtp" in k.lower() or "Q8" in k]
    g = f if f in M else next((k for k in sorted(M) if k.endswith("Q4_K_M.gguf")), next((k for k in sorted(M) if "Q4_K" in k and k.endswith(".gguf")), ""))
    if not g or f not in A: continue
    ub, um = HF + d + "/resolve/main/" + f, HF + m + "/resolve/main/" + g; Kb, Tb, db = entete(ub); Km, Tm, dm = entete(um)
    print("   avec", g, "| clés changées :", {k: (str(Kb.get(k))[:60], str(v)[:60]) for k, v in Km.items() if Kb.get(k) != v and not isinstance(v, list)})
    neufs = [k for k in Tm if k not in Tb]; autres = [k for k in Tm if k in Tb and Tb[k][:2] != Tm[k][:2]]
    O = sorted(Tm, key=lambda k: Tm[k][2]); fin = {k: (Tm[O[i + 1]][2] if i + 1 < len(O) else M[g][0] - dm) for i, k in enumerate(O)}
    print("   tenseurs", len(Tb), len(Tm), "| neufs", len(neufs), "%.0f Mo" % (sum(fin[k] - Tm[k][2] for k in neufs) / 1e6), neufs[:30], "| types changés", len(autres), autres[:6]); pareils = 0; essais = [k for k in O if k in Tb and k not in autres][::max(1, len(O) // 8)][:8]
    for k in essais: s = min(65536, fin[k] - Tm[k][2]); pareils += lire(ub, db + Tb[k][2], db + Tb[k][2] + s) == lire(um, dm + Tm[k][2], dm + Tm[k][2] + s)
    print("   morceaux identiques : %d sur %d" % (pareils, len(essais)))
    if d not in CLES: continue
    if Kb.get("tokenizer.chat_template") != Km.get("tokenizer.chat_template"):                      # le mode d'emploi du modèle a changé entre les deux : on montre en quoi, l'ordinaire reste
        import difflib; print("\n".join("      " + x for x in list(difflib.unified_diff((Kb.get("tokenizer.chat_template") or "").split("\n"), (Km.get("tokenizer.chat_template") or "").split("\n"), lineterm="", n=0))[:60]))
    P, t, ou, h = [], [], 0, hashlib.sha256()
    for k in sorted(neufs, key=lambda k: Tm[k][2]):
        a, b = dm + Tm[k][2], dm + fin[k]; t.append([k, Tm[k][0], Tm[k][1], ou, b - a]); ou += b - a
        if P and P[-1][1] == a: P[-1][1] = b
        else: P.append([a, b])
    for a, b in P:
        for x in range(a, b, 32 << 20): h.update(lire(um, x, min(b, x + (32 << 20))))
    R[CLES[d]] = {"base": f, "octets": A[f][0], "depot": m, "fichier": g, "plages": P, "sha256": h.hexdigest(), "tenseurs": t, "cles": {k: v for k, v in Km.items() if k.endswith((".block_count", ".nextn_predict_layers"))}}; print("   tête :", ou, "octets en", len(P), "morceau(x)")
print("AVANCES " + base64.b64encode(gzip.compress(json.dumps(R).encode())).decode())
