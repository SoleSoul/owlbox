/* -*- indent-tabs-mode: nil; tab-width: 4; c-basic-offset: 4; -*-

   tests/animate.c for owlbox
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

/* A window that draws its next frame when the last one's callback comes, as
   video players and games do. Prints a dot for each. */
#define _GNU_SOURCE
#include "xdg-shell-client-protocol.h"
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

#define SIZE 200
#define BYTES (SIZE * SIZE * 4)

static struct wl_compositor *compositor;
static struct wl_shm *shm;
static struct xdg_wm_base *wm_base;
static struct wl_surface *surface;
static struct wl_buffer *buffers[2];
static unsigned frames;

static void draw(void);

static void frame_done(void *data, struct wl_callback *cb, uint32_t time)
{
    wl_callback_destroy(cb);
    ++frames;
    if (write(STDOUT_FILENO, ".", 1) == 1)
        draw();
}

static const struct wl_callback_listener frame_events = { frame_done };

static void draw(void)
{
    wl_callback_add_listener(wl_surface_frame(surface), &frame_events, NULL);
    wl_surface_attach(surface, buffers[frames % 2], 0, 0);
    wl_surface_damage(surface, 0, 0, SIZE, SIZE);
    wl_surface_commit(surface);
}

static void configure(void *data, struct xdg_surface *xdg, uint32_t serial)
{
    static int drawn;

    xdg_surface_ack_configure(xdg, serial);
    if (!drawn) draw();
    drawn = 1;
}

static void toplevel_configure(void *data, struct xdg_toplevel *toplevel,
                               int32_t w, int32_t h, struct wl_array *states)
{
}

static void toplevel_close(void *data, struct xdg_toplevel *toplevel)
{
    _exit(0);
}

static void ping(void *data, struct xdg_wm_base *base, uint32_t serial)
{
    xdg_wm_base_pong(base, serial);
}

static void global(void *data, struct wl_registry *r, uint32_t id,
                   const char *iface, uint32_t version)
{
    if (!strcmp(iface, wl_compositor_interface.name))
        compositor = wl_registry_bind(r, id, &wl_compositor_interface, 1);
    else if (!strcmp(iface, wl_shm_interface.name))
        shm = wl_registry_bind(r, id, &wl_shm_interface, 1);
    else if (!strcmp(iface, xdg_wm_base_interface.name))
        wm_base = wl_registry_bind(r, id, &xdg_wm_base_interface, 1);
}

static void removed(void *data, struct wl_registry *r, uint32_t id)
{
}

int main(void)
{
    static const struct wl_registry_listener globals = { global, removed };
    static const struct xdg_wm_base_listener base_events = { ping };
    static const struct xdg_surface_listener xdg_events = { configure };
    static const struct xdg_toplevel_listener toplevel_events = {
        .configure = toplevel_configure, .close = toplevel_close
    };
    struct wl_display *display = wl_display_connect(NULL);
    struct wl_shm_pool *pool;
    struct xdg_surface *xdg;
    struct xdg_toplevel *toplevel;
    char *pixels;
    int fd, i;

    if (!display) return 1;
    wl_registry_add_listener(wl_display_get_registry(display), &globals,
                             NULL);
    if (wl_display_roundtrip(display) < 0 || !compositor || !shm || !wm_base)
        return 1;
    xdg_wm_base_add_listener(wm_base, &base_events, NULL);

    fd = memfd_create("owlbox-test-animate", MFD_CLOEXEC);
    if (fd < 0 || ftruncate(fd, 2 * BYTES) < 0) return 1;
    pixels = mmap(NULL, 2 * BYTES, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (pixels == MAP_FAILED) return 1;
    memset(pixels, 0x40, BYTES);
    memset(pixels + BYTES, 0xc0, BYTES);
    pool = wl_shm_create_pool(shm, fd, 2 * BYTES);
    for (i = 0; i < 2; ++i)
        buffers[i] = wl_shm_pool_create_buffer(pool, i * BYTES, SIZE, SIZE,
                                               SIZE * 4,
                                               WL_SHM_FORMAT_XRGB8888);

    surface = wl_compositor_create_surface(compositor);
    xdg = xdg_wm_base_get_xdg_surface(wm_base, surface);
    xdg_surface_add_listener(xdg, &xdg_events, NULL);
    toplevel = xdg_surface_get_toplevel(xdg);
    xdg_toplevel_add_listener(toplevel, &toplevel_events, NULL);
    wl_surface_commit(surface);
    while (wl_display_dispatch(display) >= 0) {}
    return 1;
}
