# navigation.py for owbox-settings
# Copyright (c) 2026 owbox contributors
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.

"""Navigation for the Settings pages."""

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402


class Sidebar(Gtk.Box):
    def __init__(self, stack):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, width_request=230)
        self.stack = stack
        self.rows = {}
        self.pages = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.pages.add_css_class("navigation-sidebar")
        self.pages.set_header_func(self.header)
        self.pages.connect("row-selected", self.open_page)
        scroll = Gtk.ScrolledWindow(vexpand=True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_child(self.pages)
        self.append(scroll)

    def group(self, heading, items):
        for name, title, icon, build in items:
            self.stack.add_titled(build(), name, title)
            row = Gtk.ListBoxRow()
            row.page_name = name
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
