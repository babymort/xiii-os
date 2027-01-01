# OS XIII — passage commenté, texte corrigé ailleurs et compte rendu de réunion, par de vrais petits modèles. Rien n'échoue : tout est affiché pour être relu.
#   python3 tests/causerie_travail.py [--palier mini|leger]        Application développée par Matthieu Lamotte.
import os, runpy, time
g = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "causerie.py"), run_name="causerie"); globals().update({k: v for k, v in g.items() if not k.startswith("__")})
from xiii import ecrire_partout as EP, passage as PS, regard as V, reunion as RE
T = "Le tournage commence lundi à huit heures devant la gare. Nous serons dans l'obligation de procéder à une vérification préalable de l'ensemble du matériel, compte tenu du fait que la pluie est susceptible de survenir. Chacun vient avec un vêtement chaud."
Q = [("Nous serons dans l'obligation de procéder à une vérification préalable de l'ensemble du matériel, compte tenu du fait que la pluie est susceptible de survenir.", "Plus court"), ("lundi à huit heures", "mardi à 9 h"), ("Chacun vient avec un vêtement chaud.", "vouvoie, et ajoute qu'il faut aussi des bottes"), ("Le tournage commence", "en anglais")]
E_ = [("corriger", "Bonjour Léa, je t'envoi le devi demain, il manque juste les prix des lumière que Karim doit me donné."), ("reformuler", "on a pas pu finir le montage car le disque a planté, on refait tout demain"), ("court", "Je me permets de revenir vers vous afin de savoir si vous avez eu l'occasion de prendre connaissance du devis que je vous ai transmis la semaine dernière."), ("poli", "Envoie-moi le fichier ce soir, j'attends depuis trois jours."), ("anglais", "Le tournage est reporté à jeudi à cause de la pluie.")]
R = [(0, "Bon, on est tous là. Ordre du jour, le tournage du kiosque et le budget lumière."), (22, "Alors pour la date, on avait dit le dix ou le douze mars. Le dix, Karim n'est pas libre. Donc on part sur le douze, c'est validé pour tout le monde ? Oui. Oui. Parfait."),
     (58, "Léa, tu peux réserver la caméra, la FX3, avant vendredi ? Oui je m'en occupe, j'appelle le loueur demain matin."), (90, "Et la lumière, on a mille deux cents euros. Karim propose deux panneaux LED. Ça rentre ? À peu près, il faut que je demande un devis. Ok Karim, tu demandes le devis."),
     (131, "S'il pleut on fait quoi ? On pourrait louer une tente, ou décaler. Je ne sais pas, on en reparle la semaine prochaine."), (160, "Ah et il faut l'autorisation de la mairie. Je croyais que c'était fait. Non, pas encore. Bon, je m'en charge cette semaine. Merci. Voilà, à lundi.")]
if __name__ == "__main__":
    pr = moteur(); G.chauffer(); G.regler(renfort="non"); monde()
    try:
        for c, q in Q: t = time.time(); print("\nPASSAGE  %s\nREMARQUE %s\nREND     %s (%.0f s)" % (c, q, (lambda: PS.reecrire(PS._dialogue(None), c, q, T[:T.index(c)], T[T.index(c) + len(c):]))(), time.time() - t), flush=True)
        for k, x in E_:
            V._vue[0] = V.Vue("Courriel", b"x", 1); V._vue[0].lu = {"texte": "", "choisi": x}; t = time.time(); print("\n%-9s%s\nREND     %s (%.0f s)" % (k.upper(), x, EP.preparer({"geste": k})["texte"], time.time() - t), flush=True)
        t = time.time(); B = RE.compte_rendu(PS._dialogue(None), R); print("\nRÉUNION (%.0f s)\n%s" % (time.time() - t, RE.ecrire("Kiosque", B, 180)), flush=True)
    except Exception as e: print("!! %r" % e)
    finally: G.arreter(pr)
