# Workarounds for other projects' bugs

What owlbox, or its documentation, does to get around a bug or a missing
feature in another project. Each entry says where the workaround is, what
the real fix would be and where to report it, so it can be reported and
removed when the other project is fixed.

When adding a workaround, add it here. When reporting one, record the
issue's link and when it was reported.

## In owlbox's code

### GTK 3 dialogs without a parent

- **Where:** `handle_commit()` in `src/xdg.c` (`015235a`).
- **Problem:** some GTK 3 applications open dialogs without a parent
  (`gtk_window_set_transient_for()`), for example Thunar's Rename dialog
  (F2). Under X, GTK marks them as dialogs, and Openbox centers them over
  their application's windows (transient for the group). On Wayland, GTK 3
  sends no dialog type and gives such a dialog a parent only when its
  focused window is told it is focused, after the dialog was placed as a
  normal window.
- **Workaround:** when a client opens a new toplevel, owlbox tells the
  client's focused toplevel again that it is activated. GTK then sends
  `set_parent` before the dialog is mapped, and it is placed like Openbox
  places it under X.
- **What others do:** Mutter, labwc and Sway place a window over its parent
  only if it has one when it is mapped, so they place Thunar's Rename
  dialog like a normal window. Sway's maintainer's advice in
  [thunar#1439](https://gitlab.xfce.org/xfce/thunar/-/issues/1439) is that
  the application should set the parent.
- **Real fix:** each application sets the dialog's parent. GTK also warns:
  "GtkDialog mapped without a transient parent. This is discouraged".
- **Fixed in:** Thunar 4.21.6 (a development release, so 4.22): its
  Rename dialog gets the topmost Thunar window as its parent
  (`thunar_util_find_associated_window()`). 4.20.10 still sends
  `set_parent(nil)`.
- **Remove when:** not soon: other GTK 3 applications have the same
  omission, and the workaround costs one extra configure event per new
  window.

### Java applications under Xwayland

- **Where:** `session_environment()` in `src/session.c`, which sets
  `_JAVA_AWT_WM_NONREPARENTING=1` unless it is already set.
- **Problem:** Java's AWT draws blank windows under window managers that
  don't reparent, like Xwayland's.
- **Workaround:** the variable makes AWT work without reparenting. Sway and
  other Wayland compositors set it too.
- **Real fix:** in the JDK. Not for owlbox to report.

### GTK 4 themes in a gresource lose their styles when reloaded

- **Where:** `SettingsApp.do_startup()` in `settings/owlbox_settings/app.py`,
  which makes owlbox Settings use GTK's own Adwaita theme.
- **Problem:** with GTK 4.24.1 (GLib 2.90.1), a GTK 4 theme whose CSS only
  imports its styles from a `gtk.gresource` (WhiteSur: `@import
  url("resource:///org/gnome/theme/gtk.css")`) works when an application
  starts, but when GTK loads it again, which it does whenever the light or
  dark preference changes, the import fails ("Failed to import: The
  resource at /org/gnome/theme/gtk-dark.css does not exist") and the
  application is drawn without styles (transparent windows). Changing the
  preference back doesn't help, restarting the application does. Plain
  GTK 4 applications are affected, GTK 3 and libadwaita ones aren't.
  Reproduced with a few lines of Python (a window that sets
  `gtk-theme-name` to WhiteSur-Dark and flips
  `gtk-application-prefer-dark-theme`), not with Adwaita. GLib registers
  and unregisters two loads of the same gresource correctly; GTK's
  `gtk_css_provider_load_named()` registers the new resource before
  loading the CSS and unregisters the old one in the reset, which looks
  right in the source, so the cause wasn't found.
- **Workaround:** owlbox Settings, where the preference is changed, uses
  Adwaita, which follows the preference without reloading a gresource
  (most GTK 4 applications, made with libadwaita, look like it anyway).
- **Fixed in:** GTK 4.25.0 (so 4.26), commit 65986a3d, for
  [gtk#8499](https://gitlab.gnome.org/GNOME/gtk/-/issues/8499).
  `maybe_rerender_style_sheet()` reparsed the theme after a reset that had
  unregistered its gresource.
- **Remove when:** Arch has GTK 4.26 (check with the Python
  reproduction).

### Screen sharing something that doesn't change

- **Where:** `request_frame()` in `src/capture.c`.
- **Problem:** a capture session gets a frame when its source (a window or
  a monitor) changes, which the protocol allows. Zen (Firefox) sharing a
  window or monitor that doesn't change, through xdg-desktop-portal-wlr,
  showed nothing until it changed, although the first frame had been
  sent. Whether that frame is lost in xdg-desktop-portal-wlr or in Firefox
  isn't known yet.
- **Workaround:** when a session has waited a second for a frame, owlbox
  redraws the source, so it gets one.
- **Real fix:** in xdg-desktop-portal-wlr or Firefox, once found. Not
  reported yet.
- **Remove when:** that is fixed. It costs a render a second while
  something that doesn't change is shared.

## In users' setups (documentation only)

### Chromium and Electron find no keyring

- **Where:** docs/CONFIG.md ("The session") and docs/GUIDE.md
  ("Troubleshooting").
- **Problem:** Chromium and Electron choose a password store from the
  desktop's name and use none (plain text) for desktops they don't know,
  such as `XDG_CURRENT_DESKTOP=owlbox`, even when a Secret Service
  (gnome-keyring) is running.
- **Workaround:** start them with `--password-store=gnome-libsecret`.
  Setting `XDG_CURRENT_DESKTOP` to GNOME would make other programs act as
  under GNOME, so owlbox doesn't.
- **Real fix:** in Chromium, use the Secret Service when one is on the bus.
  Not reported by us; Chromium knows it chooses by the desktop's name.

### Claude Desktop's computer use (claude-desktop-extra)

The AUR package
[claude-desktop-extra](https://github.com/patrickjaja/claude-desktop-extra)
adds computer use to Claude Desktop on Linux. Two problems, both worked
around in the user's own setup (2026-10-21):

- **Not recognised as a wlroots compositor.** It uses its `wlroots-bridge`
  (screencopy, virtual keyboard and pointer, foreign-toplevel, all of which
  owlbox offers) only when `SWAYSOCK`, `HYPRLAND_INSTANCE_SIGNATURE` or
  `NIRI_SOCKET` is set. Otherwise it types through XWayland, which reaches
  only X applications, and takes screenshots through the portal, which asks
  every time.
  - **Workaround:** a copy of `com.anthropic.Claude.desktop` in
    `~/.local/share/applications` with
    `Exec=env NIRI_SOCKET=owlbox claude-desktop %U` (the app uses
    `NIRI_SOCKET` only for this check).
  - **Real fix:** detect wlroots compositors by their protocols; the
    bridge's own `wlroots-bridge doctor` already lists them.
- **Screenshots fail on NVIDIA.** wlroots offers screencopy in the
  renderer's preferred read format, which with NVIDIA's driver is
  `BGR888`; `wlroots-bridge` reports "unsupported screencopy pixel format
  Bgr888" and the app falls back to the portal. The same happens on Sway
  with NVIDIA.
  - **Workaround:** in `~/.config/owlbox/environment`,
    `export COWORK_SCREENSHOT_CMD='grim -g "{X},{Y} {W}x{H}" {FILE}'`;
    grim reads any format.
  - **Real fix:** `wlroots-bridge` converts the 24-bit formats.
- **To report:** the first at
  https://github.com/patrickjaja/claude-desktop-extra/issues (`_isWlroots()`
  in `js/cu_linux_executor.js`), the second at
  https://github.com/patrickjaja/wlroots-bridge/issues (`src/capture.rs`).
  Both still there on 2026-12-09. Not reported
  yet.

## Not worked around yet

Bugs that need a workaround, or a report, which haven't been decided on.

### Undecorated GTK 3 windows ask for server-side decorations

- **Problem:** a GTK 3 window made undecorated with
  `gtk_window_set_decorated(FALSE)` asks the compositor to decorate it:
  GTK sends `org_kde_kwin_server_decoration.request_mode(SERVER)`, which
  is what an ordinary GTK 3 window without a header bar sends too, so
  owlbox can't tell them apart and decorates both. Applications that draw
  their own title bar this way get two. Seen with Unsloth Studio
  (unsloth-desktop-bin 0.1.910.beta), a Tauri application (WebKitGTK in a
  GTK 3 window) with a title bar in HTML; Tauri's `decorations: false`
  probably does the same in every Tauri application. Under X, GTK sets the
  Motif hints and Openbox leaves the window undecorated.
- **Cause:** `gtk_window_realize()` in `gtk/gtkwindow.c` calls
  `gdk_wayland_window_announce_ssd()` for every window that isn't
  client-decorated, undecorated ones included, and
  `gdk_wayland_window_set_decorations()` does nothing on Wayland (GTK 3.24.52;
  the gtk-3-24 branch is the same as of 2026-10). The protocol's `NONE`
  mode is never used.
- **What others do:** KWin decorates them too with its default policy
  (`XdgToplevelWindow::preferredDecorationMode()`), see
  [this report](https://discuss.kde.org/t/borderless-gtk-windows-in-kde-wayland/44612)
  (Plasma 6.6). Sway and labwc offer the same protocol, so probably also
  (not tested). Mutter offers no decoration protocol, so GNOME draws
  nothing around them, which is probably why applications don't notice.
- **Reproduction:** in a headless owlbox, `WAYLAND_DEBUG=1` on a GTK 3
  window with `set_decorated(False)` shows `request_mode(2)`, and
  `--msg windows` shows it with a title bar (`"frame":[1,22,1,1]`):

      import gi; gi.require_version('Gtk', '3.0')
      from gi.repository import Gtk
      w = Gtk.Window(title="undecorated"); w.set_decorated(False)
      w.show_all(); Gtk.main()

- **Possible workarounds:** an `<application>` rule with
  `<decor>no</decor>` (tested; the border stays with `<keepBorder>`), or
  `GDK_BACKEND=x11` for the application. Both are per application. Not
  offering the KDE protocol would make GTK 3 applications without a header
  bar draw GTK's title bar instead of Openbox's, which is worse.
- **Real fix:** in GTK 3, request
  `ORG_KDE_KWIN_SERVER_DECORATION_MODE_NONE` for an undecorated window, as
  SDL does for borderless ones. owlbox already leaves windows in `NONE`
  mode undecorated (`kde_wants_server()` in `src/xdg.c`). Reported as
  [gtk#5479](https://gitlab.gnome.org/GNOME/gtk/-/issues/5479) (open since
  2022). What's left is a merge request (a few lines in
  `gtk_window_realize()`), which under GTK's AI policy the user would send.

## Reporting

Reports and contributions go through Daneel, the user's AI developer
(`daneel --help`), after the user has approved the text and told Daneel
to file it. Before drafting one, check that the bug is still in the
project's latest code, that it isn't reported or fixed already, and that
the project's contributing guide allows AI-written reports (GTK's AI
policy expects a human author: there the user files it).
Include the versions, the shortest reproduction (owlbox's headless backend
and `WAYLAND_DEBUG=1` traces are good for that), and what other compositors
do.
