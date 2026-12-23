# OS XIII — GUSTAVE dans l'Atelier de code, avec un faux modèle : il se trompe, vérifie, voit l'erreur, corrige, et l'utilisateur
# accepte ou refuse chaque changement dans la vraie interface.   python3 tests/atelier.py [capture.png]
# Application développée par Matthieu Lamotte.
import os, sys, json, threading, subprocess, tempfile, http.server
os.environ["HOME"] = tempfile.mkdtemp(prefix="atelier-"); sys.path.insert(0, "/usr/lib/xiii")
import gi; gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from xiii import appli, atelier as AT, cerveau as C, config, theme

CODE = 'import time\n\nprint("Bonjour")\nwhile True:\n    time.sleep(1)\n'
prevu = [("modifier_code", {"cherche": 'print("Bonjour")', "remplace": 'print("Bonjour Matthieu"'}), ("verifier", {}),
         ("modifier_code", {"cherche": 'print("Bonjour Matthieu"', "remplace": 'print("Bonjour Matthieu")'}), ("verifier", {}), "Le programme dit maintenant « Bonjour Matthieu ». Il est vérifié.",
         ("ecrire_programme", {"code": "print('autre')"}), "Je n'ai rien changé."]
recu = []
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        recu.append(json.loads(self.rfile.read(int(self.headers["Content-Length"])))); m = prevu.pop(0)
        m = {"role": "assistant", "content": m} if isinstance(m, str) else {"role": "assistant", "content": "", "tool_calls": [{"id": "1", "type": "function", "function": {"name": m[0], "arguments": json.dumps(m[1])}}]}
        b = json.dumps({"choices": [{"message": m}]}).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()

def dire(ok, t): print(("OK        " if ok else "ÉCHEC     ") + t, flush=True)
def boutons(w):
    if isinstance(w, Gtk.Button): yield w
    c = w.get_first_child()
    while c: yield from boutons(c); c = c.get_next_sibling()

class Coque: cfg = config.charger()
app = Gtk.Application(application_id="fr.xiii.essaiatelier"); S = {"cartes": 0, "accepter": True}
def act(_a):
    cfg = appli.preparer(theme.css(config.charger()) if hasattr(theme, "css") else "")
    w = Gtk.ApplicationWindow(application=app, title="Atelier de code", default_width=1400, default_height=860); a = AT.Atelier(Coque()); w.set_child(a.widget); w.present()
    a.dd_cible.set_selected([c[0] for c in AT.CIBLES].index("raspberrypi")); a.buf.set_text(CODE)
    a.chat.d.moteur = lambda: ("http://127.0.0.1:%d/v1" % srv.server_port, "essai", "")
    def cliquer():
        for b in boutons(a.chat.liste):
            if b.get_label() == ("Accepter" if S["accepter"] else "Refuser"): S["cartes"] += 1; b.emit("clicked")
        return True
    GLib.timeout_add(400, cliquer)
    def question(t): a.chat.tv.get_buffer().set_text(t); a.chat.envoyer()
    def etape2():
        if a.chat.occupe: return True
        code = a.texte(a.vue); outils = [m["content"] for m in a.chat.d.messages if m["role"] == "tool"]
        dire('print("Bonjour Matthieu")' in code and S["cartes"] == 2, "Atelier : GUSTAVE modifie le programme après accord, voit son erreur et la corrige (%d changements acceptés)" % S["cartes"])
        dire(outils[1].startswith("Échec") and "SyntaxError" in outils[1] and outils[3] == "Aucune erreur.", "Atelier : la vérification rend l'erreur à GUSTAVE, puis « Aucune erreur. »%s" % ("" if outils[3] == "Aucune erreur." else " · %s" % outils))
        dire("Programme ouvert" in recu[0]["messages"][-1]["content"] and CODE.strip() in recu[0]["messages"][-1]["content"], "Atelier : le programme ouvert part avec la question")
        a.buf.undo() if hasattr(a.buf, "undo") else None; dire(a.texte(a.vue).count("Matthieu\"\n") == 1, "Atelier : Ctrl+Z annule le dernier changement de GUSTAVE"); a.buf.redo() if hasattr(a.buf, "redo") else None
        if len(sys.argv) > 1:
            subprocess.run(["sh", "-c", "grim -s 0.6 '%s' 2>/dev/null || import -window root '%s'" % (sys.argv[1], sys.argv[1])])
        S["accepter"] = False; question("Remplace tout"); GLib.timeout_add(500, etape3); return False
    def etape3():
        if a.chat.occupe: return True
        dire("Matthieu" in a.texte(a.vue) and "autre" not in a.texte(a.vue), "Atelier : changement refusé = programme intact"); app.quit(); return False
    GLib.timeout_add(900, lambda: (question("Dis bonjour à Matthieu"), GLib.timeout_add(500, etape2), False)[-1])
    GLib.timeout_add_seconds(60, lambda: (dire(False, "Atelier : essai trop long · %s" % a.chat.d.messages[-1]), app.quit(), False)[-1])
app.connect("activate", act); app.run(None)
