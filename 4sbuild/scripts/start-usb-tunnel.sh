#!/bin/sh
set -eu
[ "$#" -eq 1 ] || { echo "Usage: $0 <iPhone-UDID>" >&2; exit 2; }
exec iproxy 4747 4747 "$1"
