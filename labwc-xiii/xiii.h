/* SPDX-License-Identifier: GPL-2.0-only */
/*
 * labwc-XIII — ajouts d'OS XIII au gestionnaire de fenêtres labwc (Matthieu Lamotte) :
 *   animations des fenêtres (ouverture, réduction), cadre de couleur autour des fenêtres « toujours au premier plan »,
 *   secouer une fenêtre pour réduire les autres (comme Aero Shake), survol du bouton Agrandir = dispositions (Windows 11).
 * Réglages dans rc.xml : <xiii><animations>yes</animations><animationDuration>200</animationDuration>
 *   <ontopFrame>yes</ontopFrame><ontopColor>#f0b378</ontopColor><shake>yes</shake>
 *   <maximizeHoverCommand>xiii-ctl dispositions</maximizeHoverCommand><snapGroups>yes</snapGroups>
 *   <desktopsPrimaryOnly>yes</desktopsPrimaryOnly><desktopsPerOutput>yes</desktopsPerOutput>
 *   <rememberPlaces>yes</rememberPlaces></xiii>
 * La Scène (Stage Manager) : écrire 1 ou 0 dans $XDG_RUNTIME_DIR/xiii-scene puis envoyer SIGUSR1 à labwc.
 */
#ifndef LABWC_XIII_H
#define LABWC_XIII_H
#include <stdbool.h>
#include <stdint.h>

struct view;
struct ssd;

void xiii_anim_ouverture(struct view *view);
bool xiii_anim_reduction(struct view *view);      /* true : la réduction se fera à la fin de l'animation */
void xiii_view_detruite(struct view *view);
void xiii_view_oubliee(struct view *view);         /* appelé par view_destroy() */
void xiii_cadre_maj(struct view *view);
void xiii_secouer(struct view *view, double x, uint32_t time_msec);
void xiii_secouer_reset(void);
void xiii_survol_bouton(struct view *view, int type_bouton);   /* type_bouton : enum ssd_part_type, 0 = aucun */
/* xiii-bureau.c : groupes d'ancrage, Scène (Stage Manager), bureaux sur l'écran principal seulement */
void xiii_ancrage(struct view *view);              /* fin de view_snap_to_edge / view_snap_to_region */
void xiii_restauration(struct view *view);         /* début de view_minimize(view, false) */
void xiii_focus(struct view *view, bool raise);    /* fin de desktop_focus_view() */
void xiii_ecran_maj(struct view *view);            /* view_moved(), affichage */
void xiii_bureau_oubliee(struct view *view);       /* view_destroy() */
void xiii_accroches_reduire(struct view *view, bool reduire);   /* début de view_minimize() */
struct server;
void xiii_bureau_init(struct server *server);      /* server_init(), avec les signaux de labwc */
struct workspace;
struct workspace *xiii_ancre_bureau(struct server *server, struct view *view);              /* action.c : bureaux par écran */
bool xiii_bureau_action(struct server *server, struct view *view, struct workspace *cible, bool envoyer);
void xiii_place_retrouver(struct view *view);      /* view_impl_map(), avant l'animation : la fenêtre revient où on l'avait laissée */
bool xiii_vue_cachee(struct view *view);                                                    /* view_is_focusable() */
void xiii_couleur(const char *hex, float *rgba);

#endif
