#!/bin/sh
# Run a command against the owlbox started by tests/headless.sh OUTDIR
#   tests/run.sh OUTDIR command args...
out=$1; shift
if [ -f "$out/xdisplay" ]; then
    DISPLAY=$(cat "$out/xdisplay")
    export DISPLAY
else
    unset DISPLAY
fi
# owlbox --msg would talk to the owlbox this runs in (when testing inside an
# owlbox session) instead of the test one
unset OWLBOX_SOCK
WAYLAND_DISPLAY=$(cat "$out/display") exec "$@"
