# app.py for owlbox-settings
# Copyright (c) 2026 owlbox contributors
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.

"""owlbox Settings: the settings of rc.xml (Openbox's and owlbox's) in a
window, saved as they are changed, like ObConf does."""

import os
import sys
from gettext import gettext as _

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

from .rcxml import (RcXml, SaveConflict, find_config, running_config,  # noqa: E402
                    owlbox_config_path, reconfigure)
from .keybinds import KeyBindings  # noqa: E402
from . import desktop  # noqa: E402
from .widgets import label, SAVE_DELAY  # noqa: E402
from .navigation import Sidebar  # noqa: E402
from .page_look import LookPages  # noqa: E402
from .page_windows import WindowsPages  # noqa: E402
from .page_input import InputPages  # noqa: E402
from .page_panels import PanelsPages  # noqa: E402
from .page_autostart import AutostartPages  # noqa: E402
from .page_sound import SoundPages  # noqa: E402
from .page_defaults import DefaultsPages  # noqa: E402
from .page_other import OtherPages  # noqa: E402


APP_ID = "org.owlbox.Settings"


class SettingsWindow(LookPages, WindowsPages, PanelsPages, InputPages,
                     SoundPages, AutostartPages, DefaultsPages, OtherPages,
                     Gtk.ApplicationWindow):
    def __init__(self, app, rc):
        super().__init__(application=app, title=_("Owlbox Settings"))
        self.set_default_size(920, 650)
        self.rc = rc
        self.keys = KeyBindings(self.rc)
        self.save_id = 0
        self.desktop = desktop.DesktopSettings()
        self.desktop_id = 0
        self.unsaved = False
        self.conflict_paths = set()
        self.connect("close-request", self.on_close_request)

        body = Gtk.Box()
        self.set_child(body)
        self.stack = Gtk.Stack(hexpand=True, vexpand=True)
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.sidebar = Sidebar(self.stack)
        find = Gio.SimpleAction.new("find", None)
        find.connect("activate", lambda *_: self.sidebar.search.grab_focus())
        self.add_action(find)
        body.append(self.sidebar)
        body.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        body.append(content)
        content.append(self.page_header())
        content.append(Gtk.Separator())
        content.append(self.notice())
        self.conflict = Gtk.Box(spacing=12, visible=False)
        for side in ("start", "end", "top", "bottom"):
            getattr(self.conflict, "set_margin_" + side)(8)
        self.conflict.append(Gtk.Image(icon_name="dialog-warning-symbolic"))
        self.conflict_text = label("")
        self.conflict_text.set_hexpand(True)
        self.conflict.append(self.conflict_text)
        reload_button = Gtk.Button(label=_("Reload from Disk"),
                                   valign=Gtk.Align.CENTER)
        reload_button.connect("clicked", self.reload_from_disk)
        self.conflict.append(reload_button)
        content.append(self.conflict)
        content.append(self.stack)

        self.sidebar.group(_("Desktop"), [
            ("theme", _("Window Theme"), "preferences-desktop-appearance",
             self.page_theme),
            ("appearance", _("Appearance"), "preferences-desktop-font",
             self.page_appearance),
            ("windows", _("Windows"), "focus-windows", self.page_windows),
            ("desktops", _("Desktops"), "view-grid", self.page_desktops),
            ("panels", _("Launcher & Panels"), "open-menu", self.page_panels),
        ])
        self.sidebar.group(_("Devices & Input"), [
            ("displays", _("Displays"), "video-display", self.page_displays),
            ("sound", _("Sound"), "audio-volume-high", self.page_sound),
            ("keyboard", _("Keyboard"), "input-keyboard", self.page_keyboard),
            ("mouse", _("Mouse & Touchpad"), "input-mouse", self.page_mouse),
            ("keys", _("Key Bindings"), "preferences-desktop-keyboard-shortcuts",
             self.page_keys),
        ])
        self.sidebar.group(_("Applications & System"), [
            ("applications", _("Application Style"), "color-select",
             self.page_applications),
            ("defaults", _("Default Applications"), "preferences-desktop-apps",
             self.page_defaults),
            ("autostart", _("Autostart"), "system-run", self.page_autostart),
            ("other", _("Other Settings"), "preferences-other", self.page_other),
        ])
        self.stack.connect("notify::visible-child-name", self.page_changed)
        self.page_changed(self.stack, None)
        # rc.xml may have changed since, by hand
        self.sync_titlebars()

    def page_header(self):
        header = Gtk.Box(spacing=12, margin_start=24, margin_end=12,
                         margin_top=10, margin_bottom=10)
        self.page_title = Gtk.Label(xalign=0, hexpand=True)
        header.append(self.page_title)
        self.status = label(_("Changes apply automatically"), css="dim-label")
        header.append(self.status)

        menu = Gtk.MenuButton(icon_name="document-properties-symbolic",
                              tooltip_text=_("Configuration file"))
        menu.add_css_class("flat")
        popover = Gtk.Popover()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10,
                      margin_start=8, margin_end=8, margin_top=8, margin_bottom=8)
        box.append(label(_("Configuration file"), css="heading"))
        self.file_label = label("")
        self.file_label.set_selectable(True)
        self.file_label.set_max_width_chars(44)
        box.append(self.file_label)
        reload_button = Gtk.Button(label=_("Reload from Disk"))
        reload_button.connect("clicked", self.reload_from_disk)
        box.append(reload_button)
        popover.set_child(box)
        menu.set_popover(popover)
        header.append(menu)
        return header

    def page_changed(self, stack, pspec):
        title = stack.get_page(stack.get_visible_child()).get_title()
        self.page_title.set_markup("<big><b>%s</b></big>" %
                                   GLib.markup_escape_text(title))
        self.sidebar.select(stack.get_visible_child_name())

    # ---- saving ----

    def changed(self):
        """Save soon, several quick changes (a slider) make one save"""
        self.unsaved = True
        self.status.set_label(_("Saving…"))
        if self.save_id:
            GLib.source_remove(self.save_id)
        self.save_id = GLib.timeout_add(SAVE_DELAY, self.save_now)

    def flush(self):
        if self.desktop_id:
            GLib.source_remove(self.desktop_id)
            self.desktop_done()
        if self.save_id:
            GLib.source_remove(self.save_id)
            self.save_id = 0
        if self.unsaved:
            self.save_changes()

    def on_close_request(self, window):
        try:
            self.flush()
        except OSError as e:
            self.status.set_label(_("Could not save"))
            message = _("Unable to save %s: %s") % (self.rc.path, e)
        else:
            if not self.unsaved:
                return False
            message = self.conflict_text.get_label()
        dialog = Gtk.AlertDialog(message=message)
        dialog.set_buttons([_("Keep Editing"), _("Discard Changes")])
        dialog.set_cancel_button(0)
        dialog.set_default_button(0)
        dialog.choose(self, None, self.close_choice)
        return True

    def save_now(self):
        self.save_id = 0
        try:
            self.save_changes()
        except OSError as e:
            self.status.set_label(_("Could not save"))
            self.error(_("Unable to save %s: %s") % (self.rc.path, e))
        return False

    def save_changes(self):
        try:
            self.rc.save()
        except SaveConflict as e:
            self.conflict_paths = set(e.paths)
            self.status.set_label(_("Conflicting changes"))
            result = (_("Other changes were saved.") if e.written else
                      _("No changes were written."))
            self.conflict_text.set_label(
                _("The file changed. Could not save %s. %s "
                  "Reloading discards the unsaved edits.") %
                (", ".join(e.paths), result))
            self.conflict.set_visible(True)
            if not e.written:
                return
        else:
            self.unsaved = False
            self.conflict_paths = set()
            self.status.set_label(_("Saved"))
            self.conflict.set_visible(False)
        reconfigure()
        # GTK should follow the file, including changes from another editor.
        self.sync_titlebars(RcXml(self.rc.path))

    def reload_from_disk(self, button):
        shown = self.conflict_paths
        try:
            self.flush()
            # Only discard conflicts named when the user clicked Reload.
            # A pending save can uncover more, even with a warning visible.
            if self.conflict_paths - shown:
                return
            rc = RcXml(self.rc.path)
        except OSError as e:
            self.error(_("Unable to reload %s: %s") % (self.rc.path, e))
            return
        # Page callbacks hold references to XML elements. Rebuild them
        # together and keep the user on the same page.
        win = SettingsWindow(self.get_application(), rc)
        win.stack.set_visible_child_name(self.stack.get_visible_child_name())
        win.set_default_size(self.get_width(), self.get_height())
        if self.is_maximized():
            win.maximize()
        win.present()
        self.destroy()

    def close_choice(self, dialog, result):
        if dialog.choose_finish(result) == 1:
            self.destroy()

    def error(self, text):
        d = Gtk.AlertDialog(message=text)
        d.show(self)

    # ---- where the settings are ----

    def notice(self):
        """Tell where the settings are saved, and offer a separate copy when
        they're Openbox's"""
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        for side in ("start", "end", "top", "bottom"):
            getattr(box, "set_margin_" + side)(8)
        text = label("")
        text.set_hexpand(True)
        box.append(text)
        button = Gtk.Button()
        box.append(button)
        self.notice_box, self.notice_text, self.notice_button = \
            box, text, button
        button.connect("clicked", self.on_make_copy)
        self.update_notice()
        return box

    def update_notice(self):
        self.file_label.set_label(self.rc.path)
        self.notice_box.set_visible(not self.rc.is_user_file() or
                                    self.rc.is_openbox_file())
        if not self.rc.is_user_file():
            self.notice_text.set_label(
                _("Using system defaults. Your first change creates a "
                  "personal copy in %s.") % os.path.dirname(owlbox_config_path()))
            self.notice_button.set_visible(False)
        elif self.rc.is_openbox_file():
            self.notice_text.set_label(
                _("Editing your Openbox configuration. These changes also "
                  "apply to Openbox."))
            self.notice_button.set_label(_("Use a separate Owlbox file"))
            self.notice_button.set_visible(True)

    def on_make_copy(self, *args):
        try:
            self.rc.copy_to_owlbox()
        except OSError as e:
            self.error(_("Unable to copy settings: %s") % e)
            return
        reconfigure()
        self.update_notice()
        self.fill_defaults()

    def ensure_user_file(self):
        """The first change to the system's file is saved as the user's"""
        if not self.rc.is_user_file():
            self.rc.path = owlbox_config_path()
            os.makedirs(os.path.dirname(self.rc.path), exist_ok=True)
            self.update_notice()

    def set(self, path, value):
        self.ensure_user_file()
        self.rc.set(path, value)
        self.changed()

    def set_bool(self, path, value):
        self.set(path, "yes" if value else "no")

    # ---- controls bound to rc.xml ----

    def switch(self, path, default):
        sw = Gtk.Switch(active=self.rc.get_bool(path, default))
        sw.connect("notify::active", lambda w, p: self.set_bool(path,
                                                                w.get_active()))
        return sw

    def spin(self, path, lo, hi, default, step=1):
        sp = Gtk.SpinButton.new_with_range(lo, hi, step)
        sp.set_value(self.rc.get_int(path, default))
        sp.connect("value-changed",
                   lambda w: self.set(path, str(int(w.get_value()))))
        return sp

    def dropdown(self, path, choices, default):
        """choices: [(value, label)]"""
        values = [c[0] for c in choices]
        dd = Gtk.DropDown.new_from_strings([c[1] for c in choices])
        cur = self.rc.get(path, default)
        lower = [v.lower() for v in values]
        if cur is not None and cur.lower() in lower:
            dd.set_selected(lower.index(cur.lower()))
        dd.connect("notify::selected", lambda w, p: self.set_or_unset(
            path, values[w.get_selected()]))
        return dd

    def scale_dropdown(self):
        """<owlbox><scale>, as percentages"""
        values = ["", "1.1", "1.15", "1.2", "1.25", "1.35", "1.5", "1.75",
                  "2", "2.5", "3"]
        cur = self.rc.get("owlbox/scale", "")
        try:
            num = float(cur.rstrip("%")) / (100 if "%" in cur else 1)
        except ValueError:
            num = 1.0
        # Match config_read_scale(), including non-positive values and
        # NaN, which leave the default in effect.
        num = min(4.0, max(0.5, num)) if num > 0 else 1.0
        nums = [1.0] + [float(v) for v in values[1:]]
        if num not in nums:
            # a scale written in rc.xml by hand
            values.append(str(num))
            nums.append(num)
        dd = Gtk.DropDown.new_from_strings(
            ["%g%%" % (n * 100) for n in nums])
        dd.set_selected(nums.index(num))
        dd.connect("notify::selected", lambda w, p: self.set_or_unset(
            "owlbox/scale", values[w.get_selected()]))
        return dd

    def set_or_unset(self, path, value):
        if value == "":
            self.ensure_user_file()
            self.rc.unset(path)
            self.changed()
        else:
            self.set(path, value)


class SettingsApp(Gtk.Application):
    def __init__(self, path=None):
        super().__init__(application_id=APP_ID,
                         flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.path = path

    def do_startup(self):
        Gtk.Application.do_startup(self)
        self.set_accels_for_action("win.find", ["<Control>f"])
        style = Gtk.CssProvider()
        style.load_from_data(b"""
            .owlbox-pages > row { min-height: 32px; padding: 0 10px; }
            .owlbox-hint { opacity: 0.8; }
            .owlbox-row { padding: 6px 0; }
            /* only a hint of a frame, in light and dark: a tint of the
               text's color */
            .owlbox-card, .boxed-list {
                background-color: alpha(currentColor, 0.035);
                border: none;
                border-radius: 9px;
            }
            .owlbox-card { padding: 4px 0; }
            .owlbox-card > * { padding: 6px 12px; }
            /* lines only between the items of a list */
            .boxed-list > row { border-bottom: none; padding: 2px 6px; }
            .boxed-list > row > label { padding: 6px; }
            .boxed-list > row:not(:first-child) {
                border-top: 1px solid alpha(currentColor, 0.05);
            }
            .owlbox-themes > flowboxchild {
                border: 2px solid transparent;
                border-radius: 9px;
                padding: 10px;
                background-color: alpha(currentColor, 0.045);
            }
            .owlbox-themes > flowboxchild:hover {
                background-color: alpha(currentColor, 0.09);
            }
            .owlbox-themes > flowboxchild:selected {
                color: @theme_fg_color;
                border-color: @theme_selected_bg_color;
                background-color: alpha(@theme_selected_bg_color, 0.12);
                font-weight: bold;
            }
        """)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        # GTK 4.24 loses the styles of a theme kept in a gresource (like
        # WhiteSur) when it loads it again, as it does when the light or
        # dark preference changes, which this window changes: use GTK's own
        # theme, which follows the preference without that (libadwaita
        # applications look like it anyway).  See docs/WORKAROUNDS.md.
        Gtk.Settings.get_default().set_property("gtk-theme-name", "Adwaita")

    def do_shutdown(self):
        # the window may be left undestroyed: stop its helper processes
        for win in self.get_windows():
            if isinstance(win, SettingsWindow):
                win.sound_stop()
        Gtk.Application.do_shutdown(self)

    def do_activate(self):
        win = self.props.active_window
        if not win:
            path = self.path or running_config() or find_config()
            if path is None:
                message = _("No rc.xml found, is Owlbox installed?")
            else:
                try:
                    rc = RcXml(path)
                except OSError as e:
                    message = _("Unable to open %s: %s") % (path, e)
                else:
                    win = SettingsWindow(self, rc)
            if not win:
                self.hold()
                d = Gtk.AlertDialog(message=message)
                d.choose(None, None, lambda *args: self.release())
                return
        win.present()


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else None
    # GTK lays windows out right to left in a right-to-left language (like
    # Hebrew) even when the text isn't translated; without a translation of
    # owlbox Settings the text is English, so keep English's direction
    import gettext
    if gettext.find("owlbox-settings") is None:
        Gtk.Widget.set_default_direction(Gtk.TextDirection.LTR)
    return SettingsApp(path).run([sys.argv[0]])
