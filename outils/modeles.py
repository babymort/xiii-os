#!/usr/bin/env python3
# OS XIII — le catalogue des modèles de GUSTAVE (GA6) : relève sur Hugging Face, pour chaque modèle de la liste, le fichier exact, sa taille, son empreinte et sa licence.
#   python3 outils/modeles.py            écrit config/includes.chroot/usr/share/xiii/modeles/catalogue.json
#   python3 outils/modeles.py --voir     affiche seulement ; signale ce qui manque
# Un modèle n'entre au catalogue que si son fichier existe, si sa licence permet de s'en servir librement, et s'il tient dans un PC de particulier.
# Application développée par Matthieu Lamotte.
import json, os, re, sys, urllib.parse, urllib.request
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = os.path.join(ICI, "config/includes.chroot/usr/share/xiii/modeles/catalogue.json")
# clé, nom, auteur, dépôt, métiers où il est bon, ce qui le distingue ; « + » : fichier de vision à joindre
L = """
gemma-e2b|Gemma 4 E2B|Google|unsloth/gemma-4-E2B-it-GGUF|discuter ecrire voir|Petit et à l'aise en français. Voit les images.
gemma-e4b|Gemma 4 E4B|Google|unsloth/gemma-4-E4B-it-GGUF|discuter ecrire voir|Bon équilibre en français, voit les images.
gemma-12b|Gemma 4 12B|Google|unsloth/gemma-4-12b-it-GGUF|discuter ecrire reflechir code voir|Très bon rédacteur, voit les images. Pour une carte de 12 Go.
gemma-26b|Gemma 4 26B A4B|Google|unsloth/gemma-4-26B-A4B-it-GGUF|discuter ecrire reflechir code voir|Grand modèle qui ne calcule qu'une partie de lui-même à chaque mot : rapide pour sa taille.
gemma-31b|Gemma 4 31B|Google|unsloth/gemma-4-31B-it-GGUF|ecrire reflechir code voir|Le plus soigné des Gemma. Pour une carte de 24 Go.
ministral-3b|Ministral 3 3B|Mistral AI (France)|mistralai/Ministral-3-3B-Instruct-2512-GGUF|discuter ecrire voir|Français d'origine, léger.
ministral-8b|Ministral 3 8B|Mistral AI (France)|mistralai/Ministral-3-8B-Instruct-2512-GGUF|discuter ecrire reflechir voir|Français d'origine, très bon en rédaction.
ministral-14b|Ministral 3 14B|Mistral AI (France)|mistralai/Ministral-3-14B-Instruct-2512-GGUF|discuter ecrire reflechir voir|Le plus capable des Ministral.
ministral-8b-r|Ministral 3 8B Raisonnement|Mistral AI (France)|mistralai/Ministral-3-8B-Reasoning-2512-GGUF|reflechir|Prend le temps de réfléchir avant de répondre.
devstral-24b|Devstral Small 2|Mistral AI (France)|bartowski/mistralai_Devstral-Small-2-24B-Instruct-2512-GGUF|code|Fait pour travailler sur plusieurs fichiers à la fois.
qwen-0.8b|Qwen 3.5 0,8B|Alibaba|unsloth/Qwen3.5-0.8B-GGUF|discuter|Le plus petit utile. Pour un très vieux PC.
qwen-27b|Qwen 3.8 27B|Alibaba|unsloth/Qwen3.8-27B-GGUF|discuter reflechir code|Parmi les meilleurs en code sur une seule carte de 24 Go.
coder-1.5b|Qwen 2.5 Coder 1,5B|Alibaba|Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF|code|Le code sur un PC ancien, comme un T420.
coder-7b|Qwen 2.5 Coder 7B|Alibaba|bartowski/Qwen2.5-Coder-7B-Instruct-GGUF|code|Spécialiste du code qui tient dans 8 Go.
coder-14b|Qwen 2.5 Coder 14B|Alibaba|bartowski/Qwen2.5-Coder-14B-Instruct-GGUF|code|Spécialiste du code pour 16 Go.
coder-30b|Qwen 3 Coder 30B A3B|Alibaba|unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF|code|Écrit et corrige de vrais projets. Rapide pour sa taille.
coder-next|Qwen 3 Coder Next|Alibaba|unsloth/Qwen3-Coder-Next-GGUF|code|Pour une station de travail de 64 Go.
north-code|North Mini Code|Cohere|unsloth/North-Mini-Code-1.0-GGUF|code|Compact et récent, pensé pour les agents de code.
glm-flash|GLM 4.7 Flash|Z.ai|unsloth/GLM-4.7-Flash-GGUF|reflechir code|Bon en code et en raisonnement.
gpt-oss-20b|GPT-OSS 20B|OpenAI|ggml-org/gpt-oss-20b-GGUF|discuter reflechir code|Le modèle ouvert d'OpenAI. Raisonne bien, rapide.
muse-30b|Muse Glimmer 30B|Meta|unsloth/Muse-Glimmer-30B-GGUF|reflechir code|Très fort en code sur une carte de 24 Go.
inkling-mini|Inkling 2 Mini|Thinking Machines|unsloth/Inkling-2-Mini-GGUF|discuter reflechir code|Polyvalent et récent. Demande un moteur à jour.
phi-mini|Phi 4 mini|Microsoft|unsloth/Phi-4-mini-instruct-GGUF|reflechir code|Petit, bon en logique et en calcul.
phi-14b|Phi 4|Microsoft|unsloth/phi-4-GGUF|reflechir code|Solide en raisonnement et en mathématiques.
r1-8b|DeepSeek R1 8B|DeepSeek|unsloth/DeepSeek-R1-0528-Qwen3-8B-GGUF|reflechir|Réfléchit longuement avant de répondre.
qwen-think-4b|Qwen 3 4B Réflexion|Alibaba|unsloth/Qwen3-4B-Thinking-2507-GGUF|reflechir|La réflexion longue sur un PC modeste.
smollm3|SmolLM 3 3B|Hugging Face|ggml-org/SmolLM3-3B-GGUF|discuter|Petit, entièrement ouvert, parle bien français.
lucie-7b|Lucie 7B|OpenLLM France|OpenLLM-France/Lucie-7B-Instruct-v1.1-gguf|ecrire|Fait en France, entraîné autant sur le français que sur l'anglais.
eurollm-9b|EuroLLM 9B|Projet européen|bartowski/EuroLLM-9B-Instruct-GGUF|traduire ecrire|Toutes les langues de l'Union européenne.
gemma-trad|TranslateGemma 4B|Google|mradermacher/translategemma-4b-it-GGUF|traduire|Traduction, 55 langues.
granite-3b|Granite 4.1 3B|IBM|ibm-granite/granite-4.1-3b-GGUF|discuter|Petit et sobre, bon pour suivre des consignes.
qwen-vl-2b|Qwen 3 VL 2B|Alibaba|unsloth/Qwen3-VL-2B-Instruct-GGUF|voir|Décrit une image et lit du texte, sur presque tous les PC.
qwen-vl-4b|Qwen 3 VL 4B|Alibaba|unsloth/Qwen3-VL-4B-Instruct-GGUF|voir|Voit bien les captures d'écran et les documents.
qwen-vl-8b|Qwen 3 VL 8B|Alibaba|unsloth/Qwen3-VL-8B-Instruct-GGUF|voir|Le plus précis des trois pour lire une image.
muse15-30b|Muse Glimmer 1.5 30B|Meta|unsloth/Muse-Glimmer-1.5-30B-GGUF|reflechir code|Sorti le 18 décembre 2026. Très fort en code sur une carte de 24 Go.
qwen4-35b|Qwen 4 35B A3B|Alibaba|unsloth/Qwen4-35B-A3B-GGUF|discuter ecrire reflechir code voir|Sorti en décembre 2026. Un grand modèle qui reste rapide. 48 Go de mémoire.
gpt-oss-120b|GPT-OSS 120B|OpenAI|ggml-org/gpt-oss-120b-GGUF|reflechir code|Raisonnement solide. Pour une station de travail de 80 Go.
qwen-122b|Qwen 3.5 122B A10B|Alibaba|unsloth/Qwen3.5-122B-A10B-GGUF|ecrire reflechir code voir|Très polyvalent. Pour une station de travail de 96 Go.
glm-flash-5|GLM 5.3 Flash, compact|Z.ai|unsloth/GLM-5.3-Flash-GGUF|reflechir code|Fait pour les longs travaux de code. 128 Go de mémoire conseillés.|UD-Q2_K_XL
glm-flash-5g|GLM 5.3 Flash|Z.ai|unsloth/GLM-5.3-Flash-GGUF|reflechir code|Le même, plus précis. 256 Go de mémoire conseillés.|UD-Q4_K_XL
deepseek-4|DeepSeek V4.1 Flash, compact|DeepSeek|unsloth/DeepSeek-V4.1-Flash-1214-GGUF|reflechir code|Parmi les plus forts modèles libres. 384 Go de mémoire conseillés.|UD-Q2_K_XL
deepseek-4g|DeepSeek V4.1 Flash|DeepSeek|unsloth/DeepSeek-V4.1-Flash-1214-GGUF|reflechir code|Le plus puissant du catalogue. Un serveur de 768 Go, ou beaucoup de patience.|UD-Q4_K_XL
""".strip().split("\n")
LIBRES = ("apache-2.0", "mit", "bsd-3-clause", "cc-by-4.0", "gemma", "llama3.2", "cc-by-sa-4.0")
def lire(u): return json.load(urllib.request.urlopen(urllib.request.Request("https://huggingface.co" + u, headers={"User-Agent": "OS-XIII-GUSTAVE"}), timeout=60))
QUANT = ["Q4_K_M", "UD-Q4_K_M", "Q4_K_XL", "UD-Q4_K_XL", "MXFP4", "UD-IQ4_XS", "Q4_K_S", "IQ4_XS", "Q4_0", "Q4"]
PARTIE = re.compile(r"-\d{5}-of-\d{5}\.gguf$", re.I)
def suite(A, voulu=""):
    """Les fichiers d'un très grand modèle, dans l'ordre : le premier de la meilleure version en 4 bits, ou de celle demandée."""
    C = {}
    for a in A:
        if PARTIE.search(a["path"]) and not re.search(r"mmproj|imatrix|mtp|draft|dflash|dspark|eagle", a["path"], re.I): C.setdefault(PARTIE.sub("", a["path"]), []).append(a)
    for q in [voulu] if voulu else QUANT:
        for n in sorted(C):
            if re.search(r"(?:^|[-._/])%s$" % re.escape(q), n, re.I): return sorted(C[n], key=lambda a: a["path"])
    return []
def fichier(A):
    G = [a for a in A if a["path"].lower().endswith(".gguf") and a["size"] > 2e8 and not re.search(r"mmproj|imatrix|-of-|/mtp|mtp-|draft|dflash|assistant|eagle", a["path"], re.I)]
    for q in QUANT:
        X = [a for a in G if re.search(r"(?:^|[-._/])%s\.gguf$" % re.escape(q), a["path"], re.I)]
        if X: return min(X, key=lambda a: a["path"].count("/"))
def main():
    R, manque = [], []
    for l in L:
        cle, nom, auteur, depot, metiers, dit, voulu = (l + "|").split("|")[:7]; metiers = metiers.split()
        try:
            d = lire("/api/models/" + depot); A = lire("/api/models/%s/tree/main?recursive=true" % depot); lic = next((t[8:] for t in d.get("tags", []) if t.startswith("license:")), "")
            a = None if voulu else fichier(A); v = None; S = [] if a else suite(A, voulu); a = a or (S[0] if S else None)
            if not a: manque.append("%s : aucun fichier 4 bits (%s)" % (cle, ", ".join(x["path"] for x in A if x["path"].endswith(".gguf"))[:200])); continue
            if lic not in LIBRES: manque.append("%s : licence « %s »" % (cle, lic)); continue
            if "voir" in metiers:
                V = [x for x in A if re.search(r"mmproj", x["path"], re.I) and x["path"].endswith(".gguf")]; v = next((x for m in (r"[-_.]f16", r"q8_0", r"bf16", "") for x in V if re.search(m, x["path"], re.I)), None)
                if not v: metiers.remove("voir")
            if not metiers: manque.append(cle + " : pas de fichier de vision"); continue
            x = {"cle": cle, "nom": nom, "auteur": auteur, "depot": depot, "fichier": a["path"], "octets": a["size"], "sha256": (a.get("lfs") or {}).get("oid", ""), "licence": lic, "metiers": metiers, "dit": dit, "version": d.get("sha", "")}
            if v: x["vision"] = {"fichier": v["path"], "octets": v["size"], "sha256": (v.get("lfs") or {}).get("oid", "")}
            if S[1:]: x["suite"] = [{"fichier": y["path"], "octets": y["size"], "sha256": (y.get("lfs") or {}).get("oid", "")} for y in S[1:]]
            R.append(x); print("%-15s %-55s %6.2f Go  %s%s" % (cle, a["path"], (sum(y["size"] for y in S) or a["size"]) / 1e9, lic, "  + " + v["path"] if v else ""), flush=True)
        except Exception as e: manque.append("%s : %s (%s)" % (cle, e, depot))
    print("\nManquent :\n" + "\n".join(manque)); 
    if "--voir" not in sys.argv:
        os.makedirs(os.path.dirname(F), exist_ok=True); json.dump(R, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if "--texte" in sys.argv: print("CATALOGUE " + json.dumps(R, ensure_ascii=False, separators=(",", ":")))
if __name__ == "__main__": main()
