# OS XIII — cherche les noms employés mais définis nulle part (NameError à la première utilisation). « from .ui import * » les cache
# aux outils habituels : on charge donc chaque module et on compare avec ce qu'il connaît vraiment.
# Application développée par Matthieu Lamotte.
import sys, os, ast, dis, glob, types, builtins, importlib
sys.path.insert(0, "/usr/lib/xiii"); sys.argv = ["zz"]
def codes(c):
    yield c
    for k in c.co_consts:
        if isinstance(k, types.CodeType): yield from codes(k)
def manquants(code, connus):
    lus, ecrits = {}, set()
    for c in codes(code):
        for i in dis.get_instructions(c):
            if i.opname == "LOAD_GLOBAL" or (i.opname == "LOAD_NAME" and c is code): lus.setdefault(i.argval, c.co_name)
            elif i.opname in ("STORE_GLOBAL", "STORE_NAME", "IMPORT_NAME"): ecrits.add(i.argval)
    return {n: f for n, f in lus.items() if n not in connus and n not in ecrits and not hasattr(builtins, n) and not n.startswith("__")}
def erreurs_perdues(src):
    """« except E as e: idle_add(lambda: … e …) » : e n'existe plus quand la fonction s'exécute, et le message d'erreur se perd."""
    for h in ast.walk(ast.parse(src)):
        if isinstance(h, ast.ExceptHandler) and h.name:
            for l in ast.walk(h):
                if isinstance(l, ast.Lambda) and h.name not in [a.arg for a in l.args.args] and any(isinstance(x, ast.Name) and x.id == h.name for x in ast.walk(l.body)): yield l.lineno
import xiii.ui as ui
n = faux = 0; ignores = []
for f in sorted(glob.glob("/usr/lib/xiii/xiii/*.py")) + sorted(glob.glob("/usr/local/bin/xiii-*")):
    try: src = open(f).read()
    except (OSError, UnicodeDecodeError): continue
    if not f.endswith(".py") and "python" not in src.split("\n")[0]: continue
    code = compile(src, f, "exec"); m = os.path.basename(f)[:-3]; connus = set()
    if "import *" in src:
        if f.endswith(".py"):
            try: connus = set(vars(importlib.import_module("xiii." + m)))
            except BaseException as e: ignores.append("%s (%s)" % (m, type(e).__name__)); continue
        else: connus = set(vars(ui))
    n += 1
    for l in erreurs_perdues(src): faux += 1; print("ÉCHEC     message d'erreur perdu : %s, ligne %d" % (os.path.basename(f), l))
    for nom, ou in manquants(code, connus).items(): faux += 1; print("ÉCHEC     nom inconnu : « %s » dans %s, %s()" % (nom, os.path.basename(f), ou))
print("%s noms : %d programmes relus, %d nom%s inconnu%s%s" % ("OK       " if not faux else "ÉCHEC    ", n, faux, "s"[:faux > 1], "s"[:faux > 1], " ; non chargés ici : " + ", ".join(ignores) if ignores else ""))
