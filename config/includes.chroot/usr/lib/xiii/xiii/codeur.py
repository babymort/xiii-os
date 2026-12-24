# OS XIII — GUSTAVE dans l'Atelier de code avec un petit modèle : le code mène la danse. Le modèle écrit le programme entier (il recopie mal
# un passage à remplacer), l'atelier montre les différences, vérifie, et lui rend l'erreur tant qu'il en reste, deux fois au plus.
# Application développée par Matthieu Lamotte.
import re
from .francais import plat

ECRIRE = """Tu es programmeur. {fiche}
Tu réponds par le programme complet dans un seul bloc ```, sans rien avant ni après. Garde tout ce qui marche déjà et change seulement ce qui est demandé. Commentaires courts, en français.
{aide}"""
# les gestes de base, justes : un petit modèle les confond (lire un bouton avec pinMode, oublier de régler la broche)
AIDE = {"cpp": """Exemple juste (un bouton sur la broche 4 allume une LED sur la broche 7) :
void setup() {
  pinMode(4, INPUT_PULLUP);
  pinMode(7, OUTPUT);
}
void loop() {
  if (digitalRead(4) == LOW) digitalWrite(7, HIGH);   // appuyé
  else digitalWrite(7, LOW);
}
LED de la carte : LED_BUILTIN. Clignoter : allumer, delay(500), éteindre, delay(500). Capteur : int valeur = analogRead(A0); puis Serial.println(valeur);
N'ajoute aucune bibliothèque inutile.""",
        "python": """Rappels Raspberry Pi avec gpiozero :
- from gpiozero import LED, Button ; from signal import pause
- led = LED(17) ; led.on() ; led.off() ; led.blink(0.5, 0.5) clignote toute seule, puis pause() garde le programme en vie.
- bouton = Button(2) ; bouton.when_pressed = led.on ; bouton.when_released = led.off"""}
EXPLIQUER = """Tu expliques un programme à quelqu'un qui débute. {fiche}
Réponds en français, en tutoyant, en trois à six phrases simples. N'écris pas de nouveau programme."""
QUESTION = re.compile(r"\W*(?:explique|c'est quoi|qu'est-ce que|pourquoi|a quoi sert|comment (?:ca|marche|fonctionne|ce)|que fait|il fait quoi|ca fait quoi|resume|dis[- ]moi (?:ce|a quoi|comment|pourquoi))")
ENVOI = re.compile(r"\W*(?:envoie|envoyer|televerse|flashe?|upload|mets)\w*\b.*\b(?:carte|arduino|raspberry|kode|esp32|dessus)\b|\W*(?:envoie|televerse|flashe|upload)(?:[- ]le)?\W*$")
VERIF = re.compile(r"\W*(?:verifie|teste|compile|corrige|repare|debugge?|y a.* erreurs?|trouve.* (?:erreurs?|bugs?)|ca (?:marche|compile) pas|ca plante)")

def bloc(t):
    """Le programme contenu dans la réponse : le plus long bloc, fermé ou non."""
    B = re.findall(r"```[^\n]*\n(.*?)(?:```|$)", t, re.S); return max(B, key=len).strip("\n") if B else t.strip() if re.match(r"\s*(?:#include|void |const |int |import |from \w+ import|//)", t) else ""

def reparer(code, erreur):
    """Répare ce que le compilateur explique assez bien pour se passer du modèle. Rend le programme réparé, ou None."""
    L = code.split("\n"); m = re.search(r"fatal error: (\S+?): No such file", erreur)
    if m and re.search(r"#include\s*[<\"]%s" % re.escape(m.group(1)), code): return "\n".join(l for l in L if not re.match(r"\s*#include\s*[<\"]%s" % re.escape(m.group(1)), l)).lstrip("\n")
    m = re.search(r":(\d+):(\d+): error: expected .[,;].*? before", erreur) or re.search(r":(\d+):(\d+): error: expected .;. ", erreur)
    if m and int(m.group(1)) <= len(L): i, c = int(m.group(1)) - 1, int(m.group(2)) - 1; L[i] = L[i][:c] + ";" + L[i][c:]; return "\n".join(L)
    m = re.search(r"line (\d+)\n(?:.*\n)*?.*SyntaxError: '\(' was never closed", erreur)
    if m and int(m.group(1)) <= len(L): i = int(m.group(1)) - 1; L[i] = re.sub(r"\s*(#.*)?$", lambda k: ")" + (" " + k.group(1) if k.group(1) else ""), L[i], count=1); return "\n".join(L)
    m = re.search(r"line (\d+)\n(?:.*\n)*?.*SyntaxError: expected ':'", erreur)
    if m and int(m.group(1)) <= len(L): i = int(m.group(1)) - 1; L[i] = L[i].rstrip() + ":"; return "\n".join(L)
    return None

def relire(code, demande):
    """Oublis habituels d'un petit modèle, réparés sans lui : bibliothèque inutile, broche jamais réglée, « when_pressed » pris pour un test.
    Rend (programme, ce qui manque encore pour répondre à la demande)."""
    if "void setup" in code:
        for inc, nom in re.findall(r"(#include\s*<(\w+)\.h>[^\n]*\n)", code):
            if nom == "Arduino" or not re.search(r"\b%s\b" % nom, code.replace(inc, "")) and nom in ("Wire", "SPI", "Servo", "EEPROM", "SoftwareSerial", "LiquidCrystal"): code = code.replace(inc, "")
        regle = set(re.findall(r"pinMode\(\s*(\w+)", code)); manque = []
        for f, mode in (("digitalWrite", "OUTPUT"), ("digitalRead", "INPUT_PULLUP" if re.search(r"==\s*LOW|!\s*digitalRead", code) else "INPUT")):
            for x in dict.fromkeys(re.findall(r"%s\(\s*(\w+)" % f, code)):
                if x not in regle: regle.add(x); manque.append("  pinMode(%s, %s);\n" % (x, mode))
        if manque: code = re.sub(r"(void setup\s*\([^)]*\)\s*\{[^\n]*\n?)", lambda m: m.group(1).rstrip("\n") + "\n" + "".join(manque), code, count=1)
        if re.search(r"\bbouton|\bpoussoir|\binterrupteur", plat(demande)) and "digitalRead" not in code: return code, "Le programme ne lit pas le bouton : utilise digitalRead dans loop(), comme dans l'exemple."
    code = re.sub(r"\b(if|while|elif)(\s+(?:not\s+)?\w+)\.when_pressed\b(?!\s*=[^=])", r"\1\2.is_pressed", code)
    return code.lstrip("\n"), ""

class Codeur:
    def __init__(self, d): self.d = d
    def convient(self):
        from . import gustave as G
        from .majordome import PETITS
        return self.d.moteur()[1] == "gustave" and (G.lire_etat().get("actif") or G.palier()[0]) in PETITS and any(o[0] == "ecrire_programme" for o in self.d.outils)
    def outil(self, nom, **a):
        from . import registre as J
        r = J.executer(next(o for o in self.d.outils if o[0] == nom), a, self.d.resume(nom, a), None, self.d.ecran.outil, self.d.lot)[0]; self.d.ecran.resultat(nom, r); return r
    def modele(self, consignes, texte, flux, maxi):
        from . import cerveau as C
        url, modele, cle = self.d.moteur(); fiche = getattr(self.d, "fiche_code", lambda: "")()
        return C.appel(url, [{"role": "system", "content": consignes.format(fiche=fiche, aide=AIDE["cpp" if "C++" in fiche else "python"] if "MicroPython" not in fiche else "")}, {"role": "user", "content": texte}], modele, cle, None, self.d.ecran.flux if flux else None, self.d.arret, plus={"temperature": .2, "max_tokens": maxi}).get("content") or ""

    def repondre(self, texte, contexte=""):
        p = plat(texte); code = bloc(contexte); arret = self.d.arret.is_set
        if ENVOI.match(p):
            if not self.d.ecran.autoriser(self.d.resume("envoyer_a_la_carte", {})): return "D'accord, je n'envoie rien."
            r = self.outil("envoyer_a_la_carte"); return "C'est envoyé, le programme tourne sur la carte." if r.startswith("Envoyé") else "L'envoi n'a pas marché :\n" + r[-600:]
        if QUESTION.match(p) and code: return self.modele(EXPLIQUER, "%s\n\n%s" % (contexte, texte), True, 400)
        erreur = ""
        if VERIF.match(p) and code:
            erreur = self.outil("verifier")
            if erreur.startswith("Aucune") and not re.search(r"corrige.*\b(?:pour|en|le|la)\b|plante|marche pas", p): return "Le programme est correct : aucune erreur à la vérification."
            if not erreur.startswith(("Aucune", "Échec")): return erreur              # outil absent, commande en cours…
        demande = texte; insiste = False
        for essai in range(4):
            self.d.ecran.etat("J'écris le programme…" if not erreur else "Je corrige…")
            q = ("Programme actuel :\n```\n%s\n```\n\n" % code if code.strip() else "") + ("La vérification donne cette erreur :\n%s\n\n" % erreur[-900:] if erreur.startswith("Échec") else "") + "Demande : " + demande
            neuf = reparer(code, erreur) if erreur.startswith("Échec") else None
            neuf = neuf or bloc(self.modele(ECRIRE, q, False, 2400))
            if arret(): return ""
            neuf, oubli = relire(neuf, texte)
            if oubli and essai < 2: demande = "%s\n(%s)" % (texte, oubli); code = neuf; continue
            if not neuf: return "Je n'ai pas réussi à écrire ce programme. Décris-le en une phrase plus simple, ou choisis un modèle plus capable en bas du chat."
            if neuf.strip() == code.strip() and not insiste and not erreur.startswith("Échec"): insiste = True; demande = texte + "\n(Le programme actuel ne fait pas encore ça : ajoute ce qu'il faut.)"; continue
            if neuf.strip() == code.strip(): return "Le programme fait déjà ça, je n'ai rien changé." if not erreur.startswith("Échec") else "Je n'arrive pas à corriger cette erreur (Ctrl + Z revient au programme d'avant) :\n" + erreur[-500:]
            r = self.outil("ecrire_programme", code=neuf)
            if "refusé" in r: return "D'accord, je n'ai rien changé. Dis-moi ce que tu préfères."
            code = neuf; erreur = self.outil("verifier")
            if arret(): return ""
            if erreur.startswith("Aucune"): return "C'est fait, et la vérification ne trouve aucune erreur. Ctrl + Z pour revenir en arrière."
            if not erreur.startswith("Échec"): return "C'est écrit, mais je n'ai pas pu le vérifier : " + erreur
            demande = "corrige l'erreur, sans rien changer d'autre."
        return "Le programme est écrit, mais il reste une erreur que je n'arrive pas à corriger (Ctrl + Z revient en arrière) :\n%s\nUn modèle plus capable (en bas du chat) s'en sortira mieux." % erreur[-500:]
