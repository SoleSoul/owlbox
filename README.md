# Owlbox

<img align="right" src="data/artwork/moonrise.svg" width="88" height="88" alt="An owl perched on a branch against a lavender moon">

**Owlbox is a stacking Wayland compositor based on [Openbox](http://openbox.org).**
Keep your Openbox themes, menus, shortcuts and window rules. Wayland and
X applications share the same desktops and Alt+Tab switcher.

[Install and run](#install-and-run) · [Moving from Openbox](#moving-from-openbox) ·
[User guide](docs/GUIDE.md) · [Configuration](docs/CONFIG.md) · [Changelog](CHANGELOG.md)

![The desktop menu beside Owlbox Settings, with Moonrise selected next to Moonrise Light](docs/images/owlbox.png)

## Install and run

Owlbox includes its own Moonrise and Moonrise Light themes and the classic
Openbox themes. You don't need to install Openbox.

On **Arch Linux**, install [owlbox](https://aur.archlinux.org/packages/owlbox)
from the AUR with `yay -S owlbox` or your preferred helper.
[owlbox-git](https://aur.archlinux.org/packages/owlbox-git) tracks the latest commit.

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

For **Owlbox Settings**, install `python-gobject` and `gtk4`.
For X applications, install `xorg-xwayland`.

- **Try it in a window** with `owlbox --no-autostart` inside a Wayland or X
  session. To keep apps like Thunar on the right desktop, use a
  [separate session bus](docs/GUIDE.md#trying-owlbox-in-a-window).
- **Start a full session** by choosing **owlbox** at login or running
  `owlbox-session` from a text console.

## First steps

With the default menu, right-click the desktop to browse installed applications.
Choose **owlbox → Settings** or run `owlbox-settings`. Press **Ctrl+F** to
find a setting and **Enter** to open the first match.

| Default shortcut | Action |
| --- | --- |
| Drag to a side or corner | Snap to half or a quarter of the screen |
| Super+← or Super+→ | Snap left or right |
| Super+↑ or Super+↓ | Maximize or restore |
| Tap Super | Show the panels and launcher until you pick a window or press Esc |
| Print Screen | Capture the screen, or hold Alt for a window or Shift for an area |

The [setup guide](docs/GUIDE.md#a-complete-desktop) lists what to install for
panels, a launcher, screen locking, media keys, screenshots and screen sharing.
[Waybar and Fuzzel examples](data/examples) install in `/usr/share/owlbox/examples`.

## Moving from Openbox

Owlbox looks for `rc.xml` and `menu.xml` in `~/.config/owlbox/` first, then
in `~/.config/openbox/`. By default, it reloads `rc.xml` when you save it.

- **Share one file.** Openbox ignores the [`<owlbox>` section](docs/CONFIG.md).
- **Keep changes local to Owlbox.** In Settings, choose **Use a separate owlbox file**
  before editing `rc.xml`.

See the [migration guide](docs/GUIDE.md#migrating-from-openbox) for startup
programs and missing shortcuts, and [compatibility notes](docs/COMPATIBILITY.md)
for differences in window behavior.

## Project

Owlbox runs Openbox's window management code on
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
