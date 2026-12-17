/* -*- indent-tabs-mode: nil; tab-width: 4; c-basic-offset: 4; -*-

   keymap.h for owlbox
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

#ifndef __owlbox_keymap_h
#define __owlbox_keymap_h

#include <xkbcommon/xkbcommon.h>

/*! Make the keymap for XKB's names, NULL if there is none.  Unset names come
  from the XKB_DEFAULT_* environment variables.  The context is for this
  keymap only: it logs no more errors once there is a keymap. */
struct xkb_keymap *keymap_new(struct xkb_context *context,
                              const struct xkb_rule_names *names);

#endif
