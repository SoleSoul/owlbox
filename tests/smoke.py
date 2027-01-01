#!/usr/bin/env python3
"""A smoke test of owlbox on the headless backend.

    tests/smoke.py [--keep] [TEST...]
    OWLBOX_ARGS=--debug-focus tests/smoke.py --keep   (more owlbox options)
    OWLBOX_BUILD=build-asan tests/smoke.py            (another build directory)

Runs build/owlbox with data/rc.xml, opens windows with foot (and an X
application when one is installed), drives them with build/owlbox-input and
checks the results with "owlbox --msg windows".  --keep leaves the output
directory (log, screenshots) in place.  TEST runs only that test (by its
name, "focus_stealing" or "test_focus_stealing"), in the order given.
Exits non-zero on failure.
"""

import importlib.util
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BUILD = os.path.abspath(os.environ.get("OWLBOX_BUILD",
                                       os.path.join(ROOT, "build")))
OWLBOX = os.path.join(BUILD, "owlbox")
INPUT = os.path.join(BUILD, "owlbox-input")

# what Owlbox's log never has, the sanitizers' reports too
OWLBOX_ERRORS = re.compile("CRITICAL|Sanitizer|runtime error:")

failures = []


def run(out, *cmd, timeout=20, check=False, env=None):
    return subprocess.run([os.path.join(HERE, "run.sh"), out, *cmd],
                          capture_output=True, text=True, timeout=timeout,
                          check=check, env=env)


def windows(out):
    r = run(out, OWLBOX, "--msg", "windows", timeout=5)
    return [json.loads(line) for line in r.stdout.splitlines() if line]


def wait_windows(out, n, timeout=6.0):
    end = time.time() + timeout
    while time.time() < end:
        w = windows(out)
        if len(w) == n:
            return w
        time.sleep(0.2)
    return windows(out)


def inp(out, *args, env=None):
    run(out, INPUT, *[str(a) for a in args], env=env)


def check(name, cond, detail=""):
    print(("ok   " if cond else "FAIL ") + name +
          ("" if cond else "  " + str(detail)))
    if not cond:
        failures.append(name)


def title_point(w):
    # the middle of the titlebar, below the top border
    return w["x"] + w["width"] // 2, w["y"] + 10


def test_xdg(out):
    subprocess.Popen([os.path.join(HERE, "run.sh"), out, "foot"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    w = wait_windows(out, 1)
    check("foot maps", len(w) == 1, w)
    if not w:
        return
    w0 = w[0]
    check("new window is focused", w0["focused"], w0)

    x, y = title_point(w0)
    inp(out, "move", x, y, "dclick", "left", "sleep", 400)
    w = windows(out)[0]
    check("double click maximizes", w["maximized"], w)
    x, y = title_point(w)
    inp(out, "move", x, y, "dclick", "left", "sleep", 400)
    w = windows(out)[0]
    check("double click restores", not w["maximized"] and
          (w["x"], w["y"]) == (w0["x"], w0["y"]), w)

    inp(out, "key", "super+Left", "sleep", 400)
    w = windows(out)[0]
    check("W-Left snaps to the left half", w["x"] == 0 and w["y"] == 0, w)
    inp(out, "key", "super+Down", "sleep", 400)
    w = windows(out)[0]
    check("W-Down unsnaps", (w["x"], w["y"]) == (w0["x"], w0["y"]), w)

    x, y = w0["x"] + w0["width"] // 2, w0["y"] + w0["height"] // 2
    inp(out, "keydown", "Alt_L", "move", x, y, "down", "left",
        "drag", x - 100, y + 50, "up", "left", "keyup", "Alt_L", "sleep", 300)
    w = windows(out)[0]
    check("Alt-drag moves", (w["x"], w["y"]) ==
          (w0["x"] - 100, w0["y"] + 50), w)

    # The move took the release, and scrolling sends instant clicks.
    # Neither should leave a mouse button held down on the frame.
    # The default layout puts Close at the right end of the title bar.
    half = w["frame"][1] // 2
    close = (w["x"] + w["frame"][0] + w["width"] - half, w["y"] + half)
    normal = pixel(out, *close)
    inp(out, "move", *close, "sleep", 150)
    hover = pixel(out, *close)
    check("Close highlights after a drag", hover != normal)
    inp(out, "move", *title_point(w), "sleep", 150)
    check("leaving Close clears the highlight", pixel(out, *close) == normal)
    inp(out, "move", x - 100, y + 50, "scroll", "down", "move", *close,
        "sleep", 150)
    check("Close highlights after scrolling", pixel(out, *close) == hover)

    test_shade_decorate(out)

    inp(out, "key", "alt+F4")
    w = wait_windows(out, 0)
    check("A-F4 closes", len(w) == 0, w)


def pixel(out, x, y):
    """The color at x,y in a new screenshot, as (r, g, b)"""
    import cairo
    path = os.path.join(out, "pixel.png")
    run(out, "grim", path, timeout=10)
    img = cairo.ImageSurface.create_from_png(path)
    data, stride = img.get_data(), img.get_stride()
    b, g, r = data[y * stride + x * 4: y * stride + x * 4 + 3]
    return (r, g, b)


def action(out, xml):
    run(out, OWLBOX, "--msg", "action " + xml, timeout=5)
    time.sleep(0.5)


def test_shade_decorate(out):
    w = windows(out)[0]
    desktop = (0x30, 0x30, 0x30)
    inside = (w["x"] + w["width"] // 2, w["y"] + w["height"] // 2)
    title = title_point(w)
    title_color = pixel(out, *title)

    action(out, '<action name="ToggleShade"/>')
    check("shading hides the window's contents",
          windows(out)[0]["shaded"] and pixel(out, *inside) == desktop,
          pixel(out, *inside))
    action(out, '<action name="ToggleShade"/>')
    check("unshading shows them again", pixel(out, *inside) != desktop)

    action(out, '<action name="ToggleDecorations"/>')
    check("undecorating removes the titlebar",
          pixel(out, *title) != title_color, pixel(out, *title))
    action(out, '<action name="ToggleDecorations"/>')
    check("redecorating brings it back", pixel(out, *title) == title_color,
          pixel(out, *title))


def test_window_capture(out):
    """Capturing a window (for sharing it) gets the window, not what
    covers it, at once even when it doesn't change"""
    procs = [subprocess.Popen([os.path.join(HERE, "run.sh"), out, "foot",
                               "-o", "colors-dark.background=ff0000",
                               "-T", "red", "sleep", "1000"],
                              stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL)]
    if not wait_windows(out, 1):
        check("foot maps", False)
        procs[0].terminate()
        return
    procs.append(subprocess.Popen([os.path.join(HERE, "run.sh"), out, "foot",
                                   "-T", "cover", "sleep", "1000"],
                                  stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL))
    wait_windows(out, 2)
    action(out, '<action name="Maximize"/>')
    time.sleep(0.5)
    red = [w for w in windows(out) if w["title"] == "red"][0]
    path = os.path.join(out, "window.png")
    try:
        r = run(out, "grim", "-T", red["identifier"], path, timeout=5)
        ok = r.returncode == 0
    except subprocess.TimeoutExpired:
        ok = False
    check("a window that doesn't change is captured", ok)
    if ok:
        import cairo
        img = cairo.ImageSurface.create_from_png(path)
        x, y = img.get_width() // 2, img.get_height() // 2
        d, st = img.get_data(), img.get_stride()
        b, g, r_ = d[y * st + x * 4:y * st + x * 4 + 3]
        check("a covered window is captured, not what covers it",
              (r_, g, b) == (255, 0, 0) and
              img.get_width() == red["width"], ((r_, g, b), img.get_width()))
    for p in procs:
        p.terminate()
    wait_windows(out, 0)


def test_pipe_menu(out):
    # The generator needs a Wayland round trip to finish.
    menu = os.path.join(out, "pipe.xml")
    generator = os.path.join(out, "pipe.sh")
    selected = os.path.join(out, "selected")
    with open(generator, "w") as f:
        f.write('timeout 3 grim "%s/pipe.png" || exit 1\n' % out)
        f.write("echo '<openbox_pipe_menu><item label=\"Select\">"
                "<action name=\"Execute\"><command>touch %s</command>"
                "</action></item></openbox_pipe_menu>'\n" % selected)
    with open(menu, "w") as f:
        f.write('<openbox_menu><menu id="pipe" label="Pipe" '
                'execute="sh %s"/></openbox_menu>' % generator)
    rc = os.path.join(out, "rc.xml")
    orig = open(rc).read()
    with open(rc, "w") as f:
        f.write(orig.replace("</file>", "</file><file>%s</file>" % menu, 1))
    time.sleep(0.7)
    action(out, '<action name="ShowMenu"><menu>pipe</menu></action>')
    inp(out, "key", "Down", "key", "Return")
    time.sleep(0.3)
    check("pipe menus can run Wayland clients", os.path.exists(selected))
    inp(out, "key", "Escape")

    # XML, including its encoding declaration, belongs to the XML parser.
    # UTF-16 also checks that a zero byte doesn't truncate the document.
    payload = os.path.join(out, "pipe-output.xml")
    with open(generator, "w") as f:
        f.write('cat "%s"\n' % payload)
    for encoding in ("ISO-8859-1", "UTF-16"):
        selected = os.path.join(out, "selected-" + encoding)
        xml = ('<?xml version="1.0" encoding="%s"?>'
               '<openbox_pipe_menu><item label="Café">'
               '<action name="Execute"><command>touch %s</command>'
               '</action></item></openbox_pipe_menu>' % (encoding, selected))
        with open(payload, "wb") as f:
            f.write(xml.encode(encoding))
        action(out, '<action name="ShowMenu"><menu>pipe</menu></action>')
        inp(out, "key", "Down", "key", "Return")
        time.sleep(.3)
        check("pipe menu honors " + encoding, os.path.exists(selected))
        inp(out, "key", "Escape")
    with open(rc, "w") as f:
        f.write(orig)
    time.sleep(0.7)


def test_output_defaults(out):
    rc = os.path.join(out, "rc.xml")
    orig = open(rc).read()
    before = outputs(out)[0]
    rule = ('<output name="%s"><mode>1200x720@59.940</mode>'
            '<scale>1.5</scale><transform>90</transform></output>')
    with open(rc, "w") as f:
        f.write(orig.replace("<outputs>", "<outputs>" + rule % before["name"]))
    time.sleep(0.7)
    o = outputs(out)[0]
    check("fractional output scale and refresh",
          o["scale"] == 1.5 and o["transform"] == "90" and
          o["refresh"] == 59940 and o["width"] == 1200, o)
    with open(rc, "w") as f:
        f.write(orig)
    time.sleep(0.7)
    o = outputs(out)[0]
    check("removing an output rule restores the defaults",
          all(o[k] == before[k] for k in
              ("width", "height", "refresh", "scale", "transform")), o)


def test_reload_recovery(out):
    rc = os.path.join(out, "rc.xml")
    orig = open(rc).read()
    with open(rc, "w") as f:
        f.write(orig.replace("<number>4</number>", "<number>6</number>"))
    time.sleep(0.6)
    for text in ("", "<openbox_config>\n<desktops><number>2</number>"):
        with open(rc, "w") as f:
            f.write(text)
        time.sleep(0.6)
        d = json.loads(run(out, OWLBOX, "--msg", "desktops").stdout)
        check("incomplete saves keep the loaded configuration",
              len(d["names"]) == 6 and
              run(out, OWLBOX, "--msg", "config-file").stdout.strip() == rc, d)
    def syntax_dialog():
        return [w["title"] for w in windows(out)] == ["Owlbox Syntax Error"]

    log = open(os.path.join(out, "cache", "owlbox", "owlbox.log"),
               errors="replace").read()
    check("a bad reload reports its file and line and shows one dialog",
          syntax_dialog() and rc + '" line 2' in log)
    inp(out, "key", "Escape")
    check("the syntax dialog can be dismissed", not wait_windows(out, 0))
    run(out, OWLBOX, "--reconfigure", timeout=5)
    time.sleep(.3)
    check("manual reload also reports syntax errors", syntax_dialog())
    with open(rc + ".new", "w") as f:
        f.write(orig)
    os.replace(rc + ".new", rc)
    time.sleep(0.6)
    d = json.loads(run(out, OWLBOX, "--msg", "desktops").stdout)
    check("automatic reload resumes and clears the error after replacement",
          len(d["names"]) == 4 and not windows(out), d)


def test_desktop_names(out):
    rc = os.path.join(out, "rc.xml")
    orig = open(rc).read()
    default = json.loads(run(out, OWLBOX, "--msg", "desktops").stdout)["names"]
    for name in ("Mail", "Chat", ""):
        with open(rc, "w") as f:
            f.write(orig.replace("<names>", "<names><name>%s</name>" % name)
                    if name else orig)
        time.sleep(0.6)
        names = json.loads(run(out, OWLBOX, "--msg", "desktops").stdout)["names"]
        check("reload desktop name " + (name or "defaults"),
              names[0] == (name or default[0]), names)


def test_remove_desktop(out):
    action(out, '<action name="GoToDesktop"><to>4</to></action>')
    action(out, '<action name="RemoveDesktopLast"/>')
    d = json.loads(run(out, OWLBOX, "--msg", "desktops").stdout)
    check("removing the active last desktop selects its predecessor",
          d["current"] == 2 and len(d["names"]) == 3, d)
    action(out, '<action name="AddDesktopLast"/>')
    action(out, '<action name="GoToDesktop"><to>1</to></action>')


def test_scale(out):
    """<owlbox><scale> makes the frame larger and keeps the window's size"""
    rc = os.path.join(out, "rc.xml")
    orig = open(rc).read()
    subprocess.Popen([os.path.join(HERE, "run.sh"), out, "foot"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    w = wait_windows(out, 1)
    if not w:
        check("foot maps", False)
        return
    w1 = w[0]
    with open(rc, "w") as f:
        f.write(orig.replace("<scale>1</scale>", "<scale>2</scale>"))
    time.sleep(1.5)  # reloaded on change
    w2 = windows(out)[0]
    # the borders exactly, the title bar about twice (fonts are hinted)
    check("scale 2 doubles the frame",
          w2["frame"][0] == 2 * w1["frame"][0] and
          w2["frame"][3] == 2 * w1["frame"][3] and
          1.7 <= w2["frame"][1] / w1["frame"][1] <= 2.1,
          (w1["frame"], w2["frame"]))
    check("scale 2 keeps the window's size",
          (w2["width"], w2["height"]) == (w1["width"], w1["height"]), w2)
    with open(rc, "w") as f:
        f.write(orig)
    time.sleep(1.5)
    check("scale 1 restores the title bar",
          windows(out)[0]["frame"] == w1["frame"], windows(out)[0]["frame"])
    inp(out, "key", "alt+F4")
    wait_windows(out, 0)


def outputs(out):
    r = run(out, OWLBOX, "--msg", "outputs", timeout=5)
    return [json.loads(l) for l in r.stdout.splitlines() if l.startswith("{")]


def test_lock(out):
    """The locker can rely on every active output having presented."""
    r = run(out, os.path.join(BUILD, "owlbox-test-lock"), timeout=5)
    log = open(os.path.join(out, "owlbox.log")).read()
    done = log.find("Lock presented on all outputs")
    check("lock waits for every output", r.returncode == 0 and done >= 0 and
          all("Lock frame presented on " + o["name"] in log[:done]
              for o in outputs(out) if o["enabled"]))


def test_ipc_stuck(out):
    """A client of the control socket that doesn't read its replies waits
    alone"""
    s = socket.socket(socket.AF_UNIX)
    display = open(os.path.join(out, "display")).read().strip()
    s.connect(os.path.join(os.environ["XDG_RUNTIME_DIR"],
                           "owlbox-%s.sock" % display))
    # more replies than a socket holds
    sent = 2000
    s.sendall(b"outputs\n" * sent)
    time.sleep(0.5)
    try:
        r = run(out, OWLBOX, "--msg", "desktops", timeout=5).stdout
    except subprocess.TimeoutExpired:
        r = "no answer"
    check("a stuck client of the control socket doesn't stop owlbox",
          "names" in r, r)
    # it gets all its replies when it reads them
    s.settimeout(5)
    data = b""
    try:
        while data.count(b"\n\n") < sent:
            more = s.recv(1 << 20)
            if not more:
                break
            data += more
    except TimeoutError:
        pass
    replies = data.count(b"\n\n")
    check("and gets its replies when it reads them", replies == sent, replies)
    s.close()


def test_open_files(out):
    """Owlbox may open as many files as the system lets it, what it launches
    has the usual limit"""
    o = os.path.join(out, "open-files")
    os.mkdir(o)
    subprocess.run(["sh", "-c", 'ulimit -Sn 1000 && exec "$@"', "sh",
                    os.path.join(HERE, "headless.sh"), o],
                   env=dict(os.environ, OWLBOX=OWLBOX), check=True)
    try:
        path = os.path.join(o, "limit")
        action(o, '<action name="Execute"><command>sh -c "ulimit -Sn &gt; '
               '%s"</command></action>' % path)
        time.sleep(0.5)
        pid = open(os.path.join(o, "pid")).read().strip()
        own = [l.split()[3:5] for l in open("/proc/%s/limits" % pid)
               if l.startswith("Max open files")][0]
        check("owlbox has the most open files", own[0] == own[1], own)
        check("what it launches has the usual limit",
              lines(path) == ["1000"], lines(path))
    finally:
        subprocess.run([os.path.join(HERE, "stop.sh"), o])


def test_busy_client(out):
    """An application that is busy while the pointer moves over it gets the
    events later, and isn't disconnected"""
    p = subprocess.Popen([os.path.join(HERE, "run.sh"), out, "foot"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    w = wait_windows(out, 1)
    if not w:
        check("foot maps", False)
        return
    x, y = w[0]["x"] + 100, w[0]["y"] + 100
    os.kill(p.pid, signal.SIGSTOP)
    inp(out, "move", x, y, "shake", 6000)
    os.kill(p.pid, signal.SIGCONT)
    time.sleep(1)
    check("a busy application survives the pointer moving over it",
          p.poll() is None and len(windows(out)) == 1, p.poll())
    p.terminate()
    p.wait(timeout=5)
    wait_windows(out, 0)


def lines(path):
    with open(path) as f:
        return f.read().split("\n")[:-1]


def wait_line(path, line, timeout=6.0):
    end = time.time() + timeout
    while time.time() < end:
        if line in lines(path):
            return True
        time.sleep(0.1)
    return False


def test_lock_keyboard(out):
    """While the screen is locked, the locker has the keyboard, whatever else
    is going on"""
    o = os.path.join(out, "lock")
    os.mkdir(o)
    rc = os.path.join(o, "rc.xml")
    shutil.copy(os.path.join(out, "rc.xml"), rc)
    subprocess.run([os.path.join(HERE, "headless.sh"), o, "--config-file", rc],
                   env=dict(os.environ, OUTPUTS="2", OWLBOX=OWLBOX), check=True)
    procs = []

    def start(name, *args):
        path = os.path.join(o, name)
        with open(path, "w") as f:
            procs.append(subprocess.Popen(
                [os.path.join(HERE, "run.sh"), o, *args], stdout=f,
                stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        return path

    def lock(name):
        path = start(name, os.path.join(BUILD, "owlbox-test-lock"), "locker")
        time.sleep(1.5)
        return path

    try:
        check_lock_menu(o, start, lock)
        check_lock_launcher(o, start, lock)
        check_lock_unplug(o, rc, lock)
        check_lock_held(o, start)
    finally:
        subprocess.run([os.path.join(HERE, "stop.sh"), o])
        for p in procs:
            if p.poll() is None:
                p.terminate()
            p.wait(timeout=5)
        if OWLBOX_ERRORS.search(open(os.path.join(o, "owlbox.log"),
                                     errors="replace").read()):
            check("no errors in the log of the locked owlbox", False, o)


def check_lock_menu(o, start, lock):
    """An application's menu is open when the screen locks"""
    app = start("app", sys.executable, os.path.join(HERE, "gtk4-window.py"),
                "app")
    w = wait_windows(o, 1)
    if not w:
        check("a GTK 4 window maps", False)
        return
    time.sleep(0.5)
    inp(o, "extent", 2560, 720, "move", w[0]["x"] + 200, w[0]["y"] + 150,
        "click", "right")
    check("a right click opens the window's menu", wait_line(app, "menu"))
    locker = lock("locker-menu")
    inp(o, "key", "a", "key", "Escape", "sleep", 500)
    check("the locker gets the keys when a menu was open",
          "key 30" in lines(locker) and "key a" not in lines(app),
          (lines(locker), lines(app)))
    inp(o, "key", "b", "sleep", 300)
    check("and the window gets them after unlocking", "key b" in lines(app),
          lines(app))


def check_lock_launcher(o, start, lock):
    """Something that takes the keyboard starts while the screen is locked"""
    if not shutil.which("slurp"):
        print("skip a launcher under the lock: no slurp")
        return
    locker = lock("locker-launcher")
    start("launcher", "sh", "-c", "slurp; echo closed")
    time.sleep(1)
    launcher = os.path.join(o, "launcher")
    inp(o, "key", "a", "key", "Escape", "sleep", 500)
    check("the locker keeps the keyboard when a launcher starts",
          "key 30" in lines(locker) and not lines(launcher),
          (lines(locker), lines(launcher)))
    inp(o, "key", "Escape", "sleep", 500)
    check("and the launcher gets it after unlocking",
          lines(launcher) == ["closed"], lines(launcher))
    w = windows(o)
    check("then the window has the focus again", w and w[0]["focused"], w)


def check_lock_unplug(o, rc, lock):
    """The monitor whose lock surface has the keyboard goes away"""
    locker = lock("locker-unplug")
    entered = [l.split()[1] for l in lines(locker) if l.startswith("enter")]
    if not entered:
        check("the locker has the keyboard", False, lines(locker))
        return
    orig = open(rc).read()
    with open(rc, "w") as f:
        f.write(orig.replace("<outputs>", '<outputs><output name="%s">'
                             '<enabled>no</enabled></output>' % entered[-1]))
    time.sleep(1.5)
    off = [x["name"] for x in outputs(o) if not x["enabled"]]
    inp(o, "key", "a", "sleep", 300)
    check("another monitor's lock surface gets the keyboard when its monitor "
          "goes away", off == entered[-1:] and "key 30" in lines(locker),
          (off, lines(locker)))
    with open(rc, "w") as f:
        f.write(orig)
    time.sleep(1.5)
    inp(o, "key", "b", "key", "Escape", "sleep", 500)
    check("and the locker has it when the monitor is back",
          "key 48" in lines(locker), lines(locker))


def check_lock_held(o, start):
    """What is held or open when the lock starts is over after it"""
    locker = "%s locker > /dev/null & sleep 1" % os.path.join(
        BUILD, "owlbox-test-lock")
    app = os.path.join(o, "app")

    # a key that a binding used, released under the lock (Super+D twice:
    # showing the desktop and back)
    inp(o, "key", "super+d", "sleep", 300, "keydown", "Super_L", "keydown",
        "d", "run", locker, "keyup", "d", "keyup", "Super_L", "key",
        "Escape", "sleep", 500)
    n = lines(app).count("key d")
    inp(o, "key", "d", "sleep", 1500)
    check("a key released under the lock doesn't repeat when typed after it",
          lines(app).count("key d") == n + 1, lines(app).count("key d") - n)

    # a drag of the window, the button released under the lock
    def foot():
        return [w for w in windows(o) if w["app_id"] == "foot"][0]

    start("foot", "foot")
    if len(wait_windows(o, 2)) != 2:
        check("foot maps", False)
        return
    w = foot()
    x, y = title_point(w)
    inp(o, "extent", 2560, 720, "move", x, y, "down", "left",
        "drag", x + 40, y + 40, "run", locker, "up", "left", "key", "Escape",
        "sleep", 500, "move", x + 200, y + 90, "sleep", 300)
    now = foot()
    check("a window being dragged stays where it was",
          (now["x"], now["y"]) == (w["x"], w["y"]), (w, now))
    # pressed, and released under the lock before it was dragged
    inp(o, "extent", 2560, 720, "move", x, y, "down", "left",
        "run", locker, "up", "left", "key", "Escape",
        "sleep", 500, "move", x + 200, y + 90, "sleep", 300)
    now = foot()
    check("and isn't dragged after a press released under the lock",
          (now["x"], now["y"]) == (w["x"], w["y"]), (w, now))

    # owlbox's menu
    before = pixel(o, 20, 700)
    inp(o, "extent", 2560, 720, "move", 5, 600, "click", "right", "sleep",
        300)
    opened = [pixel(o, 20, y) for y in range(560, 700, 20)]
    inp(o, "run", locker, "key", "Escape", "sleep", 500)
    after = [pixel(o, 20, y) for y in range(560, 700, 20)]
    check("owlbox's menu is closed by the lock",
          opened != after and set(after) == {before}, (opened, after))


def check_animation(o, flag, log):
    """A window drawing on frame callbacks goes on after failed frames"""
    dots = os.path.join(o, "dots")
    with open(dots, "w") as f:
        p = subprocess.Popen([os.path.join(HERE, "run.sh"), o,
                              os.path.join(BUILD, "owlbox-test-animate")],
                             stdout=f)
    try:
        time.sleep(1)
        before = os.path.getsize(dots)
        open(flag, "w").close()
        time.sleep(.2)
        os.unlink(flag)
        rejected = "Rejected test frame" in open(log).read()
        time.sleep(.3)
        recovered = os.path.getsize(dots)
        time.sleep(1)
        after = os.path.getsize(dots)
        check("windows keep drawing after failed frames",
              before > 10 and rejected and after > recovered + 10,
              (before, rejected, recovered, after))
    finally:
        p.terminate()
        p.wait(timeout=5)


def test_failed_frames(out):
    """A rejected frame is tried again, and leaves the event loop
    responsive, also when a lock waits for it."""
    o = os.path.join(out, "failed-frames")
    os.mkdir(o)
    flag = os.path.join(o, "fail")
    log = os.path.join(o, "owlbox.log")
    env = dict(os.environ, OWLBOX=os.path.join(BUILD, "owlbox-test-render"),
               OWLBOX_TEST_FAIL_FRAME=flag, OUTPUTS="1")
    subprocess.run([os.path.join(HERE, "headless.sh"), o, "--config-file",
                    os.path.join(out, "rc.xml")], env=env, check=True)
    try:
        check_animation(o, flag, log)
        earlier = open(log).read().count("Rejected test frame")
        open(flag, "w").close()
        with subprocess.Popen([os.path.join(HERE, "run.sh"), o,
                               os.path.join(BUILD, "owlbox-test-lock")]) as p:
            try:
                deadline = time.monotonic() + 3
                while (open(log).read().count("Rejected test frame") ==
                       earlier and time.monotonic() < deadline):
                    time.sleep(.02)
                time.sleep(.25)
                reply = run(o, OWLBOX, "--msg", "outputs", timeout=2)
                count = (open(log).read().count("Rejected test frame") -
                         earlier)
                check("lock retries are paced and IPC stays responsive",
                      1 < count < 20 and p.poll() is None and
                      "HEADLESS-1" in reply.stdout, count)
            finally:
                os.unlink(flag)
                try:
                    status = p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    p.terminate()
                    status = p.wait(timeout=2)
                check("lock completes after rendering recovers",
                      status == 0 and
                      "Lock frame presented" in open(log).read())
    finally:
        subprocess.run([os.path.join(HERE, "stop.sh"), o])
        text = open(log, errors="replace").read()
        check("no failed frame sanitizer reports",
              "ERROR: " not in text and "runtime error:" not in text)


def start_hardware(out, name):
    """An owlbox with simulated hardware (tests/fail-frame.c), as its
    directory and the FIFO that commands it"""
    o = os.path.join(out, name)
    os.mkdir(o)
    fifo = os.path.join(o, "hardware")
    os.mkfifo(fifo)
    subprocess.run([os.path.join(HERE, "headless.sh"), o, "--config-file",
                    os.path.join(out, "rc.xml")], check=True,
                   env=dict(os.environ, OUTPUTS="1", OWLBOX=os.path.join(
                       BUILD, "owlbox-test-render"),
                            OWLBOX_TEST_HARDWARE=fifo))
    return o, fifo


def stop_hardware(o):
    subprocess.run([os.path.join(HERE, "stop.sh"), o])
    text = open(os.path.join(o, "owlbox.log"), errors="replace").read()
    check("no errors in the log of %s" % os.path.basename(o),
          not OWLBOX_ERRORS.search(text), o)


def test_nested_exit(out):
    """An owlbox in a window of another exits cleanly when that one ends"""
    o, inner = os.path.join(out, "outer"), os.path.join(out, "inner")
    os.mkdir(o)
    os.mkdir(inner)
    rc = os.path.join(out, "rc.xml")
    subprocess.run([os.path.join(HERE, "headless.sh"), o, "--config-file",
                    rc], check=True)
    env = dict(os.environ, WLR_RENDERER="pixman", XDG_CACHE_HOME=inner,
               WAYLAND_DISPLAY=open(os.path.join(o, "display")).read().strip(),
               # the source tree's themes, as in headless.sh
               XDG_DATA_DIRS=os.path.join(os.path.dirname(HERE), "data") +
               ":" + (os.environ.get("XDG_DATA_DIRS") or
                      "/usr/local/share:/usr/share"))
    for name in ("OWLBOX_SOCK", "DISPLAY", "WLR_BACKENDS"):
        env.pop(name, None)
    log = os.path.join(inner, "owlbox.log")
    with open(log, "w") as f:
        p = subprocess.Popen([os.path.join(BUILD, "owlbox"), "--debug",
                              "--no-autostart", "--config-file", rc],
                             env=env, stdout=f, stderr=f)
    try:
        mapped = wait_windows(o, 1)
        time.sleep(0.5)
    finally:
        subprocess.run([os.path.join(HERE, "stop.sh"), o])
    try:
        code = p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
        code = "still running"
    text = open(log, errors="replace").read()
    check("a nested owlbox exits cleanly when its display goes away",
          mapped and code == 1 and "is gone, exiting" in text and
          "CRITICAL" not in text and "Sanitizer" not in text,
          (code, text[-600:]))


def test_gpu_reset(out):
    """The screen, and the windows that are shared, are drawn again after
    the GPU was reset"""
    o, fifo = start_hardware(out, "gpu-reset")
    p = subprocess.Popen([os.path.join(HERE, "run.sh"), o, "foot", "-o",
                          "colors-dark.background=ff0000", "sleep", "1000"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def capture():
        try:
            return run(o, "grim", "-T", w[0]["identifier"],
                       os.path.join(o, "window.png"), timeout=5).returncode
        except subprocess.TimeoutExpired:
            return "timeout"

    try:
        w = wait_windows(o, 1)
        if not w:
            check("foot maps", False)
            return
        title = title_point(w[0])
        time.sleep(0.5)
        shot = [pixel(o, *title), capture()]
        for i in range(2):
            with open(fifo, "w") as f:
                f.write("lose-renderer\n")
            time.sleep(0.5)
        log = open(os.path.join(o, "owlbox.log")).read()
        check("a lost renderer is replaced",
              log.count("Made a new renderer") == 2)
        # the window draws again when it changes
        action(o, '<action name="Maximize"/>')
        action(o, '<action name="Unmaximize"/>')
        time.sleep(0.5)
        inside = pixel(o, w[0]["x"] + 100, w[0]["y"] + 100)
        after = [pixel(o, *title), capture()]
        check("and the frames, windows and window captures are drawn",
              shot == after and inside == (255, 0, 0), (shot, after, inside))
    finally:
        p.terminate()
        p.wait(timeout=5)
        stop_hardware(o)


def test_touchpad(out):
    """A touchpad taps and scrolls naturally unless rc.xml says otherwise,
    and every <device> that matches applies"""
    o, fifo = start_hardware(out, "touchpad")
    rc = os.path.join(out, "rc.xml")
    orig = open(rc).read()

    def settings():
        """the last of each that Owlbox set"""
        return dict(re.findall(r"Test touchpad: (.*) (\d)$", open(
            os.path.join(o, "owlbox.log"), errors="replace").read(), re.M))

    def reload(devices):
        with open(rc, "w") as f:
            f.write(orig.replace("<libinput>", "<libinput>" + devices, 1))
        run(o, OWLBOX, "--reconfigure", timeout=5)
        time.sleep(1)
        return settings()

    try:
        with open(fifo, "w") as f:
            f.write("touchpad\n")
        time.sleep(0.5)
        got = settings()
        check("a touchpad taps and scrolls naturally by default",
              got == {"tap": "1", "natural scroll": "1"}, got)
        got = reload('<device match="touchpad"><naturalScroll>no'
                     '</naturalScroll></device>')
        check("rc.xml turns natural scrolling off",
              got == {"tap": "1", "natural scroll": "0"}, got)
        got = reload('<device match="pointer"><naturalScroll>no'
                     '</naturalScroll></device>')
        check("the mouse's setting isn't the touchpad's",
              got == {"tap": "1", "natural scroll": "1"}, got)
        got = reload('<device match="*"><naturalScroll>no</naturalScroll>'
                     '<tap>yes</tap></device>'
                     '<device match="touchpad"><tap>no</tap></device>')
        check("every device that matches applies, the later ones override",
              got == {"tap": "0", "natural scroll": "0"}, got)
    finally:
        with open(rc, "w") as f:
            f.write(orig)
        stop_hardware(o)
        time.sleep(1)


def test_touch(out):
    """Touching a window focuses and raises it, as a click does, and the
    application gets the touch"""
    o, fifo = start_hardware(out, "touch")
    procs = []

    def touch(*commands):
        for c in commands:
            with open(fifo, "w") as f:
                f.write(c + "\n")
            time.sleep(0.1)
        time.sleep(0.2)

    def start(name, *args):
        with open(os.path.join(o, name), "w") as f:
            procs.append(subprocess.Popen(
                ["env", "WAYLAND_DEBUG=1", os.path.join(HERE, "run.sh"), o,
                 *args], stdout=f, stderr=f))
        wait_windows(o, len(procs))

    def got(name, event):
        return len(re.findall(r"wl_touch[#@]\d+\.%s\(" % event,
                              open(os.path.join(o, name)).read()))

    def win(title):
        return [w for w in windows(o) if w["title"] == title][0]

    try:
        # the screen is there before the applications ask for a touchscreen
        touch("touch 0 1270 600", "lift 0")
        start("one", "foot", "-T", "one", "sleep", "1000")
        start("two", "foot", "-T", "two", "sleep", "1000")
        if len(windows(o)) != 2:
            check("foot maps", False)
            return
        a, b = win("one"), win("two")
        # one under two, beside it by its titlebar's height and 100 pixels
        x, y = title_point(b)
        touch("touch 0 %d %d" % (x, y), "drag 0 %d %d" % (x + 50, y + 50),
              "drag 0 %d %d" % (x + 100, y + 60), "lift 0")
        moved = win("two")
        check("a finger drags a window by its titlebar",
              (moved["x"] - b["x"], moved["y"] - b["y"]) == (100, 60),
              (b, moved))
        a, b = win("one"), win("two")
        px = max(a["x"], b["x"]) + 60
        py = max(a["y"], b["y"]) + 60
        only_a = (a["x"] + 20, a["y"] + a["height"] // 2) \
            if a["x"] < b["x"] else \
            (a["x"] + a["width"] - 20, a["y"] + a["height"] // 2)
        n, m = got("one", "down"), got("two", "down")
        touch("touch 0 %d %d" % only_a)
        check("touching a window focuses it", win("one")["focused"])
        check("and the application gets the touch",
              got("one", "down") == n + 1, got("one", "down") - n)
        touch("touch 1 %d %d" % (only_a[0], only_a[1] + 30), "lift 1",
              "drag 0 %d %d" % (only_a[0], only_a[1] + 10), "lift 0")
        check("and the second finger, moving and lifting",
              got("one", "down") == n + 2 and got("one", "up") == n + 2 and
              got("one", "motion") > 0,
              [got("one", e) for e in ("down", "up", "motion")])
        touch("touch 0 %d %d" % (px, py), "lift 0")
        check("and raises it", got("one", "down") == n + 3 and
              got("two", "down") == m, (got("one", "down") - n,
                                         got("two", "down") - m))

        # an application's own titlebar
        start("gtk", sys.executable, os.path.join(HERE, "gtk4-window.py"),
              "gtk")
        g = win("gtk")
        x, y = g["x"] + 120, g["y"] + 20
        touch("touch 0 %d %d" % (x, y), "drag 0 %d %d" % (x + 30, y + 30),
              "drag 0 %d %d" % (x + 60, y + 40))
        touch("drag 0 %d %d" % (x + 80, y + 50), "lift 0")
        now = win("gtk")
        check("a finger drags a window by its own titlebar",
              now["x"] > g["x"] and now["y"] > g["y"], (g, now))
        touch("touch 0 %d %d" % (now["x"] + 100, now["y"] + 150), "lift 0")
        again = win("gtk")
        check("and lets it go", (again["x"], again["y"]) ==
              (now["x"], now["y"]), (now, again))

        # an open menu closes, and the desktop works like with a click
        inp(o, "move", 1270, 600, "click", "right", "sleep", 200)
        touch("touch 0 5 5", "lift 0")
        n = got("gtk", "down")
        touch("touch 0 %d %d" % (now["x"] + 100, now["y"] + 150), "lift 0")
        check("a touch closes owlbox's menu", got("gtk", "down") == n + 1,
              got("gtk", "down") - n)
    finally:
        for p in procs:
            p.terminate()
            p.wait(timeout=5)
        stop_hardware(o)


def test_idle(out):
    """<owlbox><idle>: the monitors turn off, lock, and wake on input"""
    rc = os.path.join(out, "rc.xml")
    orig = open(rc).read()
    flag = os.path.join(out, "locked")
    with open(rc, "w") as f:
        f.write(orig.replace("<screenOff>10</screenOff>",
                             "<screenOff>0.05</screenOff>")
                    .replace("<lockCommand></lockCommand>",
                             "<lockCommand>touch %s</lockCommand>" % flag))
    time.sleep(1.5)  # reloaded on change
    deadline = time.time() + 8
    while time.time() < deadline and outputs(out)[0]["power"]:
        time.sleep(0.5)
    o = outputs(out)[0]
    check("idle turns the monitors off", not o["power"] and o["enabled"], o)
    check("and locks the screen", os.path.exists(flag))
    run(out, OWLBOX, "--reconfigure", timeout=5)
    time.sleep(0.5)
    # A sleeping output can reject screencopy or wait for the next
    # frame. In both cases verify that capture works again after wake.
    def capture():
        try:
            r = run(out, "grim", os.path.join(out, "power.png"), timeout=2)
            return r.returncode == 0
        except subprocess.TimeoutExpired:
            return False

    o = outputs(out)[0]
    check("reload keeps idle monitors off",
          o["enabled"] and not o["power"] and not capture(), o)
    inp(out, "move", "200", "200")
    time.sleep(0.3)
    check("input turns them on", outputs(out)[0]["power"] and capture(),
          outputs(out)[0])
    with open(rc, "w") as f:
        f.write(orig)
    time.sleep(1.5)


# keeps the screen on through org.freedesktop.ScreenSaver, prints the cookie,
# lets it go on each line read, quits at the end of its input
SCREENSAVER_CLIENT = r"""
import sys
from gi.repository import Gio, GLib
bus = Gio.bus_get_sync(Gio.BusType.SESSION)
def call(method, args, reply):
    return bus.call_sync("org.freedesktop.ScreenSaver",
                         "/org/freedesktop/ScreenSaver",
                         "org.freedesktop.ScreenSaver", method, args, reply,
                         Gio.DBusCallFlags.NONE, 3000, None)
cookie = call("Inhibit", GLib.Variant("(ss)", ("smoke", "testing")),
              GLib.VariantType("(u)")).unpack()[0]
print(cookie, flush=True)
for line in sys.stdin:
    call("UnInhibit", GLib.Variant("(u)", (cookie,)), None)
    print("done", flush=True)
"""

# a logind on the test's system bus: prints the session hints owlbox sets
# ("SetIdleHint True"), and takes BlockInhibited ("idle" or "") from its
# input
MOCK_LOGIND = r"""
import sys
from gi.repository import Gio, GLib
XML = '''<node>
<interface name="org.freedesktop.login1.Manager">
  <method name="GetSession">
    <arg type="s" direction="in"/><arg type="o" direction="out"/>
  </method>
  <property name="BlockInhibited" type="s" access="read"/>
</interface>
<interface name="org.freedesktop.login1.Session">
  <method name="SetIdleHint"><arg type="b" direction="in"/></method>
  <method name="SetLockedHint"><arg type="b" direction="in"/></method>
</interface>
</node>'''
SESSION = "/org/freedesktop/login1/session/test"
bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
info = Gio.DBusNodeInfo.new_for_xml(XML)
block = [""]
def call(conn, sender, path, iface, method, params, inv):
    if method == "GetSession":
        inv.return_value(GLib.Variant("(o)", (SESSION,)))
    else:
        print(method, params.unpack()[0], flush=True)
        inv.return_value(None)
def get(conn, sender, path, iface, prop):
    return GLib.Variant("s", block[0])
bus.register_object("/org/freedesktop/login1", info.interfaces[0], call,
                    get, None)
bus.register_object(SESSION, info.interfaces[1], call, None, None)
Gio.bus_own_name_on_connection(bus, "org.freedesktop.login1", 0,
                               lambda *a: print("ready", flush=True), None)
def read(ch, cond):
    line = sys.stdin.readline()
    if not line:
        loop.quit()
        return False
    block[0] = line.strip()
    bus.emit_signal(None, "/org/freedesktop/login1",
                    "org.freedesktop.DBus.Properties", "PropertiesChanged",
                    GLib.Variant("(sa{sv}as)", (
                        "org.freedesktop.login1.Manager",
                        {"BlockInhibited": GLib.Variant("s", block[0])},
                        [])))
    return True
GLib.io_add_watch(sys.stdin, GLib.IO_IN | GLib.IO_HUP, read)
loop = GLib.MainLoop()
loop.run()
"""


def test_idle_dbus(out):
    """Keeping the monitors on through D-Bus (org.freedesktop.ScreenSaver,
    not logind's idle inhibitors) and logind's session hints, with an owlbox on
    its own session and system buses"""
    if not shutil.which("dbus-daemon") or \
            not importlib.util.find_spec("gi"):
        print("skip D-Bus idle tests, no dbus-daemon or python-gobject")
        return
    buses = []
    for i in range(2):
        r = subprocess.run(["dbus-daemon", "--session", "--fork",
                            "--print-address=1", "--print-pid=1"],
                           capture_output=True, text=True, check=True)
        buses.append(r.stdout.split())
    o = os.path.join(out, "idle-dbus")
    os.mkdir(o)
    rc = os.path.join(o, "rc.xml")
    with open(rc, "w") as f:
        f.write(open(os.path.join(out, "rc.xml")).read()
                .replace("<screenOff>10</screenOff>",
                         "<screenOff>0.05</screenOff>")
                .replace("<lockCommand></lockCommand>",
                         "<lockCommand>true</lockCommand>"))
    env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS=buses[0][0],
               DBUS_SYSTEM_BUS_ADDRESS=buses[1][0], OWLBOX_TEST_BUSES="1")
    procs = []

    def start(script):
        p = subprocess.Popen([sys.executable, "-c", script], env=env,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             text=True)
        procs.append(p)
        p.stdout.readline()
        return p

    def say(p, line):
        p.stdin.write(line + "\n")
        p.stdin.flush()

    def power():
        return outputs(o)[0]["power"]

    def wait_off():
        deadline = time.time() + 8
        while time.time() < deadline and power():
            time.sleep(0.5)
        return not power()

    try:
        logind = start(MOCK_LOGIND)
        subprocess.run([os.path.join(HERE, "headless.sh"), o,
                        "--config-file", rc], env=env, check=True)
        time.sleep(0.5)
        hints = [logind.stdout.readline().strip() for i in range(2)]
        check("owlbox resets logind's hints at the start",
              sorted(hints) == ["SetIdleHint False", "SetLockedHint False"],
              hints)

        c = start(SCREENSAVER_CLIENT)
        time.sleep(5)
        check("ScreenSaver's Inhibit keeps the monitors on", power(),
              outputs(o)[0])
        say(c, "")
        c.stdout.readline()
        check("UnInhibit lets them turn off", wait_off())
        check("and tells logind the session is idle",
              logind.stdout.readline().strip() == "SetIdleHint True")
        r = subprocess.run(["gdbus", "call", "--session", "--dest",
                            "org.freedesktop.ScreenSaver", "--object-path",
                            "/org/freedesktop/ScreenSaver", "--method",
                            "org.freedesktop.ScreenSaver.GetActive"],
                           env=env, capture_output=True, text=True,
                           timeout=5)
        check("GetActive says the screen saver is on",
              r.stdout.strip() == "(true,)", r.stdout + r.stderr)
        inp(o, "move", "200", "200")
        time.sleep(0.3)
        check("input ends the session's idle",
              logind.stdout.readline().strip() == "SetIdleHint False")

        c = start(SCREENSAVER_CLIENT)
        time.sleep(1)
        c.stdin.close()
        c.wait(timeout=5)
        check("an application that quits doesn't keep them on", wait_off())
        inp(o, "move", "300", "300")
        time.sleep(0.3)

        say(logind, "idle")
        check("logind's idle inhibitor doesn't keep them on", wait_off())
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()
        subprocess.run([os.path.join(HERE, "stop.sh"), o])
        for address, pid in buses:
            os.kill(int(pid), signal.SIGTERM)
        log = open(os.path.join(o, "owlbox.log"), errors="replace").read()
        bad = [l for l in log.splitlines() if "CRITICAL" in l or
               "Sanitizer" in l and "ERROR" in l or "runtime error:" in l]
        check("no critical messages or sanitizer reports in its log",
              not bad, bad[:3])


def test_panels(out):
    """Tapping Super shows the panels over the dimmed windows, Escape and
    clicks end it, Super with another key isn't a tap"""
    subprocess.Popen([os.path.join(HERE, "run.sh"), out, "foot"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    w = wait_windows(out, 1)
    if not w:
        check("foot maps", False)
        return
    w = w[0]
    inside = (w["x"] + w["width"] // 2, w["y"] + w["height"] // 2)
    before = pixel(out, *inside)
    inp(out, "keydown", "Super_L", "keyup", "Super_L")
    time.sleep(0.5)
    dimmed = pixel(out, *inside)
    check("tapping Super dims the windows", sum(dimmed) < sum(before),
          (before, dimmed))
    inp(out, "key", "Escape")
    time.sleep(0.5)
    check("Escape ends it", pixel(out, *inside) == before,
          pixel(out, *inside))
    inp(out, "keydown", "Super_L", "keyup", "Super_L")
    time.sleep(0.5)
    inp(out, "move", str(inside[0]), str(inside[1]), "click", "left")
    time.sleep(0.5)
    check("a click ends it", pixel(out, *inside) == before,
          pixel(out, *inside))
    # a key that isn't bound, so nothing else changes the picture
    inp(out, "keydown", "Super_L", "key", "F12", "keyup", "Super_L")
    time.sleep(0.5)
    check("Super with a key isn't a tap", pixel(out, *inside) == before,
          pixel(out, *inside))
    inp(out, "key", "alt+F4")
    wait_windows(out, 0)


def test_opened_from_panel(out):
    """What opens from a panel and takes the keyboard (a notification
    center) ends the panels mode and stays, a launcher is closed with it"""
    if not shutil.which("waybar") or not shutil.which("slurp"):
        print("skip opened from a panel: no waybar or slurp")
        return
    d = os.path.join(out, "panel-opens")
    os.makedirs(d)
    pidfile = os.path.join(d, "pid")
    opener = os.path.join(d, "open")
    with open(opener, "w") as f:
        f.write("#!/bin/sh\necho $$ > %s\nexec slurp -b 00000000 "
                "< /dev/null\n" % pidfile)
    os.chmod(opener, 0o755)
    with open(os.path.join(d, "config"), "w") as f:
        json.dump({"layer": "top", "position": "top", "height": 28,
                   "modules-center": ["custom/open"],
                   "custom/open": {"format": "open this from the panel",
                                   "on-click": opener}}, f)
    with open(os.path.join(d, "style.css"), "w") as f:
        f.write("window#waybar { background: #000000; }")
    bar = subprocess.Popen([os.path.join(HERE, "run.sh"), out, "waybar",
                            "-c", os.path.join(d, "config"),
                            "-s", os.path.join(d, "style.css")],
                           stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)

    def opened():
        try:
            os.kill(int(open(pidfile).read()), 0)
            return True
        except (OSError, ValueError):
            return False

    middle = outputs(out)[0]["width"] // 2
    point = (40, 400)
    deadline = time.time() + 8
    while time.time() < deadline and pixel(out, 5, 5) != (0, 0, 0):
        time.sleep(0.5)
    time.sleep(0.5)
    before = pixel(out, *point)
    inp(out, "key", "Super_L", "sleep", "500")
    dimmed = pixel(out, *point)
    inp(out, "move", middle, 14, "sleep", "300", "click", "left",
        "sleep", "1000")
    check("opening something from a panel ends the panels mode",
          sum(dimmed) < sum(before) and pixel(out, *point) == before,
          (before, dimmed, pixel(out, *point)))
    check("and it stays open", opened())
    inp(out, "key", "Escape", "sleep", "500")
    check("with the keyboard", not opened())

    # started in the panels mode, but not from a panel: a launcher
    inp(out, "key", "Super_L", "sleep", "500")
    launcher = subprocess.Popen([os.path.join(HERE, "run.sh"), out, "slurp",
                                 "-b", "00ff00ff"],
                                stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL)
    time.sleep(1)
    shown = pixel(out, *point)
    inp(out, "key", "Super_L", "sleep", "500")
    check("a launcher is closed with the panels", shown == (0, 255, 0) and
          pixel(out, *point) == before, (shown, pixel(out, *point)))
    launcher.terminate()
    inp(out, "move", 10, 300)
    bar.terminate()
    bar.wait()


def test_stacked_outputs(out):
    """A bar on an interior edge leaves both monitors usable."""
    if not shutil.which("waybar"):
        return
    o = os.path.join(out, "stacked")
    os.mkdir(o)
    rc = os.path.join(o, "rc.xml")
    with open(rc, "w") as f:
        f.write(open(os.path.join(out, "rc.xml")).read().replace(
            "<outputs>", '<outputs><output name="HEADLESS-1">'
            '<position x="0" y="0"/></output><output name="HEADLESS-2">'
            '<position x="0" y="720"/></output>'))
    cfg = os.path.join(o, "bar.json")
    with open(cfg, "w") as f:
        json.dump(dict(layer="top", position="top", height=32), f)
    subprocess.run([os.path.join(HERE, "headless.sh"), o, "--config-file", rc],
                   env=dict(os.environ, OUTPUTS="2", OWLBOX=OWLBOX), check=True)
    clients = []

    def start(*args):
        clients.append(subprocess.Popen([os.path.join(HERE, "run.sh"), o,
                                         *args], stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL))
    try:
        test_lock(o)
        start("waybar", "-c", cfg, "-s",
              os.path.join(ROOT, "data/examples/waybar/style.css"))
        for y in (0, 720):
            inp(o, "extent", 1280, 1440, "move", 500, y + 300)
            start("foot", "-w", "500x300")
            wait_windows(o, 1)
            action(o, '<action name="Maximize"/>')
            deadline = time.monotonic() + 6
            while time.monotonic() < deadline:
                w = windows(o)
                if w and w[0]["y"] == y + 32:
                    break
                time.sleep(.1)
            check("bar reserves its own edge at y=%d" % y,
                  w and w[0]["y"] == y + 32 and
                  w[0]["height"] + sum(w[0]["frame"][1::2]) == 688, w)
            inp(o, "key", "alt+F4")
            wait_windows(o, 0)
    finally:
        subprocess.run([os.path.join(HERE, "stop.sh"), o])
        for p in clients:
            if p.poll() is None:
                p.terminate()
            p.wait(timeout=5)


def test_bars(out):
    """The example waybar's bars take their space from maximized windows,
    and auto-hidden ones don't"""
    if not shutil.which("waybar"):
        print("skip bars: no waybar")
        return
    ex = os.path.join(ROOT, "data", "examples", "waybar")
    log = open(os.path.join(out, "waybar.log"), "w")
    bar = subprocess.Popen([os.path.join(HERE, "run.sh"), out, "waybar",
                            "-c", os.path.join(ex, "config.jsonc"),
                            "-s", os.path.join(ex, "style.css")],
                           stdout=log, stderr=subprocess.STDOUT)
    subprocess.Popen([os.path.join(HERE, "run.sh"), out, "foot"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    w = wait_windows(out, 1)
    if not w:
        check("foot maps", False)
        bar.terminate()
        return
    action(out, '<action name="Maximize"/>')
    screen = outputs(out)[0]
    # the bars come when waybar is ready, and the window makes room
    deadline = time.time() + 8
    while time.time() < deadline and bar.poll() is None and \
            windows(out)[0]["y"] == 0:
        time.sleep(0.5)
    if bar.poll() is not None:
        check("waybar runs", False,
              open(os.path.join(out, "waybar.log")).read()[-300:])
        return
    w = windows(out)[0]
    bottom = w["y"] + w["frame"][1] + w["height"] + w["frame"][3]
    check("a maximized window fits between the bars",
          w["y"] > 0 and bottom < screen["height"], (w, bottom))

    # a bar's popups (tooltips, tray menus) are made without a parent, which
    # they get from the layer surface
    below = (screen["width"] // 2, 60)
    without = pixel(out, *below)
    inp(out, "move", str(screen["width"] // 2), "12", "sleep", "1500",
        "run", "grim %s" % os.path.join(out, "tooltip.png"))
    import cairo
    img = cairo.ImageSurface.create_from_png(os.path.join(out, "tooltip.png"))
    d, st = img.get_data(), img.get_stride()
    b, g, r = d[below[1] * st + below[0] * 4:below[1] * st + below[0] * 4 + 3]
    check("a bar's tooltip shows", (r, g, b) != without, ((r, g, b), without))
    inp(out, "move", "10", "300")

    rc = os.path.join(out, "rc.xml")
    orig = open(rc).read()
    with open(rc, "w") as f:
        f.write(orig.replace("<autoHide>no</autoHide>",
                             "<autoHide>yes</autoHide>"))
    time.sleep(1.5)  # reloaded on change
    w = windows(out)[0]
    bottom = w["y"] + w["frame"][1] + w["height"] + w["frame"][3]
    check("with autoHide it has the whole screen",
          w["y"] == 0 and bottom == screen["height"], (w, bottom))
    with open(rc, "w") as f:
        f.write(orig)
    time.sleep(1.5)
    inp(out, "key", "alt+F4")
    wait_windows(out, 0)
    bar.terminate()


def test_report(out):
    """owlbox-report (the menu's Desktop Report), and the dialogs shown when
    there is no terminal for it, or no GTK for Owlbox Settings"""
    data = os.path.join(ROOT, "data")
    path = data + ":" + BUILD + ":" + os.environ["PATH"]
    report = os.path.join(data, "owlbox-report")
    r = run(out, report, "--new", env=dict(os.environ, PATH=path))
    check("the report names what a new install lacks",
          "0 of 19 ready, 19 missing" in r.stdout and
          "fuzzel" in r.stdout and not r.stderr, r.stdout + r.stderr)

    # the packages in its commands to install them
    commands = re.findall(r"first choices.*:\n((?: {6}.*\n)+)", r.stdout)
    reported = set(" ".join(commands).replace("sudo pacman -S --needed", "")
                   .replace("\\", "").split())
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import optdepends
    packaged = {p for p, text in optdepends.OPTDEPENDS}
    check("the packages' optional dependencies (tools/optdepends.py) are "
          "what the report recommends",
          len(commands) == 2 and
          reported == packaged - optdepends.NOT_REPORTED,
          reported ^ (packaged - optdepends.NOT_REPORTED))
    guide = open(os.path.join(ROOT, "docs", "GUIDE.md")).read()
    lacks = [p for p in reported | packaged if "`%s`" % p not in guide]
    check("and docs/GUIDE.md has them all", not lacks, lacks)

    # Strata's command is also another program's, its desktop entry is not
    only = os.path.join(out, "only-strata")
    apps = os.path.join(only, "applications")
    os.makedirs(apps)
    for c in ("sh", "env", "realpath", "dirname", "tr", "grep", "sed",
              "find", "awk", "cat"):
        os.symlink(shutil.which(c), os.path.join(only, c))
    env = dict(os.environ, PATH=only, XDG_DATA_HOME=only, XDG_DATA_DIRS=only)
    before = run(out, report, env=env).stdout
    open(os.path.join(apps, "io.github.lgse.Strata.desktop"), "w").close()
    after = run(out, report, env=env).stdout
    check("the report knows Strata by its desktop entry",
          "thunar" in before and "strata" not in before and
          "strata" in after and "thunar" not in after, before + after)

    # run by owlbox, as from the menu, so that it can reach it
    def launch(command, path, home):
        action(out, '<action name="Execute"><command>env -u TERMINAL '
                    'PATH="%s" XDG_CONFIG_HOME="%s" %s</command></action>' %
               (path, home, command))
        return [w["title"] for w in wait_windows(out, 1)]

    cfg = os.path.join(out, "report-config")
    os.makedirs(cfg)
    with open(os.path.join(cfg, "xdg-terminals.list"), "w") as f:
        f.write("foot.desktop\n")
    titles = launch(report + " --window", path, cfg)
    check("the report opens in a terminal", titles == ["Desktop Report"],
          titles)
    time.sleep(1)
    inp(out, "key", "q")
    check("a key closes it", not wait_windows(out, 0))

    # no terminal, and a Python without GTK
    bare = os.path.join(out, "bare")
    os.makedirs(bare)
    for c in ("sh", "env", "realpath", "dirname", "tr", "grep", "sed",
              "find", "awk", "cat"):
        os.symlink(shutil.which(c), os.path.join(bare, c))
    for c in ("owlbox-report", "owlbox-terminal"):
        os.symlink(os.path.join(data, c), os.path.join(bare, c))
    os.symlink(OWLBOX, os.path.join(bare, "owlbox"))
    settings = os.path.join(ROOT, "settings", "owlbox-settings")
    for name, command in (
            ("the report without a terminal", report + " --window"),
            ("Settings without Python", settings),
            ("Settings without GTK", settings)):
        if name == "Settings without GTK":
            with open(os.path.join(bare, "python3"), "w") as f:
                # -S leaves out site-packages, where gi is
                f.write('#!/bin/sh\nexec "%s" -S "$@"\n' % sys.executable)
            os.chmod(os.path.join(bare, "python3"), 0o755)
        titles = launch(command, bare, cfg)
        check(name + " shows a dialog", titles == ["Execute"], titles)
        run(out, "grim", os.path.join(out, name.replace(" ", "-") + ".png"))
        inp(out, "key", "Escape")
        check(name + ": Escape closes it", not wait_windows(out, 0))


def test_report_configs(out):
    """owlbox-report --configs puts Owlbox's configurations in place, and
    keeps what the user had, never over another backup"""
    data = os.path.join(ROOT, "data")
    examples = os.path.join(data, "examples")
    report = os.path.join(data, "owlbox-report")
    cfg = os.path.join(out, "configs")
    stubs = os.path.join(out, "configs-bin")
    os.makedirs(cfg)
    os.makedirs(stubs)
    # don't reload the programs of the session this runs in
    for name in ("swaync-client", "pgrep"):
        with open(os.path.join(stubs, name), "w") as f:
            f.write("#!/bin/sh\nexit 1\n")
        os.chmod(os.path.join(stubs, name), 0o755)
    path = stubs + ":" + data + ":" + BUILD + ":" + os.environ["PATH"]
    apps = sorted(os.listdir(examples))

    def configs(*args):
        r = subprocess.run([report, "--configs", *args], text=True,
                           stdin=subprocess.DEVNULL, capture_output=True,
                           env=dict(os.environ, PATH=path,
                                    XDG_CONFIG_HOME=cfg))
        return r.stdout

    def read(*names):
        with open(os.path.join(cfg, *names)) as f:
            return f.read()

    def write(text, *names):
        with open(os.path.join(cfg, *names), "w") as f:
            f.write(text)

    def ours(app):
        return all(open(os.path.join(examples, app, f)).read() ==
                   read(app, f) for f in os.listdir(
                       os.path.join(examples, app)))

    configs("waybar")
    check("one application's configuration is put in place",
          ours("waybar") and os.listdir(cfg) == ["waybar"], os.listdir(cfg))
    configs("all")
    files = sorted(f for a in apps for f in os.listdir(os.path.join(cfg, a)))
    check("all of them are, without backups of what is Owlbox's",
          all(ours(a) for a in apps) and
          files == sorted(f for a in apps for f in
                          os.listdir(os.path.join(examples, a))), files)
    for text in ("first", "second", "third"):
        write(text, "waybar", "style.css")
        configs("all")
    check("the user's files are kept, each in a backup of its own",
          ours("waybar") and
          [read("waybar", "style.css.before-owlbox" + n)
           for n in ("", "-2", "-3")] == ["first", "second", "third"],
          os.listdir(os.path.join(cfg, "waybar")))

    # waybar reads "config" before config.jsonc.  It's a link, as to a
    # repository of dotfiles, which stays as it is
    write("dotfile", "dotfile")
    os.symlink(os.path.join(cfg, "dotfile"),
               os.path.join(cfg, "waybar", "config"))
    said = configs()
    configs("waybar")
    check("a file read instead of Owlbox's is moved away",
          "waybar: your own" in said and
          "waybar: Owlbox's" in configs() and
          os.path.islink(os.path.join(cfg, "waybar",
                                      "config.before-owlbox")) and
          read("dotfile") == "dotfile", said)

    # chosen in the menu's window
    write("mine", "fuzzel", "fuzzel.ini")
    with open(os.path.join(cfg, "xdg-terminals.list"), "w") as f:
        f.write("foot.desktop\n")
    action(out, '<action name="Execute"><command>env -u TERMINAL PATH="%s" '
                'XDG_CONFIG_HOME="%s" %s --window</command></action>' %
           (path, cfg, report))
    wait_windows(out, 1)
    time.sleep(1.5)
    run(out, "grim", os.path.join(out, "report.png"))
    inp(out, "key", "c", "sleep", "800", "run",
        "grim %s" % os.path.join(out, "configs.png"),
        "key", str(apps.index("fuzzel") + 1), "sleep", "800", "run",
        "grim %s" % os.path.join(out, "configs-done.png"))
    check("the report's window puts the chosen one in place",
          ours("fuzzel") and
          read("fuzzel", "fuzzel.ini.before-owlbox") == "mine")
    inp(out, "key", "q")
    check("and a key closes it", not wait_windows(out, 0))


def test_screenshot(out):
    """owlbox-screenshot copies the picture, and saves it when its
    notification is clicked, or at once when it can't be copied or clicked.
    With stand-ins for the clipboard and the notification daemon."""
    d = os.path.join(out, "screenshot")
    stubs = os.path.join(d, "bin")
    runtime = os.environ["XDG_RUNTIME_DIR"]
    os.makedirs(stubs)
    copied, told = os.path.join(d, "copied"), os.path.join(d, "told")
    for name, script in (
            ("gdbus", 'echo "([$CAPS],)"'),
            ("wl-copy", '[ -z "$NO_COPY" ] && cat > "%s"' % copied),
            ("slurp", '[ -n "$AREA" ] && echo "$AREA"'),
            ("notify-send", 'echo "$@" >> "%s"\n'
             'case "$*" in *default=*) echo "$CLICK";; esac' % told)):
        with open(os.path.join(stubs, name), "w") as f:
            f.write("#!/bin/sh\n" + script + "\n")
        os.chmod(os.path.join(stubs, name), 0o755)
    left = set(os.listdir(runtime))

    def shoot(what, **env):
        for path in (copied, told):
            if os.path.exists(path):
                os.remove(path)
        home = tempfile.mkdtemp(dir=d)
        base = {k: v for k, v in os.environ.items()
                if k not in ("XDG_CONFIG_HOME", "XDG_PICTURES_DIR")}
        r = run(out, os.path.join(ROOT, "data", "owlbox-screenshot"), what,
                env={**base, "HOME": home, "CAPS": "'body', 'actions'",
                     "PATH": stubs + ":" + os.environ["PATH"], **env})
        saved = os.path.join(home, "Pictures", "Screenshots")
        files = [open(os.path.join(saved, f), "rb").read()
                 for f in os.listdir(saved)] if os.path.isdir(saved) else []
        clip = open(copied, "rb").read() if os.path.exists(copied) else b""
        said = open(told).read() if os.path.exists(told) else ""
        return files, clip, said, r

    png = b"\x89PNG"
    files, clip, said, r = shoot("screen")
    check("a screenshot is copied, not saved", not files and
          clip.startswith(png) and "Click to save" in said and
          r.returncode == 0, (len(files), said, r))
    files, clip, said, r = shoot("screen", CLICK="default")
    check("clicking its notification saves it", files == [clip] and
          clip.startswith(png) and "Screenshot saved" in said,
          (len(files), said, r))
    for name, env in (("without actions in notifications",
                       {"CAPS": "'body'"}),
                      ("that can't be copied", {"NO_COPY": "1"})):
        files, clip, said, r = shoot("screen", **env)
        check("a screenshot %s is saved at once" % name,
              len(files) == 1 and files[0].startswith(png) and
              "Click to save" not in said, (len(files), said, r))
    files, clip, said, r = shoot("area", AREA="10,20 30x40")
    check("an area is copied", clip.startswith(png) and
          (int.from_bytes(clip[16:20], "big"),
           int.from_bytes(clip[20:24], "big")) == (30, 40), r)
    files, clip, said, r = shoot("area")
    check("cancelling the choice of an area takes nothing",
          not files and not clip and not said and r.returncode == 0, r)
    new = [f for f in set(os.listdir(runtime)) - left
           if f.startswith("owlbox-screenshot")]
    check("no temporary pictures are left", not new, new)


def test_edit_config(out):
    """The menu's Edit Configuration opens rc.xml in the default text editor,
    not in the application for XML, and copies the system's file first. In an
    Owlbox of its own, with its own applications and configuration."""
    d = os.path.join(out, "edit-config")
    apps = os.path.join(d, "data", "applications")
    home = os.path.join(d, "home")
    system = os.path.join(d, "system", "owlbox")
    for path in (apps, home, system):
        os.makedirs(path)
    rc = open(os.path.join(ROOT, "data", "rc.xml")).read()
    with open(os.path.join(system, "rc.xml"), "w") as f:
        f.write(rc)
    opened = os.path.join(d, "opened")
    # the browser has no field code for the file, and the editor has one
    for name, field in (("browser", ""), ("editor", " %F")):
        script = os.path.join(d, name)
        with open(script, "w") as f:
            f.write('#!/bin/sh\necho %s "$@" >> "%s"\n' % (name, opened))
        os.chmod(script, 0o755)
        with open(os.path.join(apps, name + ".desktop"), "w") as f:
            f.write("[Desktop Entry]\nType=Application\nName=%s\n"
                    "Exec=%s%s\n" % (name, script, field))
    mimeapps = os.path.join(home, "mimeapps.list")

    def defaults(text):
        with open(mimeapps, "w") as f:
            f.write("[Default Applications]\napplication/xml=browser.desktop\n"
                    "text/xml=browser.desktop\n" + text)
        time.sleep(1)

    def edit():
        if os.path.exists(opened):
            os.remove(opened)
        action(d, '<action name="EditConfig"/>')
        time.sleep(1)
        return open(opened).read().strip() if os.path.exists(opened) else ""

    defaults("text/plain=editor.desktop\n")
    subprocess.run([os.path.join(HERE, "headless.sh"), d], check=True,
                   env=dict(os.environ, OWLBOX=OWLBOX, XDG_CONFIG_HOME=home,
                            XDG_CONFIG_DIRS=os.path.join(d, "system"),
                            XDG_DATA_HOME=os.path.join(d, "data-home"),
                            XDG_DATA_DIRS=os.path.join(d, "data")))
    try:
        mine = os.path.join(home, "owlbox", "rc.xml")
        got = edit()
        check("Edit Configuration opens the text editor, with a copy of the "
              "system's file", got == "editor " + mine and
              open(mine).read() == rc, got)
        used = run(d, OWLBOX, "--msg", "config-file", timeout=5).stdout
        check("the copy is the file in use", used.strip() == mine, used)
        with open(mine, "a") as f:
            f.write("<!-- mine -->\n")
        time.sleep(1.5)  # reloaded on change
        got = edit()
        check("the user's file is opened as it is",
              got == "editor " + mine and "<!-- mine -->" in
              open(mine).read(), got)
        defaults("text/plain=browser.desktop\n")
        got = edit()
        check("an application that doesn't say where files go gets it last",
              got == "browser " + mine, got)
        defaults("")
        got = edit()
        w = windows(d)
        check("without a text editor, a dialog says so", not got and
              len(w) == 1 and w[0]["title"] == "Owlbox", (got, w))
        run(d, "grim", os.path.join(out, "no-editor.png"))
    finally:
        subprocess.run([os.path.join(HERE, "stop.sh"), d])
    log = open(os.path.join(d, "owlbox.log"), errors="replace").read()
    bad = [l for l in log.splitlines() if "CRITICAL" in l or
           "Sanitizer" in l and "ERROR" in l or "runtime error:" in l]
    check("no critical messages or sanitizer reports in its log", not bad,
          bad[:3])


def test_menus(out):
    # With the default theme and fonts, the root menu at 700,200 has
    # Applications at y+62 and Windows at y+84. The first item in the
    # Applications submenu covers 880,264.
    alive = lambda: subprocess.run(
        ["kill", "-0", open(os.path.join(out, "pid")).read().strip()]
    ).returncode == 0
    # crossing another entry on the way into a submenu, then moving through
    # the submenu's entries, used to free the submenu under a pending timer
    moves = []
    for y in (264, 286, 308, 330, 352, 374, 396, 374, 352, 330, 308):
        moves += ["move", 880, y]
    inp(out, "move", 700, 200, "click", "right", "sleep", 300,
        "move", 740, 262, "sleep", 400, "move", 760, 284, *moves,
        "sleep", 600,
        # Escape closes one menu at a time, the root menu is open with a
        # submenu and its submenu
        "key", "Escape", "key", "Escape", "key", "Escape", "sleep", 200)
    check("diagonal moves into a submenu", alive())


def test_client_move(out):
    """A window that draws its own titlebar (GTK 4, here foot) asks owlbox to
    move it with the press it holds, and owlbox takes the press"""
    before = {w["id"] for w in windows(out)}
    p = subprocess.Popen([os.path.join(HERE, "run.sh"), out, "foot",
                          "-o", "csd.preferred=client"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    new = [w for w in wait_windows(out, len(before) + 1)
           if w["id"] not in before]
    if not new:
        check("foot maps", False)
        p.terminate()
        return
    w = new[0]
    # foot's titlebar is the top of its window
    x, y = w["x"] + w["width"] // 2, w["y"] + 12
    inp(out, "move", x, y, "down", "left", "sleep", 200,
        "move", x + 20, y + 20, "sleep", 100, "move", x + 100, y + 80,
        "sleep", 300, "up", "left", "sleep", 300)
    moved = window(out, w["id"])
    check("a window moves itself from its own titlebar",
          moved and (moved["x"] - w["x"], moved["y"] - w["y"]) == (100, 80),
          moved and (moved["x"] - w["x"], moved["y"] - w["y"]))
    p.terminate()
    wait_windows(out, len(before))


def test_client_window_menu(out):
    """A window that draws its own titlebar shows the window menu at a right
    click there, as owlbox's titlebar does"""
    before_ids = {w["id"] for w in windows(out)}
    p = subprocess.Popen([os.path.join(HERE, "run.sh"), out, sys.executable,
                          os.path.join(HERE, "gtk4-window.py"), "gtk4"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    new = [w for w in wait_windows(out, len(before_ids) + 1)
           if w["id"] not in before_ids]
    if not new:
        check("a GTK 4 window maps", False)
        p.terminate()
        return
    w = new[0]
    time.sleep(0.5)
    # GTK asks for the menu after the click's release.  The click is far
    # from the window's corner, where the menu would go if it were taken for
    # one opened with a key, and the menu covers the point below the click
    # (the menu's size depends on the fonts)
    x, y = w["x"] + w["width"] - 100, w["y"] + 20
    before = pixel(out, x + 10, y + 8)
    inp(out, "move", x, y, "click", "right", "sleep", 500)
    shown = pixel(out, x + 10, y + 8)
    inp(out, "key", "Escape", "sleep", 300)
    check("a right click on a window's own titlebar shows its menu there",
          shown != before, (before, shown))
    check("and Escape closes it", pixel(out, x + 10, y + 8) == before)
    p.terminate()
    wait_windows(out, len(before_ids))


def test_focus_stealing(out):
    """New windows that come from the user's click take the focus, others
    of an application the user isn't working in don't"""
    opener = os.path.join(HERE, "gtk4-opener.py")
    fifo = os.path.join(out, "tokens")
    os.mkfifo(fifo)
    before_ids = {w["id"] for w in windows(out)}

    def start(*args):
        n = len(windows(out))
        procs.append(subprocess.Popen(
            [os.path.join(HERE, "run.sh"), out, sys.executable, opener,
             *args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        return [w for w in wait_windows(out, n + 1)
                if w["title"] == args[0]]

    def click(w, n, title):
        """Click in w, and return the window titled title, with n windows"""
        inp(out, "move", w["x"] + w["width"] // 2,
            w["y"] + w["height"] // 2, "click", "left")
        new = [w for w in wait_windows(out, n) if w["title"] == title]
        return new[0] if new else None

    procs = []
    try:
        new = start("opener")
        if not new:
            check("a GTK 4 window maps", False)
            return
        n = len(before_ids) + 2
        w = click(new[0], n, "opener 2")
        check("a window opened by a click in its application's window "
              "takes the focus", w and w["focused"], w)

        receiver = start("receiver", "--receive", fifo)
        sender = start("sender", "--send", fifo)
        if not receiver or not sender:
            check("GTK 4 windows map", False)
            return
        n += 3
        w = click(sender[0], n, "receiver 2")
        check("a window opened with a token from the user's click takes the "
              "focus", w and w["focused"], w)
        # without a token, from an application the user isn't working in
        x, y = title_point(sender[0])
        inp(out, "move", x, y, "click", "left")
        with open(fifo, "w") as f:
            f.write("\n")
        w = [w for w in wait_windows(out, n + 1)
             if w["title"] == "receiver 3"]
        check("one opened without a token doesn't",
              w and not w[0]["focused"], w)
    finally:
        for p in procs:
            p.terminate()
        wait_windows(out, len(before_ids))


def test_focus_stealing_moved(out):
    """A window that opens from something the user did before they went to
    another window doesn't take the focus from that one"""
    opener = os.path.join(HERE, "gtk4-opener.py")
    fifo = os.path.join(out, "late")
    os.mkfifo(fifo)
    before_ids = {w["id"] for w in windows(out)}
    n = len(before_ids)
    procs = []

    def open_late(number):
        """Have the opener open its window number number"""
        n = len(windows(out))
        with open(fifo, "w") as f:
            f.write("\n")
        return [w for w in wait_windows(out, n + 1)
                if w["title"] == "late %d" % number]

    try:
        p, term = open_foot(out, n + 1)
        procs.append(p)
        procs.append(subprocess.Popen(
            [os.path.join(HERE, "run.sh"), out, sys.executable, opener,
             "late", "--late", fifo],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        w = [w for w in wait_windows(out, n + 2) if w["title"] == "late"]
        if not term or not w:
            check("foot and a GTK 4 window map", False, windows(out))
            return
        w = w[0]
        click = ("move", w["x"] + w["width"] // 2, w["y"] + w["height"] // 2,
                 "click", "left", "sleep", 300)
        to_term = ("move", *title_point(term), "click", "left")

        inp(out, *click)
        new = open_late(2)
        check("a window an application opens from its last click takes the "
              "focus", new and new[0]["focused"], new)

        inp(out, *click, *to_term, "sleep", 100)
        new = open_late(3)
        check("but not once the user went to another window",
              new and not new[0]["focused"] and
              window(out, term["id"])["focused"], windows(out))

        inp(out, *to_term, "sleep", 1300, "type", "abc")
        new = open_late(4)
        check("nor while the user types there",
              new and not new[0]["focused"] and
              window(out, term["id"])["focused"], windows(out))

        # foot alone on the second desktop, going there focuses it
        inp(out, "key", "shift+alt+Right", "sleep", 300, "key", "super+F1",
            "sleep", 300)
        inp(out, *click, "key", "super+F2", "sleep", 100)
        new = open_late(5)
        check("nor after going to another desktop",
              new and not new[0]["focused"] and
              window(out, term["id"])["focused"], windows(out))
        inp(out, "key", "super+F1", "sleep", 200)
    finally:
        for p in procs:
            p.terminate()
        wait_windows(out, n)


def test_focus_x11_user_time(out):
    """An X window whose _NET_WM_USER_TIME is 0 doesn't want the focus as it
    opens"""
    n = len(windows(out))
    script = """
import gi, sys
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk
for title, focus in (("wants focus", True), ("no focus", False)):
    w = Gtk.Window(title=title, focus_on_map=focus)
    w.set_default_size(200, 100)
    w.show()
    while Gtk.events_pending(): Gtk.main_iteration()
Gtk.main()
"""
    try:
        import gi
        gi.require_version("Gtk", "3.0")
    except (ImportError, ValueError):
        print("skip X's _NET_WM_USER_TIME (no GTK 3)")
        return
    p = subprocess.Popen([os.path.join(HERE, "run.sh"), out, sys.executable,
                          "-c", script],
                         env=dict(os.environ, GDK_BACKEND="x11"),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        w = {w["title"]: w for w in wait_windows(out, n + 2, 15)}
        check("an X window that doesn't want the focus doesn't get it",
              "no focus" in w and not w["no focus"]["focused"] and
              w.get("wants focus", {}).get("focused"), w)
    finally:
        p.terminate()
        wait_windows(out, n)


def test_share_menu_press(out):
    """A grab that begins while a window holds a button waits for the
    release, which goes to the window (Wayland's implicit grab): Chrome asks
    for the share menu when its tab is pressed"""
    foot_log = os.path.join(out, "share-foot.log")
    with open(foot_log, "w") as f:
        p, w = open_foot(out, 1, log=f)
    if not w:
        check("foot maps", False)
        p.terminate()
        return
    x, y = w["x"] + w["width"] // 2, w["y"] + w["height"] // 2
    inp(out, "move", x, y)
    chooser = None

    def details():
        """It fails now and then in CI only: what the window and Owlbox saw"""
        buttons = [line.strip() for line in open(foot_log, errors="replace")
                   if "wl_pointer" in line and ".button(" in line]
        log = [line.strip() for line in
               open(os.path.join(out, "owlbox.log"), errors="replace")
               if "wlroots" not in line]
        # with the pointer, in what CI uploads
        run(out, "grim", "-c", os.path.join(out, "share-menu-press.png"))
        return {"exit": chooser.poll(), "pointer": (x, y), "opened": w,
                "windows": windows(out), "foot's buttons": buttons,
                "desktops": desktops(out),
                "log": log[-15:]}

    try:
        # the press goes to foot, the menu opens while it's held
        pressed = os.path.join(out, "pressed")
        open(pressed, "w").close()
        press = subprocess.Popen([os.path.join(HERE, "run.sh"), out, INPUT,
                                  "down", "left", "run",
                                  "echo pressed > " + pressed,
                                  "sleep", "1500", "up", "left"])
        if not wait_line(pressed, "pressed"):
            check("the window is pressed", False)
            return
        chooser = subprocess.Popen([os.path.join(HERE, "run.sh"), out, OWLBOX,
                                    "--choose-share"],
                                   stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, text=True)
        press.wait(timeout=10)
        time.sleep(0.5)
        check("the release of a window's press doesn't close a menu",
              chooser.poll() is None, None if chooser.poll() is None
              else details())
        # the menu is under the pointer: "Entire screen: HEADLESS-1" is the
        # entry below the first header
        inp(out, "move", x + 40, y + 38, "click", "left")
        reply = chooser.communicate(timeout=5)[0].strip()
        check("the menu takes the pointer after the window's release",
              reply == "Monitor: HEADLESS-1", reply)
    finally:
        if chooser and chooser.poll() is None:
            chooser.kill()
        p.terminate()
        wait_windows(out, 0)


def open_foot(out, n, log=None):
    """Open a foot window and wait until there are n windows. Returns the
    process and the new window. Its Wayland messages go to log."""
    before = {w["id"] for w in windows(out)}
    env = dict(os.environ, WAYLAND_DEBUG="client") if log else None
    p = subprocess.Popen([os.path.join(HERE, "run.sh"), out, "foot"],
                         env=env, stdout=subprocess.DEVNULL,
                         stderr=log or subprocess.DEVNULL)
    new = [w for w in wait_windows(out, n) if w["id"] not in before]
    return p, (new[0] if new else None)


def window(out, wid):
    return next((w for w in windows(out) if w["id"] == wid), None)


def desktops(out):
    r = run(out, OWLBOX, "--msg", "desktops", timeout=5)
    return json.loads(r.stdout.splitlines()[0])


def test_openbox(out):
    """Openbox's own features: Alt-Tab, the window menu, desktops, moving
    and resizing with the keyboard, resistance, GrowToEdge, the dialog for
    a window that isn't responding"""
    p1, a = open_foot(out, 1)
    _, b = open_foot(out, 2)
    if not a or not b:
        check("two foot windows map", False, windows(out))
        return
    screen = outputs(out)[0]
    middle = (screen["width"] // 2, screen["height"] // 2)

    # Alt-Tab shows the list while Alt is held, and focuses the other window
    shot = os.path.join(out, "alttab.png")
    plain = pixel(out, *middle)
    inp(out, "keydown", "Alt_L", "key", "Tab", "sleep", 300,
        "run", "grim " + shot, "keyup", "Alt_L", "sleep", 300)
    import cairo
    img = cairo.ImageSurface.create_from_png(shot)
    d, st = img.get_data(), img.get_stride()
    o = middle[1] * st + middle[0] * 4
    check("Alt-Tab shows the window list", tuple(d[o:o + 3][::-1]) != plain)
    check("Alt-Tab focuses the other window", window(out, a["id"])["focused"])

    # the window menu, with the keyboard
    inp(out, "key", "alt+space", "sleep", 300, "key", "x", "sleep", 500)
    check("the window menu maximizes", window(out, a["id"])["maximized"])
    inp(out, "key", "alt+space", "sleep", 300, "key", "e", "sleep", 500)
    w = window(out, a["id"])
    check("and restores", not w["maximized"] and
          (w["x"], w["y"]) == (a["x"], a["y"]), w)
    inp(out, "key", "alt+space", "sleep", 300, "key", "s", "sleep", 300,
        "key", "Down", "key", "Return", "sleep", 500)
    check("it sends the window to desktop 2",
          window(out, a["id"])["desktop"] == 1 and
          desktops(out)["current"] == 0, (window(out, a["id"]), desktops(out)))
    action(out, '<action name="GoToDesktop"><to>2</to></action>')
    check("GoToDesktop switches to it", desktops(out)["current"] == 1 and
          window(out, a["id"])["focused"], desktops(out))
    action(out, '<action name="SendToDesktop"><to>1</to></action>')
    check("SendToDesktop brings it back and follows it",
          window(out, a["id"])["desktop"] == 0 and
          desktops(out)["current"] == 0, desktops(out))

    # moving and resizing with the keyboard, Escape puts it back
    action(out, '<action name="Move"/>')
    inp(out, "key", "Right", "key", "Down", "key", "Return", "sleep", 400)
    w = window(out, a["id"])
    check("keyboard move", w["x"] > a["x"] and w["y"] > a["y"], w)
    moved = w
    action(out, '<action name="Move"/>')
    inp(out, "key", "Right", "key", "Escape", "sleep", 400)
    w = window(out, a["id"])
    check("Escape cancels it", (w["x"], w["y"]) == (moved["x"], moved["y"]), w)
    # the first key picks the edge; foot rounds to whole cells, larger
    # than a step
    action(out, '<action name="Resize"/>')
    inp(out, "key", "Right", "key", "Right", "key", "Right", "key", "Right",
        "sleep", 300, "key", "Return", "sleep", 500)
    w = window(out, a["id"])
    check("keyboard resize", w["width"] > a["width"] and
          w["x"] == moved["x"], w)

    # resistance at the screen's edge: a little past it stays at it
    def drag_left_by(dx):
        action(out, '<action name="MoveResizeTo"><x>%d</x><y>%d</y></action>'
               % (a["x"], a["y"]))
        x, y = middle
        inp(out, "keydown", "Alt_L", "move", x, y, "down", "left",
            "drag", x - 50, y, "drag", x - dx + 5, y, "drag", x - dx, y,
            "up", "left", "keyup", "Alt_L", "sleep", 300)
        return window(out, a["id"])["x"]
    x = drag_left_by(a["x"] + 8)
    check("the screen's edge resists", x == 0, x)
    x = drag_left_by(a["x"] + 48)
    check("and lets go further on", x == -48, x)

    # GrowToEdge stops at the other window's edge, then the screen's. foot
    # rounds to whole cells, so it stops short of the first edge, and the
    # second grow goes on from the edge it was asked to reach.
    action(out, '<action name="MoveResizeTo"><x>0</x><y>0</y></action>')
    rights = []
    for i in range(2):
        action(out, '<action name="GrowToEdge"><direction>east</direction>'
               '</action>')
        w = window(out, a["id"])
        rights.append(w["x"] + w["frame"][0] + w["width"] + w["frame"][2])
    check("GrowToEdge grows to the next edge, then the screen's",
          a["width"] < rights[0] < rights[1] and
          screen["width"] - 10 < rights[1] <= screen["width"], rights)

    # a window that doesn't answer pings gets Openbox's dialog when closed,
    # which goes away when it answers again
    pid = p1.pid  # run.sh execs foot
    os.kill(pid, signal.SIGSTOP)
    try:
        inp(out, "key", "alt+F4")
        deadline = time.time() + 12
        while time.time() < deadline and len(windows(out)) < 3:
            time.sleep(0.5)
        w = windows(out)
        check("a window that doesn't respond gets the kill dialog",
              len(w) == 3 and
              "Not Responding" in window(out, a["id"])["title"], w)
    finally:
        os.kill(pid, signal.SIGCONT)
    w = wait_windows(out, 1)
    check("which goes when it responds, and it closes", len(w) == 1 and
          w[0]["id"] == b["id"], w)
    inp(out, "key", "alt+F4")
    wait_windows(out, 0)


def test_openbox_placement(out):
    """<owlbox><placement>openbox</placement>: Openbox's Smart placement,
    the middle of an empty screen, then corners"""
    rc = os.path.join(out, "rc.xml")
    orig = open(rc).read()
    with open(rc, "w") as f:
        f.write(orig.replace("<placement>cascade</placement>",
                             "<placement>openbox</placement>"))
    time.sleep(1.5)  # reloaded on change
    screen = outputs(out)[0]
    placed = [open_foot(out, n)[1] for n in (1, 2, 3)]
    with open(rc, "w") as f:
        f.write(orig)
    time.sleep(1.5)
    if None in placed:
        check("three foot windows map", False, windows(out))
    else:
        def corner(w):
            right = w["x"] + w["frame"][0] + w["width"] + w["frame"][2]
            bottom = w["y"] + w["frame"][1] + w["height"] + w["frame"][3]
            return (w["x"] == 0 or right == screen["width"]) and \
                (w["y"] == 0 or bottom == screen["height"])
        check("Openbox's placement puts the next windows in corners",
              not corner(placed[0]) and corner(placed[1]) and
              corner(placed[2]), placed)
    for n in (2, 1, 0):
        inp(out, "key", "alt+F4")
        wait_windows(out, n)


def test_rule_size(out):
    """A window with a size in the application rules is drawn at that size
    from the start"""
    rc = os.path.join(out, "rc.xml")
    orig = open(rc).read()
    with open(rc, "w") as f:
        f.write(orig.replace("<applications>", """<applications>
  <application class="rule-size"><size><width>640</width>
    <height>50%</height></size></application>"""))
    time.sleep(1.5)  # reloaded on change
    log = os.path.join(out, "rule-size.log")
    try:
        with open(log, "w") as f:
            p = subprocess.Popen(
                ["env", "WAYLAND_DEBUG=1", os.path.join(HERE, "run.sh"), out,
                 "foot", "-a", "rule-size", "-o", "resize-by-cells=no",
                 "sleep", "1000"], stdout=f, stderr=f)
        w = wait_windows(out, 1)
        time.sleep(0.5)
        sizes = re.findall(r"xdg_toplevel[#@]\d+\.configure\((\d+), (\d+)",
                           open(log).read())
        check("a rule's size is in the first configure, and stays",
              w and set(sizes) == {("640", str(w[0]["height"]))} and
              w[0]["width"] == 640 and 300 < w[0]["height"] <= 360,
              (sizes, w))
        p.terminate()
        p.wait(timeout=5)
        wait_windows(out, 0)
    finally:
        with open(rc, "w") as f:
            f.write(orig)
        time.sleep(1.5)


def test_start_states(out):
    """A window that starts maximized or fullscreen, by itself or by a rule,
    is drawn like that from the start, and chooses its own size later"""
    rc = os.path.join(out, "rc.xml")
    orig = open(rc).read()
    with open(rc, "w") as f:
        f.write(orig.replace("<applications>", """<applications>
  <application class="rule-max"><maximized>yes</maximized></application>"""))
    time.sleep(1.5)  # reloaded on change
    screen = outputs(out)[0]

    def start(*args):
        log = os.path.join(out, "start-states.log")
        with open(log, "w") as f:
            p = subprocess.Popen(
                ["env", "WAYLAND_DEBUG=1", os.path.join(HERE, "run.sh"), out,
                 *args], stdout=f, stderr=f)
        w = wait_windows(out, 1)
        time.sleep(0.5)
        # the sizes of its configures, and whether it was told the state
        states = re.findall(
            r"xdg_toplevel[#@]\d+\.configure\((\d+), (\d+), array\[(\d+)\]",
            open(log).read())
        return p, windows(out)[0] if w else None, \
            {(int(w), int(h), n != "0") for w, h, n in states}

    def stop(p):
        p.terminate()
        p.wait(timeout=5)
        wait_windows(out, 0)

    def own_size(w):
        """400x300, in the middle"""
        return not w["maximized"] and not w["fullscreen"] and \
            (w["width"], w["height"]) == (400, 300) and \
            abs(w["x"] + w["frame"][0] + 200 - screen["width"] / 2) <= 2

    foot = ["foot", "-w", "400x300", "-o", "resize-by-cells=no"]
    sleep = ["sleep", "1000"]
    toggle = '<action name="Toggle%s"/>'
    try:
        for name, args, state in (
                ("maximized", foot + ["-m"] + sleep, "maximized"),
                ("maximized by a rule", foot + ["-a", "rule-max"] + sleep,
                 "maximized"),
                ("fullscreen", foot + ["-F"] + sleep, "fullscreen"),
                ("maximized with its own titlebar",
                 [os.path.join(HERE, "gtk4-window.py"), "gtk4", "maximized"],
                 "maximized")):
            p, w, sizes = start(*args)
            check("a window that starts %s is told so before it draws" % name,
                  w and w[state] and
                  sizes == {(w["width"], w["height"], True)}, (sizes, w))
            action(out, toggle % (
                "Maximize" if state == "maximized" else "Fullscreen"))
            time.sleep(0.5)
            w = windows(out)[0]
            check("and restored, it chooses its size", own_size(w), w)
            stop(p)

        # out of fullscreen, a maximized window is told it's maximized again
        p, w, _ = start(*foot, "-m", *sleep)
        for state in ("Fullscreen", "Fullscreen"):
            action(out, toggle % state)
            time.sleep(0.5)
        full = windows(out)[0]
        action(out, toggle % "Maximize")
        time.sleep(0.5)
        w = windows(out)[0]
        check("maximized, fullscreen and back, it has its size",
              full["maximized"] and own_size(w), (full, w))
        stop(p)

        # one as high as the screen keeps the width it chose
        p, w, _ = start(*foot, "-m", *sleep)
        high = w["height"]
        stop(p)
        p, w, _ = start("foot", "-w", "400x%d" % high, "-o",
                        "resize-by-cells=no", "-m", *sleep)
        action(out, toggle % "Maximize")
        time.sleep(0.5)
        w = windows(out)[0]
        check("one as high as the screen has its width, and fits",
              w["width"] == 400 and high - 10 < w["height"] <= high,
              (high, w))
        stop(p)

        # one that is busy when it's restored answers later
        p, w, _ = start(*foot, "-m", *sleep)
        os.kill(p.pid, signal.SIGSTOP)  # foot, run.sh execs it
        action(out, toggle % "Maximize")
        time.sleep(0.6)
        busy = windows(out)[0]
        os.kill(p.pid, signal.SIGCONT)
        time.sleep(0.5)
        w = windows(out)[0]
        check("busy when restored, it has its size when it draws",
              busy["x"] <= 0 and own_size(w), (busy, w))
        stop(p)

        # out of being maximized with the mouse, and through a snap
        p, w, _ = start(*foot, "-m", *sleep)
        inp(out, "move", 300, 8, "down", "left", "drag", 400, 200, "sleep",
            300, "drag", 420, 220, "sleep", 200, "up", "left", "sleep", 300)
        w = windows(out)[0]
        check("dragged, it has its size under the pointer",
              (w["width"], w["height"]) == (400, 300) and
              w["x"] < 420 < w["x"] + 400 and w["y"] <= 220 < w["y"] + 26, w)
        stop(p)
        p, w, _ = start(*foot, "-m", *sleep)
        inp(out, "key", "super+Left", "sleep", 500)
        w = windows(out)[0]
        snapped = w["x"] == 0 and w["width"] < screen["width"] / 2
        inp(out, "key", "super+Down", "sleep", 500)
        w = windows(out)[0]
        check("snapped and unsnapped, it has its size",
              snapped and own_size(w), (snapped, w))
        stop(p)
    finally:
        with open(rc, "w") as f:
            f.write(orig)
        time.sleep(1.5)


def test_modifier_taps(out):
    """A tap of two modifiers (Ctrl+Super) runs in either order, and not
    with another key in between"""
    rc = os.path.join(out, "rc.xml")
    orig = open(rc).read()
    flag = os.path.join(out, "tapped")
    with open(rc, "w") as f:
        f.write(orig.replace("<keyboard>", """<keyboard>
  <keybind key="C-Super_L" tap="yes">
    <action name="Execute"><command>touch %s</command></action>
  </keybind>""" % flag, 1))
    time.sleep(1.5)  # reloaded on change

    def tapped(*keys):
        if os.path.exists(flag):
            os.remove(flag)
        inp(out, *keys)
        time.sleep(0.5)
        return os.path.exists(flag)
    check("Ctrl then Super taps", tapped(
        "keydown", "Control_L", "keydown", "Super_L", "keyup", "Super_L",
        "keyup", "Control_L"))
    check("Super then Ctrl taps", tapped(
        "keydown", "Super_L", "keydown", "Control_L", "keyup", "Control_L",
        "keyup", "Super_L"))
    check("a key in between isn't a tap", not tapped(
        "keydown", "Super_L", "keydown", "Control_L", "key", "F12",
        "keyup", "Control_L", "keyup", "Super_L"))
    with open(rc, "w") as f:
        f.write(orig)
    time.sleep(1.5)


def test_layout_switch(out):
    """grp:alt_shift_toggle switches layouts when Alt+Shift is tapped, and
    Alt+Shift+Tab is still a shortcut. owlbox-input makes its keymap as
    owlbox does for a real keyboard, from these variables."""
    env = dict(os.environ, XKB_DEFAULT_LAYOUT="us,il",
               XKB_DEFAULT_OPTIONS="grp:alt_shift_toggle")
    path = os.path.join(out, "keyboard.log")

    def layouts(*args):
        """Send input, and return the layouts the windows were told
        meanwhile, the last argument of wl_keyboard.modifiers"""
        start = os.path.getsize(path)
        inp(out, *args, "sleep", 300, env=env)
        with open(path, errors="replace") as f:
            f.seek(start)
            return [int(line.rsplit(",", 1)[1].split(")")[0]) for line in f
                    if "wl_keyboard" in line and ".modifiers(" in line]

    def changes(told):
        return [n for i, n in enumerate(told) if i == 0 or n != told[i - 1]]

    def focused():
        return [w["id"] for w in windows(out) if w["focused"]]

    feet = []
    with open(path, "a") as log:
        try:
            feet = [open_foot(out, n, log) for n in (1, 2, 3)]
            if not all(w for _, w in feet):
                check("three windows for switching layouts", False,
                      windows(out))
                return
            ids = [w["id"] for _, w in feet]
            for a, b in (("Alt_L", "Shift_L"), ("Shift_L", "Alt_L"),
                         ("Alt_R", "Shift_R")):
                held = layouts("keydown", a, "keydown", b)
                tapped = layouts("key", a + "+" + b)
                check("%s+%s switches the layout on its release" % (a, b),
                      1 not in held and 1 in tapped, (held, tapped))
            told = layouts("key", "alt+shift", "key", "alt+shift")
            check("a second tap switches back", changes(told) == [0, 1, 0],
                  told)
            # from the last window, backwards is the first one
            told = layouts("key", "alt+shift+Tab")
            check("Alt+Shift+Tab goes backwards and leaves the layout",
                  focused() == [ids[0]] and 1 not in told,
                  (focused(), ids, told))
            told = layouts("key", "shift+alt+Tab")
            check("Shift+Alt+Tab too",
                  focused() == [ids[1]] and 1 not in told,
                  (focused(), ids, told))
            # in the second layout, between two taps: forward and back again
            # is the same window, twice forward is the third
            told = layouts("key", "alt+shift", "keydown", "Alt_L",
                           "key", "Tab", "key", "shift+Tab",
                           "keyup", "Alt_L", "sleep", 300, "key", "alt+shift")
            check("Shift turns Alt-Tab around in the second layout",
                  focused() == [ids[1]] and changes(told) == [0, 1, 0],
                  (focused(), ids, told))
        finally:
            for p, _ in feet:
                p.terminate()
            wait_windows(out, 0)


def test_ime(out):
    """An input method (fcitx5) types into foot, through text-input-v3 and
    input-method-v2, and its candidates show below the text cursor"""
    if not shutil.which("fcitx5") or not shutil.which("dbus-daemon"):
        print("skip input method tests, no fcitx5 or dbus-daemon")
        return
    o = os.path.join(out, "ime")
    os.makedirs(os.path.join(o, "fcitx5"))
    with open(os.path.join(o, "fcitx5", "profile"), "w") as f:
        f.write("[Groups/0]\nName=Default\nDefault Layout=us\n"
                "DefaultIM=keyboard-us\n\n[Groups/0/Items/0]\n"
                "Name=keyboard-us\nLayout=\n\n[GroupOrder]\n0=Default\n")
    # its own bus, so it isn't on the session's
    bus = subprocess.run(["dbus-daemon", "--session", "--fork",
                          "--print-address=1", "--print-pid=1"],
                         capture_output=True, text=True,
                         check=True).stdout.split()
    env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS=bus[0],
               XDG_CONFIG_HOME=o)
    log = open(os.path.join(out, "fcitx5.log"), "w")
    im = subprocess.Popen([os.path.join(HERE, "run.sh"), out, "fcitx5",
                           "--disable=all", "--enable=wayland,waylandim,"
                           "keyboard,unicode,classicui"],
                          env=env, stdout=log, stderr=subprocess.STDOUT)
    text = os.path.join(o, "typed")
    try:
        deadline = time.time() + 8
        owlog = os.path.join(out, "owlbox.log")
        while time.time() < deadline and \
                "An input method started" not in open(owlog).read():
            time.sleep(0.2)
        subprocess.Popen([os.path.join(HERE, "run.sh"), out, "foot", "sh",
                          "-c", "cat > " + text],
                         stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
        w = wait_windows(out, 1)
        if not w:
            check("foot maps", False)
            return
        w = w[0]
        inp(out, "type", "ab ", "sleep", "300", "key", "ctrl+shift+u",
            "sleep", "300", "type", "5d0", "key", "Return", "sleep", "300")
        # below the text cursor
        x = w["x"] + w["frame"][0] + 60
        y = w["y"] + w["frame"][1] + 50
        before = pixel(out, x, y)
        inp(out, "key", "ctrl+alt+shift+u", "sleep", "300", "type", "alpha",
            "sleep", "500")
        shown = pixel(out, x, y)
        check("the input method's candidates show below the text cursor",
              shown != before, (before, shown))
        inp(out, "key", "Escape", "sleep", "300",
            "key", "Return", "key", "ctrl+d")
        wait_windows(out, 0)
        typed = open(text).read() if os.path.exists(text) else None
        check("the input method types into foot", typed == "ab א\n",
              repr(typed))
    finally:
        im.terminate()
        im.wait()
        os.kill(int(bus[1]), signal.SIGTERM)
        log.close()


def test_x11(out):
    if not os.path.exists(os.path.join(out, "xdisplay")):
        print("skip X applications: no Xwayland")
        return
    for cmd in (["xterm"], ["xeyes"]):
        if shutil.which(cmd[0]):
            break
    else:
        print("skip X applications: no xterm or xeyes")
        return
    subprocess.Popen([os.path.join(HERE, "run.sh"), out, *cmd],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    w = wait_windows(out, 1, timeout=10)
    check("X application maps", len(w) == 1, w)
    if not w:
        return
    w0 = w[0]
    x, y = title_point(w0)
    inp(out, "move", x, y, "down", "left", "drag", x + 50, y + 40,
        "up", "left", "sleep", 300)
    w = windows(out)[0]
    check("X window moves", (w["x"], w["y"]) ==
          (w0["x"] + 50, w0["y"] + 40), w)
    inp(out, "key", "alt+F4")
    w = wait_windows(out, 0)
    check("X window closes", len(w) == 0, w)


TESTS = [
    test_xdg,
    test_remove_desktop,
    test_desktop_names,
    test_reload_recovery,
    test_output_defaults,
    test_scale,
    test_window_capture,
    test_ipc_stuck,
    test_open_files,
    test_busy_client,
    test_lock,
    test_lock_keyboard,
    test_failed_frames,
    test_nested_exit,
    test_gpu_reset,
    test_touchpad,
    test_touch,
    test_idle,
    test_idle_dbus,
    test_panels,
    test_opened_from_panel,
    test_bars,
    test_stacked_outputs,
    test_pipe_menu,
    test_menus,
    test_report,
    test_report_configs,
    test_screenshot,
    test_edit_config,
    test_client_move,
    test_client_window_menu,
    test_focus_stealing,
    test_focus_stealing_moved,
    test_focus_x11_user_time,
    test_share_menu_press,
    test_openbox,
    test_openbox_placement,
    test_rule_size,
    test_start_states,
    test_modifier_taps,
    test_layout_switch,
    test_ime,
    test_x11,
]


def main():
    keep = "--keep" in sys.argv
    tests = TESTS
    chosen = [a for a in sys.argv[1:] if a != "--keep"]
    if chosen:
        by_name = {t.__name__: t for t in TESTS}
        unknown = [n for n in chosen if "test_" + n not in by_name and
                   n not in by_name]
        if unknown:
            print("no test %s, the tests are: %s" %
                  (", ".join(unknown),
                   " ".join(t.__name__[5:] for t in TESTS)), file=sys.stderr)
            return 2
        tests = [by_name.get("test_" + n) or by_name[n] for n in chosen]
    out = tempfile.mkdtemp(prefix="owlbox-smoke-")
    # Super's launcher does nothing, so the tests don't depend on one
    env = dict(os.environ, OWLBOX=OWLBOX, OWLBOX_LAUNCHER="true")
    # the default configuration, with the default menu
    rc = open(os.path.join(ROOT, "data", "rc.xml")).read()
    rc = rc.replace("<file>menu.xml</file>", "<file>%s</file>" %
                    os.path.join(ROOT, "data", "menu.xml"))
    with open(os.path.join(out, "rc.xml"), "w") as f:
        f.write(rc)
    subprocess.run([os.path.join(HERE, "headless.sh"), out,
                    "--config-file", os.path.join(out, "rc.xml"),
                    *os.environ.get("OWLBOX_ARGS", "").split()],
                   env=env, check=True)
    pid = int(open(os.path.join(out, "pid")).read())
    try:
        for test in tests:
            test(out)
        try:
            os.kill(pid, 0)
            alive = True
        except OSError:
            alive = False
        check("owlbox is still running", alive)
    finally:
        subprocess.run([os.path.join(HERE, "stop.sh"), out])
        log = open(os.path.join(out, "owlbox.log"), errors="replace").read()
        bad = [l for l in log.splitlines() if "CRITICAL" in l]
        check("no critical messages in the log", not bad, bad[:3])
        # reports of a build with -Db_sanitize=address,undefined, the
        # leaks' at exit
        bad = [l for l in log.splitlines()
               if "Sanitizer" in l and "ERROR" in l or "runtime error:" in l]
        check("no sanitizer reports in the log", not bad, bad[:3])
        if keep or failures:
            print("output in", out)
        else:
            shutil.rmtree(out, ignore_errors=True)
    print("%d failed" % len(failures) if failures else "all passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
