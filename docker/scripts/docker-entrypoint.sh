#!/bin/bash
set -e

# Default to render script if no command specified
if [ $# -eq 0 ]; then
    exec python3 /app/scripts/render.py
else
    exec "$@"
fi