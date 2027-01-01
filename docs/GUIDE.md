# Owlbox

*A user guide in the form of an ArchWiki article, so it can become one.
Package names are Arch Linux's. Related articles:
[Openbox](https://wiki.archlinux.org/title/Openbox),
[Wayland](https://wiki.archlinux.org/title/Wayland),
[Waybar](https://wiki.archlinux.org/title/Waybar),
[Xwayland](https://wiki.archlinux.org/title/Xwayland).*

[Owlbox](https://github.com/SoleSoul/owlbox) is a stacking
[Wayland](https://wiki.archlinux.org/title/Wayland) compositor based on the
code of [Openbox](https://wiki.archlinux.org/title/Openbox). It reads
Openbox's configuration files (`rc.xml`, `menu.xml`) and themes, and keeps
Openbox's window management behavior, on top of wlroots. It is an
independent project unaffiliated with the Openbox developers.

## Installation

Install the [owlbox](https://aur.archlinux.org/packages/owlbox) package, or
[owlbox-git](https://aur.archlinux.org/packages/owlbox-git) for the
development version.

For panels, launchers and other optional programs, see
[A complete desktop](#a-complete-desktop). For X applications, install
`xorg-xwayland`. For *Owlbox Settings*, install `python-gobject` and `gtk4`.

## Starting

Choose the *Owlbox* session in a
[display manager](https://wiki.archlinux.org/title/Display_manager) that
supports Wayland sessions, or run `owlbox-session` from a
[virtual console](https://wiki.archlinux.org/title/Linux_console).
`owlbox-session` reads `~/.config/owlbox/environment` first, like
*openbox-session* does, and points `SSH_AUTH_SOCK` at the
[SSH agent](https://wiki.archlinux.org/title/SSH_keys#SSH_agents) started
by systemd.

Owlbox starts the [user](https://wiki.archlinux.org/title/Systemd/User) unit
`owlbox-session.target`, which is bound to `graphical-session.target`, so
user services that belong to the graphical session (for example
`waybar.service`) start and stop with it.

### Trying Owlbox in a window

Run `owlbox --no-autostart` inside a Wayland or X session to skip startup
programs. Both desktops still share a D-Bus session. If you open Thunar
in the test window first, Super+E on the main desktop can open folders
in the test window too.

To keep launches separate, give the test session its own bus and runtime
directory. On Wayland, keep the full path to the outer display.

```sh
(
    case ${WAYLAND_DISPLAY-} in
        ''|/*) ;;
        *) export WAYLAND_DISPLAY="$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ;;
    esac
    runtime=$(mktemp -d) || exit 1
    XDG_RUNTIME_DIR="$runtime" XDG_CACHE_HOME="$runtime/cache" \
        dbus-run-session -- owlbox --no-autostart
)
```

The two sessions still share configuration files.

## Configuration

### Owlbox Settings

Right-click the desktop and choose *Owlbox → Settings* in the default menu,
or run `owlbox-settings`. Press **Ctrl+F** to find a page or setting and
**Enter** to open the first match.

- **Desktop** lets you adjust window behavior, configure desktops and
  choose a launcher and panels. In *Window Theme*, choose *Moonrise*
  (the default), *Moonrise Light* or any Openbox theme for window frames,
  menus and popups. In *Appearance*, you can [enlarge the window frames](#larger-decorations)
  independently of applications.
- **Devices & Input** covers displays, brightness, sound, keyboard layouts,
  mouse and touchpad. To add a shortcut, open *Key Bindings*, press the
  keys and choose an action.
- **Applications & System** covers application style, default applications
  and autostart, including XDG applications and systemd user services.
  *Application Style* controls GTK themes, icons, cursors, fonts, light or
  dark mode and the buttons and clicks on title bars drawn by applications.
  *Other Settings* opens tools for networking, Bluetooth, printers, cameras,
  firmware and passwords, or names the package to install.

Settings applies changes automatically. It preserves comments and settings
it doesn't show in `rc.xml`. Default applications use `~/.config/mimeapps.list`
and `~/.config/xdg-terminals.list`.

**Editing in two places.** If another editor changes the same setting,
Settings keeps the value on disk and saves independent edits. If it can't
tell which repeated entries changed, it leaves that group unsaved.
The warning names the unsaved changes. *Reload from Disk* discards those
edits. If another conflict appears, Settings shows it first and waits for
you to reload again.

### Configuration files

Owlbox looks for `rc.xml` and `menu.xml` separately in `~/.config/owlbox/`,
then `~/.config/openbox/`, then the [system configuration directories](CONFIG.md#where-the-files-are).
To start with the system defaults, copy the files you want to customize.
The following commands prompt before replacing an existing file.

    $ mkdir -p ~/.config/owlbox
    $ cp -i /etc/xdg/owlbox/{rc.xml,menu.xml} ~/.config/owlbox/

Owlbox reloads `rc.xml` when you save it unless you turn off
`<reloadOnChange>`. Use `owlbox --reconfigure` to reload manually and
`owlbox --exit` to exit. Run `owlbox --msg config-file` to see which file
is in use.

Openbox ignores the `<owlbox>` section of `rc.xml`, so the two programs can
share a file. The section covers keyboard layouts, input devices, monitors,
cursor and icon themes, placement, snapping, idle and locking, frame scaling,
panels and Xwayland. See the [configuration reference](CONFIG.md), the
comments in `/etc/xdg/owlbox/rc.xml` and `man owlbox`.

### Autostart

Put shell commands to run at login in `~/.config/owlbox/autostart`.
The [system script](../data/autostart) runs first. Applications in the
[XDG Autostart](https://wiki.archlinux.org/title/XDG_Autostart) directories,
including `~/.config/autostart/`, also start at login.
For session variables, see the [example environment file](../data/environment).

### Migrating from Openbox

When Settings opens your Openbox `rc.xml`, edits affect both desktops.
Choose *Use a separate Owlbox file* before editing to give Owlbox its own
copy. When using system defaults, the first change creates a personal copy.

Owlbox skips `~/.config/openbox/autostart`. The *Autostart* page lists
its commands and suggests Wayland replacements.

- Key bindings, mouse bindings, menus, per-application settings and themes
  keep working.
- Replace *tint2* with [Waybar](https://wiki.archlinux.org/title/Waybar),
  and *nitrogen* or *feh* with `swaybg`. Use *Keyboard*, *Mouse & Touchpad*
  and *Displays* in Owlbox Settings in place of *setxkbmap*, *xinput* and
  *xrandr*. Use Owlbox's idle settings with `swaylock` in place of
  *xscreensaver* and *xset*.
- An Openbox `rc.xml` lacks Owlbox's default shortcuts for the media keys,
  Print Screen and tapping Super. Open *Key Bindings* in Owlbox Settings
  to add them.
- *obconf* is replaced by Owlbox Settings.

## A complete desktop

Owlbox manages windows, draws their frames, menus and the Alt+Tab switcher,
turns the monitors off when idle, and binds the media keys and Print
Screen. These programs provide the rest of the desktop. Alternatives that
support the same Wayland protocols work too. Packages are in the official
repositories unless marked AUR.

*Owlbox → Desktop Report* in the menu (or `owlbox-report` in a terminal)
shows which of the main ones you have, which are missing or not running, and
the command to install them. It installs nothing itself. Pressing `c` in it
(or `owlbox-report --configs`) lists Owlbox's configurations for Waybar,
Fuzzel and *swaync*, to choose all or one of them to put in place. Files of
your own are renamed to `NAME.before-owlbox`, never overwritten.

| Purpose | Recommended | Alternatives | Notes |
|---|---|---|---|
| Panel, taskbar, tray | `waybar` | | `/usr/share/owlbox/examples/waybar` has a configuration made for Owlbox. Start it with the session in Owlbox Settings' *Launcher & Panels* page (it enables `waybar.service`). |
| Launcher | `fuzzel` | `wofi`, `rofi` | Tapping Super shows it, see [Panels on Super](#panels-on-super). `/usr/share/owlbox/examples/fuzzel` has a matching configuration. |
| Terminal | `foot`, `xdg-terminal-exec` | any | The menu's *Terminal* and applications that run in a terminal use the one chosen in Owlbox Settings' *Default Applications* page, else the first one installed. `$TERMINAL` (set in `~/.config/owlbox/environment`, like `export TERMINAL=alacritty`) comes before both. With *xdg-terminal-exec*, programs that start terminal applications themselves (GTK's) use the chosen one too. |
| Wallpaper | `swaybg` | | Without one, Owlbox fills the desktop with `<owlbox><background>`. |
| Notifications | `mako`, `libnotify` | `swaync`, `dunst` | Any daemon that provides `org.freedesktop.Notifications` works. The volume and brightness keys show their level through it, with *libnotify*. `/usr/share/owlbox/examples/swaync` has a configuration for *swaync* that matches the Waybar one, whose bell shows its panel of past notifications. |
| Screen locker | `swaylock` | `gtklock` | Owlbox runs it when the monitors turn off, before suspending, and from the menu's *Lock Screen*. No *swayidle* is needed. |
| Authentication agent | `polkit-gnome` | `lxqt-policykit` | Owlbox starts an installed one, see [Polkit](https://wiki.archlinux.org/title/Polkit#Authentication_agents). |
| Screenshots | `grim`, `slurp` | | Print Screen (an area), Shift+Print Screen (the whole screen) and Alt+Print Screen (the window) copy a screenshot to the clipboard with `owlbox-screenshot`. It needs `wl-clipboard` for that. Click the notification, or its *Save* button if it shows one (Xfce's), to save the picture in `Pictures/Screenshots`. *dunst* uses the middle button by default. |
| Clipboard | `wl-clipboard`, `wl-clip-persist` | `cliphist` | *wl-clip-persist* keeps copied text after the program it came from closes. |
| Volume, media and brightness keys | `libpulse` (*pactl*), `playerctl`, `brightnessctl`, `ddcutil` | | The default bindings use them. *ddcutil* sets the brightness of external monitors over DDC/CI, from the keys and Owlbox Settings' *Displays* page; some monitors need DDC/CI turned on in their own menu. |
| Audio settings | `pavucontrol` | `pwvucontrol` | Owlbox Settings' *Sound* page chooses the devices and sets their volume; *pavucontrol* sets each application's volume and the devices' profiles. |
| Network | `network-manager-applet` | `iwgtk` (AUR) | For [NetworkManager](https://wiki.archlinux.org/title/NetworkManager) or [iwd](https://wiki.archlinux.org/title/Iwd). |
| Bluetooth | `blueman` | | |
| Printers | `cups`, `system-config-printer` | | See [CUPS](https://wiki.archlinux.org/title/CUPS). |
| Camera settings | `cameractrls` | `guvcview` | Exposure, white balance, focus and the like (the camera's V4L2 controls). Cameras forget them when unplugged or restarted: turned on in *cameractrls*, its service sets the first preset again whenever the camera appears. |
| Firmware updates | `fwupd`, `gnome-firmware` | | Updates the firmware of the computer and devices from the [LVFS](https://fwupd.org/). Enable `fwupd-refresh.timer` to check for new firmware every day; `fwupdmgr` does the same on the command line. See [fwupd](https://wiki.archlinux.org/title/Fwupd). |
| Night light | `wlsunset` | `gammastep` | |
| Monitor profiles | `kanshi` | `wdisplays` | Use *Displays* in Owlbox Settings to arrange monitors. *kanshi* switches between setups automatically. |
| File manager | `thunar` | `strata-bin` (AUR), `pcmanfm-qt`, `nautilus` | Super+E opens the home folder with the default one. *Open Terminal Here* in Thunar uses the terminal chosen in Xfce's *Default Applications* and needs `xfce4-settings`; Strata uses the one chosen in Owlbox Settings when `xdg-terminal-exec` is installed. |
| Screen sharing | `xdg-desktop-portal-wlr`, `pipewire`, `wireplumber` | | Owlbox shows its own menu to choose a monitor or a window. *WirePlumber* is needed even when [PulseAudio](https://wiki.archlinux.org/title/PulseAudio) handles the sound. |
| Other portals (file choosers) | `xdg-desktop-portal-gtk` | | |
| Keyring | `gnome-keyring`, `seahorse` | | *seahorse* shows and edits the passwords and keys. See [GNOME/Keyring](https://wiki.archlinux.org/title/GNOME/Keyring). |
| Drawing tablet | Built in | | Applications that support the Wayland tablet protocol can use pen pressure and tilt. |
| Input method | `fcitx5` | | For languages typed through an input method, such as Chinese or Japanese. It starts with the session. Wayland applications use it directly; X applications need `export XMODIFIERS=@im=fcitx` in `~/.config/owlbox/environment`. See [Fcitx5](https://wiki.archlinux.org/title/Fcitx5). |

## Tips and tricks

### Panels on Super

Tapping Super (pressing and releasing it alone) shows the panels and the
launcher over the dimmed windows, until Escape, a click elsewhere, or
switching to a window. Owlbox Settings' *Launcher & Panels* page chooses the
panel, the key, the launcher, the dimming and whether the panels stay hidden
the rest of the time. In `~/.config/owlbox/rc.xml`, keeping them hidden, so
windows have the whole screen, is:

```xml
<owlbox>
  <panels>
    <autoHide>yes</autoHide>
    <dim>40</dim>
  </panels>
</owlbox>
```

The binding is an ordinary key binding with the `tap` attribute (any key,
or two modifiers together like `C-Super_L`):

```xml
<keybind key="Super_L" tap="yes">
  <action name="TogglePanels"><launcher>owlbox-launcher</launcher></action>
</keybind>
```

### Larger decorations

`<owlbox><scale>` draws window frames, menus and popups larger than the
theme without making applications larger, which suits Openbox themes on
high resolution monitors. Choose *Appearance* in Owlbox Settings.

### Scripting

`owlbox --msg` uses the [control socket](CONFIG.md#the-control-socket) to run
Openbox actions or list windows, desktops and monitors as JSON.

    $ owlbox --msg 'action <action name="GoToDesktop"><to>2</to></action>'
    $ owlbox --msg windows

## Troubleshooting

### The lock screen does not take the password

Switch to a text console with `Ctrl+Alt+F3`, log in, and unlock from there:

    pkill -USR1 -x swaylock

Your applications keep running. Return to the session with
`Ctrl+Alt+F1`, or the number of its console. If the screen is black because
the locker crashed, only a new locker can unlock it, as the protocol
requires. Start one first, with the display's name from
`ls $XDG_RUNTIME_DIR/wayland-*`:

    WAYLAND_DISPLAY=wayland-0 swaylock -f

### Screen sharing shows nothing

Make sure [WirePlumber](https://wiki.archlinux.org/title/WirePlumber) is
running; without a session manager, PipeWire does not connect the streams.

### X panels and pagers show no windows

X programs such as *tint2* cannot see Wayland windows. Use a Wayland panel
such as [Waybar](https://wiki.archlinux.org/title/Waybar).

### Chromium or Electron programs find no keyring

Chromium and Electron choose their password store by the desktop's name,
and do not know Owlbox. Start them with `--password-store=gnome-libsecret`,
see [Chromium](https://wiki.archlinux.org/title/Chromium#Force_a_password_store).
When logging in on a text console, add *pam_gnome_keyring* to
`/etc/pam.d/login` to unlock the keyring, see
[GNOME/Keyring](https://wiki.archlinux.org/title/GNOME/Keyring#PAM_step).

### Logging out leaves services failed

Owlbox stops `owlbox-session.target` when it exits and clears failed user
units when it starts. If Owlbox crashed, run
`systemctl --user reset-failed`.

## See also

- [CONFIG.md](CONFIG.md), the reference of the `<owlbox>` settings, and
  [COMPATIBILITY.md](COMPATIBILITY.md), the differences from Openbox
- [Openbox](https://wiki.archlinux.org/title/Openbox) on the ArchWiki
- [Openbox configuration documentation](http://openbox.org/wiki/Help:Configuration),
  which applies to Owlbox
