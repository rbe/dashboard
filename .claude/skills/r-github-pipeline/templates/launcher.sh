#!/bin/sh
# Launcher of @NAME@. make install of r-github-pipeline wrote this file.
# It runs the image of the project with Podman.
#
# The image is, in this order:
#   1. the image that the variable @IMAGE_VAR@ names
#   2. @LOCAL_IMAGE@, when make image built it on this machine
#   3. @IMAGE@:latest
set -eu

if ! command -v podman >/dev/null 2>&1; then
  printf '%s\n' "@NAME@: podman is not installed or not in PATH. Install Podman first." >&2
  exit 127
fi

image="${@IMAGE_VAR@:-}"
if [ -z "$image" ]; then
  if podman image exists "@LOCAL_IMAGE@"; then
    image="@LOCAL_IMAGE@"
  else
    image="@IMAGE@:latest"
  fi
fi

@LAUNCH_PREPARE@

tty=-i
if [ -t 0 ] && [ -t 1 ]; then tty=-it; fi

if [ -n "@HOST_PORT@" ]; then
  exec podman run --rm $tty --name "@NAME@" -p "127.0.0.1:@HOST_PORT@:@PORT@" -e "PORT=@PORT@" @LAUNCH_ARGS@ "$image" "$@"
fi
exec podman run --rm $tty --name "@NAME@" @LAUNCH_ARGS@ "$image" "$@"
