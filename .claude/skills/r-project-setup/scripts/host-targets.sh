#!/bin/sh
# The check of HOST_TARGETS that `make lint` runs before LINT_CMD.
#
#   host-targets.sh "NAMES" MAKEFILE...
#
# NAMES are the targets that run a tool on the host. The help text of each
# one starts with "Host: ", and no job of a workflow (.yml, .yaml) runs one.
# Each failure is one line on standard error.
set -eu

names=$1
shift

workflows=
for file in .github/workflows/*.yml .github/workflows/*.yaml; do
  if [ -f "$file" ]; then workflows="$workflows $file"; fi
done

# shellcheck disable=SC2086
awk -v names="$names" '
  BEGIN { count = split(names, host, " "); for (i = 1; i <= count; i++) named[host[i]] = 1 }
  FILENAME ~ /^\.github\/workflows\// {
    line = held $0
    held = ""
    if (line ~ /\\$/) { sub(/\\$/, " ", line); held = line; next }
    if (line ~ /^[ \t]*-?[ \t]*name:/) next
    sub(/^[ \t]*#.*/, "", line)
    sub(/[ \t]#.*/, "", line)
    gsub(/["\047]/, "", line)
    gsub(/[;&|()]/, " ; ", line)
    words = split(line, word, " ")
    running = 0
    for (i = 1; i <= words; i++) {
      if (word[i] == "make") running = 1
      else if (word[i] == ";") running = 0
      else if (running && word[i] !~ /^-/ && word[i] !~ /=/ && (word[i] in named))
        ran[++runs] = FILENAME " runs make " word[i] ", but HOST_TARGETS names " word[i] ", so no CI job may run it."
    }
    next
  }
  /^[A-Za-z0-9_][A-Za-z0-9_. -]*:/ && !/^[A-Za-z0-9_. -]*::?=/ {
    targets = split(substr($0, 1, index($0, ":") - 1), target, " ")
    for (i = 1; i <= targets; i++) exists[target[i]] = 1
    if (targets == 1 && match($0, /## /) && !(target[1] in helped)) {
      helped[target[1]] = 1
      if (index(substr($0, RSTART + 3), "Host: ") == 1) { marked[target[1]] = 1; marks[++marked_count] = target[1] }
    }
  }
  END {
    for (i = 1; i <= count; i++) {
      if (!(host[i] in exists)) { print "lint: HOST_TARGETS names " host[i] ", but no makefile has that target."; failed = 1 }
      else if (!(host[i] in marked)) { print "lint: the help text of " host[i] " does not start with \"Host: \", but HOST_TARGETS names it."; failed = 1 }
    }
    for (i = 1; i <= marked_count; i++)
      if (!(marks[i] in named)) { print "lint: the help text of " marks[i] " starts with \"Host: \", but HOST_TARGETS does not name it."; failed = 1 }
    for (i = 1; i <= runs; i++) { print "lint: " ran[i]; failed = 1 }
    exit failed
  }
' "$@" $workflows >&2
