#!/usr/bin/env python3
# OS XIII — le moteur d'IA sur chaque machine : Windows, Mac (puce Apple ou Intel), Linux (PC ou ARM, comme un Raspberry Pi). Le bon programme est pris dans la liste de llama.cpp, avec ou sans l'API de GitHub.
#   python3 tests/systemes.py [dossiers du cerveau] [--vrai]          --vrai : le télécharge pour de bon sur cette machine et le fait répondre
# Application développée par Matthieu Lamotte.
import io, json, os, subprocess, sys, tarfile, tempfile, urllib.error, zipfile
H = os.environ["HOME"] = os.environ["USERPROFILE"] = os.path.realpath(tempfile.mkdtemp()); [os.environ.pop(k, None) for k in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME")]
ICI = [a for a in sys.argv[1:] if not a.startswith("--")] or [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/xiii")]; sys.path[:0] = ICI
if sys.platform == "win32": import gustave_windows; gustave_windows.brancher(maison=H)
for s_ in (sys.stdout, sys.stderr): s_.reconfigure(encoding="utf-8")
from xiii import gustave as G
rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + "Machines : " + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
V = "b12939"; NOMS = ["llama-%s-bin-" % V + x for x in ("macos-arm64.tar.gz", "macos-arm64-kleidiai.tar.gz", "macos-x64.tar.gz", "ubuntu-x64.tar.gz", "ubuntu-arm64.tar.gz", "ubuntu-vulkan-x64.tar.gz", "ubuntu-vulkan-arm64.tar.gz", "ubuntu-rocm-7.2-x64.tar.gz", "ubuntu-s390x.tar.gz", "android-arm64.tar.gz",
    "win-cpu-x64.zip", "win-cpu-arm64.zip", "win-vulkan-x64.zip", "win-cuda-12.4-x64.zip", "win-opencl-adreno-arm64.zip")] + ["cudart-llama-bin-win-cuda-12.4-x64.zip", "llama-%s-xcframework.zip" % V]
def archive(nom, f):
    exe = "llama-server" + (".exe" if "win" in nom else "")
    if f.endswith(".zip"):
        with zipfile.ZipFile(f, "w") as z: z.writestr(exe, nom)
    else:
        with tarfile.open(f, "w:gz") as t: i = tarfile.TarInfo("llama-%s/%s" % (V, exe)); i.size = len(nom); t.addfile(i, io.BytesIO(nom.encode()))
pris = []; vrai = (G.WINDOWS, G.ARM, G.telecharger, G.urllib.request.urlopen, sys.platform)
class R(io.BytesIO): headers = {"Content-Length": "9"}
def reseau(api):
    def ouvrir(q, **k):
        u = getattr(q, "full_url", q)
        if "api.github.com" in u:
            if not api: raise urllib.error.HTTPError(u, 403, "limite", {}, None)
            return R(json.dumps([{"tag_name": "nightly", "assets": [{"name": "nightly-tag.txt"}]}, {"assets": [{"name": n, "browser_download_url": "https://x/" + n, "size": 9} for n in NOMS]}]).encode())
        if u.endswith("releases.atom"): return R(('<link href="https://github.com/ggml-org/llama.cpp/releases/tag/v1.4.0"/><content type="html">&lt;a href=&quot;https://github.com/ggml-org/llama.cpp/releases/tag/v1.4.0&quot;&gt;ggml v1.4.0&lt;/a&gt;: notes</content><link href="https://github.com/ggml-org/llama.cpp/releases/tag/%s"/>' % V).encode())        # comme le 1er janvier 2027 : des notes qui contiennent un lien
        if u.rsplit("/", 1)[-1] in NOMS: return R(b"")
        if set(u) & set(' <>"'): raise ValueError("adresse impossible : " + u[:90])
        raise urllib.error.HTTPError(u, 404, "absent", {}, None)
    return ouvrir
G.telecharger = lambda u, f, *a, **k: (pris.append(u.rsplit("/", 1)[-1]), os.makedirs(os.path.dirname(f), exist_ok=True), archive(pris[-1], f)); G.ecrire_etat = lambda **k: None
for quoi, win, arm, pf, vk, attendu in (("Windows", True, False, "win32", False, "win-cpu-x64.zip"), ("Windows avec une carte graphique", True, False, "win32", True, "win-vulkan-x64.zip"), ("Windows sur ARM", True, True, "win32", False, "win-cpu-x64.zip"), ("Mac à puce Apple", False, True, "darwin", False, "macos-arm64.tar.gz"),
                                        ("Mac Intel", False, False, "darwin", False, "macos-x64.tar.gz"), ("Linux", False, False, "linux", False, "ubuntu-x64.tar.gz"), ("Linux avec une carte graphique", False, False, "linux", True, "ubuntu-vulkan-x64.tar.gz"), ("Raspberry Pi et Linux ARM", False, True, "linux", False, "ubuntu-arm64.tar.gz")):
    for api in (True, False):
        G.WINDOWS, G.ARM = win, arm; G.urllib.request.urlopen = reseau(api); d = os.path.join(H, "moteur-%d" % len(pris)); pris.append("")
        try: sys.platform = pf; s = G.systeme(); sys.platform = vrai[4]; G.systeme, garde = (lambda: s), G.systeme; G.installer_moteur(d, vk); G.systeme = garde
        except Exception as e: sys.platform = vrai[4]; dire(False, quoi, e); continue
        dire(pris[-1] == "llama-%s-bin-%s" % (V, attendu) and any("llama-server" in f for _a, _b, F in os.walk(d) for f in F), quoi + ("" if api else ", quand GitHub limite les demandes"), pris[-1])
G.WINDOWS, G.ARM, G.telecharger, G.urllib.request.urlopen = vrai[:4]; m = G.materiel(); dire(m["ram"] > 1 and m["coeurs"] >= 1, "la mémoire et les cœurs de cette machine se lisent (%.1f Go, %d)" % (m["ram"], m["coeurs"]), m)
from xiii import images as I; dire(I.FICHIER_MOTEUR == ("koboldcpp-nocuda.exe" if G.WINDOWS else "koboldcpp-mac-arm64" if sys.platform == "darwin" else "koboldcpp-linux-x64-nocuda") and I.SANS_IMAGES == (not G.WINDOWS and (sys.platform == "darwin") != G.ARM), "le moteur d'images qui va à ce système", (I.FICHIER_MOTEUR, I.SANS_IMAGES))
if "--vrai" in sys.argv:
    G.installer_moteur(); x = G.serveur_llama(); r = subprocess.run([x, "--version"], capture_output=True, text=True, timeout=60, env=dict(os.environ, LD_LIBRARY_PATH=os.path.dirname(x))) if x else None; dire(r and "version" in (r.stdout + r.stderr).lower(), "le vrai moteur se télécharge et démarre ici", r and (r.returncode, r.stderr[-300:])); print((r.stderr + r.stdout).strip()[:200] if r else "")
print("\n%d raté(s)" % len(rates)); sys.exit(min(len(rates), 9))
