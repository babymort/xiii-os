# OS XIII — demander une clé dans une carte à part (T14) : la personne la colle dans un champ caché, GUSTAVE l'écrit dans le fichier .env du projet, et c'est tout.
# Elle ne passe ni par la conversation, ni par un modèle, ni par le journal : l'IA apprend seulement qu'elle est là, et sous quel nom. Le fichier est lisible par ce compte seulement, et Git l'ignore.
# Application développée par Matthieu Lamotte.
import os, re, secrets, threading
NOM = re.compile(r"[A-Z][A-Z0-9_]{2,59}")
_attend, _verrou = {}, threading.Lock()                               # {n: {"fil", "nom", "ou", "fini": Event, "ok"}}
class Pas(ValueError):
    """Impossible, avec la raison."""

def ecrire(ou, nom, valeur):
    """Pose NOM=valeur dans .env, sans toucher aux autres lignes."""
    p = os.path.join(ou, ".env")
    if os.path.islink(p): raise Pas("Le fichier .env de ce projet est un raccourci vers ailleurs")
    try: L = open(p, encoding="utf-8").read().split("\n")
    except FileNotFoundError: L = []
    l = '%s="%s"' % (nom, valeur.replace("\\", "\\\\").replace('"', '\\"')); k = next((k for k, x in enumerate(L) if re.match(r"\s*(?:export\s+)?%s\s*=" % nom, x)), None)
    if k is None: L = [x for x in L] if L and L != [""] else []; L = (L[:-1] if L and L[-1] == "" else L) + [l, ""]
    else: L[k] = l
    t = p + ".neuf"
    with open(os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8", newline="\n") as f: f.write("\n".join(L))
    os.replace(t, p)
    if os.path.exists(os.path.join(ou, ".git")):
        g = os.path.join(ou, ".gitignore"); x = open(g, encoding="utf-8").read() if os.path.exists(g) else ""
        if not re.search(r"(?m)^/?\.env\s*$", x):
            with open(g, "a", encoding="utf-8", newline="\n") as f: f.write(("" if not x or x.endswith("\n") else "\n") + ".env\n")

def demander(nom, pour):
    """L'outil : attend que la personne la colle. Rend ce que l'IA a le droit de savoir."""
    from . import accords as A
    from .outils_gustave import ICI
    from . import changements as X
    d = getattr(ICI, "d", None); e = d.ecran if d else None; nom = str(nom).strip().upper()
    if not NOM.fullmatch(nom): return "Erreur : le nom doit ressembler à STRIPE_API_KEY"
    if not e or not hasattr(e, "dire") or not hasattr(e, "id"): return "Personne ne peut coller une clé ici. Dis quelle clé il faut, et où la mettre."
    ou, _g = X.dossier(e)
    if not ou: return "Erreur : cette conversation n'a pas de dossier de travail"
    n = secrets.token_hex(8); x = {"fil": e.id, "nom": nom, "ou": ou, "fini": threading.Event(), "ok": False}
    with _verrou: _attend[n] = x
    e.dire("cle", n=n, nom=nom, pour=str(pour).strip()[:300]); e.attend = True; reste = A.DUREE
    try:
        while reste > 0 and not d.arret.is_set() and not x["fini"].wait(1): reste -= 1
    finally:
        e.attend = False
        with _verrou: _attend.pop(n, None)
    e.dire("cle-fin", n=n, ok=x["ok"]); return "La clé %s est dans le fichier .env du projet. Tu ne peux pas la lire : ton code la prend dans l'environnement." % nom if x["ok"] else "La personne n'a pas donné cette clé. Continue sans, et dis ce qui ne marchera pas."

def panneau(): return {}
def ordonner(c):
    with _verrou: x = _attend.get(str(c.get("n")))
    if not x or x["fil"] != c.get("fil"): raise Pas("Cette demande est passée")
    if c.get("faire") == "refuser": x["fini"].set(); return {}
    v = c.get("valeur")
    if c.get("faire") != "donner" or not isinstance(v, str) or not v.strip() or len(v) > 8000 or "\n" in v.strip() or "\0" in v: raise Pas("Colle la clé sur une seule ligne")
    try: ecrire(x["ou"], x["nom"], v.strip())
    except OSError as e: raise Pas("Le fichier .env ne s'écrit pas (%s)" % e.strerror)
    x["ok"] = True; x["fini"].set(); return {}
