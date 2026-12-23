/* -*- indent-tabs-mode: nil; tab-width: 4; c-basic-offset: 4; -*-

   output.c for owlbox
   Copyright (c) 2026        owlbox contributors

   This program is free software; you can redistribute it and/or modify
   it under the terms of the GNU General Public License as published by
   the Free Software Foundation; either version 2 of the License, or
   (at your option) any later version.

   This program is distributed in the hope that it will be useful,
   but WITHOUT ANY WARRANTY; without even the implied warranty of
   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
   GNU General Public License for more details.

   See the COPYING file for a copy of the GNU General Public License.
*/

#include "output.h"
#include "server.h"
#include "screen.h"
#include "config.h"
#include "openbox.h"
#include "layers.h"
#include "seat.h"
#include "debug.h"

#include <stdlib.h>
#include <time.h>
#include <wlr/types/wlr_output_swapchain_manager.h>
#include <wlr/backend.h>
#include <wlr/types/wlr_output.h>
#include <wlr/types/wlr_output_layout.h>
#include <wlr/types/wlr_output_management_v1.h>
#include <wlr/types/wlr_output_power_management_v1.h>
#include <wlr/types/wlr_scene.h>
#include <wlr/util/log.h>

static gboolean applying_config;
static struct wl_listener new_output;
static struct wl_listener layout_change;
static struct wl_listener manager_apply;
static struct wl_listener manager_test;
static struct wl_listener power_set_mode;

/*! The monitors: enabled outputs sorted by position */
static GPtrArray *monitors = NULL;

static gint compare_outputs(gconstpointer a, gconstpointer b)
{
    const ObOutput *oa = *(ObOutput* const*)a;
    const ObOutput *ob = *(ObOutput* const*)b;
    if (oa->area.x != ob->area.x) return oa->area.x - ob->area.x;
    return oa->area.y - ob->area.y;
}

static void update_monitors(void)
{
    ObOutput *o;

    g_ptr_array_set_size(monitors, 0);
    wl_list_for_each(o, &server.outputs, link) {
        struct wlr_box box;

        o->in_layout = (o->wlr_output->enabled || o->powered_off) &&
            wlr_output_layout_get(server.output_layout, o->wlr_output);
        if (!o->in_layout) continue;

        wlr_output_layout_get_box(server.output_layout, o->wlr_output, &box);
        RECT_SET(o->area, box.x, box.y, box.width, box.height);
        g_ptr_array_add(monitors, o);
    }
    g_ptr_array_sort(monitors, compare_outputs);
}

guint output_count(void)
{
    return monitors ? monitors->len : 0;
}

ObOutput* output_nth(guint n)
{
    g_assert(n < monitors->len);
    return g_ptr_array_index(monitors, n);
}

ObOutput* output_from_wlr(struct wlr_output *wlr_output)
{
    ObOutput *o;
    wl_list_for_each(o, &server.outputs, link)
        if (o->wlr_output == wlr_output)
            return o;
    return NULL;
}

/* Tell output management clients (wlr-randr, kanshi) about the current
   configuration */
static void update_output_manager(void)
{
    struct wlr_output_configuration_v1 *config;
    ObOutput *o;

    if (!server.output_manager) return;

    config = wlr_output_configuration_v1_create();
    wl_list_for_each(o, &server.outputs, link) {
        struct wlr_output_configuration_head_v1 *head =
            wlr_output_configuration_head_v1_create(config, o->wlr_output);
        struct wlr_box box;

        wlr_output_layout_get_box(server.output_layout, o->wlr_output, &box);
        head->state.enabled = o->wlr_output->enabled || o->powered_off;
        if (!wlr_box_empty(&box)) {
            head->state.x = box.x;
            head->state.y = box.y;
        }
    }
    wlr_output_manager_v1_set_configuration(server.output_manager, config);
}

static void handle_layout_change(struct wl_listener *listener, void *data)
{
    if (applying_config) return;
    update_monitors();
    update_output_manager();

    if (server.root_rect) {
        struct wlr_box box;
        wlr_output_layout_get_box(server.output_layout, NULL, &box);
        wlr_scene_node_set_position(&server.root_rect->node, box.x, box.y);
        wlr_scene_rect_set_size(server.root_rect, box.width, box.height);
    }

    layers_lock_layout_changed();
    layers_arrange_all();

    if (ob_state() == OB_STATE_RUNNING ||
        ob_state() == OB_STATE_RECONFIGURING)
        screen_resize();

    seat_output_layout_changed();
}

static gboolean retry_frame(gpointer data)
{
    ObOutput *o = data;

    o->retry_timer = 0;
    if (o->wlr_output->enabled)
        wlr_output_schedule_frame(o->wlr_output);
    return G_SOURCE_REMOVE;
}

/* Draw again after a frame failed. Clients wait for their frame callbacks
   until one succeeds, so nothing else may ask for it. Scheduling a frame
   directly from a failed commit can keep the Wayland idle queue busy
   forever. Yield to input and other clients. */
static void schedule_retry(ObOutput *o)
{
    if (!o->retry_timer)
        o->retry_timer = g_timeout_add(50, retry_frame, o);
}

static void output_present(struct wl_listener *listener, void *data)
{
    ObOutput *o = wl_container_of(listener, o, present);
    struct wlr_output_event_present *ev = data;

    if (!o->lock_pending || !o->lock_submitted ||
        ev->commit_seq != o->lock_seq)
        return;
    o->lock_submitted = FALSE;
    if (!ev->presented) {
        schedule_retry(o);
        return;
    }
    ob_debug("Lock frame presented on %s", o->wlr_output->name);
    o->lock_pending = FALSE;
    layers_lock_check_presented();
}

static void output_frame(struct wl_listener *listener, void *data)
{
    ObOutput *output = wl_container_of(listener, output, frame);
    struct timespec now;

    if (!output->scene_output) return;
    if (output->lock_pending && output->retry_timer) return;
    if (wlr_scene_output_needs_frame(output->scene_output)) {
        if (!wlr_scene_output_commit(output->scene_output, NULL)) {
            schedule_retry(output);
            return;
        }
        if (output->lock_pending && !output->lock_submitted) {
            output->lock_seq = output->wlr_output->commit_seq;
            output->lock_submitted = TRUE;
        }
    }

    clock_gettime(CLOCK_MONOTONIC, &now);
    wlr_scene_output_send_frame_done(output->scene_output, &now);
}

static void output_request_state(struct wl_listener *listener, void *data)
{
    ObOutput *output = wl_container_of(listener, output, request_state);
    const struct wlr_output_event_request_state *event = data;
    if (wlr_output_commit_state(output->wlr_output, event->state) &&
        (event->state->committed & WLR_OUTPUT_STATE_MODE)) {
        output->default_width = output->wlr_output->width;
        output->default_height = output->wlr_output->height;
        output->default_refresh = output->wlr_output->refresh;
    }
}

static void output_destroy(struct wl_listener *listener, void *data)
{
    ObOutput *output = wl_container_of(listener, output, destroy);

    if (output->retry_timer) g_source_remove(output->retry_timer);
    layers_output_destroyed(output);

    wl_list_remove(&output->present.link);
    wl_list_remove(&output->frame.link);
    wl_list_remove(&output->request_state.link);
    wl_list_remove(&output->destroy.link);
    wl_list_remove(&output->link);
    g_free(output);

    /* the layout's change signal updates the monitors */
}

/* Find the rc.xml settings for an output */
static ObOutputConfig* find_config(struct wlr_output *wlr_output)
{
    GSList *it;
    for (it = config_outputs; it; it = g_slist_next(it)) {
        ObOutputConfig *oc = it->data;
        if (oc->name && (g_pattern_match_simple(oc->name, wlr_output->name) ||
                         (wlr_output->description &&
                          g_pattern_match_simple(oc->name,
                                                 wlr_output->description))))
            return oc;
    }
    return NULL;
}

static struct wlr_output_mode* find_mode(struct wlr_output *o,
                                         ObOutputConfig *oc)
{
    struct wlr_output_mode *m, *best = NULL;

    wl_list_for_each(m, &o->modes, link) {
        if (m->width != oc->width || m->height != oc->height)
            continue;
        if (oc->refresh) {
            if (abs(m->refresh - oc->refresh) < 1000 &&
                (!best || abs(m->refresh - oc->refresh) <
                 abs(best->refresh - oc->refresh)))
                best = m;
        } else if (!best || m->refresh > best->refresh)
            best = m;
    }
    return best;
}

/* Set up an output's state from the configuration (or the defaults), and
   put it in the layout */
static void configure_output(ObOutput *output)
{
    struct wlr_output *o = output->wlr_output;
    ObOutputConfig *oc = find_config(o);
    struct wlr_output_state state;
    gboolean enable = !oc || oc->enabled != 0;

    wlr_output_state_init(&state);
    wlr_output_state_set_enabled(&state, enable);
    if (enable) {
        struct wlr_output_mode *mode = NULL;

        if (oc && oc->width > 0 && oc->height > 0) {
            mode = find_mode(o, oc);
            if (!mode && wl_list_empty(&o->modes))
                wlr_output_state_set_custom_mode(&state, oc->width,
                                                 oc->height, oc->refresh);
            else if (!mode)
                g_message("Output %s has no mode %dx%d, using its "
                          "preferred mode", o->name, oc->width, oc->height);
        } else if (wl_list_empty(&o->modes) && output->default_width > 0 &&
                   output->default_height > 0)
            wlr_output_state_set_custom_mode(&state, output->default_width,
                                             output->default_height,
                                             output->default_refresh);
        if (!mode && !wl_list_empty(&o->modes))
            mode = wlr_output_preferred_mode(o);
        if (mode)
            wlr_output_state_set_mode(&state, mode);

        wlr_output_state_set_scale(&state, oc && oc->scale > 0 ? oc->scale : 1);
        wlr_output_state_set_transform(&state, oc && oc->transform >= 0 ?
                                       oc->transform : WL_OUTPUT_TRANSFORM_NORMAL);
        if ((oc && oc->adaptive_sync >= 0) ||
            o->adaptive_sync_status == WLR_OUTPUT_ADAPTIVE_SYNC_ENABLED)
            wlr_output_state_set_adaptive_sync_enabled(
                &state, oc && oc->adaptive_sync > 0);
    }

    if (!wlr_output_commit_state(o, &state) && enable) {
        /* try again with only the preferred mode */
        struct wlr_output_mode *mode = wlr_output_preferred_mode(o);
        g_message("Unable to apply the configuration for output %s",
                  o->name);
        wlr_output_state_finish(&state);
        wlr_output_state_init(&state);
        wlr_output_state_set_enabled(&state, TRUE);
        if (mode)
            wlr_output_state_set_mode(&state, mode);
        wlr_output_commit_state(o, &state);
    }
    wlr_output_state_finish(&state);

    if (o->enabled || !enable) {
        output->powered_off = FALSE;
        output->configure_on_wake = FALSE;
    } else if (output->powered_off)
        return; /* waking failed, keep the logical monitor */

    if (o->enabled) {
        struct wlr_output_layout_output *lo;

        if (oc && oc->pos_set)
            lo = wlr_output_layout_add(server.output_layout, o,
                                       oc->x, oc->y);
        else
            lo = wlr_output_layout_add_auto(server.output_layout, o);
        if (!output->scene_output)
            output->scene_output = wlr_scene_output_create(server.scene, o);
        wlr_scene_output_layout_add_output(server.scene_layout, lo,
                                           output->scene_output);
    } else {
        wlr_output_layout_remove(server.output_layout, o);
        if (output->scene_output) {
            wlr_scene_output_destroy(output->scene_output);
            output->scene_output = NULL;
        }
    }
}

static void handle_new_output(struct wl_listener *listener, void *data)
{
    struct wlr_output *wlr_output = data;
    ObOutput *output;

    if (!wlr_output_init_render(wlr_output, server.allocator,
                                server.renderer))
    {
        g_message("Unable to initialize rendering for output %s",
                  wlr_output->name);
        return;
    }

    output = g_new0(ObOutput, 1);
    output->wlr_output = wlr_output;
    output->default_width = wlr_output->width;
    output->default_height = wlr_output->height;
    output->default_refresh = wlr_output->refresh;
    wlr_output->data = output;
    wl_list_insert(server.outputs.prev, &output->link);

    output->present.notify = output_present;
    wl_signal_add(&wlr_output->events.present, &output->present);
    output->frame.notify = output_frame;
    wl_signal_add(&wlr_output->events.frame, &output->frame);
    output->request_state.notify = output_request_state;
    wl_signal_add(&wlr_output->events.request_state, &output->request_state);
    output->destroy.notify = output_destroy;
    wl_signal_add(&wlr_output->events.destroy, &output->destroy);

    ob_debug("New output %s (%s)", wlr_output->name,
             wlr_output->description ? wlr_output->description : "");

    configure_output(output);
}

void output_damage_all(struct wlr_output *o)
{
    pixman_region32_t whole;
    struct wlr_output_event_damage ev = { o, &whole };

    pixman_region32_init_rect(&whole, 0, 0, o->width, o->height);
    wl_signal_emit_mutable(&o->events.damage, &ev);
    pixman_region32_fini(&whole);
}

void output_reconfigure(void)
{
    ObOutput *o;
    wl_list_for_each(o, &server.outputs, link) {
        ObOutputConfig *oc = find_config(o->wlr_output);
        /* A sleeping monitor stays in the layout. Apply its new mode
           when waking, but honor an explicit disable immediately. */
        if (o->powered_off && (!oc || oc->enabled != 0))
            o->configure_on_wake = TRUE;
        else
            configure_output(o);
    }
}

/* Prepare all the buffers and test the whole configuration, including
   shared backend limits, before changing any output. */
static gboolean commit_heads(struct wlr_output_configuration_v1 *config,
                             gboolean test, gboolean *attempted)
{
    struct wlr_output_swapchain_manager manager;
    struct wlr_backend_output_state *states;
    size_t i, len;
    gboolean ok = FALSE;

    states = wlr_output_configuration_v1_build_state(config, &len);
    if (!states) return FALSE;
    wlr_output_swapchain_manager_init(&manager, server.backend);
    if (!wlr_output_swapchain_manager_prepare(&manager, states, len))
        goto done;
    if (test) {
        ok = TRUE;
        goto done;
    }
    for (i = 0; i < len; ++i) {
        struct wlr_output_state *state = &states[i].base;
        ObOutput *o = output_from_wlr(states[i].output);
        struct wlr_scene_output_state_options options = {0};

        if (!state->enabled) continue;
        if (!o) goto done;
        if (!o->scene_output)
            o->scene_output = wlr_scene_output_create(server.scene,
                                                       o->wlr_output);
        options.swapchain = wlr_output_swapchain_manager_get_swapchain(
            &manager, o->wlr_output);
        if (!o->scene_output ||
            !wlr_scene_output_build_state(o->scene_output, state, &options))
            goto done;
    }
    *attempted = TRUE;
    ok = wlr_backend_commit(server.backend, states, len);
    if (ok) wlr_output_swapchain_manager_apply(&manager);

done:
    for (i = 0; i < len; ++i)
        wlr_output_state_finish(&states[i].base);
    free(states);
    wlr_output_swapchain_manager_finish(&manager);
    return ok;
}

/* Backends spanning several devices can still fail partway through. Keep
   the old states until the commit succeeds. Layout positions change last. */
static void apply_manager_config(struct wlr_output_configuration_v1 *config,
                                 gboolean test)
{
    struct wlr_output_configuration_head_v1 *head;
    struct wlr_output_configuration_v1 *saved = NULL;
    gboolean attempted = FALSE, ok = FALSE;

    if (!test) {
        saved = wlr_output_configuration_v1_create();
        if (!saved) goto reply;
        wl_list_for_each(head, &config->heads, link)
            if (!wlr_output_configuration_head_v1_create(saved,
                                                          head->state.output))
                goto reply;
        applying_config = TRUE;
    }
    ok = commit_heads(config, test, &attempted);
    if (!ok && attempted && !commit_heads(saved, FALSE, &attempted))
        g_warning("Could not restore the previous output configuration");

    if (!test && ok) {
        wl_list_for_each(head, &config->heads, link) {
            struct wlr_output *o = head->state.output;
            ObOutput *output = output_from_wlr(o);

            if (!output) continue;
            output->powered_off = FALSE;
            output->configure_on_wake = FALSE;
            if (head->state.enabled) {
                struct wlr_output_layout_output *lo =
                    wlr_output_layout_add(server.output_layout, o,
                                          head->state.x, head->state.y);
                if (!output->scene_output)
                    output->scene_output =
                        wlr_scene_output_create(server.scene, o);
                wlr_scene_output_layout_add_output(server.scene_layout, lo,
                                                   output->scene_output);
            } else {
                wlr_output_layout_remove(server.output_layout, o);
                if (output->scene_output) {
                    wlr_scene_output_destroy(output->scene_output);
                    output->scene_output = NULL;
                }
            }
        }
    }

    if (!test) {
        ObOutput *o;

        applying_config = FALSE;
        wl_list_for_each(o, &server.outputs, link) {
            if (o->scene_output && !wlr_output_layout_get(server.output_layout,
                                                         o->wlr_output)) {
                wlr_scene_output_destroy(o->scene_output);
                o->scene_output = NULL;
            }
        }
        if (attempted) handle_layout_change(NULL, NULL);
    }
reply:
    if (saved) wlr_output_configuration_v1_destroy(saved);
    if (ok)
        wlr_output_configuration_v1_send_succeeded(config);
    else
        wlr_output_configuration_v1_send_failed(config);
    wlr_output_configuration_v1_destroy(config);
}

static void handle_manager_apply(struct wl_listener *listener, void *data)
{
    apply_manager_config(data, FALSE);
}

static void handle_manager_test(struct wl_listener *listener, void *data)
{
    apply_manager_config(data, TRUE);
}

void output_set_power(ObOutput *o, gboolean on)
{
    struct wlr_output_state state;

    if (!o || o->powered_off == !on) return;
    /* a monitor turned off in the configuration isn't powered */
    if (!on && !o->wlr_output->enabled) return;
    if (on && o->configure_on_wake) {
        configure_output(o);
        layers_lock_layout_changed();
        return;
    }

    wlr_output_state_init(&state);
    wlr_output_state_set_enabled(&state, on);
    if (wlr_output_commit_state(o->wlr_output, &state)) {
        o->powered_off = !on;
        layers_lock_layout_changed();
    }
    wlr_output_state_finish(&state);
}

void output_set_power_all(gboolean on)
{
    ObOutput *o;

    wl_list_for_each(o, &server.outputs, link)
        if (o->in_layout)
            output_set_power(o, on);
}

static void handle_power_set_mode(struct wl_listener *listener, void *data)
{
    struct wlr_output_power_v1_set_mode_event *event = data;

    output_set_power(output_from_wlr(event->output),
                     event->mode == ZWLR_OUTPUT_POWER_V1_MODE_ON);
}

void output_init(void)
{
    monitors = g_ptr_array_new();
    wl_list_init(&server.outputs);

    new_output.notify = handle_new_output;
    wl_signal_add(&server.backend->events.new_output, &new_output);

    layout_change.notify = handle_layout_change;
    wl_signal_add(&server.output_layout->events.change, &layout_change);

    server.output_manager = wlr_output_manager_v1_create(server.display);
    manager_apply.notify = handle_manager_apply;
    wl_signal_add(&server.output_manager->events.apply, &manager_apply);
    manager_test.notify = handle_manager_test;
    wl_signal_add(&server.output_manager->events.test, &manager_test);

    server.output_power = wlr_output_power_manager_v1_create(server.display);
    power_set_mode.notify = handle_power_set_mode;
    wl_signal_add(&server.output_power->events.set_mode, &power_set_mode);
}

void output_backend_gone(void)
{
    wl_list_remove(&new_output.link);
    wl_list_init(&new_output.link);
}

void output_finish(void)
{
    wl_list_remove(&new_output.link);
    wl_list_remove(&layout_change.link);
    wl_list_remove(&manager_apply.link);
    wl_list_remove(&manager_test.link);
    wl_list_remove(&power_set_mode.link);
    g_ptr_array_free(monitors, TRUE);
    monitors = NULL;
}
