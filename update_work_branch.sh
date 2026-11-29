#!/usr/bin/env bash

set -eu

declare -a ignored_branches=(
  "debug/forces_xbdm_port_forward"
  "debug/nv2a_debugger"
  "debug/video_profiler"                         # Requires manual merge, has perf impact
  "debug/toggle_pgraph_trace_with_f9"            # Included in dump_full_state_and_trace_with_f9
  "debug/dump_full_context_on_renderdoc_capture" # Included in dump_full_state_and_trace_with_f9
  "debug/dump_gl_extensions"                     # Requires manual merge, not generally needed
)

unstaged_changes=$(git status --porcelain | grep "^ M" | wc -l)
#untracked_files=$(git status --porcelain | grep "^??" | wc -l)
untracked_files=0
if [[ $unstaged_changes -gt 0 || $untracked_files -gt 0 ]]; then
  echo "Error: Unstaged changes or untracked files found."
  exit 1
fi

git checkout master
git pull upstream master
git push origin master

if [[ $(git branch --list "work") != "" ]]; then
  current_timestamp=$(date +%Y%m%d%H%M%S)
  git branch -M work "oldwork-${current_timestamp}"
fi

git checkout -b work

echo ""
echo "Merging debug branches..."

git branch --list "debug/*" | while IFS= read -r branch; do
  branch="${branch#* }"
  branch="${branch#"${branch%%[^[:space:]]*}"}"

  if [[ " ${ignored_branches[@]} " == *" $branch "* ]]; then
    continue
  fi

  echo "${branch}"

  git merge "${branch}"

  echo ""

done

echo "To update the remote:"
echo ""
echo "git push --set-upstream origin work -f"
