# navigation.py for owlbox-settings
# Copyright (c) 2026 owlbox contributors
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.

"""Navigation for the Settings pages."""

from gettext import gettext as _

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Pango", "1.0")
from gi.repository import GLib, Gtk, Pango  # noqa: E402


def settings(widget):
    """Read current labels, including dynamically rebuilt pages. Stay out
    of controls' internals (a dropdown can contain hundreds of choices)."""
    if not widget.get_visible():
        return
    if isinstance(widget, Gtk.Label):
        if not widget.has_css_class("dim-label"):
            yield widget
    elif isinstance(widget, (Gtk.Box, Gtk.ScrolledWindow, Gtk.Viewport,
                             Gtk.ListBox, Gtk.ListBoxRow, Gtk.FlowBox,
                             Gtk.FlowBoxChild)):
        child = widget.get_first_child()
        while child:
            yield from settings(child)
            child = child.get_next_sibling()


class Sidebar(Gtk.Box):
    def __init__(self, stack):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, width_request=230)
        self.stack = stack
        self.rows = {}
        self.search = Gtk.SearchEntry(placeholder_text=_("Search settings"),
                                      margin_start=12, margin_end=12,
                                      margin_top=10, margin_bottom=10)
        self.search.set_tooltip_text(_("Search settings (Ctrl+F)"))
        self.search.connect("changed", self.filter_pages)
        self.search.connect("activate", self.first_result)
        self.search.connect("stop-search", self.stop_search)
        self.append(self.search)
        self.append(Gtk.Separator())
        self.results = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE,
                                   visible=False)
        self.results.add_css_class("navigation-sidebar")
        self.results.connect("row-activated", self.show_result)
        self.results.set_placeholder(Gtk.Label(label=_("No matching settings"),
                                               margin_top=16))
        self.pages = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.pages.add_css_class("navigation-sidebar")
        self.pages.add_css_class("owlbox-pages")
        self.pages.set_header_func(self.header)
        self.pages.connect("row-selected", self.open_page)
        scroll = Gtk.ScrolledWindow(vexpand=True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        lists = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        lists.append(self.pages)
        lists.append(self.results)
        scroll.set_child(lists)
        self.append(scroll)

    def group(self, heading, items):
        for name, title, icon, build in items:
            self.stack.add_titled(build(), name, title)
            row = Gtk.ListBoxRow()
            row.page_name = name
            row.title = title
            row.group = heading
            box = Gtk.Box(spacing=10, margin_start=6, margin_end=6)
            box.append(Gtk.Image(icon_name=icon + "-symbolic"))
            box.append(Gtk.Label(label=title, xalign=0))
            row.set_child(box)
            self.rows[name] = row
            self.pages.append(row)

    def header(self, row, previous):
        if previous is not None and previous.group == row.group:
            row.set_header(None)
            return
        title = Gtk.Label(label=row.group, xalign=0, margin_start=16,
                          margin_top=12, margin_bottom=4)
        title.add_css_class("caption")
        title.add_css_class("dim-label")
        title.add_css_class("heading")
        row.set_header(title)

    def select(self, name):
        self.pages.select_row(self.rows[name])

    def open_page(self, box, row):
        if row:
            self.stack.set_visible_child_name(row.page_name)

    def filter_pages(self, entry):
        words = entry.get_text().casefold().split()
        self.pages.set_visible(not words)
        self.results.set_visible(bool(words))
        while child := self.results.get_row_at_index(0):
            self.results.remove(child)
        if not words:
            return
        # Show matching page names before individual controls.
        matches = []
        for name, row in self.rows.items():
            title = row.title.casefold()
            terms = [word for word in words if word not in title]
            if not terms:
                self.add_result(row)
                continue
            section = None      # the heading above the setting
            for target in settings(self.stack.get_child_by_name(name)):
                heading = target.has_css_class("heading")
                if heading:
                    section = target.get_text()
                text = target.get_text().casefold()
                if all(term in text for term in terms):
                    matches.append((row, target,
                                    None if heading else section))
        for match in matches:
            self.add_result(*match)

    def add_result(self, page, target=None, section=None):
        row = Gtk.ListBoxRow()
        row.page_name = page.page_name
        row.target = target
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3,
                      margin_start=6, margin_end=6,
                      margin_top=6, margin_bottom=6)
        if target:
            text = target.get_text()
            box.append(Gtk.Label(label=text, xalign=0, max_width_chars=20,
                                 wrap=True, lines=2,
                                 ellipsize=Pango.EllipsizeMode.END))
            row.set_tooltip_text(text)
        place = "%s › %s" % (page.title, section) if section else page.title
        page_label = Gtk.Label(label=place, xalign=0, max_width_chars=20,
                               wrap=True)
        if target:
            page_label.add_css_class("dim-label")
            page_label.add_css_class("caption")
        box.append(page_label)
        row.set_child(box)
        self.results.append(row)

    def first_result(self, entry):
        row = self.results.get_row_at_index(0)
        if row:
            self.show_result(self.results, row)

    def stop_search(self, entry):
        entry.set_text("")
        self.pages.get_selected_row().grab_focus()

    def show_result(self, box, row):
        target = row.target
        self.select(row.page_name)
        self.stop_search(self.search)
        if target:
            # Allow GTK to lay out a page opened for the first time.
            self.stack.add_tick_callback(self.before_layout, target)

    def before_layout(self, stack, clock, target):
        GLib.idle_add(self.reveal, target)
        return False

    def reveal(self, target):
        viewport = target.get_ancestor(Gtk.Viewport)
        if (not viewport or not target.get_mapped() or
                not target.is_ancestor(self.stack.get_visible_child())):
            return False
        ok, bounds = target.compute_bounds(viewport.get_child())
        if ok:
            adjustment = viewport.get_vadjustment()
            adjustment.set_value(bounds.get_y() - adjustment.get_page_size() / 3)
        # Select a matching key binding without opening its editor.
        row = target.get_ancestor(Gtk.ListBoxRow)
        if row and row.get_parent().get_selection_mode() == Gtk.SelectionMode.SINGLE:
            row.get_parent().select_row(row)
            row.grab_focus()
        control = target.get_mnemonic_widget()
        if control and control.is_sensitive():
            control.grab_focus()
        return False
