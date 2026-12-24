# OS XIII — la liaison privée de GUSTAVE (GD2) : le PC et le téléphone se rejoignent par Tailscale. Aucun port ouvert sur la box, rien de visible sur Internet.
#   etape()   : où on en est : ("absent" | "arrete" | "compte" | "https" | "pret", adresse à ouvrir ou de la page)
#   activer() : avance d'autant d'étapes que possible, rend la même chose. couper() : la page n'est plus joignable ; Tailscale reste comme il était.
# « tailscale serve » ne montre la page qu'aux appareils du compte. « funnel », qui la montrerait à tout Internet, n'est jamais utilisé.
# Application développée par Matthieu Lamotte.
import json, re, shutil, subprocess
from . import gustave as G

PORT = 8015                                                          # la porte de distance.py, sur ce PC seulement

def _ts(*a, delai=15):
    """(code, texte). Une commande qui attend quelqu'un (accord à donner sur le site) est coupée, son texte gardé."""
    try: r = subprocess.run(["tailscale", *a], capture_output=True, text=True, timeout=delai, stdin=subprocess.DEVNULL); return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired as e: return 1, "".join(x.decode(errors="replace") if isinstance(x, bytes) else x or "" for x in (e.stdout, e.stderr))
    except OSError: return 1, ""

def _json(*a):
    try: return json.loads(_ts(*a)[1])
    except ValueError: return {}

def _lien(t):
    m = re.search(r"https://login\.tailscale\.com/\S+", t); return m.group(0) if m else ""

def _nom(st): return ((st.get("Self") or {}).get("DNSName") or "").rstrip(".")

def _servi():
    """Le port où notre page est servie, et ceux déjà pris par autre chose."""
    s = _json("serve", "status", "--json"); pris = {int(p) for p in s.get("TCP") or {}}; ici = None
    for hote, w in (s.get("Web") or {}).items():
        if any(h.get("Proxy") == "http://127.0.0.1:%d" % PORT for h in (w.get("Handlers") or {}).values()): ici = int(hote.rsplit(":", 1)[1])
    return ici, pris

def adresse(nom, port): return "https://" + nom + ("" if port == 443 else ":%d" % port)

def etape():
    if not shutil.which("tailscale"): return "absent", ""
    st = _json("status", "--json"); e = st.get("BackendState")
    if e in ("NeedsLogin", "NeedsMachineAuth"): return "compte", st.get("AuthURL") or ""
    if e != "Running": return "arrete", ""
    ici = _servi()[0]
    return ("pret", adresse(_nom(st), ici)) if ici and G.reglage().get("distance") else ("https", "")

def activer(admin):
    """admin(commande) → (réussi, texte) : demande le mot de passe, seulement si c'est nécessaire. Lève RuntimeError avec une phrase à montrer."""
    e = etape()
    if e[0] == "absent" or _ts("status", "--json")[0]:
        ok, t = admin(["/usr/local/sbin/xiii-liaison"])
        if not ok: raise RuntimeError(t.strip().split("\n")[-1][:200] or "Activation annulée, rien n'a changé")
        e = etape()
    if e[0] in ("arrete", "compte"):
        c, t = _ts("up", "--timeout=8s", delai=20)
        if c and "access denied" in t.lower():                        # Tailscale était déjà là, réservé à l'administrateur
            ok, t = admin(["/usr/local/sbin/xiii-liaison"])
            if not ok: raise RuntimeError("Activation annulée, rien n'a changé")
            c, t = _ts("up", "--timeout=8s", delai=20)
        e = etape()
        if e[0] != "https" and e[0] != "pret": return "compte", _lien(t) or e[1]
    if e[0] == "pret": return e
    ici, pris = _servi()
    if not ici:
        port = next((p for p in (443, 8443, 10000) if p not in pris), None)     # 443 sert peut-être déjà à autre chose : on n'y touche pas
        if not port: raise RuntimeError("Tailscale partage déjà d'autres pages sur ce PC, il ne reste pas de place")
        c, t = _ts("serve", "--bg", "--yes", "--https=%d" % port, "http://127.0.0.1:%d" % PORT, delai=12)
        if c and "access denied" in t.lower():
            if not admin(["/usr/local/sbin/xiii-liaison"])[0]: raise RuntimeError("Activation annulée, rien n'a changé")
            c, t = _ts("serve", "--bg", "--yes", "--https=%d" % port, "http://127.0.0.1:%d" % PORT, delai=12)
        if not _servi()[0]:
            if _lien(t): return "https", _lien(t)
            raise RuntimeError(t.strip().split("\n")[-1][:200] or "Tailscale n'a pas répondu")
    G.regler(distance=True); return etape()

def couper():
    G.regler(distance=False); ici = _servi()[0]
    if ici: _ts("serve", "--https=%d" % ici, "off")

def qr(texte):
    return subprocess.run(["qrencode", "-o", "-", "-s", "7", "-m", "1", texte], capture_output=True).stdout
