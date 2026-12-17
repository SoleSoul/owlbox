# Roadmap

What is done is in [CHANGELOG.md](../CHANGELOG.md).

## Next

- **Stop copying owbox's settings**, in March 2027: `data/migrate-owbox`,
  its lines in `data/owlbox-session` and `meson.build`, and
  `check_rename()` in `tests/settings_test.py`. Remove the AUR packages'
  conflicts with owbox too.
- **More of Owlbox Settings**: mouse bindings, the menus, per-application
  rules, margins, monitor arrangement by dragging.
- **See what's missing from the desktop**: a page in Owlbox Settings listing
  what a desktop needs (panel, launcher, wallpaper, notifications, screen
  locker, screenshots and so on), with the program found for each, or the
  ones to install. It only informs: any program that does the job counts,
  a purpose can be dismissed, and nothing is installed. Settings itself
  needs python-gobject and gtk4, so what opens it must say when those are
  missing.
- **Owlbox's Waybar and Fuzzel configurations without copying**: use the
  ones in `data/examples` when the user has none, without writing to
  `~/.config`.
- **A wallpaper picker** in Owlbox Settings, showing it with swaybg.
- **Test more hardware**: multiple monitors, hotplug, suspend and resume,
  other GPUs.
- **Exercise the session lock** (swaylock, swayidle) and add the layer
  shell clients to the smoke test.
- **Protocol clients in the smoke test**, for what was only checked by
  hand: output management that fails halfway, pointer constraints,
  decoration mode changes, removing a workspace and its coordinates,
  paired `_NET_WM_STATE` changes, and a decimal-comma locale.
- **Messages at run time**: `g_message()` while Owlbox runs is queued for a
  dialog that is never shown, or logged (Openbox calls
  `ob_debug_show_prompts()` in its event loop).
- **HiDPI decorations**: render frames, menus and popups at the output's
  scale too, with the same code as Owlbox's scale (obrender drawing at a
  factor), so they're sharp on outputs at scale 2 and fractional scales.
- **Touchpad gestures as bindings**, for example
  `<mousebind button="Swipe3Left" action="Gesture">` in rc.xml.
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
