# widgets.py for owlbox-settings
# Copyright (c) 2026 owlbox contributors
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.

"""Small helpers that build owlbox Settings' rows and pages."""

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402


# how long to wait after a change before saving it (ms)
SAVE_DELAY = 400


def label(text, xalign=0.0, css=None):
    lab = Gtk.Label(label=text, xalign=xalign)
    lab.set_wrap(True)
    if css:
        lab.add_css_class(css)
    return lab


def row(title, widget, subtitle=None):
    """A settings row: the title (and a hint) on the left, the control on
    the right"""
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
    box.add_css_class("owlbox-row")
    texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    texts.set_hexpand(True)
    texts.set_valign(Gtk.Align.CENTER)
    name = label(title)
    name.set_mnemonic_widget(widget)
    texts.append(name)
    if subtitle:
        hint = label(subtitle, css="dim-label")
        hint.add_css_class("caption")
        hint.add_css_class("owlbox-hint")
        texts.append(hint)
    box.append(texts)
    widget.set_valign(Gtk.Align.CENTER)
    box.append(widget)
    return box


def heading(title):
    lab = label(title, css="heading")
    lab.set_margin_top(18)
    lab.set_margin_bottom(6)
    return lab


def card():
    """A faint frame around the rows that belong together"""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    box.add_css_class("owlbox-card")
    return box


def section(box, title, intro=None):
    """Add a section to a page: its heading, a text about it, and the card
    its rows go in, which is returned"""
    box.append(heading(title))
    if intro:
        lab = label(intro, css="dim-label")
        lab.set_margin_bottom(6)
        box.append(lab)
    rows = card()
    box.append(rows)
    return rows


def page_box():
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
    for side in ("start", "end"):
        getattr(box, "set_margin_" + side)(24)
    box.set_margin_bottom(24)
    box.set_margin_top(6)
    scroll = Gtk.ScrolledWindow()
    scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scroll.set_child(box)
    scroll.set_vexpand(True)
    return scroll, box
