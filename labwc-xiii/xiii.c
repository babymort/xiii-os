// SPDX-License-Identifier: GPL-2.0-only
/*
 * labwc-XIII — ajouts d'OS XIII (Matthieu Lamotte), voir xiii.h.
 * Tout est réglable et désactivable dans rc.xml (<xiii>…</xiii>) ; sans ces réglages, labwc se comporte comme d'habitude
 * à part les animations, actives par défaut.
 */
#include <assert.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <wayland-server-core.h>
#include <wlr/types/wlr_scene.h>
#include "common/border.h"
#include "common/spawn.h"
#include "config/rcxml.h"
#include "labwc.h"
#include "ssd.h"
#include "view.h"
#include "xiii.h"

/* ------------------------------------------------------------------ outils */
void
xiii_couleur(const char *hex, float *rgba)
{
	unsigned int r = 0xf0, g = 0xb3, b = 0x78, a = 0xff;
	if (hex && hex[0] == '#') {
		size_t n = strlen(hex);
		if (n >= 7) {
			sscanf(hex + 1, "%02x%02x%02x", &r, &g, &b);
		}
		if (n >= 9) {
			sscanf(hex + 7, "%02x", &a);
		}
	}
	/* couleurs pré-multipliées, comme le reste de labwc */
	rgba[3] = a / 255.0f;
	rgba[0] = r / 255.0f * rgba[3];
	rgba[1] = g / 255.0f * rgba[3];
	rgba[2] = b / 255.0f * rgba[3];
}

static uint32_t
maintenant(void)
{
	struct timespec ts;
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return (uint32_t)(ts.tv_sec * 1000 + ts.tv_nsec / 1000000);
}

static bool
vue_existe(struct server *server, struct view *view)
{
	struct view *v;
	wl_list_for_each(v, &server->views, link) {
		if (v == view) {
			return true;
		}
	}
	return false;
}

/* ------------------------------------------------------------------ fondu des fenêtres */
struct couleur_sauvee {
	struct wlr_scene_rect *rect;
	float c[4];
};

struct xiii_anim {
	struct wl_list link;
	struct view *view;
	struct wl_event_source *minuterie;
	uint32_t debut;
	int sorte;             /* 0 = ouverture, 1 = réduction */
	struct wl_array rects; /* struct couleur_sauvee */
};

static struct wl_list anims;
static bool anims_pretes;
static struct view *reduction_finie;    /* la réduction demandée à la fin de l'animation ne doit pas être animée à nouveau */

static void
anims_init(void)
{
	if (!anims_pretes) {
		wl_list_init(&anims);
		anims_pretes = true;
	}
}

static struct couleur_sauvee *
couleur_de(struct xiii_anim *a, struct wlr_scene_rect *r)
{
	struct couleur_sauvee *s;
	wl_array_for_each(s, &a->rects) {
		if (s->rect == r) {
			return s;
		}
	}
	s = wl_array_add(&a->rects, sizeof(*s));
	if (!s) {
		return NULL;
	}
	s->rect = r;
	memcpy(s->c, r->color, sizeof(s->c));
	return s;
}

static void
alpha_noeud(struct xiii_anim *a, struct wlr_scene_node *n, float al, bool restaurer)
{
	switch (n->type) {
	case WLR_SCENE_NODE_TREE: {
		struct wlr_scene_tree *t = wlr_scene_tree_from_node(n);
		struct wlr_scene_node *c;
		wl_list_for_each(c, &t->children, link) {
			alpha_noeud(a, c, al, restaurer);
		}
		break;
	}
	case WLR_SCENE_NODE_BUFFER:
		wlr_scene_buffer_set_opacity(wlr_scene_buffer_from_node(n), al);
		break;
	case WLR_SCENE_NODE_RECT: {
		struct wlr_scene_rect *r = wlr_scene_rect_from_node(n);
		struct couleur_sauvee *s = couleur_de(a, r);
		if (!s) {
			break;
		}
		if (restaurer) {
			wlr_scene_rect_set_color(r, s->c);
		} else {
			float c[4] = { s->c[0] * al, s->c[1] * al, s->c[2] * al, s->c[3] * al };
			wlr_scene_rect_set_color(r, c);
		}
		break;
	}
	}
}

static void
anim_finir(struct xiii_anim *a, bool executer)
{
	struct view *view = a->view;
	int sorte = a->sorte;
	alpha_noeud(a, &view->scene_tree->node, 1.0f, true);
	wlr_scene_node_set_position(&view->scene_tree->node, view->current.x, view->current.y);
	wl_event_source_remove(a->minuterie);
	wl_list_remove(&a->link);
	wl_array_release(&a->rects);
	free(a);
	if (executer && sorte == 1 && !view->minimized) {
		reduction_finie = view;
		view_minimize(view, true);
		reduction_finie = NULL;
	}
}

static int
anim_image(void *data)
{
	struct xiii_anim *a = data;
	struct view *view = a->view;
	int duree = rc.xiii_anim_ms > 0 ? rc.xiii_anim_ms : 200;
	if (a->sorte == 1) {
		duree = duree * 4 / 5;
	}
	float t = (float)(maintenant() - a->debut) / duree;
	if (t >= 1.0f) {
		anim_finir(a, true);
		return 0;
	}
	float e = 1.0f - (1.0f - t) * (1.0f - t) * (1.0f - t);     /* ralenti à la fin */
	float al = a->sorte == 0 ? e : 1.0f - e;
	int dy = a->sorte == 0 ? (int)(14 * (1.0f - e)) : (int)(22 * e);
	alpha_noeud(a, &view->scene_tree->node, al, false);
	wlr_scene_node_set_position(&view->scene_tree->node, view->current.x, view->current.y + dy);
	wl_event_source_timer_update(a->minuterie, 16);
	return 0;
}

static struct xiii_anim *
anim_de(struct view *view)
{
	anims_init();
	struct xiii_anim *a;
	wl_list_for_each(a, &anims, link) {
		if (a->view == view) {
			return a;
		}
	}
	return NULL;
}

static struct xiii_anim *
anim_lancer(struct view *view, int sorte)
{
	struct xiii_anim *a = anim_de(view);
	if (a) {
		anim_finir(a, false);
	}
	a = calloc(1, sizeof(*a));
	if (!a) {
		return NULL;
	}
	a->view = view;
	a->sorte = sorte;
	a->debut = maintenant();
	wl_array_init(&a->rects);
	a->minuterie = wl_event_loop_add_timer(view->server->wl_event_loop, anim_image, a);
	wl_list_insert(&anims, &a->link);
	if (sorte == 0) {
		alpha_noeud(a, &view->scene_tree->node, 0.0f, false);
	}
	wl_event_source_timer_update(a->minuterie, 1);
	return a;
}

void
xiii_anim_ouverture(struct view *view)
{
	if (!rc.xiii_animations || !view->scene_tree || view->fullscreen) {
		return;
	}
	anim_lancer(view, 0);
}

bool
xiii_anim_reduction(struct view *view)
{
	if (!rc.xiii_animations || view == reduction_finie || view->minimized || !view->mapped) {
		return false;
	}
	struct xiii_anim *a = anim_de(view);
	if (a && a->sorte == 1) {
		return true;          /* déjà en cours */
	}
	return anim_lancer(view, 1) != NULL;
}

void
xiii_view_detruite(struct view *view)
{
	struct xiii_anim *a = anim_de(view);
	if (a) {
		wl_event_source_remove(a->minuterie);
		wl_list_remove(&a->link);
		wl_array_release(&a->rects);
		free(a);
	}
}

/* ------------------------------------------------------------------ cadre « toujours au premier plan » */
struct xiii_cadre {
	struct wl_list link;
	struct view *view;
	struct wlr_scene_rect *rect;
};
static struct wl_list cadres;
static bool cadres_prets;

static struct xiii_cadre *
cadre_de(struct view *view, bool creer)
{
	if (!cadres_prets) {
		wl_list_init(&cadres);
		cadres_prets = true;
	}
	struct xiii_cadre *c;
	wl_list_for_each(c, &cadres, link) {
		if (c->view == view) {
			return c;
		}
	}
	if (!creer) {
		return NULL;
	}
	c = calloc(1, sizeof(*c));
	if (!c) {
		return NULL;
	}
	c->view = view;
	float couleur[4];
	xiii_couleur(rc.xiii_ontop_color, couleur);
	c->rect = wlr_scene_rect_create(view->scene_tree, 1, 1, couleur);
	wlr_scene_node_lower_to_bottom(&c->rect->node);
	wl_list_insert(&cadres, &c->link);
	return c;
}

void
xiii_cadre_maj(struct view *view)
{
	if (!view || !view->scene_tree) {
		return;
	}
	bool voulu = rc.xiii_ontop_frame && view_is_always_on_top(view) && view->ssd
		&& !view->fullscreen && view->maximized != VIEW_AXIS_BOTH;
	struct xiii_cadre *c = cadre_de(view, voulu);
	if (!c) {
		return;
	}
	if (!voulu) {
		wlr_scene_node_set_enabled(&c->rect->node, false);
		return;
	}
	struct border m = ssd_get_margin(view->ssd);
	int e = 3;
	int w = view->current.width + m.left + m.right + 2 * e;
	int h = view_effective_height(view, false) + m.top + m.bottom + 2 * e;
	float couleur[4];
	xiii_couleur(rc.xiii_ontop_color, couleur);
	wlr_scene_rect_set_color(c->rect, couleur);
	wlr_scene_rect_set_size(c->rect, w > 0 ? w : 1, h > 0 ? h : 1);
	wlr_scene_node_set_position(&c->rect->node, -m.left - e, -m.top - e);
	wlr_scene_node_lower_to_bottom(&c->rect->node);
	wlr_scene_node_set_enabled(&c->rect->node, true);
}

static void
cadre_oublier(struct view *view)
{
	struct xiii_cadre *c = cadres_prets ? cadre_de(view, false) : NULL;
	if (c) {
		/* le rectangle est détruit avec l'arbre de la fenêtre */
		wl_list_remove(&c->link);
		free(c);
	}
}

/* ------------------------------------------------------------------ secouer pour réduire les autres (Aero Shake) */
#define SECOUSSES 5
static struct {
	struct view *vue;
	int dernier_x, depart_x, dir;
	uint32_t dernier_t, demi_tours[SECOUSSES], fige_jusqua;
	int n;
} sk;
static struct view *reduites[64];
static int nb_reduites;
static struct view *secouee;

void
xiii_secouer_reset(void)
{
	memset(&sk, 0, sizeof(sk));
}

static void
secouer_basculer(struct view *view)
{
	struct server *server = view->server;
	if (secouee == view && nb_reduites > 0) {
		/* deuxième secousse : tout revient */
		for (int i = 0; i < nb_reduites; i++) {
			if (vue_existe(server, reduites[i]) && reduites[i]->minimized) {
				view_minimize(reduites[i], false);
			}
		}
		nb_reduites = 0;
		secouee = NULL;
		desktop_focus_view(view, true);
		return;
	}
	nb_reduites = 0;
	secouee = view;
	struct view *v;
	wl_list_for_each(v, &server->views, link) {
		if (v == view || !v->mapped || v->minimized || nb_reduites >= 64) {
			continue;
		}
		if (v->workspace != view->workspace && !view_is_always_on_top(v)) {
			continue;
		}
		reduites[nb_reduites++] = v;
	}
	for (int i = 0; i < nb_reduites; i++) {
		view_minimize(reduites[i], true);
	}
}

void
xiii_secouer(struct view *view, double x, uint32_t t)
{
	if (!rc.xiii_shake || !view) {
		return;
	}
	int ix = (int)x;
	if (sk.vue != view || t - sk.dernier_t > 350) {
		memset(&sk, 0, sizeof(sk));
		sk.vue = view;
		sk.dernier_x = sk.depart_x = ix;
	}
	sk.dernier_t = t;
	int d = ix - sk.dernier_x;
	if (abs(d) < 3) {
		return;
	}
	int dir = d > 0 ? 1 : -1;
	if (sk.dir && dir != sk.dir) {
		if (abs(sk.dernier_x - sk.depart_x) >= 30) {
			memmove(sk.demi_tours, sk.demi_tours + 1, sizeof(uint32_t) * (SECOUSSES - 1));
			sk.demi_tours[SECOUSSES - 1] = t;
			if (sk.n < SECOUSSES) {
				sk.n++;
			}
		}
		sk.depart_x = sk.dernier_x;
	}
	sk.dir = dir;
	sk.dernier_x = ix;
	if (sk.n >= SECOUSSES && t - sk.demi_tours[0] < 1200 && t > sk.fige_jusqua) {
		sk.n = 0;
		sk.fige_jusqua = t + 1000;
		secouer_basculer(view);
	}
}

/* ------------------------------------------------------------------ survol du bouton Agrandir */
static struct wl_event_source *survol_minuterie;
static struct view *survol_vue;

static int
survol_fini(void *data)
{
	struct server *server = data;
	if (survol_vue && vue_existe(server, survol_vue) && rc.xiii_maximize_hover_cmd && *rc.xiii_maximize_hover_cmd) {
		desktop_focus_view(survol_vue, true);
		spawn_async_no_shell(rc.xiii_maximize_hover_cmd);
	}
	survol_vue = NULL;
	return 0;
}

void
xiii_survol_bouton(struct view *view, int type_bouton)
{
	if (!view || type_bouton != LAB_SSD_BUTTON_MAXIMIZE || !rc.xiii_maximize_hover_cmd || !*rc.xiii_maximize_hover_cmd) {
		survol_vue = NULL;
		if (survol_minuterie) {
			wl_event_source_timer_update(survol_minuterie, 0);
		}
		return;
	}
	if (!survol_minuterie) {
		survol_minuterie = wl_event_loop_add_timer(view->server->wl_event_loop, survol_fini, view->server);
	}
	survol_vue = view;
	wl_event_source_timer_update(survol_minuterie, 650);
}

/* appelé par view_destroy() */
void
xiii_view_oubliee(struct view *view)
{
	xiii_view_detruite(view);
	cadre_oublier(view);
	if (survol_vue == view) {
		survol_vue = NULL;
	}
	if (sk.vue == view) {
		xiii_secouer_reset();
	}
	if (secouee == view) {
		secouee = NULL;
		nb_reduites = 0;
	}
	for (int i = 0; i < nb_reduites; i++) {
		if (reduites[i] == view) {
			reduites[i] = reduites[--nb_reduites];
			break;
		}
	}
}
