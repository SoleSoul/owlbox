#!/usr/bin/env python3
"""Print a version's CHANGELOG section as GitHub release notes.

GitHub shows each line break in release notes, so wrapped lines are joined.

usage: tools/release-notes.py X.Y.Z
"""
import os
import re
import sys

if len(sys.argv) != 2:
    sys.exit(__doc__.strip())

path = os.path.join(os.path.dirname(__file__), "..", "CHANGELOG.md")
with open(path, encoding="utf-8") as f:
    section = re.search(r"^## %s \(.*?\)\n(.*?)(?=^## |\Z)"
                        % re.escape(sys.argv[1]), f.read(), re.M | re.S)
if not section:
    sys.exit("CHANGELOG.md has no section for %s" % sys.argv[1])

# a line continues the one before unless either is blank or it starts an item
print(re.sub(r"(?<!\n)\n(?!\n| *- ) *", " ", section[1].strip()))
