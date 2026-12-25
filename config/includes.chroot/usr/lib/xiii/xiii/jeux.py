# OS XIII — jeux : Steam, Proton par défaut, GameMode, MangoHud, profil vieux PC.
# Application développée par Matthieu Lamotte.
import os, re, glob, json, time, shutil, subprocess
from gi.repository import GLib
from . import systeme as S

STEAM = os.path.expanduser("~/.local/share/Steam")
VDF = os.path.join(STEAM, "config", "config.vdf")
MANGO = os.path.join(GLib.get_user_config_dir(), "MangoHud", "MangoHud.conf")
ENV = os.path.join(GLib.get_user_config_dir(), "labwc", "environment")

def steam_installe():
    return shutil.which("steam") is not None

def steam_initialise():
    return os.path.exists(os.path.join(STEAM, "steam.sh"))

def steam_lance():
    return S.sh(["pgrep", "-x", "steam"])[0] == 0

def proton_actif():
    try:
        t = open(VDF, errors="ignore").read()
    except OSError:
        return False
    return bool(re.search(r'"CompatToolMapping"\s*\{\s*"0"\s*\{\s*"name"\s*"proton', t))

def activer_proton():
    """Proton Experimental pour tous les jeux Windows (Steam doit être fermé)."""
    if steam_lance(): return False, "Fermez Steam d'abord."
    if not os.path.exists(VDF): return False, "Lancez Steam une première fois (connexion), puis revenez ici."
    t = open(VDF, errors="ignore").read()
    entree = '\n\t\t\t\t\t"0"\n\t\t\t\t\t{\n\t\t\t\t\t\t"name"\t\t"proton_experimental"\n\t\t\t\t\t\t"config"\t\t""\n\t\t\t\t\t\t"priority"\t\t"75"\n\t\t\t\t\t}'
    m = re.search(r'"CompatToolMapping"\s*\{', t)
    if m:
        t = t[:m.end()] + entree + t[m.end():]
    else:
        m = re.search(r'"Steam"\s*\{', t)
        if not m: return False, "Fichier de configuration Steam inattendu."
        t = t[:m.end()] + '\n\t\t\t\t"CompatToolMapping"\n\t\t\t\t{' + entree + '\n\t\t\t\t}' + t[m.end():]
    shutil.copy(VDF, VDF + ".avant-xiii")
    open(VDF, "w").write(t)
    return True, "Proton activé pour tous les jeux."

def env_lire():
    try: return open(ENV).read().splitlines()
    except OSError: return []

def env_poser(cle, val):
    L = [l for l in env_lire() if not l.startswith(cle + "=")]
    if val is not None: L.append("%s=%s" % (cle, val))
    os.makedirs(os.path.dirname(ENV), exist_ok=True); open(ENV, "w").write("\n".join(L) + "\n")

def mangohud(on, ips30=False):
    env_poser("MANGOHUD", "1" if on else None)
    os.makedirs(os.path.dirname(MANGO), exist_ok=True)
    open(MANGO, "w").write("# OS XIII\nposition=top-left\nfont_size=18\nbackground_alpha=0.4\ncpu_temp\ngpu_temp\nram\nframetime=0\n"
                           + ("fps_limit=30\n" if ips30 else ""))

def vieux_pc():
    try:
        ram = int(re.search(r"MemTotal:\s+(\d+)", open("/proc/meminfo").read()).group(1)) / 1048576
    except Exception:
        ram = 8
    vk = S.out("vulkaninfo --summary 2>/dev/null | grep -c deviceName") not in ("", "0")
    return ram < 6 or not vk or (os.cpu_count() or 4) <= 2, ram, vk

def gamemode_ok():
    return shutil.which("gamemoded") is not None


# ---------------------------------------------------------------- dernières parties (carte du mode Gaming)
RECENTS = os.path.expanduser("~/.local/share/xiii/jeux-recents.json")

def parties():
    try: L = json.load(open(RECENTS)); return L if isinstance(L, list) else []
    except (OSError, ValueError): return []

def noter_partie(sid, chemin, nom, secondes=0):
    """Au lancement, puis à la fin de la partie avec sa durée."""
    if chemin == "steam:bigpicture": return
    from . import config
    L = parties(); x = next((p for p in L if p["chemin"] == chemin), None) or {"sid": sid, "chemin": chemin, "secondes": 0}
    L = [p for p in L if p["chemin"] != chemin]; x.update(nom=nom, t=time.time(), secondes=x.get("secondes", 0) + int(secondes))
    os.makedirs(os.path.dirname(RECENTS), exist_ok=True); config.ecrire_json(RECENTS, ([x] + L)[:40], ensure_ascii=False)

def jaquette(sid, chemin):
    """Image du jeu sur ce PC : bibliothèque de Steam, ou dossier « media » de la console. None si elle n'a pas été récupérée."""
    if chemin.startswith("steam:"):
        i = chemin[6:]
        L = [f for b in (STEAM, os.path.expanduser("~/.steam/steam")) for m in ("%s/library_600x900.jpg", "%s/*/library_600x900.jpg", "%s_library_600x900.jpg") for f in glob.glob(os.path.join(b, "appcache/librarycache", m % i))]
        return L[0] if L else None
    if ":" in chemin: return None
    f = os.path.join(os.path.expanduser("~/Jeux"), sid, "media", os.path.splitext(os.path.basename(chemin.rstrip("/")))[0] + ".png")
    return f if os.path.exists(f) else None

def dernieres(n=8):
    """Parties lancées depuis OS XIII et jeux Steam lancés depuis Steam, les plus récentes d'abord."""
    L = {p["chemin"]: dict(p) for p in parties()}
    for f in {os.path.realpath(x) for b in (STEAM, os.path.expanduser("~/.steam/steam")) for x in glob.glob(os.path.join(b, "steamapps", "appmanifest_*.acf"))}:
        try: d = dict(re.findall(r'"(appid|name|LastPlayed)"\s+"([^"]*)"', open(f, encoding="utf-8", errors="replace").read()))
        except OSError: continue
        t = int(d.get("LastPlayed") or 0); c = "steam:" + d.get("appid", "")
        if t and not re.search("Proton|Steamworks|Runtime", d.get("name", "")) and t > L.get(c, {}).get("t", 0): L[c] = dict(L.get(c, {"secondes": 0}), sid="steam", chemin=c, nom=d["name"], t=t)
    return sorted((p for p in L.values() if ":" in p["chemin"] or os.path.exists(p["chemin"])), key=lambda p: -p["t"])[:n]
