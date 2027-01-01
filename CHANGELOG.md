# Changelog

Owlbox was called Owbox until 0.9.0. The older entries use the new name.

## Unreleased

### Changed

- Touchpads scroll naturally (the content follows the fingers) unless set
  otherwise, as Owlbox Settings already showed.
- Owlbox Settings frames each section's settings, and its search results name
  the section.
- Desktop Report also checks for *libnotify*, which shows the volume and
  brightness.

### Fixed

- Owlbox's Fuzzel configuration isn't too large on small, sharp screens. To
  update yours, run `owlbox-report --configs fuzzel`.
- Owlbox's Waybar dock disappears when there are no windows, where an empty
  pill stayed. To update yours, run `owlbox-report --configs waybar`.
- Every `<device>` in rc.xml that matches an input device applies to it,
  where only the last one did.
- A window that opens by itself no longer takes the focus while you type or
  click in another one, or right after you went to another window or desktop,
  like Google Meet's floating window. Owlbox shows that it wants attention.
- X applications can open a window without it taking the focus.
- A window that starts maximized or fullscreen, by itself or by a rule, is
  drawn like that from the start, where it showed at another size first.
- An application is told that its window is maximized again when it leaves
  fullscreen.

## 0.13.0 (2026-12-24)

### New

- **Desktop Report sets up Owlbox's configurations** for Waybar, Fuzzel and
  swaync, all or one of them. Your own files are kept as backups.
- **A swaync configuration** for notifications matches the Waybar and Fuzzel
  ones, and Waybar's has a bell that opens its panel.

### Changed

- Screenshots go to the clipboard only. Click the notification, or its Save
  button if it shows one, to save one in `Pictures/Screenshots`.
- Print Screen chooses an area, and Shift+Print Screen takes the whole screen,
  as in GNOME and KDE. An `rc.xml` of your own keeps its keys.

### Fixed

- The screen locker always has the keyboard. With an application's menu open,
  or a launcher started while the screen was locked, the password you typed
  went there instead, and unplugging a monitor could leave no way to unlock.
- Locking the screen ends what was going on: a window being dragged stuck to
  the pointer after unlocking, and the key that locked the screen repeated
  without end the next time you typed it.
- New windows opened by a click open in front, such as Thunar's preferences,
  or a folder that a browser opens in a file manager already running. A
  notification center opened from a panel by tapping Super stays open.
- Owlbox goes on after the GPU was reset, where the screen froze.
- A busy application isn't closed by moving the mouse over it, and a stuck
  program or very many open windows can't freeze the session.
- A window with a size in the application rules opens at that size, where it
  showed at its own size first.
- Touching a window focuses and raises it, and a finger can drag it by a
  titlebar that the application draws.
- An Owlbox in a window of another desktop doesn't crash when that one ends.

## 0.12.0 (2026-12-17)

### New

- **Desktop Report**, in the menu under Owlbox, shows which programs your
  desktop has, which are missing or not running, and what to install. Run
  `owlbox-report` for it in a terminal.

### Fixed

- The menu's Edit Configuration opens the configuration file in use in your
  text editor, where it often opened a web browser. If you have a `menu.xml` of
  your own, use the new `EditConfig` action in it.
- Choosing Settings in the menu says what to install when PyGObject or GTK 4
  is missing, where nothing happened before.
- The menu's Terminal skips a chosen terminal that is no longer installed.

## 0.11.0 (2026-12-17)

### New

- **Moonrise** is the new default theme. Your own choice of theme stays.
- **Moonrise Light** and the classic Openbox themes are in Owlbox Settings,
  under Window Theme.

### Fixed

- Alt+Shift+Tab works when Alt+Shift switches keyboard layouts.
- Title bar buttons keep highlighting after scrolling, dragging a window or
  opening its menu.

## 0.10.0 (2026-12-15)

**Owbox is now called Owlbox.** Your settings are copied to
`~/.config/owlbox` the first time you log in. If your own scripts or waybar
configuration mention `owbox`, change the name there.

### New in Owlbox Settings

- **Default Applications:** choose your browser, file manager, terminal and
  more.
- **Search:** press Ctrl+F to find a page or setting.
- **Save status:** see whether your changes are saved.
- **Key Bindings:** double-click a binding to edit it.

### Changed

- A syntax error in rc.xml shows a dialog with the line, and your current
  settings stay.
- The screen is locked on every monitor before the computer suspends.
- Slow pipe menus no longer freeze the desktop.

### Fixed

- Panels reserve space only on their own monitor.
- Reloading rc.xml no longer wakes sleeping monitors.
- Removing a desktop from a pager removes the right one.
- Many smaller bugs.

## 0.9.0 (2026-12-07)

### New

- **Brightness of external monitors:** use the brightness keys, or the
  sliders in Owlbox Settings under Displays. This needs `ddcutil`.
- **Sound page** in Settings: choose the output and input devices, and their
  volume.
- **Other Settings page:** opens the programs for the network, Bluetooth,
  printers and more.

### Fixed

- GTK 4 windows can be moved and resized from their title bar again.
- Their window menu opens where you click.

## 0.8.2 (2026-12-05)

- Fixed: choosing a window or screen to share from Chrome works.

## 0.8.1 (2026-11-08)

- Fixed: programs that keep the computer awake, like Claude Desktop, no
  longer keep the monitors on. Video players and calls still do.

## 0.8.0 (2026-11-03)

### New

- **Drawing tablets:** Krita, GIMP and others get the pen's pressure, tilt
  and buttons.
- **Input methods,** such as fcitx5.
- **Sharing a window** shows only that window, even when it's covered or
  minimized.

### Fixed

- Sharing a window or monitor starts at once in browsers.
- Chrome no longer crashes when it starts with an input method running.

## 0.7.0 (2026-11-02)

### New

- **Explicit sync,** when the graphics driver supports it, as NVIDIA's does.
- **Window icons** set by Wayland applications are shown.
- VLC, Steam, Chromium and others can keep the monitors on.
- The system knows when the session is idle or locked (`loginctl`).

### Fixed

- An X application opens on the desktop it was launched from.

## 0.6.0 (2026-11-02)

### New

- **Launcher & Panels page** in Owlbox Settings: choose the launcher, the
  panels and the key that shows them.
- **Autostart page:** switch the applications and services that start with
  the session on or off.
- **Two modifiers tapped together,** like Ctrl+Super, can be a key binding.
- **A user guide:** docs/GUIDE.md.

### Fixed

- Settings opens at once the first time too.
- Reloading rc.xml with a panel running could crash Owlbox.
- GrowToEdge could get stuck short of an edge with a terminal.
- Tapping Super again closes rofi.
- Changing the Super key's binding in Settings keeps its launcher.

## 0.5.0 (2026-10-31)

### New

- **Matching title bars:** GTK 4 applications get the same title bar buttons
  and clicks as other windows. You can turn it off in Owlbox Settings, under
  Applications.
- A snapped window goes back to its half or quarter after being maximized.

### Fixed

- Super+Down restores a window maximized with Super+Up, at the right size.
- Videos no longer keep the monitors on when their window is minimized,
  closed to the tray or on another desktop.

## 0.4.0 (2026-10-23)

### New

- **Look of applications:** choose the theme, light or dark, icons, cursors
  and fonts in Owlbox Settings, under Applications. Qt applications follow it
  too.

### Changed

- New windows open in the middle of the monitor. For Openbox's placement,
  choose "Where there is room" in Settings.
- New windows, launchers and popups open on the monitor in use, not on the
  primary one.
- Owlbox uses the same icons and cursors as the applications.

## 0.3.2 (2026-10-21)

### Changed

- The screen sharing menu offers only what the application asked for, windows
  or screens. Restart xdg-desktop-portal-wlr after updating.
- Messages of the programs Owlbox starts go to the journal
  (`journalctl -t owlbox`).

### Fixed

- Dialogs like Thunar's Rename open over their application.
- The pointer starts in the middle of the screen.
- Owlbox Settings is no longer mirrored in languages like Hebrew.

## 0.3.1 (2026-10-20)

- Fixed: waybar starts again after logging out and in.
- Fixed: menus and tooltips of bars are shown.
- Fixed: clicking outside an application's menu closes it.
- Fixed: the example waybar no longer covers maximized windows' title bars.

## 0.3.0 (2026-10-19)

The first public release.

### New

- **Tap Super** to show the panels and a launcher above your windows. Tap it
  again or press Escape to hide them.
- **Larger window frames and menus:** set their size in Owlbox Settings,
  under Appearance. Applications keep theirs.
- **Idle and locking:** the monitors turn off and the screen locks after 10
  minutes, and before suspending. Locking needs a locker, like swaylock.
- **Leave menu:** lock, suspend, log out, restart or shut down.
- **Volume, brightness, media and Print Screen keys** work.
- **Example configurations** for waybar and fuzzel, in
  `/usr/share/owlbox/examples`.

### Fixed

- Owlbox could crash when a monitor's scale changed.
- Super+E opens the home directory.

## 0.2.0 (2026-10-19)

- Owlbox Settings: appearance (themes with previews), windows, displays,
  desktops, keyboard, mouse and touchpad, key bindings and autostart, with
  help moving from Openbox.
- Screen sharing of monitors and windows, with Owlbox's own menu to choose
  what to share, and 32 bit capture formats on GPUs that prefer 24 bit
  (NVIDIA).
- Fixes from daily use: submenus, menus closed with the keyboard, client
  side decorated windows' position, rolling up and un/decorating them, key
  bindings in other keyboard layouts, services left by an earlier session.

## 0.1.0 (2026-10-19)

Openbox's window management on wlroots: frames, themes, focus, stacking,
placement, menus, Alt-Tab, desktops, move and resize, all actions,
per-application settings. xdg-shell, Xwayland, layer shell, session lock,
and the protocols panels, launchers and screenshot tools use. The `<owlbox>`
settings (keyboard, input devices, outputs, themes, decorations, snapping),
the applications menu, the control socket, reload on change.
