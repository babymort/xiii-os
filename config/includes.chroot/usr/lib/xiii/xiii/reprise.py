# OS XIII — un travail coupé par un redémarrage, une mise à jour ou une panne de courant se reprend là où il en était (T8).
# Pendant qu'une conversation travaille, une fiche garde la question, ce qui a été fait et l'état des fichiers au départ. Il en reste une au démarrage : le travail a été coupé.
#   noter(f, question, etat) / trace(f, ligne) / fini(f)     autour d'une réponse (distance.py)        veiller()     au démarrage de GUSTAVE
# Par défaut GUSTAVE le dit et propose de reprendre ; « Reprendre tout seul » le fait sans demander, une seule fois par travail. Application développée par Matthieu Lamotte.
import json, os, re, threading, time
from . import changements as X, config, gustave as G
VIEUX = 7 * 86400
_verrou = threading.Lock(); _T = {}
def _rep(*x): return os.path.join(G.DOSSIER, "en-cours", *x)
def _f(i): return _rep(i + ".json")
def seul(): return G.reglage().get("reprise") == "auto"

class Pas(ValueError):
    """Impossible, avec la raison."""

def noter(f, texte, etat=None):
    if getattr(f.d, "prive", False): return
    try:
        os.makedirs(_rep(), mode=0o700, exist_ok=True); d = {"fil": f.id, "texte": texte, "t": time.time(), "pid": os.getpid(), "titre": f.titre or next((m["content"] for m in f.d.messages if m["role"] == "user"), texte)[:60].split("\n")[0], "dossier": f.d.dossier, "fait": [], "etat": list(etat) if etat else None, "essais": getattr(f, "essais_reprise", 0)}
        with _verrou: _T[f.id] = d; config.ecrire_json(_f(f.id), d, 0o600, ensure_ascii=False)
    except Exception as e: print("reprise :", e)
def trace(f, ligne):
    d = _T.get(f.id)
    if not d: return
    with _verrou:
        d["fait"] = (d["fait"] + [str(ligne)[:200]])[-40:]
        try: config.ecrire_json(_f(f.id), d, 0o600, ensure_ascii=False)
        except OSError: pass
def fini(f):
    with _verrou:
        _T.pop(f.id, None)
        try: os.remove(_f(f.id))
        except OSError: pass

def _vit(p):
    """Un autre GUSTAVE de ce PC est-il en train d'y travailler ? (la fenêtre et le service sont deux programmes)"""
    return bool(p) and p != os.getpid() and _existe(p)
def _existe(p):
    import sys
    if sys.platform == "win32":
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, p)
        if not h: return False
        c = ctypes.c_ulong(); ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(c)); ctypes.windll.kernel32.CloseHandle(h); return c.value == 259
    try: os.kill(p, 0); return True
    except ProcessLookupError: return False
    except PermissionError: return True

def _ranger(d):
    """La question coupée rejoint sa conversation, avec ce qui était déjà fait et de quoi la reprendre."""
    from . import distance as D
    f = D.fil(d["fil"], True)
    if not f or f.occupe: return None
    if d.get("dossier") and not f.d.dossier and os.path.isdir(d["dossier"]): f.d.dossier = d["dossier"]
    if not f.titre: f.titre = d.get("titre") or ""
    b = len(f.d.messages); f.d.messages += [{"role": "user", "content": d["texte"]}, {"role": "assistant", "content": "GUSTAVE s'est arrêté avant la fin de ce travail.", "coupe": {"fait": d["fait"][-12:], "essais": d.get("essais", 0)}}]
    f.d.claude = None if not f.d.claude else dict(f.d.claude, vu=min(f.d.claude.get("vu", 0), b)); e = d.get("etat"); X.apres(f, tuple(e) if e else None, b); f.E.clear(); f.garder(); return f

def recenser():
    """Au démarrage : les travaux restés en plan. Rend leurs conversations."""
    R = []
    for x in sorted(os.listdir(_rep())) if os.path.isdir(_rep()) else []:
        if not re.fullmatch(r"[\w-]{1,60}\.json", x): continue
        try: d = json.load(open(_rep(x), encoding="utf-8")); assert isinstance(d["texte"], str) and d["fil"] == x[:-5]
        except (OSError, ValueError, KeyError, AssertionError, TypeError): os.remove(_rep(x)); continue
        if _vit(d.get("pid")): continue
        os.remove(_rep(x))
        if time.time() - d["t"] > VIEUX: continue
        try: f = _ranger(d)
        except Exception as e: print("reprise :", e); continue
        if f: R.append((f, d))
    return R

def _coupe(f):
    m = f.d.messages[-1] if f.d.messages else {}
    if not m.get("coupe") or len(f.d.messages) < 3: raise Pas("Ce travail a déjà repris, ou la conversation a continué")
    return m
def reprendre(f):
    """Repose la question, en disant ce qui est déjà fait. Les fichiers ne sont pas remis en arrière : le travail continue."""
    if f.occupe: raise Pas("Cette conversation travaille déjà")
    m = _coupe(f); q = f.d.messages[-2]["content"]; c = (m.get("changements") or {}).get("id"); F = [x["f"] for x in X.voir(f.id, c)["L"]] if c else []; f.d.messages[-2:] = []
    L = ["Tu avais commencé ce travail, puis le PC s'est arrêté. Continue où tu en étais : vérifie ce qui est déjà fait, ne le refais pas, et termine."] + (["Ce que tu avais fait :\n" + "\n".join("- " + x for x in m["coupe"]["fait"])] if m["coupe"]["fait"] else []) + (["Fichiers déjà changés : " + ", ".join(F[:30])] if F else [])
    f.essais_reprise = m["coupe"].get("essais", 0) + 1; f.contexte = "\n".join(L); f.demander(q)
def laisser(f): _coupe(f).pop("coupe"); f.garder()

def veiller():
    def faire():
        from . import avis
        for f, d in recenser():
            if seul() and not d.get("essais"):
                for _ in range(120):                                 # le modèle met un moment à se lancer
                    if G.pret(): break
                    time.sleep(2)
                try: reprendre(f); avis.dire("Je reprends un travail coupé", d["titre"], "info", cle="reprise-" + f.id); continue
                except Exception as e: print("reprise :", e)
            avis.dire("Un travail a été coupé", "« %s » attend dans sa conversation. Tu peux le reprendre où il en était." % d["titre"], "info", cle="reprise-" + f.id)
    threading.Thread(target=faire, daemon=True).start()

def panneau(): return {}
def ordonner(c):
    from . import distance as D
    f = D.fil(str(c.get("fil"))) if re.fullmatch(r"[\w-]{1,60}", str(c.get("fil") or "")) else None
    if not f: raise Pas("Cette conversation n'existe plus")
    if c.get("faire") == "reprendre": reprendre(f); return {}
    if c.get("faire") == "laisser": laisser(f); return {}
    raise Pas("Demande inconnue")
