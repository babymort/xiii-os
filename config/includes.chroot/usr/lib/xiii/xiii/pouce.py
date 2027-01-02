# OS XIII — « Pas bon » (CL4) : une réponse ratée se range dans la classe, sur ce PC, avec ce qui la précède et ce qui n'allait pas.
#   noter(c)      {id: la conversation, texte: la réponse, raison}        oublier(i)        pour_claude(ids)  le texte à donner à Claude, noms et coordonnées retirés
# Rien ne part d'ici : la personne relit, choisit, puis copie. Une conversation sans trace n'y entre jamais. Application développée par Matthieu Lamotte.
import json, os, re, secrets, threading, time
from . import config, gustave as G
MAXI = 200; _verrou = threading.RLock()
RAISONS = {"faux": "C'est faux", "cote": "À côté de la question", "vague": "Trop vague", "redit": "Il se répète", "long": "Trop long", "ton": "Mauvais ton"}
def _f(): return os.path.join(G.DOSSIER, "classe.json")
def lire():
    try: L = json.load(open(_f(), encoding="utf-8")); return [x for x in L if isinstance(x, dict) and x.get("id")]
    except (OSError, ValueError): return []
def _ecrire(L): os.makedirs(G.DOSSIER, exist_ok=True); config.ecrire_json(_f(), L[-MAXI:], 0o600, ensure_ascii=False)
def noter(c):
    from . import distance as D
    r, cid, t = c.get("raison"), str(c.get("id") or ""), str(c.get("texte") or "").strip()[:6000]
    if r not in RAISONS: raise ValueError("Dis ce qui n'allait pas")
    f = D.fil(cid) if D.CID.fullmatch(cid) else None
    if not f or not t: raise ValueError("Cette conversation n'existe plus")
    if f.d.prive: raise ValueError("Une conversation sans trace ne se garde pas")
    M = [(m["role"], m["content"]) for m in f.d.messages if m["role"] in ("user", "assistant") and isinstance(m.get("content"), str) and m["content"].strip()]
    fin = next((i for i in range(len(M) - 1, -1, -1) if M[i][0] == "assistant" and (M[i][1].strip()[:80] == t[:80])), len(M)); avant = M[max(0, fin - 7):fin]
    if not any(q == "user" for q, _t in avant): raise ValueError("Je ne retrouve pas ta question")
    e = G.lire_etat(); x = {"id": secrets.token_hex(4), "t": time.time(), "raison": r, "avant": [{"qui": "toi" if q == "user" else "gustave", "texte": y[:1500]} for q, y in avant], "reponse": t, "modele": str(c.get("par") or "") or e.get("nom") or ""}
    with _verrou: _ecrire([y for y in lire() if y["reponse"] != t] + [x])
    return panneau()
def oublier(i):
    with _verrou: _ecrire([x for x in lire() if x["id"] != i])

CACHE = ((r"[\w.+-]+@[\w-]+\.[\w.-]+", "[adresse mail]"), (r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,}(?: ?[A-Z0-9]{1,4})?\b", "[compte]"), (r"(?<!\d)(?:\+\d{1,3}[ .]?|0)\d(?:[ .-]?\d{2}){4}(?!\d)", "[téléphone]"), (r"\b(?:\d[ -]?){13,19}\b", "[numéro]"), (r"(?i)\b([a-z]:\\users\\|/home/|/Users/)[^\\/\s]+", r"\1moi"), (r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "[adresse réseau]"))
def cacher(t):
    from . import souvenirs as SV
    for a, b in CACHE: t = re.sub(a, b, t)
    for cle, b in (("Prénom", "[prénom]"), ("Ville", "[ville]")):
        v = re.sub(r"\s*\(.*", "", SV.moi(cle))
        if len(v) > 2: t = re.sub(r"(?<!\w)%s(?!\w)" % re.escape(v), b, t, flags=re.I)
    return t
def pour_claude(ids):
    L = [x for x in lire() if x["id"] in ids]
    if not L: raise ValueError("Coche au moins une réponse")
    return cacher("Réponses ratées de GUSTAVE, à comparer avec ce que tu aurais répondu.\n\n" + "\n\n".join("## %d. %s%s\n\n%s\n\nGUSTAVE, réponse ratée : %s" % (i + 1, RAISONS[x["raison"]], " (%s)" % x["modele"] if x["modele"] else "", "\n\n".join(("Moi : " if y["qui"] == "toi" else "GUSTAVE : ") + y["texte"] for y in x["avant"]), x["reponse"]) for i, x in enumerate(L)))
def panneau(): return {"L": sorted(lire(), key=lambda x: -x["t"]), "raisons": RAISONS}
def resume(): n = len(lire()); return "%d réponse%s ratée%s." % (n, "s" * (n > 1), "s" * (n > 1)) if n else "« Pas bon », sous une réponse, la range ici."
def ordonner(c):
    f = c.get("faire")
    if f == "noter": return noter(c)
    if f == "oublier": oublier(str(c.get("id"))); return panneau()
    if f == "copier": return {"texte": pour_claude([str(x) for x in c.get("ids") or []])}
    raise ValueError("Demande inconnue")
