/* -*- indent-tabs-mode: nil; tab-width: 4; c-basic-offset: 4; -*-

   tests/fail-frame.c for owlbox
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

#include "server.h"

#include <fcntl.h>
#include <glib.h>
#include <glib-unix.h>
#include <string.h>
#include <unistd.h>
#include <wlr/render/wlr_renderer.h>
#include <wlr/types/wlr_scene.h>

bool __real_wlr_scene_output_commit(struct wlr_scene_output *output,
    const struct wlr_scene_output_state_options *options);

bool __wrap_wlr_scene_output_commit(struct wlr_scene_output *output,
    const struct wlr_scene_output_state_options *options)
{
    const gchar *flag = g_getenv("OWLBOX_TEST_FAIL_FRAME");
    static guint failures;

    /* Bound the failure even if the compositor spins in its idle loop. */
    if (flag && failures < 100 && g_file_test(flag, G_FILE_TEST_EXISTS)) {
        ++failures;
        g_printerr("Rejected test frame\n");
        return false;
    }
    return __real_wlr_scene_output_commit(output, options);
}

/* ---- what hardware does, asked for in the FIFO OWLBOX_TEST_HARDWARE ----

     lose-renderer      the GPU is reset */

static void command(const gchar *line)
{
    if (!strcmp(line, "lose-renderer"))
        wl_signal_emit_mutable(&server.renderer->events.lost, NULL);
}

static gboolean read_commands(gint fd, GIOCondition cond, gpointer data)
{
    gchar buf[4096];
    gssize n = read(fd, buf, sizeof(buf) - 1);
    gchar **lines, **l;

    if (n <= 0) return G_SOURCE_CONTINUE;
    buf[n] = '\0';
    lines = g_strsplit(buf, "\n", 0);
    for (l = lines; *l; ++l)
        command(*l);
    g_strfreev(lines);
    return G_SOURCE_CONTINUE;
}

/* before main(), its main loop runs the source */
__attribute__((constructor)) static void hardware_init(void)
{
    const gchar *path = g_getenv("OWLBOX_TEST_HARDWARE");
    /* for writing too, so that it stays open without a writer */
    gint fd = path ? open(path, O_RDWR | O_NONBLOCK | O_CLOEXEC) : -1;

    if (fd >= 0)
        g_unix_fd_add(fd, G_IO_IN, read_commands, NULL);
}
