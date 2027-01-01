#!/usr/bin/env python3
"""Tests of owlbox-settings: its rc.xml editing, and its window.

    tests/settings_test.py
"""

import difflib
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "settings"))

from owlbox_settings.rcxml import RcXml, SaveConflict  # noqa: E402
from owlbox_settings.keybinds import (KeyBindings, key_label,  # noqa: E402
                                    tap_from_keys)

failures = []


def check(name, cond, detail=""):
    print(("ok   " if cond else "FAIL ") + name +
          ("" if cond else "  " + str(detail)))
    if not cond:
        failures.append(name)


def main():
    tmp = tempfile.mkdtemp(prefix="owlbox-settings-test-")
    path = os.path.join(tmp, "rc.xml")
    shutil.copy(os.path.join(ROOT, "data", "rc.xml"), path)
    original = open(path).read()

    rc = RcXml(path)
    check("reads the default theme", rc.get("theme/name") == "Moonrise")
    check("reads an owlbox setting", rc.get_int("owlbox/keyboard/repeatRate") == 25)
    check("reads an attribute path",
          rc.get("theme/font[place=ActiveWindow]/size") == "8",
          rc.get("theme/font[place=ActiveWindow]/size"))

    rc.set("theme/name", "Onyx")
    rc.set("owlbox/keyboard/layout", "us,il")
    rc.set_bool("focus/followMouse", True)
    rc.set("desktops/names/name", "Work")
    kb = KeyBindings(rc)
    n = len(kb.bindings())
    kb.add("W-Return", "Execute", "foot")
    we = kb.find("W-e")
    we.set_action("Execute", "thunar")
    left = kb.find("C-A-Left")
    left.key = "W-C-Left"
    left.set_action("GoToDesktop", "left")
    kb.remove(kb.find("W-d"))
    rc.save()

    text = open(path).read()
    rc2 = RcXml(path)
    kb2 = KeyBindings(rc2)
    check("values are saved", rc2.get("theme/name") == "Onyx" and
          rc2.get("owlbox/keyboard/layout") == "us,il" and
          rc2.get_bool("focus/followMouse"))
    check("bindings are added and removed", len(kb2.bindings()) == n and
          kb2.find("W-Return") and not kb2.find("W-d"))
    check("a new binding is indented like the others",
          '  <keybind key="W-Return">\n    <action name="Execute">'
          '<command>foot</command></action>\n  </keybind>' in text,
          text[text.find('W-Return') - 20:text.find('W-Return') + 120])
    check("editing an option keeps the action's other options",
          '<keybind key="W-C-Left">\n    <action name="GoToDesktop">'
          '<to>left</to><wrap>no</wrap></action>' in text)
    check("an edited command is changed", kb2.find("W-e").option() == "thunar")
    check("comments are kept", text.count("<!--") == original.count("<!--"),
          (text.count("<!--"), original.count("<!--")))
    check("the default namespace is kept",
          'xmlns="http://openbox.org/3.4/rc"' in text and "ns0:" not in text)
    check("key labels", key_label("W-A-Left") == "Super+Alt+Left" and
          key_label("C-A-d") == "Ctrl+Alt+D", key_label("C-A-d"))
    check("descriptions", kb2.find("W-Return").description() ==
          "Run a command: foot", kb2.find("W-Return").description())
    check("Alt-Tab with finalactions is editable",
          kb2.find("A-Tab").is_simple())
    rc4 = RcXml(path)
    kb4 = KeyBindings(rc4)
    kb4.add("Super_R", "TogglePanels", "fuzzel")
    rc4.save()
    b = KeyBindings(RcXml(path)).find("Super_R")
    check("a modifier alone is bound as a tap",
          b is not None and b.elem.get("tap") == "yes" and
          b.option() == "fuzzel" and key_label("Super_R") == "Right Super (tap)",
          b.elem.attrib if b is not None else None)
    check("modifiers together are a tap",
          tap_from_keys(["Control_L", "Super_L"]) == "C-Super_L" and
          tap_from_keys(["Super_L", "Alt_L"]) == "W-Alt_L" and
          key_label("C-Super_L") == "Ctrl+Super (tap)",
          (tap_from_keys(["Control_L", "Super_L"]), key_label("C-Super_L")))
    check("media key labels", key_label("XF86AudioMute") == "Mute" and
          key_label("S-Print") == "Shift+Print Screen",
          key_label("S-Print"))

    for encoding in ("utf-8-sig", "iso-8859-1", "utf-16"):
        declared = "UTF-8" if encoding == "utf-8-sig" else encoding
        marked = os.path.join(tmp, encoding + ".xml")
        note = "<!-- café <openbox_config> -->"
        with open(marked, "w", encoding=encoding) as f:
            f.write('<?xml version="1.0" encoding="%s"?>\n%s\n'
                    '<openbox_config/>' % (declared, note))
        editor = RcXml(marked)
        editor.set("theme/name", "Bear2")
        editor.save()
        saved = open(marked, encoding="utf-8").read()
        check("one XML declaration and the full comment from " + encoding,
              saved.count("<?xml ") == 1 and note in saved and
              RcXml(marked).get("theme/name") == "Bear2")

    plain = os.path.join(tmp, "plain.xml")
    with open(plain, "w") as f:
        f.write("<openbox_config><desktops><number>6</number></desktops>"
                "</openbox_config>")
    editor = RcXml(plain)
    check("reads unnamespaced desktops", editor.get_int("desktops/number") == 6)
    editor.set("desktops/number", "3")
    editor.set("theme/name", "Onyx")
    editor.save()
    text = open(plain).read()
    check("keeps the plain namespace and one desktops section",
          "xmlns" not in text and text.count("<desktops>") == 1 and
          RcXml(plain).get_int("desktops/number") == 3 and
          RcXml(plain).get("theme/name") == "Onyx")

    editor = RcXml(path)
    other = RcXml(path)
    other.set("theme/name", "Clearlooks")
    other.save()
    editor.set("owlbox/keyboard/repeatRate", "33")
    editor.save()
    merged = RcXml(path)
    check("an independent external edit survives a save",
          merged.get("theme/name") == "Clearlooks" and
          merged.get("owlbox/keyboard/repeatRate") == "33")
    editor.set("theme/name", "Bear2")
    previous = os.stat(path).st_ino
    for rate in (33, 34, 35):
        editor.set("owlbox/keyboard/repeatRate", str(rate))
        try:
            editor.save()
        except SaveConflict as e:
            disk = RcXml(path)
            check("a theme conflict protects the file and allows rate %d" % rate,
                  e.paths == ["theme/name"] and e.written == (rate != 33) and
                  (rate != 33 or os.stat(path).st_ino == previous) and
                  disk.get("theme/name") == "Clearlooks" and
                  disk.get_int("owlbox/keyboard/repeatRate") == rate)
        else:
            check("a conflicting save warns", False)
    editor.set("theme/name", "Clearlooks")
    editor.save()
    check("choosing the external value resolves the conflict",
          RcXml(path).get("theme/name") == "Clearlooks")
    merged.set("theme/name", "Onyx")
    merged.save()

    # an older rc.xml, without some of owlbox's default bindings, gets them
    # from the system's (XDG_CONFIG_DIRS)
    sysdir = os.path.join(tmp, "sys")
    os.makedirs(os.path.join(sysdir, "owlbox"))
    shutil.copy(os.path.join(ROOT, "data", "rc.xml"),
                os.path.join(sysdir, "owlbox", "rc.xml"))
    os.environ["XDG_CONFIG_DIRS"] = sysdir
    old = os.path.join(tmp, "old.xml")
    shutil.copy(os.path.join(ROOT, "data", "rc.xml"), old)
    rc3 = RcXml(old)
    kb3 = KeyBindings(rc3)
    for key in ("Print", "XF86AudioMute"):
        kb3.remove(kb3.find(key))
    kb3.find("W-e").set_action("Execute", "thunar")
    rc3.save()
    rc3 = RcXml(old)
    kb3 = KeyBindings(rc3)
    missing = [b.key for b in kb3.missing_defaults()]
    check("missing default bindings are found",
          missing == ["XF86AudioMute", "Print"], missing)
    for b in kb3.missing_defaults():
        kb3.add_copy(b)
    rc3.save()
    kb3 = KeyBindings(RcXml(old))
    check("and added, keeping the user's own",
          kb3.find("Print") is not None and not kb3.missing_defaults() and
          kb3.find("W-e").option() == "thunar")
    check("an added binding is written like the others",
          '\n  <keybind key="Print">\n    <action name="Execute">' in
          open(old).read())
    del os.environ["XDG_CONFIG_DIRS"]

    # the look of applications, with GSettings in a file of its own
    cfg = os.path.join(tmp, "config")
    os.makedirs(os.path.join(cfg, "gtk-3.0"))
    os.makedirs(os.path.join(cfg, "qt6ct"))
    with open(os.path.join(cfg, "gtk-3.0", "settings.ini"), "w") as f:
        f.write("# mine\n[Settings]\ngtk-enable-animations=false\n")
    with open(os.path.join(cfg, "qt6ct", "qt6ct.conf"), "w") as f:
        f.write("[Appearance]\nstyle=Fusion\n\n[Fonts]\nfixed=x\n")
    r = subprocess.run([sys.executable, __file__, "--desktop"],
                       env=dict(os.environ, XDG_CONFIG_HOME=cfg,
                                GSETTINGS_BACKEND="keyfile"),
                       capture_output=True, text=True)
    check("the look of applications is read back",
          r.stdout.split("\n")[0] == "WhiteSur-Dark Papirus 32 prefer-dark",
          r.stdout + r.stderr)
    check("title bars are like owlbox's", r.stdout.split("\n")[1:3] ==
          ["icon:minimize,maximize,close toggle-maximize lower menu",
           "close,maximize:minimize,icon minimize none none"], r.stdout + r.stderr)
    ini = open(os.path.join(cfg, "gtk-3.0", "settings.ini")).read()
    check("and written for applications on X", "# mine" in ini and
          "gtk-enable-animations=false" in ini and
          "gtk-theme-name=WhiteSur-Dark" in ini and
          "gtk-application-prefer-dark-theme=true" in ini and
          "gtk-decoration-layout=close,maximize:minimize,icon" in ini and
          "gtk-titlebar-double-click=minimize" in ini, ini)
    qt = open(os.path.join(cfg, "qt6ct", "qt6ct.conf")).read()
    check("and the icon theme for Qt", qt ==
          "[Appearance]\nstyle=Fusion\nicon_theme=Papirus\n\n"
          "[Fonts]\nfixed=x\n", qt)

    check_merge(tmp)
    check_rename(tmp)
    check_autostart(tmp)
    check_brightness(tmp)
    check_sound(tmp)
    check_other(tmp)
    check_defaults(tmp)

    # owlbox reads the result without complaints
    owlbox = os.path.join(ROOT, "build", "owlbox")
    out = os.path.join(tmp, "run")
    subprocess.run([os.path.join(HERE, "headless.sh"), out,
                    "--config-file", path], env=dict(os.environ, OWLBOX=owlbox),
                   check=True)
    subprocess.run(["sleep", "1"])
    log = open(os.path.join(out, "owlbox.log"), errors="replace").read()
    check("owlbox loads it", "Loaded config file " + path in log and
          "syntax error" not in log.lower())
    r = subprocess.run([os.path.join(HERE, "run.sh"), out, owlbox, "--msg",
                        "outputs"], capture_output=True, text=True, timeout=10)
    check("the current monitor, for the brightness keys",
          r.stdout.count('"current":true') == 1, r.stdout)

    # owlbox Settings' window, in that owlbox, builds and shows every page
    cfg = os.path.join(tmp, "window-config")
    os.makedirs(cfg)
    data = os.path.join(tmp, "data")
    preview = os.path.join(data, "owlbox", "themes", "Preview test")
    os.makedirs(os.path.dirname(preview))
    os.symlink(os.path.join(ROOT, "data", "themes", "Moonrise Light"), preview)
    r = subprocess.run([os.path.join(HERE, "run.sh"), out, sys.executable,
                        __file__, "--window", path],
                       env=dict(os.environ, XDG_CONFIG_HOME=cfg,
                                XDG_DATA_DIRS=data + ":/usr/local/share:/usr/share",
                                XDG_CACHE_HOME=os.path.join(tmp, "cache"),
                                GSETTINGS_BACKEND="keyfile",
                                PATH=os.path.dirname(owlbox) + os.pathsep +
                                os.environ["PATH"]),
                       capture_output=True, text=True, timeout=60)
    subprocess.run([os.path.join(HERE, "stop.sh"), out])
    check("the window shows every page", r.stdout.strip() ==
          "pages: theme appearance windows desktops panels displays sound "
          "keyboard mouse keys applications defaults autostart other\n"
          "the panels key keeps its launcher: owlbox-launcher" and
          "Traceback" not in r.stderr,
          r.stdout + r.stderr[-2000:])

    saved = os.path.join(cfg, "owlbox", "rc.xml")
    check("closing immediately saves the last edit",
          os.path.isfile(saved) and
          RcXml(saved).get_int("owlbox/keyboard/repeatRate") == 38)

    if not failures:
        shutil.rmtree(tmp, ignore_errors=True)
    else:
        print("output in", tmp)
    print("%d failed" % len(failures) if failures else "all passed")
    return 1 if failures else 0


def check_rename(tmp):
    """data/migrate-owbox copies the settings of owbox, owlbox's name until
    0.9.0"""
    def tree(top):
        """Every path with its contents, or where it links to"""
        found = {}
        for d, dirs, files in os.walk(top):
            for name in dirs + files:
                path = os.path.join(d, name)
                if os.path.islink(path):
                    found[os.path.relpath(path, top)] = os.readlink(path)
                elif os.path.isfile(path):
                    with open(path, "rb") as f:
                        found[os.path.relpath(path, top)] = \
                            (f.read(), os.stat(path).st_mode)
        return found

    def migrate(config, **env):
        return subprocess.run(
            ["sh", os.path.join(ROOT, "data", "migrate-owbox")],
            capture_output=True, text=True,
            env=dict(os.environ, XDG_CONFIG_HOME=config, **env))

    def write(path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="latin-1") as f:
            f.write(text)

    config = os.path.join(tmp, "rename it")
    old, new = os.path.join(config, "owbox"), os.path.join(config, "owlbox")
    kept = """<!-- caf\xe9 FlowBox, my-owbox --><theme><name>owbox</name></theme>
<application name="owbox" title="owbox-volume-notes"/>
<command>~/bin/owbox-volume up</command>
<command>/home/me/bin/owbox-terminal</command>
<command>~/src/owbox/run.sh owbox-volumes xowbox-volume</command>
<command>notify-send owbox ready; cat ~/owbox/notes ~/.config/owbox-old/x</command>
<owboxes/><menu id="owbox-menu"/>
"""
    changed = """<owbox><scale>1.5</scale></owbox><owbox/>
<command>owbox-volume up</command><launcher>owbox-launcher</launcher>
<command>/usr/bin/owbox-screenshot area</command>
<command>sh -c "owbox-volume up;owbox-brightness up" owbox-volume owbox-volume</command>
<command>owbox --reconfigure; owbox  --msg windows</command>
<command>xdg-open ~/.config/owbox/rc.xml</command>
<command>cat /etc/xdg/owbox/rc.xml /usr/share/owbox/themes</command>
"""
    # kept elsewhere and linked, as with dotfiles in git
    linked = os.path.join(tmp, "dotfiles", "rc.xml")
    write(linked, kept + changed)
    write(old + "/rc.xml.new", "the user's own owbox-volume file")
    write(old + "/scripts/mine.sh", "owbox-volume up\n")
    write(old + "/autostart", "owbox-terminal &\n~/bin/owbox-volume\n")
    os.chmod(old + "/autostart", 0o500)
    write(old + "/environment", "export OWBOX_LAUNCHER=rofi MY_OWBOX_SOCK=1\n"
          ". $XDG_CONFIG_HOME/owbox/more\n")
    write(old + "/owbox-settings.ini",
          "[Applications]\nTitleBarsFollowOwbox=false\n")
    os.symlink(linked, old + "/rc.xml")
    os.symlink("nowhere", old + "/dangling")
    before, dotfile = tree(config), open(linked, "rb").read()

    # a failure in the middle leaves nothing, and the settings as they were
    write(config + "-bin/sed", "#!/bin/sh\nexit 1\n")
    os.chmod(config + "-bin/sed", 0o755)
    r = migrate(config, PATH=config + "-bin:" + os.environ["PATH"])
    check("a failed copy of owbox's settings leaves everything alone",
          r.returncode != 0 and "unable to copy" in r.stderr and
          tree(config) == before and os.listdir(config) == ["owbox"],
          r.stderr)

    r = migrate(config)
    after = {k[len("owlbox/"):]: v for k, v in tree(config).items()
             if k.startswith("owlbox/")}
    check("owbox's settings are copied, and stay as they were",
          r.returncode == 0 and not r.stderr and
          sorted(os.listdir(config)) == ["owbox", "owlbox"] and
          {k: v for k, v in tree(config).items()
           if k.startswith("owbox/")} == before and
          open(linked, "rb").read() == dotfile, r.stderr)
    text = after["rc.xml"][0].decode("latin-1")
    expected = kept + changed.replace("owbox", "owlbox")
    check("only the names owbox defined change", text == expected,
          "\n".join(difflib.unified_diff(expected.split("\n"),
                                         text.split("\n"), lineterm="")))
    check("also in the other files, with their permissions",
          after["autostart"] == (b"owlbox-terminal &\n~/bin/owbox-volume\n",
                                 before["owbox/autostart"][1] | 0o200) and
          after["environment"][0] ==
          b"export OWLBOX_LAUNCHER=rofi MY_OWBOX_SOCK=1\n"
          b". $XDG_CONFIG_HOME/owlbox/more\n" and
          after["owlbox-settings.ini"][0] ==
          b"[Applications]\nTitleBarsFollowOwlbox=false\n" and
          "owbox-settings.ini" not in after, str(after))
    check("and the user's own files are copied as they are",
          all(after[f] == before["owbox/" + f] for f in
              ("rc.xml.new", "scripts/mine.sh", "dangling")), str(after))

    write(new + "/rc.xml", "mine")
    before = tree(config)
    r = migrate(config)
    check("owlbox's own settings are never replaced",
          r.returncode == 0 and not r.stderr and tree(config) == before)


def check_merge(tmp):
    path = os.path.join(tmp, "merge.xml")

    def start(contents):
        with open(path, "w") as f:
            f.write("<openbox_config>" + contents + "</openbox_config>")
        return RcXml(path), RcXml(path)

    def conflict(editor, paths, written):
        try:
            editor.save()
        except SaveConflict as e:
            return e.paths == paths and e.written == written
        return False

    theme = "<theme><name>Onyx</name></theme>"
    editor, other = start(theme)
    other.set("theme/name", "Bear2")
    other.save()
    editor.set("owlbox/keyboard/layout", "us")
    editor.save()
    disk = RcXml(path)
    check("the first owlbox setting merges with an external theme change",
          disk.get("theme/name") == "Bear2" and
          disk.get("owlbox/keyboard/layout") == "us")

    editor, other = start(theme)
    other.set("owlbox/keyboard/layout", "il")
    other.save()
    editor.set("owlbox/keyboard/repeatRate", "32")
    editor.save()
    editor.set("owlbox/keyboard/repeatRate", "33")
    editor.save()
    disk = RcXml(path)
    check("two editors can add settings in the same new section",
          disk.get("owlbox/keyboard/layout") == "il" and
          disk.get_int("owlbox/keyboard/repeatRate") == 33 and
          open(path).read().count("<keyboard>") == 1)

    editor, other = start(theme + "<desktops><number>3</number></desktops>")
    other.unset("desktops/number")
    other.save()
    editor.set("desktops/number", "5")
    editor.set("owlbox/scale", "1.2")
    check("a deletion conflicts with an edit but allows another addition",
          conflict(editor, ["desktops/number"], True) and
          RcXml(path).get("desktops/number") is None and
          RcXml(path).get("owlbox/scale") == "1.2")
    check("retrying a deletion conflict leaves the file alone",
          conflict(editor, ["desktops/number"], False))

    editor, other = start(theme + "<desktops><number>3</number></desktops>")
    other.set("theme/name", "Bear2")
    other.save()
    editor.unset("desktops/number")
    editor.save()
    check("a local deletion merges with another editor's change",
          RcXml(path).get("desktops/number") is None and
          RcXml(path).get("theme/name") == "Bear2")

    editor, other = start('<keyboard><keybind key="W-a"><action name="Exit"/>'
                          '</keybind></keyboard>')
    KeyBindings(other).add("W-b", "Execute", "foot")
    other.save()
    KeyBindings(editor).add("W-c", "Execute", "thunar")
    editor.save()
    keys = KeyBindings(RcXml(path))
    check("independent bindings keep their keys and actions",
          keys.find("W-b").option() == "foot" and
          keys.find("W-c").option() == "thunar")

    editor, other = RcXml(path), RcXml(path)
    KeyBindings(other).add("W-d", "Exit")
    other.save()
    KeyBindings(editor).add("W-d", "Execute", "foot")
    check("different actions added for one key are never combined",
          conflict(editor, ["keyboard/keybind[key=W-d]"], False) and
          len(KeyBindings(RcXml(path)).find("W-d").actions()) == 1)

    editor, other = RcXml(path), RcXml(path)
    KeyBindings(other).find("W-b").set_action("Execute", "xterm")
    other.save()
    KeyBindings(editor).find("W-b").key = "W-e"
    check("a conflicting rename cannot create half a binding change",
          conflict(editor, ["keyboard/keybind"], False) and
          KeyBindings(RcXml(path)).find("W-e") is None and
          KeyBindings(RcXml(path)).find("W-b").option() == "xterm")


BRIGHTNESSCTL = r"""#!/bin/sh
# brightnessctl -m -d DEV info | brightnessctl -m -d DEV --min-value=1 set X
while [ $# -gt 0 ]; do
    case $1 in
        -d) dev=$2; shift ;;
        -m|-q|--min-value=*) ;;
        *) break ;;
    esac
    shift
done
echo "$dev $*" >> "$OWLBOX_TEST_ROOT/calls"
b=$OWLBOX_TEST_ROOT/sys/class/backlight/${dev:?}
max=$(cat "$b/max_brightness") cur=$(cat "$b/brightness")
case $1 in
    set) case $2 in
             *%+) cur=$((cur + ${2%%%*} * max / 100)) ;;
             *%-) cur=$((cur - ${2%%%*} * max / 100)) ;;
             *%) cur=$((${2%\%} * max / 100)) ;;
         esac
         [ $cur -lt 1 ] && cur=1
         [ $cur -gt $max ] && cur=$max
         echo $cur > "$b/brightness" ;;
esac
echo "$dev,backlight,$cur,$((cur * 100 / max))%,$max"
"""

DDCUTIL = r"""#!/bin/sh
# ddcutil detect --terse | --bus N getvcp 10 --brief | --bus N setvcp 10 V
echo "ddcutil $*" >> "$OWLBOX_TEST_ROOT/calls"
case $1 in
    detect) cat "$OWLBOX_TEST_ROOT/detect"; exit ;;
    --bus) f=$OWLBOX_TEST_ROOT/vcp-$2 ;;
esac
[ -e "$f" ] || { echo "Bus cannot be used for DDC/CI communication."; exit 1; }
case $* in
    *getvcp*) echo "VCP 10 C $(cat "$f") 200" ;;
    *setvcp*) for v; do :; done; echo "$v" > "$f" ;;
esac
"""

DETECT = """Display 1
   I2C bus:          /dev/i2c-4
   DRM connector:    card0-DP-1
   Monitor:          AAA:One:1

Invalid display
   I2C bus:          /dev/i2c-5
   DRM connector:    card0-HDMI-A-1
   Monitor:          BBB:Two:2

"""


def check_brightness(tmp):
    """owlbox-brightness, on a fake /sys with laptops' backlight devices and
    monitors over DDC/CI"""
    root = os.path.join(tmp, "brightness")
    sysfs = os.path.join(root, "sys")
    bindir = os.path.join(root, "bin")
    run = os.path.join(root, "run")
    for d in (bindir, run, os.path.join(root, "dev")):
        os.makedirs(d)
    for name, text in (("brightnessctl", BRIGHTNESSCTL),
                       ("ddcutil", DDCUTIL),
                       # the real one would start a notification daemon on
                       # the test's bus, shown in the user's session
                       ("notify-send", "#!/bin/sh\necho 42\n"),
                       ("owlbox", "#!/bin/sh\necho '{\"name\":\"DP-1\","
                        "\"current\":false}'\necho '{\"name\":\"eDP-1\","
                        "\"current\":true}'\n")):
        with open(os.path.join(bindir, name), "w") as f:
            f.write(text)
        os.chmod(os.path.join(bindir, name), 0o755)
    open(os.path.join(root, "detect"), "w").write(DETECT)
    open(os.path.join(root, "vcp-4"), "w").write("100\n")
    open(os.path.join(root, "dev", "i2c-4"), "w").close()
    drm = os.path.join(sysfs, "devices", "pci0000:00", "0000:00:02.0")
    for conn in ("card0-eDP-1", "card0-DP-1", "card0-HDMI-A-1"):
        os.makedirs(os.path.join(drm, "drm", "card0", conn))
        os.makedirs(os.path.join(sysfs, "class", "drm"), exist_ok=True)
        os.symlink(os.path.join(drm, "drm", "card0", conn),
                   os.path.join(sysfs, "class", "drm", conn))
        open(os.path.join(drm, "drm", "card0", conn, "edid"), "w").close()

    def backlight(name, kind, parent, cur=50, max=100):
        d = os.path.join(parent, "backlight", name)
        os.makedirs(d)
        os.symlink(parent, os.path.join(d, "device"))
        for k, v in (("type", kind), ("brightness", cur),
                     ("max_brightness", max)):
            open(os.path.join(d, k), "w").write("%s\n" % v)
        os.makedirs(os.path.join(sysfs, "class", "backlight"),
                    exist_ok=True)
        os.symlink(d, os.path.join(sysfs, "class", "backlight", name))
        return d

    def remove(name):
        link = os.path.join(sysfs, "class", "backlight", name)
        shutil.rmtree(os.path.realpath(link))
        os.unlink(link)

    env = dict(os.environ, OWLBOX_TEST_ROOT=root, XDG_RUNTIME_DIR=run,
               PATH=bindir + os.pathsep + os.environ["PATH"])
    script = os.path.join(ROOT, "data", "owlbox-brightness")

    def brightness(*args, path=None):
        if os.path.exists(os.path.join(root, "calls")):
            os.unlink(os.path.join(root, "calls"))
        r = subprocess.run([script] + list(args), capture_output=True,
                           text=True, env=dict(env, PATH=path or env["PATH"]),
                           timeout=30)
        calls = open(os.path.join(root, "calls")).read() \
            if os.path.exists(os.path.join(root, "calls")) else ""
        return r.returncode, r.stdout.strip(), calls

    # a laptop whose screen's backlight device is linked to the connector,
    # and the firmware's that isn't
    backlight("acpi_video0", "firmware", os.path.join(sysfs, "devices",
                                                      "LNXVIDEO:00"))
    backlight("intel_backlight", "raw",
              os.path.join(drm, "drm", "card0", "card0-eDP-1"), 300, 600)
    r = brightness("get", "eDP-1")
    check("a laptop's screen uses its connector's backlight",
          r[:2] == (0, "50") and r[2].startswith("intel_backlight "), r)
    ctl = os.path.join(bindir, "brightnessctl")
    for problem, command in (("device failure", "echo x,y,1,50%,2; exit 1"),
                             ("empty response", "exit 0"),
                             ("invalid percentage", "echo x,y,1,150%,2")):
        with open(ctl, "w") as f:
            f.write("#!/bin/sh\n" + command + "\n")
        check("brightness rejects " + problem,
              brightness("get", "eDP-1")[0] == 1 and
              brightness("set", "eDP-1", "25")[0] == 1)
    with open(ctl, "w") as f:
        f.write(BRIGHTNESSCTL)
    r = brightness("up")
    check("the keys change the current monitor",
          r[0] == 0 and r[2] == "intel_backlight set 5%+\n", r)
    # only these in PATH, so that notify-send can be absent
    for tool in ("cat", "readlink", "awk", "mv"):
        os.symlink(shutil.which(tool), os.path.join(bindir, tool))
    notify = os.path.join(bindir, "notify-send")
    os.unlink(notify)
    for service, status in (("absent", None), ("unavailable", 1), ("ready", 0)):
        if status is not None:
            with open(notify, "w") as f:
                f.write("#!/bin/sh\necho 42\nexit %d\n" % status)
            os.chmod(notify, 0o755)
        r = brightness("down", "eDP-1", path=bindir)
        check("brightness works with notifications " + service,
              r[0] == 0 and r[2] == "intel_backlight set 5%-\n", r)
    check("the notification ID is saved on success",
          open(os.path.join(run, "owlbox-brightness.id")).read().strip() == "42")
    remove("intel_backlight")
    backlight("nvidia_0", "raw", drm)
    r = brightness("get", "eDP-1")
    check("else firmware's before a GPU's that isn't linked",
          r[0] == 0 and r[2].startswith("acpi_video0 "), r)
    remove("acpi_video0")
    r = brightness("set", "eDP-1", "30")
    check("else the GPU's", r[0] == 0 and r[2] == "nvidia_0 set 30%\n", r)
    remove("nvidia_0")
    check("a laptop's screen without a backlight device",
          brightness("get", "eDP-1")[0] == 3)

    # external monitors
    r = brightness("get", "DP-1")
    check("a monitor's brightness over DDC/CI", r[:2] == (0, "50") and
          "ddcutil --bus 4 getvcp 10 --brief" in r[2], r)
    r = brightness("set", "DP-1", "30")
    check("is set over DDC/CI", r[0] == 0 and
          open(os.path.join(root, "vcp-4")).read() == "60\n", r)
    r = brightness("down", "DP-1")
    check("and changed by the keys", r[0] == 0 and
          open(os.path.join(root, "vcp-4")).read() == "50\n", r)
    check("the monitors on DDC/CI are kept",
          "detect" not in brightness("get", "DP-1")[2])
    r = brightness("get", "HDMI-A-1")
    check("a monitor that doesn't answer DDC/CI", r[0] == 5, r)
    check("an output that isn't a monitor",
          brightness("get", "HEADLESS-1")[0] == 3)
    os.makedirs(os.path.join(root, "nobin"))
    for tool in ("sh", "cat", "readlink", "awk", "cksum", "head", "find",
                 "mv", "flock", "cut", "tr"):
        os.symlink(shutil.which(tool), os.path.join(root, "nobin", tool))
    r = brightness("get", "DP-1", path=os.path.join(root, "nobin"))
    check("without ddcutil", r[0] == 4, r)
    os.unlink(os.path.join(root, "dev", "i2c-4"))
    check("without access to I2C", brightness("get", "DP-1")[0] == 6)
    open(os.path.join(root, "dev", "i2c-4"), "w").close()
    # the ddcci driver's backlight device on the monitor's bus
    backlight("ddcci4", "raw", os.path.join(
        drm, "i2c-4", "4-0037", "ddcci4"))
    r = brightness("get", "DP-1")
    check("a monitor with the ddcci driver uses its backlight device",
          r[0] == 0 and r[2].startswith("ddcci4 "), r)
    check("which isn't a laptop screen's", brightness("get", "eDP-1")[0] == 3)


SINKS = """[
 {"name": "analog", "description": "Built-in Audio", "mute": false,
  "volume": {"front-left": {"value": 32768}, "front-right": {"value": 16384}},
  "ports": [{"name": "speaker", "description": "Speakers",
             "availability": "availability unknown"},
            {"name": "headphones", "description": "Headphones",
             "availability": "not available"},
            {"name": "line", "description": "Line Out",
             "availability": "available"}],
  "active_port": "line", "properties": {"device.class": "sound"}},
 {"name": "hdmi", "description": "HDMI", "mute": true,
  "volume": {"mono": {"value": 0}},
  "ports": [{"name": "hdmi-out", "description": "HDMI",
             "availability": "not available"}],
  "active_port": "hdmi-out", "properties": {}}
]"""

SOURCES = """[
 {"name": "analog.monitor", "description": "Monitor of Built-in Audio",
  "mute": false, "volume": {"mono": {"value": 65536}}, "ports": [],
  "properties": {"device.class": "monitor"}},
 {"name": "mic", "description": "Microphone", "mute": false,
  "volume": {"mono": {"value": 65536}}, "ports": [], "properties": {}}
]"""


def check_sound(tmp):
    """The Sound page's devices, and what it asks the sound server"""
    from owlbox_settings import sound
    sinks = sound.parse_devices(SINKS)
    sources = sound.parse_devices(SOURCES)
    check("a sink's monitor isn't an input",
          [d["name"] for d in sources] == ["mic"])
    choices = sound.choices(sinks)
    check("a device's plugged ports are choices, an unplugged device says so",
          choices == [("analog", "speaker", "Speakers – Built-in Audio"),
                      ("analog", "line", "Line Out – Built-in Audio"),
                      ("hdmi", None, "HDMI (unplugged)")], choices)
    check("the default device's active port is chosen",
          sound.current_choice(sinks, choices, "analog") == 1 and
          sound.current_choice(sinks, choices, "hdmi") == 2 and
          sound.current_choice(sinks, choices, "gone") is None)
    check("the volume is the loudest channel's", sound.percent(sinks[0]) == 50)
    check("setting it keeps the balance",
          sound.scaled(sinks[0], 100) == [65536, 32768] and
          sound.scaled(sinks[1], 40) == [26214])

    bindir = os.path.join(tmp, "sound-bin")
    os.makedirs(bindir)
    calls = os.path.join(tmp, "pactl-calls")
    with open(os.path.join(bindir, "pactl"), "w") as f:
        f.write('#!/bin/sh\necho "$*" >> "%s"\n' % calls)
    os.chmod(os.path.join(bindir, "pactl"), 0o755)
    path = os.environ["PATH"]
    os.environ["PATH"] = bindir + os.pathsep + path
    try:
        sound.choose("sink", "analog", "speaker")
        sound.set_volume("sink", sinks[0], 80)
        sound.set_mute("source", "mic", True)
    finally:
        os.environ["PATH"] = path
    check("choosing, the volume and muting go to pactl",
          open(calls).read().splitlines() == [
              "set-default-sink analog", "set-sink-port analog speaker",
              "set-sink-volume analog 52429 26214",
              "set-source-mute mic 1"], open(calls).read())
    check_sound_helper(tmp)


def ended(pid):
    """If a process ended. It stays as a zombie where nothing reaps orphans,
    as in CI's container."""
    try:
        with open("/proc/%d/stat" % pid) as f:
            return f.read().rpartition(")")[2].split()[0] in "ZX"
    except OSError:
        return True


def check_sound_helper(tmp):
    """The programs the Sound page listens to stop with it, however it
    ends"""
    # like pactl, it doesn't end when nobody reads its output
    helper = "import os, signal, time\n" \
        "signal.signal(signal.SIGPIPE, signal.SIG_IGN)\n" \
        "print(os.getpid(), flush=True)\ntime.sleep(60)\n"
    code = """if 1:
        import os, signal, sys
        from owlbox_settings.page_sound import helper_start, helper_stop
        p = helper_start(sys.executable, "-c", sys.argv[1])
        pid = p.get_stdout_pipe().read_bytes(20, None).get_data().decode()
        print(pid.strip(), flush=True)
        if sys.argv[2] == "stop":
            helper_stop(p)
            sys.stdin.read()
        os.kill(os.getpid(), signal.SIGKILL)
    """
    for how, name in (("stop", "when the page is left"),
                      ("kill", "when Settings is killed")):
        p = subprocess.Popen([sys.executable, "-c", code, helper, how],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             text=True, cwd=os.path.join(ROOT, "settings"))
        pid = int(p.stdout.readline() or 0)
        gone = False
        for i in range(50):
            if pid and ended(pid):
                gone = True
                break
            time.sleep(0.1)
        p.stdin.close()
        p.wait(timeout=10)
        p.stdout.close()
        check("the sound server's listeners stop " + name, gone, pid)
        if pid and not gone:
            os.kill(pid, 9)


def check_other(tmp):
    """Other Settings offers the installed program, with its application's
    name, or names the package to install"""
    bindir = os.path.join(tmp, "other-bin")
    apps = os.path.join(tmp, "other-data", "applications")
    os.makedirs(bindir)
    os.makedirs(apps)
    with open(os.path.join(bindir, "iwgtk"), "w") as f:
        f.write("#!/bin/sh\n")
    os.chmod(os.path.join(bindir, "iwgtk"), 0o755)
    with open(os.path.join(apps, "iwgtk.desktop"), "w") as f:
        f.write("[Desktop Entry]\nType=Application\nName=Wireless\n"
                "Exec=iwgtk %u\n")
    code = """if 1:
        from owlbox_settings.page_other import find_program
        net = [("nm-connection-editor", "network-manager-applet"),
               ("iwgtk", "iwgtk")]
        c, p, app = find_program(net)
        print(c, p, app.get_name() if app else None)
        print(find_program([("nothing-like-it", "nothing")]))
    """
    r = subprocess.run([sys.executable, "-c", code], capture_output=True,
                       text=True, timeout=30,
                       cwd=os.path.join(ROOT, "settings"),
                       env=dict(os.environ, PATH=bindir,
                                XDG_DATA_HOME=os.path.join(tmp, "nowhere"),
                                XDG_DATA_DIRS=os.path.join(tmp,
                                                           "other-data")))
    check("other settings: the installed program and its application",
          r.stdout == "iwgtk iwgtk Wireless\nNone\n", r.stdout + r.stderr)


DEFAULTS_APPS = {
    "old-browser.desktop": "MimeType=x-scheme-handler/http;"
                           "x-scheme-handler/https;text/html;\n",
    "browser.desktop": "MimeType=x-scheme-handler/http;"
                       "x-scheme-handler/https;text/html;image/png;\n",
    "editor.desktop": "MimeType=text/plain;\n",
    "viewer.desktop": "MimeType=image/png;image/jpeg;image/svg+xml;"
                      "application/pdf;\n",
    "archives.desktop": "MimeType=application/zip;application/x-tar;"
                        "application/vnd.oasis.opendocument.text;\n",
    "term.desktop": "Categories=System;TerminalEmulator;\n"
                    "Exec=fake-term --title=T\nX-TerminalArgExec=-x\n",
}

DEFAULTS_CODE = """if 1:
    from owlbox_settings import defaultapps as d
    def ids(apps):
        return " ".join(a.get_id() for a in apps)
    print("missing:", d.missing_default("x-scheme-handler/http"))
    print("browsers:", ids(d.applications_for("x-scheme-handler/http")))
    print("calendars:", ids(d.applications_for("text/calendar")))
    app = d.application("browser.desktop")
    print("browser sets:", " ".join(d.types_to_set(
        app, "x-scheme-handler/http", d.CATEGORIES[0][3])))
    d.set_default(app, "x-scheme-handler/http", d.CATEGORIES[0][3])
    for name, title, mime, others in d.CATEGORIES:
        if name in ("images", "archives"):
            d.set_default(d.application(
                name == "images" and "viewer.desktop" or "archives.desktop"),
                mime, others)
    print("browser:", d.default_for("x-scheme-handler/http").get_id(),
          d.missing_default("x-scheme-handler/http"))
    print("terminals:", ids(d.terminals()), d.chosen_terminal())
    d.set_terminal("term.desktop")
    print("terminal:", d.chosen_terminal().get_id())
"""


def check_defaults(tmp):
    """Default Applications: the applications for each, the default that
    isn't installed, and the choices written where every program reads
    them, the terminal's read by owlbox-terminal"""
    base = os.path.join(tmp, "defaults")
    apps = os.path.join(base, "data", "applications")
    cfg = os.path.join(base, "config")
    bindir = os.path.join(base, "bin")
    for d in (apps, cfg, bindir):
        os.makedirs(d)
    cache = {}
    for name, keys in DEFAULTS_APPS.items():
        with open(os.path.join(apps, name), "w") as f:
            f.write("[Desktop Entry]\nType=Application\nName=%s\n%s" %
                    (name.split(".")[0], keys + ("" if "Exec" in keys
                                                 else "Exec=true %U\n")))
        for line in keys.splitlines():
            if line.startswith("MimeType="):
                for t in filter(None, line[9:].split(";")):
                    cache.setdefault(t, []).append(name)
    # GIO finds the applications for a type in update-desktop-database's
    # index
    with open(os.path.join(apps, "mimeinfo.cache"), "w") as f:
        f.write("[MIME Cache]\n" + "".join(
            "%s=%s;\n" % (t, ";".join(n)) for t, n in sorted(cache.items())))
    with open(os.path.join(cfg, "mimeapps.list"), "w") as f:
        f.write("[Default Applications]\n"
                "x-scheme-handler/http=gone.desktop;old-browser.desktop\n")
    with open(os.path.join(cfg, "xdg-terminals.list"), "w") as f:
        f.write("# mine\n-other.desktop\n")
    with open(os.path.join(bindir, "fake-term"), "w") as f:
        f.write("#!/bin/sh\necho \"$0 $*\"\n")
    os.chmod(os.path.join(bindir, "fake-term"), 0o755)
    env = dict(os.environ, XDG_CONFIG_HOME=cfg,
               XDG_CONFIG_DIRS=os.path.join(base, "nowhere"),
               XDG_DATA_HOME=os.path.join(base, "nowhere"),
               XDG_DATA_DIRS=os.path.join(base, "data"),
               XDG_CURRENT_DESKTOP="owlbox",
               PATH=bindir + os.pathsep + "/usr/bin")
    env.pop("TERMINAL", None)
    r = subprocess.run([sys.executable, "-c", DEFAULTS_CODE],
                       capture_output=True, text=True, timeout=30,
                       cwd=os.path.join(ROOT, "settings"), env=env)
    check("default applications: the choices and the defaults",
          r.stdout == "missing: gone.desktop\n"
          "browsers: browser.desktop old-browser.desktop\n"
          "calendars: \n"
          "browser sets: x-scheme-handler/http x-scheme-handler/https "
          "text/html\n"
          "browser: browser.desktop None\n"
          "terminals: term.desktop None\n"
          "terminal: term.desktop\n", r.stdout + r.stderr)
    mimeapps = keyfile_groups(os.path.join(cfg, "mimeapps.list"))
    defaults = dict(mimeapps.get("Default Applications", {}))
    check("a browser is the default for its links and pages",
          defaults.get("x-scheme-handler/https") == "browser.desktop" and
          defaults.get("text/html") == "browser.desktop" and
          defaults.get("image/png") == "viewer.desktop", defaults)
    check("an image viewer for the images it opens, not PDFs",
          defaults.get("image/svg+xml") == "viewer.desktop" and
          "application/pdf" not in defaults, defaults)
    check("an archive manager for archives, not documents",
          defaults.get("application/x-tar") == "archives.desktop" and
          "application/vnd.oasis.opendocument.text" not in defaults, defaults)
    terms = open(os.path.join(cfg, "xdg-terminals.list")).read()
    check("the terminal goes first in xdg-terminals.list, keeping the rest",
          terms == "# mine\nterm.desktop\n-other.desktop\n", terms)
    r = subprocess.run([os.path.join(ROOT, "data", "owlbox-terminal"), "-e",
                        "top", "-d", "1"], capture_output=True, text=True,
                       timeout=30, env=env)
    check("owlbox-terminal runs it", r.stdout ==
          os.path.join(bindir, "fake-term") + " --title=T -x top -d 1\n",
          r.stdout + r.stderr)


def keyfile_groups(path):
    """A key file's groups, as dictionaries"""
    groups, group = {}, None
    for line in open(path).read().splitlines():
        if line.startswith("["):
            group = groups.setdefault(line.strip("[]"), {})
        elif "=" in line and group is not None:
            k, v = line.split("=", 1)
            group[k] = v
    return groups


def check_autostart(tmp):
    """The applications and services the Autostart page lists, and turning
    them off and on"""
    from owlbox_settings import autostart, services
    saved = {k: os.environ.get(k) for k in
             ("XDG_CONFIG_HOME", "XDG_CONFIG_DIRS", "XDG_CURRENT_DESKTOP")}
    home = os.path.join(tmp, "auto-home")
    system = os.path.join(tmp, "auto-system")
    os.environ.update(XDG_CONFIG_HOME=home, XDG_CONFIG_DIRS=system,
                      XDG_CURRENT_DESKTOP="owlbox")

    def write(path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
    entry = "[Desktop Entry]\nType=Application\nName=%s\nExec=true\n"
    write(os.path.join(system, "autostart", "a.desktop"), entry % "A")
    write(os.path.join(system, "autostart", "gnome.desktop"),
          entry % "G" + "OnlyShowIn=GNOME;\n")
    write(os.path.join(system, "autostart", "missing.desktop"),
          entry % "M" + "TryExec=/nonexistent\n")
    write(os.path.join(home, "autostart", "d.desktop"),
          entry % "D" + "Hidden=true\n")

    def listed():
        return [(e.name, e.on) for e in autostart.xdg_entries()]
    check("lists the applications meant for owlbox", listed() ==
          [("A", True), ("D", False)], listed())
    a = autostart.xdg_entries()[0]
    autostart.set_xdg_on(a, False)
    check("turns a system's application off with a copy", listed() ==
          [("A", False), ("D", False)] and
          "Hidden=true" in open(os.path.join(home, "autostart",
                                             "a.desktop")).read(), listed())
    autostart.set_xdg_on(autostart.xdg_entries()[0], True)
    check("and on again, removing the copy", listed()[0] == ("A", True) and
          not os.path.exists(os.path.join(home, "autostart", "a.desktop")),
          listed())
    autostart.set_xdg_on(autostart.xdg_entries()[1], True)
    check("turns the user's application on", listed()[1] == ("D", True) and
          "Hidden" not in open(os.path.join(home, "autostart",
                                            "d.desktop")).read(), listed())

    autostart.add("swaybg -i x.jpg")
    autostart.set_panel("mybar --top")
    autostart.set_panel("yambar")
    check("the panel's autostart line is replaced", autostart.panel() ==
          "yambar" and autostart.commands() == ["swaybg -i x.jpg", "yambar"],
          autostart.commands())
    autostart.set_panel(None)
    autostart.add("waybar")
    check("a known panel in the autostart is the panel",
          autostart.panel() == "waybar", autostart.panel())
    autostart.remove("waybar")

    units = os.path.join(tmp, "auto-units")
    unit = "[Unit]\nDescription=%s\n\n[Service]\nExecStart=true\n\n" \
        "[Install]\nWantedBy=%s\n"
    write(os.path.join(units, "bar.service"),
          unit % ("A bar", "graphical-session.target"))
    write(os.path.join(units, "other.service"),
          unit % ("Other", "default.target"))
    write(os.path.join(units, "dock.service"),
          unit % ("A dock", "graphical-session.target"))
    wants = os.path.join(home, "systemd", "user",
                         "graphical-session.target.wants")
    os.makedirs(wants)
    os.symlink(os.path.join(units, "bar.service"),
               os.path.join(wants, "bar.service"))
    saved_dirs = services.SYSTEM_DIRS
    services.SYSTEM_DIRS = [os.path.join(tmp, "auto-etc"), units]
    found = [(s.name, s.description, s.enabled)
             for s in services.session_services()]
    services.SYSTEM_DIRS = saved_dirs
    check("lists the services of the session", found ==
          [("bar.service", "A bar", "user"),
           ("dock.service", "A dock", None)], found)

    for k, v in saved.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


def desktop_main():
    """Set the look of applications, and print it as read back"""
    from gi.repository import Gio
    from owlbox_settings import desktop
    d = desktop.DesktopSettings()
    d.set("gtk-theme", "WhiteSur-Dark")
    d.set("icon-theme", "Papirus")
    d.set("cursor-size", 32)
    d.set("color-scheme", "prefer-dark")
    d = desktop.DesktopSettings()
    print(d.get("gtk-theme"), d.get("icon-theme"), d.get("cursor-size"),
          d.get("color-scheme"))

    # the default rc.xml, and one with other buttons and clicks
    gs = Gio.Settings.new(desktop.WM_SCHEMA)
    for xml in (DEFAULT_RC, TITLEBAR_RC):
        path = os.path.join(os.environ["XDG_CONFIG_HOME"], "rc.xml")
        with open(path, "w") as f:
            f.write(xml)
        desktop.set_titlebar_settings(desktop.titlebar_settings(RcXml(path)))
        print(" ".join(gs.get_string(g)
                       for g, ini in desktop.TITLEBAR_KEYS.values()))
    return 0


DEFAULT_RC = open(os.path.join(ROOT, "data", "rc.xml")).read()

TITLEBAR_RC = """<?xml version="1.0"?>
<openbox_config xmlns="http://openbox.org/3.4/rc">
<theme><titleLayout>CMSLDIN</titleLayout></theme>
<mouse>
  <context name="Titlebar">
    <mousebind button="Left" action="DoubleClick">
      <action name="Raise"/><action name="Iconify"/>
    </mousebind>
    <mousebind button="Right" action="Press">
      <action name="ShowMenu"><menu>root-menu</menu></action>
    </mousebind>
  </context>
</mouse>
</openbox_config>
"""


def window_main():
    """Open owlbox Settings on an rc.xml, show each page, print their names"""
    from gi.repository import Gio, GLib
    from unittest.mock import patch
    from owlbox_settings import app, sound
    a = app.SettingsApp(sys.argv[2])
    # not the user's running owlbox Settings
    a.set_flags(a.get_flags() | Gio.ApplicationFlags.NON_UNIQUE)
    shown = []

    def show_pages():
        win = a.props.active_window
        assert not devices.called and win.sound_events is None
        child = win.stack.get_first_child() if win else None
        while child:
            win.stack.set_visible_child(child)
            while GLib.MainContext.default().iteration(False):
                pass
            shown.append(win.stack.get_page(child).get_name())
            if shown[-1] == "sound":
                assert devices.called
            child = child.get_next_sibling()
        print("pages:", " ".join(shown))
        win.sidebar.pages.select_row(win.sidebar.rows["keyboard"])
        assert win.stack.get_visible_child_name() == "keyboard"
        assert win.page_title.get_text() == "Keyboard"
        search = win.sidebar.search
        search.set_text("xyzzy")
        assert win.sidebar.results.get_row_at_index(0) is None
        search.emit("stop-search")
        assert win.sidebar.pages.get_visible()
        # the mouse and the touchpad both have it: the section tells them apart
        search.set_text("natural scrolling")
        places = []
        while found := win.sidebar.results.get_row_at_index(len(places)):
            places.append(found.get_child().get_last_child().get_text())
        assert places == ["Mouse & Touchpad › Mouse",
                          "Mouse & Touchpad › Touchpad"], places
        search.set_text("SCREEN lock")
        search.emit("activate")
        assert win.stack.get_visible_child_name() == "displays"
        assert not search.get_text()
        search.set_text("windows resistance")
        search.emit("activate")
        assert win.stack.get_visible_child_name() == "windows"
        scroll = win.stack.get_visible_child().get_vadjustment()
        deadline = GLib.get_monotonic_time() + 2000000
        while scroll.get_value() == 0 and GLib.get_monotonic_time() < deadline:
            GLib.MainContext.default().iteration(False)
            GLib.usleep(10000)
        assert scroll.get_value() > 0
        assert not win.unsaved
        assert win.sound_events is None and not win.sound_refresh_id
        assert not win.keys_list.get_activate_on_single_click()
        first = win.keys_list.get_row_at_index(0)
        search.set_text(first.get_child().get_first_child().get_text())
        search.emit("activate")
        deadline = GLib.get_monotonic_time() + 2000000
        while not win.selected_binding() and GLib.get_monotonic_time() < deadline:
            GLib.MainContext.default().iteration(False)
            GLib.usleep(10000)
        assert win.keys_list.get_selected_row() == first
        # A theme outside the renderer's search path should have a preview.
        from owlbox_settings.page_look import themes, theme_preview_path
        preview = theme_preview_path(dict(themes())["Preview test"])
        deadline = GLib.get_monotonic_time() + 5000000
        while not os.path.isfile(preview) and GLib.get_monotonic_time() < deadline:
            GLib.MainContext.default().iteration(False)
            GLib.usleep(10000)
        assert open(preview, "rb").read(8) == b"\x89PNG\r\n\x1a\n"
        # the key's dialog keeps TogglePanels' launcher
        from owlbox_settings.page_input import BindingDialog
        d = BindingDialog(win, win.panels_binding())
        print("the panels key keeps its launcher:", d.option())
        d.destroy()
        # A second editor changes the theme during the session. The
        # conflicting edit stays visible until the user chooses reload.
        win.set("owlbox/keyboard/repeatRate", "36")
        win.flush()
        # A new sibling, even a comment, must not block another change.
        text = open(win.rc.path).read().replace(
            "</openbox_config>", "<!-- external edit --></openbox_config>")
        with open(win.rc.path, "w") as f:
            f.write(text)
        win.set("desktops/number", "7")
        win.flush()
        assert not win.unsaved and not win.conflict.get_visible()
        assert RcXml(win.rc.path).get_int("desktops/number") == 7
        assert "<!-- external edit -->" in open(win.rc.path).read()
        other = RcXml(win.rc.path)
        other.set("theme/name", "Clearlooks")
        display = "owlbox/outputs/output[name=HEADLESS-1]/"
        other.set("desktops/number", "6")
        other.set("owlbox/scale", "NaN")
        other.set(display + "scale", "1.200")
        other.set(display + "transform", "flipped-90")
        other.save()
        win.stack.set_visible_child_name("displays")
        win.set("theme/name", "Bear2")
        # Reloading while a save is pending must show a new conflict first.
        win.reload_from_disk(None)
        assert win.conflict.get_visible() and win.unsaved
        assert "theme/name" in win.conflict_text.get_label()
        assert "No changes were written" in win.conflict_text.get_label()
        win.set("owlbox/keyboard/repeatRate", "37")
        win.flush()
        assert "Other changes were saved" in win.conflict_text.get_label()
        assert RcXml(win.rc.path).get_int("owlbox/keyboard/repeatRate") == 37
        # A second conflict is still pending when the user acts on the
        # first warning. Keep the window and show both until acknowledged.
        win.set("desktops/number", "9")
        win.reload_from_disk(None)
        assert win in a.get_windows() and win.unsaved
        assert "theme/name" in win.conflict_text.get_label()
        assert "desktops/number" in win.conflict_text.get_label()
        assert win.rc.get_int("desktops/number") == 9
        assert RcXml(win.rc.path).get_int("desktops/number") == 6
        win.set("owlbox/keyboard/repeatRate", "39")
        win.reload_from_disk(None)
        updated = next(w for w in a.get_windows()
                       if isinstance(w, app.SettingsWindow))
        assert updated.stack.get_visible_child_name() == "displays"
        assert updated.sidebar.pages.get_selected_row().page_name == "displays"

        def choices(widget):
            if isinstance(widget, app.Gtk.DropDown):
                yield widget.get_selected_item().get_string()
                return
            child = widget.get_first_child()
            while child:
                yield from choices(child)
                child = child.get_next_sibling()
        assert updated.scale_dropdown().get_selected_item().get_string() == "100%"
        selected = list(choices(updated.stack.get_visible_child()))
        assert "120%" in selected and "Mirrored, 90°" in selected, selected
        assert not updated.conflict.get_visible()
        assert updated.rc.get("theme/name") == "Clearlooks"
        assert updated.rc.get_int("desktops/number") == 6
        assert updated.rc.get_int("owlbox/keyboard/repeatRate") == 39
        updated.set("owlbox/keyboard/repeatRate", "38")
        updated.close()

    a.connect("activate", lambda *args: GLib.idle_add(show_pages))
    with patch.object(sound, "devices", side_effect=sound.Unavailable) as devices:
        return a.run([sys.argv[0]])


if __name__ == "__main__":
    if "--desktop" in sys.argv:
        sys.exit(desktop_main())
    if "--window" in sys.argv:
        sys.exit(window_main())
    sys.exit(main())
