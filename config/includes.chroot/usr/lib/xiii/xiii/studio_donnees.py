# OS XIII — les données de Studio XIII (tableaux, tâches, mémos, objectifs), sans rien d'affiché : GUSTAVE s'en sert aussi hors du bureau d'OS XIII.
# Application développée par Matthieu Lamotte.
import datetime, json, os, time, uuid
from . import config

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]

MODELES = {
    "vide": ("Tableau vide", [("À faire", "#8b949e"), ("En cours", "#539bf5"), ("Terminé", "#57ab5a")]),
    "prepro": ("Pré-production", [("Idées", "#b083f0"), ("Écriture", "#539bf5"), ("Repérages", "#d4a72c"), ("Casting / équipe", "#f0883e"), ("Prêt", "#57ab5a")]),
    "tournage": ("Tournage", [("À tourner", "#8b949e"), ("Aujourd'hui", "#f0883e"), ("Tourné", "#539bf5"), ("Sauvegardé", "#57ab5a")]),
    "postprod": ("Post-production", [("Dérushage", "#8b949e"), ("Montage", "#539bf5"), ("Étalonnage", "#b083f0"), ("Son / mixage", "#d4a72c"), ("Fini", "#57ab5a")]),
    "livraison": ("Livraison", [("À exporter", "#8b949e"), ("En validation", "#d4a72c"), ("Retours client", "#e5534b"), ("Livré", "#57ab5a")]),
}

def nid(): return uuid.uuid4().hex[:10]

def aujourdhui(): return datetime.date.today()
def lire_date(s):
    try: return datetime.date.fromisoformat(str(s or ""))
    except ValueError: return None
def date_courte(d):
    if not d: return ""
    j = (d - aujourdhui()).days
    return "aujourd'hui" if j == 0 else "demain" if j == 1 else "hier" if j == -1 else "%d %s" % (d.day, MOIS[d.month - 1][:4] + ".")
def saisie_date(t):
    """« 27/11 », « 27/11/2026 », « 2026-11-27 », « demain » → date ISO."""
    t = (t or "").strip().lower()
    if not t: return ""
    if t in ("aujourd'hui", "auj"): return aujourdhui().isoformat()
    if t == "demain": return (aujourdhui() + datetime.timedelta(days=1)).isoformat()
    for f in ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d", "%d/%m"):
        try:
            d = datetime.datetime.strptime(t, f).date()
            if f == "%d/%m": d = d.replace(year=aujourdhui().year)
            return d.isoformat()
        except ValueError: pass
    return ""

# ====================================================================================== données
class Donnees:
    """Fichiers JSON du projet actif. Écriture atomique, relus à chaque changement de projet."""
    def __init__(self, projet=None):
        self.projet = projet if projet is not None else (config.charger().get("projet_actif") or "")
        base = os.path.expanduser("~/XIII")
        self.dossier = os.path.join(base, self.projet, ".studio") if self.projet else os.path.join(base, ".studio")
        os.makedirs(self.dossier, exist_ok=True)
        self.c = {}; self.passe = []; self.vu = {}          # passe : ce que contenaient les fichiers avant les derniers changements (Ctrl+Z)

    def lire(self, nom, defaut):
        if nom not in self.c:
            try: self.c[nom] = json.load(open(os.path.join(self.dossier, nom + ".json"), encoding="utf-8"))
            except Exception: self.c[nom] = defaut
            self.vu[nom] = json.dumps(self.c[nom], ensure_ascii=False)
        return self.c[nom]

    def ecrire(self, nom):
        n = json.dumps(self.c[nom], ensure_ascii=False)
        if nom in self.vu and self.vu[nom] != n: self.passe = (self.passe + [(nom, self.vu[nom])])[-40:]
        self.vu[nom] = n; self._poser(nom)

    def annuler(self):
        """Remet le dernier fichier changé comme avant ; renvoie son nom, ou None s'il n'y a rien à annuler."""
        if not self.passe: return None
        nom, avant = self.passe.pop(); self.c[nom] = json.loads(avant); self.vu[nom] = avant; self._poser(nom); return nom

    def _poser(self, nom):
        f = os.path.join(self.dossier, nom + ".json"); t = f + ".tmp"
        with open(t, "w", encoding="utf-8") as o: json.dump(self.c[nom], o, ensure_ascii=False, indent=1)
        os.replace(t, f)

    # --- organiser
    def tableaux(self):
        d = self.lire("organiser", {"tableaux": [], "actif": None})
        if not d["tableaux"]:
            self.nouveau_tableau("tournage" if self.projet else "vide", ecrire=False)
        return d

    def nouveau_tableau(self, modele="vide", nom=None, ecrire=True):
        d = self.lire("organiser", {"tableaux": [], "actif": None})
        titre, cols = MODELES.get(modele, MODELES["vide"])
        t = {"id": nid(), "nom": nom or titre, "modele": modele, "colonnes": [{"id": nid(), "nom": n, "couleur": c, "cartes": []} for n, c in cols]}
        d["tableaux"].append(t); d["actif"] = t["id"]
        if ecrire: self.ecrire("organiser")
        return t

    def tableau_actif(self):
        d = self.tableaux()
        return next((t for t in d["tableaux"] if t["id"] == d.get("actif")), d["tableaux"][0])

    def trouver_carte(self, cid):
        for t in self.tableaux()["tableaux"]:
            for c in t["colonnes"]:
                for i, k in enumerate(c["cartes"]):
                    if k["id"] == cid: return t, c, i, k
        return None, None, None, None

    def deplacer_carte(self, cid, col_id, index):
        t, c, i, k = self.trouver_carte(cid)
        if not k: return
        c["cartes"].pop(i)
        dest = next(x for x in t["colonnes"] if x["id"] == col_id)
        if dest is c and index > i: index -= 1
        dest["cartes"].insert(max(0, min(index, len(dest["cartes"]))), k)
        self.ecrire("organiser")

    # --- autres bases
    def taches(self): return self.lire("taches", [])
    def memos(self): return self.lire("memos", [])
    def attend(self, t):
        """Tâches pas encore faites dont dépend t."""
        P = {x["id"]: x for x in self.taches()}; return [P[i] for i in t.get("apres", []) if i in P and P[i].get("statut") != "fait"]
    def peut_suivre(self, t, u):
        """t peut-elle attendre u ? Non si u attend déjà t, directement ou de proche en proche : elles se bloqueraient."""
        P = {x["id"]: x for x in self.taches()}; pile = [u["id"]]; vus = set()
        while pile:
            i = pile.pop()
            if i == t["id"]: return False
            if i in vus or i not in P: continue
            vus.add(i); pile += P[i].get("apres", [])
        return True
    def objectifs(self): return self.lire("objectifs", {"semaine": [], "mois": [], "annee": []})
    def habitudes(self): return self.lire("habitudes", [{"nom": "Sauvegarder les rushes", "jours": {}}, {"nom": "Vérifier le planning du lendemain", "jours": {}}])

def ajouter_carte(titre, type_="plan", champs=None, colonne=None, projet=None, etiquettes=None):
    """Carte ajoutée de l'extérieur (Lecteur XIII, déchargement des cartes…) dans le tableau actif du projet."""
    d = Donnees(projet); t = d.tableau_actif()
    c = next((x for x in t["colonnes"] if colonne and x["nom"].lower() == colonne.lower()), t["colonnes"][0])
    k = {"id": nid(), "titre": titre, "type": type_, "champs": champs or {}, "etiquettes": etiquettes or [], "checklist": [], "personnes": [], "commentaires": [], "cree": time.time()}
    c["cartes"].insert(0, k); d.ecrire("organiser")
    return t["nom"], c["nom"]
