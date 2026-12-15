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

/* Let the compositor blank its outputs, then unlock on acknowledgement. */
#include "ext-session-lock-v1-client-protocol.h"
#include <string.h>

static struct ext_session_lock_manager_v1 *manager;
static int done;

static void global(void *data, struct wl_registry *r, uint32_t id,
                   const char *iface, uint32_t version)
{
    if (!strcmp(iface, ext_session_lock_manager_v1_interface.name))
        manager = wl_registry_bind(r, id,
                                   &ext_session_lock_manager_v1_interface, 1);
}

static void removed(void *data, struct wl_registry *r, uint32_t id)
{
}

static void locked(void *data, struct ext_session_lock_v1 *lock)
{
    ext_session_lock_v1_unlock_and_destroy(lock);
    done = 1;
}

static void finished(void *data, struct ext_session_lock_v1 *lock)
{
    ext_session_lock_v1_destroy(lock);
    done = -1;
}

int main(void)
{
    static const struct wl_registry_listener globals = { global, removed };
    static const struct ext_session_lock_v1_listener events = {
        locked, finished
    };
    struct wl_display *display = wl_display_connect(NULL);
    struct wl_registry *registry;
    struct ext_session_lock_v1 *lock;

    if (!display) return 1;
    registry = wl_display_get_registry(display);
    wl_registry_add_listener(registry, &globals, NULL);
    if (wl_display_roundtrip(display) < 0 || !manager) return 1;
    lock = ext_session_lock_manager_v1_lock(manager);
    ext_session_lock_v1_add_listener(lock, &events, NULL);
    while (!done && wl_display_dispatch(display) >= 0) {}
    if (wl_display_roundtrip(display) < 0) done = -1;
    ext_session_lock_manager_v1_destroy(manager);
    wl_registry_destroy(registry);
    wl_display_disconnect(display);
    return done != 1;
}
