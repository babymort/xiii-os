# OS XIII — essais des documents de GUSTAVE : écrire, relire et modifier Word, Excel, PowerPoint et PDF.
import os, sys, tempfile, zipfile, subprocess, datetime
os.environ["HOME"] = tempfile.mkdtemp(); [os.environ.pop(k, None) for k in ("XDG_DATA_HOME", "XDG_CONFIG_HOME")]
sys.path.insert(0, "/usr/lib/xiii")
from xiii import documents as D
import openpyxl, docx
def dire(ok, t): print(("OK        " if ok else "ÉCHEC     ") + t, flush=True)
o = tempfile.mkdtemp() + "/"
T = "# Repérage\nUn point, avec **trois décisions** à prendre.\n\n## Lieu\n- Salle Pleyel\n1. Visiter\n\n## Budget\n| Poste | Montant |\n|---|---|\n| Location | 650 € |\n| Équipe | 1 400 € |\n| Total | 2 050 € |\n"
for e in D.NOMS: D.ecrire(o + "a" + e, T)
pdf = subprocess.run(["pdftotext", "-layout", o + "a.pdf", "-"], capture_output=True, text=True).stdout
dire(all(all(x in t for x in ("Salle Pleyel", "trois décisions", "1 400 €" if e != ".xlsx" else "1400", "2 050 €" if e != ".xlsx" else "2050")) for e, t in [(".pdf", pdf)] + [(e, D.lire(o + "a" + e)) for e in (".docx", ".xlsx", ".pptx")]), "Documents : le même texte en Word, Excel, PowerPoint et PDF, relu sans perte")
L = D.lignes_devis("2 jours de tournage à 450, montage 300 €, location FX6 à 150,50 par jour et 3 heures de mixage à 60")
dire([(q, p) for _l, q, p in L] == [(2, 450), (1, 300), (1, 150.5), (3, 60)], "Documents : lignes d'un devis dites à la voix · %s" % ", ".join(l for l, _q, _p in L))
t = D.devis(L, "Hugo"); dire("1 836,60 €" in t and "306,10 €" in t and "Hugo" in t and "à compléter" in t, "Documents : devis juste, HT, TVA et TTC")
f = o + "devis.xlsx"; D.ecrire(f, t); D.ajouter(f, "transport 180 euros"); v = D.valeur(f, "montage", "350"); s = openpyxl.load_workbook(f).active; F = [c.value for l in s.iter_rows() for c in l if str(c.value).startswith("=")]; r = D.lire(f)
dire(v == ("Montage", "300", "350") and "=SUM(D9:D13)" in F and "| Total TTC |  |  | 2112,6 |" in r and "Bon pour accord" in r, "Documents : ligne ajoutée et prix changé, les totaux suivent · %s" % F[-1])
D.ecrire(o + "b.xlsx", '# x\n| Nom | Total |\n| =CMD("x") | 3 |\n| b | 4 |\n| Total | 99 |\n'); s = openpyxl.load_workbook(o + "b.xlsx").active
dire(all(c.data_type != "f" for l in s.iter_rows() for c in l), "Documents : un texte en « = » ne devient pas une formule, un total faux n'est pas maquillé")
d = docx.Document(); p = d.add_paragraph("Contact : "); p.add_run("Hu").bold = True; p.add_run("go Martin"); p.add_run(", demain"); d.save(o + "c.docx"); n = D.remplacer(o + "c.docx", "hugo", "Sarah"); q = docx.Document(o + "c.docx").paragraphs[0]
dire(n == 1 and q.text == "Contact : Sarah Martin, demain" and q.runs[1].bold, "Documents : remplacer garde la mise en page, même au milieu d'un mot")
w = openpyxl.Workbook(); w.active.append(["a", 1]); w.active.append(["b", 2]); from openpyxl.chart import BarChart, Reference; g = BarChart(); g.add_data(Reference(w.active, min_col=2, min_row=1, max_row=2)); w.active.add_chart(g, "D4"); w.save(o + "g.xlsx"); a = open(o + "g.xlsx", "rb").read()
try: D.remplacer(o + "g.xlsx", "a", "z"); ok = False
except ValueError: ok = open(o + "g.xlsx", "rb").read() == a
dire(ok, "Documents : un classeur avec graphiques n'est pas abîmé")
x = D.feuille_de_service(datetime.date(2027, 1, 1), "Parking 24b"); dire("vendredi 1er janvier 2027" in x and "Parking 24b" in x and "À compléter" in x, "Documents : feuille de service, ce qui manque est marqué")
D.ecrire(o + "long.pdf", "# Long\n" + "\n\n".join("Paragraphe %d. " % i + "Un texte de plusieurs mots. " * 12 for i in range(60)) + "\n| A | B |\n" + "\n".join("| ligne %d | %d |" % (i, i) for i in range(80))); n = subprocess.run(["pdftotext", o + "long.pdf", "-"], capture_output=True, text=True).stdout
dire("Paragraphe 59" in n and "ligne 79" in n and n.count("\f") > 4, "Documents : un long PDF passe à la page, %d pages" % n.count("\f"))
dire([b[1:] for b in D.blocs("# # Titre\n## - Partie")] == [(1, "Titre"), (2, "Partie")], "Documents : titres maladroits d'un petit modèle remis au propre")
