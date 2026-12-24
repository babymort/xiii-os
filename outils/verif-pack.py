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


def main():
    import types
    try: import gi  # noqa
    except ImportError: sys.modules["gi"] = types.ModuleType("gi")
    from xiii.pack import PACK
    with cf.ThreadPoolExecutor(8) as ex: R = list(ex.map(lambda p: (p[0], p[3], *verifier(p[0], p[3])), PACK))
    for cle, src, ok, t in R: print("%s %-14s %-48s %s" % ("OK       " if ok else "ÉCHEC    ", cle, src[:48], t))
    ko = sum(not r[2] for r in R); print("PACK : %d logiciels, %d introuvables" % (len(R), ko)); sys.exit(bool(ko))


if __name__ == "__main__": main()
