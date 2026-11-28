/* SPDX-License-Identifier: GPL-2.0-only */
/*
 * labwc-XIII — ajouts d'OS XIII au gestionnaire de fenêtres labwc (Matthieu Lamotte) :
 *   animations des fenêtres (ouverture, réduction), cadre de couleur autour des fenêtres « toujours au premier plan »,
 *   secouer une fenêtre pour réduire les autres (comme Aero Shake), survol du bouton Agrandir = dispositions (Windows 11).
 * Réglages dans rc.xml : <xiii><animations>yes</animations><animationDuration>200</animationDuration>
 *   <ontopFrame>yes</ontopFrame><ontopColor>#f0b378</ontopColor><shake>yes</shake>
 *   <maximizeHoverCommand>xiii-ctl dispositions</maximizeHoverCommand></xiii>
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
void xiii_couleur(const char *hex, float *rgba);

#endif
