# OS XIII — branche les outils XIII aux IA installées, par MCP (Model Context Protocol) :
#   • « os-xiii » : le PC, le projet actif, la Suite XIII (xiii-mcp)
#   • « rea » : REA, comprendre une appli ou un binaire ; « solidcraft » : CAO 3D paramétrique, si installé
#   • « design-xiii » : Canvix (créer et modifier des visuels ; on retouche ensuite dans l'appli, et inversement)
# dans Claude Desktop, Claude Code, Gemini CLI et Codex CLI (ChatGPT), selon ce qui est installé.
# Canvix parle MCP en HTTP : un petit pont stdio ↔ HTTP le rend utilisable partout (xiii-ia-liens pont canvix).
#   xiii-ia-liens            brancher et afficher le bilan
#   xiii-ia-liens pont CLÉ   pont stdio → HTTP (lancé par les IA, pas à la main)
# Application développée par Matthieu Lamotte.
import os, sys, json, shutil, subprocess, urllib.request

ICI = os.path.expanduser("~")
CLAUDE_DESKTOP = os.path.join(ICI, ".config/Claude/claude_desktop_config.json")
GEMINI = os.path.join(ICI, ".gemini/settings.json")
CODEX = os.path.join(ICI, ".codex/config.toml")


def serveurs():
    S = {"os-xiii": ["xiii-mcp"], "rea": ["xiii-rea"]}                  # REA : analyse d'applis et de binaires (Node 22 téléchargé au besoin)
    if shutil.which("solidcraft-cli"): S["solidcraft"] = ["solidcraft-cli", "mcp"]     # CAO 3D : l'IA modélise dans SolidCraft ouvert
    if os.path.exists(os.path.join(ICI, ".config/xiii/canvix-mcp")): S["design-xiii"] = ["xiii-ia-liens", "pont", "canvix"]
    return S


def _json(f, cle="mcpServers"):
    try: o = json.load(open(f))
    except Exception: o = {}
    s = o.setdefault(cle, {})
    for n, cmd in serveurs().items(): s[n] = {"command": cmd[0], "args": cmd[1:]}
    os.makedirs(os.path.dirname(f), exist_ok=True); t = f + ".xiii"
    json.dump(o, open(t, "w"), indent=2, ensure_ascii=False); os.replace(t, f)


def _codex():
    t = open(CODEX).read() if os.path.exists(CODEX) else ""
    for n, cmd in serveurs().items():
        if "[mcp_servers.%s]" % n in t: continue
        t += '\n[mcp_servers.%s]\ncommand = "%s"\nargs = [%s]\n' % (n, cmd[0], ", ".join('"%s"' % a for a in cmd[1:]))
    os.makedirs(os.path.dirname(CODEX), exist_ok=True); open(CODEX, "w").write(t)


def brancher():
    """Inscrit les serveurs XIII dans chaque IA trouvée. Renvoie {ia: True/False/None (absente)}."""
    R = {}
    R["Claude Desktop"] = (_json(CLAUDE_DESKTOP) or True) if (shutil.which("claude-desktop") or os.path.isdir(os.path.dirname(CLAUDE_DESKTOP))) else None
    if shutil.which("claude"):
        ok = True
        for n, cmd in serveurs().items():
            subprocess.run(["claude", "mcp", "remove", "-s", "user", n], capture_output=True, timeout=20)
            ok &= subprocess.run(["claude", "mcp", "add", "-s", "user", n, "--"] + cmd, capture_output=True, timeout=20).returncode == 0
        R["Claude Code"] = ok
    else: R["Claude Code"] = None
    R["Gemini CLI"] = (_json(GEMINI) or True) if (shutil.which("gemini") or os.path.isdir(os.path.dirname(GEMINI))) else None
    R["Codex (ChatGPT)"] = (_codex() or True) if (shutil.which("codex") or os.path.isdir(os.path.dirname(CODEX))) else None
    return R


def resume(R):
    return " · ".join("%s %s" % (k, "✓" if v else "✗" if v is False else "absent") for k, v in R.items())


def pont(cle):
    """stdio (une requête JSON-RPC par ligne) → POST HTTP vers le serveur MCP du service ; réponses JSON ou SSE."""
    c = json.load(open(os.path.join(ICI, ".config/xiii/%s-mcp" % cle)))
    for ligne in sys.stdin:
        ligne = ligne.strip()
        if not ligne: continue
        try: m = json.loads(ligne)
        except ValueError: continue
        req = urllib.request.Request(c["url"], data=ligne.encode(), method="POST", headers={
            "Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Authorization": "Bearer " + c["jeton"]})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                corps = r.read().decode()
                if r.status == 202 or not corps.strip(): continue
                if "text/event-stream" in (r.headers.get("Content-Type") or ""):
                    for l in corps.splitlines():
                        if l.startswith("data:"): sys.stdout.write(l[5:].strip() + "\n")
                else: sys.stdout.write(corps.strip() + "\n")
        except Exception as e:
            if "id" in m: sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": m["id"], "error": {"code": -32000, "message": "Design XIII injoignable : %s" % e}}) + "\n")
        sys.stdout.flush()


def main():
    a = sys.argv[1:]
    if a[:1] == ["pont"]: return pont(a[1])
    print(resume(brancher()))
