# OS XIII — la page du téléphone par le relais Google, dans un vrai navigateur (Playwright) : python3 tests/commun_page.py [dossier pour les images]. Faux Google, vrai script, vrai PC, faux modèle.
# Application développée par Matthieu Lamotte.
import os, re, secrets, shutil, subprocess, sys, tempfile, threading, time
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.expanduser("~/.cache/ms-playwright")); H = os.environ["HOME"] = os.path.realpath(tempfile.mkdtemp()); vues = sys.argv[1] if len(sys.argv) > 1 else ""; ici = os.path.dirname(os.path.abspath(__file__)); U_ = os.path.join(os.path.dirname(ici), "config/includes.chroot/usr"); sys.path.insert(0, os.path.join(U_, "lib/xiii")); sys.dont_write_bytecode = True
from xiii import config; config.partage = lambda n: os.path.join(U_, "share/xiii", n)
from xiii import cerveau as C, commun as CO, distance as D, emprunt, gustave as G
D.PAGES = config.partage("gustave-web"); CO.ADRESSE = re.compile(r"http://127\.0\.0\.1:\d+/exec"); G.notifier = lambda *a: None; G.pret = lambda: True; emprunt.capable = lambda: True; CO.VIF, CO.REPOS = .3, .6; CO.socket.gethostname = lambda: "Portable de Matt"; G.ecrire_etat(etape="pret", nom="Équilibré", actif="leger")
def penser(self, t):
    d = self.d; d.messages.append({"role": "user", "content": t})
    if "range" in t:
        self.plan([{"texte": "Lister les fichiers", "etat": "fait"}, {"texte": "Les ranger par date", "etat": "en_cours"}]); self.outil("Regarde le dossier Rushes"); ok = self.autoriser("Déplacer 12 fichiers dans « 2026-12 » ?\nA001.mov\nA002.mov\nA003.mov"); r = "C'est rangé : 12 fichiers dans « 2026-12 »." if ok else "D'accord, je ne touche à rien."
    else:
        for k in range(4): self.flux("Pour un plateau de 40 m², il te faut " + "." * k); time.sleep(.3)
        r = "Pour un plateau de 40 m², compte :\n\n| Lumière | Puissance |\n|---|---|\n| Principale | 1 200 W |\n| Contre | 600 W |\n\n1. Mesure d'abord au **centre**.\n2. Garde un écart de `1:4`."
    d.messages.append({"role": "assistant", "content": r}); self.reponse(r)
D.Fil.penser = penser; rates = []
def dire(ok, t, d=""): print(("OK        " if ok else "ÉCHEC     ") + t + ("" if ok else " %r" % (d,)), flush=True); ok or rates.append(t)
gs = os.path.join(H, "r.gs"); open(gs, "w").write(CO.script(CO.preparer())); faux = subprocess.Popen([shutil.which("node"), os.path.join(ici, "faux_google.js"), gs], stdout=subprocess.PIPE, text=True); U = "http://127.0.0.1:%d/exec" % int(faux.stdout.readline().split()[1])
os.makedirs(C.HISTO); config.ecrire_json(os.path.join(C.HISTO, "20261220-1.json"), {"titre": "Devis du concert à Lyon", "messages": [{"role": "system", "content": "s"}, {"role": "user", "content": "Fais le devis"}, {"role": "assistant", "content": "Voilà le devis."}]}, 0o600)
try:
    CO.relier(U, False); i = CO.ajouter_telephone("Pixel"); CO.veiller(); from playwright.sync_api import sync_playwright
    with sync_playwright() as w:
        b = w.chromium.launch()
        for nu in ("", "?nu"):                                         # par le pont de Google, puis par le réseau seul
            c = b.new_context(viewport={"width": 390, "height": 780}, device_scale_factor=2, color_scheme="dark" if not nu else "light", has_touch=True, is_mobile=True); p = c.new_page(); E = []; p.on("pageerror", lambda e: E.append(str(e))); L = CO.lien_telephone(i)
            p.goto(L.replace("/exec#", "/exec" + nu + "#")); p.wait_for_selector("#code:visible", timeout=15000); p.wait_for_timeout(300); vues and p.screenshot(path=vues + "/t1%s.png" % nu.strip("?"))
            if not nu:
                p.fill("#code", "111111"); p.click("#sgo"); p.wait_for_selector("text=Choisis un code", timeout=15000); dire(True, "Première ouverture : choisir un code"); p.fill("#code", "482913"); p.click("#sgo")
            else: p.fill("#code", "000222"); p.click("#sgo"); p.wait_for_selector("text=Ce n'est pas le bon code", timeout=15000); dire(True, "Un code faux est refusé"); p.fill("#code", "482913"); p.click("#sgo")
            p.wait_for_selector("#tout:visible", timeout=15000); p.wait_for_function("document.querySelector('#pnom').textContent.includes('Portable')", timeout=15000); dire(p.inner_text("#pdit") == "Équilibré", "Le PC choisi est affiché, avec son modèle", p.inner_text("#pdit")); vues and p.screenshot(path=vues + "/t2%s.png" % nu.strip("?"))
            p.fill("#texte", "Quelle lumière pour 40 m² ?"); p.click("#envoyer"); p.wait_for_selector(".rep table", timeout=20000); p.wait_for_function("document.querySelector('#etat').textContent === 'Prêt'", timeout=15000); dire(p.locator(".moi").count() == 1 and p.locator(".rep li").count() == 2, "La demande part, la réponse revient, sans doublon", p.locator(".moi").count()); vues and p.screenshot(path=vues + "/t3%s.png" % nu.strip("?"))
            p.fill("#texte", "range mes rushes"); p.click("#envoyer"); p.wait_for_selector("text=Autoriser", timeout=20000); p.wait_for_timeout(400); vues and p.screenshot(path=vues + "/t4%s.png" % nu.strip("?")); p.click("text=Autoriser"); p.wait_for_selector("text=C'est rangé", timeout=20000); dire(p.locator(".accord button").count() == 0, "L'accord se donne depuis le téléphone")
            p.click("#bliste"); p.wait_for_selector("text=Devis du concert", timeout=15000); p.wait_for_timeout(300); vues and p.screenshot(path=vues + "/t5%s.png" % nu.strip("?")); p.click("text=Devis du concert"); p.wait_for_selector("text=Voilà le devis", timeout=15000); dire(True, "Une ancienne conversation s'ouvre")
            p.click("#choixpc"); p.wait_for_timeout(400); vues and p.screenshot(path=vues + "/t6%s.png" % nu.strip("?")); dire(p.locator("#lpc button").count() == 1 and "Allumé" in p.inner_text("#lpc"), "La liste des PC dit lequel est allumé"); dire(not E, "Aucune erreur dans la page", E); dire(p.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Rien ne dépasse de l'écran"); c.close()
        b.close()
finally: faux.kill()
print("Tout est bon" if not rates else "%d échec(s)" % len(rates)); sys.stdout.flush(); os._exit(bool(rates))
