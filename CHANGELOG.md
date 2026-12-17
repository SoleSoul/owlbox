# Changelog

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

- **The project is now called owlbox.** It was owbox until 0.9.0 (the
  entries below use the new name). The programs, the `<owlbox>` section of
  rc.xml, `~/.config/owlbox`, the `OWLBOX_` variables, the session and the
  packages all changed, and the old names aren't read.

  For a few months, `owlbox-session` copies `~/.config/owbox` to
  `~/.config/owlbox` when there is no such directory yet. In the copy's
  rc.xml, menu.xml, autostart and environment it changes the names owbox
  defined: the section, the programs, the directories and the variables.
  `~/.config/owbox` stays as it was, as a backup. Change the names
  yourself in your own scripts and in other programs' files, like
  `~/.config/waybar/config.jsonc`.

- owlbox Settings has a Default Applications page: the web browser, email,
  calendar, file manager, terminal, text editor, image viewer, music,
  video, PDF viewer and archive manager. It saves them where all
  applications read them (`mimeapps.list` and `xdg-terminals.list`). It
  says when the default is an application that isn't installed, and when
  GTK applications (Thunar) won't find the terminal without
  xdg-terminal-exec.

- The menu's Terminal, and applications that run in a terminal, use the
  terminal chosen in `xdg-terminals.list` also without xdg-terminal-exec
  installed.

- Settings groups its pages and shows the save status in the header.
  The file button shows which rc.xml is in use and can reload it.

- Ctrl+F in Settings finds pages and controls by name.

- Saving rc.xml in Settings keeps comments before the root element and
  handles a UTF-8 byte-order mark without duplicating the XML declaration.

- Settings contacts the sound server only while the Sound page is open.

- In Key Bindings, click once to select a binding. Double-click or
  press Enter to edit it.

- Settings gives the selected window theme a border and separates each
  setting's description from its name.

- Theme previews use the theme directory found by Settings, including
  themes outside the preview tool's installation directory.

- Settings shows custom monitor scales and all mirrored rotations.
  The Appearance page uses owlbox's scale limits and opens even if the
  scale is invalid.

- Brightness keys still succeed when a notification cannot be shown.

- Removing a monitor rule restores the default mode, scale and rotation.

- An incomplete rc.xml save keeps the current settings and the file watch.
  Syntax errors appear in a dialog and in the log with the file and line.

- Fractional output scales and refresh rates work in decimal-comma locales.

- Closing Settings saves pending edits and offers to keep editing on failure.

- Backlight command failures reach Settings and the brightness keys.

- Settings preserves rc.xml files that omit the Openbox namespace.

- Reloading rc.xml leaves sleeping monitors off until they wake.

- Window frames follow changes in the negotiated xdg decoration mode.

- Pagers see the same desktop grid and starting corner as keyboard navigation.

- Desktop names follow rc.xml edits and keep names assigned by pagers.

- Removing a workspace keeps the other workspaces, names and windows together.

- X windows can change two states in one request, including both maximize axes.

- Pointer locks and confinement respect pointer focus, committed regions
  and absolute pointer motion.

- Slow pipe menus no longer block other Wayland clients. Pipe menus
  retain support for the character encodings declared in their XML.

- Output management tests all monitors together and restores the previous
  configuration if a commit fails.

- Panels reserve space on their own monitor, including between stacked monitors.

- Settings merges independent edits, including additions and removals,
  and reports which changes could not be saved. Reload from Disk keeps
  the other editor's value and returns to the same page.

- Removing the current last desktop selects its predecessor.

- Locking waits for a protected frame on every active monitor before
  reporting success and releasing the suspend delay.

- A frame that fails to draw is tried again after a short wait.

## 0.9.0 (2026-12-07)

- The brightness keys work on external monitors, over DDC/CI with
  `ddcutil`, and change the monitor you're on. owlbox Settings' Displays
  page has a brightness slider for each monitor, or says why it can't set
  it.
- owlbox Settings has a Sound page: the output and input devices, their
  volume and mute, and the input's level. It works with PipeWire and
  PulseAudio, and follows changes made elsewhere.
- owlbox Settings' Other Settings page opens the programs for the settings
  it leaves to them (network, Bluetooth, printers, the camera, firmware
  updates, passwords, the input method), or names the package to install.
- Windows that draw their own titlebar, such as GTK 4 applications, move
  and resize from it again (broken in 0.8.2).
- Their window menu opens at a right click on the titlebar, as owlbox's
  own titlebar does: a quick click showed it at the window's corner.

## 0.8.2 (2026-12-05)

- Choosing a window or screen to share from Chrome works: Chrome asks
  while its "Window" or "Entire Screen" tab is pressed, and releasing the
  button closed owlbox's menu as if cancelled. Now a window that got a press
  gets its release, and a menu opened meanwhile stays open.

## 0.8.1 (2026-11-08)

- logind's idle inhibitors (`systemd-inhibit --what=idle`) no longer keep
  the monitors on: programs take them to keep the computer awake and
  reachable (Claude Desktop's Remote Control always does), not the screen.
  They still hold off logind's `IdleAction`. Video players, calls and
  applications asking through D-Bus or the portal keep the monitors on as
  before.

## 0.8.0 (2026-11-03)

- Drawing tablets (tablet-v2): applications that support them, such as
  Krita and GIMP, get the pen's pressure, tilt, rotation and buttons, and
  the tablet's buttons. For owlbox and other applications the pen is the
  mouse pointer.
- Input methods, such as fcitx5 (text-input-v3 and input-method-v2):
  owlbox passes the keys to the input method, its text to the application,
  and shows its candidates below the text cursor.
- Sharing a window shows the window itself, not the windows covering it,
  and works while it is minimized.
- Sharing a window or a monitor that doesn't change starts at once:
  browsers showed nothing until something on it changed.
- Applications always get a keymap: Chrome crashed when it started while
  an input method, such as fcitx5, was running or had just quit.
- Changing the keyboard settings no longer replaces the keymap of an input
  method's or another program's virtual keyboard.

## 0.7.0 (2026-11-02)

- Explicit synchronization (linux-drm-syncobj), when the GPU's driver
  supports it, as NVIDIA's does: Vulkan applications and Xwayland use it
  there instead of implicit synchronization.
- Applications can keep the monitors on through D-Bus: owlbox serves
  `org.freedesktop.ScreenSaver` (VLC, Steam, Chromium), and the portal's
  Inhibit goes to the GTK portal, which uses it (GTK 4 applications).
- logind's idle inhibitors (`systemd-inhibit --what=idle`) keep the
  monitors on too.
- owlbox tells logind when the session is idle and when it is locked
  (`loginctl` shows it, logind's `IdleAction` works).
- Wayland applications can set their window icon (xdg-toplevel-icon), as
  Qt and SDL applications do; owlbox shows it in the title bar, the window
  lists and Alt-Tab, instead of the desktop entry's.
- An X application launched with startup notification opens on the desktop
  it was launched from, as in Openbox.
- layer-shell version 5 (panels can choose their exclusive edge) and
  wl_fixes.
- docs/STANDARDS.md lists the standards owlbox follows, and how far.

## 0.6.0 (2026-11-02)

- owlbox Settings has a Launcher & Panels page: the launcher and panels
  key (the key, the launcher, dimming), and the panels (the program
  started with the session, waybar by its service and others from the
  autostart, and hiding them), which were spread over the Appearance and
  Key Bindings pages. Any command can be the panel or the launcher.
- owlbox Settings' Autostart page also lists the applications of XDG
  autostart (~/.config/autostart) and the systemd user services that
  start with the session, like waybar, each with a switch.
- A tap of two modifiers together, like Ctrl+Super (`C-Super_L` with
  `tap="yes"`), runs in either order, and owlbox Settings can record it.
- owlbox Settings opens at once the first time too: the themes' previews
  are made in the background, a few at a time, instead of one after
  another before the window could show (seconds on a slow computer).
- A user guide, docs/GUIDE.md: installing, starting, configuring, moving
  from Openbox, and the programs that make a complete desktop with owlbox.
  It is the ArchWiki draft, readable on GitHub.
- Fixed: with a panel running, each reload of rc.xml (owlbox Settings saves
  it at each change) left owlbox using freed memory for the space the
  panels reserve, which could give windows the wrong area or crash it. A
  reload also leaked some memory, a leak that came from Openbox.
- Fixed: GrowToEdge could get stuck short of an edge with a terminal,
  which rounds its size to whole character cells: the next GrowToEdge
  asked for the same edge again. It now goes on to the next edge, as
  labwc does.
- Fixed: `owlbox --msg` (used by owlbox-screenshot and scripts) replaced
  the running owlbox's log, ~/.cache/owlbox/owlbox.log, with an empty one.
- Fixed: tapping Super again didn't close rofi, which opens again when
  owlbox closes it. The launcher TogglePanels started now ends with the
  panels.
- Fixed: changing the Super key's binding in owlbox Settings removed its
  launcher, so tapping Super showed the panels without it.

## 0.5.0 (2026-10-31)

- owlbox Settings makes the title bars that applications draw (GTK 4 and
  libadwaita header bars) like owlbox's: the buttons from the theme's
  `<titleLayout>`, and the double, middle and right clicks from the
  `Titlebar` mouse bindings, written to GNOME's
  `org.gnome.desktop.wm.preferences` and GTK's settings.ini. It is a
  switch on the Applications page, on by default.
- Fixed: Super+Down (`Unsnap`) didn't restore a window maximized with
  Super+Up, and a window maximized from a snapped one, or snapped from a
  maximized one, went back to the wrong size.
- A snapped window that is maximized, with the title bar button for
  example, goes back to its half or quarter when unmaximized, like in GNOME
  and Windows. It was put back there, but no longer snapped, so Super+Down
  didn't restore it.
- Fixed: a window keeping the monitors on (a video, or an Electron
  application like Claude Desktop) kept them on after it was minimized,
  moved to another desktop or shaded, until it was closed. Only a window
  that can be seen keeps them on now, and not one that is unmapped (closed
  to the tray).
- Input from other programs, through virtual keyboards and pointers (wtype,
  computer use tools), is timed by owlbox, as X does for fake input. Their
  own times can be on another clock, which could confuse focus stealing
  prevention.

## 0.4.0 (2026-10-23)

- New windows are placed in the middle of the monitor, cascading down and
  to the right where they would hide a whole window, like KDE and labwc.
  Openbox's placement (the free area with the least overlap) put them in
  corners, like a password prompt over a maximized window. It is still
  there: `<placement>openbox</placement>` in `<owlbox>`, or "Where there is
  room" in owlbox Settings.
- New windows, launchers and popups (Alt-Tab, the desktop switcher) open
  on the monitor in use, the one the pointer or the focus moved to last,
  like in KDE, rather than on the primary monitor. It is the new value
  `Current` of `<monitor>` and `<primaryMonitor>`, and owlbox Settings has
  the choice for windows.
- owlbox Settings has an Applications page for the look of applications:
  GTK theme, light or dark preference, icon and cursor themes, fonts. They
  are saved in GSettings, which GTK applications on Wayland, libadwaita,
  Electron and browsers follow, and in GTK's settings.ini for applications
  running on X. The icon theme is also set for Qt in qt5ct/qt6ct, when
  they are used.
- Qt applications follow the same settings: owlbox sets
  `QT_QPA_PLATFORMTHEME=gtk3`, Qt's own GTK theme, unless it is already
  set. Without it they were light with hardly any icons.
- owlbox Settings no longer has separate icon and cursor themes for owlbox:
  owlbox uses the applications' (it still reads them from rc.xml).
- owlbox Settings is drawn with GTK's Adwaita, light or dark as the
  preference says, instead of the GTK theme: with GTK 4.24 a theme like
  WhiteSur lost its styles when the preference changed. See
  docs/WORKAROUNDS.md.

## 0.3.2 (2026-10-21)

- Fixed: owlbox Settings was laid out right to left in a right-to-left
  language like Hebrew, with its English text. Until it is translated it
  keeps the left-to-right layout.
- Fixed: the screen sharing menu offered windows to applications that
  asked for a screen, and screens to ones that asked for a window. It now
  offers only what the application can share. owlbox's
  xdg-desktop-portal-wlr configuration uses the chooser type `dmenu` for
  this; restart xdg-desktop-portal-wlr after updating.
- Fixed: GTK 3 dialogs that have no parent window, like Thunar's Rename,
  were placed like new windows, often in the top left. They are now
  centered over their application, as Openbox does under X. See
  docs/WORKAROUNDS.md.
- Fixed: the pointer started in the top left corner. It now starts in the
  middle of the screen, where the X server puts it.
- Fixed: without a physical keyboard, virtual keyboards (remote control and
  automation tools, owlbox-input) lost the first keys they typed.
- Changed: when owlbox runs on a console, the messages of the programs it
  starts go to the systemd journal (`journalctl -t owlbox`), not to the
  console, so applications' complaints when owlbox exits no longer fill it.
- The example fuzzel configuration leaves out applications meant only for
  other desktops (`filter-desktop`), like Xfce's settings dialogs.
- Documentation: the keyring (gnome-keyring, and the password store of
  Chromium and Electron applications), and docs/WORKAROUNDS.md, the
  workarounds for other projects' bugs.

## 0.3.1 (2026-10-20)

- Fixed: a panel run as a systemd service (waybar.service) didn't start
  after logging out and in. Its display went away before owlbox stopped the
  session's services, so it failed until systemd stopped restarting it.
  owlbox now stops them while the display is still there, and clears failed
  services when the session starts.
- Fixed: menus and tooltips of bars (a tray icon's menu in waybar) never
  showed. Their popups get their parent from the layer surface after they
  are made, and owlbox ignored them.
- Fixed: an application's menu stayed open when clicking outside of it,
  on the desktop, a frame or another window. The click now closes it, as
  in other compositors.
- Fixed: the example waybar configuration kept its bars from reserving
  space, so without `<autoHide>` they covered maximized windows' title
  bars. owlbox already gives hidden panels' space to the windows. The smoke
  test now runs waybar and checks both.
- The descriptions say that owlbox is based on Openbox's code, not that it
  is Openbox: it is an independent project, not affiliated with the Openbox
  developers.

## 0.3.0 (2026-10-19)

The first public release.

- **Tap Super** to bring up the panels and a launcher above the dimmed
  windows, fullscreen ones included, a moment to switch tasks that ends with
  Escape, a click elsewhere, picking a window in the taskbar, or tapping
  Super again. `<owlbox><panels><autoHide>` keeps the panels hidden the rest
  of the time. This is the new `TogglePanels` action, `tap="yes"` key
  bindings (a modifier pressed and released alone), and `owlbox-launcher`.
  `/usr/share/owlbox/examples` has waybar (a thin top bar and a centered
  taskbar) and fuzzel configurations made for it.
- **owlbox's scale** (`<owlbox><scale>`, and Settings → Appearance → Size of
  owlbox): window frames, menus, Alt-Tab and the other popups drawn larger
  than the theme, with their fonts, while applications keep their size.
  Themes stay sharp: bevels, borders and button bitmaps grow by whole
  numbers of pixels.
- owlbox Settings: themes have their own page, finer sizes, readable names
  for media keys, and Key Bindings offers owlbox's default bindings that an
  Openbox rc.xml (or a copy of an older owlbox's) doesn't have, like Print
  Screen and the volume keys.
- **A session that works out of the box**:
  - The monitors turn off after 10 minutes without input (unless a video
    keeps them on), and the screen locks then, before suspending, and from
    the menu, with swaylock or another installed locker
    (`<owlbox><idle>`, Settings → Displays).
  - The menu's new Leave submenu: Lock Screen, Suspend, Log Out, Restart,
    Shut Down.
  - The default rc.xml binds the volume and brightness keys to the new
    `owlbox-volume` and `owlbox-brightness`, which show the level in a
    notification, the media keys to playerctl, and Print Screen to the new
    `owlbox-screenshot` (the screen, Alt for the focused window, Shift for
    an area).
  - The system autostart starts an installed polkit agent, `owlbox-session`
    points `SSH_AUTH_SOCK` at the SSH agent systemd started, and owlbox
    starts `owlbox-session.target` (graphical-session.target), so the
    session's services stop at logout.
- `owlbox --msg windows` reports each frame's size around its window.
- Fixed: owlbox crashed when a monitor's scale changed after a reconfigure
  while the pointer was over an application using its own cursor shape.
- Fixed: a `~` at the end of a command wasn't expanded (an Openbox bug), so
  the default Super+E (`xdg-open ~`) did nothing.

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
