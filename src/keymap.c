/* -*- indent-tabs-mode: nil; tab-width: 4; c-basic-offset: 4; -*-

   keymap.c for owlbox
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

#include "keymap.h"

#include <glib.h>
#include <stdlib.h>

/* The second modifier of an option like grp:alt_shift_toggle switches
   layouts on its press and isn't a modifier any more, so Alt+Shift+Tab would
   be Alt+Tab in the next layout.  Make it both: it stays a modifier, and
   switches when it's released with no other key pressed in between.

   Those switch keys are the ones that are also mapped to these modifiers.
   The others (Caps Lock, Super+Space, a modifier given up for switching) are
   no one's shortcut, and keep switching on the press.  So does AltGr in
   grp:alt_altgr_toggle, which isn't mapped to a modifier either: nothing here
   tells it from a modifier given up. */
#define SWITCH_ON_RELEASE(sym, change) \
    "interpret " sym "+AnyOf(Shift+Control+Mod1+Mod4) {" \
    " action = { SetMods(modifiers=modMapMods)," \
    " LockGroup(group=" change ", lockOnRelease) }; };"

struct xkb_keymap *keymap_new(struct xkb_context *context,
                              const struct xkb_rule_names *names)
{
    struct xkb_component_names c = {0};
    struct xkb_keymap *keymap;
    gchar *text;

    if (!xkb_components_names_from_rules(context, names, NULL, &c))
        return NULL;

    text = g_strdup_printf(
        "xkb_keymap {"
        " xkb_keycodes { include \"%s\" };"
        " xkb_types { include \"%s\" };"
        " xkb_compat { include \"%s\" "
        SWITCH_ON_RELEASE("ISO_Next_Group", "+1")
        SWITCH_ON_RELEASE("ISO_Prev_Group", "-1")
        " };"
        " xkb_symbols { include \"%s\" };"
        "};", c.keycodes, c.types, c.compatibility, c.symbols);
    keymap = xkb_keymap_new_from_string(context, text,
                                        XKB_KEYMAP_FORMAT_TEXT_V2,
                                        XKB_KEYMAP_COMPILE_NO_FLAGS);
    g_free(text);
    free(c.keycodes);
    free(c.types);
    free(c.compatibility);
    free(c.symbols);
    free(c.geometry);

    /* the clients' copy is in the older format, which has no lockOnRelease.
       They're told the layout and don't need it, but xkbcommon would log an
       error for each such key. */
    if (keymap)
        xkb_context_set_log_level(context, XKB_LOG_LEVEL_CRITICAL);
    return keymap;
}
