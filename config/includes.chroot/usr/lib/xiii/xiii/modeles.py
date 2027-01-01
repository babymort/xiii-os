# OS XIII — les modèles que GUSTAVE sait employer (GA6) : ceux du catalogue (relevé par outils/modeles.py) et ceux que la personne a ajoutés depuis Hugging Face.
# Que des données : aucun autre module de GUSTAVE n'est chargé d'ici, gustave.py s'en sert au démarrage.
# Application développée par Matthieu Lamotte.
import json, math, os, re
PERSO = os.path.expanduser("~/.config/xiii/gustave-modeles.json")
REPONSE = {"temperature": 0.4, "top_k": 40, "top_p": 0.95, "min_p": 0.05}
CLE = re.compile(r"[a-z0-9][a-z0-9.-]{0,60}"); DEPOT = re.compile(r"[A-Za-z0-9][\w.-]{0,95}/[A-Za-z0-9][\w.-]{0,95}"); FICHIER = re.compile(r"(?:[\w][\w.+-]{0,150}/){0,3}[\w][\w.+-]{0,200}\.gguf", re.I)
PARTIE = re.compile(r"-(\d{5})-of-(\d{5})\.gguf$", re.I)
METIERS = ("discuter", "code", "reflechir", "ecrire", "traduire", "voir")          # « chef », le métier d'ALPHA, prend ceux qui savent réfléchir

def lire(f):
    try: d = json.load(open(f, encoding="utf-8")); return d if isinstance(d, list) else []
    except (OSError, ValueError): return []

def valide(x):
    """Une fiche de modèle venue d'ailleurs, réduite à ce qu'on accepte. Lève ValueError : jamais d'adresse libre, toujours une empreinte."""
    def morceau(d):
        if not isinstance(d, dict) or not isinstance(d.get("octets"), int) or not (10_000 if x.get("suite") else 10_000_000) < d["octets"] < 400_000_000_000 or not re.fullmatch(r"[0-9a-f]{64}", str(d.get("sha256"))) or not FICHIER.fullmatch(str(d.get("fichier"))) or ".." in d["fichier"]: raise ValueError("Fiche de modèle incorrecte")
        return {"fichier": d["fichier"], "octets": d["octets"], "sha256": d["sha256"]}
    if not isinstance(x, dict) or not CLE.fullmatch(str(x.get("cle"))) or not DEPOT.fullmatch(str(x.get("depot"))) or ".." in x["depot"]: raise ValueError("Fiche de modèle incorrecte")
    texte = lambda k, n: re.sub(r"[\x00-\x1f<>]", " ", str(x.get(k) or ""))[:n].strip()
    r = dict(morceau(x), cle=x["cle"], nom=texte("nom", 60) or x["cle"], auteur=texte("auteur", 60), depot=x["depot"], licence=texte("licence", 40), dit=texte("dit", 200), metiers=[m for m in x.get("metiers") or [] if m in METIERS] or ["discuter"])
    if x.get("vision"): r["vision"] = morceau(x["vision"])
    if x.get("adaptateur"): r["adaptateur"] = morceau(x["adaptateur"])          # un réglage livré à part, que le moteur ajoute au modèle
    if x.get("suite"):                                               # un très grand modèle vient en plusieurs fichiers numérotés, que le moteur retrouve par leur nom
        S = [morceau(y) for y in x["suite"]]; N = [r["fichier"]] + [y["fichier"] for y in S]; m = [PARTIE.search(f) for f in N]
        if len(N) > 60 or not all(m) or [int(y.group(1)) for y in m] != list(range(1, len(N) + 1)) or {int(y.group(2)) for y in m} != {len(N)} or len({f[:y.start()] for f, y in zip(N, m)}) > 1: raise ValueError("Fiche de modèle incorrecte")
        r["suite"] = S
    return r
def total(x): return x["octets"] + sum(y["octets"] for y in x.get("suite", ())) + (x.get("adaptateur") or {}).get("octets", 0)

def memoire_conseillee(go): return max(3, math.ceil(go * 1.15 + 2.5))
def ligne(x): return x["cle"], x["nom"], x["depot"], x["fichier"], total(x) / 1e9, memoire_conseillee(total(x) / 1e9), REPONSE        # la même forme que gustave.PALIERS

class Modeles(dict):
    """{clé: ligne}, les paliers de base compris. Relit la liste de la personne quand elle change."""
    def __init__(self, paliers, catalogue):
        super().__init__({p[0]: p for p in paliers}); self.fiches = {x["cle"]: x for x in lire(catalogue)}; self.base = set(self); self.vu = None
        for x in self.fiches.values(): self.setdefault(x["cle"], ligne(x))
        self.livres = set(self)
    def relire(self):
        try: t = os.stat(PERSO).st_mtime_ns
        except OSError: t = 0
        if t == self.vu: return
        self.vu = t
        for k in [k for k in super().keys() if k not in self.livres]: super().pop(k); self.fiches.pop(k, None)
        for x in lire(PERSO):
            try: x = valide(x)
            except ValueError: continue
            if x["cle"] not in self.livres: self.fiches[x["cle"]] = x; super().__setitem__(x["cle"], ligne(x))
    def get(self, k, sinon=None): self.relire(); return super().get(k, sinon)
    def __getitem__(self, k): self.relire(); return super().__getitem__(k)
    def __contains__(self, k): self.relire(); return super().__contains__(k)
    def tous(self): self.relire(); return dict(self)
    def perso(self): self.relire(); return [k for k in super().keys() if k not in self.livres]
