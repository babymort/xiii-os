#!/usr/bin/env python3
# OS XIII — vérifie que chaque logiciel du Pack conseillé existe encore là où on va le chercher (Debian 13, Flathub, GitHub, images de conteneurs).
# À lancer dans une Debian 13 avec accès à Internet : c'est ce que fait .github/workflows/pack.yml à chaque changement du pack.
import os, sys, json, subprocess, urllib.request, concurrent.futures as cf
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/xiii"))


def tete(u, **h):
    q = urllib.request.Request(u, headers=dict({"User-Agent": "OS-XIII"}, **h)); return urllib.request.urlopen(q, timeout=40)


def github(v):
    h = {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]} if os.environ.get("GITHUB_TOKEN") else {}
    d = json.load(tete("https://api.github.com/repos/%s/releases/latest" % v, **h)); n = [a["name"] for a in d["assets"]]
    bons = [x for x in n if x.lower().endswith((".deb", ".appimage", ".flatpak", ".tar.gz", ".tar.xz", ".zip", ".tgz")) and not any(m in x.lower() for m in ("win", "mac", "darwin", "arm", "aarch"))]
    return bool(bons), "%s : %s" % (d["tag_name"], ", ".join(bons[:4]) or "aucun fichier Linux")


def image(ref):
    r = subprocess.run(["skopeo", "inspect", "--raw", "docker://" + ref], capture_output=True, text=True, timeout=90); return r.returncode == 0, (r.stderr.strip()[-120:] if r.returncode else ref)


def verifier(cle, src):
    from xiii.conteneurs import SERVICES
    t, _, v = src.partition(":")
    try:
        if t == "apt":
            m = [p for p in v.split() if "Candidate: (none)" in (o := subprocess.run(["apt-cache", "policy", p], capture_output=True, text=True).stdout) or not o]
            return not m, "absent de Debian 13 : " + " ".join(m) if m else v
        if t == "flatpak": d = json.load(tete("https://flathub.org/api/v2/appstream/" + v)); return True, "%s %s" % (d["name"], (d.get("releases") or [{}])[0].get("version", ""))
        if t == "github": return github(v)
        if t == "deb": u = v.split("|")[0]; r = tete(u); return int(r.headers.get("Content-Length") or 0) > 1e5, u
        if t == "conteneur": s = SERVICES[v]; return image(s["image"]) if "image" in s else (tete(s["compose"]).status == 200, s["compose"])
        return True, "installateur XIII"
    except Exception as e: return False, "%s : %s" % (type(e).__name__, str(e)[:120])


def essayer():
    """Paquets .deb et archives venus d'ailleurs que Debian : ils s'installent sur Debian 13 et ne réclament aucune bibliothèque absente."""
    import glob, re, shutil, types, zipfile
    from xiii.pack import PACK; from xiii import config
    ici = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/xiii/xiii/"); ko = 0
    def dire(ok, t): nonlocal ko; ko += not ok; print("OK        " if ok else "ÉCHEC     ", t, flush=True)
    apt = lambda *p: subprocess.run(["apt-get", "install", "-y", "-qq", "--no-install-recommends", *p], capture_output=True, text=True, env=dict(os.environ, DEBIAN_FRONTEND="noninteractive"))
    def manque(f): return sorted({l.split()[0] for l in subprocess.run(["ldd", os.path.realpath(f)], capture_output=True, text=True).stdout.splitlines() if "not found" in l})
    h = {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]} if os.environ.get("GITHUB_TOKEN") else {}
    for cle, _n, _d, src, *_ in PACK:
        t, _, v = src.partition(":"); u = v.split("|")[0] if t == "deb" else None
        try:
            if t == "github": u = next((a["browser_download_url"] for a in json.load(tete("https://api.github.com/repos/%s/releases/latest" % v, **h))["assets"] if a["name"].endswith(".deb") and not re.search("arm|aarch|i386", a["name"])), None)
            if not u: continue
            open("/tmp/p.deb", "wb").write(tete(u).read()); config.adapter_deb("/tmp/p.deb"); r = apt("/tmp/p.deb")
            if r.returncode: dire(False, "%s : %s" % (cle, " | ".join(l.strip() for l in (r.stdout + r.stderr).splitlines() if l.strip())[-1500:])); continue
            nom = subprocess.run(["dpkg-deb", "-f", "/tmp/p.deb", "Package"], capture_output=True, text=True).stdout.strip()
            livre = {os.path.basename(f) for f in subprocess.run(["dpkg", "-L", nom], capture_output=True, text=True).stdout.split("\n")}
            M = {m + " (%s)" % f for f in subprocess.run(["dpkg", "-L", nom], capture_output=True, text=True).stdout.split("\n") if re.search(r"/bin/|/obs-plugins/.*\.so", f) and os.path.isfile(f) for m in manque(f) if m not in livre}
            dire(not M, "%s : %s installé%s" % (cle, os.path.basename(u), ", manque " + " ".join(sorted(M)) if M else ""))
        except Exception as e: dire(False, "%s : %s" % (cle, e))
    m = open(ici + "miroir.py").read(); u = re.search(r'DROIDCAM = "([^"]+)"', m).group(1); P = re.search(r"apt-get install -y (libgtk[^;]+);", m).group(1).split()
    open("/tmp/d.zip", "wb").write(tete(u).read()); zipfile.ZipFile("/tmp/d.zip").extractall("/tmp/droidcam"); r = apt(*P)
    M = manque("/tmp/droidcam/droidcam") + manque("/tmp/droidcam/droidcam-cli"); dire(not r.returncode and not M and os.path.exists("/tmp/droidcam/droidcam"), "droidcam : %s %s %s" % (sorted(os.listdir("/tmp/droidcam"))[:8], M, r.stderr[-200:]))
    d = json.load(tete("https://api.bitfocus.io/v1/product/companion-satellite/packages?limit=20")); L = d if isinstance(d, list) else d.get("packages", [])
    p = next((x for x in L if x.get("target") == "linux-tgz"), None); print([(x.get("target"), x.get("version"), x.get("uri")) for x in L[:8]] if not p else p.get("uri"))
    if p:
        open("/tmp/s.tgz", "wb").write(tete(p["uri"]).read()); shutil.rmtree("/tmp/sat", ignore_errors=True); os.makedirs("/tmp/sat"); subprocess.run(["tar", "-xf", "/tmp/s.tgz", "-C", "/tmp/sat"], check=True)
        E = [f for f in glob.glob("/tmp/sat/**/*", recursive=True) if os.path.isfile(f) and os.access(f, os.X_OK) and ".so" not in f]; print(E[:12]); dire(any(os.path.basename(f) == "companion-satellite" for f in E), "satellite")
    else: dire(False, "satellite : aucune archive Linux")
    sys.exit(bool(ko))


def main():
    if "--installer" in sys.argv: return essayer()
    import types
    try: import gi  # noqa
    except ImportError: sys.modules["gi"] = types.ModuleType("gi")
    from xiii.pack import PACK
    with cf.ThreadPoolExecutor(8) as ex: R = list(ex.map(lambda p: (p[0], p[3], *verifier(p[0], p[3])), PACK))
    for cle, src, ok, t in R: print("%s %-14s %-48s %s" % ("OK       " if ok else "ÉCHEC    ", cle, src[:48], t))
    ko = sum(not r[2] for r in R); print("PACK : %d logiciels, %d introuvables" % (len(R), ko)); sys.exit(bool(ko))


if __name__ == "__main__": main()
