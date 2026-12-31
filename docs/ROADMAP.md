# Roadmap

What is done is in [CHANGELOG.md](../CHANGELOG.md).

## Next

- **Stop copying owbox's settings**, in March 2027: `data/migrate-owbox`,
  its lines in `data/owlbox-session` and `meson.build`, and
  `check_rename()` in `tests/settings_test.py`. Remove the AUR packages'
  conflicts with owbox too.
- **More of Owlbox Settings**: mouse bindings, the menus, per-application
  rules, margins, monitor arrangement by dragging.
- **Owlbox's Waybar, Fuzzel and swaync configurations without copying**: use
  the ones in `data/examples` when the user has none, without writing to
  `~/.config`.
- **HiDPI decorations**: render frames, menus and popups at the output's
  scale too, with the same code as Owlbox's scale (obrender drawing at a
  factor), so they're sharp on outputs at scale 2 and fractional scales.
- **One place that decides who has the keyboard**: the lock screen, menus,
  launchers (`exclusive` in layers.c, `override_focus` in seat.c), panels,
  drags, input methods and clients' grabs each have their own flags and set
  the focus themselves. The lock screen's bugs of 2026-12 came from their
  combinations. Have one function in seat.c find the owner from the state,
  and test the combinations.
- **Picture-in-picture windows** (Google Meet's, videos) in the bottom right
  corner, above the others and on all desktops, as under X. A Wayland
  application marks them with `xx-pip-v1` (KWin has it, Chrome is due to in 162),
  or with its successor
  [xdg-pip](https://gitlab.freedesktop.org/wayland/wayland-protocols/-/merge_requests/132),
  still in review. Without it they are ordinary windows, which Owlbox
  doesn't guess about. wlroots has to allow the new xdg_surface role first:
  up to 0.20 it knows only toplevels and popups.
- **A wallpaper picker** in Owlbox Settings, showing it with swaybg.
- **Test more hardware**: multiple monitors, hotplug, suspend and resume,
  other GPUs.
- **Test the lock with suspend and hotplug on hardware**, and swayidle. The
  smoke test covers who has the keyboard and headless monitors.
- **Protocol clients in the smoke test**, for what was only checked by
  hand: output management that fails halfway, pointer constraints,
  decoration mode changes, removing a workspace and its coordinates,
  paired `_NET_WM_STATE` changes, and a decimal-comma locale.
- **Messages at run time**: `g_message()` while Owlbox runs is queued for a
  dialog that is never shown, or logged (Openbox calls
  `ob_debug_show_prompts()` in its event loop).
- **Touchpad gestures as bindings**, for example
  `<mousebind button="Swipe3Left" action="Gesture">` in rc.xml.
- **Drag and drop by touch**: only the pointer can start a drag
  (`handle_request_start_drag`), see sway's touch drags.
- **Tearing for fullscreen games** that ask for it (tearing-control), as an
  option, with a normal frame when the output refuses (see sway's
  `output_can_tear`). It needs testing on the GPU.
- **Optional eye candy**, off by default: rounded corners, shadows,
  window open/close and iconify animations, opacity rules per application.
- **Publish [GUIDE.md](GUIDE.md) on the ArchWiki** (see AGENTS.md).
- **wlroots 0.21** when it is released. Its window capture leaves out
  hidden surfaces: with 0.20, sharing a Zen or Firefox window shows it
  off-center with black space at the top-left (an unmapped subsurface
  counts in the size; fixed in wlroots 3513da76c).

## Later, maybe

- `_NET_WM_DESKTOP` and X pagers, which need support in wlroots' xwm
- a dock for X dockapps under Xwayland
- per-monitor desktops, as an option
- live window thumbnails in the Alt-Tab dialog
- screenshots and screen sharing of a powered-off monitor (wlroots refuses
  a disabled output; it needs rendering the capture offscreen)
- packages for other distributions. Undecided; the user doesn't want to
  maintain them, so the aim would be to help the distributions' own
  packagers. On 2026-12-17, 0.10.0 compiled unchanged, with only the
  distribution's packages, on Fedora 44 and 45, Debian testing and Ubuntu
  26.10 (only compiled: no package made, no smoke test). Debian 13 (wlroots
  0.18) and Ubuntu 26.04 (0.19) are too old without bundling wlroots.
  openSUSE Tumbleweed has wlroots 0.20, but no libsfdo was found. Options:
  build on those distributions in CI, so that it stays easy to package;
  or also packaging files, with a deb and an rpm for each release of a
  distribution, built before tagging and attached to the GitHub release

## Ideas, undecided

What other compositors have and Owlbox doesn't, to look through when choosing
what to improve. Nothing here is planned or ruled out. Color management, HDR
output and VR headsets (drm-lease) are left out for now, see
[DECISIONS.md](DECISIONS.md).

- **Monitors:** adaptive sync only while a window is fullscreen, keeping the
  mode the monitor already has at start (no blank screen), virtual monitors
  (for a remote screen), and focusing or moving windows to the monitor in a
  direction or by name (`MoveResizeTo` has next, previous and a number).
- **Snapping:** regions defined in rc.xml, for layouts beyond halves and
  quarters, and a gap at the edges of the screen for the move actions.
- **Touchscreens and tablets:** tying one to a monitor, a tablet's active
  area, rotation and pressure range, a relative (mouse-like) pen, and actions
  for a tablet's buttons.
- **Mouse and touchpad:** scroll speed, choosing the button for scrolling
  with a button held, custom acceleration curves, three-finger drag, and
  hiding the pointer when idle.
- **Keyboard:** a layout for each window, and key bindings that work while
  the screen is locked (volume, media) or while an application takes all the
  shortcuts (a virtual machine).
- **Accessibility:** a screen magnifier.
- **Translations:** the strings from Openbox are still marked for them
  (`src/gettext.h`), so Openbox's could be reused.
- **Security:** choosing which privileged protocols applications may use
  (screen capture, virtual input). Owlbox only keeps them from sandboxed
  applications.
- **Window rules:** matching by the sandbox's application, ignoring an
  application's requests for focus, and fixing a window in place.
- **Turning off the middle-click clipboard** (the primary selection).
