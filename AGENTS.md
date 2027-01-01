# Working on Owlbox

Owlbox is a Wayland compositor on wlroots built from Openbox's code (an
independent project, not Openbox). Read README.md for what it
is, docs/ARCHITECTURE.md for how it's built (read it before changing code),
docs/DECISIONS.md for why, and docs/ROADMAP.md for what's next.

## Ground rules

- **Be correct, not just working.** Find the cause and fix it where it
  is, in the general case, following the standard (Wayland's protocols,
  X's and Openbox's behavior), so that cases not yet seen work too. No
  hacks or special cases that hide a symptom. The only workarounds are
  for other projects' bugs that Owlbox can't fix (see below).
- **Openbox's behavior is the specification.** Before changing how
  something behaves, look at what Openbox does (`ref/openbox/openbox/`). Keep
  ported Openbox code recognizable, with the same names, structure and
  comments, so that it can be compared with Openbox's. Replace X calls,
  don't restructure around them.
- **For what X didn't have** (locking, layer surfaces, GPU resets, buffers,
  protocols), look at how sway and labwc do it: they are on wlroots too, and
  Openbox has no answer there.
- **Drop-in compatibility**: an Openbox rc.xml, menu.xml or theme must keep
  working. Owlbox's settings go in the `<owlbox>` section only.
- Match the surrounding code's style: Openbox's C style (4 spaces, glib
  types, `/* */` comments, the emacs mode line and GPL header on each
  file).
- Say that Owlbox is *based on* Openbox, never that it is Openbox (in
  descriptions, release notes, packages, the guide).
- A workaround for another project's bug goes in docs/WORKAROUNDS.md, with
  where it is, the real fix and where to report it. File reports only
  after the user has approved the text.
- The name is written Owlbox in text, and `owlbox` only where it is a
  command, path, package, setting or other identifier.

## Git

- Work on main. Commit finished, tested work without asking. Push, tag
  and release only when the user asks. The exception: when CI fails on
  pushed commits, push the tested fix without asking, if nothing else
  unpushed goes with it.
- The subject says what changed, as the user sees it ("Unsnap restores
  maximized windows"), with an area prefix for what isn't the compositor
  (`Settings:`, `Docs:`, `CI:`). Release commits are `owlbox X.Y.Z`.
- End commit messages with a `Co-Authored-By:` line naming the agent's
  model, like `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Handoff between sessions

`HANDOFF.md` at the top (local, excluded from git in `.git/info/exclude`)
says where the last session left off, whichever agent ran it. It holds
only transient work left to be done that doesn't belong in the tracked
docs, and is empty otherwise. Read it before starting. Before finishing
(a task done, or work left uncommitted), rewrite it with what is left:

- the git state: unpushed commits, and each uncommitted change with what
  it is, which request it came from and whether the user approved it;
- open threads: unfinished work, questions waiting for the user, things
  left untested.

Keep it the current state, not a log: drop what is done, and leave the
file empty when nothing is left. Durable context goes in the tracked
docs, not here. If the working tree has changes it doesn't explain, find
out whose they are (ask the user, or search your earlier sessions)
before committing or reverting them.

## Documentation

Development must not depend on any one session or agent: what a later
session needs goes in the repo, not in an agent's own memory or notes.
Update the documents when a feature or version is done, not mid-work.

Where things go:

| What | Where |
|---|---|
| what Owlbox is, installing, running | README.md |
| using it with companion programs (written as an ArchWiki article) | docs/GUIDE.md |
| `<owlbox>` settings, Owlbox's actions, the control socket | docs/CONFIG.md, the comments in data/rc.xml, docs/owlbox.1 |
| differences from Openbox | docs/COMPATIBILITY.md |
| standards followed, and how far | docs/STANDARDS.md |
| how the code works, a map of it | docs/ARCHITECTURE.md |
| why it is so, with the alternatives | docs/DECISIONS.md |
| what's next | docs/ROADMAP.md |
| what changed, for users | CHANGELOG.md, under `## Unreleased` until a release |
| other projects' bugs | docs/WORKAROUNDS.md |
| how to work on it (for agents and people) | AGENTS.md |
| where the last session stopped | HANDOFF.md |

The CHANGELOG is for users. Describe only what users will notice. Group
related fixes in one entry and update it as needed. Put the most important
changes first, regardless of commit order. Leave everything else to the
commit messages.
Give each entry one fact, in a line or two, and group them under `### New`,
`### Changed` and `### Fixed`, starting new features with their name in bold.

Keep each document short and current:
- Say each thing once, in the place above, and link to it elsewhere.
- Write the current state, not history: git and the CHANGELOG keep
  history. Remove what is done from ROADMAP.md, and fixed workarounds from
  WORKAROUNDS.md.
- When changing a document, remove what has become wrong or obsolete, and
  shorten what can be said in fewer words.
- Plain, short sentences, saying what happens, as the existing documents
  do.
- AGENTS.md is for what an agent can't find out from the code: rules,
  commands, pitfalls. Add a pitfall when one cost real time.
- Keep docs/GUIDE.md's recommendations in step with the defaults. To put
  it on the ArchWiki, convert it to wiki markup (`{{Pkg}}`, `{{AUR}}`,
  `{{ic}}`, `[[links]]`); the last wiki-markup draft and how to publish it
  are in `git show cf7e61f:dist/archwiki/`.
- What the Desktop Report checks is also in docs/GUIDE.md and
  `tools/optdepends.py`, which writes the AUR packages' optional
  dependencies. The smoke test checks that the three agree.

## Building

    meson setup build          # once
    ninja -C build

This builds `build/owlbox`, `build/owlbox-input` (the test input tool) and
`build/owlbox-theme-render`. compile_commands.json is symlinked at the top
for clangd. Dependencies are listed in README.md.

The reference sources in `ref/` are gitignored. To recreate them:

    git clone https://github.com/Mikachu/openbox.git ref/openbox   # owlbox is ported from ebfa727
    git clone -b 0.20.2 https://gitlab.freedesktop.org/wlroots/wlroots.git ref/wlroots
    git clone https://github.com/swaywm/sway.git ref/sway
    git clone https://github.com/labwc/labwc.git ref/labwc
    git clone -b v0.8.4 https://github.com/emersion/xdg-desktop-portal-wlr.git ref/xdg-desktop-portal-wlr

## Testing

Run the smoke test after changes, and `tests/settings_test.py` after
changing Owlbox Settings or the config parser:

    tests/smoke.py            # --keep keeps the log and screenshots
    tests/smoke.py report focus_stealing   # only these tests (a wrong name lists them)

CI also checks the Python code with `pyflakes`, and runs the smoke test
built with AddressSanitizer and UBSan, failing on any report. To run that
here:

    meson setup build-asan -Db_sanitize=address,undefined -Db_lundef=false \
        -Dc_args=-fno-sanitize=shift-base
    ninja -C build-asan && OWLBOX_BUILD=build-asan tests/smoke.py

`tools/ci-local.sh` runs all of CI's steps in a clean Arch container.

For manual testing on the headless backend (no hardware, nothing on the
screen):

    T=/some/scratch/dir
    tests/headless.sh $T [owlbox args]   # starts owlbox, writes $T/display, $T/xdisplay, $T/pid, $T/owlbox.log
    tests/run.sh $T foot &              # run a client in it
    tests/run.sh $T build/owlbox --msg windows        # the windows as JSON
    tests/run.sh $T build/owlbox-input move 500 108 down left drag 300 300 up left
    tests/run.sh $T build/owlbox-input key alt+Tab sleep 200 run "grim $T/shot.png"
    tests/stop.sh $T

- `owlbox-input` commands: `move X Y`, `down|up|click|dclick BUTTON`,
  `drag X Y`, `shake N`, `scroll up|down|left|right`, `keydown|keyup KEY`,
  `key alt+F4`, `type TEXT`, `sleep MS`, `run CMD`. Use `run` to take
  screenshots while keys are held: the virtual keyboard is released when
  the tool exits.
- Screenshots: `grim` through `tests/run.sh`. Use `tools/crop.py IN OUT X Y
  W H [SCALE]` to zoom in on decorations.
- Crashes: `OWLBOX=tests/gdb.sh tests/headless.sh $T` puts a backtrace in
  `$T/owlbox.log` (`grep -A15 "received signal"`).
- X applications: `GDK_BACKEND=x11 tests/run.sh $T xfce4-appfinder` or
  xterm/xeyes; run.sh sets DISPLAY.
- Nested: run `build/owlbox` with WAYLAND_DISPLAY set to the headless
  Owlbox's display, to test the Wayland backend.
- Screen sharing: `tools/screencast-test.py 1 5` runs a portal session
  (1 monitors, 2 windows) and counts the frames with build/owlbox-pwcount.
  It needs WirePlumber running (nothing links the streams without it).  To
  test a headless Owlbox, give it portals on a bus of their own, so the
  session's aren't touched:
  `XDG_CURRENT_DESKTOP=owlbox tests/run.sh $T dbus-daemon --session --fork
  --print-address=1 --print-pid=1 > $T/bus`, then run the test, a browser
  (`zen-browser --no-remote --profile $T/zen` with a page calling
  `getDisplayMedia()`) or `/usr/lib/xdg-desktop-portal-wlr -l DEBUG` with
  `DBUS_SESSION_BUS_ADDRESS=$(head -1 $T/bus)`. Afterwards kill the
  processes on that bus too (the portals it started), found by the bus
  address in `/proc/PID/environ`. Use `WLR_RENDERER=gles2` to test the
  GPU's formats. A window alone: `grim -T <identifier>` (the identifier is
  in `--msg windows`).
- Hardware: `OWLBOX=build/owlbox-test-render` with `OWLBOX_TEST_HARDWARE` set
  to a FIFO takes `lose-renderer` (a GPU reset) and `touch|drag|lift ID X Y`
  (a finger), see tests/fail-frame.c and `start_hardware()` in the smoke
  test.
- Logs: `--debug` (the test scripts use it) and `--debug-wlroots`. The
  user's session logs to `~/.cache/owlbox/owlbox.log`; headless.sh gives
  test runs their own cache, so they don't replace it.
- Tests use `--no-autostart`, so the user's real XDG autostart applications
  don't start in test sessions.
- The headless backend (pixman) isn't the user's hardware: their daily
  session is Owlbox on an NVIDIA GPU (proprietary driver, DRM backend),
  where capture formats differ (BGR888). Graphics and capture changes need
  a test there too, or the user's confirmation. Right-to-left problems
  showed up with a Hebrew locale.

Pitfalls seen before:
- Never `pkill -f`, `pgrep -f` or `ps | grep` + kill with a pattern that
  is anywhere in your own command line, including in a variable's value or
  a path: it matches the shell running it. Kill by the PID (`$!`,
  `$T/pid`), and list candidates before killing anything. Never let a PID
  be 0 or empty: `kill 0` signals your own process group.
- When testing inside the user's Owlbox session, OWLBOX_SOCK points at their
  Owlbox: tests/run.sh unsets it, other commands must too.  Only a DRM
  session updates the D-Bus/systemd environment, keep it that way.
- Unsetting WAYLAND_DISPLAY doesn't keep a program off the user's screen:
  Wayland clients then connect to `wayland-0`, the user's session. Run GUI
  programs in a headless Owlbox, or give them a display that doesn't exist.
- Give `owlbox-input` and `--msg` a `timeout`. If Owlbox hangs, they hang.
- Clients started with `tests/run.sh $T ... &` can outlive the headless
  Owlbox (a stray waybar stays on the user's session bus as a tray host).
  Keep their PIDs (`$!`) and kill them after `tests/stop.sh`.
- Protect `rm` of variable paths: `rm -f "${T:?}"/*.png`.
- A D-Bus activated application (`DBusActivatable=true`, like
  gnome-firmware) launched from a test session starts on the user's
  session bus, with their display. Give the test its own bus
  (`dbus-run-session`) when it launches applications.
- When running any test on a private bus (the smoke test too), also give
  the bus and its clients a private `XDG_RUNTIME_DIR`. Otherwise the
  test's document portal can take over `/run/user/UID/doc` and stop the
  user's portal. Use a fresh scratch directory for each test, e.g.

      runtime=$(mktemp -d) &&
          XDG_RUNTIME_DIR="$runtime" dbus-run-session -- tests/settings_test.py

- `gsettings set` in a test changes the user's own settings, even on a private
  bus, unless `HOME` and `XDG_CONFIG_HOME` are set before `dbus-run-session`:
  dconf's service saves them, with the bus's environment.
- Test input changes with a window that draws its own titlebar too (GTK
  4, `foot -o csd.preferred=client`, tests/gtk4-window.py): it hands its
  press to Owlbox to be moved or resized, or to show its window menu.
- Coordinates in tests depend on the theme and the window's place. Read
  them from `--msg windows` instead of guessing (the frame is at x,y, and
  the titlebar's middle is about y+10).

## Owlbox Settings

`settings/` is a Python and GTK 4 application (`settings/owlbox-settings`
runs it from the source tree).  `rcxml.py` edits rc.xml in place, keeping
comments and everything it doesn't know; `tests/settings_test.py` checks
that, and that Owlbox loads the result.  When trying the app, give Owlbox
and the app a scratch config (`XDG_CONFIG_HOME=$T/cfg`, with
`$T/cfg/owlbox/rc.xml`): the app saves changes to the system's file in the
user's `~/.config/owlbox`.

## Where things are

See docs/ARCHITECTURE.md for the map. Quick pointers:
- input routing, grabs, focus delivery: `src/seat.c`
- Openbox's event handling (bindings, menus, focus follows mouse):
  `src/event.c`
- the asynchronous configure: `client_configure`, `client_committed`,
  `client_apply_configure` in `src/client.c`
- backends: `src/xdg.c`, `src/xwayland.c`, `src/prompt.c`
  (`ObClientImpl` in `src/client.h`)
- emulated X windows for decorations and menus: `src/fwin.c`
- `<owlbox>` settings: `parse_owlbox()` and `owlbox_defaults()` in
  `src/config.c`
- new actions: `src/actions/`, registered in `src/actions/all.c`
- the scene graph's order: `server_init()` in `src/server.c`
- idle, locking and logind: `src/idle.c` (logind and
  org.freedesktop.ScreenSaver only on the DRM backend, so tests don't lock
  or keep awake the user's session; `OWLBOX_TEST_BUSES=1` uses them anyway,
  for a test with its own session and system buses, as `test_idle_dbus`
  in the smoke test does with a mock logind)
- the panels mode (Super tap): `src/panels.c`, the panels themselves in
  `src/layers.c` (`layers_is_panel`), tap bindings in `src/keyboard.c`

## Packaging

The Arch packages are on the AUR (see Releasing). To package unpushed
commits, run makepkg on a copy of `owlbox-git`'s PKGBUILD with
`source=("git+file:///path/to/owlbox")`. `meson install` installs
the defaults to `$sysconfdir/xdg/owlbox`, the session to
`$datadir/wayland-sessions`, and the themes to `$datadir/owlbox/themes`.

## Releasing

Owlbox is on GitHub (SoleSoul/owlbox, whose CI runs the smoke and settings
tests on Arch) and the AUR (`owlbox` from the release tarball, `owlbox-git`
from the latest commit).

When the user asks whether it's time for a release, check each of these and
report it before the verdict, however the question is worded ("not yet,
right?" and "it's time, right?" get the same answer). It's time when:

- `## Unreleased` in the CHANGELOG has something users would want;
- the user has confirmed in their session the last release's fixes, and
  the unreleased changes that tests can't cover (HANDOFF.md says what is
  still waiting);
- no known regression is open, and the tests pass.

A tested fix for a serious bug in the last release (a crash, lost data or
settings, a session that doesn't start) is reason enough by itself.

When the user asks for a new version, do the whole release:

1. Choose the version: X.Y+1.0 with new features, X.Y.Z+1 with only
   fixes.
2. Set the version in `meson.build` and the `.TH` line of docs/owlbox.1,
   and rename CHANGELOG.md's `## Unreleased` to `## X.Y.Z (date)`. Edit
   that section as a whole first: about ten short entries at most.
3. Commit `owlbox X.Y.Z`, push main and wait for its CI to pass (`gh run
   watch`). If it fails, fix it and push again.
4. Tag it (`git tag -a vX.Y.Z -m "owlbox X.Y.Z"`) and push the tag.
5. `tools/release-notes.py X.Y.Z | gh release create vX.Y.Z --title
   "Owlbox X.Y.Z" --notes-file -`. It prints the CHANGELOG section with its
   lines joined, as GitHub shows each line break.
6. Update the AUR `owlbox` package. Its clone and steps are on the user's
   machine in `~/ai/AUR` (see its AGENTS.md); pushing needs the user's SSH
   key unlocked. Run `tools/optdepends.py PKGBUILD` on both packages'
   PKGBUILDs. `owlbox-git` needs a push only when that changes its own.

A pushed tag never moves: late fixes go in the next version.
