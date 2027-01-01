#!/usr/bin/env python3
"""The optional dependencies of Owlbox's Arch packages.

The AUR's PKGBUILDs get their optdepends from here, so that they name what
the Desktop Report (data/owlbox-report) recommends. The smoke test checks
that this list, the report and docs/GUIDE.md agree.

usage: tools/optdepends.py               print them
       tools/optdepends.py PKGBUILD...   write them in these files
"""
import re
import sys

OPTDEPENDS = [
    # Owlbox Settings
    ("python-gobject", "Owlbox Settings"),
    ("gtk4", "Owlbox Settings"),
    # the desktop
    ("foot", "a terminal emulator (or any other, set TERMINAL)"),
    ("fuzzel", "the launcher tapping Super shows"),
    ("waybar", "the panels (see /usr/share/owlbox/examples)"),
    ("swaybg", "a wallpaper"),
    ("mako", "notifications (or swaync, dunst)"),
    ("libnotify", "the volume, brightness and screenshot notifications"),
    ("thunar", "a file manager (or any other)"),
    ("swaylock", "locking the screen"),
    ("polkit-gnome", "password prompts for administrator actions"),
    # keys
    ("grim", "screenshots (Print Screen)"),
    ("slurp", "screenshots of an area"),
    ("wl-clipboard", "screenshots copied to the clipboard"),
    ("wl-clip-persist", "keeping copied text after its program closes"),
    ("libpulse", "the volume keys and Owlbox Settings' Sound page (pactl)"),
    ("playerctl", "the media keys"),
    ("brightnessctl", "the brightness keys (a laptop's screen)"),
    ("ddcutil", "the brightness of external monitors"),
    # applications
    ("xorg-xwayland", "X applications"),
    ("xdg-desktop-portal-wlr", "screenshots and screen sharing"),
    ("wireplumber", "screen sharing (connects the streams)"),
    ("xdg-desktop-portal-gtk", "file choosers and other portals"),
    ("fcitx5", "input methods"),
]

# what the Desktop Report leaves out: only some languages need it
NOT_REPORTED = {"fcitx5"}


def array():
    """The PKGBUILD's optdepends array"""
    items = []
    for package, text in OPTDEPENDS:
        quote = '"' if "'" in text else "'"
        items.append("%s%s: %s%s" % (quote, package, text, quote))
    return "optdepends=(%s)\n" % "\n            ".join(items)


def main():
    if any(a.startswith("-") for a in sys.argv[1:]):
        sys.exit(__doc__.strip())
    if len(sys.argv) == 1:
        print(array(), end="")
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as f:
            old = f.read()
        # the array ends at the ) that ends a line
        new, n = re.subn(r"^optdepends=\(.*?\)\n", lambda m: array(), old,
                         flags=re.M | re.S)
        if n != 1:
            sys.exit("%s: expected one optdepends array, found %d" % (path, n))
        if new != old:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new)
        print("%s: %s" % (path, "updated" if new != old else "up to date"))


if __name__ == "__main__":
    main()
