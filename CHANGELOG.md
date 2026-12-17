# Changelog

owlbox was called owbox until 0.9.0. The older entries use the new name.

## Unreleased

- Moonrise is the new default theme for window frames, menus and popups.
  Moonrise Light and the classic Openbox themes are available in Settings
  under Window Theme. An existing theme choice in `rc.xml` still takes precedence.

- Title bar buttons keep highlighting under the pointer after scrolling,
  dragging a window or opening its menu.

- Alt+Shift+Tab works when Alt+Shift switches keyboard layouts
  (`grp:alt_shift_toggle`). The layout switches when the keys are released
  with no other key pressed, so shortcuts with both keep working. The same
  goes for the other options with two of Shift, Ctrl, Alt and Super.

- The Sound page of owlbox Settings no longer leaves `pactl subscribe`
  running when Settings is killed or the session ends while it's open.

## 0.10.0 (2026-12-15)

- **The project is now called owlbox** (it was owbox until 0.9.0). The
  programs, the `<owlbox>` section of rc.xml, `~/.config/owlbox`, the
  `OWLBOX_` variables, the session and the packages have the new name. The
  old names aren't read.

  If you have no `~/.config/owlbox`, your settings are copied from
  `~/.config/owbox` when the session starts, and the old directory stays as a
  backup. Change the name yourself in your own scripts and in other programs'
  files, like waybar's `config.jsonc`.

- owlbox Settings has a Default Applications page: the web browser, email,
  file manager, terminal, text editor and others.

- Settings groups its pages, finds pages and settings with Ctrl+F, and shows
  whether your changes are saved. In Key Bindings, double-click a binding to
  edit it.

- Settings keeps changes made to rc.xml elsewhere while it's open, and says
  which of its own it couldn't save.

- A syntax error in rc.xml is shown in a dialog, with its file and line, and
  owlbox keeps the current settings.

- Locking waits until every monitor shows the lock screen before it lets the
  computer suspend.

- Slow pipe menus no longer freeze the desktop.

- Fixed with several monitors: panels reserve space on their own monitor
  only, and a monitor change that fails is undone on all of them. Reloading
  rc.xml no longer wakes sleeping monitors.

- Fixed: removing a desktop from a pager removes that desktop, and the
  others keep their windows and names.

- Many smaller fixes.

## 0.9.0 (2026-12-07)

- The brightness keys work on external monitors too, with `ddcutil`, and
  change the monitor you're on. owlbox Settings' Displays page has a
  brightness slider for each monitor.
- Settings has a Sound page: the output and input devices, their volume and
  mute.
- Settings' Other Settings page opens the programs for the network,
  Bluetooth, printers, the camera, firmware updates, passwords and the input
  method, or names the package to install.
- Fixed: windows that draw their own titlebar, such as GTK 4 applications,
  move and resize from it again (broken in 0.8.2), and their window menu
  opens where you click.

## 0.8.2 (2026-12-05)

- Fixed: choosing a window or screen to share from Chrome works. The menu
  closed when the mouse button was released.

## 0.8.1 (2026-11-08)

- Fixed: programs that keep the computer awake, like Claude Desktop, no
  longer keep the monitors on. Video players and calls still do.

## 0.8.0 (2026-11-03)

- Drawing tablets: applications such as Krita and GIMP get the pen's
  pressure, tilt, rotation and buttons. In other applications the pen is the
  mouse pointer.
- Input methods, such as fcitx5, work.
- Sharing a window shows the window itself, not the windows covering it, and
  works while it is minimized.
- Fixed: sharing a window or a monitor showed nothing in browsers until
  something on it changed.
- Fixed: Chrome crashed when it started while an input method was running or
  had just quit.

## 0.7.0 (2026-11-02)

- Explicit synchronization, when the GPU's driver supports it, as NVIDIA's
  does.
- More applications can keep the monitors on, such as VLC, Steam and
  Chromium.
- The system knows when the session is idle or locked: `loginctl` shows it,
  and logind's `IdleAction` works.
- Wayland applications can set their window icon, as Qt and SDL applications
  do.
- An X application opens on the desktop it was launched from, as in Openbox.
- docs/STANDARDS.md lists the standards owlbox follows.

## 0.6.0 (2026-11-02)

- owlbox Settings has a Launcher & Panels page: the key that shows them, the
  launcher, the panels, and hiding them. Any command can be the panel or the
  launcher.
- Settings' Autostart page also lists the applications and services that
  start with the session, each with a switch.
- Two modifiers tapped together, like Ctrl+Super, can be a key binding, in
  either order.
- Settings opens at once the first time too.
- A user guide, docs/GUIDE.md.
- Fixed: reloading rc.xml with a panel running could give windows the wrong
  area or crash owlbox.
- Fixed: GrowToEdge could get stuck short of an edge with a terminal.
- Fixed: `owlbox --msg` emptied the running owlbox's log.
- Fixed: tapping Super again didn't close rofi.
- Fixed: changing the Super key's binding in Settings removed its launcher.

## 0.5.0 (2026-10-31)

- The title bars that applications draw (GTK 4 and libadwaita) get the same
  buttons and clicks as owlbox's. owlbox Settings' Applications page has a
  switch for it, on by default.
- A snapped window that is maximized goes back to its half or quarter when
  unmaximized, and stays snapped.
- Fixed: Super+Down didn't restore a window maximized with Super+Up, and
  windows both snapped and maximized went back to the wrong size.
- Fixed: a video or an Electron application kept the monitors on after its
  window was minimized, shaded, closed to the tray or moved to another
  desktop.
- Fixed: input from automation tools, like wtype, could confuse which window
  gets the focus.

## 0.4.0 (2026-10-23)

- New windows open in the middle of the monitor, cascading when they would
  hide another. For Openbox's placement, choose "Where there is room" in
  owlbox Settings, or `<placement>openbox</placement>` in `<owlbox>`.
- New windows, launchers and popups open on the monitor in use rather than
  the primary one. Settings has the choice for windows.
- Settings has an Applications page for the look of applications: theme,
  light or dark, icons, cursors and fonts. Qt applications follow it too.
- owlbox uses the applications' icon and cursor themes, so Settings no longer
  has separate ones for it.
- Settings itself is drawn with GTK's Adwaita theme, light or dark.

## 0.3.2 (2026-10-21)

- The screen sharing menu offers only what the application asked for, windows
  or screens. Restart xdg-desktop-portal-wlr after updating.
- The messages of the programs owlbox starts go to the systemd journal
  (`journalctl -t owlbox`), not to the console.
- Fixed: GTK 3 dialogs with no parent window, like Thunar's Rename, open over
  their application, not in the top left.
- Fixed: the pointer starts in the middle of the screen, not in the corner.
- Fixed: owlbox Settings was laid out right to left in languages like Hebrew,
  though its text is English.
- Fixed: automation tools' first keys were lost without a physical keyboard.

## 0.3.1 (2026-10-20)

- Fixed: waybar run as a systemd service didn't start after logging out and
  in.
- Fixed: menus and tooltips of bars, like a tray icon's menu in waybar, never
  showed.
- Fixed: an application's menu stayed open when clicking outside of it.
- Fixed: with the example waybar configuration, bars covered maximized
  windows' title bars.

## 0.3.0 (2026-10-19)

The first public release.

- **Tap Super** to bring up the panels and a launcher above the dimmed
  windows, fullscreen ones included. Escape, a click elsewhere or tapping
  Super again ends it. `<owlbox><panels><autoHide>` keeps the panels hidden
  the rest of the time. `/usr/share/owlbox/examples` has waybar and fuzzel
  configurations made for it.
- **owlbox's scale**, in owlbox Settings under Appearance: larger window frames,
  menus and popups, while applications keep their size.
- **A session that works out of the box**:
  - The monitors turn off and the screen locks after 10 minutes without
    input, unless a video is playing. It also locks before suspending. This
    needs swaylock or another locker.
  - The menu has a Leave submenu: Lock Screen, Suspend, Log Out, Restart,
    Shut Down.
  - The volume, brightness, media and Print Screen keys work.
  - A polkit agent and the SSH agent are set up when installed, and the
    session's services stop at logout.
- Settings has a page for themes, and offers the default key bindings your
  rc.xml doesn't have.
- Fixed: owlbox could crash when a monitor's scale changed.
- Fixed: Super+E did nothing.

## 0.2.0 (2026-10-19)

- owlbox Settings: appearance (themes with previews), windows, displays,
  desktops, keyboard, mouse and touchpad, key bindings and autostart, with
  help moving from Openbox.
- Screen sharing of monitors and windows, with owlbox's own menu to choose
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
