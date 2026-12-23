#!/usr/bin/env python3
"""A GTK 4 window with its own titlebar (client-side decorations), for the
smoke test. A right click in it opens a menu, and it prints the keys it gets.

    tests/gtk4-window.py TITLE [maximized]
"""
import sys

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402


def print_keys(widget):
    keys = Gtk.EventControllerKey()
    keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
    keys.connect("key-pressed", lambda c, key, *args:
                 print("key", Gdk.keyval_name(key), flush=True) or False)
    widget.add_controller(keys)


loop = GLib.MainLoop()
window = Gtk.Window(title=sys.argv[1] if len(sys.argv) > 1 else "gtk4")
window.set_titlebar(Gtk.HeaderBar())
window.set_default_size(400, 300)
if "maximized" in sys.argv[2:]:
    window.maximize()
window.connect("close-request", lambda w: loop.quit() or False)
content = Gtk.Box()
window.set_child(content)
model = Gio.Menu()
model.append("Something", "none.something")
menu = Gtk.PopoverMenu.new_from_model(model)
menu.set_parent(content)
menu.connect("map", lambda m: print("menu", flush=True))
click = Gtk.GestureClick(button=3)
click.connect("pressed", lambda *args: menu.popup())
content.add_controller(click)
print_keys(window)
print_keys(menu)
window.present()
loop.run()
