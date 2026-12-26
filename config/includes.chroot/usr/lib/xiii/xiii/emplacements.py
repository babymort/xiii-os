# OS XIII — où GUSTAVE range ce qui pèse et ce qu'il apprend (EM) : les modèles, et la mémoire de ce qu'il a appris de Claude. La personne choisit le disque.
#   modeles() / appris()       le dossier en cours
#   deplacer(quoi, dossier)    copie, vérifie, bascule, puis efface l'ancien. Une coupure en route ne perd rien : l'ancien dossier sert tant que le nouveau n'est pas complet
# Application développée par Matthieu Lamotte.
import os, shutil, sys, threading, time
from . import gustave as G

NOMS = {"modeles": "Modèles d'IA", "appris": "Compétences et méthodes apprises"}
def _choisis(): r = G.reglage().get("dossiers"); return r if isinstance(r, dict) else {}
def origine(quoi):
    if quoi == "modeles": return os.environ.get("GUSTAVE_MODELES") or os.path.join(G.DOSSIER, "modeles")
    from . import competences as K
    return K.habituel()
def dossier(quoi):
    d = _choisis().get(quoi); return d if d else origine(quoi)
def modeles():
    """Un disque débranché ne fait pas tout retélécharger ailleurs : on le dit, et le modèle attend."""
    return dossier("modeles")
def appris(): return dossier("appris")
def absent(quoi): d = _choisis().get(quoi); return bool(d) and not os.path.isdir(d)
def _taille(d): return sum(os.path.getsize(os.path.join(c, f)) for c, _d, fs in os.walk(d) for f in fs if os.path.exists(os.path.join(c, f))) if os.path.isdir(d) else 0
def _fichiers(quoi): d = dossier(quoi); return [f for f in (os.listdir(d) if os.path.isdir(d) else []) if not f.endswith((".part", ".tmp", ".gustave-essai"))]

_e = {"etape": "", "dit": "", "part": 0.0}; _un = threading.Lock()
def etat(): return dict(_e)
def valide(p):
    """Le dossier demandé, prêt à servir, ou ValueError avec une phrase à montrer."""
    p = os.path.realpath(os.path.expanduser(str(p or "").strip().strip('"')))
    if not str(p) or len(p) < 3 or p in ("/", os.path.expanduser("~")): raise ValueError("Choisis un dossier précis, par exemple D:\\GUSTAVE." if G.WINDOWS else "Choisis un dossier précis.")
    if any(ord(c) < 32 for c in p): raise ValueError("Ce nom de dossier n'est pas valable.")
    interdits = [os.environ.get("SystemRoot", "C:/Windows"), os.environ.get("ProgramFiles", "C:/Program Files")] if G.WINDOWS else ["/usr", "/etc", "/boot", "/bin", "/lib", "/proc", "/sys", "/dev"]
    if any((p + "/").lower().startswith(i.replace("\\", "/").rstrip("/").lower() + "/") for i in interdits): raise ValueError("Ce dossier appartient au système. Choisis-en un autre.")
    try:
        os.makedirs(p, exist_ok=True); t = os.path.join(p, ".gustave-essai")
        with open(t, "w") as f: f.write("ok")
        os.remove(t)
    except OSError as e: raise ValueError("Je ne peux pas écrire dans ce dossier (%s)." % (e.strerror or e)) from e
    return p
def deplacer(quoi, vers, attendre=False):
    if quoi not in NOMS: raise ValueError("Dossier inconnu")
    p = valide(vers); de = dossier(quoi)
    n = {"modeles": "Modèles GUSTAVE", "appris": "Compétences GUSTAVE"}[quoi]
    if os.path.realpath(p) != os.path.realpath(origine(quoi)) and os.listdir(p) and os.path.basename(p) != n: p = os.path.join(p, n); os.makedirs(p, exist_ok=True)          # jamais mélangés avec ce qui s'y trouvait déjà
    if os.path.realpath(p) == os.path.realpath(de): raise ValueError("C'est déjà là.")
    if (p + "/").startswith(os.path.realpath(de) + "/"): raise ValueError("Choisis un dossier qui n'est pas dans l'ancien.")
    F = _fichiers(quoi); poids = sum(_taille(os.path.join(de, f)) if os.path.isdir(os.path.join(de, f)) else os.path.getsize(os.path.join(de, f)) for f in F); libre = shutil.disk_usage(p).free
    if libre < poids * 1.02 + 5e8: raise ValueError("Il manque de la place : %s à déplacer, %s libres là-bas." % (G.go(poids / 1e9), G.go(libre / 1e9)))
    if not _un.acquire(blocking=False): raise ValueError("Un déplacement est déjà en cours.")
    _e.update(etape="encours", dit="Copie en cours", part=0.0)
    def faire():
        from . import avis
        fait = 0; cle = "deplacer-" + quoi
        try:
            for f in F:
                a, b = os.path.join(de, f), os.path.join(p, f)
                L = [(os.path.join(c, x), os.path.join(b, os.path.relpath(os.path.join(c, x), a))) for c, _d, fs in os.walk(a) for x in fs] if os.path.isdir(a) else [(a, b)]
                for x, y in L:
                    os.makedirs(os.path.dirname(y), exist_ok=True); t = os.path.getsize(x)
                    if os.path.exists(y) and os.path.getsize(y) == t: fait += t; continue          # déjà copié avant une coupure
                    with open(x, "rb") as i, open(y + ".part", "wb") as o:
                        while (m := i.read(1 << 22)): o.write(m); fait += len(m); _e.update(part=fait / max(1, poids)); avis.avance(cle, "Déplacement : " + NOMS[quoi], fait, poids)
                    if os.path.getsize(y + ".part") != t: raise OSError("copie incomplète de %s" % os.path.basename(x))
                    os.replace(y + ".part", y)
            r = {k: v for k, v in _choisis().items() if k != quoi}; G.regler(dossiers=r if os.path.realpath(p) == os.path.realpath(origine(quoi)) else dict(r, **{quoi: p}))
            if quoi == "modeles": G.regler(relance=time.time()); time.sleep(6)          # le moteur redémarre depuis le nouveau dossier, et lâche l'ancien
            else:
                from . import competences as K
                K._cache.clear()
            for f in F:
                a = os.path.join(de, f)
                for _ in range(20):
                    try: shutil.rmtree(a) if os.path.isdir(a) else os.remove(a); break
                    except OSError: time.sleep(1)                      # Windows : encore ouvert quelques secondes
            _e.update(etape="fini", dit="C'est rangé dans %s." % p, part=1.0); avis.dire("%s : déplacé" % NOMS[quoi], p, "bien", "dossiers", cle)
        except Exception as e: _e.update(etape="rate", dit="Le déplacement s'est arrêté : %s. Rien n'est perdu, l'ancien dossier sert encore." % e); avis.dire("Déplacement interrompu", str(e), "erreur", "dossiers", cle); print("emplacements :", e, file=sys.stderr)
        finally: avis.fini(cle); _un.release()
    t = threading.Thread(target=faire, daemon=True); t.start(); attendre and t.join(); return p
def panneau():
    L = []
    for q in NOMS:
        d = dossier(q); L.append({"id": q, "nom": NOMS[q], "dossier": d, "go": round(_taille(d) / 1e9, 2), "absent": absent(q), "libre": round(shutil.disk_usage(d).free / 1e9, 1) if os.path.isdir(d) else None, "choisi": q in _choisis()})
    return {"L": L, "etat": etat()}
