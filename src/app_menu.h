/* -*- indent-tabs-mode: nil; tab-width: 4; c-basic-offset: 4; -*-

   app_menu.h for owlbox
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

#ifndef ob__app_menu_h
#define ob__app_menu_h

#include <glib.h>

void app_menu_startup(gboolean reconfig);
void app_menu_shutdown(gboolean reconfig);

/*! Open a file in the default application for a MIME type, whatever the
  file's own type is.  Returns FALSE when no application opens the type */
gboolean app_menu_open_file(const gchar *path, const gchar *mime);

#endif
