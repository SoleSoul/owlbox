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
#include <libinput.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <wlr/backend.h>
#include <wlr/backend/libinput.h>
#include <wlr/interfaces/wlr_pointer.h>
#include <wlr/interfaces/wlr_touch.h>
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

     lose-renderer      the GPU is reset
     touch ID X Y       a finger touches the (one, 1280x720) screen
     drag ID X Y        it moves
     lift ID            it leaves
     touchpad           a touchpad is plugged in. What Owlbox sets on it is
                        written in the log */

static struct wlr_touch touchscreen;
static const struct wlr_touch_impl touchscreen_impl = { "test-touchscreen" };

static void touch(const gchar *what, gint id, gint x, gint y)
{
    if (!touchscreen.impl) {
        wlr_touch_init(&touchscreen, &touchscreen_impl, "test-touchscreen");
        wl_signal_emit_mutable(&server.backend->events.new_input,
                               &touchscreen.base);
    }
    if (!strcmp(what, "touch")) {
        struct wlr_touch_down_event ev = {
            &touchscreen, server_now_msec(), id, x / 1280., y / 720. };
        wl_signal_emit_mutable(&touchscreen.events.down, &ev);
    } else if (!strcmp(what, "drag")) {
        struct wlr_touch_motion_event ev = {
            &touchscreen, server_now_msec(), id, x / 1280., y / 720. };
        wl_signal_emit_mutable(&touchscreen.events.motion, &ev);
    } else {
        struct wlr_touch_up_event ev = {
            &touchscreen, server_now_msec(), id };
        wl_signal_emit_mutable(&touchscreen.events.up, &ev);
    }
    wl_signal_emit_mutable(&touchscreen.events.frame, NULL);
}

static struct wlr_pointer touchpad;
static const struct wlr_pointer_impl touchpad_impl = { "test-touchpad" };
/* only its address is used, by the functions below */
static gchar touchpad_handle;
#define IS_TOUCHPAD(ld) ((gpointer)(ld) == (gpointer)&touchpad_handle)

bool __real_wlr_input_device_is_libinput(struct wlr_input_device *dev);
bool __wrap_wlr_input_device_is_libinput(struct wlr_input_device *dev)
{
    return dev == &touchpad.base || __real_wlr_input_device_is_libinput(dev);
}

struct libinput_device* __real_wlr_libinput_get_device_handle(
    struct wlr_input_device *dev);
struct libinput_device* __wrap_wlr_libinput_get_device_handle(
    struct wlr_input_device *dev)
{
    return dev == &touchpad.base ? (gpointer)&touchpad_handle :
        __real_wlr_libinput_get_device_handle(dev);
}

int __real_libinput_device_config_tap_get_finger_count(
    struct libinput_device *ld);
int __wrap_libinput_device_config_tap_get_finger_count(
    struct libinput_device *ld)
{
    return IS_TOUCHPAD(ld) ? 3 :
        __real_libinput_device_config_tap_get_finger_count(ld);
}

int __real_libinput_device_config_scroll_has_natural_scroll(
    struct libinput_device *ld);
int __wrap_libinput_device_config_scroll_has_natural_scroll(
    struct libinput_device *ld)
{
    return IS_TOUCHPAD(ld) ||
        __real_libinput_device_config_scroll_has_natural_scroll(ld);
}

enum libinput_config_status __real_libinput_device_config_tap_set_enabled(
    struct libinput_device *ld, enum libinput_config_tap_state enable);
enum libinput_config_status __wrap_libinput_device_config_tap_set_enabled(
    struct libinput_device *ld, enum libinput_config_tap_state enable)
{
    if (!IS_TOUCHPAD(ld))
        return __real_libinput_device_config_tap_set_enabled(ld, enable);
    g_printerr("Test touchpad: tap %d\n", enable);
    return LIBINPUT_CONFIG_STATUS_SUCCESS;
}

enum libinput_config_status
__real_libinput_device_config_scroll_set_natural_scroll_enabled(
    struct libinput_device *ld, int enable);
enum libinput_config_status
__wrap_libinput_device_config_scroll_set_natural_scroll_enabled(
    struct libinput_device *ld, int enable)
{
    if (!IS_TOUCHPAD(ld))
        return __real_libinput_device_config_scroll_set_natural_scroll_enabled(
            ld, enable);
    g_printerr("Test touchpad: natural scroll %d\n", enable);
    return LIBINPUT_CONFIG_STATUS_SUCCESS;
}

static void plug_touchpad(void)
{
    if (touchpad.impl) return;
    wlr_pointer_init(&touchpad, &touchpad_impl, "test-touchpad");
    wl_signal_emit_mutable(&server.backend->events.new_input, &touchpad.base);
}

static void command(const gchar *line)
{
    gchar what[16];
    gint id, x = 0, y = 0;

    if (!strcmp(line, "lose-renderer"))
        wl_signal_emit_mutable(&server.renderer->events.lost, NULL);
    else if (!strcmp(line, "touchpad"))
        plug_touchpad();
    else if (sscanf(line, "%15s %d %d %d", what, &id, &x, &y) >= 2)
        touch(what, id, x, y);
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
