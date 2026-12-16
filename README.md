# owlbox — a Wayland compositor based on Openbox

<img src="data/artwork/moonrise.svg" align="right" width="96" height="96" alt="An owl perched on a branch against a lavender moon">

owlbox is a stacking Wayland compositor based on
[Openbox](http://openbox.org): built from Openbox's window management code,
for people who like Openbox and want to use Wayland. The name is short for
**O**pen **W**ay**L**and **Box**.

> **owlbox is not Openbox.** It is an independent project that reuses
> Openbox's source code under the GPL. It isn't made, endorsed or supported
> by the Openbox developers: please report problems with owlbox here, not to
> Openbox.

It aims for Openbox's goals (standards compliant, complete, light, sane
defaults), and to make moving from Openbox easy:

- **Openbox's configuration.** owlbox reads `rc.xml` and `menu.xml` from
  `~/.config/owlbox/`, or from `~/.config/openbox/` if there is no owlbox one.
  Key and mouse bindings, actions, per-application rules, margins, desktops,
  placement and focus settings are meant to work as in Openbox.
- **Openbox's themes.** Openbox themes (`openbox-3/themerc`) are drawn by
  Openbox's own theme engine, ported to cairo and pango.
- **Openbox's behavior.** Window management, focus, stacking, placement,
  menus, Alt-Tab, the desktop switcher, move and resize with resistance are
  Openbox's code, adapted to run on
  [wlroots](https://gitlab.freedesktop.org/wlroots/wlroots) in place of
  Xlib. Where owlbox differs, [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md)
  says so.
- **X applications** run through Xwayland and are managed like in Openbox,
  ICCCM and EWMH hints included.

Openbox is a window manager that its users build a desktop around, finding
and setting up the other programs a session needs. owlbox aims to be more
complete out of the box: an applications menu, a settings application,
screen locking, monitors that turn off when idle, and keys for the volume,
brightness and screenshots work from the first login (using the usual
programs for them, swaylock, grim and the like, when they are installed). It
adds what Openbox left to the X server (keyboard layouts, input devices,
monitors), and what most Openbox users add on top of it:

- snapping windows to the screen's halves and quarters by dragging, or with
  Super+arrows
- a scale for owlbox itself: Openbox themes drawn larger and sharp on high
  resolution screens, without making applications larger
- tap Super to bring up the panels and a launcher over the dimmed desktop,
  a moment to switch tasks that ends with Escape or picking a window;
  panels can stay hidden the rest of the time (example waybar and fuzzel
  configurations included)
- a built-in applications menu generated from the installed applications
- **owlbox Settings**, one application for all of it: themes (with
  previews), the look of applications (GTK theme, icons, cursor, fonts,
  light or dark, and title bars drawn by applications that match owlbox's
  buttons and clicks), windows, displays (and their brightness), sound, desktops, keyboard layouts, mouse and
  touchpad, key bindings (press the keys, pick the action), autostart and
  the default applications, and the programs for the rest (network, Bluetooth, printers...).
  It edits the same rc.xml, keeps what it doesn't show, and helps moving
  from Openbox
- screen sharing (of a monitor or a window) with an Openbox style menu to
  choose what to share
- input methods such as fcitx5, and drawing tablets with pressure and tilt
- what a desktop session needs out of the box: monitors that turn off when
  idle, locking (when idle, before suspending, from the menu), Lock,
  Suspend, Restart and Shut Down in the menu, volume and brightness keys
  that show the level, screenshots (Print Screen), a polkit agent, the SSH
  agent, and the systemd graphical session
- a control socket for scripting (`owlbox --msg`)
- automatic reload when `rc.xml` changes, so any editor's changes apply
  immediately

See [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md) for what differs from
Openbox, and [docs/ROADMAP.md](docs/ROADMAP.md) for what is planned.

Status: early but usable. It is used as a daily session on
real hardware (an NVIDIA GPU on the DRM backend), with Wayland and X
applications, waybar, swaybg, fuzzel and screen sharing in a browser.
Multiple monitors and hotplugging haven't been tried yet. Bug reports are
welcome, especially where owlbox behaves differently from Openbox.

## Installing

On Arch Linux, from the AUR: `yay -S owlbox` (or any AUR helper), or
`owlbox-git` for the latest commit.

## Building

Dependencies (Arch package names): `wlroots0.20 libinput libxkbcommon pixman
glib2 libxml2 pango cairo librsvg libsfdo xcb-util-wm wayland
wayland-protocols meson ninja`. Install `xorg-xwayland` to run X
applications, `python-gobject` and `gtk4` for owlbox Settings, and
`xdg-desktop-portal-wlr` with PipeWire and WirePlumber for screen sharing.

On Arch, `dist/arch` has a package of the working copy's last commit:

    cd dist/arch && makepkg -si

Or with meson directly:

    meson setup build --prefix=/usr --sysconfdir=/etc
    ninja -C build
    sudo ninja -C build install

(The default prefix `/usr/local` works too, but some display managers only
look for sessions in `/usr/share/wayland-sessions`.)

## Running

- **From a display manager**, choose the *owlbox* session.
- **From a text console**, run `owlbox-session`. It reads
  `~/.config/owlbox/environment` first, like `openbox-session` does.
- **Nested**, inside another Wayland or X session, run `owlbox`. It opens a
  window to try it out in.

Programs to start with the session go in `~/.config/owlbox/autostart`, a shell
script, as with Openbox. Applications in the XDG autostart directories
(`~/.config/autostart`) are started too.

A complete desktop needs a few other programs: a panel (waybar), a launcher
(fuzzel), a wallpaper (swaybg), a screen locker (swaylock), notifications,
screenshots (grim, slurp)... [docs/GUIDE.md](docs/GUIDE.md) recommends one
for each, and owlbox includes example configurations for waybar and fuzzel
in `/usr/share/owlbox/examples`.

## Configuration

Run **owlbox Settings** (`owlbox-settings`, also in owlbox's menu). Press
**Ctrl+F** to find a page or setting and **Enter** to open the first match.

Changes apply as they are made. If you edit the same setting in another editor,
Settings keeps the value on disk and saves independent edits. If it cannot
tell which repeated entries changed, it leaves that group unsaved. The
warning names the unsaved settings. **Reload from Disk** discards those
edits and reads the file again. If another conflict appears, Settings
shows it first and waits for you to reload again.

If you come from Openbox, it uses your Openbox
rc.xml and offers to keep a separate copy for owlbox, and its Autostart page
shows what your Openbox autostart ran and what replaces the X programs.

Or copy the defaults and edit them:

    mkdir -p ~/.config/owlbox
    cp /etc/xdg/owlbox/{rc.xml,menu.xml,autostart,environment} ~/.config/owlbox/

Or keep using your Openbox files: with no `~/.config/owlbox/rc.xml`, owlbox
reads `~/.config/openbox/rc.xml`. Openbox's documentation applies:
<http://openbox.org/wiki/Help:Configuration>.

owlbox's own settings go in an `<owlbox>` section of `rc.xml`, which Openbox
ignores, so one file serves both. They cover the keyboard layout, touchpad
and mouse settings, monitors, owlbox's scale, cursor and icon themes,
decorations, snapping and Xwayland. The installed `rc.xml` documents each of them, and
[docs/CONFIG.md](docs/CONFIG.md) is the reference.

`owlbox --reconfigure` reloads the configuration (saving rc.xml does it too),
`owlbox --exit` exits. `owlbox --msg` runs actions and lists windows, see
`man owlbox`.

## Documentation

- [docs/GUIDE.md](docs/GUIDE.md): a user guide, with the programs that make
  a complete desktop with owlbox
- [docs/CONFIG.md](docs/CONFIG.md): the `<owlbox>` settings and the control
  socket
- [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md): differences from Openbox
- [docs/STANDARDS.md](docs/STANDARDS.md): the standards owlbox follows
  (Wayland protocols, EWMH, freedesktop.org, systemd), and how far
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): how Openbox's code was
  brought to Wayland, a map of the source
- [docs/DECISIONS.md](docs/DECISIONS.md): design decisions and why
- [docs/WORKAROUNDS.md](docs/WORKAROUNDS.md): workarounds for other
  projects' bugs, and where to report them
- [docs/ROADMAP.md](docs/ROADMAP.md): what's next
- [AGENTS.md](AGENTS.md): how to work on owlbox (building, testing,
  documenting, releasing), for people and AI agents

## License

GPL-2.0-or-later, like Openbox, whose code much of this is. Copyright Dana
Jansens, Mikael Magnusson and the Openbox contributors, and the owlbox
contributors. owlbox is not affiliated with the Openbox project; the
Openbox name is used only to say what owlbox is based on and compatible
with.
