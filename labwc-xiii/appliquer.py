#!/usr/bin/env python3
# OS XIII — applique les ajouts XIII au code de labwc 0.8.3 (dossier passé en argument) : copie xiii.c / xiii.h et branche
# quelques appels dans le code d'origine. Chaque insertion est vérifiée : si labwc change, la construction s'arrête net.
#   python3 appliquer.py /chemin/vers/labwc-0.8.3
# Application développée par Matthieu Lamotte.
import os, sys, shutil

D = sys.argv[1]
ICI = os.path.dirname(os.path.abspath(__file__))
for f in ("xiii.c", "xiii-bureau.c"): shutil.copy(os.path.join(ICI, f), os.path.join(D, "src", f))
shutil.copy(os.path.join(ICI, "xiii.h"), os.path.join(D, "include", "xiii.h"))


def modifier(fichier, avant, apres, une_fois=True):
    p = os.path.join(D, fichier); s = open(p).read()
    if apres in s: return
    if avant not in s: sys.exit("labwc-xiii : repère introuvable dans %s :\n%s" % (fichier, avant))
    s = s.replace(avant, apres, 1 if une_fois else -1); open(p, "w").write(s)


def inclure(fichier, apres_ligne):
    modifier(fichier, apres_ligne, apres_ligne + '\n#include "xiii.h"')


# réglages <xiii>…</xiii> de rc.xml
modifier("include/config/rcxml.h", "\tint gap;\n", "\tint gap;\n\n\t/* OS XIII */\n\tbool xiii_animations;\n\tint xiii_anim_ms;\n\tbool xiii_ontop_frame;\n"
         "\tchar *xiii_ontop_color;\n\tbool xiii_shake;\n\tchar *xiii_maximize_hover_cmd;\n\tbool xiii_snap_groups;\n\tbool xiii_desktops_primary_only;\n\tbool xiii_desktops_per_output;\n\tbool xiii_places;\n\tint xiii_inactive_opacity;\n")
modifier("src/config/rcxml.c", '\t} else if (!strcmp(nodename, "gap.core")) {',
         '\t} else if (!strcasecmp(nodename, "animations.xiii")) {\n\t\tset_bool(content, &rc.xiii_animations);\n'
         '\t} else if (!strcasecmp(nodename, "animationDuration.xiii")) {\n\t\trc.xiii_anim_ms = atoi(content);\n'
         '\t} else if (!strcasecmp(nodename, "ontopFrame.xiii")) {\n\t\tset_bool(content, &rc.xiii_ontop_frame);\n'
         '\t} else if (!strcasecmp(nodename, "ontopColor.xiii")) {\n\t\txstrdup_replace(rc.xiii_ontop_color, content);\n'
         '\t} else if (!strcasecmp(nodename, "shake.xiii")) {\n\t\tset_bool(content, &rc.xiii_shake);\n'
         '\t} else if (!strcasecmp(nodename, "maximizeHoverCommand.xiii")) {\n\t\txstrdup_replace(rc.xiii_maximize_hover_cmd, content);\n'
         '\t} else if (!strcasecmp(nodename, "snapGroups.xiii")) {\n\t\tset_bool(content, &rc.xiii_snap_groups);\n'
         '\t} else if (!strcasecmp(nodename, "desktopsPrimaryOnly.xiii")) {\n\t\tset_bool(content, &rc.xiii_desktops_primary_only);\n'
         '\t} else if (!strcasecmp(nodename, "desktopsPerOutput.xiii")) {\n\t\tset_bool(content, &rc.xiii_desktops_per_output);\n'
         '\t} else if (!strcasecmp(nodename, "rememberPlaces.xiii")) {\n\t\tset_bool(content, &rc.xiii_places);\n'
         '\t} else if (!strcasecmp(nodename, "inactiveOpacity.xiii")) {\n\t\trc.xiii_inactive_opacity = atoi(content);\n'
         '\t} else if (!strcmp(nodename, "gap.core")) {')
modifier("src/config/rcxml.c", "\trc.gap = 0;\n", '\trc.gap = 0;\n\trc.xiii_animations = true;\n\trc.xiii_anim_ms = 200;\n\trc.xiii_ontop_frame = true;\n'
         '\txstrdup_replace(rc.xiii_ontop_color, "#f0b378");\n\trc.xiii_shake = true;\n\tzfree(rc.xiii_maximize_hover_cmd);\n'
         '\trc.xiii_snap_groups = true;\n\trc.xiii_desktops_primary_only = false;\n\trc.xiii_desktops_per_output = false;\n\trc.xiii_places = true;\n\trc.xiii_inactive_opacity = 100;\n')
modifier("src/meson.build", "  'workspaces.c',\n", "  'workspaces.c',\n  'xiii.c',\n  'xiii-bureau.c',\n")

# animations : ouverture (et retour d'une fenêtre réduite), réduction
inclure("src/view-impl-common.c", '#include "view-impl-common.h"')
modifier("src/view-impl-common.c", '\twlr_log(WLR_DEBUG, "[map] identifier=%s, title=%s",', '\txiii_place_retrouver(view);\n\txiii_anim_ouverture(view);\n\n\twlr_log(WLR_DEBUG, "[map] identifier=%s, title=%s",')
inclure("src/view.c", '#include "view.h"')
modifier("src/view.c", "view_minimize(struct view *view, bool minimized)\n{\n\tassert(view);\n",
         "view_minimize(struct view *view, bool minimized)\n{\n\tassert(view);\n\tif (minimized && xiii_anim_reduction(view)) {\n\t\treturn;\n\t}\n")
modifier("src/view.c", "\tsnap_constraints_invalidate(view);\n\n\tif (view->mappable.connected) {",
         "\tsnap_constraints_invalidate(view);\n\txiii_view_oubliee(view);\n\n\tif (view->mappable.connected) {")
# cadre des fenêtres « toujours au premier plan »
modifier("src/view.c", "\t} else {\n\t\twlr_scene_node_reparent(&view->scene_tree->node,\n\t\t\tview->server->view_tree_always_on_top);\n\t}\n}",
         "\t} else {\n\t\twlr_scene_node_reparent(&view->scene_tree->node,\n\t\t\tview->server->view_tree_always_on_top);\n\t}\n\txiii_cadre_maj(view);\n}")
modifier("src/view.c", "\twlr_scene_node_set_position(&view->scene_tree->node,\n\t\tview->current.x, view->current.y);\n\t/*\n\t * Only floating views change output when moved.",
         "\twlr_scene_node_set_position(&view->scene_tree->node,\n\t\tview->current.x, view->current.y);\n\txiii_cadre_maj(view);\n\t/*\n\t * Only floating views change output when moved.")
inclure("src/ssd/ssd-border.c", '#include "view.h"')
modifier("src/ssd/ssd-border.c", "\tstruct view *view = ssd->view;\n\tif (view->maximized == VIEW_AXIS_BOTH\n\t\t\t&& ssd->border.tree->node.enabled) {",
         "\tstruct view *view = ssd->view;\n\txiii_cadre_maj(view);\n\tif (view->maximized == VIEW_AXIS_BOTH\n\t\t\t&& ssd->border.tree->node.enabled) {")
# secouer une fenêtre pour réduire les autres
inclure("src/input/cursor.c", '#include "view.h"')
modifier("src/input/cursor.c", "\tstruct view *view = server->grabbed_view;\n\n\tint x = server->grab_box.x + (server->seat.cursor->x - server->grab_x);",
         "\tstruct view *view = server->grabbed_view;\n\txiii_secouer(view, server->seat.cursor->x, time);\n\n\tint x = server->grab_box.x + (server->seat.cursor->x - server->grab_x);")
# survol du bouton Agrandir
inclure("src/ssd/ssd-titlebar.c", '#include "view.h"')
modifier("src/ssd/ssd-titlebar.c", "\tif (button) {\n\t\tupdate_button_state(button, LAB_BS_HOVERD, true);\n\t\thover_state->view = button->view;\n\t\thover_state->button = button;\n\t}\n}",
         "\tif (button) {\n\t\tupdate_button_state(button, LAB_BS_HOVERD, true);\n\t\thover_state->view = button->view;\n\t\thover_state->button = button;\n\t}\n"
         "\txiii_survol_bouton(button ? button->view : NULL, button ? (int)button->type : 0);\n}")
# version : « labwc 0.8.3 (OS XIII) »
modifier("meson.build", "version: '0.8.3',", "version: '0.8.3-xiii',")
# groupes d'ancrage, Scène, écrans
modifier("src/view.c", "\tif (minimized && xiii_anim_reduction(view)) {\n\t\treturn;\n\t}\n",
         "\tif (minimized && xiii_anim_reduction(view)) {\n\t\treturn;\n\t}\n\tif (!minimized) {\n\t\txiii_restauration(view);\n\t}\n")
modifier("src/view.c", "\tview->tiled = edge;\n\tview_notify_tiled(view);\n\tview_apply_tiled_geometry(view);\n}",
         "\tview->tiled = edge;\n\tview_notify_tiled(view);\n\tview_apply_tiled_geometry(view);\n\txiii_ancrage(view);\n}")
modifier("src/view.c", "\tview->tiled_region = region;\n\tview_notify_tiled(view);\n\tview_apply_region_geometry(view);\n}",
         "\tview->tiled_region = region;\n\tview_notify_tiled(view);\n\tview_apply_region_geometry(view);\n\txiii_ancrage(view);\n}")
modifier("src/view.c", "\tif (view_is_floating(view)) {\n\t\tview_discover_output(view, NULL);\n\t}\n",
         "\tif (view_is_floating(view)) {\n\t\tview_discover_output(view, NULL);\n\t}\n\txiii_ecran_maj(view);\n")
modifier("src/view.c", "\txiii_view_oubliee(view);\n", "\txiii_view_oubliee(view);\n\txiii_bureau_oubliee(view);\n")
modifier("src/view.c", "view_minimize(struct view *view, bool minimized)\n{\n\tassert(view);\n",
         "view_minimize(struct view *view, bool minimized)\n{\n\tassert(view);\n\txiii_accroches_reduire(view, minimized);\n")
modifier("src/view-impl-common.c", "\txiii_anim_ouverture(view);\n", "\txiii_anim_ouverture(view);\n\txiii_ecran_maj(view);\n")
inclure("src/desktop.c", '#include "view.h"')
modifier("src/desktop.c", "\tif (raise) {\n\t\tview_move_to_front(view);\n\t}\n}",
         "\tif (raise) {\n\t\tview_move_to_front(view);\n\t}\n\txiii_focus(view, raise);\n}")
inclure("src/server.c", '#include "view.h"')
modifier("src/server.c", "\tserver->wl_event_loop = event_loop;\n", "\tserver->wl_event_loop = event_loop;\n\txiii_bureau_init(server);\n")
inclure("src/action.c", '#include "view.h"')
modifier("src/action.c", "\t\t\t\tstruct workspace *target = workspaces_find(\n\t\t\t\t\tserver->workspaces.current, to, wrap);\n\t\t\t\tif (!target) {\n\t\t\t\t\tbreak;\n\t\t\t\t}\n",
         "\t\t\t\tstruct workspace *ancre_xiii = xiii_ancre_bureau(server,\n\t\t\t\t\taction->type == ACTION_TYPE_SEND_TO_DESKTOP ? view : NULL);\n"
         "\t\t\t\tstruct workspace *target = workspaces_find(\n\t\t\t\t\tancre_xiii ? ancre_xiii : server->workspaces.current, to, wrap);\n\t\t\t\tif (!target) {\n\t\t\t\t\tbreak;\n\t\t\t\t}\n"
         "\t\t\t\tif (xiii_bureau_action(server, view, target,\n\t\t\t\t\t\taction->type == ACTION_TYPE_SEND_TO_DESKTOP)) {\n\t\t\t\t\tbreak;\n\t\t\t\t}\n")
modifier("src/view.c", "\tif (view_wants_focus(view) != VIEW_WANTS_FOCUS_ALWAYS) {\n\t\treturn false;\n\t}\n\treturn (view->mapped || view->minimized);",
         "\tif (view_wants_focus(view) != VIEW_WANTS_FOCUS_ALWAYS) {\n\t\treturn false;\n\t}\n\tif (xiii_vue_cachee(view)) {\n\t\treturn false;\n\t}\n\treturn (view->mapped || view->minimized);")
# Correction reprise de labwc 0.9.0 (#2846) : un programme tué pendant qu'un de ses menus est ouvert fermait TOUTE la session
# (le menu survivait à sa fenêtre et labwc relisait une mémoire déjà rendue). On ferme les menus avant leur fenêtre.
BOUCLE = "\tstruct wlr_xdg_popup *%s, *tmp;\n\twl_list_for_each_safe(%s, tmp, &%s->popups, link) {\n\t\twlr_xdg_popup_destroy(%s);\n\t}\n\n"
modifier("src/xdg.c", "\txdg_toplevel_view->xdg_surface->data = NULL;\n\txdg_toplevel_view->xdg_surface = NULL;\n",
         BOUCLE % ("popup", "popup", "xdg_toplevel_view->xdg_surface", "popup") + "\txdg_toplevel_view->xdg_surface->data = NULL;\n\txdg_toplevel_view->xdg_surface = NULL;\n")
modifier("src/xdg-popup.c", "\tstruct xdg_popup *popup = wl_container_of(listener, popup, destroy);\n",
         "\tstruct xdg_popup *popup = wl_container_of(listener, popup, destroy);\n\n" + BOUCLE % ("enfant", "enfant", "popup->wlr_popup->base", "enfant"))
modifier("src/layers.c", "\tstruct lab_layer_popup *popup =\n\t\twl_container_of(listener, popup, destroy);\n",
         "\tstruct lab_layer_popup *popup =\n\t\twl_container_of(listener, popup, destroy);\n\n" + BOUCLE % ("enfant", "enfant", "popup->wlr_popup->base", "enfant"))
print("labwc-xiii : ajouts appliqués")
