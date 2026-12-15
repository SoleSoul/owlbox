# rcxml.py for owlbox-settings
# Copyright (c) 2026 owlbox contributors
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.

"""Reading and changing an Openbox/owlbox rc.xml without disturbing the rest
of it: comments, sections the settings don't know, and the indentation are
kept, and new elements are indented like their neighbours."""

from copy import deepcopy
import os
import shutil
import subprocess
import xml.etree.ElementTree as ET
from xml.parsers import expat

from gi.repository import Gio, GLib

NS = "http://openbox.org/3.4/rc"
XI = "http://www.w3.org/2001/XInclude"


def q(tag):
    """The namespaced tag of an rc.xml element"""
    return "{%s}%s" % (NS, tag)


def config_home():
    return os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")


def config_dirs():
    dirs = os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg"
    return [config_home()] + [d for d in dirs.split(":") if d]


def find_config(name="rc.xml"):
    """The file owlbox reads: each config directory is tried with owlbox's
    and then Openbox's subdirectory, like owlbox does"""
    for d in config_dirs():
        for domain in ("owlbox", "openbox"):
            path = os.path.join(d, domain, name)
            if os.path.isfile(path):
                return path
    return None


def running_config():
    """The rc.xml the running owlbox loaded, or None"""
    try:
        r = subprocess.run(["owlbox", "--msg", "config-file"],
                           capture_output=True, text=True, timeout=3)
        path = r.stdout.strip()
        if r.returncode == 0 and path and os.path.isfile(path):
            return path
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def owlbox_config_path(name="rc.xml"):
    return os.path.join(config_home(), "owlbox", name)


def reconfigure():
    """Ask owlbox to load the configuration (it also notices the file
    changing by itself)"""
    try:
        subprocess.run(["owlbox", "--reconfigure"], capture_output=True,
                       timeout=3)
    except (OSError, subprocess.SubprocessError):
        pass


class SaveConflict(OSError):
    """The listed edits were skipped. Other changes may have been saved."""
    def __init__(self, paths, written):
        self.paths = sorted(set(paths))
        self.written = written
        super().__init__(", ".join(self.paths))


def _same(a, b):
    """The following whitespace belongs to the parent, not this child."""
    if a.tag != b.tag or a.attrib != b.attrib or a.text != b.text:
        return False
    return len(a) == len(b) and all(
        _same(x, y) and x.tail == y.tail for x, y in zip(a, b))


def _identity(child):
    attrs = tuple((k, child.get(k)) for k in ("name", "key", "place", "match")
                  if k in child.attrib)
    return child.tag, attrs


def _children(saved, edited, disk):
    """Group by identity, keeping indistinguishable siblings like desktop
    names together. A rename must not save the removal but fail to save
    the replacement (or vice versa), so group those by tag alone."""
    before = {_identity(c) for c in saved}
    after = {_identity(c) for c in edited}
    removed = {tag for tag, attrs in before - after}
    added = {tag for tag, attrs in after - before}
    renamed = added & removed
    for parent in (saved, edited, disk):
        groups = {}
        for child in parent:
            key = (child.tag, ()) if child.tag in renamed else _identity(child)
            groups.setdefault(key, []).append(child)
        yield groups


def _equal_group(a, b):
    return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))


def _prolog(data):
    """Keep everything between the declaration and the document element.
    ElementTree drops it. Ask the XML parser for the root's byte offset,
    since a comment or processing instruction can mention the root tag."""
    parser = expat.ParserCreate()
    encoding = None

    def declaration(version, name, standalone):
        nonlocal encoding
        encoding = name

    def start(name, attrs):
        raise StopIteration(parser.CurrentByteIndex)

    parser.XmlDeclHandler = declaration
    parser.StartElementHandler = start
    try:
        parser.Parse(data, True)
    except StopIteration as root:
        if encoding is None:
            encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8"
        text = data[:root.value].decode(encoding).removeprefix("\ufeff")
        if text.startswith("<?xml") and text[5:6].isspace():
            text = text.partition("?>")[2]
        return text
    raise OSError("Missing document element")


class RcXml:
    def __init__(self, path):
        self.path = path
        ET.register_namespace("", NS)
        ET.register_namespace("xi", XI)
        with open(path, "rb") as f:
            data = f.read()
        try:
            self.root, self.prolog, self.plain = self._parse(data)
        except (ET.ParseError, expat.ExpatError, ValueError, LookupError) as e:
            raise OSError(str(e)) from e
        if self.root.tag != q("openbox_config"):
            raise OSError("Unsupported rc.xml root or namespace")
        self.tree = ET.ElementTree(self.root)
        self._original = deepcopy(self.root)
        self._path = path

    @staticmethod
    def _parse(data):
        parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
        root = ET.fromstring(data, parser)
        # Openbox also accepts files without an XML namespace. Use one
        # representation for queries and new elements in the editor.
        plain = root.tag == "openbox_config"
        if plain:
            for element in root.iter():
                if isinstance(element.tag, str) and not element.tag.startswith("{"):
                    element.tag = q(element.tag)
        return root, _prolog(data), plain

    # ---- the file ----

    def _replace(self, parent, old, new, depth):
        """Replace one group in place, keeping the other editor's order,
        comments and indentation around it."""
        for before, after in zip(old, new):
            child = deepcopy(after)
            child.tail = before.tail
            parent[list(parent).index(before)] = child
        for child in old[len(new):]:
            self.remove(parent, child)
        for child in new[len(old):]:
            self._append(parent, deepcopy(child), depth)

    def _merge(self, saved, edited, disk, conflicts, path=""):
        """Apply local edits to two private trees, the editor's baseline
        and the file. Never change GTK's live elements or absorb external
        edits into the baseline. Return whether the file needs writing."""
        written = False
        for field in ("attrib", "text"):
            old, new, current = (getattr(e, field) for e in (saved, edited, disk))
            if old == new:
                continue
            # append() and remove() maintain indentation in each tree.
            if field == "text" and (len(saved) or len(edited)) and not (
                    (old or "").strip() or (new or "").strip()):
                continue
            if current != old and current != new:
                conflicts.append(path or "rc.xml")
                continue
            setattr(saved, field, deepcopy(new))
            setattr(disk, field, deepcopy(new))
            written |= current != new

        before, local, remote = _children(saved, edited, disk)
        depth = path.count("/") + 1 if path else 0
        for key in before | local:
            old = before.get(key, [])
            new = local.get(key, [])
            current = remote.get(key, [])
            if _equal_group(old, new):
                continue
            tag = key[0].split("}")[-1] if isinstance(key[0], str) else "#comment"
            if key[1]:
                tag += "[" + ",".join("%s=%s" % attr for attr in key[1]) + "]"
            name = "/".join(filter(None, (path, tag)))
            if _equal_group(new, current):
                self._replace(saved, old, new, depth)
            elif _equal_group(old, current):
                self._replace(saved, old, new, depth)
                self._replace(disk, current, new, depth)
                written = True
            elif (len(new) == len(current) == 1 and len(old) <= 1 and
                  key[0] != q("keybind") and
                  _identity(new[0]) == _identity(current[0])):
                # Both editors may have created the same section. Compare
                # their children against an initially empty section.
                if not old:
                    if not len(new[0]) or not len(current[0]):
                        conflicts.append(name)
                        continue
                    section = ET.Element(key[0], dict(key[1]))
                    old = [self._append(saved, section, depth)]
                written |= self._merge(old[0], new[0], current[0],
                                       conflicts, name)
            else:
                # Deletion against an edit, ambiguous siblings, or two
                # edits to one binding. Never combine its action lists.
                conflicts.append(name)
        return written

    def save(self, path=None):
        path = path or self.path
        file = Gio.File.new_for_path(path)
        conflicts = []
        try:
            if path == self._path:
                _, data, etag = file.load_contents(None)
                root, prolog, plain = self._parse(data)
                if root.tag != self.root.tag:
                    raise OSError("Unsupported rc.xml root or namespace")
                if _same(self._original, root):
                    saved = deepcopy(self.root)
                    root = self.root
                else:
                    saved = deepcopy(self._original)
                    written = self._merge(saved, self.root, root, conflicts)
                    if conflicts and not written:
                        # Edits already identical on disk still advance
                        # the baseline, even if another one conflicts.
                        self._original = saved
                        raise SaveConflict(conflicts, written=False)
            else:
                saved = deepcopy(self.root)
                root, prolog, plain = self.root, self.prolog, self.plain
            if root.tag != q("openbox_config"):
                raise OSError("Unsupported rc.xml root or namespace")
            if plain:
                root = deepcopy(root)
                for element in root.iter():
                    if isinstance(element.tag, str):
                        element.tag = element.tag.removeprefix(q(""))
            data = ('<?xml version="1.0" encoding="UTF-8"?>' + prolog +
                    ET.tostring(root, encoding="unicode") + "\n").encode()
            if path == self._path:
                # A second writer during the merge must not lose its edit.
                file.replace_contents(data, etag, False,
                                      Gio.FileCreateFlags.NONE, None)
            else:
                with open(path, "xb") as f:
                    f.write(data)
        except (GLib.Error, ET.ParseError, expat.ExpatError, ValueError,
                LookupError) as e:
            raise OSError(str(e)) from e
        self._original = saved
        self.plain = plain
        self._path = self.path = path
        if conflicts:
            raise SaveConflict(conflicts, written=True)

    def is_user_file(self):
        return os.path.realpath(self.path).startswith(
            os.path.realpath(config_home()) + os.sep)

    def is_openbox_file(self):
        return os.sep + "openbox" + os.sep in self.path

    def copy_to_owlbox(self):
        """Keep owlbox's settings apart from Openbox's: copy the file (and
        the menu next to it) to ~/.config/owlbox and edit that from now on"""
        dest = owlbox_config_path()
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        menu = os.path.join(os.path.dirname(self.path), "menu.xml")
        if os.path.isfile(menu) and not os.path.exists(
                owlbox_config_path("menu.xml")):
            shutil.copy(menu, owlbox_config_path("menu.xml"))
        self.save(dest)

    # ---- finding and making elements ----

    @staticmethod
    def _parse_step(step):
        """'font[place=ActiveWindow]' -> ('font', {'place': 'ActiveWindow'})"""
        attrs = {}
        if "[" in step:
            step, rest = step.split("[", 1)
            for a in rest.rstrip("]").split(","):
                k, v = a.split("=", 1)
                attrs[k.strip()] = v.strip()
        return step, attrs

    @staticmethod
    def _child(parent, tag, attrs):
        for c in parent:
            if c.tag == q(tag) and all(c.get(k) == v for k, v in attrs.items()):
                return c
        return None

    def find(self, path, parent=None):
        """The element at a path like 'theme/font[place=ActiveWindow]/size',
        or None"""
        e = self.root if parent is None else parent
        for step in path.split("/"):
            tag, attrs = self._parse_step(step)
            e = self._child(e, tag, attrs)
            if e is None:
                return None
        return e

    @staticmethod
    def _indent_of(parent):
        """The whitespace before parent's children, and before its end tag"""
        if len(parent):
            inner = parent.text if parent.text and not parent.text.strip() \
                else "\n  "
            outer = parent[-1].tail if parent[-1].tail is not None and \
                not parent[-1].tail.strip() else "\n"
            return inner, outer
        # no children yet, guess from the parent's own indentation
        return None, None

    def append(self, parent, tag, attrs=None, text=None, depth=None):
        """Add a child at the end of parent, indented like its siblings"""
        e = ET.Element(q(tag), attrs or {})
        if text is not None:
            e.text = text
        return self._append(parent, e, depth)

    def _append(self, parent, e, depth):
        inner, outer = self._indent_of(parent)
        if inner is None:
            # rc.xml's sections start at the first column, and each level
            # in is two spaces more
            d = depth if depth is not None else self._depth(parent)
            outer = "\n" + "  " * max(d - 1, 0)
            inner = outer + "  "
            parent.text = inner
            e.tail = outer
        else:
            parent[-1].tail = inner
            e.tail = outer
        parent.append(e)
        return e

    def _depth(self, elem):
        def walk(e, d):
            if e is elem:
                return d
            for c in e:
                r = walk(c, d + 1)
                if r is not None:
                    return r
            return None
        return walk(self.root, 0) or 0

    def ensure(self, path):
        """The element at path, made (with its parents) if missing"""
        e = self.root
        for step in path.split("/"):
            tag, attrs = self._parse_step(step)
            c = self._child(e, tag, attrs)
            if c is None:
                c = self.append(e, tag, attrs)
            e = c
        return e

    def remove(self, parent, elem):
        """Remove elem, keeping the indentation of what follows"""
        children = list(parent)
        i = children.index(elem)
        if i > 0:
            # the previous element takes over the whitespace after elem
            children[i - 1].tail = elem.tail
        elif len(children) == 1:
            parent.text = None
        parent.remove(elem)

    # ---- values ----

    def get(self, path, default=None):
        e = self.find(path)
        if e is None or e.text is None:
            return default
        return e.text.strip()

    def set(self, path, value):
        e = self.ensure(path)
        e.text = str(value)

    def get_bool(self, path, default=False):
        v = self.get(path)
        if v is None:
            return default
        return v.lower() in ("yes", "true", "on", "1")

    def set_bool(self, path, value):
        self.set(path, "yes" if value else "no")

    def get_int(self, path, default=0):
        try:
            return int(self.get(path))
        except (TypeError, ValueError):
            return default

    def unset(self, path):
        """Remove the element at path, so the default is used"""
        parts = path.rsplit("/", 1)
        parent = self.find(parts[0]) if len(parts) == 2 else self.root
        e = self.find(path)
        if parent is not None and e is not None:
            self.remove(parent, e)
