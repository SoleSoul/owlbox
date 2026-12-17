# Owlbox Settings' Python side, run by owlbox-settings with its arguments.
import os
import sys

try:
    import gi
    gi.require_version("Gtk", "4.0")
except (ImportError, ValueError):
    # says what to install
    os.execvp("owlbox-report", ["owlbox-report", "--settings"])

from owlbox_settings.app import main  # noqa: E402

sys.exit(main())
