# owbox review, 2026-12-15

Reviewed main at `9239bfe` with wlroots 0.20.2. The first pass found
eight issues. The deeper review found twelve more. Nineteen were
reproduced in isolation. The session-lock finding comes from tracing
the code and needs hardware verification. No fixes are included.

## Recommended order

1. Fix the session lock first. Check presentation on every output before
   reporting success or releasing the sleep delay on the normal path.
2. Protect user edits and desktop state. Test removing the active desktop
   and saving Settings after another program edits rc.xml.
3. Fix display layout, rollback and power handling together. Use two
   virtual outputs in CI, then repeat on hardware.
4. Add small Wayland and X11 clients to CI for the protocol cases below.
   Check the events and properties applications receive alongside IPC.
5. Move pipe menus off the main loop. Measure frame times on hardware
   before making broader rendering changes.

## First priority

### 1. Session lock reports success before presentation

**Code review.** [`handle_new_lock`](../src/layers.c) creates the blank
scene rectangle, calls [`seat_set_locked`](../src/seat.c) and sends
`locked` immediately. wlroots 0.20.2 sends that event directly.
[`idle_set_locked`](../src/idle.c) also releases the logind sleep delay
during that call. Neither path waits for output presentation. The
[session-lock protocol](https://wayland.app/protocols/ext-session-lock-v1)
requires a locked frame to have been presented on every output first.

Block normal input immediately. Track successful presentation
of the protected scene per output, including layout changes. Recompute
the blank rectangle and lock-surface geometry when outputs change.
Gate the success notification and normal release of the sleep delay on
that completion. Test delayed and failed presentation, two outputs,
hotplug and locker exit. Verify suspend and resume on DRM. The
[smoke test](../tests/smoke.py) checks that a command ran by creating
a file. It cannot establish when a locked frame was visible.

## High priority

### 2. Removing the active last desktop leaves no valid current desktop

With a window on desktop 4 of 4, `RemoveDesktopLast` moved the window to
index 2 but `--msg desktops` still reported index 3 with three names.
Reducing three desktops to two in rc.xml while on the third had the same
effect. Selecting an existing desktop restored a valid index.

[`screen_set_num_desktops`](../src/screen.c) excludes the case where the
old index equals the new count. Openbox checks every out-of-range index.
Handle startup separately and select the last remaining desktop before
publishing changes. Check focus, window visibility, the IPC index and
exactly one active workspace after both operations.

### 3. Saving Settings can undo another editor's changes

Open rc.xml in [`RcXml`](../settings/owbox_settings/rcxml.py), change the
theme from Clearlooks to Onyx externally, then save a keyboard edit
through the original object. The keyboard change persisted but the theme
reverted to Clearlooks. The whole file is replaced from an old snapshot.

Check the file revision before replacing it. Apply independent edits to
the latest document and ask the user to resolve conflicting edits. Test
both ordinary writes and editors that replace the file atomically.

### 4. A panel can put windows on the wrong monitor

Stack two 1280 × 720 outputs vertically, with a 32 px Waybar at the top
of each. With the pointer on the upper monitor, a new foot window opened
at y=720 on the lower one. Maximizing on either monitor gave y=720 and a
720 px frame, under the lower panel. Without bars the same test gave y=0
and y=720 respectively.

[`arrange_output`](../src/layers.c) converts each output's reserved space
to a distance from the desktop edge. [`screen_update_areas`](../src/screen.c)
limits that distance to half the desktop height. The lower bar's 752 px
becomes 720 px and applies across the same x range on both monitors.

Keep the [layer-shell exclusive zone](https://wayland.app/protocols/wlr-layer-shell-unstable-v1)
on its output. Keep X struts in desktop coordinates. Check that the two
maximized frames start at y=32 and y=752 and are each 688 px high.
Repeat with side bars, negative origins and different output scales.

### 5. A rejected display change can leave half the changes applied

On two headless outputs, request scale 2 on one and adaptive sync on the
other in one output-management request. The backend rejected adaptive
sync. The client received `failed`, but scale 2 stuck and the other
monitor moved from x=1280 to x=640.

[`apply_manager_config`](../src/output.c) commits each output separately.
The [protocol's failed event](https://wayland.app/protocols/wlr-output-management-unstable-v1)
says the compositor should revert changes. Test the whole configuration,
use a backend-wide commit where supported, restore earlier changes on
partial failure and publish the final layout together. Verify both request
orders and compare the actual output states and layout before and after.

### 6. A slow pipe menu stalls the whole desktop

With a pipe menu that waits 800 ms before returning valid XML, a concurrent
`grim` capture took 834–849 ms. Baseline captures took 19–41 ms.
[`menu_pipe_execute`](../src/menu.c) waits synchronously, as Openbox does.
In owbox the same thread also serves Wayland clients.

Read the generator asynchronously. Preserve Openbox's menu format and
cache lifetime. Discard late results after dismissal or reload. Test that
another client can complete a Wayland round trip while the generator
is still running.

### 7. Pointer constraints activate too early and miss absolute motion

A test client received `locked` before `wl_pointer.enter`, including when
the pointer started outside the window. Absolute motion from
`owbox-input` then produced `wl_pointer.motion` while locked. Confinement
to `x=[240,350), y=[120,240)` still delivered (480.5,260.5).
The [pointer constraints protocol](https://wayland.app/protocols/pointer-constraints-unstable-v1)
requires pointer focus and a position inside the region on activation.

[`update_constraint`](../src/seat.c) uses keyboard focus. Only the
relative motion path calls `apply_constraint_motion`. Check pointer
focus and committed region changes, constrain absolute and relative
motion consistently, and preserve relative events during a lock. Test
event order, region changes and both motion sources.

### 8. X applications lose one change from a paired state request

A 480 × 320 Xlib window asked for both maximize axes in one
`_NET_WM_STATE` message. It became 1280 × 320 with only the horizontal
property. Adding vertical separately gave 1280 × 697. Paired removal
left it vertically maximized. A paired skip-taskbar and skip-pager
request also lost the skip-pager property.

[EWMH](https://specifications.freedesktop.org/wm/latest/ar01s05.html)
allows two changes per message. In [xwayland.c](../src/xwayland.c),
applying the first writes current state back into the wlroots fields
that still hold the remaining request. Capture the requested state
before publishing changes, as Openbox's `client_set_state` does. Apply
both axes together when possible. Check both atom orders and the X
properties after add, remove and toggle.

## Medium priority

### 9. A request to remove Mail removes Chat instead

With Work, Mail, Media and Chat, a Wayland client requested removal of
Mail (desktop-2). The server sent `removed` for Chat (desktop-4).
The IPC list became Work, Mail, Media.

[`handle_ws_commit`](../src/toplevel.c) selects the requested desktop
but shrinking the array always destroys its last handle. Honor the
[requested workspace](https://wayland.app/protocols/ext-workspace-v1)
or decline the operation. Keep surviving handles, names, windows and
focus together. Test first, middle and last removal with another desktop
active.

### 10. Desktop names do not follow edits

Changing Mail to Chat in rc.xml left Mail in `--msg desktops` across
reloads. [`screen_update_desktop_names`](../src/screen.c) copies all
old names before consulting the file. Distinguish pager overrides from
configuration defaults. Verify editing, clearing and restoring names
with a fixed desktop count.

### 11. Pagers get a different grid from desktop navigation

With a horizontal 2 × 2 layout starting at bottom right, the server sent
(0,0) for desktop 1 and (1,0) for desktop 2. Moving left without wrapping
from desktop 1 selected desktop 2. The advertised coordinates put it
to the right.

[`toplevel_update_desktops`](../src/toplevel.c) ignores the starting
corner. Share the coordinate calculation with `get_row_col` in
[screen.c](../src/screen.c). Compare [workspace coordinates](https://wayland.app/protocols/ext-workspace-v1)
with directional actions for both orientations and all corners.

### 12. Changing decoration mode leaves the old frame in place

An xdg-shell client changed decoration mode after mapping, acknowledged
the configure and committed. On a switch to server decorations its
frame stayed `[0,0,0,0]`. In the other direction the server kept a
`[1,24,1,5]` frame. The client received the new mode in both directions.

[`handle_commit`](../src/xdg.c) checks size hints but misses changes in
the effective [decoration mode](https://wayland.app/protocols/xdg-decoration-unstable-v1).
Update the frame when the negotiated mode takes effect. Test both
directions and preserve client geometry.

### 13. Reloading can wake an idle output while IPC reports it off

With locking disabled on the test display, wait for idle power-off.
`grim` failed as expected. Reconfigure without input. Capture then
succeeded while `--msg outputs` still reported `power=false`. Input
restored agreement. This was a virtual output.

[`configure_output`](../src/output.c) enables the output independently
of its `powered_off` flag. Reconcile configured availability and actual
power state on reload. Check the backend and IPC through idle, reload,
disable and wake. Confirm physical power behavior on DRM.

### 14. Settings duplicates sections in unnamespaced XML

owbox loaded a plain `<openbox_config>` with six desktops. Settings
could not find the number. Saving three created a second `<desktops>`
section and added a default namespace. [`RcXml._child`](../settings/owbox_settings/rcxml.py)
only matches the 3.4 namespace. Preserve the input namespace consistently
when searching and writing, or decline unsupported files before saving.
Test that one section survives and both readers see the same value.

### 15. A failed backlight command can report success

With a fake backlight and a `brightnessctl` that always exits 1, both
`get eDP-1` and `set eDP-1 25` returned 0. The last command in the
[parsing pipeline](../data/owbox-brightness) succeeded on empty input.
Check the device command separately, validate the percentage and show
write failures in [Settings](../settings/owbox_settings/brightness.py).
Test device failure independently of notification failure.

### 16. Closing Settings can lose the last edit

Changing keyboard repeat from 25 to 38 and closing the window 60 ms later
left 25 on disk. Closing after 600 ms saved 38. [Settings](../settings/owbox_settings/app.py)
delays saves by 400 ms. Flush pending writes on close, cancel their timers
and keep the window open on failure. Test by reopening the saved file.

### 17. Numeric locales break the monitor list and refresh rate

With `LC_ALL=de_DE.UTF-8`, scale 1.5 appeared as `"scale":1,5` in
`owbox --msg outputs`. [Settings](../settings/owbox_settings/page_windows.py)
treats a JSON parse failure as an empty monitor list. A mode ending in
`@59.940` produced 59000 mHz instead of 59940.

Use locale-independent number formatting in [ipc.c](../src/ipc.c) and
parsing in [config.c](../src/config.c). Run the same XML and JSON round
trip under both a decimal-point and a decimal-comma locale.

### 18. An empty save can stop automatic reload

With `--config-file`, leave rc.xml empty for a second, then restore it.
The configuration path stayed empty until a manual reconfigure.
[`watch_config`](../src/openbox.c) drops the watch when loading fails.
Keep the last usable settings and watch the intended path through an
unsuccessful reload. Test truncation, replacement and recovery.

### 19. Removing a monitor rule leaves scale and rotation behind

After deleting a rule specifying scale 1.5 and rotation 90°, both values
survived automatic reload. Explicitly setting 1 and normal restored them.
[`configure_output`](../src/output.c) skips omitted fields. Reconcile
removed settings with the [documented defaults](CONFIG.md) and test that
reloading the edited file gives the same result as starting with it.

## Low priority

### 20. Brightness keys report failure after a successful change

Two Settings checks failed when the private bus could not start a
notification service. Both simulated brightness changes succeeded.
All 61 checks passed with a successful stand-in for `notify-send`.
[`owbox-brightness`](../data/owbox-brightness) returns the notification's
status. Preserve the device operation's status and test notification
success, failure and absence independently.

## Performance and coverage

The clean Meson build completed with warnings. Pyflakes passed. The
normal and AddressSanitizer/UBSan smoke runs each passed 64 checks.
The sanitizer build used CI's `-fno-sanitize=shift-base` exception.
Both skipped fcitx5 and the xterm/xeyes case. Separate Xwayland tests
mapped and closed Xfce Application Finder and exercised Xlib state
requests. The Settings suite passed 59 of 61 checks with the unavailable
notification service and 61 of 61 with a successful stub.

Tests used a temporary export of the reviewed commit, a private home
and bus, and headless Pixman outputs. Additional clients and test
configurations were temporary. The following medians are milliseconds
on one 1280 × 720 output with static 600 × 400 xdg-shell windows.
The desktop popup was disabled. Each row used a persistent IPC connection.

| Windows | List windows | Switch to desktop 2 and back | Reload |
| ---: | ---: | ---: | ---: |
| 0 | 0.35 | 1.44 | 33.13 |
| 1 | 0.39 | 1.01 | 33.05 |
| 10 | 0.44 | 1.85 | 31.42 |
| 25 | 0.50 | 3.46 | 33.46 |

Each case had one warm-up, then 40 list requests, 15 switch pairs or
7 reloads. Each switch and reload included a subsequent desktop query.
These timings measure command completion. They exclude display scanout
and do not establish frame rate. An empty two-output session accumulated
no measurable process CPU time in one three-second sample.

Prioritize the measured menu stall. Profile reloads before optimizing
them. On hardware, measure input to presentation and missed frames
during resize, switching and screen sharing. Repeat with mixed refresh
rates and fractional scaling. Physical hotplug, NVIDIA presentation,
explicit sync, real suspend, input methods and portal streaming remain
unverified here.
