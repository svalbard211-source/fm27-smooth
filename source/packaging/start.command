#!/bin/sh
cd "$(dirname "$0")/.." || exit 1
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
  echo "Python 3.9 or later is needed. Install it from https://www.python.org/downloads/ then open this file again."
  exit 1
fi
exec python3 app/run.py COMMAND
