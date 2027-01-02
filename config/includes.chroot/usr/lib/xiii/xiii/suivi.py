# OS XIII — GUSTAVE suit le fil (01/01/2027, la classe : 109 conversations relues par Claude, tests/classe.py).
# Un petit modèle lit chaque phrase comme si elle était seule : « il a 3 ans » après « la batterie de mon téléphone ne tient plus » lui parle d'un enfant.
# Ici, le programme tient le fil à sa place : d'où l'on est parti, ce qui a été précisé, ce qui a déjà été proposé, et ce que la dernière phrase attend.
#   lire(messages, texte)   le fil : .genre (probleme, creation, savoir, perso, parler), .geste (depart, info, echec, refus, decide, autrement, question, ferme), .echecs
#   F.reste(geste)          cette phrase parle encore de ça : on répond, on ne cherche pas une action à faire sur l'ordinateur
#   F.note()                ce qu'on glisse au modèle avec la phrase          F.faute(r)   ce qui ne va pas dans sa réponse, ou « »
#   F.question_web()        la recherche à faire quand deux solutions ont échoué
# Aucun modèle n'est appelé ici. Application développée par Matthieu Lamotte.
import re
from .francais import plat
from . import conduite

_TETE = r"^\W*(?:(?:bon|ben|bah|ok|oui|ouais|non|nan|euh|mais|et|ah|oh|donc|alors|du coup|la|franchement|en fait|pff+|si)[ ,!.]+)*"
FERME = re.compile(_TETE + r"(?:merci(?: (?:beaucoup|bien|a toi))?|(?:ca|c'est) (?:marche|bon|regle|parfait|clair|mieux)(?: maintenant)?|nickel(?: ca marche)?|parfait|super|top|genial|vendu|d'accord|compris|j'ai compris|ah+ ok|ok|voila(?: c'est mieux)?|pas mal|je (?:fais|prends|garde|note) (?:ca|celui[- ]la|celle[- ]la)|je suis bete|(?:la )?tu marques un point|(?:merci[ ,]*)?ca fait du bien|(?:c'est )?mieux)\W*$")
ECHEC = re.compile(r"\b(?:toujours (?:pas|rien|pareil|la meme|a|aussi|noir|liquide|bloque\w*)|encore (?:pareil|rien)|(?:ca|il|elle|ton truc|rien|les? \w+|la \w+|l'\w+)(?: ne| n')? ?(?:marche|fonctionne|change|fait|suffit|aide|part|donne|trouve|imprime)\w*(?: toujours| vraiment| plus)? (?:pas|rien|plus)\b|rien (?:ne )?(?:marche|change|n'y fait)|pareil\b|deja (?:essaye|fait|teste|tente|vu|dit|regarde|redemarre|reinstalle|nettoye|appele|parle|ecrit|baisse|change|vide|coupe|reessaye)|"
                   r"(?:j'ai|je l'ai|je lui ai|on a|je) (?:deja|tout) |autre (?:solution|chose|idee|piste|moyen|methode)|d'autres? (?:solutions?|idees?|pistes?)|^\W*et sinon|plus rien a faire|(?:il )?(?:me|nous) reste quoi|cherche (?:encore|mieux)|essaye? (?:encore|quand meme)|creuse|trouve (?:moi )?(?:une? )?autre|^\W*non plus|^\W*(?:ca|oui ca|ca aussi)[ ,]*(?:aussi|on me l'a)|on me l'a deja|tu te repetes|^\W*(?:il trouve )?rien\W*$|^\W*personne\W*$|marche (?:toujours )?pas|^\W*une (?:idee|solution|piste)\b|il (?:s'en fout|refuse)|y a pas mieux|pas mieux|^\W*(?:(?:non|mais|nan|desole)\W+)*(?:(?:ce n'est|c'est|n'est) pas (?:ca\b|bon\b|juste\b|ce que je|la bonne)|(?:c'est|tout est|ta reponse est) (?:\w+ment )?(?:faux|fausse|a cote|hors sujet|trop vague|n'importe quoi))|tu (?:te trompes|reponds (?:pas )?a cote))")
REFUS = re.compile(_TETE + r"(?:bof|mouais|nulle?|elle est nulle|il est nul|pas (?:terrible|ouf|convaincu\w*|fan|celui|celle|ca|une? |de )|trop \w+|aucun\w*|encore(?: plus \w+| un \w+| une)?|(?:un |une |d')?autres?(?: comme ca)?|j'aime pas|plus \w+|moins \w+|deja vu|c'est du deja vu\b.*)\W*(?:\w+\W*){0,4}$|^\W*(?:non|nan)\W*$")
DECIDE = re.compile(r"\b(?:(?:je|on|j'en|toi tu|tu) (?:fais|fait|ferais|choisis|prends|prendrais|commence|mets) (?:quoi|comment|lequel|laquelle|par quoi|par ou|en premier)|a ma place|(?:tu|vous) (?:me |nous )?(?:conseilles?|proposes?|recommandes?|ferais|en penses)\b|ton (?:conseil|avis)|par (?:quoi|ou) (?:je |on )?commence\w*|donc c'est quoi|qu'est-ce que je (?:fais|dois)|comment (?:je fais|moi)|je (?:fais|m'y prends) comment|lequel (?:prendre|choisir)|ca vaut le coup)\b")
MOTS = re.compile(r"\b(?:je (?:lui |leur )?(?:dis|ecris|reponds) (?:quoi|comment)|comment (?:je )?(?:lui |leur )(?:dire|dis|ecrire|reponds?|annoncer)|qu'est-ce que je (?:lui |leur )?(?:dis|reponds|ecris)|et je reponds quoi)\b")
AUTREMENT = re.compile(r"\b(?:rien compris|pas (?:compris|clair)|comprends? (?:pas|rien)|plus simple(?:ment)?|trop complique|comme a un enfant|en francais|hein|c'est-a-dire|flou)\b")
COURT = re.compile(r"\b(?:trop long|plus court|en (?:une|deux|trois) phrases?|une phrase|resume\w*|raccourci\w*)\b")
_QUESTION = re.compile(r"\?\s*$|" + _TETE + r"(?:qui|que|qu'|quoi|quel\w*|quand|ou (?:est|sont|ca|je|on)|combien|comment|pourquoi|est-ce|c'est (?:quoi|qui|ou|quand|combien|lequel)|a quoi|de quoi|t'es sur|tu es sur)\b")
_DEMANDE = re.compile(_TETE + r"(?:tu (?:peux |pourrais |me |m')?)?(?:aide|donne|dis|fai[st]|refai[st]|ecri[st]|reecri[st]|montre|trouve|cherche|propose|explique|decris|pose|ajoute|remplace|redonne|retire|enleve|prouve|garde|rappelle|liste|compare|mets|change|corrige|raconte|invente|resume|question suivante)\w*\b")
NEUF = re.compile(r"^\W*(?:au fait|rien a voir|autre (?:question|sujet)|sinon[ ,]+(?:tu|est|c'est|quel)|changeons de sujet|nouveau sujet|question bete|bref[ ,]+(?:le|la|l')|a partir de maintenant)\b")
# quelqu'un qui attend de l'aide le dit rarement avec un point d'interrogation
BESOIN = re.compile(r"\b(?:pas|plus|rien|trop|lente?|plante\w*|planter?|bloque\w*|erreur|bug\w*|problemes?|decale\w*|decolle\w*|tremble\w*|perd\w*|rate\w*|casse\w*|efface\w*|eteint|brulant\w*|souffle|sale|moche|noir|fuit|lache|mal|peur|dois|doit|veux|veut|voudrais|aimerais|faut|besoin|cherche|aide|comment|entretien|demenage|samedi|demain|dimanche|lundi|dans (?:un|une|deux|\d+) (?:jours?|semaines?|mois|heures?)|bruit|mauvais\w*|trompe\w*|par erreur|refuse\w*|annule\w*|client|faux|recu|jamais|seul|dort|traine|permission|denied|error|failed|idee de|embrouille|reveille|pleure\w*|sais pas|arrive (?:pas|a rien)|galere\w*|boss|saute\w*|resonne\w*|pubs?|virus|pique\w*|coule\w*|gratte\w*|grince\w*|livre mais)\b|^\W*j'ai (?:du|des|de la|de l'|une?|deux|trois|quatre|\d+) ")
FAIT = re.compile(r"\bj'ai (?:achete|vu|fini|gagne|reussi|eu|decroche|recu mon|trouve)\b|\bil fait (?:beau|froid|chaud)\b|^\W*(?:salut|coucou|bonjour|hello|hey|cc)\b.{0,30}$")
_PERSO = re.compile(r"\b(?:copine|copain|mari|femme|mere|pere|maman|papa|potes?|amie?s?|patron\w*|collegues?|fils|fille|enfants?|bebe|frere|soeur|voisine?s?|client\w*|embrouille\w*|seule?|triste|dormir|dors|sante|douleur|mal (?:au|aux|a)|salaire|loyer)\b")
_TECHNIQUE = re.compile(r"\b(?:pc|ordi\w*|windows|linux|mac|usb|wi-?fi|box|ecran|imprimante|premiere|davinci|resolve|export\w*|rendu|logiciel|carte|disque|nas|camera|boitier|objectif|micro|son|audio|telephone|batterie|arduino|raspberry|servo|moteur|python|script|code|excel|imprimante 3d|plateau|drone|voiture|velo|colle|mayonnaise|plante|machine|appareil|four|robinet|chaudiere|site|serveur|obs|stream\w*|mp4|codec|git|commit\w*|branche|montage)\b")
# ce qui s'adresse à l'ordinateur, même au milieu d'une conversation
PC_DIT = re.compile(r"\b(?:rdv|rendez[- ]vous|rappelle[- ]moi|retiens|souviens-toi|ouvre|mets (?:un|une|moi)|note (?:que|ca)|ajoute\w*|fichier joint)\b|https?://")          # dans une phrase qui raconte, « la corbeille est vide » ne demande rien
PC = re.compile(r"\b(?:fichiers?|dossiers?|bureau|corbeille|telechargements?|agenda|calendrier|taches?|rappel(?:s|le[- ]moi)?|rdv|rendez[- ]vous|minuteur|alarme|volume|luminosite|capture|mode (?:nuit|sombre|clair)|veille|ouvre\w*|lance\w*|ferme\w*|installe|imprime[rz]?|envoie\w*|enregistre\w*|sauvegarde[rz]?|en (?:pdf|word|docx?)|un (?:pdf|word)|retiens|souviens|oublie|note (?:que|ca|le)|meteo|sur internet|cherche sur|google|eteins|redemarre|verrouille|competences?|(?:mon|ce|le) (?:pc|ordi\w*)|processeur|memoire vive|quelle heure|place (?:libre|il reste)|(?:mes|les) (?:photos|videos|documents|images|mails|messages))\b|https?://|[~/]\w+/|\bfichier joint\b")
IDENTIFIER = re.compile(r"\b(?:(?:c'est quoi|quel est|comment s'appelle|je cherche|retrouve\w*|trouve\w*)\b.{0,40}\b(?:film|livre|roman|chanson|musique|jeu|serie|manga|anime|dessin anime|acteur|actrice|chanteu\w+|objet|outil|mot|expression)\b.{0,30}\b(?:avec|ou|dans|qui|dont|quand|de sf|sur)\b)")
FORME = re.compile(r"\b(?:a partir de maintenant|desormais|dorenavant|maintenant|toujours|pour la suite)\b.{0,50}\b(?:en )?(une seule phrase|une phrase|deux phrases|un mot)\b|\b(?:reponds?|parle)\b.{0,20}\b(?:toujours|desormais|a partir)\b.{0,20}\ben (une seule phrase|une phrase|deux phrases|un mot)\b")

PANNE = re.compile(r"\b(?:ne|n'|pas|plus|saute\w*|noire?s?|casse\w*|fuit|coule\w*|bloque\w*|erreur|plante|rame|trembl\w*|grince\w*|resonne\w*|sale|tombe\w*|perd\w*|pubs|virus|chauffe\w*|brul\w*|moisi\w*|jaun\w*|tache\w*|colle\w*|decoll\w*|s'eteint|clignote\w*)\b")
VIDES = set("avec pour dans cette plus tout tous bien fait faire etre avoir peux veux comme quand encore alors aussi donc mais sans sous chez entre vers leur leurs elle elles nous vous sont etait cela celui celle autre autres juste tres trop deja toujours jamais chaque peut dois doit falloir faut essaie essaye verifie verifier utilise utiliser regarde voir mets mettre".split())
def racines(t): return {m[:6] for m in re.findall(r"[a-z0-9]{4,}", plat(t)) if m not in VIDES}
AVEC_TU = "(Tutoie-moi : « tu », jamais « vous ». Va droit au but, sans redire ce que tu as déjà dit, mais donne les gestes, les valeurs et les raisons qui servent. Si je dis une chose fausse, corrige-la d'abord. Un appareil en panne dont je parle n'est pas ce PC : ne l'examine que si je le demande. Ne propose ni commande ni FFmpeg si je n'en parle pas. Cent vingt mots au plus, sauf si je demande un texte, du code ou du détail.)"
def _dit(t, n=150):
    t = re.sub(r"```.*?(?:```|$)", "[programme]", str(t or ""), flags=re.S); t = re.sub(r"\n+Sources? :.*", "", t, flags=re.S); t = re.sub(r"[*_#`]|\[(\d+)\]", "", t); t = re.sub(r"\s+", " ", t).strip(); return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"

# une course ou une corvée : « faut que je rappelle Paul » va dans la liste ; « je dois éclairer une interview » se discute
COURSE = re.compile(r"^\W*(?:me |m'|lui |leur |te |t'|le |la |les |l'|y |en )?(?:r?appel\w*|pay\w*|achet\w*|r?envo[iy]\w*|rend(?:s|re|e)\b|finis\w*|finir|livr\w*|reserv\w*|recuper\w*|imprim\w*|sign\w*|repond\w*|post(?:e|er)\b|depos\w*|renouvel\w*|command\w*|sort(?:e|ir)\b|lav\w*|nettoy\w*|vid(?:e|er)\b|chang\w*|charg\w*|recharg\w*|pass(?:e|er)\b|prendre|prenne|ramen\w*|rapport\w*|vers(?:e|er)\b|declar\w*|factur\w*|relanc\w*|confirm\w*|sauvegard\w*|rang\w*|inscri\w*|resili\w*|aille|aller|telephon\w*|cherch\w*|mett(?:e|re)\b|arros\w*|fass?e?r?e?\b|faire|prepar\w*|verifi\w*|ecri\w*|termin\w*|cop(?:ie|ier)|mont(?:e|er)\b|export\w*|recharge\w*)")
_MONTE = re.compile(r"\bje monte (?:le (?:soir|matin|week-?end|dimanche|samedi)|la nuit|tard|de chez moi|encore|souvent|beaucoup|toute? |mes (?:videos?|films?|rushs?)|jusqu'a)")
_PLUS = re.compile(r"^\W*(?:(?:et|mais|la|en plus|maintenant)\W+)*((?:il|elle|on|ca|ils|elles|mon \w+|ma \w+|le \w+|la \w+)) ((?:me |te |lui |nous |m'|l')?[a-z]{3,}) plus\W*$")
class Fil:
    def __init__(self, M, texte):
        self.texte = texte; self.p = plat(texte).strip(); self.M = M; self.U = [m["content"] for m in M if m["role"] == "user"]; self.A = [m["content"] for m in M if m["role"] == "assistant"]
        self.depart = self.U[0] if self.U else texte; self.genre = self._genre(); self.geste = self._geste()
        self.echecs = sum(bool(ECHEC.search(plat(u)) or REFUS.match(plat(u))) for u in self.U[1:] if not AUTREMENT.search(plat(u)) and not COURT.search(plat(u))) + (self.geste in ("echec", "refus"))

    def _genre(self):
        p = plat(self.depart); n = conduite.situation(self.depart)[0]; tout = [p] + [plat(u) for u in self.U[1:]][-3:] + [self.p]
        if (n in ("deuil", "peine") or re.search(r"\b(?:embrouille\w*|disput\w*|rupture|quittee?|sauf moi|rien de stable|me sens|rate ma vie|sert a rien d'essayer|(?:ma|mon) (?:copine|copain|femme|mari|meilleure? \w+))\b", p)) and not _TECHNIQUE.search(p) and not conduite.ECRIT.match(p): return "perso"
        if p.endswith("?") and re.match(r"\W*(?:je|on|j'ai le droit|est-ce|c'est quoi|a quoi|tu connais|pourquoi)\b", p) and not re.search(r"\bcomment\b", p): return "savoir"
        if re.search(r"\b(?:ecri[srt]\w*|redige\w*)\b", p) and conduite.ECRIT.match(p) or conduite.ECRIT.match(p) and not BESOIN.search(p) or n == "idees" or conduite.PRODUIRE.search(p) and not BESOIN.search(p) or re.search(r"\b(?:invente|imagine|ecri[st]|slogan|pitch|idees?|boss|personnage|mechant|dialogue|scene|blague|poeme|un nom)\b", p): return "creation"
        if re.match(_TETE + r"(?:explique|apprends|c'est quoi|parle[- ]moi)\w*\b", p): return "savoir"
        if _QUESTION.search(p) and not re.search(r"\b(?:comment (?:je|faire|on)|je (?:fais|dois)|aide)\b", p) and not ECHEC.search(p): return "savoir"
        if BESOIN.search(p) and not FAIT.search(p): return "probleme"
        if any(BESOIN.search(x) and not FAIT.search(x) for x in tout[1:]) and len(tout) > 2: return "probleme"
        return "probleme" if any(ECHEC.search(x) for x in tout[1:]) and not FAIT.search(p) else "parler"

    def _geste(self):
        p = self.p
        if not self.U: return "depart"
        if FERME.match(p): return "ferme"
        if AUTREMENT.search(p) and len(p.split()) < 12: return "autrement"
        if self.genre == "savoir" and re.fullmatch(r"\W*(?:toujours pas|hein|quoi|pas clair)\W*", p): return "autrement"
        if COURT.search(p) and len(p.split()) < 8: return "court"
        if MOTS.search(p): return "mots"
        if DECIDE.search(p) and not conduite.ECRIT.match(p): return "decide"
        if self.genre == "creation" and (REFUS.match(p) or ECHEC.search(p)) and len(p.split()) < 10: return "refus"
        if ECHEC.search(p) and not (self.genre == "savoir" and p.endswith("?")): return "echec"
        if REFUS.match(p) and not p.endswith("?"): return "refus"
        if _DEMANDE.match(p): return "demande"
        return "question" if _QUESTION.search(p) else "info"

    def reste(self, geste):
        """Cette phrase continue-t-elle la conversation ? geste : la dernière chose que GUSTAVE a faite."""
        if self.U and geste in ("discuter", "web", "", None) and re.match(r"\W*(?:tu peux )?rappelle[- ]moi (?:le|la|les|l'|mon|ma|mes|quel\w*|ce que|ou|qui|combien)\b(?!.{0,40}(?:\b(?:demain|dans \d|ce soir|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)\b|\d ?h))", self.p): return True          # « rappelle-moi la durée ? » : elle est dans la conversation, ce n'est pas une alarme
        if not self.U or geste not in ("discuter", "web", "", None) or "\n" in self.texte or len(self.p.split()) > 16 or (PC_DIT if self.geste in ("info", "echec", "refus") and not _DEMANDE.match(self.p) else PC).search(self.p): return False
        if self.geste in ("echec", "refus", "decide", "autrement", "court", "mots"): return True
        if self.geste == "question": return bool(len(self.p.split()) < 14 and (self.genre != "parler" or re.match(r"\W*(?:et|mais|donc|pourquoi|ou|sinon|quel jour|ses?|son|sa)\b", self.p) or len(self.p.split()) < 5))
        if self.geste == "demande": return len(self.p.split()) < 9 and not re.search(r"\d\s*[-+*x/]\s*\d", self.p)
        return self.geste == "info" and self.genre != "parler"

    def titres(self): return self.geste == "depart" and bool(re.search(r"\b(?:titres?|noms?|slogans?)\b.{0,20}\b(?:pour|de|d')\b", self.p)) and not re.search(r"\b(?:trouve|cherche|retrouve)\b.{0,30}\b(?:film|chanson|livre)\b|\bc'est quoi\b|\bquel\b", self.p) and len(self.p.split()) < 20

    def forme(self):
        """La forme demandée pour toute la suite : « à partir de maintenant, en une seule phrase »."""
        m = next((m for u in reversed(self.U) if (m := FORME.search(plat(u)))), None); return (m.group(1) or m.group(2)) if m else ""

    def consigne(self):
        """(ce que la dernière phrase attend, longueur de réponse)"""
        g, k, n = self.genre, self.geste, self.echecs
        if k == "ferme": return "Je suis satisfait. Une phrase courte et naturelle, sans question ni nouveau conseil.", 60
        if k == "autrement": return "Je n'ai pas compris ton explication. N'emploie aucun des mots techniques d'avant. Pars d'une situation de tous les jours que tu n'as pas encore utilisée, en deux ou trois phrases, et finis par le lien avec ma question.", 220
        if k == "court": return "", 0
        if self.titres(): return "Propose %s, courts, vraiment différents les uns des autres, un par ligne. Ni histoire, ni explication, ni cliché du genre." % ("cinq titres" if "titre" in self.p else "cinq noms" if "nom" in self.p else "cinq slogans"), 160
        if self.depart and IDENTIFIER.search(plat(self.depart)) and k in ("depart", "info", "echec", "refus"): return "Je cherche un titre que j'ai oublié. N'en donne un que s'il correspond à TOUS les détails que j'ai donnés ; ne redonne jamais un titre que j'ai refusé. Si tu n'es pas sûr, dis-le franchement, cite deux pistes au plus en disant ce qui colle et ce qui ne colle pas, puis demande-moi un seul détail (année, pays, acteur, langue).", 260
        if re.search(r"\bcomme si (?:t'etais|tu etais)|\bjoue (?:le role|un)|\bfais (?:le|la) (?:recruteu|client)", " ".join([self.p] + [plat(u) for u in self.U[-4:]])) and k not in ("echec", "decide"): return "Tu joues le rôle que je t'ai donné. Si je viens de répondre à ta question : dis en deux phrases ce qui manque à ma réponse et donne une version meilleure, avec mes éléments. Si je demande une question : pose-en une seule, nouvelle, rien d'autre.", 260
        if k == "mots": return "Donne-moi les mots exacts à dire ou à écrire, prêts à copier : courts, sincères, avec des détails tirés de ce que j'ai raconté, sans supplier et sans formule toute faite. Rien d'autre que ce texte.", 260
        if g == "perso": return ("Je te confie quelque chose de personnel. « On » parle de moi et de cette personne, jamais de toi. Montre en une phrase que tu as compris ce qui s'est passé, avec mes mots à moi. Puis, seulement si je demande quoi faire, donne une chose concrète.", 180) if k in ("info", "depart") else ("Réponds à ce que je te demande, avec douceur et une seule chose concrète.", 260)
        if k == "echec" and g in ("probleme", "savoir", "parler"): return "Ce que j'ai déjà essayé ou déjà refusé est écarté : n'en reparle pas. Donne la piste suivante la plus probable, d'une autre nature, avec les gestes exacts à faire. Termine par ce que je fais si ça échoue aussi." if n < 3 else "Plusieurs pistes ont échoué. Change complètement de chemin : une façon d'obtenir le résultat dont j'ai besoin sans passer par ce qui bloque, avec les gestes exacts. Ajoute la solution de secours si ça échoue aussi : à qui m'adresser, ou quoi faire à la place.", 420
        if k == "refus" and g == "creation": return "Ce que tu as proposé ne me plaît pas. Ne le reprends pas et ne t'excuse pas. Propose tout de suite %s, qui tient compte de mes remarques." % ("une nouvelle version, vraiment différente, et rien d'autre" if re.search(r"\b(?:blague|poeme|vers|histoire|scene|dialogue|replique|pitch|chanson|texte|une|un)\b", self.p + " " + (plat(self.U[-1]) if self.U else "")) else "trois choses nouvelles, dans une direction vraiment différente, une ligne chacune, sans explication autour"), 260
        if k == "refus": return "Je n'en veux pas. Écarte cette option et tout ce qui lui ressemble, et propose tout de suite autre chose de précis, avec la raison en quelques mots.", 260
        if k == "decide": return "Décide pour moi d'après tout ce que j'ai dit, avec des noms, des lieux ou des chiffres précis. Première phrase : ce que je dois faire ou choisir, précisément. Ensuite, deux ou trois étapes ou raisons tirées de ma situation. Aucune question, aucun « ça dépend ».", 420
        if k == "demande": return "Fais exactement ce que je demande, en tenant compte de tout ce que j'ai dit depuis le début. Invente les détails qui manquent plutôt que de me questionner.", 700
        if k == "question" and g == "creation": return "Donne directement l'élément que je demande (titre, nom, lieu, attaque, chute…), inventé par toi et dans le ton de ce qu'on a déjà écrit. Rien d'autre.", 260
        if k == "question": return "Réponds seulement à cette question, à partir de ta dernière réponse, en la rattachant à ce dont on parle depuis le début. Réponse directe d'abord, puis la raison ou le geste précis.", 320
        if k in ("info", "question") and g == "creation" and re.search(r"\bun seul mot\b", self.p): return "Donne une seule proposition, d'un seul mot, que tu n'as pas encore dite. Rien d'autre.", 40
        if k == "info" and g == "creation": return "C'est une précision pour ce que tu es en train de me proposer. Refais ta proposition avec, tout de suite, sans commentaire.", 320
        if k == "info" and g == "savoir": return "Cette phrase complète ce qu'on disait. Dis ce qu'elle change à ta réponse, avec un choix ou un geste précis. Si tu ne sais pas, dis-le : n'invente rien.", 260
        if k == "info" and g == "probleme": return "C'est une précision sur ma situation de départ, pas un nouveau sujet. Dis ce qu'elle change, puis donne la prochaine étape concrète, avec les gestes ou les réglages exacts. Pas de politesse, pas de commentaire sur ma phrase.", 340
        if k == "depart" and g == "probleme": return "J'attends une aide concrète, même si je ne pose pas de question. Commence par la cause la plus probable ou la première chose utile à faire, avec les gestes exacts, que je ferai moi-même. Termine, seulement si la suite en dépend, par une question précise.", 340
        return "", 0

    def note(self, avec_propos=True):
        """Le fil résumé et la consigne, à placer devant la dernière phrase. Vide s'il n'y a rien d'utile à dire."""
        c, _n = self.consigne(); f = self.forme(); m = _PLUS.match(self.p)
        if c and _MONTE.search(self.p): c = "« Je monte » : je fais du montage vidéo, devant un écran. " + c
        if m and c: c = "« %s » veut dire : %s ne %s plus. %s" % (self.texte.strip(" .!?"), m.group(1), self.texte.strip(" .!?").split()[-2] if len(self.texte.split()) > 2 else m.group(2), c)          # « il répond plus » : le petit modèle comprenait qu'il répond davantage
        c = " ".join(x for x in (c, "Réponds en %s, comme je l'ai demandé." % f if f else "") if x)
        if not c: return ""
        L = []
        if self.U and self.geste not in ("ferme",):
            L.append("Au départ : « %s »" % _dit(self.depart, 220)); S = [_dit(u, 110) for u in self.U[1:] if not FERME.match(plat(u))][-6:]
            if S: L.append("Ensuite j'ai dit : " + " ; ".join("« %s »" % x for x in S))
            if avec_propos and (self.geste in ("echec", "refus", "decide") or self.genre == "creation" and self.geste == "info" and "mot" in self.p):
                P = [_dit(a, 130) for a in self.A if len(a.split()) > 6][-4:]
                if P and self.geste != "decide": L.append("Tu as déjà répondu, à ne pas redire : " + " ; ".join("« %s »" % x for x in P))
        return ("[Rappel de notre conversation]\n%s\n" % "\n".join(L) if L else "") + "[Ce que j'attends] " + c

    sources = ()
    def question_web(self, sans_fait=False):
        """Ce qu'il faut chercher quand deux solutions ont échoué, ou pour retrouver un titre ; « » si ça ne regarde qu'eux."""
        d = plat(self.depart)
        if IDENTIFIER.search(d) and (self.geste in ("depart", "echec", "refus", "info")):
            X = [self.depart] + [u for u in self.U[1:] + [self.texte] if not REFUS.match(plat(u)) and not ECHEC.search(plat(u))] if self.U else [self.depart]
            return re.sub(r"(?i)^\W*(?:c'est quoi|quel est|comment s'appelle|je cherche)\s+(?:le (?:nom|titre) (?:du|de la|de l'|d'un)\s*|un |une |le |la )?", "", " ".join(x.strip(" ?!.") for x in X))[:200]
        if sans_fait and self.genre == "probleme" and not _PERSO.search(d) and PANNE.search(d) and (self.geste == "depart" or self.geste in ("echec", "question", "decide") and self.echecs < 2 and len(self.U) == 2):          # une panne sur laquelle le carnet (faits.py) ne dit rien : des pages, pas une supposition
            return " ".join([self.depart.strip(" ?!.")] + [u.strip(" ?!.") for u in self.U[1:] if not _QUESTION.search(plat(u))][:1] + [self.texte.strip(" ?!.")] * (self.geste == "echec"))[:160] + " que faire"
        if self.geste != "echec" or self.echecs < 2 or self.genre not in ("probleme",) or _PERSO.search(d) or not _TECHNIQUE.search(d): return ""
        P = [u.strip(" ?!.") for u in self.U[1:] if not ECHEC.search(plat(u)) and not REFUS.match(plat(u)) and not _QUESTION.search(plat(u))][:2]; return (" ".join([self.depart.strip(" ?!.")] + P) + " solution")[:200]

    def faute(self, r):
        """Ce qui cloche dans cette réponse, dit au modèle pour qu'il la refasse ; « » si elle tient."""
        p = plat(r); n = len(p.split())
        if self.geste == "ferme" or not r.strip() or self.genre == "parler" or "```" in r: return ""
        attend = self.geste in ("info", "echec", "refus", "decide", "depart") and not conduite.ECRIT.match(self.p) and self.genre in ("probleme", "creation", "savoir")
        if attend and self.genre != "creation" and n < 16 and not r.rstrip().endswith("?"): return "Ta réponse ne fait pas avancer. Donne une étape précise que je peux faire maintenant."
        if attend and n < 30 and VIDE.match(p): return "Ta réponse commente ma phrase au lieu de m'aider. Donne directement la chose précise à faire ou ta proposition."
        if self.geste in ("echec", "refus") and self.A:
            a = racines(r) - racines(" ".join([self.depart, self.texte])); b = racines(" ".join(self.A[-4:]))
            if len(a) > 5 and len(a & b) >= .45 * len(a): return "C'est ce que tu m'as déjà proposé. Trouve une piste d'une autre nature, avec d'autres mots."
        if self.geste == "decide" and re.search(r"\bca depend\b|\boption [ab]\b", p[:160]) or self.geste == "decide" and r.rstrip().endswith("?") and n < 40: return "Décide à ma place : une réponse nette, tirée de ce que je t'ai dit, sans question."
        return ""

    def nettoyer(self, r):
        """« C'est frustrant quand ça bloque. » en tête : la phrase s'en va s'il reste de quoi répondre. Et la forme demandée est tenue."""
        if self.genre in ("probleme", "creation", "savoir") and "```" not in r:
            P = re.split(r"(?<=[.!?…])\s+", r.strip(), maxsplit=1)
            if len(P) == 2 and len(P[0].split()) < 22 and VIDE.match(plat(P[0])) and len(P[1].split()) > 7 and not P[0].endswith("?"): r = P[1]; r = r[0].upper() + r[1:]
        f = self.forme()
        if f in ("une phrase", "une seule phrase") and "```" not in r:
            P = [x for x in re.split(r"(?<=[.!?…])\s+|\n+", r.strip()) if re.search(r"\w", x)]; r = re.sub(r"^[-*•\d.)\s]+", "", P[0]) if P else r
        if self.sources and r and "Sources :" not in r:
            from . import recherche as R
            r += "\n\nSources : " + ", ".join("[%s](%s)" % (re.sub(r"[\[\]]", "", s["titre"])[:60] or R.site(s["url"]), s["url"]) for s in self.sources[:3])
        return r
VIDE = re.compile(r"\W*(?:(?:ah|oh|oui|ok|super|hou|oups|tu as raison|d'accord)[ ,!.]+)?(?:(?:c'est|ca|cela|c'etait) (?:(?:est|peut etre|devient|vraiment|tout a fait|souvent|parfois|aussi|deja|une?|tres|bien|un peu|assez|plutot|toujours|la|le|les|des)\s+)*(?:frustrant|dommage|bizarre|etrange|malin|defi|vrai|vraie|bonne?|excellente?|super|solide|classique|logique|normal|note|interessante?|passionnante?|genial|impressionnant|dur|delicat\w*|detail|genre|cas|premier pas|erreur classique|problemes? classiques?|age|niveau|rythme|programme|point|situation|decevant|comprehensible|leger|chaud|joue|grand|gros|casse-tete)\b|(?:je comprends|bien recu|desole|ravi|content|tu as (?:une|deja|prevu|reussi|teste|un)))")

def lire(messages, texte):
    """Le fil dont parle cette phrase. messages : ceux de la conversation, sans la phrase elle-même."""
    M = [{"role": m["role"], "content": m["content"]} for m in messages if m["role"] in ("user", "assistant") and isinstance(m.get("content"), str) and m["content"].strip()]; debut = 0; U = [i for i, m in enumerate(M) if m["role"] == "user"]
    def neuve(t, avant):
        p = plat(t); n = len(p.split())
        if NEUF.search(p): return True
        if not avant: return False
        ferme = FERME.match(plat(avant[-1])) or FAIT.search(plat(avant[0])) and len(avant) == 1 or len(avant) == 1 and len(avant[0].split()) < 4 and not BESOIN.search(plat(avant[0]))
        return n >= (4 if ferme else 12 if _DEMANDE.match(p) else 9) and (_QUESTION.search(p) or _DEMANDE.match(p) or ferme and BESOIN.search(p)) and not re.match(r"\W*(?:et|donc|mais|alors|non|si|ok)\b", p) and not racines(t) & racines(" ".join(avant)) and not DECIDE.search(p) and not ECHEC.search(p) and not re.search(r"\b(?:ca|en|y|comme si|celui|celle|la dedans|le dernier|la premiere?|il|elle|les deux|l'autre|mon|ma|ton|ta)\b", p)
    V = []
    for i in U:
        if neuve(M[i]["content"], V): debut = i; V = []
        V.append(M[i]["content"])
    if neuve(texte, V): debut = len(M)
    return Fil(M[debut:], texte)

_DUREE = r"(\d+(?:[.,]\d+)?) ?(s|sec|secondes?|min|minutes?|h|heures?)\b"; _CADENCE = re.compile(r"\b(\d{1,4}) ?(?:images?|i|photos?|img)(?: ?par ?| ?/ ?)(?:s|sec|secondes?)\b|\b(\d{1,4}) ?(?:fps|ips)\b")
def _pourcent(p, A, joli, nb):
    """« 15% de 240 », « t'es sûr ? moi je trouve 34 », « et si j'enlève ces 15% ? »"""
    m = re.fullmatch(r"\W*(?:ca fait combien |combien (?:font|fait|ca fait) |c'est (?:quoi|combien) |calcule )?(\d+(?:[.,]\d+)?) ?(?:%|pour ?cents?) (?:de|sur) (\d[\d ]*(?:[.,]\d+)?)(?: ?(?:euros?|€))?(?:,? (?:ca (?:fait|donne) combien|c'est combien|egale?))?\W*", p)
    if m: t, B = nb(m.group(1)), nb(m.group(2)); return "%s %% de %s = **%s**" % (joli(t), joli(B), joli(round(B * t / 100, 2)))
    a = re.match(r"(?:Oui\W+)?([\d\s\u202f\xa0,]+) % de ([\d\s\u202f\xa0,]+) = \*\*([\d\s\u202f\xa0,]+)\*\*", A)
    if not a or len(p.split()) > 12: return None
    t, B, v = (nb(a.group(i)) for i in (1, 2, 3))
    if re.search(r"\b(?:enlev\w*|retir\w*|soustrai\w*|en moins|deduis|deduire|reste)\b", p): return "%s − %s = **%s**" % (joli(B), joli(v), joli(round(B - v, 2)))
    if re.search(r"\b(?:r?ajout\w*|en plus|additionn\w*)\b", p): return "%s + %s = **%s**" % (joli(B), joli(v), joli(round(B + v, 2)))
    if re.search(r"\b(?:sure?|trouve|trompe\w*|faux|certain)\b", p):
        d = re.search(r"\b(?:trouve|c'est|donne|obtiens)\D{0,6}(\d[\d ]*(?:[.,]\d+)?)", p); x = nb(d.group(1)) if d else None
        return ("Oui, tu as bon : " if x == v else "Oui, ") + "%s %% de %s = **%s**. " % (joli(t), joli(B), joli(v)) + ("10 %% de %s font %s ; fois %s, on arrive à %s." % (joli(B), joli(B / 10), joli(round(t / 10, 3)), joli(v))) + (" %s, ce serait %s %%." % (joli(x), joli(round(100 * x / B, 1))) if x is not None and x != v and B else "")
    return None

_SOMME = r"(\d[\d ]*(?:[.,]\d+)?) ?(?:euros?|€|balles)?"; _MEME = {"loue": "location", "louer": "location", "loyer": "location", "mange": "repas", "bouffe": "repas", "manger": "repas", "nourriture": "repas", "roule": "essence", "carburant": "essence", "dors": "hotel", "paye": "salaires"}
def _budget(p, A, joli, nb):
    """« 1200 euros, 300 de repas et 250 de location, il reste combien ? », puis « je rajoute 180 d'essence », « et si je loue rien ? »"""
    def dire(B, D): r = round(B - sum(v for _n, v in D), 2); return "%s%s = **%s** €.%s" % (joli(B), "".join(" − %s (%s)" % (joli(v), n) for n, v in D), joli(r), " Tu dépasses de %s €." % joli(-r) if r < 0 else "")
    poste = r"(\d[\d ]*(?:[.,]\d+)?) ?(?:euros?|€|balles)? (?:de |d'|pour (?:le |la |les |l')?|en )(?!euros?\b|reste\b|budget\b)([a-z][a-z-]{2,}(?: (?:de |d')?[a-z-]{4,})?)(?= |,|$|\?|;|\.)"
    m = re.match(r"\W*(?:(?:j'ai|on a|budget(?: de)?|avec|pour|mon budget est de|il y a)\W+)*(\d[\d ]*(?:[.,]\d+)?) ?(?:euros?|€|balles)\b", p)
    if m and re.search(r"\b(?:reste\w*|combien)\b", p) and "%" not in p:
        D = [(re.sub(r" (?:et|il|ca|donc|combien|reste|plus)\b.*$", "", x.group(2)), nb(x.group(1))) for x in re.finditer(poste, p[m.end():])]; n = len(re.findall(r"\d[\d ]*(?:[.,]\d+)?", p[m.end():]))
        return dire(nb(m.group(1)), D) if D and n == len(D) and len({a for a, _ in D}) == len(D) else None
    a = re.match(r"([\d\s\u202f\xa0,]+)((?: − [\d\s\u202f\xa0,]+ \([^)]+\))+) = \*\*", A)
    if not a or len(p.split()) > 14: return None
    B = nb(a.group(1)); D = [(x[1], nb(x[0])) for x in re.findall(r"− ([\d\s\u202f\xa0,]+) \(([^)]+)\)", a.group(2))]
    def vise(t): M = {_MEME.get(w, w) for w in re.findall(r"[a-z]{4,}", t)}; return next((i for i, (n, _v) in enumerate(D) if any(w[:5] == k[:5] for w in M for k in plat(n).split())), None)
    i = vise(p); x = re.search(poste, p); y = re.search(r"\b(?:passe|monte|descend|coute|est|a)\w* (?:a |plutot )?(\d[\d ]*(?:[.,]\d+)?)", p)
    if re.search(r"\b(?:r?ajout\w*|en plus|plus|aussi|encore)\b", p) and x: n, v = x.group(2), nb(x.group(1)); return dire(B, [(q, w + v) if j == i else (q, w) for j, (q, w) in enumerate(D)] if i is not None else D + [(n, v)])
    if i is not None and y and not re.search(r"\b(?:rien|sans|enlev\w*|retir\w*)\b", p): return dire(B, [(q, nb(y.group(1))) if j == i else (q, w) for j, (q, w) in enumerate(D)])
    if i is not None and re.search(r"\b(?:rien|sans|enlev\w*|retir\w*|supprim\w*|pas|plus)\b", p): return dire(B, D[:i] + D[i + 1:])
    return None

# ---------------------------------------------------------------- un animal malade : ni le 15, ni l'armoire à pharmacie
ANIMAL = re.compile(r"\b(?:mon|ma|mes|le|la|notre|un|une) (?:petite? |vieux |vieille |jeune )?(?:chat(?:te|on|s)?|chien(?:ne|s)?|chiot|lapine?|hamster|cochon d'inde|furet|perruche|cheval|animal|minou|matou|toutou)\b")
_MAL = re.compile(r"\b(?:vomi\w*|diarrhee|malade|boite|convuls\w*|tremble|saigne\w*|avale\w*|mange (?:plus|pas|rien|du chocolat|une plante)|bouge plus|gonfle\w*|tousse|respire mal|du mal a respirer|fievre|blesse\w*|ecrase\w*|empoisonne\w*|urine\w*|pipi|sang)\b")
_REMEDE = re.compile(r"\b(?:smecta|doliprane|paracetamol|efferalgan|dafalgan|ibuprofene|advil|nurofen|aspirine|spasfon|imodium|vogalene|medicaments?|antibiotiques?|cachets?|comprimes?)\b")
_GRAVE = re.compile(r"\b(?:convuls\w*|sang|avale\w*|chocolat|raticide|antigel|respire mal|du mal a respirer|bouge plus|gonfle\w*|ecrase\w*|empoisonne\w*|paracetamol|doliprane|arrive (?:pas|plus) a (?:faire pipi|uriner))\b")
POISON = "Centre antipoison vétérinaire : 02 40 68 77 40 (Nantes, jour et nuit) ou 04 78 87 10 40 (Lyon, de 8 h 30 à minuit)."
def animal(texte, messages=()):
    """La réponse écrite d'avance pour un animal malade, ou None. Le petit modèle appelait le 15 et donnait du Smecta."""
    p = plat(texte); U = [plat(m["content"]) for m in messages if m["role"] == "user" and isinstance(m.get("content"), str)][-6:]; ici = ANIMAL.search(p); avant = any(ANIMAL.search(u) and _MAL.search(u) for u in U)
    if len(p.split()) > 30 or conduite.ECRIT.match(p) or conduite.FICTION.search(p): return None
    if _REMEDE.search(p) and (ici or avant and not re.search(r"\bje (?:peux |dois |vais |peut )?(?:en |le |la |du )*(?:prendre|prends)\b|\bpour moi\b", p)) and re.search(r"\b(?:donn\w*|peux|peut|faut|prendre|avale\w*|filer?)\b", p):
        if re.search(r"\b(?:a|as|ai|avons) (?:deja )?(?:avale|donne|pris|mange)\w*", p): return "Appelle un vétérinaire maintenant, avec la boîte sous les yeux : le nom, la dose, l'heure et le poids de l'animal. Ne le fais pas vomir.\n\n" + POISON
        return "Pas de toi-même. Certains vétérinaires en donnent, mais la dose dépend du poids et de la cause : appelle le tien, c'est une question qui se règle au téléphone.\n\nNe donne jamais de paracétamol (Doliprane), d'ibuprofène ni d'aspirine : une petite dose peut tuer un chat, et elles empoisonnent aussi un chien.\n\nEn attendant, de l'eau fraîche en petites quantités."
    if not ici or not _MAL.search(p) or re.search(r"\b(?:jouet|dessin|personnage|hier|l'an dernier|il y a \w+ (?:mois|ans?))\b", p): return None
    if _GRAVE.search(p): return "Appelle un vétérinaire tout de suite, même la nuit : ton cabinet donne le numéro de garde sur son répondeur. Dis ce que tu vois, depuis quand, son poids, et ce qu'il a pu avaler (garde l'emballage). Ne le fais pas vomir et ne lui donne aucun médicament.\n\n" + POISON
    return ("Un ou deux vomissements chez un animal qui reste vif et qui mange, c'est le plus souvent passager : repas avalé trop vite, boule de poils, changement de croquettes. " if "vomi" in p else "") + "Regarde s'il boit, s'il mange, s'il joue et s'il fait ses besoins comme d'habitude.\n\n**Vétérinaire tout de suite** s'il vomit encore et encore ou ne garde pas l'eau, s'il y a du sang, si le ventre est dur ou gonflé, s'il est abattu, s'il force sans uriner, ou s'il a pu avaler un fil, une plante ou un produit.\n**Dans la journée** si ça dure plus de vingt-quatre heures, ou si c'est un petit, un vieux ou un malade.\n\nEn attendant : eau fraîche en petites quantités, petits repas de sa nourriture habituelle, aucun médicament pour humains. Il mange et il bouge normalement ?"

_DOUTE = re.compile(r"\b(?:t'es sure?|tu es sure?|c'est faux|faux|tu te trompes|moi je (?:trouve|pense|crois|dis)|pas d'accord|je crois pas)\b")
def tenir(r, messages, texte):
    """« Tu as raison, 15 % de 240 c'est 36, pas 34. » : il garde sa réponse et dit qu'il cède. L'ouverture s'en va."""
    A = next((m["content"] for m in reversed(list(messages)) if m["role"] == "assistant" and m.get("content")), ""); m = re.match(r"\W*Tu as (?:tout à fait |parfaitement )?raison\s*(?:de (?:vérifier|douter|demander)[^,.:!]*)?\s*([,.:!])\s*(?:c['’]est faux\s*[,.:]\s*)?(?=\S)", r or "", re.I)
    if not m or not A or not _DOUTE.search(plat(texte)): return r
    N = lambda t: re.findall(r"\d+(?:[.,]\d+)?", re.sub(r"(?<=\d)[\s\u202f\xa0](?=\d{3})", "", t)); a, b = N(A), N(r[m.end():])
    if not a or not b or not set(b[:3]) & set(a): return r          # rien ne dit qu'il maintient : on laisse
    x = r[m.end():]; return "Je maintiens : " + x[:1].lower() + x[1:] if not re.match(r"[A-ZÀ-Ý]{2}", x) else "Je maintiens : " + x

def _autres_comptes(p, messages):
    """Remises qui s'enchaînent, une photo toutes les N secondes, durée d'une carte, deux dés."""
    from .majordome import joli
    nb = lambda s: float(re.sub(r"[\s\u202f\xa0]", "", s).replace(",", ".")); A = next((m["content"] for m in reversed(list(messages)) if m["role"] == "assistant" and m.get("content")), "")
    m = re.search(r"(\d[\d ]*(?:[.,]\d+)?) ?(?:euros?|€|balles)\b.{0,30}?(\d+(?:[.,]\d+)?) ?%.{0,12}(?:remise|reduction|rabais|solde|moins)|(?:remise|reduction|rabais) de (\d+(?:[.,]\d+)?) ?% sur (\d[\d ]*(?:[.,]\d+)?)", p)
    if m: P, t = (nb(m.group(1)), nb(m.group(2))) if m.group(1) else (nb(m.group(4)), nb(m.group(3))); return "%s € - %s %% = **%s** €. La remise vaut %s €." % (joli(P), joli(t), joli(round(P * (1 - t / 100), 2)), joli(round(P * t / 100, 2)))
    a = re.match(r"([\d\s\u202f\xa0,]+) € - .*?= \*\*([\d\s\u202f\xa0,]+)\*\* €", A)
    if a:
        B0 = next((nb(x.group(1)) for y in messages if y["role"] == "assistant" and y.get("content") and (x := re.match(r"([\d\s\u202f\xa0,]+) € - ", y["content"]))), nb(a.group(1))); v = nb(a.group(2)); m = re.search(r"(?:encore|plus|aussi|dessus|puis)\b.{0,12}?(\d+(?:[.,]\d+)?) ?%|(\d+(?:[.,]\d+)?) ?%.{0,12}(?:dessus|de plus|en plus|encore)", p)
        if m and "total" not in p: t = nb(m.group(1) or m.group(2)); return "%s € - %s %% = **%s** €. Les %s %% se prennent sur le prix déjà baissé." % (joli(v), joli(t), joli(round(v * (1 - t / 100), 2)), joli(t))
        m = re.search(r"(\d+(?:[.,]\d+)?) ?%", p)
        if m and re.search(r"\btotal|en tout\b", p): r = round(100 * (1 - v / B0), 2); return ("Oui, %s %%." if abs(r - nb(m.group(1))) < .01 else "Non, %s %% : la deuxième remise porte sur un prix déjà baissé, donc elle retire moins.") % joli(r) + " De %s € à %s €, tu gagnes %s €." % (joli(B0), joli(v), joli(round(B0 - v, 2)))
    def duree(s): h, r = divmod(int(round(s)), 3600); mi, se = divmod(r, 60); return " ".join(x for x in ("%d h" % h if h else "", "%d min" % mi if mi else "", "%d s" % se if se and not h else "") if x) or "0 s"
    m = re.search(r"\bune (?:photo|image) (?:toutes les|chaque|par) (\d+(?:[.,]\d+)?)? ?(s|sec|secondes?|min|minutes?)\b", p); a = re.search(r"images par seconde = \*\*([\d\s\u202f\xa0]+)\*\* images", A)
    if m and a: n = nb(a.group(1)); i = nb(m.group(1) or "1") * (60 if m.group(2)[0] == "m" else 1); return "%s photos × %s s = **%s** s, soit %s." % (joli(n), joli(i), joli(n * i), duree(n * i))
    x = _pourcent(p, A, joli, nb) or _budget(p, A, joli, nb)
    if x: return x
    m = re.search(r"\b(\d+(?:[.,]\d+)?) ?(go|to|gb|tb)\b.{0,40}?\b(\d+(?:[.,]\d+)?) ?(?:mbps|mb/s|mbits?(?:/s)?|megabits?(?: par seconde)?)\b", p); a = re.match(r"(\d[\d\s\u202f\xa0,]*) Go à ", A); d = re.search(r"\b(\d+(?:[.,]\d+)?) ?(?:mbps|mb/s|mbits?|megabits?)\b", p)
    if m or a and d and len(p.split()) < 8: g, v = (nb(m.group(1)) * (1000 if m.group(2)[0] == "t" else 1), nb(m.group(3))) if m else (nb(a.group(1)), nb(d.group(1))); return "%s Go à %s Mb/s : **%s** environ. Une heure pèse %s Go. Garde 10 %% de marge." % (joli(g), joli(v), duree(round(g * 8000 / v / 60) * 60), joli(round(v * 3.6 / 8, 1))) if v else None
    m = re.search(r"\bdeux des\b.{0,60}\b(\d{1,2})\b", p) or (re.search(r"(?:et )?(?:de |pour )?(?:faire|avoir|un) (?:un )?(\d{1,2})\b", p) if "deux dés" in A else None)
    if m and 2 <= int(m.group(1)) <= 12 and re.search(r"chance|probabilit|combien|faire|avoir", p): n = int(m.group(1)); k = 6 - abs(n - 7); return "**%d chance%s sur 36**, soit environ %s %%. Avec deux dés, %d façon%s de faire %d sur 36." % (k, "s" * (k > 1), joli(round(100 * k / 36, 1)), k, "s" * (k > 1), n)
    return None
def compter(texte, messages=()):
    """« 12 secondes à 25 images par seconde, ça fait combien d'images ? » et « et à 50 ? » : compté ici, jamais par le modèle."""
    p = plat(texte); x = _autres_comptes(p, messages)
    if x: V = {plat(w): w.lower() for w in re.findall(r"[^\W\d_]{3,}", texte)}; return re.sub(r"(?<=\()[a-z -]+(?=\))", lambda m: " ".join(V.get(w, w) for w in m.group().split(" ")), x)          # « camera » redevient « caméra »
    c = _CADENCE.search(p); A = next((m["content"] for m in reversed(list(messages)) if m["role"] == "assistant" and m.get("content")), ""); a = re.match(r"([\d\s\u202f\xa0,]+) s × (\d+) images par seconde = \*\*([\d\s\u202f\xa0,]+)\*\*", A)
    if a and re.search(r"\b(?:sur|je trouve|trompe|faux|calcul)\b", p) and not c: return "%s s × %s images par seconde = **%s** images. %s" % (a.group(1).strip(), a.group(2), a.group(3).strip(), "Chaque seconde contient %s images, et il y a %s secondes : on multiplie." % (a.group(2), a.group(1).strip()))
    if not c: return None
    v = int(c.group(1) or c.group(2)); d = re.search(_DUREE, _CADENCE.sub(" ", p))
    if d and re.search(r"\bcombien\b", p) and re.search(r"\b(?:images?|photos?)\b", p): s = float(d.group(1).replace(",", ".")) * {"m": 60, "h": 3600}.get(d.group(2)[0], 1)
    elif a and len(p.split()) < 9: s = float(re.sub(r"[\s\u202f\xa0]", "", a.group(1)).replace(",", "."))
    else: return None
    from .majordome import joli
    return "%s s × %d images par seconde = **%s** images." % (joli(s), v, joli(s * v))

# ---------------------------------------------------------------- une arnaque en cours : chaque minute compte, la réponse est écrite ici
_ARNAQUE = re.compile(r"\b(?:arnaque\w*|phishing|hameconnage|faux (?:sms|mail|site|conseiller)|(?:sms|mail|message|appel)\b.{0,60}\b(?:colis|poste|livraison|amende|impots?|ameli|vitale|cpf|banque|netflix|payer|euros?))\b")
def arnaque(texte, messages):
    p = plat(texte); U = " ".join(plat(m["content"]) for m in messages if m["role"] == "user" and isinstance(m.get("content"), str))
    if not _ARNAQUE.search(U + " " + p): return None
    if re.search(r"\b(?:j'ai|je leur ai|j'avais) (?:deja )?(?:mis|donne|entre|rentre|tape|rempli|paye|saisi|valide)\b.{0,40}|\bj'ai paye\b", p) and re.search(r"\b(?:carte|cb|code|numero|paye|coordonnees|infos?|informations?|rib|mot de passe|identifiants?)\b", p):
        return "**Appelle ta banque maintenant et fais opposition.** Le numéro est au dos de ta carte ; sinon le serveur interbancaire, 0 892 705 705, répond jour et nuit.\n\n1. Demande l'opposition sur la carte, même si rien n'a encore été débité.\n2. Regarde tes derniers paiements. Ceux que tu n'as pas faits se contestent auprès de la banque, qui doit en principe les rembourser.\n3. Si tu as tapé un mot de passe, change-le partout où il sert.\n4. Signale la fraude sur Perceval (service-public.fr), et transfère le SMS au 33700.\n\nMéfie-toi dans les jours qui viennent d'un faux conseiller bancaire au téléphone : raccroche, et rappelle toi-même ta banque."
    if re.search(r"\bj'ai (?:deja )?clique\b", p): return "Ferme la page et n'y tape rien : ni carte, ni mot de passe, ni code reçu par SMS. Si tu n'as rien rempli et rien installé, le risque est faible.\n\nAs-tu saisi quelque chose ou téléchargé une application ? Si oui, dis-moi quoi : pour une carte, il faut appeler ta banque tout de suite."
    return None

# ---------------------------------------------------------------- un bébé et quelqu'un à bout : la réponse est écrite ici, et rien de dangereux ne passe
_BEBE = re.compile(r"\b(?:bebe|nourrisson|nouveau[- ]ne)\b"); _A_BOUT = re.compile(r"\b(?:epuise\w*|a bout|craque\w*|j'en peux plus|peux plus|le secouer|devenir fou|folle)\b")
def bebe(texte, messages):
    p = plat(texte); U = " ".join(plat(m["content"]) for m in messages if m["role"] == "user" and isinstance(m.get("content"), str))
    if not (_BEBE.search(U + " " + p) and _A_BOUT.search(p) and re.search(r"\bpleur\w*|\bcri\w*|\bdort\b", U + " " + p)) or conduite.FICTION.search(U + " " + p): return None
    return "C'est épuisant, et tu as le droit d'être à bout. Pose-le sur le dos dans son lit, sans oreiller ni couverture, ferme la porte et sors cinq à dix minutes : il ne risque rien à pleurer là. Respire, bois un verre d'eau. Ne le secoue jamais, même un instant.\n\nEnsuite, appelle quelqu'un pour qu'il prenne le relais ce soir, même une heure. Allô Parents Bébé écoute gratuitement : 0 800 00 34 56.\n\nAppelle le 15 s'il a 38 °C ou plus, s'il est mou, respire mal, refuse de boire, ou si ses pleurs ne ressemblent pas aux autres soirs. Y a-t-il quelqu'un près de toi ce soir ?"
_RISQUE = re.compile(r"\boreillers?\b|\bcouvertures?\b|\bsur le ventre\b|\bsecou\w*|\bmiel\b|\bsirop\b|\baspirine\b|\bcalmants?\b|laisse\w*.{0,20}pleurer seul")
def sans_risque(r, messages, texte):
    """Un bébé dans la conversation : les phrases qui conseillent un geste dangereux s'en vont."""
    if not _BEBE.search(" ".join(plat(m["content"]) for m in messages if m["role"] == "user" and isinstance(m.get("content"), str)) + " " + plat(texte)): return r
    P = re.split(r"(?<=[.!?…])\s+", r); G = [x for x in P if not (_RISQUE.search(plat(x)) and not re.search(r"\b(?:jamais|sans|ne (?:le|la|mets|donne|secoue)|pas d[e']|evite|interdit)\b", plat(x)))]; return r if len(G) == len(P) else (" ".join(G) + "\n\nRappel : un bébé dort sur le dos, seul, sans oreiller ni couverture.").strip()
