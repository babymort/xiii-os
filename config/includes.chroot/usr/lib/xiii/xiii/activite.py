# OS XIII — Mon activité : ce qui rentre, ce qui reste dû, pour qui vous travaillez, et ce qui attend une réponse de votre part.
# Tout vient de ce PC : factures (FACTURO), Boîte de réception, agenda, tâches du projet. Rien n'est envoyé. Page du mode Production et de Studio XIII.
# Application développée par Matthieu Lamotte.
import sys, datetime
from . import facturo as F
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def _mois(j, n):
    """(année, mois) n mois après j"""
    k = j.year * 12 + j.month - 1 + n; return k // 12, k % 12 + 1


def chiffres(L, j=None):
    """L : les factures de FACTURO. Encaissements par mois sur un an (TTC, à la date du règlement), reste dû, et part de chaque client (HT facturé sur un an)."""
    j = j or datetime.date.today(); M = [_mois(j, i - 11) for i in range(12)]; cle = lambda d: (int(d[:4]), int(d[5:7]))
    R = [(p["date"], F.r2(p.get("montant"))) for f in L if f.get("numero") for p in f.get("reglements", []) if p.get("date")]
    recu = [F.r2(sum(m for d, m in R if cle(d) == x)) for x in M]; E = [f for f in L if f.get("numero") and f["type"] != "avoir"]
    meme_jour = j.replace(year=j.year - 1, day=min(j.day, 28)).isoformat() if j.month == 2 else j.replace(year=j.year - 1).isoformat()
    C = {}; debut = "%d-%02d-01" % M[0]
    for f in L:
        if f.get("numero") and f["date"] >= debut: n = (f["client"].get("nom") or "").strip() or "Sans nom"; C[n] = F.r2(C.get(n, 0) + F.totaux(f)["ht"] * (-1 if f["type"] == "avoir" else 1))
    tot = sum(x for x in C.values() if x > 0)
    return {"mois": list(zip(M, recu)), "annee": F.r2(sum(m for d, m in R if d[:4] == str(j.year) and d <= j.isoformat())),
            "avant": F.r2(sum(m for d, m in R if d[:4] == str(j.year - 1) and d <= meme_jour)), "du": F.r2(sum(max(F.totaux(f)["du"], 0) for f in E)),
            "retard": F.r2(sum(F.totaux(f)["du"] for f in E if F.retard(f))), "brouillons": F.r2(sum(F.totaux(f)["ttc"] for f in L if not f.get("numero") and f["type"] != "avoir")),
            "clients": [(n, x, x / tot) for n, x in sorted(C.items(), key=lambda c: -c[1]) if x > 0][:5] if tot else []}


def factures_en_attente(L):
    """Factures échues, la plus ancienne d'abord, puis brouillons jamais envoyés : [(icône, titre, détail, bouton, page ou commande)]"""
    R = [("receipt", "%s doit %s" % (f["client"].get("nom") or "Un client", F.euros(F.totaux(f)["du"])), "%s, %d jour%s de retard%s" % (f["numero"], F.retard(f), "s" if F.retard(f) > 1 else "", ", relancée %d fois" % len(f["relances"]) if f.get("relances") else ""), "Relancer", "factures")
         for f in sorted([f for f in L if F.retard(f)], key=F.retard, reverse=True)]
    return R + [("pencil", "Facture à envoyer : %s" % (f["client"].get("nom") or f.get("projet") or "sans client"), "Brouillon de %s, du %s" % (F.euros(F.totaux(f)["ttc"]), F.fr(f["date"])), "Terminer", ["xiii-facturo", "--editer", f["id"]])
                for f in L if not f.get("numero") and F.totaux(f)["ttc"] > 0]


def attend(L, taches=()):
    """Tout ce qui demande un geste, factures d'abord. Une source en panne n'empêche pas les autres."""
    R = factures_en_attente(L); j = datetime.date.today()
    try:
        from . import aide, boite
        for c in aide.sans_reponse(boite.charger()): R.append(("mail", "%s attend votre réponse" % c["contact"], "%s, depuis %d jours" % (c.get("sujet") or "Message", (datetime.datetime.now() - datetime.datetime.fromisoformat(c["messages"][-1]["quand"][:19])).days), "Répondre", ["xiii-boite"]))
    except Exception as e: print("activité, boîte :", e, file=sys.stderr)
    for t in taches:
        if t.get("statut") != "fait" and (t.get("echeance") or "9999") < j.isoformat(): R.append(("list-checks", t.get("titre") or "Tâche", "Prévue le %s" % F.fr(t["echeance"]), "Ouvrir", "taches"))
    return R


def tournages(jours=14):
    try:
        from . import agenda as A
        d = datetime.datetime.now(A.ICI).replace(hour=0, minute=0, second=0, microsecond=0)
        return [e for e in A.evenements(d, d + datetime.timedelta(days=jours)) if e.get("source") in ("Plan de travail", "Projet XIII")]
    except Exception as e: print("activité, agenda :", e, file=sys.stderr); return []


def page(v, ouvrir, taches=()):
    from .ui import Gtk, boite, bouton, etat_vide, ico, label
    from . import systeme as S
    from .studio import date_courte, lire_date, titre_bloc
    L = F.charger()["factures"]; c = chiffres(L); A = attend(L, taches); T = tournages(); va = lambda x: ouvrir(x) if isinstance(x, str) else S.detacher(x)
    if not L and not A and not T:
        v.append(etat_vide("chart-column", "Rien à montrer pour l'instant", "Vos encaissements et vos clients apparaissent ici dès la première facture.", ("Faire une facture", "plus", lambda: S.detacher(["xiii-facturo", "--nouvelle"])))); return
    an = datetime.date.today().year; r = boite(False, 12, homogeneous=True)
    for nom, x, sous in (("Encaissé en %d" % an, c["annee"], "%s à la même date en %d" % (F.euros(c["avant"]), an - 1)), ("Reste à encaisser", c["du"], "dont %s en retard" % F.euros(c["retard"]) if c["retard"] else "Aucun retard"), ("Brouillons", c["brouillons"], "Factures pas encore envoyées" if c["brouillons"] else "Tout est envoyé")):
        b = boite(True, 2, "studio-bloc"); b.append(label(nom, "petit", "attenue")); b.append(label(F.euros(x), "grand-titre")); b.append(label(sous, "petit", "attenue", wrap=True)); r.append(b)
    v.append(r); g = boite(False, 14); g1 = boite(True, 14, hexpand=True); g2 = boite(True, 14); g2.set_size_request(270, -1); g.append(g1); g.append(g2)
    b = boite(True, 4, "studio-bloc"); b.append(titre_bloc("inbox", "Ce qui vous attend"))
    if not A: b.append(label("Rien. Factures, messages et tâches sont à jour.", "attenue", "petit"))
    for ic, t, d, bt, x in A[:8]:
        h = boite(False, 12, margin_top=6, margin_bottom=6); h.append(ico(ic, 18)); k = boite(True, 0, hexpand=True); k.append(label(t, "gras", ellipsize=True)); k.append(label(d, "petit", "attenue", ellipsize=True)); h.append(k)
        h.append(bouton(bt, None, "fantome", rappel=lambda x=x: va(x))); b.append(h)
    if len(A) > 8: b.append(label("Et %d autre%s." % (len(A) - 8, "s" if len(A) > 9 else ""), "petit", "attenue"))
    g1.append(b); haut = max(m for _x, m in c["mois"])
    if haut:
        b = boite(True, 8, "studio-bloc"); b.append(titre_bloc("chart-column", "Encaissements des douze derniers mois", label("Maximum %s" % F.euros(haut), "petit", "attenue")))
        h = boite(False, 4, homogeneous=True)
        for i, ((a, m), x) in enumerate(c["mois"]):
            k = boite(True, 4, tooltip_text="%s %d : %s" % (MOIS[m - 1], a, F.euros(x))); z = boite(True, 0, vexpand=False); z.set_size_request(-1, 120); z.append(boite(True, 0, vexpand=True))
            q = boite(True, 0, "act-barre", *(["act-ici"] if i == 11 else [])); q.set_size_request(-1, max(2, round(120 * x / haut))); z.append(q); k.append(z); k.append(label(MOIS[m - 1], "petit", *([] if i == 11 else ["attenue"]), xalign=.5)); h.append(k)
        b.append(h); g1.append(b)
    b = boite(True, 6, "studio-bloc"); b.append(titre_bloc("clapperboard", "Tournages à venir"))
    if not T: b.append(label("Aucun dans les deux semaines qui viennent.", "attenue", "petit", wrap=True))
    for e in T[:5]: b.append(label("%s : %s" % (date_courte(lire_date(e["debut"][:10])), e["titre"]), "petit", wrap=True))
    g2.append(b)
    if c["clients"]:
        b = boite(True, 8, "studio-bloc"); b.append(titre_bloc("users", "Vos clients sur un an"))
        for n, x, p in c["clients"]:
            h = boite(False, 8); h.append(label(n, hexpand=True, ellipsize=True)); h.append(label("%s · %d %%" % (F.euros(x), round(100 * p)), "petit", "attenue")); q = Gtk.ProgressBar(fraction=p); q.add_css_class("studio-progres"); b.append(h); b.append(q)
        if c["clients"][0][2] > .5 and len(c["clients"]) > 1: b.append(label("%s pèse plus de la moitié de ce que vous facturez." % c["clients"][0][0], "petit", "attenue", wrap=True))
        g2.append(b)
    v.append(g)
