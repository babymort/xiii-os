# OS XIII — FACTURO XIII : factures, acomptes et avoirs, dans Studio XIII (mode Production › Factures) et en application.
# Import d'un devis DEVISO XIII (fichier exporté « DEVISO_XIII_….json » ou lien .xiii.json) : client, référence, factures déjà
# préparées dans DEVISO (acompte, solde…) ou, à défaut, les lignes du devis à compléter. Numérotation continue sans trou
# (FAC-2026-001…) attribuée à l'émission, TVA par ligne ou franchise (art. 293 B du CGI), règlements, PDF A4 (Cairo).
# Le PDF est rangé dans le projet actif (03_Documents), avec un lien .xiii.json « invoice » lisible par la Suite XIII.
# Données : ~/XIII/.factures/factures.json (communes à tous les projets, pour garder une numérotation unique).
#   xiii-facturo [FICHIER_DEVISO.json]
# Application développée par Matthieu Lamotte.
import os, sys, json, time, uuid, datetime, subprocess

DOSSIER = os.path.expanduser("~/XIII/.factures")
FICHIER = os.path.join(DOSSIER, "factures.json")
EMETTEUR = {"nom": "", "adresse": "", "siret": "", "tva": "", "email": "", "iban": "", "prefixe": "FAC", "delai": 30, "franchise": False,
            "penalites": "Pénalités de retard : trois fois le taux d'intérêt légal. Indemnité forfaitaire de recouvrement : 40 €."}
TYPES = {"facture": "Facture", "acompte": "Facture d'acompte", "solde": "Facture de solde", "avoir": "Avoir"}


def r2(x):
    try: return round(float(x or 0) + 1e-9, 2)
    except (TypeError, ValueError): return 0.0


def aujourdhui(): return datetime.date.today().isoformat()
def plus_jours(iso, n): return (datetime.date.fromisoformat(iso) + datetime.timedelta(days=int(n))).isoformat()
def fr(iso):
    try: return datetime.date.fromisoformat(iso).strftime("%d/%m/%Y")
    except Exception: return iso or ""
def euros(x): return ("{:,.2f} €".format(r2(x))).replace(",", " ").replace(".", ",")


def charger():
    try: d = json.load(open(FICHIER))
    except Exception: d = {}
    d.setdefault("factures", []); d.setdefault("compteur", {}); d["emetteur"] = dict(EMETTEUR, **d.get("emetteur", {})); return d


def sauver(d):
    os.makedirs(DOSSIER, exist_ok=True); t = FICHIER + ".tmp"
    with open(t, "w") as o: json.dump(d, o, ensure_ascii=False, indent=1)
    os.replace(t, FICHIER)


def totaux(f):
    ht = 0.0; par = {}
    for l in f.get("lignes", []):
        h = r2(r2(l.get("qte")) * r2(l.get("pu"))); ht += h; par[r2(l.get("tva"))] = r2(par.get(r2(l.get("tva")), 0) + h)
    tva = r2(sum(b * t / 100 for t, b in par.items())); ht = r2(ht); ttc = r2(ht + tva)
    paye = r2(sum(r2(p.get("montant")) for p in f.get("reglements", [])))
    return {"ht": ht, "tva": tva, "ttc": ttc, "paye": paye, "du": r2(ttc - paye), "par_taux": par}


def statut(f):
    if not f.get("numero"): return "Brouillon"
    if f.get("type") == "avoir": return "Avoir émis"
    t = totaux(f)
    if t["du"] <= 0.009: return "Payée"
    if f.get("echeance") and f["echeance"] < aujourdhui(): return "En retard"
    return "Payée en partie" if t["paye"] > 0 else "Émise"


def nouvelle(d, typ="facture", client=None, lignes=None, projet="", ref="", note=""):
    e = d["emetteur"]; j = aujourdhui()
    f = {"id": uuid.uuid4().hex[:10], "type": typ, "numero": "", "date": j, "echeance": plus_jours(j, e.get("delai") or 30), "projet": projet,
         "ref_devis": ref, "client": dict({"nom": "", "adresse": "", "siret": "", "tva": "", "email": ""}, **(client or {})),
         "lignes": lignes or [{"libelle": "Prestation audiovisuelle", "qte": 1, "pu": 0, "tva": 0 if e.get("franchise") else 20}],
         "reglements": [], "note": note}
    if e.get("franchise"):
        for l in f["lignes"]: l["tva"] = 0
    d["factures"].insert(0, f); return f


def emettre(d, f):
    """Attribue le numéro suivant (sans trou, par année et par préfixe). Une facture émise ne change plus de numéro."""
    if f.get("numero"): return f["numero"]
    an = f["date"][:4]; cle = "%s-%s" % (d["emetteur"].get("prefixe") or "FAC", an)
    n = d["compteur"].get(cle, 0) + 1; d["compteur"][cle] = n; f["numero"] = "%s-%03d" % (cle, n); return f["numero"]


# ---------------------------------------------------------------- import DEVISO XIII
def lire_deviso(chemin):
    o = json.load(open(chemin))
    if isinstance(o, dict) and o.get("format") == "xiii-link": o = o.get("data") or o.get("payload") or o
    if not isinstance(o, dict) or not ("versions" in o or "factu" in o): raise ValueError("ce fichier n'est pas un devis DEVISO XIII")
    return o


def depuis_deviso(d, P):
    """Crée les factures à partir d'un projet DEVISO exporté ; renvoie la liste des factures créées (brouillons)."""
    fa = P.get("factu") or {}; c = fa.get("client") or {}
    client = {"nom": c.get("name") or P.get("client") or "", "adresse": c.get("addr", ""), "siret": c.get("siret", ""), "tva": c.get("tva", ""), "email": c.get("email", "")}
    projet, ref = P.get("name", ""), P.get("ref", "")
    deja = {(x.get("ref_devis"), x.get("source")) for x in d["factures"]}
    faites = []
    for inv in fa.get("inv", []):
        if (ref, inv.get("id")) in deja: continue
        L = [{"libelle": l.get("label", ""), "qte": r2(l.get("qty") or 1), "pu": r2(l.get("pu")), "tva": r2(l.get("tva"))} for l in inv.get("lines", [])]
        f = nouvelle(d, inv.get("type") if inv.get("type") in TYPES else "facture", client, L, projet, ref, inv.get("note", ""))
        f["source"] = inv.get("id"); f["date"] = inv.get("date") or f["date"]; f["echeance"] = inv.get("due") or f["echeance"]
        f["reglements"] = [{"date": p.get("date", ""), "montant": r2(p.get("amt")), "mode": p.get("mode", "")} for p in inv.get("pay", [])]
        faites.append(f)
    if not fa.get("inv") and (ref, "devis") not in deja:
        vs = P.get("versions") or [{}]; v = next((x for x in vs if x.get("id") == P.get("cur")), vs[0]); tv = r2((P.get("set") or {}).get("tva", 20))
        L = []
        for cle in ("eq", "crew", "fees"):
            for e in v.get(cle, []) or []:
                if e.get("on") is False or e.get("opt"): continue
                pu = r2(e.get("price") if e.get("price") is not None else e.get("p") if e.get("p") is not None else e.get("rate") or e.get("amount"))
                q = r2(e.get("qty") or 1) * (r2(e.get("days")) or 1)
                L.append({"libelle": e.get("name") or e.get("label") or e.get("role") or "Ligne", "qte": r2(q), "pu": pu, "tva": tv})
        f = nouvelle(d, "facture", client, L or None, projet, ref, "D'après le devis %s — prix à vérifier (les tarifs de référence restent dans DEVISO)." % (ref or projet))
        f["source"] = "devis"; faites.append(f)
    return faites


# ---------------------------------------------------------------- relances et export comptable
def retard(f): return (datetime.date.today() - datetime.date.fromisoformat(f["echeance"])).days if statut(f) == "En retard" else 0


def relance(d, f):
    """(objet, texte) du prochain message : rappel, relance, puis mise en demeure, selon ce qui a déjà été envoyé."""
    n = min(len(f.get("relances", [])), 2); e = d["emetteur"]; t = totaux(f); num = f["numero"]; du = euros(t["du"]); dern = (f.get("relances") or [{}])[-1].get("date", "")
    objet = ("Facture %s : échéance dépassée", "Relance : facture %s", "Mise en demeure de payer : facture %s")[n] % num
    corps = ("La facture %s du %s, arrivée à échéance le %s, apparaît encore impayée de notre côté pour %s.\n\nElle vous a peut-être échappé. Pouvez-vous me dire quand le virement partira ? S'il est déjà fait, ne tenez pas compte de ce message.",
             "Sauf erreur de ma part, la facture %s du %s, échue le %s, reste due pour %s malgré mon message du {d}.\n\nMerci de la régler sous huit jours, ou de m'indiquer ce qui bloque.",
             "La facture %s du %s, échue le %s, reste impayée pour %s malgré mes messages, le dernier daté du {d}.\n\nPar la présente, je vous mets en demeure de régler cette somme sous huit jours à compter de la réception de ce courrier.")[n]
    corps = corps.replace("{d}", fr(dern)) % (num, fr(f["date"]), fr(f["echeance"]), du)
    if n == 2 and e.get("penalites"): corps += "\n\n" + e["penalites"]
    if e.get("iban"): corps += "\n\nIBAN : " + e["iban"]
    return objet, "Bonjour,\n\n%s\n\nCordialement,\n%s" % (corps, e.get("nom", ""))


def annees(d): return sorted({f["date"][:4] for f in d["factures"] if f.get("numero")} | {p["date"][:4] for f in d["factures"] if f.get("numero") for p in f.get("reglements", []) if p.get("date")}, reverse=True)


def fec(d, annee, dossier):
    """Ventes et encaissements de l'année au format FEC (18 colonnes de l'art. A47 A-1 du LPF, tabulations, virgule décimale).
    Les achats, la paie et la banque n'y sont pas : c'est un fichier à importer par le comptable, pas la comptabilité entière."""
    COL = "JournalCode JournalLib EcritureNum EcritureDate CompteNum CompteLib CompAuxNum CompAuxLib PieceRef PieceDate EcritureLib Debit Credit EcritureLet DateLet ValidDate Montantdevise Idevise".split()
    j = lambda iso: iso.replace("-", ""); m = lambda x: ("%.2f" % x).replace(".", ","); net = lambda s: " ".join(str(s or "").split()); E = []
    aux = lambda f: "C" + ("".join(c for c in net(f["client"].get("nom")).upper() if c.isalnum())[:12] or "DIVERS")
    for f in d["factures"]:
        if not f.get("numero"): continue
        t = totaux(f); cl = net(f["client"].get("nom")) or "Client divers"; s = -1 if f["type"] == "avoir" and t["ttc"] > 0 else 1
        if f["date"][:4] == str(annee):
            L = [("411000", "Clients", aux(f), cl, s * t["ttc"]), ("419100", "Clients, acomptes reçus", "", "", -s * t["ht"]) if f["type"] == "acompte" else ("706000", "Prestations de services", "", "", -s * t["ht"])] + [("445710", "TVA collectée", "", "", -s * t["tva"])] * bool(t["tva"])
            E.append((f["date"], "VT", "Ventes", f["numero"], "%s %s %s" % (TYPES[f["type"]], f["numero"], cl), f["date"], L))
        for p in f.get("reglements", []):
            if (p.get("date") or "")[:4] == str(annee) and r2(p.get("montant")):
                x = s * r2(p["montant"]); E.append((p["date"], "BQ", "Banque", f["numero"], "Règlement %s %s" % (f["numero"], cl), f["date"], [("512000", "Banque", "", "", x), ("411000", "Clients", aux(f), cl, -x)]))
    E.sort(key=lambda e: (e[0], e[3], e[1] != "VT")); n = {}; R = ["\t".join(COL)]
    for date, code, lib, piece, texte, dp, L in E:
        n[code] = n.get(code, 0) + 1
        for cpt, cl_, an, al, x in L: R.append("\t".join([code, lib, "%s%05d" % (code, n[code]), j(date), cpt, cl_, an, al, piece, j(dp), net(texte), m(max(x, 0)), m(max(-x, 0)), "", "", j(date), "", ""]))
    siren = "".join(c for c in d["emetteur"].get("siret", "") if c.isdigit())[:9] or "000000000"; os.makedirs(dossier, exist_ok=True)
    p = os.path.join(dossier, "%sFEC%s1231.txt" % (siren, annee)); open(p, "w", encoding="utf-8", newline="").write("\r\n".join(R) + "\r\n"); return p, len(E)


# ---------------------------------------------------------------- PDF
def pdf(d, f, chemin):
    import cairo
    W, H, M = 595.28, 841.89, 46; e = d["emetteur"]; t = totaux(f)
    s = cairo.PDFSurface(chemin, W, H); c = cairo.Context(s)
    def txt(x, y, s_, taille=10, gras=False, coul=(.12, .11, .10), droite=False):
        c.select_font_face("IBM Plex Sans", 0, 1 if gras else 0); c.set_font_size(taille); c.set_source_rgb(*coul)
        if droite: x -= c.text_extents(s_).x_advance
        c.move_to(x, y); c.show_text(s_)
    def bloc(x, y, lignes, taille=9.5):
        for i, l in enumerate(lignes): txt(x, y + i * (taille + 4), l, taille, i == 0)
    c.set_source_rgb(.94, .70, .47); c.rectangle(0, 0, W, 6); c.fill()
    bloc(M, M + 10, [e.get("nom") or "Émetteur"] + [l for l in (e.get("adresse") or "").splitlines()] +
         [x for x in ("SIRET " + e["siret"] if e.get("siret") else "", "TVA " + e["tva"] if e.get("tva") else "", e.get("email", "")) if x])
    txt(W - M, M + 14, TYPES.get(f["type"], "Facture").upper(), 18, True, droite=True)
    txt(W - M, M + 32, "N° " + (f.get("numero") or "BROUILLON"), 11, True, (.55, .35, .15), droite=True)
    txt(W - M, M + 48, "Date : " + fr(f["date"]), 9.5, droite=True)
    if f["type"] != "avoir": txt(W - M, M + 62, "Échéance : " + fr(f.get("echeance")), 9.5, droite=True)
    if f.get("ref_devis"): txt(W - M, M + 76, "Devis : " + f["ref_devis"], 9.5, droite=True)
    cl = f["client"]; y = 190
    c.set_source_rgb(.96, .94, .92); c.rectangle(W / 2, y - 16, W / 2 - M, 84); c.fill()
    bloc(W / 2 + 12, y, [cl.get("nom") or "Client"] + (cl.get("adresse") or "").splitlines()[:3] + [x for x in ("SIRET " + cl["siret"] if cl.get("siret") else "", "TVA " + cl["tva"] if cl.get("tva") else "") if x])
    if f.get("projet"): txt(M, y, "Projet : " + f["projet"], 10, True)
    y = 300; cols = [(M, "Désignation"), (W - M - 230, "Qté"), (W - M - 170, "PU HT"), (W - M - 95, "TVA"), (W - M, "Total HT")]
    c.set_source_rgb(.12, .11, .10); c.rectangle(M, y - 13, W - 2 * M, 19); c.fill()
    for i, (x, n) in enumerate(cols): txt(x + (6 if i == 0 else -6), y, n, 9, True, (1, 1, 1), droite=i > 0)
    y += 22
    for l in f["lignes"]:
        if y > H - 190: c.show_page(); y = M + 20
        lib = l.get("libelle", "")
        txt(M + 6, y, lib[:70] + ("…" if len(lib) > 70 else ""), 9.5)
        for x, v in ((cols[1][0], ("%g" % r2(l.get("qte"))).replace(".", ",")), (cols[2][0], euros(l.get("pu"))), (cols[3][0], ("%g %%" % r2(l.get("tva"))).replace(".", ",")),
                     (cols[4][0], euros(r2(l.get("qte")) * r2(l.get("pu"))))): txt(x - 6, y, v, 9.5, droite=True)
        c.set_source_rgb(.88, .86, .84); c.rectangle(M, y + 6, W - 2 * M, .6); c.fill(); y += 20
    y += 10; x0 = W - M - 200
    lignes = [("Total HT", euros(t["ht"]))] + [("TVA %g %%" % k, euros(b * k / 100)) for k, b in sorted(t["par_taux"].items()) if k] + [("Total TTC", euros(t["ttc"]))]
    if t["paye"]: lignes += [("Déjà réglé", "− " + euros(t["paye"])), ("Reste à payer", euros(t["du"]))]
    for i, (n, v) in enumerate(lignes):
        g = n in ("Total TTC", "Reste à payer"); txt(x0, y, n, 10, g); txt(W - M, y, v, 10, g, droite=True); y += 16
    y = max(y + 20, H - 150); notes = []
    if e.get("franchise"): notes.append("TVA non applicable, art. 293 B du CGI.")
    if f.get("note"): notes += f["note"].splitlines()
    if e.get("iban") and f["type"] != "avoir": notes.append("Règlement par virement : IBAN " + e["iban"])
    if f["type"] != "avoir": notes += [e.get("penalites", ""), "Pas d'escompte pour paiement anticipé."]
    for n in notes:
        if n: txt(M, y, n[:110], 8.5, coul=(.40, .38, .35)); y += 12
    txt(W / 2, H - 22, "Établi avec FACTURO XIII", 7.5, coul=(.6, .58, .55)); s.finish(); return chemin


def exporter(d, f):
    """PDF dans le projet actif (03_Documents) ou Documents, + lien .xiii.json pour la Suite XIII."""
    try:
        from . import config
        pa = config.charger().get("projet_actif") or ""
    except Exception: pa = ""
    dos = os.path.join(os.path.expanduser("~/XIII"), f.get("projet") or pa, "03_Documents") if (f.get("projet") or pa) and os.path.isdir(os.path.expanduser("~/XIII/" + (f.get("projet") or pa))) else os.path.expanduser("~/Documents")
    os.makedirs(dos, exist_ok=True); nom = "%s %s" % (TYPES[f["type"]], f.get("numero") or "brouillon")
    p = pdf(d, f, os.path.join(dos, nom + ".pdf"))
    lien = {"format": "xiii-link", "version": 1, "kind": "invoice", "app": "facturo", "from": "FACTURO XIII", "project": f.get("projet"), "ts": int(time.time() * 1000),
            "data": dict(f, totaux=totaux(f), emetteur=d["emetteur"].get("nom"))}
    json.dump(lien, open(os.path.join(dos, nom + ".xiii.json"), "w"), ensure_ascii=False, indent=1)
    return p


# ---------------------------------------------------------------- interface (page « Factures » de Studio XIII)
def page(v, rafraichir, fenetre=None):
    import gi; gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, Gio, GLib
    from .ui import boite, label, bouton, vider, etat_vide
    d = charger()
    h = boite(False, 8); h.append(label("Factures", "page-titre", hexpand=True))
    def importer(_b=None):
        dlg = Gtk.FileDialog(title="Devis DEVISO XIII exporté"); ff = Gtk.FileFilter(); ff.set_name("DEVISO XIII (.json)"); ff.add_pattern("*.json")
        st = Gio.ListStore.new(Gtk.FileFilter); st.append(ff); dlg.set_filters(st)
        def fin(dl, r):
            try: P = lire_deviso(dl.open_finish(r).get_path())
            except GLib.Error: return
            except Exception as e: etat.set_text(str(e)); return
            n = depuis_deviso(d, P); sauver(d); rafraichir(); etat.set_text("%d facture(s) préparée(s) depuis DEVISO" % len(n))
        dlg.open(fenetre, None, fin)
    if fenetre is not None: fenetre._importer = importer
    if fenetre is None:          # page du mode Production (bureau) : les fenêtres s'ouvrent dans l'appli FACTURO (pas au-dessus du fond d'écran)
        appli = lambda *a: subprocess.Popen(["xiii-facturo"] + list(a), start_new_session=True)
        h.append(bouton("Depuis un devis DEVISO", "file-down", "fantome", rappel=lambda: appli("--importer")))
        h.append(bouton("Nouvelle facture", "plus", "pilule", rappel=lambda: appli("--nouvelle")))
        h.append(bouton(None, "settings", "plat", tip="Vos coordonnées, numérotation, TVA", rappel=lambda: appli("--reglages"))); v.append(h)
    else:
        h.append(bouton("Depuis un devis DEVISO", "file-down", "fantome", rappel=importer))
        h.append(bouton("Nouvelle facture", "plus", "pilule", rappel=lambda: (editer(d, nouvelle(d), rafraichir, fenetre))))
        h.append(bouton(None, "settings", "plat", tip="Vos coordonnées, numérotation, TVA", rappel=lambda: reglages(d, rafraichir, fenetre))); v.append(h)
    etat = label("", "attenue", "petit", wrap=True); v.append(etat)
    def comptable():
        p, n = fec(d, an.get_selected_item().get_string(), os.path.expanduser("~/Documents")); etat.set_text("%d écriture(s) de ventes et d'encaissements dans %s. Vos achats n'y figurent pas : donnez ce fichier à votre comptable." % (n, p))
    def relancer(f):
        import urllib.parse
        o, t = relance(d, f); chemin = exporter(d, f)
        subprocess.Popen(["xdg-open", "mailto:%s?subject=%s&body=%s" % (urllib.parse.quote(f["client"].get("email", "")), urllib.parse.quote(o), urllib.parse.quote(t))], start_new_session=True)
        f.setdefault("relances", []).append({"date": aujourdhui(), "objet": o}); sauver(d); rafraichir(); etat.set_text("Message préparé dans votre messagerie. Joignez-y la facture : " + chemin)
    if not d["emetteur"].get("nom"): v.append(label("Renseignez d'abord vos coordonnées (roue crantée) : elles figurent sur chaque facture.", "attenue", wrap=True))
    tot_du = sum(totaux(f)["du"] for f in d["factures"] if f.get("numero") and f["type"] != "avoir")
    v.append(label("%d facture(s) · reste à encaisser : %s" % (len(d["factures"]), euros(tot_du)), "groupe-titre"))
    if annees(d):
        r = boite(False, 8); an = Gtk.DropDown.new_from_strings(annees(d)); r.append(label("Pour votre comptable", "petit", "attenue")); r.append(an); r.append(bouton("Exporter les ventes (FEC)", "file-down", "fantome", rappel=comptable)); v.append(r)
    if not d["factures"]: v.append(etat_vide("receipt", "Aucune facture", "Partez d'un devis DEVISO, ou créez-en une à la main."))
    for f in d["factures"]:
        t = totaux(f); r = boite(False, 10, "studio-carte")
        r.append(label(f.get("numero") or "Brouillon", "gras")); r.append(label("%s · %s · %s" % (TYPES[f["type"]], f["client"].get("nom") or "—", f.get("projet") or ""), hexpand=True, ellipsize=True))
        k = len(f.get("relances", [])); r.append(label(statut(f) + (" de %d j" % retard(f) if retard(f) else "") + (" · relancée %d fois" % k if k else ""), "petit", "attenue")); r.append(label(euros(t["ttc"]), "gras"))
        if retard(f): r.append(bouton("Relancer", "mail", "fantome", tip=("Rappel courtois", "Relance ferme", "Mise en demeure (à envoyer aussi en recommandé)")[min(k, 2)], rappel=lambda f=f: relancer(f)))
        r.append(bouton(None, "pencil", "plat", tip="Modifier", rappel=lambda f=f: editer(d, f, rafraichir, fenetre) if fenetre else subprocess.Popen(["xiii-facturo", "--editer", f["id"]], start_new_session=True)))
        r.append(bouton(None, "file-text", "plat", tip="PDF", rappel=lambda f=f: (etat.set_text("PDF : " + exporter(d, f)), sauver(d))))
        v.append(r)


def reglages(d, rafraichir, parent):
    from gi.repository import Gtk
    from .ui import boite, label, bouton
    e = d["emetteur"]; w = Gtk.Window(transient_for=parent, modal=True, title="Vos coordonnées", default_width=480)
    v = boite(True, 8, margin_top=16, margin_bottom=16, margin_start=16, margin_end=16); w.set_child(v); E = {}
    for k, n in (("nom", "Nom ou société"), ("adresse", "Adresse (une ligne par retour)"), ("siret", "SIRET"), ("tva", "N° TVA intracom."), ("email", "E-mail"),
                 ("iban", "IBAN"), ("prefixe", "Préfixe des numéros"), ("delai", "Délai de paiement (jours)")):
        v.append(label(n, "petit", "attenue")); x = Gtk.Entry(text=str(e.get(k, ""))); v.append(x); E[k] = x
    fr_ = Gtk.CheckButton(label="Franchise en base de TVA (art. 293 B, micro-entreprise)", active=bool(e.get("franchise"))); v.append(fr_)
    def ok():
        for k, x in E.items(): e[k] = x.get_text().strip()
        try: e["delai"] = int(e["delai"])
        except ValueError: e["delai"] = 30
        e["franchise"] = fr_.get_active(); sauver(d); rafraichir(); w.close()
    v.append(bouton("Enregistrer", "check", "pilule", rappel=ok)); w.present()


def editer(d, f, rafraichir, parent):
    from gi.repository import Gtk
    from .ui import boite, label, bouton, vider
    w = Gtk.Window(transient_for=parent, modal=True, title=f.get("numero") or "Nouvelle facture", default_width=760, default_height=640)
    v = boite(True, 8, margin_top=16, margin_bottom=16, margin_start=16, margin_end=16); w.set_child(v)
    fige = bool(f.get("numero"))
    ty = Gtk.DropDown.new_from_strings(list(TYPES.values())); ty.set_selected(list(TYPES).index(f["type"])); ty.set_sensitive(not fige)
    r = boite(False, 8); r.append(ty); dt = Gtk.Entry(text=f["date"], sensitive=not fige); ec = Gtk.Entry(text=f.get("echeance", "")); r.append(dt); r.append(ec); v.append(r)
    C = {}
    g = Gtk.Grid(column_spacing=8, row_spacing=6); v.append(g)
    for i, (k, n) in enumerate((("nom", "Client"), ("adresse", "Adresse"), ("siret", "SIRET"), ("tva", "TVA"), ("email", "E-mail"))):
        g.attach(label(n, "petit", "attenue"), (i % 2) * 2, i // 2, 1, 1); x = Gtk.Entry(text=f["client"].get(k, ""), hexpand=True, sensitive=not fige); g.attach(x, (i % 2) * 2 + 1, i // 2, 1, 1); C[k] = x
    pj = Gtk.Entry(text=f.get("projet", ""), placeholder_text="Projet"); v.append(pj)
    lignes = boite(True, 4); sc = Gtk.ScrolledWindow(vexpand=True); sc.set_child(lignes); v.append(sc); LW = []
    def ligne(l):
        r = boite(False, 6); W_ = [Gtk.Entry(text=l.get("libelle", ""), hexpand=True)] + [Gtk.Entry(text=("%g" % r2(l.get(k))).replace(".", ","), width_chars=7) for k in ("qte", "pu", "tva")]
        for x in W_: x.set_sensitive(not fige); r.append(x)
        if not fige: r.append(bouton(None, "x", "plat", tip="Retirer", rappel=lambda: (lignes.remove(r), LW.remove(W_))))
        lignes.append(r); LW.append(W_)
    for l in f["lignes"]: ligne(l)
    if not fige: v.append(bouton("Ajouter une ligne", "plus", "fantome", rappel=lambda: ligne({"qte": 1, "pu": 0, "tva": 0 if d["emetteur"].get("franchise") else 20})))
    note = Gtk.Entry(text=f.get("note", ""), placeholder_text="Note (conditions, référence de commande…)"); v.append(note)
    rg = boite(False, 6); mt = Gtk.Entry(placeholder_text="Montant reçu"); rg.append(label("Règlement :", "petit")); rg.append(mt)
    if fige: v.append(rg)
    tot = label("", "gras", xalign=1); v.append(tot)
    def lire():
        num = lambda s: r2(s.replace(",", ".").replace(" ", "").replace("€", "") or 0)
        if not fige:
            f["type"] = list(TYPES)[ty.get_selected()]; f["date"] = dt.get_text().strip() or aujourdhui()
            f["client"] = {k: x.get_text().strip() for k, x in C.items()}
            f["lignes"] = [{"libelle": a.get_text(), "qte": num(b.get_text()), "pu": num(c_.get_text()), "tva": num(t_.get_text())} for a, b, c_, t_ in LW]
        f["echeance"] = ec.get_text().strip(); f["projet"] = pj.get_text().strip(); f["note"] = note.get_text()
        if fige and mt.get_text().strip(): f["reglements"].append({"date": aujourdhui(), "montant": num(mt.get_text()), "mode": "virement"}); mt.set_text("")
        t = totaux(f); tot.set_text("HT %s · TVA %s · TTC %s · reste %s" % (euros(t["ht"]), euros(t["tva"]), euros(t["ttc"]), euros(t["du"])))
    lire()
    b = boite(False, 8, halign=Gtk.Align.END); v.append(b)
    if not fige: b.append(bouton("Supprimer le brouillon", "trash-2", "plat", rappel=lambda: (d["factures"].remove(f), sauver(d), rafraichir(), w.close())))
    b.append(bouton("Enregistrer", "check", "fantome", rappel=lambda: (lire(), sauver(d), rafraichir(), w.close())))
    if not fige: b.append(bouton("Émettre (numéro définitif) + PDF", "receipt", "pilule", rappel=lambda: (lire(), emettre(d, f), exporter(d, f), sauver(d), rafraichir(), w.close())))
    else: b.append(bouton("PDF", "file-text", "pilule", rappel=lambda: (lire(), sauver(d), exporter(d, f), rafraichir())))
    w.present()


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--") and x.endswith(".json")]
    if "--test" in sys.argv: return test()
    if a:
        d = charger(); depuis_deviso(d, lire_deviso(a[0])); sauver(d)
    import gi; gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk, Gio, GLib
    from .appli import preparer
    from .ui import boite
    app = Gtk.Application(application_id="fr.xiii.facturo", flags=Gio.ApplicationFlags.NON_UNIQUE)
    def act(app):
        preparer(); w = Gtk.ApplicationWindow(application=app, title="Factures (FACTURO)", default_width=980, default_height=700)
        sc = Gtk.ScrolledWindow()
        def remplir():
            v = boite(True, 10, margin_top=20, margin_bottom=20, margin_start=24, margin_end=24); page(v, remplir, w); sc.set_child(v)
        remplir(); w.set_child(sc); w.present()
        a2 = sys.argv[1:]; d = charger()
        if "--importer" in a2: GLib.idle_add(lambda: (w._importer(), False)[1])
        elif "--nouvelle" in a2: editer(d, nouvelle(d), remplir, w)
        elif "--reglages" in a2: reglages(d, remplir, w)
        elif "--editer" in a2:
            f = next((x for x in d["factures"] if x["id"] == a2[a2.index("--editer") + 1]), None)
            if f: editer(d, f, remplir, w)
    app.connect("activate", act); sys.exit(app.run([]))


def test():
    import tempfile
    global DOSSIER, FICHIER
    DOSSIER = tempfile.mkdtemp(); FICHIER = os.path.join(DOSSIER, "factures.json")
    d = charger(); d["emetteur"].update(nom="Matthieu Lamotte", siret="123", iban="FR76 0000")
    P = {"name": "Clip", "ref": "D-2026-007", "client": "Label X", "set": {"tva": 20}, "cur": "v1",
         "versions": [{"id": "v1", "eq": [{"name": "FX6", "qty": 1, "days": 2, "price": 250}], "crew": [], "fees": [{"name": "Repas", "amount": 80}]}],
         "factu": {"client": {"name": "Label X", "addr": "1 rue Y"}, "inv": [{"id": "a1", "type": "acompte", "date": "2026-11-01", "lines": [{"label": "Acompte 30 %", "qty": 1, "pu": 300, "tva": 20}], "pay": [{"amt": 120}]}]}}
    F = depuis_deviso(d, P); assert len(F) == 1 and F[0]["type"] == "acompte" and F[0]["client"]["adresse"] == "1 rue Y"
    t = totaux(F[0]); assert (t["ht"], t["tva"], t["ttc"], t["du"]) == (300, 60, 360, 240), t
    assert not depuis_deviso(d, P), "doublon"
    del P["factu"]["inv"]; G = depuis_deviso(d, P); assert totaux(G[0])["ht"] == 580, totaux(G[0]); G[0]["date"] = "2026-11-02"          # une année civile, une suite de numéros : l'essai ne dépend pas de la date du jour
    assert emettre(d, F[0]) == "FAC-2026-001" and emettre(d, G[0]) == "FAC-2026-002" and emettre(d, F[0]) == "FAC-2026-001"
    try: import cairo  # noqa
    except ImportError: print("(pas de pycairo ici : PDF non vérifié)")
    else: p = pdf(d, F[0], os.path.join(DOSSIER, "t.pdf")); assert os.path.getsize(p) > 1500
    sauver(d); assert charger()["compteur"]["FAC-2026"] == 2
    F[0]["echeance"] = "2026-01-01"; assert retard(F[0]) > 0; vus = []
    for i in range(3): vus.append(relance(d, F[0])[0]); F[0].setdefault("relances", []).append({"date": "2026-02-0%d" % (i + 1)})
    assert vus[0].startswith("Facture") and vus[2].startswith("Mise en demeure"), vus
    a = nouvelle(d, "avoir", {"nom": "Label X"}, [{"libelle": "Geste", "qte": 1, "pu": 100, "tva": 20}]); a["date"] = "2026-11-05"; emettre(d, a); F[0]["reglements"][0]["date"] = "2026-11-20"
    p, n = fec(d, F[0]["date"][:4], DOSSIER); L = [l.split("\t") for l in open(p, encoding="utf-8").read().splitlines()]; v = lambda i: round(sum(float(l[i].replace(",", ".")) for l in L[1:]), 2)
    assert all(len(l) == 18 for l in L) and v(11) == v(12) > 0 and n >= 3 and os.path.basename(p).endswith("FEC20261231.txt"), (n, v(11), v(12))
    for x in {l[2] for l in L[1:]}: assert abs(sum(float(l[11].replace(",", ".")) - float(l[12].replace(",", ".")) for l in L[1:] if l[2] == x)) < .005, x
    print("FACTURO OK")
