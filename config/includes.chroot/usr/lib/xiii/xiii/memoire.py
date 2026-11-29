# OS XIII — mémoire vive utilisée par une application (Alt + Tab, panneau Performances) : lecture directe de /proc,
# sans dépendance. Une appli = les processus dont le nom ou la ligne de commande correspond à sa fenêtre, plus tous
# leurs enfants (navigateurs, Electron…). Valeur : RSS cumulée, comme le Gestionnaire des tâches de Windows.
# Application développée par Matthieu Lamotte.
import os

PAGE = os.sysconf("SC_PAGE_SIZE")


def processus():
    """{pid: (ppid, nom, ligne de commande, rss en octets)} pour tous les processus de l'utilisateur."""
    uid = os.getuid(); r = {}
    for d in os.listdir("/proc"):
        if not d.isdigit(): continue
        try:
            if os.stat("/proc/" + d).st_uid != uid: continue
            with open("/proc/%s/stat" % d, "rb") as f: st = f.read().decode(errors="replace")
            nom = st[st.index("(") + 1:st.rindex(")")]; ppid = int(st[st.rindex(")") + 2:].split()[1])
            with open("/proc/%s/statm" % d) as f: rss = int(f.read().split()[1]) * PAGE
            with open("/proc/%s/cmdline" % d, "rb") as f: cmd = f.read().replace(b"\0", b" ").decode(errors="replace").strip()
            r[int(d)] = (ppid, nom, cmd, rss)
        except (OSError, ValueError): pass
    return r


def _cles(app_id, exe=None):
    c = set()
    for x in (app_id or "", exe or ""):
        x = os.path.basename(x.split()[0]) if x.strip() else ""
        if not x: continue
        x = x.lower(); c.add(x); c.add(x.split(".")[-1])
        if x.startswith("fr.xiii."): c.add("xiii." + x[8:].replace("-", "_")); c.add("xiii-" + x[8:])
        if x.startswith("xiii-"): c.add("xiii." + x[5:].replace("-", "_"))
    return {k for k in c if len(k) > 2}


def par_appli(app_id, exe=None, P=None):
    """Mémoire (octets) de l'appli ; None si aucun processus reconnu."""
    P = processus() if P is None else P
    cles = _cles(app_id, exe)
    if not cles: return None
    racines = set()
    for pid, (ppid, nom, cmd, rss) in P.items():
        n = nom.lower(); c = cmd.lower(); a0 = os.path.basename(c.split()[0]) if c else ""
        if n in cles or a0 in cles or any(("from %s import" % k) in c or ("-m %s" % k) in c for k in cles if "." in k):
            racines.add(pid)
    if not racines: return None
    enfants = {}
    for pid, v in P.items(): enfants.setdefault(v[0], []).append(pid)
    vus, pile = set(), list(racines)
    while pile:
        p = pile.pop()
        if p in vus: continue
        vus.add(p); pile += enfants.get(p, [])
    return sum(P[p][3] for p in vus if p in P)


def texte(o):
    if o is None: return ""
    if o >= 1 << 30: return "%.1f Go" % (o / (1 << 30))
    return "%d Mo" % round(o / (1 << 20))
