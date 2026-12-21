/* -*- indent-tabs-mode: nil; tab-width: 4; c-basic-offset: 4; -*-

   tests/lock.c for owlbox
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

/* Let the compositor blank its outputs, then unlock on acknowledgement.

   With an argument, be a screen locker: show a surface on each output, print
   "enter <output>" when its surface gets the keyboard and "key <code>" for
   each key pressed, and unlock with Escape. */
#define _GNU_SOURCE
#include "ext-session-lock-v1-client-protocol.h"
#include <linux/input-event-codes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

typedef struct Output {
    struct Output *next;
    uint32_t id;
    char *name;
    struct wl_output *output;
    struct wl_surface *surface;
    struct ext_session_lock_surface_v1 *lock_surface;
} Output;

static struct wl_compositor *compositor;
static struct wl_shm *shm;
static struct ext_session_lock_manager_v1 *manager;
static struct ext_session_lock_v1 *lock;
static Output *outputs;
static int locker;
static int done;

/* ---- the surfaces ---- */

static void lock_configure(void *data, struct ext_session_lock_surface_v1 *ls,
                           uint32_t serial, uint32_t w, uint32_t h)
{
    Output *o = data;
    struct wl_shm_pool *pool;
    struct wl_buffer *buffer;
    int fd = memfd_create("owlbox-test-lock", MFD_CLOEXEC);

    if (fd < 0 || ftruncate(fd, w * h * 4) < 0) exit(1);
    pool = wl_shm_create_pool(shm, fd, w * h * 4);
    buffer = wl_shm_pool_create_buffer(pool, 0, w, h, w * 4,
                                       WL_SHM_FORMAT_XRGB8888);
    wl_shm_pool_destroy(pool);
    close(fd);
    ext_session_lock_surface_v1_ack_configure(ls, serial);
    wl_surface_attach(o->surface, buffer, 0, 0);
    wl_surface_damage(o->surface, 0, 0, w, h);
    wl_surface_commit(o->surface);
}

static void show(Output *o)
{
    static const struct ext_session_lock_surface_v1_listener events = {
        lock_configure
    };

    o->surface = wl_compositor_create_surface(compositor);
    o->lock_surface = ext_session_lock_v1_get_lock_surface(lock, o->surface,
                                                           o->output);
    ext_session_lock_surface_v1_add_listener(o->lock_surface, &events, o);
}

static void output_name(void *data, struct wl_output *output,
                        const char *name)
{
    Output *o = data;
    free(o->name);
    o->name = strdup(name);
}

static void output_geometry(void *data, struct wl_output *output, int32_t x,
                            int32_t y, int32_t w, int32_t h, int32_t subpixel,
                            const char *make, const char *model,
                            int32_t transform)
{
}

static void output_mode(void *data, struct wl_output *output, uint32_t flags,
                        int32_t w, int32_t h, int32_t refresh)
{
}

static void output_done(void *data, struct wl_output *output)
{
}

static void output_scale(void *data, struct wl_output *output, int32_t scale)
{
}

static void output_description(void *data, struct wl_output *output,
                               const char *description)
{
}

/* ---- the keyboard ---- */

static void keyboard_keymap(void *data, struct wl_keyboard *kb,
                            uint32_t format, int32_t fd, uint32_t size)
{
    close(fd);
}

static void keyboard_enter(void *data, struct wl_keyboard *kb,
                           uint32_t serial, struct wl_surface *surface,
                           struct wl_array *keys)
{
    Output *o;
    for (o = outputs; o; o = o->next)
        if (surface && o->surface == surface)
            printf("enter %s\n", o->name);
}

static void keyboard_leave(void *data, struct wl_keyboard *kb,
                           uint32_t serial, struct wl_surface *surface)
{
}

static void keyboard_key(void *data, struct wl_keyboard *kb, uint32_t serial,
                         uint32_t time, uint32_t key, uint32_t state)
{
    if (state != WL_KEYBOARD_KEY_STATE_PRESSED) return;
    printf("key %u\n", key);
    if (key == KEY_ESC) {
        ext_session_lock_v1_unlock_and_destroy(lock);
        done = 1;
    }
}

static void keyboard_modifiers(void *data, struct wl_keyboard *kb,
                               uint32_t serial, uint32_t depressed,
                               uint32_t latched, uint32_t locked,
                               uint32_t group)
{
}

/* ---- setup ---- */

static void global(void *data, struct wl_registry *r, uint32_t id,
                   const char *iface, uint32_t version)
{
    static const struct wl_output_listener output_events = {
        output_geometry, output_mode, output_done, output_scale, output_name,
        output_description
    };
    static const struct wl_keyboard_listener keyboard_events = {
        .keymap = keyboard_keymap, .enter = keyboard_enter,
        .leave = keyboard_leave, .key = keyboard_key,
        .modifiers = keyboard_modifiers
    };

    if (!strcmp(iface, ext_session_lock_manager_v1_interface.name))
        manager = wl_registry_bind(r, id,
                                   &ext_session_lock_manager_v1_interface, 1);
    if (!locker) return;
    if (!strcmp(iface, wl_compositor_interface.name))
        compositor = wl_registry_bind(r, id, &wl_compositor_interface, 1);
    else if (!strcmp(iface, wl_shm_interface.name))
        shm = wl_registry_bind(r, id, &wl_shm_interface, 1);
    else if (!strcmp(iface, wl_seat_interface.name))
        wl_keyboard_add_listener(
            wl_seat_get_keyboard(wl_registry_bind(r, id, &wl_seat_interface,
                                                  1)),
            &keyboard_events, NULL);
    else if (!strcmp(iface, wl_output_interface.name)) {
        Output *o = calloc(1, sizeof(*o));
        o->id = id;
        o->output = wl_registry_bind(r, id, &wl_output_interface, 4);
        wl_output_add_listener(o->output, &output_events, o);
        o->next = outputs;
        outputs = o;
        if (lock) show(o);
    }
}

static void removed(void *data, struct wl_registry *r, uint32_t id)
{
    Output **p, *o;

    for (p = &outputs; (o = *p); p = &o->next)
        if (o->id == id) {
            *p = o->next;
            ext_session_lock_surface_v1_destroy(o->lock_surface);
            wl_surface_destroy(o->surface);
            wl_output_destroy(o->output);
            free(o->name);
            free(o);
            return;
        }
}

static void locked(void *data, struct ext_session_lock_v1 *l)
{
    if (locker) return;
    ext_session_lock_v1_unlock_and_destroy(l);
    done = 1;
}

static void finished(void *data, struct ext_session_lock_v1 *l)
{
    ext_session_lock_v1_destroy(l);
    done = -1;
}

int main(int argc, char **argv)
{
    static const struct wl_registry_listener globals = { global, removed };
    static const struct ext_session_lock_v1_listener events = {
        locked, finished
    };
    struct wl_display *display = wl_display_connect(NULL);
    struct wl_registry *registry;
    Output *o;

    locker = argc > 1;
    setvbuf(stdout, NULL, _IOLBF, 0);
    if (!display) return 1;
    registry = wl_display_get_registry(display);
    wl_registry_add_listener(registry, &globals, NULL);
    if (wl_display_roundtrip(display) < 0 || !manager) return 1;
    /* the outputs' names */
    if (wl_display_roundtrip(display) < 0) return 1;
    lock = ext_session_lock_manager_v1_lock(manager);
    ext_session_lock_v1_add_listener(lock, &events, NULL);
    for (o = outputs; o; o = o->next)
        show(o);
    while (!done && wl_display_dispatch(display) >= 0) {}
    if (wl_display_roundtrip(display) < 0) done = -1;
    ext_session_lock_manager_v1_destroy(manager);
    wl_registry_destroy(registry);
    wl_display_disconnect(display);
    return done != 1;
}
