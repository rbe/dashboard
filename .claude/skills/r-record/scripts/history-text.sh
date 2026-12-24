#!/bin/sh
# Prints the text of each history file that the branch wrote and closed,
# for the description of the pull request. make pull-request runs it.
#
#   history-text.sh BASE BLOB_URL DESCRIPTION_FILE
#
# BASE is the commit that the branch starts from. A file that BASE already
# has is not a file of the branch. GitHub does not resolve the relative link
# target ../ in a description, so BLOB_URL and the last commit with the file
# replace it. A text that DESCRIPTION_FILE already holds is left out: each
# text starts with a marker line that names its id and its blob.
set -eu
base=$1
blob_url=$2
description=$3

git log --reverse --no-renames --diff-filter=D --format='commit %H' --name-only "$base..HEAD" -- docs/history/ |
  while read -r first second; do
    if [ "$first" = commit ]; then
      commit=$second
      continue
    fi
    case "$first" in docs/history/H-*.md) ;; *) continue ;; esac
    if git cat-file -e "$base:$first" 2>/dev/null; then continue; fi
    parent=$(git rev-parse "$commit^")
    marker="<!-- history: $(basename "$first" .md) $(git rev-parse "$parent:$first") -->"
    if grep -qF -- "$marker" "$description"; then continue; fi
    printf '%s\n' "$marker"
    git show "$parent:$first" |
      awk 'NR == 1 && $0 == "---" { front = 1; next } front && $0 == "---" { front = 0; next } !front' |
      sed "s#](\.\./#](${blob_url}/${parent}/docs/#g"
    printf '\n'
  done
