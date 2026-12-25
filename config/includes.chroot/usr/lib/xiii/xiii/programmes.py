# OS XIII — les tâches programmées de GUSTAVE : « chaque matin à 8 h, résume mes mails et mon agenda ».
#   moment() comprend quand ; ajouter() garde la demande et ce qu'elle aura le droit de faire ; la barre appelle a_lancer() chaque minute
#   et lance « xiii-gustave tache ID », qui rejoue la demande comme si on venait de la poser, sans personne devant l'écran.
# Droits : à la création, la carte d'accord dit ce que la tâche pourra faire sans redemander (déduit de la demande, jamais plus).
# Tout le reste attend : la notification propose « Autoriser », pour cette action précise et une seule fois.
# Fichier : ~/.local/share/xiii/gustave/programmes.json. Paramètres › Tâches programmées.
# Application développée par Matthieu Lamotte.
import os, re, json, time, fcntl, calendar, datetime, subprocess
from . import francais as F
from .francais import plat, JOURS, MOIS_VRAI

def fichier():
    from . import gustave as G
    return os.path.join(G.DOSSIER, "programmes.json")

def lire():
    try: return json.load(open(fichier(), encoding="utf-8"))
    except (OSError, ValueError): return []

def modifier(f):
    """Applique f à la liste, sous verrou : la barre, les Paramètres, le chat et une tâche en cours écrivent tous ici."""
    from . import config
    os.makedirs(os.path.dirname(fichier()), exist_ok=True)
    with open(fichier() + ".verrou", "w") as v:
        fcntl.flock(v, fcntl.LOCK_EX); L = lire(); r = f(L); config.ecrire_json(fichier(), L, 0o600, ensure_ascii=False, indent=1); return r

def changer(i, **kv): modifier(lambda L: [x.update(kv) for x in L if x["id"] == i])
def trouver_id(i): return next((x for x in lire() if x["id"] == i), None)

# --- quand
_J = "|".join(JOURS)
PARTIES = {"matin": 8, "matins": 8, "midi": 12, "midis": 12, "apres-midi": 14, "soir": 19, "soirs": 19, "nuit": 22, "nuits": 22}
_P = r"matins?|midis?|apres-midi|soirs?|nuits?"
TOUTES = re.compile(r"\b(?:toutes les |chaque |tous les )(?:%s )?(heures?|minutes?|min|h|quarts? d'heure|demi-heures?)\b" % F.NB)
MOIS_ = re.compile(r"\b(?:(?:le |les )?(1er|premier|dernier|\d{1,2})(?: jour)? (?:de chaque mois|de tous les mois|du mois(?! (?:de|d'|dernier|prochain|suivant|precedent)))|(?:chaque mois|tous les mois|une fois par mois)(?:,? le (1er|premier|dernier|\d{1,2})(?! ?h)(?: jour)?(?: du mois)?)?)(?!\w)")
PLAGE = re.compile(r"\bdu (%s) au (%s)\b" % (_J, _J))
SEMAINE = re.compile(r"\b(?:(?:tous )?les jours (?:de (?:la )?semaine|ouvres|ouvrables)|chaque jour (?:de (?:la )?semaine|ouvre|ouvrable)|en semaine)\b")
WE = re.compile(r"\b(?:(?:tous )?les |chaque )week-?\s?ends?\b")
UNJOUR = re.compile(r"\b(?:(?:(?:tous )?les )(?:%s)s|chaque (?:%s))(?:(?:,? et |, )(?:tous )?(?:les |chaque )?(?:%s)s?)*(?!\w)" % (_J, _J, _J))
HEBDO = re.compile(r"\b(?:chaque semaine|toutes les semaines|une fois par semaine)\b")
QUOTI = re.compile(r"\b(?:(?:tous les|chaque) jours?|quotidiennement|(?:tous les|toutes les|chaque) (%s))(?!\w)" % _P)
PARTIE = re.compile(r"(?:,? (?:au |le |du |l')?|^)(%s)(?!\w)" % _P)
DANS = re.compile(r"\bdans (?:%s )?(heures?|minutes?|min|h|quart d'heure|demi-heure)\b" % F.NB)

def _heure(p, partie):
    """(« HH:MM » ou "", début, fin) : « 8h30 », « 8h du soir », « midi »."""
    m = next((m for m in F.HEURE.finditer(p) if not m.group("h") or int(m.group("h")) < 24), None)
    if not m: return "", 0, 0
    h, mn = (12 if m.group("midi") == "midi" else 0, 0) if m.group("midi") else (int(m.group("h")), int(m.group("m") or 0)); fin = m.end()
    s = re.match(r" (?:du |de l')(matin|apres-midi|soir)\b", p[fin:])
    if s: partie = s.group(1); fin += s.end()
    if h < 12 and (partie or "").startswith("apres") or h < 12 and h > 3 and (partie or "").startswith("soir"): h += 12
    return "%02d:%02d" % (h, mn), m.start(), fin

def moment(t, maintenant=None):
    """(règle, demande sans le moment), ou None. « Chaque lundi à 9 h, range… » se répète ; « ce soir à 20 h, éteins le PC » n'arrive qu'une fois."""
    n = maintenant or datetime.datetime.now(); p = plat(t); trous = []; r = None; partie = ""
    m = TOUTES.search(p)
    if m:
        u = m.group(2); k = F.nombre(m.group(1)) if m.group(1) else 1; r = {"type": "toutes", "minutes": max(5, k * (15 if u.startswith("quart") else 30 if u.startswith("demi") else 60 if u[0] == "h" else 1))}; trous.append(m.span())
    if not r and MOIS_.search(p):
        m = MOIS_.search(p); j = m.group(1) or m.group(2) or "1"; j = 1 if j in ("1er", "premier") else 31 if j == "dernier" else int(j)
        if 1 <= j <= 31: r = {"type": "mois", "jour": j}; trous.append(m.span())
    if not r:
        for x, jours in ((PLAGE, None), (SEMAINE, [0, 1, 2, 3, 4]), (WE, [5, 6]), (UNJOUR, None), (HEBDO, [0]), (QUOTI, list(range(7)))):
            m = x.search(p)
            if not m: continue
            if x is PLAGE: a, b = JOURS.index(m.group(1)), JOURS.index(m.group(2)); jours = [(a + i) % 7 for i in range((b - a) % 7 + 1)]
            elif x is UNJOUR: jours = [JOURS.index(y) for y in re.findall(_J, m.group())]
            elif x is QUOTI: partie = m.group(1) or ""
            r = {"type": "jours", "jours": sorted(set(jours))}; trous.append(m.span()); break
    if r and r["type"] != "toutes":
        fin = trous[0][1]; m = PARTIE.match(p[fin:])
        if m and not partie: partie = m.group(1); trous.append((fin, fin + m.end()))
        h, a, b = _heure(p, partie)
        if h: trous.append((a, b))
        r["heure"] = h or "%02d:00" % PARTIES.get(partie, 9)
    if not r:
        m = DANS.search(p)
        if m:
            u = m.group(2); k = F.nombre(m.group(1)) if m.group(1) else 1; r = {"type": "une", "quand": (n + datetime.timedelta(minutes=k * (15 if u.startswith("quart") else 30 if u.startswith("demi") else 60 if u[0] == "h" else 1))).isoformat(timespec="minutes")}; trous.append(m.span())
        else:
            d, h, _f, _r = F.quand(t, n.date()); m = F.DATE.search(p); partie = (re.search(r"\b(matin|midi|apres-midi|soir)\b", m.group()) or [""])[0] if m else ""
            h2, a, b = _heure(p, partie)
            if not d and not h2: return None
            if not h2 and not partie and d == n.date(): return None    # « aujourd'hui » tout court : c'est maintenant
            h2 = h2 or "%02d:00" % PARTIES.get(partie, 9); q = datetime.datetime.combine(d or n.date(), datetime.time.fromisoformat(h2))
            if q <= n:
                if d: return None
                q += datetime.timedelta(1)
            r = {"type": "une", "quand": q.isoformat(timespec="minutes")}; trous += ([m.span()] if d and m else []) + ([(a, b)] if b else [])
    x = list(t)
    for a, b in trous: x[a:b] = "\0" * (b - a)
    x = re.sub(r"\s*,?\s*\0+\s*,?\s*", " ", "".join(x)).strip(" ,;:.-!?"); x = re.sub(r"(?i)^cette nuit,?\s+|,?\s+cette nuit$", "", x); x = re.sub(r"(?i)\s+(?:à|a|le|de|et|vers|pour)$", "", x); return r, x[:1].upper() + x[1:]

def dire(r):
    """« chaque jour à 8h », « du lundi au vendredi à 9h », « demain à 20h »."""
    if r["type"] == "toutes": k = r["minutes"]; return "chaque heure" if k == 60 else "toutes les %d heures" % (k // 60) if k % 60 == 0 else "toutes les %d minutes" % k
    if r["type"] == "une": return "%s à %s" % (F.dire_date(r["quand"]), F.dire_heure(r["quand"][11:16]))
    j = r.get("jours"); q = ("le dernier jour de chaque mois" if r["jour"] == 31 else "le %s de chaque mois" % ("1er" if r["jour"] == 1 else r["jour"])) if r["type"] == "mois" else \
        "chaque jour" if len(j) == 7 else "du lundi au vendredi" if j == [0, 1, 2, 3, 4] else "chaque week-end" if j == [5, 6] else "chaque " + F.liste([JOURS[k] for k in j])
    return "%s à %s" % (q, F.dire_heure(r["heure"]))

def _jours_de(r, d):
    """Vrai si la règle tombe ce jour-là."""
    return d.weekday() in r["jours"] if r["type"] == "jours" else d.day == min(r["jour"], calendar.monthrange(d.year, d.month)[1])

def passage(r, n, sens=-1):
    """Le dernier passage prévu jusqu'à n (sens -1), ou le prochain après n (sens 1). None s'il n'y en a pas."""
    if r["type"] == "une": q = datetime.datetime.fromisoformat(r["quand"]); return q if (q <= n) == (sens < 0) else None
    if r["type"] == "toutes":
        z = n.replace(hour=0, minute=0, second=0, microsecond=0); k = r["minutes"]; q = z + datetime.timedelta(minutes=int((n - z).total_seconds() // 60) // k * k)
        return q if sens < 0 else min(q + datetime.timedelta(minutes=k), z + datetime.timedelta(1))
    h = datetime.time.fromisoformat(r["heure"])
    for i in range(63):
        q = datetime.datetime.combine(n.date() + datetime.timedelta(sens * i), h)
        if _jours_de(r, q.date()) and (q <= n if sens < 0 else q > n): return q

# --- droits : ce que la demande permet de faire sans redemander
DROITS = (("ranger_dossier", r"\b(?:rang|tri[ee]|class|organis)", "ranger un dossier"), ("deplacer", r"\b(?:deplac|transfer|boug|mets? .+ (?:dans|sur) )", "déplacer des fichiers"), ("copier", r"\b(?:copi|dupli|sauvegard)", "copier des fichiers"),
          ("renommer_en_lot", r"\brenomm", "renommer des fichiers"), ("deplacer", r"\brenomm", ""), ("creer_dossier", r"\b(?:cre|fais|prepar)\w* .*\bdossier", "créer un dossier"),
          ("mettre_a_la_corbeille", r"\b(?:supprim|effac|jett|vire[rz]?\b|nettoi|nettoy|mets? .+ (?:corbeille|poubelle))", "mettre des fichiers à la corbeille"), ("vider_corbeille", r"\bvide[rz]? (?:la |ma )?(?:corbeille|poubelle)", "vider la corbeille pour de bon"),
          ("ecrire_fichier", r"\b(?:ecri[srt]|enregistr|cre\w* .*\b(?:fichier|note|compte rendu))", "écrire un fichier"), ("ajouter_tache", r"\btaches?\b", "ajouter une tâche"), ("garder_memo", r"\bmemos?\b", "garder un mémo"),
          ("reglage_systeme", r"\b(?:mode (?:nuit|jour|sombre|clair)|theme|son\b|volume|luminosite|deranger|notifications)", "changer un réglage"), ("alimentation", r"\b(?:etei?n|redemarr|veille\b|verrouill)", "éteindre, redémarrer ou verrouiller le PC"), ("imprimer", r"\bimprim", "imprimer"))
AJOUT = re.compile(r"\b(?:ajout|cre|not|mets)\w*")
def droits(texte):
    """(outils permis, ce que ça veut dire) d'après la demande."""
    p = plat(texte); D = [(o, d) for o, x, d in DROITS if re.search(x, p) and (o not in ("ajouter_tache", "garder_memo") or AJOUT.search(p))]
    return sorted({o for o, _d in D}), [d for _o, d in D if d]
def annonce(texte, regle):
    """Ce que dit la carte d'accord."""
    D = droits(texte)[1]; return "Programmer %s : %s\nJe le ferai seul, session ouverte, et je te préviendrai du résultat.\n%s" % (dire(regle), texte, "Sans te redemander, je pourrai : %s." % F.liste(D) if D else "Je ne pourrai rien modifier sans te demander.")

def ajouter(texte, regle):
    from .studio_donnees import nid
    x = {"id": nid(), "texte": texte, "regle": regle, "droits": droits(texte)[0], "on": True, "vu": datetime.datetime.now().isoformat(timespec="seconds"), "dernier": None}
    modifier(lambda L: L.append(x)); return x
def retirer(i): modifier(lambda L: L.__setitem__(slice(None), [x for x in L if x["id"] != i]))
def remettre(x): modifier(lambda L: L.__setitem__(slice(None), [y for y in L if y["id"] != x["id"]] + [x]))
def activer(i, on): changer(i, on=on, vu=datetime.datetime.now().isoformat(timespec="seconds"))

def nommee(quoi):
    """La tâche dont parle « le résumé du matin » : tous les mots doivent s'y retrouver."""
    M = [m for m in F.mots(quoi) if not re.match(r"programm|planifi|recurr|automati|tache|toute?s?$|rappel|previen", m)]; L = lire()
    if not M: return L[0] if len(L) == 1 else None
    def vus(x): return F.mots(x["texte"] + " " + dire(x["regle"])) + (["matin"] if "05" <= x["regle"].get("heure", "")[:2] < "12" else ["soir"] if x["regle"].get("heure", "") >= "17" else [])
    B = [x for x in L if all(any(F._proche(m, v) for v in vus(x)) for m in M)]; return B[0] if B else None

# --- lancement
SUR_LE_MOMENT = {"alimentation", "reglage_systeme"}
def _tolerance(x):
    """Retard accepté quand le PC était éteint ou en veille : éteindre ou changer le son une heure après n'a plus de sens."""
    if x["regle"]["type"] == "toutes": return datetime.timedelta(minutes=x["regle"]["minutes"])
    return datetime.timedelta(minutes=10) if SUR_LE_MOMENT & set(x["droits"]) or re.match(r"(?:ouvre|lance|demarre)", plat(x["texte"])) else datetime.timedelta(hours=12)

def _demarrage():
    try: return open("/proc/sys/kernel/random/boot_id").read().strip()
    except OSError: return ""

def _coupee(x):
    """Commencée puis jamais finie : le PC s'est arrêté au milieu. Reprise une seule fois, et jamais ce qui éteint le PC."""
    e = x.get("encours")
    return bool(e) and e["pc"] != _demarrage() and not e.get("reprise") and time.time() - e["t"] < 12 * 3600 and not SUR_LE_MOMENT & set(x["droits"])

def a_lancer(n=None):
    """Les tâches dont l'heure est venue ; chacune n'est rendue qu'une fois par passage. Appelé chaque minute par la barre."""
    from .accords import arrete
    if arrete(): return []
    n = n or datetime.datetime.now(); R = []
    def f(L):
        for x in L:
            if _coupee(x): x["encours"]["reprise"] = True; R.append(x["id"]); continue
            q = passage(x["regle"], n) if x["on"] else None
            if not q or q <= datetime.datetime.fromisoformat(x["vu"]): continue
            x["vu"] = n.isoformat(timespec="seconds"); bon = n - q <= _tolerance(x)
            if x["regle"]["type"] == "une": x["on"] = False
            if bon: R.append(x["id"])
            else: x["dernier"] = {"t": time.time(), "etat": "manque", "texte": "Le PC était éteint ou en veille à l'heure prévue."}
    if any(_coupee(x) or x["on"] and (q := passage(x["regle"], n)) and q > datetime.datetime.fromisoformat(x["vu"]) for x in lire()): modifier(f)
    return R

class Ecran:
    """Personne devant l'écran : on garde la réponse, et ce qui demanderait un accord attend."""
    def __init__(self): self.dits, self.attend = [], []
    def flux(self, t): pass
    def outil(self, t): pass
    def etat(self, t): pass
    def resultat(self, n, r): pass
    def reponse(self, t): self.dits.append(t)
    def autoriser(self, t): self.attend.append(t.split("\n")[0]); return False

def dialogue(x, ecran, permis=(), **k):
    """Une conversation où seuls passent les outils permis par la tâche, et les actions précises de « permis » (accordées dans la notification)."""
    from . import cerveau as C
    class Seul(C.Dialogue):
        voulues = []
        def a_confirmer(self, o, args):
            if o[0] in ("programmer", "arreter_programme", "annuler_action"): return True        # une tâche n'en programme pas d'autres
            if not super().a_confirmer(o, args) or (o[0] in x["droits"] and not C.reserve(args)) or [o[0], args] in list(permis): return False
            self.voulues = self.voulues + [[o[0], args]]; return True
    d = Seul(ecran, **k); d.origine = "prog-%s-" % x["id"]; return d

RAPPEL = re.compile(r"(?:rappelle|previens|avertis|alerte)[a-z]*[- ]moi (?:de |d'|que |qu'|pour )?|fais[- ]moi penser (?:a |au |aux )?|n'oublie pas (?:de |d')?")
RATE = re.compile(r"Ça n'a pas marché|Erreur|Échec|Je n'ai pas pu|Je suis en lecture seule|Ce dossier m'est interdit|Je n'ai pas trouvé de réponse")
def executer(i, permis=(), **k):
    """Joue la tâche maintenant, garde le résultat dans l'historique et prévient. Rend (état, texte)."""
    from . import gustave as G
    x = trouver_id(i)
    if not x: return "absente", "", []
    changer(i, encours={"t": time.time(), "pc": _demarrage(), "pid": os.getpid(), "reprise": bool((x.get("encours") or {}).get("reprise"))})
    m = RAPPEL.match(plat(x["texte"])); e = Ecran(); voulues = []
    if m and m.end() < len(x["texte"]): t = x["texte"][m.end():]; etat, texte = "fait", t[:1].upper() + t[1:]
    else:
        with open(os.path.join(G.DOSSIER, ".programme"), "w") as v:
            fcntl.flock(v, fcntl.LOCK_EX)                            # une à la fois : le modèle n'a pas la place pour deux
            d = dialogue(x, e, permis, **k)
            try: d.demander(x["texte"])
            except Exception as ex: e.reponse("Je n'ai pas pu joindre le modèle : %s" % ex)
        voulues = d.voulues; question = any(getattr(g, "attente", None) for g in d.guides)
        texte = "\n".join(e.dits[-1:]).strip() or "Terminé."; etat = "accord" if e.attend else "question" if question else "rate" if RATE.match(texte) else "fait"
        if e.attend: texte = "J'ai besoin de ton accord : %s" % F.liste(e.attend[:3])
    changer(i, dernier={"t": time.time(), "etat": etat, "texte": texte[:2000]}, encours=None); garder(x, texte); return etat, texte, voulues

def garder(x, texte):
    """Une seule conversation par tâche dans l'historique, avec ses dix derniers passages."""
    from . import cerveau as C, config
    f = os.path.join(C.HISTO, "prog-%s.json" % x["id"]); os.makedirs(C.HISTO, exist_ok=True)
    try: M = json.load(open(f, encoding="utf-8"))["messages"]
    except (OSError, ValueError, KeyError): M = []
    M += [{"role": "user", "content": "%s\n%s" % (C.date_du_jour().capitalize(), x["texte"])}, {"role": "assistant", "content": texte}]
    config.ecrire_json(f, {"titre": "Programmé : " + x["texte"][:50], "messages": M[-20:]}, 0o600, ensure_ascii=False)

def accord(x, texte, voulues, cmd):
    """Attend le « oui » d'où qu'il vienne : la notification de ce PC ou un appareil associé (GD5). Rend « oui », « voir » ou « »."""
    from . import accords as A, gustave as G, pousser
    from .outils_gustave import resume
    n = A.deposer(x["texte"] + "\n" + "\n".join(resume(*v) for v in voulues), "Tâche programmée"); vu = []; from . import page_locale; page = page_locale.port_ouvert()        # la carte attend aussi en haut de la fenêtre de GUSTAVE
    try: p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    except OSError: p = None
    pousser.envoyer("GUSTAVE attend ton accord", x["texte"][:120], "/#accords")
    def locale():
        if p and p.poll() is not None and not vu:
            a = p.stdout.read().strip(); vu.append(a)
            if a == "oui": A.repondre(n, True)
        if (vu or not p) and not vu[:1] == ["oui"] and not G.reglage().get("distance") and not page: return True        # plus personne à attendre
        return vu[:1] == ["voir"]                                   # sans bureau ouvert ou notification fermée : l'accord attend toujours sur le téléphone
    r = A.attendre(n, locale)
    if p and p.poll() is None: p.terminate()
    return "voir" if vu[:1] == ["voir"] else "oui" if r else ""

def main(i):
    """xiii-gustave tache ID : joue, puis montre le résultat et attend un éventuel clic."""
    from . import cerveau as C, emprunt, gustave as G
    permis = []
    for _ in range(150):                                             # à l'ouverture de session, le modèle met un moment à se charger
        if C.moteur()[1] != "gustave" or emprunt.capable() or G.lire_etat().get("erreur"): break
        time.sleep(2)
    for _ in range(2):
        etat, texte, voulues = executer(i, permis); x = trouver_id(i)
        if not x: return
        corps = texte.replace("**", ""); corps = corps[:400] + ("…" if len(corps) > 400 else "")
        cmd = ["notify-send", "-a", "GUSTAVE", "-i", "xiii-gustave", "-u", "critical" if etat == "accord" else "normal", "--wait"] + (["-A", "oui=Autoriser"] if etat == "accord" and voulues else []) + ["-A", "voir=Ouvrir", x["texte"][:70], corps]
        if etat == "accord" and voulues: a = accord(x, texte, voulues, cmd)
        else:
            try: a = subprocess.run(cmd, capture_output=True, text=True, timeout=300 if x["regle"]["type"] == "toutes" else 4 * 3600).stdout.strip()
            except (OSError, subprocess.SubprocessError): return
        if a == "voir": subprocess.Popen(["xiii-gustave", "fenetre", "--conversation", "prog-" + i], start_new_session=True); return
        if a != "oui": return
        permis = voulues
