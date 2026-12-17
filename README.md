# Owlbox

<img align="right" src="data/artwork/moonrise.svg" width="88" height="88" alt="An owl perched on a branch against a lavender moon">

**Owlbox is a stacking Wayland compositor for Linux.** It manages your windows:
they float and overlap, snap to halves and quarters of the screen, and spread
over several desktops. It draws their frames, the desktop menu and the Alt+Tab
switcher, and has a settings application.

The panels, launcher and wallpaper are separate programs that you choose.
Owlbox is based on Openbox, so Openbox's themes and configuration work too.

[Install](#install) · [First steps](#first-steps) ·
[User guide](docs/GUIDE.md) · [Configuration](docs/CONFIG.md) · [Changelog](CHANGELOG.md)

![An Owlbox desktop with Owlbox Settings, a terminal and the desktop menu, over a wallpaper of an owl against the moon](docs/images/owlbox.png)

## Features

- **Mouse or keyboard:** drag a window to an edge to snap it, or press Super
  and an arrow key. Every shortcut can be changed.
- **Owlbox Settings:** themes, displays, sound, keyboard,
  touchpad, shortcuts, default applications and autostart.
- **Panels when you want them:** keep them on screen, or hide them until you
  tap Super.
- **Themes:** Moonrise, dark and light, and the classic Openbox ones.
- **The everyday things:** screen locking, media keys, screenshots, screen
  sharing, input methods, drawing tablets and X applications.

Some of these use other programs. The
[setup guide](docs/GUIDE.md#a-complete-desktop) lists what to install for each.

## Install

On **Arch Linux**, install [owlbox](https://aur.archlinux.org/packages/owlbox)
from the AUR:

```sh
yay -S owlbox
sudo pacman -S --needed python-gobject gtk4 xorg-xwayland foot waybar fuzzel
```

The second line adds what Owlbox Settings needs, support for X applications,
a terminal, panels and a launcher. Once logged in, **Owlbox → Desktop Report**
in the desktop menu shows what else your desktop could use.

Then choose **Owlbox** at login, or run `owlbox-session` from a text console.
To try it first, run `owlbox --no-autostart` in your current desktop: it
[opens in a window](docs/GUIDE.md#trying-owlbox-in-a-window).

[owlbox-git](https://aur.archlinux.org/packages/owlbox-git) follows the latest
commit. On other distributions, build it from source.

<details>
<summary><strong>Build from source</strong></summary>

Install the build dependencies below (Arch package names).

```text
wlroots0.20 libinput libxkbcommon pixman glib2 libxml2 pango cairo
librsvg libsfdo xcb-util-wm wayland wayland-protocols meson ninja
```

From the repository root, build and install with Meson.

```sh
meson setup build --prefix=/usr --sysconfdir=/etc
ninja -C build
sudo ninja -C build install
```

Meson's default prefix `/usr/local` also works, but some display managers
only look for sessions in `/usr/share/wayland-sessions`.

On Arch you can instead build a package from the last commit in your checkout.

```sh
cd dist/arch && makepkg -si
```

</details>

## First steps

Right-click the desktop to open your applications, or choose
**Owlbox → Settings**. In Settings, press **Ctrl+F** to find anything by name.

| Default shortcut | Action |
| --- | --- |
| Drag to a side or corner | Snap to half or a quarter of the screen |
| Super+← or Super+→ | Snap left or right |
| Super+↑ or Super+↓ | Maximize or restore |
| Tap Super | Show the panels and launcher until you pick a window or press Esc |
| Print Screen | Capture the screen, or hold Alt for a window or Shift for an area |

To start Waybar with the session, open **Launcher & Panels** in Settings.
[Waybar and Fuzzel configurations](data/examples) made for Owlbox are in
`/usr/share/owlbox/examples`.

## Moving from Openbox

Owlbox runs [Openbox](http://openbox.org)'s window management code, so your
themes, menus, shortcuts and window rules keep working.

Owlbox looks for `rc.xml` and `menu.xml` in `~/.config/owlbox/` first, then
in `~/.config/openbox/`. By default, it reloads `rc.xml` when you save it.

- **Share one file.** Openbox ignores the [`<owlbox>` section](docs/CONFIG.md).
- **Keep changes local to Owlbox.** In Settings, choose **Use a separate Owlbox file**
  before editing `rc.xml`.

See the [migration guide](docs/GUIDE.md#migrating-from-openbox) for startup
programs and missing shortcuts, and [compatibility notes](docs/COMPATIBILITY.md)
for differences in window behavior.

## Project

Owlbox is a compositor written in C on
[wlroots](https://gitlab.freedesktop.org/wlroots/wlroots).
It's in early development and used daily on NVIDIA hardware (DRM) with
Waybar, swaybg, Fuzzel and browser screen sharing. Multiple monitors and
hotplugging still need hardware testing.
[Report issues here](https://github.com/SoleSoul/owlbox/issues), especially
unexpected differences from Openbox.

**Users** · [Settings](docs/GUIDE.md#owlbox-settings) ·
[Configuration files](docs/CONFIG.md#where-the-files-are) ·
[Scripting](docs/CONFIG.md#the-control-socket) ·
[Troubleshooting](docs/GUIDE.md#troubleshooting) · `man owlbox`

**Developers** · [Architecture](docs/ARCHITECTURE.md) ·
[Standards](docs/STANDARDS.md) · [Decisions](docs/DECISIONS.md) ·
[Workarounds](docs/WORKAROUNDS.md) · [Roadmap](docs/ROADMAP.md) ·
[Contributing](AGENTS.md)

Owlbox (**O**pen **W**ay**L**and **Box**) is an independent project.
The Openbox developers do not make, endorse or support it.

[GPL-2.0-or-later](LICENSE) · Copyright Dana Jansens, Mikael Magnusson,
the Openbox contributors and the Owlbox contributors.
