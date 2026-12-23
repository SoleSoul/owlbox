/* -*- indent-tabs-mode: nil; tab-width: 4; c-basic-offset: 4; -*-

   output.h for owlbox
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

/* Outputs are what Openbox calls monitors (Xinerama screens).  The enabled
   outputs, ordered left to right then top to bottom, are the monitors that
   screen.c works with. */

#ifndef __ob_output_h
#define __ob_output_h

#include "geom.h"

#include <glib.h>
#include <wayland-server-core.h>

struct wlr_output;
struct wlr_scene_output;

typedef struct _ObOutput ObOutput;

struct _ObOutput {
    struct wl_list link; /* ObServer::outputs */
    struct wlr_output *wlr_output;
    struct wlr_scene_output *scene_output;

    /*! The output's area in the layout, in logical (scaled) pixels */
    Rect area;
    Rect usable; /* after layer-shell exclusive zones */
    /*! Is the output part of the layout (enabled) */
    gboolean in_layout;
    /*! The monitor is turned off (idle, or wlr-output-power), but it stays
      in the layout, with its windows */
    gboolean powered_off;
    gboolean configure_on_wake;
    /* Backends without a mode list supply the default size themselves. */
    gint default_width, default_height, default_refresh;

    /* Wait for presentation of a frame drawn under the session lock. */
    gboolean lock_pending, lock_submitted;
    guint32 lock_seq;
    guint retry_timer; /* after a frame failed */
    struct wl_listener present;
    struct wl_listener frame;
    struct wl_listener request_state;
    struct wl_listener destroy;
};

void output_init(void);
/*! The backend is being destroyed, stop listening to it */
void output_backend_gone(void);
void output_finish(void);

/*! The number of monitors */
guint output_count(void);
/*! The n'th monitor */
ObOutput* output_nth(guint n);
/*! The output for a wlr_output */
ObOutput* output_from_wlr(struct wlr_output *wlr_output);

/*! Apply the output settings from the configuration file */
void output_reconfigure(void);

/*! Draw all of the output again, as when its contents were lost */
void output_damage_all(struct wlr_output *wlr_output);

/*! Turn a monitor off or on, keeping it in the layout */
void output_set_power(ObOutput *o, gboolean on);
/*! Turn all the monitors in the layout off or on */
void output_set_power_all(gboolean on);

#endif
