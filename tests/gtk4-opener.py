#!/usr/bin/env python3
"""A GTK 4 window that opens other windows, for the smoke test's focus
stealing prevention tests.

    tests/gtk4-opener.py TITLE                 a click opens a second window
    tests/gtk4-opener.py TITLE --send FIFO     a click writes a token to FIFO
    tests/gtk4-opener.py TITLE --receive FIFO  a line read opens a window

The second window of the first form is shown without asking for the focus,
as GTK 3 shows its windows (Thunar's preferences).  The second form makes
an xdg-activation token from the click and writes it to FIFO, as a browser
asks a file manager to open a folder.  The third opens a window for each
line read, with the line as its startup id (the token, or none if empty), as
the file manager does.
"""
import sys

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk  # noqa: E402

title = sys.argv[1]
mode = sys.argv[2] if len(sys.argv) > 2 else None
path = sys.argv[3] if len(sys.argv) > 3 else None
loop = GLib.MainLoop()
opened = 1


def new_window(startup_id=None):
    global opened
    opened += 1
    w = Gtk.Window(title="%s %d" % (title, opened))
    w.set_default_size(300, 200)
    if startup_id:
        w.set_startup_id(startup_id)
    # shown, not presented: present() would ask for the focus
    w.set_visible(True)


def pressed(gesture, n, x, y):
    if mode == "--send":
        ctx = gesture.get_widget().get_display().get_app_launch_context()
        token = ctx.get_startup_notify_id(None, []) or ""
        with open(path, "w") as f:
            f.write(token + "\n")
    else:
        new_window()


def received(channel, condition):
    line = channel.readline()
    if not line:
        return False
    new_window(line.strip())
    return True


window = Gtk.Window(title=title)
window.set_default_size(300, 200)
click = Gtk.GestureClick()
click.connect("pressed", pressed)
window.add_controller(click)
window.connect("close-request", lambda w: loop.quit() or False)
if mode == "--receive":
    # opened read-write, so that the end of a writer isn't the end of it
    channel = GLib.IOChannel.new_file(path, "r+")
    GLib.io_add_watch(channel, GLib.PRIORITY_DEFAULT, GLib.IO_IN, received)
window.present()
loop.run()
