// SPDX-License-Identifier: GPL-2.0-only
/*
 * labwc-XIII — organisation du bureau (Matthieu Lamotte), voir xiii.h :
 *   groupes d'ancrage : des fenêtres ancrées côte à côte reviennent ensemble au premier plan, et se rouvrent ensemble ;
 *   Scène (comme Stage Manager de macOS) : la fenêtre active au centre, les autres réduites et montrées en vignettes
 *     par la barre latérale d'OS XIII ; activée par SIGUSR1 + fichier $XDG_RUNTIME_DIR/xiii-scene (« 1 » ou « 0 ») ;
 *   bureaux sur l'écran principal seulement : les fenêtres des autres écrans restent affichées quand on change de bureau.
 */
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/stat.h>
#include <wayland-server-core.h>
#include <wlr/types/wlr_output_layout.h>
#include "config/rcxml.h"
#include "labwc.h"
#include "ssd.h"
#include "view.h"
#include "workspaces.h"
#include "xiii.h"

struct etat {
	struct wl_list link;
	struct view *view;
	int groupe;               /* 0 = aucun */
	bool reduite_par_scene;   /* à rouvrir en quittant la Scène */
	bool geo_sauvee;          /* position d'avant la Scène */
	struct wlr_box geo;
	bool omni_par_ecran;      /* « sur tous les bureaux » posé par nous (écran secondaire) */
	int bureau;               /* bureaux propres à chaque écran : bureau (0…) de la fenêtre sur son écran secondaire */
	struct output *ecran;     /* écran secondaire où ce bureau s'applique */
	bool cachee;              /* cachée parce que son écran affiche un autre bureau */
	bool vignette;            /* réduite dans un coin, au premier plan */
	struct wlr_box geo_vignette;
	int l0, h0;               /* taille à l'ouverture : reconnaît la même sorte de fenêtre la fois suivante */
};

static struct wl_list etats;
static bool pret;
static int dernier_groupe;
static bool occupe;           /* pas de réaction en chaîne pendant nos propres changements */
static bool scene;
static struct view *scene_active;   /* dernière fenêtre mise au centre */
static struct server *serveur;

static void scene_signal_init(struct server *server);
static void groupes_ecrire(void);
static void ecran_reveler(struct view *view);
static void places_ecrire(void);
static void place_retenir(struct view *view);

static void
init(struct server *server)
{
	if (!pret) {
		wl_list_init(&etats);
		pret = true;
	}
}

/* appelé par server_init(), juste après les signaux de labwc : le signal doit être bloqué avant la création des autres fils
 * (rendu…), sinon SIGUSR1 arrive à l'un d'eux et arrête labwc */
void
xiii_bureau_init(struct server *server)
{
	init(server);
	if (!serveur) {
		serveur = server;
		scene_signal_init(server);
	}
}

static struct etat *
etat_de(struct view *view, bool creer)
{
	init(view->server);
	struct etat *e;
	wl_list_for_each(e, &etats, link) {
		if (e->view == view) {
			return e;
		}
	}
	if (!creer) {
		return NULL;
	}
	e = calloc(1, sizeof(*e));
	if (!e) {
		return NULL;
	}
	e->view = view;
	wl_list_insert(&etats, &e->link);
	return e;
}

void
xiii_bureau_oubliee(struct view *view)
{
	if (!pret) {
		return;
	}
	struct etat *e = etat_de(view, false);
	if (e) {
		bool groupe = e->groupe;
		places_ecrire();
		wl_list_remove(&e->link);
		free(e);
		if (groupe) {
			groupes_ecrire();
		}
	}
	if (scene_active == view) {
		scene_active = NULL;
	}
}

/* ------------------------------------------------------------------ fenêtres qui retrouvent leur place
 * ~/.local/state/xiii/places, une ligne par sorte de fenêtre, la plus récente d'abord :
 *     app_id <TAB> largeur et hauteur à l'ouverture <TAB> x <TAB> y <TAB> largeur <TAB> hauteur <TAB> agrandie(0/1)
 * La taille à l'ouverture distingue la fenêtre principale d'une appli de ses petites fenêtres (demande de nom, réglages). */
#define PLACES_MAX 200
static struct place {
	char app[96];
	int l0, h0;
	struct wlr_box g;
	int max;
} places[PLACES_MAX];
static int n_places;
static bool places_changees;

static bool
places_chemin(char *buf, size_t n)
{
	const char *etat = getenv("XDG_STATE_HOME"), *maison = getenv("HOME");
	if (etat && *etat) {
		snprintf(buf, n, "%s/xiii", etat);
	} else if (maison && *maison) {
		snprintf(buf, n, "%s/.local/state/xiii", maison);
	} else {
		return false;
	}
	mkdir(buf, 0700);
	size_t k = strlen(buf);
	snprintf(buf + k, n - k, "/places");
	return true;
}

static void
places_lire(void)
{
	char chemin[512], ligne[256];
	n_places = 0;
	FILE *f = places_chemin(chemin, sizeof(chemin)) ? fopen(chemin, "r") : NULL;
	if (!f) {
		return;
	}
	while (n_places < PLACES_MAX && fgets(ligne, sizeof(ligne), f)) {
		struct place p = {0};
		if (sscanf(ligne, "%95[^\t]\t%d\t%d\t%d\t%d\t%d\t%d\t%d", p.app, &p.l0, &p.h0,
				&p.g.x, &p.g.y, &p.g.width, &p.g.height, &p.max) == 8
				&& p.g.width > 0 && p.g.height > 0) {
			places[n_places++] = p;
		}
	}
	fclose(f);
}

static void
places_ecrire(void)
{
	char chemin[512], tmp[520];
	if (!places_changees || !places_chemin(chemin, sizeof(chemin))) {
		return;
	}
	places_changees = false;
	snprintf(tmp, sizeof(tmp), "%s.tmp", chemin);
	FILE *f = fopen(tmp, "w");
	if (!f) {
		return;
	}
	for (int i = 0; i < n_places; i++) {
		struct place *p = &places[i];
		fprintf(f, "%s\t%d\t%d\t%d\t%d\t%d\t%d\t%d\n", p->app, p->l0, p->h0,
			p->g.x, p->g.y, p->g.width, p->g.height, p->max);
	}
	fclose(f);
	rename(tmp, chemin);
}

/* même appli, et même taille à l'ouverture (ou taille laissée la dernière fois, pour les applis qui la retiennent seules) */
static struct place *
place_de(const char *app, int l0, int h0)
{
	for (int i = 0; i < n_places; i++) {
		struct place *p = &places[i];
		if (!strcmp(p->app, app) && ((abs(p->l0 - l0) < 6 && abs(p->h0 - h0) < 6)
				|| (abs(p->g.width - l0) < 6 && abs(p->g.height - h0) < 6))) {
			return p;
		}
	}
	return NULL;
}

/* les fenêtres filles suivent leur parente, celles de X11 se placent elles-mêmes, la Scène a ses propres positions */
static const char *
place_app(struct view *view)
{
	const char *app = view_get_string_prop(view, "app_id");
	if (!rc.xiii_places || scene || view->type != LAB_XDG_SHELL_VIEW || view_get_root(view) != view
			|| !app || !*app || strlen(app) > 95 || strchr(app, '\t') || strchr(app, '\n')) {
		return NULL;
	}
	return app;
}

static void
place_retenir(struct view *view)
{
	struct etat *e = etat_de(view, false);
	if (!e || e->vignette || !e->l0 || !view->mapped || !view->been_mapped || view->minimized || view->fullscreen
			|| view_is_tiled(view) || (view->maximized != VIEW_AXIS_NONE && view->maximized != VIEW_AXIS_BOTH)) {
		return;
	}
	const char *app = place_app(view);
	if (!app) {
		return;
	}
	struct place p = { .l0 = e->l0, .h0 = e->h0, .max = view->maximized == VIEW_AXIS_BOTH };
	p.g = p.max ? view->natural_geometry : view->current;
	if (p.g.width < 1 || p.g.height < 1) {
		return;
	}
	snprintf(p.app, sizeof(p.app), "%s", app);
	struct place *q = place_de(app, e->l0, e->h0);
	if (!q) {
		q = &places[n_places < PLACES_MAX ? n_places++ : PLACES_MAX - 1];
	}
	memmove(places + 1, places, (size_t)(q - places) * sizeof(*q));
	places[0] = p;
	places_changees = true;
}

void
xiii_place_retrouver(struct view *view)
{
	if (view->been_mapped) {
		return;
	}
	places_ecrire();
	places_lire();        /* relu à chaque fenêtre : effacer le fichier suffit à tout oublier */
	const char *app = place_app(view);
	struct etat *e = app ? etat_de(view, true) : NULL;
	if (!e) {
		return;
	}
	e->l0 = view->pending.width;
	e->h0 = view->pending.height;
	struct place *p = place_de(app, e->l0, e->h0);
	if (!p || !view_is_floating(view)) {
		return;
	}
	e->l0 = p->l0;
	e->h0 = p->h0;
	struct view *v;
	wl_list_for_each(v, &view->server->views, link) {
		struct etat *a = v != view && v->mapped ? etat_de(v, false) : NULL;
		if (a && a->l0 == e->l0 && a->h0 == e->h0 && !strcmp(view_get_string_prop(v, "app_id"), app)) {
			return;      /* deuxième fenêtre de la même sorte : elle ne doit pas recouvrir la première */
		}
	}
	/* l'écran a pu être débranché : la barre de titre doit rester attrapable */
	struct wlr_box g = p->g;
	struct output *o = output_nearest_to(view->server, g.x + g.width / 2, g.y + 20);
	if (!output_is_usable(o)) {
		return;
	}
	struct wlr_box u = output_usable_area_in_layout_coords(o);
	g.width = g.width < u.width ? g.width : u.width;
	g.height = g.height < u.height ? g.height : u.height;
	int visible = (g.x + g.width < u.x + u.width ? g.x + g.width : u.x + u.width) - (g.x > u.x ? g.x : u.x);
	if (visible < 120 || g.y < u.y || g.y > u.y + u.height - 60) {
		return;
	}
	int agrandie = p->max;
	view_move_resize(view, g);
	if (agrandie) {
		view_maximize(view, VIEW_AXIS_BOTH, /*store_natural_geometry*/ true);
	}
}

/* ------------------------------------------------------------------ groupes d'ancrage */
static struct wlr_box
boite(struct view *v)
{
	return v->pending;
}

static bool
se_chevauchent(struct wlr_box a, struct wlr_box b)
{
	/* quelques pixels de recouvrement tolérés (bordures, écart entre fenêtres) */
	int m = 8;
	return a.x + m < b.x + b.width && b.x + m < a.x + a.width
		&& a.y + m < b.y + b.height && b.y + m < a.y + a.height;
}

static bool
partenaire(struct view *v, struct view *p, int groupe)
{
	if (p == v || groupe == 0 || !p->mapped || !view_is_tiled(p) || !view_is_tiled(v)) {
		return false;
	}
	struct etat *e = etat_de(p, false);
	return e && e->groupe == groupe && p->output == v->output && p->workspace == v->workspace;
}

void
xiii_ancrage(struct view *view)
{
	if (!rc.xiii_snap_groups || !view) {
		return;
	}
	struct etat *ev = etat_de(view, true);
	if (!ev) {
		return;
	}
	ev->groupe = 0;
	int groupe = 0;
	struct view *p;
	wl_list_for_each(p, &view->server->views, link) {
		if (p == view || !p->mapped || p->minimized || !view_is_tiled(p)
				|| p->output != view->output || p->workspace != view->workspace
				|| se_chevauchent(boite(p), boite(view))) {
			continue;
		}
		struct etat *ep = etat_de(p, true);
		if (!ep) {
			continue;
		}
		if (!groupe) {
			groupe = ep->groupe ? ep->groupe : ++dernier_groupe;
		}
		ep->groupe = groupe;
	}
	ev->groupe = groupe;
	groupes_ecrire();
}

/* $XDG_RUNTIME_DIR/xiii-groupes.json : [[{"app_id": …, "title": …}, …], …] — la barre des tâches d'OS XIII montre
 * les groupes au survol des boutons (comme Windows 11) */
static void
json_chaine(char *buf, size_t taille, size_t *n, const char *s)
{
	if (*n + 2 >= taille) {
		return;
	}
	buf[(*n)++] = '"';
	for (; s && *s && *n + 8 < taille; s++) {
		unsigned char c = (unsigned char)*s;
		if (c == '"' || c == '\\') {
			buf[(*n)++] = '\\';
			buf[(*n)++] = (char)c;
		} else if (c < 0x20) {
			*n += (size_t)snprintf(buf + *n, taille - *n, "\\u%04x", c);
		} else {
			buf[(*n)++] = (char)c;
		}
	}
	if (*n + 1 < taille) {
		buf[(*n)++] = '"';
	}
}

static void
groupes_ecrire(void)
{
	static char dernier[16384];
	char buf[16384];
	size_t n = 0;
	buf[n++] = '[';
	bool premier_groupe = true;
	for (int g = 1; g <= dernier_groupe && n < sizeof(buf) - 512; g++) {
		int nb = 0;
		struct etat *e;
		wl_list_for_each(e, &etats, link) {
			if (e->groupe == g && e->view->mapped && view_is_tiled(e->view)) {
				nb++;
			}
		}
		if (nb < 2) {
			continue;
		}
		if (!premier_groupe) {
			buf[n++] = ',';
		}
		premier_groupe = false;
		buf[n++] = '[';
		bool premier = true;
		wl_list_for_each(e, &etats, link) {
			if (e->groupe != g || !e->view->mapped || !view_is_tiled(e->view) || n > sizeof(buf) - 512) {
				continue;
			}
			n += (size_t)snprintf(buf + n, sizeof(buf) - n, "%s{\"app_id\":", premier ? "" : ",");
			json_chaine(buf, sizeof(buf), &n, view_get_string_prop(e->view, "app_id"));
			n += (size_t)snprintf(buf + n, sizeof(buf) - n, ",\"title\":");
			json_chaine(buf, sizeof(buf), &n, view_get_string_prop(e->view, "title"));
			buf[n++] = '}';
			premier = false;
		}
		buf[n++] = ']';
	}
	buf[n++] = ']';
	buf[n] = 0;
	if (!strcmp(buf, dernier)) {
		return;
	}
	memcpy(dernier, buf, n + 1);
	const char *d = getenv("XDG_RUNTIME_DIR");
	char chemin[512], tmp[520];
	snprintf(chemin, sizeof(chemin), "%s/xiii-groupes.json", d ? d : "/tmp");
	snprintf(tmp, sizeof(tmp), "%s.tmp", chemin);
	FILE *f = fopen(tmp, "w");
	if (f) {
		fputs(buf, f);
		fclose(f);
		rename(tmp, chemin);
	}
}

/* appelé au début de view_minimize(view, false) : les fenêtres du groupe se rouvrent aussi */
void
xiii_restauration(struct view *view)
{
	if (occupe || !pret || !rc.xiii_snap_groups) {
		return;
	}
	struct etat *ev = etat_de(view, false);
	if (!ev || !ev->groupe) {
		return;
	}
	occupe = true;
	struct view *p;
	wl_list_for_each(p, &view->server->views, link) {
		struct etat *ep = etat_de(p, false);
		if (p != view && p->minimized && ep && ep->groupe == ev->groupe
				&& p->output == view->output && p->workspace == view->workspace
				&& view_is_tiled(p)) {
			view_minimize(p, false);
		}
	}
	occupe = false;
}

static void
groupe_au_premier_plan(struct view *view)
{
	struct etat *ev = etat_de(view, false);
	if (!ev || !ev->groupe || !rc.xiii_snap_groups) {
		return;
	}
	struct view *liste[16];
	int n = 0;
	struct view *p;
	wl_list_for_each(p, &view->server->views, link) {
		if (n < 16 && !p->minimized && partenaire(view, p, ev->groupe)) {
			liste[n++] = p;
		}
	}
	for (int i = 0; i < n; i++) {
		view_move_to_front(liste[i]);
	}
	if (n) {
		view_move_to_front(view);
	}
}

/* ------------------------------------------------------------------ Scène (Stage Manager) */
static bool
scene_concernee(struct view *p, struct view *active)
{
	if (p == active || !p->mapped || p->minimized || p->output != active->output
			|| p->workspace != active->workspace || view_is_always_on_top(p)
			|| p->visible_on_all_workspaces) {
		return false;
	}
	struct etat *ea = etat_de(active, false);
	if (ea && ea->groupe && partenaire(active, p, ea->groupe)) {
		return false;     /* les fenêtres ancrées avec l'active restent sur scène */
	}
	/* fenêtres enfants (boîtes de dialogue) de l'active */
	return view_get_root(p) != view_get_root(active);
}

static void
scene_arranger(struct view *active)
{
	if (!active || !active->mapped || active->minimized || !output_is_usable(active->output)) {
		return;
	}
	if (view_get_root(active) != active) {
		return;           /* une boîte de dialogue ne change pas la scène */
	}
	occupe = true;
	struct view *p, *tmp;
	wl_list_for_each_safe(p, tmp, &active->server->views, link) {
		if (scene_concernee(p, active)) {
			struct etat *e = etat_de(p, true);
			if (e) {
				e->reduite_par_scene = true;
			}
			view_minimize(p, true);
		}
	}
	/* l'active au centre de la zone libre (la barre latérale des vignettes réserve sa place) */
	bool nouvelle = active != scene_active;
	scene_active = active;
	if (nouvelle && !active->fullscreen && active->maximized == VIEW_AXIS_NONE && !view_is_tiled(active)) {
		struct etat *e = etat_de(active, true);
		if (e && !e->geo_sauvee) {
			e->geo = active->pending;
			e->geo_sauvee = true;
		}
		struct wlr_box zone = output_usable_area_in_layout_coords(active->output);
		struct border m = ssd_get_margin(active->ssd);
		int lmax = zone.width * 92 / 100 - m.left - m.right;
		int hmax = zone.height * 94 / 100 - m.top - m.bottom;
		struct wlr_box g = active->pending;
		if (g.width > lmax) {
			g.width = lmax;
		}
		if (g.height > hmax) {
			g.height = hmax;
		}
		g.x = zone.x + (zone.width - g.width - m.left - m.right) / 2 + m.left;
		g.y = zone.y + (zone.height - g.height - m.top - m.bottom) / 2 + m.top;
		if (g.width > 0 && g.height > 0) {
			view_move_resize(active, g);
		}
	}
	occupe = false;
}

static void
scene_quitter(struct server *server)
{
	occupe = true;
	struct etat *e;
	wl_list_for_each(e, &etats, link) {
		struct view *v = e->view;
		if (e->reduite_par_scene && v->minimized) {
			view_minimize(v, false);
		}
		e->reduite_par_scene = false;
		if (e->geo_sauvee && v->mapped && !v->fullscreen && v->maximized == VIEW_AXIS_NONE
				&& !view_is_tiled(v)) {
			view_move_resize(v, e->geo);
		}
		e->geo_sauvee = false;
	}
	occupe = false;
	scene_active = NULL;
	if (server->active_view) {
		view_move_to_front(server->active_view);
	}
}

/* image dans l'image pour n'importe quelle fenêtre : un quart de la largeur de l'écran, en bas à droite, au premier plan
 * et sur tous les bureaux ; la même demande la rend à sa taille et à sa place */
static void
vignette_basculer(struct server *server)
{
	struct view *v = server->active_view;
	struct etat *e = v ? etat_de(v, true) : NULL;
	if (!e || scene) {
		return;
	}
	if (e->vignette) {
		e->vignette = false;
		if (view_is_always_on_top(v)) {
			view_toggle_always_on_top(v);
		}
		if (v->visible_on_all_workspaces) {
			view_toggle_visible_on_all_workspaces(v);
		}
		view_move_resize(v, e->geo_vignette);
		return;
	}
	if (!output_is_usable(v->output)) {
		return;
	}
	if (v->fullscreen) {
		view_set_fullscreen(v, false);
	}
	if (v->maximized != VIEW_AXIS_NONE) {
		view_maximize(v, VIEW_AXIS_NONE, /*store_natural_geometry*/ false);
	}
	struct wlr_box a = view_is_floating(v) ? v->pending : v->natural_geometry;
	if (a.width < 1 || a.height < 1) {
		return;
	}
	struct wlr_box u = output_usable_area_in_layout_coords(v->output);
	struct wlr_box g = { .width = u.width / 4 > 320 ? u.width / 4 : 320 };
	g.height = g.width * a.height / a.width;
	g.height = g.height < u.height / 2 ? g.height : u.height / 2;
	g.x = u.x + u.width - g.width - 16;
	g.y = u.y + u.height - g.height - 16;
	e->geo_vignette = a;
	e->vignette = true;
	if (!view_is_always_on_top(v)) {
		view_toggle_always_on_top(v);
	}
	if (!v->visible_on_all_workspaces) {
		view_toggle_visible_on_all_workspaces(v);
	}
	view_move_resize(v, g);
}

/* $XDG_RUNTIME_DIR/xiii-fenetres.json : [{"app_id", "title", "x", "y", "l", "h", "active"}, …] (fenêtres visibles, de la plus haute à la plus basse) */
static void
fenetres_ecrire(struct server *server)
{
	static char buf[32768];
	size_t n = 0;
	buf[n++] = '[';
	bool premier = true;
	struct view *v;
	wl_list_for_each(v, &server->views, link) {
		if (!v->mapped || v->minimized || v->workspace != server->workspaces.current || n > sizeof(buf) - 1024) {
			continue;
		}
		n += (size_t)snprintf(buf + n, sizeof(buf) - n, "%s{\"app_id\":", premier ? "" : ",");
		json_chaine(buf, sizeof(buf), &n, view_get_string_prop(v, "app_id"));
		n += (size_t)snprintf(buf + n, sizeof(buf) - n, ",\"title\":");
		json_chaine(buf, sizeof(buf), &n, view_get_string_prop(v, "title"));
		n += (size_t)snprintf(buf + n, sizeof(buf) - n, ",\"x\":%d,\"y\":%d,\"l\":%d,\"h\":%d,\"active\":%s}",
			v->current.x, v->current.y, v->current.width, v->current.height, v == server->active_view ? "true" : "false");
		premier = false;
	}
	buf[n++] = ']';
	buf[n] = 0;
	const char *d = getenv("XDG_RUNTIME_DIR");
	char chemin[512], tmp[520];
	snprintf(chemin, sizeof(chemin), "%s/xiii-fenetres.json", d ? d : "/tmp");
	snprintf(tmp, sizeof(tmp), "%s.tmp", chemin);
	FILE *f = fopen(tmp, "w");
	if (f) {
		fputs(buf, f);
		fclose(f);
		rename(tmp, chemin);
	}
}

/* ------------------------------------------------------------------ fenêtres accrochées (applis dans une autre appli)
 * Une appli XIII (Blackmagic XIII, Studio…) héberge la fenêtre d'un logiciel tiers dans un emplacement de son interface.
 * Elle écrit $XDG_RUNTIME_DIR/xiii-accroches, une ligne par fenêtre :
 *     app_id_hote <TAB> app_id_client <TAB> x <TAB> y <TAB> largeur <TAB> hauteur <TAB> visible(0/1)
 * (x, y relatifs à la fenêtre hôte) puis envoie SIGUSR2 à labwc. La fenêtre cliente perd son cadre, suit l'hôte quand il
 * bouge, passe devant lui quand il est activé, et se cache quand son onglet n'est pas affiché. */
#define ACCR_MAX 16
static struct accroche {
	char hote[128], client[128];
	int x, y, l, h;
	bool visible;
} accr[ACCR_MAX];
static int n_accr;

/* « nom » exact, ou « debut* » : la première fenêtre dont l'app_id (sans tenir compte des majuscules) commence ainsi */
static struct view *
vue_par_app_id(struct server *server, const char *id)
{
	size_t n = strlen(id);
	bool prefixe = n && id[n - 1] == '*';
	struct view *v;
	wl_list_for_each(v, &server->views, link) {
		const char *a = view_get_string_prop(v, "app_id");
		if (!v->mapped || !a) {
			continue;
		}
		if (prefixe ? !strncasecmp(a, id, n - 1) : !strcmp(a, id)) {
			return v;
		}
	}
	return NULL;
}

static void
accroches_appliquer(struct server *server, struct view *seul_hote)
{
	for (int i = 0; i < n_accr; i++) {
		struct accroche *a = &accr[i];
		struct view *h = vue_par_app_id(server, a->hote);
		struct view *c = vue_par_app_id(server, a->client);
		if (!c || (seul_hote && h != seul_hote)) {
			continue;
		}
		bool montrer = a->visible && h && !h->minimized;
		if (!montrer) {
			if (!c->minimized) {
				view_minimize(c, true);
			}
			continue;
		}
		if (c->minimized) {
			view_minimize(c, false);
		}
		view_set_ssd_mode(c, LAB_SSD_MODE_NONE);
		struct wlr_box g = { h->current.x + a->x, h->current.y + a->y, a->l, a->h };
		if (g.x != c->pending.x || g.y != c->pending.y || g.width != c->pending.width || g.height != c->pending.height) {
			view_move_resize(c, g);
		}
		view_move_to_front(c);
	}
}

static void
accroches_lire(struct server *server)
{
	const char *d = getenv("XDG_RUNTIME_DIR");
	char chemin[512], ligne[512];
	snprintf(chemin, sizeof(chemin), "%s/xiii-accroches", d ? d : "/tmp");
	FILE *f = fopen(chemin, "r");
	n_accr = 0;
	if (f) {
		while (n_accr < ACCR_MAX && fgets(ligne, sizeof(ligne), f)) {
			struct accroche *a = &accr[n_accr];
			int vis = 0;
			if (sscanf(ligne, "%127[^\t]\t%127[^\t]\t%d\t%d\t%d\t%d\t%d", a->hote, a->client, &a->x, &a->y, &a->l, &a->h, &vis) == 7
					&& a->l > 0 && a->h > 0) {
				a->visible = vis;
				n_accr++;
			}
		}
		fclose(f);
	}
	accroches_appliquer(server, NULL);
}

static int
accroches_signal(int sig, void *data)
{
	accroches_lire(data);
	return 0;
}

/* l'hôte bouge, change de taille ou passe devant : ses fenêtres accrochées suivent (appelé par xiii_ecran_maj / xiii_focus) */
static void
accroches_suivre(struct view *view)
{
	static bool dedans;
	if (dedans || !n_accr || !view) {
		return;
	}
	const char *a = view_get_string_prop(view, "app_id");
	if (!a) {
		return;
	}
	for (int i = 0; i < n_accr; i++) {
		if (!strcmp(accr[i].hote, a)) {
			dedans = true;
			accroches_appliquer(view->server, view);
			dedans = false;
			return;
		}
	}
}

/* début de view_minimize() : l'hôte réduit ou rouvert emmène ses fenêtres accrochées */
void
xiii_accroches_reduire(struct view *view, bool reduire)
{
	const char *a = view_get_string_prop(view, "app_id");
	if (!a || !n_accr) {
		return;
	}
	for (int i = 0; i < n_accr; i++) {
		if (strcmp(accr[i].hote, a) || !accr[i].visible) {
			continue;
		}
		struct view *c = vue_par_app_id(view->server, accr[i].client);
		if (c && c != view && c->minimized != reduire) {
			view_minimize(c, reduire);
		}
	}
}

static int
scene_signal(int sig, void *data)
{
	struct server *server = data;
	const char *d = getenv("XDG_RUNTIME_DIR");
	char chemin[512], c = '0';
	snprintf(chemin, sizeof(chemin), "%s/xiii-scene", d ? d : "/tmp");
	FILE *f = fopen(chemin, "r");
	if (f) {
		if (fread(&c, 1, 1, f) != 1) {
			c = '0';
		}
		fclose(f);
	}
	if (c == 'g') {          /* « g » : écrire la position des fenêtres (capture d'une fenêtre, vignettes) */
		fenetres_ecrire(server);
		return 0;
	}
	if (c == 'v') {          /* « v » : fenêtre active en vignette, ou retour à sa place */
		vignette_basculer(server);
		return 0;
	}
	bool voulu = c == '1';
	if (voulu == scene) {
		return 0;
	}
	scene = voulu;
	if (scene) {
		scene_arranger(server->active_view);
	} else {
		scene_quitter(server);
	}
	return 0;
}

static void
scene_signal_init(struct server *server)
{
	wl_event_loop_add_signal(server->wl_event_loop, SIGUSR1, scene_signal, server);
	wl_event_loop_add_signal(server->wl_event_loop, SIGUSR2, accroches_signal, server);
}

/* fenêtres inactives un peu transparentes (rc.xml <xiii><inactiveOpacity>85</inactiveOpacity>) ; 100 = désactivé */
static void
opacite_buffers(struct wlr_scene_node *n, float al)
{
	if (n->type == WLR_SCENE_NODE_TREE) {
		struct wlr_scene_node *c;
		wl_list_for_each(c, &wlr_scene_tree_from_node(n)->children, link) {
			opacite_buffers(c, al);
		}
	} else if (n->type == WLR_SCENE_NODE_BUFFER) {
		wlr_scene_buffer_set_opacity(wlr_scene_buffer_from_node(n), al);
	}
}

static void
inactives_maj(struct view *active)
{
	static bool applique;
	int pc = rc.xiii_inactive_opacity;
	if (pc <= 0 || pc > 100) {
		pc = 100;
	}
	if (pc == 100 && !applique) {
		return;
	}
	applique = pc < 100;
	struct view *v;
	wl_list_for_each(v, &active->server->views, link) {
		if (v->mapped && v->scene_tree) {
			opacite_buffers(&v->scene_tree->node, v == active ? 1.0f : pc / 100.0f);
		}
	}
}

/* appelé à la fin de desktop_focus_view() */
void
xiii_focus(struct view *view, bool raise)
{
	inactives_maj(view);
	accroches_suivre(view);
	init(view->server);
	if (occupe) {
		return;
	}
	ecran_reveler(view);
	if (raise) {
		occupe = true;
		groupe_au_premier_plan(view);
		occupe = false;
	}
	if (scene) {
		scene_arranger(view);
	}
}

/* ------------------------------------------------------------------ bureaux propres à chaque écran (comme macOS)
 * L'écran principal garde les bureaux de labwc ; sur chaque autre écran, les fenêtres sont « sur tous les bureaux » de
 * labwc et OS XIII les montre ou les cache selon le bureau affiché par CET écran. Aller à un bureau (Ctrl + Super + ←/→,
 * Super + Alt + 1…) agit sur l'écran où se trouve la souris ; envoyer une fenêtre agit sur son écran. */
#define ECRANS_MAX 8
static struct { struct output *o; int idx; } ecrans[ECRANS_MAX];
static struct output *ecran_principal(struct server *server);

static int
ecran_idx(struct output *o, bool creer)
{
	for (int i = 0; i < ECRANS_MAX; i++) {
		if (ecrans[i].o == o) {
			return ecrans[i].idx;
		}
	}
	if (creer) {
		for (int i = 0; i < ECRANS_MAX; i++) {
			if (!ecrans[i].o) {
				ecrans[i].o = o;
				ecrans[i].idx = 0;
				break;
			}
		}
	}
	return 0;
}

static void
ecran_regler(struct output *o, int idx)
{
	ecran_idx(o, true);
	for (int i = 0; i < ECRANS_MAX; i++) {
		if (ecrans[i].o == o) {
			ecrans[i].idx = idx;
		}
	}
}

static int
bureau_index(struct server *server, struct workspace *w)
{
	int i = 0;
	struct workspace *x;
	wl_list_for_each(x, &server->workspaces.all, link) {
		if (x == w) {
			return i;
		}
		i++;
	}
	return 0;
}

static struct workspace *
bureau_numero(struct server *server, int idx)
{
	int i = 0;
	struct workspace *x;
	wl_list_for_each(x, &server->workspaces.all, link) {
		if (i++ == idx) {
			return x;
		}
	}
	return server->workspaces.current;
}

static void
vue_montrer(struct etat *e, bool visible)
{
	e->cachee = !visible;
	struct view *v = e->view;
	if (v->mapped && !v->minimized && v->scene_tree) {
		wlr_scene_node_set_enabled(&v->scene_tree->node, visible);
	}
}

static void
ecran_appliquer(struct output *o)
{
	int idx = ecran_idx(o, true);
	struct etat *e;
	wl_list_for_each(e, &etats, link) {
		if (e->omni_par_ecran && e->ecran == o) {
			vue_montrer(e, e->bureau == idx);
		}
	}
	/* la fenêtre active vient d'être cachée : le focus va à une fenêtre visible */
	struct server *server = serveur;
	if (server && server->active_view) {
		struct etat *ea = etat_de(server->active_view, false);
		if (ea && ea->cachee) {
			desktop_focus_topmost_view(server);
		}
	}
}

static bool
par_ecran(struct output *o, struct server *server)
{
	return rc.xiii_desktops_per_output && o && output_is_usable(o) && o != ecran_principal(server);
}

/* action.c : ancre de « gauche / droite / numéro » quand on agit sur un écran secondaire */
struct workspace *
xiii_ancre_bureau(struct server *server, struct view *view)
{
	struct output *o = view ? view->output : output_nearest_to_cursor(server);
	if (!par_ecran(o, server)) {
		return NULL;
	}
	struct etat *e = view ? etat_de(view, false) : NULL;
	return bureau_numero(server, e ? e->bureau : ecran_idx(o, true));
}

/* action.c : true si l'action « aller au bureau / envoyer au bureau » a été traitée pour un écran secondaire */
bool
xiii_bureau_action(struct server *server, struct view *view, struct workspace *cible, bool envoyer)
{
	struct output *o = envoyer && view ? view->output : output_nearest_to_cursor(server);
	if (!par_ecran(o, server)) {
		return false;
	}
	int idx = bureau_index(server, cible);
	if (envoyer && view) {
		struct etat *e = etat_de(view, true);
		if (!e || !e->omni_par_ecran) {
			return false;
		}
		e->bureau = idx;
		e->ecran = o;
	} else {
		ecran_regler(o, idx);
	}
	ecran_appliquer(o);
	/* la barre d'OS XIII apprend que ce changement de bureau concernait un écran secondaire (pas le bureau principal) */
	const char *d = getenv("XDG_RUNTIME_DIR");
	char chemin[512];
	snprintf(chemin, sizeof(chemin), "%s/xiii-bureau-ecran", d ? d : "/tmp");
	FILE *f = fopen(chemin, "w");
	if (f) {
		fprintf(f, "%s %d\n", o->wlr_output ? o->wlr_output->name : "?", ecran_idx(o, true) + 1);
		fclose(f);
	}
	return true;
}

/* view_is_focusable() : une fenêtre cachée sur son écran ne prend pas le focus d'elle-même */
bool
xiii_vue_cachee(struct view *view)
{
	if (!pret) {
		return false;
	}
	struct etat *e = etat_de(view, false);
	return e && e->cachee;
}

/* une fenêtre cachée qu'on active (barre des tâches, Alt + Tab) : son écran passe à son bureau */
static void
ecran_reveler(struct view *view)
{
	struct etat *e = etat_de(view, false);
	if (e && e->cachee && e->ecran) {
		ecran_regler(e->ecran, e->bureau);
		ecran_appliquer(e->ecran);
	}
}

/* ------------------------------------------------------------------ bureaux sur l'écran principal seulement */
static struct output *
ecran_principal(struct server *server)
{
	struct output *o, *premier = NULL;
	wl_list_for_each(o, &server->outputs, link) {
		if (!output_is_usable(o)) {
			continue;
		}
		struct wlr_box b;
		wlr_output_layout_get_box(server->output_layout, o->wlr_output, &b);
		if (b.x <= 0 && b.y <= 0 && b.x + b.width > 0 && b.y + b.height > 0) {
			return o;
		}
		if (!premier) {
			premier = o;
		}
	}
	return premier;
}

void
xiii_ecran_maj(struct view *view)
{
	init(view->server);
	accroches_suivre(view);
	place_retenir(view);
	if (!view->mapped || !output_is_usable(view->output)) {
		return;
	}
	struct etat *e = etat_de(view, false);
	if (e && e->groupe) {
		groupes_ecrire();      /* une fenêtre décalée de son ancrage quitte le groupe */
	}
	bool secondaire = (rc.xiii_desktops_primary_only || rc.xiii_desktops_per_output)
		&& view->output != ecran_principal(view->server);
	if (secondaire && !view->visible_on_all_workspaces) {
		e = e ? e : etat_de(view, true);
		if (e) {
			view_toggle_visible_on_all_workspaces(view);
			e->omni_par_ecran = true;
		}
	} else if (!secondaire && e && e->omni_par_ecran) {
		e->omni_par_ecran = false;
		if (view->visible_on_all_workspaces) {
			view_toggle_visible_on_all_workspaces(view);
		}
		if (e->cachee) {
			vue_montrer(e, true);
		}
		e->ecran = NULL;
	}
	/* bureaux par écran : la fenêtre arrivée sur un écran secondaire prend le bureau affiché par cet écran */
	if (e && e->omni_par_ecran && e->ecran != view->output) {
		e->ecran = view->output;
		e->bureau = ecran_idx(view->output, true);
		if (e->cachee) {
			vue_montrer(e, true);
		}
	}
}
