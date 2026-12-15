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

#include <glib.h>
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
