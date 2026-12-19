#!/bin/sh
# Make the archive to copy to the server: only what the container needs, no data or secrets.
# Usage: sh deploy/bundle.sh OUTPUT.tar.gz
set -eu
out=${1:?usage: sh deploy/bundle.sh OUTPUT.tar.gz}
root=$(cd "$(dirname "$0")/../.." && pwd)
tar -czf "$out" -C "$root" --exclude='__pycache__' --exclude='.*' \
    20-iot/server 20-iot/deploy 20-iot/DEPLOY.md 20-iot/API.md 21-farmer-ui/web
tar -tzf "$out"
