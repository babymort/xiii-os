# OS XIII — des cartes dans la réponse (GL14) : un quiz à toucher, des fiches à retourner, un petit graphique. Le modèle écrit un bloc simple, la page le dessine (cartes.js).
#   pour(texte)     la forme à donner au bloc, seulement quand la demande en veut un : les autres réponses n'en portent pas le poids
# Application développée par Matthieu Lamotte.
import re
from .francais import plat

FORMES = (
    (r"\bquiz+\b|\bqcm\b|questionnaire (?:a choix|pour (?:reviser|m'entrainer))|interroge[- ]moi", "Écris le quiz dans un bloc de code nommé quiz, cinq questions sauf demande contraire. Pour chaque question : une ligne « ? la question », puis deux à quatre réponses, une par ligne, « + » devant la bonne (une seule) et « - » devant les autres, puis une ligne « > » qui explique en une phrase. Exemple :\n```quiz\n? Combien d'images par seconde au cinéma ?\n- 30\n+ 24\n- 50\n> C'est la cadence des salles depuis le parlant.\n```"),
    (r"\b(?:fiches?|cartes?) (?:de |pour )?(?:revision|reviser|memo\w*|apprendre)|flash ?cards?|cartes? memoire a apprendre", "Écris les fiches dans un bloc de code nommé fiches, une par ligne : la question, « :: », puis la réponse, courte. Exemple :\n```fiches\nOuverture f/1,4 :: Beaucoup de lumière, peu de netteté en profondeur\n```"),
    (r"\b(?:graphique|diagramme en barres?|histogramme|courbe)s?\b", "Si tu as les chiffres et qu'il y en a vingt au plus, dessine-les dans un bloc de code nommé graphique : le titre, puis une valeur par ligne, « nom : nombre unité ». Écris « courbe » seul sur la première ligne si c'est une évolution dans le temps. N'invente aucun chiffre. Exemple :\n```graphique\nDépenses de mars\nLocation : 1200 €\nDécor : 450 €\n```"))
ECRIRE = re.compile(r"\b(?:page|site|fichier|excel|xlsx|tableur|pdf|word|powerpoint|diapo\w*|matplotlib|python|code|lis|analyse|explique)\b|\.(?:csv|xlsx|png|py)\b")
def pour(texte):
    p = plat(texte)
    return "" if len(p) > 1500 or ECRIRE.search(p) else next((f for m, f in FORMES if re.search(m, p)), "")
