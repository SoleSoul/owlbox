<p align="center">
  <img src="data/artwork/moonrise.svg" width="88" height="88" alt="An owl perched on a branch against a lavender moon">
</p>

<h1 align="center">Owlbox</h1>

<p align="center">
  <strong>The Openbox feel, on Wayland.</strong><br>
  A stacking compositor that aims to be a drop-in replacement for Openbox,<br>
  and leaves the choice of panel, launcher and everything else to you.
</p>

<p align="center">
  <a href="#why-owlbox">Why Owlbox</a> ·
  <a href="#install">Install</a> ·
  <a href="#first-steps">First steps</a> ·
  <a href="#moving-from-openbox">Moving from Openbox</a> ·
  <a href="docs/GUIDE.md">User guide</a> ·
  <a href="docs/CONFIG.md">Configuration</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

![An Owlbox desktop with Owlbox Settings, a terminal editing rc.xml and the desktop menu, over a wallpaper of an owl against the moon](docs/images/owlbox.png)

## Why Owlbox

Owlbox tries to bring the Openbox feel to Wayland. It aims to be a drop-in
replacement, and can pick up the Openbox configuration you already have.

To preserve that feel, it isn't written from scratch. The parts of Openbox
that don't depend on the display server, mainly window management and config
parsing, are taken directly from Openbox's code and wrapped in a Wayland
compositor based on [wlroots](https://gitlab.freedesktop.org/wlroots/wlroots).

It also keeps the Openbox mindset: you build your desktop yourself, picking
each application individually. Owlbox adds some help with that:

- **A central settings app,** so that not everything means editing XML.
- **Recommended applications,** with [default configurations](data/examples)
  that fit together.
- **Desktop Report,** a utility that shows what your desktop still lacks and
  how to complete it. It never installs anything itself.

All of it is optional.

## Features

- **Openbox compatible:** Openbox themes, menus, shortcuts and window rules
  keep working.
- **Mouse or keyboard:** drag a window to an edge or corner to snap it to
  halves or quarters, or press Super with an arrow key. Unsnapping restores
  the previous size, and every shortcut can be changed.
- **Owlbox Settings:** a searchable GTK 4 app for themes (with live previews),
  displays and monitor brightness, sound, input, shortcuts, app style, default
  apps and autostart. It edits `rc.xml` in place, keeping comments and custom
  settings.
- **Panels when you want them:** keep them on screen, or hide them until you
  tap Super to bring panels and a launcher above your windows, even fullscreen
  ones.
- **Themes:** Moonrise, dark and light, and the classic Openbox ones.
- **Scripting:** list windows, desktops and monitors, or run actions through
  the [control socket](docs/CONFIG.md#the-control-socket) (`owlbox --msg`).
- **The everyday things:** idle locking and suspend handling, media and
  screenshot keys, single-window screen sharing (even when covered or
  minimized), input methods, drawing tablets and X applications.

Some of these use companion programs. The
[setup guide](docs/GUIDE.md#a-complete-desktop) lists what to install for each.

## Install

On **Arch Linux**, install [owlbox](https://aur.archlinux.org/packages/owlbox)
from the AUR (or [owlbox-git](https://aur.archlinux.org/packages/owlbox-git)
for the latest commit):

```sh
yay -S owlbox
sudo pacman -S --needed python-gobject gtk4 xorg-xwayland foot waybar fuzzel
```

The second line adds what Owlbox Settings needs, support for X applications,
a terminal, panels and a launcher. Once logged in, **Owlbox → Desktop Report**
in the desktop menu (or `owlbox-report`) shows what else your desktop could
use.

- **Try it in a window** inside your current Wayland or X desktop without
  logging out: run `owlbox --no-autostart` (see the
  [nested session notes](docs/GUIDE.md#trying-owlbox-in-a-window)).
- **Start a full session:** choose **Owlbox** at login, or run `owlbox-session`
  from a text console.

On other distributions, build from source:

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

</details>

## First steps

Right-click the desktop to browse your applications, open **Owlbox → Settings**,
or run **Owlbox → Desktop Report**. In Settings, press **Ctrl+F** to find
anything by name.

| Default shortcut | Action |
| --- | --- |
| Drag to a side or corner | Snap to half or a quarter of the screen |
| `Super+←` / `Super+→` | Snap left or right |
| `Super+↑` / `Super+↓` | Maximize or restore |
| Tap `Super` | Show the panels and launcher until you pick a window or press `Esc` |
| `Print Screen` | Copy an area of the screen (`Shift` for the whole screen, `Alt` for a window) |

To start Waybar with the session, open **Launcher & Panels** in Settings.
[Waybar, Fuzzel and swaync configurations](data/examples) made for Owlbox are in
`/usr/share/owlbox/examples`.

## Moving from Openbox

Your Openbox themes, menus, shortcuts and window rules keep working. Owlbox
looks for `rc.xml` and `menu.xml` in `~/.config/owlbox/` first, then in
`~/.config/openbox/`, and reloads `rc.xml` when you save it.

- **Share one file:** Openbox ignores the [`<owlbox>` section](docs/CONFIG.md),
  so both can read the same `rc.xml`.
- **Keep changes local to Owlbox:** in Settings, choose
  **Use a separate Owlbox file** before editing `rc.xml`.

See the [migration guide](docs/GUIDE.md#migrating-from-openbox) for startup
programs and missing shortcuts, and [compatibility notes](docs/COMPATIBILITY.md)
for differences in window behavior.

## Project

Owlbox is in early development. It is used daily on NVIDIA hardware (DRM) with
Waybar, swaybg, Fuzzel and browser screen sharing. Multiple monitors and
hotplugging still need hardware testing.
[Report issues here](https://github.com/SoleSoul/owlbox/issues), especially
unexpected differences from Openbox.

| For users | For developers |
| --- | --- |
| [User guide](docs/GUIDE.md) — full desktop setup & tips | [Architecture](docs/ARCHITECTURE.md) — code map & design |
| [Configuration](docs/CONFIG.md) — `<owlbox>`, actions & IPC | [Standards](docs/STANDARDS.md) — Wayland, X & XDG coverage |
| [Compatibility](docs/COMPATIBILITY.md) — Openbox differences | [Decisions](docs/DECISIONS.md) — why things work this way |
| [Troubleshooting](docs/GUIDE.md#troubleshooting) & `man owlbox` | [Workarounds](docs/WORKAROUNDS.md) · [Roadmap](docs/ROADMAP.md) · [Contributing](AGENTS.md) |

---

<p align="center">
  Owlbox (<strong>O</strong>pen <strong>W</strong>ay<strong>L</strong>and <strong>Box</strong>) is an independent project. The Openbox developers do not make, endorse or support it.<br>
  <a href="LICENSE">GPL-2.0-or-later</a> · Copyright Dana Jansens, Mikael Magnusson, the Openbox contributors and the Owlbox contributors.
</p>
